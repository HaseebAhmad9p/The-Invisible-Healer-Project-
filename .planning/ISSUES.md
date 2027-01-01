# Deferred Issues

- Guided intake: add explicit answer correction/rewind and idempotent regenerate/edit-last handling; use `restart questionnaire` to correct a completed interview in the meantime.
- Clinical content review: resolve reversed blood-pressure notation, missing product strengths and unvalidated symptom-combination/dose rules before activating individualized medicine dosing.
- Consider separate rate-limit budgets for deterministic questionnaire turns and expensive AI calls while preserving abuse controls.

- Optional: richer doctor matching algorithm (symptom + severity + language + location) beyond current deterministic fallback.
- Optional: dedicated consultation booking flow in chatbot frontend (create consultation request directly).
- Optional: chatbot workflow for doctor-provided Google Meet consultation link handoff.
- Optional: add doctors dataset to orchestrator registry for cached public reads.
- Optional: admin MFA enforcement + IP allowlist/VPN gate for admin login surface.
- Optional: add centralized security event logging/alerts for auth anomalies and abuse spikes.
