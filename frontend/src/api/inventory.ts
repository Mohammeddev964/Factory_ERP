import apiClient from "./client";

export interface RawMaterialItem {
  name: string;
  factory: string;
  unit: string;
  stock: number;
  reorder: number;
  id: string;
}

export interface FinishedGoodItem {
  size: string;
  factory: string;
  stock: number;
  reorder: number;
  id: string;
}

export interface InventoryData {
  raw: RawMaterialItem[];
  finished: FinishedGoodItem[];
}

export const inventoryApi = {
  get: async (): Promise<InventoryData> => {
    const res = await apiClient.get("/api/inventory/get");
    return res.data;
  },

  manageRaw: async (action: string, old_name: string, new_name: string, unit: string) => {
    const res = await apiClient.post("/api/inventory/raw_materials/manage", {
      action,
      old_name,
      new_name,
      unit,
    });
    return res.data;
  },

  adjust: async (type: string, name: string, factory: string, qty: number) => {
    const res = await apiClient.post("/api/inventory/adjust", { type, name, factory, qty });
    return res.data;
  },

  setReorder: async (type: string, name: string, factory: string, level: number) => {
    const res = await apiClient.post("/api/inventory/set_reorder", { type, name, factory, level });
    return res.data;
  },
};
