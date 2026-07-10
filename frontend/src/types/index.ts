export interface User {
  id: string;
  username: string;
  role: string;
  permissions: Record<string, string>;
  factory_ids: string[];
  is_active: boolean;
  last_login: string | null;
}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  user: User;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
}
