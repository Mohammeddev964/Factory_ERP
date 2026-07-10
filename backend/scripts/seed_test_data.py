"""
Run: python -m scripts.seed_test_data
Must be run AFTER the server starts (so DB tables exist).
"""
import asyncio
import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session_factory, engine, Base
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

        # ── Suppliers ──
        suppliers_data = [
            ("شركة المواد الأولية", "07701112233", "بغداد"),
            ("مؤسسة التوريدات", "07802223344", "البصرة"),
            ("شركة التعبئة", "07703334455", "أربيل"),
        ]
        for name, phone, city in suppliers_data:
            result = await db.execute(select(Supplier).where(Supplier.name == name))
            if not result.scalar_one_or_none():
                db.add(Supplier(name=name, phone=phone, city=city))

        # ── Raw Materials ──
        raw_data = [
            ("حبيبات البولي بروبلين", "طن", 50, 10, "معمل النجوم"),
            ("حبيبات البولي إيثيلين", "طن", 30, 8, "معمل النجوم"),
            ("صبغ أزرق", "كغم", 200, 50, "معمل النجوم"),
            ("صبغ أبيض", "كغم", 150, 40, "معمل النجوم"),
            ("حبيبات البولي بروبلين", "طن", 40, 10, "معمل مينا"),
            ("حبيبات البولي إيثيلين", "طن", 25, 8, "معمل مينا"),
            ("صبغ أحمر", "كغم", 180, 50, "معمل مينا"),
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

        # ── Finished Goods ──
        finished_data = [
            ("4oz", 500, 100, "معمل النجوم"),
            ("2.5oz", 300, 80, "معمل النجوم"),
            ("6oz", 200, 50, "معمل النجوم"),
            ("4oz", 400, 100, "معمل مينا"),
            ("2.5oz", 250, 80, "معمل مينا"),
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

        # ── Sales Orders ──
        sales_data = [
            ("شركة الأمل للتجارة", "4oz x100", 3500000, 3500000, "معمل النجوم", "2026-06-15", "سعيد", "ب ١٢٣"),
            ("شركة الأمل للتجارة", "2.5oz x50", 1750000, 1000000, "معمل النجوم", "2026-06-20", "سعيد", "ب ١٢٣"),
            ("مؤسسة النور", "4oz x80 + 6oz x30", 3100000, 2000000, "معمل النجوم", "2026-07-01", "كريم", "ع ٤٥٦"),
            ("شركة البركة", "4oz x120", 4200000, 4200000, "معمل مينا", "2026-07-05", "نورس", "س ٧٨٩"),
            ("شركة الفجر الجديد", "2.5oz x60", 2100000, 0, "معمل النجوم", "2026-07-10", "", ""),
        ]
        s_record_ids = []
        for cust, summary, total, paid, factory, date, driver, car in sales_data:
            year = int(date[:4])
            s = SalesOrder(
                customer_name=cust, items_summary=summary,
                total_price_iqd=total, amount_paid_iqd=paid,
                driver_name=driver, car_number=car,
                factory_name=factory, sale_date=date, year_filter=year,
            )
            db.add(s)
            await db.flush()
            s_record_ids.append(str(s.sale_id))

        # ── Sales Items ──
        if len(s_record_ids) >= 5:
            sales_items_data = [
                (s_record_ids[0], "4oz", 100, 35000, "معمل النجوم"),
                (s_record_ids[1], "2.5oz", 50, 35000, "معمل النجوم"),
                (s_record_ids[2], "4oz", 80, 35000, "معمل النجوم"),
                (s_record_ids[2], "6oz", 30, 10000, "معمل النجوم"),
                (s_record_ids[3], "4oz", 120, 35000, "معمل مينا"),
                (s_record_ids[4], "2.5oz", 60, 35000, "معمل النجوم"),
            ]
            for sid, cup, qty, price, factory in sales_items_data:
                db.add(SalesItem(
                    sale_id=sid, cup_size=cup, qty=qty,
                    price_per_unit=price, factory_source=factory,
                ))

        # ── Purchase Orders ──
        purchase_data = [
            ("شركة المواد الأولية", "حبيبات PP x5 طن", 5000000, 5000000, "الخزنة الرئيسية", 100000, 50000, 50000, 0, "معمل النجوم", "2026-06-10"),
            ("شركة المواد الأولية", "صبغ أزرق x50 كغم", 750000, 750000, "الخزنة الرئيسية", 0, 0, 0, 0, "معمل النجوم", "2026-06-18"),
            ("مؤسسة التوريدات", "حبيبات PE x3 طن", 3600000, 2000000, "منفذ الاقاليم", 150000, 100000, 75000, 25000, "معمل مينا", "2026-07-02"),
        ]
        for supp, summary, total, paid, wallet, ship, cust, trans, unload, factory, date in purchase_data:
            year = int(date[:4])
            items_total = total - (ship + cust + trans + unload)
            p = PurchaseOrder(
                supplier_name=supp, items_summary=summary,
                total_price_iqd=items_total, amount_paid_iqd=paid,
                shipping_cost=ship, customs_cost=cust,
                transport_cost=trans, unloading_cost=unload,
                wallet=wallet, factory_name=factory,
                purchase_date=date, year_filter=year,
            )
            db.add(p)

        # ── Production Reports ──
        prod_data = [
            ("2026-06-16", "معمل النجوم", "1", "4oz", "براند A", 5000, 50),
            ("2026-06-16", "معمل النجوم", "1", "2.5oz", "براند A", 3000, 30),
            ("2026-06-17", "معمل النجوم", "2", "4oz", "براند B", 4500, 40),
            ("2026-07-03", "معمل مينا", "1", "4oz", "براند C", 4000, 35),
            ("2026-07-04", "معمل مينا", "1", "2.5oz", "براند C", 2500, 20),
        ]
        for date, factory, shift, cup, brand, qty, waste in prod_data:
            year = int(date[:4])
            db.add(ProductionReport(
                report_date=date, factory_name=factory, shift=shift,
                cup_size=cup, brand=brand, qty_produced=qty,
                qty_waste=waste, year_filter=year,
            ))

        # ── Expenses ──
        expense_data = [
            (500000, "فواتير كهرباء", "كهرباء", "الخزنة الرئيسية", "معمل النجوم", "2026-06-30"),
            (300000, "إيجار المعمل", "إيجار", "الخزنة الرئيسية", "معمل النجوم", "2026-07-01"),
            (150000, "صيانة مكائن", "صيانة", "الخزنة الفرعية", "معمل النجوم", "2026-07-05"),
            (200000, "نقل مواد", "نقل", "الخزنة الرئيسية", "معمل مينا", "2026-07-06"),
            (400000, "رواتب العمال", "رواتب", "الخزنة الرئيسية", "معمل النجوم", "2026-07-01"),
        ]
        for amount, desc, cat, wallet, factory, date in expense_data:
            year = int(date[:4])
            db.add(Expense(
                amount=amount, description=desc, category=cat,
                wallet_name=wallet, factory_name=factory,
                expense_date=date, year_filter=year,
            ))

        # ── Safe Transactions (for wallet balances) ──
        safe_txns = [
            ("In", 10000000, "إيداع رأس المال", "الخزنة الرئيسية", "المدير الأساسي", 10000000, ""),
            ("In", 5000000, "إيداع رأس المال", "الخزنة الفرعية", "المدير الأساسي", 5000000, ""),
            ("In", 3000000, "إيداع رأس المال", "منفذ الاقاليم", "المدير الأساسي", 3000000, ""),
        ]
        for ttype, amount, desc, wallet, user, balance, dest in safe_txns:
            db.add(SafeTransaction(
                type=ttype, amount=amount, description=desc,
                wallet_name=wallet, user_name=user,
                current_balance=balance, destination=dest,
                year_filter=2026,
            ))

        # ── Customer Receipts ──
        receipt_data = [
            ("شركة الأمل للتجارة", 1000000, "الخزنة الرئيسية", "2026-07-01", "معمل النجوم"),
            ("مؤسسة النور", 500000, "الخزنة الرئيسية", "2026-07-05", "معمل النجوم"),
        ]
        for cust, amount, wallet, date, factory in receipt_data:
            year = int(date[:4])
            db.add(CustomerReceipt(
                customer_name=cust, amount=amount,
                wallet_name=wallet, receipt_date=date,
                factory_name=factory, year_filter=year,
                user_name="المدير الأساسي",
            ))

        # ── Employees ──
        emp_data = [
            ("أحمد علي", "مشغل آلة", "0771111111", 25000, 750000, "daily", "معمل النجوم"),
            ("محمد حسين", "مشغل آلة", "0772222222", 25000, 750000, "daily", "معمل النجوم"),
            ("علي رضا", "عامل تعبئة", "0773333333", 17000, 500000, "daily", "معمل النجوم"),
            ("حسن كريم", "سائق", "0774444444", 20000, 600000, "daily", "معمل مينا"),
            ("عباس نور", "فني صيانة", "0775555555", 27000, 800000, "daily", "معمل النجوم"),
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
            else:
                emp_objs.append(existing)

        # ── Attendance ──
        attendance_dates = ["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-04", "2026-07-07", "2026-07-08"]
        for emp in emp_objs:
            for adate in attendance_dates:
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

        await db.commit()
        print("All test data seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed_all())
