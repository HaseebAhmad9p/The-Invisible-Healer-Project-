# LLM Router

## Purpose

The LLM Router handles follow-up questions after recommendations.
It does three things:

1. Selects a logical route with `route_question(...)`
2. Fetches grounded data with `fetch_route_data(...)`
3. Formats the answer with `_basic_format(...)` via `format_response(...)`

## Package Structure

```
backend/app/services/chat/llm_router/
├── __init__.py      # Public exports
├── routes.py        # Route definitions and regex patterns
├── routing.py       # Rule-based + LLM routing logic
├── fetchers.py      # Data fetching for each route
├── formatters.py    # Response formatting with citations
└── utils.py         # Text processing utilities
```

### Module Responsibilities

| Module | Purpose |
|--------|---------|
| `routes.py` | Defines `AVAILABLE_ROUTES` dict, regex patterns for rule-based routing |
| `routing.py` | `route_question()` - determines route via rule-based fast path or LLM fallback |
| `fetchers.py` | `fetch_route_data()` - retrieves grounded data from orchestrator |
| `formatters.py` | `format_response()` - formats data with minimal connecting phrases and citations |
| `utils.py` | Text normalization, entity matching, HTML cleaning helpers |

### Public API

```python
from app.services.chat.llm_router import (
    route_question,      # Route a question to appropriate handler
    fetch_route_data,    # Fetch data for a route
    format_response,     # Format data into response with citations
    AVAILABLE_ROUTES,    # Route definitions dict
)
```

## Routing Strategy

### Two-Phase Routing

1. **Rule-based fast path** (`_rule_based_route`): Deterministic regex matching for common patterns
2. **LLM fallback**: When rules don't match, uses GPT to analyze and route

### Session Context Tracking

The router tracks conversation context:
- `last_mentioned_product` - Most recently discussed product
- `last_mentioned_remedy` - Most recently discussed remedy
- `last_mentioned_focus` - "product" or "remedy" for pronoun resolution

This allows natural follow-ups like "How does it work?" to resolve correctly.

## Active Route Keys (18 routes)

| Route | Description | Required Params |
|-------|-------------|-----------------|
| `symptom_disease_relationship` | Why symptom is linked to condition | `symptom_name` |
| `product_disease_relationship` | How product helps condition | `product_name` |
| `baseline_products` | List recommended products | - |
| `baseline_remedies` | List recommended remedies | - |
| `product_details` | Dosage, warnings, ingredients | `product_name` |
| `product_ingredients_list` | All ingredients with brief benefits | `product_name` |
| `specific_ingredient_benefit` | Detailed info on one ingredient | `product_name`, `ingredient_name` |
| `product_symptom_relationship` | How product helps specific symptom | `product_name`, `symptom_name` |
| `remedy_disease_relationship` | Why remedy helps condition | `remedy_name` |
| `remedy_symptom_relationship` | How remedy helps specific symptom | `remedy_name`, `symptom_name` |
| `remedy_details` | Instructions, duration, warnings | `remedy_name` |
| `condition_overview` | General info about condition | - |
| `symptom_overview` | Basic symptom information | `symptom_name` |
| `confirmed_symptoms_list` | User's confirmed symptoms | - |
| `red_flags` | Warning signs for medical attention | - |
| `food_recommendations` | Foods to eat or avoid | - |
| `reset_session` | Reset conversation | - |
| `unknown` | Fallback route | - |

## Response Formatting Rules

`_basic_format(...)` is intentionally lightweight:

- Uses short connector text (no heavy rewriting)
- Uses markdown links for entity citations where IDs exist
- Adds a `Source:` line for relationship/detail routes
- Falls back to plain labels when IDs are unavailable

### Citation Patterns

- Health issue: `/health-issues/{id}`
- Symptom: `/symptoms/{id}`
- Product: `/products/{id}`
- Remedy: `/remedies/{id}`
- Foods: `/foods/{id}`
- Red flags anchor: `/health-issues/{id}#red-flags`
- Diet anchor: `/health-issues/{id}#diet`

## Data Requirements for Citations

Fetchers now include IDs needed for citations in formatted responses:

- `symptom_id`, `health_issue_id` on symptom-condition routes
- `product_id`, `health_issue_id` on product-condition routes
- `product_id`, `symptom_id`, `health_issue_id` on product-symptom routes
- `remedy_id`, `health_issue_id` on remedy-condition routes
- `health_issue_id` on food and red-flag routes

## Integration Points

The router is used by:

**Post-Recommendation Service** (`post_recomendation_service.py`):
```python
from .llm_router import route_question, fetch_route_data, format_response

# 1. Route the question
routing_result = route_question(user_question, session_context)

# 2. Fetch grounded data
data = fetch_route_data(routing_result["route"], routing_result["params"], session_context)

# 3. Format with citations
response = format_response(routing_result["route"], data)
```

**Recommendation Builder** (`recommendation_builder.py`):
```python
from .llm_router import _get_dataset, _fetch_by_ids, _find_item_by_name
# Uses internal helpers for data access
```

**Follow-up Pipeline** (`followup_pipeline.py`):
```python
from .llm_router import fetch_route_data
# Uses fetcher for enhanced pipeline with citations
```

