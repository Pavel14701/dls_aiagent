from typing import Any

from dishka.integrations.faststream import FromDishka, inject
from faststream.rabbit import RabbitRouter

from application.interactors import ChatInteractor

router = RabbitRouter()


@router.subscriber(queue="llm_requests")
@inject
async def handle_llm_request(
    message: dict[str, Any],
    interactor: FromDishka[ChatInteractor]
    ) -> dict[str, Any]:
    answer = await interactor(
        message=message.get("message") or "", 
        user_id=int(message.get("user_id") or ""))
    return {"answer": answer}