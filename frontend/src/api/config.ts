export const apiConfig = {
  baseUrl: import.meta.env.VITE_API_BASE_URL ?? "",
  timeout: 15000,
};

export const isMockApi = !apiConfig.baseUrl;
