export type ChatRole = "assistant" | "user";

export type ChatMessage = {
  id: number;
  role: ChatRole;
  content: string;
  followupSuggestions?: string[];
};

export type HistoryEntry = {
  id: string;
  title: string;
  preview: string;
  time: string;
  is_pinned?: boolean;
};

export type ChatHistoryTurn = {
  count: number;
  role: ChatRole;
  content: string;
  timestamp: string;
};

export type ChatHistorySession = {
  session_id: string;
  title: string;
  turns: ChatHistoryTurn[];
};

export type AuthCredentials = {
  email: string;
  password: string;
};

export type SignupPayload = AuthCredentials & {
  name: string;
};

export type ApiError = {
  message: string;
  status?: number;
  details?: unknown;
};
