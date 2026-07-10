from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.sales import SalesOrder
from app.models.purchase import PurchaseOrder
from app.models.expense import Expense
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/reports", tags=["Reports"])


@router.get("/annual/{year}")
async def annual_report(
    year: int,
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    # Sales
    sales_query = select(func.coalesce(func.sum(SalesOrder.total_price_iqd), 0)).where(
        SalesOrder.year_filter == year
    )
    if factory_name:
        sales_query = sales_query.where(SalesOrder.factory_name == factory_name)
    total_sales = (await db.execute(sales_query)).scalar() or 0

    # Purchases
    purchases_query = select(func.coalesce(func.sum(PurchaseOrder.total_price_iqd), 0)).where(
        PurchaseOrder.year_filter == year
    )
    if factory_name:
        purchases_query = purchases_query.where(PurchaseOrder.factory_name == factory_name)
    total_purchases = (await db.execute(purchases_query)).scalar() or 0

    # Expenses
    expenses_query = select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.year_filter == year
    )
    if factory_name:
        expenses_query = expenses_query.where(Expense.factory_name == factory_name)
    total_expenses = (await db.execute(expenses_query)).scalar() or 0

    net = total_sales - total_purchases - total_expenses

    return {
        "year": year,
        "total_sales": round(total_sales, 2),
        "total_purchases": round(total_purchases, 2),
        "total_expenses": round(total_expenses, 2),
        "net": round(net, 2),
    }


@router.get("/statement")
async def account_statement(
    account_name: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
    account_type: str = Query("customer"),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    transactions = []

    material: str = Query("")

    if account_type == "customer":
        query = select(SalesOrder).where(SalesOrder.customer_name == account_name)
        if date_from and date_to:
            query = query.filter(SalesOrder.sale_date.between(date_from, date_to))
        if factory_name:
            query = query.where(SalesOrder.factory_name == factory_name)
        if material:
            query = query.where(SalesOrder.items_summary.contains(material))
        result = await db.execute(query.order_by(SalesOrder.sale_date))
        for s in result.scalars().all():
            transactions.append({
                "date": s.sale_date,
                "type": "مبيعات",
                "details": s.items_summary,
                "debit": s.total_price_iqd,
                "credit": s.amount_paid_iqd,
                "balance": 0,
            })
    else:
        query = select(PurchaseOrder).where(PurchaseOrder.supplier_name == account_name)
        if date_from and date_to:
            query = query.filter(PurchaseOrder.purchase_date.between(date_from, date_to))
        if factory_name:
            query = query.where(PurchaseOrder.factory_name == factory_name)
        if material:
            query = query.where(PurchaseOrder.items_summary.contains(material))
        result = await db.execute(query.order_by(PurchaseOrder.purchase_date))
        for p in result.scalars().all():
            transactions.append({
                "date": p.purchase_date,
                "type": "مشتريات",
                "details": p.items_summary,
                "debit": p.total_price_iqd,
                "credit": p.amount_paid_iqd,
                "balance": 0,
            })

    running = 0
    for t in transactions:
        running += t["debit"] - t["credit"]
        t["balance"] = round(running, 2)

    return {"transactions": transactions, "total_debit": round(sum(t["debit"] for t in transactions), 2)}


@router.post("/bom-calculate")
async def bom_calculate(
    data: dict,
    current_user: dict = Depends(get_current_user),
):
    cup_size = data.get("cup_size", "4oz")
    cartons_per_run = float(data.get("cartons_per_run", 1000))
    raw_materials = data.get("raw_materials", [])
    shipping_cost = float(data.get("shipping_cost", 0))
    customs_cost = float(data.get("customs_cost", 0))
    transport_cost = float(data.get("transport_cost", 0))
    operational_monthly = float(data.get("operational_monthly", 0))
    machine_allocation = float(data.get("machine_allocation", 0))

    # Raw material cost per carton
    total_raw_per_run = sum(float(m.get("qty", 0)) * float(m.get("price", 0)) for m in raw_materials)
    raw_per_carton = total_raw_per_run / cartons_per_run if cartons_per_run > 0 else 0

    # Shipping costs per carton
    shipping_per_carton = (shipping_cost + customs_cost + transport_cost) / cartons_per_run if cartons_per_run > 0 else 0

    # Operational costs per carton
    operational_per_carton = (operational_monthly + machine_allocation) / cartons_per_run if cartons_per_run > 0 else 0

    total_per_carton = raw_per_carton + shipping_per_carton + operational_per_carton

    return {
        "cup_size": cup_size,
        "cartons_per_run": cartons_per_run,
        "raw_material_cost_per_carton": round(raw_per_carton, 2),
        "shipping_cost_per_carton": round(shipping_per_carton, 2),
        "operational_cost_per_carton": round(operational_per_carton, 2),
        "total_cost_per_carton": round(total_per_carton, 2),
    }
