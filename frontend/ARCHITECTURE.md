## Frontend architecture (now rooted in `/frontend`)

- **Entry**: `src/main.tsx` mounts `src/app/App.tsx` and wires theme + color theme providers.
- **Routing**: `src/app/routes.tsx` declares all routes; `App` wraps them in `HashRouter` plus query/tooltip/toast providers.
- **Features**: Domain folders under `src/features/*` (chat, auth, history, settings) own their APIs, hooks, and UI fragments.
- **Pages**: Screen-level components under `src/pages/*` compose feature pieces and layouts.
- **Shared**: Cross-cutting UI and utilities live in `src/shared` (shadcn UI in `shared/components/ui`, navigation, hooks, and types).
- **API layer**: `src/api/httpClient.ts` centralizes fetch + error handling; domain API modules consume it. `src/api/config.ts` toggles mock mode when no `VITE_API_BASE_URL` is set.
- **Styling**: Global Tailwind styles in `src/styles/global.css`; design tokens remain there.
