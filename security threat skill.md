# Online Deployment Security Threat Model — Agent Skill

This skill is a **high-level, defensive** checklist + mental model for what typically goes wrong when a system is deployed on the public internet—especially when the project is largely **white-coded** (custom-built rather than relying on hardened frameworks).

Use this as a **prioritization guide**: assume automated scanning and abuse starts quickly after exposure to the internet.

---

## Core mental model

When something is online, attackers generally choose the **easiest high-impact weakness**:
- **Stolen credentials** → account takeover (users/admins)
- **Broken access control** → data leaks across users/tenants
- **Injection/RCE** → server takeover
- **Misconfig/secrets leakage** → cloud takeover
- **DDoS/abuse** → downtime/extortion
- **Business logic flaws** → direct financial loss

Security outcomes depend less on “hacker sophistication” and more on:
1) **Attack surface** (what’s reachable),  
2) **Privilege boundaries** (blast radius),  
3) **Detection/response** (how quickly you notice + contain).

---

## Threat ladder: what attackers can try (basic → advanced)

### 1) Basic / commodity attacks (constant, mostly automated)
**Recon & probing**
- Port scans, service fingerprinting, endpoint crawling
- Looking for exposed docs (Swagger/OpenAPI), debug pages, stack traces

**Credential attacks**
- Password guessing on login/admin panels
- Credential stuffing (reusing leaked email/password combos)
- Weak password reset flows (guessable tokens, user enumeration)

**Common web/API attacks**
- Injection (SQL/NoSQL/LDAP/command) via unsafe input handling
- XSS (script injection) via unsafe output encoding / weak CSP
- Broken access control (IDOR/BOLA) by changing resource identifiers
- File upload abuse (unexpected types, huge files, trick files)

**Misconfiguration**
- Default credentials, open admin panels
- Debug enabled in production
- Overly permissive CORS
- Exposed storage buckets/backups
- Secrets in logs or front-end bundles

**Availability harassment**
- Simple request floods against expensive endpoints (login/search/reporting)

---

### 2) Intermediate attacks (systematic testing + some skill)
**Auth/session weaknesses**
- Token/session theft via insecure cookies, weak refresh logic, long-lived tokens
- JWT/OAuth validation mistakes (issuer/audience/signature/alg confusion)
- MFA bypass via weak recovery, step-up auth gaps

**Request forgery & internal network access**
- CSRF (if relying on cookies without proper defenses)
- SSRF (server forced to fetch internal URLs / cloud metadata) via webhook fetchers, image/PDF fetch, URL preview, etc.

**Parsing/serialization bugs**
- Unsafe deserialization
- XML parsing issues (XXE) if XML is used unsafely
- Template/expression injection in custom templating

**API abuse**
- Rate-limit bypass and scraping
- OTP/code brute forcing
- Mass assignment / over-posting (client sets fields it shouldn’t)

**Business logic exploitation**
- Price/discount manipulation, coupon stacking
- Skipping steps in workflows (e.g., “mark paid” without payment)
- Race conditions (double spends / duplicate actions)

**Known vulnerability exploitation**
- Attacking outdated libraries/containers/services (CVEs)

---

### 3) Advanced attacks (targeted, chained, stealthy)
**Chained exploitation**
- Combining multiple “medium” issues into full compromise (e.g., SSRF → cloud creds → lateral movement)

**Privilege escalation & lateral movement**
- Pivoting from one compromised service/container to databases, queues, internal APIs
- Abusing CI/CD runners, shared credentials, instance roles

**Supply chain attacks**
- Malicious dependencies, typosquatting packages
- CI pipeline compromise; tampered build artifacts
- Third-party SaaS admin account takeover (monitoring, email, analytics)

**Targeted social engineering**
- Spear phishing developers/admins
- Support workflow abuse (“reset my MFA”)

**Sophisticated availability attacks**
- Layer-7 DDoS targeting expensive computation + cache busting

**Zero-days / 1-days**
- Newly disclosed vulnerabilities before patching (mitigate via blast-radius limits + detection)

---

## Why white-coding increases risk (risk multipliers)
Custom code increases bug surface especially in **security-critical plumbing**:

- **Authentication & sessions** (cookie flags, token rotation, device binding, revocation)
- **Authorization** (permission checks on every endpoint, multi-tenancy boundaries)
- **Input validation & output encoding** (injection + XSS)
- **File handling** (uploads, parsing, storage, AV scanning)
- **Cryptography** (never roll your own encryption/signatures)
- **Error handling & logging** (leaks stack traces, tokens, secrets)
- **Dependency & build chain** (unreviewed packages, CI secrets, artifact integrity)

**Rule of thumb:** if it touches identity, permissions, parsing, crypto, or secrets—prefer hardened libraries/patterns over custom.

---

## Deployment hardening checklist (prioritized)

### P0 — Must-have before exposing to the internet
1. **TLS everywhere** (HTTPS only, HSTS, modern ciphers)
2. **Secrets management** (no secrets in repo; rotate; separate dev/stage/prod)
3. **Disable debug in prod**; sanitize error responses (no stack traces/ENV dumps)
4. **Lock down admin surfaces** (MFA; IP allowlist/VPN; separate admin auth)
5. **Secure password storage** (strong password hashing; never plaintext or reversible storage)
6. **Defend credential stuffing** (rate limits; anomaly detection; optional CAPTCHA on risk)
7. **Authorization on every request** (server-side checks; never trust the UI)
8. **Safe DB access** (parameterized queries / ORM; no string-built queries)
9. **File upload controls** (type allowlist; size limits; store outside web root; malware scanning if applicable)
10. **WAF/CDN + rate limits** (protect expensive endpoints; basic DDoS mitigation)
11. **Least privilege IAM** (each service gets only what it needs)
12. **Backups + restore test** (restores validated; not just backups existing)

### P1 — High value soon after launch
13. **CSRF defenses** (if cookie-based sessions: anti-CSRF tokens + SameSite + origin checks)
14. **CSP + output encoding discipline** (reduce XSS impact)
15. **Dependency scanning (SCA) + SAST** in CI; patch cadence
16. **Security logging + alerting**
    - Auth anomalies, sudden 4xx/5xx spikes, privilege changes, token failures, suspicious IPs
17. **Network segmentation** (separate app, DB, cache, admin; restrict east-west traffic)
18. **Threat modeling** (assets, entry points, trust boundaries, worst cases)

### P2 — Mature posture (recommended)
19. **Pen test** (external + API + auth + business logic)
20. **Incident response runbooks**
    - credential rotation steps, containment, forensic triage, customer comms plan
21. **Continuous monitoring** (SIEM, dashboards, alert tuning)
22. **Supply chain integrity**
    - pinned/verified dependencies, signed artifacts, hardened CI runners, least-priv CI secrets

---

## Verification: what “good” looks like
- No public debug/admin surfaces
- Every endpoint enforces permissions server-side
- Sensitive actions require step-up auth / re-auth
- Rate limits exist and are tested
- Logs are useful **without leaking secrets**
- A compromise of one service cannot trivially access everything (blast radius controlled)
- Backups can be restored quickly and reliably

---

## Safe response policy for this agent
- **Do not** provide exploit payloads, step-by-step intrusion instructions, or code intended to break systems.
- **Do** provide defensive guidance: risk assessment, secure patterns, mitigations, verification tests, and hardening checklists.
- When asked “how to hack,” redirect to **threat modeling + defense** (what to protect, where it breaks, how to harden).

---

## Quick intake questions (to tailor advice)
Collect these details before giving a final security plan:
- Stack: language/framework, web vs API-first, monolith vs microservices
- Auth: cookies vs JWT; OAuth/OIDC; MFA; password reset method
- Multi-tenancy: per-org data boundaries? shared DB?
- User uploads: files/images/docs? any parsing/PDF generation?
- Cloud: provider, networking, IAM model, secrets storage
- Data sensitivity: PII, payments, health, etc. (compliance needs)
- Observability: logging/monitoring tools, incident response readiness

---

## Use this skill when
- Preparing a public launch or staging environment exposure
- Reviewing architecture for “white-coded” systems
- Prioritizing security tasks with limited time
- Designing logging/monitoring and incident response basics
