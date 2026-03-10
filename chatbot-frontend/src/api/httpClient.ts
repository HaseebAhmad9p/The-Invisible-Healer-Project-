import { apiConfig } from "./config";
import type { ApiError } from "@/shared/types/api";

type RequestOptions = Omit<RequestInit, "body"> & {
  query?: Record<string, string | number | boolean | undefined>;
  body?: unknown;
};

const buildUrl = (path: string, query?: RequestOptions["query"]) => {
  const base = apiConfig.baseUrl ? apiConfig.baseUrl.replace(/\/+$/, "") : window.location.origin;
  const p = path.startsWith("/") ? path : `/${path}`;

  const url = new URL(`${base}${p}`);

  if (query) {
    Object.entries(query).forEach(([key, value]) => {
      if (value !== undefined) url.searchParams.set(key, String(value));
    });
  }

  return url.toString();
};


const handleResponse = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    let message = response.statusText || "Request failed";
    try {
      const payload = await response.json();
      const detail = payload?.detail;
      if (typeof detail === "string" && detail.trim()) {
        message = detail;
      }
    } catch {
      // Ignore JSON parse failures and keep default status text.
    }
    const error: ApiError = {
      status: response.status,
      message,
    };
    throw error;
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
};

const serializeBody = (body: unknown) => {
  if (body === undefined) return undefined;
  return JSON.stringify(body);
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

const csrfHeader = (method: string): Record<string, string> => {
  if (["GET", "HEAD", "OPTIONS"].includes(method.toUpperCase())) {
    return {};
  }
  const token = readCookie("tih_csrf");
  if (!token) {
    return {};
  }
  return { "X-CSRF-Token": token };
};

const request = async <T>(path: string, options: RequestOptions = {}) => {
  const { query, headers, body, ...rest } = options;
  const serializedBody = serializeBody(body);
  const method = String(rest.method || "GET").toUpperCase();

  const response = await fetch(buildUrl(path, query), {
    ...rest,
    credentials: "include",
    headers: {
      ...csrfHeader(method),
      ...(serializedBody ? { "Content-Type": "application/json" } : {}),
      ...(headers ?? {}),
    },
    body: serializedBody,
  });

  return handleResponse<T>(response);
};

export const httpClient = {
  get: async <T>(path: string, options: RequestOptions = {}) => request<T>(path, { ...options, method: "GET" }),
  post: async <T>(path: string, body: unknown, options: RequestOptions = {}) =>
    request<T>(path, { ...options, method: "POST", body }),
  patch: async <T>(path: string, body: unknown, options: RequestOptions = {}) =>
    request<T>(path, { ...options, method: "PATCH", body }),
  delete: async <T>(path: string, options: RequestOptions = {}) =>
    request<T>(path, { ...options, method: "DELETE" }),
};
