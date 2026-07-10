import { useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useFactory } from "../context/FactoryContext";

const menuSections = [
  {
    label: "الرئيسية",
    items: [
      { path: "/dashboard", label: "لوحة التحكم", permission: "dashboard", icon: "📊" },
    ],
  },
  {
    label: "المخزون والإنتاج",
    items: [
      { path: "/inventory", label: "المخزون", permission: "inventory", icon: "🏬" },
      { path: "/production", label: "الإنتاج", permission: "production", icon: "🏭" },
      { path: "/bom", label: "حاسبة الكلف", permission: "bom_calculator", icon: "🧮" },
    ],
  },
  {
    label: "المبيعات والمشتريات",
    items: [
      { path: "/sales", label: "المبيعات", permission: "sales", icon: "📦" },
      { path: "/purchases", label: "المشتريات", permission: "purchases", icon: "🛒" },
      { path: "/accounts", label: "جهات التعامل", permission: "contacts", icon: "👤" },
    ],
  },
  {
    label: "الحسابات",
    items: [
      { path: "/wallets", label: "الخزائن", permission: "wallets", icon: "💰" },
      { path: "/receipts", label: "سندات القبض", permission: "wallets", icon: "📜" },
      { path: "/expenses", label: "المصاريف", permission: "expenses", icon: "💸" },
      { path: "/statement", label: "كشف حساب", permission: "contacts", icon: "📋" },
    ],
  },
  {
    label: "الموارد",
    items: [
      { path: "/hr", label: "الموارد البشرية", permission: "hr", icon: "👥" },
    ],
  },
];

export function Sidebar() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout, hasPermission } = useAuth();
  const { factory, setFactory, factories, canSwitch } = useFactory();

  const isVisible = (item: { path: string; permission: string }) =>
    item.permission === "users"
      ? user?.role === "super_admin"
      : hasPermission(item.permission, "view");

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <h2>نظام الإدارة الموحد</h2>
        <span className="sidebar-factory-label">
          {factory === "المشتركة" ? "🏢" : "🏭"} {factory}
        </span>
        {user && (
          <p className="sidebar-user">
            <span style={{ fontWeight: 700, color: "#cbd5e1" }}>{user.username}</span>
            <span className="role-badge">{user.role}</span>
          </p>
        )}
      </div>
      <nav className="sidebar-nav">
        {menuSections.map((section) => {
          const visible = section.items.filter(isVisible);
          if (visible.length === 0) return null;
          return (
            <div key={section.label} style={{ marginBottom: 8 }}>
              <div className="sidebar-section-label">{section.label}</div>
              {visible.map((item) => (
                <button
                  key={item.path}
                  className={`sidebar-btn ${location.pathname === item.path ? "active" : ""}`}
                  onClick={() => navigate(item.path)}
                >
                  <span className="icon">{item.icon}</span>
                  <span>{item.label}</span>
                </button>
              ))}
            </div>
          );
        })}
        {user?.role === "super_admin" && (
          <div>
            <div className="sidebar-section-label">الإدارة</div>
            <button
              className={`sidebar-btn ${location.pathname === "/users" ? "active" : ""}`}
              onClick={() => navigate("/users")}
            >
              <span className="icon">⚙️</span>
              <span>المستخدمين</span>
            </button>
          </div>
        )}
      </nav>
      <div className="sidebar-footer">
        {canSwitch && (
          <div style={{ padding: "0 8px 8px" }}>
            <select
              value={factory}
              onChange={(e) => { setFactory(e.target.value); navigate("/dashboard"); }}
              className="sidebar-select"
            >
              {factories.map((f) => <option key={f} value={f}>{f}</option>)}
            </select>
          </div>
        )}
        <button className="sidebar-btn logout" onClick={logout}>
          <span className="icon">🔒</span>
          <span>تسجيل الخروج</span>
        </button>
      </div>
    </aside>
  );
}
