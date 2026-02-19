# domain/repositories/order_repository.py

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from application.interfaces import IOrderRepository


class OrderRepository(IOrderRepository):
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create_order(
        self,
        user_id: int,
        customer_name: str,
        customer_phone: str,
        order_json: str,  # уже готовый JSON
    ) -> int:

        query = text("""
            INSERT INTO orders (
                user_id,
                customer_name,
                customer_phone,
                order_json
            ) VALUES (:user_id, :customer_name, :customer_phone, :order_json)
            RETURNING id;
        """)

        result = await self._session.execute(
            query,
            {
                "user_id": user_id,
                "customer_name": customer_name,
                "customer_phone": customer_phone,
                "order_json": order_json,
            }
        )
        order_id = result.scalar_one()
        return order_id
