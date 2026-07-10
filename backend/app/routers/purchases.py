from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.purchase import Supplier, PurchaseOrder, PurchaseItem
from app.models.inventory import RawMaterial
from app.models.wallet import SafeTransaction, Wallet
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/purchases", tags=["Purchases"])


class PurchaseItemIn(BaseModel):
    factory_name: str
    material_name: str
    cup_size: str = ""
    brand: str = ""
    qty_in_kilo: float = 0
    unit: str = "كغم"
    price_per_unit: float = 0
    currency: str = "IQD"


class PurchaseCreate(BaseModel):
    supplier_name: str
    purchase_date: str
    wallet: str = ""
    amount_paid_iqd: float = 0
    exchange_rate: float = 1500
    shipping_cost: float = 0
    customs_cost: float = 0
    transport_cost: float = 0
    unloading_cost: float = 0
    items: list[PurchaseItemIn]


# =========== SUPPLIERS ===========
@router.get("/suppliers")
async def list_suppliers(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    result = await db.execute(select(Supplier).order_by(Supplier.name))
    return {"suppliers": [{"id": s.id, "name": s.name, "phone": s.phone, "city": s.city} for s in result.scalars().all()]}


@router.post("/suppliers")
async def add_supplier(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    existing = await db.execute(select(Supplier).where(Supplier.name == data.get("name")))
    if existing.scalar_one_or_none():
        raise BadRequestException("المورد موجود مسبقاً")
    supplier = Supplier(name=data["name"], phone=data.get("phone", ""), city=data.get("city", ""))
    db.add(supplier)
    return {"status": "success", "message": "تم إضافة المورد", "id": supplier.id}


# =========== PURCHASES ===========
@router.get("/list")
async def list_purchases(
    date_from: str = Query(""),
    date_to: str = Query(""),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(PurchaseOrder).order_by(PurchaseOrder.created_at.desc())

    if date_from and date_to:
        query = query.filter(PurchaseOrder.purchase_date.between(date_from, date_to))
    if factory_name:
        query = query.filter(PurchaseOrder.factory_name == factory_name)

    result = await db.execute(query.limit(500))
    purchases = result.scalars().all()

    return {
        "records": [
            {
                "id": p.purchase_id,
                "supplier": p.supplier_name,
                "summary": p.items_summary,
                "total": p.total_price_iqd,
                "total_usd": p.total_price_usd,
                "paid": p.amount_paid_iqd,
                "shipping": p.shipping_cost,
                "customs": p.customs_cost,
                "transport": p.transport_cost,
                "unloading": p.unloading_cost,
                "wallet": p.wallet,
                "factory": p.factory_name,
                "date": p.purchase_date,
            }
            for p in purchases
        ]
    }


@router.post("")
async def create_purchase(
    data: PurchaseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data.supplier_name or not data.purchase_date:
        raise BadRequestException("الرجاء إدخال اسم المورد والتاريخ")

    items_total_iqd = 0
    items_total_usd = 0
    summary_parts = []

    for item in data.items:
        line_total = item.qty_in_kilo * item.price_per_unit
        if item.currency == "USD":
            items_total_usd += line_total
        else:
            items_total_iqd += line_total
        summary_parts.append(f"{item.material_name} {item.cup_size} x{item.qty_in_kilo}")

    fees = data.shipping_cost + data.customs_cost + data.transport_cost + data.unloading_cost
    total_iqd = items_total_iqd + items_total_usd * data.exchange_rate + fees
    total_usd = items_total_usd

    year = int(data.purchase_date[:4]) if data.purchase_date else 2026
    summary = " | ".join(summary_parts)
    factory_source = data.items[0].factory_name if data.items else ""

    po = PurchaseOrder(
        supplier_name=data.supplier_name,
        items_summary=summary,
        total_price_iqd=total_iqd,
        total_price_usd=total_usd,
        amount_paid_iqd=data.amount_paid_iqd,
        shipping_cost=data.shipping_cost,
        customs_cost=data.customs_cost,
        transport_cost=data.transport_cost,
        unloading_cost=data.unloading_cost,
        factory_name=factory_source,
        purchase_date=data.purchase_date,
        wallet=data.wallet,
        year_filter=year,
    )
    db.add(po)
    await db.flush()

    for item in data.items:
        pi = PurchaseItem(
            purchase_id=po.purchase_id,
            factory_name=item.factory_name,
            material_name=item.material_name,
            cup_size=item.cup_size,
            brand=item.brand,
            qty_in_kilo=item.qty_in_kilo,
            unit=item.unit,
            price_per_unit=item.price_per_unit,
            currency=item.currency,
        )
        db.add(pi)

        # Update raw material stock
        rm = await db.execute(
            select(RawMaterial).where(
                RawMaterial.material_name == item.material_name,
                RawMaterial.factory_name == item.factory_name,
            )
        )
        existing_rm = rm.scalar_one_or_none()
        if existing_rm:
            existing_rm.current_stock += item.qty_in_kilo
        else:
            db.add(RawMaterial(
                material_name=item.material_name,
                factory_name=item.factory_name,
                unit_type=item.unit,
                current_stock=item.qty_in_kilo,
            ))

    # Record wallet deduction
    if data.wallet and data.amount_paid_iqd > 0:
        wallet = await db.execute(select(Wallet).where(Wallet.name == data.wallet))
        if wallet.scalar_one_or_none():
            from app.routers.wallets import get_wallet_balance
            balance = await get_wallet_balance(db, data.wallet)
            txn = SafeTransaction(
                type="Out",
                amount=data.amount_paid_iqd,
                description=f"مشتريات: {data.supplier_name}",
                user_name=current_user.get("username", "system"),
                current_balance=balance - data.amount_paid_iqd,
                destination=data.supplier_name,
                wallet_name=data.wallet,
            )
            db.add(txn)

    return {"status": "success", "message": "تم حفظ أمر الشراء", "id": po.purchase_id}


@router.get("/details")
async def purchase_details(
    id: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    po = await db.get(PurchaseOrder, id)
    if not po:
        raise NotFoundException("أمر الشراء غير موجود")

    items_result = await db.execute(select(PurchaseItem).where(PurchaseItem.purchase_id == id))
    items = items_result.scalars().all()

    return {
        "purchase": [
            po.supplier_name,
            po.purchase_date,
            po.amount_paid_iqd,
            po.total_price_iqd,
            po.shipping_cost,
            po.customs_cost,
            po.transport_cost,
            po.unloading_cost,
            po.wallet,
        ],
        "items": [[i.factory_name, i.material_name, i.cup_size, i.brand, i.qty_in_kilo, i.unit, i.price_per_unit, i.currency] for i in items],
    }


@router.post("/update")
async def update_purchase(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    po = await db.get(PurchaseOrder, data.get("id"))
    if not po:
        raise NotFoundException("أمر الشراء غير موجود")

    if "paid" in data:
        po.amount_paid_iqd = float(data["paid"])
    if "date" in data:
        po.purchase_date = data["date"]

    return {"status": "success", "message": "تم التحديث"}


@router.post("/delete")
async def delete_purchase(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    po = await db.get(PurchaseOrder, data.get("id"))
    if not po:
        raise NotFoundException("أمر الشراء غير موجود")

    # Restore raw materials inventory
    items_result = await db.execute(select(PurchaseItem).where(PurchaseItem.purchase_id == data["id"]))
    for item in items_result.scalars().all():
        rm = await db.execute(
            select(RawMaterial).where(
                RawMaterial.material_name == item.material_name,
                RawMaterial.factory_name == item.factory_name,
            )
        )
        existing_rm = rm.scalar_one_or_none()
        if existing_rm:
            existing_rm.current_stock = max(0, existing_rm.current_stock - item.qty_in_kilo)

    # Restore wallet
    if po.wallet and po.amount_paid_iqd > 0:
        wallet = await db.execute(select(Wallet).where(Wallet.name == po.wallet))
        if wallet.scalar_one_or_none():
            from app.routers.wallets import get_wallet_balance
            balance = await get_wallet_balance(db, po.wallet)
            txn = SafeTransaction(
                type="In",
                amount=po.amount_paid_iqd,
                description=f"إلغاء مشتريات: {po.supplier_name}",
                user_name=current_user.get("username", "system"),
                current_balance=balance + po.amount_paid_iqd,
                destination=po.supplier_name,
                wallet_name=po.wallet,
            )
            db.add(txn)

    await db.execute(delete(PurchaseItem).where(PurchaseItem.purchase_id == data["id"]))
    await db.delete(po)

    return {"status": "success", "message": "تم حذف أمر الشراء"}
