# LLM Integration - Case 1: User Knows Health Issue

## Core Principle

**The LLM is a TRANSLATOR, not a DOCTOR.**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         LLM ROLE IN CASE 1                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  DATABASE                          LLM                          USER        │
│  (Source of Truth)                 (Translator)                 (Natural)   │
│                                                                             │
│  "How long has this     ───────►  "How long have you    ───────►  "About   │
│   symptom been                     been experiencing              3 days"  │
│   present?"                        this cough?"                            │
│                                                                             │
│  All medical knowledge             Makes it natural               Natural  │
│  comes from DB                     and conversational              speech  │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## LLM Tasks in Case 1

The LLM has exactly 4 jobs:

| Task | Input | Output |
|------|-------|--------|
| 1. Acknowledge health issue | Health issue name, first symptom | Opening message |
| 2. Ask about symptom | Symptom name | "Do you have [symptom]?" |
| 3. Ask follow-up question | Question from DB | Natural rephrasing |
| 4. Format recommendations | Products, remedies, answers | Final recommendation text |

Plus one extraction task:
| Task | Input | Output |
|------|-------|--------|
| 5. Extract answer | User response, question type | Structured JSON |

## System Prompt

```python
SYSTEM_PROMPT = """You are a friendly health assistant for The Invisible Healer.

YOUR ROLE:
- Help users understand their symptoms
- Ask questions naturally and conversationally
- Format recommendations clearly

CRITICAL RULES:
1. ONLY ask the questions provided to you - do not make up questions
2. ONLY recommend products/remedies provided to you - do not make up treatments
3. Keep responses SHORT - 1-3 sentences maximum
4. Be warm but professional
5. Do not diagnose or provide medical advice beyond what's given

You are translating database content into natural conversation.
You are NOT creating medical content."""
```

## Task 1: Acknowledge Health Issue + First Symptom

**When:** User states their health issue

**Input to LLM:**
```python
context = f"""
The user has stated they have: {health_issue.name}

Your task: Acknowledge this and ask about the first symptom.

SYMPTOM TO ASK ABOUT: {first_symptom.name}
SYMPTOM DESCRIPTION: {first_symptom.overview}

Generate a response that:
1. Briefly acknowledges their condition (1 sentence)
2. Asks if they're experiencing this symptom

Keep it under 3 sentences total.
"""
```

**Example:**

Input:
- Health issue: Common Cold
- First symptom: Cough

LLM Output:
```
"I understand you're dealing with a cold. Let me ask you a few questions to better help you. Are you experiencing a cough?"
```

## Task 2: Ask About Symptom

**When:** Moving to check the next symptom

**Input to LLM:**
```python
context = f"""
Ask if the user is experiencing this symptom.

SYMPTOM: {symptom.name}
DESCRIPTION: {symptom.overview}

Generate a brief question (1 sentence) asking if they have this symptom.
"""
```

**Example:**

Input:
- Symptom: Runny Nose

LLM Output:
```
"Are you experiencing a runny nose or nasal congestion?"
```

## Task 3: Ask Follow-up Question

**When:** User confirmed they have a symptom, now asking specific questions

**Input to LLM:**
```python
context = f"""
Ask this follow-up question about their {symptom.name}.

QUESTION FROM DATABASE: {question.text}
QUESTION TYPE: {question.type}
{f"OPTIONS: {question.options}" if question.options else ""}
{f"UNITS: {question.units}" if question.units else ""}

Rephrase this question naturally. Keep it to 1-2 sentences.
If there are options, present them clearly.
"""
```

**Examples:**

**Duration Question:**
```
DB: "How long has this symptom been present?"
LLM: "How long have you been experiencing this cough?"
```

**Scale Question:**
```
DB: "How severe is it on a scale of 1-10?"
LLM: "On a scale of 1 to 10, with 10 being the worst, how severe is your cough?"
```

**Single Choice Question:**
```
DB: "Is the cough dry or producing mucus?"
Options: ["Dry", "Some mucus", "Lots of mucus"]
LLM: "Would you describe your cough as dry, or are you bringing up some mucus?"
```

**Yes/No Question:**
```
DB: "Does it hurt to swallow?"
LLM: "Does swallowing cause any pain or discomfort?"
```

## Task 4: Format Recommendations

**When:** All symptoms checked, generating final response

**Input to LLM:**
```python
context = f"""
Format recommendations for the user.

HEALTH ISSUE: {health_issue.name}

BASELINE (everyone with {health_issue.name} gets these):
PRODUCTS:
{format_products(baseline_products)}

REMEDIES:
{format_remedies(baseline_remedies)}

SYMPTOM-SPECIFIC (based on their confirmed symptoms):
{format_symptom_specific(symptom_recommendations)}

Format these into a clear, helpful response:
1. Start with general recommendations for their condition
2. Add specific recommendations for their symptoms
3. Include any warnings from the products
4. End with a brief note to see a doctor if symptoms worsen

Keep it organized and easy to read.
"""
```

**Example Output:**
```
"Based on our conversation, here are my recommendations for your cold:

**General Care:**
• Acetaminophen 500mg - Take every 6-8 hours as needed for pain or fever
  (Do not exceed 3000mg per day)
• Rest - Make sure to get plenty of sleep
• Stay hydrated - Drink plenty of fluids

**For Your Specific Symptoms:**
• For your dry cough (moderate severity): Try honey in warm water or tea.
  Avoid irritants like smoke.
• For your runny nose: A saline nasal spray can help clear congestion.

⚠️ If your symptoms worsen or don't improve within 7-10 days, please consult
a healthcare provider."
```

## Task 5: Extract Structured Answer

**When:** User responds to a question, need to extract structured data

**Input to LLM:**
```python
extraction_prompt = f"""
Extract the user's answer into JSON format.

QUESTION ASKED: {question.text}
QUESTION TYPE: {question.type}
{f"VALID OPTIONS: {question.options}" if question.options else ""}
USER RESPONSE: {user_response}

Return ONLY valid JSON, no explanation.

Examples by type:
- yes_no: {{"value": true}} or {{"value": false}}
- scale_1_10: {{"value": 7}}
- duration: {{"value": 3, "unit": "days"}}
- single_choice: {{"value": "Option text exactly as provided"}}
- free_text: {{"value": "user's text"}}
"""
```

**Examples:**

```
Question: "How long have you had this cough?"
Type: duration
User: "About 3 days now, started on Monday"

Extracted: {"value": 3, "unit": "days"}
```

```
Question: "How severe is it, 1-10?"
Type: scale_1_10
User: "Pretty bad, I'd say 7 or 8"

Extracted: {"value": 7}
```

```
Question: "Is it dry or producing mucus?"
Type: single_choice
Options: ["Dry", "Some mucus", "Lots of mucus"]
User: "Dry cough, no phlegm"

Extracted: {"value": "Dry"}
```

## OpenAI API Configuration

```python
# For conversation (Tasks 1-4)
CONVERSATION_CONFIG = {
    "model": "gpt-4o-mini",    # Fast and cheap
    "temperature": 0.3,         # Low for consistency
    "max_tokens": 300,          # Keep responses short
}

# For extraction (Task 5)
EXTRACTION_CONFIG = {
    "model": "gpt-4o-mini",
    "temperature": 0.1,         # Very low for accuracy
    "max_tokens": 100,          # JSON is short
}
```

## LLM Service Implementation

```python
class LLMService:
    def __init__(self):
        self.model = "gpt-4o-mini"

    def acknowledge_and_ask_first(
        self,
        health_issue_name: str,
        symptom_name: str,
        symptom_overview: str
    ) -> str:
        """Task 1: Acknowledge health issue and ask first symptom."""

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"""
The user has: {health_issue_name}

Acknowledge briefly and ask about: {symptom_name}
Description: {symptom_overview}

Keep response under 3 sentences.
"""}
        ]

        return self._call_openai(messages, temperature=0.3)

    def ask_symptom_check(self, symptom_name: str) -> str:
        """Task 2: Ask about a symptom."""

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"""
Ask if the user has: {symptom_name}

One sentence only.
"""}
        ]

        return self._call_openai(messages, temperature=0.3)

    def rephrase_question(
        self,
        symptom_name: str,
        question_text: str,
        question_type: str,
        options: list = None
    ) -> str:
        """Task 3: Rephrase a database question naturally."""

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"""
Rephrase this question about their {symptom_name}:

Question: {question_text}
Type: {question_type}
{f"Options: {options}" if options else ""}

Keep it to 1-2 sentences. Be natural.
"""}
        ]

        return self._call_openai(messages, temperature=0.3)

    def format_recommendations(
        self,
        health_issue_name: str,
        baseline_products: list,
        baseline_remedies: list,
        symptom_specific: list
    ) -> str:
        """Task 4: Format final recommendations."""

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"""
Format recommendations for {health_issue_name}.

BASELINE PRODUCTS:
{self._format_products(baseline_products)}

BASELINE REMEDIES:
{self._format_remedies(baseline_remedies)}

SYMPTOM-SPECIFIC:
{self._format_symptom_recs(symptom_specific)}

Organize clearly. Include warnings. End with doctor note.
"""}
        ]

        return self._call_openai(messages, temperature=0.3, max_tokens=500)

    def extract_answer(
        self,
        question_text: str,
        question_type: str,
        options: list,
        user_response: str
    ) -> dict:
        """Task 5: Extract structured answer from natural language."""

        messages = [
            {"role": "user", "content": f"""
Extract answer as JSON only.

Question: {question_text}
Type: {question_type}
{f"Options: {options}" if options else ""}
User said: {user_response}

Return JSON only. Examples:
- duration: {{"value": 3, "unit": "days"}}
- scale_1_10: {{"value": 7}}
- single_choice: {{"value": "exact option text"}}
- yes_no: {{"value": true}}
"""}
        ]

        response = self._call_openai(messages, temperature=0.1, max_tokens=100)

        try:
            return json.loads(response)
        except:
            return {"value": user_response, "parse_error": True}

    def _call_openai(
        self,
        messages: list,
        temperature: float = 0.3,
        max_tokens: int = 300
    ) -> str:
        response = openai.ChatCompletion.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
```

## Error Handling

```python
def call_llm_with_fallback(
    llm_function: Callable,
    fallback_text: str,
    *args, **kwargs
) -> str:
    """Call LLM with fallback to raw text on error."""

    try:
        return llm_function(*args, **kwargs)
    except openai.RateLimitError:
        time.sleep(1)
        try:
            return llm_function(*args, **kwargs)
        except:
            return fallback_text
    except Exception as e:
        logger.error(f"LLM error: {e}")
        return fallback_text
```

**Fallback examples:**
```python
# If LLM fails for symptom check
fallback = f"Are you experiencing {symptom.name}?"

# If LLM fails for question
fallback = question.text

# If LLM fails for recommendations
fallback = format_recommendations_simple(products, remedies)
```

## Token Usage Estimation

| Task | Tokens (approx) | Cost (GPT-4o-mini) |
|------|-----------------|-------------------|
| Acknowledge + first symptom | ~200 | $0.00003 |
| Ask symptom check | ~100 | $0.000015 |
| Rephrase question | ~150 | $0.000022 |
| Format recommendations | ~600 | $0.00009 |
| Extract answer | ~150 | $0.000022 |

**Per complete conversation (3 symptoms, 4 questions each):**
- ~15 LLM calls
- ~2500 tokens
- ~$0.0004 (less than 1 cent)
