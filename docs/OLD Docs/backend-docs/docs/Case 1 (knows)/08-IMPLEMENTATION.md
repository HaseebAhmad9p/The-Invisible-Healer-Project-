# Implementation - Case 1: User Knows Health Issue

## Implementation Steps

This is the step-by-step guide to implement Case 1.

---

## Step 1: Create New File Structure

```
backend/app/
├── api/v1/
│   └── chat.py              # Thin HTTP layer (modify)
├── services/
│   ├── __init__.py          # NEW
│   ├── chat_orchestrator.py # NEW - Main flow controller
│   ├── llm_service.py       # NEW - OpenAI integration
│   ├── health_matcher.py    # NEW - Find health issue
│   └── recommender.py       # NEW - Product recommendations
├── repositories/
│   ├── __init__.py          # NEW
│   ├── session_repo.py      # NEW - Session CRUD
│   └── health_repo.py       # NEW - Health data queries
└── models/
    ├── __init__.py          # NEW
    ├── session.py           # NEW - Session models
    └── health.py            # NEW - Health data models
```

---

## Step 2: Define Models

### Session Models

```python
# backend/app/models/session.py

from enum import Enum
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Any

class Phase(str, Enum):
    AWAITING_ISSUE = "awaiting_issue"
    CHECKING_SYMPTOM = "checking_symptom"
    ASKING_QUESTIONS = "asking_questions"
    COMPLETED = "completed"

class SymptomAnswer(BaseModel):
    confirmed: bool
    questions: dict[str, Any] = {}  # question_id -> parsed answer

class Session(BaseModel):
    session_id: str
    phase: Phase = Phase.AWAITING_ISSUE
    health_issue_id: Optional[str] = None
    symptoms_to_check: list[str] = []
    current_symptom_index: int = 0
    current_question_index: int = 0
    answers: dict[str, SymptomAnswer] = {}
    created_at: datetime = datetime.now()
    updated_at: datetime = datetime.now()
```

### Health Models

```python
# backend/app/models/health.py

from pydantic import BaseModel
from typing import Optional

class Question(BaseModel):
    id: str
    text: str
    type: str
    options: Optional[list[str]] = None
    units: Optional[str] = None
    order: int

class Symptom(BaseModel):
    id: str
    name: str
    overview: str
    questions: list[Question]
    weight: float = 0.5
    is_hallmark: bool = False

class HealthIssue(BaseModel):
    id: str
    name: str
    overview: str
    symptoms: list[Symptom] = []
    baseline_product_ids: list[str] = []
    baseline_remedy_ids: list[str] = []
    red_flag_ids: list[str] = []

class Product(BaseModel):
    id: str
    name: str
    recommended_dosage: Optional[str] = None
    warnings: list[str] = []
    linked_symptoms: list[dict] = []

class Remedy(BaseModel):
    id: str
    name: str
    instructions: str
    warnings: list[str] = []
```

---

## Step 3: Create Session Repository

```python
# backend/app/repositories/session_repo.py

from app.core.database import get_supabase_client
from app.models.session import Session, Phase, SymptomAnswer
import json

class SessionRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def get_or_create(self, session_id: str) -> Session:
        """Get existing session or create new one."""
        result = self.client.table("chat_sessions")\
            .select("*")\
            .eq("session_id", session_id)\
            .execute()

        if result.data:
            return self._from_db(result.data[0])
        return self._create(session_id)

    def _create(self, session_id: str) -> Session:
        """Create new session."""
        session = Session(session_id=session_id)

        self.client.table("chat_sessions").insert({
            "session_id": session_id,
            "phase": session.phase.value,
            "answers": "{}"
        }).execute()

        return session

    def save(self, session: Session) -> None:
        """Save session to database."""
        answers_json = {
            k: v.dict() for k, v in session.answers.items()
        }

        self.client.table("chat_sessions")\
            .update({
                "phase": session.phase.value,
                "health_issue_id": session.health_issue_id,
                "symptoms_to_check": session.symptoms_to_check,
                "current_symptom_index": session.current_symptom_index,
                "current_question_index": session.current_question_index,
                "answers": json.dumps(answers_json)
            })\
            .eq("session_id", session.session_id)\
            .execute()

    def _from_db(self, data: dict) -> Session:
        """Convert DB row to Session."""
        answers_raw = json.loads(data.get("answers", "{}"))
        answers = {
            k: SymptomAnswer(**v) for k, v in answers_raw.items()
        }

        return Session(
            session_id=data["session_id"],
            phase=Phase(data.get("phase", "awaiting_issue")),
            health_issue_id=data.get("health_issue_id"),
            symptoms_to_check=data.get("symptoms_to_check", []),
            current_symptom_index=data.get("current_symptom_index", 0),
            current_question_index=data.get("current_question_index", 0),
            answers=answers
        )
```

---

## Step 4: Create Health Repository

```python
# backend/app/repositories/health_repo.py

from app.core.database import get_supabase_client
from app.models.health import HealthIssue, Symptom, Question, Product, Remedy

class HealthRepository:
    def __init__(self):
        self.client = get_supabase_client()

    def find_health_issue(self, search_term: str) -> HealthIssue | None:
        """Find health issue by name or alias."""
        term = search_term.lower().strip()

        # Try exact match first
        result = self.client.table("health_issues")\
            .select("*")\
            .ilike("name", f"%{term}%")\
            .limit(1)\
            .execute()

        if result.data:
            return self._parse_health_issue(result.data[0])

        # Try alias match
        result = self.client.table("health_issues")\
            .select("*")\
            .execute()

        for row in result.data:
            aliases = row.get("aliases", [])
            for alias in aliases:
                if term in alias.lower():
                    return self._parse_health_issue(row)

        return None

    def get_health_issue_with_symptoms(self, health_issue_id: str) -> HealthIssue:
        """Get health issue with related symptoms."""
        # Get health issue
        hi_result = self.client.table("health_issues")\
            .select("*")\
            .eq("id", health_issue_id)\
            .single()\
            .execute()

        health_issue = self._parse_health_issue(hi_result.data)

        # Get related symptoms (ordered)
        ds_result = self.client.table("disease_symptoms")\
            .select("symptom_id, weight, is_hallmark, typical")\
            .eq("disease_id", health_issue_id)\
            .order("is_hallmark", desc=True)\
            .order("weight", desc=True)\
            .execute()

        symptom_ids = [r["symptom_id"] for r in ds_result.data]

        if symptom_ids:
            symptoms_result = self.client.table("symptoms")\
                .select("*")\
                .in_("id", symptom_ids)\
                .execute()

            symptoms_map = {s["id"]: s for s in symptoms_result.data}

            for ds in ds_result.data:
                if ds["symptom_id"] in symptoms_map:
                    symptom_data = symptoms_map[ds["symptom_id"]]
                    symptom = self._parse_symptom(symptom_data)
                    symptom.weight = ds["weight"]
                    symptom.is_hallmark = ds["is_hallmark"]
                    health_issue.symptoms.append(symptom)

        return health_issue

    def get_products(self, product_ids: list[str]) -> list[Product]:
        """Get products by IDs."""
        if not product_ids:
            return []

        result = self.client.table("products")\
            .select("*")\
            .in_("id", product_ids)\
            .execute()

        return [self._parse_product(p) for p in result.data]

    def get_products_for_symptom(self, symptom_id: str) -> list[Product]:
        """Get products linked to a symptom."""
        result = self.client.table("products")\
            .select("*")\
            .execute()

        products = []
        for p in result.data:
            linked = p.get("linked_symptoms", [])
            for link in linked:
                if link.get("symptom_id") == symptom_id:
                    products.append(self._parse_product(p))
                    break

        return products

    def get_remedies(self, remedy_ids: list[str]) -> list[Remedy]:
        """Get remedies by IDs."""
        if not remedy_ids:
            return []

        result = self.client.table("remedies")\
            .select("*")\
            .in_("id", remedy_ids)\
            .execute()

        return [self._parse_remedy(r) for r in result.data]

    def _parse_health_issue(self, data: dict) -> HealthIssue:
        return HealthIssue(
            id=data["id"],
            name=data["name"],
            overview=data.get("overview", ""),
            baseline_product_ids=data.get("baseline_product_ids", []),
            baseline_remedy_ids=data.get("baseline_remedy_ids", []),
            red_flag_ids=data.get("red_flag_ids", [])
        )

    def _parse_symptom(self, data: dict) -> Symptom:
        questions_raw = data.get("questions", [])
        questions = [
            Question(
                id=q["id"],
                text=q["text"],
                type=q["type"],
                options=q.get("options"),
                units=q.get("units"),
                order=q.get("order", 0)
            )
            for q in questions_raw
        ]
        questions.sort(key=lambda q: q.order)

        return Symptom(
            id=data["id"],
            name=data["name"],
            overview=data.get("overview", ""),
            questions=questions
        )

    def _parse_product(self, data: dict) -> Product:
        return Product(
            id=data["id"],
            name=data["name"],
            recommended_dosage=data.get("recommended_dosage"),
            warnings=data.get("warnings", []),
            linked_symptoms=data.get("linked_symptoms", [])
        )

    def _parse_remedy(self, data: dict) -> Remedy:
        return Remedy(
            id=data["id"],
            name=data["name"],
            instructions=data.get("instructions", ""),
            warnings=data.get("warnings", [])
        )
```

---

## Step 5: Create LLM Service

```python
# backend/app/services/llm_service.py

import openai
import json
from app.core.config import get_settings
from app.models.health import Question

settings = get_settings()
openai.api_key = settings.OPENAI_API_KEY

SYSTEM_PROMPT = """You are a friendly health assistant. Your job is to:
1. Ask questions naturally and conversationally
2. Keep responses short (1-3 sentences)
3. Never make up medical information
You are translating database content into natural conversation."""

class LLMService:
    def __init__(self):
        self.model = "gpt-4o-mini"

    def acknowledge_and_first_symptom(
        self,
        health_issue_name: str,
        symptom_name: str
    ) -> str:
        """Generate opening message with first symptom check."""
        prompt = f"""
User has: {health_issue_name}
Acknowledge briefly and ask if they have: {symptom_name}
Keep under 3 sentences.
"""
        return self._call(prompt)

    def ask_symptom_check(self, symptom_name: str) -> str:
        """Ask about a symptom."""
        prompt = f"Ask if user has {symptom_name}. One sentence."
        return self._call(prompt)

    def rephrase_question(
        self,
        symptom_name: str,
        question: Question
    ) -> str:
        """Rephrase a database question naturally."""
        options_text = f"Options: {question.options}" if question.options else ""
        prompt = f"""
Rephrase this question about {symptom_name}:
"{question.text}"
Type: {question.type}
{options_text}
Keep it natural, 1-2 sentences.
"""
        return self._call(prompt)

    def format_recommendations(
        self,
        health_issue_name: str,
        baseline_products: list,
        baseline_remedies: list,
        symptom_specific: list
    ) -> str:
        """Format final recommendations."""
        prompt = f"""
Format recommendations for {health_issue_name}:

BASELINE PRODUCTS:
{self._format_items(baseline_products)}

BASELINE REMEDIES:
{self._format_items(baseline_remedies)}

SYMPTOM-SPECIFIC:
{json.dumps(symptom_specific, indent=2)}

Format clearly with sections. Include warnings. End with doctor note.
"""
        return self._call(prompt, max_tokens=500)

    def extract_answer(
        self,
        question: Question,
        user_response: str
    ) -> dict:
        """Extract structured answer from natural response."""
        options_text = f"Options: {question.options}" if question.options else ""
        prompt = f"""
Extract answer as JSON only.
Question: {question.text}
Type: {question.type}
{options_text}
User said: {user_response}

Return JSON: {{"value": ...}}
For duration: {{"value": 3, "unit": "days"}}
"""
        response = self._call(prompt, temperature=0.1, max_tokens=100)

        try:
            return json.loads(response)
        except:
            return {"value": user_response, "parse_error": True}

    def _call(
        self,
        prompt: str,
        temperature: float = 0.3,
        max_tokens: int = 200
    ) -> str:
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    def _format_items(self, items: list) -> str:
        if not items:
            return "None"
        return "\n".join([f"- {item.name}" for item in items])
```

---

## Step 6: Create Chat Orchestrator

```python
# backend/app/services/chat_orchestrator.py

from app.models.session import Session, Phase, SymptomAnswer
from app.models.health import HealthIssue, Symptom
from app.repositories.session_repo import SessionRepository
from app.repositories.health_repo import HealthRepository
from app.services.llm_service import LLMService

class ChatOrchestrator:
    def __init__(self):
        self.session_repo = SessionRepository()
        self.health_repo = HealthRepository()
        self.llm = LLMService()

    def process(self, session_id: str, message: str) -> dict:
        """Main entry point."""
        session = self.session_repo.get_or_create(session_id)

        if session.phase == Phase.AWAITING_ISSUE:
            response = self._handle_health_issue(session, message)
        elif session.phase == Phase.CHECKING_SYMPTOM:
            response = self._handle_symptom_check(session, message)
        elif session.phase == Phase.ASKING_QUESTIONS:
            response = self._handle_question(session, message)
        else:
            response = {"message": "Session complete. Start a new conversation."}

        self.session_repo.save(session)
        return response

    def _handle_health_issue(self, session: Session, message: str) -> dict:
        """Handle initial health issue identification."""
        # Find health issue
        health_issue = self.health_repo.find_health_issue(message)

        if not health_issue:
            return {
                "message": "I couldn't find that condition. Could you describe it differently?"
            }

        # Load with symptoms
        health_issue = self.health_repo.get_health_issue_with_symptoms(health_issue.id)

        # Update session
        session.health_issue_id = health_issue.id
        session.symptoms_to_check = [s.id for s in health_issue.symptoms]
        session.current_symptom_index = 0
        session.phase = Phase.CHECKING_SYMPTOM

        # Generate response
        if health_issue.symptoms:
            first_symptom = health_issue.symptoms[0]
            message = self.llm.acknowledge_and_first_symptom(
                health_issue.name,
                first_symptom.name
            )
        else:
            message = f"I understand you have {health_issue.name}. Let me get you some recommendations."
            session.phase = Phase.COMPLETED

        return {"message": message}

    def _handle_symptom_check(self, session: Session, message: str) -> dict:
        """Handle yes/no response about symptom."""
        health_issue = self.health_repo.get_health_issue_with_symptoms(session.health_issue_id)
        current_symptom = health_issue.symptoms[session.current_symptom_index]

        # Parse yes/no
        has_symptom = self._parse_yes_no(message)

        # Record answer
        session.answers[current_symptom.id] = SymptomAnswer(confirmed=has_symptom)

        if has_symptom and current_symptom.questions:
            # Move to questions
            session.current_question_index = 0
            session.phase = Phase.ASKING_QUESTIONS

            first_question = current_symptom.questions[0]
            response_msg = self.llm.rephrase_question(current_symptom.name, first_question)
        else:
            # Move to next symptom
            return self._next_symptom(session, health_issue)

        return {"message": response_msg}

    def _handle_question(self, session: Session, message: str) -> dict:
        """Handle answer to a question."""
        health_issue = self.health_repo.get_health_issue_with_symptoms(session.health_issue_id)
        current_symptom = health_issue.symptoms[session.current_symptom_index]
        current_question = current_symptom.questions[session.current_question_index]

        # Parse answer
        parsed = self.llm.extract_answer(current_question, message)

        # Store answer
        session.answers[current_symptom.id].questions[current_question.id] = parsed

        # Next question or next symptom
        session.current_question_index += 1

        if session.current_question_index < len(current_symptom.questions):
            next_question = current_symptom.questions[session.current_question_index]
            response_msg = self.llm.rephrase_question(current_symptom.name, next_question)
            return {"message": response_msg}
        else:
            return self._next_symptom(session, health_issue)

    def _next_symptom(self, session: Session, health_issue: HealthIssue) -> dict:
        """Move to next symptom or generate recommendations."""
        session.current_symptom_index += 1
        session.current_question_index = 0

        if session.current_symptom_index < len(health_issue.symptoms):
            session.phase = Phase.CHECKING_SYMPTOM
            next_symptom = health_issue.symptoms[session.current_symptom_index]
            response_msg = self.llm.ask_symptom_check(next_symptom.name)
            return {"message": response_msg}
        else:
            return self._generate_recommendations(session, health_issue)

    def _generate_recommendations(self, session: Session, health_issue: HealthIssue) -> dict:
        """Generate final recommendations."""
        session.phase = Phase.COMPLETED

        # Get baseline
        baseline_products = self.health_repo.get_products(health_issue.baseline_product_ids)
        baseline_remedies = self.health_repo.get_remedies(health_issue.baseline_remedy_ids)

        # Get symptom-specific
        symptom_specific = []
        for symptom_id, answer in session.answers.items():
            if answer.confirmed:
                products = self.health_repo.get_products_for_symptom(symptom_id)
                symptom_specific.append({
                    "symptom": symptom_id,
                    "products": [p.name for p in products]
                })

        # Format with LLM
        response_msg = self.llm.format_recommendations(
            health_issue.name,
            baseline_products,
            baseline_remedies,
            symptom_specific
        )

        return {"message": response_msg}

    def _parse_yes_no(self, text: str) -> bool:
        text_lower = text.lower()
        no_words = ["no", "nope", "don't", "not", "haven't"]
        for word in no_words:
            if word in text_lower:
                return False
        return True
```

---

## Step 7: Update API Router

```python
# backend/app/api/v1/chat.py

from fastapi import APIRouter
from pydantic import BaseModel
from app.services.chat_orchestrator import ChatOrchestrator

router = APIRouter()
orchestrator = ChatOrchestrator()

class ChatRequest(BaseModel):
    session_id: str
    message: str

class ChatResponse(BaseModel):
    message: str

@router.post("/message", response_model=ChatResponse)
def send_message(request: ChatRequest):
    """Process chat message."""
    result = orchestrator.process(request.session_id, request.message)
    return ChatResponse(message=result["message"])
```

---

## Step 8: Update Database Schema

```sql
-- Add columns to chat_sessions if not exist
ALTER TABLE chat_sessions
ADD COLUMN IF NOT EXISTS phase TEXT DEFAULT 'awaiting_issue',
ADD COLUMN IF NOT EXISTS symptoms_to_check TEXT[] DEFAULT '{}',
ADD COLUMN IF NOT EXISTS current_symptom_index INTEGER DEFAULT 0,
ADD COLUMN IF NOT EXISTS current_question_index INTEGER DEFAULT 0;
```

---

## Step 9: Update Frontend Session ID

```typescript
// frontend/src/features/chat/utils/session.ts

export const getSessionId = (): string => {
    const key = 'tih_session_id';
    let id = sessionStorage.getItem(key);

    if (!id) {
        id = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        sessionStorage.setItem(key, id);
    }

    return id;
};
```

```typescript
// frontend/src/features/chat/api/chatApi.ts
import { getSessionId } from '../utils/session';

export const chatApi = {
    sendMessage: async (message: string) => {
        const response = await fetch('/api/v1/chat/message', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: getSessionId(),
                message
            })
        });
        return response.json();
    }
};
```

---

## Testing Checklist

- [ ] User says "I have a cold" → System finds health issue
- [ ] System asks about first symptom (Cough)
- [ ] User says "Yes" → System asks duration question
- [ ] User says "3 days" → System parses and asks next question
- [ ] All questions answered → System moves to next symptom
- [ ] All symptoms checked → System generates recommendations
- [ ] Recommendations include baseline + symptom-specific products
- [ ] Session persists across page refresh
- [ ] Different browsers get different sessions
