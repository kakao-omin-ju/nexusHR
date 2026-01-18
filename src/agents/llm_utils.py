"""
LLM 호출 및 프롬프트 관리 유틸리티
"""
import json
import logging
from typing import Any, Optional, TypeVar, Type
from dataclasses import dataclass, field
from pydantic import BaseModel
from openai import OpenAI

from src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

T = TypeVar("T", bound=BaseModel)


@dataclass
class PromptTemplate:
    """프롬프트 템플릿"""
    system: str
    user: str

    def format_user(self, **kwargs) -> str:
        """user 프롬프트에 변수 치환"""
        return self.user.format(**kwargs)


class LLMClient:
    """LLM API 클라이언트"""

    def __init__(self, model: Optional[str] = None):
        self.client = OpenAI(api_key=settings.openai_api_key)
        self.model = model or settings.openai_model

    def call(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> str:
        """
        LLM 호출

        Args:
            system_prompt: 시스템 프롬프트
            user_prompt: 사용자 프롬프트
            temperature: 생성 다양성 (0.0 ~ 1.0)
            json_mode: JSON 응답 강제 여부

        Returns:
            LLM 응답 텍스트
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }

        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        logger.debug(f"LLM 호출: model={self.model}, json_mode={json_mode}")
        response = self.client.chat.completions.create(**kwargs)
        content = response.choices[0].message.content
        logger.debug(f"LLM 응답: {content[:200]}...")

        return content

    def call_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> dict:
        """
        LLM 호출 후 JSON 파싱

        Returns:
            파싱된 JSON dict

        Raises:
            json.JSONDecodeError: JSON 파싱 실패 시
        """
        response = self.call(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            json_mode=True,
        )
        return json.loads(response)

    def call_json_safe(
        self,
        system_prompt: str,
        user_prompt: str,
        fallback: dict,
        temperature: float = 0.3,
    ) -> tuple[dict, bool]:
        """
        LLM 호출 후 JSON 파싱 (에러 시 fallback 반환)

        Args:
            system_prompt: 시스템 프롬프트
            user_prompt: 사용자 프롬프트
            fallback: 실패 시 반환할 기본값
            temperature: 생성 다양성

        Returns:
            (결과 dict, 성공 여부)
        """
        try:
            result = self.call_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
            )
            return result, True
        except Exception as e:
            logger.warning(f"LLM 호출 실패, fallback 사용: {e}")
            return fallback, False

    def call_with_schema(
        self,
        system_prompt: str,
        user_prompt: str,
        schema: Type[T],
        temperature: float = 0.3,
    ) -> tuple[Optional[T], bool]:
        """
        LLM 호출 후 Pydantic 스키마로 파싱

        Args:
            schema: Pydantic 모델 클래스

        Returns:
            (파싱된 모델 인스턴스, 성공 여부)
        """
        try:
            result = self.call_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                temperature=temperature,
            )
            return schema.model_validate(result), True
        except Exception as e:
            logger.warning(f"스키마 파싱 실패: {e}")
            return None, False


# ============ 프롬프트 빌더 ============

def build_context_prompt(data: Any, indent: int = 2) -> str:
    """데이터를 JSON 문자열로 변환 (프롬프트 삽입용)"""
    if isinstance(data, (dict, list)):
        return json.dumps(data, ensure_ascii=False, indent=indent)
    return str(data)


def build_list_prompt(items: list[str], prefix: str = "- ") -> str:
    """리스트를 불릿 포인트 문자열로 변환"""
    return "\n".join(f"{prefix}{item}" for item in items)


# ============ 공통 프롬프트 템플릿 ============

class Prompts:
    """에이전트별 프롬프트 모음"""

    # Claim Agent
    CLAIM_SYSTEM = """당신은 소프트웨어 엔지니어의 기술 역량을 분석하는 전문가입니다.
주어진 PR, 이슈, 코드 리뷰 데이터를 분석하여 해당 개발자가 보유한 기술 스킬을 추출합니다.

분석 원칙:
1. 구체적인 기술 스킬만 추출 (예: "kafka", "redis", "payment_system")
2. 각 스킬에 대한 근거를 명확히 제시
3. 직접 구현한 것과 리뷰만 한 것을 구분
4. 추측이 아닌 증거 기반으로만 판단

응답 형식 (JSON):
{
  "skills": [
    {
      "skill_key": "스킬키 (소문자, 언더스코어)",
      "skill_label": "스킬 표시명",
      "confidence": 0.0-1.0,
      "reasoning": "이 스킬을 추출한 근거",
      "evidence_type": "direct" 또는 "indirect"
    }
  ]
}"""

    CLAIM_USER = """다음은 {person_name}의 최근 업무 활동입니다:

{artifacts_json}

이 데이터를 분석하여 이 개발자가 보유한 기술 스킬을 추출해주세요."""

    # Verify Agent
    VERIFY_SYSTEM = """당신은 개발자 역량 검증 전문가입니다.
주어진 스킬 가설(Skill Claim)과 그 근거(Evidence)를 검토하여 검증 판정을 내립니다.

검증 기준:
1. 직접 구현 증거가 있는가? (PR 작성 vs 리뷰만)
2. 근거의 양과 질이 충분한가? (최소 2개 이상의 관련 아티팩트)
3. 최근성 - 최근 6개월 내 활동인가?
4. 복잡도 - 단순 사용인가, 심층적 문제 해결인가?

판정 결과:
- verified: 충분한 직접 증거가 있음 (confidence 0.7 이상)
- downgraded: 간접 증거만 있거나 증거 부족 (confidence 0.3-0.7)
- rejected: 증거가 거의 없거나 신뢰할 수 없음 (confidence 0.3 미만)

응답 형식 (JSON):
{
  "verdict": "verified" | "downgraded" | "rejected",
  "adjusted_confidence": 0.0-1.0,
  "reasoning": "판정 근거 설명",
  "concerns": ["우려 사항 목록"]
}"""

    VERIFY_USER = """다음 스킬 가설을 검증해주세요:

{context_json}

검증 기준에 따라 판정을 내려주세요."""

    # Recruiter Agent
    RECRUITER_SYSTEM = """당신은 소프트웨어 개발 팀 구성 전문가입니다.
프로젝트 요구사항을 분석하고, 가장 적합한 팀 조합을 추천합니다.

추천 원칙:
1. 검증된(verified) 스킬 보유자 우선
2. 필수 스킬 커버리지 확보
3. 팀원 간 협업 이력 고려 (협업 경험이 있는 조합 선호)
4. 각 추천에 대한 근거 명시

응답 형식 (JSON):
{
  "analysis": "요구사항 분석 요약",
  "required_skills_interpreted": ["해석된 필수 스킬 목록"],
  "team_composition_strategy": "팀 구성 전략 설명"
}"""

    RECRUITER_USER = """다음 프로젝트 요구사항을 분석해주세요:

프로젝트 설명: {project_description}
명시된 필요 스킬: {required_skills}
필요 인원: {team_size}명

요구사항에서 필요한 기술 스킬을 추출하고, 팀 구성 전략을 제안해주세요."""


# ============ Fallback 결과 생성 함수 ============

def create_claim_fallback(artifacts: list) -> dict:
    """Claim Agent fallback: 메타데이터에서 스킬 추출"""
    skill_counts = {}

    for artifact in artifacts:
        # artifact는 dict (Supabase API 응답)
        meta = artifact.get("meta", {}) or {}
        meta_skills = meta.get("skills", []) if isinstance(meta, dict) else []

        for skill in meta_skills:
            if not skill:
                continue
            skill = skill.strip().lower().replace(" ", "_")
            if skill not in skill_counts:
                skill_counts[skill] = 0
            skill_counts[skill] += 1

    skills = []
    for skill_key, count in skill_counts.items():
        confidence = min(0.3 + (count * 0.1), 0.9)
        skills.append({
            "skill_key": skill_key,
            "skill_label": skill_key.replace("_", " ").title(),
            "confidence": confidence,
            "reasoning": f"메타데이터에서 추출 (등장 {count}회)",
        })

    return {"skills": skills}


def create_verify_fallback(direct_count: int, indirect_count: int, original_confidence: float) -> dict:
    """Verify Agent fallback: 규칙 기반 검증"""
    total = direct_count + indirect_count

    if direct_count >= 2:
        confidence = min(0.7 + (direct_count * 0.05), 0.95)
        return {
            "verdict": "verified",
            "adjusted_confidence": confidence,
            "reasoning": f"직접 구현 증거 {direct_count}개 확인됨",
            "concerns": [],
        }
    elif direct_count >= 1 or indirect_count >= 3:
        confidence = min(0.4 + (total * 0.05), 0.65)
        return {
            "verdict": "downgraded",
            "adjusted_confidence": confidence,
            "reasoning": f"제한적 증거: 직접 {direct_count}개, 간접 {indirect_count}개",
            "concerns": ["추가 직접 증거 필요"],
        }
    else:
        return {
            "verdict": "rejected",
            "adjusted_confidence": 0.1,
            "reasoning": "충분한 증거 없음",
            "concerns": ["근거 부족", "추가 활동 데이터 필요"],
        }


def create_recruiter_fallback(required_skills: list[str]) -> dict:
    """Recruiter Agent fallback"""
    return {
        "analysis": "요구사항 분석 실패 - 기본 매칭 수행",
        "required_skills_interpreted": required_skills,
        "team_composition_strategy": "스킬 기반 매칭",
    }
