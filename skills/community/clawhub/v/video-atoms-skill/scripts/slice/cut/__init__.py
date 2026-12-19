"""裁切校验原子包：cut.verify（只校验产物，不做裁切动作）。"""

from __future__ import annotations

from . import verify

ATOMS: dict[str, object] = {
    "verify": verify,
}
