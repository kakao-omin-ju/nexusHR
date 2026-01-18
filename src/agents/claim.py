"""
ClaimAgent - OpenAI Agents SDK 기반 스킬 가설 생성 에이전트
"""
import json
from typing import Optional
from supabase import Client

from agents import Agent, Runner, function_tool

from .base import BaseAgent


# ============ 도구 함수 정의 ============

def create_claim_tools(db: Client):
    """ClaimAgent용 도구 함수 생성"""

    @function_tool
    def get_person_artifacts(person_id: str, limit: int = 30) -> str:
        """
        특정 직원의 업무 활동(PR, Jira 이슈 등)을 조회합니다.

        Args:
            person_id: 직원 ID
            limit: 최대 조회 수

        Returns:
            업무 활동 목록 (JSON 형식)
        """
        edges = db.table("edge_person_artifact").select(
            "edge_type, artifact:artifact_id(artifact_id, title, source, artifact_type, meta, occurred_at)"
        ).eq("person_id", person_id).limit(limit).execute()

        artifacts = []
        for edge in edges.data:
            artifact = edge.get("artifact", {})
            if artifact:
                artifacts.append({
                    "artifact_id": artifact.get("artifact_id"),
                    "title": artifact.get("title"),
                    "source": artifact.get("source"),
                    "artifact_type": artifact.get("artifact_type"),
                    "role": edge.get("edge_type"),
                    "occurred_at": artifact.get("occurred_at"),
                    "meta": artifact.get("meta", {}),
                })

        return json.dumps(artifacts, ensure_ascii=False)

    @function_tool
    def save_skill_claim(
        person_id: str,
        skill_key: str,
        skill_label: str,
        confidence: float,
        reasoning: str
    ) -> str:
        """
        추출한 스킬 가설을 데이터베이스에 저장합니다.

        Args:
            person_id: 직원 ID
            skill_key: 스킬 키 (소문자, 언더스코어)
            skill_label: 스킬 표시명
            confidence: 신뢰도 (0.0 ~ 1.0)
            reasoning: 추출 근거

        Returns:
            저장 결과
        """
        skill_key = skill_key.lower().replace(" ", "_")

        # 기존 확인
        existing = db.table("skill_claim").select("claim_id").eq(
            "person_id", person_id
        ).eq("skill_key", skill_key).execute()

        if existing.data:
            # 업데이트
            claim_id = existing.data[0]["claim_id"]
            db.table("skill_claim").update({
                "confidence": confidence,
                "verifier_note": reasoning,
            }).eq("claim_id", claim_id).execute()
            return json.dumps({"status": "updated", "claim_id": claim_id})
        else:
            # 새로 생성
            result = db.table("skill_claim").insert({
                "person_id": person_id,
                "skill_key": skill_key,
                "skill_label": skill_label,
                "status": "hypothesis",
                "confidence": confidence,
                "verifier_note": reasoning,
            }).execute()

            claim_id = result.data[0]["claim_id"] if result.data else None
            return json.dumps({"status": "created", "claim_id": claim_id})

    @function_tool
    def link_evidence(claim_id: str, artifact_id: str, strength: str) -> str:
        """
        스킬 가설에 근거 자료를 연결합니다.

        Args:
            claim_id: 스킬 가설 ID
            artifact_id: 근거 자료 ID
            strength: 증거 강도 ("direct" 또는 "indirect")

        Returns:
            연결 결과
        """
        try:
            db.table("claim_evidence").insert({
                "claim_id": claim_id,
                "artifact_id": artifact_id,
                "strength": strength,
            }).execute()
            return json.dumps({"status": "linked"})
        except Exception as e:
            return json.dumps({"status": "error", "message": str(e)})

    return [get_person_artifacts, save_skill_claim, link_evidence]


# ============ ClaimAgent 클래스 ============

CLAIM_INSTRUCTIONS = """당신은 소프트웨어 엔지니어의 기술 역량을 분석하는 전문가입니다.
주어진 업무 활동(PR, Jira 이슈, 코드 리뷰 등)을 분석하여 해당 개발자가 보유한 기술 스킬을 추출합니다.

## 작업 순서
1. get_person_artifacts()로 직원의 업무 활동을 조회합니다
2. 활동 내용을 분석하여 스킬을 추출합니다
3. 각 스킬에 대해 save_skill_claim()으로 저장합니다
4. link_evidence()로 근거 자료를 연결합니다

## 분석 원칙
1. 구체적인 기술 스킬만 추출 (예: "kafka", "redis", "payment_system")
2. artifact의 title, type, meta 정보를 종합 분석
3. 직접 구현(authored)과 리뷰(participated)를 구분하여 confidence 조정
   - authored: confidence 0.6~0.9
   - participated: confidence 0.3~0.6
4. 추측이 아닌 증거 기반으로만 판단

## 스킬 키 규칙
- 소문자, 언더스코어 사용 (예: "kafka", "spring_boot", "payment_system")
- 일반적인 기술 용어 사용

## 완료 후 응답 형식 (JSON)
{
  "person_id": "uuid",
  "skills_extracted": [
    {"skill_key": "kafka", "confidence": 0.8},
    ...
  ],
  "total_claims": 5
}
"""


class ClaimAgent(BaseAgent):
    """OpenAI Agents SDK 기반 스킬 가설 생성 에이전트"""

    BATCH_SIZE = 10

    def __init__(self, db: Client):
        super().__init__(
            name="ClaimAgent",
            instructions=CLAIM_INSTRUCTIONS,
            db=db
        )
        self._tools = create_claim_tools(db)

    def _create_agent(self) -> Agent:
        return Agent(
            name=self.name,
            instructions=self._instructions,
            tools=self._tools,
            model="gpt-4o",
        )

    async def run(self, person_ids: Optional[list[str]] = None) -> dict:
        """스킬 가설 생성 실행"""
        results = {"persons_processed": 0, "claims_generated": 0, "errors": []}

        # 대상 조회
        query = self.db.table("person").select("person_id, display_name").eq("is_active", True)
        if person_ids:
            query = query.in_("person_id", person_ids)

        persons = query.limit(100).execute()

        # 각 person에 대해 에이전트 실행
        for person in persons.data:
            try:
                prompt = f"""직원 {person['display_name']} (ID: {person['person_id']})의 업무 활동을 분석하여 스킬을 추출하고 저장해주세요.

1. 먼저 get_person_artifacts()로 업무 활동을 조회하세요
2. 활동 내용을 분석하여 스킬을 파악하세요
3. 각 스킬에 대해 save_skill_claim()으로 저장하세요
4. 연관된 artifact에 대해 link_evidence()로 근거를 연결하세요

모든 작업 완료 후 JSON으로 결과를 보고해주세요."""

                result = await Runner.run(self.agent, prompt)
                output = result.final_output

                # 결과 파싱
                try:
                    if "```json" in output:
                        output = output.split("```json")[1].split("```")[0]
                    data = json.loads(output)
                    results["claims_generated"] += data.get("total_claims", 0)
                except:
                    pass

                results["persons_processed"] += 1

            except Exception as e:
                results["errors"].append({"person_id": person["person_id"], "error": str(e)})

        return results
