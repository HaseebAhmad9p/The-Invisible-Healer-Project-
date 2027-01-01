# 15-02 — Invisible Healer public landing page

## Outcome

Replaced the public home page using the supplied Opsyra template's visual language. Inspected all four marketplace screenshots: centered dark hero, framed header, blue/cyan/lime gradient CTAs, violet horizon, grid borders, numbered labels, split section headings and illustrated three-column process cards.

- Added seven sections: hero, about, features, example interview, process, FAQ and closing CTA.
- Wrote Invisible Healer copy based on actual guided interview, source library and saved conversation behavior.
- All four Get Started links target `/chat`. Existing ProtectedRoute sends signed-out visitors to login with the return location; LoginForm returns them to chat.
- Added mobile navigation, native FAQ disclosure controls, a skip link, visible focus and reduced-motion rules. CSS is scoped to `.ih-landing`; existing application views retain their styling.
- Built a local SVG/CSS horizon and HTML interview illustrations. The example is labelled; preview answer chips are static spans, not misleading working controls.
- Updated title, description and social metadata.

## Validation

- `npm run build:chatbot`: passed; existing Browserslist age and bundle-size warnings remain.
- Targeted ESLint on `src/pages/Landing.tsx`: passed.
- Server-side render of the actual Landing component with StaticRouter/AuthProvider: passed. Verified one H1, seven sections, six FAQs, four Get Started links, valid fragment destinations, labelled example and absence of key prefix.
- Vite emitted a sandbox WebSocket-listen warning during the render check; rendering and assertions still completed successfully.
- `git diff --check`: passed.
- Full TypeScript check reports 15 errors in unchanged ChatSidebar, PrescriptionOverlay and useChat files, concerning properties on the existing PrescriptionPreview union. No landing page errors were reported.
- Browser visual checks and live clicks could not be completed: browser access host is unavailable and native Chrome inspection timed out. Responsive breakpoints were reviewed in source; pixel-perfect parity is not claimed.

## Security checks

Static React content only; no endpoints, backend changes, raw HTML injection, external embeds, credential handling or anonymous LLM calls. Protected chat routing remains intact. No fabricated clinical outcomes, testimonials or endorsements. The footer explains the educational scope and professional review requirement.

## Remaining review

Open the running chatbot home page to review the design at desktop and mobile widths. Runtime API key configuration and guided chat behavior are outside this presentation-only change.
