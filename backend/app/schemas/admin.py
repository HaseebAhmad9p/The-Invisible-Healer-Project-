from __future__ import annotations

from datetime import datetime
from typing import Any, List, Literal, Optional, Union
import re

from pydantic import BaseModel, ConfigDict, Field, RootModel, field_validator


# ============================================
# HELPER VALIDATORS
# ============================================

# URL pattern for safe URLs (http/https only, no javascript/data URIs)
URL_PATTERN = re.compile(r"^https?://[^\s<>\"']+$", re.IGNORECASE)


def validate_url(value: Optional[str], field_name: str = "URL") -> Optional[str]:
    """Validate that a URL is safe (http/https only)."""
    if value is None or value == "":
        return value
    if not URL_PATTERN.match(value):
        raise ValueError(f"{field_name} must be a valid http or https URL")
    # Block potentially dangerous URL patterns
    lower_value = value.lower()
    if "javascript:" in lower_value or "data:" in lower_value:
        raise ValueError(f"{field_name} contains unsafe content")
    return value


# ============================================
# LITERAL TYPES
# ============================================

HealthIssueStatus = Literal["draft", "published", "deprecated"]
SeverityClass = Literal["mild", "moderate", "severe", "critical"]
RedFlagUrgency = Literal["urgent", "emergency", "clinician_soon"]
FoodRelationshipType = Literal["include", "avoid"]
FoodSymptomRelationshipType = Literal["helps", "worsens"]
FoodCategoryStatus = Literal["active", "deprecated"]
QuestionType = Literal[
    "yes_no", "single_choice", "multi_choice",
    "scale_1_5", "scale_1_10", "duration", "numeric", "free_text"
]
Typicality = Literal["common", "less_common"]
RemedyActionType = Literal[
    "oral",
    "topical",
    "rest",
    "hydration",
    "diet",
    "exercise",
    "monitoring",
    "breathing",
    "other",
]

ID_PATTERN = re.compile(r"^[a-z0-9_]+$")


# ============================================
# METADATA
# ============================================

class Metadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = 1
    last_updated: datetime


class DeleteResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    references: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)


# ============================================
# EMBEDDED QUESTION TYPES (for Health-Issue Symptom Links)
# ============================================

class QuestionSignals(BaseModel):
    """Signals that influence scoring based on question answers"""
    model_config = ConfigDict(extra="forbid")

    red_flag_boost: Optional[float] = Field(None, ge=0, le=1)
    severity_modifier: Optional[float] = Field(None, ge=-1, le=1)
    confidence_factor: Optional[float] = Field(None, ge=0, le=1)


class QuestionProductDecision(BaseModel):
    """Product decision emitted by a question branch."""
    model_config = ConfigDict(extra="forbid")

    product_id: str
    dosage: Optional[str] = Field(None, description="Dosage override from this question branch")
    reason: Optional[str] = Field(None, description="Why this product was selected from this branch")


class QuestionFlowDecision(BaseModel):
    """Branch actions for yes/no question outcomes."""
    model_config = ConfigDict(extra="forbid")

    products: List[QuestionProductDecision] = Field(default_factory=list)
    ask_next: Optional[bool] = Field(
        None,
        description="Whether to continue asking subsequent questions for this symptom",
    )
    stop_questions: Optional[bool] = Field(
        None,
        description="If true, stop asking further questions for this symptom",
    )
    next_question_id: Optional[str] = Field(
        None,
        description="Optional explicit jump target question id (e.g., q3)",
    )

    @field_validator("next_question_id")
    @classmethod
    def validate_next_question_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return value
        if not re.match(r"^q[0-9a-z_]*$", value):
            raise ValueError("next_question_id must start with 'q' followed by alphanumeric/underscore characters")
        return value


class EmbeddedQuestion(BaseModel):
    """A question embedded within a symptom"""
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="Unique ID within the symptom, e.g., 'q1', 'q2'")
    text: str = Field(..., description="The question text")
    type: QuestionType = Field(..., description="Response type")
    options: List[str] = Field(default_factory=list, description="Options for choice types")
    help_text: Optional[str] = Field(None, description="Clarifying text for the user")
    units: Optional[str] = Field(None, description="Units for numeric/duration types")
    required: bool = Field(True, description="Whether the question is required")
    order: Optional[int] = Field(None, ge=1, description="Display order")
    signals: Optional[QuestionSignals] = Field(None, description="Scoring signals")
    on_yes: Optional[QuestionFlowDecision] = Field(
        None,
        description="Branch actions to apply when user answers yes",
    )
    on_no: Optional[QuestionFlowDecision] = Field(
        None,
        description="Branch actions to apply when user answers no",
    )

    @field_validator("id")
    @classmethod
    def validate_question_id(cls, value: str) -> str:
        if not value or not re.match(r"^q[0-9a-z_]*$", value):
            raise ValueError("Question id must start with 'q' followed by alphanumeric/underscore characters")
        return value


# ============================================
# SYMPTOM LINK INFO (used by Product/Remedy/RedFlag)
# ============================================

class SymptomLinkInfo(BaseModel):
    """Link information for connecting entities to symptoms"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    priority: Optional[int] = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: Optional[str] = Field(None, description="Optional context for this link")
    doc_html: Optional[str] = Field(None, description="Basic product/remedy-symptom documentation")
    doc_text: Optional[str] = None
    dosage: Optional[str] = Field(None, description="Dosage recommendation for this symptom context (products only)")
    ingredient_docs: List["IngredientDoc"] = Field(default_factory=list, description="Per-ingredient docs (products only)")


class SymptomProductLinkInfo(BaseModel):
    """Link information for connecting symptoms to products"""
    model_config = ConfigDict(extra="forbid")

    product_id: str
    priority: Optional[int] = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: Optional[str] = Field(None, description="Optional context for this link")
    doc_html: Optional[str] = Field(None, description="Symptom-specific product documentation")
    doc_text: Optional[str] = None
    dosage: Optional[str] = Field(None, description="Dosage recommendation for this symptom context")
    ingredient_docs: List["IngredientDoc"] = Field(default_factory=list, description="Per-ingredient docs")


class SymptomRemedyLinkInfo(BaseModel):
    """Link information for connecting symptoms to remedies"""
    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    priority: Optional[int] = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: Optional[str] = Field(None, description="Optional context for this link")
    doc_html: Optional[str] = Field(None, description="Symptom-specific remedy documentation")
    doc_text: Optional[str] = None


# ============================================
# DISEASE-SYMPTOM LINKS
# ============================================

class IngredientDoc(BaseModel):
    """Per-ingredient documentation chunk for a product within a disease-symptom context."""
    model_config = ConfigDict(extra="forbid")

    ingredient: str
    amount: str
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class ProductIngredientDocs(BaseModel):
    """All ingredient docs for a single product within a disease-symptom link."""
    model_config = ConfigDict(extra="forbid")

    product_id: str
    ingredients: List[IngredientDoc] = Field(default_factory=list)
    dosage: Optional[str] = Field(None, description="HI-symptom-context-specific dosage")


class SymptomRemedyDoc(BaseModel):
    """Documentation chunk for a remedy within a disease-symptom context."""
    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class BaselineProductDoc(BaseModel):
    """Documentation for a baseline product on a health issue, with optional per-ingredient chunks."""
    model_config = ConfigDict(extra="forbid")

    product_id: str
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None
    ingredient_chunks: List[IngredientDoc] = Field(default_factory=list)
    dosage: Optional[str] = Field(None, description="HI-context-specific dosage")


class BaselineRemedyDoc(BaseModel):
    """Documentation for a baseline remedy on a health issue."""
    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class DiseaseSymptomLinkInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    weight: float = Field(ge=0, le=1)
    is_hallmark: bool = False
    typical: Typicality
    questions: List[EmbeddedQuestion] = Field(default_factory=list)
    doc_hi_sym_html: Optional[str] = None
    doc_hi_sym_text: Optional[str] = None
    doc_ingredient_chunks: List[ProductIngredientDocs] = Field(default_factory=list)
    doc_remedy_chunks: List[SymptomRemedyDoc] = Field(default_factory=list)

    @field_validator("questions")
    @classmethod
    def validate_unique_question_ids(cls, questions: List[EmbeddedQuestion]) -> List[EmbeddedQuestion]:
        ids = [q.id for q in questions]
        if len(ids) != len(set(ids)):
            raise ValueError("Question IDs must be unique within a health-issue symptom link")
        return questions


class DiseaseSymptomLink(DiseaseSymptomLinkInput):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None  # UUID from database
    disease_id: str
    created_at: Optional[datetime] = None  # Timestamp from database


# ============================================
# FOOD CATEGORY (moved up so it's defined before Symptom/HealthIssue)
# ============================================

class FoodCategoryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    name: str
    description: Optional[str] = None
    icon: Optional[str] = None
    display_order: int = 0
    status: FoodCategoryStatus = "active"

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("fcat_"):
            raise ValueError("id must start with 'fcat_'")
        suffix = value.removeprefix("fcat_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class FoodCategory(FoodCategoryPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


# ============================================
# FOOD (including link classes, moved up)
# ============================================

class NutritionalContext(BaseModel):
    """Flexible nutritional properties for foods"""
    model_config = ConfigDict(extra="allow")  # Allow extra fields for flexibility

    high_sugar: Optional[bool] = None
    low_sugar: Optional[bool] = None
    inflammatory: Optional[bool] = None
    anti_inflammatory: Optional[bool] = None
    cooling: Optional[bool] = None
    heating: Optional[bool] = None
    high_fiber: Optional[bool] = None
    high_protein: Optional[bool] = None
    low_carb: Optional[bool] = None
    antioxidant_rich: Optional[bool] = None
    probiotic: Optional[bool] = None
    prebiotic: Optional[bool] = None
    hydrating: Optional[bool] = None
    diuretic: Optional[bool] = None
    acidic: Optional[bool] = None
    alkaline: Optional[bool] = None


class HealthIssueFoodLinkInput(BaseModel):
    """Input for linking foods to health issues"""
    model_config = ConfigDict(extra="forbid")

    food_id: str
    relationship_type: FoodRelationshipType
    priority: int = Field(default=5, ge=1, le=10)
    reason: Optional[str] = None
    notes: Optional[str] = None
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class HealthIssueFoodLink(HealthIssueFoodLinkInput):
    """Full link object with database fields"""
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    health_issue_id: str
    created_at: Optional[datetime] = None


class FoodSymptomLinkInput(BaseModel):
    """Input for linking foods to symptoms"""
    model_config = ConfigDict(extra="ignore")  # <-- changed from "forbid" to "ignore"

    food_id: str
    relationship_type: FoodRelationshipType
    priority: int = Field(default=5, ge=1, le=10)
    reason: Optional[str] = None
    notes: Optional[str] = None
    doc_html: Optional[str] = None
    doc_text: Optional[str] = None


class FoodSymptomLink(FoodSymptomLinkInput):
    """Full link object with database fields"""
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    symptom_id: str
    created_at: Optional[datetime] = None


class FoodPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: Optional[str] = None
    name: str
    category_id: Optional[str] = None
    overview: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    benefits: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    nutritional_context: NutritionalContext = Field(default_factory=NutritionalContext)
    preparation_tips: Optional[str] = None
    serving_suggestions: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    aliases: List[str] = Field(default_factory=list)
    image_url: Optional[str] = None
    status: HealthIssueStatus = "draft"
    linked_symptoms: List[FoodSymptomLinkInput] = Field(default_factory=list, description="Symptoms this food affects")

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("food_"):
            raise ValueError("id must start with 'food_'")
        suffix = value.removeprefix("food_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Food(FoodPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata
    linked_symptoms: List[FoodSymptomLink] = Field(default_factory=list)


# ============================================
# HEALTH ISSUE
# ============================================
<<<<<<< HEAD

# ============================================
# HEALTH ISSUE
# ============================================
=======
>>>>>>> b6b8999adaad6b6c5830b658e64f125a618992d4
class HealthIssuePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    name: str
    category_id: str
    category_doc_html: Optional[str] = None
    category_doc_text: Optional[str] = None
    why_do_i_have_html: Optional[str] = None
    why_do_i_have_text: Optional[str] = None
    overview: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    aliases: List[str] = Field(default_factory=list)
    severity_class: Optional[SeverityClass] = None
    red_flag_ids: List[str] = Field(default_factory=list)
    baseline_product_ids: List[str] = Field(default_factory=list)
    baseline_remedy_ids: List[str] = Field(default_factory=list)
    baseline_product_docs: List[BaselineProductDoc] = Field(default_factory=list)
    baseline_remedy_docs: List[BaselineRemedyDoc] = Field(default_factory=list)
    status: HealthIssueStatus = "draft"

    related_symptoms: List[DiseaseSymptomLinkInput] = Field(default_factory=list)
    questions: List[EmbeddedQuestion] = Field(default_factory=list)
    foods_to_include: List["HealthIssueFoodLinkInput"] = Field(default_factory=list)
    foods_to_avoid: List["HealthIssueFoodLinkInput"] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("dis_"):
            raise ValueError("id must start with 'dis_'")
        suffix = value.removeprefix("dis_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value
    

class HealthIssue(HealthIssuePayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata
    related_symptoms: List[DiseaseSymptomLink] = Field(default_factory=list)
    foods_to_include: List["HealthIssueFoodLink"] = Field(default_factory=list)
    foods_to_avoid: List["HealthIssueFoodLink"] = Field(default_factory=list)

# ============================================
# CATEGORY
# ============================================

class Category(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    name: str
    parent_category_id: Optional[str] = None


# ============================================
# SYMPTOM
# ============================================

class SymptomPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore extra fields

    id: Optional[str] = None
    name: str
    overview: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    category_id: str
    patient_phrases: List[str] = Field(default_factory=list)
    synonyms: List[str] = Field(default_factory=list)
    baseline_priority: Optional[int] = None
    linked_products: List[SymptomProductLinkInfo] = Field(default_factory=list)
    linked_remedies: List[SymptomRemedyLinkInfo] = Field(default_factory=list)
    foods_to_include: List[FoodSymptomLinkInput] = Field(default_factory=list)
    foods_to_avoid: List[FoodSymptomLinkInput] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("sym_"):
            raise ValueError("id must start with 'sym_'")
        suffix = value.removeprefix("sym_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Symptom(SymptomPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata
    foods_to_include: List[FoodSymptomLink] = Field(default_factory=list)
    foods_to_avoid: List[FoodSymptomLink] = Field(default_factory=list)


# ============================================
# PRODUCT
# ============================================

class ProductFormulationItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ingredient: str
    amount: str


class ProductFlags(BaseModel):
    model_config = ConfigDict(extra="forbid")

    educational_only: bool = False
    rx_reference: bool = False


class ProductPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")  # Ignore extra fields like _priority, _notes

    id: Optional[str] = None
    name: str
    category_id: str
    brand: Optional[str] = None
    npn: Optional[str] = None
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    image_urls: List[str] = Field(default_factory=list)
    formulation: List[ProductFormulationItem] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommended_dosage: Optional[str] = None
    duration_of_use: Optional[str] = None
    directions: Optional[str] = None
    flags: ProductFlags = Field(default_factory=ProductFlags)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("prod_"):
            raise ValueError("id must start with 'prod_'")
        suffix = value.removeprefix("prod_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Product(ProductPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata


# ============================================
# REMEDY
# ============================================

class RemedyPayload(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: Optional[str] = None
    name: str
    category_id: str
    action_type: RemedyActionType
    instructions: str
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    dosage_amount: Optional[str] = None
    duration: Optional[str] = None
    warnings: List[str] = Field(default_factory=list)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("rem_"):
            raise ValueError("id must start with 'rem_'")
        suffix = value.removeprefix("rem_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class Remedy(RemedyPayload):
    model_config = ConfigDict(extra="ignore")

    id: str
    metadata: Metadata


# ============================================
# RED FLAG (with linked_symptoms)
# ============================================

class RedFlagTrigger(BaseModel):
    """Conditions that trigger a red flag"""
    model_config = ConfigDict(extra="forbid")

    question_path: Optional[str] = Field(None, description="Path to question, e.g., 'sym_headache.q2'")
    expected_value: Optional[Union[str, bool]] = None
    condition: Optional[Literal["equals", "contains", "greater_than"]] = None


class RedFlagPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    name: str
    category_id: str
    urgency: RedFlagUrgency
    message: str
    triggers: List[RedFlagTrigger] = Field(default_factory=list)
    linked_symptoms: List[SymptomLinkInfo] = Field(default_factory=list, description="Symptoms this red flag is linked to")

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("rf_"):
            raise ValueError("id must start with 'rf_'")
        suffix = value.removeprefix("rf_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value


class RedFlag(RedFlagPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


# ============================================
# LEGACY LINK TYPES (kept for migration compatibility)
# ============================================

class SymptomQuestionLink(BaseModel):
    """DEPRECATED: Questions are now modeled on health-issue symptom links"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    question_id: str
    priority: int = Field(ge=1)


class SymptomRedFlagLink(BaseModel):
    """DEPRECATED: legacy symptom-red flag link table"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    red_flag_id: str


class SymptomRemedyLink(BaseModel):
    """DEPRECATED: legacy symptom-remedy link table"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    remedy_id: str
    priority: int = Field(ge=1)


class SymptomProductLink(BaseModel):
    """DEPRECATED: legacy symptom-product link table"""
    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    product_id: str
    priority: int = Field(ge=1)


class Links(RootModel[List[dict]]):
    root: List[dict] = Field(default_factory=list)


# ============================================
# BLOG POST
# ============================================

BlogPostStatus = Literal["draft", "published", "archived"]
BlogPostVisibility = Literal["public", "unlisted"]


class BlogSource(BaseModel):
    """Citation/source for blog content"""
    model_config = ConfigDict(extra="forbid")

    title: str
    publisher: Optional[str] = None
    url: Optional[str] = None
    date: Optional[str] = None


class BlogPostPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    title: str
    slug: str
    excerpt: Optional[str] = None
    content_md: str = ""
    content_html: Optional[str] = None
    content_text: Optional[str] = None
    content_json: Optional[dict[str, Any]] = None
    cover_image_url: Optional[str] = None
    status: BlogPostStatus = "draft"
    visibility: BlogPostVisibility = "public"

    # Linking to existing entities
    category_id: Optional[str] = None
    health_issue_ids: List[str] = Field(default_factory=list)
    symptom_ids: List[str] = Field(default_factory=list)
    food_ids: List[str] = Field(default_factory=list)
    product_ids: List[str] = Field(default_factory=list)
    remedy_ids: List[str] = Field(default_factory=list)

    # Metadata
    tags: List[str] = Field(default_factory=list)
    reading_time_minutes: Optional[int] = None

    # SEO
    seo_title: Optional[str] = None
    seo_description: Optional[str] = None

    # Sources/Citations
    sources: List[BlogSource] = Field(default_factory=list)

    # Required medical disclaimer
    medical_disclaimer: str = Field(
        default="This content is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition."
    )

    # Authorship
    author_user_id: Optional[str] = None

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("blog_"):
            raise ValueError("id must start with 'blog_'")
        suffix = value.removeprefix("blog_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if not value:
            raise ValueError("slug is required")
        if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", value):
            raise ValueError("slug must be lowercase with hyphens only (e.g., 'my-blog-post')")
        return value

    @field_validator("cover_image_url")
    @classmethod
    def validate_cover_url(cls, value: Optional[str]) -> Optional[str]:
        return validate_url(value, "cover_image_url")


class BlogPost(BlogPostPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


# ============================================
# VIDEO
# ============================================

VideoStatus = Literal["draft", "published", "archived"]
VideoSourceType = Literal["youtube", "vimeo", "self_hosted"]


class VideoPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    title: str
    slug: str
    description: Optional[str] = None

    # Video source
    source_type: VideoSourceType
    source_url: str
    embed_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    duration_seconds: Optional[int] = None

    # Transcript
    transcript_text: Optional[str] = None

    # Status
    status: VideoStatus = "draft"

    # Linking to existing entities
    category_id: Optional[str] = None
    health_issue_ids: List[str] = Field(default_factory=list)
    symptom_ids: List[str] = Field(default_factory=list)

    # Metadata
    tags: List[str] = Field(default_factory=list)

    # Sources/Citations
    sources: List[BlogSource] = Field(default_factory=list)

    # Required medical disclaimer
    medical_disclaimer: str = Field(
        default="This video is for educational purposes only and is not a substitute for professional medical advice, diagnosis, or treatment. Always seek the advice of your physician or other qualified health provider with any questions you may have regarding a medical condition."
    )

    # Authorship
    created_by_user_id: Optional[str] = None

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("vid_"):
            raise ValueError("id must start with 'vid_'")
        suffix = value.removeprefix("vid_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        if not value:
            raise ValueError("slug is required")
        if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", value):
            raise ValueError("slug must be lowercase with hyphens only (e.g., 'my-video-slug')")
        return value

    @field_validator("source_url", "embed_url", "thumbnail_url")
    @classmethod
    def validate_video_urls(cls, value: Optional[str]) -> Optional[str]:
        return validate_url(value, "URL")


class Video(VideoPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    metadata: Metadata


# ============================================
# DOCTOR
# ============================================

DoctorStatus = Literal["active", "inactive"]


class DoctorPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: Optional[str] = None
    full_name: str
    display_name: Optional[str] = None
    photo_url: Optional[str] = None

    # Professional info
    credentials: Optional[str] = None
    bio: Optional[str] = None

    # Specializations
    specialty_category_ids: List[str] = Field(default_factory=list)
    health_issue_ids: List[str] = Field(default_factory=list)

    # Languages and location
    languages: List[str] = Field(default_factory=list)
    country: Optional[str] = None
    city: Optional[str] = None

    # Consultation settings
    consultation_modes: List[str] = Field(default_factory=list)  # e.g., ['online', 'in_person']
    consultation_fee_note: Optional[str] = None
    booking_url: Optional[str] = None

    # License information
    license_number: Optional[str] = None
    license_region: Optional[str] = None
    years_experience: Optional[int] = None

    # Status and ordering
    status: DoctorStatus = "active"
    is_featured: bool = False
    sort_order: int = 0

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not value.startswith("doc_"):
            raise ValueError("id must start with 'doc_'")
        suffix = value.removeprefix("doc_")
        if not suffix or not ID_PATTERN.match(suffix):
            raise ValueError("id must be lowercase and contain only letters, numbers, and underscores")
        return value

    @field_validator("photo_url", "booking_url")
    @classmethod
    def validate_doctor_urls(cls, value: Optional[str]) -> Optional[str]:
        return validate_url(value, "URL")


class Doctor(DoctorPayload):
    model_config = ConfigDict(extra="forbid")

    id: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============================================
# CONSULTATION REQUEST
# ============================================

ConsultationStatus = Literal["created", "scheduled", "cancelled", "appeared", "completed"]
ContactMethod = Literal["email", "phone", "whatsapp", "none"]


class ConsultationRequestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Status
    status: ConsultationStatus = "created"

    # Contact information (all nullable for anonymity)
    preferred_contact_method: Optional[ContactMethod] = None
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

    # Scheduling
    timezone: Optional[str] = None
    preferred_datetime: Optional[datetime] = None

    # Request details
    notes: Optional[str] = None

    # Linking to existing entities
    category_id: Optional[str] = None
    health_issue_id: Optional[str] = None
    symptom_ids: List[str] = Field(default_factory=list)
    doctor_id: Optional[str] = None

    # Privacy consent
    consent_to_store_data: bool = False

    # Admin-only notes
    internal_notes: Optional[str] = None

    @field_validator("status", mode="before")
    @classmethod
    def normalize_consultation_status(cls, value: Optional[str]) -> str:
        """Normalize legacy statuses to the consultation workflow statuses."""
        if value is None:
            return "created"
        normalized = str(value).strip().lower()
        legacy_map = {
            "new": "created",
            "triaged": "scheduled",
            "closed": "completed",
            "spam": "cancelled",
        }
        mapped = legacy_map.get(normalized, normalized)
        allowed = {"created", "scheduled", "cancelled", "appeared", "completed"}
        if mapped not in allowed:
            raise ValueError("status must be one of: created, scheduled, cancelled, appeared, completed")
        return mapped


class ConsultationRequest(ConsultationRequestPayload):
    model_config = ConfigDict(extra="forbid")

    id: str  # UUID
    public_request_id: str  # Human-friendly ID like CONS-8F2K9Q
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============================================
# ANONYMOUS SUBMISSION (Optional)
# ============================================

AnonymousSubmissionType = Literal["story", "feedback", "correction"]
AnonymousSubmissionStatus = Literal["new", "reviewed", "approved", "rejected"]


class AnonymousSubmissionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: AnonymousSubmissionType
    content: str

    # Optional linking
    related_health_issue_ids: List[str] = Field(default_factory=list)
    related_symptom_ids: List[str] = Field(default_factory=list)

    # Optional contact
    contact_email: Optional[str] = None

    # Consent
    consent: bool = False

    # Status
    status: AnonymousSubmissionStatus = "new"

    # Admin notes
    admin_notes: Optional[str] = None


class AnonymousSubmission(AnonymousSubmissionPayload):
    model_config = ConfigDict(extra="forbid")

    id: str  # UUID
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


# ============================================
# FOLLOW-UP (post recommendation) RESPONSE MODEL
# ============================================


FollowUpAction = Literal["reply", "restart_flow", "reset"]

class FollowUpResult(BaseModel):
    """
    Used by follow-up handler after recommendations.
    - reply: send bot_response as normal
    - restart_flow: treat message as a new symptom input (go back to initial flow)
    - reset: clear session and start fresh (optional)
    """
    model_config = ConfigDict(extra="forbid")

    action: FollowUpAction = "reply"
    bot_response: Optional[str] = None
    followup_suggestions: List[str] = Field(default_factory=list)


class FollowupPolicyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_depth: int = Field(18, ge=1, le=50)
    target_word_limit: int = Field(300, ge=120, le=350)
    hard_word_limit: int = Field(350, ge=120, le=350)
    enable_clarifying_fallback: bool = True
    enable_repeat_escalation: bool = True
    enable_suggestions: bool = True
    updated_at: Optional[datetime] = None


class FollowupPolicyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_depth: Optional[int] = Field(None, ge=1, le=50)
    target_word_limit: Optional[int] = Field(None, ge=120, le=350)
    hard_word_limit: Optional[int] = Field(None, ge=120, le=350)
    enable_clarifying_fallback: Optional[bool] = None
    enable_repeat_escalation: Optional[bool] = None
    enable_suggestions: Optional[bool] = None