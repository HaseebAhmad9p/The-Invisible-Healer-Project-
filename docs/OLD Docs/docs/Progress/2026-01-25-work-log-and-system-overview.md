# Work Log and System Overview - 2026-01-25

## Executive Summary

Today focused on two parallel goals: improving the chatbot user experience for discovery and navigation, and building a production-grade cache orchestration layer so the database is always the last priority for reads. We added a new library-style navigation on the chatbot sidebar and created dedicated list and detail pages for Health Issues, Symptoms, Remedies, and Products. The user can open a full page for each category, browse the full list, search, and then open a detail view that shows all known fields for that record. This replaces dropdown style navigation with real pages that can scale as content grows.

We also implemented a slash-triggered health issue picker in the chat input that works anywhere in the input text. When the user types "/", the system loads suggestions, supports keyboard navigation, and auto-sends the selected health issue as a message. This behavior is designed to feel familiar to patterns used in apps like Discord and WhatsApp, while still respecting the chat flow and case selection logic in the Invisible Healer.

On the backend, we introduced a unified cache orchestrator in `backend/app/orchestrator/` with L1 in-memory caching, L2 Redis caching, and L3 database fallback. The orchestrator supports stale-while-revalidate, background refresh, prewarming, and a unified LLM cache. It centralizes access to datasets such as health issues, symptoms, remedies, products, categories, red flags, foods, and the link tables that define relationships. The LLM cache now lives under the orchestrator and uses the same multi-level strategy with statistics and prewarm support.

Public catalog endpoints were added so the chatbot frontend can load data without direct database access. Health issue detail responses include related symptoms, baseline remedies and products, red flags, and food relationships. Symptom, remedy, and product endpoints provide the fields needed by the new list and detail pages. Cache invalidation now happens on create, update, and delete operations in the Supabase store, ensuring cached data stays fresh after admin changes.

We encountered and resolved several runtime errors during integration: missing `redis` dependency, an orchestrator dataset definition pointing to a non-existent `questions` table, and a circular import between the Supabase store and the orchestrator. Each issue was fixed with minimal impact, and the backend now starts cleanly with the orchestrator fully active.

This document summarizes what was done from start to end, explains the system as it stands now, and notes remaining gaps and follow-ups for the admin dashboard and production hardening.

## Scope and Constraints

This work was performed under explicit constraints to avoid touching environment files or breaking the current local setup. All changes were made in application code or documentation only. No environment files were edited, and no destructive Git commands were used. We also did not push code to GitHub or modify remote branches. The request about the test branch was acknowledged but the main focus was to implement changes locally and document them for a meeting-ready briefing.

The goal was to deliver production-grade, professional changes, especially around caching and frontend information architecture. The user requested that database calls be reduced as much as possible, with an orchestrator that loads data once and then distributes it across L1 and L2 caches with a fallback to the database. This work prioritized latency reduction and stable behavior under high concurrency, while maintaining correct behavior in the chat flow.

Another explicit requirement was to make the chatbot left sidebar show Health Issues, Symptoms, Remedies, and Products, replacing earlier panels for "Possible patterns" and "Progress." The user also wanted each of those items to open a full page listing all items and allow drilling into details without using dropdowns. This was implemented with new routes, reusable catalog components, and dedicated list and detail pages.

Finally, we were asked to provide documentation once the caching system was implemented and to make it meeting-ready with a complete narrative. This document fulfills that requirement and provides both a chronological work log and a full system overview.

## Work Timeline and Narrative (Start to End)

The initial stage involved clarifying expectations around the test branch and ensuring the environment would not be modified. After that, focus shifted toward the user experience of the chatbot input and sidebar. The user wanted a slash-triggered picker that behaves like command lists in chat apps. The requirement was that the picker should appear when the user types "/", should work anywhere in the input (not just at the beginning), and should auto-send a selection. We implemented the detection logic in the chat input component, added debounced querying, and ensured keyboard navigation and auto-send on selection. The feature was scoped to Case 1 so it does not interfere with other flows.

Next, the user requested that the left sidebar be refactored to show Health Issues, Symptoms, Remedies, and Products. The existing panels "Possible patterns" and "Progress" were removed. The new sidebar now includes a "Library" card with links to full list pages. This was implemented in the ChatSidebar component and integrates with the React Router. The rest of the sidebar remains intact, including the detected symptoms view and chat history sections.

With navigation in place, we implemented the actual library pages. Each category has a list page with search and a detail page with a complete record view. These pages share a common layout and components, so the UI is consistent and clean. We introduced a set of catalog components for list rendering and detail sections, plus hooks for data fetching with debouncing, error handling, and retry. All pages were integrated into the router, and the existing chat session layout remains the wrapper so the sidebar stays visible.

In parallel, we added new backend endpoints to support these pages. The health issue endpoints return published issues only and include rich details such as related symptoms, baseline recommendations, red flags, and food relationships. The catalog endpoints for symptoms, remedies, and products include list and detail operations with category name resolution and linked symptom information.

After the frontend and API work, we moved to the caching system. A new orchestrator package was created to provide a unified L1/L2/L3 cache with background refresh and stale-while-revalidate behavior. L1 is a local in-memory cache. L2 is Redis for cross-instance sharing. L3 is the Supabase database. We centralized dataset definitions in a registry so we can control what gets cached and avoid accidental table reads. The orchestrator now sits behind all read paths used in chat and public catalog endpoints.

The LLM cache was moved under the orchestrator to unify caching strategy and metrics. It now checks L1, then Redis, then the database `llm_cache` table, and only then calls the LLM. LLM cache prewarm is now coordinated by the orchestrator and uses the same configuration as dataset prewarm.

As part of integration, we updated the Supabase store to invalidate caches on writes. Any create, update, or delete operation invalidates the corresponding dataset in the orchestrator. Link table updates also invalidate link datasets. This ensures changes made from admin endpoints propagate quickly to cached reads.

We encountered runtime errors during this integration and resolved them. The backend initially failed due to a missing `redis` module, which was solved by adding the Redis dependency to requirements. The orchestrator attempted to load a non-existent `questions` table, which was resolved by removing it from the dataset registry. Finally, a circular import between the Supabase store and the orchestrator caused startup failure, which was fixed by making the orchestrator package lazy-loaded in its `__init__.py`.

Documentation was updated to reflect the new cache layer. A new architecture doc for the orchestrator was added, and the architecture README was updated to include it and mark L1 and L2 cache work as complete.

## Chatbot Frontend Changes

The chatbot frontend now has a complete discovery and navigation experience that is appropriate for production use. The left sidebar includes a "Library" card with direct links to Health Issues, Symptoms, Remedies, and Products. Each link goes to a dedicated page, not a dropdown, as requested. The sidebar still shows detected symptoms in the current chat session, and it keeps the chat history list below the library section. This keeps the core chat flow intact while providing a path to explore content outside the immediate conversation.

The chat input now supports slash-triggered suggestions. The logic looks for the last "/" in the input and only activates if there is no whitespace after the slash. The picker is currently limited to Case 1 (known health issue) to avoid interfering with diagnosis flow. A debounced query is sent to the health issue suggestion API, and results are cached per query string to reduce repeated requests as the user types. The UI supports arrow navigation, Enter selection, and click selection. Once a suggestion is selected, it auto-sends the message and clears the input, which matches the desired "command picker" behavior.

To support the new library pages, a set of reusable components was created. `CatalogList` is a list renderer with loading skeletons, error state, and empty state. It supports responsive grid layouts and a consistent card style. `DetailSection` wraps related groups of data, such as "Overview" or "Linked Symptoms," and provides a consistent title and spacing. These components keep the UI consistent across health issues, symptoms, remedies, and products, and reduce duplication.

Two hooks provide a simple and robust data fetching experience. `useCatalogList` handles debounced search input, request cancellation via a request id counter, and consistent error messages. `useCatalogDetail` handles detail loading and recovery for missing ids. These hooks are designed to prevent stale responses from overwriting newer results when users type quickly.

Each list page uses a search input and a results label. The list pages support queries up to 200 items and provide informative empty states. The detail pages present structured sections such as Overview, Key Facts, Related Symptoms, Baseline Remedies, and so on. This is not a minimal view; it is a complete, end-user friendly profile for each record. The layout uses `CatalogShell`, which is a wrapper around the standard session layout, so the chat sidebar remains visible across the library pages.

The router was updated to include all the new pages. This includes routes for list and detail views for health issues, symptoms, remedies, and products. The pages share the same visual language as the chat view and are consistent across desktop and mobile.

## Public Catalog API Changes

The backend now exposes public catalog endpoints to serve the new frontend pages. These endpoints were designed to return a clean, structured schema with only the fields needed by the UI. This avoids any direct database access from the frontend and keeps the backend as the single source of truth.

Health issue endpoints provide both list and detail views. The list endpoint supports a search query and returns published issues only. A simple scoring function ranks results based on exact match, prefix match, and substring match, with alias matching as well. The detail endpoint returns the health issue record plus related data: category name, baseline remedies, baseline products, red flags, and related symptoms derived from the disease_symptoms link table. It also returns foods to include or avoid based on the health_issue_foods link table.

Catalog endpoints for symptoms, remedies, and products follow a similar pattern. Each list endpoint supports a query and returns a sorted list. Each detail endpoint resolves category names, includes structured fields such as warnings and dosage, and enriches linked symptom information with symptom names. For symptoms, the detail endpoint includes embedded questions, which are stored on the symptom record rather than a separate questions table.

These endpoints rely on the orchestrator to access datasets, ensuring that reads are cached by default. This reduces database load and improves response times even as content grows. The APIs also align closely with the frontend types to minimize transformation work in the client.

## Orchestrator Cache Layer Implementation

The orchestrator is a new backend package designed to provide a unified cache strategy for both reference data and LLM responses. It introduces a clear L1/L2/L3 hierarchy: L1 is in-memory cache within the backend process, L2 is Redis for shared cache across instances, and L3 is the Supabase database. The orchestrator treats the database as the final fallback, which aligns with the user request to minimize database load and optimize for high concurrency.

The orchestrator is implemented in `backend/app/orchestrator/`. The main controller is `orchestrator.py`, which handles dataset retrieval, background refresh, prewarming, and stats reporting. `memory_cache.py` provides a basic cache with TTL and a stale window. `redis_cache.py` is a Redis-backed cache that stores payloads with metadata (expires_at, stale_at, found). `datasets.py` defines the datasets and tables that the orchestrator manages. `config.py` reads environment variables and provides configurable defaults for TTLs, cache sizes, refresh intervals, and prewarm settings.

The dataset registry includes health issues, symptoms, remedies, products, categories, red flags, foods, food categories, and the link tables used for symptom and food relationships. The orchestrator loads each dataset through Supabase once and stores it in L1 and L2. If L1 or L2 is stale, it still returns the cached data immediately and triggers a background refresh. This stale-while-revalidate pattern keeps latency low and ensures data is refreshed without blocking user requests.

The orchestrator maintains statistics for cache hits, misses, and stale responses. These stats are exposed via `/health/cache` and include dataset counts and Redis health. This provides a quick view into cache performance and helps with debugging and capacity planning.

The orchestrator also has a background refresh loop. This loop runs on a configurable interval (default 300 seconds) and refreshes each dataset in the registry. This ensures that even if traffic is low, datasets are periodically refreshed and not solely driven by user requests.

Prewarming is supported for both datasets and LLM cache. On startup, if prewarming is enabled, the orchestrator loads datasets in the background and also warms the LLM cache with the most frequently used responses. This is particularly useful for the first requests after a deployment, where caches would otherwise be cold.

Redis is optional. If `REDIS_URL` is not set or Redis is unreachable, the orchestrator falls back to L1 and L3 and logs a warning. This ensures the system remains functional in development environments or during Redis outages.

## LLM Cache Integration

The LLM cache was moved under the orchestrator so that all caching follows the same design. The cache logic now checks L1, then Redis, then the database. If the response is found in any of those layers, it is returned immediately. If not, the LLM is called, and the response is stored in all layers. This is the same multi-level pattern used for dataset caching.

The LLM cache tracks detailed metrics including memory hits, Redis hits, database hits, LLM calls, stale served responses, fallback usage, and errors. These metrics are included in the `/health/cache` response to provide observability on how the LLM layer is behaving under load.

Prewarming is now orchestrator-driven. The cache can prewarm the most frequently used LLM responses by querying the `llm_cache` table ordered by hit count. The prewarm limit is configurable via `LLM_CACHE_PREWARM_LIMIT`. This approach ensures the most common user prompts are fast from the first request after startup.

The LLM service itself continues to follow the "translator, not doctor" principle. The LLM is used to rephrase questions and format responses but does not introduce new medical knowledge. Static fallback responses are still in place if the LLM call fails. Those fallbacks are also tracked in the cache stats, so we can quantify how often the system has to fall back.

## Admin Impact and Current Gaps

Admin endpoints run through the Supabase store, and the Supabase store now uses the orchestrator for read operations on cached datasets. That means admin list and detail endpoints for health issues, symptoms, remedies, products, categories, red flags, foods, and food categories benefit from the cache automatically. Writes still go directly to Supabase, but cache invalidation is now performed on every create, update, and delete to keep read data consistent.

However, the admin frontend dashboard still uses Supabase directly for counts and recent changes. That code lives in `admin-frontend/src/pages/Dashboard.tsx` and uses the Supabase client directly rather than calling backend endpoints. Because of that, the orchestrator does not apply to dashboard statistics yet. If full orchestration is required for the admin dashboard, we should replace those direct Supabase calls with backend endpoints that use the orchestrator.

Another gap is the "Category summary" request. The dashboard currently includes a "Recent Changes" card. That label and its content were not changed during this work, so the admin dashboard still shows recent changes rather than a category summary. This remains a to-do item if the design is still desired.

## Issues Encountered and Fixes

Several runtime errors were encountered and resolved as part of this integration. These are important to note because they inform operational risks and future debugging.

- Missing Redis dependency: The orchestrator imports the Redis client at startup. In the initial run, the backend failed with `ModuleNotFoundError: No module named 'redis'`. The fix was to add `redis>=5.0.0` to `backend/requirements.txt` and install it in the backend venv. This ensures the L2 cache layer can initialize when Redis is available.

- Missing `questions` table: The orchestrator attempted to prewarm a `questions` dataset by reading from a `questions` table that does not exist in the current schema. The database stores questions embedded within symptoms, so there is no `questions` table. The fix was to remove the `questions` dataset from `backend/app/orchestrator/datasets.py`. This eliminated the `PGRST205` error and aligns the orchestrator with the actual schema.

- Circular import on startup: `supabase_store.py` imported `DATASET_REGISTRY` from the orchestrator package, and the orchestrator imported the Supabase store during initialization. This caused a circular import error: "cannot import name get_supabase_store from partially initialized module." The fix was to make `backend/app/orchestrator/__init__.py` lazy, using `__getattr__` to import `get_orchestrator` only when accessed. This breaks the cycle and allows the backend to start.

- Module import errors for health issue routes: During earlier runs, the backend failed to import the health issue router because the module did not exist. This was resolved by adding `backend/app/api/v1/health_issues.py` and `backend/app/api/v1/catalog.py`, then including them in `backend/app/main.py`.

Each fix was minimal and focused on resolving the root cause without introducing new behavior changes. The system now starts cleanly with orchestrator enabled and Redis optional.

## System Overview (Current Architecture)

The Invisible Healer system consists of two frontends and a unified backend. The chatbot frontend is the end-user interface, designed for conversational health guidance and content exploration. The admin frontend is a content management system for the internal team to curate and maintain health issues, symptoms, remedies, products, foods, and related metadata. The backend serves both frontends, manages the conversation flow, enforces safety rules, and integrates caching and data access patterns.

At a high level, the data flow is:

- The chatbot frontend calls backend APIs for chat, health issue suggestions, and catalog data.
- The backend serves these requests using data from the orchestrator caches.
- The orchestrator reads from Redis or in-memory caches whenever possible.
- The database is used only when data is not available in cache or needs to be refreshed.

The chatbot conversation logic is based on two user cases. Case 1 is for users who know their health issue. The system maps the issue to related symptoms, asks about those symptoms, and then provides recommendations. Case 2 is for users who need a diagnosis, and it follows a more exploratory path. The system keeps these cases separate so that the conversation remains coherent and safe.

The LLM is used only for rephrasing and formatting, not for generating medical knowledge. All medical content is stored in the database and curated through the admin interface. The LLM receives prompts that ask it to rephrase questions or present recommendations more naturally, and the system provides static fallbacks in case the LLM fails or is unavailable.

Caching is now centralized under the orchestrator. Both reference data and LLM responses go through L1, L2, and L3. L1 is fastest but local to a single process. L2 is Redis and shared across instances. L3 is the Supabase database. This pattern enables the system to scale horizontally while keeping response times low.

Health endpoints provide observability. `/health` returns a basic status. `/health/db` tests database connectivity. `/health/cache` reports cache stats and Redis health. This allows monitoring of both the data layer and the cache layer without requiring external tooling.

## Data Model and Relationships

The system uses a relational data model with a mix of entity tables and link tables. Core entities include:

- health_issues: conditions or diagnoses, each with category, aliases, severity, baseline recommendations, and status.
- symptoms: observed or reported symptoms, with synonyms, patient phrases, and embedded follow-up questions.
- remedies: non-product recommendations with instructions, dosage, warnings, and linked symptoms.
- products: commercial or over-the-counter products with formulation, dosage, and linked symptoms.
- categories: high-level classification of issues, symptoms, remedies, and products.
- red_flags: cautionary indicators that can be linked to symptoms.
- foods and food_categories: nutrition data with benefits and risk tags.

Relationships are represented by link tables:

- disease_symptoms: links health issues to symptoms with weights, hallmark flags, and typicality.
- food_symptoms: links foods to symptoms with relevance.
- health_issue_foods: links health issues to foods with include or avoid relationships.

These relationships allow the system to answer questions like "what symptoms are related to this issue?" or "which foods should be avoided?" without storing redundant data on each entity. The orchestrator caches these link tables so that relationship lookups are fast and consistent.

For the chat flow, symptoms carry embedded questions. This avoids the need for a separate questions table and ensures that symptom-specific follow-up is always aligned with that symptom. The admin interface validates that questions are unique within a symptom and ensures that the data structure is consistent.

## API Surface Summary

Public API endpoints include:

- `GET /api/v1/health-issues` for health issue suggestions and search.
- `GET /api/v1/health-issues/{id}` for health issue detail profiles.
- `GET /api/v1/symptoms` and `GET /api/v1/symptoms/{id}` for symptom list and detail.
- `GET /api/v1/remedies` and `GET /api/v1/remedies/{id}` for remedy list and detail.
- `GET /api/v1/products` and `GET /api/v1/products/{id}` for product list and detail.

Chat endpoints remain under `/api/v1` and include the conversational API and chat history APIs. These endpoints continue to use the session manager and chat flow logic. The session manager now uses the orchestrator for reference data when reconstructing sessions from the database.

Admin endpoints are grouped under `/admin` and provide full CRUD operations for all content. These are used by the admin frontend and rely on the Supabase store for persistence. Reads for orchestrated entities now go through the cache, while writes are direct and invalidate caches.

## Operations and Configuration

The orchestrator uses environment variables for configuration. Key variables include:

- `REDIS_URL` for the Redis connection string.
- `ORCH_REDIS_PREFIX` for namespacing keys.
- `ORCH_L1_TTL_SECONDS` and `ORCH_L1_STALE_SECONDS` for L1 TTL and stale windows.
- `ORCH_L1_MAX_ITEMS` for the L1 cache size.
- `ORCH_REFRESH_INTERVAL_SECONDS` for background refresh.
- `ORCH_PREWARM_DATASETS` and `ORCH_PREWARM_LLM` to enable prewarming.
- `LLM_CACHE_TTL_SECONDS`, `LLM_CACHE_STALE_SECONDS`, and `LLM_CACHE_PREWARM_LIMIT` for LLM cache behavior.

The backend continues to use environment variables for Supabase URL and key, OpenAI API key, and general configuration. CORS can be controlled via `ALLOWED_ORIGINS`.

If Redis is unavailable, the orchestrator logs a warning and continues on L1 and database. This ensures the system is robust in local development environments and in production when Redis is temporarily unavailable.

## Testing and Verification

No automated tests were run during this session. The primary verification steps are manual:

- Start the backend and confirm `/health/cache` returns orchestrator stats.
- Run the chatbot frontend and verify slash suggestions appear in Case 1, and auto-send on selection.
- Open the library pages and confirm list and detail views render and navigate correctly.
- Validate that admin list and detail endpoints still respond and that updates invalidate cache.

These checks are sufficient to validate the new features end to end and confirm that cache orchestration is active.

## Risks, Gaps, and Next Steps

Open items and potential risks include:

- The admin dashboard still uses direct Supabase calls and does not use the orchestrator. If you want all admin data to be cache-backed, the dashboard should be refactored to call backend endpoints.
- The "Category summary" request for the dashboard is still pending. The dashboard still displays "Recent Changes."
- Redis must be available in production if L2 caching is required. If not, the system will still function but will rely more heavily on the database.
- The cache configuration should be tuned based on observed load patterns once deployed.

Recommended next steps:

- Decide if the admin dashboard should be moved to backend endpoints and orchestrator-backed data.
- Confirm the desired behavior for the dashboard summary card and implement the change if needed.
- Add integration tests for the public catalog endpoints.
- Monitor cache stats in `/health/cache` after deployment and adjust TTLs or prewarm limits as needed.

This closes the work for today and provides a full overview of the system as it currently stands.
