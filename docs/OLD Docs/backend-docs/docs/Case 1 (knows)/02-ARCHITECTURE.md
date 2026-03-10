# Architecture - Case 1: User Knows Health Issue

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              FRONTEND (React)                               │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  Chat UI  │  Message Input  │  Response Display  │  Loading States  │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │ POST /api/v1/chat/message
                                      │ { session_id, message }
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              BACKEND (FastAPI)                              │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                         CHAT ORCHESTRATOR                            │    │
│  │                                                                      │    │
│  │  Manages conversation state and routes to appropriate handler        │    │
│  │                                                                      │    │
│  │  States for Case 1:                                                  │    │
│  │  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐   │    │
│  │  │ AWAITING_ISSUE   │→ │ CHECKING_SYMPTOM │→ │ ASKING_QUESTIONS │   │    │
│  │  └──────────────────┘  └──────────────────┘  └────────┬─────────┘   │    │
│  │                                                       │              │    │
│  │                        ┌──────────────────────────────┘              │    │
│  │                        ▼                                             │    │
│  │  ┌──────────────────┐  ┌──────────────────┐                         │    │
│  │  │ RECOMMENDATIONS  │← │ (loop symptoms)  │                         │    │
│  │  └──────────────────┘  └──────────────────┘                         │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                      │                                      │
│  ┌───────────────────────────────────┼───────────────────────────────────┐  │
│  │                           SERVICES                                    │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐    ┌───────────────────┐    ┌─────────────────┐  │  │
│  │  │ HEALTH ISSUE    │    │   LLM SERVICE     │    │ RECOMMENDATION  │  │  │
│  │  │ MATCHER         │    │                   │    │ ENGINE          │  │  │
│  │  │                 │    │ OpenAI GPT-3.5 turbo│    │                 │  │  │
│  │  │ Finds health    │    │                   │    │ Baseline +      │  │  │
│  │  │ issue from      │    │ Rephrases DB      │    │ Symptom-specific│  │  │
│  │  │ user input      │    │ questions         │    │ products        │  │  │
│  │  │                 │    │ naturally         │    │                 │  │  │
│  │  └─────────────────┘    └───────────────────┘    └─────────────────┘  │  │
│  │                                                                       │  │
│  │  ┌─────────────────┐    ┌───────────────────┐                        │  │
│  │  │ CONTEXT LOADER  │    │  ANSWER PARSER    │                        │  │
│  │  │                 │    │                   │                        │  │
│  │  │ Loads symptoms, │    │ Extracts struct-  │                        │  │
│  │  │ questions,      │    │ ured data from    │                        │  │
│  │  │ products from DB│    │ natural language  │                        │  │
│  │  └─────────────────┘    └───────────────────┘                        │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATABASE (Supabase)                               │
│                                                                             │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────┐            │
│  │ health_      │──────▶│ disease_     │◀──────│ symptoms     │            │
│  │ issues       │       │ symptoms     │       │              │            │
│  │              │       │ (link table) │       │ questions    │            │
│  │ baseline_    │       │ weight       │       │ (JSONB)      │            │
│  │ product_ids  │       │ is_hallmark  │       │              │            │
│  │ baseline_    │       │              │       │              │            │
│  │ remedy_ids   │       │              │       │              │            │
│  └──────────────┘       └──────────────┘       └──────────────┘            │
│         │                                                                   │
│         ▼                                                                   │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────┐            │
│  │ products     │       │ remedies     │       │ chat_        │            │
│  │              │       │              │       │ sessions     │            │
│  │ linked_      │       │ linked_      │       │              │            │
│  │ symptoms     │       │ symptoms     │       │ phase        │            │
│  │              │       │              │       │ answers      │            │
│  └──────────────┘       └──────────────┘       └──────────────┘            │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### 1. Chat Orchestrator

The central controller that manages conversation flow.

```python
class ChatOrchestrator:
    """
    For Case 1 (user knows health issue):

    1. Receive message
    2. Check current phase
    3. Route to appropriate handler
    4. Update session state
    5. Return response
    """

    def process(self, session_id: str, message: str) -> Response:
        session = self.get_session(session_id)

        match session.phase:
            case Phase.AWAITING_ISSUE:
                return self.handle_health_issue(session, message)
            case Phase.CHECKING_SYMPTOM:
                return self.handle_symptom_check(session, message)
            case Phase.ASKING_QUESTIONS:
                return self.handle_question_answer(session, message)
            case Phase.RECOMMENDATIONS:
                return self.generate_recommendations(session)
```

### 2. Health Issue Matcher

Finds the health issue from user's input.

```python
class HealthIssueMatcher:
    """
    Input: "I have a cold"
    Output: HealthIssue(id="dis_common_cold", ...)

    Matching strategies:
    1. Exact name match
    2. Alias match
    3. Fuzzy/trigram match
    """

    def find(self, user_input: str) -> Optional[HealthIssue]:
        # Try exact match first
        # Then aliases
        # Then fuzzy match
        pass
```

### 3. Context Loader

Loads all data needed for the conversation.

```python
class ContextLoader:
    """
    Given a health issue ID, loads:
    - Full health issue details
    - Related symptoms (ordered by weight)
    - Questions for each symptom
    - Baseline products/remedies
    - Red flags
    """

    def load(self, health_issue_id: str) -> ConversationContext:
        health_issue = self.db.get_health_issue(health_issue_id)

        symptoms = self.db.get_symptoms_for_disease(
            health_issue_id,
            order_by="is_hallmark DESC, weight DESC"
        )

        products = self.db.get_products(health_issue.baseline_product_ids)
        remedies = self.db.get_remedies(health_issue.baseline_remedy_ids)
        red_flags = self.db.get_red_flags(health_issue.red_flag_ids)

        return ConversationContext(
            health_issue=health_issue,
            symptoms=symptoms,
            baseline_products=products,
            baseline_remedies=remedies,
            red_flags=red_flags
        )
```

### 4. LLM Service

Handles all OpenAI communication.

```python
class LLMService:
    """
    PURPOSE: Rephrase database questions naturally

    NOT PURPOSE: Generate medical content

    Input: DB question "How long has this symptom been present?"
    Output: "How long have you been experiencing this cough?"
    """

    def rephrase_symptom_check(self, symptom_name: str) -> str:
        # "Are you experiencing a cough?"
        pass

    def rephrase_question(self, question: Question, symptom: str) -> str:
        # Natural phrasing of the DB question
        pass

    def format_recommendations(self, recs: Recommendations) -> str:
        # Format product/remedy list naturally
        pass
```

### 5. Answer Parser

Extracts structured data from natural responses.

```python
class AnswerParser:
    """
    Input: User says "Yeah, about 3 days now"
    Output: {"value": 3, "unit": "days"}

    Uses LLM to extract structured data from natural language.
    """

    def parse(self, question: Question, response: str) -> dict:
        # Use LLM to extract based on question type
        pass
```

### 6. Recommendation Engine

Generates final recommendations.

```python
class RecommendationEngine:
    """
    Combines:
    1. Baseline products/remedies (everyone gets)
    2. Symptom-specific products (based on confirmed symptoms)
    3. Severity-based prioritization
    """

    def generate(
        self,
        health_issue: HealthIssue,
        confirmed_symptoms: list[ConfirmedSymptom],
        answers: dict
    ) -> Recommendations:

        baseline = Recommendations(
            products=health_issue.baseline_product_ids,
            remedies=health_issue.baseline_remedy_ids
        )

        symptom_specific = []
        for symptom in confirmed_symptoms:
            products = self.get_products_for_symptom(symptom.id)
            severity = answers[symptom.id].get("q_severity", 5)
            symptom_specific.append(...)

        return Recommendations(baseline, symptom_specific)
```

## Data Flow for Case 1

```
Message: "I have a cold"
           │
           ▼
┌──────────────────────────────────────────┐
│ 1. HEALTH ISSUE MATCHER                  │
│                                          │
│ Query: SELECT * FROM health_issues       │
│        WHERE name ILIKE '%cold%'         │
│        OR 'cold' = ANY(aliases)          │
│                                          │
│ Result: dis_common_cold                  │
└──────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│ 2. CONTEXT LOADER                        │
│                                          │
│ Loads:                                   │
│ • 3 symptoms (cough, runny_nose, sore_   │
│   throat) with questions                 │
│ • 1 baseline product (acetaminophen)     │
│ • 3 baseline remedies                    │
│ • 1 red flag                             │
└──────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│ 3. LLM SERVICE                           │
│                                          │
│ Input: Rephrase symptom check for        │
│        "Cough" (first symptom)           │
│                                          │
│ Output: "I understand you're dealing     │
│         with a cold. Are you             │
│         experiencing a cough?"           │
└──────────────────────────────────────────┘
           │
           ▼
┌──────────────────────────────────────────┐
│ 4. SESSION UPDATE                        │
│                                          │
│ session.phase = CHECKING_SYMPTOM         │
│ session.health_issue_id = dis_common_cold│
│ session.current_symptom_index = 0        │
│                                          │
│ Save to database                         │
└──────────────────────────────────────────┘
           │
           ▼
Response sent to frontend
```

## API Contract

### Request
```json
POST /api/v1/chat/message
{
    "session_id": "user_abc_123",
    "message": "I have a cold"
}
```

### Response
```json
{
    "message": "I understand you're dealing with a cold. Let me ask you a few questions. Are you experiencing a cough?",
    "phase": "checking_symptom",
    "progress": {
        "current_symptom": 1,
        "total_symptoms": 3
    }
}
```

## Error Handling

| Error | Response |
|-------|----------|
| Health issue not found | "I couldn't find that condition. Could you describe it differently?" |
| LLM timeout | Fall back to raw DB question text |
| Database error | "I'm having trouble right now. Please try again." |
| Red flag detected | Immediate warning + medical advice |
