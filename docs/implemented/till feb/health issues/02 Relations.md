# 02 Relations - Health Issues

## Direct Relations
- `health_issue -> disease_symptoms` (required, at least one symptom)
- `health_issue -> baseline_product_ids`
- `health_issue -> baseline_remedy_ids`
- `health_issue -> red_flag_ids`
- `health_issue -> health_issue_foods` (include/avoid)

## Documented Relation Layers
- HI <-> Symptom documentation (`doc_hi_sym_*`)
- HI <-> Symptom <-> Product ingredient docs (`doc_ingredient_chunks`)
- HI <-> Symptom <-> Remedy docs (`doc_remedy_chunks`)
- HI baseline product/remedy docs (`baseline_*_docs`)

## Doctor Relation
- Health issue does not own doctors directly.
- Doctors carry `health_issue_ids`, and health-issue-specific doctor suggestions are resolved from doctor side.
