from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, model_validator

QuestionType = Literal["yes_no", "single_choice", "number", "text"]


class Question(BaseModel):
    qid: str
    text: str
    type: QuestionType
    options: Optional[List[str]] = None
    min: Optional[float] = None
    max: Optional[float] = None

    @model_validator(mode="after")
    def validate_by_type(self) -> "Question":
        if self.type == "single_choice":
            if not self.options:
                raise ValueError("single_choice questions require options")
        if self.type == "number":
            if self.min is None or self.max is None:
                raise ValueError("number questions require min and max")
        return self


class Questionnaire(BaseModel):
    disease_id: int
    disease: str
    version: int
    questions: List[Question]

    @model_validator(mode="after")
    def validate_questions(self) -> "Questionnaire":
        if len(self.questions) != 10:
            raise ValueError("questionnaires must contain exactly 10 questions")
        qids = [question.qid for question in self.questions]
        if len(set(qids)) != len(qids):
            raise ValueError("questionnaire qid values must be unique")
        return self
