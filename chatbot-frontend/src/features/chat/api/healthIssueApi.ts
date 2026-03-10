import { httpClient } from "@/api/httpClient";

export type HealthIssueSuggestion = {
  id: string;
  name: string;
  aliases?: string[];
};

export type LinkedEntity = {
  id: string;
  name: string;
};

export type IngredientDoc = {
  ingredient: string;
  amount: string;
  doc_html?: string | null;
  doc_text?: string | null;
};

export type BaselineProductDocDetail = {
  product_id: string;
  product_name?: string;
  doc_html?: string | null;
  doc_text?: string | null;
  ingredient_chunks?: IngredientDoc[];
  dosage?: string | null;
};

export type BaselineRemedyDocDetail = {
  remedy_id: string;
  remedy_name?: string;
  doc_html?: string | null;
  doc_text?: string | null;
};

export type SymptomProductDoc = {
  product_id: string;
  product_name?: string;
  ingredients?: IngredientDoc[];
  dosage?: string | null;
};

export type SymptomRemedyDoc = {
  remedy_id: string;
  remedy_name?: string;
  doc_html?: string | null;
  doc_text?: string | null;
};

export type HealthIssueRelatedSymptom = {
  symptom_id: string;
  name?: string | null;
  overview?: string | null;
  weight?: number;
  is_hallmark?: boolean;
  typical?: string | null;
  doc_hi_sym_html?: string | null;
  doc_hi_sym_text?: string | null;
  doc_ingredient_chunks?: SymptomProductDoc[];
  doc_remedy_chunks?: SymptomRemedyDoc[];
};

export type HealthIssueDetail = {
  id: string;
  name: string;
  overview: string;
  content_html?: string | null;
  content_text?: string | null;
  category_id: string;
  category_name?: string | null;
  category_doc_html?: string | null;
  category_doc_text?: string | null;
  why_do_i_have_html?: string | null;
  why_do_i_have_text?: string | null;
  aliases?: string[];
  severity_class?: string | null;
  status?: string | null;
  red_flag_ids?: string[];
  red_flags?: LinkedEntity[];
  baseline_product_ids?: string[];
  baseline_products?: LinkedEntity[];
  baseline_product_docs?: BaselineProductDocDetail[];
  baseline_remedy_ids?: string[];
  baseline_remedies?: LinkedEntity[];
  baseline_remedy_docs?: BaselineRemedyDocDetail[];
  related_symptoms?: HealthIssueRelatedSymptom[];
  foods_to_include?: LinkedEntity[];
  foods_to_avoid?: LinkedEntity[];
};

export const healthIssueApi = {
  list: (query?: string, limit = 24) =>
    httpClient.get<HealthIssueSuggestion[]>("/health-issues", {
      query: { q: query || undefined, limit },
    }),
  get: (id: string) => httpClient.get<HealthIssueDetail>(`/health-issues/${id}`),
};
