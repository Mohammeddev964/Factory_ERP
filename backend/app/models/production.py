import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ProductionReport(Base):
    __tablename__ = "production_reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    report_date: Mapped[str] = mapped_column(String(10), nullable=False)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False)
    shift: Mapped[str] = mapped_column(String(20), nullable=False)
    cup_size: Mapped[str] = mapped_column(String(50), nullable=False)
    brand: Mapped[str] = mapped_column(String(200), default="")
    qty_produced: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    qty_waste: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    year_filter: Mapped[int] = mapped_column(Integer, nullable=True, default=2026)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
