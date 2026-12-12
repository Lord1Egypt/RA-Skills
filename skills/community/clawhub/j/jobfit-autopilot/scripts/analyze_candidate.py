"""Run phase-two Candidate Fit + Resume Fit + optimization analysis locally."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from jobfit_memory.analysis_service import analyze_candidate_and_resume  # noqa: E402


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Run the local phase-two JobFit analysis.")
    parser.add_argument("--job", required=True, help="UTF-8 JSON JD input")
    parser.add_argument("--profile", required=True, help="UTF-8 JSON Candidate Profile")
    parser.add_argument("--resume-version", choices=("A", "B"), required=True)
    parser.add_argument("--db", help="Optional SQLite database path; saves the analysis when supplied")
    parser.add_argument("--parent-analysis-id", type=int, help="Previous analysis for the same JD")
    args = parser.parse_args()
    job = json.loads(Path(args.job).read_text(encoding="utf-8"))
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    result = analyze_candidate_and_resume(job, profile, args.resume_version, args.db, args.parent_analysis_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
