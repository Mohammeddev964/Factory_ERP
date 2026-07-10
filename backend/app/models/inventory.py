import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class RawMaterial(Base):
    __tablename__ = "raw_materials"

    material_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    material_name: Mapped[str] = mapped_column(String(200), nullable=False)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False, default="معمل النجوم")
    unit_type: Mapped[str] = mapped_column(String(50), nullable=True)
    current_stock: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    reorder_level: Mapped[float] = mapped_column(Float, nullable=False, default=10)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # Unique constraint on name + factory
        None,
    )


class FinishedGood(Base):
    __tablename__ = "finished_goods"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    cup_size: Mapped[str] = mapped_column(String(50), nullable=False)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False, default="معمل النجوم")
    stock_in_cartons: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    reorder_level: Mapped[float] = mapped_column(Float, nullable=False, default=100)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
