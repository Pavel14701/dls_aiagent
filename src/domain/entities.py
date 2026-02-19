import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Mapping, Optional
from uuid import UUID


@dataclass
class SneakerModel:
    id: UUID
    brand: str
    model: str
    description: str
    total_stock: int = 0
    stock_by_warehouse: dict[str, int] = field(default_factory=dict)

    @classmethod
    def from_row(cls, row: Mapping) -> "SneakerModel":
        return cls(
            id=row["id"],
            brand=row["brand"],
            model=row["model"],
            description=row["description"],
            total_stock=row.get("total_qty", 0),
            stock_by_warehouse=row.get("stock_map", {}) 
        )


@dataclass
class SneakerItem:
    id: UUID
    article: Optional[str]
    brand: str
    model: str
    size: float
    color: Optional[str]
    price: int  # Храним в копейках
    total_stock: int = 0

    @classmethod
    def from_row(cls, row: Mapping) -> "SneakerItem":
        return cls(
            id=row["id"],
            article=row.get("article"),
            brand=row["brand"],
            model=row["model_name"],
            size=row["size"],
            color=row.get("color"),
            price=row["price"],
            total_stock=row.get("total_qty", 0)
        )


@dataclass
class OrderItem:
    brand: str
    model: str
    size: float
    color: str | None
    quantity: int
    price: float

    @classmethod 
    def from_raw(cls, data: dict) -> "OrderItem": 
        return cls(
            brand=data["brand"], 
            model=data["model"], 
            size=float(data["size"]), 
            color=data.get("color"), 
            quantity=int(data["quantity"]), 
            price=float(data["price"]), 
        )


@dataclass
class OrderCreateSchema:
    user_id: int
    customer_name: str
    customer_phone: str
    items: list[OrderItem]
    total_price: float
    warehouse_preference: str | None = None
    notes: str | None = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    @classmethod
    def from_raw(
        cls,
        user_id: int,
        customer_name: str,
        customer_phone: str,
        items: list[dict],
        total_price: float,
        warehouse_preference: str | None = None,
        notes: str | None = None,
    ) -> "OrderCreateSchema":
        mapped_items = [OrderItem.from_raw(i) for i in items]
        return cls(
            user_id=user_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            items=mapped_items,
            total_price=total_price,
            warehouse_preference=warehouse_preference,
            notes=notes,
        )

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)
