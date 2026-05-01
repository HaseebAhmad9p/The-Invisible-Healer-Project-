export type ChatRole = "assistant" | "user";

export type ChatMessage = {
  id: number;
  role: ChatRole;
  content: string;
};

export type HistoryEntry = {
  id: string;
  title: string;
  preview: string;
  time: string;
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
