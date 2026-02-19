import re
from typing import Callable, cast

from llama_index.core.agent import ReActAgent
from llama_index.core.chat_engine.types import BaseChatEngine
from llama_index.core.llms import ChatMessage, MessageRole
from llama_index.core.tools import BaseTool
from llama_index.llms.ollama import Ollama

from application.interfaces import IMemory, IToolBuilder
from application.services import CompressionService
from config import Settings


class SneakerHubAgent:
    def __init__(
        self,
        settings: Settings,
        tool_builder: IToolBuilder[BaseTool],
        memory: IMemory,
        compressor: CompressionService,
        llm: Ollama
    ) -> None:
        self._settings = settings
        self._tool_builder = tool_builder
        self._memory = memory
        self._compressor = compressor
        self._llm = llm
        self._system_prompt: str = settings.yaml.system_prompt

    async def chat(self, user_id: int, message: str) -> str:
        """Основная точка входа для общения с агентом."""        
        chat_history = await self._get_formatted_history(user_id)
        sys_prompt = await self._build_system_prompt(user_id)
        tools: list[BaseTool | Callable] = self._tool_builder.build(user_id)
        agent = self._create_agent(tools, sys_prompt)
        response = await agent.achat(message=message, chat_history=chat_history)
        answer = self._process_response(str(response))
        await self._update_memory(user_id, message, answer)
        return answer

    async def _get_formatted_history(self, user_id: int) -> list[ChatMessage]:
        history = await self._memory.get_history(user_id)
        return [
            ChatMessage(role=MessageRole(h["role"]), content=h["content"])
            for h in history
        ]

    async def _build_system_prompt(self, user_id: int) -> str:
        summary = await self._memory.get_summary(user_id)
        react_instruction = (
            "\n\nIMPORTANT: Use ReAct format: Thought, Action, Action Input, \
                Observation, Final Answer. "
            "Internal reasoning goes inside <think> tags, but 'Thought:' \
                is mandatory for the protocol."
        )
        limit_prompt = "\n\nLIMIT: Your answer must be informative and \
            under 4000 characters."
        prompt = self._system_prompt + limit_prompt + react_instruction
        if summary:
            prompt += f"\n\n[CONTEXT (RAG/Memory)]:\n{summary}"
        return prompt

    def _create_agent(
        self, 
        tools: list[BaseTool | Callable], 
        sys_prompt: str
    ) -> BaseChatEngine:
        """Создает экземпляр ReActAgent. Решаем проблему с типизацией Pylance."""
        return cast(BaseChatEngine, ReActAgent(
            tools=tools,
            llm=self._llm,
            sys_prompt=sys_prompt,
            verbose=True
        ))

    def _process_response(self, raw_response: str) -> str:
        """Очистка ответа DeepSeek от 'мыслей' и обрезка по длине."""
        clean_text = re.sub(r'<think>.*?</think>', '', raw_response, flags=re.DOTALL)
        clean_text = re.sub(r'Answer:', '', clean_text).strip()
        if len(clean_text) > 4096:
            clean_text = clean_text[:4093] + "..."
        return clean_text

    async def _update_memory(
        self, 
        user_id: int, 
        user_msg: str, 
        assistant_msg: str
    ) -> None:
        """Асинхронное обновление памяти и запуск компрессии."""
        await self._memory.append_message(user_id, "user", user_msg)
        await self._memory.append_message(user_id, "assistant", assistant_msg)
        await self._compressor.maybe_compress(user_id)