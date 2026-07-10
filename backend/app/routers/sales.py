from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.sales import Customer, SalesOrder, SalesItem
from app.models.inventory import FinishedGood
from app.models.wallet import SafeTransaction, Wallet
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user
from app.routers.wallets import get_wallet_balance

router = APIRouter(prefix="/api/sales", tags=["Sales"])


class SaleItemIn(BaseModel):
    cup_size: str
    qty: int
    price_per_unit: float
    factory_source: str = "معمل النجوم"


class SaleCreate(BaseModel):
    customer_name: str
    driver_name: str = ""
    car_number: str = ""
    sale_date: str
    amount_paid_iqd: float = 0
    wallet: str = ""
    items: list[SaleItemIn]


# =========== CUSTOMERS ===========
@router.get("/customers")
async def list_customers(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(select(Customer).order_by(Customer.name))
    return {"customers": [{"id": c.id, "name": c.name, "phone": c.phone, "city": c.city} for c in result.scalars().all()]}


@router.post("/customers")
async def add_customer(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    existing = await db.execute(select(Customer).where(Customer.name == data.get("name")))
    if existing.scalar_one_or_none():
        raise BadRequestException("العميل موجود مسبقاً")
    customer = Customer(name=data["name"], phone=data.get("phone", ""), city=data.get("city", ""))
    db.add(customer)
    return {"status": "success", "message": "تم إضافة العميل", "id": customer.id}


# =========== SALES ===========
@router.get("/list")
async def list_sales(
    date_from: str = Query(""),
    date_to: str = Query(""),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(SalesOrder).order_by(SalesOrder.created_at.desc())

    if date_from and date_to:
        query = query.filter(SalesOrder.sale_date.between(date_from, date_to))
    if factory_name:
        query = query.filter(SalesOrder.factory_name == factory_name)

    result = await db.execute(query.limit(500))
    sales = result.scalars().all()

    return {
        "records": [
            {
                "id": s.sale_id,
                "customer": s.customer_name,
                "summary": s.items_summary,
                "total": s.total_price_iqd,
                "paid": s.amount_paid_iqd,
                "driver": s.driver_name,
                "car": s.car_number,
                "factory": s.factory_name,
                "date": s.sale_date,
            }
            for s in sales
        ]
    }


@router.post("")
async def create_sale(
    data: SaleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data.customer_name or not data.sale_date:
        raise BadRequestException("الرجاء إدخال اسم العميل والتاريخ")

    total = sum(item.qty * item.price_per_unit for item in data.items)
    summary = " | ".join(f"{item.cup_size} x{item.qty}" for item in data.items)

    year = int(data.sale_date[:4]) if data.sale_date else 2026
    factory_source = data.items[0].factory_source if data.items else ""

    sale = SalesOrder(
        customer_name=data.customer_name,
        items_summary=summary,
        total_price_iqd=total,
        amount_paid_iqd=data.amount_paid_iqd,
        wallet=data.wallet,
        driver_name=data.driver_name,
        car_number=data.car_number,
        factory_name=factory_source,
        sale_date=data.sale_date,
        year_filter=year,
    )
    db.add(sale)
    await db.flush()

    for item in data.items:
        si = SalesItem(
            sale_id=sale.sale_id,
            cup_size=item.cup_size,
            qty=item.qty,
            price_per_unit=item.price_per_unit,
            factory_source=item.factory_source,
        )
        db.add(si)

        # Update finished goods stock (deduct)
        fg = await db.execute(
            select(FinishedGood).where(
                FinishedGood.cup_size == item.cup_size,
                FinishedGood.factory_name == item.factory_source,
            )
        )
        fg_item = fg.scalar_one_or_none()
        if fg_item:
            fg_item.stock_in_cartons = max(0, fg_item.stock_in_cartons - item.qty)
        else:
            db.add(FinishedGood(
                cup_size=item.cup_size,
                factory_name=item.factory_source,
                stock_in_cartons=max(0, -item.qty),
            ))

    # Record wallet cash inflow
    if data.wallet and data.amount_paid_iqd > 0:
        wallet_check = await db.execute(select(Wallet).where(Wallet.name == data.wallet))
        if wallet_check.scalar_one_or_none():
            balance = await get_wallet_balance(db, data.wallet)
            db.add(SafeTransaction(
                type="In",
                amount=data.amount_paid_iqd,
                description=f"مبيعات: {data.customer_name} - {data.sale_date}",
                user_name=current_user.get("username", "system"),
                current_balance=balance + data.amount_paid_iqd,
                destination=data.customer_name,
                wallet_name=data.wallet,
                year_filter=year,
            ))

    return {"status": "success", "message": "تم حفظ الفاتورة", "id": sale.sale_id}


@router.get("/details")
async def sale_details(
    id: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    sale = await db.get(SalesOrder, id)
    if not sale:
        raise NotFoundException("الفاتورة غير موجودة")

    items_result = await db.execute(select(SalesItem).where(SalesItem.sale_id == id))
    items = items_result.scalars().all()

    return {
        "sale": [
            sale.customer_name,
            sale.driver_name,
            sale.car_number,
            sale.sale_date,
            sale.amount_paid_iqd,
            sale.total_price_iqd,
        ],
        "items": [[i.cup_size, i.qty, i.price_per_unit, i.factory_source] for i in items],
    }


@router.post("/update")
async def update_sale(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    sale = await db.get(SalesOrder, data.get("id"))
    if not sale:
        raise NotFoundException("الفاتورة غير موجودة")

    if "paid" in data:
        sale.amount_paid_iqd = float(data["paid"])
    if "date" in data:
        sale.sale_date = data["date"]

    return {"status": "success", "message": "تم التحديث"}


@router.post("/delete")
async def delete_sale(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    sale = await db.get(SalesOrder, data.get("id"))
    if not sale:
        raise NotFoundException("الفاتورة غير موجودة")

    # Restore inventory
    items_result = await db.execute(select(SalesItem).where(SalesItem.sale_id == data["id"]))
    for item in items_result.scalars().all():
        fg = await db.execute(
            select(FinishedGood).where(
                FinishedGood.cup_size == item.cup_size,
                FinishedGood.factory_name == item.factory_source,
            )
        )
        fg_item = fg.scalar_one_or_none()
        if fg_item:
            fg_item.stock_in_cartons += item.qty

    await db.execute(delete(SalesItem).where(SalesItem.sale_id == data["id"]))

    # Reverse wallet cash if paid
    if sale.amount_paid_iqd > 0:
        balance = await get_wallet_balance(db, sale.wallet)
        db.add(SafeTransaction(
            type="Out",
            amount=sale.amount_paid_iqd,
            description=f"حذف فاتورة مبيعات: {sale.customer_name}",
            user_name=current_user.get("username", "system"),
            current_balance=balance - sale.amount_paid_iqd,
            destination=sale.customer_name,
            wallet_name=sale.wallet,
            year_filter=sale.year_filter,
        ))

    await db.delete(sale)

    return {"status": "success", "message": "تم حذف الفاتورة"}
