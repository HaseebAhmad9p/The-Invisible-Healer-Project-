import { apiConfig } from "@/api/config";
import { httpClient } from "@/api/httpClient";

export type AuthUser = {
  id: string;
  is_guest?: boolean;
  email: string | null;
  email_verified: boolean;
  name: string | null;
  avatar_url: string | null;
  created_at: string | null;
  last_login_at: string | null;
};

type AuthResponse = {
  user: AuthUser;
};

export type AuthActionResponse = {
  message: string;
  debug_url?: string | null;
};

export type AuthSessionItem = {
  id: string;
  created_at: string | null;
  expires_at: string | null;
  ip: string | null;
  user_agent: string | null;
  is_current: boolean;
};

type AuthSessionsResponse = {
  sessions: AuthSessionItem[];
};

export type AuthSecurityAlertItem = {
  id: string;
  event: string;
  created_at: string | null;
  metadata: Record<string, unknown>;
};

type AuthSecurityAlertsResponse = {
  alerts: AuthSecurityAlertItem[];
};

type RegisterPayload = {
  name: string;
  email: string;
  password: string;
};

type LoginPayload = {
  email: string;
  password: string;
};

type GoogleVerifyPayload = {
  id_token: string;
};

type ForgotPasswordPayload = {
  email: string;
};

type ResetPasswordPayload = {
  token: string;
  new_password: string;
};

type VerifyEmailPayload = {
  token: string;
};

const resolveBackendBase = () => {
  const trimmed = (apiConfig.baseUrl ?? "").replace(/\/+$/, "");
  return trimmed.replace(/\/api\/v1$/, "");
};

export const authApi = {
  startGuest: () => httpClient.post<AuthResponse>("/auth/guest", {}),
  register: (payload: RegisterPayload) => httpClient.post<AuthResponse>("/auth/register", payload),
  login: (payload: LoginPayload) => httpClient.post<AuthResponse>("/auth/login", payload),
  me: () => httpClient.get<AuthResponse>("/auth/me"),
  logout: () => httpClient.post<void>("/auth/logout", {}),
  forgotPassword: (payload: ForgotPasswordPayload) =>
    httpClient.post<AuthActionResponse>("/auth/password/forgot", payload),
  resetPassword: (payload: ResetPasswordPayload) =>
    httpClient.post<AuthResponse>("/auth/password/reset", payload),
  resendEmailVerification: () => httpClient.post<AuthActionResponse>("/auth/email-verification/resend", {}),
  verifyEmailToken: (payload: VerifyEmailPayload) =>
    httpClient.post<AuthActionResponse>("/auth/email-verification/verify", payload),
  listSessions: () => httpClient.get<AuthSessionsResponse>("/auth/sessions"),
  listSecurityAlerts: () => httpClient.get<AuthSecurityAlertsResponse>("/auth/security-alerts"),
  revokeSessionById: (sessionId: string) => httpClient.delete<void>(`/auth/sessions/${encodeURIComponent(sessionId)}`),
  revokeOtherSessions: () => httpClient.post<void>("/auth/sessions/revoke-others", {}),
  googleVerify: (payload: GoogleVerifyPayload) => httpClient.post<AuthResponse>("/auth/google/verify", payload),
  getGoogleStartUrl: (next?: string) => {
    const base = resolveBackendBase();
    const url = new URL(`${base}/api/v1/auth/google/start`);
    if (next) {
      url.searchParams.set("next", next);
    }
    return url.toString();
  },
};
