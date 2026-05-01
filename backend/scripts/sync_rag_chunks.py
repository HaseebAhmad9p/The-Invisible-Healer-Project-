from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.rag import sync_rag_chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync existing admin chunks into rag_chunks.")
    parser.add_argument("--dry-run", action="store_true", help="Collect chunks and report changes without writing.")
    parser.add_argument("--no-embeddings", action="store_true", help="Upsert chunks without calling the embedding API.")
    parser.add_argument("--delete-stale", action="store_true", help="Delete vector rows whose source chunks no longer exist.")
    args = parser.parse_args()

    result = sync_rag_chunks(
        embed=not args.no_embeddings,
        dry_run=args.dry_run,
        delete_stale=args.delete_stale,
    )
    print(json.dumps(asdict(result), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
