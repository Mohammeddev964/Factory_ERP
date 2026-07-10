import { useState, useEffect, useCallback } from "react";
import { purchasesApi, type PurchaseItem, type Supplier } from "../api/purchases";
import { useFactory } from "../context/FactoryContext";
import apiClient from "../api/client";

interface Wallet {
  id: string;
  name: string;
  balance: number;
}

export function PurchasesPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [newSupplier, setNewSupplier] = useState("");
  const [newPhone, setNewPhone] = useState("");
  const [supplierName, setSupplierName] = useState("");
  const [wallet, setWallet] = useState("");
  const [purchaseDate, setPurchaseDate] = useState(new Date().toISOString().split("T")[0]);
  const [paidAmount, setPaidAmount] = useState("0");
  const [shipping, setShipping] = useState("0");
  const [customs, setCustoms] = useState("0");
  const [transport, setTransport] = useState("0");
  const [unloading, setUnloading] = useState("0");
  const [exchangeRate, setExchangeRate] = useState("1500");
  const [showFees, setShowFees] = useState(false);
  const defaultFactory = isLocked ? factory : "معمل النجوم";
  const [items, setItems] = useState<PurchaseItem[]>([
    { factory_name: defaultFactory, material_name: "", cup_size: "", brand: "", qty_in_kilo: 0, unit: "كغم", price_per_unit: 0, currency: "IQD" },
  ]);
  const [records, setRecords] = useState<any[]>([]);
  const [tab, setTab] = useState<"create" | "list">("create");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const loadSuppliers = useCallback(async () => {
    const data = await purchasesApi.listSuppliers();
    setSuppliers(data);
  }, []);

  const loadWallets = useCallback(async () => {
    try {
      const res = await apiClient.get("/api/wallets");
      setWallets(res.data.wallets);
    } catch {}
  }, []);

  useEffect(() => {
    loadSuppliers();
    loadWallets();
  }, [loadSuppliers, loadWallets]);

  const fees = showFees
    ? (parseFloat(shipping.replace(/,/g, "")) || 0) +
      (parseFloat(customs.replace(/,/g, "")) || 0) +
      (parseFloat(transport.replace(/,/g, "")) || 0) +
      (parseFloat(unloading.replace(/,/g, "")) || 0)
    : 0;

  const itemsTotal = items.reduce((sum, item) => {
    const line = (item.qty_in_kilo || 0) * (item.price_per_unit || 0);
    return sum + line;
  }, 0);

  const total = itemsTotal + fees;

  const updateItem = (idx: number, field: keyof PurchaseItem, value: any) => {
    setItems((prev) => prev.map((item, i) => (i === idx ? { ...item, [field]: value } : item)));
  };

  const addItem = () => {
    setItems((prev) => [
      ...prev,
      { factory_name: defaultFactory, material_name: "", cup_size: "", brand: "", qty_in_kilo: 0, unit: "كغم", price_per_unit: 0, currency: "IQD" },
    ]);
  };

  const removeItem = (idx: number) => {
    setItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleAddSupplier = async () => {
    if (!newSupplier.trim()) return;
    try {
      await purchasesApi.addSupplier(newSupplier.trim(), newPhone, "");
      setNewSupplier("");
      setNewPhone("");
      setSuccess("تم إضافة المورد");
      loadSuppliers();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  const handleSubmit = async () => {
    if (!supplierName || !purchaseDate) {
      setError("الرجاء إدخال اسم المورد والتاريخ");
      return;
    }
    try {
      await purchasesApi.create({
        supplier_name: supplierName,
        purchase_date: purchaseDate,
        wallet,
        amount_paid_iqd: parseFloat(paidAmount.replace(/,/g, "")) || 0,
        exchange_rate: parseFloat(exchangeRate.replace(/,/g, "")) || 1500,
        shipping_cost: parseFloat(shipping.replace(/,/g, "")) || 0,
        customs_cost: parseFloat(customs.replace(/,/g, "")) || 0,
        transport_cost: parseFloat(transport.replace(/,/g, "")) || 0,
        unloading_cost: parseFloat(unloading.replace(/,/g, "")) || 0,
        items,
      });
      setSuccess("تم حفظ أمر الشراء");
      setItems([{ factory_name: defaultFactory, material_name: "", cup_size: "", brand: "", qty_in_kilo: 0, unit: "كغم", price_per_unit: 0, currency: "IQD" }]);
      setPaidAmount("0");
      setShipping("0");
      setCustoms("0");
      setTransport("0");
      setUnloading("0");
      if (tab === "list") loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحفظ");
    }
  };

  const loadRecords = async () => {
    const data = await purchasesApi.list(dateFrom || "2026-01-01", dateTo || "2026-12-31", factory);
    setRecords(data);
  };

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من حذف أمر الشراء؟")) return;
    try {
      await purchasesApi.delete(id);
      setSuccess("تم الحذف");
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  const handlePrint = async (id: string) => {
    const data = await purchasesApi.details(id);
    const win = window.open("", "_blank");
    if (!win) return;
    const p = data.purchase;
    let html = `<html dir="rtl"><head><meta charset="UTF-8"><title>فاتورة مشتريات</title>
      <style>body{font-family:Tajawal,sans-serif;padding:20px}table{width:100%;border-collapse:collapse;margin:20px 0}th,td{border:1px solid #000;padding:8px;text-align:center}th{background:#f0f0f0}</style></head><body>`;
    html += `<h2 style="text-align:center">فاتورة مشتريات</h2>`;
    html += `<p><strong>المورد:</strong> ${p[0]} | <strong>التاريخ:</strong> ${p[1]}</p>`;
    html += `<p><strong>المحفظة:</strong> ${p[8] || "-"}</p>`;
    html += `<table><thead><tr><th>المعمل</th><th>المادة</th><th>القياس</th><th>البراند</th><th>الكمية</th><th>الوحدة</th><th>سعر الوحدة</th><th>العملة</th><th>الإجمالي</th></tr></thead><tbody>`;
    let t = 0;
    data.items.forEach((i: any) => {
      const rowTotal = i[4] * i[6];
      t += rowTotal;
      html += `<tr><td>${i[0]}</td><td>${i[1]}</td><td>${i[2]}</td><td>${i[3]}</td><td>${i[4]}</td><td>${i[5]}</td><td>${i[6]}</td><td>${i[7]}</td><td>${rowTotal.toLocaleString("en-US")}</td></tr>`;
    });
    html += `</tbody></table>`;
    if (p[4] || p[5] || p[6] || p[7]) {
      html += `<p>الشحن: ${p[4]} | الجمارك: ${p[5]} | النقل: ${p[6]} | التفريغ: ${p[7]}</p>`;
    }
    html += `<p style="font-weight:bold;font-size:18px;">الإجمالي: ${t.toLocaleString("en-US")} د.ع</p>`;
    html += `<p>المدفوع: ${p[2].toLocaleString("en-US")} د.ع</p></body></html>`;
    win.document.write(html);
    win.document.close();
    win.print();
  };

  return (
    <div className="page">
      <h1 className="page-title">المشتريات</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "create" ? "active" : ""}`} onClick={() => setTab("create")}>أمر شراء جديد</button>
        <button className={`tab ${tab === "list" ? "active" : ""}`} onClick={() => { setTab("list"); loadRecords(); }}>المشتريات</button>
      </div>

      {tab === "create" && (
        <>
          <div className="card">
            <h3>بيانات المورد</h3>
            <div className="form-grid">
              <div className="form-group">
                <label>المورد</label>
                <select value={supplierName} onChange={(e) => setSupplierName(e.target.value)} style={{ fontWeight: 700 }}>
                  <option value="">-- اختر مورداً --</option>
                  {suppliers.map((s) => (
                    <option key={s.id} value={s.name}>{s.name}</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>المحفظة</label>
                <select value={wallet} onChange={(e) => setWallet(e.target.value)}>
                  <option value="">-- اختر --</option>
                  {wallets.map((w) => (
                    <option key={w.id} value={w.name}>{w.name} ({w.balance.toLocaleString("en-US")})</option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>التاريخ</label>
                <input type="date" value={purchaseDate} onChange={(e) => setPurchaseDate(e.target.value)} />
              </div>
            </div>
            <br />
            <details>
              <summary style={{ cursor: "pointer", color: "#2563eb", fontWeight: 700 }}>إضافة مورد جديد</summary>
              <div style={{ display: "flex", gap: 10, marginTop: 10 }}>
                <input placeholder="الاسم" value={newSupplier} onChange={(e) => setNewSupplier(e.target.value)} />
                <input placeholder="رقم الهاتف" value={newPhone} onChange={(e) => setNewPhone(e.target.value)} />
                <button className="btn btn-primary btn-sm" onClick={handleAddSupplier}>إضافة</button>
              </div>
            </details>
          </div>

          <div className="card">
            <h3>الأصناف</h3>
            {items.map((item, idx) => (
              <div key={idx} style={{ display: "flex", gap: 8, alignItems: "end", marginBottom: 10, flexWrap: "wrap" }}>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>المعمل</label>
                  <select value={item.factory_name} onChange={(e) => updateItem(idx, "factory_name", e.target.value)} disabled={isLocked}>
                    <option value="معمل النجوم">معمل النجوم</option>
                    <option value="معمل مينا">معمل مينا</option>
                  </select>
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 120 }}>
                  <label>المادة</label>
                  <input value={item.material_name} onChange={(e) => updateItem(idx, "material_name", e.target.value)} placeholder="مادة" />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
                  <label>القياس</label>
                  <input value={item.cup_size} onChange={(e) => updateItem(idx, "cup_size", e.target.value)} placeholder="مثلاً 4oz" />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>البراند</label>
                  <input value={item.brand} onChange={(e) => updateItem(idx, "brand", e.target.value)} placeholder="براند" />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
                  <label>الكمية</label>
                  <input type="number" value={item.qty_in_kilo || ""} onChange={(e) => updateItem(idx, "qty_in_kilo", parseFloat(e.target.value) || 0)} />
                </div>
                <div className="form-group" style={{ width: 60 }}>
                  <label>وحدة</label>
                  <select value={item.unit} onChange={(e) => updateItem(idx, "unit", e.target.value)}>
                    <option value="كغم">كغم</option>
                    <option value="طن">طن</option>
                    <option value="كارتون">كارتون</option>
                    <option value="حبة">حبة</option>
                  </select>
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>السعر</label>
                  <input type="number" value={item.price_per_unit || ""} onChange={(e) => updateItem(idx, "price_per_unit", parseFloat(e.target.value) || 0)} />
                </div>
                <div className="form-group" style={{ width: 60 }}>
                  <label>عملة</label>
                  <select value={item.currency} onChange={(e) => updateItem(idx, "currency", e.target.value)}>
                    <option value="IQD">IQD</option>
                    <option value="USD">USD</option>
                  </select>
                </div>
                {items.length > 1 && (
                  <button className="btn btn-danger btn-sm" onClick={() => removeItem(idx)}>❌</button>
                )}
              </div>
            ))}
            <button className="btn btn-secondary btn-sm" onClick={addItem}>+ إضافة صنف</button>
          </div>

          <div className="card">
            <label style={{ cursor: "pointer", fontWeight: 700, display: "flex", alignItems: "center", gap: 8 }}>
              <input type="checkbox" checked={showFees} onChange={(e) => setShowFees(e.target.checked)} />
              رسوم إضافية (شحن، جمارك، نقل، تفريغ)
            </label>
            {showFees && (
              <div className="form-grid" style={{ marginTop: 10 }}>
                <div className="form-group">
                  <label>سعر الصرف (USD→IQD)</label>
                  <input type="text" inputMode="numeric" value={exchangeRate} onChange={(e) => setExchangeRate(e.target.value.replace(/[^\d.]/g, ""))} />
                </div>
                <div className="form-group">
                  <label>الشحن</label>
                  <input type="text" inputMode="numeric" value={shipping} onChange={(e) => setShipping(e.target.value.replace(/[^\d.]/g, ""))} />
                </div>
                <div className="form-group">
                  <label>الجمارك</label>
                  <input type="text" inputMode="numeric" value={customs} onChange={(e) => setCustoms(e.target.value.replace(/[^\d.]/g, ""))} />
                </div>
                <div className="form-group">
                  <label>النقل</label>
                  <input type="text" inputMode="numeric" value={transport} onChange={(e) => setTransport(e.target.value.replace(/[^\d.]/g, ""))} />
                </div>
                <div className="form-group">
                  <label>التفريغ</label>
                  <input type="text" inputMode="numeric" value={unloading} onChange={(e) => setUnloading(e.target.value.replace(/[^\d.]/g, ""))} />
                </div>
              </div>
            )}
          </div>

          <div className="card" style={{ background: "#f0fdf4", border: "2px solid #22c55e" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap" }}>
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
              حفظ أمر الشراء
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
                <th>المورد</th>
                <th>الملخص</th>
                <th>الإجمالي</th>
                <th>المدفوع</th>
                <th>المحفظة</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id}>
                  <td>{r.date}</td>
                  <td style={{ fontWeight: 700 }}>{r.supplier}</td>
                  <td style={{ fontSize: 13, color: "#2563eb" }}>{r.summary}</td>
                  <td style={{ fontWeight: "bold" }}>{r.total.toLocaleString("en-US")}</td>
                  <td>{r.paid.toLocaleString("en-US")}</td>
                  <td>{r.wallet}</td>
                  <td>
                    <button className="btn btn-primary btn-sm" style={{ marginLeft: 5 }} onClick={() => handlePrint(r.id)}>🖨️</button>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r.id)}>❌</button>
                  </td>
                </tr>
              ))}
              {records.length === 0 && (
                <tr><td colSpan={7} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد مشتريات</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
