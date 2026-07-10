import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Wallet(Base):
    __tablename__ = "safes_wallets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SafeTransaction(Base):
    __tablename__ = "main_safe"

    transaction_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    type: Mapped[str] = mapped_column(String(10), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    user_name: Mapped[str] = mapped_column(String(100), nullable=False, default="system")
    current_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    destination: Mapped[str] = mapped_column(String(100), nullable=True)
    wallet_name: Mapped[str] = mapped_column(String(100), nullable=False)
    year_filter: Mapped[int] = mapped_column(nullable=True, default=2026)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
