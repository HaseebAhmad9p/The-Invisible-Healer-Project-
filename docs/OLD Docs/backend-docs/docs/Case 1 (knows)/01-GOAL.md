# Case 1: User Knows Their Health Issue

## Scenario

The user already knows what health condition they have and tells the system directly.

```
User: "I have a cold"
User: "I have a migraine"
User: "I have acid reflux"
```

## System Goal

When the user states their known health issue:

1. **Identify** the health issue from database
2. **Ask about symptoms** related to that health issue
3. **Ask follow-up questions** for each confirmed symptom
4. **Recommend products/remedies** based on answers

## Flow Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     CASE 1: USER KNOWS HEALTH ISSUE                         │
└─────────────────────────────────────────────────────────────────────────────┘

User: "I have a cold"
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 1: IDENTIFY HEALTH ISSUE                                               │
│                                                                             │
│ Query: health_issues WHERE name/aliases MATCH "cold"                        │
│ Result: dis_common_cold                                                     │
│                                                                             │
│ Load:                                                                       │
│ ├─ Related symptoms (from disease_symptoms table)                           │
│ ├─ Questions for each symptom (embedded in symptoms.questions)              │
│ ├─ Baseline products (health_issue.baseline_product_ids)                    │
│ ├─ Baseline remedies (health_issue.baseline_remedy_ids)                     │
│ └─ Red flags (health_issue.red_flag_ids)                                    │
└─────────────────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 2: ASK ABOUT SYMPTOMS                                                  │
│                                                                             │
│ For each symptom (ordered by weight, hallmark first):                       │
│                                                                             │
│ LLM: "Are you experiencing a cough?"                                        │
│ User: "Yes" / "No"                                                          │
│                                                                             │
│ IF "Yes" → Go to Step 3 (ask questions for this symptom)                    │
│ IF "No"  → Move to next symptom                                             │
└─────────────────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 3: ASK FOLLOW-UP QUESTIONS                                             │
│                                                                             │
│ For each question in symptom.questions (ordered):                           │
│                                                                             │
│ LLM rephrases: "How long have you had this cough?"                          │
│ User: "About 3 days"                                                        │
│ System stores: {symptom: "sym_cough", q_duration: {value: 3, unit: "days"}} │
│                                                                             │
│ LLM rephrases: "On a scale of 1-10, how severe is it?"                      │
│ User: "Maybe a 7"                                                           │
│ System stores: {symptom: "sym_cough", q_severity: 7}                        │
│                                                                             │
│ Continue until all questions answered, then back to Step 2 for next symptom │
└─────────────────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│ STEP 4: GENERATE RECOMMENDATIONS                                            │
│                                                                             │
│ BASELINE (everyone with this health issue gets):                            │
│ ├─ Products: [prod_acetaminophen, ...]                                      │
│ └─ Remedies: [rem_rest, rem_hydration, ...]                                 │
│                                                                             │
│ SYMPTOM-SPECIFIC (based on confirmed symptoms + severity):                  │
│ ├─ Cough (severity 7): cough syrup, honey tea                               │
│ └─ Sore throat (severity 5): throat lozenges                                │
│                                                                             │
│ LLM formats this into a natural, helpful response                           │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Example Conversation

```
User: "I have a cold"

LLM: "I understand you're dealing with a cold. Let me ask you a few
     questions to better help you. Are you experiencing a cough?"

User: "Yes, I've been coughing a lot"

LLM: "How long have you been experiencing this cough?"

User: "About 3 days now"

LLM: "On a scale of 1 to 10, how severe would you say it is?"

User: "I'd say around 7"

LLM: "Is the cough dry, or are you bringing up any mucus?"

User: "It's dry"

LLM: "Is it getting better, worse, or staying about the same?"

User: "About the same"

LLM: "Are you experiencing a runny nose?"

User: "Yes, a little"

LLM: "How long has your nose been running?"

User: "Same, about 3 days"

... (continues through all symptoms) ...

LLM: "Based on our conversation, here's what I recommend for your cold:

     **For everyone with a cold:**
     • Acetaminophen 500mg - for pain and fever relief
     • Rest - get plenty of sleep
     • Stay hydrated - drink fluids regularly

     **For your specific symptoms:**
     • For your dry cough (moderate-severe): Consider honey in warm
       water or tea, avoid irritants
     • For your runny nose: Keep tissues handy, consider saline spray

     ⚠️ If symptoms worsen or you develop difficulty breathing,
     please seek medical attention."
```

## What Case 1 Does NOT Handle

Case 1 assumes the user knows their condition. It does NOT:

- Diagnose unknown conditions
- Guess what the user might have
- Handle "I don't feel well" (too vague)
- Perform differential diagnosis

These scenarios will be handled in **Case 2: User Does Not Know**.

## Success Criteria for Case 1

| Metric | Target |
|--------|--------|
| Health issue match accuracy | >95% |
| Response time per message | <2 seconds |
| Question flow completion rate | >80% |
| User satisfaction | Natural conversation feel |

## Key Principle

**The system does NOT guess or diagnose. The user tells us what they have, and we help them understand their symptoms and find appropriate products/remedies.**
