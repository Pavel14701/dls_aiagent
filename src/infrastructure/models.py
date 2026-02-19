import uuid

from sqlalchemy import (
    BigInteger,
    Computed,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import TSVECTOR
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from uuid6 import uuid7


class Base(DeclarativeBase):
    """Базовый класс для всех моделей."""
    pass


# --- Слой Пользователей ---

class UserModel(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    username: Mapped[str | None] = mapped_column(String(64))
    full_name: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now()) 
    orders: Mapped[list["Order"]] = relationship(back_populates="user")

    def __repr__(self) -> str:
        return f"User(id={self.id}, username={self.username})"


# --- Слой Товаров ---

class ProductModel(Base):
    __tablename__ = "product_models"
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid7
    )
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    search_vector: Mapped[dict | None] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('russian', brand || ' ' || model || ' ' || description)",
            persisted=True
        )
    )
    products: Mapped[list["Product"]] = relationship(back_populates="model")
    
    __table_args__ = (
        UniqueConstraint("brand", "model", name="uq_brand_model"),
        Index("idx_product_search", "search_vector", postgresql_using="gin"),
    )


class Product(Base):
    __tablename__ = "products"
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid7
    )
    article: Mapped[str | None] = mapped_column(String(50), index=True)
    size: Mapped[float] = mapped_column(Float, nullable=False)
    color: Mapped[str | None] = mapped_column(String(50))
    price: Mapped[int] = mapped_column(Integer, nullable=False)
    model_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("product_models.id"), nullable=False
    )
    model: Mapped["ProductModel"] = relationship(back_populates="products")
    stocks: Mapped[list["StockByWarehouse"]] = relationship(back_populates="product")


class StockByWarehouse(Base):
    __tablename__ = "stock_by_warehouses"
    product_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), 
        ForeignKey("products.id", ondelete="CASCADE"), 
        primary_key=True
    )
    warehouse: Mapped[str] = mapped_column(
        String(100), 
        primary_key=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=0)
    product: Mapped["Product"] = relationship(back_populates="stocks")


# --- Слой Заказов ---

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid7
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    customer_name: Mapped[str | None] = mapped_column(String(255))
    customer_phone: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(50), default="new")
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    user: Mapped["UserModel"] = relationship(back_populates="orders")
    items: Mapped[list["OrderItem"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid7
    )
    order_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("orders.id", ondelete="CASCADE")
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("products.id")
    )
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    price_at_order: Mapped[int] = mapped_column(Integer)
    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()