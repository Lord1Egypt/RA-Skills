"""hardfence skill 01: token-autopsy — session bill autopsy & snowball read-guard."""

from __future__ import annotations

import sys
from pathlib import Path

__version__ = "1.0.0"


def ensure_paths() -> Path:
    """Ensure hardfence repo root and scripts dir are importable regardless of CWD."""
    scripts_dir = Path(__file__).resolve().parent
    repo_root = scripts_dir.parents[2]
    for candidate in (str(repo_root), str(scripts_dir)):
        if candidate not in sys.path:
            sys.path.insert(0, candidate)
    return repo_root


ensure_paths()
