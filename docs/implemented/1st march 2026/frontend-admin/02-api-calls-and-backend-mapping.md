# Admin API Calls And Backend Mapping

## Client Layers
- `features/admin/api/adminClient.ts`
  - Calls backend `/admin/*` endpoints.
  - Includes cookie credentials and CSRF header support.
- `features/admin/api/adminApi.ts`
  - Entity-specific typed wrappers.

## Core CRUD Mappings
- Health issues: `/admin/health-issues*`
- Symptoms: `/admin/symptoms*`
- Categories: `/admin/categories*`
- Red flags: `/admin/red-flags*`
- Products: `/admin/products*`
- Remedies: `/admin/remedies*`
- Foods: `/admin/foods*`
- Food categories: `/admin/food-categories*`
- Blog posts: `/admin/blog-posts*`
- Videos: `/admin/videos*`
- Doctors: `/admin/doctors*`
- Consultations: `/admin/consultations*`
- Disease-symptom links: `/admin/links/disease-symptoms`
- Uploads: `/admin/uploads/{food-image|blog-cover|video-thumbnail|doctor-photo}`

## Notable Operation Mappings
- Blog publish/unpublish endpoints.
- Video publish/unpublish endpoints.
- Doctor activate/deactivate/toggle-featured endpoints.
- Consultation status and internal notes patch endpoints.

## Additional Data Access Pattern
- `admin-frontend/src/pages/Dashboard.tsx` queries Supabase directly from browser for counts and recent changes.
- This bypasses backend admin endpoints for dashboard metrics.
