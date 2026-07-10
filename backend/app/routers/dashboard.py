from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.sales import SalesOrder
from app.models.purchase import PurchaseOrder
from app.models.inventory import RawMaterial, FinishedGood
from app.models.wallet import Wallet
from app.models.expense import Expense
from app.routers.wallets import get_wallet_balance
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/summary")
async def dashboard_summary(
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    now = datetime.now()
    current_month = f"{now.year}-{now.month:02d}"

    # This month sales
    sales_query = select(func.coalesce(func.sum(SalesOrder.total_price_iqd), 0)).where(
        SalesOrder.sale_date.like(f"{current_month}%")
    )
    if factory_name:
        sales_query = sales_query.where(SalesOrder.factory_name == factory_name)
    month_sales = (await db.execute(sales_query)).scalar() or 0

    # This month expenses
    exp_query = select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.expense_date.like(f"{current_month}%")
    )
    if factory_name:
        exp_query = exp_query.where(Expense.factory_name == factory_name)
    month_expenses = (await db.execute(exp_query)).scalar() or 0

    # Pending invoices
    pending_query = select(func.count()).select_from(SalesOrder).where(
        SalesOrder.amount_paid_iqd < SalesOrder.total_price_iqd
    )
    if factory_name:
        pending_query = pending_query.where(SalesOrder.factory_name == factory_name)
    pending_invoices = (await db.execute(pending_query)).scalar() or 0

    # Low stock alerts
    low_raw_query = select(func.count()).select_from(RawMaterial).where(
        RawMaterial.current_stock <= RawMaterial.reorder_level
    )
    if factory_name:
        low_raw_query = low_raw_query.where(RawMaterial.factory_name == factory_name)
    low_materials = (await db.execute(low_raw_query)).scalar() or 0

    low_fg_query = select(func.count()).select_from(FinishedGood).where(
        FinishedGood.stock_in_cartons <= FinishedGood.reorder_level
    )
    if factory_name:
        low_fg_query = low_fg_query.where(FinishedGood.factory_name == factory_name)
    low_finished = (await db.execute(low_fg_query)).scalar() or 0

    # Wallet balances
    wallets_result = await db.execute(select(Wallet))
    wallets = []
    for w in wallets_result.scalars().all():
        balance = await get_wallet_balance(db, w.name)
        wallets.append({"name": w.name, "balance": balance})

    return {
        "month_sales": round(month_sales, 2),
        "month_expenses": round(month_expenses, 2),
        "pending_invoices": pending_invoices,
        "low_materials": low_materials,
        "low_finished": low_finished,
        "wallets": wallets,
    }


@router.get("/alerts")
async def dashboard_alerts(
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    alerts = []

    # Low raw materials
    raw_query = select(RawMaterial).where(RawMaterial.current_stock <= RawMaterial.reorder_level)
    if factory_name:
        raw_query = raw_query.where(RawMaterial.factory_name == factory_name)
    raw_result = await db.execute(raw_query)
    for rm in raw_result.scalars().all():
        alerts.append({
            "type": "warning",
            "message": f"المادة {rm.material_name} في {rm.factory_name} أقل من الحد الأدنى ({rm.current_stock}/{rm.reorder_level})",
        })

    # Low finished goods
    fg_query = select(FinishedGood).where(FinishedGood.stock_in_cartons <= FinishedGood.reorder_level)
    if factory_name:
        fg_query = fg_query.where(FinishedGood.factory_name == factory_name)
    fg_result = await db.execute(fg_query)
    for fg in fg_result.scalars().all():
        alerts.append({
            "type": "warning",
            "message": f"مخزون {fg.cup_size} في {fg.factory_name} أقل من الحد الأدنى ({fg.stock_in_cartons}/{fg.reorder_level})",
        })

    # Pending invoices
    pending_query = select(SalesOrder).where(SalesOrder.amount_paid_iqd < SalesOrder.total_price_iqd).order_by(SalesOrder.sale_date.desc()).limit(10)
    if factory_name:
        pending_query = pending_query.where(SalesOrder.factory_name == factory_name)
    pending = await db.execute(pending_query)
    for s in pending.scalars().all():
        remaining = s.total_price_iqd - s.amount_paid_iqd
        alerts.append({
            "type": "info",
            "message": f"فاتورة {s.customer_name} بتاريخ {s.sale_date} — المتبقي {remaining:,.0f} د.ع",
        })

    return {"alerts": alerts}


@router.get("/per_factory")
async def dashboard_per_factory(
    year: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    factories = ["معمل النجوم", "معمل مينا"]
    result = []
    for f_name in factories:
        sales = (await db.execute(
            select(func.coalesce(func.sum(SalesOrder.total_price_iqd), 0)).where(
                SalesOrder.sale_date.like(f"{year}%"), SalesOrder.factory_name == f_name
            )
        )).scalar() or 0
        purchases = (await db.execute(
            select(func.coalesce(func.sum(PurchaseOrder.total_price_iqd), 0)).where(
                PurchaseOrder.purchase_date.like(f"{year}%"), PurchaseOrder.factory_name == f_name
            )
        )).scalar() or 0
        expenses = (await db.execute(
            select(func.coalesce(func.sum(Expense.amount), 0)).where(
                Expense.expense_date.like(f"{year}%"), Expense.factory_name == f_name
            )
        )).scalar() or 0
        result.append({
            "factory": f_name,
            "total_sales": round(sales, 2),
            "total_purchases": round(purchases, 2),
            "total_expenses": round(expenses, 2),
            "net": round(sales - purchases - expenses, 2),
        })
    return result
