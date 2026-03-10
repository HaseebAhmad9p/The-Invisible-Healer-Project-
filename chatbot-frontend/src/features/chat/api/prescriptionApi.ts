import { httpClient } from "@/api/httpClient";

export type IngredientDocPreview = {
  ingredient: string;
  amount?: string | null;
  doc?: string | null;
};

export type PrescriptionPreviewProduct = {
  id: string;
  name: string;
  image_url?: string | null;
  dosage?: string | null;
  directions?: string | null;
  short_reason?: string | null;
  target_symptoms?: string[];
  library_path?: string | null;
  // Rich documentation fields
  relationship_doc?: string | null;
  ingredient_docs?: IngredientDocPreview[];
};

export type PrescriptionPreviewRemedy = {
  id: string;
  name: string;
  usage?: string | null;
  short_reason?: string | null;
  target_symptoms?: string[];
  library_path?: string | null;
  // Rich documentation fields
  relationship_doc?: string | null;
};

export type PrescriptionRecommendedDoctor = {
  id: string;
  name: string;
  photo_url?: string | null;
  department?: string | null;
  intro?: string | null;
  booking_url?: string | null;
  library_path?: string | null;
};

export type PrescriptionPreview = {
  session_id: string;
  ready: boolean;
  condition_id?: string | null;
  condition_name?: string | null;
  condition_overview?: string | null;
  condition_image_url?: string | null;
  condition_video_url?: string | null;
  condition_video_title?: string | null;
  severity?: string | null;
  symptoms?: string[];
  red_flags?: string[];
  products?: PrescriptionPreviewProduct[];
  remedies?: PrescriptionPreviewRemedy[];
  recommended_doctor?: PrescriptionRecommendedDoctor | null;
  recommendation_text?: string | null;
  prescription_text?: string | null;
  notice?: string | null;
};

export const prescriptionApi = {
  getPreview: (sessionId: string) =>
    httpClient.get<PrescriptionPreview>(`/chat/prescription/${encodeURIComponent(sessionId)}`),
};
