#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v6.0 伍朝辉操盘体系层装配器（读 data.json → 写回顶层 wzch 键）

用法（日更流水线第 ④.6 步，接在 build_wec_inputs.py 之后）：
    python3 "$SKILL/strategy/build_wzch_inputs.py" "$D/data.json"

行为（强依赖，六层正交单向叠加）：
  * 仅当 data.v3.enabled 且 data.gceo.enabled 且 data.gceo_quant.enabled
    且 data.wec.enabled 时 wzch 才可能为 true；否则强制置 false，
    杜绝「引用不存在层」。
  * 调 wzch_ext.build_wzch_overlay(...) 生成三态标签 + 情绪仪表盘 +
    芙蓉出水词桥 + 庄家弱点清单；
  * 写 data["wzch"] = overlay（含 blocks），并把 _framework_version 升 v6.0；
  * --disable 置 wzch.enabled=false，回滚到 v5.0 的 22 页（前 22 页逐字不变）；
  * 六条口径 / KNOWLEDGE / v3 五模块 / gcceo 映射 / 量化真值层 / WEC 圆桌 /
    冻结闸门 / pipeline 打分一律不改。

回滚：python3 build_wzch_inputs.py "$D/data.json" --disable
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

from strategy import wzch_ext as Z              # noqa: E402


def assemble(data: dict, disable: bool = False) -> dict:
    v3 = data.get("v3") or {}
    gceo = data.get("gceo") or {}
    quant = data.get("gceo_quant") or {}
    wec = data.get("wec") or {}
    v3_on = bool(v3.get("enabled"))
    gceo_on = v3_on and bool(gceo.get("enabled"))
    quant_on = gceo_on and bool(quant.get("enabled"))
    wec_on = quant_on and bool(wec.get("enabled"))
    # v6.0 强依赖 wec ⊂ gceo_quant ⊂ gceo ⊂ v3；任一关闭则本层一并关闭。
    enabled = bool(wec_on and not disable)

    # 只读复用 gceo_quant 已实算的闸门结论（不重跑、不改写）。
    verify = None
    qrows = (data.get("gceo_quant") or {}).get("universe") or {}
    if qrows.get("rows"):
        verify = {"rows": [{"code": r.get("code"),
                            "passed": (r.get("gate") == "通过")}
                           for r in qrows.get("rows", [])]}
    ov = Z.build_wzch_overlay(data, verify=verify, check_modules=True)
    ov["enabled"] = enabled
    ov["depends_on"] = {"v3.enabled": v3_on, "gceo.enabled": gceo_on,
                        "gceo_quant.enabled": quant_on, "wec.enabled": wec_on}
    data["wzch"] = ov
    data.setdefault("_caliber_version", "v2.3")
    # 框架版本随最外层开关升降：v6.0 / v5.0 / v4.0 / v3.1 / v3.0（回滚可逆）。
    data["_framework_version"] = ("v6.0" if enabled
                                  else "v5.0" if wec_on
                                  else "v4.0" if quant_on
                                  else "v3.1" if gceo_on else "v3.0")
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description="装配 v6.0 伍朝辉操盘体系层（三态标签 + 情绪仪表盘）")
    ap.add_argument("data", help="data.json 路径（原地写回）")
    ap.add_argument("--disable", action="store_true",
                    help="置 wzch.enabled=false，回滚到 v5.0 22 页")
    ap.add_argument("--print", action="store_true", help="打印装配摘要")
    args = ap.parse_args()

    p = pathlib.Path(args.data).expanduser().resolve()
    if not p.exists():
        sys.exit(f"[!] data.json 不存在：{p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    assemble(data, disable=args.disable)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    z = data["wzch"]
    chk = z["non_invasive_check"]
    b = z["blocks"]
    if args.print or True:
        print("=" * 64)
        print(" v6.0 伍朝辉操盘体系只读旁路层装配器")
        print("=" * 64)
        print(f" wzch.enabled = {z['enabled']}  framework = {data['_framework_version']}")
        print(f" 依赖：v3={z['depends_on']['v3.enabled']} / gceo={z['depends_on']['gceo.enabled']}"
              f" / quant={z['depends_on']['gceo_quant.enabled']} / wec={z['depends_on']['wec.enabled']}")
        print(f" 非侵入自检 {chk['passed']}/{chk['total']} all_ok={chk['all_ok']} "
              f"| 复用 27 项 + WZCH 2 项")
        print(f" 三态标签 {b['counts']['tri_n']} 只 | 情绪仪表盘 [{b['counts']['dial_state']}]"
              f" | 底稿 {b['doc']}")
        print(f" 回滚：wzch.enabled=false → v5.0 22 页；三无边界（无剔除/打分/仓位上调）")
        print(f" 写回：{p}")
        print("=" * 64)
    return 0 if chk["all_ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
