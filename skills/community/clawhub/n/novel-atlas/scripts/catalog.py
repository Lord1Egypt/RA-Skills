#!/usr/bin/env python3
"""catalog.py — 从已写批次生成权威目录，填进 batch_template.md 的占位符。

为什么需要它：batch_template.md 留了 {{REALMS}} / {{CATALOG}} /
{{OPEN_FORESHADOWS}}，但只有 realms 被 realms.py 自动化。长书每批 10 章、
子 agent 并行时彼此不共享上下文，同名实体各起 id、伏笔漏填 payoff 是主要
误差源。这里从**已经写出的批次**做一次 dry-run merge，拿到 merge 将会采用的
规范 id 与未回收伏笔，输出可直接粘贴的紧凑块。

不写 data.json，不改任何批次；只读 out/batch-*.json、realms.json 与
merge_overrides.json。
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.batches import load_batches  # noqa: E402
from novel_atlas.book import add_book, add_json, book_of, emit_json  # noqa: E402
from novel_atlas.merge.entities import merge_entities  # noqa: E402
from novel_atlas.merge.foreshadows import merge_foreshadows  # noqa: E402

MAX_ENTITIES = 200
MAX_ALIASES = 3
MAX_FORESHADOWS = 120
MAX_CONTENT = 50


def batch_index(name: str) -> int:
    m = re.search(r"(\d+)", Path(name).stem)
    return int(m.group(1)) if m else 0


def load_pairs(book: Path, before: str):
    pairs = load_batches(book / "out")
    if before:
        limit = batch_index(before)
        pairs = [(n, b) for n, b in pairs if batch_index(n) < limit]
    return pairs


def load_json_if_exists(path: Path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else default


def build(book: Path, before: str = ""):
    pairs = load_pairs(book, before)
    overrides = load_json_if_exists(book / "merge_overrides.json", {})
    realms_spec = load_json_if_exists(book / "realms.json", {})
    realms = realms_spec.get("realms") or []

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        ents, _id_map, _log = merge_entities(pairs, overrides)
        fores = merge_foreshadows(pairs, taken_ids={e["id"] for e in ents})
    notes = [ln.strip() for ln in buf.getvalue().splitlines() if ln.strip()]

    open_fores = [f for f in fores
                  if f.get("payoff_ch") is None and f.get("status") != "dropped"]

    lines = []
    lines.append("## 本书已确认的境界体系（权威，不要改动 order）")
    if realms:
        for r in realms:
            lines.append(f"{r.get('id')}｜{r.get('name')}｜order {r.get('order')}")
    else:
        lines.append("（未生成：这本书没命中境界词；抽取时 realms 留空，不要自创等级）")
    lines.append("")

    lines.append("## 已登场实体目录（id｜正名｜类型｜别名）")
    for e in ents[:MAX_ENTITIES]:
        aliases = "、".join(list(e.get("aliases") or [])[:MAX_ALIASES]) or "-"
        lines.append(f"{e.get('id')}｜{e.get('name')}｜{e.get('type')}｜{aliases}")
    if len(ents) > MAX_ENTITIES:
        lines.append(f"…其余 {len(ents) - MAX_ENTITIES} 条略；沿用已有 id 规则，不要另起一套")
    if not ents:
        lines.append("（暂无已登场实体）")
    lines.append("")

    lines.append("## 尚未回收的伏笔（id｜内容｜埋设章）")
    for f in open_fores[:MAX_FORESHADOWS]:
        content = str(f.get("content") or "")[:MAX_CONTENT]
        lines.append(f"{f.get('id')}｜{content}｜ch{f.get('plant_ch')}")
    if len(open_fores) > MAX_FORESHADOWS:
        lines.append(f"…其余 {len(open_fores) - MAX_FORESHADOWS} 条略")
    if not open_fores:
        lines.append("（暂无）")
    lines.append("")

    body = "\n".join(lines)
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()[:12]
    header = (f"catalog-hash: {digest} · 读入批次 {len(pairs)} · "
              f"实体 {len(ents)} · 未回收伏笔 {len(open_fores)}\n\n")
    counts = {
        "batches": len(pairs),
        "entities": len(ents),
        "open_foreshadows": len(open_fores),
        "realms": len(realms),
        "hash": digest,
    }
    return header + body, counts, notes


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(
        description="从已写批次生成权威实体/伏笔目录，供后续批次复用 id")
    add_book(ap)
    ap.add_argument("--before", default="",
                    help="只读入该批次之前的批次（如 batch-07）；默认读全部")
    ap.add_argument("--out", default="",
                    help="写入文件（默认打印到 stdout）")
    add_json(ap)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    book = book_of(args.book)
    text, counts, notes = build(book, args.before)

    if args.out:
        out = Path(args.out)
        if not out.is_absolute():
            out = book / out
        out.write_text(text + "\n", encoding="utf-8", newline="\n")
        print(f"目录已写入 {out}")

    if args.json:
        emit_json("catalog", book, 0, before=args.before or None,
                  out=str(args.out) if args.out else None,
                  counts=counts, notes=notes, catalog=text)
        return 0

    if not args.out:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
