import apiClient from "./client";

export interface LoginRequest {
  username?: string;
  password: string;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  user: {
    id: string;
    username: string;
    role: string;
    permissions: Record<string, string>;
    factory_ids: string[];
  };
}

export const authApi = {
  login: async (data: LoginRequest): Promise<LoginResponse> => {
    const response = await apiClient.post("/api/auth/login", data);
    return response.data;
  },

  refresh: async (refreshToken: string): Promise<{ access_token: string }> => {
    const response = await apiClient.post("/api/auth/refresh", {
      refresh_token: refreshToken,
    });
    return response.data;
  },

  me: async () => {
    const response = await apiClient.get("/api/auth/me");
    return response.data;
  },
};
