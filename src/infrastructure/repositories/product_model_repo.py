from dataclasses import asdict
from typing import Sequence

from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncSession

from application.dto import ModelCreate


class ModelRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self, 
        items: ModelCreate | list[ModelCreate]
    ) -> Sequence[RowMapping]:
        """
        Массовая или одиночная вставка моделей.
        RETURNING * вернет также сгенерированные UUID и computed search_vector.
        """
        items_list = items if isinstance(items, list) else [items]
        if not items_list:
            return []
        params = [asdict(item) for item in items_list]
        query = """
            INSERT INTO product_models (brand, model, description)
            VALUES (:brand, :model, :description)
            ON CONFLICT (brand, model) DO NOTHING
            RETURNING *;
        """
        res = await self._session.execute(text(query), params)
        return res.mappings().all()

    async def get_by_brand_model(self, brand: str, model: str) -> RowMapping | None:
        """Точечный метод для проверки уникальности."""
        query = "SELECT * FROM product_models WHERE brand = :brand AND model = :model"
        res = await self._session.execute(text(query), {"brand": brand, "model": model})
        return res.mappings().one_or_none()

    async def search_models(
        self, 
        query_str: str, 
        limit: int = 10, 
        offset: int = 0
    ) -> Sequence[RowMapping]:
        """
        Полнотекстовый поиск по моделям (использует GIN индекс по search_vector).
        """
        query = """
            SELECT *, ts_rank(
                search_vector, websearch_to_tsquery('russian', :q)
            ) as rank
            FROM product_models
            WHERE search_vector @@ websearch_to_tsquery('russian', :q)
            ORDER BY rank DESC
            LIMIT :limit OFFSET :offset
        """
        res = await self._session.execute(
            text(query), 
            {"q": query_str, "limit": limit, "offset": offset}
        )
        return res.mappings().all()