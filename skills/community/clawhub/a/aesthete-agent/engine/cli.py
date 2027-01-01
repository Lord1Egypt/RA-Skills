#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/cli.py — 统一命令行入口(0.70)。

把引擎各层挂在一组子命令后面;每个子命令只做一层的事,失败给非零退出码:

  concepts   brief → ≥3 张概念卡(engine.concept)
  render     内容模型 → 页面(engine.render)
  wow        惊艳闸四条(engine.wow)
  assets     素材校验(engine.assets)
  manifest   12 世界清单复算(engine.manifest)
  diff       L2 语义视觉 diff(scripts.visual_diff)
  arena      L3 成对竞技场(engine.arena)

用法示例:
  python engine/cli.py concepts --brief engine/examples/brief.json --out docs/demo/concepts.html
  python engine/cli.py render --doc engine/examples/worlds/docs.json --out docs/demo/w-docs.html
  python engine/cli.py wow --doc engine/examples/worlds/docs.json
  python engine/cli.py manifest --check
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))


def _cmd_cards(a):
    from engine import concept
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    items = concept.cards(brief, top=a.top)
    if a.json or not a.out:
        print(json.dumps(items, ensure_ascii=False, indent=1))
    if a.out:
        html = concept.board(brief, items)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        print(f"board {len(html)} chars -> {a.out}")
    return 0


def _cmd_render(a):
    from engine import render
    if a.check:
        errs = render.check_doc(a.doc)
        for e in errs:
            print("ERR", e)
        return 1 if errs else 0
    html = render.render_file(a.doc, a.out)
    print(f"rendered {len(html)} chars" + (f" -> {a.out}" if a.out else ""))
    return 0


def _cmd_wow(a):
    from engine import wow
    with open(a.doc, encoding="utf-8") as f:
        r = wow.check(json.load(f))
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["pass"] else 1


def _cmd_assets(a):
    from engine import assets
    r = assets.verify_assets(a.dir, strict=a.strict)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 1 if r["errors"] else 0


def _cmd_manifest(a):
    from engine import manifest
    if a.write:
        for p in manifest.write_all():
            print("wrote", os.path.relpath(p, ROOT))
    errs = manifest.check(verbose=not a.json)
    if a.json:
        print(json.dumps({"ok": not errs, "errors": errs}, ensure_ascii=False))
    return 1 if errs else 0


def _cmd_diff(a):
    import visual_diff
    r = visual_diff.diff(a.baseline, a.current, a.cell, a.threshold)
    text = json.dumps(r, ensure_ascii=False, indent=1)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
    print(f"L2 {r['verdict'].upper()} — {r['changed_blocks']}/{r['blocks']} blocks, "
          f"{len(r['regions'])} region(s)")
    for x in r["regions"][:6]:
        print(f"  [{x['severity']}] {x['desc']}")
    if a.fail_on and {"identical": 0, "minor": 1, "review": 2,
                      "major": 3}[r["verdict"]] >= {"review": 2, "major": 3}[a.fail_on]:
        return 1
    return 0


def _cmd_arena(a):
    from engine import arena
    db = arena.load(a.db)
    if a.arena_cmd == "add":
        pid = arena.add_pair(db, a.a, a.b, a.seed)
        arena.save(db, a.db)
        print(pid, "A:", db["pairs"][-1]["shown"]["A"], "B:", db["pairs"][-1]["shown"]["B"])
        return 0
    if a.arena_cmd == "vote":
        out = arena.vote(db, a.pid, a.choice, a.rater)
        arena.save(db, a.db)
        print(json.dumps(out, ensure_ascii=False))
        return 0
    if a.arena_cmd == "show":
        p = arena._pair(db, a.pid)
        print(f"{p['id']}  A: {p['shown']['A']}  B: {p['shown']['B']}  votes: {len(p['votes'])}")
        return 0
    rep = arena.report(db)
    print(json.dumps(rep, ensure_ascii=False, indent=1) if a.json else
          f"pairs={rep['pairs']} votes={rep['votes']} agreement={rep['agreement']}")
    return 0


def _cmd_repair(a):
    from engine import repair
    r = repair.repair(a.page, a.apply, a.width, a.height, a.accent)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["after"]["p1"] == 0 else 1


def _cmd_scaffold(a):
    from engine import scaffold as sc, render as r, wow as w
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    doc = sc.scaffold(brief, a.world)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
    errs = r.validate(doc)
    ww = w.check(doc)
    issues = sc.copy_audit(doc)
    print(json.dumps({"world": a.world, "valid": not errs, "wow": ww,
                      "copy_issues": issues, "out": a.out}, ensure_ascii=False, indent=1))
    p1 = [x for x in issues if x["sev"] == "P1"]
    return 0 if not errs and ww["pass"] and not p1 else 1


def _cmd_build(a):
    from engine import build as b
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    m = b.build(brief, a.world, a.out_dir, a.name, a.audit, a.width, a.height, a.accent)
    print(json.dumps(m, ensure_ascii=False, indent=1))
    return 0 if m["ok"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aesthete", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    bd = sub.add_parser("build")
    bd.add_argument("--brief", required=True)
    bd.add_argument("--world")
    bd.add_argument("--out-dir", default=".")
    bd.add_argument("--name")
    bd.add_argument("--audit", action="store_true")
    bd.add_argument("--width", type=int, default=1440)
    bd.add_argument("--height", type=int, default=900)
    bd.add_argument("--accent")
    bd.set_defaults(fn=_cmd_build)

    sf = sub.add_parser("scaffold")
    sf.add_argument("--brief", required=True)
    sf.add_argument("--world", required=True)
    sf.add_argument("--out")
    sf.set_defaults(fn=_cmd_scaffold)

    c = sub.add_parser("cards")
    c.add_argument("--brief", required=True)
    c.add_argument("--out")
    c.add_argument("--top", type=int, default=3)
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=_cmd_cards)

    r = sub.add_parser("render")
    r.add_argument("--doc", required=True)
    r.add_argument("--out")
    r.add_argument("--check", action="store_true")
    r.set_defaults(fn=_cmd_render)

    w = sub.add_parser("wow")
    w.add_argument("--doc", required=True)
    w.set_defaults(fn=_cmd_wow)

    s = sub.add_parser("assets")
    s.add_argument("--dir", required=True)
    s.add_argument("--strict", action="store_true")
    s.set_defaults(fn=_cmd_assets)

    m = sub.add_parser("manifest")
    m.add_argument("--write", action="store_true")
    m.add_argument("--check", action="store_true")
    m.add_argument("--json", action="store_true")
    m.set_defaults(fn=_cmd_manifest)

    rp = sub.add_parser("repair")
    rp.add_argument("page")
    rp.add_argument("--apply", action="store_true")
    rp.add_argument("--width", type=int, default=1440)
    rp.add_argument("--height", type=int, default=900)
    rp.add_argument("--accent")
    rp.set_defaults(fn=_cmd_repair)

    d = sub.add_parser("diff")
    d.add_argument("baseline")
    d.add_argument("current")
    d.add_argument("--cell", type=int, default=32)
    d.add_argument("--threshold", type=float, default=0.10)
    d.add_argument("--json")
    d.add_argument("--fail-on", choices=["review", "major"])
    d.set_defaults(fn=_cmd_diff)

    ar = sub.add_parser("arena")
    ar.add_argument("--db", default=arena_default())
    asub = ar.add_subparsers(dest="arena_cmd", required=True)
    aa = asub.add_parser("add")
    aa.add_argument("a")
    aa.add_argument("b")
    aa.add_argument("--seed", type=int)
    av = asub.add_parser("vote")
    av.add_argument("pid")
    av.add_argument("choice")
    av.add_argument("--rater", default="user")
    ash = asub.add_parser("show")
    ash.add_argument("pid")
    arp = asub.add_parser("report")
    arp.add_argument("--json", action="store_true")
    ar.set_defaults(fn=_cmd_arena)

    a = ap.parse_args(argv)
    return a.fn(a)


def arena_default():
    from engine.arena import DEFAULT_DB
    return DEFAULT_DB


if __name__ == "__main__":
    sys.exit(main())
