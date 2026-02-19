from typing import AsyncIterable

from dishka import Provider, Scope, from_context, provide
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from application import interfaces
from config import Settings
from controllers.amqp import RabbitRouter
from infrastructure.adapters.redis import new_redis_client


class AppProvider(Provider):
    config = from_context(provides=Settings, scope=Scope.APP)
    controller = from_context(provides=RabbitRouter, scope=Scope.APP)

    @provide(scope=Scope.REQUEST)
    async def get_redis_conn(self, config: Settings) -> AsyncIterable[Redis]:
        conn = new_redis_client(config.redis)
        try:
            yield conn
        finally:
            await conn.close()

    @provide(scope=Scope.REQUEST)
    async def get_session(
        self, session_maker: async_sessionmaker[AsyncSession]
    ) -> AsyncIterable[AsyncSession]:
        async with session_maker() as session:
            yield session
