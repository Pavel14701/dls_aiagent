
import re
from typing import Any, Callable, cast

from llama_index.core.agent import ReActAgent
from llama_index.core.chat_engine.types import BaseChatEngine
from llama_index.core.llms import LLM, ChatMessage, ChatResponse, MessageRole
from llama_index.core.tools import BaseTool
from llama_index.llms.ollama import Ollama

from application.interfaces import IMemory, IOrderRepository, IToolBuilder
from config import Settings
from domain.entities import OrderCreateSchema


async def create_order_request(
    repo: IOrderRepository,
    user_id: int,
    customer_name: str,
    customer_phone: str,
    items: list[dict],
    total_price: float,
    warehouse_preference: str | None = None,
    notes: str | None = None,
) -> str:
    order = OrderCreateSchema.from_raw(
        user_id=user_id,
        customer_name=customer_name,
        customer_phone=customer_phone,
        items=items,
        total_price=total_price,
        warehouse_preference=warehouse_preference,
        notes=notes,
    )

    order_id = await repo.create_order(
        user_id=user_id,
        customer_name=customer_name,
        customer_phone=customer_phone,
        order_json=order.to_json(),
    )

    text = f"Заявка #{order_id} создана!\n\n"
    for item in order.items:
        text += f"- {item.brand} {item.model}, размер {item.size}"
        if item.color:
            text += f", цвет {item.color}"
        text += f" — {item.quantity} шт. по {item.price} USD\n"
    text += f"\nИтого: {order.total_price} USD\n"
    if order.warehouse_preference:
        text += f"Желаемый склад: {order.warehouse_preference}\n"
    if order.notes:
        text += f"Комментарий: {order.notes}\n"
    text += "\nМенеджер свяжется с вами в ближайшее время."
    return text


class CompressionService:
    def __init__(
        self, 
        memory: IMemory, 
        llm: LLM, 
        max_messages: int = 20,
        keep_last: int = 4  
    ) -> None:
        self._memory = memory
        self._llm = llm
        self._max_messages = max_messages
        self._keep_last = keep_last

    async def maybe_compress(self, user_id: int) -> None:
        history = await self._memory.get_history(user_id)
        if len(history) <= self._max_messages:
            return
        to_compress = history[:-self._keep_last]
        to_keep = history[-self._keep_last:]
        old_summary = await self._memory.get_summary(user_id)
        new_summary = await self._generate_summary(to_compress, old_summary)
        await self._memory.save_summary(user_id, new_summary)
        await self._memory.clear_history(user_id)
        for msg in to_keep:
            await self._memory.append_message(user_id, msg["role"], msg["content"])

    async def _generate_summary(
        self, 
        history: list[dict[str, Any]], 
        old_summary: str | None
    ) -> str:
        chat_content = "\n".join([f"{m['role']}: {m['content']}" for m in history])
        
        prompt = (
            "Обнови краткое содержание диалога." 
            "Сохрани важные факты (модели, размеры, предпочтения).\n"
            f"{f'Старое содержание: {old_summary}' if old_summary else ''}\n"
            f"Новые сообщения:\n{chat_content}\n\n"
            "Пиши только факты, кратко, без лишних слов."
        )
        messages = [
            ChatMessage(
                role=MessageRole.SYSTEM, 
                content="Ты — модуль памяти магазина кроссовок."
            ),
            ChatMessage(role=MessageRole.USER, content=prompt)
        ]
        response: ChatResponse = await self._llm.achat(messages)
        return self._extract_text(response)

    def _extract_text(self, response: ChatResponse) -> str:
        if not response or not response.message or not response.message.content:
            return ""
        content = response.message.content
        return content.strip() if isinstance(content, str) else str(content)


class SneakerHubAgentService:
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

    def _strip_thought(self, text: str) -> str:
        """
        Вырезает блок рассуждений <think>...</think> из ответа DeepSeek.
        Использует re.DOTALL, чтобы захватывать многострочный текст внутри тегов.
        """
        clean_text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        return clean_text.strip()

    async def chat(self, user_id: int, message: str) -> str:
        summary = await self._memory.get_summary(user_id)
        history = await self._memory.get_history(user_id)
        chat_history = [
            ChatMessage(role=MessageRole(h["role"]), content=h["content"])
            for h in history
        ]
        limit_prompt = "\n\nОГРАНИЧЕНИЕ: Твой ответ должен быть коротким \
            и содержательным (до 4000 символов)."
        sys_prompt = self._system_prompt + limit_prompt
        if summary:
            sys_prompt += f"\n\n[CONTEXT]:\n{summary}"
        tools: list[BaseTool | Callable] = self._tool_builder.build(user_id)
        agent = cast(BaseChatEngine, ReActAgent(
            tools=tools,
            llm=self._llm,
            sys_prompt=sys_prompt,
            verbose=True
        ))
        response = await agent.achat(
            message=message,
            chat_history=chat_history
        )
        raw_answer = str(response)
        answer = self._strip_thought(raw_answer)
        if len(answer) > 4096:
            answer = answer[:4093] + "..."
        await self._memory.append_message(user_id, "user", message)
        await self._memory.append_message(user_id, "assistant", answer)
        await self._compressor.maybe_compress(user_id)
        return answer