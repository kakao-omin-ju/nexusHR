# Nexus HR 에이전트 아키텍처

## 전체 시스템 구조

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Nexus HR System                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                      OrchestratorAgent                               │    │
│  │                      (워크플로우 제어)                                │    │
│  └─────────────────────────────┬───────────────────────────────────────┘    │
│                                │                                             │
│            ┌───────────────────┴───────────────────┐                        │
│            ▼                                       ▼                        │
│  ┌─────────────────────┐                ┌─────────────────────┐             │
│  │   Batch Pipeline    │                │ Recommendation      │             │
│  │   (데이터 분석)      │                │ Pipeline (팀 추천)  │             │
│  └─────────────────────┘                └─────────────────────┘             │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 1. Batch Pipeline (데이터 분석 파이프라인)

> Excel/API 데이터 → 스킬 추출 → 검증 → 협업 그래프 구축

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│  Ingestion   │────▶│    Claim     │────▶│    Verify    │────▶│Collaboration │
│    Agent     │     │    Agent     │     │    Agent     │     │Graph Agent   │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
       │                    │                    │                    │
       ▼                    ▼                    ▼                    ▼
┌──────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│ • person     │     │ • skill_claim│     │ • status:    │     │ • edge_      │
│ • artifact   │     │   (hypothesis)│    │   verified/  │     │   person_    │
│ • edge_*     │     │ • claim_     │     │   downgraded/│     │   person     │
│              │     │   evidence   │     │   rejected   │     │ • weight     │
└──────────────┘     └──────────────┘     └──────────────┘     └──────────────┘
    [Supabase]           [Supabase]          [Supabase]          [Supabase]
```

### 각 에이전트 역할

| 에이전트 | 입력 | 처리 | 출력 |
|---------|------|------|------|
| **IngestionAgent** | Excel 파일 | 데이터 파싱 및 정규화 | person, artifact, edge 테이블 |
| **ClaimAgent** | person + artifact | LLM으로 스킬 추출 | skill_claim (hypothesis), claim_evidence |
| **VerifyAgent** | skill_claim | 근거 기반 검증 | status 업데이트 (verified/downgraded/rejected) |
| **CollaborationGraphAgent** | artifact 공동 작업 | 협업 관계 분석 | edge_person_person (협업 가중치) |

---

## 2. Recommendation Pipeline (팀 추천 파이프라인)

> 프로젝트 요구사항 → 후보 검색 → 팀 구성 → 검증 → 정책 필터

```
┌─────────────────┐
│   User Request  │
│ (프로젝트 설명,  │
│  필요 스킬,     │
│  팀 사이즈)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Recruiter     │────▶│ Verify (재검증) │────▶│     Guard       │
│     Agent       │     │                 │     │     Agent       │
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │                      │                       │
         ▼                      ▼                       ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ • 요구사항 분석  │     │ • 스킬 상태 확인 │     │ • 정책 검증     │
│ • 후보자 검색   │     │ • 신뢰도 조정   │     │ • 윤리 필터     │
│ • 협업 점수 계산 │     │ • 재검증 필요   │     │ • 최종 필터링   │
│ • 팀 구성       │     │   표시          │     │                 │
│ • 근거 첨부     │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│          Recommendation Response         │
│  • teams: [{team_score, members, ...}]  │
│  • members: [{person, skills, evidence}]│
│  • collaboration_note                    │
└─────────────────────────────────────────┘
```

---

## 3. RecruiterAgent 상세 흐름

```
                    ┌─────────────────────────────────────┐
                    │        RecruiterAgent.run()         │
                    └─────────────────┬───────────────────┘
                                      │
                    ┌─────────────────▼───────────────────┐
                    │      _analyze_requirements()        │
                    │  • LLM으로 프로젝트 요구사항 분석    │
                    │  • DB 스킬 목록과 매핑              │
                    │  • required_skills 해석            │
                    └─────────────────┬───────────────────┘
                                      │
                    ┌─────────────────▼───────────────────┐
                    │        _find_candidates()           │
                    │  • skill_claim 테이블 검색          │
                    │  • verified/downgraded 스킬만       │
                    │  • 스킬별 후보자 매칭               │
                    └─────────────────┬───────────────────┘
                                      │
          ┌───────────────────────────┴───────────────────────────┐
          │                                                        │
          ▼                                                        ▼
┌─────────────────────────┐                      ┌─────────────────────────┐
│ _load_collaboration_    │                      │     _compose_teams()    │
│        graph()          │                      │                         │
│  • edge_person_person   │─────────────────────▶│  • 점수 계산            │
│    조회                 │                      │  • 협업 보너스 적용      │
│  • 협업 가중치 로드     │                      │  • Greedy 팀 선정       │
└─────────────────────────┘                      └───────────┬─────────────┘
                                                             │
                                                             ▼
                                               ┌─────────────────────────┐
                                               │ _build_team_            │
                                               │    recommendation()     │
                                               │  • 근거 조회            │
                                               │  • reasoning 생성       │
                                               │  • 협업 점수 계산       │
                                               └─────────────────────────┘
```

---

## 4. 데이터베이스 ERD

```
┌─────────────┐       ┌──────────────────┐       ┌─────────────┐
│   person    │       │ edge_person_     │       │   artifact  │
├─────────────┤       │    artifact      │       ├─────────────┤
│ person_id   │◀──────│ person_id        │──────▶│ artifact_id │
│ display_name│       │ artifact_id      │       │ title       │
│ email       │       │ edge_type        │       │ url         │
│ org_unit    │       │ (authored/       │       │ source      │
│ role_title  │       │  participated)   │       │ artifact_   │
│ is_active   │       └──────────────────┘       │    type     │
└──────┬──────┘                                  │ occurred_at │
       │                                         └─────────────┘
       │
       │       ┌──────────────────┐
       │       │   skill_claim    │
       │       ├──────────────────┤
       └──────▶│ claim_id         │
               │ person_id        │
               │ skill_key        │
               │ skill_label      │
               │ status           │◀──── hypothesis → verified
               │ confidence       │                 → downgraded
               │ first_seen_at    │                 → rejected
               │ last_seen_at     │
               └────────┬─────────┘
                        │
                        ▼
               ┌──────────────────┐       ┌─────────────┐
               │  claim_evidence  │       │   artifact  │
               ├──────────────────┤       └──────┬──────┘
               │ claim_id         │              │
               │ artifact_id      │──────────────┘
               │ strength         │◀──── direct (authored)
               │ note             │       indirect (participated)
               └──────────────────┘


┌─────────────┐       ┌──────────────────┐       ┌─────────────┐
│   person    │       │ edge_person_     │       │   person    │
│   (src)     │       │     person       │       │   (dst)     │
├─────────────┤       ├──────────────────┤       ├─────────────┤
│ person_id   │◀──────│ src_person_id    │       │ person_id   │
└─────────────┘       │ dst_person_id    │──────▶└─────────────┘
                      │ weight           │
                      │ interactions     │
                      │ last_seen_at     │
                      │ evidence_        │
                      │   artifact_ids   │
                      └──────────────────┘
```

---

## 5. LLM 호출 흐름

```
┌─────────────────────────────────────────────────────────────────┐
│                        BaseAgent                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  call_llm_safe(system_prompt, user_prompt, fallback)            │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │                    Try LLM Call                          │    │
│  │  • OpenAI GPT-4o                                         │    │
│  │  • JSON mode                                             │    │
│  │  • timeout 처리                                          │    │
│  └────────────────────────┬────────────────────────────────┘    │
│                           │                                      │
│              ┌────────────┴────────────┐                        │
│              ▼                         ▼                        │
│       ┌───────────┐             ┌───────────┐                   │
│       │  Success  │             │  Failure  │                   │
│       │           │             │           │                   │
│       │ Parse JSON│             │ Use       │                   │
│       │ Response  │             │ Fallback  │                   │
│       └─────┬─────┘             └─────┬─────┘                   │
│             │                         │                          │
│             └────────────┬────────────┘                         │
│                          ▼                                       │
│                   Return (result, llm_success)                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6. API 엔드포인트 매핑

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Server                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  POST /recommend ──────────────▶ OrchestratorAgent              │
│                                  .run_recommendation_pipeline()  │
│                                                                  │
│  POST /agents/ingestion/run ───▶ IngestionAgent.run()           │
│  POST /agents/claim/run ───────▶ ClaimAgent.run()               │
│  POST /agents/verify/run ──────▶ VerifyAgent.run()              │
│  POST /agents/collaboration/run▶ CollaborationGraphAgent.run()  │
│                                                                  │
│  GET  /persons ────────────────▶ Supabase: person 테이블         │
│  GET  /artifacts ──────────────▶ Supabase: artifact 테이블       │
│  GET  /claims ─────────────────▶ Supabase: skill_claim 테이블    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 7. 실행 순서 요약

### 데이터 분석 (1회성)
```
1️⃣ Ingestion  →  2️⃣ Claim  →  3️⃣ Verify  →  4️⃣ Collaboration
   (데이터 수집)    (스킬 추출)   (검증)        (협업 분석)
```

### 팀 추천 (요청마다)
```
📝 요청  →  🔍 Recruiter  →  ✅ Verify(재검증)  →  🛡️ Guard  →  📊 응답
```
