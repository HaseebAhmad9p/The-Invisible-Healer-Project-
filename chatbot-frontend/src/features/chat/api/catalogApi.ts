import { httpClient } from "@/api/httpClient";

export type SymptomSummary = {
  id: string;
  name: string;
  synonyms?: string[];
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
};

export type RemedySummary = {
  id: string;
  name: string;
  action_type?: string;
};

export type LinkedSymptom = {
  symptom_id: string;
  name?: string | null;
  priority?: number | null;
  notes?: string | null;
};

export type RemedyDetail = {
  id: string;
  name: string;
  category_id: string;
  category_name?: string | null;
  action_type?: string | null;
  instructions: string;
  content_html?: string | null;
  content_text?: string | null;
  dosage_amount?: string | null;
  duration?: string | null;
  warnings?: string[];
  linked_symptoms?: LinkedSymptom[];
};

export type ProductSummary = {
  id: string;
  name: string;
  brand?: string | null;
};

export type ProductFormulationItem = {
  ingredient: string;
  amount: string;
};

export type ProductDetail = {
  id: string;
  name: string;
  category_id: string;
  category_name?: string | null;
  brand?: string | null;
  npn?: string | null;
  formulation?: ProductFormulationItem[];
  warnings?: string[];
  image_urls?: string[];
  content_html?: string | null;
  content_text?: string | null;
  recommended_dosage?: string | null;
  duration_of_use?: string | null;
  directions?: string | null;
  flags?: Record<string, boolean>;
  linked_symptoms?: LinkedSymptom[];
};

export type CategorySummary = {
  id: string;
  name: string;
  description?: string | null;
};

export type DoctorLinkedHealthIssue = {
  id: string;
  name: string;
};

export type DoctorSummary = {
  id: string;
  name: string;
  photo_url?: string | null;
  department?: string | null;
  departments?: string[];
  intro?: string | null;
  health_issues?: DoctorLinkedHealthIssue[];
  booking_url?: string | null;
};

export type DoctorDetail = {
  id: string;
  name: string;
  photo_url?: string | null;
  department?: string | null;
  departments?: string[];
  intro?: string | null;
  credentials?: string | null;
  health_issues?: DoctorLinkedHealthIssue[];
  languages?: string[];
  country?: string | null;
  city?: string | null;
  consultation_modes?: string[];
  consultation_fee_note?: string | null;
  booking_url?: string | null;
  years_experience?: number | null;
};

export type CategoryDetail = {
  id: string;
  name: string;
  description?: string | null;
  status?: string | null;
  content_html?: string | null;
  content_text?: string | null;
};

export type FoodSummary = {
  id: string;
  name: string;
  category_id?: string | null;
  category_name?: string | null;
  aliases?: string[];
  image_url?: string | null;
};

export type FoodSymptomLink = {
  symptom_id: string;
  name?: string | null;
  relationship_type?: string | null;
  priority?: number | null;
  reason?: string | null;
};

export type FoodDetail = {
  id: string;
  name: string;
  overview: string;
  category_id?: string | null;
  category_name?: string | null;
  aliases?: string[];
  benefits?: string[];
  risks?: string[];
  nutritional_context?: Record<string, unknown>;
  preparation_tips?: string | null;
  serving_suggestions?: string | null;
  tags?: string[];
  image_url?: string | null;
  status?: string | null;
  content_html?: string | null;
  content_text?: string | null;
  linked_symptoms?: FoodSymptomLink[];
};

export const catalogApi = {
  listSymptoms: (query?: string, limit = 200) =>
    httpClient.get<SymptomSummary[]>("/symptoms", { query: { q: query || undefined, limit } }),
  listRemedies: (query?: string, limit = 200) =>
    httpClient.get<RemedySummary[]>("/remedies", { query: { q: query || undefined, limit } }),
  listProducts: (query?: string, limit = 200) =>
    httpClient.get<ProductSummary[]>("/products", { query: { q: query || undefined, limit } }),
  listCategories: (query?: string, limit = 200) =>
    httpClient.get<CategorySummary[]>("/categories", { query: { q: query || undefined, limit } }),
  listDoctors: (query?: string, limit = 200, healthIssueId?: string) =>
    httpClient.get<DoctorSummary[]>("/doctors", {
      query: { q: query || undefined, limit, health_issue_id: healthIssueId || undefined },
    }),
  listFoods: (query?: string, limit = 200) =>
    httpClient.get<FoodSummary[]>("/foods", { query: { q: query || undefined, limit } }),
  getSymptom: (id: string) => httpClient.get<SymptomDetail>(`/symptoms/${id}`),
  getRemedy: (id: string) => httpClient.get<RemedyDetail>(`/remedies/${id}`),
  getProduct: (id: string) => httpClient.get<ProductDetail>(`/products/${id}`),
  getCategory: (id: string) => httpClient.get<CategoryDetail>(`/categories/${id}`),
  getDoctor: (id: string) => httpClient.get<DoctorDetail>(`/doctors/${id}`),
  getFood: (id: string) => httpClient.get<FoodDetail>(`/foods/${id}`),
};
