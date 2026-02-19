from typing import Annotated

from pydantic import BaseModel, Field, field_validator

UserId = Annotated[int, Field(description="Уникальный ID пользователя из Telegram")]
UserMessage = Annotated[str, Field(min_length=1, max_length=4096)]


class LLMRequest(BaseModel):
    user_id: UserId
    message: UserMessage


class LLMResponse(BaseModel):
    user_id: UserId
    answer: str
    status: str = "success"
    error: str | None = None
    
    @field_validator("answer")
    @classmethod
    def truncate_answer(cls, v: str) -> str:
        return v[:4096] if len(v) > 4096 else v