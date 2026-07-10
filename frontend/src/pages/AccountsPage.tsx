import { useState, useEffect } from "react";
import { salesApi, type Customer } from "../api/sales";
import { purchasesApi, type Supplier } from "../api/purchases";
import apiClient from "../api/client";

interface WalletInfo {
  id: string;
  name: string;
  balance: number;
}

export function AccountsPage() {
  const [tab, setTab] = useState<"customers" | "suppliers" | "wallets">("customers");
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [wallets, setWallets] = useState<WalletInfo[]>([]);
  const [newName, setNewName] = useState("");
  const [newPhone, setNewPhone] = useState("");
  const [newCity, setNewCity] = useState("");
  const [success, setSuccess] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    try {
      const [c, s, w] = await Promise.all([
        salesApi.listCustomers(),
        purchasesApi.listSuppliers(),
        apiClient.get("/api/wallets"),
      ]);
      setCustomers(c);
      setSuppliers(s);
      setWallets(w.data.wallets);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  const handleAdd = async () => {
    if (!newName.trim()) return;
    try {
      if (tab === "customers") {
        await salesApi.addCustomer(newName.trim(), newPhone, newCity);
      } else if (tab === "suppliers") {
        await purchasesApi.addSupplier(newName.trim(), newPhone, newCity);
      }
      setSuccess(`تم إضافة ${tab === "customers" ? "العميل" : "المورد"}`);
      setNewName("");
      setNewPhone("");
      setNewCity("");
      load();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  return (
    <div className="page">
      <h1 className="page-title">جهات التعامل</h1>

      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}
      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}

      <div className="tabs">
        <button className={`tab ${tab === "customers" ? "active" : ""}`} onClick={() => setTab("customers")}>العملاء</button>
        <button className={`tab ${tab === "suppliers" ? "active" : ""}`} onClick={() => setTab("suppliers")}>الموردين</button>
        <button className={`tab ${tab === "wallets" ? "active" : ""}`} onClick={() => setTab("wallets")}>الخزائن</button>
      </div>

      {/* Customers */}
      {tab === "customers" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, marginBottom: 15, alignItems: "end" }}>
            <input placeholder="الاسم" value={newName} onChange={(e) => setNewName(e.target.value)} />
            <input placeholder="الهاتف" value={newPhone} onChange={(e) => setNewPhone(e.target.value)} />
            <input placeholder="المدينة" value={newCity} onChange={(e) => setNewCity(e.target.value)} />
            <button className="btn btn-primary btn-sm" onClick={handleAdd}>إضافة عميل</button>
          </div>
          <table className="data-table">
            <thead>
              <tr><th>الاسم</th><th>الهاتف</th><th>المدينة</th></tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr key={c.id}><td style={{ fontWeight: 700 }}>{c.name}</td><td>{c.phone}</td><td>{c.city}</td></tr>
              ))}
              {customers.length === 0 && <tr><td colSpan={3} style={{ textAlign: "center", color: "#94a3b8" }}>لا يوجد عملاء</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {/* Suppliers */}
      {tab === "suppliers" && (
        <div className="card">
          <div style={{ display: "flex", gap: 10, marginBottom: 15, alignItems: "end" }}>
            <input placeholder="الاسم" value={newName} onChange={(e) => setNewName(e.target.value)} />
            <input placeholder="الهاتف" value={newPhone} onChange={(e) => setNewPhone(e.target.value)} />
            <input placeholder="المدينة" value={newCity} onChange={(e) => setNewCity(e.target.value)} />
            <button className="btn btn-primary btn-sm" onClick={handleAdd}>إضافة مورد</button>
          </div>
          <table className="data-table">
            <thead>
              <tr><th>الاسم</th><th>الهاتف</th><th>المدينة</th></tr>
            </thead>
            <tbody>
              {suppliers.map((s) => (
                <tr key={s.id}><td style={{ fontWeight: 700 }}>{s.name}</td><td>{s.phone}</td><td>{s.city}</td></tr>
              ))}
              {suppliers.length === 0 && <tr><td colSpan={3} style={{ textAlign: "center", color: "#94a3b8" }}>لا يوجد موردين</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {/* Wallets */}
      {tab === "wallets" && (
        <div className="card">
          <table className="data-table">
            <thead>
              <tr><th>الخزنة</th><th>الرصيد</th></tr>
            </thead>
            <tbody>
              {wallets.map((w) => (
                <tr key={w.id}>
                  <td style={{ fontWeight: 700 }}>{w.name}</td>
                  <td style={{ fontWeight: "bold", color: w.balance >= 0 ? "#16a34a" : "#dc2626" }}>
                    {w.balance.toLocaleString("en-US")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
