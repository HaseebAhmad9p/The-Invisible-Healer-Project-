# 03 How It Works - Symptoms

## Admin CRUD
- Route: `backend/app/admin/routes/symptoms.py`
- Includes reverse lookup endpoints:
  - linked products
  - linked remedies
  - linked red flags

## Validation
- `validate_symptom_references` enforces:
  - category exists
  - linked product/remedy IDs exist
  - no duplicate linked IDs

## End-User APIs
- Catalog route: `backend/app/api/v1/catalog.py`
- `/symptoms` supports search by name/synonyms/patient phrases.
- `/symptoms/{id}` returns detail content.

## Chat Runtime
- Symptoms are loaded from health issue links and sorted by hallmark+weight.
- Confirmed symptoms + question outcomes drive product/remedy selection.
- Dispatcher nuance: when the first user message matches a symptom, current `flow_dispatcher` primes Case 1 using a derived health issue context instead of invoking standalone Case 2 symptom-product flow.
