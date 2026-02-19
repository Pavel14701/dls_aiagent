from functools import partial
from typing import Callable

from llama_index.core.tools import BaseTool, FunctionTool

from application.interfaces import (
    IEmbeddingService,
    IOrderRepository,
    IProductRepository,
    IToolBuilder,
    IVectorStore,
)
from application.services import create_order_request
from config import RagConfig
from infrastructure.agent.tools.browser import browser_get
from infrastructure.agent.tools.duckduckgo import duckduckgo_search
from infrastructure.agent.tools.images import download_image
from infrastructure.agent.tools.rag import rag_query_async
from infrastructure.agent.tools.tools import (
    get_model_details,
    get_stock_and_price,
    search_models,
)


class ToolBuilder(IToolBuilder[BaseTool]):
    def __init__(
        self,
        product_repo: IProductRepository,
        order_repo: IOrderRepository,
        vector_store: IVectorStore,
        embedder: IEmbeddingService,
        rug_config: RagConfig,
    ) -> None:
        self._product_repo = product_repo
        self._order_repo = order_repo
        self._vector_store = vector_store
        self._embedder = embedder
        self._rug_config = rug_config

    def build(self, user_id: int) -> list[BaseTool | Callable]:
        """
        Собирает инструменты, фиксируя зависимости через partial.
        Тип возвращаемого значения в точности соответствует ожиданиям ReActAgent.
        """
        
        tools: list[BaseTool | Callable] = [
            # 1. Поиск моделей
            FunctionTool.from_defaults(
                async_fn=partial(search_models, self._product_repo),
                name="search_models",
                description="Поиск моделей кроссовок по названию или бренду."
            ),
            
            # 2. Детали модели
            FunctionTool.from_defaults(
                async_fn=partial(get_model_details, self._product_repo),
                name="get_model_details",
                description="Получить полное описание конкретной модели."
            ),
            
            # 3. Остатки и цены
            FunctionTool.from_defaults(
                async_fn=partial(get_stock_and_price, self._product_repo),
                name="get_stock_and_price",
                description="Проверить наличие размера и текущую цену."
            ),
            
            # 4. Создание заказа (фиксируем и репо, и user_id)
            FunctionTool.from_defaults(
                async_fn=partial(
                    create_order_request, 
                    self._order_repo, user_id=user_id
                ),
                name="create_order_request",
                description="""
                    Создать заявку на покупку. Нужно передать артикул и размер.
                """
            ),
            
            # 5. RAG Поиск
            FunctionTool.from_defaults(
                async_fn=partial(
                    rag_query_async,
                    vector_store=self._vector_store,
                    embedder=self._embedder,
                    config=self._rug_config
                ),
                name="retrieve_knowledge",
                description="""
                    Поиск по базе знаний (материалы, правила возврата, история бренда).
                """
            ),

            # Внешние инструменты без привязки зависимостей
            FunctionTool.from_defaults(
                async_fn=browser_get,
                name="browser_get",
                description="Получить содержимое веб-страницы по URL."
            ),
            FunctionTool.from_defaults(
                async_fn=download_image,
                name="download_image",
                description="Скачать картинку (возвращает base64)."
            ),
            FunctionTool.from_defaults(
                async_fn=duckduckgo_search, 
                name="duckduckgo_search", 
                description="Поиск в интернете через DuckDuckGo." 
            ),
        ]
        
        return tools