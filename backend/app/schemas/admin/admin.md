# Admin Schemas Folder

This folder contains the admin-side Pydantic models used by admin CRUD endpoints.

## Main schema groups

- `common.py`: shared metadata and delete-result models
- `clinical.py`: embedded questions, decision traces, and clinical link models
- `health_issues.py`: health issue payloads and disease-symptom link models
- `symptoms.py`: symptom payloads and responses
- `products.py`: product payloads, flags, and formulation items
- `remedies.py`: remedy payloads and responses
- `foods.py`: foods, food categories, and food link models
- `content.py`: blog and video models
- `care.py`: doctors, consultation requests, and anonymous submissions
- `runtime.py`: follow-up runtime policy models
- `legacy.py`: compatibility models for older link structures

## How this folder works

Admin routes use these models to:

- validate request payloads
- define response shapes
- keep rich nested data like embedded questions and linked entities typed and consistent

This folder is the typed contract layer for the admin API.
