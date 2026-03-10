# 03 How It Works - Product

## Admin CRUD
- Route: `backend/app/admin/routes/products.py`
- Supports filtering by category/symptom.

## Validation
- `validate_product_references` enforces:
  - category exists
  - formulation items have ingredient and amount

## End-User APIs
- Catalog route: `backend/app/api/v1/catalog.py`
- `/products` list + search
- `/products/{id}` detail with reverse-linked symptoms

## Recommendation Runtime
- Symptom-linked product selection from `linked_products`.
- Baseline + symptom + question decisions merged.
- Dosage precedence resolves to stronger/more specific value.
