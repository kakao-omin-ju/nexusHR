from abc import ABC, abstractmethod
from typing import Any, Optional
from supabase import Client

from .llm_utils import LLMClient


class BaseAgent(ABC):
    """모든 에이전트의 베이스 클래스"""

    def __init__(self, name: str, description: str, db: Optional[Client] = None):
        self.name = name
        self.description = description
        self.db = db
        self.llm = LLMClient()

    def call_llm(self, system: str, user: str, temperature: float = 0.3) -> str:
        return self.llm.call(system, user, temperature)

    def call_llm_json(self, system: str, user: str, temperature: float = 0.3) -> dict:
        return self.llm.call_json(system, user, temperature)

    def call_llm_safe(self, system: str, user: str, fallback: dict, temperature: float = 0.3) -> tuple[dict, bool]:
        return self.llm.call_json_safe(system, user, fallback, temperature)

    @abstractmethod
    async def run(self, *args, **kwargs) -> Any:
        pass
