import json

from redis.asyncio import Redis

from application.services import IMemory


class RedisMemory(IMemory):
    def __init__(self, redis: Redis, prefix: str = "chat") -> None:
        self.redis = redis
        self.prefix = prefix

    def _key(self, user_id: int) -> str:
        return f"{self.prefix}:{user_id}:history"

    def _summary_key(self, user_id: int) -> str:
        return f"{self.prefix}:{user_id}:summary"

    async def get_history(self, user_id: int) -> list[dict]:
        raw = await self.redis.get(self._key(user_id))
        return json.loads(raw) if raw else []

    async def save_history(self, user_id: int, history: list[dict]) -> None:
        await self.redis.set(self._key(user_id), json.dumps(history))

    async def append_message(self, user_id: int, role: str, content: str) -> None:
        history = await self.get_history(user_id)
        history.append({"role": role, "content": content})
        await self.save_history(user_id, history)

    async def clear_history(self, user_id: int) -> None:
        await self.redis.delete(self._key(user_id))

    async def save_summary(self, user_id: int, summary: str) -> None:
        await self.redis.set(self._summary_key(user_id), summary)

    async def get_summary(self, user_id: int) -> str:
        raw = await self.redis.get(self._summary_key(user_id))
        return raw.decode() if raw else ""
