import { createContext, useContext, useState, useEffect, type ReactNode } from "react";
import { useAuth } from "./AuthContext";

interface FactoryContextType {
  factory: string;
  setFactory: (f: string) => void;
  factories: string[];
  canSwitch: boolean;
}

const FactoryContext = createContext<FactoryContextType>({
  factory: "معمل النجوم",
  setFactory: () => {},
  factories: [],
  canSwitch: false,
});

export function FactoryProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const [factory, setFactoryValue] = useState(() => {
    return localStorage.getItem("selected_factory") || "معمل النجوم";
  });

  const userFactories: string[] = user?.factory_ids?.length
    ? user.factory_ids[0] === "all"
      ? ["معمل النجوم", "معمل مينا", "المشتركة"]
      : user.factory_ids
    : ["معمل النجوم"];

  const canSwitch = user?.role === "super_admin" || userFactories.length > 1;

  useEffect(() => {
    if (!canSwitch && userFactories.length === 1) {
      setFactoryValue(userFactories[0]);
    }
  }, [user, canSwitch, userFactories]);

  const setFactory = (f: string) => {
    setFactoryValue(f);
    localStorage.setItem("selected_factory", f);
  };

  return (
    <FactoryContext.Provider value={{ factory, setFactory, factories: userFactories, canSwitch }}>
      {children}
    </FactoryContext.Provider>
  );
}

export function useFactory() {
  return useContext(FactoryContext);
}
