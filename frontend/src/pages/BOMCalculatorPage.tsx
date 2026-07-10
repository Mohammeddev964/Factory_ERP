import { useState } from "react";
import { reportsApi, type BomResult } from "../api/reports";

export function BOMCalculatorPage() {
  const [cupSize, setCupSize] = useState("4oz");
  const [cartonsPerRun, setCartonsPerRun] = useState("1000");
  const [rawMaterials, setRawMaterials] = useState<{ name: string; qty: number; price: number }[]>([
    { name: "", qty: 0, price: 0 },
  ]);
  const [shipping, setShipping] = useState("0");
  const [customs, setCustoms] = useState("0");
  const [transport, setTransport] = useState("0");
  const [operationalMonthly, setOperationalMonthly] = useState("0");
  const [machineAllocation, setMachineAllocation] = useState("0");
  const [result, setResult] = useState<BomResult | null>(null);

  const updateMaterial = (idx: number, field: string, value: any) => {
    setRawMaterials((prev) => prev.map((m, i) => (i === idx ? { ...m, [field]: value } : m)));
  };

  const addMaterial = () => {
    setRawMaterials((prev) => [...prev, { name: "", qty: 0, price: 0 }]);
  };

  const removeMaterial = (idx: number) => {
    setRawMaterials((prev) => prev.filter((_, i) => i !== idx));
  };

  const calculate = async () => {
    try {
      const data = await reportsApi.bomCalculate({
        cup_size: cupSize,
        cartons_per_run: parseFloat(cartonsPerRun) || 0,
        raw_materials: rawMaterials.map((m) => ({ ...m, qty: m.qty || 0, price: m.price || 0 })),
        shipping_cost: parseFloat(shipping) || 0,
        customs_cost: parseFloat(customs) || 0,
        transport_cost: parseFloat(transport) || 0,
        operational_monthly: parseFloat(operationalMonthly) || 0,
        machine_allocation: parseFloat(machineAllocation) || 0,
      });
      setResult(data);
    } catch {}
  };

  return (
    <div className="page">
      <h1 className="page-title">حاسبة الكلف</h1>

      <div className="card">
        <div className="form-grid">
          <div className="form-group">
            <label>القياس</label>
            <select value={cupSize} onChange={(e) => setCupSize(e.target.value)}>
              <option value="4oz">4oz</option>
              <option value="2.5oz">2.5oz</option>
              <option value="6oz">6oz</option>
            </select>
          </div>
          <div className="form-group">
            <label>عدد الكارتون لكل دورة</label>
            <input type="number" value={cartonsPerRun} onChange={(e) => setCartonsPerRun(e.target.value)} />
          </div>
        </div>
      </div>

      <div className="card">
        <h3>المواد الأولية</h3>
        {rawMaterials.map((m, idx) => (
          <div key={idx} style={{ display: "flex", gap: 8, alignItems: "end", marginBottom: 8, flexWrap: "wrap" }}>
            <div className="form-group" style={{ flex: 2, minWidth: 120 }}>
              <label>المادة</label>
              <input value={m.name} onChange={(e) => updateMaterial(idx, "name", e.target.value)} placeholder="اسم المادة" />
            </div>
            <div className="form-group" style={{ flex: 1, minWidth: 80 }}>
              <label>الكمية</label>
              <input type="number" value={m.qty || ""} onChange={(e) => updateMaterial(idx, "qty", parseFloat(e.target.value) || 0)} />
            </div>
            <div className="form-group" style={{ flex: 1, minWidth: 100 }}>
              <label>سعر الوحدة</label>
              <input type="number" value={m.price || ""} onChange={(e) => updateMaterial(idx, "price", parseFloat(e.target.value) || 0)} />
            </div>
            {rawMaterials.length > 1 && (
              <button className="btn btn-danger btn-sm" onClick={() => removeMaterial(idx)}>❌</button>
            )}
          </div>
        ))}
        <button className="btn btn-secondary btn-sm" onClick={addMaterial}>+ إضافة مادة</button>
      </div>

      <div className="card">
        <h3>تكاليف الشحن (لكل دورة)</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>الشحن</label>
            <input type="number" value={shipping} onChange={(e) => setShipping(e.target.value)} />
          </div>
          <div className="form-group">
            <label>الجمارك</label>
            <input type="number" value={customs} onChange={(e) => setCustoms(e.target.value)} />
          </div>
          <div className="form-group">
            <label>النقل</label>
            <input type="number" value={transport} onChange={(e) => setTransport(e.target.value)} />
          </div>
        </div>
      </div>

      <div className="card">
        <h3>التكاليف التشغيلية (شهرياً)</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>التكاليف التشغيلية الشهرية</label>
            <input type="number" value={operationalMonthly} onChange={(e) => setOperationalMonthly(e.target.value)} />
          </div>
          <div className="form-group">
            <label>تخصيص الماكينات</label>
            <input type="number" value={machineAllocation} onChange={(e) => setMachineAllocation(e.target.value)} />
          </div>
        </div>
      </div>

      <button className="btn btn-primary" style={{ width: "100%", marginBottom: 20 }} onClick={calculate}>
        احتساب الكلفة
      </button>

      {result && (
        <div className="card" style={{ background: "#f0fdf4", border: "2px solid #22c55e" }}>
          <h3>نتيجة الحساب — {result.cup_size}</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>البيان</th>
                <th>القيمة</th>
              </tr>
            </thead>
            <tbody>
              <tr><td>تكلفة المواد الأولية لكل كارتون</td><td>{result.raw_material_cost_per_carton.toLocaleString("en-US")} د.ع</td></tr>
              <tr><td>تكلفة الشحن لكل كارتون</td><td>{result.shipping_cost_per_carton.toLocaleString("en-US")} د.ع</td></tr>
              <tr><td>التكاليف التشغيلية لكل كارتون</td><td>{result.operational_cost_per_carton.toLocaleString("en-US")} د.ع</td></tr>
              <tr style={{ fontWeight: "bold", background: "#dcfce7" }}><td>التكلفة الإجمالية لكل كارتون</td><td>{result.total_cost_per_carton.toLocaleString("en-US")} د.ع</td></tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
