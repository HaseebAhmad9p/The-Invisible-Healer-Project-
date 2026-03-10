# Missed Items And Next Actions

## Missed/Incomplete
1. Fully locked-down admin authorization
- Missing strict admin role enforcement middleware/dependency.

2. Secrets hygiene completion
- Example/env template files contain real secret values and need cleanup + credential rotation.

3. Flow alignment cleanup
- Case 2 standalone flow exists but is not currently routed.

4. Auth consistency across frontends
- Admin frontend still relies on separate Supabase client auth flow.

5. Optional settings persistence route
- Chatbot settings API has fallback because backend route is absent.

6. Automated test coverage
- No project-level backend/frontend test suites found (excluding dependency package tests).

## Recommended Next Actions (Execution Order)
1. Secrets emergency fix
- rotate keys, scrub tracked values, enforce placeholder-only templates.
2. Admin auth hardening
- add server-side admin authorization + route guard.
3. Route/flow cleanup
- wire or remove case2 path and align file locations/comments.
4. API contract cleanup
- remove or fix stale `/auth/signup` admin auth API client call.
5. Implementation parity
- either implement `/settings/preferences` backend route or remove client call.
6. Add regression tests
- route-level auth tests, session ownership tests, critical chat flow tests.
