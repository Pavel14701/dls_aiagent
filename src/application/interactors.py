from application.agent import SneakerHubAgent


class ChatInteractor:
    """
    Единая точка входа для общения с агентом.
    На вход: user_id + message
    На выход: ответ от ИИ.
    Внутри: память, summary, инструменты, LLM — всё автоматически.
    """

    def __init__(self, agent: SneakerHubAgent) -> None:
        self._agent = agent

    async def __call__(self, user_id: int, message: str) -> str:
        return await self._agent.chat(user_id, message)
