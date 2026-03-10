# Current Problems - Case 1: User Knows Health Issue

## Problems Specific to Case 1 Implementation

This document identifies issues that need to be fixed to properly implement Case 1.

---

## Problem 1: LLM Not Connected to Chat Flow

### Current State
```python
# backend/app/core/llm_rules.py - EXISTS
def generate_response(prompt: str, context: str = "") -> str:
    response = openai.ChatCompletion.create(...)
    return response.choices[0].message.content

# backend/app/api/v1/chat.py - DOES NOT CALL IT
def send_msg(payload: ChatRequest):
    # Uses hardcoded string formatting instead
    response = f"About your {symptom['name']}: {question['text']}"
```

### Required Fix
```python
# Connect LLM to chat flow
def send_msg(payload: ChatRequest):
    # Use LLM for natural phrasing
    response = llm_service.rephrase_question(
        symptom_name=symptom.name,
        question_text=question.text,
        question_type=question.type
    )
```

---

## Problem 2: No Health Issue Matching

### Current State
The current system searches for **symptoms**, not **health issues**.

```python
# Current: searches symptoms table
def _search_symptoms(user_message: str):
    all_symptoms = store.list_entities("symptoms")
    # Keyword matching on symptom names
```

### Required for Case 1
Search **health_issues** table first, then load related symptoms.

```python
# Required: search health_issues table
def find_health_issue(user_message: str):
    # Match against health_issues.name and health_issues.aliases
    result = db.query("""
        SELECT * FROM health_issues
        WHERE name ILIKE %s
        OR %s = ANY(aliases)
    """, [f"%{term}%", term])
```

---

## Problem 3: Session State Not Structured for Case 1 Flow

### Current State
```python
# Current session structure (in-memory dict)
session = {
    "state": "initial",  # Too vague
    "matched_symptoms": [],  # Symptoms, not health issue
    "current_symptom_index": 0,
    "answers": {}
}
```

### Required for Case 1
```python
# Required session structure
session = {
    "phase": "awaiting_issue",  # Clear phases
    "health_issue_id": None,     # The health issue they stated
    "symptoms_to_check": [],     # Ordered list from disease_symptoms
    "current_symptom_index": 0,
    "current_question_index": 0,
    "answers": {
        "sym_cough": {
            "confirmed": True,
            "q_duration": {"value": 3, "unit": "days"},
            "q_severity": 7
        }
    }
}
```

---

## Problem 4: No Structured Answer Parsing

### Current State
Answers are stored as raw strings:
```python
session["answers"][symptom_id] = user_message  # "Yeah about 3 days"
```

### Required for Case 1
Answers must be structured for:
- Red flag detection (severity >= 9?)
- Recommendation scoring (prioritize severe symptoms)
- Analytics

```python
# Use LLM to extract
parsed = llm_service.extract_answer(
    question=question,
    user_response="Yeah about 3 days"
)
# Result: {"value": 3, "unit": "days"}

session["answers"][symptom_id]["q_duration"] = parsed
```

---

## Problem 5: Questions Not Loaded from Symptoms

### Current State
Questions are loaded separately or not at all:
```python
# Questions loaded from standalone questions table
# Or hardcoded in code
```

### Required for Case 1
Questions are embedded in symptoms.questions JSONB:
```python
# Load symptom with embedded questions
symptom = db.query("SELECT * FROM symptoms WHERE id = %s", [symptom_id])
questions = symptom.questions  # JSONB array

for question in sorted(questions, key=lambda q: q["order"]):
    # Ask each question
```

---

## Problem 6: No Baseline vs Symptom-Specific Separation

### Current State
All products treated the same way.

### Required for Case 1

**Baseline products** (everyone with this health issue):
```python
health_issue = get_health_issue("dis_common_cold")
baseline_products = get_products(health_issue.baseline_product_ids)
# Everyone gets these
```

**Symptom-specific products** (based on confirmed symptoms):
```python
for symptom_id in confirmed_symptoms:
    products = get_products_linked_to_symptom(symptom_id)
    # Only if they have this symptom
```

---

## Problem 7: Frontend Hardcoded Session ID

### Current State
```typescript
// frontend/src/features/chat/api/chatApi.ts
const SESSION_ID = "demo-session-1";  // Same for everyone!
```

### Required Fix
```typescript
const getSessionId = (): string => {
    let id = sessionStorage.getItem('chat_session_id');
    if (!id) {
        id = `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
        sessionStorage.setItem('chat_session_id', id);
    }
    return id;
};
```

---

## Problem 8: No Red Flag Checking

### Current State
Red flags exist in database but are never checked.

### Required for Case 1
After each answer, check red flag conditions:
```python
def handle_answer(session, answer):
    # Store answer
    session.answers[symptom_id][question_id] = parsed_answer

    # Check red flags
    red_flag = check_red_flags(
        health_issue_id=session.health_issue_id,
        symptom_id=current_symptom_id,
        answers=session.answers
    )

    if red_flag:
        return Response(
            message=f"⚠️ {red_flag.message}",
            urgent=True
        )
```

---

## Problem Summary for Case 1

| # | Problem | Impact | Effort |
|---|---------|--------|--------|
| 1 | LLM not connected | Unnatural responses | Medium |
| 2 | No health issue matching | Can't start Case 1 flow | High |
| 3 | Session not structured | Can't track state properly | Medium |
| 4 | No answer parsing | Can't use answers for logic | Medium |
| 5 | Questions not from symptoms | Wrong questions asked | Low |
| 6 | No baseline separation | Wrong recommendations | Medium |
| 7 | Hardcoded session ID | Multi-user broken | Low |
| 8 | No red flag checking | Safety issue | Medium |

---

## Fix Priority for Case 1

### Must Fix First (Blockers)
1. **Health issue matching** - Can't start without this
2. **Session structure** - Foundation for everything else
3. **Questions from symptoms** - Need correct questions

### Fix Second (Core Functionality)
4. **Answer parsing** - Need structured data
5. **Baseline vs symptom-specific** - Correct recommendations
6. **LLM connection** - Natural conversation

### Fix Third (Polish & Safety)
7. **Red flag checking** - Safety critical
8. **Session ID** - Multi-user support
