# Admin Routes Folder

This folder contains the concrete admin resource endpoints.

## Route groups in this folder

- `categories.py`: category CRUD
- `symptoms.py`: symptom CRUD plus linked products, remedies, and red flags
- `health_issues.py`: health issue CRUD plus disease-symptom and food link handling
- `red_flags.py`: red flag CRUD with validation
- `remedies.py`: remedy CRUD
- `products.py`: product CRUD
- `foods.py`: food CRUD plus food-symptom link replacement
- `food_categories.py`: food category CRUD
- `blog_posts.py`: blog CRUD plus publish and unpublish actions
- `videos.py`: video CRUD plus publish and unpublish actions
- `doctors.py`: doctor CRUD plus activate, deactivate, and featured toggles
- `consultations.py`: consultation CRUD plus status and internal notes updates
- `uploads.py`: media upload and delete endpoints
- `runtime_config.py`: runtime follow-up policy read and update
- `links.py`: disease-symptom link listing and replacement
- `lookups.py`: reserved admin lookup router shell

## Common route pattern

1. Parse the incoming payload with admin schemas.
2. Normalize or enrich fields such as slugs, IDs, content blocks, or metadata.
3. Validate references and delete safety where needed.
4. Read or write through the Supabase store.
5. Return normalized admin schema objects.

## Important behavior

- Most files are classic resource CRUD routers.
- `health_issues.py`, `symptoms.py`, and `foods.py` also manage related link data.
- `uploads.py` is the asset-management exception to normal CRUD.
- `runtime_config.py` edits behavior flags stored in the database rather than content entities.

This folder is where admin business actions become HTTP endpoints.
