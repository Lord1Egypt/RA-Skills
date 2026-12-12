from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    try:
        from workbuddy_skill.cli import main as client_main
    except ImportError:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {
                        "code": "BOOTSTRAP_REQUIRED",
                        "message": "Run Python 3.12 scripts/bootstrap.py, then use its private interpreter to run this script.",
                    },
                }
            )
        )
        return 2
    if sys.version_info[:2] != (3, 12):
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": {"code": "UNSUPPORTED_PYTHON", "message": "Python 3.12 is required."},
                }
            )
        )
        return 2
    return client_main(release_path=here / "release.json")


if __name__ == "__main__":
    raise SystemExit(main())
