import apiClient from "./client";

export interface ExpenseRecord {
  id: string;
  amount: number;
  description: string;
  category: string;
  wallet: string;
  factory: string;
  date: string;
}

export const expensesApi = {
  list: async (date_from: string, date_to: string, factory_name: string = ""): Promise<ExpenseRecord[]> => {
    const res = await apiClient.get(
      `/api/expenses?date_from=${date_from}&date_to=${date_to}&factory_name=${factory_name}`
    );
    return res.data.records;
  },

  add: async (data: {
    amount: number;
    description: string;
    category: string;
    wallet_name: string;
    factory_name: string;
    expense_date: string;
  }) => {
    const res = await apiClient.post("/api/expenses", data);
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.delete(`/api/expenses/${id}`);
    return res.data;
  },
};
