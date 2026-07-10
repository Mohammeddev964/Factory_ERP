from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.hr import Employee, Attendance
from app.core.exceptions import BadRequestException, NotFoundException
from app.core.permissions import get_current_user

router = APIRouter(prefix="/api/hr", tags=["HR"])


# =========== EMPLOYEES ===========
@router.get("/employees")
async def list_employees(
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(Employee).order_by(Employee.name)
    if factory_name:
        query = query.filter(Employee.factory_name == factory_name)
    result = await db.execute(query)
    return {
        "employees": [
            {
                "id": e.id,
                "name": e.name,
                "job_title": e.job_title,
                "daily_rate": e.daily_rate,
                "monthly_salary": e.monthly_salary,
                "salary_type": e.salary_type,
                "phone": e.phone,
                "factory": e.factory_name,
            }
            for e in result.scalars().all()
        ]
    }


@router.post("/employees")
async def add_employee(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if not data.get("name"):
        raise BadRequestException("الرجاء إدخال اسم الموظف")

    emp = Employee(
        name=data["name"],
        job_title=data.get("job_title", ""),
        daily_rate=float(data.get("daily_rate", 0)),
        monthly_salary=float(data.get("monthly_salary", 0)),
        salary_type=data.get("salary_type", "daily"),
        phone=data.get("phone", ""),
        factory_name=data.get("factory_name", ""),
    )
    db.add(emp)
    return {"status": "success", "message": "تم إضافة الموظف", "id": emp.id}


@router.delete("/employees/{employee_id}")
async def delete_employee(
    employee_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    emp = await db.get(Employee, employee_id)
    if not emp:
        raise NotFoundException("الموظف غير موجود")
    await db.delete(emp)
    return {"status": "success", "message": "تم حذف الموظف"}


# =========== ATTENDANCE ===========
@router.post("/attendance")
async def save_attendance(
    data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    records = data.get("records", [])
    if not records:
        raise BadRequestException("لا توجد سجلات")

    count = 0
    for rec in records:
        emp_id = rec.get("employee_id")
        att_date = rec.get("date")
        if not emp_id or not att_date:
            continue

        existing = await db.execute(
            select(Attendance).where(
                Attendance.employee_id == emp_id,
                Attendance.att_date == att_date,
            )
        )
        existing_rec = existing.scalar_one_or_none()
        if existing_rec:
            existing_rec.status = rec.get("status", "2")
            existing_rec.ot_hours = float(rec.get("ot_hours", 0))
            existing_rec.advance_amount = float(rec.get("advance_amount", 0))
        else:
            db.add(Attendance(
                employee_id=emp_id,
                att_date=att_date,
                status=rec.get("status", "2"),
                ot_hours=float(rec.get("ot_hours", 0)),
                advance_amount=float(rec.get("advance_amount", 0)),
            ))
        count += 1

    return {"status": "success", "message": f"تم حفظ {count} سجل"}


@router.get("/attendance")
async def get_attendance(
    date: str = "",
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    query = select(Attendance)
    if date:
        query = query.where(Attendance.att_date == date)
    query = query.order_by(Attendance.att_date.desc(), Attendance.employee_id)

    result = await db.execute(query.limit(500))
    records = result.scalars().all()

    return {
        "records": [
            {
                "id": r.id,
                "employee_id": r.employee_id,
                "date": r.att_date,
                "status": r.status,
                "ot_hours": r.ot_hours,
                "advance": r.advance_amount,
            }
            for r in records
        ]
    }


# =========== PAYROLL ===========
@router.get("/payroll/{year}/{month}")
async def calculate_payroll(
    year: int,
    month: int,
    factory_name: str = Query(""),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    month_str = f"{month:02d}"
    year_month_prefix = f"{year}-{month_str}"

    emp_query = select(Employee)
    if factory_name:
        emp_query = emp_query.filter(Employee.factory_name == factory_name)
    employees_result = await db.execute(emp_query)
    employees = employees_result.scalars().all()

    att_result = await db.execute(
        select(Attendance).where(Attendance.att_date.like(f"{year_month_prefix}%"))
    )
    attendance_records = att_result.scalars().all()

    att_map: dict[str, list] = {}
    for a in attendance_records:
        att_map.setdefault(a.employee_id, []).append(a)

    payroll = []
    for emp in employees:
        att_list = att_map.get(emp.id, [])
        total_days = len(att_list)
        present_days = sum(1 for a in att_list if a.status == "2")
        vacation_days = sum(1 for a in att_list if a.status == "V")
        late_days = sum(1 for a in att_list if a.status == "L")
        absent_days = sum(1 for a in att_list if a.status == "X")
        total_ot = sum(a.ot_hours for a in att_list)
        total_advances = sum(a.advance_amount for a in att_list)

        if emp.salary_type == "daily":
            base_salary = present_days * emp.daily_rate
            ot_pay = total_ot * (emp.daily_rate / 8) if emp.daily_rate > 0 else 0
        else:
            working_days = total_days - absent_days
            day_rate = emp.monthly_salary / 30 if emp.monthly_salary > 0 else 0
            base_salary = working_days * day_rate if total_days > 0 else emp.monthly_salary
            ot_pay = total_ot * (day_rate / 8) if day_rate > 0 else 0

        net_salary = base_salary + ot_pay - total_advances

        payroll.append({
            "employee_id": emp.id,
            "employee_name": emp.name,
            "job_title": emp.job_title,
            "salary_type": emp.salary_type,
            "daily_rate": emp.daily_rate,
            "monthly_salary": emp.monthly_salary,
            "total_days": total_days,
            "present": present_days,
            "vacation": vacation_days,
            "late": late_days,
            "absent": absent_days,
            "ot_hours": total_ot,
            "advances": total_advances,
            "base_salary": round(base_salary, 2),
            "ot_pay": round(ot_pay, 2),
            "net_salary": round(net_salary, 2),
        })

    return {"payroll": payroll}
