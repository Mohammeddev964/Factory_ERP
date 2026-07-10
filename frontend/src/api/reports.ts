import apiClient from "./client";

export interface AnnualReport {
  year: number;
  total_sales: number;
  total_purchases: number;
  total_expenses: number;
  net: number;
}

export interface StatementTransaction {
  date: string;
  type: string;
  details: string;
  debit: number;
  credit: number;
  balance: number;
}

export interface BomResult {
  cup_size: string;
  cartons_per_run: number;
  raw_material_cost_per_carton: number;
  shipping_cost_per_carton: number;
  operational_cost_per_carton: number;
  total_cost_per_carton: number;
}

export const reportsApi = {
  annualReport: async (year: number, factory_name: string = ""): Promise<AnnualReport> => {
    const res = await apiClient.get(`/api/reports/annual/${year}?factory_name=${encodeURIComponent(factory_name)}`);
    return res.data;
  },

  statement: async (account_name: string, date_from: string, date_to: string, account_type: string = "customer", factory_name: string = "", material: string = ""): Promise<{ transactions: StatementTransaction[]; total_debit: number }> => {
    const res = await apiClient.get(
      `/api/reports/statement?account_name=${encodeURIComponent(account_name)}&date_from=${date_from}&date_to=${date_to}&account_type=${account_type}&factory_name=${encodeURIComponent(factory_name)}&material=${encodeURIComponent(material)}`
    );
    return res.data;
  },

  bomCalculate: async (data: {
    cup_size: string;
    cartons_per_run: number;
    raw_materials: { name: string; qty: number; price: number }[];
    shipping_cost: number;
    customs_cost: number;
    transport_cost: number;
    operational_monthly: number;
    machine_allocation: number;
  }): Promise<BomResult> => {
    const res = await apiClient.post("/api/reports/bom-calculate", data);
    return res.data;
  },
};
