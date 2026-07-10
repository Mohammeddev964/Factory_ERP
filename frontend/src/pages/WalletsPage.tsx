import { useState, useEffect } from "react";
import { walletsApi, type Wallet, type Transaction } from "../api/wallets";

export function WalletsPage() {
  const [wallets, setWallets] = useState<Wallet[]>([]);
  const [selectedWallet, setSelectedWallet] = useState<string | null>(null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [showAddForm, setShowAddForm] = useState(false);
  const [newWalletName, setNewWalletName] = useState("");
  const [transferFrom, setTransferFrom] = useState("");
  const [transferTo, setTransferTo] = useState("");
  const [transferAmount, setTransferAmount] = useState("0");
  const [transferNote, setTransferNote] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadWallets = async () => {
    const data = await walletsApi.list();
    setWallets(data);
  };

  useEffect(() => {
    loadWallets();
  }, []);

  const loadTransactions = async (name: string) => {
    setSelectedWallet(name);
    const data = await walletsApi.transactions(name);
    setTransactions(data);
  };

  const handleAddWallet = async () => {
    if (!newWalletName.trim()) return;
    try {
      await walletsApi.create(newWalletName.trim());
      setNewWalletName("");
      setShowAddForm(false);
      setSuccess("تم إضافة المحفظة");
      loadWallets();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الإضافة");
    }
  };

  const handleDeleteWallet = async (id: string) => {
    if (!confirm("هل أنت متأكد من حذف المحفظة؟")) return;
    try {
      await walletsApi.delete(id);
      setSuccess("تم حذف المحفظة");
      loadWallets();
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل الحذف");
    }
  };

  const handleTransfer = async () => {
    if (!transferFrom || !transferTo) return;
    const amount = parseFloat(transferAmount.replace(/,/g, ""));
    if (amount <= 0) return;
    try {
      await walletsApi.transfer(transferFrom, transferTo, amount, transferNote);
      setTransferAmount("0");
      setTransferNote("");
      setSuccess("تم التحويل بنجاح");
      loadWallets();
      if (selectedWallet) loadTransactions(selectedWallet);
    } catch (err: any) {
      setError(err.response?.data?.detail || "فشل التحويل");
    }
  };

  const formatNumber = (n: number) => n.toLocaleString("en-US");

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title">الخزائن والمحافظ</h1>
        <button className="btn btn-primary" onClick={() => setShowAddForm(true)}>
          إضافة محفظة +
        </button>
      </div>

      {error && <div className="alert alert-error" onClick={() => setError("")}>{error}</div>}
      {success && <div className="alert alert-success" onClick={() => setSuccess("")}>{success}</div>}

      {showAddForm && (
        <div className="card form-card">
          <div style={{ display: "flex", gap: 10, alignItems: "end" }}>
            <div className="form-group" style={{ flex: 1 }}>
              <label>اسم المحفظة الجديدة</label>
              <input
                value={newWalletName}
                onChange={(e) => setNewWalletName(e.target.value)}
                placeholder="مثال: منفذ الشمال"
                onKeyDown={(e) => e.key === "Enter" && handleAddWallet()}
              />
            </div>
            <button className="btn btn-primary" onClick={handleAddWallet}>إضافة</button>
            <button className="btn btn-secondary" onClick={() => setShowAddForm(false)}>إلغاء</button>
          </div>
        </div>
      )}

      {/* Wallet Cards */}
      <div className="wallet-grid">
        {wallets.map((w) => (
          <div
            key={w.id}
            className={`card wallet-card ${selectedWallet === w.name ? "active" : ""}`}
            onClick={() => loadTransactions(w.name)}
          >
            <h3 className="wallet-name">{w.name}</h3>
            <p className={`wallet-balance ${w.balance >= 0 ? "positive" : "negative"}`}>
              {formatNumber(w.balance)} د.ع
            </p>
          </div>
        ))}
      </div>

      {/* Transfer Section */}
      <div className="card">
        <h3>تحويل بين المحافظ</h3>
        <div className="form-grid">
          <div className="form-group">
            <label>من</label>
            <select value={transferFrom} onChange={(e) => setTransferFrom(e.target.value)}>
              <option value="">-- اختر --</option>
              {wallets.map((w) => (
                <option key={w.id} value={w.name}>{w.name}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>إلى</label>
            <select value={transferTo} onChange={(e) => setTransferTo(e.target.value)}>
              <option value="">-- اختر --</option>
              {wallets.map((w) => (
                <option key={w.id} value={w.name}>{w.name}</option>
              ))}
            </select>
          </div>
          <div className="form-group">
            <label>المبلغ</label>
            <input
              type="text"
              inputMode="numeric"
              value={transferAmount}
              onChange={(e) => setTransferAmount(e.target.value.replace(/[^\d.]/g, ""))}
            />
          </div>
          <div className="form-group">
            <label>البيان</label>
            <input
              value={transferNote}
              onChange={(e) => setTransferNote(e.target.value)}
              placeholder="سبب التحويل..."
            />
          </div>
        </div>
        <button className="btn btn-primary" style={{ marginTop: 15 }} onClick={handleTransfer}>
          تنفيذ التحويل
        </button>
      </div>

      {/* Transaction History */}
      {selectedWallet && (
        <div className="card">
          <div className="page-header">
            <h3>حركة: {selectedWallet}</h3>
            <button className="btn btn-danger btn-sm" onClick={() => handleDeleteWallet(
              wallets.find((w) => w.name === selectedWallet)?.id || ""
            )}>
              حذف المحفظة
            </button>
          </div>
          <table className="data-table">
            <thead>
              <tr>
                <th>التاريخ</th>
                <th>النوع</th>
                <th>المبلغ</th>
                <th>البيان</th>
                <th>الرصيد بعد الحركة</th>
                <th>المستخدم</th>
              </tr>
            </thead>
            <tbody>
              {transactions.length === 0 ? (
                <tr><td colSpan={6} style={{ textAlign: "center", color: "#94a3b8" }}>لا توجد حركات</td></tr>
              ) : (
                transactions.map((t) => (
                  <tr key={t.transaction_id}>
                    <td style={{ fontSize: 12 }}>{new Date(t.created_at).toLocaleDateString("ar-IQ")}</td>
                    <td>
                      <span className={`badge ${t.type === "In" ? "badge-green" : "badge-red"}`}>
                        {t.type === "In" ? "+" : "-"}
                      </span>
                    </td>
                    <td style={{ fontWeight: "bold", color: t.type === "In" ? "#16a34a" : "#dc2626" }}>
                      {formatNumber(t.amount)}
                    </td>
                    <td style={{ fontSize: 13 }}>{t.description || "-"}</td>
                    <td style={{ fontWeight: "bold" }}>{formatNumber(t.current_balance)}</td>
                    <td style={{ fontSize: 12, color: "#64748b" }}>{t.user_name}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
