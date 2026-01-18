from pathlib import Path
import pandas as pd
from supabase import Client

from agents import Agent

from .base import BaseAgent


class IngestionAgent(BaseAgent):
    """Excel 파일에서 GitHub/Jira 데이터를 읽어 Supabase에 저장

    Note: Person 데이터는 별도 API로 미리 등록되어 있어야 함
    (LLM 미사용, 규칙 기반)
    """

    def __init__(self, db: Client):
        super().__init__(
            name="IngestionAgent",
            instructions="Excel 파일에서 GitHub/Jira 데이터를 읽어 Supabase에 저장합니다.",
            db=db
        )
        self._person_cache: dict[str, dict] = {}
        self._artifact_cache: dict[str, str] = {}  # key -> artifact_id
        self._edge_cache: set[tuple] = set()  # (person_id, artifact_id)

    def _create_agent(self) -> Agent:
        """IngestionAgent는 규칙 기반이므로 LLM 미사용"""
        return Agent(
            name=self.name,
            instructions=self._instructions,
            model="gpt-4o",
        )

    async def run(self, excel_path: str) -> dict:
        results = {
            "processed": True,
            "artifacts_created": 0,
            "edges_created": 0,
            "events_created": 0,
            "errors": [],
        }

        path = Path(excel_path)
        if not path.exists():
            results["processed"] = False
            results["errors"].append(f"파일 없음: {excel_path}")
            return results

        try:
            # 캐시 로드 (한 번만 조회)
            self._load_caches()

            excel_file = pd.ExcelFile(excel_path)
            sheet_names = excel_file.sheet_names

            def find_sheet(keyword: str) -> str | None:
                for name in sheet_names:
                    if keyword in name:
                        return name
                return None

            # 1. GitHub PR 처리
            pr_sheet = find_sheet("GitHub_PR")
            if pr_sheet:
                df = pd.read_excel(excel_file, sheet_name=pr_sheet)
                self._process_artifacts_bulk(df, "github", "pr", "author_name", "reviewer_names", results)

            # 2. Jira 이슈 처리
            jira_sheet = find_sheet("Jira")
            if jira_sheet:
                df = pd.read_excel(excel_file, sheet_name=jira_sheet)
                self._process_artifacts_bulk(df, "jira", "issue", "assignee_name", None, results)

        except Exception as e:
            results["processed"] = False
            results["errors"].append(str(e))

        return results

    def _load_caches(self):
        """DB에서 기존 데이터 로드 (한 번에)"""
        # Person 캐시
        persons = self.db.table("person").select("person_id, display_name, email").limit(1000).execute()
        for p in persons.data:
            self._person_cache[p["display_name"]] = p
            if p.get("email"):
                self._person_cache[p["email"]] = p

        # Artifact 캐시
        artifacts = self.db.table("artifact").select("artifact_id, key").limit(5000).execute()
        for a in artifacts.data:
            self._artifact_cache[a["key"]] = a["artifact_id"]

        # Edge 캐시
        edges = self.db.table("edge_person_artifact").select("person_id, artifact_id").limit(10000).execute()
        for e in edges.data:
            self._edge_cache.add((e["person_id"], e["artifact_id"]))

    def _find_person(self, author: str) -> dict | None:
        if not author or pd.isna(author):
            return None
        return self._person_cache.get(str(author).strip())

    def _process_artifacts_bulk(self, df: pd.DataFrame, source: str, artifact_type: str,
                                 author_col: str, reviewers_col: str | None, results: dict):
        """Artifact, Edge, Event를 bulk로 처리"""
        new_artifacts = []
        pending_edges = []  # (key, person_id, edge_type)
        pending_events = []  # event 데이터 리스트

        for _, row in df.iterrows():
            try:
                key = row.get("key")
                if not key or pd.isna(key):
                    continue

                # Artifact 처리
                if key not in self._artifact_cache:
                    # key에서 external_id 추출 (예: github:pr:2000 -> 2000)
                    external_id = key.split(":")[-1] if ":" in str(key) else str(key)

                    artifact_data = {
                        "source": source,
                        "artifact_type": artifact_type,
                        "external_id": external_id,
                        "key": key,
                        "title": row.get("title") if pd.notna(row.get("title")) else None,
                        "url": row.get("url") if pd.notna(row.get("url")) else None,
                    }
                    new_artifacts.append(artifact_data)

                # Edge 정보 수집 (author)
                author = row.get(author_col)
                person = self._find_person(author)
                if person:
                    pending_edges.append((key, person["person_id"], "authored"))

                    # Event 생성 (PR 생성/머지 or Jira 이슈 해결)
                    event_type = "pull_request" if source == "github" else "issue_resolved"
                    pending_events.append({
                        "source": source,
                        "event_type": event_type,
                        "actor_person_id": person["person_id"],
                        "artifact_key": key,
                        "title": row.get("title") if pd.notna(row.get("title")) else None,
                        "url": row.get("url") if pd.notna(row.get("url")) else None,
                        "payload": {"action": "merged" if source == "github" else "resolved"},
                    })

                # Edge 정보 수집 (reviewers)
                if reviewers_col and pd.notna(row.get(reviewers_col)):
                    for reviewer in str(row.get(reviewers_col)).split(","):
                        reviewer = reviewer.strip()
                        person = self._find_person(reviewer)
                        if person:
                            pending_edges.append((key, person["person_id"], "reviewed"))

                            # Review 이벤트 생성
                            pending_events.append({
                                "source": source,
                                "event_type": "review",
                                "actor_person_id": person["person_id"],
                                "artifact_key": key,
                                "title": f"Review: {row.get('title')}" if pd.notna(row.get("title")) else "Review",
                                "payload": {"action": "approved"},
                            })

            except Exception as e:
                results["errors"].append(f"처리 오류 ({row.get('key')}): {str(e)[:50]}")

        # Bulk insert artifacts (배치로 나눠서)
        if new_artifacts:
            batch_size = 100
            for i in range(0, len(new_artifacts), batch_size):
                batch = new_artifacts[i:i + batch_size]
                try:
                    result = self.db.table("artifact").insert(batch).execute()
                    if result.data:
                        results["artifacts_created"] += len(result.data)
                        # 캐시 업데이트
                        for a in result.data:
                            self._artifact_cache[a["key"]] = a["artifact_id"]
                except Exception as e:
                    results["errors"].append(f"Artifact 배치 오류: {str(e)[:50]}")

        # Bulk insert edges (배치로 나눠서)
        new_edges = []
        for key, person_id, edge_type in pending_edges:
            artifact_id = self._artifact_cache.get(key)
            if artifact_id and (person_id, artifact_id) not in self._edge_cache:
                new_edges.append({
                    "person_id": person_id,
                    "artifact_id": artifact_id,
                    "edge_type": edge_type,
                    "weight": 1.0,
                })
                self._edge_cache.add((person_id, artifact_id))

        if new_edges:
            batch_size = 100
            for i in range(0, len(new_edges), batch_size):
                batch = new_edges[i:i + batch_size]
                try:
                    result = self.db.table("edge_person_artifact").insert(batch).execute()
                    if result.data:
                        results["edges_created"] += len(result.data)
                except Exception as e:
                    results["errors"].append(f"Edge 배치 오류: {str(e)[:50]}")

        # Bulk insert events (배치로 나눠서)
        if pending_events:
            batch_size = 100
            for i in range(0, len(pending_events), batch_size):
                batch = pending_events[i:i + batch_size]
                try:
                    result = self.db.table("event_norm").insert(batch).execute()
                    if result.data:
                        results["events_created"] += len(result.data)
                except Exception as e:
                    results["errors"].append(f"Event 배치 오류: {str(e)[:50]}")
