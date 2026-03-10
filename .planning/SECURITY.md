# Security Guardrails (GSD)

This project uses the threat-model guidance from:
- `security threat skill.md` (project root)

## Purpose

Treat security as a default execution gate for every GSD plan, not a post-launch task.

## Mandatory security gate for every PLAN

Every new `*-PLAN.md` must include a short **Security Checks** section covering:

1. Attack surface
- What new endpoints/pages/external integrations become reachable?
- Can anything be abused anonymously?

2. Auth + authorization
- Are authentication and permission checks enforced server-side?
- Any IDOR/BOLA risk from resource identifiers?

3. Input/output safety
- Input validation and safe parsing assumptions
- XSS/injection risk from rendered/stored content

4. Secrets + configuration
- No secrets in code/logs/frontend bundles
- Safe defaults for production (debug off, strict CORS, origin checks)

5. Abuse + availability
- Rate-limit/anti-abuse impact for expensive or auth endpoints
- Basic DoS considerations for new flows

6. Blast radius + observability
- What happens if this component is compromised?
- What logs/alerts would show misuse quickly?

## Priority baseline

- **P0 before exposure:** auth correctness, access control, secret hygiene, debug-off, secure config.
- **P1 after launch:** monitoring/alerting, dependency scanning cadence, abuse hardening.

## Agent execution rule

During implementation and review, explicitly check changes against this file and `security threat skill.md`.
If a critical security gap is discovered, fix immediately or block release until mitigated.
