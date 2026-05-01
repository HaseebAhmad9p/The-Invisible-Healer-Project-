# Chatbot Frontend Route Map

Source file:
- `chatbot-frontend/src/app/routes.tsx`

## Public Routes
- `/`
- `/login`
- `/signup`
- `/forgot-password`
- `/reset-password`
- `/verify-email`
- `*` (not found)

## Protected Session Routes
All below are wrapped by `ProtectedRoute`:
- `/chat`
- `/health-issues`
- `/health-issues/:id`
- `/symptoms`
- `/symptoms/:id`
- `/remedies`
- `/remedies/:id`
- `/products`
- `/products/:id`
- `/categories`
- `/categories/:id`
- `/foods`
- `/foods/:id`
- `/doctors`
- `/doctors/:id`
- `/blogs`
- `/blogs/:id`
- `/settings`

## Route Intent
- Public routes cover auth and account recovery.
- Protected routes cover chat, catalog/library, blogs, and account settings.
- Sidebar library links in chat route users across these resources.
