from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from sqlalchemy import select

from app.routers import auth, wallets, inventory, sales, purchases, production, expenses, hr, reports, dashboard, users, receipts
from app.models.user import User
from app.models.wallet import Wallet
from app.models.finance import CustomerReceipt
from app.database import async_session_factory
from app.core.security import hash_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        if settings.environment == "development":
            await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    # Seed default data
    async with async_session_factory() as session:
        # Seed wallets
        for name in ["الخزنة الرئيسية", "الخزنة الفرعية", "منفذ الاقاليم", "آجل/ذمة"]:
            result = await session.execute(select(Wallet).where(Wallet.name == name))
            if not result.scalar_one_or_none():
                session.add(Wallet(name=name))

        # Seed users
        import json
        default_users = [
            ("المدير الأساسي", "1234", "super_admin", ["all"]),
            ("مدير نجوم", "نجوم@2025", "factory_manager", ["معمل النجوم"]),
            ("مدير مينا", "مينا@2025", "factory_manager", ["معمل مينا"]),
            ("إداري نجوم", "اداري_نجوم", "admin", ["معمل النجوم"]),
            ("إداري مينا", "اداري_مينا", "admin", ["معمل مينا"]),
        ]
        for username, password, role, factories in default_users:
            result = await session.execute(select(User).where(User.username == username))
            if not result.scalar_one_or_none():
                session.add(User(
                    username=username,
                    hashed_password=hash_password(password),
                    role=role,
                    factory_ids=json.dumps(factories),
                    permissions=json.dumps({}),
                ))

        await session.commit()

    yield
    await engine.dispose()


app = FastAPI(
    title="Factory ERP",
    description="Integrated Factory Management System — (النجوم & مينا)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router)
app.include_router(wallets.router)
app.include_router(inventory.router)
app.include_router(sales.router)
app.include_router(purchases.router)
app.include_router(production.router)
app.include_router(expenses.router)
app.include_router(hr.router)
app.include_router(reports.router)
app.include_router(dashboard.router)
app.include_router(users.router)
app.include_router(receipts.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "version": "1.0.0"}
