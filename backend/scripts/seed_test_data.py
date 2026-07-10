"""
Seed comprehensive test data for testing the system end-to-end.

Run: python -m scripts.seed_test_data
Requires: Server must be running (DB tables must exist).
"""
import asyncio
import json
import os
import sys
import uuid

# Force UTF-8 for console output
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from sqlalchemy import select

from app.database import async_session_factory
from app.models.inventory import RawMaterial, FinishedGood
from app.models.sales import Customer, SalesOrder, SalesItem
from app.models.purchase import Supplier, PurchaseOrder, PurchaseItem
from app.models.production import ProductionReport
from app.models.expense import Expense
from app.models.hr import Employee, Attendance
from app.models.finance import CustomerReceipt
from app.models.wallet import SafeTransaction


async def seed_all():
    async with async_session_factory() as db:
        # ── Customers ──
        customers_data = [
            ("شركة الأمل للتجارة", "07701234567", "بغداد"),
            ("مؤسسة النور", "07712345678", "البصرة"),
            ("شركة البركة", "07801112233", "أربيل"),
            ("محلات السلام", "07704445566", "نينوى"),
            ("شركة الفجر الجديد", "07809998877", "بغداد"),
        ]
        for name, phone, city in customers_data:
            result = await db.execute(select(Customer).where(Customer.name == name))
            if not result.scalar_one_or_none():
                db.add(Customer(name=name, phone=phone, city=city))
                print(f"  + عميل: {name}")

        # ── Suppliers ──
        suppliers_data = [
            ("شركة المواد الأولية", "07701112233", "بغداد"),
            ("مؤسسة التوريدات", "07802223344", "البصرة"),
            ("شركة التعبئة والتغليف", "07703334455", "أربيل"),
        ]
        for name, phone, city in suppliers_data:
            result = await db.execute(select(Supplier).where(Supplier.name == name))
            if not result.scalar_one_or_none():
                db.add(Supplier(name=name, phone=phone, city=city))
                print(f"  + مورد: {name}")

        # ── Raw Materials ──
        raw_data = [
            ("حبيبات البولي بروبلين",  "طن",    50, 10, "معمل النجوم"),
            ("حبيبات البولي إيثيلين",  "طن",    30,  8, "معمل النجوم"),
            ("صبغ أزرق",               "كغم",  200, 50, "معمل النجوم"),
            ("صبغ أبيض",               "كغم",  150, 40, "معمل النجوم"),
            ("حبيبات البولي بروبلين",  "طن",    40, 10, "معمل مينا"),
            ("حبيبات البولي إيثيلين",  "طن",    25,  8, "معمل مينا"),
            ("صبغ أحمر",               "كغم",  180, 50, "معمل مينا"),
        ]
        for name, unit, stock, reorder, factory in raw_data:
            result = await db.execute(
                select(RawMaterial).where(
                    RawMaterial.material_name == name,
                    RawMaterial.factory_name == factory,
                )
            )
            if not result.scalar_one_or_none():
                db.add(RawMaterial(
                    material_name=name, unit_type=unit,
                    current_stock=stock, reorder_level=reorder,
                    factory_name=factory,
                ))
                print(f"  + مادة خام: {name} ({factory})")

        # ── Finished Goods ──
        finished_data = [
            ("4oz",   500, 100, "معمل النجوم"),
            ("2.5oz", 300,  80, "معمل النجوم"),
            ("6oz",   200,  50, "معمل النجوم"),
            ("4oz",   400, 100, "معمل مينا"),
            ("2.5oz", 250,  80, "معمل مينا"),
        ]
        for size, stock, reorder, factory in finished_data:
            result = await db.execute(
                select(FinishedGood).where(
                    FinishedGood.cup_size == size,
                    FinishedGood.factory_name == factory,
                )
            )
            if not result.scalar_one_or_none():
                db.add(FinishedGood(
                    cup_size=size, stock_in_cartons=stock,
                    reorder_level=reorder, factory_name=factory,
                ))
                print(f"  + بضاعة جاهزة: {size} ({factory})")

        # ── Wallet seeding ──
        known_wallets = await db.execute(select(SafeTransaction.wallet_name).distinct())
        existing_wallet_names = {r[0] for r in known_wallets.all()}

        wallet_balances = {
            "الخزنة الرئيسية": 0,
            "الخزنة الفرعية": 0,
            "منفذ الاقاليم": 0,
            "آجل/ذمة": 0,
        }

        def add_safe_txn(ttype, amount, desc, wallet, user, dest=""):
            nonlocal wallet_balances
            wallet_balances[wallet] = wallet_balances.get(wallet, 0) + (amount if ttype == "In" else -amount)
            return SafeTransaction(
                type=ttype, amount=amount, description=desc,
                wallet_name=wallet, user_name=user,
                current_balance=wallet_balances[wallet],
                destination=dest, year_filter=2026,
            )

        # ── Initial wallet deposits ──
        if "الخزنة الرئيسية" not in existing_wallet_names:
            db.add(add_safe_txn("In", 20000000, "رأس المال", "الخزنة الرئيسية", "المدير الأساسي"))
            db.add(add_safe_txn("In",  5000000, "رأس المال", "الخزنة الفرعية", "المدير الأساسي"))
            db.add(add_safe_txn("In",  3000000, "رأس المال", "منفذ الاقاليم", "المدير الأساسي"))
            db.add(add_safe_txn("In",        0, "رصيد إفتتاحي", "آجل/ذمة", "المدير الأساسي"))
            print("  + إيداعات الخزائن")

        # ── Purchase Orders (with items + stock + wallet) ──
        purchase_seed = [
            {
                "supplier": "شركة المواد الأولية",
                "factory": "معمل النجوم",
                "date": "2026-06-10",
                "wallet": "الخزنة الرئيسية",
                "paid": 6150000,
                "items": [("حبيبات البولي بروبلين", 5, 1000000, "طن")],
                "shipping": 100000, "customs": 50000, "transport": 50000, "unloading": 0,
            },
            {
                "supplier": "شركة المواد الأولية",
                "factory": "معمل النجوم",
                "date": "2026-06-18",
                "wallet": "الخزنة الرئيسية",
                "paid": 750000,
                "items": [("صبغ أزرق", 50, 15000, "كغم")],
                "shipping": 0, "customs": 0, "transport": 0, "unloading": 0,
            },
            {
                "supplier": "مؤسسة التوريدات",
                "factory": "معمل مينا",
                "date": "2026-07-02",
                "wallet": "منفذ الاقاليم",
                "paid": 2000000,
                "items": [("حبيبات البولي إيثيلين", 3, 1200000, "طن")],
                "shipping": 150000, "customs": 100000, "transport": 75000, "unloading": 25000,
            },
        ]

        for po in purchase_seed:
            existing_po = await db.execute(
                select(PurchaseOrder).where(
                    PurchaseOrder.supplier_name == po["supplier"],
                    PurchaseOrder.purchase_date == po["date"],
                )
            )
            if existing_po.scalar_one_or_none():
                continue

            items_total = sum(i[1] * i[2] for i in po["items"])
            extras = po["shipping"] + po["customs"] + po["transport"] + po["unloading"]
            grand_total = items_total + extras

            order = PurchaseOrder(
                supplier_name=po["supplier"],
                items_summary=" + ".join(f"{i[0]} x{i[1]}" for i in po["items"]),
                total_price_iqd=grand_total,
                total_price_usd=0,
                amount_paid_iqd=po["paid"],
                shipping_cost=po["shipping"],
                customs_cost=po["customs"],
                transport_cost=po["transport"],
                unloading_cost=po["unloading"],
                wallet=po["wallet"],
                factory_name=po["factory"],
                purchase_date=po["date"],
                year_filter=2026,
            )
            db.add(order)
            await db.flush()

            # Purchase items + update raw material stock
            for item in po["items"]:
                mat_name, qty, price, unit = item
                db.add(PurchaseItem(
                    purchase_id=order.purchase_id,
                    factory_name=po["factory"],
                    material_name=mat_name,
                    cup_size="",
                    brand="",
                    qty_in_kilo=qty,
                    unit=unit,
                    price_per_unit=price,
                    currency="IQD",
                ))
                # Update stock
                mat = await db.execute(
                    select(RawMaterial).where(
                        RawMaterial.material_name == mat_name,
                        RawMaterial.factory_name == po["factory"],
                    )
                )
                m = mat.scalar_one_or_none()
                if m:
                    m.current_stock += qty

            # Wallet deduction
            if po["paid"] > 0 and po["wallet"]:
                w = await db.execute(select(SafeTransaction.wallet_name).where(
                    SafeTransaction.wallet_name == po["wallet"]
                ).limit(1))
                if w.scalar_one_or_none():
                    db.add(add_safe_txn(
                        "Out", po["paid"],
                        f"مشتريات: {po['supplier']} - {po['date']}",
                        po["wallet"], "السيد", po["supplier"],
                    ))

            print(f"  + أمر شراء: {po['supplier']} ({po['date']})")

        # ── Production Reports ──
        prod_seed = [
            ("2026-06-16", "معمل النجوم", "1", "4oz",   "براند A", 5000,  50),
            ("2026-06-16", "معمل النجوم", "1", "2.5oz", "براند A", 3000,  30),
            ("2026-06-17", "معمل النجوم", "2", "4oz",   "براند B", 4500,  40),
            ("2026-07-03", "معمل مينا", "1",   "4oz",   "براند C", 4000,  35),
            ("2026-07-04", "معمل مينا", "1",   "2.5oz", "براند C", 2500,  20),
        ]
        for date, factory, shift, cup, brand, qty, waste in prod_seed:
            existing = await db.execute(
                select(ProductionReport).where(
                    ProductionReport.report_date == date,
                    ProductionReport.factory_name == factory,
                    ProductionReport.shift == shift,
                    ProductionReport.cup_size == cup,
                )
            )
            if existing.scalar_one_or_none():
                continue

            db.add(ProductionReport(
                report_date=date, factory_name=factory, shift=shift,
                cup_size=cup, brand=brand, qty_produced=qty,
                qty_waste=waste, year_filter=2026,
            ))
            # Update finished goods stock (net of waste)
            net = max(0, qty - waste)
            await _update_finished_good(db, cup, factory, net)
            print(f"  + إنتاج: {cup} x{qty} ({factory} {date})")

        # ── Sales Orders (with items + stock deduction + wallet inflow) ──
        sales_seed = [
            {
                "customer": "شركة الأمل للتجارة", "factory": "معمل النجوم",
                "date": "2026-06-15", "driver": "سعيد", "car": "ب ١٢٣",
                "paid": 3500000, "wallet": "الخزنة الرئيسية",
                "items": [("4oz", 100, 35000)],
            },
            {
                "customer": "شركة الأمل للتجارة", "factory": "معمل النجوم",
                "date": "2026-06-20", "driver": "سعيد", "car": "ب ١٢٣",
                "paid": 1000000, "wallet": "الخزنة الرئيسية",
                "items": [("2.5oz", 50, 35000)],
            },
            {
                "customer": "مؤسسة النور", "factory": "معمل النجوم",
                "date": "2026-07-01", "driver": "كريم", "car": "ع ٤٥٦",
                "paid": 2000000, "wallet": "الخزنة الرئيسية",
                "items": [("4oz", 80, 35000), ("6oz", 30, 10000)],
            },
            {
                "customer": "شركة البركة", "factory": "معمل مينا",
                "date": "2026-07-05", "driver": "نورس", "car": "س ٧٨٩",
                "paid": 4200000, "wallet": "الخزنة الفرعية",
                "items": [("4oz", 120, 35000)],
            },
            {
                "customer": "شركة الفجر الجديد", "factory": "معمل النجوم",
                "date": "2026-07-10", "driver": "", "car": "",
                "paid": 0, "wallet": "آجل/ذمة",
                "items": [("2.5oz", 60, 35000)],
            },
        ]

        for so in sales_seed:
            existing = await db.execute(
                select(SalesOrder).where(
                    SalesOrder.customer_name == so["customer"],
                    SalesOrder.sale_date == so["date"],
                    SalesOrder.factory_name == so["factory"],
                )
            )
            if existing.scalar_one_or_none():
                continue

            total = sum(i[1] * i[2] for i in so["items"])
            summary = " + ".join(f"{i[0]} x{i[1]}" for i in so["items"])

            order = SalesOrder(
                customer_name=so["customer"],
                items_summary=summary,
                total_price_iqd=total,
                amount_paid_iqd=so["paid"],
                wallet=so["wallet"],
                driver_name=so["driver"],
                car_number=so["car"],
                factory_name=so["factory"],
                sale_date=so["date"],
                year_filter=2026,
            )
            db.add(order)
            await db.flush()

            # Sales items + deduct finished goods stock
            for item in so["items"]:
                cup, qty, price = item
                db.add(SalesItem(
                    sale_id=order.sale_id,
                    cup_size=cup, qty=qty,
                    price_per_unit=price,
                    factory_source=so["factory"],
                ))
                await _update_finished_good(db, cup, so["factory"], -qty)

            # Wallet inflow
            if so["paid"] > 0 and so["wallet"]:
                db.add(add_safe_txn(
                    "In", so["paid"],
                    f"مبيعات: {so['customer']} - {so['date']}",
                    so["wallet"], "المدير الأساسي", so["customer"],
                ))

            print(f"  + فاتورة مبيعات: {so['customer']} ({so['date']})")

        # ── Expenses ──
        expense_seed = [
            (500000, "فواتير كهرباء",      "كهرباء",  "الخزنة الرئيسية", "معمل النجوم", "2026-06-30"),
            (300000, "إيجار المعمل",       "إيجار",   "الخزنة الرئيسية", "معمل النجوم", "2026-07-01"),
            (150000, "صيانة مكائن",        "صيانة",   "الخزنة الفرعية",  "معمل النجوم", "2026-07-05"),
            (200000, "نقل مواد",           "نقل",     "الخزنة الرئيسية", "معمل مينا",   "2026-07-06"),
            (400000, "رواتب العمال",       "رواتب",   "الخزنة الرئيسية", "معمل النجوم", "2026-07-01"),
        ]
        for amount, desc, cat, wallet, factory, date in expense_seed:
            existing = await db.execute(
                select(Expense).where(
                    Expense.description == desc,
                    Expense.expense_date == date,
                    Expense.factory_name == factory,
                )
            )
            if existing.scalar_one_or_none():
                continue

            db.add(Expense(
                amount=amount, description=desc, category=cat,
                wallet_name=wallet, factory_name=factory,
                expense_date=date, year_filter=2026,
            ))
            if amount > 0 and wallet:
                db.add(add_safe_txn(
                    "Out", amount, desc, wallet, "المدير الأساسي",
                ))
            print(f"  + مصروف: {desc} ({amount} د.ع)")

        # ── Customer Receipts ──
        receipt_seed = [
            ("شركة الأمل للتجارة", 1000000, "الخزنة الرئيسية", "2026-07-01", "معمل النجوم"),
            ("مؤسسة النور",         500000, "الخزنة الرئيسية", "2026-07-05", "معمل النجوم"),
        ]
        for cust, amount, wallet, date, factory in receipt_seed:
            existing = await db.execute(
                select(CustomerReceipt).where(
                    CustomerReceipt.customer_name == cust,
                    CustomerReceipt.receipt_date == date,
                )
            )
            if existing.scalar_one_or_none():
                continue

            db.add(CustomerReceipt(
                customer_name=cust, amount=amount,
                wallet_name=wallet, receipt_date=date,
                factory_name=factory, year_filter=2026,
                user_name="المدير الأساسي",
            ))
            if amount > 0 and wallet:
                db.add(add_safe_txn(
                    "In", amount, f"سند قبض: {cust} - {date}",
                    wallet, "المدير الأساسي", cust,
                ))
            print(f"  + سند قبض: {cust} ({amount} د.ع)")

        # ── Employees ──
        emp_data = [
            ("أحمد علي",    "مشغل آلة",     "0771111111", 25000, 750000, "daily", "معمل النجوم"),
            ("محمد حسين",   "مشغل آلة",     "0772222222", 25000, 750000, "daily", "معمل النجوم"),
            ("علي رضا",     "عامل تعبئة",   "0773333333", 17000, 500000, "daily", "معمل النجوم"),
            ("حسن كريم",    "سائق",         "0774444444", 20000, 600000, "daily", "معمل مينا"),
            ("عباس نور",    "فني صيانة",    "0775555555", 27000, 800000, "daily", "معمل النجوم"),
        ]
        emp_objs = []
        for name, job, phone, rate, salary, stype, factory in emp_data:
            result = await db.execute(select(Employee).where(Employee.name == name))
            existing = result.scalar_one_or_none()
            if not existing:
                emp = Employee(
                    name=name, job_title=job, phone=phone,
                    daily_rate=rate, monthly_salary=salary,
                    salary_type=stype, factory_name=factory,
                )
                db.add(emp)
                emp_objs.append(emp)
                await db.flush()
                print(f"  + موظف: {name}")
            else:
                emp_objs.append(existing)

        # ── Attendance ──
        att_dates = ["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-04", "2026-07-07", "2026-07-08"]
        for emp in emp_objs:
            for adate in att_dates:
                result = await db.execute(
                    select(Attendance).where(
                        Attendance.employee_id == emp.id,
                        Attendance.att_date == adate,
                    )
                )
                if not result.scalar_one_or_none():
                    db.add(Attendance(
                        employee_id=emp.id, att_date=adate,
                        status="2", ot_hours=0, advance_amount=0,
                    ))
        print(f"  + حضور ({len(emp_objs)} موظف × {len(att_dates)} أيام)")

        await db.commit()
        print("\n✅ تم إضافة جميع بيانات الاختبار بنجاح!")
        print("\nملخص:")
        print(f"  عملاء: {len(customers_data)}")
        print(f"  موردين: {len(suppliers_data)}")
        print(f"  مواد خام: {len(raw_data)}")
        print(f"  بضائع جاهزة: {len(finished_data)}")
        print(f"  أوامر شراء: {len(purchase_seed)}")
        print(f"  إنتاج: {len(prod_seed)}")
        print(f"  فواتير مبيعات: {len(sales_seed)}")
        print(f"  مصاريف: {len(expense_seed)}")
        print(f"  سندات قبض: {len(receipt_seed)}")
        print(f"  موظفين: {len(emp_data)}")
        print(f"  أيام حضور: {len(att_dates)}")


async def _update_finished_good(db, cup_size, factory, delta):
    result = await db.execute(
        select(FinishedGood).where(
            FinishedGood.cup_size == cup_size,
            FinishedGood.factory_name == factory,
        )
    )
    fg = result.scalar_one_or_none()
    if fg:
        fg.stock_in_cartons = max(0, fg.stock_in_cartons + delta)
        await db.flush()


if __name__ == "__main__":
    asyncio.run(seed_all())
