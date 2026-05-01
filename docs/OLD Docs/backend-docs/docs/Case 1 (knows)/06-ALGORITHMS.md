# Algorithms - Case 1: User Knows Health Issue

## Algorithms Used in Case 1

Case 1 uses simpler algorithms since we're not diagnosing - just matching and recommending.

## 1. Health Issue Text Matching

### Problem
User says "I have a cold" - find the matching health_issue.

### Algorithm: Multi-Strategy Match

```python
def find_health_issue(user_input: str) -> Optional[HealthIssue]:
    """
    Find health issue using multiple matching strategies.
    Returns first confident match.
    """

    # Normalize input
    text = user_input.lower().strip()

    # Extract likely health terms (remove filler words)
    health_terms = extract_health_terms(text)
    # "I have a cold" → ["cold"]
    # "dealing with a bad migraine" → ["migraine"]

    for term in health_terms:
        # Strategy 1: Exact name match
        match = exact_name_match(term)
        if match:
            return match

        # Strategy 2: Alias match
        match = alias_match(term)
        if match:
            return match

        # Strategy 3: Fuzzy match (if confidence > 0.6)
        match = fuzzy_match(term, threshold=0.6)
        if match:
            return match

    return None


def extract_health_terms(text: str) -> list[str]:
    """Extract likely health-related terms from input."""

    # Remove common filler words
    filler_words = {
        'i', 'have', 'a', 'an', 'the', 'got', 'been', 'having',
        'dealing', 'with', 'suffering', 'from', 'experiencing',
        'bad', 'really', 'terrible', 'awful', 'some'
    }

    words = text.split()
    terms = [w for w in words if w not in filler_words]

    # Also try combinations
    # "sore throat" should match, not just "sore" or "throat"
    for i in range(len(words) - 1):
        bigram = f"{words[i]} {words[i+1]}"
        if bigram not in ' '.join(filler_words):
            terms.append(bigram)

    return terms
```

### SQL Implementation

```sql
-- Strategy 1: Exact name match
SELECT * FROM health_issues
WHERE LOWER(name) = LOWER($1)
LIMIT 1;

-- Strategy 2: Alias match
SELECT * FROM health_issues
WHERE $1 = ANY(SELECT LOWER(unnest(aliases)))
LIMIT 1;

-- Strategy 3: Fuzzy match using trigrams
SELECT *, similarity(LOWER(name), LOWER($1)) as score
FROM health_issues
WHERE similarity(LOWER(name), LOWER($1)) > 0.6
ORDER BY score DESC
LIMIT 1;
```

## 2. Symptom Ordering

### Problem
For a health issue with multiple symptoms, which order should we ask about them?

### Algorithm: Priority Sort

```python
def order_symptoms(symptoms: list[DiseaseSymptom]) -> list[DiseaseSymptom]:
    """
    Order symptoms by clinical importance.

    Priority:
    1. Hallmark symptoms first (is_hallmark = true)
    2. Then by weight (higher = more important)
    3. Then common before less_common
    """

    return sorted(symptoms, key=lambda s: (
        -int(s.is_hallmark),  # True (1) before False (0), so negate
        -s.weight,             # Higher weights first, so negate
        0 if s.typical == 'common' else 1  # Common before less_common
    ))
```

### Example

```
Input:
- Sore Throat (weight: 0.5, hallmark: false, common)
- Cough (weight: 0.8, hallmark: true, common)
- Runny Nose (weight: 0.7, hallmark: true, common)
- Fatigue (weight: 0.3, hallmark: false, less_common)

Sorted Output:
1. Cough (hallmark=true, weight=0.8)
2. Runny Nose (hallmark=true, weight=0.7)
3. Sore Throat (hallmark=false, weight=0.5)
4. Fatigue (hallmark=false, weight=0.3)
```

## 3. Yes/No Parsing

### Problem
Parse natural language responses into boolean.

### Algorithm: Keyword Matching with Negation Detection

```python
def parse_yes_no(text: str) -> bool:
    """
    Parse natural language into boolean.

    Handles:
    - Direct: "yes", "no"
    - Casual: "yeah", "nope", "nah"
    - Contextual: "I do", "I don't"
    - Negations: "not really", "don't think so"
    """

    text_lower = text.lower().strip()

    # Check for explicit negations first
    negation_patterns = [
        "don't", "dont", "do not",
        "haven't", "havent", "have not",
        "not really", "not at all",
        "nope", "nah", "no"
    ]

    for pattern in negation_patterns:
        if pattern in text_lower:
            return False

    # Check for affirmations
    affirmation_patterns = [
        "yes", "yeah", "yep", "yup",
        "sure", "definitely", "absolutely",
        "i do", "i have", "i am",
        "correct", "right", "indeed"
    ]

    for pattern in affirmation_patterns:
        if pattern in text_lower:
            return True

    # Default: if unclear, assume yes (they're engaging with the symptom)
    # The LLM extraction can refine if needed
    return True
```

## 4. Recommendation Scoring

### Problem
Given confirmed symptoms with severity, rank product recommendations.

### Algorithm: Weighted Score with Severity Multiplier

```python
def score_product(
    product: Product,
    confirmed_symptoms: dict[str, SymptomAnswer]
) -> float:
    """
    Score a product based on symptom matches and severity.

    Score = Σ (match_score × severity_factor)

    Where:
    - match_score = 1/priority (priority 1 = score 1.0, priority 3 = score 0.33)
    - severity_factor = severity/10 (severity 7 = 0.7)
    """

    total_score = 0

    for link in product.linked_symptoms:
        symptom_id = link["symptom_id"]

        # Check if user confirmed this symptom
        if symptom_id not in confirmed_symptoms:
            continue

        answer = confirmed_symptoms[symptom_id]
        if not answer.confirmed:
            continue

        # Calculate match score (inverse of priority)
        priority = link.get("priority", 3)
        match_score = 1.0 / priority

        # Get severity (default 5 if not asked)
        severity = answer.questions.get("q_severity", 5)
        if isinstance(severity, dict):
            severity = severity.get("value", 5)
        severity_factor = severity / 10

        # Add to total
        contribution = match_score * severity_factor
        total_score += contribution

    return total_score


def rank_products(
    products: list[Product],
    confirmed_symptoms: dict[str, SymptomAnswer]
) -> list[tuple[Product, float]]:
    """Rank products by score."""

    scored = [(p, score_product(p, confirmed_symptoms)) for p in products]
    return sorted(scored, key=lambda x: x[1], reverse=True)
```

### Example

```
Confirmed symptoms:
- sym_cough: severity 7
- sym_sore_throat: severity 5

Product A (Cough Syrup):
- linked: [{symptom_id: "sym_cough", priority: 1}]
- Score: (1/1) × (7/10) = 1.0 × 0.7 = 0.7

Product B (Throat Lozenges):
- linked: [{symptom_id: "sym_sore_throat", priority: 1}]
- Score: (1/1) × (5/10) = 1.0 × 0.5 = 0.5

Product C (Pain Reliever):
- linked: [
    {symptom_id: "sym_cough", priority: 2},
    {symptom_id: "sym_sore_throat", priority: 2}
  ]
- Score: (1/2 × 0.7) + (1/2 × 0.5) = 0.35 + 0.25 = 0.6

Ranking: A (0.7) > C (0.6) > B (0.5)
```

## 5. Red Flag Detection

### Problem
Detect dangerous symptoms that require medical attention.

### Algorithm: Threshold-Based Rule Matching

```python
def check_red_flags(
    red_flags: list[RedFlag],
    symptom_id: str,
    answers: dict
) -> Optional[RedFlag]:
    """
    Check if any red flag conditions are met.

    Red flag triggers are defined in DB as rules.
    """

    for rf in red_flags:
        if matches_trigger(rf.triggers, symptom_id, answers):
            return rf

    return None


def matches_trigger(
    triggers: dict,
    symptom_id: str,
    answers: dict
) -> bool:
    """
    Check if trigger conditions are met.

    Trigger format:
    {
        "conditions": [
            {"symptom_id": "sym_cough", "question_id": "q_severity", "op": ">=", "value": 9},
            {"symptom_id": "sym_fever", "question_id": "q_value", "op": ">=", "value": 103}
        ],
        "logic": "OR"  // or "AND"
    }
    """

    conditions = triggers.get("conditions", [])
    logic = triggers.get("logic", "OR")

    results = []
    for cond in conditions:
        # Get the answer for this condition
        symptom_answers = answers.get(cond["symptom_id"], {})
        question_answers = symptom_answers.get("questions", {})
        answer_value = question_answers.get(cond["question_id"])

        if answer_value is None:
            results.append(False)
            continue

        # Extract numeric value if dict
        if isinstance(answer_value, dict):
            answer_value = answer_value.get("value", 0)

        # Evaluate condition
        threshold = cond["value"]
        op = cond["op"]

        if op == ">=":
            results.append(answer_value >= threshold)
        elif op == ">":
            results.append(answer_value > threshold)
        elif op == "<=":
            results.append(answer_value <= threshold)
        elif op == "<":
            results.append(answer_value < threshold)
        elif op == "==":
            results.append(answer_value == threshold)

    # Apply logic
    if logic == "AND":
        return all(results) if results else False
    else:  # OR
        return any(results) if results else False
```

### Example

```
Red Flag: "Severe Cough - Seek Medical Attention"
Triggers:
{
    "conditions": [
        {"symptom_id": "sym_cough", "question_id": "q_severity", "op": ">=", "value": 9}
    ],
    "logic": "OR"
}

User answers:
{
    "sym_cough": {
        "confirmed": true,
        "questions": {
            "q_severity": 9
        }
    }
}

Check: 9 >= 9 → TRUE → Red flag triggered!
```

## 6. Session State Transitions

### Algorithm: Finite State Machine

```python
class SessionState(Enum):
    AWAITING_ISSUE = "awaiting_issue"
    CHECKING_SYMPTOM = "checking_symptom"
    ASKING_QUESTIONS = "asking_questions"
    COMPLETED = "completed"


def get_next_state(
    current_state: SessionState,
    event: str,
    session: Session
) -> SessionState:
    """
    Determine next state based on current state and event.

    State transition table:

    Current State      | Event                  | Next State
    -------------------|------------------------|-------------------
    AWAITING_ISSUE     | health_issue_found     | CHECKING_SYMPTOM
    AWAITING_ISSUE     | health_issue_not_found | AWAITING_ISSUE
    CHECKING_SYMPTOM   | symptom_confirmed      | ASKING_QUESTIONS
    CHECKING_SYMPTOM   | symptom_denied         | CHECKING_SYMPTOM*
    CHECKING_SYMPTOM   | no_more_symptoms       | COMPLETED
    ASKING_QUESTIONS   | answer_received        | ASKING_QUESTIONS*
    ASKING_QUESTIONS   | all_questions_done     | CHECKING_SYMPTOM
    COMPLETED          | (any)                  | COMPLETED

    * = move to next item (symptom or question)
    """

    transitions = {
        (SessionState.AWAITING_ISSUE, "health_issue_found"): SessionState.CHECKING_SYMPTOM,
        (SessionState.AWAITING_ISSUE, "health_issue_not_found"): SessionState.AWAITING_ISSUE,
        (SessionState.CHECKING_SYMPTOM, "symptom_confirmed"): SessionState.ASKING_QUESTIONS,
        (SessionState.CHECKING_SYMPTOM, "symptom_denied"): get_next_symptom_state(session),
        (SessionState.CHECKING_SYMPTOM, "no_more_symptoms"): SessionState.COMPLETED,
        (SessionState.ASKING_QUESTIONS, "answer_received"): get_next_question_state(session),
        (SessionState.ASKING_QUESTIONS, "all_questions_done"): get_next_symptom_state(session),
    }

    return transitions.get(
        (current_state, event),
        current_state  # Default: stay in current state
    )


def get_next_symptom_state(session: Session) -> SessionState:
    """Check if there are more symptoms to check."""
    if session.current_symptom_index + 1 < len(session.symptoms_to_check):
        return SessionState.CHECKING_SYMPTOM
    else:
        return SessionState.COMPLETED


def get_next_question_state(session: Session) -> SessionState:
    """Check if there are more questions for current symptom."""
    current_symptom = get_current_symptom(session)
    if session.current_question_index + 1 < len(current_symptom.questions):
        return SessionState.ASKING_QUESTIONS
    else:
        return SessionState.CHECKING_SYMPTOM  # Move to next symptom
```

## Summary

| Algorithm | Purpose | Complexity |
|-----------|---------|------------|
| Text Matching | Find health issue | O(n) per strategy |
| Symptom Ordering | Prioritize symptoms | O(n log n) |
| Yes/No Parsing | Parse responses | O(m) where m = patterns |
| Recommendation Scoring | Rank products | O(p × s) |
| Red Flag Detection | Safety checks | O(r × c) |
| State Transitions | Flow control | O(1) |

All algorithms are simple and fast - Case 1 doesn't require complex ML or probabilistic reasoning since the user already knows their condition.
