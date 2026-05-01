# 03 How It Works - Videos

## Admin CRUD
- Route: `backend/app/admin/routes/videos.py`
- Handles slug uniqueness, publish/unpublish, and automatic embed/thumbnail derivation.

## End-User Surface
- No dedicated public videos API in `api/v1` currently.
- Videos are surfaced contextually through chat/prescription/follow-up when linked to condition.
