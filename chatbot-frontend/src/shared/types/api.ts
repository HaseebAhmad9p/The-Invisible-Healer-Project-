export type ChatRole = "assistant" | "user";

export type ChatCitation = {
  source_path: string;
  source_type: string;
  source_id: string;
  chunk_type: string;
  title: string;
  similarity?: number | null;
};

export type ChatActionId = "start_guided_care";

export type ChatAction = {
  id: ChatActionId;
  label: string;
  message: string;
};

export type ChatMessage = {
  id: number;
  role: ChatRole;
  content: string;
  followupSuggestions?: string[];
  citations?: ChatCitation[];
  actions?: ChatAction[];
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
