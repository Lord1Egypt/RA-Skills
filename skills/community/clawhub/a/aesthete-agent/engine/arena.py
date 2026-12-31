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


def import_votes(db, payload):
    """导入投票板导出的 JSON:{rater, votes:[{pair, choice}]};返回成功条数。"""
    rater = payload.get("rater", "user")
    n = 0
    for v in payload.get("votes") or []:
        try:
            vote(db, v["pair"], v["choice"], rater)
            n += 1
        except (KeyError, ValueError):
            continue
    return n


def calibration(db):
    """每位评委与多数意见的一致率 + 争议最大的 pair。"""
    per, disagree = {}, []
    for p in db["pairs"]:
        vs = p["votes"]
        if len(vs) < 2:
            continue
        counts = {"A": 0, "B": 0}
        for v in vs:
            counts[v["choice"]] = counts.get(v["choice"], 0) + 1
        maj = "A" if counts["A"] >= counts["B"] else "B"
        rate = max(counts.values()) / len(vs)
        disagree.append({"pair": p["id"], "agreement": round(rate, 3),
                         "votes": len(vs), "majority": maj})
        for v in vs:
            r = v["rater"]
            per.setdefault(r, [0, 0])
            per[r][1] += 1
            per[r][0] += 1 if v["choice"] == maj else 0
    raters = [{"rater": r, "agree": a, "votes": t,
               "rate": round(a / t, 3)} for r, (a, t) in sorted(per.items())]
    disagree.sort(key=lambda x: (x["agreement"], -x["votes"]))
    return {"raters": raters, "controversial": disagree[:5],
            "pairs_with_votes": len(disagree), "agreement": agreement(db)}


def board_html(db, title="盲选投票板", base="."):
    """静态投票板:A/B 并排 iframe,投票存 localStorage,可导出 JSON 回灌。"""
    import html as _h
    cards = []
    for p in db["pairs"]:
        a, b = p["shown"]["A"], p["shown"]["B"]
        cards.append(
            '<article class="pair" data-pair="' + _h.escape(p["id"]) + '">'
            '<div class="ph"><span class="no">' + _h.escape(p["id"]) + '</span>'
            '<span class="st" data-state>未投</span></div><div class="ab">'
            '<figure><figcaption>A</figcaption><iframe src="' + _h.escape(base + "/" + a) +
            '" loading="lazy" title="A"></iframe>'
            '<button class="btn" data-vote="A" type="button">选 A</button></figure>'
            '<figure><figcaption>B</figcaption><iframe src="' + _h.escape(base + "/" + b) +
            '" loading="lazy" title="B"></iframe>'
            '<button class="btn" data-vote="B" type="button">选 B</button></figure>'
            "</div></article>")
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="#F4F0E8,#1A1816,#A84632,#5F6670,#CFC7B8,#F7F3EA">
<title>{_h.escape(title)}</title><style>
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:light}}
body{{--bg:#F4F0E8;--ink:#1A1816;--accent:#A84632;--muted:#5F6670;--line:#CFC7B8;
  background:var(--bg);color:var(--ink);font:400 15px/1.7 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif}}
.wrap{{max-width:1240px;margin-inline:auto;padding:clamp(24px,5vw,56px) clamp(18px,4vw,48px)}}
.kicker{{font:500 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;letter-spacing:.2em;text-transform:uppercase;color:var(--accent)}}
h1{{font:600 clamp(34px,5.5vw,64px)/1.1 "Songti SC","Noto Serif CJK SC","STSong",serif;margin:12px 0 10px}}
.dek{{color:var(--muted);font-size:14px;max-inline-size:36em}}
.bar{{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin:22px 0 8px;padding:12px 0;border-top:1px solid var(--ink);border-bottom:1px solid var(--line)}}
.bar input{{min-height:44px;padding:0 12px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit}}
.bar label{{font:400 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
.btn{{min-height:44px;padding:0 18px;border:1px solid var(--line);background:transparent;color:var(--ink);
  font:500 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;letter-spacing:.08em;cursor:pointer}}
.btn.ghost{{background:transparent;color:var(--ink);border-color:var(--line)}}
.btn[aria-pressed="true"]{{background:var(--ink);border-color:var(--ink);color:var(--bg)}}
.pair{{padding:18px 0 26px;border-bottom:1px solid var(--line)}}
.ph{{display:flex;justify-content:space-between;font:500 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted);margin-bottom:10px}}
.no{{color:var(--accent)}} .st[data-state="已投"]{{color:var(--accent)}}
.ab{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
figure{{margin:0;display:flex;flex-direction:column;gap:8px}}
figcaption{{font:600 20px/1 "Songti SC","STSong",serif}}
iframe{{width:100%;height:520px;border:1px solid var(--line);background:#F7F3EA}}
textarea{{width:100%;min-height:120px;margin-top:14px;padding:10px;border:1px solid var(--line);
  background:transparent;color:var(--ink);font:400 12px/1.6 "SF Mono",Consolas,monospace}}
.note{{font-size:12px;color:var(--muted);margin-top:10px}} .note b{{font-weight:600}}
@media (max-width:760px){{.ab{{grid-template-columns:1fr}} iframe{{height:420px}}}}
</style></head><body><main class="wrap">
<p class="kicker">Arena / calibration</p><h1>{_h.escape(title)}</h1>
<p class="dek">每一对只问「你更愿意把哪一个发出去」。A/B 是展示位，顺序已随机；不知道哪个是哪个世界也没关系。</p>
<div class="bar"><label for="rater">评委</label><input id="rater" placeholder="你的名字" autocomplete="nickname">
<button class="btn ghost" id="export" type="button">导出投票 JSON</button>
<button class="btn ghost" id="copy" type="button">复制 JSON</button></div>
<div id="pairs">{''.join(cards)}</div>
<textarea id="out" readonly placeholder="投票后点「导出投票 JSON」，把结果发回来即可回灌。"></textarea>
<p class="note">已投 <b id="done">0</b> / <b id="total">{len(db['pairs'])}</b> · 数据只存在本机浏览器，不上传。</p>
</main><script>
const KEY='aesthete-arena-votes';const pairs=[...document.querySelectorAll('.pair')];
const store=()=>JSON.parse(localStorage.getItem(KEY)||'{{}}');
function paint(){{const s=store();let d=0;pairs.forEach(p=>{{const id=p.dataset.pair,v=s[id];
 p.querySelector('[data-state]').textContent=v?'已投':'未投';p.querySelector('[data-state]').dataset.state=v?'已投':'未投';
 p.querySelectorAll('[data-vote]').forEach(b=>b.setAttribute('aria-pressed',v===b.dataset.vote?'true':'false'));if(v)d++;}});
 document.getElementById('done').textContent=d;}}
pairs.forEach(p=>p.querySelectorAll('[data-vote]').forEach(b=>b.addEventListener('click',()=>{{
 const s=store();s[p.dataset.pair]=b.dataset.vote;localStorage.setItem(KEY,JSON.stringify(s));paint();}})));
function payload(){{return {{rater:document.getElementById('rater').value.trim()||'user',
 votes:Object.entries(store()).map(([pair,choice])=>({{pair,choice}}))}};}}
function show(){{const t=JSON.stringify(payload());document.getElementById('out').value=t;return t;}}
document.getElementById('export').addEventListener('click',()=>{{const t=show();
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{{type:'application/json'}}));
 a.download='arena-votes.json';a.click();}});
document.getElementById('copy').addEventListener('click',async()=>{{const t=show();
 try{{await navigator.clipboard.writeText(t);}}catch(e){{document.getElementById('out').select();document.execCommand('copy');}}}});
paint();
</script></body></html>"""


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
    bd = sub.add_parser("board")
    bd.add_argument("--out", required=True)
    bd.add_argument("--title", default="盲选投票板")
    bd.add_argument("--base", default=".")
    imp = sub.add_parser("import")
    imp.add_argument("file")
    sub.add_parser("calibration")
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
    elif args.cmd == "board":
        html = board_html(db, args.title, args.base)
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        print(f"board {len(html)} chars -> {args.out}")
    elif args.cmd == "import":
        with open(args.file, encoding="utf-8") as f:
            n = import_votes(db, json.load(f))
        save(db, args.db)
        print(f"imported {n} votes")
    elif args.cmd == "calibration":
        print(json.dumps(calibration(db), ensure_ascii=False, indent=1))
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
