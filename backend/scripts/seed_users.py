"""
Seed default users matching legacy system passwords.
Run: python -m scripts.seed_users
"""
import asyncio
import json

from sqlalchemy import select

from app.database import async_session_factory, engine, Base
from app.models.user import User
from app.core.security import hash_password


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        users = [
            {
                "username": "المدير الأساسي",
                "plain_password": "1234",
                "role": "super_admin",
                "factory_ids": ["all"],
            },
            {
                "username": "مدير نجوم",
                "plain_password": "نجوم@2025",
                "role": "factory_manager",
                "factory_ids": ["معمل النجوم"],
            },
            {
                "username": "مدير مينا",
                "plain_password": "مينا@2025",
                "role": "factory_manager",
                "factory_ids": ["معمل مينا"],
            },
            {
                "username": "إداري نجوم",
                "plain_password": "اداري_نجوم",
                "role": "admin",
                "factory_ids": ["معمل النجوم"],
            },
            {
                "username": "إداري مينا",
                "plain_password": "اداري_مينا",
                "role": "admin",
                "factory_ids": ["معمل مينا"],
            },
        ]

        for u in users:
            result = await session.execute(select(User).where(User.username == u["username"]))
            existing = result.scalar_one_or_none()
            if not existing:
                user = User(
                    username=u["username"],
                    hashed_password=hash_password(u["plain_password"]),
                    role=u["role"],
                    factory_ids=json.dumps(u["factory_ids"]),
                    permissions=json.dumps({}),
                )
                session.add(user)

        await session.commit()
        print("Users seeded successfully")


if __name__ == "__main__":
    asyncio.run(seed())
