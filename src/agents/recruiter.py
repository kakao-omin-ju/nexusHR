from uuid import uuid4
from supabase import Client

from .base import BaseAgent
from .llm_utils import Prompts, create_recruiter_fallback
from src.schemas import RecommendationRequest, RecommendationResponse, TeamRecommendation, CandidateRecommendation, EvidenceInfo


class RecruiterAgent(BaseAgent):
    """인재/팀 추천 에이전트"""

    def __init__(self, db: Client):
        super().__init__(name="RecruiterAgent", description="팀 추천", db=db)

    async def run(self, request: RecommendationRequest) -> RecommendationResponse:
        # 요구사항 분석
        analysis = self._analyze_requirements(request)
        required_skills = analysis.get("required_skills_interpreted", request.required_skills)

        # 후보자 검색
        candidates = self._find_candidates(required_skills)

        # 팀 구성
        teams = self._compose_teams(candidates, required_skills, request.team_size)

        return RecommendationResponse(
            request_id=uuid4(),
            teams=teams,
            processing_note=analysis.get("analysis"),
        )

    def _analyze_requirements(self, request: RecommendationRequest) -> dict:
        # DB에서 사용 가능한 스킬 목록 조회
        available_skills = self._get_available_skills()

        user_prompt = f"""다음 프로젝트 요구사항을 분석해주세요:

프로젝트 설명: {request.project_description}
명시된 필요 스킬: {", ".join(request.required_skills) if request.required_skills else "없음"}
필요 인원: {request.team_size}명

**중요**: 아래 목록에서만 스킬을 선택하세요 (영어 스킬 키 사용):
{", ".join(available_skills[:50])}

응답 형식 (JSON):
{{
  "analysis": "요구사항 분석 요약",
  "required_skills_interpreted": ["kafka", "payment", "redis"],
  "team_composition_strategy": "팀 구성 전략"
}}"""

        fallback = create_recruiter_fallback(request.required_skills)
        result, _ = self.call_llm_safe(Prompts.RECRUITER_SYSTEM, user_prompt, fallback)
        return result

    def _get_available_skills(self) -> list[str]:
        """DB에서 verified 스킬 목록 조회"""
        try:
            claims = self.db.table("skill_claim").select("skill_key").in_(
                "status", ["verified", "downgraded"]
            ).limit(200).execute()
            return list(set(c["skill_key"] for c in claims.data))
        except:
            return []

    def _find_candidates(self, required_skills: list[str]) -> list[dict]:
        candidates = []

        for skill in required_skills:
            skill_lower = skill.lower().replace(" ", "_")

            # 스킬 가설 검색
            claims = self.db.table("skill_claim").select(
                "*, person:person_id(*)"
            ).ilike("skill_key", f"%{skill_lower}%").in_(
                "status", ["verified", "downgraded"]
            ).limit(20).execute()

            for claim in claims.data:
                person = claim.get("person", {})
                if not person or not person.get("is_active"):
                    continue

                existing = next((c for c in candidates if c["person_id"] == person["person_id"]), None)

                if existing:
                    existing["matched_skills"].append(claim["skill_key"])
                    existing["total_confidence"] += claim.get("confidence", 0.5)
                else:
                    candidates.append({
                        "person_id": person["person_id"],
                        "display_name": person["display_name"],
                        "role_title": person.get("role_title"),
                        "matched_skills": [claim["skill_key"]],
                        "total_confidence": claim.get("confidence", 0.5),
                    })

        return candidates

    def _compose_teams(self, candidates: list[dict], required_skills: list[str], team_size: int) -> list[TeamRecommendation]:
        if not candidates:
            return []

        # 점수 계산
        for c in candidates:
            skill_score = len(c["matched_skills"]) / max(len(required_skills), 1)
            confidence_score = c["total_confidence"] / len(c["matched_skills"])
            c["match_score"] = skill_score * 0.6 + confidence_score * 0.4

        candidates.sort(key=lambda x: x["match_score"], reverse=True)

        # 협업 그래프 조회 (팀 케미스트리 계산용)
        collaboration_map = self._load_collaboration_graph(candidates)

        # 팀 구성 (협업 이력 고려)
        teams = []
        team1 = self._select_team_with_collaboration(
            candidates[:team_size * 2],  # 후보 풀 확대
            required_skills,
            team_size,
            collaboration_map
        )
        if team1:
            teams.append(team1)

        return teams

    def _load_collaboration_graph(self, candidates: list[dict]) -> dict:
        """후보자들 간의 협업 관계 로드"""
        person_ids = [c["person_id"] for c in candidates]
        if not person_ids:
            return {}

        collab_map = {}  # (person1, person2) -> weight

        try:
            # 후보자들 간의 협업 엣지 조회
            edges = self.db.table("edge_person_person").select(
                "src_person_id, dst_person_id, weight, interactions, last_seen_at"
            ).in_("src_person_id", person_ids).in_("dst_person_id", person_ids).execute()

            for edge in edges.data:
                src = edge["src_person_id"]
                dst = edge["dst_person_id"]
                key = tuple(sorted([src, dst]))
                collab_map[key] = {
                    "weight": edge.get("weight", 0),
                    "interactions": edge.get("interactions", 0),
                    "last_seen_at": edge.get("last_seen_at"),
                }
        except Exception as e:
            print(f"Collaboration graph load error: {e}")

        return collab_map

    def _select_team_with_collaboration(
        self, candidates: list[dict], required_skills: list[str],
        team_size: int, collaboration_map: dict
    ) -> TeamRecommendation:
        """협업 이력을 고려한 최적 팀 선정"""
        if not candidates:
            return None

        # 그리디 알고리즘: 스킬 점수 + 협업 점수 합산
        selected = []
        remaining = candidates.copy()

        while len(selected) < team_size and remaining:
            best_candidate = None
            best_combined_score = -1

            for candidate in remaining:
                # 기본 스킬 점수
                base_score = candidate["match_score"]

                # 협업 보너스: 이미 선택된 멤버들과의 협업 이력
                collab_bonus = 0
                for member in selected:
                    key = tuple(sorted([candidate["person_id"], member["person_id"]]))
                    if key in collaboration_map:
                        collab_data = collaboration_map[key]
                        # 협업 가중치 정규화 (0~0.2 범위)
                        collab_bonus += min(collab_data["weight"] / 50, 0.2)

                combined_score = base_score + collab_bonus

                if combined_score > best_combined_score:
                    best_combined_score = combined_score
                    best_candidate = candidate

            if best_candidate:
                selected.append(best_candidate)
                remaining.remove(best_candidate)

        return self._build_team_recommendation(selected, required_skills, collaboration_map)

    def _build_team_recommendation(
        self, selected: list[dict], required_skills: list[str], collaboration_map: dict
    ) -> TeamRecommendation:
        """팀 추천 결과 빌드 (근거 포함)"""
        if not selected:
            return None

        members = []
        for candidate in selected:
            # claim_evidence에서 근거 조회
            evidences = self._get_candidate_evidences(candidate["person_id"], candidate["matched_skills"])

            member = CandidateRecommendation(
                person_id=candidate["person_id"],
                display_name=candidate["display_name"],
                role_title=candidate.get("role_title"),
                match_score=candidate["match_score"],
                matched_skills=candidate["matched_skills"],
                evidences=evidences,
                reasoning=self._generate_reasoning(candidate, required_skills),
            )
            members.append(member)

        # 팀 협업 점수 계산
        team_collab_score = self._calculate_team_collaboration(selected, collaboration_map)
        collaboration_note = None
        if team_collab_score > 0:
            collaboration_note = f"팀 협업 이력 점수: {team_collab_score:.1f} (과거 함께 작업한 경험이 있는 멤버들)"

        return TeamRecommendation(
            team_score=sum(m.match_score for m in members) / len(members),
            members=members,
            collaboration_note=collaboration_note,
        )

    def _get_candidate_evidences(self, person_id: str, matched_skills: list[str]) -> list[EvidenceInfo]:
        """후보자의 스킬에 대한 근거 조회"""
        evidences = []

        try:
            # 해당 person의 verified claim들에서 evidence 조회
            claims = self.db.table("skill_claim").select(
                "claim_id, skill_key"
            ).eq("person_id", person_id).in_(
                "skill_key", [s.lower().replace(" ", "_") for s in matched_skills]
            ).limit(5).execute()

            for claim in claims.data:
                # claim_evidence → artifact 조회
                evidence_rows = self.db.table("claim_evidence").select(
                    "strength, artifact:artifact_id(artifact_id, title, url, artifact_type)"
                ).eq("claim_id", claim["claim_id"]).limit(3).execute()

                for ev in evidence_rows.data:
                    artifact = ev.get("artifact") or {}
                    if artifact:
                        evidences.append(EvidenceInfo(
                            artifact_id=artifact.get("artifact_id"),
                            title=artifact.get("title", "")[:80],
                            url=artifact.get("url"),
                            artifact_type=artifact.get("artifact_type"),
                            strength=ev.get("strength", "indirect"),
                        ))

        except Exception as e:
            print(f"Evidence fetch error: {e}")

        return evidences[:5]  # 최대 5개

    def _calculate_team_collaboration(self, selected: list[dict], collaboration_map: dict) -> float:
        """팀 내 협업 점수 계산"""
        total_score = 0
        pairs = 0

        for i, m1 in enumerate(selected):
            for m2 in selected[i + 1:]:
                key = tuple(sorted([m1["person_id"], m2["person_id"]]))
                if key in collaboration_map:
                    total_score += collaboration_map[key]["weight"]
                    pairs += 1

        return total_score if pairs > 0 else 0

    def _generate_reasoning(self, candidate: dict, required_skills: list[str]) -> str:
        matched = candidate["matched_skills"]
        coverage = len(matched) / max(len(required_skills), 1)

        if coverage >= 0.8:
            return f"필요 스킬의 {int(coverage * 100)}%를 커버하는 핵심 인재"
        elif coverage >= 0.5:
            return f"{', '.join(matched[:2])} 분야 전문성 보유"
        else:
            return f"{matched[0] if matched else '관련'} 스킬 보유"
