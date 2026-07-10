import { useState, useEffect } from "react";
import { useFactory } from "../context/FactoryContext";
import { receiptsApi, type ReceiptRecord } from "../api/receipts";
import apiClient from "../api/client";

interface Wallet {
  id: string;
  name: string;
  balance: number;
}

export function ReceiptsPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [customerName, setCustomerName] = useState("");
  const [amount, setAmount] = useState("");
  const [walletName, setWalletName] = useState("");
  const [receiptDate, setReceiptDate] = useState(new Date().toISOString().split("T")[0]);
  const [factoryName, setFactoryName] = useState(factory);
  const [records, setRecords] = useState<ReceiptRecord[]>([]);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [tab, setTab] = useState<"create" | "list">("create");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const res = await apiClient.get("/api/wallets");
        setWallets(res.data.wallets);
      } catch {}
    })();
  }, []);

  const handleSubmit = async () => {
    if (!customerName || !amount || parseFloat(amount) <= 0 || !walletName) {
      setError("الرجاء إدخال جميع البيانات");
      return;
    }
    try {
      await receiptsApi.create({
        customer_name: customerName,
        amount: parseFloat(amount.replace(/,/g, "")),
        wallet_name: walletName,
        receipt_date: receiptDate,
        factory_name: factoryName,
      });
      setSuccess("تم تسجيل سند القبض");
      setCustomerName("");
      setAmount("");
      setWalletName("");
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التسجيل");
    }
  };

  const loadRecords = async () => {
    const data = await receiptsApi.list(dateFrom || "2026-01-01", dateTo || "2026-12-31", isLocked ? factory : "");
    setRecords(data);
  };

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من حذف سند القبض؟")) return;
    try {
      await receiptsApi.delete(id);
      setSuccess("تم الحذف");
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">سندات القبض</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "create" ? "active" : ""}`} onClick={() => setTab("create")}>سند قبض جديد</button>
        <button className={`tab ${tab === "list" ? "active" : ""}`} onClick={() => { setTab("list"); loadRecords(); }}>السندات</button>
      </div>

      {tab === "create" && (
        <div className="card">
          <div className="form-grid">
            <div className="form-group">
              <label>اسم العميل</label>
              <input value={customerName} onChange={(e) => setCustomerName(e.target.value)} placeholder="اسم العميل" />
            </div>
            <div className="form-group">
              <label>المبلغ</label>
              <input type="text" inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value.replace(/[^\d.]/g, ""))} placeholder="0" />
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
              <label>التاريخ</label>
              <input type="date" value={receiptDate} onChange={(e) => setReceiptDate(e.target.value)} />
            </div>
            <div className="form-group">
              <label>المصنع</label>
              <select value={factoryName} onChange={(e) => setFactoryName(e.target.value)} disabled={isLocked}>
                <option value="معمل النجوم">معمل النجوم</option>
                <option value="معمل مينا">معمل مينا</option>
              </select>
            </div>
          </div>
          <button className="btn btn-primary" style={{ marginTop: 15, width: "100%" }} onClick={handleSubmit}>
            تسجيل سند القبض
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
            <button className="btn btn-primary" onClick={loadRecords}>جلب</button>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>التاريخ</th>
                <th>العميل</th>
                <th>المبلغ</th>
                <th>المحفظة</th>
                <th>المصنع</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.receipt_date}</td>
                  <td style={{ fontWeight: 700 }}>{r.customer_name}</td>
                  <td style={{ fontWeight: "bold", color: "#16a34a" }}>{r.amount.toLocaleString("en-US")}</td>
                  <td>{r.wallet_name}</td>
                  <td>{r.factory_name}</td>
                  <td>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r.id)}>❌</button>
                  </td>
                </tr>
              ))}
              {records.length === 0 && (
                <tr><td colSpan={6} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد سندات قبض</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
