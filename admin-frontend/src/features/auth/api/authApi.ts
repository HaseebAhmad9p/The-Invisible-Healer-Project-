import { apiConfig } from "@/api/config";
import { httpClient } from "@/api/httpClient";
import type { AuthCredentials, SignupPayload } from "@/shared/types/api";

export type AuthUser = {
  id: string;
  email: string | null;
  email_verified: boolean;
  name: string | null;
  avatar_url: string | null;
  created_at: string | null;
  last_login_at: string | null;
};

export type AuthResponse = {
  user: AuthUser;
};

const resolveBackendBase = () => {
  const trimmed = (apiConfig.baseUrl ?? "").replace(/\/+$/, "");
  return trimmed.replace(/\/api\/v1$/, "");
};

export const authApi = {
  loginUser: (payload: AuthCredentials) => httpClient.post<AuthResponse>("/auth/login", payload),
  signupUser: (payload: SignupPayload) => httpClient.post<AuthResponse>("/auth/register", payload),
  me: () => httpClient.get<AuthResponse>("/auth/me"),
  logout: () => httpClient.post<void>("/auth/logout", {}),
  getGoogleStartUrl: (next?: string) => {
    const base = resolveBackendBase();
    const url = new URL(`${base}/api/v1/auth/google/start`);
    if (next) {
      url.searchParams.set("next", next);
    }
    return url.toString();
  },
};
