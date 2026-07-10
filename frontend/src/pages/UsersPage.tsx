import { useState, useEffect } from "react";
import apiClient from "../api/client";

interface SystemUser {
  id: string;
  username: string;
  role: string;
  factory_ids: string;
  is_active: boolean;
  last_login: string | null;
}

const FACTORIES = ["معمل النجوم", "معمل مينا"];

export function UsersPage() {
  const [users, setUsers] = useState<SystemUser[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    username: "",
    password: "",
    role: "admin",
    factory_ids: ["all"],
    permissions: "{}",
  });

  const loadUsers = async () => {
    const res = await apiClient.get("/api/users");
    setUsers(res.data.users);
  };

  useEffect(() => {
    loadUsers();
  }, []);

  const toggleFactory = (f: string) => {
    setFormData((prev) => {
      const current = prev.factory_ids;
      if (current[0] === "all") {
        return { ...prev, factory_ids: [f] };
      }
      if (current.includes(f)) {
        const filtered = current.filter((x) => x !== f);
        return { ...prev, factory_ids: filtered.length === 0 ? ["all"] : filtered };
      }
      return { ...prev, factory_ids: [...current, f] };
    });
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiClient.post("/api/users", {
      ...formData,
      factory_ids: JSON.stringify(formData.factory_ids),
    });
    setShowForm(false);
    setFormData({ username: "", password: "", role: "admin", factory_ids: ["all"], permissions: "{}" });
    loadUsers();
  };

  const handleDelete = async (id: string) => {
    if (!confirm("هل أنت متأكد من حذف المستخدم؟")) return;
    await apiClient.delete(`/api/users/${id}`);
    loadUsers();
  };

  const roles = [
    { value: "super_admin", label: "مدير عام" },
    { value: "factory_manager", label: "مدير معمل" },
    { value: "admin", label: "إداري" },
    { value: "accountant", label: "محاسب" },
    { value: "production_supervisor", label: "مشرف إنتاج" },
    { value: "sales_clerk", label: "مشرف مبيعات" },
  ];

  return (
    <div className="page">
      <div className="page-header">
        <h1 className="page-title">إدارة المستخدمين والصلاحيات</h1>
        <button className="btn btn-primary" onClick={() => setShowForm(true)}>
          إضافة مستخدم +
        </button>
      </div>

      {showForm && (
        <div className="card form-card">
          <form onSubmit={handleCreate}>
            <div className="form-grid">
              <div className="form-group">
                <label>اسم المستخدم</label>
                <input
                  value={formData.username}
                  onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label>كلمة السر</label>
                <input
                  type="password"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                  required
                />
              </div>
              <div className="form-group">
                <label>الرتبة</label>
                <select
                  value={formData.role}
                  onChange={(e) => setFormData({ ...formData, role: e.target.value })}
                >
                  {roles.map((r) => (
                    <option key={r.value} value={r.value}>
                      {r.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="form-group">
                <label>المعامل المسموحة</label>
                <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 4 }}>
                  <label style={{ fontWeight: 400, display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}>
                    <input
                      type="checkbox"
                      checked={formData.factory_ids[0] === "all"}
                      onChange={() => {
                        if (formData.factory_ids[0] === "all") {
                          setFormData({ ...formData, factory_ids: [] });
                        } else {
                          setFormData({ ...formData, factory_ids: ["all"] });
                        }
                      }}
                    />
                    جميع المعامل
                  </label>
                  {FACTORIES.map((f) => (
                    <label key={f} style={{ fontWeight: 400, display: "flex", alignItems: "center", gap: 8, cursor: "pointer" }}>
                      <input type="checkbox" checked={formData.factory_ids.includes(f)} onChange={() => toggleFactory(f)} />
                      {f}
                    </label>
                  ))}
                </div>
              </div>
            </div>
            <div className="form-actions">
              <button type="submit" className="btn btn-primary">حفظ</button>
              <button type="button" className="btn btn-secondary" onClick={() => setShowForm(false)}>
                إلغاء
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="card">
        <table className="data-table">
          <thead>
            <tr>
              <th>الاسم</th>
              <th>الرتبة</th>
              <th>المعامل</th>
              <th>الحالة</th>
              <th>آخر دخول</th>
              <th>إجراءات</th>
            </tr>
          </thead>
          <tbody>
            {users.map((u) => {
              let factories: string[];
              try { factories = JSON.parse(u.factory_ids); } catch { factories = []; }
              return (
                <tr key={u.id}>
                  <td>{u.username}</td>
                  <td><span className="role-badge">{u.role}</span></td>
                  <td style={{ fontSize: 13 }}>{factories[0] === "all" ? "جميع المعامل" : factories.join(", ")}</td>
                  <td>{u.is_active ? "نشط" : "موقوف"}</td>
                  <td>{u.last_login || "-"}</td>
                  <td>
                    <button className="btn btn-danger btn-sm" onClick={() => handleDelete(u.id)}>
                      حذف
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
