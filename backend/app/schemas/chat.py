from pydantic import BaseModel, Field
from typing import Annotated, Any, List, Literal, Optional, Union
from datetime import datetime
from .questionnaire import Question


class ChatRequest(BaseModel):
    session_id: str
    message: str
    case: Optional[Literal[1]] = None  # case_1 only
    action: Optional[Literal["start_guided_care"]] = None


class ChatTurn(BaseModel):
    count: int = 0
    role: Literal["user", "assistant", "system"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class ChatResponse(BaseModel):
    session_id: str
    turns: List[ChatTurn]
    triage_completed: bool = False


class ChatNormalResponse(BaseModel):
    mode: Literal["normal"]
    message: str
    followup_suggestions: Optional[List[str]] = None
    citations: Optional[List[dict[str, Any]]] = None
    actions: Optional[List[dict[str, str]]] = None


class ChatDoneResponse(BaseModel):
    mode: Literal["done"]
    message: str


class ChatQuestionnaireResponse(BaseModel):
    mode: Literal["questionnaire"]
    disease_id: int
    step: int
    total: int
    progress: float
    question: Question


ChatApiResponse = Annotated[
    Union[ChatNormalResponse, ChatDoneResponse, ChatQuestionnaireResponse],
    Field(discriminator="mode"),
]


class IngredientDocPreview(BaseModel):
    """Per-ingredient documentation for prescription preview."""
    ingredient: str
    amount: Optional[str] = None
    doc: Optional[str] = None


class PrescriptionPreviewProduct(BaseModel):
    id: str
    name: str
    image_url: Optional[str] = None
    dosage: Optional[str] = None
    directions: Optional[str] = None
    short_reason: Optional[str] = None
    target_symptoms: List[str] = Field(default_factory=list)
    library_path: Optional[str] = None
    # Rich documentation fields
    relationship_doc: Optional[str] = None  # HI→Symptom→Product documentation
    ingredient_docs: List[IngredientDocPreview] = Field(default_factory=list)


class PrescriptionPreviewRemedy(BaseModel):
    id: str
    name: str
    usage: Optional[str] = None
    short_reason: Optional[str] = None
    target_symptoms: List[str] = Field(default_factory=list)
    library_path: Optional[str] = None
    # Rich documentation fields
    relationship_doc: Optional[str] = None  # HI→Symptom→Remedy documentation


class PrescriptionPreviewFood(BaseModel):
    """
    Food item shown in prescription preview (HealthIssue ↔ Food only).
    """
    id: str
    name: str
    image_url: Optional[str] = None
    priority: Optional[int] = None  # 1..10 from HealthIssueFoodLinkInput
    short_reason: Optional[str] = None  # quick display (use link.reason)
    notes: Optional[str] = None          # optional extra context (use link.notes)
    library_path: Optional[str] = None   # if you store internal path/slug
    # Rich documentation fields
    relationship_doc: Optional[str] = None  # use link.doc_text (or sanitized doc_html)


class PrescriptionPreviewDoctor(BaseModel):
    """Doctor recommendation shown after prescription generation."""
    id: str
    name: str
    photo_url: Optional[str] = None
    department: Optional[str] = None
    intro: Optional[str] = None
    booking_url: Optional[str] = None
    library_path: Optional[str] = None


# ----------------------------------------------------------------------
# Separate prescription preview responses for each flow
# ----------------------------------------------------------------------

class HealthIssuePrescriptionResponse(BaseModel):
    """Prescription preview for health‑issue flow (case_1_track = health_issue / derived)."""
    flow: Literal["health_issue"] = "health_issue"
    session_id: str
    ready: bool = False
    review_required: bool = False
    condition_id: Optional[str] = None
    condition_name: Optional[str] = None
    condition_overview: Optional[str] = None
    condition_image_url: Optional[str] = None
    condition_video_url: Optional[str] = None
    condition_video_title: Optional[str] = None
    severity: Optional[str] = None
    symptoms: List[str] = Field(default_factory=list)
    red_flags: List[str] = Field(default_factory=list)
    products: List[PrescriptionPreviewProduct] = Field(default_factory=list)
    remedies: List[PrescriptionPreviewRemedy] = Field(default_factory=list)
    # Foods linked with Health Issue (NOT symptom-food)
    foods_to_include: List[PrescriptionPreviewFood] = Field(default_factory=list)
    foods_to_avoid: List[PrescriptionPreviewFood] = Field(default_factory=list)
    recommended_doctor: Optional[PrescriptionPreviewDoctor] = None
    recommendation_text: Optional[str] = None
    prescription_text: Optional[str] = None  # Formatted prescription for printing/display
    notice: Optional[str] = None


class SymptomPrescriptionResponse(BaseModel):
    """Prescription preview for symptom flow (case_1_track = symptom)."""
    flow: Literal["symptom"] = "symptom"
    session_id: str
    ready: bool = False
    review_required: bool = False
    symptom_id: Optional[str] = None
    symptom_name: Optional[str] = None
    symptom_overview: Optional[str] = None
    products: List[PrescriptionPreviewProduct] = Field(default_factory=list)
    remedies: List[PrescriptionPreviewRemedy] = Field(default_factory=list)
    # Symptom-specific foods
    foods_to_include: List[PrescriptionPreviewFood] = Field(default_factory=list)
    foods_to_avoid: List[PrescriptionPreviewFood] = Field(default_factory=list)
    recommended_doctor: Optional[PrescriptionPreviewDoctor] = None
    recommendation_text: Optional[str] = None
    prescription_text: Optional[str] = None
    notice: Optional[str] = None


# Discriminated union for the endpoint
PrescriptionPreviewResponse = Annotated[
    Union[HealthIssuePrescriptionResponse, SymptomPrescriptionResponse],
    Field(discriminator="flow")
]
