"""
OpenAI Agents SDK 기반 베이스 클래스
"""
from abc import ABC, abstractmethod
from typing import Any, Optional
from supabase import Client

from agents import Agent, Runner, function_tool, RunContextWrapper


class BaseAgent(ABC):
    """OpenAI Agents SDK 기반 베이스 에이전트"""

    def __init__(self, name: str, instructions: str, db: Optional[Client] = None):
        self.name = name
        self.db = db
        self._instructions = instructions
        self._agent: Optional[Agent] = None

    @property
    def agent(self) -> Agent:
        """Agent 인스턴스 (lazy loading)"""
        if self._agent is None:
            self._agent = self._create_agent()
        return self._agent

    @abstractmethod
    def _create_agent(self) -> Agent:
        """에이전트 생성 - 서브클래스에서 구현"""
        pass

    @abstractmethod
    async def run(self, *args, **kwargs) -> Any:
        """에이전트 실행 - 서브클래스에서 구현"""
        pass

    async def run_agent(self, input_text: str, context: Optional[dict] = None) -> str:
        """에이전트 실행 헬퍼"""
        result = await Runner.run(
            self.agent,
            input_text,
            context=context,
        )
        return result.final_output

    def run_agent_sync(self, input_text: str, context: Optional[dict] = None) -> str:
        """동기 에이전트 실행 헬퍼"""
        result = Runner.run_sync(
            self.agent,
            input_text,
            context=context,
        )
        return result.final_output


class AgentContext:
    """에이전트 실행 컨텍스트 (DB 접근용)"""

    def __init__(self, db: Client):
        self.db = db
