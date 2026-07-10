import json

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.wallet import SafeTransaction, Wallet
from app.schemas.wallet import TransferRequest, WalletCreate
from app.core.exceptions import BadRequestException, NotFoundException, ForbiddenException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/wallets", tags=["Wallets"])


async def get_wallet_balance(db: AsyncSession, wallet_name: str) -> float:
    result = await db.execute(
        select(func.coalesce(func.sum(SafeTransaction.amount), 0)).where(
            SafeTransaction.wallet_name == wallet_name,
            SafeTransaction.type == "In",
        )
    )
    credits = result.scalar() or 0

    result = await db.execute(
        select(func.coalesce(func.sum(SafeTransaction.amount), 0)).where(
            SafeTransaction.wallet_name == wallet_name,
            SafeTransaction.type == "Out",
        )
    )
    debits = result.scalar() or 0

    return round(credits - debits, 2)


@router.get("")
async def list_wallets(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(select(Wallet).order_by(Wallet.created_at))
    wallets = result.scalars().all()

    wallet_list = []
    for w in wallets:
        balance = await get_wallet_balance(db, w.name)
        wallet_list.append({"id": w.id, "name": w.name, "balance": balance})

    return {"wallets": wallet_list}


@router.post("")
async def create_wallet(
    data: WalletCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") not in ("super_admin", "factory_manager"):
        raise ForbiddenException("ليس لديك صلاحية إضافة محافظ")

    existing = await db.execute(select(Wallet).where(Wallet.name == data.name))
    if existing.scalar_one_or_none():
        raise BadRequestException("المحفظة موجودة مسبقاً")

    wallet = Wallet(name=data.name)
    db.add(wallet)
    await db.flush()

    return {"status": "success", "message": "تم إضافة المحفظة", "id": wallet.id}


@router.delete("/{wallet_id}")
async def delete_wallet(
    wallet_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") not in ("super_admin", "factory_manager"):
        raise ForbiddenException("ليس لديك صلاحية حذف محافظ")

    wallet = await db.get(Wallet, wallet_id)
    if not wallet:
        raise NotFoundException("المحفظة غير موجودة")

    await db.delete(wallet)
    return {"status": "success", "message": "تم حذف المحفظة"}


@router.post("/transfer")
async def transfer_balance(
    data: TransferRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if data.from_wallet == data.to_wallet:
        raise BadRequestException("لا يمكن التحويل إلى نفس المحفظة")
    if data.amount <= 0:
        raise BadRequestException("المبلغ غير صحيح")

    # Check wallets exist
    from_w = await db.execute(select(Wallet).where(Wallet.name == data.from_wallet))
    if not from_w.scalar_one_or_none():
        raise NotFoundException("المحفظة المصدر غير موجودة")

    to_w = await db.execute(select(Wallet).where(Wallet.name == data.to_wallet))
    if not to_w.scalar_one_or_none():
        raise NotFoundException("المحفظة الوجهة غير موجودة")

    # Check balance
    from_balance = await get_wallet_balance(db, data.from_wallet)
    if from_balance < data.amount:
        raise BadRequestException("الرصيد غير كافي للتحويل")

    from_balance_new = from_balance - data.amount
    to_balance = await get_wallet_balance(db, data.to_wallet)
    to_balance_new = to_balance + data.amount

    # Record Out transaction
    out_txn = SafeTransaction(
        type="Out",
        amount=data.amount,
        description=data.note or f"تحويل إلى {data.to_wallet}",
        user_name=current_user.get("username", "system"),
        current_balance=from_balance_new,
        destination=data.to_wallet,
        wallet_name=data.from_wallet,
    )
    db.add(out_txn)

    # Record In transaction
    in_txn = SafeTransaction(
        type="In",
        amount=data.amount,
        description=data.note or f"تحويل من {data.from_wallet}",
        user_name=current_user.get("username", "system"),
        current_balance=to_balance_new,
        destination=data.from_wallet,
        wallet_name=data.to_wallet,
    )
    db.add(in_txn)

    return {"status": "success", "message": "تم التحويل بنجاح"}


@router.get("/{wallet_name}/transactions")
async def wallet_transactions(
    wallet_name: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(SafeTransaction)
        .where(SafeTransaction.wallet_name == wallet_name)
        .order_by(SafeTransaction.created_at.desc())
        .limit(200)
    )
    transactions = result.scalars().all()

    return {
        "transactions": [
            {
                "transaction_id": t.transaction_id,
                "type": t.type,
                "amount": t.amount,
                "description": t.description,
                "user_name": t.user_name,
                "current_balance": t.current_balance,
                "destination": t.destination,
                "wallet_name": t.wallet_name,
                "created_at": t.created_at.isoformat() if t.created_at else "",
            }
            for t in transactions
        ]
    }
