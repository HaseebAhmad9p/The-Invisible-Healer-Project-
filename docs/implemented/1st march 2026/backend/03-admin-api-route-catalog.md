# Admin API Route Catalog

All routes below are mounted under `/admin` in `backend/app/admin/router.py`.

| Method | Path | Source | Why This Exists |
|---|---|---|---|
| `GET` | `/blog-posts` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `POST` | `/blog-posts` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `DELETE` | `/blog-posts/{entity_id}` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `GET` | `/blog-posts/{entity_id}` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `PUT` | `/blog-posts/{entity_id}` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `POST` | `/blog-posts/{entity_id}/publish` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `POST` | `/blog-posts/{entity_id}/unpublish` | `backend/app/admin/routes/blog_posts.py` | Blog content CRUD and publishing lifecycle. |
| `GET` | `/categories` | `backend/app/admin/routes/categories.py` | Category hierarchy and metadata management. |
| `POST` | `/categories` | `backend/app/admin/routes/categories.py` | Category hierarchy and metadata management. |
| `DELETE` | `/categories/{entity_id}` | `backend/app/admin/routes/categories.py` | Category hierarchy and metadata management. |
| `GET` | `/categories/{entity_id}` | `backend/app/admin/routes/categories.py` | Category hierarchy and metadata management. |
| `PUT` | `/categories/{entity_id}` | `backend/app/admin/routes/categories.py` | Category hierarchy and metadata management. |
| `GET` | `/consultations` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `POST` | `/consultations` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `GET` | `/consultations/by-public-id/{public_request_id}` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `DELETE` | `/consultations/{entity_id}` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `GET` | `/consultations/{entity_id}` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `PUT` | `/consultations/{entity_id}` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `PATCH` | `/consultations/{entity_id}/internal-notes` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `POST` | `/consultations/{entity_id}/set-status` | `backend/app/admin/routes/consultations.py` | Consultation operations lifecycle management and KPI support. |
| `GET` | `/doctors` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `POST` | `/doctors` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `DELETE` | `/doctors/{entity_id}` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `GET` | `/doctors/{entity_id}` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `PUT` | `/doctors/{entity_id}` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `POST` | `/doctors/{entity_id}/activate` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `POST` | `/doctors/{entity_id}/deactivate` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `POST` | `/doctors/{entity_id}/toggle-featured` | `backend/app/admin/routes/doctors.py` | Doctor profile CRUD, activation, and featuring controls. |
| `GET` | `/food-categories` | `backend/app/admin/routes/food_categories.py` | Category hierarchy and metadata management. |
| `POST` | `/food-categories` | `backend/app/admin/routes/food_categories.py` | Category hierarchy and metadata management. |
| `DELETE` | `/food-categories/{entity_id}` | `backend/app/admin/routes/food_categories.py` | Category hierarchy and metadata management. |
| `GET` | `/food-categories/{entity_id}` | `backend/app/admin/routes/food_categories.py` | Category hierarchy and metadata management. |
| `PUT` | `/food-categories/{entity_id}` | `backend/app/admin/routes/food_categories.py` | Category hierarchy and metadata management. |
| `GET` | `/foods` | `backend/app/admin/routes/foods.py` | Food profile CRUD and relation maintenance. |
| `POST` | `/foods` | `backend/app/admin/routes/foods.py` | Food profile CRUD and relation maintenance. |
| `DELETE` | `/foods/{entity_id}` | `backend/app/admin/routes/foods.py` | Food profile CRUD and relation maintenance. |
| `GET` | `/foods/{entity_id}` | `backend/app/admin/routes/foods.py` | Food profile CRUD and relation maintenance. |
| `PUT` | `/foods/{entity_id}` | `backend/app/admin/routes/foods.py` | Food profile CRUD and relation maintenance. |
| `GET` | `/health-issues` | `backend/app/admin/routes/health_issues.py` | Health issue CRUD with linked symptoms and food relation handling. |
| `POST` | `/health-issues` | `backend/app/admin/routes/health_issues.py` | Health issue CRUD with linked symptoms and food relation handling. |
| `DELETE` | `/health-issues/{entity_id}` | `backend/app/admin/routes/health_issues.py` | Health issue CRUD with linked symptoms and food relation handling. |
| `GET` | `/health-issues/{entity_id}` | `backend/app/admin/routes/health_issues.py` | Health issue CRUD with linked symptoms and food relation handling. |
| `PUT` | `/health-issues/{entity_id}` | `backend/app/admin/routes/health_issues.py` | Health issue CRUD with linked symptoms and food relation handling. |
| `GET` | `/links/disease-symptoms` | `backend/app/admin/routes/links.py` | Bulk maintenance of disease-symptom relation table. |
| `PUT` | `/links/disease-symptoms` | `backend/app/admin/routes/links.py` | Bulk maintenance of disease-symptom relation table. |
| `GET` | `/products` | `backend/app/admin/routes/products.py` | Product CRUD with category and symptom relation validation. |
| `POST` | `/products` | `backend/app/admin/routes/products.py` | Product CRUD with category and symptom relation validation. |
| `DELETE` | `/products/{entity_id}` | `backend/app/admin/routes/products.py` | Product CRUD with category and symptom relation validation. |
| `GET` | `/products/{entity_id}` | `backend/app/admin/routes/products.py` | Product CRUD with category and symptom relation validation. |
| `PUT` | `/products/{entity_id}` | `backend/app/admin/routes/products.py` | Product CRUD with category and symptom relation validation. |
| `GET` | `/red-flags` | `backend/app/admin/routes/red_flags.py` | Safety red-flag CRUD and symptom-link safety controls. |
| `POST` | `/red-flags` | `backend/app/admin/routes/red_flags.py` | Safety red-flag CRUD and symptom-link safety controls. |
| `DELETE` | `/red-flags/{entity_id}` | `backend/app/admin/routes/red_flags.py` | Safety red-flag CRUD and symptom-link safety controls. |
| `GET` | `/red-flags/{entity_id}` | `backend/app/admin/routes/red_flags.py` | Safety red-flag CRUD and symptom-link safety controls. |
| `PUT` | `/red-flags/{entity_id}` | `backend/app/admin/routes/red_flags.py` | Safety red-flag CRUD and symptom-link safety controls. |
| `GET` | `/remedies` | `backend/app/admin/routes/remedies.py` | Remedy CRUD with category and symptom relation validation. |
| `POST` | `/remedies` | `backend/app/admin/routes/remedies.py` | Remedy CRUD with category and symptom relation validation. |
| `DELETE` | `/remedies/{entity_id}` | `backend/app/admin/routes/remedies.py` | Remedy CRUD with category and symptom relation validation. |
| `GET` | `/remedies/{entity_id}` | `backend/app/admin/routes/remedies.py` | Remedy CRUD with category and symptom relation validation. |
| `PUT` | `/remedies/{entity_id}` | `backend/app/admin/routes/remedies.py` | Remedy CRUD with category and symptom relation validation. |
| `GET` | `/symptoms` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `POST` | `/symptoms` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `DELETE` | `/symptoms/{entity_id}` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `GET` | `/symptoms/{entity_id}` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `PUT` | `/symptoms/{entity_id}` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `GET` | `/symptoms/{entity_id}/linked-products` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `GET` | `/symptoms/{entity_id}/linked-red-flags` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `GET` | `/symptoms/{entity_id}/linked-remedies` | `backend/app/admin/routes/symptoms.py` | Symptom CRUD and reverse relation lookup utilities. |
| `POST` | `/uploads/blog-cover` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `DELETE` | `/uploads/blog-cover/{filename}` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `POST` | `/uploads/doctor-photo` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `DELETE` | `/uploads/doctor-photo/{filename}` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `POST` | `/uploads/food-image` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `DELETE` | `/uploads/food-image/{filename}` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `POST` | `/uploads/video-thumbnail` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `DELETE` | `/uploads/video-thumbnail/{filename}` | `backend/app/admin/routes/uploads.py` | Admin media upload/delete workflow for entity images and thumbnails. |
| `GET` | `/videos` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `POST` | `/videos` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `DELETE` | `/videos/{entity_id}` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `GET` | `/videos/{entity_id}` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `PUT` | `/videos/{entity_id}` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `POST` | `/videos/{entity_id}/publish` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |
| `POST` | `/videos/{entity_id}/unpublish` | `backend/app/admin/routes/videos.py` | Video content CRUD and publishing lifecycle. |

## Router Notes

- `backend/app/admin/routes/lookups.py` currently defines a router but no concrete endpoints.
- Admin exposure is controlled by `is_admin_enabled()` in `backend/app/admin/utils.py`; there is no dedicated admin role guard in route dependencies today.