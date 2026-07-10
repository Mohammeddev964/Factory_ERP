import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useFactory } from "../context/FactoryContext";
import { reportsApi, type AnnualReport } from "../api/reports";
import { dashboardApi, type DashboardSummary, type DashboardAlert, type PerFactoryReport } from "../api/dashboard";
import { salesApi } from "../api/sales";

const quickActions = [
  { path: "/sales", label: "فاتورة مبيعات", icon: "📦", color: "#2563eb" },
  { path: "/purchases", label: "أمر شراء", icon: "🛒", color: "#d97706" },
  { path: "/production", label: "تسجيل إنتاج", icon: "🏭", color: "#16a34a" },
  { path: "/expenses", label: "مصروف", icon: "💸", color: "#dc2626" },
  { path: "/wallets", label: "الخزائن", icon: "💰", color: "#7c3aed" },
  { path: "/inventory", label: "المخزون", icon: "🏬", color: "#0891b2" },
];

const factoryColors: Record<string, string> = {
  "معمل النجوم": "#1d4ed8",
  "معمل مينا": "#7e22ce",
};

export function DashboardPage() {
  const navigate = useNavigate();
  const { factory } = useFactory();
  const isCombined = factory === "المشتركة";
  const [year, setYear] = useState(new Date().getFullYear().toString());
  const [report, setReport] = useState<AnnualReport | null>(null);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [alerts, setAlerts] = useState<DashboardAlert[]>([]);
  const [perFactory, setPerFactory] = useState<PerFactoryReport[]>([]);

  const apiFactory = isCombined ? "" : factory;

  useEffect(() => {
    loadReport();
    loadDashboard();
    if (isCombined) loadPerFactory();
  }, [year, factory]);

  const loadReport = async () => {
    try {
      const data = await reportsApi.annualReport(parseInt(year), apiFactory);
      setReport(data);
    } catch {}
  };

  const loadDashboard = async () => {
    try {
      const [s, a] = await Promise.all([
        dashboardApi.summary(apiFactory),
        dashboardApi.alerts(apiFactory),
      ]);
      setSummary(s);
      setAlerts(a.alerts);
    } catch {}
  };

  const loadPerFactory = async () => {
    try {
      const data = await dashboardApi.perFactory(parseInt(year));
      setPerFactory(data);
    } catch {}
  };

  return (
    <div className="page">
      <h1 className="page-title">لوحة التحكم {isCombined ? "(المشتركة)" : ""}</h1>

      {/* Quick Actions */}
      <div className="card" style={{ marginBottom: 20 }}>
        <h3>إجراءات سريعة</h3>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 10 }}>
          {quickActions.map((action) => (
            <button
              key={action.path}
              className="btn"
              style={{ background: action.color, color: "#fff", flex: "1 1 140px", fontSize: 14 }}
              onClick={() => navigate(action.path)}
            >
              {action.icon} {action.label}
            </button>
          ))}
        </div>
      </div>

      {/* Monthly Summary */}
      {summary && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3>ملخص الشهر الحالي</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))", gap: 12, marginTop: 10 }}>
            <div className="stat-box" style={{ background: "#dbeafe", padding: 12, borderRadius: 8, textAlign: "center" }}>
              <div style={{ fontSize: 12, color: "#64748b" }}>مبيعات</div>
              <div style={{ fontSize: 20, fontWeight: "bold", color: "#2563eb" }}>{summary.month_sales.toLocaleString("en-US")}</div>
            </div>
            <div className="stat-box" style={{ background: "#fce4ec", padding: 12, borderRadius: 8, textAlign: "center" }}>
              <div style={{ fontSize: 12, color: "#64748b" }}>مصاريف</div>
              <div style={{ fontSize: 20, fontWeight: "bold", color: "#dc2626" }}>{summary.month_expenses.toLocaleString("en-US")}</div>
            </div>
            <div className="stat-box" style={{ background: "#fef3c7", padding: 12, borderRadius: 8, textAlign: "center" }}>
              <div style={{ fontSize: 12, color: "#64748b" }}>فواتير معلقة</div>
              <div style={{ fontSize: 20, fontWeight: "bold", color: "#d97706" }}>{summary.pending_invoices}</div>
            </div>
            <div className="stat-box" style={{ background: "#fce4ec", padding: 12, borderRadius: 8, textAlign: "center" }}>
              <div style={{ fontSize: 12, color: "#64748b" }}>مواد منخفضة</div>
              <div style={{ fontSize: 20, fontWeight: "bold", color: "#dc2626" }}>{summary.low_materials}</div>
            </div>
            <div className="stat-box" style={{ background: "#fce4ec", padding: 12, borderRadius: 8, textAlign: "center" }}>
              <div style={{ fontSize: 12, color: "#64748b" }}>مخزون منخفض</div>
              <div style={{ fontSize: 20, fontWeight: "bold", color: "#dc2626" }}>{summary.low_finished}</div>
            </div>
          </div>

          {/* Wallet balances */}
          <h4 style={{ marginTop: 15 }}>أرصدة الخزائن</h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 10, marginTop: 8 }}>
            {summary.wallets.map((w) => (
              <div key={w.name} style={{ background: "#f8fafc", border: "1px solid #e2e8f0", padding: 10, borderRadius: 6, textAlign: "center" }}>
                <div style={{ fontSize: 12, color: "#64748b" }}>{w.name}</div>
                <div style={{ fontSize: 16, fontWeight: "bold", color: w.balance >= 0 ? "#16a34a" : "#dc2626" }}>
                  {w.balance.toLocaleString("en-US")}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Per-factory breakdown (only in المشتركة mode) */}
      {isCombined && perFactory.length > 0 && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3>أداء كل معمل — {year}</h3>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 15, marginTop: 10 }}>
            {perFactory.map((pf) => (
              <div key={pf.factory} style={{
                background: "#f8fafc", border: `2px solid ${factoryColors[pf.factory] || "#64748b"}`,
                padding: 15, borderRadius: 8,
              }}>
                <h4 style={{ color: factoryColors[pf.factory] || "#64748b", marginBottom: 10 }}>{pf.factory}</h4>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8, fontSize: 13 }}>
                  <div>مبيعات:</div><div style={{ fontWeight: "bold", color: "#2563eb", textAlign: "left" }}>{pf.total_sales.toLocaleString("en-US")}</div>
                  <div>مشتريات:</div><div style={{ fontWeight: "bold", color: "#d97706", textAlign: "left" }}>{pf.total_purchases.toLocaleString("en-US")}</div>
                  <div>مصاريف:</div><div style={{ fontWeight: "bold", color: "#dc2626", textAlign: "left" }}>{pf.total_expenses.toLocaleString("en-US")}</div>
                  <div>صافي الربح:</div><div style={{ fontWeight: "bold", color: pf.net >= 0 ? "#16a34a" : "#dc2626", textAlign: "left" }}>{pf.net.toLocaleString("en-US")}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Alerts */}
      {alerts.length > 0 && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3>التنبيهات ({alerts.length})</h3>
          <div style={{ maxHeight: 200, overflowY: "auto" }}>
            {alerts.map((a, i) => (
              <div key={i} style={{
                padding: "8px 12px", marginBottom: 6, borderRadius: 6, fontSize: 13,
                background: a.type === "warning" ? "#fef3c7" : "#dbeafe",
                borderRight: `4px solid ${a.type === "warning" ? "#d97706" : "#2563eb"}`,
              }}>
                {a.message}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Annual Report */}
      <div className="card">
        <div style={{ display: "flex", gap: 10, alignItems: "end", marginBottom: 15 }}>
          <div className="form-group">
            <label>التقرير السنوي</label>
            <select value={year} onChange={(e) => setYear(e.target.value)}>
              {[2025, 2026, 2027].map((y) => <option key={y} value={y}>{y}</option>)}
            </select>
          </div>
        </div>

        {report && (
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 15 }}>
            <div className="stat-box" style={{ background: "#dbeafe", padding: 15, borderRadius: 8, textAlign: "center" }}>
              <h4>إجمالي المبيعات</h4>
              <p style={{ fontSize: 22, fontWeight: "bold", color: "#2563eb" }}>{report.total_sales.toLocaleString("en-US")}</p>
            </div>
            <div className="stat-box" style={{ background: "#fef3c7", padding: 15, borderRadius: 8, textAlign: "center" }}>
              <h4>إجمالي المشتريات</h4>
              <p style={{ fontSize: 22, fontWeight: "bold", color: "#d97706" }}>{report.total_purchases.toLocaleString("en-US")}</p>
            </div>
            <div className="stat-box" style={{ background: "#fce4ec", padding: 15, borderRadius: 8, textAlign: "center" }}>
              <h4>إجمالي المصاريف</h4>
              <p style={{ fontSize: 22, fontWeight: "bold", color: "#dc2626" }}>{report.total_expenses.toLocaleString("en-US")}</p>
            </div>
            <div className="stat-box" style={{ background: report.net >= 0 ? "#dcfce7" : "#fce4ec", padding: 15, borderRadius: 8, textAlign: "center" }}>
              <h4>صافي الربح</h4>
              <p style={{ fontSize: 22, fontWeight: "bold", color: report.net >= 0 ? "#16a34a" : "#dc2626" }}>
                {report.net.toLocaleString("en-US")}
              </p>
            </div>
          </div>
        )}
      </div>

      {/* Monthly invoices table (last 10 sales) */}
      {summary && summary.month_sales > 0 && (
        <div className="card" style={{ marginTop: 20 }}>
          <h3>آخر الفواتير</h3>
          <MonthlyInvoices factoryName={apiFactory} />
        </div>
      )}
    </div>
  );
}

function MonthlyInvoices({ factoryName }: { factoryName: string }) {
  const [invoices, setInvoices] = useState<any[]>([]);
  useEffect(() => {
    (async () => {
      try {
        const now = new Date();
        const dateFrom = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`;
        const dateTo = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-31`;
        const list = await salesApi.list(dateFrom, dateTo, factoryName);
        setInvoices(list.slice(0, 10));
      } catch {}
    })();
  }, [factoryName]);
  if (invoices.length === 0) return null;
  return (
    <table className="table" style={{ marginTop: 8 }}>
      <thead>
        <tr>
          <th>التاريخ</th>
          <th>العميل</th>
          <th>المبلغ</th>
          <th>المدفوع</th>
          <th>المتبقي</th>
        </tr>
      </thead>
      <tbody>
        {invoices.map((inv: any) => (
          <tr key={inv.id}>
            <td>{inv.date}</td>
            <td>{inv.customer}</td>
            <td>{inv.total?.toLocaleString("en-US")}</td>
            <td>{inv.paid?.toLocaleString("en-US")}</td>
            <td>{(inv.total - inv.paid)?.toLocaleString("en-US")}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
