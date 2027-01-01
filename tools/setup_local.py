"""Install local dependencies and import source documents without external DBs."""
from pathlib import Path
import subprocess
import venv

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT/"backend"


def run(args, cwd=ROOT):
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True)


def main():
    python = BACKEND/".venv"/"bin"/"python"
    if not python.exists(): venv.create(BACKEND/".venv", with_pip=True)
    run([python,"-m","pip","install","-r","requirements.txt"], BACKEND)
    for folder in (ROOT, ROOT/"chatbot-frontend", ROOT/"admin-frontend"):
        run(["npm","ci","--no-audit","--no-fund"], folder)
    env = BACKEND/".env"
    if not env.exists():
        env.write_text("DATABASE_BACKEND=sqlite\nAPP_ENV=development\nOPENAI_API_KEY=\nALLOWED_ORIGIN_REGEX=^https?://(localhost|127\\.0\\.0\\.1)(:\\d+)?$\n")
        env.chmod(0o600)
    for frontend in ("chatbot-frontend", "admin-frontend"):
        path = ROOT/frontend/".env.local"
        if not path.exists(): path.write_text("VITE_API_BASE_URL=/api/v1\n")
    run([python,"scripts/import_local_data.py"], BACKEND)
    print("Local data is ready. Set OPENAI_API_KEY in backend/.env; run npm run admin:create, then npm run dev.")


if __name__ == "__main__": main()
