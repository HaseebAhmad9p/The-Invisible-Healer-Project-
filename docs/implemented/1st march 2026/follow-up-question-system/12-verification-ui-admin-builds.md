# Verification - UI and Admin Pass

## Backend
```bash
cd backend && . .venv/bin/activate && python -m compileall app
```
Result: passed.

## Chatbot Frontend
```bash
npm run build --prefix chatbot-frontend
```
Result: passed.

## Admin Frontend
```bash
npm run build --prefix admin-frontend
```
Result: passed.

## Runtime Spot Check
Executed local follow-up call path with DB-unavailable fallback; policy defaults loaded and suggestions returned.
