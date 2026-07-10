import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(50), default="")
    city: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    purchase_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    supplier_name: Mapped[str] = mapped_column(String(200), nullable=False)
    items_summary: Mapped[str] = mapped_column(Text, default="")
    total_price_iqd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    total_price_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    amount_paid_iqd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    shipping_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    customs_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    transport_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    unloading_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    factory_name: Mapped[str] = mapped_column(String(100), default="")
    purchase_date: Mapped[str] = mapped_column(String(10), nullable=False)
    wallet: Mapped[str] = mapped_column(String(200), default="")
    year_filter: Mapped[int] = mapped_column(Integer, nullable=True, default=2026)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PurchaseItem(Base):
    __tablename__ = "purchase_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    purchase_id: Mapped[str] = mapped_column(String(36), nullable=False)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False)
    material_name: Mapped[str] = mapped_column(String(200), nullable=False)
    cup_size: Mapped[str] = mapped_column(String(50), default="")
    brand: Mapped[str] = mapped_column(String(200), default="")
    qty_in_kilo: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    unit: Mapped[str] = mapped_column(String(20), default="كغم")
    price_per_unit: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), default="IQD")
