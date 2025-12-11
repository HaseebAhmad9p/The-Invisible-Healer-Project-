import { httpClient } from "@/api/httpClient";
import { isMockApi } from "@/api/config";

type SettingsPayload = {
  theme: "light" | "dark";
  colorTheme: string;
};

export const settingsApi = {
  async savePreferences(payload: SettingsPayload) {
    if (isMockApi) {
      return new Promise((resolve) => window.setTimeout(() => resolve(payload), 300));
    }

    return httpClient.post("/settings/preferences", payload);
  },
};
