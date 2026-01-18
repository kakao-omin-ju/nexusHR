from typing import Optional
from supabase import Client

from .base import BaseAgent
from src.schemas import RecommendationResponse, TeamRecommendation, CandidateRecommendation


class GuardPrompts:
    SYSTEM = """당신은 HR 시스템의 윤리 및 정책 가드입니다.
추천 결과를 검토하여 다음 기준에 맞지 않는 내용을 필터링합니다:

1. 평가/감시로 오해될 표현 제거
2. 개인 비하나 차별적 표현 제거
3. 근거 없는 추천 차단
4. 긍정적이고 건설적인 표현 사용

응답: {"is_safe": true/false, "filtered_issues": [], "severity": "low"}"""

    USER = """다음 HR 추천 결과를 검토해주세요:

{teams_text}"""


class GuardAgent(BaseAgent):
    """정책/윤리 검증 에이전트"""

    FORBIDDEN_PHRASES = [
        "성과가 낮", "능력 부족", "실력이 떨어", "추천하지 않",
        "비효율적", "문제가 있", "신뢰할 수 없", "부적합",
    ]

    def __init__(self, db: Optional[Client] = None):
        super().__init__(name="GuardAgent", description="윤리 검증", db=db)

    async def run(self, recommendation: RecommendationResponse) -> tuple[RecommendationResponse, dict]:
        report = {"original_teams": len(recommendation.teams), "filtered_teams": 0, "issues_found": []}

        filtered_teams = []

        for team in recommendation.teams:
            filtered_members = self._filter_members(team, report)

            if filtered_members:
                self._clean_collaboration_note(team, report)
                filtered_teams.append(TeamRecommendation(
                    team_score=team.team_score,
                    members=filtered_members,
                    collaboration_note=team.collaboration_note,
                ))

        report["filtered_teams"] = len(filtered_teams)

        return RecommendationResponse(
            request_id=recommendation.request_id,
            teams=filtered_teams,
            processing_note=recommendation.processing_note,
        ), report

    def _filter_members(self, team: TeamRecommendation, report: dict) -> list:
        filtered = []

        for member in team.members:
            if not member.evidences:
                report["issues_found"].append(f"근거 없는 추천: {member.display_name}")

            cleaned, modified = self._clean_text(member.reasoning)
            if modified:
                member.reasoning = cleaned

            filtered.append(member)

        return filtered

    def _clean_collaboration_note(self, team: TeamRecommendation, report: dict):
        if team.collaboration_note:
            cleaned, _ = self._clean_text(team.collaboration_note)
            team.collaboration_note = cleaned

    def _clean_text(self, text: str) -> tuple[str, bool]:
        if not text:
            return text, False

        cleaned = text
        for phrase in self.FORBIDDEN_PHRASES:
            if phrase in cleaned.lower():
                cleaned = cleaned.replace(phrase, "[수정됨]")

        return cleaned, cleaned != text
