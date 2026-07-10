import apiClient from "./client";

export interface PurchaseItem {
  factory_name: string;
  material_name: string;
  cup_size: string;
  brand: string;
  qty_in_kilo: number;
  unit: string;
  price_per_unit: number;
  currency: string;
}

export interface PurchaseRecord {
  id: string;
  supplier: string;
  summary: string;
  total: number;
  total_usd: number;
  paid: number;
  shipping: number;
  customs: number;
  transport: number;
  unloading: number;
  wallet: string;
  date: string;
}

export interface Supplier {
  id: string;
  name: string;
  phone: string;
  city: string;
}

export const purchasesApi = {
  listSuppliers: async (): Promise<Supplier[]> => {
    const res = await apiClient.get("/api/purchases/suppliers");
    return res.data.suppliers;
  },

  addSupplier: async (name: string, phone: string, city: string) => {
    const res = await apiClient.post("/api/purchases/suppliers", { name, phone, city });
    return res.data;
  },

  list: async (date_from: string, date_to: string, factory_name: string = ""): Promise<PurchaseRecord[]> => {
    const res = await apiClient.get(`/api/purchases/list?date_from=${date_from}&date_to=${date_to}&factory_name=${encodeURIComponent(factory_name)}`);
    return res.data.records;
  },

  create: async (data: {
    supplier_name: string;
    purchase_date: string;
    wallet: string;
    amount_paid_iqd: number;
    exchange_rate?: number;
    shipping_cost: number;
    customs_cost: number;
    transport_cost: number;
    unloading_cost: number;
    items: PurchaseItem[];
  }) => {
    const res = await apiClient.post("/api/purchases", data);
    return res.data;
  },

  details: async (id: string) => {
    const res = await apiClient.get(`/api/purchases/details?id=${id}`);
    return res.data;
  },

  update: async (id: string, paid: number, date: string) => {
    const res = await apiClient.post("/api/purchases/update", { id, paid, date });
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.post("/api/purchases/delete", { id });
    return res.data;
  },
};
