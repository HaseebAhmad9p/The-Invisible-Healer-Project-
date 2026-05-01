# Database Model

## Purpose

This document explains the core data model, entity tables, and relationship tables used by the system. It covers how data is structured and why certain design choices were made.

## What We Implemented

Core entities:
- health_issues
- symptoms
- remedies
- products
- categories
- red_flags
- foods
- food_categories
- chat_sessions
- chat_messages
- llm_cache

Relationship tables:
- disease_symptoms
- food_symptoms
- health_issue_foods

## How It Works

### Entities

Health issues
- Core fields: name, overview, category_id, aliases, severity, status
- Links: baseline remedies, baseline products, red flags

Symptoms
- Core fields: name, overview, category_id, synonyms, patient_phrases
- Embedded questions (no separate questions table)

Remedies and products
- Core fields: name, category_id, instructions/dosage/warnings
- Linked symptoms embedded as list of ids and metadata

Foods
- Core fields: name, category_id, benefits, risks, tags
- Linked symptoms via food_symptoms

### Relationships (Link Tables)

- disease_symptoms: links health issues to symptoms with weight and flags
- food_symptoms: links foods to symptoms
- health_issue_foods: links health issues to foods with include/avoid

### Diagram (Simplified)

```
health_issues --(disease_symptoms)--> symptoms
health_issues --(health_issue_foods)--> foods
foods         --(food_symptoms)--> symptoms

remedies, products -> linked_symptoms (embedded list)
```

## Why It Exists

- Link tables allow many-to-many relationships without data duplication.
- Embedded symptom questions keep the schema simple and fast for chat flow.
- Clear separation between entities makes admin workflows reliable.

## Key Files

- `backend/app/services/storage/supabase_store.py`
- `backend/app/schemas/admin.py`
- `backend/app/api/v1/catalog.py`
- `backend/app/api/v1/health_issues.py`
