from typing import LiteralString

from application.interfaces import (
    IEmbeddingService,
    IVectorStore,
)
from config import RagConfig


async def rag_query_async(
    vector_store: IVectorStore,
    embedder: IEmbeddingService,
    config: RagConfig,
    query: str,
    ) -> LiteralString:
    query_embedding = await embedder.embed_query(query)
    results = await vector_store.similarity_search(
        query_embedding=query_embedding,
        k=config.top_k,
    )
    return "\n\n".join([r["text"] for r in results])
