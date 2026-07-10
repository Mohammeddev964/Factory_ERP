import asyncio

from sqlalchemy import select

from app.database import async_session_factory, engine, Base
from app.models.wallet import Wallet


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as session:
        default_wallets = ["الخزنة الرئيسية", "الخزنة الفرعية", "منفذ الاقاليم", "آجل/ذمة"]

        for name in default_wallets:
            result = await session.execute(select(Wallet).where(Wallet.name == name))
            if not result.scalar_one_or_none():
                session.add(Wallet(name=name))

        await session.commit()
        print(f"Seeded {len(default_wallets)} wallets")


asyncio.run(seed())
