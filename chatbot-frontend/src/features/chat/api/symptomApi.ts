// frontend/src/api/symptomApi.ts
import { httpClient } from "@/api/httpClient";

export type SymptomSuggestion = {
  id: string;
  name: string;
  synonyms?: string[];
  patient_phrases?: string[];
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

export type SymptomProductLink = {
  product_id: string;
  product_name?: string;
  priority?: number | null;
  notes?: string | null;
  doc_html?: string | null;
  doc_text?: string | null;
  dosage?: string | null;
  ingredient_docs?: IngredientDoc[];
};

export type SymptomRemedyLink = {
  remedy_id: string;
  remedy_name?: string;
  priority?: number | null;
  notes?: string | null;
  doc_html?: string | null;
  doc_text?: string | null;
};

export type FoodLink = {
  food_id: string;
  food_name?: string;
  relationship_type: "include" | "avoid"; // or "helps" / "worsens" – adjust based on your schema
  reason?: string | null;
  notes?: string | null;
  priority?: number;
  doc_html?: string | null;
  doc_text?: string | null;
};

export type SymptomDetail = {
  id: string;
  name: string;
  overview: string;
  content_html?: string | null;
  content_text?: string | null;
  category_id: string;
  category_name?: string | null;
  patient_phrases?: string[];
  synonyms?: string[];
  baseline_priority?: number | null;
  red_flag_ids?: string[];
  red_flags?: LinkedEntity[]; // populated if needed
  linked_products?: SymptomProductLink[];
  linked_remedies?: SymptomRemedyLink[];
  foods_to_include?: FoodLink[];
  foods_to_avoid?: FoodLink[];
};

export const symptomApi = {
  /**
   * Search or list symptoms.
   * @param query Optional search term (searches name, synonyms, patient phrases).
   * @param limit Max number of results (default 24).
   */
  list: (query?: string, limit = 24) =>
    httpClient.get<SymptomSuggestion[]>("/symptoms", {
      query: { q: query || undefined, limit },
    }),

  /**
   * Fetch full details of a single symptom by ID.
   */
  get: (id: string) => httpClient.get<SymptomDetail>(`/symptoms/${id}`),
};