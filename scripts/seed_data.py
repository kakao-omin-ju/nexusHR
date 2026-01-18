#!/usr/bin/env python3
"""Mock 데이터 생성 스크립트"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db.database import SessionLocal, engine, Base
from src.db.models import (
    Person, IdentityMap, EventNorm, Artifact,
    EdgePersonArtifact, EdgePersonPerson, SkillClaim, ClaimEvidence
)
from src.mock.generator import MockDataGenerator


def main():
    print("Nexus HR - Mock 데이터 생성")
    print("=" * 50)

    # 테이블 생성
    print("\n1. 테이블 생성 중...")
    Base.metadata.create_all(bind=engine)
    print("   완료!")

    # 세션 생성
    db = SessionLocal()

    try:
        # 기존 데이터 삭제 여부 확인
        existing_count = db.query(Person).count()
        if existing_count > 0:
            response = input(f"\n기존 데이터 {existing_count}명이 있습니다. 삭제하고 새로 생성하시겠습니까? (y/N): ")
            if response.lower() == 'y':
                print("\n2. 기존 데이터 삭제 중...")
                generator = MockDataGenerator(db)
                generator.clear_all()
                print("   완료!")
            else:
                print("취소되었습니다.")
                return

        # Mock 데이터 생성
        print("\n3. Mock 데이터 생성 중...")
        generator = MockDataGenerator(db)
        result = generator.generate_all(
            num_persons=12,
            num_prs=30,
            num_jira_issues=10,
        )

        print(f"\n생성 완료!")
        print(f"   - 직원: {result['persons']}명")
        print(f"   - 아티팩트: {result['artifacts']}개")
        print(f"   - 이벤트: {result['events']}개")

        print("\n4. 생성된 직원 목록:")
        persons = db.query(Person).all()
        for person in persons:
            print(f"   - {person.display_name} ({person.org_unit}) - {person.email}")

    finally:
        db.close()

    print("\n" + "=" * 50)
    print("다음 단계:")
    print("1. 배치 분석 실행: POST /batch/run")
    print("2. 또는 Streamlit UI에서 '배치 분석' 메뉴 실행")


if __name__ == "__main__":
    main()
