from dataclasses import dataclass
from typing import Optional
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ProductCreate:
    model_id: UUID
    article: str
    size: float
    price: int
    color: Optional[str] = None


@dataclass(frozen=True, slots=True)
class ModelCreate:
    brand: str
    model: str
    description: str


@dataclass(frozen=True, slots=True)
class StockUpdate:
    product_id: UUID
    warehouse: str
    quantity: int