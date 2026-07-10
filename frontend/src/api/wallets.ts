import apiClient from "./client";

export interface Wallet {
  id: string;
  name: string;
  balance: number;
}

export interface Transaction {
  transaction_id: string;
  type: string;
  amount: number;
  description: string;
  user_name: string;
  current_balance: number;
  destination: string | null;
  wallet_name: string;
  created_at: string;
}

export const walletsApi = {
  list: async (): Promise<Wallet[]> => {
    const res = await apiClient.get("/api/wallets");
    return res.data.wallets;
  },

  create: async (name: string) => {
    const res = await apiClient.post("/api/wallets", { name });
    return res.data;
  },

  delete: async (id: string) => {
    const res = await apiClient.delete(`/api/wallets/${id}`);
    return res.data;
  },

  transfer: async (from_wallet: string, to_wallet: string, amount: number, note: string) => {
    const res = await apiClient.post("/api/wallets/transfer", {
      from_wallet,
      to_wallet,
      amount,
      note,
    });
    return res.data;
  },

  transactions: async (walletName: string): Promise<Transaction[]> => {
    const encoded = encodeURIComponent(walletName);
    const res = await apiClient.get(`/api/wallets/${encoded}/transactions`);
    return res.data.transactions;
  },
};
