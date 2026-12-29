#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/arena.py — L3 成对竞技场 + 用户校准(0.68)。

审美标准不来自模型自评,来自用户成对投票。本模块只做四件事:

1. 建对:两个页面 → 一条 pair,展示顺序 A/B 随机(可传 seed 复现),真实身份藏在 shown 映射里;
2. 投票:记录谁在哪个 pair 选了 A 还是 B;
3. 评分:按 Elo(K=32,初始 1200)更新双方;
4. 报告:胜/负/票数/Elo,以及多评委一致率(agreement)。

数据库是一份 JSON(默认 .aesthete-arena.json),可进版本库、可 diff、可回滚。

用法:
  python engine/arena.py add page-a.html page-b.html --seed 7
  python engine/arena.py show p1
  python engine/arena.py vote p1 A --rater cindy
  python engine/arena.py report
"""
import argparse
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

SCHEMA = "aesthete.arena/1"
DEFAULT_DB = ".aesthete-arena.json"
K = 32
BASE = 1200.0


def load(path=DEFAULT_DB):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            db = json.load(f)
    else:
        db = {"schema": SCHEMA, "next": 1, "pairs": [], "ratings": {}}
    if db.get("schema") != SCHEMA:
        raise ValueError(f"数据库 schema 不是 {SCHEMA}")
    return db


def save(db, path=DEFAULT_DB):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return path


def add_pair(db, item_a, item_b, seed=None):
    if item_a == item_b:
        raise ValueError("两个页面不能相同")
    rng = random.Random(seed if seed is not None else os.urandom(8))
    first, second = (item_a, item_b) if rng.random() < 0.5 else (item_b, item_a)
    pid = f"p{db['next']}"
    db["next"] += 1
    db["pairs"].append({
        "id": pid, "shown": {"A": first, "B": second},
        "votes": [], "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
    })
    for p in (item_a, item_b):
        db["ratings"].setdefault(p, BASE)
    return pid


def _pair(db, pid):
    for p in db["pairs"]:
        if p["id"] == pid:
            return p
    raise KeyError(f"没有 pair {pid}")


def vote(db, pid, choice, rater="user"):
    p = _pair(db, pid)
    ch = str(choice).strip().upper()
    if ch not in ("A", "B"):
        raise ValueError("choice 只能是 A 或 B")
    winner, loser = p["shown"][ch], p["shown"]["B" if ch == "A" else "A"]
    rw, rl = db["ratings"].get(winner, BASE), db["ratings"].get(loser, BASE)
    exp = 1.0 / (1.0 + 10 ** ((rl - rw) / 400.0))
    db["ratings"][winner] = round(rw + K * (1 - exp), 2)
    db["ratings"][loser] = round(rl - K * (1 - exp), 2)
    p["votes"].append({"rater": rater, "choice": ch, "winner": winner,
                       "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
    return {"winner": winner, "loser": loser,
            "elo": {winner: db["ratings"][winner], loser: db["ratings"][loser]}}


def agreement(db):
    """同一 pair 的多次投票,按展示选择计算两两一致率;没有可比较的对返回 None。"""
    same = total = 0
    for p in db["pairs"]:
        vs = p["votes"]
        for i in range(len(vs)):
            for j in range(i + 1, len(vs)):
                total += 1
                same += 1 if vs[i]["choice"] == vs[j]["choice"] else 0
    return round(same / total, 3) if total else None


def report(db):
    items = []
    for item, elo in db["ratings"].items():
        wins = sum(1 for p in db["pairs"] for v in p["votes"] if v["winner"] == item)
        losses = sum(1 for p in db["pairs"] for v in p["votes"]
                     if v["winner"] != item and item in p["shown"].values())
        items.append({"item": item, "elo": elo, "wins": wins, "losses": losses})
    items.sort(key=lambda x: -x["elo"])
    return {"schema": SCHEMA, "items": items,
            "pairs": len(db["pairs"]),
            "votes": sum(len(p["votes"]) for p in db["pairs"]),
            "agreement": agreement(db)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("a")
    a.add_argument("b")
    a.add_argument("--seed", type=int)
    s = sub.add_parser("show")
    s.add_argument("pid")
    v = sub.add_parser("vote")
    v.add_argument("pid")
    v.add_argument("choice")
    v.add_argument("--rater", default="user")
    r = sub.add_parser("report")
    r.add_argument("--json", action="store_true")
    args = ap.parse_args()

    db = load(args.db)
    if args.cmd == "add":
        pid = add_pair(db, args.a, args.b, args.seed)
        save(db, args.db)
        print(pid, "A:", db["pairs"][-1]["shown"]["A"], "B:", db["pairs"][-1]["shown"]["B"])
    elif args.cmd == "show":
        p = _pair(db, args.pid)
        print(f"{p['id']}  A: {p['shown']['A']}  B: {p['shown']['B']}  votes: {len(p['votes'])}")
    elif args.cmd == "vote":
        out = vote(db, args.pid, args.choice, args.rater)
        save(db, args.db)
        print(json.dumps(out, ensure_ascii=False))
    else:
        rep = report(db)
        if args.json:
            print(json.dumps(rep, ensure_ascii=False, indent=1))
        else:
            print(f"pairs={rep['pairs']} votes={rep['votes']} agreement={rep['agreement']}")
            for x in rep["items"]:
                print(f"  {x['elo']:7.1f}  {x['wins']}W/{x['losses']}L  {x['item']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
