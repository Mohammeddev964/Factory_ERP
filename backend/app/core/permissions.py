"""
Role-Based Access Control (RBAC) system.

Roles:
  - super_admin: Full access to all factories, can manage users
  - factory_manager: Full access to assigned factory(ies)
  - admin: Limited access (no dashboard/HR) to assigned factory(ies)
  - accountant: View-only for financial data in assigned factory(ies)

Each role has a default permission set, but individual users can have custom permissions.
"""

from fastapi import Depends, Header
from jose import JWTError, jwt

from app.config import settings
from app.core.exceptions import ForbiddenException, UnauthorizedException

# Default permission sets per role
ROLE_PERMISSIONS = {
    "super_admin": {
        "dashboard": "edit",
        "inventory": "edit",
        "sales": "edit",
        "purchases": "edit",
        "production": "edit",
        "wallets": "edit",
        "expenses": "edit",
        "hr": "edit",
        "contacts": "edit",
        "bom_calculator": "edit",
        "receipts": "edit",
        "users": "edit",
    },
    "factory_manager": {
        "dashboard": "edit",
        "inventory": "edit",
        "sales": "edit",
        "purchases": "edit",
        "production": "edit",
        "wallets": "edit",
        "expenses": "edit",
        "hr": "edit",
        "contacts": "edit",
        "bom_calculator": "edit",
        "receipts": "edit",
        "users": "none",
    },
    "admin": {
        "dashboard": "none",
        "inventory": "edit",
        "sales": "edit",
        "purchases": "edit",
        "production": "edit",
        "wallets": "view",
        "expenses": "edit",
        "hr": "none",
        "contacts": "edit",
        "bom_calculator": "none",
        "receipts": "none",
        "users": "none",
    },
    "accountant": {
        "dashboard": "view",
        "inventory": "view",
        "sales": "view",
        "purchases": "view",
        "production": "none",
        "wallets": "view",
        "expenses": "edit",
        "hr": "none",
        "contacts": "view",
        "bom_calculator": "view",
        "receipts": "none",
        "users": "none",
    },
    "production_supervisor": {
        "dashboard": "none",
        "inventory": "view",
        "sales": "none",
        "purchases": "none",
        "production": "edit",
        "wallets": "none",
        "expenses": "none",
        "hr": "none",
        "contacts": "none",
        "bom_calculator": "none",
        "receipts": "none",
        "users": "none",
    },
    "sales_clerk": {
        "dashboard": "none",
        "inventory": "view",
        "sales": "edit",
        "purchases": "none",
        "production": "none",
        "wallets": "none",
        "expenses": "none",
        "hr": "none",
        "contacts": "edit",
        "bom_calculator": "none",
        "receipts": "edit",
        "users": "none",
    },
}


def get_token_from_header(authorization: str = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise UnauthorizedException("الرمز المميز غير موجود")
    return authorization.split(" ")[1]


async def get_current_user(token: str = Depends(get_token_from_header)) -> dict:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError:
        raise UnauthorizedException("الرمز المميز غير صالح أو منتهي الصلاحية")


def require_permission(permission: str, level: str = "view"):
    """
    Dependency that checks if the current user has the required permission level.
    Usage: `@router.get("/api/sales", dependencies=[Depends(require_permission("sales", "view"))])`
    """
    async def permission_checker(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", "")
        user_permissions = current_user.get("permissions", {})

        if user_role == "super_admin":
            return current_user

        if isinstance(user_permissions, str):
            import json
            try:
                user_permissions = json.loads(user_permissions)
            except (json.JSONDecodeError, TypeError):
                user_permissions = {}

        user_level = user_permissions.get(permission)
        if user_level is None:
            user_level = ROLE_PERMISSIONS.get(user_role, {}).get(permission, "none")
        levels = {"none": 0, "view": 1, "edit": 2}

        if levels.get(user_level, 0) < levels.get(level, 1):
            raise ForbiddenException(f"ليس لديك صلاحية {permission}")

        return current_user
    return permission_checker
