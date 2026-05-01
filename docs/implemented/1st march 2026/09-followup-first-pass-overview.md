# Follow-Up Question System - First Pass (2026-03-01)

## Scope Delivered
This pass is **backend-first** and includes production safety controls for follow-up responses after recommendations:
- intent + relevance wrapper
- clarifying fallback for vague queries
- repeated-question escalation
- follow-up depth limit soft-close
- response word limit control
- session persistence fields + DB migration

## Why Backend-First
Backend-first gives maximum risk reduction quickly without coupling to frontend release timing.

## What Was Not Included
- Chat UI follow-up bubbles rendering
- Admin UI controls for follow-up policies

These are planned as explicit next-pass GSD plans.
