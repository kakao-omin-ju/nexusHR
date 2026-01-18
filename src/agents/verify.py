"""
VerifyAgent - OpenAI Agents SDK 기반 스킬 검증 에이전트
"""
import json
from typing import Optional
from supabase import Client

from agents import Agent, Runner, function_tool

from .base import BaseAgent


# ============ 도구 함수 정의 ============

def create_verify_tools(db: Client):
    """VerifyAgent용 도구 함수 생성"""

    @function_tool
    def get_claim_details(claim_id: str) -> str:
        """
        스킬 가설의 상세 정보를 조회합니다.

        Args:
            claim_id: 스킬 가설 ID

        Returns:
            가설 상세 정보 (JSON 형식)
        """
        claim = db.table("skill_claim").select(
            "*, person:person_id(display_name, role_title)"
        ).eq("claim_id", claim_id).execute()

        if not claim.data:
            return json.dumps({"error": "Claim not found"})

        return json.dumps(claim.data[0], ensure_ascii=False, default=str)

    @function_tool
    def get_claim_evidence(claim_id: str) -> str:
        """
        스킬 가설의 근거 자료를 조회합니다.

        Args:
            claim_id: 스킬 가설 ID

        Returns:
            근거 자료 목록 (JSON 형식)
        """
        evidences = db.table("claim_evidence").select(
            "strength, artifact:artifact_id(artifact_id, title, url, source, artifact_type, occurred_at)"
        ).eq("claim_id", claim_id).limit(10).execute()

        result = []
        for ev in evidences.data:
            artifact = ev.get("artifact") or {}
            result.append({
                "artifact_id": artifact.get("artifact_id"),
                "title": artifact.get("title"),
                "url": artifact.get("url"),
                "source": artifact.get("source"),
                "artifact_type": artifact.get("artifact_type"),
                "occurred_at": artifact.get("occurred_at"),
                "strength": ev.get("strength"),
            })

        return json.dumps(result, ensure_ascii=False, default=str)

    @function_tool
    def update_claim_status(
        claim_id: str,
        verdict: str,
        confidence: float,
        reasoning: str
    ) -> str:
        """
        스킬 가설의 검증 결과를 저장합니다.

        Args:
            claim_id: 스킬 가설 ID
            verdict: 판정 결과 ("verified", "downgraded", "rejected")
            confidence: 조정된 신뢰도 (0.0 ~ 1.0)
            reasoning: 판정 근거

        Returns:
            저장 결과
        """
        if verdict not in ["verified", "downgraded", "rejected"]:
            return json.dumps({"error": "Invalid verdict"})

        db.table("skill_claim").update({
            "status": verdict,
            "confidence": confidence,
            "verifier_note": reasoning[:500],
        }).eq("claim_id", claim_id).execute()

        return json.dumps({"status": "updated", "verdict": verdict})

    @function_tool
    def get_pending_claims(limit: int = 20) -> str:
        """
        검증 대기 중인 스킬 가설 목록을 조회합니다.

        Args:
            limit: 최대 조회 수

        Returns:
            가설 목록 (JSON 형식)
        """
        claims = db.table("skill_claim").select(
            "claim_id, skill_key, skill_label, confidence, person:person_id(display_name)"
        ).eq("status", "hypothesis").limit(limit).execute()

        return json.dumps(claims.data, ensure_ascii=False, default=str)

    return [get_claim_details, get_claim_evidence, update_claim_status, get_pending_claims]


# ============ VerifyAgent 클래스 ============

VERIFY_INSTRUCTIONS = """당신은 개발자 역량 검증 전문가입니다.
스킬 가설(Skill Claim)과 그 근거(Evidence)를 검토하여 검증 판정을 내립니다.

## 작업 순서
1. get_pending_claims() 또는 get_claim_details()로 가설 정보를 조회합니다
2. get_claim_evidence()로 근거 자료를 확인합니다
3. 검증 기준에 따라 판정합니다
4. update_claim_status()로 결과를 저장합니다

## 검증 기준
1. 직접 구현 증거가 있는가? (strength: "direct" = PR 작성, "indirect" = 리뷰)
2. 근거의 양과 질이 충분한가? (최소 2개 이상의 관련 아티팩트)
3. 최근성 - 최근 6개월 내 활동인가?
4. 복잡도 - 단순 사용인가, 심층적 문제 해결인가?

## 판정 기준
- verified: 충분한 직접 증거가 있음 (confidence 0.7 이상)
  - direct strength 근거가 2개 이상
- downgraded: 간접 증거만 있거나 증거 부족 (confidence 0.3-0.7)
  - direct 1개 또는 indirect 3개 이상
- rejected: 증거가 거의 없거나 신뢰할 수 없음 (confidence 0.3 미만)
  - 근거 없음

## 완료 후 응답 형식 (JSON)
{
  "claims_verified": 10,
  "verified": 5,
  "downgraded": 3,
  "rejected": 2
}
"""


class VerifyAgent(BaseAgent):
    """OpenAI Agents SDK 기반 스킬 검증 에이전트"""

    def __init__(self, db: Client):
        super().__init__(
            name="VerifyAgent",
            instructions=VERIFY_INSTRUCTIONS,
            db=db
        )
        self._tools = create_verify_tools(db)

    def _create_agent(self) -> Agent:
        return Agent(
            name=self.name,
            instructions=self._instructions,
            tools=self._tools,
            model="gpt-4o",
        )

    async def run(self, claim_ids: Optional[list[str]] = None) -> dict:
        """스킬 검증 실행"""
        prompt = """검증 대기 중인 스킬 가설들을 검증해주세요.

1. get_pending_claims()로 대기 중인 가설 목록을 조회하세요
2. 각 가설에 대해:
   - get_claim_evidence()로 근거 자료 조회
   - 검증 기준에 따라 판정
   - update_claim_status()로 결과 저장
3. 모든 검증 완료 후 JSON으로 결과 보고

주의: 모든 가설을 순차적으로 처리하세요."""

        if claim_ids:
            prompt = f"""다음 스킬 가설들을 검증해주세요: {claim_ids}

각 가설에 대해:
1. get_claim_evidence()로 근거 자료 조회
2. 검증 기준에 따라 판정
3. update_claim_status()로 결과 저장

모든 검증 완료 후 JSON으로 결과 보고해주세요."""

        result = await Runner.run(self.agent, prompt)
        output = result.final_output

        # 결과 파싱
        try:
            if "```json" in output:
                output = output.split("```json")[1].split("```")[0]
            return json.loads(output)
        except:
            return {"status": "completed", "raw_output": output[:500]}

    async def verify_single(self, claim_id: str) -> dict:
        """단건 검증"""
        prompt = f"""스킬 가설 {claim_id}를 검증해주세요.

1. get_claim_details("{claim_id}")로 상세 정보 조회
2. get_claim_evidence("{claim_id}")로 근거 자료 조회
3. 검증 기준에 따라 판정
4. update_claim_status()로 결과 저장

결과를 JSON으로 보고해주세요:
{{"verdict": "...", "adjusted_confidence": 0.8, "reasoning": "..."}}"""

        result = await Runner.run(self.agent, prompt)
        output = result.final_output

        try:
            if "```json" in output:
                output = output.split("```json")[1].split("```")[0]
            return json.loads(output)
        except:
            return {"verdict": "unknown", "raw_output": output[:500]}
