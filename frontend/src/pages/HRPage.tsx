import { useState, useEffect, useCallback } from "react";
import { hrApi, type Employee, type PayrollEntry } from "../api/hr";
import { useFactory } from "../context/FactoryContext";

const STATUS_OPTIONS = [
  { value: "2", label: "حاضر" },
  { value: "V", label: "إجازة" },
  { value: "L", label: "متأخر" },
  { value: "X", label: "غياب" },
  { value: "1", label: "دوام آخر" },
];

export function HRPage() {
  const { factory } = useFactory();
  const [tab, setTab] = useState<"employees" | "attendance" | "payroll">("employees");
  const [employees, setEmployees] = useState<Employee[]>([]);

  // Employee form
  const [empName, setEmpName] = useState("");
  const [empJob, setEmpJob] = useState("");
  const [empSalaryType, setEmpSalaryType] = useState("daily");
  const [empDailyRate, setEmpDailyRate] = useState("");
  const [empMonthlySalary, setEmpMonthlySalary] = useState("");
  const [empPhone, setEmpPhone] = useState("");
  const [empFactory, setEmpFactory] = useState("معمل النجوم");

  // Attendance
  const [attDate, setAttDate] = useState(new Date().toISOString().split("T")[0]);
  const [attRecords, setAttRecords] = useState<Record<string, { status: string; ot: number; advance: number }>>({});

  // Payroll
  const [payYear, setPayYear] = useState(new Date().getFullYear().toString());
  const [payMonth, setPayMonth] = useState((new Date().getMonth() + 1).toString().padStart(2, "0"));
  const [payroll, setPayroll] = useState<PayrollEntry[]>([]);

  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const loadEmployees = useCallback(async () => {
    try {
      const data = await hrApi.listEmployees(factory);
      setEmployees(data);
    } catch {}
  }, [factory]);

  useEffect(() => {
    loadEmployees();
  }, [loadEmployees]);

  const handleAddEmployee = async () => {
    if (!empName.trim()) { setError("الرجاء إدخال الاسم"); return; }
    try {
      await hrApi.addEmployee({
        name: empName.trim(),
        job_title: empJob,
        daily_rate: parseFloat(empDailyRate) || 0,
        monthly_salary: parseFloat(empMonthlySalary) || 0,
        salary_type: empSalaryType,
        phone: empPhone,
        factory_name: empFactory,
      });
      setSuccess("تم إضافة الموظف");
      setEmpName(""); setEmpJob(""); setEmpDailyRate(""); setEmpMonthlySalary(""); setEmpPhone("");
      loadEmployees();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  const handleDeleteEmployee = async (id: string) => {
    if (!confirm("هل أنت متأكد من الحذف؟")) return;
    try {
      await hrApi.deleteEmployee(id);
      setSuccess("تم الحذف");
      loadEmployees();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  const loadAttendance = useCallback(async () => {
    try {
      const records = await hrApi.getAttendance(attDate);
      const mapped: Record<string, { status: string; ot: number; advance: number }> = {};
      for (const r of records) {
        mapped[r.employee_id] = { status: r.status, ot: r.ot_hours, advance: r.advance };
      }
      setAttRecords(mapped);
    } catch {}
  }, [attDate]);

  useEffect(() => {
    if (tab === "attendance") loadAttendance();
  }, [tab, attDate, loadAttendance]);

  const handleAttendanceChange = (empId: string, field: "status" | "ot" | "advance", value: any) => {
    setAttRecords((prev) => ({
      ...prev,
      [empId]: { ...prev[empId] || { status: "2", ot: 0, advance: 0 }, [field]: value },
    }));
  };

  const handleSaveAttendance = async () => {
    const records = employees.map((emp) => {
      const rec = attRecords[emp.id] || { status: "2", ot: 0, advance: 0 };
      return {
        employee_id: emp.id,
        date: attDate,
        status: rec.status,
        ot_hours: rec.ot || 0,
        advance_amount: rec.advance || 0,
      };
    });
    try {
      const res = await hrApi.saveAttendance(records);
      setSuccess(res.message);
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحفظ");
    }
  };

  const loadPayroll = async () => {
    try {
      const data = await hrApi.getPayroll(parseInt(payYear), parseInt(payMonth), factory);
      setPayroll(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التحميل");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">الموارد البشرية</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "employees" ? "active" : ""}`} onClick={() => setTab("employees")}>الموظفين</button>
        <button className={`tab ${tab === "attendance" ? "active" : ""}`} onClick={() => setTab("attendance")}>الحضور</button>
        <button className={`tab ${tab === "payroll" ? "active" : ""}`} onClick={() => setTab("payroll")}>الرواتب</button>
      </div>

      {tab === "employees" && (
        <>
          <div className="card">
            <h3>إضافة موظف</h3>
            <div className="form-grid">
              <div className="form-group">
                <label>الاسم</label>
                <input value={empName} onChange={(e) => setEmpName(e.target.value)} />
              </div>
              <div className="form-group">
                <label>المسمى الوظيفي</label>
                <input value={empJob} onChange={(e) => setEmpJob(e.target.value)} />
              </div>
              <div className="form-group">
                <label>نوع الراتب</label>
                <select value={empSalaryType} onChange={(e) => setEmpSalaryType(e.target.value)}>
                  <option value="daily">يومي</option>
                  <option value="monthly">شهري</option>
                </select>
              </div>
              <div className="form-group">
                <label>{empSalaryType === "daily" ? "الأجر اليومي" : "الراتب الشهري"}</label>
                <input type="number" value={empSalaryType === "daily" ? empDailyRate : empMonthlySalary}
                  onChange={(e) => empSalaryType === "daily" ? setEmpDailyRate(e.target.value) : setEmpMonthlySalary(e.target.value)} />
              </div>
              <div className="form-group">
                <label>الهاتف</label>
                <input value={empPhone} onChange={(e) => setEmpPhone(e.target.value)} />
              </div>
              <div className="form-group">
                <label>المصنع</label>
                <select value={empFactory} onChange={(e) => setEmpFactory(e.target.value)}>
                  <option value="معمل النجوم">معمل النجوم</option>
                  <option value="معمل مينا">معمل مينا</option>
                </select>
              </div>
            </div>
            <button className="btn btn-primary" style={{ marginTop: 10 }} onClick={handleAddEmployee}>إضافة موظف</button>
          </div>

          <div className="card">
            <h3>الموظفين ({employees.length})</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>الاسم</th>
                  <th>المسمى</th>
                  <th>النوع</th>
                  <th>الأجر/الراتب</th>
                  <th>المصنع</th>
                  <th>إجراءات</th>
                </tr>
              </thead>
              <tbody>
                {employees.map((e) => (
                  <tr key={e.id}>
                    <td style={{ fontWeight: 700 }}>{e.name}</td>
                    <td>{e.job_title}</td>
                    <td>{e.salary_type === "daily" ? "يومي" : "شهري"}</td>
                    <td>{e.salary_type === "daily" ? e.daily_rate.toLocaleString("en-US") : e.monthly_salary.toLocaleString("en-US")}</td>
                    <td>{e.factory}</td>
                    <td><button className="btn btn-danger btn-sm" onClick={() => handleDeleteEmployee(e.id)}>❌</button></td>
                  </tr>
                ))}
                {employees.length === 0 && (
                  <tr><td colSpan={6} style={{ textAlign: "center", color: "#94a3b8" }}>لا يوجد موظفين</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "attendance" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, alignItems: "end", marginBottom: 15 }}>
            <div className="form-group">
              <label>التاريخ</label>
              <input type="date" value={attDate} onChange={(e) => setAttDate(e.target.value)} />
            </div>
            <button className="btn btn-primary" onClick={handleSaveAttendance}>حفظ الحضور</button>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>الموظف</th>
                <th>الحالة</th>
                <th>ساعات إضافية</th>
                <th>سلفة</th>
              </tr>
            </thead>
            <tbody>
              {employees.map((emp) => {
                const rec = attRecords[emp.id] || { status: "2", ot: 0, advance: 0 };
                return (
                  <tr key={emp.id}>
                    <td style={{ fontWeight: 700 }}>{emp.name}</td>
                    <td>
                      <select value={rec.status} onChange={(e) => handleAttendanceChange(emp.id, "status", e.target.value)}>
                        {STATUS_OPTIONS.map((opt) => (
                          <option key={opt.value} value={opt.value}>{opt.label}</option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <input type="number" value={rec.ot || ""} onChange={(e) => handleAttendanceChange(emp.id, "ot", parseFloat(e.target.value) || 0)}
                        style={{ width: 80 }} />
                    </td>
                    <td>
                      <input type="number" value={rec.advance || ""} onChange={(e) => handleAttendanceChange(emp.id, "advance", parseFloat(e.target.value) || 0)}
                        style={{ width: 100 }} />
                    </td>
                  </tr>
                );
              })}
              {employees.length === 0 && (
                <tr><td colSpan={4} style={{ textAlign: "center", color: "#94a3b8" }}>أضف موظفين أولاً</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "payroll" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, alignItems: "end", marginBottom: 15 }}>
            <div className="form-group">
              <label>السنة</label>
              <select value={payYear} onChange={(e) => setPayYear(e.target.value)}>
                {[2025, 2026, 2027].map((y) => <option key={y} value={y}>{y}</option>)}
              </select>
            </div>
            <div className="form-group">
              <label>الشهر</label>
              <select value={payMonth} onChange={(e) => setPayMonth(e.target.value)}>
                {Array.from({ length: 12 }, (_, i) => (i + 1).toString().padStart(2, "0")).map((m) => (
                  <option key={m} value={m}>{m}</option>
                ))}
              </select>
            </div>
            <button className="btn btn-primary" onClick={loadPayroll}>احتساب الرواتب</button>
          </div>

          {payroll.length > 0 && (
            <table className="data-table">
              <thead>
                <tr>
                  <th>الموظف</th>
                  <th>الأيام</th>
                  <th>حضور</th>
                  <th>إجازة</th>
                  <th>غياب</th>
                  <th>س.إضافية</th>
                  <th>الأساسي</th>
                  <th>الإضافي</th>
                  <th>سلف</th>
                  <th>الصافي</th>
                </tr>
              </thead>
              <tbody>
                {payroll.map((p) => (
                  <tr key={p.employee_id}>
                    <td style={{ fontWeight: 700 }}>{p.employee_name}</td>
                    <td>{p.total_days}</td>
                    <td>{p.present}</td>
                    <td>{p.vacation}</td>
                    <td style={{ color: "#dc2626" }}>{p.absent}</td>
                    <td>{p.ot_hours}</td>
                    <td>{p.base_salary.toLocaleString("en-US")}</td>
                    <td>{p.ot_pay.toLocaleString("en-US")}</td>
                    <td style={{ color: "#dc2626" }}>{p.advances.toLocaleString("en-US")}</td>
                    <td style={{ fontWeight: "bold", color: "#16a34a" }}>{p.net_salary.toLocaleString("en-US")}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr style={{ fontWeight: "bold", background: "#f0fdf4" }}>
                  <td>الإجمالي</td>
                  <td>{payroll.reduce((s, p) => s + p.total_days, 0)}</td>
                  <td>{payroll.reduce((s, p) => s + p.present, 0)}</td>
                  <td>{payroll.reduce((s, p) => s + p.vacation, 0)}</td>
                  <td>{payroll.reduce((s, p) => s + p.absent, 0)}</td>
                  <td>{payroll.reduce((s, p) => s + p.ot_hours, 0)}</td>
                  <td>{payroll.reduce((s, p) => s + p.base_salary, 0).toLocaleString("en-US")}</td>
                  <td>{payroll.reduce((s, p) => s + p.ot_pay, 0).toLocaleString("en-US")}</td>
                  <td>{payroll.reduce((s, p) => s + p.advances, 0).toLocaleString("en-US")}</td>
                  <td style={{ color: "#16a34a" }}>{payroll.reduce((s, p) => s + p.net_salary, 0).toLocaleString("en-US")}</td>
                </tr>
              </tfoot>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
