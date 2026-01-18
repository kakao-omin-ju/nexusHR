# Nexus HR 기획서

# **Nexus HR**

## **1\. 기획 의도**

기업에서 사람을 찾을 때의 문제는 단순한 스킬 키워드 검색으로는 **실제 문제를 해결할 수 있는 경험자**를 찾기 어렵다는 점이다.

예를 들어, "Java 개발자"는 많지만 \*\*"결제 모듈의 동시성 이슈를 실제로 해결해 본 사람"\*\*을 찾는 것은 쉽지 않다. 기존 HR 시스템과 사내 검색은 주로 이력서, 직무명, 기술 스택 나열에 머물러 있으며, \*\*업무 중 실제로 생성된 코드·이슈·리뷰라는 증거(Evidence)\*\*를 충분히 활용하지 못한다.

Nexus HR은 이 문제를 **멀티 에이전트 기반의 ‘맥락(Context) \+ 증거(Evidence)’ 중심 인재 매칭 시스템**으로 해결한다.

이 시스템은 사람을 평가하거나 감시하는 도구가 아니라,

**프로젝트 요구사항 → 검증 가능한 경험 증거 → 적합한 인재/팀 구성**  
을 연결해주는 **의사결정 보조(Copilot)** 역할을 목표로 한다.

## **2\. 핵심 포인트**

### **2.1 맥락 기반 매칭**

* 단순 키워드(언어/프레임워크)가 아닌  
* **어떤 문제를, 어떤 맥락에서, 실제로 해결했는지**를 기준으로 추천

### **2.2 Evidence-first 설계**

* 모든 추천 결과는 반드시 **PR, Jira 이슈 등 실체 근거**를 동반  
* 근거 없는 추론은 그래프와 추천 결과에 포함되지 않음

### **2.3 검증 가능한 멀티 에이전트 구조**

* 하나의 LLM이 판단하지 않음  
* **가설 생성 → 검증 → 합의 → 추천** 단계가 명확히 분리됨

### **2.4 협업 이력 기반 팀 추천**

* 개인 적합도뿐 아니라  
* \*\*함께 일한 경험(리뷰, 이슈 협업 등)\*\*을 반영한 팀 조합 제안

### **2.5 기업 환경을 고려한 안전성**

* 사적 대화(DM) 분석 없음  
* 등급/평점/감점 없음  
* 협업 데이터는 가산 요소로만 사용

## **3\. 멀티 에이전트 구성 및 역할**

### **3.1 Orchestrator Agent**

* 전체 워크플로우를 제어하는 메타 에이전트  
* 에이전트 호출 순서 관리  
* Verifier 결과에 따라 재분석 트리거

### **3.2 Ingestion Agent**

* GitHub, Jira 등의 데이터를 수집  
* 이벤트를 공통 스키마로 정규화  
* 사람(identity) 매핑 및 기본 메타데이터 부여

### **3.3 Claim Agent**

* 이벤트 데이터를 바탕으로 **스킬 가설(Skill Claim)** 생성  
* 동시에 해당 가설을 뒷받침하는 \*\*근거(Artifact)\*\*를 추출  
* 이 단계의 결과는 아직 ‘사실’이 아닌 **가설** 상태

### **3.4 Verify Agent**

* Skill Claim과 Evidence를 검토  
* 직접 구현 여부, 참여도, 근거 충분성 검증  
* 결과에 따라 claim을 verified / downgraded / rejected로 판정

이 에이전트가 Nexus HR에서 멀티 에이전트 구조를 필수로 만드는 핵심 요소

### **3.5 Collaboration Graph Agent**

* PR 리뷰, 이슈 코멘트 등 협업 이벤트를 기반으로  
* 사람 ↔ 사람 간 협업 관계를 집계  
* 협업 강도, 최근성, 근거 아티팩트를 함께 저장

### **3.6 Recruiter Agent**

* 프로젝트 요구사항을 해석  
* 개인 적합도 \+ 협업 그래프를 종합하여  
* 최적의 인재/팀 조합을 생성  
* 추천 결과와 함께 \*\*설명(근거 요약)\*\*을 동시에 생성

### **3.7 Guard Agent**

* 출력 결과에 대해 정책/윤리 검증  
* 평가·감시로 오해될 표현 제거  
* 민감 데이터 사용 여부 점검

## 

## **4\. 에이전트 흐름**

### **4.1 정기 분석(배치) 흐름**

1. Orchestrator가 배치 작업 트리거  
2. Ingestion Agent가 이벤트 수집/정규화  
3. Skill+Evidence Agent가 스킬 가설 생성  
4. Verifier Agent가 가설 검증  
5. Collaboration Agent가 협업 관계 집계  
6. 결과를 그래프/스토어에 반영

### **4.2 실시간 추천 흐름**

1. 사용자가 프로젝트 요구사항 입력  
2. Orchestrator가 그래프에서 후보 탐색  
3. Recruiter Agent가 팀 조합 생성  
4. Verifier가 결과 신뢰성 재검증  
5. Risk Guard 통과 후 최종 추천 반환

## **5\. 데이터 모델 (PostgreSQL 단일 스토어)**

### **5.1 인적 자원 및 식별 정보**

| 테이블명 | 간단 설명 | 주요 필드 및 역할 |
| :---- | :---- | :---- |
| **person** | **통합 직원 정보** | person\_id, display\_name, email, role\_title, org\_unit → 시스템의 중심이 되는 실제 직원 마스터 정보입니다 |
| **identity\_map** | **외부 계정 매핑** | person\_id, source(GitHub/Jira 등), external\_id → 파편화된 외부 서비스 계정을 한 명의 실제 직원으로 통합합니다. |

### **5.2 업무 이벤트 및 근거 데이터**

| 테이블명 | 간단 설명 | 주요 필드 및 역할 |
| :---- | :---- | :---- |
| **event\_norm** | **정규화된 활동 로그** | source, event\_type, artifact\_key, payload(JSONB), occurred\_at → 모든 원천 데이터를 표준 포맷으로 저장하며, payload에 원문을 보관합니다. |
| **artifact** | **업무 결과물 (근거)** | artifact\_id, key, artifact\_type, summary, url → PR, Issue, Commit 등 **추천의 결정적 증거**가 되는 실체 단위입니다. |

### **5.3. 관계 및 협업 그래프**

| 테이블명 | 간단 설명 | 주요 필드 및 역할 |
| :---- | :---- | :---- |
| **edge\_person\_artifact** | **기여도 그래프** | person\_id, artifact\_id, edge\_type(authored/reviewed), weight → 누가 어떤 결과물에 어느 정도 깊이로 관여했는지 정의합니다. |
| **edge\_person\_person** | **협업 관계 그래프** | src\_person\_id, dst\_person\_id, weight, evidence\_artifact\_ids → 직원 간의 협업 빈도와 강도를 저장하여 **팀 케미스트리**를 계산합니다. |

### **5.4 역량 분석 및 검증 (Explainability)**

| 테이블명 | 간단 설명 | 주요 필드 및 역할 |
| :---- | :---- | :---- |
| **skill\_claim** | **역량 가설 및 상태** | skill\_key, status(verified/rejected), confidence, verifier\_note → 에이전트가 추출한 역량의 **검증 상태**를 관리하는 핵심 테이블입니다. |
| **claim\_evidence** | **역량-근거 연결** | claim\_id, artifact\_id, strength(direct/indirect), note → 특정 역량이 왜 있다고 판단했는지 **증거(Artifact)를 연결**하는 XAI의 핵심입니다. |

---

## 

## **6\. 에이전트별 DB 적재/조회 매핑**

아래는 **각 에이전트가 어떤 테이블에 데이터를 적재(Write)하고, 어떤 테이블을 조회(Read)하는지**를 정리한 매핑이다.

### **6.1 Orchestrator Agent**

* Write  
  * (선택) 별도 테이블 없음. 실행 로그는 애플리케이션 로그로 남김.  
* Read  
  * 전 에이전트 결과를 종합하므로 **모든 테이블을 간접적으로** 참조

역할: 호출 순서/재시도/분기 제어. 데이터의 단일 소유자가 아니라 파이프라인 제어자.

---

### **6.2 Ingestion Agent**

* Write  
  * `person` : 신규 직원/표시명 업데이트(초기에는 최소 정보만)  
  * `identity_map` : source별 external\_id ↔ person 매핑 생성/업데이트  
  * `event_norm` : 정규화 이벤트 적재(원문/메타는 `payload`)  
  * `artifact` : PR/이슈/커밋을 근거 단위로 upsert  
  * `edge_person_artifact` : 작성/리뷰/코멘트 등의 기여 관계 적재  
* Read  
  * `identity_map` : external\_id를 person으로 해석하기 위해 조회  
  * `person` : 기존 person 존재 여부 확인  
  * `artifact` : 중복 upsert 방지(artifact.key 기준)

핵심 출력: “정규화 이벤트(event\_norm) \+ 근거(artifact) \+ 사람-아티팩트 엣지(edge\_person\_artifact)”

---

### **6.3 Claim Agent**

* Write  
  * `skill_claim` : 사람별 스킬 가설 생성/갱신(상태 기본 hypothesis)  
  * `claim_evidence` : claim ↔ artifact 연결(근거 링크 \+ note)  
  * (선택) `artifact.summary` : PR/이슈 요약을 생성해 저장(설명 성능/속도 개선)  
* Read  
  * `event_norm` : 스킬 시그널 추출(타입/본문/메타/페이로드)  
  * `edge_person_artifact` : 어떤 사람이 어떤 artifact에 어떤 형태로 기여했는지  
  * `artifact` : 근거 제목/URL/타입 확인 및 claim\_evidence 연결 대상 선택  
  * `skill_claim` : 기존 claim 존재 시 upsert/누적(최근성 갱신)

핵심 출력: “스킬 가설(skill\_claim)과 그 근거(claim\_evidence)가 함께 생성”

---

### **6.4 Verify Agent**

* Write  
  * `skill_claim` : status(confidence) 업데이트 (verified/downgraded/rejected)  
  * `skill_claim.verifier_note` : 판정 이유(짧게)  
* Read  
  * `skill_claim` : 검증 대상 claim 조회  
  * `claim_evidence` : claim의 근거 충분성 평가  
  * `artifact` : 근거의 유형/제목/요약/메타 확인  
  * `edge_person_artifact` : 작성자/리뷰어/참여도 등 직접성 판단 보조  
  * (선택) `event_norm` : 세부 맥락이 더 필요할 때 원문 확인

핵심 출력: “검증된 claim만 다음 단계에서 신뢰하고 사용”

---

### **6.5 Collaboration Graph Agent**

* Write  
  * `edge_person_person` : src↔dst 협업 엣지 upsert(가중치/최근성/대표 근거)  
* Read  
  * `edge_person_artifact` : 같은 artifact에 함께 관여한 사람들로 협업 이벤트 생성  
  * `artifact` : 협업 근거로 넣을 대표 artifact 선택(최근/중요)  
  * (선택) `event_norm` : 리뷰 루프/코멘트 교환 등 세부 이벤트를 가중치에 반영

설계 원칙: 협업은 감점/평가가 아닌 **가산(positive signal)** 중심으로 집계

---

### **6.6 Recruiter Agent**

* Write  
  * 기본적으로 별도 적재 없음(요청에 대한 응답 생성)  
  * (선택) 캐시/추천 히스토리가 필요하면 추후 테이블 추가 가능  
* Read  
  * `skill_claim` : verified 중심으로 후보자의 기술/경험 점수  
  * `claim_evidence` : 추천 이유에 포함할 근거 선택  
  * `artifact` : 근거 링크/요약/타입(설명 렌더링)  
  * `edge_person_person` : 팀 조합 점수(협업 가산)  
  * `person` : 출력용 표시명/팀 정보

출력: “팀 구성 \+ 각 멤버 추천 이유(근거 링크) \+ 협업 이력 근거”

---

### **6.7 Guard Agent**

* Write  
  * 기본적으로 별도 적재 없음(출력 필터링)  
* Read  
  * (주로) Recruiter가 만든 최종 응답 텍스트/구조  
  * (필요 시) `claim_evidence`, `artifact` : 근거가 실제로 존재하는지 재확인

역할: 평가/감시로 오해될 표현 제거, 민감 데이터/출처 차단, “노-에비던스 노-추천” 강제

---

## **7\. 요약**

Nexus HR은

* 사람을 점수로 평가하지 않고  
* **요구사항과 증거를 연결**하며  
* 멀티 에이전트 간 검증과 합의를 통해

기업 환경에서 신뢰 가능한 **AI 인재 매칭 Copilot**을 구현하는 것을 목표로 한다.

# 테이블 sql

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE person (  
 person\_id     UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 display\_name  TEXT NOT NULL,  
 email         TEXT,  
 org\_unit      TEXT,  
 role\_title   TEXT,  
 is\_active     BOOLEAN NOT NULL DEFAULT TRUE,  
 created\_at   TIMESTAMPTZ NOT NULL DEFAULT now(),  
 updated\_at   TIMESTAMPTZ NOT NULL DEFAULT now()  
);

CREATE UNIQUE INDEX ux\_person\_email  
 ON person(email)  
 WHERE email IS NOT NULL;

CREATE TABLE identity\_map (  
 identity\_id   UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 person\_id     UUID NOT NULL REFERENCES person(person\_id) ON DELETE CASCADE,  
 source        TEXT NOT NULL,           \-- github / jira / notion  
 external\_id   TEXT NOT NULL,           \-- github login, jira accountId  
 external\_name TEXT,  
 created\_at    TIMESTAMPTZ NOT NULL DEFAULT now(),  
 UNIQUE (source, external\_id)  
);

CREATE INDEX ix\_identity\_map\_person  
 ON identity\_map(person\_id);

CREATE TABLE event\_norm (  
 event\_id        UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 source          TEXT NOT NULL,        \-- github / jira  
 event\_type      TEXT NOT NULL,        \-- pull\_request, issue, review 등  
 actor\_person\_id UUID REFERENCES person(person\_id),  
 actor\_external\_id TEXT,  
 artifact\_key    TEXT,                \-- "github:pr:1234", "jira:ABC-123"  
 title           TEXT,  
 body            TEXT,  
 url             TEXT,  
 occurred\_at     TIMESTAMPTZ,  
 payload         JSONB NOT NULL,       \-- 원문/정규화 데이터 통합  
 created\_at      TIMESTAMPTZ NOT NULL DEFAULT now()  
);

CREATE INDEX ix\_event\_norm\_actor\_time  
 ON event\_norm(actor\_person\_id, occurred\_at DESC);

CREATE INDEX ix\_event\_norm\_type\_time  
 ON event\_norm(event\_type, occurred\_at DESC);

CREATE INDEX ix\_event\_norm\_artifact\_key  
 ON event\_norm(artifact\_key);

CREATE TABLE artifact (  
 artifact\_id   UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 source        TEXT NOT NULL,      \-- github / jira  
 artifact\_type TEXT NOT NULL,      \-- pr / issue / commit  
 external\_id   TEXT NOT NULL,      \-- PR number, issue key  
 key           TEXT NOT NULL,      \-- "github:pr:1234"  
 title         TEXT,  
 url           TEXT,  
 occurred\_at   TIMESTAMPTZ,  
 summary       TEXT,               \-- LLM 요약 (선택)  
 meta          JSONB NOT NULL DEFAULT '{}'::jsonb,  
 created\_at    TIMESTAMPTZ NOT NULL DEFAULT now(),  
 UNIQUE (key)  
);

CREATE INDEX ix\_artifact\_source\_type\_time  
 ON artifact(source, artifact\_type, occurred\_at DESC);

CREATE TABLE edge\_person\_artifact (  
 edge\_id      UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 person\_id    UUID NOT NULL REFERENCES person(person\_id) ON DELETE CASCADE,  
 artifact\_id  UUID NOT NULL REFERENCES artifact(artifact\_id) ON DELETE CASCADE,  
 edge\_type    TEXT NOT NULL,        \-- authored / reviewed / commented  
 weight       NUMERIC(6,4) NOT NULL DEFAULT 1.0,  
 occurred\_at  TIMESTAMPTZ,  
 meta         JSONB NOT NULL DEFAULT '{}'::jsonb,  
 created\_at   TIMESTAMPTZ NOT NULL DEFAULT now()  
);

CREATE INDEX ix\_edge\_pa\_person  
 ON edge\_person\_artifact(person\_id, occurred\_at DESC);

CREATE INDEX ix\_edge\_pa\_artifact  
 ON edge\_person\_artifact(artifact\_id);

CREATE INDEX ix\_edge\_pa\_type  
 ON edge\_person\_artifact(edge\_type);

CREATE TABLE edge\_person\_person (  
 edge\_id        UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 src\_person\_id  UUID NOT NULL REFERENCES person(person\_id) ON DELETE CASCADE,  
 dst\_person\_id  UUID NOT NULL REFERENCES person(person\_id) ON DELETE CASCADE,  
 window\_days    INT NOT NULL DEFAULT 180,  
 weight         NUMERIC(8,4) NOT NULL DEFAULT 0,  
 interactions   INT NOT NULL DEFAULT 0,  
 last\_seen\_at   TIMESTAMPTZ,  
 evidence\_artifact\_ids UUID\[\] NOT NULL DEFAULT '{}'::uuid\[\],  
 meta           JSONB NOT NULL DEFAULT '{}'::jsonb,  
 updated\_at     TIMESTAMPTZ NOT NULL DEFAULT now(),  
 UNIQUE (src\_person\_id, dst\_person\_id, window\_days)  
);

CREATE INDEX ix\_edge\_pp\_src  
 ON edge\_person\_person(src\_person\_id, weight DESC);

CREATE INDEX ix\_edge\_pp\_dst  
 ON edge\_person\_person(dst\_person\_id);

CREATE INDEX ix\_edge\_pp\_last\_seen  
 ON edge\_person\_person(last\_seen\_at DESC);

CREATE TABLE skill\_claim (  
 claim\_id      UUID PRIMARY KEY DEFAULT gen\_random\_uuid(),  
 person\_id     UUID NOT NULL REFERENCES person(person\_id) ON DELETE CASCADE,  
 skill\_key     TEXT NOT NULL,          \-- kafka, redis, llm\_integration  
 skill\_label   TEXT,                   \-- 출력용  
 status        TEXT NOT NULL DEFAULT 'hypothesis', \-- hypothesis/verified/downgraded/rejected  
 confidence    NUMERIC(5,4) NOT NULL DEFAULT 0,  
 verifier\_note TEXT,  
 first\_seen\_at TIMESTAMPTZ,  
 last\_seen\_at  TIMESTAMPTZ,  
 created\_at    TIMESTAMPTZ NOT NULL DEFAULT now(),  
 updated\_at    TIMESTAMPTZ NOT NULL DEFAULT now(),  
 UNIQUE (person\_id, skill\_key)  
);

CREATE INDEX ix\_skill\_claim\_person  
 ON skill\_claim(person\_id, status, confidence DESC);

CREATE INDEX ix\_skill\_claim\_skill  
 ON skill\_claim(skill\_key, status, confidence DESC);

CREATE TABLE claim\_evidence (  
 claim\_id    UUID NOT NULL REFERENCES skill\_claim(claim\_id) ON DELETE CASCADE,  
 artifact\_id UUID NOT NULL REFERENCES artifact(artifact\_id) ON DELETE CASCADE,  
 strength    TEXT NOT NULL DEFAULT 'direct',  \-- direct / indirect  
 note        TEXT,  
 created\_at  TIMESTAMPTZ NOT NULL DEFAULT now(),  
 PRIMARY KEY (claim\_id, artifact\_id)  
);

CREATE INDEX ix\_claim\_evidence\_artifact  
 ON claim\_evidence(artifact\_id);

