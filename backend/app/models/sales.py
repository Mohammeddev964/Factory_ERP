import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(50), default="")
    city: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SalesOrder(Base):
    __tablename__ = "sales_orders"

    sale_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    items_summary: Mapped[str] = mapped_column(Text, default="")
    total_price_iqd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    amount_paid_iqd: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    wallet: Mapped[str] = mapped_column(String(100), default="")
    driver_name: Mapped[str] = mapped_column(String(200), default="")
    car_number: Mapped[str] = mapped_column(String(50), default="")
    factory_name: Mapped[str] = mapped_column(String(100), default="")
    sale_date: Mapped[str] = mapped_column(String(10), nullable=False)
    year_filter: Mapped[int] = mapped_column(Integer, nullable=True, default=2026)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SalesItem(Base):
    __tablename__ = "sales_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sale_id: Mapped[str] = mapped_column(String(36), nullable=False)
    cup_size: Mapped[str] = mapped_column(String(50), nullable=False)
    qty: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    price_per_unit: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    factory_source: Mapped[str] = mapped_column(String(100), default="معمل النجوم")
