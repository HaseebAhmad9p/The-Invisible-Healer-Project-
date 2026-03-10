# Follow-up Logic Implementation

Date: 2026-02-10  
Status: Implemented

## Scope
Applied the routing and response rules from:

- `docs/plans/followup-data-routes-qna.md`

to active follow-up logic in backend chat services.

## Canonical Route Model
The follow-up system now treats these as canonical route names:

1. `health_issue_overview`
2. `hi_symptom_relationship`
3. `hi_product_formulation`
4. `symptom_product_direct`
5. `hi_symptom_rec_products`
6. `food_recommendations`
7. Existing detail routes:
`product_details`, `product_ingredients_list`, `specific_ingredient_benefit`,
`remedy_*`, `confirmed_symptoms_list`, `symptom_overview`, `red_flags`

Legacy route names are still accepted through aliases:

- `condition_overview` -> `health_issue_overview`
- `symptom_disease_relationship` -> `hi_symptom_relationship`
- `product_disease_relationship` -> `hi_product_formulation`
- `product_symptom_relationship` -> `symptom_product_direct`

## Applied Behavior Rules

1. Symptom-first explanation order for product-disease follow-up:
- First: symptom-level mechanism (`Symptom<->Product` / `HI<->Symptom_Rec_Products`)
- Then: disease continuation (`HI<->Product + formulation`) when asked

2. Ingredient-level disease questions use the same order:
- `symptom -> product -> ingredient`
- then `health issue -> symptom -> product -> ingredient` continuation

3. Adaptive response depth is enabled:
- Normal by default
- Deep when question asks for why/how/details/repeat explanation

4. Dosage priority for product guidance:
- Priority 1: `HI->Symptom->Product` dosage
- Priority 2: direct `Symptom->Product` dosage
- Priority 3: product baseline dosage

5. Health issue and symptom overviews include:
- Basic overview
- Detailed content

6. Food routing uses HI<->Food relationship links:
- `relationship_type` (`include` / `avoid`)
- Includes per-link relationship documentation text

7. Product resolution now includes symptom-targeted products, not only baseline products.

## Files Updated

1. `backend/app/services/chat/llm_router/routes.py`
- Canonical route set and alias normalization

2. `backend/app/services/chat/llm_router/routing.py`
- Rule-based routing updates for canonical routes
- Adaptive depth and condition-context flags
- Added symptom-targeted product resolution support

3. `backend/app/services/chat/llm_router/fetchers.py`
- Canonical route dispatch
- Health issue/symptom detailed overview fields
- Dosage-priority logic
- Ingredient list support for symptom-targeted products
- Correct food include/avoid mapping via HI food links

4. `backend/app/services/chat/llm_router/formatters.py`
- Canonical route formatting
- Adaptive detail formatting
- Enforced symptom-first then disease continuation in responses

5. `backend/app/services/chat/post_recomendation_service.py`
- Passes route params into formatter context
- Stores `last_mentioned_symptom`
- Hydrates disease continuation data for symptom-product follow-up

6. `backend/app/services/chat/followup/pipeline.py`
- Aligned allowed route names and route descriptions to canonical model

## Validation Performed

1. Syntax checks:
- `python3 -m py_compile` on all updated follow-up modules

2. Runtime smoke checks (local scripted):
- Condition overview question
- Product + symptom + diabetes question
- Ingredient + disease question for symptom-targeted product
- Food eat/avoid question

3. Test suite status:
- `pytest` unavailable in environment (`command not found`)

## Notes

1. Route labels are internal and not shown as route names in user-facing responses.
2. Existing legacy route calls remain compatible through alias normalization.
3. Response fidelity update (2026-02-10):
- Key follow-up routes now prioritize source text with light trimming instead of heavy summary rewriting.
- Output style targets roughly 70-80% source phrasing and 20-30% connective phrasing.
- Trivial symptom context markers (`yes/no/_yes_/_no_`) are suppressed from displayed answers.
- Link label sanitization removes markdown wrappers from stored names (e.g., `**Name**` -> `Name`).
- Relationship phrase coverage includes: `to do with`, `have to do with`, `got to do with`.
4. Follow-up personalization + routing defaults (2026-02-10):
- Intro hook adapts to how the user asked (`why`/`how`/`what`/check style), while body data remains source-first.
- LLM-only routing is now default:
  - `USE_RULE_BASED_ROUTER=false` (no regex fast-path)
  - `ALLOW_REGEX_FALLBACK=false` (no regex fallback path)
- Follow-up replies append an educational video CTA when a published `videos` record is linked to the active health issue.
- Orchestrator dataset registry now includes `videos` so follow-up can resolve condition-linked video URLs.
5. Full-doc and symptom continuity update (2026-02-10):
- Follow-up formatter now returns full cleaned doc text by default (`FOLLOWUP_FULL_DOC_RESPONSES=true`) with no trailing `...` truncation.
- Symptom->product route now prioritizes symptom-linked product candidates when product is not explicitly named.
- Pronoun continuation guard added for follow-up prompts like “what product should I use for it”:
  - if last symptom context exists, route is forced to `symptom_product_direct` with that symptom context.
