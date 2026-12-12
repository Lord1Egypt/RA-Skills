"""Create the ignored JobFit Candidate Profile from existing ResumeBridge A/B files."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from jobfit_memory.profile_migration import migrate_resume_bridge_profiles  # noqa: E402


if __name__ == "__main__":
    print(json.dumps(migrate_resume_bridge_profiles(), ensure_ascii=False, indent=2))
