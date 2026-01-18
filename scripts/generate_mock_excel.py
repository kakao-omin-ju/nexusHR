#!/usr/bin/env python3
"""
Nexus HR Mock 데이터 Excel 생성 스크립트 v2
- 명세서(docs/mock_data_spec.md) 기반
- 250명 직원, 600개 PR, 400개 이슈
- 스토리가 있는 데이터 (갈등, 케미, 멘토링 등)
"""

import random
from datetime import datetime, timedelta
from uuid import uuid4
import os
from dataclasses import dataclass, field
from typing import Optional

try:
    import pandas as pd
except ImportError:
    os.system("pip install pandas openpyxl")
    import pandas as pd


# ============================================================
# 기본 데이터 정의
# ============================================================

# 한국 이름
LAST_NAMES = ["김", "이", "박", "최", "정", "강", "조", "윤", "장", "임",
              "한", "오", "서", "신", "권", "황", "안", "송", "류", "홍",
              "전", "고", "문", "양", "손", "배", "백", "허", "노", "남"]

FIRST_NAMES = ["민준", "서준", "도윤", "예준", "시우", "하준", "주원", "지호", "지후", "준서",
               "서연", "서윤", "지우", "서현", "민서", "하은", "하윤", "윤서", "지민", "채원",
               "현우", "지훈", "동현", "성호", "승민", "준혁", "승현", "시현", "유진", "수빈",
               "예린", "수아", "지아", "채은", "다은", "은서", "예은", "수민", "소율", "지윤",
               "태우", "민혁", "재민", "현서", "도현", "우진", "준영", "민재", "서진", "연우",
               "소영", "미래", "하은", "지원", "은비", "수진", "민지", "유나", "서영", "지영"]

# 팀 구성
TEAMS = {
    "Platform Core": {"size": 20, "roles": ["backend_developer", "devops"]},
    "Payment": {"size": 18, "roles": ["backend_developer", "qa"]},
    "Commerce": {"size": 18, "roles": ["backend_developer", "frontend_developer"]},
    "Search": {"size": 12, "roles": ["backend_developer", "data_engineer"]},
    "Frontend Web": {"size": 15, "roles": ["frontend_developer"]},
    "Frontend Mobile": {"size": 12, "roles": ["frontend_developer"]},
    "Data Platform": {"size": 15, "roles": ["data_engineer", "backend_developer"]},
    "ML/AI": {"size": 15, "roles": ["ml_engineer", "data_engineer"]},
    "Infrastructure": {"size": 15, "roles": ["devops", "security"]},
    "Security": {"size": 10, "roles": ["security", "backend_developer"]},
    "Growth": {"size": 12, "roles": ["backend_developer", "frontend_developer", "data_engineer"]},
    "Design": {"size": 20, "roles": ["designer"]},
    "QA": {"size": 20, "roles": ["qa"]},
    "Product": {"size": 30, "roles": ["pm"]},
    "Tech Writing": {"size": 10, "roles": ["tech_writer"]},
}

# 직군별 정보
ROLE_TYPES = {
    "backend_developer": {"has_github": True, "titles": ["Engineer", "Senior Engineer", "Staff Engineer", "Principal Engineer"]},
    "frontend_developer": {"has_github": True, "titles": ["Engineer", "Senior Engineer", "Staff Engineer"]},
    "devops": {"has_github": True, "titles": ["DevOps Engineer", "Senior DevOps Engineer", "SRE", "Staff SRE"]},
    "data_engineer": {"has_github": True, "titles": ["Data Engineer", "Senior Data Engineer", "Staff Data Engineer"]},
    "ml_engineer": {"has_github": True, "titles": ["ML Engineer", "Senior ML Engineer", "Staff ML Engineer"]},
    "security": {"has_github": True, "titles": ["Security Engineer", "Senior Security Engineer"]},
    "pm": {"has_github": False, "titles": ["PM", "Senior PM", "Product Owner", "Group PM"]},
    "designer": {"has_github": False, "titles": ["Designer", "Senior Designer", "Lead Designer"]},  # 일부만
    "qa": {"has_github": False, "titles": ["QA Engineer", "Senior QA Engineer", "QA Lead"]},  # 일부만
    "tech_writer": {"has_github": False, "titles": ["Technical Writer", "Senior Technical Writer"]},  # 일부만
}

# 기술 스킬
TECH_SKILLS = {
    "backend": ["java", "kotlin", "python", "go", "nodejs", "rust", "spring", "fastapi", "django", "nestjs", "express"],
    "frontend": ["react", "vue", "angular", "nextjs", "typescript", "svelte", "react_native", "flutter"],
    "data": ["spark", "airflow", "kafka", "flink", "elasticsearch", "redis", "mongodb", "postgresql", "mysql"],
    "ml": ["pytorch", "tensorflow", "mlflow", "sklearn", "recommendation", "nlp", "llm_integration"],
    "infra": ["kubernetes", "docker", "terraform", "ansible", "aws", "gcp", "azure", "prometheus", "grafana"],
    "domain": ["payment_system", "billing", "settlement", "concurrency", "distributed_system", "security", "compliance"],
}

# 소프트 스킬
SOFT_SKILLS = ["커뮤니케이션", "멘토링", "리더십", "문서화", "조율능력", "문제해결", "협업", "시간관리", "발표력", "학습능력"]

# 업무 스타일
WORK_STYLES = ["꼼꼼함", "빠른실행", "신중함", "분석적", "직관적", "독립적", "협력적", "주도적", "유연함"]

# PR 템플릿
PR_TEMPLATES = [
    ("feat: {skill} 기반 {feature} 구현", ["feature"]),
    ("fix: {skill} {issue} 버그 수정", ["bugfix"]),
    ("refactor: {skill} 코드 리팩토링", ["refactor"]),
    ("perf: {skill} 성능 최적화", ["performance"]),
    ("feat: {skill} API 엔드포인트 추가", ["feature", "api"]),
    ("fix: {skill} 메모리 누수 해결", ["bugfix", "performance"]),
    ("feat: {skill} 모니터링 대시보드 추가", ["feature", "monitoring"]),
    ("security: {skill} 보안 취약점 패치", ["security"]),
    ("feat: {skill} 캐시 레이어 도입", ["feature", "performance"]),
    ("fix: {skill} 동시성 이슈 해결", ["bugfix", "concurrency"]),
    ("feat: {skill} 배치 처리 파이프라인 구축", ["feature", "data"]),
    ("refactor: {skill} 마이크로서비스 분리", ["refactor", "architecture"]),
    ("feat: {skill} 실시간 알림 시스템", ["feature", "realtime"]),
    ("test: {skill} 테스트 커버리지 향상", ["test"]),
    ("docs: {skill} API 문서 업데이트", ["docs"]),
]

FEATURES = ["사용자 인증", "결제 처리", "주문 관리", "재고 시스템", "알림 서비스", "검색 엔진",
            "추천 시스템", "데이터 분석", "로그 수집", "모니터링", "배포 자동화", "API 게이트웨이"]

ISSUES = ["트랜잭션 롤백", "타임아웃", "커넥션 풀", "메모리 릭", "레이스 컨디션", "데이터 정합성"]

# Jira 템플릿
JIRA_TEMPLATES = [
    "{team} {feature} 시스템 구축",
    "{feature} 성능 최적화",
    "{skill} 기반 {feature} 개선",
    "{team} 인프라 현대화",
    "{feature} 보안 강화",
    "{feature} 사용자 경험 개선",
]


# ============================================================
# 주요 인물 정의 (스토리용)
# ============================================================

@dataclass
class SpecialPerson:
    name: str
    team: str
    role_type: str
    role_title: str
    github_id: str
    skills: list
    soft_skills: list
    years_exp: int
    special_type: str  # star, conflict, chemistry, communicator, rookie
    notes: str = ""


# 스타 플레이어
STAR_PLAYERS = [
    SpecialPerson("정대현", "Platform Core", "backend_developer", "Principal Engineer", "daehyun-jung",
                  ["kafka", "java", "concurrency", "distributed_system"], ["문제해결", "멘토링"], 9, "star", "Kafka 전문가"),
    SpecialPerson("한지민", "Payment", "backend_developer", "Staff Engineer", "jimin-han",
                  ["payment_system", "java", "spring", "postgresql"], ["꼼꼼함", "문서화"], 8, "star", "결제 시스템 전문가"),
    SpecialPerson("이서연", "Frontend Web", "frontend_developer", "Staff Engineer", "seoyeon-lee",
                  ["react", "typescript", "nextjs", "performance"], ["협업", "커뮤니케이션"], 6, "star", "React 성능 전문가"),
    SpecialPerson("박준혁", "Platform Core", "backend_developer", "Principal Engineer", "junhyuk-park",
                  ["java", "spring", "architecture", "distributed_system"], ["멘토링", "리더십", "문서화"], 10, "star", "코드 리뷰왕"),
    SpecialPerson("최민지", "Design", "designer", "Lead Designer", "minji-choi",
                  ["ux", "ui", "figma", "design_system"], ["커뮤니케이션", "협업"], 7, "star", "UX 전문가"),
    SpecialPerson("조현우", "ML/AI", "ml_engineer", "Staff ML Engineer", "hyunwoo-cho",
                  ["pytorch", "recommendation", "mlflow", "python"], ["분석적", "문제해결"], 7, "star", "추천 시스템 전문가"),
    SpecialPerson("서예린", "Infrastructure", "devops", "Staff SRE", "yerin-seo",
                  ["kubernetes", "aws", "terraform", "prometheus"], ["꼼꼼함", "시간관리"], 6, "star", "K8s 마스터"),
    SpecialPerson("김태우", "Search", "backend_developer", "Staff Engineer", "taewoo-kim",
                  ["elasticsearch", "java", "redis", "performance"], ["분석적", "문제해결"], 7, "star", "검색 전문가"),
    SpecialPerson("윤지수", "Data Platform", "data_engineer", "Staff Data Engineer", "jisoo-yoon",
                  ["spark", "airflow", "kafka", "python"], ["꼼꼼함", "문서화"], 6, "star", "파이프라인 아키텍트"),
    SpecialPerson("강민서", "Security", "security", "Senior Security Engineer", "minseo-kang",
                  ["security", "compliance", "aws", "kubernetes"], ["꼼꼼함", "분석적"], 5, "star", "보안 전문가"),
]

# 갈등 관계
CONFLICT_PAIRS = [
    ("김철수", "박영호", "코드 스타일 충돌", "PR 리뷰 충돌 8회, 평균 머지 9일"),
    ("이동훈", "장서준", "아키텍처 방향성 충돌", "설계 리뷰 5회 reject"),
    ("윤미래", "강태현", "일정 vs 품질 갈등", "스프린트 마감 충돌 6회"),
    ("송지원", "나현성", "릴리즈 vs 품질", "QA 블로커로 3회 연기"),
    ("신동욱", "오세진", "배포 장애 책임", "포스트모템 3회 논쟁"),
    ("허재민", "문성훈", "성능 이슈 원인", "인프라 vs 코드 논쟁"),
    ("임수빈", "황지훈", "디자인 피드백 방식", "디자인 리뷰 충돌"),
    ("고은비", "차민혁", "요구사항 전달 방식", "이슈 재오픈 7회"),
]

# 환상의 케미
CHEMISTRY_PAIRS = [
    ("정대현", "박준혁", "아키텍처 설계 듀오", "대규모 리팩토링 8건 성공"),
    ("조현우", "윤지수", "ML 파이프라인", "추천 시스템 공동 개발"),
    ("김태우", "정대현", "실시간 검색", "Kafka+ES 연동"),
    ("서예린", "강민서", "보안 인프라", "제로트러스트 구축"),
    ("이서연", "최민지", "디자인-개발", "PR 25건, 평균 1일 머지"),
    ("한지민", "김소영", "기획-개발", "결제 프로젝트 5회 성공"),
    ("박준혁", "나현성", "개발-QA", "버그 사전 발견율 80%"),
    ("조현우", "이서연", "ML-프론트", "추천 UI 구현"),
    ("박준혁", "김도현", "멘토-멘티", "PR 리뷰 50건, 성장 우수"),
    ("정대현", "이준호", "기술 멘토링", "Kafka 교육"),
    ("한지민", "백서영", "도메인 멘토링", "결제 도메인 전수"),
    ("서예린", "장우진", "인프라 멘토링", "K8s 교육"),
]

# 커뮤니케이션 스타
COMMUNICATORS = [
    SpecialPerson("김소영", "Product", "pm", "Group PM", None,
                  [], ["커뮤니케이션", "조율능력", "리더십"], 8, "communicator", "조율의 달인"),
    SpecialPerson("임하은", "QA", "qa", "QA Lead", None,
                  ["test_automation"], ["커뮤니케이션", "문서화", "꼼꼼함"], 5, "communicator", "품질 커뮤니케이터"),
    SpecialPerson("나현성", "QA", "qa", "Senior QA Engineer", "hyunsung-na",
                  ["test_automation", "ci_cd"], ["커뮤니케이션", "협업"], 4, "communicator", "테스트 에반젤리스트"),
    SpecialPerson("오승현", "Tech Writing", "tech_writer", "Senior Technical Writer", None,
                  ["documentation"], ["문서화", "커뮤니케이션"], 5, "communicator", "문서화 장인"),
    SpecialPerson("정유진", "Product", "pm", "Senior PM", None,
                  [], ["조율능력", "시간관리", "리더십"], 6, "communicator", "스프린트 마스터"),
    SpecialPerson("권도윤", "Platform Core", "backend_developer", "Staff Engineer", "doyoon-kwon",
                  ["java", "spring", "architecture"], ["리더십", "발표력", "멘토링"], 7, "communicator", "테크 리더"),
]

# 신입 에이스
ROOKIES = [
    SpecialPerson("김도현", "Platform Core", "backend_developer", "Engineer", "dohyun-kim",
                  ["java", "spring", "kotlin"], ["학습능력", "협업"], 1, "rookie", "빠른 성장"),
    SpecialPerson("이수민", "Frontend Web", "frontend_developer", "Engineer", "sumin-lee",
                  ["react", "typescript"], ["학습능력", "꼼꼼함"], 1, "rookie", "프론트 신성"),
    SpecialPerson("박지우", "ML/AI", "ml_engineer", "Engineer", "jiwoo-park",
                  ["pytorch", "python"], ["분석적", "학습능력"], 1, "rookie", "ML 루키"),
    SpecialPerson("최예진", "Design", "designer", "Designer", None,
                  ["figma", "ui"], ["창의성", "협업"], 1, "rookie", "디자인 시스템 기여"),
    SpecialPerson("장우진", "Infrastructure", "devops", "DevOps Engineer", "woojin-jang",
                  ["kubernetes", "docker", "aws"], ["학습능력", "꼼꼼함"], 1, "rookie", "인프라 신입 에이스"),
]


# ============================================================
# 데이터 생성 클래스
# ============================================================

class MockDataGenerator:
    def __init__(self):
        self.persons = []
        self.person_map = {}  # name -> person dict
        self.used_names = set()
        self.used_github_ids = set()

    def generate_unique_name(self) -> str:
        """고유한 한글 이름 생성"""
        while True:
            name = random.choice(LAST_NAMES) + random.choice(FIRST_NAMES)
            if name not in self.used_names:
                self.used_names.add(name)
                return name

    def generate_github_id(self, name: str) -> str:
        """영문 GitHub ID 생성"""
        # 간단한 로마자 변환 (실제로는 더 정교해야 함)
        romanized = name.lower().replace("김", "kim-").replace("이", "lee-").replace("박", "park-")
        romanized = romanized.replace("최", "choi-").replace("정", "jung-").replace("강", "kang-")
        romanized = romanized.replace("조", "cho-").replace("윤", "yoon-").replace("장", "jang-")
        romanized = romanized.replace("임", "lim-").replace("한", "han-").replace("오", "oh-")
        romanized = romanized.replace("서", "seo-").replace("신", "shin-").replace("권", "kwon-")
        romanized = romanized.replace("황", "hwang-").replace("안", "ahn-").replace("송", "song-")
        romanized = romanized.replace("류", "ryu-").replace("홍", "hong-").replace("전", "jeon-")
        romanized = romanized.replace("고", "ko-").replace("문", "moon-").replace("양", "yang-")
        romanized = romanized.replace("손", "son-").replace("배", "bae-").replace("백", "baek-")
        romanized = romanized.replace("허", "huh-").replace("노", "noh-").replace("남", "nam-")

        # 이름 부분 처리
        for first in FIRST_NAMES:
            if first in name:
                eng_first = first.lower()
                # 간단한 매핑
                mapping = {
                    "민준": "minjun", "서준": "seojun", "도윤": "doyoon", "예준": "yejun",
                    "시우": "siwoo", "하준": "hajun", "주원": "juwon", "지호": "jiho",
                    "지후": "jihoo", "준서": "junseo", "서연": "seoyeon", "서윤": "seoyoon",
                    "지우": "jiwoo", "서현": "seohyun", "민서": "minseo", "하은": "haeun",
                    "하윤": "hayoon", "윤서": "yoonseo", "지민": "jimin", "채원": "chaewon",
                    "현우": "hyunwoo", "지훈": "jihoon", "동현": "donghyun", "성호": "sungho",
                    "승민": "seungmin", "준혁": "junhyuk", "승현": "seunghyun", "시현": "sihyun",
                    "유진": "yujin", "수빈": "subin", "예린": "yerin", "수아": "sua",
                    "지아": "jia", "채은": "chaeeun", "다은": "daeun", "은서": "eunseo",
                    "예은": "yeeun", "수민": "sumin", "소율": "soyul", "지윤": "jiyoon",
                    "태우": "taewoo", "민혁": "minhyuk", "재민": "jaemin", "현서": "hyunseo",
                    "도현": "dohyun", "우진": "woojin", "준영": "junyoung", "민재": "minjae",
                    "서진": "seojin", "연우": "yeonwoo", "소영": "soyoung", "미래": "mirae",
                    "지원": "jiwon", "은비": "eunbi", "수진": "sujin", "민지": "minji",
                    "유나": "yuna", "서영": "seoyoung", "지영": "jiyoung",
                }
                eng_first = mapping.get(first, first.lower())
                romanized = romanized + eng_first
                break

        # 중복 방지
        base_id = romanized.strip("-")
        github_id = base_id
        counter = 1
        while github_id in self.used_github_ids:
            github_id = f"{base_id}{counter}"
            counter += 1

        self.used_github_ids.add(github_id)
        return github_id

    def create_special_persons(self):
        """주요 인물들 생성"""
        all_special = STAR_PLAYERS + COMMUNICATORS + ROOKIES

        for sp in all_special:
            person = {
                "person_id": str(uuid4()),
                "display_name": sp.name,
                "email": f"{self.generate_github_id(sp.name).replace('-', '.')}@company.com" if sp.github_id else f"{sp.name.lower()}@company.com",
                "org_unit": sp.team,
                "role_type": sp.role_type,
                "role_title": sp.role_title,
                "github_id": sp.github_id,
                "jira_id": f"jira-{sp.github_id}" if sp.github_id else f"jira-{sp.name}",
                "join_date": (datetime.now() - timedelta(days=sp.years_exp * 365 + random.randint(0, 180))).strftime("%Y-%m-%d"),
                "years_of_exp": sp.years_exp,
                "primary_skills": ", ".join(sp.skills) if sp.skills else "",
                "soft_skills": ", ".join(sp.soft_skills),
                "work_style": random.choice(WORK_STYLES),
                "is_active": True,
                "special_type": sp.special_type,
                "notes": sp.notes,
            }
            self.persons.append(person)
            self.person_map[sp.name] = person
            self.used_names.add(sp.name)
            if sp.github_id:
                self.used_github_ids.add(sp.github_id)

    def create_conflict_persons(self):
        """갈등 관계 인물들 생성"""
        conflict_names = set()
        for p1, p2, _, _ in CONFLICT_PAIRS:
            conflict_names.add(p1)
            conflict_names.add(p2)

        for name in conflict_names:
            if name in self.person_map:
                continue

            # 역할 결정 (이름에서 힌트)
            if "미래" in name or "지원" in name or "은비" in name:
                role_type, team = "pm", "Product"
            elif "수빈" in name or "현성" in name or "하은" in name:
                role_type, team = "qa", "QA"
            elif "동욱" in name or "성훈" in name:
                role_type, team = "devops", "Infrastructure"
            elif "수빈" in name:
                role_type, team = "designer", "Design"
            else:
                role_type, team = "backend_developer", random.choice(["Platform Core", "Commerce", "Payment"])

            has_github = ROLE_TYPES[role_type]["has_github"]
            github_id = self.generate_github_id(name) if has_github else None

            person = {
                "person_id": str(uuid4()),
                "display_name": name,
                "email": f"{github_id.replace('-', '.') if github_id else name.lower()}@company.com",
                "org_unit": team,
                "role_type": role_type,
                "role_title": random.choice(ROLE_TYPES[role_type]["titles"]),
                "github_id": github_id,
                "jira_id": f"jira-{github_id}" if github_id else f"jira-{name}",
                "join_date": (datetime.now() - timedelta(days=random.randint(365, 2000))).strftime("%Y-%m-%d"),
                "years_of_exp": random.randint(3, 8),
                "primary_skills": ", ".join(random.sample(TECH_SKILLS["backend"] + TECH_SKILLS["infra"], 3)) if has_github else "",
                "soft_skills": ", ".join(random.sample(SOFT_SKILLS, 2)),
                "work_style": random.choice(WORK_STYLES),
                "is_active": True,
                "special_type": "conflict",
                "notes": "갈등 관계 인물",
            }
            self.persons.append(person)
            self.person_map[name] = person
            self.used_names.add(name)

    def create_remaining_persons(self, target_count: int = 250):
        """나머지 일반 직원 생성"""
        current_count = len(self.persons)
        remaining = target_count - current_count

        # 팀별로 분배
        team_targets = {}
        total_team_size = sum(t["size"] for t in TEAMS.values())

        for team, info in TEAMS.items():
            team_targets[team] = max(1, int(remaining * info["size"] / total_team_size))

        for team, target in team_targets.items():
            team_info = TEAMS[team]
            current_team_count = len([p for p in self.persons if p["org_unit"] == team])
            needed = target - current_team_count

            for _ in range(max(0, needed)):
                if len(self.persons) >= target_count:
                    break

                name = self.generate_unique_name()
                role_type = random.choice(team_info["roles"])
                role_info = ROLE_TYPES[role_type]

                # GitHub ID (개발자만)
                has_github = role_info["has_github"]
                if role_type in ["designer", "qa", "tech_writer"]:
                    has_github = random.random() < 0.3  # 30%만

                github_id = self.generate_github_id(name) if has_github else None

                # 스킬 결정
                if role_type == "backend_developer":
                    skills = random.sample(TECH_SKILLS["backend"], 3) + random.sample(TECH_SKILLS["data"], 1)
                elif role_type == "frontend_developer":
                    skills = random.sample(TECH_SKILLS["frontend"], 3)
                elif role_type == "devops":
                    skills = random.sample(TECH_SKILLS["infra"], 4)
                elif role_type == "data_engineer":
                    skills = random.sample(TECH_SKILLS["data"], 3) + random.sample(TECH_SKILLS["backend"][:3], 1)
                elif role_type == "ml_engineer":
                    skills = random.sample(TECH_SKILLS["ml"], 3) + ["python"]
                elif role_type == "security":
                    skills = ["security"] + random.sample(TECH_SKILLS["infra"], 2)
                else:
                    skills = []

                years_exp = random.choices([1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
                                          weights=[15, 15, 15, 12, 10, 10, 8, 6, 5, 4])[0]

                person = {
                    "person_id": str(uuid4()),
                    "display_name": name,
                    "email": f"{github_id.replace('-', '.') if github_id else name.lower()}@company.com",
                    "org_unit": team,
                    "role_type": role_type,
                    "role_title": random.choice(role_info["titles"]),
                    "github_id": github_id,
                    "jira_id": f"jira-{github_id}" if github_id else f"jira-{name}",
                    "join_date": (datetime.now() - timedelta(days=years_exp * 365 + random.randint(0, 180))).strftime("%Y-%m-%d"),
                    "years_of_exp": years_exp,
                    "primary_skills": ", ".join(skills),
                    "soft_skills": ", ".join(random.sample(SOFT_SKILLS, random.randint(1, 3))),
                    "work_style": random.choice(WORK_STYLES),
                    "is_active": True,
                    "special_type": "normal",
                    "notes": "",
                }
                self.persons.append(person)
                self.person_map[name] = person

    def generate_persons(self) -> pd.DataFrame:
        """전체 직원 데이터 생성"""
        self.create_special_persons()
        self.create_conflict_persons()
        self.create_remaining_persons(250)
        return pd.DataFrame(self.persons)

    def generate_github_prs(self, count: int = 1500) -> pd.DataFrame:
        """GitHub PR 데이터 생성 (풍부한 데이터)"""
        prs = []
        base_date = datetime.now() - timedelta(days=365)

        # GitHub ID가 있는 사람들만
        developers = [p for p in self.persons if p["github_id"]]

        # 스타 플레이어별 전문 PR 생성
        star_prs = self._generate_star_prs(base_date)
        prs.extend(star_prs)

        # 갈등 PR 생성
        conflict_prs = self._generate_conflict_prs(base_date)
        prs.extend(conflict_prs)

        # 케미 PR 생성
        chemistry_prs = self._generate_chemistry_prs(base_date)
        prs.extend(chemistry_prs)

        # 각 개발자별 최소 PR 보장 (최소 8개씩)
        developer_pr_count = {d["person_id"]: 0 for d in developers}
        for pr in prs:
            if pr["author_id"] in developer_pr_count:
                developer_pr_count[pr["author_id"]] += 1

        min_prs_per_dev = 8
        for dev in developers:
            current_count = developer_pr_count.get(dev["person_id"], 0)
            needed = max(0, min_prs_per_dev - current_count)

            for i in range(needed):
                pr = self._create_pr_for_developer(dev, developers, base_date, len(prs))
                prs.append(pr)

        # 나머지 일반 PR 생성
        remaining = count - len(prs)
        for i in range(max(0, remaining)):
            author = random.choice(developers)
            pr = self._create_pr_for_developer(author, developers, base_date, len(prs))
            prs.append(pr)

        return pd.DataFrame(prs)

    def _create_pr_for_developer(self, author: dict, all_developers: list, base_date: datetime, pr_index: int) -> dict:
        """개발자를 위한 PR 생성"""
        other_devs = [d for d in all_developers if d["person_id"] != author["person_id"]]
        reviewers = random.sample(other_devs, min(random.randint(1, 3), len(other_devs))) if other_devs else []

        # 스킬 기반 PR 생성 - 모든 스킬을 골고루 사용
        author_skills = author["primary_skills"].split(", ") if author["primary_skills"] else ["java"]
        author_skills = [s.strip() for s in author_skills if s.strip()]
        if not author_skills:
            author_skills = ["java"]

        # 여러 스킬을 순환하며 사용
        skill = author_skills[pr_index % len(author_skills)]

        template, tags = random.choice(PR_TEMPLATES)
        title = template.format(
            skill=skill.replace("_", " ").title(),
            feature=random.choice(FEATURES),
            issue=random.choice(ISSUES)
        )

        created_at = base_date + timedelta(days=random.randint(0, 365))
        merge_days = random.choices([0.5, 1, 1.5, 2, 2.5, 3, 4, 5],
                                    weights=[15, 25, 20, 15, 10, 8, 5, 2])[0]

        # 스킬 필드에 여러 스킬 포함 (검증에 유용)
        skills_for_pr = [skill]
        if len(author_skills) > 1 and random.random() < 0.5:
            skills_for_pr.append(random.choice([s for s in author_skills if s != skill]))

        return {
            "artifact_id": str(uuid4()),
            "key": f"github:pr:{5000 + pr_index}",
            "source": "github",
            "artifact_type": "pr",
            "title": title,
            "url": f"https://github.com/company/repo/pull/{5000 + pr_index}",
            "author_id": author["person_id"],
            "author_name": author["display_name"],
            "reviewer_ids": "|".join([r["person_id"] for r in reviewers]),
            "reviewer_names": ", ".join([r["display_name"] for r in reviewers]),
            "skills": ", ".join(skills_for_pr),
            "labels": ", ".join(tags),
            "additions": random.randint(20, 500),
            "deletions": random.randint(5, 200),
            "files_changed": random.randint(1, 20),
            "created_at": created_at.strftime("%Y-%m-%d"),
            "merged_at": (created_at + timedelta(days=merge_days)).strftime("%Y-%m-%d"),
            "merge_days": merge_days,
            "review_rounds": random.randint(1, 3),
            "comments_count": random.randint(2, 20),
            "conflict_flag": False,
            "conflict_note": "",
        }

    def _generate_star_prs(self, base_date: datetime) -> list:
        """스타 플레이어 전문 PR 생성"""
        prs = []

        # 정대현 - Kafka PR 40건
        daehyun = self.person_map.get("정대현")
        if daehyun:
            kafka_titles = [
                "feat: Kafka 메시지 처리 동시성 이슈 해결",
                "feat: Kafka Consumer 그룹 리밸런싱 최적화",
                "fix: Kafka 프로듀서 재시도 로직 개선",
                "perf: Kafka 파티션 할당 전략 최적화",
                "feat: Kafka Streams 기반 실시간 집계 구현",
                "fix: Kafka 오프셋 커밋 실패 처리",
                "feat: Kafka Connect 커넥터 개발",
                "perf: Kafka 배치 전송 최적화로 처리량 3배 향상",
            ]
            reviewers = [self.person_map.get("박준혁"), self.person_map.get("김태우")]
            reviewers = [r for r in reviewers if r]

            for i, title in enumerate(kafka_titles * 5):  # 40개
                if i >= 40:
                    break
                created_at = base_date + timedelta(days=random.randint(0, 365))
                pr = {
                    "artifact_id": str(uuid4()),
                    "key": f"github:pr:{2000 + i}",
                    "source": "github",
                    "artifact_type": "pr",
                    "title": title,
                    "url": f"https://github.com/company/repo/pull/{2000 + i}",
                    "author_id": daehyun["person_id"],
                    "author_name": daehyun["display_name"],
                    "reviewer_ids": "|".join([r["person_id"] for r in reviewers]) if reviewers else "",
                    "reviewer_names": ", ".join([r["display_name"] for r in reviewers]) if reviewers else "",
                    "skills": "kafka",
                    "labels": "feature, messaging",
                    "additions": random.randint(100, 600),
                    "deletions": random.randint(20, 150),
                    "files_changed": random.randint(3, 15),
                    "created_at": created_at.strftime("%Y-%m-%d"),
                    "merged_at": (created_at + timedelta(days=random.uniform(1, 2))).strftime("%Y-%m-%d"),
                    "merge_days": round(random.uniform(1, 2), 1),
                    "review_rounds": 1,
                    "comments_count": random.randint(3, 10),
                    "conflict_flag": False,
                    "conflict_note": "",
                }
                prs.append(pr)

        # 한지민 - 결제 PR 35건
        jimin = self.person_map.get("한지민")
        if jimin:
            payment_titles = [
                "feat: PG사 결제 연동 API 구현",
                "fix: 결제 트랜잭션 롤백 버그 수정",
                "feat: 정산 배치 시스템 구축",
                "security: 결제 데이터 암호화 강화",
                "feat: 구독 결제 자동 갱신 구현",
                "fix: 결제 실패 시 재시도 로직 개선",
                "perf: 결제 처리 성능 최적화",
            ]
            for i, title in enumerate(payment_titles * 5):
                if i >= 35:
                    break
                created_at = base_date + timedelta(days=random.randint(0, 365))
                pr = {
                    "artifact_id": str(uuid4()),
                    "key": f"github:pr:{2100 + i}",
                    "source": "github",
                    "artifact_type": "pr",
                    "title": title,
                    "url": f"https://github.com/company/repo/pull/{2100 + i}",
                    "author_id": jimin["person_id"],
                    "author_name": jimin["display_name"],
                    "reviewer_ids": "",
                    "reviewer_names": "",
                    "skills": "payment_system",
                    "labels": "feature, payment",
                    "additions": random.randint(80, 400),
                    "deletions": random.randint(10, 100),
                    "files_changed": random.randint(2, 12),
                    "created_at": created_at.strftime("%Y-%m-%d"),
                    "merged_at": (created_at + timedelta(days=random.uniform(1, 2.5))).strftime("%Y-%m-%d"),
                    "merge_days": round(random.uniform(1, 2.5), 1),
                    "review_rounds": random.randint(1, 2),
                    "comments_count": random.randint(3, 12),
                    "conflict_flag": False,
                    "conflict_note": "",
                }
                prs.append(pr)

        return prs

    def _generate_conflict_prs(self, base_date: datetime) -> list:
        """갈등 관계 PR 생성 (머지 시간 길고, 리뷰 라운드 많음)"""
        prs = []

        for p1_name, p2_name, conflict_type, _ in CONFLICT_PAIRS:
            p1 = self.person_map.get(p1_name)
            p2 = self.person_map.get(p2_name)

            if not p1 or not p2 or not p1.get("github_id") or not p2.get("github_id"):
                continue

            conflict_titles = [
                f"refactor: 서비스 구조 개선 - {conflict_type}",
                f"feat: 새로운 기능 구현 - {conflict_type}",
                f"fix: 버그 수정 및 리팩토링",
                f"refactor: 코드 품질 개선",
            ]

            for i in range(8):  # 각 쌍당 8개 PR
                author = p1 if i % 2 == 0 else p2
                reviewer = p2 if i % 2 == 0 else p1

                created_at = base_date + timedelta(days=random.randint(0, 365))
                merge_days = random.uniform(7, 12)  # 긴 머지 시간

                pr = {
                    "artifact_id": str(uuid4()),
                    "key": f"github:pr:{3000 + len(prs)}",
                    "source": "github",
                    "artifact_type": "pr",
                    "title": random.choice(conflict_titles),
                    "url": f"https://github.com/company/repo/pull/{3000 + len(prs)}",
                    "author_id": author["person_id"],
                    "author_name": author["display_name"],
                    "reviewer_ids": reviewer["person_id"],
                    "reviewer_names": reviewer["display_name"],
                    "skills": random.choice(["java", "spring", "architecture"]),
                    "labels": "refactor, needs-discussion",
                    "additions": random.randint(100, 500),
                    "deletions": random.randint(50, 300),
                    "files_changed": random.randint(5, 20),
                    "created_at": created_at.strftime("%Y-%m-%d"),
                    "merged_at": (created_at + timedelta(days=merge_days)).strftime("%Y-%m-%d"),
                    "merge_days": round(merge_days, 1),
                    "review_rounds": random.randint(5, 8),  # 많은 리뷰 라운드
                    "comments_count": random.randint(30, 60),  # 많은 코멘트
                    "conflict_flag": True,
                    "conflict_note": conflict_type,
                }
                prs.append(pr)

        return prs

    def _generate_chemistry_prs(self, base_date: datetime) -> list:
        """케미 좋은 관계 PR 생성 (머지 빠름)"""
        prs = []

        for p1_name, p2_name, chemistry_type, _ in CHEMISTRY_PAIRS:
            p1 = self.person_map.get(p1_name)
            p2 = self.person_map.get(p2_name)

            if not p1 or not p2:
                continue

            # 둘 중 GitHub ID가 있는 사람이 author
            if p1.get("github_id"):
                author, reviewer = p1, p2
            elif p2.get("github_id"):
                author, reviewer = p2, p1
            else:
                continue

            chemistry_titles = [
                f"feat: {chemistry_type} 관련 기능 구현",
                f"feat: 협업 프로젝트 - {chemistry_type}",
                f"refactor: {chemistry_type} 개선",
            ]

            for i in range(random.randint(8, 15)):  # 각 쌍당 8-15개 PR
                created_at = base_date + timedelta(days=random.randint(0, 365))
                merge_days = random.uniform(0.3, 1.5)  # 빠른 머지

                pr = {
                    "artifact_id": str(uuid4()),
                    "key": f"github:pr:{4000 + len(prs)}",
                    "source": "github",
                    "artifact_type": "pr",
                    "title": random.choice(chemistry_titles),
                    "url": f"https://github.com/company/repo/pull/{4000 + len(prs)}",
                    "author_id": author["person_id"],
                    "author_name": author["display_name"],
                    "reviewer_ids": reviewer["person_id"] if reviewer.get("github_id") else "",
                    "reviewer_names": reviewer["display_name"],
                    "skills": author.get("primary_skills", "").split(", ")[0] if author.get("primary_skills") else "java",
                    "labels": "feature, collaboration",
                    "additions": random.randint(50, 300),
                    "deletions": random.randint(10, 100),
                    "files_changed": random.randint(2, 10),
                    "created_at": created_at.strftime("%Y-%m-%d"),
                    "merged_at": (created_at + timedelta(days=merge_days)).strftime("%Y-%m-%d"),
                    "merge_days": round(merge_days, 1),
                    "review_rounds": 1,  # 적은 리뷰 라운드
                    "comments_count": random.randint(2, 8),  # 적은 코멘트
                    "conflict_flag": False,
                    "conflict_note": f"좋은 협업: {chemistry_type}",
                }
                prs.append(pr)

        return prs

    def generate_jira_issues(self, count: int = 800) -> pd.DataFrame:
        """Jira 이슈 데이터 생성 (풍부한 데이터)"""
        issues = []
        base_date = datetime.now() - timedelta(days=365)

        # Epic (PM이 담당)
        pms = [p for p in self.persons if p["role_type"] == "pm"]
        for i in range(30):
            pm = random.choice(pms) if pms else random.choice(self.persons)
            created_at = base_date + timedelta(days=random.randint(0, 300))

            issue = {
                "artifact_id": str(uuid4()),
                "key": f"PROJ-{i + 1:03d}",
                "source": "jira",
                "artifact_type": "epic",
                "title": f"{random.choice(list(TEAMS.keys()))} {random.choice(FEATURES)} 프로젝트",
                "url": f"https://jira.company.com/browse/PROJ-{i + 1:03d}",
                "issue_type": "Epic",
                "priority": random.choice(["High", "Medium"]),
                "assignee_id": pm["person_id"],
                "assignee_name": pm["display_name"],
                "reporter_id": pm["person_id"],
                "reporter_name": pm["display_name"],
                "participants": "",
                "comment_count": random.randint(20, 100),
                "resolution_days": random.randint(30, 120),
                "reopen_count": 0,
                "story_points": 0,
                "skills": "",
                "labels": "epic",
                "status": "Done",
                "created_at": created_at.strftime("%Y-%m-%d"),
            }
            issues.append(issue)

        # 개발자별 최소 Jira 이슈 보장
        developers = [p for p in self.persons if p["github_id"]]
        min_issues_per_dev = 5

        # 먼저 각 개발자에게 최소 이슈 할당
        for dev in developers:
            skills = dev.get("primary_skills", "").split(", ")
            skills = [s.strip() for s in skills if s.strip()]
            if not skills:
                skills = ["java"]

            for i in range(min_issues_per_dev):
                skill = skills[i % len(skills)]
                reporter = random.choice(pms) if pms else dev
                created_at = base_date + timedelta(days=random.randint(0, 365))

                issue = {
                    "artifact_id": str(uuid4()),
                    "key": f"PROJ-{1000 + len(issues):04d}",
                    "source": "jira",
                    "artifact_type": random.choice(["story", "task"]),
                    "title": random.choice(JIRA_TEMPLATES).format(
                        team=dev["org_unit"],
                        feature=random.choice(FEATURES),
                        skill=skill.replace("_", " ").title()
                    ),
                    "url": f"https://jira.company.com/browse/PROJ-{1000 + len(issues):04d}",
                    "issue_type": random.choice(["Story", "Task"]),
                    "priority": random.choice(["Critical", "High", "Medium", "Low"]),
                    "assignee_id": dev["person_id"],
                    "assignee_name": dev["display_name"],
                    "reporter_id": reporter["person_id"],
                    "reporter_name": reporter["display_name"],
                    "participants": "",
                    "comment_count": random.randint(3, 30),
                    "resolution_days": random.randint(1, 14),
                    "reopen_count": random.choices([0, 0, 0, 1, 2], weights=[70, 10, 10, 7, 3])[0],
                    "story_points": random.choice([1, 2, 3, 5, 8, 13]),
                    "skills": skill,
                    "labels": random.choice(["backend", "frontend", "infra", "data"]),
                    "status": random.choice(["Done", "Done", "Done", "In Progress"]),
                    "created_at": created_at.strftime("%Y-%m-%d"),
                }
                issues.append(issue)

        # 나머지 Story & Task 랜덤 생성
        remaining_stories = count - len(issues) - 150  # Bug 150개 여유
        for i in range(max(0, remaining_stories)):
            dev = random.choice(developers) if developers else random.choice(self.persons)
            reporter = random.choice(pms) if pms else dev
            created_at = base_date + timedelta(days=random.randint(0, 365))

            skills = dev.get("primary_skills", "").split(", ")
            skills = [s.strip() for s in skills if s.strip()]
            skill = random.choice(skills) if skills else "java"

            issue = {
                "artifact_id": str(uuid4()),
                "key": f"PROJ-{2000 + i:04d}",
                "source": "jira",
                "artifact_type": "story" if i % 3 != 0 else "task",
                "title": random.choice(JIRA_TEMPLATES).format(
                    team=dev["org_unit"],
                    feature=random.choice(FEATURES),
                    skill=skill.replace("_", " ").title()
                ),
                "url": f"https://jira.company.com/browse/PROJ-{2000 + i:04d}",
                "issue_type": "Story" if i % 3 != 0 else "Task",
                "priority": random.choice(["Critical", "High", "Medium", "Low"]),
                "assignee_id": dev["person_id"],
                "assignee_name": dev["display_name"],
                "reporter_id": reporter["person_id"],
                "reporter_name": reporter["display_name"],
                "participants": "",
                "comment_count": random.randint(3, 30),
                "resolution_days": random.randint(1, 14),
                "reopen_count": random.choices([0, 0, 0, 1, 2], weights=[70, 10, 10, 7, 3])[0],
                "story_points": random.choice([1, 2, 3, 5, 8, 13]),
                "skills": skill,
                "labels": random.choice(["backend", "frontend", "infra", "data"]),
                "status": random.choice(["Done", "Done", "Done", "In Progress"]),
                "created_at": created_at.strftime("%Y-%m-%d"),
            }
            issues.append(issue)

        # Bug (QA가 리포트, 개발자가 수정)
        qas = [p for p in self.persons if p["role_type"] == "qa"]
        for i in range(150):
            dev = random.choice(developers) if developers else random.choice(self.persons)
            reporter = random.choice(qas) if qas else dev
            created_at = base_date + timedelta(days=random.randint(0, 365))

            skills = dev.get("primary_skills", "").split(", ")
            skills = [s.strip() for s in skills if s.strip()]
            skill = random.choice(skills) if skills else ""

            issue = {
                "artifact_id": str(uuid4()),
                "key": f"PROJ-{3000 + i:04d}",
                "source": "jira",
                "artifact_type": "bug",
                "title": f"[Bug] {random.choice(FEATURES)} {random.choice(ISSUES)}",
                "url": f"https://jira.company.com/browse/PROJ-{3000 + i:04d}",
                "issue_type": "Bug",
                "priority": random.choice(["Critical", "High", "Medium"]),
                "assignee_id": dev["person_id"],
                "assignee_name": dev["display_name"],
                "reporter_id": reporter["person_id"],
                "reporter_name": reporter["display_name"],
                "participants": "",
                "comment_count": random.randint(5, 25),
                "resolution_days": random.randint(1, 7),
                "reopen_count": random.choices([0, 0, 1, 2], weights=[60, 20, 15, 5])[0],
                "story_points": random.choice([1, 2, 3]),
                "skills": skill,
                "labels": "bug",
                "status": random.choice(["Done", "Done", "In Progress"]),
                "created_at": created_at.strftime("%Y-%m-%d"),
            }
            issues.append(issue)

        return pd.DataFrame(issues)

    def generate_special_persons_sheet(self) -> pd.DataFrame:
        """주요 인물 시트 생성"""
        special_data = []

        # 스타 플레이어
        for sp in STAR_PLAYERS:
            person = self.person_map.get(sp.name, {})
            special_data.append({
                "category": "⭐ 스타 플레이어",
                "name": sp.name,
                "team": sp.team,
                "role": sp.role_title,
                "specialty": sp.notes,
                "skills": ", ".join(sp.skills),
                "person_id": person.get("person_id", ""),
            })

        # 갈등 관계
        for p1, p2, conflict_type, evidence in CONFLICT_PAIRS:
            special_data.append({
                "category": "🔥 갈등 관계",
                "name": f"{p1} ↔ {p2}",
                "team": "",
                "role": "",
                "specialty": conflict_type,
                "skills": evidence,
                "person_id": "",
            })

        # 환상의 케미
        for p1, p2, chemistry_type, evidence in CHEMISTRY_PAIRS:
            special_data.append({
                "category": "🤝 환상의 케미",
                "name": f"{p1} ↔ {p2}",
                "team": "",
                "role": "",
                "specialty": chemistry_type,
                "skills": evidence,
                "person_id": "",
            })

        # 커뮤니케이션 스타
        for sp in COMMUNICATORS:
            person = self.person_map.get(sp.name, {})
            special_data.append({
                "category": "🗣️ 커뮤니케이션 스타",
                "name": sp.name,
                "team": sp.team,
                "role": sp.role_title,
                "specialty": sp.notes,
                "skills": ", ".join(sp.soft_skills),
                "person_id": person.get("person_id", ""),
            })

        # 신입 에이스
        for sp in ROOKIES:
            person = self.person_map.get(sp.name, {})
            special_data.append({
                "category": "🚀 신입 에이스",
                "name": sp.name,
                "team": sp.team,
                "role": sp.role_title,
                "specialty": sp.notes,
                "skills": ", ".join(sp.skills),
                "person_id": person.get("person_id", ""),
            })

        return pd.DataFrame(special_data)

    def generate_scenarios_sheet(self) -> pd.DataFrame:
        """시연 시나리오 시트 생성"""
        scenarios = [
            {
                "scenario_id": 1,
                "title": "Kafka 전문가 찾기",
                "query": "실시간 이벤트 스트리밍 시스템을 구축해야 합니다. Kafka 전문가가 필요합니다.",
                "expected_top1": "정대현",
                "expected_reason": "Kafka 관련 PR 40건, 동시성 이슈 해결 다수",
                "keywords": "kafka, 실시간, 메시징, 스트리밍",
            },
            {
                "scenario_id": 2,
                "title": "결제 시스템 팀 구성",
                "query": "PG 연동 및 결제 시스템 고도화. 백엔드 2명, PM 1명, QA 1명 필요.",
                "expected_top1": "한지민, 김소영",
                "expected_reason": "결제 전문가 + 결제 프로젝트 성공 PM, 환상의 케미",
                "keywords": "결제, PG, payment, 정산",
            },
            {
                "scenario_id": 3,
                "title": "위험한 조합 경고",
                "query": "주문 서비스 리팩토링, 백엔드 3명 필요",
                "expected_top1": "경고: 김철수-박영호",
                "expected_reason": "PR 리뷰 충돌 8회, 평균 머지 9일",
                "keywords": "주문, 리팩토링, 갈등, 경고",
            },
            {
                "scenario_id": 4,
                "title": "신입 온보딩 멘토 매칭",
                "query": "신입 개발자의 온보딩 멘토를 찾아주세요.",
                "expected_top1": "박준혁",
                "expected_reason": "PR 리뷰 800건, 멘토링 전문, 김도현 성장 사례",
                "keywords": "멘토, 온보딩, 신입, 교육",
            },
            {
                "scenario_id": 5,
                "title": "ML 추천 시스템 팀",
                "query": "ML 기반 개인화 추천 시스템 개발. 다양한 직군 필요.",
                "expected_top1": "조현우, 윤지수, 이서연",
                "expected_reason": "ML + Data + Frontend 협업 이력",
                "keywords": "ML, 추천, 개인화, pytorch",
            },
            {
                "scenario_id": 6,
                "title": "긴급 장애 대응팀",
                "query": "결제 시스템 긴급 장애. 즉시 투입 가능한 전문가.",
                "expected_top1": "한지민, 서예린, 정대현",
                "expected_reason": "결제 + 인프라 + 메시징 전문가 조합",
                "keywords": "장애, 긴급, 결제, 대응",
            },
            {
                "scenario_id": 7,
                "title": "기획자와 잘 맞는 개발자",
                "query": "신규 PM과 협업이 원활한 개발자 배치.",
                "expected_top1": "박준혁, 한지민",
                "expected_reason": "PM 협업 점수 높음, 문서화 철저",
                "keywords": "PM, 기획, 협업, 커뮤니케이션",
            },
            {
                "scenario_id": 8,
                "title": "성능 최적화 전문팀",
                "query": "서비스 전체 성능 최적화. 각 레이어 전문가.",
                "expected_top1": "이서연, 김태우, 정대현",
                "expected_reason": "FE + 검색 + BE 성능 전문가",
                "keywords": "성능, 최적화, performance",
            },
            {
                "scenario_id": 9,
                "title": "문서화 잘하는 팀",
                "query": "해외 팀과 협업. 문서화 잘하는 사람.",
                "expected_top1": "박준혁, 오승현",
                "expected_reason": "PR 설명 상세, 문서 다수 작성",
                "keywords": "문서, 문서화, 리모트, 비동기",
            },
            {
                "scenario_id": 10,
                "title": "스타트업 스핀오프",
                "query": "사내 벤처. 풀스택, 자기주도적, 빠른 실행.",
                "expected_top1": "이승기, 장현우",
                "expected_reason": "풀스택, 개발+기획 겸비",
                "keywords": "스타트업, 풀스택, 린",
            },
        ]
        return pd.DataFrame(scenarios)


def main():
    print("=" * 70)
    print("Nexus HR - Mock 데이터 Excel 생성 v3 (풍부한 데이터)")
    print("=" * 70)

    generator = MockDataGenerator()

    # 데이터 생성
    print("\n1. 직원 데이터 생성 (250명)...")
    persons_df = generator.generate_persons()
    dev_count = len([p for p in generator.persons if p.get('github_id')])
    print(f"   -> {len(persons_df)}명 생성 완료")
    print(f"   -> 개발자(GitHub有): {dev_count}명")

    print("\n2. GitHub PR 데이터 생성 (1500개 이상, 인당 최소 8개)...")
    prs_df = generator.generate_github_prs(1500)
    print(f"   -> {len(prs_df)}개 생성 완료")
    conflict_prs = len([p for p in prs_df.to_dict('records') if p.get('conflict_flag')])
    print(f"   -> 갈등 PR: {conflict_prs}개")
    print(f"   -> 인당 평균 PR: {len(prs_df) / dev_count:.1f}개")

    print("\n3. Jira 이슈 데이터 생성 (800개 이상, 인당 최소 5개)...")
    jira_df = generator.generate_jira_issues(800)
    print(f"   -> {len(jira_df)}개 생성 완료")
    print(f"   -> 인당 평균 이슈: {len(jira_df) / dev_count:.1f}개")

    print("\n4. 주요 인물 시트 생성...")
    special_df = generator.generate_special_persons_sheet()
    print(f"   -> {len(special_df)}개 항목")

    print("\n5. 시연 시나리오 시트 생성...")
    scenarios_df = generator.generate_scenarios_sheet()
    print(f"   -> {len(scenarios_df)}개 시나리오")

    # Excel 파일 저장
    output_path = "/Users/omin.ju/nexusHR/data/mock_data.xlsx"
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"\n6. Excel 파일 저장: {output_path}")

    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        persons_df.to_excel(writer, sheet_name='1_직원', index=False)
        prs_df.to_excel(writer, sheet_name='2_GitHub_PR', index=False)
        jira_df.to_excel(writer, sheet_name='3_Jira_이슈', index=False)
        special_df.to_excel(writer, sheet_name='4_주요인물', index=False)
        scenarios_df.to_excel(writer, sheet_name='5_시연시나리오', index=False)

    print("\n" + "=" * 70)
    print("✅ 생성 완료!")
    print("=" * 70)
    print(f"\n📁 파일 위치: {output_path}")
    print("\n📋 시트 구성:")
    print(f"   1. 직원 (1_직원)           - {len(persons_df)}명")
    print(f"   2. GitHub PR (2_GitHub_PR) - {len(prs_df)}개 (인당 최소 8개)")
    print(f"   3. Jira 이슈 (3_Jira_이슈) - {len(jira_df)}개 (인당 최소 5개)")
    print("   4. 주요 인물 (4_주요인물)  - 스타/갈등/케미 정리")
    print("   5. 시연 시나리오 (5_시연시나리오) - 10개")
    print("\n📊 데이터 품질:")
    print(f"   - 인당 평균 artifact: {(len(prs_df) + len(jira_df)) / dev_count:.1f}개")
    print(f"   - 스킬 검증에 충분한 근거 확보")
    print("\n🚀 다음 단계:")
    print("   1. Streamlit에서 '직원 관리' > '일괄 등록'")
    print("   2. '배치 분석' > Ingestion 실행")
    print("   3. Claim, Verify Agent 실행")
    print("   4. '팀 추천' / '인재 검색' 사용")


if __name__ == "__main__":
    main()
