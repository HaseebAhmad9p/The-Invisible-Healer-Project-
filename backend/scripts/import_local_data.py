"""Import supplied DOCX files into SQLite; optionally create OpenAI embeddings."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.config import get_settings
from app.core.database import get_supabase_client
from app.services.local_import import import_documents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(__file__).resolve().parents[2]/"Data")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--replace-imported", action="store_true")
    parser.add_argument("--embed", action="store_true", help="Explicitly call OpenAI to embed changed chunks")
    args = parser.parse_args()
    settings = get_settings()
    if settings.DATABASE_BACKEND != "sqlite": parser.error("Import is restricted to the local SQLite database")
    report = import_documents(args.data_dir, get_supabase_client(), dry_run=args.dry_run, replace=args.replace_imported)
    if not args.dry_run:
        from app.services.rag.indexer import sync_rag_chunks
        from dataclasses import asdict
        report["rag"] = asdict(sync_rag_chunks(embed=args.embed, delete_stale=True))
        target = Path(settings.LOCAL_DATABASE_PATH).resolve().parent/"import-report.json"
        target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
        print(f"Full source manifest: {target}")
    print(json.dumps({k:v for k,v in report.items() if k != "sources"},indent=2))


if __name__ == "__main__": main()
