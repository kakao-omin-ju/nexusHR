from typing import Optional
from supabase import Client

from .base import BaseAgent
from .llm_utils import Prompts, build_context_prompt, create_verify_fallback


class VerifyAgent(BaseAgent):
    """스킬 가설 검증 에이전트 (배치 처리)"""

    BATCH_SIZE = 20  # 한 번에 처리할 claim 수

    def __init__(self, db: Client):
        super().__init__(name="VerifyAgent", description="가설 검증", db=db)

    async def run(self, claim_ids: Optional[list[str]] = None) -> dict:
        results = {
            "claims_processed": 0,
            "claims_verified": 0,
            "claims_downgraded": 0,
            "claims_rejected": 0,
            "llm_calls": 0,
        }

        # hypothesis 상태인 claims 조회
        query = self.db.table("skill_claim").select("*").eq("status", "hypothesis")
        if claim_ids:
            query = query.in_("claim_id", claim_ids)

        claims = query.limit(500).execute()

        # 배치로 나눠서 처리
        for i in range(0, len(claims.data), self.BATCH_SIZE):
            batch = claims.data[i:i + self.BATCH_SIZE]
            await self._process_batch(batch, results)

        return results

    async def _process_batch(self, claims: list, results: dict):
        """여러 claim을 한 번에 처리"""
        batch_data = []

        for claim in claims:
            # person의 artifact 조회 (실제 근거)
            edges = self.db.table("edge_person_artifact").select(
                "edge_type, artifact:artifact_id(artifact_id, title, artifact_type, source)"
            ).eq("person_id", claim["person_id"]).limit(20).execute()

            artifacts = []
            direct_count = 0
            indirect_count = 0

            for edge in edges.data:
                artifact = edge.get("artifact", {})
                if artifact:
                    edge_type = edge.get("edge_type", "")
                    # authored = direct evidence, reviewed = indirect
                    if edge_type == "authored":
                        direct_count += 1
                    else:
                        indirect_count += 1
                    artifacts.append({
                        "title": artifact.get("title", "")[:100],
                        "type": artifact.get("artifact_type", ""),
                        "source": artifact.get("source", ""),
                        "role": edge_type,
                    })

            batch_data.append({
                "claim": claim,
                "artifacts": artifacts[:10],  # 최대 10개
                "direct_count": direct_count,
                "indirect_count": indirect_count,
            })

        if not batch_data:
            return

        # 배치 LLM 호출
        verdicts = self._verify_batch(batch_data)
        results["llm_calls"] += 1

        # 결과 적용
        for data in batch_data:
            claim = data["claim"]
            verdict_data = verdicts.get(claim["claim_id"], {})

            verdict = verdict_data.get("verdict", "downgraded")
            new_confidence = verdict_data.get("adjusted_confidence", claim.get("confidence", 0.5))

            self.db.table("skill_claim").update({
                "status": verdict,
                "confidence": new_confidence,
                "verifier_note": verdict_data.get("reasoning", "")[:500],
            }).eq("claim_id", claim["claim_id"]).execute()

            results["claims_processed"] += 1
            if verdict == "verified":
                results["claims_verified"] += 1
            elif verdict == "downgraded":
                results["claims_downgraded"] += 1
            else:
                results["claims_rejected"] += 1

    def _verify_batch(self, batch_data: list) -> dict:
        """여러 claim을 한 번에 검증"""
        claims_info = []
        for data in batch_data:
            claim = data["claim"]
            claims_info.append({
                "claim_id": claim["claim_id"],
                "skill_key": claim["skill_key"],
                "skill_label": claim.get("skill_label", ""),
                "original_confidence": claim.get("confidence", 0.5),
                "direct_evidences": data["direct_count"],
                "indirect_evidences": data["indirect_count"],
                "sample_artifacts": data["artifacts"][:5],
            })

        user_prompt = f"""다음 스킬 가설들을 검증해주세요.

{build_context_prompt(claims_info)}

각 가설에 대해 검증하고 다음 JSON 형식으로 응답하세요:
{{
  "results": [
    {{
      "claim_id": "...",
      "verdict": "verified" | "downgraded" | "rejected",
      "adjusted_confidence": 0.0-1.0,
      "reasoning": "판정 근거"
    }},
    ...
  ]
}}"""

        # Fallback 생성
        fallback = {"results": []}
        for data in batch_data:
            claim = data["claim"]
            fb = create_verify_fallback(
                data["direct_count"],
                data["indirect_count"],
                claim.get("confidence", 0.5)
            )
            fb["claim_id"] = claim["claim_id"]
            fallback["results"].append(fb)

        result, _ = self.call_llm_safe(Prompts.VERIFY_SYSTEM, user_prompt, fallback)

        # 결과를 claim_id별 dict로 변환
        verdicts = {}
        for item in result.get("results", []):
            claim_id = item.get("claim_id")
            if claim_id:
                verdicts[claim_id] = item

        return verdicts

    async def verify_single(self, claim_id: str) -> dict:
        """단건 검증 (테스트용) - 상세 정보 반환"""
        claim = self.db.table("skill_claim").select("*").eq(
            "claim_id", claim_id
        ).execute()

        if not claim.data:
            return {"error": "Claim not found"}

        claim = claim.data[0]

        # artifact 조회
        edges = self.db.table("edge_person_artifact").select(
            "edge_type, artifact:artifact_id(artifact_id, title, artifact_type, source, url)"
        ).eq("person_id", claim["person_id"]).limit(20).execute()

        artifacts = []
        direct_count = 0
        indirect_count = 0

        for edge in edges.data:
            artifact = edge.get("artifact", {})
            if artifact:
                edge_type = edge.get("edge_type", "")
                if edge_type == "authored":
                    direct_count += 1
                else:
                    indirect_count += 1
                artifacts.append({
                    "title": artifact.get("title", ""),
                    "type": artifact.get("artifact_type", ""),
                    "source": artifact.get("source", ""),
                    "url": artifact.get("url", ""),
                    "role": edge_type,
                })

        # LLM 프롬프트 구성
        context = {
            "claim_id": claim["claim_id"],
            "skill_key": claim["skill_key"],
            "skill_label": claim.get("skill_label", ""),
            "original_confidence": claim.get("confidence", 0.5),
            "direct_evidences": direct_count,
            "indirect_evidences": indirect_count,
            "sample_artifacts": artifacts[:10],
        }

        user_prompt = f"""다음 스킬 가설을 검증해주세요.

{build_context_prompt(context)}

검증 기준에 따라 판정하고 다음 JSON 형식으로 응답하세요:
{{
  "verdict": "verified" | "downgraded" | "rejected",
  "adjusted_confidence": 0.0-1.0,
  "reasoning": "판정 근거 상세 설명"
}}"""

        fallback = create_verify_fallback(direct_count, indirect_count, claim.get("confidence", 0.5))

        verdict_data, llm_success = self.call_llm_safe(Prompts.VERIFY_SYSTEM, user_prompt, fallback)

        # 결과 적용 (DB 업데이트)
        verdict = verdict_data.get("verdict", "downgraded")
        new_confidence = verdict_data.get("adjusted_confidence", claim.get("confidence", 0.5))

        self.db.table("skill_claim").update({
            "status": verdict,
            "confidence": new_confidence,
            "verifier_note": verdict_data.get("reasoning", "")[:500],
        }).eq("claim_id", claim["claim_id"]).execute()

        return {
            "claim": claim,
            "artifacts_found": len(artifacts),
            "direct_count": direct_count,
            "indirect_count": indirect_count,
            "prompt_sent": user_prompt,
            "llm_success": llm_success,
            "verdict": verdict_data,
        }
