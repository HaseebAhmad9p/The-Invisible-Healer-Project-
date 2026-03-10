import { httpClient } from "@/api/httpClient";
import { isMockApi } from "@/api/config";

type SettingsPayload = {
  theme: "light" | "dark";
  colorTheme: string;
};

export const settingsApi = {
  async savePreferences(payload: SettingsPayload) {
    try {
      window.localStorage.setItem("tih_settings", JSON.stringify(payload));
    } catch {
      // Ignore storage errors and continue.
    }

    if (isMockApi) {
      return new Promise((resolve) => window.setTimeout(() => resolve(payload), 300));
    }

    try {
      return await httpClient.post("/settings/preferences", payload);
    } catch {
      // Backend route is optional; keep UX successful when unavailable.
      return payload;
    }
  },
};
