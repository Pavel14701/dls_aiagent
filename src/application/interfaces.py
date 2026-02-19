from abc import abstractmethod
from typing import Any, Callable, Protocol, Sequence, runtime_checkable

from application.types import T_Document, T_Node, T_Tool
from domain.entities import SneakerItem, SneakerModel


class IVectorStore(Protocol):
    @abstractmethod
    async def add_documents(
        self,
        chunks: list[str],
        metadatas: list[dict[str, Any]],
        embeddings: list[list[float]] | None = None,
        ids: list[str] | None = None,
    ) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def upsert_nodes(self, nodes: list[dict[str, Any]]) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def similarity_search(
        self,
        query_embedding: list[float],
        k: int = 5,
        filter_dict: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        raise NotImplementedError()

    @abstractmethod
    async def get_unique_filenames(self) -> set[str]:
        raise NotImplementedError()

    @abstractmethod
    async def delete_by_file(self, file_name: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def is_empty(self) -> bool:
        raise NotImplementedError()

    @abstractmethod
    async def recreate_collection(self) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def delete_collection(self) -> None:
        raise NotImplementedError()


class IProductRepository(Protocol):
    @abstractmethod
    async def search_models(
        self,
        brand: str | None = None,
        model: str | None = None,
        purpose: str | None = None,
    ) -> list[SneakerModel]:
        raise NotImplementedError()

    @abstractmethod
    async def get_stock_and_price(
        self,
        article: str | None = None,
        brand: str | None = None,
        model: str | None = None,
        size_min: float | None = None,
        size_max: float | None = None,
        color: str | None = None,
        warehouse: str | None = None,
    ) -> list[SneakerItem]:
        raise NotImplementedError()

    @abstractmethod
    async def get_model_details(
        self,
        model_id: int
    ) -> SneakerModel | None:
        raise NotImplementedError()


class IOrderRepository(Protocol):
    @abstractmethod
    async def create_order(
        self,
        user_id: int,
        customer_name: str,
        customer_phone: str,
        order_json: str,
    ) -> int:
        raise NotImplementedError()


class IEmbeddingService(Protocol): 
    @abstractmethod
    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        raise NotImplementedError()

    @abstractmethod
    async def embed_query(self, text: str) -> list[float]:
        raise NotImplementedError()


class IMemory(Protocol):
    @abstractmethod
    async def get_history(self, user_id: int) -> list[dict]:
        raise NotImplementedError()

    @abstractmethod
    async def save_history(self, user_id: int, history: list[dict]) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def append_message(self, user_id: int, role: str, content: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def clear_history(self, user_id: int) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def save_summary(self, user_id: int, summary: str) -> None:
        raise NotImplementedError()

    @abstractmethod
    async def get_summary(self, user_id: int) -> str:
        raise NotImplementedError()


@runtime_checkable
class IToolBuilder(Protocol[T_Tool]):
    @abstractmethod
    def build(self, user_id: int) -> list[T_Tool | Callable]:
        raise NotImplementedError()


class IAgent(Protocol):
    @abstractmethod
    async def chat(self, user_id: int, message: str) -> str:
        raise NotImplementedError()


@runtime_checkable
class ISplitter(Protocol[T_Document, T_Node]):
    @abstractmethod
    def split_documents(
        self, 
        documents: Sequence[T_Document]
    ) -> Sequence[T_Node]:
        raise NotImplementedError()


class IKnowledgeSync(Protocol):
    @abstractmethod
    async def sync(self) -> None:
        raise NotImplementedError()