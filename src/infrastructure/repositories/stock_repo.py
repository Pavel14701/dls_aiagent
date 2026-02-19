from dataclasses import asdict
from typing import Sequence
from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto import StockUpdate


class StockRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def upsert(
        self, 
        items: StockUpdate | list[StockUpdate]
    ) -> Sequence[RowMapping]:
        """
        Массовое или одиночное обновление остатков. 
        Если пара (product_id, warehouse) существует — обновляет quantity.
        Если нет — создает запись.
        """
        items_list = items if isinstance(items, list) else [items]
        if not items_list:
            return []
        params = [asdict(item) for item in items_list]
        query = """
            INSERT INTO stock_by_warehouses (product_id, warehouse, quantity)
            VALUES (:product_id, :warehouse, :quantity)
            ON CONFLICT (product_id, warehouse) 
            DO UPDATE SET quantity = EXCLUDED.quantity
            RETURNING *;
        """
        result = await self._session.execute(text(query), params)
        return result.mappings().all()

    async def get_by_product(self, product_id: UUID) -> Sequence[RowMapping]:
        """Возвращает список всех складов, где числится конкретный товар."""
        query = "SELECT * FROM stock_by_warehouses WHERE product_id = :pid"
        result = await self._session.execute(text(query), {"pid": product_id})
        return result.mappings().all()

    async def get_one(self, product_id: UUID, warehouse: str) -> RowMapping | None:
        """Точечное получение остатка на конкретном складе."""
        query = """
            SELECT * FROM stock_by_warehouses 
            WHERE product_id = :pid AND warehouse = :wh
        """
        result = await self._session.execute(
            text(query), 
            {"pid": product_id, "wh": warehouse}
        )
        return result.mappings().one_or_none()

    async def delete_stock(self, product_id: UUID, warehouse: str) -> bool:
        """
        Удаляет запись об остатках на складе. 
        Возвращает True, если запись была удалена.
        """
        query = """
            DELETE FROM stock_by_warehouses 
            WHERE product_id = :pid AND warehouse = :wh 
            RETURNING product_id;
        """
        result = await self._session.execute(
            text(query), 
            {"pid": product_id, "wh": warehouse}
        )
        return result.scalar_one_or_none() is not None

    async def increment_quantity(
        self, 
        product_id: UUID, 
        warehouse: str, 
        amount: int
    ) -> RowMapping | None:
        """
        Атомарное изменение количества (например, при продаже или возврате).
        amount может быть отрицательным.
        """
        query = """
            UPDATE stock_by_warehouses
            SET quantity = quantity + :amount
            WHERE product_id = :pid AND warehouse = :wh
            RETURNING *;
        """
        result = await self._session.execute(
            text(query), 
            {"pid": product_id, "wh": warehouse, "amount": amount}
        )
        return result.mappings().one_or_none()