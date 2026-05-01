# Data Relationships

## Overview

This document describes how health issue data relates to products, symptoms, ingredients, and documentation throughout the system.

## Entity Relationships

```
                    +------------------+
                    |  Health Issue    |
                    |  (Disease)       |
                    +--------+---------+
                             |
         +-------------------+-------------------+
         |                   |                   |
         v                   v                   v
+----------------+   +----------------+   +----------------+
| Baseline       |   | Related        |   | Baseline       |
| Products       |   | Symptoms       |   | Remedies       |
+-------+--------+   +-------+--------+   +----------------+
        |                    |
        v                    v
+----------------+   +----------------+
| Ingredient     |   | Symptom-Level  |
| Chunks         |   | Products       |
+----------------+   +----------------+
```

## Health Issue Structure

```json
{
  "id": "hi_diabetes_type2",
  "name": "Type 2 Diabetes",
  "overview": "A metabolic condition...",
  "category_id": "cat_metabolic",

  "baseline_product_ids": ["prod_1", "prod_2"],
  "baseline_product_docs": [...],

  "baseline_remedy_ids": ["rem_1", "rem_2"],
  "baseline_remedy_docs": [...],

  "red_flag_ids": ["rf_1", "rf_2"]
}
```

## Baseline Product Documentation

Each baseline product has documentation explaining WHY it's recommended for this specific health issue.

```json
{
  "baseline_product_docs": [
    {
      "product_id": "prod_1",
      "product_name": "Blood Sugar Balance",
      "doc_html": "<p>Comprehensive support for...</p>",
      "doc_text": "Comprehensive support for...",
      "dosage": "2 capsules daily",
      "ingredient_chunks": [
        {
          "ingredient": "Berberine",
          "amount": "500mg",
          "doc_html": "<p>Helps activate AMPK...</p>",
          "doc_text": "Helps activate AMPK..."
        },
        {
          "ingredient": "Chromium",
          "amount": "200mcg",
          "doc_html": "<p>Supports insulin receptor...</p>",
          "doc_text": "Supports insulin receptor..."
        }
      ]
    }
  ]
}
```

### Ingredient Documentation Path

```
Health Issue
  └── baseline_product_docs[]
        └── ingredient_chunks[]
              ├── ingredient (name)
              ├── amount
              └── doc_text (HOW this ingredient helps THIS condition)
```

**Important**: The ingredient doc_text explains how that specific ingredient helps with THIS specific health issue, not general ingredient information.

## Disease-Symptom Relationships

The `disease_symptoms` dataset links health issues to symptoms with relationship documentation.

```json
{
  "disease_id": "hi_diabetes_type2",
  "symptom_id": "sym_fatigue",
  "weight": 0.8,
  "is_hallmark": false,
  "typical": "common",

  "doc_hi_sym_html": "<p>Fatigue in diabetes occurs because...</p>",
  "doc_hi_sym_text": "Fatigue in diabetes occurs because...",

  "doc_ingredient_chunks": [
    {
      "product_id": "prod_energy",
      "product_name": "Energy Support",
      "ingredients": [...],
      "dosage": "1 capsule morning"
    }
  ]
}
```

### Symptom-Specific Product Path

```
Disease-Symptom Link
  └── doc_ingredient_chunks[]
        └── product_id (symptom-specific product)
              └── ingredients[] (how each helps THIS symptom)
```

## Navigation Paths

### Path 1: Condition → Product → Why
```
/health-issues/{id}
  → baseline_products[]
    → baseline_product_docs[].doc_text
```

### Path 2: Condition → Product → Ingredient → Why
```
/health-issues/{id}
  → baseline_product_docs[]
    → ingredient_chunks[]
      → doc_text (ingredient-specific for this condition)
```

### Path 3: Condition → Symptom → Why
```
/health-issues/{id}
  → related_symptoms[]
    → doc_hi_sym_text (symptom-condition relationship)
```

### Path 4: Condition → Symptom → Product
```
/health-issues/{id}
  → related_symptoms[]
    → doc_ingredient_chunks[]
      → product_id (symptom-targeted product)
```

## LLM Router Routes by Data Path

| Route | Data Path |
|-------|-----------|
| `condition_overview` | health_issue.overview |
| `why_product_recommended` | baseline_product_docs[].doc_text |
| `product_ingredients_list` | baseline_product_docs[].ingredient_chunks[] |
| `specific_ingredient_benefit` | baseline_product_docs[].ingredient_chunks[].doc_text |
| `all_baseline_products` | baseline_products[] |
| `symptom_explanation` | related_symptoms[].doc_hi_sym_text |
| `symptom_product_recommendation` | related_symptoms[].doc_ingredient_chunks[] |
| `all_symptoms_list` | related_symptoms[] |
| `remedy_instructions` | baseline_remedy_docs[] |
| `all_remedies_list` | baseline_remedies[] |
| `red_flags_safety` | red_flags[] |
| `foods_dietary` | foods_to_include[], foods_to_avoid[] |

## API Response Structure

### GET /health-issues/{id}

Returns complete health issue with all relationships:

```typescript
interface HealthIssueDetail {
  id: string;
  name: string;
  overview: string;
  content_html?: string;
  content_text?: string;

  // Category
  category_id: string;
  category_name?: string;
  category_doc_html?: string;
  category_doc_text?: string;

  // Products
  baseline_product_ids: string[];
  baseline_products: LinkedEntity[];
  baseline_product_docs: BaselineProductDocDetail[];

  // Remedies
  baseline_remedy_ids: string[];
  baseline_remedies: LinkedEntity[];
  baseline_remedy_docs: BaselineRemedyDocDetail[];

  // Symptoms
  related_symptoms: HealthIssueRelatedSymptom[];

  // Safety
  red_flag_ids: string[];
  red_flags: LinkedEntity[];

  // Diet
  foods_to_include: LinkedEntity[];
  foods_to_avoid: LinkedEntity[];
}
```

## Data Entry Guidelines

### When Adding a New Health Issue

1. Create the health issue record with overview
2. Link baseline products (condition-level support)
3. **Create baseline_product_docs** with:
   - Product-level doc_text explaining why this product helps this condition
   - ingredient_chunks with per-ingredient doc_text
4. Link baseline remedies
5. Create disease_symptoms links with:
   - doc_hi_sym_text explaining symptom-condition relationship
   - doc_ingredient_chunks for symptom-specific products
6. Link red flags

### Documentation Quality Rules

1. **Product doc_text**: Explain WHY this product is recommended (not what it is)
2. **Ingredient doc_text**: Explain HOW this ingredient helps THIS condition (mechanism)
3. **Symptom doc_hi_sym_text**: Explain WHY this symptom occurs in THIS condition
4. Keep documentation focused and actionable
