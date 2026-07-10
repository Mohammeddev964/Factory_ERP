import { useState, useEffect, useCallback } from "react";
import { salesApi, type SaleItem, type Customer } from "../api/sales";
import { useFactory } from "../context/FactoryContext";
import apiClient from "../api/client";

interface WalletInfo {
  id: string;
  name: string;
  balance: number;
}

export function SalesPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const defaultFactory = isLocked ? factory : "معمل النجوم";
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [wallets, setWallets] = useState<WalletInfo[]>([]);
  const [newCustomer, setNewCustomer] = useState("");
  const [newPhone, setNewPhone] = useState("");
  const [customerName, setCustomerName] = useState("");
  const [walletName, setWalletName] = useState("");
  const [driverName, setDriverName] = useState("");
  const [carNumber, setCarNumber] = useState("");
  const [saleDate, setSaleDate] = useState(new Date().toISOString().split("T")[0]);
  const [paidAmount, setPaidAmount] = useState("0");
  const [items, setItems] = useState<SaleItem[]>([{ cup_size: "4oz", qty: 10, price_per_unit: 35000, factory_source: defaultFactory }]);
  const [records, setRecords] = useState<any[]>([]);
  const [tab, setTab] = useState<"create" | "list">("create");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const loadCustomers = useCallback(async () => {
    const data = await salesApi.listCustomers();
    setCustomers(data);
  }, []);

  const loadWallets = useCallback(async () => {
    try {
      const res = await apiClient.get("/api/wallets");
      setWallets(res.data.wallets);
    } catch {}
  }, []);

  useEffect(() => {
    loadCustomers();
    loadWallets();
  }, [loadCustomers, loadWallets]);

  const total = items.reduce((sum, item) => sum + item.qty * item.price_per_unit, 0);

  const updateItem = (idx: number, field: keyof SaleItem, value: any) => {
    setItems((prev) => prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item)));
  };

  const addItem = () => {
    setItems((prev) => [...prev, { cup_size: "4oz", qty: 10, price_per_unit: 35000, factory_source: defaultFactory }]);
  };

  const removeItem = (idx: number) => {
    setItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleAddCustomer = async () => {
    if (!newCustomer.trim()) return;
    try {
      await salesApi.addCustomer(newCustomer.trim(), newPhone, "");
      setNewCustomer("");
      setNewPhone("");
      setSuccess("تم إضافة العميل");
      loadCustomers();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  const handleSubmit = async () => {
    if (!customerName || !saleDate) {
      setError("الرجاء إدخال اسم العميل والتاريخ");
      return;
    }
    try {
      await salesApi.create({
        customer_name: customerName,
        driver_name: driverName,
        car_number: carNumber,
        sale_date: saleDate,
        amount_paid_iqd: parseFloat(paidAmount.replace(/,/g, "")) || 0,
        wallet: walletName,
        items,
      });
      setSuccess("تم حفظ الفاتورة");
      setItems([{ cup_size: "4oz", qty: 10, price_per_unit: 35000, factory_source: defaultFactory }]);
      setPaidAmount("0");
      if (tab === "list") loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحفظ");
    }
  };

  const loadRecords = async () => {
    const data = await salesApi.list(dateFrom || "2026-01-01", dateTo || "2026-12-31", factory);
    setRecords(data);
  };

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من حذف الفاتورة؟")) return;
    try {
      await salesApi.delete(id);
      setSuccess("تم حذف الفاتورة");
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  const handlePrint = async (id: string) => {
    const data = await salesApi.details(id);
    const win = window.open("", "_blank");
    if (!win) return;
    let html = `<html dir="rtl"><head><meta charset="UTF-8"><title>فاتورة مبيعات</title>
      <style>body{font-family:Tajawal,sans-serif;padding:20px}table{width:100%;border-collapse:collapse;margin:20px 0}th,td{border:1px solid #000;padding:8px;text-align:center}th{background:#f0f0f0}.header{text-align:center;border-bottom:2px solid #000;padding-bottom:10px}</style></head><body>`;
    const s = data.sale;
    html += `<div class="header"><h2>فاتورة مبيعات</h2></div>`;
    html += `<p><strong>العميل:</strong> ${s[0]} | <strong>التاريخ:</strong> ${s[3]}</p>`;
    html += `<p><strong>السائق:</strong> ${s[1] || "-"} | <strong>المركبة:</strong> ${s[2] || "-"}</p>`;
    html += `<table><thead><tr><th>القياس</th><th>المعمل</th><th>الكمية</th><th>السعر</th><th>الإجمالي</th></tr></thead><tbody>`;
    let t = 0;
    data.items.forEach((i: any) => {
      const rowTotal = i[1] * i[2];
      t += rowTotal;
      html += `<tr><td>${i[0]}</td><td>${i[3]}</td><td>${i[1].toLocaleString("en-US")}</td><td>${i[2].toLocaleString("en-US")}</td><td>${rowTotal.toLocaleString("en-US")}</td></tr>`;
    });
    html += `</tbody></table>`;
    html += `<p style="font-weight:bold;font-size:18px;">الإجمالي: ${t.toLocaleString("en-US")} د.ع</p>`;
    html += `<p>المدفوع: ${s[4].toLocaleString("en-US")} د.ع</p></body></html>`;
    win.document.write(html);
    win.document.close();
    win.print();
  };

  const today = new Date().toISOString().split("T")[0];

  return (
    <div className="page">
      <h1 className="page-title">المبيعات</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "create" ? "active" : ""}`} onClick={() => setTab("create")}>فاتورة جديدة</button>
        <button className={`tab ${tab === "list" ? "active" : ""}`} onClick={() => { setTab("list"); loadRecords(); }}>الفواتير</button>
      </div>

      {tab === "create" && (
        <>
          {/* Customer section */}
          <div className="card">
            <h3>بيانات العميل</h3>
            <div className="form-grid">
              <div className="form-group">
                <label>اسم العميل</label>
                <select value={customerName} onChange={(e) => setCustomerName(e.target.value)}
                  style={{ fontWeight: 700 }}>
                  <option value="">-- اختر عميلاً --</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.name}>{c.name}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>السائق</label>
                <input value={driverName} onChange={(e) => setDriverName(e.target.value)} />
              </div>
              <div className="form-group">
                <label>رقم المركبة</label>
                <input value={carNumber} onChange={(e) => setCarNumber(e.target.value)} />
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
                <input type="date" value={saleDate} onChange={(e) => setSaleDate(e.target.value)} max={today} />
              </div>
            </div>
            <br />
            <details>
              <summary style={{ cursor: "pointer", color: "#2563eb", fontWeight: 700 }}>إضافة عميل جديد</summary>
              <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
                <input placeholder="الاسم" value={newCustomer} onChange={(e) => setNewCustomer(e.target.value)} />
                <input placeholder="رقم الهاتف" value={newPhone} onChange={(e) => setNewPhone(e.target.value)} />
                <button className="btn btn-primary btn-sm" onClick={handleAddCustomer}>إضافة</button>
              </div>
            </details>
          </div>

          {/* Items section */}
          <div className="card">
            <h3>الأصناف</h3>
            {items.map((item, idx) => (
              <div key={idx} className="item-row" style={{ display: "flex", gap: 10, alignItems: "end", marginBottom: 10, flexWrap: "wrap" }}>
                <div className="form-group" style={{ flex: 1, minWidth: 120 }}>
                  <label>المعمل</label>
                  <select value={item.factory_source} onChange={(e) => updateItem(idx, "factory_source", e.target.value)} disabled={isLocked}>
                    <option value="معمل النجوم">معمل النجوم</option>
                    <option value="معمل مينا">معمل مينا</option>
                  </select>
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>القياس</label>
                  <select value={item.cup_size} onChange={(e) => updateItem(idx, "cup_size", e.target.value) }>
                    <option value="4oz">4oz</option>
                    <option value="2.5oz">2.5oz</option>
                    <option value="6oz">6oz</option>
                  </select>
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
                  <label>الكمية</label>
                  <input type="number" value={item.qty} onChange={(e) => updateItem(idx, "qty", parseInt(e.target.value) || 0)} />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>سعر الكارتون</label>
                  <input type="number" value={item.price_per_unit} onChange={(e) => updateItem(idx, "price_per_unit", parseFloat(e.target.value) || 0)} />
                </div>
                {items.length > 1 && (
                  <button className="btn btn-danger btn-sm" onClick={() => removeItem(idx)}>❌</button>
                )}
              </div>
            ))}
            <button className="btn btn-secondary btn-sm" onClick={addItem}>+ إضافة صنف</button>
          </div>

          {/* Total and Payment */}
          <div className="card" style={{ background: "#f0fdf4", border: "2px solid #22c55e" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <h3>الإجمالي الكلي: {total.toLocaleString("en-US")} د.ع</h3>
              <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
                <label style={{ fontWeight: 700 }}>المدفوع:</label>
                <input
                  type="text"
                  inputMode="numeric"
                  value={paidAmount}
                  onChange={(e) => setPaidAmount(e.target.value.replace(/[^\d.]/g, ""))}
                  style={{ width: 120, padding: 8, fontSize: 16, fontWeight: "bold" }}
                />
              </div>
            </div>
            <button className="btn btn-primary" style={{ marginTop: 15, width: "100%" }} onClick={handleSubmit}>
              حفظ الفاتورة
            </button>
          </div>
        </>
      )}

      {tab === "list" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, marginBottom: 15, alignItems: "end" }}>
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
                <th>الملخص</th>
                <th>الإجمالي</th>
                <th>المدفوع</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.date}</td>
                  <td style={{ fontWeight: 700 }}>{r.customer}</td>
                  <td style={{ fontSize: 13, color: "#2563eb" }}>{r.summary}</td>
                  <td style={{ fontWeight: "bold" }}>{r.total.toLocaleString("en-US")}</td>
                  <td>{r.paid.toLocaleString("en-US")}</td>
                  <td>
                    <button className="btn btn-primary btn-sm" style={{ marginLeft: 5 }} onClick={() => handlePrint(r.id)}>🖨️</button>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r.id)}>❌</button>
                  </td>
                </tr>
              ))}
              {records.length === 0 && (
                <tr><td colSpan={6} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد فواتير</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
