"""Create a local administrator; never uses a shared/default password."""
from getpass import getpass
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dotenv import set_key
from app.core.config import BACKEND_DIR, get_settings
from app.services.auth import get_auth_service
from app.core.database import get_supabase_client


def main():
    settings = get_settings()
    if settings.DATABASE_BACKEND != "sqlite": raise SystemExit("This command only provisions local SQLite users")
    email = input("Admin email: ").strip().lower()
    password = getpass("New password (at least 12 characters): ")
    if len(password) < 12: raise SystemExit("Use at least 12 characters")
    if password != getpass("Confirm password: "): raise SystemExit("Passwords do not match")
    user, session = get_auth_service().register_password(email, password, "Local administrator", ip=None, user_agent="local-provisioning")
    get_auth_service().revoke_session(session.token)
    get_supabase_client().table("app_users").update({"email_verified":True}).eq("id",user["id"]).execute()
    allowed = set(filter(None,(item.strip() for item in settings.ADMIN_ALLOWED_USER_IDS.split(","))))
    allowed.add(user["id"])
    value = ",".join(sorted(allowed))
    set_key(str(BACKEND_DIR/".env"), "ADMIN_ALLOWED_USER_IDS", value)
    set_key(str(BACKEND_DIR.parent/"admin-frontend"/".env.local"), "VITE_ADMIN_ALLOWED_USER_IDS", value)
    print("Local administrator created. Restart the backend and admin frontend to load the updated allowlists.")


if __name__ == "__main__": main()
