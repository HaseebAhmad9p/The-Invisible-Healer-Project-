# Flow Logic - Case 1: User Knows Health Issue

## State Machine

Case 1 has a simple, linear state machine:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CASE 1 STATE MACHINE                                     │
└─────────────────────────────────────────────────────────────────────────────┘

                         ┌────────────────────┐
                         │  AWAITING_ISSUE    │
                         │                    │
                         │  Waiting for user  │
                         │  to state health   │
                         │  issue             │
                         └─────────┬──────────┘
                                   │
                    User: "I have a cold"
                                   │
                         ┌─────────▼──────────┐
                         │  ISSUE_IDENTIFIED  │
                         │                    │
                         │  Found: dis_common │
                         │  _cold             │
                         │  Load symptoms     │
                         └─────────┬──────────┘
                                   │
                                   │ Automatic transition
                                   │
┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─│─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐
│                     SYMPTOM LOOP │                                          │
│                        ┌─────────▼──────────┐                               │
│                        │ CHECKING_SYMPTOM   │◀─────────────────────┐        │
│                        │                    │                      │        │
│                        │ "Do you have       │                      │        │
│                        │  [symptom]?"       │                      │        │
│                        └─────────┬──────────┘                      │        │
│                                  │                                 │        │
│                    ┌─────────────┴─────────────┐                   │        │
│                    │                           │                   │        │
│                 "Yes"                        "No"                  │        │
│                    │                           │                   │        │
│                    ▼                           │                   │        │
│          ┌────────────────────┐                │                   │        │
│          │ ASKING_QUESTIONS   │                │                   │        │
│          │                    │                │                   │        │
│          │ For each question: │                │                   │        │
│          │ 1. q_duration      │                │                   │        │
│          │ 2. q_severity      │                │                   │        │
│          │ 3. q_symptom_spec  │                │                   │        │
│          │ 4. q_worsening     │                │                   │        │
│          └─────────┬──────────┘                │                   │        │
│                    │                           │                   │        │
│                    │ All questions done        │                   │        │
│                    │                           │                   │        │
│                    └───────────┬───────────────┘                   │        │
│                                │                                   │        │
│                      ┌─────────▼──────────┐                        │        │
│                      │   NEXT_SYMPTOM     │                        │        │
│                      │                    │                        │        │
│                      │  current_index++   │                        │        │
│                      └─────────┬──────────┘                        │        │
│                                │                                   │        │
│                    ┌───────────┴───────────┐                       │        │
│                    │                       │                       │        │
│              More symptoms?          No more symptoms              │        │
│                    │                       │                       │        │
│                    └───────────────────────┼───────────────────────┘        │
│                                            │                                │
└ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┼ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘
                                             │
                               ┌─────────────▼─────────────┐
                               │    GENERATING_RECS        │
                               │                           │
                               │  Compile:                 │
                               │  • Baseline products      │
                               │  • Baseline remedies      │
                               │  • Symptom-specific       │
                               └─────────────┬─────────────┘
                                             │
                               ┌─────────────▼─────────────┐
                               │       COMPLETED           │
                               │                           │
                               │  Session done             │
                               └───────────────────────────┘
```

## Phase Details

### Phase 1: AWAITING_ISSUE

**Entry:** New session or session without health issue

**User Input:** Natural language describing their condition
- "I have a cold"
- "I've got a migraine"
- "Dealing with acid reflux"

**System Action:**
1. Search `health_issues` table for match
2. If found → load symptoms, transition to CHECKING_SYMPTOM
3. If not found → ask for clarification, stay in AWAITING_ISSUE

```python
def handle_awaiting_issue(session: Session, message: str) -> Response:
    # Try to find health issue
    health_issue = find_health_issue(message)

    if not health_issue:
        return Response(
            message="I couldn't find that condition. Could you describe it differently?",
            phase=Phase.AWAITING_ISSUE
        )

    # Load context
    symptoms = get_symptoms_for_disease(health_issue.id)

    # Update session
    session.health_issue_id = health_issue.id
    session.symptoms_to_check = [s.id for s in symptoms]
    session.current_symptom_index = 0
    session.phase = Phase.CHECKING_SYMPTOM

    # Generate first symptom check
    first_symptom = symptoms[0]
    message = llm.rephrase_symptom_check(
        health_issue_name=health_issue.name,
        symptom_name=first_symptom.name,
        is_first=True
    )

    return Response(message=message, phase=Phase.CHECKING_SYMPTOM)
```

### Phase 2: CHECKING_SYMPTOM

**Entry:** After health issue identified, or after finishing questions for previous symptom

**User Input:** Yes/No answer about having the symptom
- "Yes, I do"
- "Yeah, it's pretty bad"
- "No, not really"
- "I don't have that"

**System Action:**
1. Parse yes/no from natural language
2. If YES → record confirmation, move to ASKING_QUESTIONS
3. If NO → record denial, move to next symptom

```python
def handle_checking_symptom(session: Session, message: str) -> Response:
    current_symptom = get_current_symptom(session)

    # Parse yes/no
    has_symptom = parse_yes_no(message)

    # Record answer
    session.answers[current_symptom.id] = SymptomAnswer(confirmed=has_symptom)

    if has_symptom:
        # Has symptom - ask questions
        if current_symptom.questions:
            session.current_question_index = 0
            session.phase = Phase.ASKING_QUESTIONS

            first_question = current_symptom.questions[0]
            message = llm.rephrase_question(
                symptom_name=current_symptom.name,
                question=first_question
            )
            return Response(message=message, phase=Phase.ASKING_QUESTIONS)
        else:
            # No questions for this symptom, move to next
            return move_to_next_symptom(session)
    else:
        # Doesn't have symptom - move to next
        return move_to_next_symptom(session)
```

### Phase 3: ASKING_QUESTIONS

**Entry:** After user confirms they have a symptom

**User Input:** Answer to the current question
- "About 3 days" (for duration)
- "Maybe a 7" (for severity scale)
- "It's dry" (for single choice)

**System Action:**
1. Parse answer based on question type
2. Store structured answer
3. Check for red flags
4. Move to next question OR next symptom

```python
def handle_asking_questions(session: Session, message: str) -> Response:
    current_symptom = get_current_symptom(session)
    current_question = current_symptom.questions[session.current_question_index]

    # Parse answer
    parsed_answer = llm.extract_answer(
        question=current_question,
        user_response=message
    )

    # Store answer
    session.answers[current_symptom.id].questions[current_question.id] = parsed_answer

    # Check red flags
    red_flag = check_red_flags(session, current_symptom.id, parsed_answer)
    if red_flag:
        return Response(
            message=f"⚠️ {red_flag.message}",
            phase=Phase.RED_FLAG_DETECTED,
            urgent=True
        )

    # Move to next question
    session.current_question_index += 1

    if session.current_question_index < len(current_symptom.questions):
        # More questions for this symptom
        next_question = current_symptom.questions[session.current_question_index]
        message = llm.rephrase_question(
            symptom_name=current_symptom.name,
            question=next_question
        )
        return Response(message=message, phase=Phase.ASKING_QUESTIONS)
    else:
        # Done with this symptom's questions
        return move_to_next_symptom(session)
```

### Phase 4: GENERATING_RECOMMENDATIONS

**Entry:** After all symptoms have been checked

**System Action:**
1. Gather baseline products/remedies from health issue
2. Gather symptom-specific products based on confirmed symptoms
3. Sort by severity/priority
4. Format with LLM
5. Transition to COMPLETED

```python
def generate_recommendations(session: Session) -> Response:
    health_issue = get_health_issue(session.health_issue_id)

    # Baseline
    baseline_products = get_products(health_issue.baseline_product_ids)
    baseline_remedies = get_remedies(health_issue.baseline_remedy_ids)

    # Symptom-specific
    symptom_recs = []
    for symptom_id, answer in session.answers.items():
        if answer.confirmed:
            products = get_products_for_symptom(symptom_id)
            remedies = get_remedies_for_symptom(symptom_id)
            severity = answer.questions.get("q_severity", 5)
            symptom_recs.append({
                "symptom": symptom_id,
                "severity": severity,
                "products": products,
                "remedies": remedies
            })

    # Sort by severity
    symptom_recs.sort(key=lambda x: x["severity"], reverse=True)

    # Format with LLM
    message = llm.format_recommendations(
        health_issue=health_issue,
        baseline_products=baseline_products,
        baseline_remedies=baseline_remedies,
        symptom_specific=symptom_recs
    )

    session.phase = Phase.COMPLETED

    return Response(message=message, phase=Phase.COMPLETED)
```

## Helper Functions

### move_to_next_symptom

```python
def move_to_next_symptom(session: Session) -> Response:
    session.current_symptom_index += 1
    session.current_question_index = 0

    if session.current_symptom_index >= len(session.symptoms_to_check):
        # All symptoms checked
        return generate_recommendations(session)

    # More symptoms to check
    session.phase = Phase.CHECKING_SYMPTOM
    next_symptom = get_symptom(session.symptoms_to_check[session.current_symptom_index])

    message = llm.rephrase_symptom_check(
        symptom_name=next_symptom.name,
        is_first=False
    )

    return Response(message=message, phase=Phase.CHECKING_SYMPTOM)
```

### parse_yes_no

```python
def parse_yes_no(text: str) -> bool:
    """Parse natural language into boolean."""
    text_lower = text.lower().strip()

    yes_patterns = [
        'yes', 'yeah', 'yep', 'yup', 'sure', 'definitely',
        'absolutely', 'i do', 'i am', 'i have', 'correct',
        'right', 'affirmative', 'indeed'
    ]

    no_patterns = [
        'no', 'nope', 'nah', "don't", "doesn't", "haven't",
        "hasn't", 'not really', 'i do not', "i don't"
    ]

    for pattern in yes_patterns:
        if pattern in text_lower:
            return True

    for pattern in no_patterns:
        if pattern in text_lower:
            return False

    # Default to yes if unclear (LLM can refine)
    return True
```

## Question Flow Within a Symptom

```
Symptom: Cough (sym_cough)
Questions (from symptom.questions JSONB):

┌─────────────────────────────────────────────────────────────────────────────┐
│ Question 1: q_duration                                                      │
│ DB Text: "How long has this symptom been present?"                          │
│ LLM Rephrases: "How long have you been experiencing this cough?"            │
│                                                                             │
│ User: "About 3 days now"                                                    │
│ Parsed: {"value": 3, "unit": "days"}                                        │
│ Stored: session.answers["sym_cough"]["q_duration"] = {"value": 3, ...}      │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Question 2: q_severity                                                      │
│ DB Text: "How severe is it on a scale of 1-10?"                             │
│ LLM Rephrases: "On a scale of 1 to 10, how severe would you rate it?"       │
│                                                                             │
│ User: "I'd say around 7"                                                    │
│ Parsed: {"value": 7}                                                        │
│ Stored: session.answers["sym_cough"]["q_severity"] = 7                      │
│                                                                             │
│ ⚠️ RED FLAG CHECK: Is severity >= 9? No, continue.                          │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Question 3: q_cough_type                                                    │
│ DB Text: "Is the cough dry or producing mucus?"                             │
│ LLM Rephrases: "Would you describe it as a dry cough, or are you bringing   │
│                 up any mucus?"                                              │
│                                                                             │
│ User: "It's dry, no mucus"                                                  │
│ Parsed: {"value": "Dry"}                                                    │
│ Stored: session.answers["sym_cough"]["q_cough_type"] = "Dry"                │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ Question 4: q_worsening                                                     │
│ DB Text: "Is it getting better, worse, or staying the same?"                │
│ LLM Rephrases: "Is the cough getting better, worse, or staying about the    │
│                 same?"                                                      │
│                                                                             │
│ User: "About the same"                                                      │
│ Parsed: {"value": "Same"}                                                   │
│ Stored: session.answers["sym_cough"]["q_worsening"] = "Same"                │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
                    All questions for sym_cough done.
                    Move to next symptom: sym_runny_nose
```

## Session State Example

After completing the cough symptom check:

```json
{
    "session_id": "user_abc_123",
    "phase": "checking_symptom",
    "health_issue_id": "dis_common_cold",
    "symptoms_to_check": ["sym_cough", "sym_runny_nose", "sym_sore_throat"],
    "current_symptom_index": 1,
    "current_question_index": 0,
    "answers": {
        "sym_cough": {
            "confirmed": true,
            "q_duration": {"value": 3, "unit": "days"},
            "q_severity": 7,
            "q_cough_type": "Dry",
            "q_worsening": "Same"
        }
    }
}
```

## Complete Conversation Example

```
[Phase: AWAITING_ISSUE]
User: "I have a cold"

[Phase: CHECKING_SYMPTOM, symptom_index: 0]
LLM: "I understand you're dealing with a cold. Are you experiencing a cough?"
User: "Yes, I've been coughing a lot"

[Phase: ASKING_QUESTIONS, symptom_index: 0, question_index: 0]
LLM: "How long have you been experiencing this cough?"
User: "About 3 days"

[Phase: ASKING_QUESTIONS, symptom_index: 0, question_index: 1]
LLM: "On a scale of 1 to 10, how severe would you say it is?"
User: "Maybe a 7"

[Phase: ASKING_QUESTIONS, symptom_index: 0, question_index: 2]
LLM: "Is it a dry cough, or are you bringing up any mucus?"
User: "Dry"

[Phase: ASKING_QUESTIONS, symptom_index: 0, question_index: 3]
LLM: "Is it getting better, worse, or about the same?"
User: "About the same"

[Phase: CHECKING_SYMPTOM, symptom_index: 1]
LLM: "Are you experiencing a runny nose?"
User: "Yes, a little"

... (questions for runny nose) ...

[Phase: CHECKING_SYMPTOM, symptom_index: 2]
LLM: "Are you experiencing a sore throat?"
User: "No"

[Phase: GENERATING_RECOMMENDATIONS]
LLM: "Based on our conversation, here's what I recommend for your cold:

     **General recommendations:**
     • Acetaminophen 500mg - for pain and fever
     • Rest - get plenty of sleep
     • Stay hydrated

     **For your symptoms:**
     • Dry cough (severity 7/10, 3 days): Consider honey in warm water
     • Runny nose: Saline nasal spray may help

     If symptoms worsen or persist beyond 10 days, please see a doctor."

[Phase: COMPLETED]
```
