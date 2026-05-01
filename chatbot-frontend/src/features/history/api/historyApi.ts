import { isMockApi } from "@/api/config";
import { httpClient } from "@/api/httpClient";
import type { ChatHistorySession, HistoryEntry } from "@/shared/types/api";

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

    try {
      return await httpClient.get<HistoryEntry[]>("/chat/history");
    } catch (error) {
      const status = typeof error === "object" && error && "status" in error ? Number((error as { status?: unknown }).status) : undefined;
      if (status === 401) {
        return [];
      }
      throw error;
    }
  },
  async fetchSession(sessionId: string): Promise<ChatHistorySession> {
    if (!sessionId) {
      throw new Error("sessionId is required");
    }
    return httpClient.get<ChatHistorySession>(`/chat/history/${encodeURIComponent(sessionId)}`);
  },
  async updateSession(
    sessionId: string,
    payload: {
      title?: string | null;
      is_pinned?: boolean;
    },
  ): Promise<HistoryEntry> {
    if (!sessionId) {
      throw new Error("sessionId is required");
    }
    return httpClient.patch<HistoryEntry>(`/chat/history/${encodeURIComponent(sessionId)}`, payload);
  },
  async deleteSession(sessionId: string): Promise<void> {
    if (!sessionId) {
      throw new Error("sessionId is required");
    }
    await httpClient.delete<void>(`/chat/history/${encodeURIComponent(sessionId)}`);
  },
  getMockHistory: () => mockHistory,
};
