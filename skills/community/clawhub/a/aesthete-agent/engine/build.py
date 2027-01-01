#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/build.py — 端到端编排(0.76):brief → 世界 → 草稿 → 页面 → 闸门 → 清单。

一条命令把引擎各层串起来,任何一步失败即停,不产半成品:

  brief ──concept.rank──▶ world(未指定时取候选第一名并记下理由)
        ──scaffold──▶ doc.json(aesthete.doc/1)
        ──render──▶ page.html
        ──wow/copy/validate──▶ 闸门结果
        ──可选 L1──▶ render_audit(audit)
        ──▶ manifest.json(aesthete.build/1:路径/sha/闸门/理由)

用法:
  python engine/cli.py build --brief engine/examples/brief-full.json --world nocturne --out-dir .tmp/build-demo
  python engine/cli.py build --brief engine/examples/brief-full.json --out-dir out/ --audit
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from engine import microcopy as copy_mod  # noqa: E402
from engine import render as render_mod  # noqa: E402
from engine import scaffold as scaffold_mod  # noqa: E402
from engine import wow as wow_mod  # noqa: E402
from engine.brief import rank  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

BUILD_SCHEMA = "aesthete.build/1"


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def choose_world(brief, world=None):
    """返回 (world_key, why):显式指定直接用;否则用概念卡排序第一名。"""
    if world:
        if world not in WORLDS:
            raise ValueError(f"未知世界 {world!r}")
        return world, ["显式指定"]
    r = rank(brief)
    if not r:
        return "longform", ["无匹配,回退 longform"]
    return r[0]["world"], r[0].get("why") or []


def build(brief, world=None, out_dir=".", name=None, do_audit=False,
          width=1440, height=900, accent=None):
    wk, why = choose_world(brief, world)
    doc = scaffold_mod.scaffold(brief, wk)
    errs = render_mod.validate(doc)
    if errs:
        raise ValueError("doc 校验失败: " + "; ".join(errs))
    wow = wow_mod.check(doc)
    copy_issues = scaffold_mod.copy_audit(doc)
    p1_copy = [x for x in copy_issues if x["sev"] == "P1"]
    ok_gates = wow["pass"] and not p1_copy

    html = render_mod.render(doc)
    doc_text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    os.makedirs(out_dir, exist_ok=True)
    stem = name or wk
    page_path = os.path.join(out_dir, stem + ".html")
    doc_path = os.path.join(out_dir, stem + ".doc.json")
    with open(page_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    with open(doc_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(doc_text)

    manifest = {
        "schema": BUILD_SCHEMA,
        "world": wk,
        "world_why": why,
        "brief_sha": _sha(json.dumps(brief, ensure_ascii=False, sort_keys=True)),
        "doc": {"path": os.path.relpath(doc_path, out_dir), "sha256": _sha(doc_text)},
        "page": {"path": os.path.relpath(page_path, out_dir), "sha256": _sha(html),
                 "bytes": len(html.encode("utf-8"))},
        "gates": {
            "render_validate": True,
            "wow": {"pass": wow["pass"], "score": wow["score"], "reasons": wow["reasons"]},
            "copy_p1": p1_copy,
            "l1": None,
        },
        "ok": ok_gates,
    }

    if do_audit:
        try:
            sys.path.insert(0, os.path.join(ROOT, "scripts"))
            import render_audit
            acc = accent or WORLDS[wk].palette["accent"]
            data = render_audit.measure(page_path, width, height, acc)
            findings = render_audit.audit(data, width, acc)
            p1 = [x for x in findings if x["sev"] == "P1"]
            p2 = [x for x in findings if x["sev"] == "P2"]
            manifest["gates"]["l1"] = {
                "viewport": [width, height], "p1": len(p1), "p2": len(p2),
                "findings": [f"{x['sev']} {x['code']}: {x['msg']}" for x in findings],
            }
            manifest["ok"] = manifest["ok"] and not p1
        except Exception as e:
            manifest["gates"]["l1"] = {"error": f"{type(e).__name__}: {e}"}
            manifest["ok"] = False

    man_path = os.path.join(out_dir, stem + ".manifest.json")
    with open(man_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return manifest


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--world")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--name")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--accent")
    a = ap.parse_args()
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    m = build(brief, a.world, a.out_dir, a.name, a.audit, a.width, a.height, a.accent)
    print(json.dumps(m, ensure_ascii=False, indent=1))
    return 0 if m["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
