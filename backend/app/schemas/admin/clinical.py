from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .common import QuestionType


class QuestionSignals(BaseModel):
    """Signals that influence scoring based on question answers."""

    model_config = ConfigDict(extra="forbid")

    red_flag_boost: float | None = Field(None, ge=0, le=1)
    severity_modifier: float | None = Field(None, ge=-1, le=1)
    confidence_factor: float | None = Field(None, ge=0, le=1)


class QuestionProductDecision(BaseModel):
    """Product decision emitted by a question branch."""

    model_config = ConfigDict(extra="forbid")

    product_id: str
    dosage: str | None = Field(None, description="Dosage override from this question branch")
    reason: str | None = Field(None, description="Why this product was selected from this branch")


class QuestionFlowDecision(BaseModel):
    """Branch actions for yes/no question outcomes."""

    model_config = ConfigDict(extra="forbid")

    products: list[QuestionProductDecision] = Field(default_factory=list)
    ask_next: bool | None = Field(
        None,
        description="UI/legacy continue flag. Use stop_questions=true to explicitly stop remaining questions.",
    )
    stop_questions: bool | None = Field(
        None,
        description="If true, stop asking further questions and continue to the next flow section",
    )
    next_question_id: str | None = Field(
        None,
        description="Optional explicit jump target question id (e.g., q3)",
    )

    @field_validator("next_question_id")
    @classmethod
    def validate_next_question_id(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return value
        if not re.match(r"^q[0-9a-z_]*$", value):
            raise ValueError(
                "next_question_id must start with 'q' followed by alphanumeric/underscore characters"
        )
        return value


QuestionAnswerLogicOperator = Literal[
    "equals",
    "contains",
    "greater_than",
    "greater_than_or_equal",
    "less_than",
    "less_than_or_equal",
    "between",
]


class QuestionAnswerLogicRule(BaseModel):
    """Conditional answer logic for non-yes/no questions."""

    model_config = ConfigDict(extra="forbid")

    id: str
    operator: QuestionAnswerLogicOperator = Field(
        ...,
        description="How the parsed answer should be compared to this rule",
    )
    value: str | None = Field(
        None,
        description="Primary comparison value (option text, keyword, or numeric threshold)",
    )
    value_to: str | None = Field(
        None,
        description="Secondary comparison value used by range rules such as 'between'",
    )
    decision: QuestionFlowDecision = Field(
        default_factory=QuestionFlowDecision,
        description="Actions to apply when this rule matches the answer",
    )

    @field_validator("id")
    @classmethod
    def validate_rule_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Rule id cannot be empty")
        return cleaned


class EmbeddedQuestion(BaseModel):
    """A question embedded within a symptom."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="Unique ID within the symptom, e.g., 'q1', 'q2'")
    text: str = Field(..., description="The question text")
    type: QuestionType = Field(..., description="Response type")
    options: list[str] = Field(default_factory=list, description="Options for choice types")
    help_text: str | None = Field(None, description="Clarifying text for the user")
    units: str | None = Field(None, description="Units for numeric/duration types")
    required: bool = Field(True, description="Whether the question is required")
    order: int | None = Field(None, ge=1, description="Display order")
    signals: QuestionSignals | None = Field(None, description="Scoring signals")
    on_yes: QuestionFlowDecision | None = Field(
        None,
        description="Branch actions to apply when user answers yes",
    )
    on_no: QuestionFlowDecision | None = Field(
        None,
        description="Branch actions to apply when user answers no",
    )
    answer_logic: list[QuestionAnswerLogicRule] = Field(
        default_factory=list,
        description="Conditional answer logic rules for non-yes/no question types",
    )

    @field_validator("id")
    @classmethod
    def validate_question_id(cls, value: str) -> str:
        if not value or not re.match(r"^q[0-9a-z_]*$", value):
            raise ValueError(
                "Question id must start with 'q' followed by alphanumeric/underscore characters"
            )
        return value


class IngredientDoc(BaseModel):
    """Per-ingredient documentation chunk for product-related content."""

    model_config = ConfigDict(extra="forbid")

    ingredient: str
    amount: str
    doc_html: str | None = None
    doc_text: str | None = None


class SymptomLinkInfo(BaseModel):
    """Link information for connecting entities to symptoms."""

    model_config = ConfigDict(extra="forbid")

    symptom_id: str
    priority: int | None = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: str | None = Field(None, description="Optional context for this link")
    doc_html: str | None = Field(None, description="Basic product/remedy-symptom documentation")
    doc_text: str | None = None
    dosage: str | None = Field(
        None,
        description="Dosage recommendation for this symptom context (products only)",
    )
    ingredient_docs: list[IngredientDoc] = Field(
        default_factory=list,
        description="Per-ingredient docs (products only)",
    )


class SymptomProductLinkInfo(BaseModel):
    """Link information for connecting symptoms to products."""

    model_config = ConfigDict(extra="forbid")

    product_id: str
    priority: int | None = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: str | None = Field(None, description="Optional context for this link")
    doc_html: str | None = Field(None, description="Symptom-specific product documentation")
    doc_text: str | None = None
    dosage: str | None = Field(None, description="Dosage recommendation for this symptom context")
    ingredient_docs: list[IngredientDoc] = Field(default_factory=list, description="Per-ingredient docs")


class SymptomRemedyLinkInfo(BaseModel):
    """Link information for connecting symptoms to remedies."""

    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    priority: int | None = Field(None, ge=1, description="Relevance ranking (1 = most relevant)")
    notes: str | None = Field(None, description="Optional context for this link")
    doc_html: str | None = Field(None, description="Symptom-specific remedy documentation")
    doc_text: str | None = None


class ProductIngredientDocs(BaseModel):
    """All ingredient docs for a single product within a disease-symptom link."""

    model_config = ConfigDict(extra="forbid")

    product_id: str
    ingredients: list[IngredientDoc] = Field(default_factory=list)
    dosage: str | None = Field(None, description="HI-symptom-context-specific dosage")


class SymptomRemedyDoc(BaseModel):
    """Documentation chunk for a remedy within a disease-symptom context."""

    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    doc_html: str | None = None
    doc_text: str | None = None


class BaselineProductDoc(BaseModel):
    """Documentation for a baseline product on a health issue."""

    model_config = ConfigDict(extra="forbid")

    product_id: str
    doc_html: str | None = None
    doc_text: str | None = None
    ingredient_chunks: list[IngredientDoc] = Field(default_factory=list)
    dosage: str | None = Field(None, description="HI-context-specific dosage")


class BaselineRemedyDoc(BaseModel):
    """Documentation for a baseline remedy on a health issue."""

    model_config = ConfigDict(extra="forbid")

    remedy_id: str
    doc_html: str | None = None
    doc_text: str | None = None


__all__ = [
    "BaselineProductDoc",
    "BaselineRemedyDoc",
    "EmbeddedQuestion",
    "IngredientDoc",
    "ProductIngredientDocs",
    "QuestionAnswerLogicRule",
    "QuestionFlowDecision",
    "QuestionProductDecision",
    "QuestionSignals",
    "SymptomLinkInfo",
    "SymptomProductLinkInfo",
    "SymptomRemedyDoc",
    "SymptomRemedyLinkInfo",
]
