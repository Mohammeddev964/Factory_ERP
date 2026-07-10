import apiClient from "./client";

export interface SaleItem {
  cup_size: string;
  qty: number;
  price_per_unit: number;
  factory_source: string;
}

export interface SaleRecord {
  id: string;
  customer: string;
  summary: string;
  total: number;
  paid: number;
  driver: string;
  car: string;
  date: string;
}

export interface Customer {
  id: string;
  name: string;
  phone: string;
  city: string;
}

export const salesApi = {
  listCustomers: async (): Promise<Customer[]> => {
    const res = await apiClient.get("/api/sales/customers");
    return res.data.customers;
  },

  addCustomer: async (name: string, phone: string, city: string) => {
    const res = await apiClient.post("/api/sales/customers", { name, phone, city });
    return res.data;
  },

  list: async (date_from: string, date_to: string, factory_name: string = ""): Promise<SaleRecord[]> => {
    const res = await apiClient.get(`/api/sales/list?date_from=${date_from}&date_to=${date_to}&factory_name=${encodeURIComponent(factory_name)}`);
    return res.data.records;
  },

  create: async (data: {
    customer_name: string;
    driver_name: string;
    car_number: string;
    sale_date: string;
    amount_paid_iqd: number;
    items: SaleItem[];
  }) => {
    const res = await apiClient.post("/api/sales", data);
    return res.data;
  },

  details: async (id: string) => {
    const res = await apiClient.get(`/api/sales/details?id=${id}`);
    return res.data;
  },

  update: async (id: string, paid: number, date: string) => {
    const res = await apiClient.post("/api/sales/update", { id, paid, date });
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.post("/api/sales/delete", { id });
    return res.data;
  },
};
