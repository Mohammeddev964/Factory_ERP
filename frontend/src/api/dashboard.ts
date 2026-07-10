import apiClient from "./client";

export interface DashboardSummary {
  month_sales: number;
  month_expenses: number;
  pending_invoices: number;
  low_materials: number;
  low_finished: number;
  wallets: { name: string; balance: number }[];
}

export interface DashboardAlert {
  type: string;
  message: string;
}

export interface PerFactoryReport {
  factory: string;
  total_sales: number;
  total_purchases: number;
  total_expenses: number;
  net: number;
}

export const dashboardApi = {
  summary: async (factory_name: string = ""): Promise<DashboardSummary> => {
    const res = await apiClient.get(`/api/dashboard/summary?factory_name=${encodeURIComponent(factory_name)}`);
    return res.data;
  },

  alerts: async (factory_name: string = ""): Promise<{ alerts: DashboardAlert[] }> => {
    const res = await apiClient.get(`/api/dashboard/alerts?factory_name=${encodeURIComponent(factory_name)}`);
    return res.data;
  },

  perFactory: async (year: number): Promise<PerFactoryReport[]> => {
    const res = await apiClient.get(`/api/dashboard/per_factory?year=${year}`);
    return res.data;
  },
};
