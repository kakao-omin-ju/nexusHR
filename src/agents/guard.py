"""
GuardAgent - 정책/윤리 검증 에이전트
"""
from typing import Optional
from supabase import Client

from agents import Agent

from .base import BaseAgent
from src.schemas import RecommendationResponse, TeamRecommendation


class GuardAgent(BaseAgent):
    """정책/윤리 검증 에이전트 (규칙 기반, LLM 미사용)"""

    FORBIDDEN_PHRASES = [
        "성과가 낮", "능력 부족", "실력이 떨어", "추천하지 않",
        "비효율적", "문제가 있", "신뢰할 수 없", "부적합",
    ]

    def __init__(self, db: Optional[Client] = None):
        super().__init__(
            name="GuardAgent",
            instructions="HR 추천 결과를 검토하여 윤리적 문제를 필터링합니다.",
            db=db
        )

    def _create_agent(self) -> Agent:
        """GuardAgent는 규칙 기반이므로 LLM 미사용"""
        return Agent(
            name=self.name,
            instructions=self._instructions,
            model="gpt-4o",
        )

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
