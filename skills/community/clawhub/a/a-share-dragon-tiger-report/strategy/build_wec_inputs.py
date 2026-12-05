#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v5.0 WEC+ima 层装配器（读 data.json → 写回顶层 wec 键）

用法（日更流水线第 ④.5 步，接在 build_gceo_quant_inputs.py 之后）：
    python3 "$SKILL/strategy/build_wec_inputs.py" "$D/data.json"

行为（强依赖，五层正交单向叠加）：
  * 仅当 data.v3.enabled 且 data.gceo.enabled 且 data.gceo_quant.enabled 时
    wec 才可能为 true；否则强制置 false，杜绝「引用不存在层」。
  * 调 wec_ext.build_wec_overlay(...) 生成 WEC 圆桌 + ima 蒸馏附录；
  * 写 data["wec"] = overlay（含 blocks），并把 _framework_version 升 v5.0；
  * --disable 置 wec.enabled=false，回滚到 v4.0 的 20 页（前 20 页逐字不变）；
  * 六条口径 / KNOWLEDGE / v3 五模块 / gcceo 映射 / 量化真值层 / 冻结闸门 /
    pipeline 打分一律不改。

回滚：python3 build_wec_inputs.py "$D/data.json" --disable
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from strategy import wec_ext as W              # noqa: E402


def assemble(data: dict, disable: bool = False) -> dict:
    v3 = data.get("v3") or {}
    gceo = data.get("gceo") or {}
    quant = data.get("gceo_quant") or {}
    v3_on = bool(v3.get("enabled"))
    gceo_on = v3_on and bool(gceo.get("enabled"))
    quant_on = gceo_on and bool(quant.get("enabled"))
    # v5.0 强依赖 gceo_quant ⊂ gceo ⊂ v3；任一关闭则本层一并关闭。
    enabled = bool(quant_on and not disable)

    # 只读复用 gceo_quant 已实算的闸门结论（不重跑、不改写）。
    verify = None
    qrows = (data.get("gceo_quant") or {}).get("universe") or {}
    if qrows.get("rows"):
        verify = {"rows": [{"code": r.get("code"),
                            "passed": (r.get("gate") == "通过")}
                           for r in qrows.get("rows", [])]}
    ov = W.build_wec_overlay(data, verify=verify, check_modules=True)
    ov["enabled"] = enabled
    ov["depends_on"] = {"v3.enabled": v3_on, "gceo.enabled": gceo_on,
                        "gceo_quant.enabled": quant_on}
    data["wec"] = ov
    data.setdefault("_caliber_version", "v2.3")
    # 框架版本随最外层开关升降：v5.0 / v4.0 / v3.1 / v3.0（回滚可逆）。
    data["_framework_version"] = ("v5.0" if enabled
                                  else "v4.0" if quant_on
                                  else "v3.1" if gceo_on else "v3.0")
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description="装配 v5.0 WEC+ima 层（圆桌提问 + 书目蒸馏）")
    ap.add_argument("data", help="data.json 路径（原地写回）")
    ap.add_argument("--disable", action="store_true",
                    help="置 wec.enabled=false，回滚到 v4.0 20 页")
    ap.add_argument("--print", action="store_true", help="打印装配摘要")
    args = ap.parse_args()

    p = pathlib.Path(args.data).expanduser().resolve()
    if not p.exists():
        sys.exit(f"[!] data.json 不存在：{p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    assemble(data, disable=args.disable)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    w = data["wec"]
    chk = w["non_invasive_check"]
    b = w["blocks"]
    if args.print or True:
        print("=" * 64)
        print(" v5.0 WEC 世界级专家委员会 + ima 知识蒸馏层装配器")
        print("=" * 64)
        print(f" wec.enabled = {w['enabled']}  framework = {data['_framework_version']}")
        print(f" 依赖：v3={w['depends_on']['v3.enabled']} / gceo={w['depends_on']['gceo.enabled']}"
              f" / quant={w['depends_on']['gceo_quant.enabled']}")
        print(f" 非侵入自检 {chk['passed']}/{chk['total']} all_ok={chk['all_ok']} "
              f"| 复用 25 项 + WEC/ima 2 项")
        print(f" 视角组 {b['counts']['lenses']} 组 | 圆桌 {b['counts']['roundtable_n']} 只"
              f"（价值闸门触发 {b['counts']['gate_open']}）")
        print(f" ima 蒸馏 {b['counts']['ima_kb']} 库 {b['counts']['ima_total']} 条[书目级]"
              f" | 底稿 {b['ima_doc']}")
        print(f" 回滚：wec.enabled=false → v4.0 20 页；WEC 三无边界（无剔除/打分/仓位上调）")
        print(f" 写回：{p}")
        print("=" * 64)
    return 0 if chk["all_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
