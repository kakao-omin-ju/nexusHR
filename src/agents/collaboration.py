from collections import defaultdict
from datetime import datetime
from supabase import Client

from agents import Agent

from .base import BaseAgent


class CollaborationGraphAgent(BaseAgent):
    """
    협업 관계 집계 에이전트 (LLM 미사용)

    설계 원칙: 협업은 감점/평가가 아닌 가산(positive signal) 중심으로 집계
    """

    def __init__(self, db: Client):
        super().__init__(
            name="CollaborationGraphAgent",
            instructions="협업 관계를 집계하고 분석합니다.",
            db=db
        )

    def _create_agent(self) -> Agent:
        """CollaborationGraphAgent는 규칙 기반이므로 LLM 미사용"""
        return Agent(
            name=self.name,
            instructions=self._instructions,
            model="gpt-4o",
        )

    async def run(self) -> dict:
        results = {
            "edges_created": 0,
            "edges_updated": 0,
            "artifacts_processed": 0,
            "collaboration_pairs": 0,
        }

        # 1. artifact별 참여자 수집
        collaboration_map = defaultdict(lambda: {
            "count": 0,
            "recent_at": None,
            "evidence_artifacts": [],
            "edge_types": set(),
        })

        # 2. edge_person_artifact에서 협업 관계 추출
        await self._collect_artifact_collaborations(collaboration_map, results)

        # 3. event_norm에서 추가 협업 시그널 수집 (리뷰, 코멘트 등)
        await self._collect_event_collaborations(collaboration_map, results)

        # 4. edge_person_person에 upsert
        await self._upsert_collaboration_edges(collaboration_map, results)

        results["collaboration_pairs"] = len(collaboration_map)
        return results

    async def _collect_artifact_collaborations(self, collab_map: dict, results: dict):
        """artifact 기반 협업 관계 수집 (최적화: 단일 쿼리)"""

        # edge_person_artifact 전체 조회 (JOIN으로 artifact 정보 포함)
        edges = self.db.table("edge_person_artifact").select(
            "person_id, edge_type, artifact_id, artifact:artifact_id(title, occurred_at)"
        ).limit(5000).execute()

        # artifact_id별로 그룹핑
        artifact_participants = defaultdict(list)
        artifact_info = {}

        for edge in edges.data:
            artifact_id = edge["artifact_id"]
            artifact = edge.get("artifact") or {}

            artifact_participants[artifact_id].append({
                "person_id": edge["person_id"],
                "edge_type": edge["edge_type"],
            })

            if artifact_id not in artifact_info:
                artifact_info[artifact_id] = {
                    "title": artifact.get("title", "")[:100],
                    "occurred_at": artifact.get("occurred_at"),
                }

        # 협업 관계 추출
        for artifact_id, participants in artifact_participants.items():
            if len(participants) < 2:
                continue

            results["artifacts_processed"] += 1
            info = artifact_info.get(artifact_id, {})
            occurred_at = info.get("occurred_at")

            for i, p1 in enumerate(participants):
                for p2 in participants[i + 1:]:
                    person1_id = p1["person_id"]
                    person2_id = p2["person_id"]

                    if person1_id == person2_id:
                        continue

                    src, dst = sorted([person1_id, person2_id])
                    key = (src, dst)

                    edge_types = {p1["edge_type"], p2["edge_type"]}
                    weight_bonus = self._calculate_collaboration_weight(edge_types)

                    collab_map[key]["count"] += weight_bonus
                    collab_map[key]["edge_types"].update(edge_types)
                    collab_map[key]["evidence_artifacts"].append({
                        "artifact_id": artifact_id,
                        "title": info.get("title", ""),
                        "occurred_at": occurred_at,
                    })

                    if occurred_at:
                        current_recent = collab_map[key]["recent_at"]
                        if not current_recent or occurred_at > current_recent:
                            collab_map[key]["recent_at"] = occurred_at

    def _calculate_collaboration_weight(self, edge_types: set) -> float:
        """협업 유형에 따른 가중치 계산 (positive signal만)"""
        weight = 1.0

        # author + reviewer = 직접 협업 (높은 가중치)
        if "authored" in edge_types and "reviewed" in edge_types:
            weight = 2.0
        # 둘 다 author = 공동 작업 (좋은 협업)
        elif edge_types == {"authored"}:
            weight = 1.5
        # 둘 다 reviewer = 같이 리뷰 (약한 협업)
        elif edge_types == {"reviewed"}:
            weight = 0.5
        # assigned (Jira) 관련
        elif "assigned" in edge_types:
            weight = 1.0

        return weight

    async def _collect_event_collaborations(self, collab_map: dict, results: dict):
        """event_norm에서 추가 협업 시그널 수집 (선택적)"""

        # event_norm은 target_person_id가 없으므로, artifact_key 기반으로
        # 같은 artifact에 이벤트를 남긴 사람들을 연결
        try:
            # 리뷰 이벤트 조회
            events = self.db.table("event_norm").select(
                "actor_person_id, artifact_key, event_type, created_at"
            ).in_("event_type", ["review", "pull_request", "issue_resolved"]).limit(2000).execute()

            # artifact_key별로 참여자 그룹핑
            artifact_actors = defaultdict(list)
            for event in events.data:
                actor = event.get("actor_person_id")
                artifact_key = event.get("artifact_key")
                if actor and artifact_key:
                    artifact_actors[artifact_key].append({
                        "person_id": actor,
                        "event_type": event.get("event_type"),
                        "created_at": event.get("created_at"),
                    })

            # 같은 artifact에 이벤트를 남긴 사람들 연결
            for artifact_key, actors in artifact_actors.items():
                if len(actors) < 2:
                    continue

                for i, a1 in enumerate(actors):
                    for a2 in actors[i + 1:]:
                        if a1["person_id"] == a2["person_id"]:
                            continue

                        src, dst = sorted([a1["person_id"], a2["person_id"]])
                        key = (src, dst)

                        # 이벤트 유형별 가중치
                        weight_bonus = 0.3
                        collab_map[key]["count"] += weight_bonus

                        # 최근 협업 시점 업데이트
                        for a in [a1, a2]:
                            created_at = a.get("created_at")
                            if created_at:
                                current_recent = collab_map[key]["recent_at"]
                                if not current_recent or created_at > current_recent:
                                    collab_map[key]["recent_at"] = created_at

        except Exception as e:
            # event_norm 조회 실패해도 계속 진행
            print(f"Event collaboration collection skipped: {e}")

    async def _upsert_collaboration_edges(self, collab_map: dict, results: dict):
        """협업 엣지를 edge_person_person에 벌크 upsert"""

        # 데이터 준비
        edges_to_insert = []

        for (src_id, dst_id), data in collab_map.items():
            if data["count"] < 0.5:
                continue

            # 가중치 계산
            base_weight = min(data["count"], 50)
            recency_bonus = 0
            last_seen_at = data["recent_at"]

            if last_seen_at:
                try:
                    recent_date = datetime.fromisoformat(last_seen_at.replace("Z", "+00:00"))
                    days_ago = (datetime.now(recent_date.tzinfo) - recent_date).days
                    if days_ago < 180:
                        recency_bonus = (180 - days_ago) / 180 * 5
                except:
                    pass

            final_weight = base_weight + recency_bonus

            # evidence_artifact_ids 수집 (최대 10개)
            evidence_artifacts = data.get("evidence_artifacts", [])
            evidence_ids = [
                e["artifact_id"] for e in evidence_artifacts[:10]
                if e.get("artifact_id")
            ]

            # interactions 계산 (협업 횟수)
            interactions = len(evidence_artifacts)

            edges_to_insert.append({
                "src_person_id": src_id,
                "dst_person_id": dst_id,
                "weight": round(final_weight, 2),
                "interactions": interactions,
                "last_seen_at": last_seen_at,
                "evidence_artifact_ids": evidence_ids,
                "window_days": 180,
            })

        if not edges_to_insert:
            return

        # 벌크 insert (upsert 대신 간단히 insert, 중복은 무시)
        try:
            # 벌크 insert (100개씩 배치)
            batch_size = 100
            for i in range(0, len(edges_to_insert), batch_size):
                batch = edges_to_insert[i:i + batch_size]
                try:
                    self.db.table("edge_person_person").upsert(
                        batch,
                        on_conflict="src_person_id,dst_person_id,window_days"
                    ).execute()
                    results["edges_created"] += len(batch)
                except Exception as batch_err:
                    # upsert 실패시 개별 insert 시도
                    for edge_data in batch:
                        try:
                            self.db.table("edge_person_person").insert(edge_data).execute()
                            results["edges_created"] += 1
                        except:
                            results["edges_updated"] += 1  # 이미 존재하면 업데이트로 카운트

        except Exception as e:
            print(f"Bulk upsert error: {e}")
