export type QuestionType = "yes_no" | "single_choice" | "number" | "text";

export type QuestionnaireQuestion = {
  qid: string;
  text: string;
  type: QuestionType;
  options?: string[];
  min?: number;
  max?: number;
};

export type QuestionnaireResponse = {
  mode: "questionnaire";
  disease_id: number;
  step: number;
  total: number;
  progress: number;
  question: QuestionnaireQuestion;
};

export type ChatDoneResponse = {
  mode: "done";
  message: string;
};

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

export type ChatNormalResponse = {
  mode: "normal";
  message: string;
  followup_suggestions?: string[];
  citations?: ChatCitation[];
  actions?: ChatAction[];
};

export type ChatApiResponse = QuestionnaireResponse | ChatDoneResponse | ChatNormalResponse;
