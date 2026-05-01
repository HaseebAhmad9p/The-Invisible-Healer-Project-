# The Invisible Healer - Admin Panel

Content management dashboard for health data administration.

## Overview

This is the admin panel where administrators can:
- Manage Health Issues
- Manage Symptoms and Questions
- Manage Remedies
- Manage Products
- Manage Categories
- Manage Red Flags

## Security

This admin panel is deployed **separately** from the main chatbot for security reasons:
- Separate domain prevents discovery from public site
- Can add additional security layers (IP whitelist, VPN, Cloudflare Access)
- Independent deployment and access control

## Deployment

**Production URL:** `https://admin.theinvisiblehealer.com`

## Tech Stack

- React 18
- TypeScript
- Vite
- TailwindCSS
- shadcn/ui components
- React Router
- TanStack Query
- React Hook Form + Zod

## Development

```bash
# From project root
npm run admin

# Or from this directory
npm run dev
```

**Local URL:** `http://localhost:5174` (or next available port)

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
│   └── admin/         # Admin dashboard
│       ├── pages/     # CRUD pages for each entity
│       │   ├── AdminLanding.tsx
│       │   ├── HealthIssuesPage.tsx
│       │   ├── SymptomsPage.tsx
│       │   ├── RemediesPage.tsx
│       │   ├── ProductsPage.tsx
│       │   ├── CategoriesPage.tsx
│       │   └── RedFlagsPage.tsx
│       ├── api/       # Admin API client
│       ├── components/# Shared admin components
│       └── types.ts   # Admin type definitions
├── shared/            # Shared UI components (shadcn)
├── api/               # HTTP client configuration
├── layouts/           # Admin shell layout
└── styles/            # Global CSS, Tailwind
```

## Routes

| Path | Page |
|------|------|
| `/` | Admin Dashboard |
| `/health-issues` | Health Issues Management |
| `/symptoms` | Symptoms Management |
| `/remedies` | Remedies Management |
| `/products` | Products Management |
| `/categories` | Categories Management |
| `/red-flags` | Red Flags Management |

## Build

```bash
npm run build
```

Output: `dist/` folder ready for deployment to Vercel/Netlify.

## Security Recommendations for Production

1. **Cloudflare Access** - Restrict access to authorized users only
2. **IP Whitelist** - Only allow access from known IPs
3. **VPN Requirement** - Require VPN connection to access admin
4. **Strong Authentication** - Implement admin-only login with 2FA

## Related

- [Backend](../backend/README.md) - API server
- [Chatbot](../chatbot-frontend/README.md) - Public chatbot interface
- [Architecture](../ARCHITECTURE.md) - Overall system design
