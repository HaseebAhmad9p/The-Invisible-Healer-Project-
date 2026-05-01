// src/features/chat/api/chatApi.ts
import { httpClient } from "@/api/httpClient";
import type { ChatActionId, ChatApiResponse } from "../types";

export const chatApi = {
  sendMessage: (
    sessionId: string,
    message: string,
    options?: { signal?: AbortSignal; action?: ChatActionId },
  ) => {
    const body: {
      session_id: string;
      message: string;
      case?: 1;
      action?: ChatActionId;
    } = {
      session_id: sessionId,
      message,
    };
    if (options?.action) {
      body.action = options.action;
      body.case = 1;
    }
    return httpClient.post<ChatApiResponse>("/chat/message", body, { signal: options?.signal });
  },
};
