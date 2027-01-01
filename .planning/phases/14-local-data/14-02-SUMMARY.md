# Dashboard offline seed verification

- Confirmed SQLite has 1 health issue, 14 symptoms, 2 products, 3 categories and 440 chunks.
- Reimport completed with zero changed rows and 440 unchanged chunks; no duplicate seeding was needed.
- Local admin password login was verified, the account email marked verified, and backend/frontend administrator allowlists configured in ignored environment files. No credentials recorded here.
- Live server login returned 200; its dashboard returned 403 because the already-running backend retained its earlier configuration.
- Fresh in-process FastAPI startup with the configured admin session returned dashboard HTTP 200 and the expected counts. Temporary verification session revoked and cookie/login response files removed.
- Dashboard now shows the actual API failure and a Retry action instead of substituting zeros. Admin production build and diff whitespace check passed.
- User must stop the currently running npm dev process and restart it to load the updated backend allowlist. No authorization check was weakened.
- UI commit: e21b0274.
