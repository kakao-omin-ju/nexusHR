"""에이전트 테스트"""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from uuid import uuid4

from src.agents.claim import ClaimAgent
from src.agents.verify import VerifyAgent
from src.agents.collaboration import CollaborationGraphAgent
from src.agents.recruiter import RecruiterAgent
from src.agents.guard import GuardAgent
from src.schemas import RecommendationRequest, RecommendationResponse, TeamRecommendation, CandidateRecommendation, EvidenceInfo


class TestClaimAgent:
    """ClaimAgent 테스트"""

    def test_extract_skills_from_meta(self):
        """메타데이터에서 스킬 추출 테스트"""
        db = MagicMock()
        agent = ClaimAgent(db)

        # Mock edges with artifacts
        mock_artifact = MagicMock()
        mock_artifact.meta = {"skills": ["kafka", "redis"]}

        mock_edge = MagicMock()
        mock_edge.edge_type = "authored"

        edges = [(mock_edge, mock_artifact)]

        result = agent._extract_skills_from_meta(edges)

        assert "skills" in result
        assert len(result["skills"]) == 2
        skill_keys = [s["skill_key"] for s in result["skills"]]
        assert "kafka" in skill_keys
        assert "redis" in skill_keys


class TestVerifyAgent:
    """VerifyAgent 테스트"""

    def test_rule_based_verify_with_direct_evidence(self):
        """직접 증거가 있을 때 검증 테스트"""
        db = MagicMock()
        agent = VerifyAgent(db)

        direct_artifacts = [
            {"title": "PR 1", "type": "pr"},
            {"title": "PR 2", "type": "pr"},
        ]
        indirect_artifacts = []

        result = agent._rule_based_verify(direct_artifacts, indirect_artifacts, 0.5)

        assert result["verdict"] == "verified"
        assert result["adjusted_confidence"] >= 0.7

    def test_rule_based_verify_insufficient_evidence(self):
        """증거 부족 시 검증 테스트"""
        db = MagicMock()
        agent = VerifyAgent(db)

        direct_artifacts = []
        indirect_artifacts = [{"title": "Review 1", "type": "review"}]

        result = agent._rule_based_verify(direct_artifacts, indirect_artifacts, 0.5)

        assert result["verdict"] == "rejected"
        assert result["adjusted_confidence"] < 0.3


class TestCollaborationGraphAgent:
    """CollaborationGraphAgent 테스트"""

    def test_calculate_collaboration_weight(self):
        """협업 가중치 계산 테스트"""
        db = MagicMock()
        agent = CollaborationGraphAgent(db)

        # author-reviewer 관계
        weight1 = agent._calculate_collaboration_weight("authored", "reviewed")
        assert weight1 == 1.0

        # reviewer-reviewer 관계
        weight2 = agent._calculate_collaboration_weight("reviewed", "reviewed")
        assert weight2 == 0.5

        # 기타 관계
        weight3 = agent._calculate_collaboration_weight("authored", "authored")
        assert weight3 == 0.3


class TestGuardAgent:
    """GuardAgent 테스트"""

    def test_clean_text_removes_forbidden_phrases(self):
        """금지 표현 제거 테스트"""
        agent = GuardAgent()

        text = "이 개발자는 성과가 낮은 편입니다."
        cleaned, was_modified = agent._clean_text(text)

        assert was_modified
        assert "성과가 낮" not in cleaned

    def test_clean_text_preserves_safe_text(self):
        """안전한 텍스트 보존 테스트"""
        agent = GuardAgent()

        text = "이 개발자는 Kafka 분야의 전문가입니다."
        cleaned, was_modified = agent._clean_text(text)

        assert not was_modified
        assert cleaned == text

    @pytest.mark.asyncio
    async def test_validate_no_evidence_no_recommendation(self):
        """노-에비던스 노-추천 검증 테스트"""
        agent = GuardAgent()

        # 근거가 있는 추천
        recommendation_with_evidence = RecommendationResponse(
            request_id=uuid4(),
            teams=[
                TeamRecommendation(
                    team_score=0.8,
                    members=[
                        CandidateRecommendation(
                            person_id=uuid4(),
                            display_name="Test User",
                            match_score=0.8,
                            matched_skills=["python"],
                            evidences=[
                                EvidenceInfo(
                                    artifact_id=uuid4(),
                                    artifact_type="pr",
                                    title="Test PR",
                                    strength="direct",
                                )
                            ],
                            reasoning="Test reasoning",
                        )
                    ],
                )
            ],
        )

        result = await agent.validate_no_evidence_no_recommendation(recommendation_with_evidence)
        assert result is True

        # 근거가 없는 추천
        recommendation_without_evidence = RecommendationResponse(
            request_id=uuid4(),
            teams=[
                TeamRecommendation(
                    team_score=0.8,
                    members=[
                        CandidateRecommendation(
                            person_id=uuid4(),
                            display_name="Test User",
                            match_score=0.8,
                            matched_skills=["python"],
                            evidences=[],  # 근거 없음
                            reasoning="Test reasoning",
                        )
                    ],
                )
            ],
        )

        result = await agent.validate_no_evidence_no_recommendation(recommendation_without_evidence)
        assert result is False


class TestRecruiterAgent:
    """RecruiterAgent 테스트"""

    def test_generate_reasoning(self):
        """추천 이유 생성 테스트"""
        db = MagicMock()
        agent = RecruiterAgent(db)

        candidate = {
            "matched_skills": ["kafka", "redis", "python"],
            "total_confidence": 2.5,
        }
        required_skills = ["kafka", "redis", "python", "docker"]

        reasoning = agent._generate_reasoning(candidate, required_skills)

        assert len(reasoning) > 0
        assert "%" in reasoning  # 커버리지 퍼센트 포함


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
