import { useState, useEffect, useCallback } from "react";
import { useFactory } from "../context/FactoryContext";
import { reportsApi, type StatementTransaction } from "../api/reports";
import { salesApi } from "../api/sales";
import { purchasesApi } from "../api/purchases";

export function StatementPage() {
  const { factory } = useFactory();
  const [accountType, setAccountType] = useState("customer");
  const [accounts, setAccounts] = useState<{ id: string; name: string }[]>([]);
  const [selectedAccount, setSelectedAccount] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [materialFilter, setMaterialFilter] = useState("");
  const [transactions, setTransactions] = useState<StatementTransaction[]>([]);
  const [totalDebit, setTotalDebit] = useState(0);

  const loadAccounts = useCallback(async () => {
    try {
      const data = accountType === "customer"
        ? await salesApi.listCustomers()
        : await purchasesApi.listSuppliers();
      setAccounts(data.map((d: any) => ({ id: d.id, name: d.name })));
    } catch {}
  }, [accountType]);

  useEffect(() => {
    loadAccounts();
  }, [loadAccounts]);

  const handleSearch = async () => {
    if (!selectedAccount) return;
    try {
      const res = await reportsApi.statement(selectedAccount, dateFrom || "2025-01-01", dateTo || "2026-12-31", accountType, factory, materialFilter);
      setTransactions(res.transactions);
      setTotalDebit(res.total_debit);
    } catch {}
  };

  return (
    <div className="page">
      <h1 className="page-title">كشف حساب</h1>

      <div className="card">
        <div className="form-grid">
          <div className="form-group">
            <label>النوع</label>
            <select value={accountType} onChange={(e) => setAccountType(e.target.value)}>
              <option value="customer">عميل</option>
              <option value="supplier">مورد</option>
            </select>
          </div>
          <div className="form-group">
            <label>{accountType === "customer" ? "العميل" : "المورد"}</label>
            <select value={selectedAccount} onChange={(e) => setSelectedAccount(e.target.value)}>
              <option value="">-- اختر --</option>
              {accounts.map((a) => (
                <option key={a.id} value={a.name}>{a.name}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>من تاريخ</label>
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          </div>
          <div className="form-group">
            <label>إلى تاريخ</label>
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </div>
          <div className="form-group">
            <label>المادة</label>
            <input value={materialFilter} onChange={(e) => setMaterialFilter(e.target.value)} placeholder="مثال: 4oz" />
          </div>
        </div>
        <button className="btn btn-primary" onClick={handleSearch}>عرض</button>
      </div>

      {transactions.length > 0 && (
        <div className="card">
          <h3>إجمالي المديونية: {totalDebit.toLocaleString("en-US")} د.ع</h3>
          <table className="data-table">
            <thead>
              <tr>
                <th>التاريخ</th>
                <th>النوع</th>
                <th>التفاصيل</th>
                <th>مدين</th>
                <th>دائن</th>
                <th>الرصيد</th>
              </tr>
            </thead>
            <tbody>
              {transactions.map((t, i) => (
                <tr key={i}>
                  <td>{t.date}</td>
                  <td>{t.type}</td>
                  <td style={{ fontSize: 13, color: "#2563eb" }}>{t.details}</td>
                  <td style={{ color: "#dc2626" }}>{t.debit.toLocaleString("en-US")}</td>
                  <td style={{ color: "#16a34a" }}>{t.credit.toLocaleString("en-US")}</td>
                  <td style={{ fontWeight: "bold" }}>{t.balance.toLocaleString("en-US")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
