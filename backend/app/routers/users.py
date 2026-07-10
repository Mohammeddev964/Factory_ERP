import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.core.security import hash_password
from app.core.exceptions import BadRequestException, NotFoundException, ForbiddenException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get("")
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") != "super_admin":
        raise ForbiddenException("غير مصرح لك بعرض المستخدمين")

    result = await db.execute(select(User).order_by(User.username))
    users = result.scalars().all()

    return {
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role,
                "factory_ids": u.factory_ids,
                "is_active": u.is_active,
                "last_login": u.last_login.isoformat() if u.last_login else None,
            }
            for u in users
        ]
    }


@router.post("")
async def create_user(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") != "super_admin":
        raise ForbiddenException("غير مصرح لك بإضافة مستخدمين")

    if not data.get("username") or not data.get("password"):
        raise BadRequestException("الرجاء إدخال اسم المستخدم وكلمة السر")

    existing = await db.execute(select(User).where(User.username == data["username"]))
    if existing.scalar_one_or_none():
        raise BadRequestException("المستخدم موجود مسبقاً")

    factory_ids = data.get("factory_ids", '["all"]')
    if isinstance(factory_ids, list):
        factory_ids = json.dumps(factory_ids)

    user = User(
        username=data["username"],
        hashed_password=hash_password(data["password"]),
        role=data.get("role", "admin"),
        factory_ids=factory_ids,
        permissions=data.get("permissions", "{}"),
        is_active=data.get("is_active", True),
    )
    db.add(user)

    return {"status": "success", "message": "تم إضافة المستخدم", "id": user.id}


@router.put("/{user_id}")
async def update_user(
    user_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") != "super_admin":
        raise ForbiddenException("غير مصرح لك بتعديل المستخدمين")

    user = await db.get(User, user_id)
    if not user:
        raise NotFoundException("المستخدم غير موجود")

    if data.get("password"):
        user.hashed_password = hash_password(data["password"])
    if data.get("role"):
        user.role = data["role"]
    if data.get("factory_ids"):
        factory_ids = data["factory_ids"]
        if isinstance(factory_ids, list):
            factory_ids = json.dumps(factory_ids)
        user.factory_ids = factory_ids
    if data.get("permissions"):
        user.permissions = json.dumps(data["permissions"]) if isinstance(data["permissions"], dict) else data["permissions"]
    if "is_active" in data:
        user.is_active = data["is_active"]

    return {"status": "success", "message": "تم التحديث"}


@router.delete("/{user_id}")
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") != "super_admin":
        raise ForbiddenException("غير مصرح لك بحذف المستخدمين")

    user = await db.get(User, user_id)
    if not user:
        raise NotFoundException("المستخدم غير موجود")

    await db.delete(user)
    return {"status": "success", "message": "تم حذف المستخدم"}
