# Nexus HR Mock 데이터 생성 명세서 v2

## 1. 개요

해커톤 시연을 위한 **대규모 현실적인 Mock 데이터** 생성 명세서입니다.
**"증거 기반 인재 매칭"**의 가치를 보여줄 수 있는 다양한 스토리가 담긴 데이터를 생성합니다.

### 데이터 규모

| 항목 | 수량 |
|------|------|
| 직원 | **250명** |
| GitHub PR | **600개** |
| Jira 이슈 | **400개** |
| 스킬 종류 | **50종** |
| 협업 관계 | **1,000개+** |

---

## 2. 직원 데이터 (250명)

### 2.1 직군별 구성

| 직군 | 인원 | GitHub ID | 설명 |
|------|------|-----------|------|
| Backend 개발자 | 60명 | ✅ 있음 | Java, Python, Go, Node.js, Kotlin |
| Frontend 개발자 | 40명 | ✅ 있음 | React, Vue, TypeScript, Next.js |
| 인프라/DevOps | 25명 | ✅ 있음 | K8s, AWS, Terraform, CI/CD |
| 데이터 엔지니어 | 20명 | ✅ 있음 | Spark, Airflow, ML Pipeline |
| ML/AI 엔지니어 | 15명 | ✅ 있음 | PyTorch, LLM, MLOps |
| 기획자 (PM/PO) | 30명 | ❌ 없음 | 요구사항, 로드맵, 스프린트 관리 |
| 디자이너 (UX/UI) | 20명 | ⚠️ 일부만 | Figma, 프로토타입, 디자인 시스템 |
| QA 엔지니어 | 20명 | ⚠️ 일부만 | 테스트 자동화, E2E 테스트 |
| 보안 엔지니어 | 10명 | ✅ 있음 | 보안 점검, 취약점 분석 |
| 테크니컬 라이터 | 10명 | ⚠️ 일부만 | API 문서, 기술 문서 |

### 2.2 팀 구성 (15개 팀)

| 팀명 | 인원 | 주요 역할 |
|------|------|----------|
| **Platform Core** | 20명 | 공통 플랫폼, 인증/인가, API Gateway |
| **Payment** | 18명 | 결제, 정산, PG 연동, 빌링 |
| **Commerce** | 18명 | 상품, 주문, 재고, 물류 |
| **Search** | 12명 | 검색 엔진, 추천 시스템 |
| **Frontend Web** | 15명 | 웹 프론트엔드 |
| **Frontend Mobile** | 12명 | iOS, Android, React Native |
| **Data Platform** | 15명 | 데이터 파이프라인, 웨어하우스 |
| **ML/AI** | 15명 | 머신러닝, LLM, 추천 |
| **Infrastructure** | 15명 | 클라우드, K8s, 모니터링 |
| **Security** | 10명 | 보안, 컴플라이언스 |
| **Growth** | 12명 | 마케팅 기능, A/B 테스트, 분석 |
| **Design** | 20명 | UX/UI 디자인, 디자인 시스템 |
| **QA** | 20명 | 품질 관리, 자동화 테스트 |
| **Product** | 30명 | 기획, PM, PO |
| **Tech Writing** | 10명 | 문서화, API 문서 |

### 2.3 직원 테이블 컬럼

| 컬럼명 | 타입 | 설명 | 예시 |
|--------|------|------|------|
| person_id | UUID | 고유 ID | 550e8400-... |
| display_name | string | 이름 (한글) | 김철수 |
| email | string | 회사 이메일 | chulsoo.kim@company.com |
| org_unit | string | 소속 팀 | Platform Core |
| role_type | string | 직군 | backend_developer |
| role_title | string | 직책 | Senior Engineer |
| github_id | string? | GitHub 계정 (nullable) | chulsoo-kim |
| jira_id | string | Jira 계정 | jira-chulsoo |
| join_date | date | 입사일 | 2021-03-15 |
| years_of_exp | int | 경력 연차 | 7 |
| soft_skills | string[] | 소프트 스킬 태그 | ["커뮤니케이션", "멘토링"] |
| work_style | string | 업무 스타일 | "꼼꼼함" |
| mbti | string? | MBTI (선택) | INTJ |
| is_active | boolean | 활성 상태 | true |

---

## 3. 주요 인물 & 스토리 설정

### 3.1 ⭐ 스타 플레이어 (10명)

| 이름 | 팀 | 직군 | 특징 | 증거 |
|------|-----|------|------|------|
| **정대현** | Platform Core | Backend | Kafka 전문가, 동시성 해결사 | PR 40건, 장애대응 15회 |
| **한지민** | Payment | Backend | 결제 시스템 전문가 | PG 연동 6개사, 결제 PR 35건 |
| **이서연** | Frontend Web | Frontend | React 성능 최적화 전문 | 번들 50% 감소, PR 45건 |
| **박준혁** | Platform Core | Backend | 코드 리뷰왕, 아키텍트 | 리뷰 800건, 설계 문서 20개 |
| **최민지** | Design | Designer | UX 전문가, 개발 협업 최고 | 사용자 테스트 30회, 협업 PR 25건 |
| **조현우** | ML/AI | ML Engineer | 추천 시스템 전문가 | 추천 정확도 40% 향상 |
| **서예린** | Infrastructure | DevOps | K8s 마스터, SRE | 가용성 99.99% 달성 |
| **김태우** | Search | Backend | Elasticsearch 전문가 | 검색 속도 70% 개선 |
| **윤지수** | Data Platform | Data Engineer | 파이프라인 아키텍트 | 일 10TB 처리 시스템 구축 |
| **강민서** | Security | Security | 보안 전문가 | 취약점 50개 발견/수정 |

### 3.2 🔥 갈등 관계 (8쌍) - 시연 핵심!

#### 유형 1: 코드 스타일 충돌
| 인물 1 | 인물 2 | 상황 | 증거 |
|--------|--------|------|------|
| 김철수 (Backend) | 박영호 (Backend) | 코딩 컨벤션 의견 대립 | PR 리뷰 충돌 8회, 평균 머지 9일 |
| 이동훈 (Backend) | 장서준 (Backend) | 아키텍처 방향성 충돌 | 설계 리뷰에서 5회 reject |

#### 유형 2: 일정 vs 품질 갈등
| 인물 1 | 인물 2 | 상황 | 증거 |
|--------|--------|------|------|
| 윤미래 (PM) | 강태현 (Backend) | 출시 일정 압박 vs 기술 부채 | 스프린트 마감 충돌 6회 |
| 송지원 (PM) | 나현성 (QA) | 릴리즈 vs 품질 | QA 블로커 이슈로 3회 연기 |

#### 유형 3: 책임 소재 논쟁
| 인물 1 | 인물 2 | 상황 | 증거 |
|--------|--------|------|------|
| 신동욱 (Infra) | 오세진 (Backend) | 배포 장애 책임 공방 | 포스트모템에서 3회 논쟁 |
| 허재민 (Backend) | 문성훈 (Infra) | 성능 이슈 원인 공방 | "인프라 문제" vs "코드 문제" |

#### 유형 4: 커뮤니케이션 스타일 충돌
| 인물 1 | 인물 2 | 상황 | 증거 |
|--------|--------|------|------|
| 임수빈 (Designer) | 황지훈 (Frontend) | 디자인 피드백 방식 갈등 | 디자인 리뷰 코멘트 충돌 |
| 고은비 (PM) | 차민혁 (Backend) | 요구사항 전달 방식 갈등 | 이슈 재오픈 7회 |

### 3.3 🤝 환상의 케미 (12쌍)

#### 유형 1: 기술 시너지
| 인물 1 | 인물 2 | 협업 유형 | 증거 |
|--------|--------|----------|------|
| 정대현 (Backend) | 박준혁 (Backend) | 아키텍처 설계 듀오 | 대규모 리팩토링 8건 성공 |
| 조현우 (ML) | 윤지수 (Data) | ML 파이프라인 | 추천 시스템 공동 개발 |
| 김태우 (Search) | 정대현 (Backend) | 실시간 검색 | Kafka+ES 연동 프로젝트 |
| 서예린 (Infra) | 강민서 (Security) | 보안 인프라 | 제로트러스트 아키텍처 구축 |

#### 유형 2: 크로스 직군 협업
| 인물 1 | 인물 2 | 협업 유형 | 증거 |
|--------|--------|----------|------|
| 이서연 (Frontend) | 최민지 (Designer) | 디자인-개발 협업 | PR 25건, 평균 1일 머지 |
| 한지민 (Backend) | 김소영 (PM) | 기획-개발 협업 | 결제 프로젝트 5건 성공 |
| 박준혁 (Backend) | 나현성 (QA) | 개발-QA 협업 | 버그 사전 발견율 80% |
| 조현우 (ML) | 이서연 (Frontend) | ML-프론트 협업 | 추천 UI 구현 |

#### 유형 3: 멘토-멘티
| 멘토 | 멘티 | 관계 | 증거 |
|------|------|------|------|
| 박준혁 (7년차) | 김도현 (1년차) | 온보딩 멘토링 | PR 리뷰 50건, 페어 프로그래밍 |
| 정대현 (9년차) | 이준호 (2년차) | 기술 멘토링 | Kafka 교육, 공동 PR 15건 |
| 한지민 (8년차) | 백서영 (1년차) | 도메인 멘토링 | 결제 도메인 전수 |
| 서예린 (6년차) | 장우진 (2년차) | 인프라 멘토링 | K8s 교육, 장애 대응 훈련 |

### 3.4 🗣️ 커뮤니케이션 스타 (8명)

| 이름 | 팀 | 특징 | 증거 |
|------|-----|------|------|
| **김소영** | Product | 조율의 달인 | 크로스팀 프로젝트 리드 8회, 코멘트 350+ |
| **박준혁** | Platform Core | 지식 공유왕 | PR 리뷰 800건, 위키 문서 50개 |
| **임하은** | QA | 품질 커뮤니케이터 | 버그 리포트 명확성 1위, 재현 가이드 100개 |
| **최민지** | Design | 디자인 브릿지 | 개발팀 소통 원활, 디자인 토큰 표준화 |
| **나현성** | QA | 테스트 에반젤리스트 | 테스트 교육 20회, 자동화 가이드 작성 |
| **오승현** | Tech Writing | 문서화 장인 | API 문서 100개, 온보딩 가이드 |
| **정유진** | Product | 스프린트 마스터 | 스프린트 성공률 95%, 회고 진행 |
| **권도윤** | Platform Core | 테크 리더 | 기술 공유 세션 30회, ADR 작성 |

### 3.5 🚀 급성장 신입 (5명)

| 이름 | 입사 | 팀 | 성장 스토리 | 증거 |
|------|------|-----|------------|------|
| **김도현** | 2024.01 | Platform Core | 1년 만에 핵심 기여자 | PR 60건, 멘토 박준혁 |
| **이수민** | 2024.03 | Frontend Web | 프론트엔드 신성 | 성능 개선 PR 20건 |
| **박지우** | 2024.02 | ML/AI | ML 루키 | 추천 모델 개선 기여 |
| **최예진** | 2024.01 | Design | 디자인 시스템 기여 | 컴포넌트 30개 설계 |
| **장우진** | 2024.03 | Infrastructure | 인프라 신입 에이스 | 멘토 서예린과 장애 대응 |

### 3.6 🎯 도메인 전문가 (분야별)

#### 결제/금융
| 이름 | 전문 분야 | 증거 |
|------|----------|------|
| 한지민 | PG 연동, 결제 흐름 | PG 6개사 연동, 결제 장애 0건 |
| 김승우 | 정산 시스템 | 정산 정확도 99.99% |
| 이현정 | 빌링, 구독 | 구독 시스템 설계 |

#### 검색/추천
| 이름 | 전문 분야 | 증거 |
|------|----------|------|
| 김태우 | Elasticsearch | 검색 응답 100ms 이하 달성 |
| 조현우 | 추천 알고리즘 | CTR 40% 향상 |
| 박서현 | 개인화 | A/B 테스트 50회 |

#### 인프라/보안
| 이름 | 전문 분야 | 증거 |
|------|----------|------|
| 서예린 | Kubernetes | 클러스터 운영 3년, 장애 복구 시간 5분 |
| 강민서 | 보안 | ISMS 인증 리드, 취약점 50개 수정 |
| 문성훈 | 모니터링 | 옵저버빌리티 시스템 구축 |

#### 데이터
| 이름 | 전문 분야 | 증거 |
|------|----------|------|
| 윤지수 | 데이터 파이프라인 | 일 10TB 처리, Airflow DAG 100개 |
| 배준영 | 데이터 분석 | 대시보드 50개, 인사이트 리포트 |
| 송민재 | 데이터 품질 | 데이터 정합성 검증 시스템 |

### 3.7 ⚠️ 특이 케이스

#### 만능 제너럴리스트 (2명)
| 이름 | 특징 | 증거 |
|------|------|------|
| 이승기 | 풀스택 + 인프라 | Backend, Frontend, K8s 모두 PR 존재 |
| 장현우 | 개발 + 기획 | 개발자 출신 PM, 양쪽 이해도 높음 |

#### 조용한 실력자 (3명)
| 이름 | 특징 | 증거 |
|------|------|------|
| 유재훈 | 말수 적지만 코드로 증명 | 코멘트 적음, PR 품질 최상 |
| 홍서연 | 혼자 일하는 스타일 | 협업 적지만 개인 생산성 높음 |
| 안도현 | 야근 없이 성과 | 효율적, 정시 퇴근하며 성과 |

#### 번아웃 주의 (2명)
| 이름 | 상황 | 증거 |
|------|------|------|
| 김현수 | 과로 징후 | 야간 커밋 많음, PR 품질 하락 추세 |
| 이다은 | 업무 과부하 | 담당 이슈 30개 이상, 지연 증가 |

---

## 4. GitHub PR 데이터 (600개)

### 4.1 PR 테이블 컬럼

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| artifact_id | UUID | 고유 ID |
| key | string | "github:pr:1001" |
| title | string | PR 제목 |
| url | string | GitHub URL |
| author_id | UUID | 작성자 |
| author_name | string | 작성자 이름 |
| reviewer_ids | UUID[] | 리뷰어 목록 |
| reviewer_names | string | 리뷰어 이름들 |
| skills | string[] | 관련 스킬 |
| labels | string[] | PR 라벨 |
| additions | int | 추가 라인 |
| deletions | int | 삭제 라인 |
| files_changed | int | 변경 파일 수 |
| created_at | date | 생성일 |
| merged_at | date | 머지일 |
| merge_days | float | 머지까지 소요일 ⭐ |
| review_rounds | int | 리뷰 라운드 수 ⭐ |
| comments_count | int | 코멘트 수 |
| conflict_flag | boolean | 리뷰 충돌 여부 ⭐ |
| conflict_note | string | 충돌 메모 |

### 4.2 PR 분포

| 카테고리 | 개수 | 설명 |
|----------|------|------|
| feat (기능) | 250개 | 새 기능 구현 |
| fix (버그) | 150개 | 버그 수정 |
| refactor | 80개 | 리팩토링 |
| perf (성능) | 50개 | 성능 개선 |
| security | 30개 | 보안 패치 |
| docs | 20개 | 문서 |
| test | 20개 | 테스트 추가 |

### 4.3 PR 시나리오별 데이터

#### 정대현의 Kafka PR들 (40건)
```yaml
patterns:
  - "feat: Kafka {기능} 구현"
  - "fix: Kafka {문제} 해결"
  - "perf: Kafka {최적화}"

examples:
  - title: "feat: Kafka 메시지 처리 동시성 이슈 해결"
    skills: [kafka, concurrency, java]
    merge_days: 1.5
    review_rounds: 1
    reviewers: [박준혁]

  - title: "feat: Kafka Consumer 그룹 리밸런싱 최적화"
    skills: [kafka, distributed_system]
    merge_days: 2
    reviewers: [박준혁, 김태우]

  - title: "fix: Kafka 프로듀서 재시도 로직 개선으로 메시지 유실 방지"
    skills: [kafka, reliability]
    merge_days: 1
```

#### 김철수-박영호 갈등 PR들 (8건)
```yaml
- title: "refactor: 주문 서비스 구조 개선"
  author: 김철수
  reviewer: 박영호
  merge_days: 9
  review_rounds: 7
  comments_count: 45
  conflict_flag: true
  conflict_note: "클래스 네이밍 컨벤션 의견 대립"

- title: "feat: 주문 상태 머신 리팩토링"
  author: 박영호
  reviewer: 김철수
  merge_days: 8
  review_rounds: 6
  comments_count: 38
  conflict_flag: true
  conflict_note: "상태 패턴 vs 전략 패턴 논쟁"
```

#### 이서연-최민지 협업 PR들 (25건)
```yaml
- title: "feat: 상품 상세 페이지 UI 리뉴얼"
  author: 이서연
  reviewer: 최민지
  merge_days: 0.5
  review_rounds: 1
  comments_count: 5
  collaboration_note: "디자인 시안 그대로 구현, 즉시 승인"

- title: "feat: 체크아웃 플로우 UX 개선"
  author: 이서연
  reviewer: 최민지
  merge_days: 1
  collaboration_note: "사용자 테스트 피드백 즉시 반영"
```

#### 멘토-멘티 PR들 (50건)
```yaml
- title: "feat: 사용자 인증 API 구현"
  author: 김도현 (멘티)
  reviewer: 박준혁 (멘토)
  merge_days: 2
  review_rounds: 3
  comments_count: 25
  collaboration_note: "상세한 코드 리뷰 및 교육적 피드백"

- title: "refactor: 인증 로직 개선"
  author: 김도현
  reviewer: 박준혁
  merge_days: 1
  comments_count: 10
  collaboration_note: "이전 피드백 반영, 성장 확인"
```

---

## 5. Jira 이슈 데이터 (400개)

### 5.1 이슈 테이블 컬럼

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| artifact_id | UUID | 고유 ID |
| key | string | "PROJ-101" |
| title | string | 이슈 제목 |
| issue_type | string | Epic/Story/Task/Bug |
| priority | string | Critical/High/Medium/Low |
| assignee_id | UUID | 담당자 |
| reporter_id | UUID | 보고자 |
| participants | UUID[] | 참여자들 |
| comment_count | int | 코멘트 수 ⭐ |
| resolution_days | int | 해결 소요일 ⭐ |
| reopen_count | int | 재오픈 횟수 ⭐ |
| story_points | int | 스토리 포인트 |
| skills | string[] | 관련 스킬 |
| labels | string[] | 라벨 |
| sprint | string | 스프린트명 |

### 5.2 이슈 분포

| 타입 | 개수 | 주요 담당 |
|------|------|----------|
| Epic | 20개 | PM |
| Story | 180개 | 개발자 + PM |
| Task | 120개 | 모든 직군 |
| Bug | 80개 | 개발자 + QA |

### 5.3 이슈 시나리오

#### 김소영 (PM)의 대형 프로젝트
```yaml
- key: "PROJ-001"
  title: "결제 시스템 v2 리뉴얼"
  type: Epic
  assignee: 김소영
  participants: [한지민, 이서연, 최민지, 정대현, 나현성]
  comment_count: 120
  resolution_days: 90
  sub_issues: 25
  outcome: "성공적 런칭, 결제 전환율 15% 향상"
```

#### 크로스팀 이슈
```yaml
- key: "PROJ-050"
  title: "실시간 재고 알림 시스템"
  type: Story
  participants:
    - 정대현 (Kafka 구현)
    - 조현우 (ML 예측)
    - 이서연 (프론트 알림 UI)
    - 김소영 (PM 조율)
    - 서예린 (인프라 스케일링)
  comment_count: 80
  resolution_days: 30
  collaboration_score: "excellent"
```

#### 일정 충돌 이슈
```yaml
- key: "PROJ-100"
  title: "신규 프로모션 기능 개발"
  assignee: 강태현
  reporter: 윤미래 (PM)
  comment_count: 45
  reopen_count: 3
  conflict_note: "일정 vs 품질 갈등으로 3회 재논의"
```

---

## 6. 스킬 매트릭스

### 6.1 기술 스킬 (50종)

#### Backend (15종)
```
java, kotlin, python, go, nodejs, rust
spring, fastapi, django, nestjs, express, gin
graphql, grpc, rest_api
```

#### Frontend (10종)
```
react, vue, angular, nextjs, svelte
typescript, javascript, html_css
react_native, flutter
```

#### Data & ML (10종)
```
spark, airflow, kafka, flink
pytorch, tensorflow, mlflow
elasticsearch, redis, mongodb
```

#### Infrastructure (10종)
```
kubernetes, docker, terraform, ansible
aws, gcp, azure
prometheus, grafana, datadog
ci_cd
```

#### Domain (5종)
```
payment_system, billing, settlement
concurrency, distributed_system
security, compliance
```

### 6.2 소프트 스킬 (15종)

```
커뮤니케이션, 멘토링, 리더십, 문서화, 조율능력
문제해결, 창의성, 협업, 시간관리, 적응력
발표력, 갈등해결, 비즈니스이해, 고객지향, 학습능력
```

### 6.3 업무 스타일 (10종)

```
꼼꼼함, 빠른실행, 신중함, 분석적, 직관적
독립적, 협력적, 주도적, 지원적, 유연함
```

---

## 7. 협업 관계 매트릭스

### 7.1 협업 관계 컬럼

| 컬럼명 | 타입 | 설명 |
|--------|------|------|
| person_1_id | UUID | 사람 1 |
| person_1_name | string | 이름 1 |
| person_2_id | UUID | 사람 2 |
| person_2_name | string | 이름 2 |
| interaction_count | int | 상호작용 횟수 |
| pr_collaborations | int | PR 협업 수 |
| issue_collaborations | int | 이슈 협업 수 |
| avg_merge_days | float | 평균 머지 소요일 ⭐ |
| conflict_count | int | 충돌 횟수 ⭐ |
| collaboration_score | float | 협업 점수 (0-5) ⭐ |
| relationship_type | string | 관계 유형 ⭐ |
| recommendation | string | 추천 메모 ⭐ |
| evidence_summary | string | 근거 요약 |

### 7.2 관계 유형 정의

| 타입 | 기준 | 시스템 메모 |
|------|------|------------|
| `excellent` | score ≥ 4.5, conflict = 0, merge ≤ 1.5일 | "🌟 환상의 케미" |
| `great` | score ≥ 4.0, conflict ≤ 1, merge ≤ 2일 | "👍 최고의 협업" |
| `good` | score ≥ 3.5, conflict ≤ 2, merge ≤ 3일 | "✅ 원활한 협업" |
| `normal` | score ≥ 2.5 | "➖ 보통" |
| `caution` | score < 2.5 또는 conflict ≥ 3 | "⚠️ 주의 필요" |
| `conflict` | conflict ≥ 5 또는 merge ≥ 7일 | "🚨 갈등 관계" |

### 7.3 추천 메시지

```python
recommendations = {
    "excellent": "적극 추천! 최고의 시너지를 낼 수 있는 조합입니다.",
    "great": "추천합니다. 검증된 협업 이력이 있습니다.",
    "good": "좋은 조합입니다.",
    "normal": "특별한 이력이 없습니다.",
    "caution": "⚠️ 중재자 배치를 권장합니다.",
    "conflict": "🚨 같은 팀 배치를 권장하지 않습니다. 과거 {n}회 갈등 이력."
}
```

---

## 8. 시연 시나리오 (10개)

### 시나리오 1: "Kafka 전문가 찾기"
```yaml
query: "실시간 이벤트 스트리밍 시스템을 구축해야 합니다. Kafka 전문가가 필요합니다."

expected_top_3:
  - rank: 1
    name: 정대현
    score: 0.95
    skills: [kafka, distributed_system, java, concurrency]
    evidence:
      - "Kafka 관련 PR 40건 작성 (전사 1위)"
      - "동시성 이슈 해결 15건"
      - "실시간 메시징 시스템 설계 경험"
    verdict: "최고 적합자"

  - rank: 2
    name: 김태우
    score: 0.82
    evidence:
      - "Kafka-ES 연동 경험"
      - "이벤트 소싱 패턴 구현"

  - rank: 3
    name: 윤지수
    score: 0.75
    evidence:
      - "Kafka 데이터 파이프라인 구축"
```

### 시나리오 2: "결제 시스템 팀 구성 (4명)"
```yaml
query: "PG 연동 및 결제 시스템 고도화. 백엔드 2명, PM 1명, QA 1명 필요."

expected_team:
  - name: 한지민 (Backend)
    role: "결제 테크 리드"
    reason: "결제 시스템 전문가, PG 6개사 연동 경험, 결제 장애 0건"

  - name: 김승우 (Backend)
    role: "정산 담당"
    reason: "정산 시스템 전문, 한지민과 협업 점수 4.8"

  - name: 김소영 (PM)
    role: "프로젝트 리드"
    reason: "결제 프로젝트 5회 성공 경험, 한지민과 최고의 협업"

  - name: 나현성 (QA)
    role: "품질 관리"
    reason: "결제 QA 전문, 꼼꼼한 테스트 케이스"

collaboration_analysis:
  - "한지민-김소영: 🌟 환상의 케미 (협업 5회, 모두 성공)"
  - "한지민-김승우: 👍 최고의 협업 (같은 팀, 점수 4.8)"
  - "전체 팀 케미: 평균 4.5점"
```

### 시나리오 3: "위험한 조합 경고"
```yaml
query: "주문 서비스 리팩토링, 백엔드 3명 필요"

initial_candidates: [김철수, 박영호, 정대현]

warning:
  - type: "conflict_alert"
    severity: "HIGH"
    pair: [김철수, 박영호]
    message: |
      🚨 김철수-박영호 조합 주의!
      - 과거 8회의 PR 리뷰 충돌
      - 평균 머지 시간: 8.5일 (팀 평균 2일)
      - 최근 갈등: 코딩 컨벤션 의견 대립

    recommendation: |
      권장 대안:
      1. 중재자(박준혁) 추가 배치
      2. 김철수 대신 이동훈 배치 검토
      3. 명확한 코드 리뷰 가이드라인 사전 합의
```

### 시나리오 4: "신입 온보딩 팀"
```yaml
query: "신입 개발자 3명의 온보딩을 위한 멘토 매칭"

juniors: [김도현(1년차), 이수민(1년차), 장우진(1년차)]

recommended_mentors:
  - mentor: 박준혁
    mentee: 김도현
    reason: "이미 멘토링 중, PR 리뷰 50건, 성장 곡선 우수"
    evidence: "김도현 PR 품질 3개월간 40% 향상"

  - mentor: 이서연
    mentee: 이수민
    reason: "프론트엔드 전문, 멘토링 스킬 보유"
    compatibility: "높음 - 같은 팀, 기술 스택 일치"

  - mentor: 서예린
    mentee: 장우진
    reason: "기존 멘토링 진행 중, K8s 교육 성공적"
    evidence: "장우진 인프라 PR 20건 성공"
```

### 시나리오 5: "크로스 기능 팀"
```yaml
query: "ML 기반 개인화 추천 시스템 개발. 다양한 직군 필요."

expected_team:
  - name: 조현우 (ML/AI)
    role: "ML 리드"
    skills: [pytorch, recommendation, mlflow]

  - name: 윤지수 (Data)
    role: "데이터 파이프라인"
    skills: [spark, airflow, kafka]
    synergy: "조현우와 ML 파이프라인 협업 경험"

  - name: 정대현 (Backend)
    role: "API 및 실시간 처리"
    skills: [kafka, java, distributed_system]

  - name: 이서연 (Frontend)
    role: "추천 UI"
    skills: [react, typescript]
    synergy: "조현우와 추천 UI 협업 이력"

  - name: 서예린 (Infra)
    role: "ML 인프라"
    skills: [kubernetes, mlops, aws]
    synergy: "조현우와 MLOps 구축 경험"

  - name: 김소영 (PM)
    role: "프로젝트 관리"
    skills: [조율능력, 커뮤니케이션]

team_chemistry: "4.3/5.0 - 대부분 협업 이력 있음"
```

### 시나리오 6: "긴급 장애 대응팀"
```yaml
query: "결제 시스템 긴급 장애 발생. 즉시 투입 가능한 전문가 필요."

context:
  - incident_type: "결제 실패율 급증"
  - severity: "Critical"
  - affected: "전체 결제"

recommended_war_room:
  - name: 한지민
    role: "결제 시스템 진단"
    reason: "결제 전문가, 장애 대응 경험 다수"

  - name: 서예린
    role: "인프라 점검"
    reason: "K8s, 모니터링 전문"

  - name: 정대현
    role: "메시징 시스템 점검"
    reason: "Kafka 장애 대응 15회"

  - name: 강민서
    role: "보안 점검"
    reason: "보안 이슈 가능성 체크"

response_time: "평균 MTTR 15분 (이 조합 기준)"
```

### 시나리오 7: "기획자와 잘 맞는 개발자"
```yaml
query: "신규 PM이 합류합니다. 협업이 원활한 개발자를 배치해주세요."

new_pm: 신입 PM (이지영)

recommended_developers:
  - name: 박준혁
    reason: "PM과 협업 점수 평균 4.5, 요구사항 이해도 높음"
    style: "문서화 철저, 명확한 커뮤니케이션"

  - name: 한지민
    reason: "김소영 PM과 5회 프로젝트 성공"
    style: "기획 의도 파악 빠름"

avoid:
  - name: 차민혁
    reason: "이전 PM과 요구사항 전달 갈등 7회"
```

### 시나리오 8: "성능 최적화 전문팀"
```yaml
query: "서비스 전체 성능 최적화 프로젝트. 각 레이어별 전문가 필요."

expected_team:
  - name: 이서연
    layer: "Frontend"
    evidence: "번들 사이즈 50% 감소, Core Web Vitals 개선"

  - name: 김태우
    layer: "검색/쿼리"
    evidence: "ES 검색 속도 70% 개선"

  - name: 정대현
    layer: "Backend/메시징"
    evidence: "처리량 3배 향상"

  - name: 서예린
    layer: "Infrastructure"
    evidence: "오토스케일링 최적화, 비용 30% 절감"

  - name: 윤지수
    layer: "Data Pipeline"
    evidence: "배치 처리 시간 60% 단축"
```

### 시나리오 9: "리모트 친화적 팀"
```yaml
query: "해외 팀과 협업이 많은 프로젝트. 비동기 커뮤니케이션에 강한 사람."

criteria:
  - 문서화 점수 높음
  - 명확한 PR 설명
  - 이슈 코멘트 품질 우수

recommended:
  - name: 박준혁
    evidence: "PR 설명 평균 500자, 위키 문서 50개"

  - name: 오승현
    evidence: "API 문서 100개 작성, 문서화 전문"

  - name: 임하은
    evidence: "버그 리포트 명확성 1위"
```

### 시나리오 10: "스타트업 스핀오프 팀"
```yaml
query: "새로운 사내 벤처 프로젝트. 풀스택, 자기주도적, 빠른 실행력 필요."

expected_team:
  - name: 이승기
    reason: "풀스택 (BE+FE+Infra), 독립적 업무 가능"

  - name: 장현우
    reason: "개발+기획 겸비, 비즈니스 이해도"

  - name: 안도현
    reason: "효율적 업무 스타일, 빠른 실행"

  - name: 김도현
    reason: "빠른 성장, 도전적 마인드"

team_style: "린 스타트업 적합"
```

---

## 9. 데이터 검증 체크리스트

### 필수 항목
- [ ] 직원 250명 (직군별 분포 확인)
- [ ] 개발자만 GitHub ID (기획/디자인 일부 제외)
- [ ] 스타 플레이어 10명 데이터 검증
- [ ] 갈등 관계 8쌍 데이터 검증
- [ ] 환상의 케미 12쌍 데이터 검증
- [ ] GitHub PR 600개
- [ ] Jira 이슈 400개
- [ ] 스킬 매트릭스 생성
- [ ] 협업 관계 1,000개 이상
- [ ] 시연 시나리오 10개 검증

### 데이터 정합성
- [ ] 갈등 관계 PR의 merge_days가 실제로 김
- [ ] 환상 케미 PR의 merge_days가 실제로 짧음
- [ ] 스킬 신뢰도 계산 검증
- [ ] 협업 점수 계산 검증

---

## 10. 파일 구조

```
nexus_hr_mock_data.xlsx
├── 1_직원 (Persons)           # 250명
├── 2_GitHub_PR                # 600개
├── 3_Jira_이슈                # 400개
├── 4_스킬_매트릭스            # 직원별 스킬 + 신뢰도
├── 5_협업_관계                # 1,000개+ 관계
├── 6_주요_인물                # 스타, 갈등, 케미 정리
└── 7_시연_시나리오            # 10개 쿼리 & 기대 결과
```
