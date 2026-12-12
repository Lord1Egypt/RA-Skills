"""atomic-edit-guard: CAS optimistic lock & Git-free micro-snapshot undo fuse."""

from __future__ import annotations

import sys
from pathlib import Path

_SKILL_ROOT = Path(__file__).resolve().parent.parent
_REPO_ROOT = _SKILL_ROOT.parent.parent
for _p in (str(_REPO_ROOT), str(_SKILL_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

__all__ = [
    "flock_ledger",
    "shadow_ring",
    "template_armor",
    "cas_hook",
    "atomic_cli",
]
