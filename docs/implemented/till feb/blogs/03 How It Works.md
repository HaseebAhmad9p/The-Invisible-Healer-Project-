# 03 How It Works - Blogs

## Admin CRUD
- Route: `backend/app/admin/routes/blog_posts.py`
- Handles slug uniqueness, publish/unpublish workflow, content normalization, and reading-time auto-estimation.

## End-User APIs
- Route: `backend/app/api/v1/blogs.py`
- `/blogs` list with search and published/public filtering.
- `/blogs/{id_or_slug}` detail endpoint with same publication visibility checks.

## Content Pipeline
- Markdown/HTML/text are normalized at write/update time.
- Reading time is auto-computed when not provided.
