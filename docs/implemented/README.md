# Implemented Documentation

This folder documents how the current system is implemented.

## Domains
- health issues
- symptoms
- product
- remedies
- doctors
- videos
- blogs

Each domain includes:
- `01 Overview.md`
- `02 Relations.md`
- `03 How It Works.md`

## Application Wiring
- `backend/app/main.py` wires API v1 routes and the admin router.
- `backend/app/admin/router.py` aggregates admin domain routes (health issues, symptoms, products, remedies, doctors, videos, blogs, and related entities).
- `backend/app/services/chat/flow_dispatcher.py` selects runtime chat flow.
- `backend/app/services/chat/case_1_handler/health_issue_flow.py` handles Case 1 (known health issue).
- `backend/app/services/chat/case_1_handler/symptom_flow.py` contains Case 2 symptom-product flow logic, but current dispatcher behavior routes matched symptoms into Case 1 as derived health issues.

This folder is for implementation-facing documentation only.

## Dated Snapshots
- `2026-03-01/` contains a full cross-system implementation audit pack:
  - backend
  - chatbot frontend
  - admin frontend
  - API/data-flow mapping
  - security controls
  - quality checks
  - gaps, missed items, and deletions/restructures
