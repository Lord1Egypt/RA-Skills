"""区间运算原子包：从证据/转录提取区间、通用区间代数与校验（纯数据计算，不是时间线）。"""

from __future__ import annotations

from . import calc, extract, validate

ATOMS: dict[str, object] = {
    "extract": extract,
    "calc": calc,
    "validate": validate,
}
