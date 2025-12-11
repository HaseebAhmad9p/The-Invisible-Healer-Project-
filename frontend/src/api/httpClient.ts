import { apiConfig } from "./config";
import type { ApiError } from "@/shared/types/api";

type RequestOptions = Omit<RequestInit, "body"> & {
  query?: Record<string, string | number | boolean | undefined>;
  body?: unknown;
};

const buildUrl = (path: string, query?: RequestOptions["query"]) => {
  const url = new URL(path, apiConfig.baseUrl || window.location.origin);

  if (query) {
    Object.entries(query).forEach(([key, value]) => {
      if (value !== undefined) {
        url.searchParams.set(key, String(value));
      }
    });
  }

  return url.toString();
};

const handleResponse = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    const error: ApiError = {
      status: response.status,
      message: response.statusText || "Request failed",
    };
    throw error;
  }
  // eslint-disable-next-line @typescript-eslint/no-unsafe-return
  return (await response.json()) as T;
};

const serializeBody = (body: unknown) => {
  if (body === undefined) return undefined;
  return JSON.stringify(body);
};

const request = async <T>(path: string, options: RequestOptions = {}) => {
  const { query, headers, body, ...rest } = options;

  const response = await fetch(buildUrl(path, query), {
    ...rest,
    headers: {
      "Content-Type": "application/json",
      ...(headers || {}),
    },
    body: serializeBody(body),
  });

  return handleResponse<T>(response);
};

export const httpClient = {
  get: async <T>(path: string, options: RequestOptions = {}) => request<T>(path, { ...options, method: "GET" }),
  post: async <T>(path: string, body: unknown, options: RequestOptions = {}) =>
    request<T>(path, { ...options, method: "POST", body }),
  patch: async <T>(path: string, body: unknown, options: RequestOptions = {}) =>
    request<T>(path, { ...options, method: "PATCH", body }),
};
