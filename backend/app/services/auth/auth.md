# Auth Services Folder

This folder implements the backend's custom authentication system.

## Main file

- `service.py`: contains `AuthService`, session helpers, token hashing, password login, Google login, audit logging, and session lookup helpers

## What this folder owns

- password-based registration and login
- Google sign-in verification
- session creation and revocation
- email verification and password reset token flows
- auth security alerts and audit logging

## Data model it works with

The service talks to app-level auth tables such as:

- `app_users`
- `auth_identities`
- `auth_sessions`
- `auth_audit_log`
- `auth_action_tokens`

## How this folder works

1. Public auth routes call `AuthService`.
2. The service normalizes email and hashes secrets or session tokens.
3. User and identity rows are created or checked in Supabase.
4. Sessions are issued and stored.
5. Audit events are written for success and failure cases.

This folder is the backend's app-auth implementation, separate from the public content APIs.
