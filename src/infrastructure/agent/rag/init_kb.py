import hashlib
from pathlib import Path
from typing import Any, Sequence

from llama_index.core import Document, SimpleDirectoryReader
from llama_index.core.schema import BaseNode

from application.interfaces import IEmbeddingService, IKnowledgeSync, IVectorStore
from config import RagConfig
from infrastructure.agent.rag.text_splitter import KnowledgeSplitter


class KnowledgeSyncService(IKnowledgeSync):
    def __init__(
        self,
        embedder: IEmbeddingService,
        vector_store: IVectorStore,
        splitter: KnowledgeSplitter,
        config: RagConfig
    ) -> None:
        self.embedder = embedder
        self.vector_store = vector_store
        self.splitter = splitter
        self.kb_path = Path(config.knowledge_path)

    async def sync(self) -> None:
        """Основной цикл синхронизации базы знаний."""
        if not self._prepare_directory():
            return
        print("--- [RAG] Начало синхронизации ---")
        await self._cleanup_orphaned_files()
        documents = self._load_documents()
        if not documents:
            print("--- [RAG] База знаний пуста ---")
            return
        if await self.vector_store.is_empty():
            await self.vector_store.recreate_collection()
        nodes = self.splitter.split_documents(documents)
        processed_points = await self._prepare_points(nodes)
        await self.vector_store.upsert_nodes(processed_points)
        print(
            f"--- [RAG] Синхронизация завершена. Чанков в базе: \
            {len(processed_points)} ---"
        )

    def _prepare_directory(self) -> bool:
        if not self.kb_path.exists():
            self.kb_path.mkdir(parents=True)
            return False
        return True

    async def _cleanup_orphaned_files(self) -> None:
        """Сверяет файлы в БД и на диске, удаляя лишние."""
        stored_files = await self.vector_store.get_unique_filenames()
        current_files = {f.name for f in self.kb_path.glob("*") if f.is_file()}
        
        orphans = stored_files - current_files
        for fname in orphans:
            print(f"--- [RAG] Чистка: файл {fname} удален ---")
            await self.vector_store.delete_by_file(fname)

    def _load_documents(self) -> list[Document]:
        reader = SimpleDirectoryReader(input_dir=str(self.kb_path), recursive=True)
        return reader.load_data()

    async def _prepare_points(self, nodes: Sequence[BaseNode]) -> list[dict[str, Any]]:
        """
        Превращает ноды LlamaIndex в формат для VectorStore.
        Принимает Sequence, так как нам нужно только итерироваться по ним.
        """
        processed: list[dict[str, Any]] = []
        for node in nodes:
            content = node.get_content()
            node_id = hashlib.md5(content.encode()).hexdigest()
            vectors = await self.embedder.embed_documents([content])
            processed.append({
                "id": node_id,
                "text": content,
                "vector": vectors[0],
                "metadata": {
                    **node.metadata,
                    "file_name": node.metadata.get("file_name", "unknown")
                }
            })
        return processed