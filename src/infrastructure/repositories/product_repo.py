from dataclasses import asdict
from typing import Any, Sequence
from uuid import UUID

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto import ProductCreate


class ProductRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, entity_id: UUID) -> RowMapping | None:
        query = "SELECT * FROM products WHERE id = :id"
        res = await self._session.execute(text(query), {"id": entity_id})
        return res.mappings().one_or_none()

    async def delete(self, entity_id: UUID) -> bool:
        query = "DELETE FROM products WHERE id = :id RETURNING id"
        result = await self._session.execute(text(query), {"id": entity_id})
        return result.scalar_one_or_none() is not None

    async def create(
        self, 
        items: ProductCreate | list[ProductCreate]
    ) -> Sequence[RowMapping]:
        """
        Массовая или одиночная вставка через чистые DTO.
        """
        items_list = items if isinstance(items, list) else [items]
        if not items_list:
            return []
        params = [asdict(item) for item in items_list]
        query = """
            INSERT INTO products (model_id, article, size, color, price)
            VALUES (:model_id, :article, :size, :color, :price)
            RETURNING *;
        """
        result = await self._session.execute(text(query), params)
        return result.mappings().all()

    async def read(
        self,
        brands: list[str] | None = None,
        articles: list[str] | None = None,
        sizes: list[float] | None = None,
        search_query: str | None = None,
        only_available: bool = True,
        limit: int = 50,
        offset: int = 0
    ) -> Sequence[RowMapping]:
        base_query = """
        SELECT 
            p.id, p.article, p.size, p.color, p.price, 
            pm.brand, pm.model, pm.description,
            COALESCE(SUM(sw.quantity), 0) as total_qty
        FROM products p
        JOIN product_models pm ON p.model_id = pm.id
        LEFT JOIN stock_by_warehouses sw ON sw.product_id = p.id
        WHERE 1=1
        """
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        conds: list[str] = []
        if brands:
            conds.append("AND pm.brand = ANY(:brands)")
            params["brands"] = brands
        if articles:
            conds.append("AND p.article = ANY(:articles)")
            params["articles"] = articles
        if sizes:
            conds.append("AND p.size = ANY(:sizes)")
            params["sizes"] = sizes
        if search_query:
            conds.append("AND pm.search_vector @@ websearch_to_tsquery('russian', :sq)")
            params["sq"] = search_query
        group_clause = "GROUP BY p.id, pm.id"
        if only_available:
            group_clause += " HAVING SUM(sw.quantity) > 0"
        full_query = f"""
            {base_query} 
            {' '.join(conds)} 
            {group_clause}
            ORDER BY p.id DESC 
            LIMIT :limit OFFSET :offset
        """
        result = await self._session.execute(text(full_query), params)
        return result.mappings().all()
