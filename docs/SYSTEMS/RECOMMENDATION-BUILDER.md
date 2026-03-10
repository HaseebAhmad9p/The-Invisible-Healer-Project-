# Recommendation Builder System

## Purpose

The Recommendation Builder creates a **DECISION SUMMARY**, not an educational document. It follows a strict 4-layer architecture that tells users WHY they're seeing specific recommendations, without overwhelming them with product details.

## Core Philosophy

### What It IS
- A decision summary showing WHY each recommendation was chosen
- Structured data that frontends can render directly
- Context-aware based on confirmed symptoms

### What It Is NOT
- NOT a product catalog with definitions
- NOT an ingredient list
- NOT dosage instructions (those are in product profiles)
- NOT "what is this product" explanations

## 4-Layer Architecture

```
+------------------------------------------+
|  LAYER 1: Context Anchor                 |
|  - Condition name                        |
|  - Brief 1-sentence summary              |
+------------------------------------------+
           |
           v
+------------------------------------------+
|  LAYER 2: Logic Bridge                   |
|  - Confirmed symptoms list               |
|  - WHY this plan was created (LLM)       |
+------------------------------------------+
           |
           v
+------------------------------------------+
|  LAYER 3: Recommendations                |
|  +--------------------------------------+|
|  | 3A: Baseline Products               ||
|  | - Product name + WHY bullets        ||
|  +--------------------------------------+|
|  | 3B: Symptom-Targeted Products       ||
|  | - Per symptom: why it matters +     ||
|  |   what products help                ||
|  +--------------------------------------+|
|  | 3C: Baseline Remedies               ||
|  | - Remedy name + instructions        ||
|  +--------------------------------------+|
+------------------------------------------+
           |
           v
+------------------------------------------+
|  LAYER 4: Safety Footer                  |
|  - Red flag warnings (if any)            |
|  - Default safety message                |
+------------------------------------------+
```

## Layer Details

### Layer 1: Context Anchor

**Purpose**: Briefly ground the user in what condition is being addressed.

```python
{
    "condition_name": "Type 2 Diabetes",
    "brief_summary": "A metabolic condition affecting blood sugar regulation..."
}
```

**Rules**:
- MAX 200 characters for summary
- NO detailed explanation
- Just the anchor point

### Layer 2: Logic Bridge

**Purpose**: Explain HOW recommendations were chosen based on user's symptoms.

```python
{
    "confirmed_symptom_names": ["Fatigue", "Frequent Urination", "Blurred Vision"],
    "symptom_count": 3,
    "condition_name": "Type 2 Diabetes",
    "bridge_paragraph": "Based on your Type 2 Diabetes and the symptoms you've confirmed..."
}
```

**Bridge Paragraph Rules**:
- 2-3 sentences MAX
- Conversational and warm
- Mentions symptoms briefly
- States plan addresses both condition AND specific symptoms
- Does NOT list products or remedies
- Under 50 words

### Layer 3A: Baseline Products

**Purpose**: Show condition-level product recommendations with WHY bullets.

```python
{
    "product_name": "Blood Sugar Balance",
    "product_id": "prod_123",
    "why_recommended": [
        "Supports healthy glucose metabolism",
        "Helps maintain insulin sensitivity",
        "Promotes stable energy levels"
    ]
}
```

**WHY Bullet Rules**:
- 2-4 bullets per product
- Each bullet answers: "What system does this support?" or "How does this help?"
- DO NOT define what the product is
- DO NOT list ingredients
- DO NOT mention dosages
- DO NOT say "this product contains..."
- Keep each bullet under 15 words
- Use action words: "Supports", "Helps regulate", "Addresses", "Promotes"

### Layer 3B: Symptom-Targeted Products

**Purpose**: For each confirmed symptom, explain why it matters and what helps.

```python
{
    "symptom_name": "Fatigue",
    "symptom_id": "sym_456",
    "user_context": "I feel tired especially after meals",
    "why_it_matters": "Fatigue in Type 2 Diabetes often indicates blood sugar fluctuations...",
    "recommended_support": [
        {"product_name": "Energy Support Formula", "product_id": "prod_789"}
    ]
}
```

**Why It Matters Rules**:
- 1-2 sentences explaining symptom → condition connection
- Does NOT list products
- Does NOT give treatment advice
- Under 40 words
- Informative but not alarming

### Layer 3C: Baseline Remedies

**Purpose**: Show lifestyle/home remedies with brief instructions.

```python
{
    "remedy_name": "Cinnamon Tea",
    "remedy_id": "rem_321",
    "instructions": "Add 1/2 tsp cinnamon to warm water, drink before meals",
    "duration": "Daily for 4 weeks",
    "action_type": "dietary"
}
```

**Rules**:
- NO mechanism essays
- Just name, instructions, duration
- Actionable format

### Layer 4: Safety Footer

**Purpose**: Red flags and safety guidance.

```python
{
    "has_red_flags": true,
    "red_flags": [
        {"urgency": "high", "message": "Seek immediate care if blood sugar exceeds 400 mg/dL"}
    ],
    "default_safety_message": "If you experience severe or worsening symptoms, seek medical care."
}
```

## Feature Flag

Enable with:
```
USE_STRUCTURED_RECOMMENDATIONS=true
```

## Output Format

### Structured Dict (for frontend rendering)
```python
{
    "layer_1_context": {...},
    "layer_2_logic": {...},
    "layer_3_recommendations": {
        "baseline_products": [...],
        "symptom_targeted": [...],
        "remedies": [...]
    },
    "layer_4_safety": {...}
}
```

### Text Format (for chat display)
```markdown
## Recommendations for Type 2 Diabetes

Based on your condition and symptoms including fatigue and frequent urination,
this plan includes baseline support plus targeted support for your specific symptoms.

### Recommended Products

**Blood Sugar Balance**
- Supports healthy glucose metabolism
- Helps maintain insulin sensitivity
[View product](/products/prod_123)

### Symptom-Specific Support

**Fatigue**
_Your description: I feel tired especially after meals_
Fatigue in Type 2 Diabetes often indicates blood sugar fluctuations...
Recommended:
- [Energy Support Formula](/products/prod_789)

### Home Remedies

**Cinnamon Tea**
- Add 1/2 tsp cinnamon to warm water, drink before meals
- Duration: Daily for 4 weeks
[View remedy](/remedies/rem_321)

---
_If you experience severe or worsening symptoms, seek medical care._
```

## Key Files

- `backend/app/services/chat/recommendation_builder.py` - Main builder
- `backend/app/services/chat/recommendation_service.py` - Integration

## Functions

### Main Entry Point
```python
def build_recommendation_panel(session: dict) -> dict:
    """Build complete 4-layer recommendation panel."""
```

### Layer Builders
```python
def _build_context_anchor(session: dict) -> dict
def _build_logic_bridge(session: dict) -> dict
def _generate_bridge_paragraph(logic_data: dict) -> str
def _build_baseline_products_layer(session: dict) -> list[dict]
def _build_symptom_targeted_layer(session: dict) -> list[dict]
def _build_remedies_layer(session: dict) -> list[dict]
def _build_safety_footer(session: dict) -> dict
```

### LLM Generation
```python
def _generate_product_why_bullets(product_name, condition_name, relationship_doc, ingredient_summaries) -> list[str]
def _generate_symptom_why_matters(symptom_name, condition_name, relationship_doc, user_context) -> str
```

### Text Formatter
```python
def format_recommendation_as_text(panel: dict) -> str:
    """Convert structured panel to readable markdown."""
```

## Data Sources

The builder pulls from session data:
- `session["health_issue"]` - Condition info
- `session["confirmed_symptoms"]` - User-confirmed symptoms
- `session["health_issue"]["baseline_product_ids"]` - Product IDs
- `session["health_issue"]["baseline_product_docs"]` - Product documentation
- `session["health_issue"]["baseline_remedy_ids"]` - Remedy IDs
- `session["health_issue"]["red_flag_ids"]` - Safety warnings

## Benefits

1. **User-Centric**: Tells users WHY, not WHAT
2. **Structured**: Frontend can render each layer independently
3. **Personalized**: Reflects user's confirmed symptoms
4. **Safe**: Red flags appear prominently
5. **Actionable**: Clear links to detailed product/remedy pages
6. **Non-Overwhelming**: Avoids information dump
