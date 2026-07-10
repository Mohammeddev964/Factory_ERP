from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.finance import CustomerReceipt
from app.models.wallet import SafeTransaction, Wallet
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user
from app.routers.wallets import get_wallet_balance

router = APIRouter(prefix="/api/receipts", tags=["Receipts"])


class ReceiptCreate(BaseModel):
    customer_name: str
    amount: float
    wallet_name: str
    receipt_date: str
    factory_name: str = ""


@router.post("")
async def create_receipt(
    data: ReceiptCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data.customer_name or data.amount <= 0:
        raise BadRequestException("الرجاء إدخال اسم العميل ومبلغ صحيح")
    if not data.wallet_name:
        raise BadRequestException("الرجاء اختيار المحفظة")

    wallet = await db.execute(select(Wallet).where(Wallet.name == data.wallet_name))
    if not wallet.scalar_one_or_none():
        raise NotFoundException("المحفظة غير موجودة")

    year = int(data.receipt_date[:4]) if data.receipt_date else 2026
    balance = await get_wallet_balance(db, data.wallet_name)
    new_balance = balance + data.amount

    receipt = CustomerReceipt(
        customer_name=data.customer_name,
        amount=data.amount,
        wallet_name=data.wallet_name,
        receipt_date=data.receipt_date,
        factory_name=data.factory_name,
        year_filter=year,
        user_name=current_user.get("username", "system"),
    )
    db.add(receipt)

    txn = SafeTransaction(
        type="In",
        amount=data.amount,
        description=f"سند قبض من {data.customer_name} - {data.receipt_date}",
        user_name=current_user.get("username", "system"),
        current_balance=new_balance,
        destination=data.customer_name,
        wallet_name=data.wallet_name,
        year_filter=year,
    )
    db.add(txn)

    return {"status": "success", "message": "تم تسجيل سند القبض", "id": receipt.id}


@router.get("/list")
async def list_receipts(
    date_from: str = Query(""),
    date_to: str = Query(""),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(CustomerReceipt).order_by(CustomerReceipt.created_at.desc())
    if date_from and date_to:
        query = query.where(CustomerReceipt.receipt_date.between(date_from, date_to))
    if factory_name:
        query = query.where(CustomerReceipt.factory_name == factory_name)

    result = await db.execute(query.limit(500))
    receipts = result.scalars().all()

    return {
        "receipts": [
            {
                "id": r.id,
                "customer_name": r.customer_name,
                "amount": r.amount,
                "wallet_name": r.wallet_name,
                "receipt_date": r.receipt_date,
                "factory_name": r.factory_name,
                "created_at": r.created_at.isoformat() if r.created_at else "",
            }
            for r in receipts
        ]
    }


@router.delete("/{receipt_id}")
async def delete_receipt(
    receipt_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    receipt = await db.get(CustomerReceipt, receipt_id)
    if not receipt:
        raise NotFoundException("سند القبض غير موجود")

    balance = await get_wallet_balance(db, receipt.wallet_name)
    new_balance = balance - receipt.amount

    txn = SafeTransaction(
        type="Out",
        amount=receipt.amount,
        description=f"حذف سند قبض من {receipt.customer_name} - {receipt.receipt_date}",
        user_name=current_user.get("username", "system"),
        current_balance=new_balance,
        destination=receipt.customer_name,
        wallet_name=receipt.wallet_name,
        year_filter=receipt.year_filter,
    )
    db.add(txn)
    await db.delete(receipt)

    return {"status": "success", "message": "تم حذف سند القبض"}
