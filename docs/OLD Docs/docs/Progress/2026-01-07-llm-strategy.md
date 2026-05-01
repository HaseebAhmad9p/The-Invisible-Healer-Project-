# LLM Strategy: Rephrasing + Follow-up Q&A

**Date:** 2026-01-07

## Overview

The LLM serves as a **presentation layer** that makes responses conversational while staying grounded in database data. It does NOT generate medical content.

## LLM Roles

### Role 1: Rephrase System Responses (During Flow)

The system generates structured responses from templates, and the LLM rephrases them to sound natural.

```
Database Template → LLM Rephrase → Natural Response
```

**Example:**
- Template: "Do you have headache?"
- LLM Output: "I understand you're dealing with a cold. Are you also experiencing any headaches?"

### Role 2: Answer Follow-up Questions (After Recommendations)

After showing recommendations, users can ask questions about:
- Their health issue
- Recommended remedies
- Recommended products
- Their confirmed symptoms

The LLM answers using **ONLY** the data from the session/database.

```
User Question + Session Context → LLM → Grounded Answer
```

**Example:**
- User: "How do I use the honey remedy?"
- Context: Remedy has instructions "Mix 1 tbsp honey with warm water"
- LLM: "For the honey remedy, mix one tablespoon of honey with warm water and drink it slowly."

## Model Selection

### Recommended: `gpt-4o-mini`

| Model | Input Cost | Output Cost | Speed | Quality |
|-------|-----------|-------------|-------|---------|
| **gpt-4o-mini** | $0.15/1M | $0.60/1M | Fast | Good |
| gpt-3.5-turbo | $0.50/1M | $1.50/1M | Fast | OK |
| gpt-4o | $2.50/1M | $10/1M | Fast | Excellent |

**Why gpt-4o-mini:**
- **3x cheaper** than gpt-3.5-turbo for input
- **2.5x cheaper** for output
- **Better** at following instructions (important for "use only this context")
- Same speed as 3.5-turbo

## Implementation

### File: `backend/app/services/llm_service.py`

### LLM Methods

| Method | Purpose | Temperature | Cached |
|--------|---------|-------------|--------|
| `rephrase_symptom_check()` | Ask about symptoms naturally | 0.3 | Yes |
| `rephrase_followup_question()` | Ask follow-up questions naturally | 0.3 | Yes |
| `parse_yes_no_answer()` | Parse yes/no responses | 0.0 | No |
| `parse_answer()` | Parse structured answers | 0.0 | No |
| `format_recommendations_intro()` | Natural intro for recommendations | 0.3 | Yes |
| `answer_followup_question()` | Answer questions after recommendations | 0.3 | No |

### New Method: `answer_followup_question()`

```python
def answer_followup_question(
    user_question: str,
    health_issue_name: str,
    confirmed_symptoms: list[str],
    remedies: list[dict],
    products: list[dict]
) -> str:
```

**System Prompt:**
```
You are a friendly health assistant answering follow-up questions.

CRITICAL RULES:
- ONLY use information from the provided context
- If the answer is not in the context, say "I don't have information about that"
- Do NOT make up medical information
- Do NOT diagnose or prescribe
- Be helpful, warm, and conversational
- Keep answers concise (2-4 sentences)
```

## Caching Strategy

### Multi-level Cache (4 levels)

```
Request → Memory Cache → DB Cache → OpenAI API → Static Fallback
            (0ms)         (10ms)      (500ms)       (instant)
```

1. **Memory Cache**: Python dict, fastest, lost on restart
2. **DB Cache**: Supabase `llm_cache` table, survives restarts
3. **OpenAI API**: Generate new response, cache result
4. **Static Fallback**: Hardcoded templates if all else fails

### What Gets Cached

| Type | Cached | Reason |
|------|--------|--------|
| Symptom check questions | Yes | Same question for same symptom |
| Follow-up questions | Yes | Same question text |
| Recommendations intro | Yes | Same health issue + symptoms |
| Yes/No parsing | No | User input varies |
| Answer parsing | No | User input varies |
| Follow-up Q&A | No | Questions are unpredictable |

## Configuration

### Environment Variables

```bash
OPENAI_API_KEY=sk-...          # Required
LLM_MODEL=gpt-4o-mini          # Default: gpt-4o-mini
LLM_TEMPERATURE=0.3            # Default: 0.3
```

### Cache Pre-warming

On server startup:
1. Load existing DB cache into memory (instant)
2. Generate missing cache entries in background (non-blocking)

## Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        CHAT FLOW                                 │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  1. User: "I have a cold"                                       │
│     └── Match health issue in DB                                │
│                                                                  │
│  2. System: Ask about symptoms                                  │
│     └── LLM.rephrase_symptom_check() ← CACHED                   │
│                                                                  │
│  3. User: "yes" / "no"                                          │
│     └── LLM.parse_yes_no_answer() ← NOT CACHED                  │
│                                                                  │
│  4. If yes → Ask follow-up questions                            │
│     └── LLM.rephrase_followup_question() ← CACHED               │
│                                                                  │
│  5. User answers question                                        │
│     └── LLM.parse_answer() ← NOT CACHED                         │
│                                                                  │
│  6. Show recommendations                                         │
│     └── LLM.format_recommendations_intro() ← CACHED             │
│                                                                  │
│  7. User asks follow-up: "How do I use the honey remedy?"       │
│     └── LLM.answer_followup_question() ← NOT CACHED             │
│         (uses session context: health issue, symptoms,           │
│          remedies, products from DB)                            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Key Principles

1. **LLM is for presentation, not content generation**
   - All medical info comes from database
   - LLM only rephrases and answers from context

2. **Grounded responses only**
   - Strict system prompts enforce using only provided data
   - "I don't have that information" is acceptable

3. **Cost optimization**
   - Cache predictable responses (symptom questions)
   - Don't cache unpredictable responses (user input parsing)
   - Use cheapest model that's good enough (gpt-4o-mini)

4. **Graceful degradation**
   - Static fallbacks if LLM fails
   - App works even without OpenAI API
