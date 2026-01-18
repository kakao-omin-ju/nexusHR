# Nexus HR

멀티 에이전트 기반 증거 중심 인재 매칭 시스템

## 개요

Nexus HR은 GitHub, Jira 등의 업무 데이터를 분석하여 **실제로 문제를 해결한 경험**이 있는 인재를 찾고 최적의 팀을 구성하는 AI Copilot입니다.

### 핵심 특징

- **맥락 기반 매칭**: 단순 키워드가 아닌 실제 문제 해결 경험 기반
- **Evidence-first 설계**: 모든 추천은 PR, 이슈 등 실체 근거 동반
- **멀티 에이전트 구조**: 가설 생성 → 검증 → 합의 → 추천의 분리된 파이프라인
- **협업 이력 반영**: 함께 일한 경험을 팀 추천에 반영

## 시작하기

### 1. 환경 설정

```bash
# 가상환경 생성
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -e .

# 환경 변수 설정
cp .env.example .env
# .env 파일에서 OPENAI_API_KEY 설정
```

### 2. 데이터베이스 실행

```bash
docker-compose up -d
```

### 3. Mock 데이터 생성

```bash
python -m scripts.seed_data
```

### 4. 배치 분석 실행

```bash
python -m scripts.run_batch
```

### 5. API 서버 실행

```bash
uvicorn src.main:app --reload
```

### 6. Streamlit UI 실행

```bash
streamlit run streamlit_app.py
```

## 에이전트 구조

| 에이전트 | 역할 |
|---------|------|
| **Orchestrator** | 전체 워크플로우 제어 |
| **Ingestion** | GitHub/Jira 데이터 수집 및 정규화 |
| **Claim** | 스킬 가설 생성 |
| **Verify** | 가설 검증 (핵심) |
| **Collaboration** | 협업 관계 그래프 집계 |
| **Recruiter** | 인재/팀 추천 |
| **Guard** | 정책/윤리 검증 |

## API 엔드포인트

- `GET /health` - 헬스 체크
- `GET /persons` - 직원 목록
- `GET /persons/{id}/skills` - 직원 스킬 조회
- `GET /skills/{key}/persons` - 스킬별 직원 조회
- `POST /batch/run` - 배치 분석 실행
- `POST /recommend` - 팀 추천

## 프로젝트 구조

```
nexusHR/
├── src/
│   ├── agents/         # 에이전트 구현
│   ├── api/            # FastAPI 라우터
│   ├── db/             # 데이터베이스 모델
│   ├── mock/           # Mock 데이터 생성
│   └── schemas/        # Pydantic 스키마
├── scripts/            # 실행 스크립트
├── tests/              # 테스트
├── streamlit_app.py    # Streamlit UI
└── docker-compose.yml  # PostgreSQL
```

## 라이선스

MIT
