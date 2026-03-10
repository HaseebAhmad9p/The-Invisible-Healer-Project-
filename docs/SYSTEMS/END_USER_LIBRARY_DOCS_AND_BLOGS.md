# Post-Blogs Worklog (What Changed After Blogs)

Date: 2026-01-26
Scope: Everything done after the blog system work was completed.

This document lists every move made after the blog system work. It is written so a reader can understand the changes without reading the code.

---

## 1) Backend: Public APIs for blogs, categories, foods + rich content fields

### 1.1 Added a public blogs API (read-only)
- Created a new public API module that exposes published blogs for the end-user app.
- Endpoints:
  - `GET /api/v1/blogs` (list)
  - `GET /api/v1/blogs/{id_or_slug}` (detail)
- Behavior:
  - Only returns `status = published` and `visibility = public`.
  - Supports simple query search on title/excerpt/seo fields.
  - Returns `content_html` (falls back to `content_md`) + `content_text`.
- Why:
  - Chatbot frontend needed blogs with images and full documents.

Files:
- `backend/app/api/v1/blogs.py` (new)
- `backend/app/main.py` (router registered)

### 1.2 Added public categories and foods APIs
- Exposed categories and foods for the end-user catalog.
- New endpoints:
  - `GET /api/v1/categories` and `GET /api/v1/categories/{id}`
  - `GET /api/v1/foods` and `GET /api/v1/foods/{id}`
- Foods:
  - Only returns `status = published`.
  - Enriches linked symptoms with names.
- Categories:
  - Filters out `deprecated` categories from public lists.
- Why:
  - User asked for categories and foods to be visible in the end-user app with full documentation.

Files:
- `backend/app/api/v1/catalog.py`

### 1.3 Extended existing public catalog endpoints to include rich content
- Health issues, symptoms, remedies, and products now return:
  - `content_html`
  - `content_text`
  - For products: `image_urls`
- Why:
  - End-user detail pages need the new word-style documentation below the standard data cards.

Files:
- `backend/app/api/v1/health_issues.py`
- `backend/app/api/v1/catalog.py`

### 1.4 Orchestrator now includes blog posts
- Added `blog_posts` to the cache registry.
- Why:
  - Blogs should use the same L1/L2 caching as the rest of the catalog.

Files:
- `backend/app/orchestrator/datasets.py`

---

## 2) Chatbot Frontend: New pages + APIs + navigation

### 2.1 Added client API for blogs
- Created a dedicated `blogApi` for list + detail.
- Why:
  - Keeps blog API isolated and clean in the end-user app.

Files:
- `chatbot-frontend/src/features/chat/api/blogApi.ts` (new)

### 2.2 Extended catalog API types for new fields
- Added rich content fields for health issues, symptoms, remedies, products.
- Added product `image_urls`.
- Added types and methods for categories and foods.
- Why:
  - New data needed on detail pages and new list pages.

Files:
- `chatbot-frontend/src/features/chat/api/catalogApi.ts`
- `chatbot-frontend/src/features/chat/api/healthIssueApi.ts`

### 2.3 Added new pages: Blogs, Blog Detail, Categories, Category Detail, Foods, Food Detail
- New end-user list pages:
  - `Blogs` (card grid)
  - `Categories` (cards)
  - `Foods` (cards)
- New end-user detail pages:
  - `BlogDetail` (document, cover image)
  - `CategoryDetail` (documentation)
  - `FoodDetail` (overview + documentation + linked symptoms)
- Why:
  - Required by the request: show these entities as first-class content.

Files:
- `chatbot-frontend/src/pages/Blogs.tsx` (new)
- `chatbot-frontend/src/pages/BlogDetail.tsx` (new)
- `chatbot-frontend/src/pages/Categories.tsx` (new)
- `chatbot-frontend/src/pages/CategoryDetail.tsx` (new)
- `chatbot-frontend/src/pages/Foods.tsx` (new)
- `chatbot-frontend/src/pages/FoodDetail.tsx` (new)

### 2.4 Routes registered for new pages
- Added routes for blogs, categories, foods.
- Why:
  - These pages must be reachable from the library.

Files:
- `chatbot-frontend/src/app/routes.tsx`

### 2.5 Sidebar updated to expose new sections
- Added links to Categories, Foods, Blogs in the left sidebar library.
- Why:
  - End user needs access from the main sidebar.

Files:
- `chatbot-frontend/src/features/chat/components/ChatSidebar.tsx`

---

## 3) Chatbot Frontend: Rich content rendering + styling

### 3.1 Created reusable rich content renderer
- New component that renders HTML safely (as provided by the backend) or falls back to plain text.
- Why:
  - Avoids duplicate HTML rendering logic across pages.

Files:
- `chatbot-frontend/src/features/catalog/components/RichContent.tsx` (new)

### 3.2 Inserted word-style documentation into detail pages
- Added a Documentation section below the existing data cards.
- Pages updated:
  - Health Issue detail
  - Symptom detail
  - Remedy detail
  - Product detail
  - Category detail
  - Food detail
  - Blog detail (main document section)
- Why:
  - Requirement: main info stays in cards, doc appears below.

Files:
- `chatbot-frontend/src/pages/HealthIssueDetail.tsx`
- `chatbot-frontend/src/pages/SymptomDetail.tsx`
- `chatbot-frontend/src/pages/RemedyDetail.tsx`
- `chatbot-frontend/src/pages/ProductDetail.tsx`
- `chatbot-frontend/src/pages/CategoryDetail.tsx`
- `chatbot-frontend/src/pages/FoodDetail.tsx`
- `chatbot-frontend/src/pages/BlogDetail.tsx`

### 3.3 Added product images section (end-user)
- Products now render `image_urls` in a grid.
- Why:
  - Requirement: show product images in the end-user view.

Files:
- `chatbot-frontend/src/pages/ProductDetail.tsx`

### 3.4 Rich content styling for light/dark themes
- Added `.rich-content` styles for headings, links, lists, blockquotes, images.
- Ensures typography reads well in both light and dark themes.
- Why:
  - Word-style editor content needs consistent display.

Files:
- `chatbot-frontend/src/styles/global.css`

---

## 4) Fix applied after Vite error

### 4.1 Fixed a string-escape syntax error in ProductDetail
- The JSX template literal had escaped quotes inside a template string, which broke the parser.
- Fixed by using normal quotes in the template literal.
- Why:
  - Vite build was failing with: "Expected unicode escape".

Files:
- `chatbot-frontend/src/pages/ProductDetail.tsx`

---

## Final Result

- End-user now has:
  - Blogs list + blog detail with cover images + full document.
  - Categories and foods list + detail pages.
  - Rich word-style documentation shown under standard data sections for all core entities.
  - Product images visible on product detail pages.
- Backend now serves these documents through public APIs using the orchestrator cache.

---

## Quick Verification Checklist

- Backend:
  - `GET /api/v1/blogs` returns published blogs.
  - `GET /api/v1/blogs/{slug}` returns full doc.
  - `GET /api/v1/categories` returns active categories.
  - `GET /api/v1/foods` returns published foods.
  - `GET /api/v1/health-issues/{id}` includes `content_html`.

- Chatbot UI:
  - Sidebar shows Health Issues, Symptoms, Remedies, Products, Categories, Foods, Blogs.
  - Each detail page shows a "Documentation" section beneath the existing cards.
  - Blog detail displays cover image + document.
  - Product detail shows image grid if image URLs exist.

