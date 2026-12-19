"""统一 evidence 合并原子包。"""

from __future__ import annotations

from . import merge

ATOMS: dict[str, object] = {
    "merge": merge,
}
