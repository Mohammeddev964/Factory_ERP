import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useFactory } from "../context/FactoryContext";

const factoryData = [
  { id: "معمل النجوم", name: "معمل النجوم", icon: "✨", color: "#1d4ed8" },
  { id: "معمل مينا", name: "معمل مينا", icon: "🏭", color: "#7e22ce" },
  { id: "المشتركة", name: "المشتركة", icon: "🏢", color: "#059669" },
];

export function HubPage() {
  const navigate = useNavigate();
  const { setFactory, factories } = useFactory();

  const visibleFactories = factoryData.filter((f) => factories.includes(f.id));

  useEffect(() => {
    if (visibleFactories.length === 1) {
      setFactory(visibleFactories[0].id);
      navigate("/dashboard", { replace: true });
    }
  }, [visibleFactories, setFactory, navigate]);

  const handleSelect = (f: string) => {
    setFactory(f);
    navigate("/dashboard");
  };

  if (visibleFactories.length === 1) return null;

  return (
    <div className="hub-screen">
      <h1>أهلاً بك، اختر مساحة العمل</h1>
      <p>الرجاء تحديد المعمل الذي ترغب بإدارته الآن</p>
      <div className="hub-grid">
        {visibleFactories.map((f) => (
          <div
            key={f.id}
            className="hub-card"
            onClick={() => handleSelect(f.id)}
            style={{ borderColor: f.color }}
          >
            <div className="hub-icon">{f.icon}</div>
            <h2 style={{ color: f.color }}>{f.name}</h2>
            <p>إدارة وحسابات منفصلة</p>
          </div>
        ))}
      </div>
    </div>
  );
}
