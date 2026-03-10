# 03 How It Works - Health Issues

## Admin CRUD
- Route: `backend/app/admin/routes/health_issues.py`
- Supports create/read/update/delete plus linked symptom and food-link replacement.
- Enforces question-column availability for disease-symptom question payloads.

## Validation Rules
- Route-level checks call `validate_health_issue_references`.
- Enforces:
  - valid category
  - valid red flags/products/remedies/foods IDs
  - at least 1 related symptom
  - valid disease-symptom doc chunk references

## End-User APIs
- Route: `backend/app/api/v1/health_issues.py`
- `/health-issues` returns published suggestions.
- `/health-issues/{id}` returns full detail including related symptoms/docs, baseline docs, foods include/avoid.

## Chat Runtime Usage
- `HealthIssueService.search()` matches issue by name/alias.
- `get_symptoms()` loads and sorts linked symptoms by hallmark/weight.
- Case 1 flow then drives symptom questioning and recommendations.
