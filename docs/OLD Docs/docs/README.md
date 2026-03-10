# The Invisible Healer - Technical Documentation

## Two User Cases

The system handles two distinct scenarios:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          USER SCENARIOS                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  CASE 1: User KNOWS their health issue          (IMPLEMENTING NOW)         │
│  ──────────────────────────────────────                                     │
│  "I have a cold"                                                            │
│  "I've got a migraine"                                                      │
│  "Dealing with acid reflux"                                                 │
│                                                                             │
│  → System asks about symptoms related to that condition                     │
│  → Recommends products based on answers                                     │
│                                                                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  CASE 2: User DOES NOT KNOW their health issue  (FUTURE)                    │
│  ─────────────────────────────────────────────                              │
│  "I don't feel well"                                                        │
│  "I have a headache and feel dizzy"                                         │
│  "Something's wrong with my stomach"                                        │
│                                                                             │
│  → System asks questions to understand symptoms                             │
│  → Suggests possible conditions (NOT diagnosis)                             │
│  → Recommends products for symptom relief                                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Documentation Structure

### Case 1: User Knows Health Issue (Current Focus)

**[📁 Case 1 (knows)/](./Case%201%20(knows)/)**

| # | Document | Description |
|---|----------|-------------|
| 1 | [01-GOAL.md](./Case%201%20(knows)/01-GOAL.md) | What Case 1 accomplishes |
| 2 | [02-ARCHITECTURE.md](./Case%201%20(knows)/02-ARCHITECTURE.md) | System components |
| 3 | [03-DATABASE.md](./Case%201%20(knows)/03-DATABASE.md) | Tables and queries |
| 4 | [04-FLOW-LOGIC.md](./Case%201%20(knows)/04-FLOW-LOGIC.md) | State machine |
| 5 | [05-LLM-INTEGRATION.md](./Case%201%20(knows)/05-LLM-INTEGRATION.md) | LLM rephrasing |
| 6 | [06-ALGORITHMS.md](./Case%201%20(knows)/06-ALGORITHMS.md) | Matching & scoring |
| 7 | [07-PROBLEMS.md](./Case%201%20(knows)/07-PROBLEMS.md) | Issues to fix |
| 8 | [08-IMPLEMENTATION.md](./Case%201%20(knows)/08-IMPLEMENTATION.md) | Implementation guide |

### General Documentation (Legacy)

These documents cover both cases at a high level. For implementation, use Case 1 docs.

| Document | Description |
|----------|-------------|
| [01-GOAL.md](./01-GOAL.md) | Overall system vision |
| [02-ARCHITECTURE.md](./02-ARCHITECTURE.md) | Full architecture |
| [03-DATABASE.md](./03-DATABASE.md) | Complete schema |
| [04-FLOW-LOGIC.md](./04-FLOW-LOGIC.md) | All flows |
| [05-LLM-INTEGRATION.md](./05-LLM-INTEGRATION.md) | LLM details |
| [06-ALGORITHMS.md](./06-ALGORITHMS.md) | All algorithms |
| [07-PROBLEMS.md](./07-PROBLEMS.md) | All problems |
| [08-IMPLEMENTATION.md](./08-IMPLEMENTATION.md) | Full implementation |

### Old Documentation

Previous docs moved to [doc_old/](./doc_old/)

---

## Case 1 Flow Summary

```
User: "I have a cold"
          │
          ▼
┌─────────────────────────────────────────┐
│ 1. MATCH HEALTH ISSUE                   │
│    "cold" → dis_common_cold             │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│ 2. LOAD SYMPTOMS                        │
│    Cough (hallmark, weight: 0.8)        │
│    Runny Nose (hallmark, weight: 0.7)   │
│    Sore Throat (weight: 0.5)            │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│ 3. FOR EACH SYMPTOM                     │
│                                         │
│    LLM: "Do you have a cough?"          │
│    User: "Yes"                          │
│                                         │
│    LLM: "How long have you had it?"     │
│    User: "3 days"                       │
│    → Store: {duration: 3, unit: days}   │
│                                         │
│    LLM: "How severe, 1-10?"             │
│    User: "About 7"                      │
│    → Store: {severity: 7}               │
│                                         │
│    ... continue for all symptoms ...    │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│ 4. GENERATE RECOMMENDATIONS             │
│                                         │
│ BASELINE (everyone with cold gets):     │
│ • Acetaminophen                         │
│ • Rest                                  │
│ • Stay hydrated                         │
│                                         │
│ SYMPTOM-SPECIFIC:                       │
│ • Cough (sev 7): Honey tea, cough syrup │
│ • Runny nose: Saline spray              │
└─────────────────────────────────────────┘
```

---

## Key Principle

**LLM = Translator, NOT Doctor**

```
DATABASE                        LLM                         USER
(Medical Knowledge)             (Natural Phrasing)          (Conversation)

"How long has this      →    "How long have you      →    "About 3 days"
 symptom been present?"       been coughing?"
```

- All medical knowledge comes from the database
- LLM only rephrases questions naturally
- LLM never makes up medical information

---

## Technology Stack

| Layer | Technology |
|-------|------------|
| Frontend | React + TypeScript |
| Backend | FastAPI (Python) |
| LLM | OpenAI GPT-4o-mini |
| Database | Supabase (PostgreSQL) |

---

## Getting Started

1. **Read Case 1 Goal**: [Case 1 (knows)/01-GOAL.md](./Case%201%20(knows)/01-GOAL.md)
2. **Understand Problems**: [Case 1 (knows)/07-PROBLEMS.md](./Case%201%20(knows)/07-PROBLEMS.md)
3. **Implement**: [Case 1 (knows)/08-IMPLEMENTATION.md](./Case%201%20(knows)/08-IMPLEMENTATION.md)
