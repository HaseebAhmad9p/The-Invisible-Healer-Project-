# Case 1: User Knows Their Health Issue

## Overview

This case handles the scenario where the user already knows what health condition they have.

**Example:** "I have a cold", "I've got a migraine", "Dealing with acid reflux"

## Documentation

| # | Document | Description |
|---|----------|-------------|
| 1 | [01-GOAL.md](./01-GOAL.md) | What Case 1 accomplishes |
| 2 | [02-ARCHITECTURE.md](./02-ARCHITECTURE.md) | System components for Case 1 |
| 3 | [03-DATABASE.md](./03-DATABASE.md) | Tables and queries used |
| 4 | [04-FLOW-LOGIC.md](./04-FLOW-LOGIC.md) | State machine and conversation flow |
| 5 | [05-LLM-INTEGRATION.md](./05-LLM-INTEGRATION.md) | How LLM rephrases questions |
| 6 | [06-ALGORITHMS.md](./06-ALGORITHMS.md) | Matching and scoring logic |
| 7 | [07-PROBLEMS.md](./07-PROBLEMS.md) | Issues to fix for Case 1 |
| 8 | [08-IMPLEMENTATION.md](./08-IMPLEMENTATION.md) | Step-by-step code guide |

## Flow Summary

```
User: "I have a cold"
          │
          ▼
    ┌─────────────┐
    │ Find health │
    │ issue in DB │
    └──────┬──────┘
           │
           ▼
    ┌─────────────┐
    │ Load related│
    │ symptoms    │
    └──────┬──────┘
           │
           ▼
    ┌─────────────────────────────────┐
    │ FOR EACH symptom:               │
    │   Ask: "Do you have [symptom]?" │
    │   IF yes:                       │
    │     Ask follow-up questions     │
    │     Store structured answers    │
    └──────────────┬──────────────────┘
                   │
                   ▼
    ┌─────────────────────────────────┐
    │ Generate Recommendations:       │
    │ - Baseline (everyone gets)      │
    │ - Symptom-specific              │
    └─────────────────────────────────┘
```

## Key Principle

**LLM = Translator, not Doctor**

The database contains all medical knowledge. The LLM only rephrases database questions into natural conversation.

```
Database: "How long has this symptom been present?"
    ↓ LLM rephrases
User sees: "How long have you been experiencing this cough?"
```

## What Case 1 Does NOT Handle

- User doesn't know what they have → **Case 2**
- Vague symptoms like "I don't feel well" → **Case 2**
- Diagnosing conditions → **Never (we don't diagnose)**
