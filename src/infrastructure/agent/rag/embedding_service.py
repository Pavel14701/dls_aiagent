import asyncio
from functools import partial

import torch
from sentence_transformers import SentenceTransformer

from application.interfaces import IEmbeddingService
from config import RagConfig


class EmbeddingService(IEmbeddingService): 
    def __init__(self, config: RagConfig) -> None: 
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = SentenceTransformer(
            config.embedding_model, 
            device=self.device
        )
        self.dimension = self.model.get_sentence_embedding_dimension()
        print(f"--- E5 Model loaded. Dimension: {self.dimension} on {self.device} ---")

    async def _execute_encode(self, texts: list[str]) -> list[list[float]]:
        loop = asyncio.get_running_loop()
        encode_callable = partial(
            self.model.encode,
            texts,
            device=self.device,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False
        )
        embeddings = await loop.run_in_executor(None, encode_callable)
        return embeddings.tolist()

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        prepared_texts = [f"passage: {t}" for t in texts]
        return await self._execute_encode(prepared_texts)

    async def embed_query(self, text: str) -> list[float]:
        instruction = "instruct: Given a web search query, \
            retrieve relevant passages that answer the query.\nQuery: "
        result: list[list[float]] = await self._execute_encode([f"{instruction}{text}"])
        return result[0]