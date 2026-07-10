import json

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.inventory import RawMaterial, FinishedGood
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


class RawMaterialManage(BaseModel):
    action: str  # add, edit, delete
    old_name: str = ""
    new_name: str = ""
    unit: str = ""


class AdjustStock(BaseModel):
    type: str  # raw, finished
    name: str
    factory: str
    qty: float


class SetReorder(BaseModel):
    type: str  # raw, finished
    name: str
    factory: str
    level: float


# =========== GET INVENTORY ===========
@router.get("/get")
async def get_inventory(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    raw_result = await db.execute(select(RawMaterial).order_by(RawMaterial.material_name))
    raw_materials = raw_result.scalars().all()

    finished_result = await db.execute(select(FinishedGood).order_by(FinishedGood.cup_size))
    finished_goods = finished_result.scalars().all()

    return {
        "raw": [
            {
                "name": r.material_name,
                "factory": r.factory_name,
                "unit": r.unit_type or "",
                "stock": r.current_stock,
                "reorder": r.reorder_level,
                "id": r.material_id,
            }
            for r in raw_materials
        ],
        "finished": [
            {
                "size": f.cup_size,
                "factory": f.factory_name,
                "stock": f.stock_in_cartons,
                "reorder": f.reorder_level,
                "id": f.id,
            }
            for f in finished_goods
        ],
    }


# =========== MANAGE RAW MATERIALS ===========
@router.post("/raw_materials/manage")
async def manage_raw_material(
    data: RawMaterialManage,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if data.action == "add":
        try:
            user_factories = json.loads(current_user.get("factory_ids", '["all"]'))
        except (json.JSONDecodeError, TypeError):
            user_factories = ["all"]
        default_factory = user_factories[0] if user_factories != ["all"] else "معمل النجوم"

        result = await db.execute(
            select(RawMaterial).where(
                RawMaterial.material_name == data.new_name,
                RawMaterial.factory_name == default_factory,
            )
        )
        if result.scalar_one_or_none():
            raise BadRequestException("المادة موجودة مسبقاً")

        mat = RawMaterial(
            material_name=data.new_name,
            unit_type=data.unit or "طن",
            factory_name=default_factory,
        )
        db.add(mat)

    elif data.action == "edit":
        result = await db.execute(
            select(RawMaterial).where(RawMaterial.material_name == data.old_name)
        )
        mat = result.scalar_one_or_none()
        if not mat:
            raise NotFoundException("المادة غير موجودة")
        mat.material_name = data.new_name
        if data.unit:
            mat.unit_type = data.unit

    elif data.action == "delete":
        result = await db.execute(
            select(RawMaterial).where(RawMaterial.material_name == data.old_name)
        )
        mats = result.scalars().all()
        for m in mats:
            await db.delete(m)

    return {"status": "success", "message": "تمت العملية بنجاح"}


# =========== ADJUST STOCK ===========
@router.post("/adjust")
async def adjust_stock(
    data: AdjustStock,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if data.type == "raw":
        result = await db.execute(
            select(RawMaterial).where(
                RawMaterial.material_name == data.name,
                RawMaterial.factory_name == data.factory,
            )
        )
        item = result.scalar_one_or_none()
        if not item:
            raise NotFoundException("المادة غير موجودة")
        item.current_stock = max(0, item.current_stock + data.qty)

    elif data.type == "finished":
        result = await db.execute(
            select(FinishedGood).where(
                FinishedGood.cup_size == data.name,
                FinishedGood.factory_name == data.factory,
            )
        )
        item = result.scalar_one_or_none()
        if not item:
            item = FinishedGood(
                cup_size=data.name,
                factory_name=data.factory,
                stock_in_cartons=max(0, int(data.qty)),
            )
            db.add(item)
        else:
            item.stock_in_cartons = max(0, item.stock_in_cartons + int(data.qty))

    return {"status": "success", "message": "تم تعديل الرصيد"}


# =========== SET REORDER LEVEL ===========
@router.post("/set_reorder")
async def set_reorder_level(
    data: SetReorder,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if data.type == "raw":
        result = await db.execute(
            select(RawMaterial).where(
                RawMaterial.material_name == data.name,
                RawMaterial.factory_name == data.factory,
            )
        )
        item = result.scalar_one_or_none()
    else:
        result = await db.execute(
            select(FinishedGood).where(
                FinishedGood.cup_size == data.name,
                FinishedGood.factory_name == data.factory,
            )
        )
        item = result.scalar_one_or_none()

    if not item:
        raise NotFoundException("العنصر غير موجود")

    item.reorder_level = data.level
    return {"status": "success", "message": "تم تحديث المؤشر"}
