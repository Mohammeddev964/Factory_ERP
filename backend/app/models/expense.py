import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Expense(Base):
    __tablename__ = "expenses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    amount: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(200), default="")
    wallet_name: Mapped[str] = mapped_column(String(200), default="")
    factory_name: Mapped[str] = mapped_column(String(100), default="")
    expense_date: Mapped[str] = mapped_column(String(10), nullable=False)
    year_filter: Mapped[int] = mapped_column(default=2026)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
