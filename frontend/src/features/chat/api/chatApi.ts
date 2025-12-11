import { httpClient } from "@/api/httpClient";
import { isMockApi } from "@/api/config";
import type { ChatMessage } from "@/shared/types/api";

const mockAssistantReply =
  "I understand. Let me help you with that. Based on your wellness patterns, I recommend focusing on breath work and gentle movement today.";

export const chatApi = {
  async sendMessage(message: string): Promise<ChatMessage> {
    if (isMockApi) {
      return new Promise((resolve) =>
        window.setTimeout(
          () =>
            resolve({
              id: Date.now(),
              role: "assistant",
              content: mockAssistantReply,
            }),
          700
        )
      );
    }

    try {
      const response = await httpClient.post<{ reply: string }>("/chat", { message });
      return {
        id: Date.now(),
        role: "assistant",
        content: response.reply ?? mockAssistantReply,
      };
    } catch (error) {
      // Preserve current UX by falling back to a local response if the network fails.
      console.error("[chatApi] sendMessage failed, using fallback", error);
      return { id: Date.now(), role: "assistant", content: mockAssistantReply };
    }
  },
};
