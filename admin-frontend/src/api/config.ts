const normalizeLocalDevHost = (value: string) => {
  if (typeof window === "undefined") {
    return value;
  }
  try {
    const parsed = new URL(value, window.location.origin);
    const browserHost = window.location.hostname;
    const localHosts = new Set(["localhost", "127.0.0.1"]);
    if (localHosts.has(parsed.hostname) && localHosts.has(browserHost) && parsed.hostname !== browserHost) {
      parsed.hostname = browserHost;
    }
    return parsed.toString().replace(/\/+$/, "");
  } catch {
    return value;
  }
};

const rawBaseUrl = import.meta.env.VITE_API_BASE_URL ?? "/api/v1";

export const apiConfig = {
  baseUrl: normalizeLocalDevHost(rawBaseUrl),
  timeout: 15000,
};

export const isMockApi = false;
