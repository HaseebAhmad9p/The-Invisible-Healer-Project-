# Catalog Library Pages

## Purpose

The catalog library provides list and detail pages for Health Issues, Symptoms, Remedies, and Products. This enables users to explore content outside the chat flow and view full details.

## What We Implemented

- Library navigation in the chat sidebar.
- List and detail pages for each category.
- Search with debounced requests.
- Consistent UI components for lists and sections.
- Public catalog APIs to supply data.

## How It Works

### UI Flow

```
Sidebar library -> List page -> Detail page
```

### Data Flow

```
UI list page
 -> GET /api/v1/{category}
 -> Orchestrator cache
 -> Response

UI detail page
 -> GET /api/v1/{category}/{id}
 -> Orchestrator cache
 -> Response
```

### List Pages

- Debounced search input.
- Grid layout of result cards.
- Loading, error, and empty states.

### Detail Pages

- Overview and key facts.
- Linked entities and recommendations.
- Consistent sections using shared components.

## Why It Exists

- Provides a professional, browseable content library.
- Reduces friction for discovery outside chat.
- Enables direct linking to specific content records.

## Key Files

- `chatbot-frontend/src/features/chat/components/ChatSidebar.tsx`
- `chatbot-frontend/src/pages/HealthIssues.tsx`
- `chatbot-frontend/src/pages/HealthIssueDetail.tsx`
- `chatbot-frontend/src/pages/Symptoms.tsx`
- `chatbot-frontend/src/pages/SymptomDetail.tsx`
- `chatbot-frontend/src/pages/Remedies.tsx`
- `chatbot-frontend/src/pages/RemedyDetail.tsx`
- `chatbot-frontend/src/pages/Products.tsx`
- `chatbot-frontend/src/pages/ProductDetail.tsx`
- `backend/app/api/v1/catalog.py`
- `backend/app/api/v1/health_issues.py`
