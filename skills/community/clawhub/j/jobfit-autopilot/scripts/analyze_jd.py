"""Run the phase-one local JD analysis from a JSON job input."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory import analyze_job  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Analyze one JD locally and print structured JSON.")
    parser.add_argument("--input", required=True, help="Path to a UTF-8 JSON job input.")
    args = parser.parse_args()
    input_path = Path(args.input)
    job = json.loads(input_path.read_text(encoding="utf-8"))
    print(json.dumps(analyze_job(job), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
