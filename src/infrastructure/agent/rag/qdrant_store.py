import hashlib

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from application.interfaces import IVectorStore
from config import RagConfig


class QdrantVectorStore(IVectorStore):
    def __init__(self, config: RagConfig) -> None:
        self.collection_name = config.qdrant_collection
        self.embedding_dim = config.embedding_dim
        self.client = AsyncQdrantClient(
            host=config.qdrant_host,
            port=config.qdrant_port,
        )

    def _generate_stable_id(self, content: str) -> str:
        """Генерирует стабильный HEX-ID на основе контента."""
        return hashlib.md5(content.encode()).hexdigest()

    async def init_collection(self) -> None:
        """Инициализация при старте (без удаления данных)."""
        collections = await self.client.get_collections()
        names = [c.name for c in collections.collections]
        if self.collection_name not in names:
            await self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE,
                    on_disk=True,
                ),
            )

    async def get_unique_filenames(self) -> set[str]:
        try:
            result, _ = await self.client.scroll(
                collection_name=self.collection_name,
                with_payload=["file_name"],
                limit=10000 
            )
            return {
                name for p in result 
                if p.payload and isinstance(name := p.payload.get("file_name"), str)
            }
        except Exception:
            return set()

    async def delete_by_file(self, file_name: str) -> None:
        await self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[
                    FieldCondition(
                        key="file_name", 
                        match=MatchValue(value=file_name)
                    )
                ]
            ),
        )
        print(f"--- [Qdrant] Данные файла {file_name} удалены ---")

    async def add_documents(
        self,
        chunks: list[str],
        metadatas: list[dict],
        embeddings: list[list[float]] | None = None,
        ids: list[str] | None = None,
    ) -> None:
        """Точечное добавление (для API или админки)."""
        if embeddings is None:
            raise ValueError("Embeddings are required for QdrantVectorStore.")
            
        points = [
            PointStruct(
                id=ids[i] if ids else self._generate_stable_id(chunks[i]),
                vector=embeddings[i],
                payload={"text": chunks[i], **metadatas[i]},
            )
            for i in range(len(chunks))
        ]
        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True
        )

    async def upsert_nodes(self, nodes: list[dict]) -> None:
        """Массовая загрузка из Двигателя (init_kb)."""
        if not nodes:
            return
        points = [
            PointStruct(
                id=node.get("id") or self._generate_stable_id(node["text"]),
                vector=node["vector"],
                payload={
                    "text": node["text"],
                    **node.get("metadata", {})
                },
            )
            for node in nodes
        ]
        await self.client.upsert(
            collection_name=self.collection_name,
            points=points,
            wait=True
        )

    async def similarity_search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter_dict: dict | None = None,
    ) -> list[dict]:
        """Поиск с поддержкой фильтрации."""
        qdrant_filter = None
        if filter_dict:
            qdrant_filter = Filter(
                must=[
                    FieldCondition(key=k, match=MatchValue(value=v))
                    for k, v in filter_dict.items()
                ]
            )

        results = await self.client.query_points(
            collection_name=self.collection_name,
            query=query_embedding,
            limit=k,
            filter=qdrant_filter,
        )
        return [
            {
                "text": (p := point.payload or {}).get("text", ""),
                "metadata": p,
                "score": point.score,
            }
            for point in results.points
        ]

    async def recreate_collection(self) -> None:
        """Жесткий сброс."""
        try:
            await self.client.delete_collection(self.collection_name)
        except Exception:
            pass
        await self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=self.embedding_dim, 
                distance=Distance.COSINE,
                on_disk=True
            ),
        )

    async def is_empty(self) -> bool:
        try:
            info = await self.client.get_collection(self.collection_name)
            return (info.points_count or 0) == 0
        except Exception:
            return True