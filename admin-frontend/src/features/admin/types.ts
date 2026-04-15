// ============================================
// LITERAL TYPES
// ============================================

export type HealthIssueStatus = "draft" | "published" | "deprecated";
export type SeverityClass = "mild" | "moderate" | "severe" | "critical";
export type RedFlagUrgency = "urgent" | "emergency" | "clinician_soon";
export type RemedyActionType =
  | "oral"
  | "topical"
  | "rest"
  | "hydration"
  | "diet"
  | "exercise"
  | "monitoring"
  | "breathing"
  | "other";
export type QuestionType =
  | "yes_no"
  | "single_choice"
  | "multi_choice"
  | "scale_1_5"
  | "scale_1_10"
  | "duration"
  | "numeric"
  | "free_text";
export type Typicality = "common" | "less_common";
export type CategoryStatus = "active" | "deprecated";
export type FoodRelationshipType = "include" | "avoid";
export type FoodSymptomRelationshipType = "helps" | "worsens";

// ============================================
// METADATA
// ============================================

export type EntityMetadata = {
  version: number;
  last_updated: string;
};

export type DeleteResult = {
  message: string;
  references?: string[];
  notes?: string[];
};

// ============================================
// EMBEDDED QUESTION TYPES (for Health Issues)
// ============================================

export type QuestionSignals = {
  red_flag_boost?: number;
  severity_modifier?: number;
  confidence_factor?: number;
};

export type QuestionProductDecision = {
  product_id: string;
  dosage?: string;
  reason?: string;
};

export type QuestionFlowDecision = {
  products?: QuestionProductDecision[];
  ask_next?: boolean;
  stop_questions?: boolean;
  next_question_id?: string;
};

export type QuestionAnswerLogicOperator =
  | "equals"
  | "contains"
  | "greater_than"
  | "greater_than_or_equal"
  | "less_than"
  | "less_than_or_equal"
  | "between";

export type QuestionAnswerLogicRule = {
  id: string;
  operator: QuestionAnswerLogicOperator;
  value?: string;
  value_to?: string;
  decision?: QuestionFlowDecision;
};

export type EmbeddedQuestion = {
  id: string;
  text: string;
  type: QuestionType;
  options?: string[];
  help_text?: string;
  units?: string;
  required?: boolean;
  order?: number;
  signals?: QuestionSignals;
  on_yes?: QuestionFlowDecision;
  on_no?: QuestionFlowDecision;
  answer_logic?: QuestionAnswerLogicRule[];
};

// ============================================
// SYMPTOM LINK INFO (used by Product/Remedy/RedFlag)
// ============================================

export type SymptomLinkInfo = {
  symptom_id: string;
  priority?: number;
  notes?: string;
  doc_html?: string;
  doc_text?: string;
  dosage?: string;
  ingredient_docs?: IngredientDoc[];
};

export type SymptomProductLinkInfo = {
  product_id: string;
  priority?: number;
  notes?: string;
  doc_html?: string;
  doc_text?: string;
  dosage?: string;
  ingredient_docs?: IngredientDoc[];
};

export type SymptomRemedyLinkInfo = {
  remedy_id: string;
  priority?: number;
  notes?: string;
  doc_html?: string;
  doc_text?: string;
};

// ============================================
// DISEASE-SYMPTOM LINKS
// ============================================

export type IngredientDoc = {
  ingredient: string;
  amount: string;
  doc_html?: string;
  doc_text?: string;
};

export type ProductIngredientDocs = {
  product_id: string;
  ingredients: IngredientDoc[];
  dosage?: string;
};

export type SymptomRemedyDoc = {
  remedy_id: string;
  doc_html?: string;
  doc_text?: string;
};

export type BaselineProductDoc = {
  product_id: string;
  doc_html?: string;
  doc_text?: string;
  ingredient_chunks: IngredientDoc[];
  dosage?: string;
};

export type BaselineRemedyDoc = {
  remedy_id: string;
  doc_html?: string;
  doc_text?: string;
};

export type DiseaseSymptomLinkInput = {
  symptom_id: string;
  weight: number;
  is_hallmark: boolean;
  typical: Typicality;
  doc_hi_sym_html?: string;
  doc_hi_sym_text?: string;
  doc_ingredient_chunks?: ProductIngredientDocs[];
  doc_remedy_chunks?: SymptomRemedyDoc[];
};

export type DiseaseSymptomLink = DiseaseSymptomLinkInput & {
  disease_id: string;
};

// ============================================
// HEALTH ISSUE
// ============================================

export type HealthIssue = {
  id: string;
  name: string;
  category_id: string;
  category_doc_html?: string;
  category_doc_text?: string;
  why_do_i_have_html?: string;
  why_do_i_have_text?: string;
  overview: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  aliases: string[];
  severity_class?: SeverityClass;
  red_flag_ids: string[];
  baseline_product_ids: string[];
  baseline_remedy_ids: string[];
  baseline_product_docs: BaselineProductDoc[];
  baseline_remedy_docs: BaselineRemedyDoc[];
  questions: EmbeddedQuestion[];
  status: HealthIssueStatus;
  metadata: EntityMetadata;
  related_symptoms: DiseaseSymptomLink[];
  foods_to_include: HealthIssueFoodLink[];
  foods_to_avoid: HealthIssueFoodLink[];
};

export type HealthIssueSummary = Pick<HealthIssue, "id" | "name" | "category_id" | "status" | "metadata">;

export type HealthIssuePayload = Omit<HealthIssue, "metadata" | "related_symptoms" | "foods_to_include" | "foods_to_avoid"> & {
  id?: string;
  related_symptoms: DiseaseSymptomLinkInput[];
  foods_to_include: HealthIssueFoodLinkInput[];
  foods_to_avoid: HealthIssueFoodLinkInput[];
};

// ============================================
// CATEGORY
// ============================================

export type Category = {
  id: string;
  name: string;
  parent_category_id?: string | null;
  description?: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  status?: CategoryStatus;
  metadata: EntityMetadata;
};

export type CategoryPayload = {
  id?: string;
  name: string;
  parent_category_id?: string | null;
  description?: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  status?: CategoryStatus;
};

// ============================================
// SYMPTOM
// ============================================

export type Symptom = {
  id: string;
  name: string;
  category_id: string;
  overview: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  patient_phrases: string[];
  synonyms: string[];
  baseline_priority?: number;
  linked_products: SymptomProductLinkInfo[];
  linked_remedies: SymptomRemedyLinkInfo[];
  metadata: EntityMetadata;
};

export type SymptomSummary = Pick<Symptom, "id" | "name" | "category_id" | "baseline_priority" | "metadata"> & {
  linked_product_ids: string[];
  linked_remedy_ids: string[];
};

export type SymptomPayload = Omit<Symptom, "metadata"> & { id?: string };

// ============================================
// PRODUCT
// ============================================

export type ProductFormulationItem = {
  ingredient: string;
  amount: string;
};

export type ProductFlags = {
  educational_only: boolean;
  rx_reference: boolean;
};

export type Product = {
  id: string;
  name: string;
  brand?: string;
  category_id: string;
  npn?: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  image_urls?: string[];
  formulation: ProductFormulationItem[];
  warnings: string[];
  recommended_dosage?: string;
  duration_of_use?: string;
  directions?: string;
  flags: ProductFlags;
  metadata: EntityMetadata;
};

export type ProductPayload = {
  id?: string;
  name: string;
  brand?: string;
  category_id: string;
  npn?: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  image_urls?: string[];
  formulation: ProductFormulationItem[];
  warnings: string[];
  recommended_dosage?: string;
  duration_of_use?: string;
  directions?: string;
  flags?: ProductFlags;
};

// ============================================
// REMEDY
// ============================================

export type Remedy = {
  id: string;
  name: string;
  category_id: string;
  action_type: RemedyActionType;
  instructions: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  dosage_amount?: string;
  duration?: string;
  warnings: string[];
  metadata: EntityMetadata;
};

export type RemedyPayload = {
  id?: string;
  name: string;
  category_id: string;
  action_type: RemedyActionType;
  instructions: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  dosage_amount?: string;
  duration?: string;
  warnings: string[];
};

// ============================================
// RED FLAG (with linked_symptoms)
// ============================================

export type RedFlagTrigger = {
  question_path?: string;
  expected_value?: string | boolean;
  condition?: "equals" | "contains" | "greater_than";
};

export type RedFlag = {
  id: string;
  name: string;
  category_id: string;
  urgency: RedFlagUrgency;
  message: string;
  triggers?: RedFlagTrigger[];
  linked_symptoms: SymptomLinkInfo[];
  metadata: EntityMetadata;
};

export type RedFlagPayload = {
  id?: string;
  name: string;
  category_id: string;
  urgency: RedFlagUrgency;
  message: string;
  triggers?: RedFlagTrigger[];
  linked_symptoms: SymptomLinkInfo[];
};

// ============================================
// LEGACY TYPES (kept for migration compatibility)
// ============================================

/** @deprecated Questions are now configured directly on health issues */
export type Question = {
  id: string;
  category_id: string;
  question_text: string;
  response_type: QuestionType;
  choices: string[];
  help_text?: string;
  units?: string;
  metadata: EntityMetadata;
};

/** @deprecated Questions are now configured directly on health issues */
export type QuestionPayload = Omit<Question, "metadata"> & { id?: string };

/** @deprecated Questions are now configured directly on health issues */
export type SymptomQuestionLink = {
  symptom_id: string;
  question_id: string;
  priority: number;
};

/** @deprecated Legacy symptom-red flag link */
export type SymptomRedFlagLink = {
  symptom_id: string;
  red_flag_id: string;
};

/** @deprecated Legacy symptom-remedy link */
export type SymptomRemedyLink = {
  symptom_id: string;
  remedy_id: string;
  priority: number;
};

/** @deprecated Legacy symptom-product link */
export type SymptomProductLink = {
  symptom_id: string;
  product_id: string;
  priority: number;
};

// ============================================
// FOOD CATEGORY
// ============================================

export type FoodCategory = {
  id: string;
  name: string;
  description?: string;
  icon?: string;
  display_order: number;
  status: CategoryStatus;
  metadata: EntityMetadata;
};

export type FoodCategoryPayload = {
  id?: string;
  name: string;
  description?: string;
  icon?: string;
  display_order?: number;
  status?: CategoryStatus;
};

// ============================================
// FOOD
// ============================================

export type NutritionalContext = {
  high_sugar?: boolean;
  low_sugar?: boolean;
  inflammatory?: boolean;
  anti_inflammatory?: boolean;
  cooling?: boolean;
  heating?: boolean;
  high_fiber?: boolean;
  high_protein?: boolean;
  low_carb?: boolean;
  antioxidant_rich?: boolean;
  probiotic?: boolean;
  prebiotic?: boolean;
  hydrating?: boolean;
  diuretic?: boolean;
  acidic?: boolean;
  alkaline?: boolean;
  [key: string]: boolean | undefined; // Allow additional properties
};

export type FoodSymptomLinkInput = {
  symptom_id: string;
  relationship_type: FoodSymptomRelationshipType;
  priority?: number;
  reason?: string;
};

export type FoodSymptomLink = FoodSymptomLinkInput & {
  id?: string;
  food_id: string;
  created_at?: string;
};

export type HealthIssueFoodLinkInput = {
  food_id: string;
  relationship_type: FoodRelationshipType;
  priority?: number;
  reason?: string;
  notes?: string;
  doc_html?: string;
  doc_text?: string;
};

export type HealthIssueFoodLink = HealthIssueFoodLinkInput & {
  id?: string;
  health_issue_id: string;
  created_at?: string;
};

export type Food = {
  id: string;
  name: string;
  category_id?: string;
  overview: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  benefits: string[];
  risks: string[];
  nutritional_context: NutritionalContext;
  preparation_tips?: string;
  serving_suggestions?: string;
  tags: string[];
  aliases: string[];
  image_url?: string;
  status: HealthIssueStatus;
  linked_symptoms: FoodSymptomLink[];
  metadata: EntityMetadata;
};

export type FoodPayload = {
  id?: string;
  name: string;
  category_id?: string;
  overview: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  benefits: string[];
  risks: string[];
  nutritional_context: NutritionalContext;
  preparation_tips?: string;
  serving_suggestions?: string;
  tags: string[];
  aliases: string[];
  image_url?: string;
  status?: HealthIssueStatus;
  linked_symptoms: FoodSymptomLinkInput[];
};

// ============================================
// BLOG POST
// ============================================

export type BlogPostStatus = "draft" | "published" | "archived";
export type BlogPostVisibility = "public" | "unlisted";

export type BlogSource = {
  title: string;
  publisher?: string;
  url?: string;
  date?: string;
};

export type BlogPost = {
  id: string;
  title: string;
  slug: string;
  excerpt?: string;
  content_md: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  cover_image_url?: string;
  status: BlogPostStatus;
  visibility: BlogPostVisibility;

  // Linking to existing entities
  category_id?: string;
  health_issue_ids: string[];
  symptom_ids: string[];
  food_ids: string[];
  product_ids: string[];
  remedy_ids: string[];

  // Metadata
  tags: string[];
  reading_time_minutes?: number;

  // SEO
  seo_title?: string;
  seo_description?: string;

  // Sources/Citations
  sources: BlogSource[];

  // Medical disclaimer
  medical_disclaimer: string;

  // Authorship
  author_user_id?: string;

  metadata: EntityMetadata;
};

export type BlogPostPayload = {
  id?: string;
  title: string;
  slug: string;
  excerpt?: string;
  content_md: string;
  content_html?: string;
  content_text?: string;
  content_json?: Record<string, unknown>;
  cover_image_url?: string;
  status?: BlogPostStatus;
  visibility?: BlogPostVisibility;
  category_id?: string;
  health_issue_ids?: string[];
  symptom_ids?: string[];
  food_ids?: string[];
  product_ids?: string[];
  remedy_ids?: string[];
  tags?: string[];
  reading_time_minutes?: number;
  seo_title?: string;
  seo_description?: string;
  sources?: BlogSource[];
  medical_disclaimer?: string;
  author_user_id?: string;
};

// ============================================
// VIDEO
// ============================================

export type VideoStatus = "draft" | "published" | "archived";
export type VideoSourceType = "youtube" | "vimeo" | "self_hosted";

export type Video = {
  id: string;
  title: string;
  slug: string;
  description?: string;

  // Video source
  source_type: VideoSourceType;
  source_url: string;
  embed_url?: string;
  thumbnail_url?: string;
  duration_seconds?: number;

  // Transcript
  transcript_text?: string;

  // Status
  status: VideoStatus;

  // Linking to existing entities
  category_id?: string;
  health_issue_ids: string[];
  symptom_ids: string[];

  // Metadata
  tags: string[];

  // Sources/Citations
  sources: BlogSource[];

  // Medical disclaimer
  medical_disclaimer: string;

  // Authorship
  created_by_user_id?: string;

  metadata: EntityMetadata;
};

export type VideoPayload = {
  id?: string;
  title: string;
  slug: string;
  description?: string;
  source_type: VideoSourceType;
  source_url: string;
  embed_url?: string;
  thumbnail_url?: string;
  duration_seconds?: number;
  transcript_text?: string;
  status?: VideoStatus;
  category_id?: string;
  health_issue_ids?: string[];
  symptom_ids?: string[];
  tags?: string[];
  sources?: BlogSource[];
  medical_disclaimer?: string;
  created_by_user_id?: string;
};

// ============================================
// DOCTOR
// ============================================

export type DoctorStatus = "active" | "inactive";

export type Doctor = {
  id: string;
  full_name: string;
  display_name?: string;
  photo_url?: string;

  // Professional info
  credentials?: string;
  bio?: string;

  // Specializations
  specialty_category_ids: string[];
  health_issue_ids: string[];

  // Languages and location
  languages: string[];
  country?: string;
  city?: string;

  // Consultation settings
  consultation_modes: string[];
  consultation_fee_note?: string;
  booking_url?: string;

  // License information
  license_number?: string;
  license_region?: string;
  years_experience?: number;

  // Status and ordering
  status: DoctorStatus;
  is_featured: boolean;
  sort_order: number;

  // Timestamps
  created_at?: string;
  updated_at?: string;
};

export type DoctorPayload = {
  id?: string;
  full_name: string;
  display_name?: string;
  photo_url?: string;
  credentials?: string;
  bio?: string;
  specialty_category_ids?: string[];
  health_issue_ids?: string[];
  languages?: string[];
  country?: string;
  city?: string;
  consultation_modes?: string[];
  consultation_fee_note?: string;
  booking_url?: string;
  license_number?: string;
  license_region?: string;
  years_experience?: number;
  status?: DoctorStatus;
  is_featured?: boolean;
  sort_order?: number;
};

// ============================================
// CONSULTATION REQUEST
// ============================================

export type ConsultationStatus = "created" | "scheduled" | "cancelled" | "appeared" | "completed";
export type ContactMethod = "email" | "phone" | "whatsapp" | "none";

export type ConsultationRequest = {
  id: string;
  public_request_id: string;

  // Status
  status: ConsultationStatus;

  // Contact information (all nullable for anonymity)
  preferred_contact_method?: ContactMethod;
  name?: string;
  email?: string;
  phone?: string;

  // Scheduling
  timezone?: string;
  preferred_datetime?: string;

  // Request details
  notes?: string;

  // Linking to existing entities
  category_id?: string;
  health_issue_id?: string;
  symptom_ids: string[];
  doctor_id?: string;

  // Privacy consent
  consent_to_store_data: boolean;

  // Admin-only notes
  internal_notes?: string;

  // Timestamps
  created_at?: string;
  updated_at?: string;
};

export type ConsultationRequestPayload = {
  status?: ConsultationStatus;
  preferred_contact_method?: ContactMethod;
  name?: string;
  email?: string;
  phone?: string;
  timezone?: string;
  preferred_datetime?: string;
  notes?: string;
  category_id?: string;
  health_issue_id?: string;
  symptom_ids?: string[];
  doctor_id?: string;
  consent_to_store_data?: boolean;
  internal_notes?: string;
};

// ============================================
// RUNTIME CONFIG - FOLLOW-UP POLICY
// ============================================

export type FollowupPolicyConfig = {
  max_depth: number;
  target_word_limit: number;
  hard_word_limit: number;
  enable_clarifying_fallback: boolean;
  enable_repeat_escalation: boolean;
  enable_suggestions: boolean;
  updated_at?: string | null;
};

export type FollowupPolicyUpdatePayload = Partial<
  Omit<FollowupPolicyConfig, "updated_at">
>;
