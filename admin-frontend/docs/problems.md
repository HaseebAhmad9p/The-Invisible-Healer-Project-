# Pillar 4: Admin Panel Problems & Solutions

**Source:** MASTER-PROJECT-ANALYSIS.md Section 3.4

---

## Current Security: NONE

```python
# Current "security" - Environment variable check
def require_admin_enabled():
    if not is_admin_enabled():
        raise HTTPException(status_code=404)  # Pretend it doesn't exist
```

### Why This Is Terrible

- Anyone who guesses `/admin/health-issues` can access it (if ADMIN_ENABLED=true)
- In dev mode, it's always enabled
- No audit trail of who changed what
- Medical data can be modified by anyone

---

## Production Admin Security Options

### Option 1: API Key Authentication (Simple, Good for Now)

```python
# backend/app/core/admin_auth.py
from fastapi import Header, HTTPException
import os
import secrets

ADMIN_API_KEY = os.environ.get("ADMIN_API_KEY")

async def require_admin_key(x_admin_key: str = Header(...)):
    if not ADMIN_API_KEY:
        raise HTTPException(500, "Admin key not configured")
    if not secrets.compare_digest(x_admin_key, ADMIN_API_KEY):
        raise HTTPException(401, "Invalid admin key")
    return True

# Usage in router
router = APIRouter(
    prefix="/admin",
    dependencies=[Depends(require_admin_key)]
)
```

---

### Option 2: JWT + Roles (Better for Teams)

```python
# backend/app/core/admin_auth.py
from jose import JWTError, jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def require_admin_role(credentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=["HS256"])
        if payload.get("role") != "admin":
            raise HTTPException(403, "Admin role required")
        return payload
    except JWTError:
        raise HTTPException(401, "Invalid token")
```

---

### Option 3: Supabase Auth + RLS (Best for Production)

Use Supabase's built-in auth with custom claims:

```sql
-- In Supabase SQL Editor
-- Create admin role check
CREATE OR REPLACE FUNCTION is_admin()
RETURNS BOOLEAN AS $$
BEGIN
    RETURN (
        SELECT (raw_user_meta_data->>'role')::text = 'admin'
        FROM auth.users
        WHERE id = auth.uid()
    );
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- RLS policy for admin tables
CREATE POLICY "admin_only" ON health_issues
    FOR ALL USING (is_admin());
```

---

## Decision Matrix

| Option | Setup Time | Security | Team Support | Audit Trail |
|--------|------------|----------|--------------|-------------|
| API Key | 1 hour | Medium | No | No |
| JWT + Roles | 1 day | High | Yes | Possible |
| Supabase Auth | 2 days | High | Yes | Yes |

**Recommendation:** Start with API Key now (1 hour), migrate to Supabase Auth when adding user accounts.

---

## Action Items

| Task | Effort | Priority |
|------|--------|----------|
| Add API key protection | 1 hour | HIGH |
| Add audit logging | 2 hours | MEDIUM |
| Migrate to Supabase Auth | 2 days | LATER |
