import apiClient from "./client";

export interface ReceiptRecord {
  id: string;
  customer_name: string;
  amount: number;
  wallet_name: string;
  receipt_date: string;
  factory_name: string;
  created_at: string;
}

export const receiptsApi = {
  create: async (data: {
    customer_name: string;
    amount: number;
    wallet_name: string;
    receipt_date: string;
    factory_name: string;
  }) => {
    const res = await apiClient.post("/api/receipts", data);
    return res.data;
  },

  list: async (date_from: string, date_to: string, factory_name: string = ""): Promise<ReceiptRecord[]> => {
    const res = await apiClient.get(
      `/api/receipts/list?date_from=${date_from}&date_to=${date_to}&factory_name=${encodeURIComponent(factory_name)}`
    );
    return res.data.receipts;
  },

  delete: async (id: string) => {
    const res = await apiClient.delete(`/api/receipts/${id}`);
    return res.data;
  },
};
