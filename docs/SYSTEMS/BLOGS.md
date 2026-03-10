# Blogs System

This document describes how the blog system works end to end (data model, admin UI flow, backend behavior), what was changed, what problems were found, and how they were fixed. It is written for readers who do not want to inspect code.

## Purpose
The blog system is the admin tool for creating and publishing long-form health education content. It supports:
- Draft and published states
- Public and unlisted visibility
- Category and entity linking (health issues, symptoms, foods, products, remedies)
- SEO fields and medical disclaimer
- A two-stage authoring workflow (metadata first, content editor second)

## What Changed (High Level)
1) **List page redesign**: Blog posts are displayed as a notebook-style grid (NotebookLM-inspired), not a table.
2) **Two-stage authoring**:
   - Stage A: metadata editor (title, slug, status, visibility, category, cover URL, advanced fields).
   - Stage B: rich “Word-style” editor for the content body.
3) **Professional content model**:
   - Added `content_html`, `content_text`, and `content_json` fields.
   - Kept `content_md` for backwards compatibility.
4) **Save flow fixes**:
   - Editor now sends a full payload to avoid “Unprocessable Content”.
5) **Database migration split**:
   - Blog schema moved into its own migration (008) and upgraded in 009.

## Data Model (Blog Posts)
Blog posts live in the `blog_posts` table.

### Core fields
- `id`: string, unique identifier (generated)
- `title`: required
- `slug`: required, unique, URL-safe
- `excerpt`: optional short summary
- `cover_image_url`: optional thumbnail URL
- `status`: `draft | published | archived`
- `visibility`: `public | unlisted`

### Content fields (professional model)
- `content_md`: legacy field; currently used by the editor (HTML stored here today)
- `content_html`: HTML rendering of the document
- `content_text`: plain text for word count/search
- `content_json`: structured rich-text JSON (reserved for future canonical storage)

### Linking fields
- `category_id`
- `health_issue_ids`, `symptom_ids`, `food_ids`, `product_ids`, `remedy_ids`

### Metadata and SEO
- `tags[]`
- `reading_time_minutes`
- `seo_title`, `seo_description`
- `sources` (JSON array of citations)
- `medical_disclaimer` (required, with a default)
- `author_user_id`

### Versioning
- `version`, `created_at`, `updated_at`
- `updated_at` is maintained by a database trigger

## Database Changes
### Migration 008 (blog_posts only)
Blog schema was extracted from the previous combined content migration. 008 creates:
- `blog_posts` table
- Indexes for slug/status/category/tags and link arrays
- Trigger for `updated_at`
- RLS policies and grants

### Migration 009 (content upgrade)
Adds the professional content columns and makes `content_md` optional:
- Adds `content_html`, `content_text`, `content_json`
- Drops `NOT NULL` on `content_md`
- Backfills `content_html` from `content_md`
- Derives `content_text` by stripping HTML

### Common issue: trigger already exists
If `update_blog_posts_updated_at` already exists, drop it before re-running 008:
- `DROP TRIGGER IF EXISTS update_blog_posts_updated_at ON public.blog_posts;`

If the table already exists, only apply migration 009.

## Backend Behavior
All blog operations use `/admin/blog-posts` endpoints.

### Create
- Generates a unique `id` and `slug` (if missing)
- Normalizes content:
  - Fills `content_html` and `content_text` based on provided content
- Computes `reading_time_minutes` from `content_text` (fallback to HTML/MD)
- Writes to Supabase via the server-side store

### Update
- Requires the full payload (title, slug, status, etc.)
- If the request does not include content fields, existing content is preserved
- Recomputes reading time on content changes

### Why “Unprocessable Content” happened
The editor originally sent only `content_md`. The backend expects a complete blog payload, so validation failed. The save handler was fixed to submit a full blog payload every time.

## Admin UI Flow
### List page (Notebook grid)
- Cards show title, status, visibility, updated date, cover
- Search, filter, refresh, and create actions are still present
- “Create new” card always appears first

### Stage A: Metadata page
Required inputs:
- Title, slug, status, visibility, category, cover image URL

Advanced inputs (collapsed):
- Excerpt, tags, reading time
- SEO title/description
- Sources
- Medical disclaimer
- Entity links

### Stage B: Word-style editor
- Toolbar: bold/italic/underline, headings, lists, alignment, link, image, undo/redo
- Save returns to metadata page
- Unsaved changes warning on exit
- A blinking caret appears when the document is empty

## How Content is Saved Now
1) User clicks **Save** in the editor
2) Editor exports HTML
3) Admin frontend sends full blog payload with `content_md` and `content_html`
4) Backend normalizes content and stores:
   - `content_md` (legacy)
   - `content_html`
   - `content_text` derived
5) DB stores everything in `blog_posts`

## How the System Works Today
- Blog editing is fully UI-driven and stored in Supabase
- Publishing is controlled via status/visibility fields
- Reading time is computed automatically
- Content is stored as HTML today, with a future path to JSON

## What Is Ready vs. Future
Ready now:
- Two-stage authoring
- Notebook grid list
- HTML content storage
- Backfilled text for reading time/search

Future (not enabled yet):
- Canonical JSON storage and conversion pipeline
- Server-side sanitization of HTML
- Full text search index on `content_text`

## Troubleshooting Quick Guide
- **422 Unprocessable Content**: Save payload missing required fields. Ensure full payload is sent.
- **Trigger already exists**: Drop the trigger or skip re-running 008.
- **Blog content “missing”**: Check `content_html` and `content_md` in DB; 009 backfills HTML from legacy content.

