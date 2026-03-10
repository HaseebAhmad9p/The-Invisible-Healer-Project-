# The Invisible Healer - Chatbot Frontend

Public-facing AI health chatbot interface.

## Overview

This is the user-facing chatbot application where users can:
- Start health-related conversations
- Receive AI-powered health guidance
- View chat history
- Manage settings

## Deployment

**Production URL:** `https://theinvisiblehealer.com`

## Tech Stack

- React 18
- TypeScript
- Vite
- TailwindCSS
- shadcn/ui components
- React Router
- TanStack Query

## Development

```bash
# From project root
npm run chatbot

# Or from this directory
npm run dev
```

**Local URL:** `http://localhost:5173`

## Environment Variables

Create `.env.local`:
```
VITE_API_URL=http://localhost:8000    # Development
VITE_API_URL=https://api.theinvisiblehealer.com  # Production
```

## Project Structure

```
src/
├── app/                # App setup, routes, providers
├── features/
│   ├── chat/          # Chat interface components
│   ├── auth/          # Authentication
│   ├── history/       # Chat history
│   └── settings/      # User settings
├── shared/            # Shared UI components (shadcn)
├── api/               # HTTP client configuration
├── pages/             # Page components
└── styles/            # Global CSS, Tailwind
```

## Build

```bash
npm run build
```

Output: `dist/` folder ready for deployment to Vercel/Netlify.

## Related

- [Backend](../backend/README.md) - API server
- [Admin Panel](../admin-frontend/README.md) - Content management (separate deployment)
- [Architecture](../ARCHITECTURE.md) - Overall system design
