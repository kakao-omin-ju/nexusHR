"""
RecruiterAgent - OpenAI Agents SDK 기반 팀 추천 에이전트
"""
import json
from uuid import uuid4
from typing import Optional
from supabase import Client

from agents import Agent, Runner, function_tool

from .base import BaseAgent
from src.schemas import (
    RecommendationRequest, RecommendationResponse,
    TeamRecommendation, CandidateRecommendation, EvidenceInfo
)


# ============ 도구 함수 정의 ============

def create_recruiter_tools(db: Client):
    """RecruiterAgent용 도구 함수 생성 (DB 클로저)"""

    @function_tool
    def search_candidates_by_skill(skill: str, limit: int = 20) -> str:
        """
        특정 스킬을 보유한 후보자를 검색합니다.

        Args:
            skill: 검색할 스킬 키 (예: "kafka", "python", "redis")
            limit: 최대 검색 결과 수

        Returns:
            후보자 목록 (JSON 형식)
        """
        skill_lower = skill.lower().replace(" ", "_")

        claims = db.table("skill_claim").select(
            "skill_key, confidence, person:person_id(person_id, display_name, role_title, org_unit)"
        ).ilike("skill_key", f"%{skill_lower}%").in_(
            "status", ["verified", "downgraded"]
        ).limit(limit).execute()

        candidates = []
        for claim in claims.data:
            person = claim.get("person", {})
            if person and person.get("person_id"):
                candidates.append({
                    "person_id": person["person_id"],
                    "display_name": person.get("display_name"),
                    "role_title": person.get("role_title"),
                    "skill": claim["skill_key"],
                    "confidence": claim.get("confidence", 0.5),
                })

        return json.dumps(candidates, ensure_ascii=False)

    @function_tool
    def get_available_skills(limit: int = 50) -> str:
        """
        데이터베이스에서 사용 가능한 스킬 목록을 조회합니다.

        Args:
            limit: 최대 스킬 수

        Returns:
            스킬 키 목록 (JSON 형식)
        """
        claims = db.table("skill_claim").select("skill_key").in_(
            "status", ["verified", "downgraded"]
        ).limit(200).execute()

        skills = list(set(c["skill_key"] for c in claims.data))
        return json.dumps(skills[:limit], ensure_ascii=False)

    @function_tool
    def get_collaboration_history(person_ids: list[str]) -> str:
        """
        후보자들 간의 협업 이력을 조회합니다.

        Args:
            person_ids: 후보자 ID 목록

        Returns:
            협업 관계 정보 (JSON 형식)
        """
        if not person_ids or len(person_ids) < 2:
            return json.dumps([])

        edges = db.table("edge_person_person").select(
            "src_person_id, dst_person_id, weight, interactions"
        ).in_("src_person_id", person_ids).in_("dst_person_id", person_ids).execute()

        collaborations = []
        for edge in edges.data:
            collaborations.append({
                "person1": edge["src_person_id"],
                "person2": edge["dst_person_id"],
                "weight": edge.get("weight", 0),
                "interactions": edge.get("interactions", 0),
            })

        return json.dumps(collaborations, ensure_ascii=False)

    @function_tool
    def get_candidate_evidence(person_id: str, skill: str) -> str:
        """
        특정 후보자의 스킬에 대한 근거 자료를 조회합니다.

        Args:
            person_id: 후보자 ID
            skill: 스킬 키

        Returns:
            근거 자료 목록 (JSON 형식)
        """
        skill_key = skill.lower().replace(" ", "_")

        # claim 조회
        claims = db.table("skill_claim").select("claim_id").eq(
            "person_id", person_id
        ).ilike("skill_key", f"%{skill_key}%").limit(1).execute()

        if not claims.data:
            return json.dumps([])

        claim_id = claims.data[0]["claim_id"]

        # evidence 조회
        evidences = db.table("claim_evidence").select(
            "strength, artifact:artifact_id(artifact_id, title, url, artifact_type)"
        ).eq("claim_id", claim_id).limit(5).execute()

        result = []
        for ev in evidences.data:
            artifact = ev.get("artifact") or {}
            result.append({
                "title": artifact.get("title", "")[:80],
                "url": artifact.get("url"),
                "type": artifact.get("artifact_type"),
                "strength": ev.get("strength", "indirect"),
            })

        return json.dumps(result, ensure_ascii=False)

    return [
        search_candidates_by_skill,
        get_available_skills,
        get_collaboration_history,
        get_candidate_evidence,
    ]


# ============ RecruiterAgent 클래스 ============

RECRUITER_INSTRUCTIONS = """당신은 소프트웨어 개발 팀 구성 전문가입니다.
프로젝트 요구사항을 분석하고, 데이터베이스에서 가장 적합한 팀 조합을 추천합니다.

## 작업 순서
1. 먼저 get_available_skills()로 사용 가능한 스킬 목록을 확인합니다
2. 프로젝트 요구사항을 분석하여 필요한 스킬을 파악합니다
3. search_candidates_by_skill()로 각 스킬별 후보자를 검색합니다
4. get_collaboration_history()로 후보자들 간의 협업 이력을 확인합니다
5. get_candidate_evidence()로 각 후보자의 근거 자료를 수집합니다
6. 최적의 팀을 구성하여 JSON 형식으로 응답합니다

## 추천 원칙
- 검증된(verified) 스킬 보유자 우선
- 필수 스킬 커버리지 확보
- 팀원 간 협업 이력이 있는 조합 선호
- 각 추천에 대한 근거 명시

## 최종 응답 형식 (반드시 JSON)
{
  "analysis": "요구사항 분석 요약",
  "teams": [
    {
      "team_score": 0.85,
      "collaboration_note": "협업 이력 설명 (있을 경우)",
      "members": [
        {
          "person_id": "uuid",
          "display_name": "이름",
          "role_title": "직책",
          "match_score": 0.9,
          "matched_skills": ["kafka", "redis"],
          "reasoning": "추천 이유",
          "evidences": [
            {"title": "PR 제목", "url": "...", "strength": "direct"}
          ]
        }
      ]
    }
  ]
}
"""


class RecruiterAgent(BaseAgent):
    """OpenAI Agents SDK 기반 팀 추천 에이전트"""

    def __init__(self, db: Client):
        super().__init__(
            name="RecruiterAgent",
            instructions=RECRUITER_INSTRUCTIONS,
            db=db
        )
        self._tools = create_recruiter_tools(db)

    def _create_agent(self) -> Agent:
        return Agent(
            name=self.name,
            instructions=self._instructions,
            tools=self._tools,
            model="gpt-4o",
        )

    async def run(self, request: RecommendationRequest) -> RecommendationResponse:
        """팀 추천 실행"""
        # 프롬프트 구성
        prompt = f"""다음 프로젝트에 적합한 팀을 추천해주세요:

프로젝트 설명: {request.project_description}
명시된 필요 스킬: {", ".join(request.required_skills) if request.required_skills else "없음"}
필요 인원: {request.team_size}명
협업 이력 우선: {"예" if request.prefer_collaboration else "아니오"}

도구를 사용하여 후보자를 검색하고 최적의 팀을 구성해주세요.
반드시 JSON 형식으로 응답해주세요."""

        # 에이전트 실행
        result = await Runner.run(self.agent, prompt)
        output = result.final_output

        # JSON 파싱
        try:
            # JSON 블록 추출
            if "```json" in output:
                output = output.split("```json")[1].split("```")[0]
            elif "```" in output:
                output = output.split("```")[1].split("```")[0]

            data = json.loads(output)
        except json.JSONDecodeError:
            # 파싱 실패 시 빈 응답
            return RecommendationResponse(
                request_id=uuid4(),
                teams=[],
                processing_note="LLM 응답 파싱 실패",
            )

        # 응답 변환
        teams = []
        for team_data in data.get("teams", []):
            members = []
            for m in team_data.get("members", []):
                evidences = [
                    EvidenceInfo(
                        title=e.get("title", ""),
                        url=e.get("url"),
                        artifact_type=e.get("type"),
                        strength=e.get("strength", "indirect"),
                    )
                    for e in m.get("evidences", [])
                ]

                members.append(CandidateRecommendation(
                    person_id=m.get("person_id"),
                    display_name=m.get("display_name", ""),
                    role_title=m.get("role_title"),
                    match_score=m.get("match_score", 0.5),
                    matched_skills=m.get("matched_skills", []),
                    evidences=evidences,
                    reasoning=m.get("reasoning", ""),
                ))

            teams.append(TeamRecommendation(
                team_score=team_data.get("team_score", 0.5),
                members=members,
                collaboration_note=team_data.get("collaboration_note"),
            ))

        return RecommendationResponse(
            request_id=uuid4(),
            teams=teams,
            processing_note=data.get("analysis", ""),
        )
