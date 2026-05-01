# 03 How It Works - Doctors

## Admin CRUD
- Route: `backend/app/admin/routes/doctors.py`
- Supports list filters, activate/deactivate, toggle-featured.

## End-User APIs
- Catalog route: `backend/app/api/v1/catalog.py`
- `/doctors` supports query + health_issue filter + specialty filter.
- `/doctors/{id}` returns detailed profile.

## Chat Runtime
- Prescription preview in `api/v1/chat.py` picks one recommended doctor.
- Frontend shows doctor card and booking/profile links after prescription readiness.
