import { isMockApi } from "@/api/config";
import { httpClient } from "@/api/httpClient";
import type { HistoryEntry } from "@/shared/types/api";

const mockHistory: HistoryEntry[] = [
  { id: "1", title: "Morning wellness check", preview: "Breath work and gentle stretch", time: "Today" },
  { id: "2", title: "Sleep improvement plan", preview: "Wind-down routine set", time: "Yesterday" },
  { id: "3", title: "Shoulder tension relief", preview: "Try 5-minute mobility", time: "2 days ago" },
  { id: "4", title: "Mood reset", preview: "Gratitude + breathing", time: "3 days ago" },
];

export const historyApi = {
  async fetchHistory(): Promise<HistoryEntry[]> {
    if (isMockApi) {
      return new Promise((resolve) => window.setTimeout(() => resolve(mockHistory), 200));
    }

    return httpClient.get<HistoryEntry[]>("/chat/history");
  },
  getMockHistory: () => mockHistory,
};
