import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RefreshRequest
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from app.core.exceptions import UnauthorizedException, BadRequestException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    # If username provided, query specific user
    if data.username:
        result = await db.execute(
            select(User).where(User.username == data.username)
        )
        user = result.scalar_one_or_none()
        if not user or not verify_password(data.password, user.hashed_password):
            raise UnauthorizedException("الرمز السري غير صحيح ❌")
    else:
        # Legacy: match password against any user
        result = await db.execute(select(User))
        users = result.scalars().all()
        user = None
        for u in users:
            if verify_password(data.password, u.hashed_password):
                user = u
                break
        if not user:
            raise UnauthorizedException("الرمز السري غير صحيح ❌")

    access_token = create_access_token({
        "sub": user.id,
        "username": user.username,
        "role": user.role,
        "permissions": user.permissions,
        "factory_ids": user.factory_ids,
    })
    refresh_token = create_refresh_token({"sub": user.id})

    return LoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        user={
            "id": user.id,
            "username": user.username,
            "role": user.role,
            "factory_ids": json.loads(user.factory_ids),
        },
    )


@router.post("/refresh")
async def refresh(data: RefreshRequest):
    payload = decode_token(data.refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise UnauthorizedException("الرمز غير صالح")

    access_token = create_access_token({
        "sub": payload["sub"],
        "username": payload.get("username", ""),
        "role": payload.get("role", ""),
        "permissions": payload.get("permissions", "{}"),
        "factory_ids": payload.get("factory_ids", '["all"]'),
    })

    return {"access_token": access_token}


@router.get("/me")
async def get_me(current_user: dict = Depends(get_current_user)):
    return {"user": current_user}
