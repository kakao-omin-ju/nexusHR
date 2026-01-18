"""
OrchestratorAgent - 워크플로우 제어 에이전트
"""
from typing import Optional
from uuid import uuid4

from agents import Agent

from .base import BaseAgent
from .ingestion import IngestionAgent
from .claim import ClaimAgent
from .verify import VerifyAgent
from .collaboration import CollaborationGraphAgent
from .recruiter import RecruiterAgent
from .guard import GuardAgent

from src.db import get_db
from src.schemas import RecommendationRequest, RecommendationResponse


class OrchestratorAgent(BaseAgent):
    """워크플로우 제어 에이전트 - 다른 에이전트들을 조정"""

    def __init__(self, db=None):
        self.db = db or get_db()
        super().__init__(
            name="OrchestratorAgent",
            instructions="워크플로우를 제어하고 다른 에이전트들을 조정합니다.",
            db=self.db
        )

        # 서브 에이전트
        self.ingestion_agent = IngestionAgent(self.db)
        self.claim_agent = ClaimAgent(self.db)
        self.verify_agent = VerifyAgent(self.db)
        self.collaboration_agent = CollaborationGraphAgent(self.db)
        self.recruiter_agent = RecruiterAgent(self.db)
        self.guard_agent = GuardAgent(self.db)

    def _create_agent(self) -> Agent:
        """Orchestrator는 직접 LLM을 사용하지 않음"""
        return Agent(
            name=self.name,
            instructions=self._instructions,
            model="gpt-4o",
        )

    async def run(self, excel_path: Optional[str] = None, *args, **kwargs):
        return await self.run_batch_pipeline(excel_path=excel_path)

    async def run_batch_pipeline(self, excel_path: Optional[str] = None) -> dict:
        """배치 파이프라인: Ingestion → Claim → Verify → Collaboration"""
        pipeline_id = str(uuid4())[:8]
        results = {"pipeline_id": pipeline_id, "status": "running", "stages": {}}

        try:
            # Stage 1: Ingestion
            if excel_path:
                ingestion_result = await self.ingestion_agent.run(excel_path)
                results["stages"]["ingestion"] = ingestion_result
                if not ingestion_result.get("processed"):
                    results["status"] = "failed"
                    return results

            # Stage 2: Claim
            claim_result = await self.claim_agent.run()
            results["stages"]["claim"] = claim_result

            # Stage 3: Verify
            verify_result = await self.verify_agent.run()
            results["stages"]["verify"] = verify_result

            # Stage 4: Collaboration
            collab_result = await self.collaboration_agent.run()
            results["stages"]["collaboration"] = collab_result

            results["status"] = "completed"

        except Exception as e:
            results["status"] = "failed"
            results["error"] = str(e)

        return results

    async def run_recommendation_pipeline(self, request: RecommendationRequest) -> RecommendationResponse:
        """추천 파이프라인: Recruiter → Verify 재검증 → Guard"""
        # 1. Recruiter Agent: 팀 조합 생성
        recommendation = await self.recruiter_agent.run(request)

        # 2. Verify 재검증: 추천된 멤버들의 claim 신뢰성 확인
        recommendation = await self._verify_recommendation(recommendation)

        # 3. Guard Agent: 정책/윤리 검증
        filtered, _ = await self.guard_agent.run(recommendation)
        return filtered

    async def _verify_recommendation(self, recommendation: RecommendationResponse) -> RecommendationResponse:
        """추천 결과의 claim 신뢰성 재검증"""
        for team in recommendation.teams:
            for member in team.members:
                # 멤버의 matched_skills가 여전히 verified 상태인지 확인
                verified_skills = []
                for skill in member.matched_skills:
                    skill_key = skill.lower().replace(" ", "_")
                    claim = self.db.table("skill_claim").select(
                        "status, confidence"
                    ).eq("person_id", str(member.person_id)).eq(
                        "skill_key", skill_key
                    ).execute()

                    if claim.data and claim.data[0].get("status") in ["verified", "downgraded"]:
                        verified_skills.append(skill)

                # verified 스킬만 유지
                if verified_skills:
                    member.matched_skills = verified_skills
                else:
                    # 검증된 스킬이 없으면 점수 하향
                    member.match_score *= 0.5
                    member.reasoning = f"[재검증 필요] {member.reasoning}"

        return recommendation
