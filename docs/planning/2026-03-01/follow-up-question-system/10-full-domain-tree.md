# Full Domain Tree (Follow-Up Architecture)

## Core Domain
- Health Issue
- Symptom
- Product
- Remedy
- Red Flag
- Food
- Doctor
- Video
- Blog
- Chat Session

## Relation Tree (Current)
- Health Issue
- Health Issue -> Symptoms (disease_symptoms)
- Health Issue -> Baseline Products
- Health Issue -> Baseline Remedies
- Health Issue -> Red Flags
- Health Issue -> Foods (include/avoid)
- Video -> Health Issue (reference-based)
- Blog -> Tags/Conditions (content-level)

## Follow-Up Domain Layer
- Follow-Up Question
- Intent Class
- Relevance Check Result
- Route Selection
- Route Data Fetch
- Controlled Response
- Repeat State
- Depth State
- Soft-Close State

## Persisted Session Subtree
- `followup_turn_count`
- `followup_question_log[]`
- `followup_repeat_map{}`
- `followup_last_intent`
- `followup_last_route`
- `followup_closed`

## Planned Expansion Tree
- Chat UI Suggested Bubbles
- Admin Policy Controls
- Prompt-policy profile per health issue (future)
- Consultation escalation scoring (future)
