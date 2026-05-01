# Admin Frontend Route Map

Source file:
- `admin-frontend/src/app/routes.tsx`

## Public Route
- `/login`

## Redirect
- `/` -> `/dashboard`

## Protected Routes
- `/dashboard`
- `/health-issues`
- `/content/:entityType/:id`
- `/symptoms`
- `/categories`
- `/red-flags`
- `/remedies`
- `/products`
- `/foods`
- `/food-categories`
- `/blog-posts`
- `/blog-posts/new`
- `/blog-posts/:id/editor`
- `/blog-posts/:id`
- `/videos`
- `/doctors`
- `/consultations`
- `/users` (placeholder)
- `/roles` (placeholder)
- `/settings` (placeholder)
- `*` (not found)

## Route Intent
- Core content CRUD management across all catalog entities.
- Professional operations around doctors and consultations.
- Media publishing lifecycle for blogs/videos.
