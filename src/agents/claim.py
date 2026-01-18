from typing import Optional
from supabase import Client

from .base import BaseAgent
from .llm_utils import Prompts, build_context_prompt, create_claim_fallback


class ClaimAgent(BaseAgent):
    """스킬 가설 생성 에이전트 (배치 처리)"""

    BATCH_SIZE = 20  # 한 번에 처리할 person 수

    def __init__(self, db: Client):
        super().__init__(name="ClaimAgent", description="스킬 가설 생성", db=db)

    async def run(self, person_ids: Optional[list[str]] = None) -> dict:
        results = {"persons_processed": 0, "claims_generated": 0, "llm_calls": 0}

        # 대상 조회
        query = self.db.table("person").select("*").eq("is_active", True)
        if person_ids:
            query = query.in_("person_id", person_ids)

        persons = query.limit(500).execute()

        # 배치로 나눠서 처리
        for i in range(0, len(persons.data), self.BATCH_SIZE):
            batch = persons.data[i:i + self.BATCH_SIZE]
            await self._process_batch(batch, results)

        return results

    async def _process_batch(self, persons: list, results: dict):
        """여러 person을 한 번에 처리"""
        # 각 person의 artifact 정보 수집
        batch_data = []

        for person in persons:
            edges = self.db.table("edge_person_artifact").select(
                "artifact_id, edge_type"
            ).eq("person_id", person["person_id"]).limit(30).execute()

            if not edges.data:
                continue

            artifact_ids = [e["artifact_id"] for e in edges.data]
            artifacts = self.db.table("artifact").select("*").in_(
                "artifact_id", artifact_ids
            ).execute()

            # edge_type 매핑 (artifact_id -> edge_type)
            edge_type_map = {e["artifact_id"]: e["edge_type"] for e in edges.data}

            if artifacts.data:
                batch_data.append({
                    "person": person,
                    "artifacts": artifacts.data,
                    "edge_type_map": edge_type_map,
                })

        if not batch_data:
            return

        # 배치 LLM 호출
        skills_by_person = self._extract_skills_batch(batch_data)
        results["llm_calls"] += 1

        # 결과 저장
        for person_data in batch_data:
            person = person_data["person"]
            person_id = person["person_id"]
            skills = skills_by_person.get(person_id, [])

            if skills:
                results["persons_processed"] += 1
                for skill in skills:
                    self._save_skill_claim(person_data, skill, results)

    def _extract_skills_batch(self, batch_data: list) -> dict:
        """여러 person의 스킬을 한 번에 추출"""
        # 프롬프트 구성
        persons_info = []
        for data in batch_data:
            person = data["person"]
            artifacts = data["artifacts"]

            artifact_titles = [a.get("title", "")[:50] for a in artifacts[:5]]
            persons_info.append({
                "person_id": person["person_id"],
                "name": person["display_name"],
                "artifacts": artifact_titles,
            })

        user_prompt = f"""다음 직원들의 artifact를 분석하여 각 직원의 스킬을 추출해주세요.

{build_context_prompt(persons_info)}

각 직원별로 스킬을 추출하고, 다음 JSON 형식으로 응답하세요:
{{
  "results": [
    {{
      "person_id": "...",
      "skills": [
        {{"skill_key": "python", "skill_label": "Python", "confidence": 0.8}},
        ...
      ]
    }},
    ...
  ]
}}"""

        # Fallback 생성 (모든 artifact에서 스킬 추출)
        all_artifacts = []
        for data in batch_data:
            all_artifacts.extend(data["artifacts"])

        fallback_skills = create_claim_fallback(all_artifacts)

        # Fallback을 person별로 분배
        fallback = {"results": []}
        for data in batch_data:
            person_fallback = create_claim_fallback(data["artifacts"])
            fallback["results"].append({
                "person_id": data["person"]["person_id"],
                "skills": person_fallback.get("skills", []),
            })

        result, _ = self.call_llm_safe(Prompts.CLAIM_SYSTEM, user_prompt, fallback)

        # 결과를 person_id별 dict로 변환
        skills_by_person = {}
        for item in result.get("results", []):
            person_id = item.get("person_id")
            if person_id:
                skills_by_person[person_id] = item.get("skills", [])

        return skills_by_person

    def _save_skill_claim(self, person_data: dict, skill: dict, results: dict):
        try:
            person = person_data["person"]
            artifacts = person_data.get("artifacts", [])
            edge_type_map = person_data.get("edge_type_map", {})

            skill_key = skill.get("skill_key", "").lower().replace(" ", "_")
            if not skill_key:
                return

            claim_id = None

            # artifact들의 시간 정보에서 first_seen_at, last_seen_at 계산
            occurred_dates = [
                a.get("occurred_at") for a in artifacts
                if a.get("occurred_at")
            ]
            first_seen_at = min(occurred_dates) if occurred_dates else None
            last_seen_at = max(occurred_dates) if occurred_dates else None

            # 기존 확인
            existing = self.db.table("skill_claim").select("*").eq(
                "person_id", person["person_id"]
            ).eq("skill_key", skill_key).execute()

            if existing.data:
                # 업데이트 (last_seen_at 갱신)
                claim_id = existing.data[0]["claim_id"]
                update_data = {
                    "confidence": max(existing.data[0].get("confidence", 0), skill.get("confidence", 0.5)),
                    "updated_at": "now()",
                }
                # last_seen_at은 더 최근 값으로 갱신
                if last_seen_at:
                    existing_last = existing.data[0].get("last_seen_at")
                    if not existing_last or last_seen_at > existing_last:
                        update_data["last_seen_at"] = last_seen_at

                self.db.table("skill_claim").update(update_data).eq("claim_id", claim_id).execute()
            else:
                # 새로 생성 (first_seen_at, last_seen_at 포함)
                insert_data = {
                    "person_id": person["person_id"],
                    "skill_key": skill_key,
                    "skill_label": skill.get("skill_label", skill_key.replace("_", " ").title()),
                    "status": "hypothesis",
                    "confidence": skill.get("confidence", 0.5),
                }
                if first_seen_at:
                    insert_data["first_seen_at"] = first_seen_at
                if last_seen_at:
                    insert_data["last_seen_at"] = last_seen_at

                insert_result = self.db.table("skill_claim").insert(insert_data).execute()
                results["claims_generated"] += 1

                if insert_result.data:
                    claim_id = insert_result.data[0]["claim_id"]

            # claim_evidence 생성
            if claim_id and artifacts:
                self._create_claim_evidence(claim_id, skill_key, artifacts, edge_type_map)

        except Exception as e:
            print(f"Claim 저장 오류: {e}")

    def _create_claim_evidence(self, claim_id: str, skill_key: str, artifacts: list, edge_type_map: dict):
        """claim_evidence 테이블에 근거 artifact 연결"""
        try:
            # 스킬과 관련된 artifact 필터링 (title에 스킬 키워드 포함)
            skill_keywords = skill_key.replace("_", " ").lower().split()
            relevant_artifacts = []

            for artifact in artifacts:
                title = (artifact.get("title") or "").lower()
                artifact_type = (artifact.get("artifact_type") or "").lower()

                # 스킬 키워드가 title에 포함되거나, artifact_type이 관련된 경우
                is_relevant = any(kw in title for kw in skill_keywords)

                # PR, commit은 코딩 관련 스킬과 연결
                if artifact_type in ["pr", "commit"] and skill_key in [
                    "python", "javascript", "typescript", "java", "go", "rust",
                    "react", "vue", "angular", "django", "fastapi", "spring",
                    "git", "github", "code_review", "testing"
                ]:
                    is_relevant = True

                # Jira issue는 project management, agile 관련 스킬과 연결
                if artifact_type == "jira_issue" and skill_key in [
                    "project_management", "agile", "scrum", "jira", "planning"
                ]:
                    is_relevant = True

                if is_relevant:
                    relevant_artifacts.append(artifact)

            # 관련 artifact가 없으면 상위 3개를 기본 evidence로 사용
            if not relevant_artifacts:
                relevant_artifacts = artifacts[:3]

            # claim_evidence 생성 (최대 5개)
            evidence_records = []
            for artifact in relevant_artifacts[:5]:
                artifact_id = artifact.get("artifact_id")
                if not artifact_id:
                    continue

                # edge_type에 따른 strength 결정
                edge_type = edge_type_map.get(artifact_id, "participated")
                strength = "direct" if edge_type == "authored" else "indirect"

                evidence_records.append({
                    "claim_id": claim_id,
                    "artifact_id": artifact_id,
                    "strength": strength,
                    "note": f"From {artifact.get('artifact_type', 'artifact')}: {artifact.get('title', '')[:50]}",
                })

            if evidence_records:
                # 기존 evidence 삭제 후 새로 생성 (upsert 대신 replace)
                self.db.table("claim_evidence").delete().eq("claim_id", claim_id).execute()
                self.db.table("claim_evidence").insert(evidence_records).execute()

        except Exception as e:
            print(f"Evidence 저장 오류: {e}")
