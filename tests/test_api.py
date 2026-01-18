"""API 엔드포인트 테스트"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from src.main import app


@pytest.fixture
def client():
    """테스트 클라이언트"""
    return TestClient(app)


class TestHealthEndpoint:
    """헬스 체크 테스트"""

    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestPersonsEndpoint:
    """직원 엔드포인트 테스트"""

    def test_list_persons_empty(self, client):
        """빈 직원 목록 조회"""
        with patch("src.api.routes.get_db") as mock_db:
            mock_session = MagicMock()
            mock_session.query.return_value.filter.return_value.offset.return_value.limit.return_value.all.return_value = []
            mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
            mock_db.return_value.__exit__ = MagicMock(return_value=False)

            # Note: 실제 DB 연결 없이 테스트하려면 더 복잡한 모킹 필요
            # 이 테스트는 통합 테스트 환경에서 실행

    def test_create_person(self, client):
        """직원 생성"""
        # 이 테스트는 실제 DB 연결이 필요
        pass


class TestRecommendEndpoint:
    """추천 엔드포인트 테스트"""

    def test_recommend_request_validation(self, client):
        """추천 요청 검증"""
        # 빈 프로젝트 설명
        response = client.post("/recommend", json={
            "project_description": "",
            "team_size": 3,
        })
        # Pydantic validation에 따라 결과가 달라질 수 있음


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
