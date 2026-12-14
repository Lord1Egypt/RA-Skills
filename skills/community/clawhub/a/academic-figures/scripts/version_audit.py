#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AF 8.3.3 版本号与资产卫生对拍（单一 registry = SKILL.md metadata version）。

检查项：
  1. SKILL.md / SKILL_ZH.md metadata version 一致
  2. evals/evals.json skill_version 一致
  3. scripts/gen_figure.py 文件头 "academic-figures vX.Y.Z" 一致
  4. references/changelog.md 当前版本标记一致
  5. mcp/af_engine 引擎镜像与 trunk 逐字节一致（防手改副本漂移）
  6. mcp/af_engine/previews 总字节 ≤ 2.0MB（v8.3.6 起 100dpi 缩略图预算）

用法：python3 scripts/version_audit.py   （问题列表非空 → exit 1）
"""
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW_BUDGET = 2_000_000


def _read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def _sha(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def audit():
    m = re.search(r"version:\s*([\d.]+)", _read("SKILL.md"))
    ver = m.group(1) if m else None
    bad = []
    if not ver:
        return None, ["SKILL.md 缺 metadata version"]
    for f in ("SKILL.md", "SKILL_ZH.md"):
        mm = re.search(r"version:\s*([\d.]+)", _read(f))
        if not mm or mm.group(1) != ver:
            bad.append(f"{f}: {mm.group(1) if mm else '?'} != {ver}")
    try:
        ev = json.loads(_read("evals/evals.json"))
        if ev.get("skill_version") != ver:
            bad.append(f"evals.json: {ev.get('skill_version')} != {ver}")
    except Exception as e:  # noqa: BLE001 - 报出具体解析错误更有用
        bad.append(f"evals.json: {e}")
    m2 = re.search(r"academic-figures v([\d.]+):", _read("scripts/gen_figure.py"))
    if not m2 or m2.group(1) != ver:
        bad.append(f"gen_figure.py header: {m2.group(1) if m2 else '?'} != {ver}")
    mc = re.search(r"\*\*v([\d.]+)（当前）\*\*", _read("references/changelog.md"))
    if not mc or mc.group(1) != ver:
        bad.append(f"changelog current: {mc.group(1) if mc else '?'} != {ver}")
    for f in ("gen_figure.py", "af_draw.py", "af_shared.py", "af_palette.py"):
        mp = os.path.join("mcp", "af_engine", f)
        if os.path.exists(os.path.join(ROOT, mp)) and _sha("scripts/" + f) != _sha(mp):
            bad.append(f"mirror drift: {f}")
    pv = os.path.join(ROOT, "mcp", "af_engine", "previews")
    tot = sum(os.path.getsize(os.path.join(pv, f))
              for f in os.listdir(pv) if f.endswith(".png"))
    if tot > PREVIEW_BUDGET:
        bad.append(f"previews 体积 {tot} > {PREVIEW_BUDGET} 预算")
    return ver, bad


if __name__ == "__main__":
    v, probs = audit()
    print(json.dumps({"version": v, "problems": probs}, ensure_ascii=False, indent=1))
    sys.exit(1 if probs else 0)
