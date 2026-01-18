#!/usr/bin/env python3
"""배치 파이프라인 실행 스크립트"""

import sys
import asyncio
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agents.orchestrator import OrchestratorAgent


async def main():
    print("Nexus HR - 배치 분석 실행")
    print("=" * 50)

    orchestrator = OrchestratorAgent()

    print("\n배치 파이프라인 시작...")
    result = await orchestrator.run_batch_pipeline()

    print("\n" + "=" * 50)
    print(f"상태: {result['status']}")
    print(f"소요 시간: {result.get('duration_seconds', 0):.2f}초")

    print("\n단계별 결과:")
    for stage, data in result.get("stages", {}).items():
        print(f"\n[{stage}]")
        for key, value in data.items():
            print(f"  {key}: {value}")

    if result.get("errors"):
        print("\n오류:")
        for error in result["errors"]:
            print(f"  - {error}")


if __name__ == "__main__":
    asyncio.run(main())
