import { useState, useCallback } from "react";
import { useFactory } from "../context/FactoryContext";
import { productionApi, type ProductionRecord } from "../api/production";
import apiClient from "../api/client";

interface ProdLine {
  cup_size: string;
  brand: string;
  qty_produced: number;
  qty_waste: number;
}

export function ProductionPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const [tab, setTab] = useState<"add" | "list">("add");
  const [reportDate, setReportDate] = useState(new Date().toISOString().split("T")[0]);
  const [factoryName, setFactoryName] = useState(factory);
  const [shift, setShift] = useState("1");
  const [lines, setLines] = useState<ProdLine[]>([
    { cup_size: "4oz", brand: "", qty_produced: 0, qty_waste: 0 },
  ]);
  const [records, setRecords] = useState<ProductionRecord[]>([]);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editForm, setEditForm] = useState<ProductionRecord | null>(null);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [filterFactory, setFilterFactory] = useState(isLocked ? factory : "");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const updateLine = (idx: number, field: keyof ProdLine, value: any) => {
    setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, [field]: value } : l)));
  };

  const addLine = () => {
    setLines((prev) => [...prev, { cup_size: "4oz", brand: "", qty_produced: 0, qty_waste: 0 }]);
  };

  const removeLine = (idx: number) => {
    setLines((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleSubmit = async () => {
    if (!reportDate || !factoryName) {
      setError("الرجاء إدخال التاريخ والمصنع");
      return;
    }
    try {
      const items = lines.map((l) => ({
        report_date: reportDate,
        factory_name: factoryName,
        shift,
        cup_size: l.cup_size,
        brand: l.brand,
        qty_produced: l.qty_produced || 0,
        qty_waste: l.qty_waste || 0,
      }));
      if (items.length === 1) {
        await productionApi.create(items[0]);
      } else {
        await productionApi.bulkCreate(items);
      }
      setSuccess(`تم تسجيل ${items.length} سجل`);
      setLines([{ cup_size: "4oz", brand: "", qty_produced: 0, qty_waste: 0 }]);
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التسجيل");
    }
  };

  const loadRecords = useCallback(async () => {
    const data = await productionApi.list(
      dateFrom || "2026-01-01",
      dateTo || "2026-12-31",
      filterFactory,
    );
    setRecords(data);
  }, [dateFrom, dateTo, filterFactory]);

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من الحذف؟")) return;
    try {
      await productionApi.delete(id);
      setSuccess("تم الحذف");
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  const startEdit = (r: ProductionRecord) => {
    setEditingId(r.id);
    setEditForm({ ...r });
  };

  const handleEditSave = async () => {
    if (!editForm) return;
    try {
      await productionApi.update(editForm.id, {
        report_date: editForm.date,
        factory_name: editForm.factory,
        shift: editForm.shift,
        cup_size: editForm.cup_size,
        brand: editForm.brand,
        qty_produced: editForm.qty,
        qty_waste: editForm.waste,
      });
      setSuccess("تم التحديث");
      setEditingId(null);
      setEditForm(null);
      loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التحديث");
    }
  };

  const handleExcelFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append("file", file);
    try {
      const res = await apiClient.post("/api/production/import_excel", formData);
      setSuccess(res.data.message);
      if (tab === "list") loadRecords();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل استيراد Excel");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">الإنتاج</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "add" ? "active" : ""}`} onClick={() => setTab("add")}>تسجيل إنتاج</button>
        <button className={`tab ${tab === "list" ? "active" : ""}`} onClick={() => { setTab("list"); loadRecords(); }}>سجل الإنتاج</button>
      </div>

      {tab === "add" && (
        <>
          <div className="card">
            <div className="form-grid">
              <div className="form-group">
                <label>التاريخ</label>
                <input type="date" value={reportDate} onChange={(e) => setReportDate(e.target.value)} />
              </div>
              <div className="form-group">
                <label>المصنع</label>
                <select value={factoryName} onChange={(e) => setFactoryName(e.target.value)} disabled={isLocked}>
                  <option value="معمل النجوم">معمل النجوم</option>
                  <option value="معمل مينا">معمل مينا</option>
                </select>
              </div>
              <div className="form-group">
                <label>الدوام</label>
                <select value={shift} onChange={(e) => setShift(e.target.value)}>
                  <option value="1">صباحي (1)</option>
                  <option value="2">مسائي (2)</option>
                </select>
              </div>
            </div>
          </div>

          <div className="card">
            <h3>البيانات</h3>
            {lines.map((line, idx) => (
              <div key={idx} style={{ display: "flex", gap: 8, alignItems: "end", marginBottom: 10, flexWrap: "wrap" }}>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>القياس</label>
                  <select value={line.cup_size} onChange={(e) => updateLine(idx, "cup_size", e.target.value)}>
                    <option value="4oz">4oz</option>
                    <option value="2.5oz">2.5oz</option>
                    <option value="6oz">6oz</option>
                  </select>
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
                  <label>البراند</label>
                  <input value={line.brand} onChange={(e) => updateLine(idx, "brand", e.target.value)} placeholder="براند" />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
                  <label>الكمية المنتجة</label>
                  <input type="number" value={line.qty_produced || ""} onChange={(e) => updateLine(idx, "qty_produced", parseFloat(e.target.value) || 0)} />
                </div>
                <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
                  <label>الهالك</label>
                  <input type="number" value={line.qty_waste || ""} onChange={(e) => updateLine(idx, "qty_waste", parseFloat(e.target.value) || 0)} />
                </div>
                {lines.length > 1 && (
                  <button className="btn btn-danger btn-sm" onClick={() => removeLine(idx)}>❌</button>
                )}
              </div>
            ))}
            <button className="btn btn-secondary btn-sm" onClick={addLine}>+ إضافة صنف</button>
            <button className="btn btn-primary" style={{ marginTop: 15, width: "100%" }} onClick={handleSubmit}>
              تسجيل الإنتاج
            </button>
          </div>

          <div className="card">
            <h3>استيراد من Excel</h3>
            <input type="file" accept=".xlsx,.xls" onChange={handleExcelFile} />
          </div>
        </>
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
                <th>المصنع</th>
                <th>الدوام</th>
                <th>القياس</th>
                <th>البراند</th>
                <th>الكمية</th>
                <th>الهالك</th>
                <th>إجراءات</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) =>
                editingId === r.id && editForm ? (
                  <tr key={r.id}>
                    <td><input type="date" value={editForm.date} onChange={(e) => setEditForm({ ...editForm, date: e.target.value })} /></td>
                    <td>
                      <select value={editForm.factory} onChange={(e) => setEditForm({ ...editForm, factory: e.target.value })} disabled={isLocked}>
                        <option value="معمل النجوم">معمل النجوم</option>
                        <option value="معمل مينا">معمل مينا</option>
                      </select>
                    </td>
                    <td>
                      <select value={editForm.shift} onChange={(e) => setEditForm({ ...editForm, shift: e.target.value })}>
                        <option value="1">1</option>
                        <option value="2">2</option>
                      </select>
                    </td>
                    <td>
                      <select value={editForm.cup_size} onChange={(e) => setEditForm({ ...editForm, cup_size: e.target.value })}>
                        <option value="4oz">4oz</option>
                        <option value="2.5oz">2.5oz</option>
                        <option value="6oz">6oz</option>
                      </select>
                    </td>
                    <td><input value={editForm.brand} onChange={(e) => setEditForm({ ...editForm, brand: e.target.value })} /></td>
                    <td><input type="number" value={editForm.qty} onChange={(e) => setEditForm({ ...editForm, qty: parseFloat(e.target.value) || 0 })} /></td>
                    <td><input type="number" value={editForm.waste} onChange={(e) => setEditForm({ ...editForm, waste: parseFloat(e.target.value) || 0 })} /></td>
                    <td>
                      <button className="btn btn-primary btn-sm" style={{ marginLeft: 5 }} onClick={handleEditSave}>💾</button>
                      <button className="btn btn-secondary btn-sm" onClick={() => { setEditingId(null); setEditForm(null); }}>❌</button>
                    </td>
                  </tr>
                ) : (
                  <tr key={r.id}>
                    <td>{r.date}</td>
                    <td>{r.factory}</td>
                    <td>{r.shift}</td>
                    <td>{r.cup_size}</td>
                    <td>{r.brand}</td>
                    <td style={{ fontWeight: "bold" }}>{r.qty.toLocaleString("en-US")}</td>
                    <td style={{ color: "#dc2626" }}>{r.waste}</td>
                    <td>
                      <button className="btn btn-primary btn-sm" style={{ marginLeft: 5 }} onClick={() => startEdit(r)}>✏️</button>
                      <button className="btn btn-danger btn-sm" onClick={() => handleDelete(r.id)}>❌</button>
                    </td>
                  </tr>
                ),
              )}
              {records.length === 0 && (
                <tr><td colSpan={8} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد سجلات</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
