"""Initialize the local JobFit Memory SQLite database."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.storage import DEFAULT_DB_PATH, initialize_database  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path")
    args = parser.parse_args()
    print(f"Database ready: {initialize_database(args.db)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
