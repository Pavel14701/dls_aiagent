from llama_index.core.tools import FunctionTool

from application.interfaces import IEmbeddingService, IVectorStore


class VectorStoreManager:
    def __init__(
        self, 
        store: IVectorStore | None = None, 
        embedder: IEmbeddingService | None = None
    ) -> None:
        self._store = store
        self._embedder = embedder

    def set_services(self, store: IVectorStore, embedder: IEmbeddingService) -> None:
        self._store = store
        self._embedder = embedder

    def _get_ready_services(self) -> tuple[IVectorStore, IEmbeddingService]:
        if self._store is None or self._embedder is None:
            raise RuntimeError(
                "Ошибка: RAG-сервисы (store/embedder) не инициализированы."
            )
        return self._store, self._embedder

    async def retrieve_knowledge(self, query: str, top_k: int = 5) -> str:
        store, embedder = self._get_ready_services()
        query_vector: list[float] = await embedder.embed_query(query)
        results = await store.similarity_search(
            query_embedding=query_vector, 
            k=top_k
        )
        if not results:
            return "В базе знаний ничего не найдено по этому запросу."
        formatted = []
        for res in results:
            meta = res.get("metadata", {})
            source = meta.get("file_name", "инструкция")
            text = res.get("text", "").strip()
            formatted.append(f"--- Фрагмент из {source} ---\n{text}")
        return "\n\n".join(formatted)

    def as_tool(self) -> FunctionTool:
        """Возвращает LlamaIndex-инструмент."""
        return FunctionTool.from_defaults(
            async_fn=self.retrieve_knowledge,
            name="retrieve_knowledge",
            description=(
                "Поиск в базе знаний. На входе — конкретный вопрос пользователя. "
                "На выходе — проверенные факты из документации."
            ),
        )