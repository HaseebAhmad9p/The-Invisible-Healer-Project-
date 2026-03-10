# 01 Questioning Mechanism - Health Issue (Case 1)

## Purpose
Define exactly how the system asks symptom and follow-up questions after a health issue is identified.

## Entry Condition
- User already knows health issue (Case 1).
- System successfully matches health issue.

## High-Level Flow
1. Load all symptoms linked to the matched health issue.
2. Ask symptom-presence question one by one.
3. If symptom is confirmed, ask symptom-specific follow-up questions.
4. Record answers with context.
5. Use answers to build symptom-specific product/remedy selection.
6. Continue until symptom list is complete.
7. Generate prescription + education + consultation options.

## Questioning Rules
- Ask one question at a time.
- Never skip answer validation.
- If answer is unclear, re-ask the same question.
- If red-flag content appears, pause normal flow and show safety escalation.
- Continue flow only after safety response is acknowledged or user restarts.

## Question Types (Supported)
- yes_no
- single_choice
- multi_choice
- scale_1_5
- scale_1_10
- duration
- numeric
- free_text

## Branching Rules
- Each question can have `on_yes` and `on_no` branches.
- Branch can:
  - add product decisions
  - stop further questions for current symptom
  - jump to a next question id
- If no branch rule exists, continue sequentially.

## Data Recorded Per Answer
- health_issue_id
- symptom_id
- question_id
- parsed_answer
- answer_confidence/clarification flag
- timestamp
- user_context text

## Output of Questioning Layer
- Confirmed symptom set
- Structured answer map per symptom
- Question-driven product decisions
- Safety flags (if any)

## Implementation Notes
- Detailed schema-level rules and SOPs will be added in later docs.
- This file defines behavior logic and guardrails only.
