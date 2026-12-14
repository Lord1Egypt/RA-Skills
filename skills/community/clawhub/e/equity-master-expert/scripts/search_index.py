#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
equity-master-expert 资料检索器

用法:
    python3 search_index.py "关键词"              # 按关键词检索（文件名+核心内容）
    python3 search_index.py --topic T2            # 按主题ID列出资料
    python3 search_index.py --source "文件名"     # 按文件名精确定位
    python3 search_index.py --full "关键词"       # 全文检索语料库，返回命中片段
"""
import json, sys, re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DB = BASE / "assets" / "index_db.json"
CORPUS = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/corpus")


def load():
    if not DB.exists():
        print("索引未生成，请先运行 build_index.py")
        sys.exit(1)
    return json.loads(DB.read_text(encoding="utf-8"))


def show(items, keyword=None):
    for r in items:
        print(f"[{r['编号']}] ({r['主题ID']} {r['主题']}) {r['文件名']}")
        print(f"     格式:{r['格式']} 字数:{r['字数']:,} 时效:{r['时效状态']}")
        print(f"     核心: {r['核心内容']}")
        print(f"     语料: {r['语料文件']}")
        if keyword and r["源文件路径"]:
            print()
        print()


def search(db, kw):
    kw_l = kw.lower()
    hits = [r for r in db["items"]
            if kw_l in r["文件名"].lower() or kw_l in r["核心内容"].lower()
            or kw_l in r["主题"].lower()]
    print(f"检索「{kw}」命中 {len(hits)} 份:\n")
    show(hits, kw)


def by_topic(db, tid):
    tid = tid.upper()
    hits = [r for r in db["items"] if r["主题ID"] == tid or r["主题"] == tid]
    print(f"主题「{tid}」共 {len(hits)} 份:\n")
    show(hits)


def by_source(db, name):
    hits = [r for r in db["items"] if name.lower() in r["文件名"].lower()]
    print(f"定位「{name}」命中 {len(hits)} 份:\n")
    show(hits)


def full_text(db, kw, max_hits=8):
    kw_l = kw.lower()
    count = 0
    for r in db["items"]:
        p = CORPUS / r["语料文件"]
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        idx = text.lower().find(kw_l)
        if idx >= 0:
            count += 1
            s = max(0, idx - 120)
            snippet = re.sub(r"\s+", " ", text[s:idx + len(kw) + 180]).strip()
            print(f"[{r['编号']}] {r['文件名']}")
            print(f"     …{snippet}…\n")
            if count >= max_hits:
                break
    print(f"全文检索「{kw}」命中 {count} 处（最多显示 {max_hits}）")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(0)
    db = load()
    args = sys.argv[1:]
    if args[0] == "--topic":
        by_topic(db, args[1])
    elif args[0] == "--source":
        by_source(db, args[1])
    elif args[0] == "--full":
        full_text(db, args[1])
    else:
        search(db, " ".join(args))


if __name__ == "__main__":
    main()
