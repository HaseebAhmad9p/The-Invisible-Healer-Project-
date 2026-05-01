# Weekly Priority Plan (Through Friday)

Date: 2026-01-25
Owner: Invisible Healer team
Goal: deliver P0/P1/P2 items with clear execution steps and acceptance criteria.

## Priority Summary

P0 (must ship first)
- Recommendation follow-up system: after prescriptions, answer user questions reliably.
- Linking correctness audit: confirm all health issue/symptom/remedy/product/food links are correct.

P1 (ship this week)
- Blogs: admin + end-user catalog access + links in chat after prescriptions.
- Doctors: admin + end-user catalog access + links in chat after prescriptions.

P2 (next after P1)
- Videos: admin + end-user catalog access + links in chat after prescriptions.
- Stripe payments for consultations.
- Login with Google ID + Invisible Healer ID for end users.

## Workstreams and How We Will Do This

### P0. Recommendation Follow-up System

What
- After the prescription response is sent, users can ask follow-up questions and receive structured answers.

How
1. Define the follow-up response contract in backend (input, output, context scope).
2. Implement a follow-up handler in chat flow that:
   - Uses the current session recommendations as context.
   - Uses the LLM only for rephrasing, not medical content.
   - Falls back to safe static responses if LLM fails.
3. Add UI affordance (optional) to encourage follow-up questions.
4. Add cache support in orchestrator LLM cache for follow-up responses.

Why
- Users naturally ask for clarification after prescriptions. The system must handle this safely and consistently.

Acceptance Criteria
- A follow-up question returns a structured, safe response.
- Uses cached LLM responses when available.
- No new medical claims outside database scope.

### P0. Linking Correctness Audit

What
- Ensure all links between health issues, symptoms, remedies, products, foods, and categories are correct.

How
1. Verify link tables:
   - disease_symptoms
   - health_issue_foods
   - food_symptoms
2. Validate embedded links in remedies/products (linked_symptoms arrays).
3. Add admin-side validation checks for missing or invalid IDs.
4. Run a consistency report (script or API endpoint) to flag broken links.

Why
- Incorrect links break recommendations and can cause incorrect content exposure.

Acceptance Criteria
- Zero broken references in link tables.
- Admin attempts to save invalid links are blocked.

### P1. Blogs (Admin + End User)

What
- Admin CRUD for blog posts.
- End-user catalog page with list and detail views.
- Blog links appear in chat after prescriptions.

How
1. Admin
   - Verify CRUD routes for blog posts.
   - Add status workflows (draft/published).
   - Ensure image upload works.
2. End-user
   - Add blog list page and detail page to chatbot catalog.
   - Add API endpoints for list/detail (published only).
3. Chat
   - After recommendations, append a "Related blogs" section with links.

Why
- Blogs provide educational depth and keep users in the product ecosystem.

Acceptance Criteria
- Blog posts can be created/edited/published.
- End users can browse blogs in catalog.
- Chat response includes blog links when relevant.

### P1. Doctors (Admin + End User)

What
- Admin CRUD for doctors.
- End-user catalog page with list and detail views.
- Doctor links appear in chat after prescriptions.

How
1. Admin
   - Verify doctor CRUD routes and validations.
   - Ensure profile photo upload works.
2. End-user
   - Add doctors list and detail pages.
   - Add API endpoints for list/detail (active only).
3. Chat
   - Append "Consult a doctor" links in recommendation output.

Why
- Provides a clear path from guidance to professional help.

Acceptance Criteria
- Doctor profiles are manageable in admin.
- End-user catalog pages are live.
- Chat responses include doctor links where appropriate.

### P2. Videos (Admin + End User)

What
- Admin CRUD for videos.
- End-user catalog page with list and detail views.
- Video links appear in chat after prescriptions.

How
1. Admin
   - Verify video CRUD routes and thumbnail upload.
   - Support draft/published status.
2. End-user
   - Add videos list and detail pages.
   - Add API endpoints for list/detail (published only).
3. Chat
   - Append "Related videos" links in recommendation output.

Why
- Adds high-retention content and multimedia education.

Acceptance Criteria
- Videos can be published and appear in catalog.
- Chat links to relevant videos.

### P2. Stripe Payments (Consultations)

What
- Payment flow for consultation requests using Stripe.

How
1. Define payment intent API in backend.
2. Build checkout UI in admin or end-user flow.
3. Add webhook handling for payment confirmation.
4. Store payment status in consultation_requests.

Why
- Enables monetization and professional consultations.

Acceptance Criteria
- Payment intent created and confirmed.
- Consultation status updates after payment.

### P2. Login with Google ID + Invisible Healer ID

What
- End-user authentication with Google login and internal ID.

How
1. Add auth provider integration (Supabase Auth or custom).
2. Store Invisible Healer ID mapping in user profile.
3. Protect user-specific data with RLS.

Why
- Needed for personalization and compliance.

Acceptance Criteria
- Users can sign in with Google.
- Invisible Healer ID is created and stored.
- Access is scoped to the user.

## Integration Notes (End-User Access)

End user access means:
- Catalog pages exist for blogs/doctors/videos.
- Chat responses include relevant links after prescriptions.
- Links route to detail pages within the chatbot frontend.

## Proposed Execution Order (This Week)

1. P0: Recommendation follow-up system
2. P0: Linking correctness audit
3. P1: Blogs (admin + end-user + chat links)
4. P1: Doctors (admin + end-user + chat links)
5. P2: Videos (admin + end-user + chat links)
6. P2: Stripe payments
7. P2: Login (Google + Invisible Healer ID)

## Dependencies and Risks

- P0 linking audit depends on accurate current data.
- P1 end-user pages depend on published status fields.
- Stripe requires webhook setup and environment secrets.
- Login requires RLS and user table policies.

