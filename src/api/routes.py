from fastapi import APIRouter, HTTPException
from uuid import UUID, uuid4
from typing import Optional
from pydantic import BaseModel
from datetime import datetime

from src.db import get_db
from src.schemas import (
    PersonCreate, PersonResponse,
    SkillClaimResponse, ArtifactResponse,
    RecommendationRequest, RecommendationResponse,
)

router = APIRouter()


# ============ Person Endpoints ============

@router.get("/persons", tags=["persons"])
def list_persons(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    include_skills: bool = False,
):
    """직원 목록 조회 (include_skills=true면 스킬 정보 포함)"""
    db = get_db()

    if include_skills:
        # 스킬 정보 포함해서 조회
        query = db.table("person").select("*, skill_claim(*)")
    else:
        query = db.table("person").select("*")

    if is_active is not None:
        query = query.eq("is_active", is_active)

    result = query.range(skip, skip + limit - 1).execute()

    if include_skills:
        # 스킬 정보 정리
        for person in result.data:
            skills = person.pop("skill_claim", []) or []
            # verified 스킬만 필터링
            person["skills"] = [
                {"skill_key": s["skill_key"], "skill_label": s.get("skill_label"), "confidence": s.get("confidence")}
                for s in skills if s.get("status") in ["verified", "downgraded"]
            ]

    return result.data


@router.get("/persons/{person_id}", response_model=PersonResponse, tags=["persons"])
def get_person(person_id: UUID):
    """특정 직원 조회"""
    db = get_db()
    result = db.table("person").select("*").eq("person_id", str(person_id)).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Person not found")
    return result.data[0]


@router.post("/persons", response_model=PersonResponse, tags=["persons"])
def create_person(person: PersonCreate):
    """직원 생성"""
    db = get_db()
    data = person.model_dump()
    result = db.table("person").insert(data).execute()
    return result.data[0]


@router.put("/persons/{person_id}", response_model=PersonResponse, tags=["persons"])
def update_person(person_id: UUID, person: PersonCreate):
    """직원 정보 수정"""
    db = get_db()
    data = person.model_dump()
    result = db.table("person").update(data).eq("person_id", str(person_id)).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Person not found")
    return result.data[0]


@router.delete("/persons/{person_id}", tags=["persons"])
def delete_person(person_id: UUID):
    """직원 삭제"""
    db = get_db()
    result = db.table("person").delete().eq("person_id", str(person_id)).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Person not found")
    return {"status": "deleted", "person_id": str(person_id)}


class PersonBulkRequest(BaseModel):
    """직원 일괄 등록 요청"""
    excel_path: str


@router.post("/persons/bulk", tags=["persons"])
def bulk_create_persons(request: PersonBulkRequest):
    """Excel 파일에서 직원 일괄 등록"""
    import pandas as pd
    from pathlib import Path

    path = Path(request.excel_path)
    if not path.exists():
        raise HTTPException(status_code=400, detail=f"파일 없음: {request.excel_path}")

    db = get_db()
    results = {"created": 0, "skipped": 0, "errors": []}

    try:
        excel_file = pd.ExcelFile(request.excel_path)

        # 직원 시트 찾기
        employee_sheet = None
        for name in excel_file.sheet_names:
            if "직원" in name:
                employee_sheet = name
                break

        if not employee_sheet:
            raise HTTPException(status_code=400, detail="직원 시트를 찾을 수 없습니다")

        df = pd.read_excel(excel_file, sheet_name=employee_sheet)

        for _, row in df.iterrows():
            try:
                email = row.get("email")
                display_name = row.get("display_name")

                # 기존 확인 (이메일로)
                existing = db.table("person").select("*").eq("email", email).execute()
                if existing.data:
                    results["skipped"] += 1
                    continue

                # Excel 컬럼에 맞춰서 데이터 구성 (meta 컬럼 없이)
                person_data = {
                    "display_name": display_name,
                    "email": email,
                    "org_unit": row.get("org_unit") if pd.notna(row.get("org_unit")) else None,
                    "role_title": row.get("role_title") if pd.notna(row.get("role_title")) else None,
                    "is_active": bool(row.get("is_active", True)),
                }

                # Excel에 person_id가 있으면 사용
                if pd.notna(row.get("person_id")):
                    person_data["person_id"] = str(row.get("person_id"))

                db.table("person").insert(person_data).execute()
                results["created"] += 1

            except Exception as e:
                results["errors"].append(f"{row.get('display_name')}: {str(e)[:100]}")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return results


# ============ Activity Endpoints ============

@router.get("/persons/{person_id}/activities", tags=["activities"])
def get_person_activities(person_id: UUID, limit: int = 100):
    """직원의 활동 내역 조회 (artifact + events)"""
    db = get_db()

    # Artifact 조회 (edge를 통해)
    edges = db.table("edge_person_artifact").select(
        "edge_type, artifact:artifact_id(*)"
    ).eq("person_id", str(person_id)).limit(limit).execute()

    artifacts = []
    for edge in edges.data:
        artifact = edge.get("artifact", {})
        if artifact:
            artifacts.append({
                "artifact_id": artifact.get("artifact_id"),
                "source": artifact.get("source"),
                "artifact_type": artifact.get("artifact_type"),
                "title": artifact.get("title"),
                "url": artifact.get("url"),
                "key": artifact.get("key"),
                "role": edge.get("edge_type"),  # authored, reviewed
            })

    # Event 조회
    events = db.table("event_norm").select("*").eq(
        "actor_person_id", str(person_id)
    ).order("created_at", desc=True).limit(limit).execute()

    return {
        "artifacts": artifacts,
        "events": events.data,
        "artifact_count": len(artifacts),
        "event_count": len(events.data),
    }


# ============ Skills Endpoints ============

@router.get("/claims", tags=["skills"])
def list_claims(
    status: Optional[str] = None,
    person_id: Optional[UUID] = None,
    skill_key: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
):
    """스킬 가설(Claim) 목록 조회"""
    db = get_db()
    query = db.table("skill_claim").select("*, person:person_id(display_name, email)")

    if status:
        query = query.eq("status", status)
    if person_id:
        query = query.eq("person_id", str(person_id))
    if skill_key:
        query = query.eq("skill_key", skill_key)

    result = query.order("created_at", desc=True).range(skip, skip + limit - 1).execute()

    # person 정보 정리
    for claim in result.data:
        person = claim.pop("person", {}) or {}
        claim["person_name"] = person.get("display_name", "")
        claim["person_email"] = person.get("email", "")

    return result.data


@router.get("/claims/{claim_id}", tags=["skills"])
def get_claim(claim_id: UUID):
    """특정 Claim 상세 조회"""
    db = get_db()
    result = db.table("skill_claim").select(
        "*, person:person_id(display_name, email, org_unit)"
    ).eq("claim_id", str(claim_id)).execute()

    if not result.data:
        raise HTTPException(status_code=404, detail="Claim not found")

    claim = result.data[0]
    person = claim.pop("person", {}) or {}
    claim["person_name"] = person.get("display_name", "")
    claim["person_email"] = person.get("email", "")
    claim["person_org"] = person.get("org_unit", "")

    return claim


@router.post("/claims/{claim_id}/verify", tags=["skills"])
async def verify_single_claim(claim_id: UUID):
    """단건 Claim 검증 (테스트용) - 프롬프트와 결과 상세 반환"""
    from src.agents.verify import VerifyAgent

    db = get_db()
    agent = VerifyAgent(db)
    result = await agent.verify_single(str(claim_id))

    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])

    return result


class ClaimResetRequest(BaseModel):
    """Claim 상태 변경 요청"""
    status_from: str = "rejected"
    status_to: str = "hypothesis"


@router.post("/claims/reset", tags=["skills"])
def reset_claims_status(request: ClaimResetRequest):
    """Claim 상태 일괄 변경 (테스트용)"""
    db = get_db()
    result = db.table("skill_claim").update({
        "status": request.status_to,
        "verifier_note": None,
    }).eq("status", request.status_from).execute()

    return {"updated": len(result.data)}


@router.get("/persons/{person_id}/skills", response_model=list[SkillClaimResponse], tags=["skills"])
def get_person_skills(
    person_id: UUID,
    status: Optional[str] = None,
):
    """특정 직원의 스킬 목록 조회"""
    db = get_db()
    query = db.table("skill_claim").select("*").eq("person_id", str(person_id))
    if status:
        query = query.eq("status", status)
    result = query.order("confidence", desc=True).execute()
    return result.data


@router.get("/skills/{skill_key}/persons", response_model=list[dict], tags=["skills"])
def get_persons_by_skill(
    skill_key: str,
    status: str = "verified",
    limit: int = 20,
):
    """특정 스킬을 가진 직원 목록 조회"""
    db = get_db()
    claims = db.table("skill_claim").select(
        "*, person:person_id(*)"
    ).eq("skill_key", skill_key).eq("status", status).order(
        "confidence", desc=True
    ).limit(limit).execute()

    return [
        {
            "person_id": claim["person_id"],
            "display_name": claim.get("person", {}).get("display_name", ""),
            "confidence": float(claim.get("confidence", 0)),
            "skill_label": claim.get("skill_label", ""),
        }
        for claim in claims.data
    ]


# ============ Artifacts Endpoints ============

@router.get("/artifacts", response_model=list[ArtifactResponse], tags=["artifacts"])
def list_artifacts(
    source: Optional[str] = None,
    artifact_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
):
    """아티팩트 목록 조회"""
    db = get_db()
    query = db.table("artifact").select("*")
    if source:
        query = query.eq("source", source)
    if artifact_type:
        query = query.eq("artifact_type", artifact_type)
    result = query.order("occurred_at", desc=True).range(skip, skip + limit - 1).execute()
    return result.data


# ============ Batch Processing Endpoints ============

# 로그 저장용 (메모리)
batch_logs: list[dict] = []


def add_log(agent: str, level: str, message: str):
    """로그 추가"""
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "agent": agent,
        "level": level,
        "message": message,
    }
    batch_logs.append(log_entry)
    # 최대 500개 유지
    if len(batch_logs) > 500:
        batch_logs.pop(0)
    return log_entry


class BatchRunRequest(BaseModel):
    """배치 분석 요청"""
    excel_path: Optional[str] = None


class IngestionRequest(BaseModel):
    """Ingestion 요청"""
    excel_path: str


@router.get("/batch/logs", tags=["batch"])
async def get_batch_logs(limit: int = 100, agent: Optional[str] = None):
    """배치 분석 로그 조회"""
    logs = batch_logs[-limit:]
    if agent:
        logs = [log for log in logs if log["agent"] == agent]
    return logs


@router.delete("/batch/logs", tags=["batch"])
async def clear_batch_logs():
    """배치 분석 로그 초기화"""
    batch_logs.clear()
    return {"status": "cleared"}


@router.post("/batch/run", tags=["batch"])
async def trigger_batch_analysis(request: BatchRunRequest = BatchRunRequest()):
    """배치 분석 트리거 (전체 파이프라인 실행)"""
    from src.agents.orchestrator import OrchestratorAgent

    add_log("orchestrator", "info", "전체 파이프라인 시작")
    orchestrator = OrchestratorAgent()
    result = await orchestrator.run_batch_pipeline(excel_path=request.excel_path)
    add_log("orchestrator", "info", f"전체 파이프라인 완료: {result.get('status')}")
    return result


# ============ Individual Agent Endpoints ============

@router.post("/agents/ingestion/run", tags=["agents"])
async def run_ingestion_agent(request: IngestionRequest):
    """Ingestion Agent 개별 실행 - Excel 파일에서 데이터 수집"""
    from src.agents.ingestion import IngestionAgent

    add_log("ingestion", "info", f"Ingestion 시작: {request.excel_path}")

    try:
        db = get_db()
        agent = IngestionAgent(db)
        result = await agent.run(request.excel_path)

        if result.get("processed"):
            add_log("ingestion", "info", f"아티팩트 생성: {result.get('artifacts_created', 0)}개")
            add_log("ingestion", "info", f"엣지 생성: {result.get('edges_created', 0)}개")
            add_log("ingestion", "info", f"이벤트 생성: {result.get('events_created', 0)}개")
            add_log("ingestion", "success", "Ingestion 완료")
        else:
            for error in result.get("errors", []):
                add_log("ingestion", "error", error)
            add_log("ingestion", "error", "Ingestion 실패")

        return result

    except Exception as e:
        add_log("ingestion", "error", f"예외 발생: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/claim/run", tags=["agents"])
async def run_claim_agent():
    """Claim Agent 개별 실행 - 스킬 가설 생성"""
    from src.agents.claim import ClaimAgent

    add_log("claim", "info", "Claim Agent 시작")

    try:
        db = get_db()
        agent = ClaimAgent(db)
        result = await agent.run()

        add_log("claim", "info", f"처리된 인원: {result.get('persons_processed', 0)}명")
        add_log("claim", "info", f"생성된 가설: {result.get('claims_generated', 0)}개")
        add_log("claim", "success", "Claim Agent 완료")

        return result

    except Exception as e:
        add_log("claim", "error", f"예외 발생: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/verify/run", tags=["agents"])
async def run_verify_agent():
    """Verify Agent 개별 실행 - 가설 검증"""
    from src.agents.verify import VerifyAgent

    add_log("verify", "info", "Verify Agent 시작")

    try:
        db = get_db()
        agent = VerifyAgent(db)
        result = await agent.run()

        add_log("verify", "info", f"처리된 가설: {result.get('claims_processed', 0)}개")
        add_log("verify", "info", f"검증됨: {result.get('claims_verified', 0)}개")
        add_log("verify", "info", f"거부됨: {result.get('claims_rejected', 0)}개")
        add_log("verify", "success", "Verify Agent 완료")

        return result

    except Exception as e:
        add_log("verify", "error", f"예외 발생: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/agents/collaboration/run", tags=["agents"])
async def run_collaboration_agent():
    """Collaboration Agent 개별 실행 - 협업 관계 집계"""
    from src.agents.collaboration import CollaborationGraphAgent

    add_log("collaboration", "info", "Collaboration Agent 시작")

    try:
        db = get_db()
        agent = CollaborationGraphAgent(db)
        result = await agent.run()

        add_log("collaboration", "info", f"생성된 엣지: {result.get('edges_created', 0)}개")
        add_log("collaboration", "info", f"업데이트된 엣지: {result.get('edges_updated', 0)}개")
        add_log("collaboration", "success", "Collaboration Agent 완료")

        return result

    except Exception as e:
        add_log("collaboration", "error", f"예외 발생: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ Recommendation Endpoints ============

@router.post("/recommend", response_model=RecommendationResponse, tags=["recommend"])
async def get_recommendations(request: RecommendationRequest):
    """실시간 인재/팀 추천"""
    from src.agents.orchestrator import OrchestratorAgent

    db = get_db()
    orchestrator = OrchestratorAgent(db=db)
    result = await orchestrator.run_recommendation_pipeline(request)
    return result
