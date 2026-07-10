import { useState, useEffect, useCallback } from "react";
import { useFactory } from "../context/FactoryContext";
import { expensesApi, type ExpenseRecord } from "../api/expenses";
import apiClient from "../api/client";

interface Wallet {
  id: string;
  name: string;
  balance: number;
}

export function ExpensesPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [amount, setAmount] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [walletName, setWalletName] = useState("");
  const [factoryName, setFactoryName] = useState(factory);
  const [expenseDate, setExpenseDate] = useState(new Date().toISOString().split("T")[0]);
  const [records, setRecords] = useState<ExpenseRecord[]>([]);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [filterFactory, setFilterFactory] = useState(isLocked ? factory : "");
  const [tab, setTab] = useState<"add" | "list">("add");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const loadWallets = useCallback(async () => {
    try {
      const res = await apiClient.get("/api/wallets");
      setWallets(res.data.wallets);
    } catch {}
  }, []);

  useEffect(() => {
    loadWallets();
  }, [loadWallets]);

  const handleSubmit = async () => {
    if (!amount || parseFloat(amount) <= 0) {
      setError("الرجاء إدخال مبلغ صحيح");
      return;
    }
    try {
      await expensesApi.add({
        amount: parseFloat(amount.replace(/,/g, "")),
        description,
        category,
        wallet_name: walletName,
        factory_name: factoryName,
        expense_date: expenseDate,
      });
      setSuccess("تم تسجيل المصروف");
      setAmount("");
      setDescription("");
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التسجيل");
    }
  };

  const loadRecords = useCallback(async () => {
    const data = await expensesApi.list(dateFrom || "2026-01-01", dateTo || "2026-12-31", filterFactory);
    setRecords(data);
  }, [dateFrom, dateTo, filterFactory]);

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من الحذف؟")) return;
    try {
      await expensesApi.delete(id);
      setSuccess("تم الحذف");
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">المصاريف</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "add" ? "active" : ""}`} onClick={() => setTab("add")}>تسجيل مصروف</button>
        <button className={`tab ${tab === "list" ? "active" : ""}`} onClick={() => { setTab("list"); loadRecords(); }}>المصاريف</button>
      </div>

      {tab === "add" && (
        <div className="card">
          <div className="form-grid">
            <div className="form-group">
              <label>المبلغ</label>
              <input type="text" inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value.replace(/[^\d.]/g, ""))} placeholder="0" />
            </div>
            <div className="form-group">
              <label>التاريخ</label>
              <input type="date" value={expenseDate} onChange={(e) => setExpenseDate(e.target.value)} />
            </div>
            <div className="form-group">
              <label>المصنع</label>
              <select value={factoryName} onChange={(e) => setFactoryName(e.target.value)} disabled={isLocked}>
                <option value="معمل النجوم">معمل النجوم</option>
                <option value="معمل مينا">معمل مينا</option>
              </select>
            </div>
            <div className="form-group">
              <label>المحفظة</label>
              <select value={walletName} onChange={(e) => setWalletName(e.target.value)}>
                <option value="">-- اختر --</option>
                {wallets.map((w) => (
                  <option key={w.id} value={w.name}>{w.name} ({w.balance.toLocaleString("en-US")})</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>التصنيف</label>
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="">-- اختر --</option>
                <option value="كهرباء">كهرباء</option>
                <option value="ماء">ماء</option>
                <option value="رواتب">رواتب</option>
                <option value="صيانة">صيانة</option>
                <option value="نقل">نقل</option>
                <option value="إيجار">إيجار</option>
                <option value="أخرى">أخرى</option>
              </select>
            </div>
            <div className="form-group" style={{ gridColumn: "span 2" }}>
              <label>البيان</label>
              <input value={description} onChange={(e) => setDescription(e.target.value)} placeholder="وصف المصروف" />
            </div>
          </div>
          <button className="btn btn-primary" style={{ marginTop: 15, width: "100%" }} onClick={handleSubmit}>
            تسجيل المصروف
          </button>
        </div>
      )}

      {tab === "list" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, marginBottom: 15, alignItems: "end", flexWrap: "wrap" }}>
            <div className="form-group">
              <label>من تاريخ</label>
              <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
            </div>
            <div className="form-group">
              <label>إلى تاريخ</label>
              <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
            </div>
            <div className="form-group">
              <label>المصنع</label>
              <select value={filterFactory} onChange={(e) => setFilterFactory(e.target.value)} disabled={isLocked}>
                <option value="">الكل</option>
                <option value="معمل النجوم">معمل النجوم</option>
                <option value="معمل مينا">معمل مينا</option>
              </select>
            </div>
            <button className="btn btn-primary" onClick={loadRecords}>جلب</button>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>التاريخ</th>
                <th>المبلغ</th>
                <th>التصنيف</th>
                <th>البيان</th>
                <th>المحفظة</th>
                <th>المصنع</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.date}</td>
                  <td style={{ fontWeight: "bold", color: "#dc2626" }}>{r.amount.toLocaleString("en-US")}</td>
                  <td>{r.category}</td>
                  <td>{r.description}</td>
                  <td>{r.wallet}</td>
                  <td>{r.factory}</td>
                  <td>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r.id)}>❌</button>
                  </td>
                </tr>
              ))}
              {records.length === 0 && (
                <tr><td colSpan={7} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد مصاريف</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
