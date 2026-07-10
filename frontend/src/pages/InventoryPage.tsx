import { useState, useEffect } from "react";
import { useFactory } from "../context/FactoryContext";
import { inventoryApi, type InventoryData } from "../api/inventory";

export function InventoryPage() {
  const { factory } = useFactory();
  const isLocked = factory !== "المشتركة" && factory !== "";
  const [data, setData] = useState<InventoryData | null>(null);
  const [tab, setTab] = useState<"raw" | "finished">("raw");
  const [adjType, setAdjType] = useState("raw");
  const [adjName, setAdjName] = useState("");
  const [adjFactory, setAdjFactory] = useState(factory);
  const [adjQty, setAdjQty] = useState("0");
  const [manageName, setManageName] = useState("");
  const [manageUnit, setManageUnit] = useState("طن");
  const [editingReorder, setEditingReorder] = useState<{ type: string; name: string; factory: string; level: number } | null>(null);
  const [reorderInput, setReorderInput] = useState("0");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    const d = await inventoryApi.get();
    if (d) {
      d.raw = d.raw.filter((r) => !factory || r.factory === factory);
      d.finished = d.finished.filter((f) => !factory || f.factory === factory);
    }
    setData(d);
  };

  useEffect(() => {
    load();
    setAdjFactory(factory);
  }, [factory]);

  const handleAdjust = async () => {
    const qty = parseFloat(adjQty.replace(/,/g, "")) || 0;
    if (!adjName || qty === 0) return;
    try {
      await inventoryApi.adjust(adjType, adjName, adjFactory, qty);
      setAdjQty("0");
      setSuccess("تم تعديل الرصيد");
      load();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التعديل");
    }
  };

  const handleAddMaterial = async () => {
    if (!manageName.trim()) return;
    try {
      await inventoryApi.manageRaw("add", "", manageName.trim(), manageUnit);
      setManageName("");
      setSuccess("تم إضافة المادة");
      load();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  const handleSaveReorder = async () => {
    if (!editingReorder) return;
    try {
      await inventoryApi.setReorder(
        editingReorder.type,
        editingReorder.name,
        editingReorder.factory,
        parseFloat(reorderInput) || 0
      );
      setEditingReorder(null);
      setSuccess("تم تحديث المؤشر");
      load();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التحديث");
    }
  };

  const fmt = (n: number) => n.toLocaleString("en-US");

  const statusDot = (stock: number, reorder: number) => {
    if (stock <= 0) return <span style={{ color: "#dc2626" }}>🔴</span>;
    if (stock <= reorder) return <span style={{ color: "#ea580c" }}>🟡</span>;
    return <span style={{ color: "#16a34a" }}>🟢</span>;
  };

  const factoryBadge = (f: string) => (
    <span style={{
      background: f === "معمل النجوم" ? "#eff6ff" : "#faf5ff",
      color: f === "معمل النجوم" ? "#1d4ed8" : "#7e22ce",
      padding: "2px 8px",
      borderRadius: 4,
      fontSize: 12,
      fontWeight: 700,
    }}>
      {f}
    </span>
  );

  return (
    <div className="page">
      <h1 className="page-title">المخزون</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      {/* Tabs */}
      <div className="tabs">
        <button className={`tab ${tab === "raw" ? "active" : ""}`} onClick={() => setTab("raw")}>
          المواد الخام
        </button>
        <button className={`tab ${tab === "finished" ? "active" : ""}`} onClick={() => setTab("finished")}>
          المواد الجاهزة للبيع
        </button>
      </div>

      {/* Raw Materials Table */}
      {tab === "raw" && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 15 }}>
            <h3>المواد الخام</h3>
            <div style={{ display: "flex", gap: 10, alignItems: "end" }}>
              <input
                placeholder="اسم المادة"
                value={manageName}
                onChange={(e) => setManageName(e.target.value)}
                style={{ padding: 8, borderRadius: 8, border: "1px solid #e2e8f0" }}
              />
              <select value={manageUnit} onChange={(e) => setManageUnit(e.target.value)}
                style={{ padding: 8, borderRadius: 8, border: "1px solid #e2e8f0" }}>
                <option value="طن">طن</option>
                <option value="كغم">كغم</option>
                <option value="كارتون">كارتون</option>
              </select>
              <button className="btn btn-primary btn-sm" onClick={handleAddMaterial}>إضافة مادة</button>
            </div>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>الاسم</th>
                <th>المعمل</th>
                <th>الوحدة</th>
                <th>الرصيد</th>
                <th>المؤشر</th>
              </tr>
            </thead>
            <tbody>
              {data?.raw.map((r) => (
                <tr key={r.id}>
                  <td style={{ fontWeight: 700 }}>{r.name}</td>
                  <td>{factoryBadge(r.factory)}</td>
                  <td>{r.unit}</td>
                  <td style={{ fontWeight: 800 }}>{fmt(r.stock)}</td>
                  <td>
                    {statusDot(r.stock, r.reorder)}{" "}
                    <span
                      style={{ cursor: "pointer", color: "#2563eb" }}
                      onClick={() => {
                        setEditingReorder({ type: "raw", name: r.name, factory: r.factory, level: r.reorder });
                        setReorderInput(String(r.reorder));
                      }}
                    >
                      {fmt(r.reorder)} ✏️
                    </span>
                  </td>
                </tr>
              ))}
              {(!data || data.raw.length === 0) && (
                <tr><td colSpan={5} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد مواد</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Finished Goods Table */}
      {tab === "finished" && (
        <div className="card">
          <h3 style={{ marginBottom: 15 }}>المواد الجاهزة للبيع للبيع</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>القياس</th>
                <th>المعمل</th>
                <th>الرصيد (كارتون)</th>
                <th>المؤشر</th>
              </tr>
            </thead>
            <tbody>
              {data?.finished.map((f) => (
                <tr key={f.id}>
                  <td style={{ fontWeight: 700 }}>{f.size}</td>
                  <td>{factoryBadge(f.factory)}</td>
                  <td style={{ fontWeight: 800, color: "#16a34a" }}>{fmt(f.stock)}</td>
                  <td>
                    {statusDot(f.stock, f.reorder)}{" "}
                    <span
                      style={{ cursor: "pointer", color: "#2563eb" }}
                      onClick={() => {
                        setEditingReorder({ type: "finished", name: f.size, factory: f.factory, level: f.reorder });
                        setReorderInput(String(f.reorder));
                      }}
                    >
                      {fmt(f.reorder)} ✏️
                    </span>
                  </td>
                </tr>
              ))}
              {(!data || data.finished.length === 0) && (
                <tr><td colSpan={4} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد أصناف</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* Adjust Stock Form */}
      <div className="card">
        <h3>تسوية الرصيد</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>النوع</label>
            <select value={adjType} onChange={(e) => setAdjType(e.target.value)}>
              <option value="raw">مادة خام</option>
              <option value="finished">مادة جاهزة للبيع</option>
            </select>
          </div>
          <div className="form-group">
            <label>الاسم / القياس</label>
            <input value={adjName} onChange={(e) => setAdjName(e.target.value)} placeholder={adjType === "raw" ? "اسم المادة" : "مثال: 4oz"} />
          </div>
            <div className="form-group">
              <label>المعمل</label>
              <select value={adjFactory} onChange={(e) => setAdjFactory(e.target.value)} disabled={isLocked}>
                <option value="معمل النجوم">معمل النجوم</option>
                <option value="معمل مينا">معمل مينا</option>
              </select>
            </div>
          <div className="form-group">
            <label>الكمية (+ إضافة / - خصم)</label>
            <input
              type="text"
              inputMode="numeric"
              value={adjQty}
              onChange={(e) => setAdjQty(e.target.value.replace(/[^\d.-]/g, ""))}
            />
          </div>
        </div>
        <button className="btn btn-primary" style={{ marginTop: 15 }} onClick={handleAdjust}>
          تنفيذ التسوية
        </button>
      </div>

      {/* Reorder Level Modal */}
      {editingReorder && (
        <div className="modal-overlay" onClick={() => setEditingReorder(null)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <h3>تعديل مؤشر إعادة الطلب</h3>
            <p style={{ margin: "10px 0", color: "#64748b" }}>{editingReorder.name}</p>
            <input
              type="text"
              inputMode="numeric"
              value={reorderInput}
              onChange={(e) => setReorderInput(e.target.value.replace(/[^\d.]/g, ""))}
              style={{ width: "100%", padding: 10, fontSize: 16, marginBottom: 15 }}
              onKeyDown={(e) => e.key === "Enter" && handleSaveReorder()}
            />
            <div style={{ display: "flex", gap: 10 }}>
              <button className="btn btn-primary" onClick={handleSaveReorder}>حفظ</button>
              <button className="btn btn-secondary" onClick={() => setEditingReorder(null)}>إلغاء</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
