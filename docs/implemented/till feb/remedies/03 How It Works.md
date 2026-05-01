# 03 How It Works - Remedies

## Admin CRUD
- Route: `backend/app/admin/routes/remedies.py`
- Supports filtering by category/symptom.

## Validation
- `validate_remedy_references` enforces:
  - category exists
  - instructions required
  - action_type is from allowed set

## End-User APIs
- Catalog route: `backend/app/api/v1/catalog.py`
- `/remedies` list + search
- `/remedies/{id}` detail with reverse-linked symptoms

## Recommendation Runtime
- Baseline and symptom-targeted remedies are merged into preview/output.
- Symptom and disease-symptom docs are used for rationale text.
