# Routing Fix: HashRouter to BrowserRouter

**Date:** 2026-01-07

## Problem

URLs contained hash symbols (`#`) making them look unprofessional:
- `localhost:8080/#/admin`
- `localhost:8080/#/chat`
- `localhost:8080/#/settings`

The homepage was also confusingly labeled as `/admin` in some cases.

## Root Cause

The app was using `HashRouter` from React Router, which uses the URL hash for client-side routing.

```tsx
// Before (App.tsx)
import { HashRouter } from "react-router-dom";

<HashRouter>
  <AppRoutes />
</HashRouter>
```

## Solution

Switched to `BrowserRouter` which uses the HTML5 History API for clean URLs.

## Files Changed

| File | Change |
|------|--------|
| `frontend/src/app/App.tsx` | Changed `HashRouter` to `BrowserRouter` |
| `frontend/vite.config.ts` | Changed `base` from `"./"` to `"/"` |

## Code Changes

### App.tsx

```tsx
// Before
import { HashRouter } from "react-router-dom";
<HashRouter>
  <AppRoutes />
</HashRouter>

// After
import { BrowserRouter } from "react-router-dom";
<BrowserRouter>
  <AppRoutes />
</BrowserRouter>
```

### vite.config.ts

```typescript
// Before
base: "./", // relative paths for HashRouter

// After
base: "/", // absolute paths for BrowserRouter
```

## URL Structure

### Before (HashRouter)
```
http://localhost:8080/#/           → Home
http://localhost:8080/#/chat       → Chat
http://localhost:8080/#/admin      → Admin
http://localhost:8080/#/settings   → Settings
```

### After (BrowserRouter)
```
http://localhost:8080/             → Home
http://localhost:8080/chat         → Chat
http://localhost:8080/admin        → Admin
http://localhost:8080/settings     → Settings
```

## Route Configuration

Routes are defined in `frontend/src/app/routes.tsx`:

```tsx
const publicRoutes: RouteObject[] = [
  { path: "/", element: <Landing /> },
  { path: "/settings", element: <Settings /> },
  { path: "*", element: <NotFound /> },
];

const sessionRoutes: RouteObject[] = [
  { path: "/chat", element: <Chat /> }
];

const adminRoutes: RouteObject[] = isAdminEnabled()
  ? [
      { path: "/admin", element: <Admin /> },
      { path: "/admin/health-issues", element: <HealthIssuesPage /> },
      { path: "/admin/symptoms", element: <SymptomsPage /> },
      { path: "/admin/categories", element: <CategoriesPage /> },
      { path: "/admin/red-flags", element: <RedFlagsPage /> },
      { path: "/admin/remedies", element: <RemediesPage /> },
      { path: "/admin/products", element: <ProductsPage /> },
    ]
  : [];
```

## HashRouter vs BrowserRouter

| Feature | HashRouter | BrowserRouter |
|---------|------------|---------------|
| URL format | `/#/page` | `/page` |
| Server config | None needed | May need fallback to index.html |
| SEO | Poor | Better |
| Professional look | No | Yes |
| Works with file:// | Yes | No |
| Vite dev server | Works | Works (auto-fallback) |

## Production Considerations

With `BrowserRouter`, if users navigate directly to `/chat` or refresh on that page, the server must return `index.html`.

**Vite dev server** handles this automatically.

**For production**, configure your web server:

### Nginx
```nginx
location / {
  try_files $uri $uri/ /index.html;
}
```

### Apache (.htaccess)
```apache
RewriteEngine On
RewriteBase /
RewriteRule ^index\.html$ - [L]
RewriteCond %{REQUEST_FILENAME} !-f
RewriteCond %{REQUEST_FILENAME} !-d
RewriteRule . /index.html [L]
```

### Vercel (vercel.json)
```json
{
  "rewrites": [{ "source": "/(.*)", "destination": "/index.html" }]
}
```

## Testing

1. Run `npm run frontend`
2. Navigate to `http://localhost:8080/`
3. Verify clean URLs without `#`:
   - `/` → Landing page
   - `/chat` → Chat page
   - `/admin` → Admin dashboard
   - `/settings` → Settings page
4. Test direct navigation by typing URL in browser
5. Test page refresh on each route
