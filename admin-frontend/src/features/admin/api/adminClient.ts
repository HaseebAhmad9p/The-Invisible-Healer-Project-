import { apiConfig } from "@/api/config";
import type { ApiError } from "@/shared/types/api";
import { getAdminAuthorizationHeader } from "./adminAuth";

const resolveAdminBaseUrl = () => {
  const explicit = import.meta.env.VITE_ADMIN_API_BASE_URL;
  const rawBase = explicit ?? apiConfig.baseUrl;
  const trimmed = rawBase.replace(/\/+$/, "");
  return trimmed.replace(/\/api\/v1$/, "");
};

const buildUrl = (path: string) => {
  const base = resolveAdminBaseUrl();
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${base}${normalizedPath}`;
};

const readCookie = (name: string): string | null => {
  if (typeof document === "undefined" || !document.cookie) {
    return null;
  }
  const pattern = `${encodeURIComponent(name)}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(pattern)) {
      return decodeURIComponent(trimmed.slice(pattern.length));
    }
  }
  return null;
};

export const csrfHeader = (method: string): Record<string, string> => {
  if (["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    return {};
  }
  const token = readCookie("tih_csrf");
  if (!token) {
    return {};
  }
  return { "X-CSRF-Token": token };
};

const handleResponse = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    let detail: unknown = undefined;
    try {
      detail = await response.json();
    } catch {
      detail = undefined;
    }
    let message = response.statusText || "Request failed";
    if (detail && typeof detail === "object" && "detail" in detail) {
      const inner = (detail as { detail: unknown }).detail;
      if (typeof inner === "string") {
        message = inner;
      } else if (inner && typeof inner === "object" && "message" in inner) {
        message = String((inner as { message?: unknown }).message ?? message);
      }
    }
    const error: ApiError = {
      status: response.status,
      message,
      details: detail,
    };
    throw error;
  }
  return (await response.json()) as T;
};

const request = async <T>(path: string, options: RequestInit = {}) => {
  const hasBody = options.body !== undefined && options.body !== null;
  const method = String(options.method || "GET").toUpperCase();
  const authHeaders = await getAdminAuthorizationHeader();
  const response = await fetch(buildUrl(path), {
    ...options,
    credentials: "include",
    headers: {
      ...csrfHeader(method),
      ...authHeaders,
      ...(hasBody ? { "Content-Type": "application/json" } : {}),
      ...(options.headers ?? {}),
    },
  });

  if (response.status === 204) {
    return undefined as T;
  }

  return handleResponse<T>(response);
};

export const adminClient = {
  get: async <T>(path: string) => request<T>(path, { method: "GET" }),
  post: async <T>(path: string, body: unknown) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body) }),
  put: async <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  patch: async <T>(path: string, body: unknown) =>
    request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  delete: async <T>(path: string) => request<T>(path, { method: "DELETE" }),
};
