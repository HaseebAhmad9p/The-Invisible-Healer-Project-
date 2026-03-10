// src/features/chat/api/chatApi.ts
import { httpClient } from "@/api/httpClient";
import type { ChatApiResponse } from "../types";

export const chatApi = {
  sendMessage: (
    sessionId: string,
    message: string,
    caseType?: 1 | 2 | null,
    options?: { signal?: AbortSignal },
  ) => {
    return httpClient.post<ChatApiResponse>("/chat/message", {
      session_id: sessionId,
      message,
      case: caseType ?? undefined,
    }, { signal: options?.signal });
  },
};
