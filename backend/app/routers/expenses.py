from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.expense import Expense
from app.models.wallet import SafeTransaction, Wallet
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/expenses", tags=["Expenses"])


@router.get("")
async def list_expenses(
    date_from: str = Query(""),
    date_to: str = Query(""),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(Expense).order_by(Expense.created_at.desc())

    if date_from and date_to:
        query = query.filter(Expense.expense_date.between(date_from, date_to))
    if factory_name:
        query = query.filter(Expense.factory_name == factory_name)

    result = await db.execute(query.limit(500))
    records = result.scalars().all()

    return {
        "records": [
            {
                "id": r.id,
                "amount": r.amount,
                "description": r.description,
                "category": r.category,
                "wallet": r.wallet_name,
                "factory": r.factory_name,
                "date": r.expense_date,
            }
            for r in records
        ]
    }


@router.post("")
async def add_expense(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    amount = float(data.get("amount", 0))
    if amount <= 0:
        raise BadRequestException("المبلغ غير صحيح")
    if not data.get("expense_date"):
        raise BadRequestException("الرجاء إدخال التاريخ")

    year = int(data["expense_date"][:4]) if data.get("expense_date") else 2026

    expense = Expense(
        amount=amount,
        description=data.get("description", ""),
        category=data.get("category", ""),
        wallet_name=data.get("wallet_name", ""),
        factory_name=data.get("factory_name", ""),
        expense_date=data["expense_date"],
        year_filter=year,
    )
    db.add(expense)

    # Deduct from wallet
    if data.get("wallet_name"):
        wallet = await db.execute(select(Wallet).where(Wallet.name == data["wallet_name"]))
        if wallet.scalar_one_or_none():
            from app.routers.wallets import get_wallet_balance
            balance = await get_wallet_balance(db, data["wallet_name"])
            txn = SafeTransaction(
                type="Out",
                amount=amount,
                description=data.get("description", "مصروف"),
                user_name=current_user.get("username", "system"),
                current_balance=balance - amount,
                destination="مصروفات",
                wallet_name=data["wallet_name"],
            )
            db.add(txn)

    return {"status": "success", "message": "تم تسجيل المصروف", "id": expense.id}


@router.delete("/{expense_id}")
async def delete_expense(
    expense_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    expense = await db.get(Expense, expense_id)
    if not expense:
        raise NotFoundException("المصروف غير موجود")

    # Restore wallet
    if expense.wallet_name and expense.amount > 0:
        wallet = await db.execute(select(Wallet).where(Wallet.name == expense.wallet_name))
        if wallet.scalar_one_or_none():
            from app.routers.wallets import get_wallet_balance
            balance = await get_wallet_balance(db, expense.wallet_name)
            txn = SafeTransaction(
                type="In",
                amount=expense.amount,
                description=f"إلغاء مصروف: {expense.description}",
                user_name=current_user.get("username", "system"),
                current_balance=balance + expense.amount,
                destination="مصروفات",
                wallet_name=expense.wallet_name,
            )
            db.add(txn)

    await db.delete(expense)
    return {"status": "success", "message": "تم حذف المصروف"}
