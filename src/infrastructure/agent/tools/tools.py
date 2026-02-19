from typing import Annotated

from pydantic import Field

from application.interfaces import (
    IOrderRepository,
    IProductRepository,
)
from domain.entities import SneakerItem, SneakerModel


async def search_models(
    repo: IProductRepository,
    brand: Annotated[
        str | None, 
        Field(description="Бренд")
    ] = None,
    model: Annotated[
        str | None, 
        Field(description="Модель")
    ] = None,
    purpose: Annotated[
        str | None, 
        Field(description="Назначение")
    ] = None
) -> list[SneakerModel]:
    return await repo.search_models(brand, model, purpose)


async def get_model_details(
    repo: IProductRepository,
    model_id: Annotated[
        int, 
        Field(description="Уникальный числовой ID модели")
    ]
) -> SneakerModel | None:
    return await repo.get_model_details(model_id)


async def get_stock_and_price(
    repo: IProductRepository,
    article: Annotated[
        str | None, 
        Field(description="Артикул товара (например, 'CT2302-100')")
    ] = None,
    brand: Annotated[
        str | None, 
        Field(description="Бренд")
    ] = None,
    model: Annotated[
        str | None, 
        Field(description="Модель")
    ] = None,
    size_min: Annotated[
        float | None, 
        Field(description="Минимальный размер EU")
    ] = None,
    size_max: Annotated[
        float | None, 
        Field(description="Максимальный размер EU")
    ] = None,
    color: Annotated[
        str | None, 
        Field(description="Цвет")
    ] = None,
    warehouse: Annotated[
        str | None, 
        Field(description="Склад (город)")
    ] = None
) -> list[SneakerItem]:
    return await repo.get_stock_and_price(
        article, brand, model, size_min, size_max, color, warehouse
    )


async def create_order_request(
    repo: IOrderRepository,
    user_id: int,
    name: Annotated[
        str, 
        Field(description="Имя клиента для оформления заявки")
    ],
    phone: Annotated[
        str, 
        Field(description="Контактный телефон клиента")
    ],
    order_json: Annotated[
        str, 
        Field(
            description="""
                JSON-строка со списком товаров: 
                [{'article': '...', 'size': 42}]
            """
        )]
) -> int:
    return await repo.create_order(user_id, name, phone, order_json)