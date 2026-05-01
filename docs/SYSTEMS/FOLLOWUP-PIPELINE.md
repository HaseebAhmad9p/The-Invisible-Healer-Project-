# Follow-Up Pipeline

## Status

There are currently two follow-up paths in the codebase:

1. **Active path (in use):** direct LLM router flow in  
   `backend/app/services/chat/post_recomendation_service.py`
2. **Pipeline module (prepared):** staged orchestration in  
   `backend/app/services/chat/followup_pipeline.py`

This document describes the staged pipeline model and the required response formatting contract.

## Stages

1. **Resolve**
   - Deterministic entity resolution (`this/it/the product`, last mentioned context)
2. **Plan**
   - LLM route planner chooses allowed route calls with budget controls
3. **Execute**
   - Route handlers fetch grounded data and attach citations
4. **Compose**
   - LLM composer merges blocks into final response

## Response Formatting Contract

All stage-3 outputs should follow this structure:

```json
{
  "blocks": [
    {
      "title": "Section title",
      "content": "Short grounded explanation",
      "citations": [
        {"label": "Entity label", "url": "/products/prod_123"}
      ]
    }
  ],
  "entities_used": {
    "product_name": "Blood Sugar Balance",
    "symptom_name": "Fatigue"
  }
}
```

### Citation Requirements

- Every user-facing informational block should include at least one citation
- Exception: purely user-state echoes (for example confirmed symptom list) can omit citations
- URLs should map to library pages:
  - `/health-issues/{id}`
  - `/symptoms/{id}`
  - `/products/{id}`
  - `/remedies/{id}`
  - `/foods/{id}`
  - Anchors where relevant: `#diet`, `#red-flags`

## Active Router Formatter Expectations

For the active direct router (`llm_router.py`), `_basic_format(...)` should:

- Keep explanations concise and layman-friendly
- Prefer direct markdown links to referenced entities
- Append `Source:` lines for detail/relationship routes
- Never invent dosage (only show backend values)

## Guardrails

- Route budget: small questions use fewer routes (anti-dump)
- No hallucinated dosage/instructions
- Keep answers grounded to fetched data
- Safety-first language for red-flag scenarios

