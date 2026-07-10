import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class CustomerReceipt(Base):
    __tablename__ = "customer_receipts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_name: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    wallet_name: Mapped[str] = mapped_column(String(100), nullable=False)
    receipt_date: Mapped[str] = mapped_column(String(10), nullable=False)
    factory_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    year_filter: Mapped[int] = mapped_column(nullable=True, default=2026)
    user_name: Mapped[str] = mapped_column(String(100), nullable=False, default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
