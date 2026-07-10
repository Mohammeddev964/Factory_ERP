import apiClient from "./client";

export interface ProductionRecord {
  id: string;
  date: string;
  factory: string;
  shift: string;
  cup_size: string;
  brand: string;
  qty: number;
  waste: number;
}

export const productionApi = {
  list: async (date_from: string, date_to: string, factory_name: string = ""): Promise<ProductionRecord[]> => {
    const res = await apiClient.get(
      `/api/production/list?date_from=${date_from}&date_to=${date_to}&factory_name=${factory_name}`
    );
    return res.data.records;
  },

  create: async (data: {
    report_date: string;
    factory_name: string;
    shift: string;
    cup_size: string;
    brand: string;
    qty_produced: number;
    qty_waste: number;
  }) => {
    const res = await apiClient.post("/api/production", data);
    return res.data;
  },

  bulkCreate: async (items: Array<{
    report_date: string;
    factory_name: string;
    shift: string;
    cup_size: string;
    brand: string;
    qty_produced: number;
    qty_waste: number;
  }>) => {
    const res = await apiClient.post("/api/production/bulk", items);
    return res.data;
  },

  update: async (id: string, data: {
    report_date: string;
    factory_name: string;
    shift: string;
    cup_size: string;
    brand: string;
    qty_produced: number;
    qty_waste: number;
  }) => {
    const res = await apiClient.put(`/api/production/${id}`, data);
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.delete(`/api/production/${id}`);
    return res.data;
  },
};
