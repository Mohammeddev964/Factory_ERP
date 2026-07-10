import openpyxl
from fastapi import APIRouter, Depends, File, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.production import ProductionReport
from app.models.inventory import FinishedGood
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/production", tags=["Production"])


class ProductionIn(BaseModel):
    report_date: str
    factory_name: str
    shift: str
    cup_size: str
    brand: str = ""
    qty_produced: float = 0
    qty_waste: float = 0


async def _update_finished_goods(db: AsyncSession, factory_name: str, cup_size: str, qty: float):
    fg = await db.execute(
        select(FinishedGood).where(
            FinishedGood.factory_name == factory_name,
            FinishedGood.cup_size == cup_size,
        )
    )
    existing = fg.scalar_one_or_none()
    if existing:
        existing.stock_in_cartons += qty
    else:
        db.add(FinishedGood(
            factory_name=factory_name,
            cup_size=cup_size,
            stock_in_cartons=qty,
        ))


@router.post("")
async def add_production(
    data: ProductionIn,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data.report_date or not data.factory_name or not data.shift or not data.cup_size:
        raise BadRequestException("الرجاء إدخال جميع الحقول المطلوبة")

    year = int(data.report_date[:4]) if data.report_date else 2026

    record = ProductionReport(
        report_date=data.report_date,
        factory_name=data.factory_name,
        shift=data.shift,
        cup_size=data.cup_size,
        brand=data.brand,
        qty_produced=data.qty_produced,
        qty_waste=data.qty_waste,
        year_filter=year,
    )
    db.add(record)

    await _update_finished_goods(db, data.factory_name, data.cup_size, data.qty_produced)

    return {"status": "success", "message": "تم تسجيل الإنتاج", "id": record.id}


@router.post("/bulk")
async def bulk_add_production(
    data: list[ProductionIn],
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data:
        raise BadRequestException("الرجاء إدخال بيانات الإنتاج")

    ids = []
    for item in data:
        year = int(item.report_date[:4]) if item.report_date else 2026
        record = ProductionReport(
            report_date=item.report_date,
            factory_name=item.factory_name,
            shift=item.shift,
            cup_size=item.cup_size,
            brand=item.brand,
            qty_produced=item.qty_produced,
            qty_waste=item.qty_waste,
            year_filter=year,
        )
        db.add(record)
        ids.append(record.id)

        await _update_finished_goods(db, item.factory_name, item.cup_size, item.qty_produced)

    return {"status": "success", "message": f"تم تسجيل {len(ids)} سجل", "ids": ids}


@router.get("/list")
async def list_production(
    date_from: str = Query(""),
    date_to: str = Query(""),
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(ProductionReport).order_by(ProductionReport.created_at.desc())

    if date_from and date_to:
        query = query.filter(ProductionReport.report_date.between(date_from, date_to))
    if factory_name:
        query = query.filter(ProductionReport.factory_name == factory_name)

    result = await db.execute(query.limit(1000))
    records = result.scalars().all()

    return {
        "records": [
            {
                "id": r.id,
                "date": r.report_date,
                "factory": r.factory_name,
                "shift": r.shift,
                "cup_size": r.cup_size,
                "brand": r.brand,
                "qty": r.qty_produced,
                "waste": r.qty_waste,
            }
            for r in records
        ]
    }


@router.put("/{record_id}")
async def update_production(
    record_id: str,
    data: ProductionIn,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    record = await db.get(ProductionReport, record_id)
    if not record:
        raise NotFoundException("سجل الإنتاج غير موجود")

    # Reverse old stock change
    old_fg = await db.execute(
        select(FinishedGood).where(
            FinishedGood.factory_name == record.factory_name,
            FinishedGood.cup_size == record.cup_size,
        )
    )
    old_fg_item = old_fg.scalar_one_or_none()
    if old_fg_item:
        old_fg_item.stock_in_cartons = max(0, old_fg_item.stock_in_cartons - record.qty_produced)

    record.report_date = data.report_date
    record.factory_name = data.factory_name
    record.shift = data.shift
    record.cup_size = data.cup_size
    record.brand = data.brand
    record.qty_produced = data.qty_produced
    record.qty_waste = data.qty_waste

    await _update_finished_goods(db, data.factory_name, data.cup_size, data.qty_produced)

    return {"status": "success", "message": "تم تحديث سجل الإنتاج"}


@router.delete("/{record_id}")
async def delete_production(
    record_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    record = await db.get(ProductionReport, record_id)
    if not record:
        raise NotFoundException("سجل الإنتاج غير موجود")

    # Reverse stock
    fg = await db.execute(
        select(FinishedGood).where(
            FinishedGood.factory_name == record.factory_name,
            FinishedGood.cup_size == record.cup_size,
        )
    )
    fg_item = fg.scalar_one_or_none()
    if fg_item:
        fg_item.stock_in_cartons = max(0, fg_item.stock_in_cartons - record.qty_produced)

    await db.delete(record)

    return {"status": "success", "message": "تم حذف سجل الإنتاج"}


@router.post("/import_excel")
async def import_excel(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not file.filename or not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise BadRequestException("الرجاء رفع ملف Excel صحيح")

    contents = await file.read()
    wb = openpyxl.load_workbook(contents, read_only=True)
    ws = wb.active

    rows_imported = 0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not row[0]:
            continue
        try:
            report_date = str(row[0]) if row[0] else ""
            factory_name = str(row[1]) if row[1] else ""
            shift = str(row[2]) if row[2] else ""
            cup_size = str(row[3]) if row[3] else ""
            brand = str(row[4]) if row[4] else ""
            qty_produced = float(row[5]) if row[5] else 0
            qty_waste = float(row[6]) if row[6] else 0
            year = int(report_date[:4]) if report_date else 2026

            record = ProductionReport(
                report_date=report_date,
                factory_name=factory_name,
                shift=shift,
                cup_size=cup_size,
                brand=brand,
                qty_produced=qty_produced,
                qty_waste=qty_waste,
                year_filter=year,
            )
            db.add(record)

            await _update_finished_goods(db, factory_name, cup_size, qty_produced)
            rows_imported += 1
        except (ValueError, IndexError):
            continue

    return {"status": "success", "message": f"تم استيراد {rows_imported} سجل"}
