#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/concept.py — 概念卡(0.66):brief → ≥3 个世界方向。

每张卡回答:哪个世界 / 为什么是它 / 用什么色 / 什么字体语气 / 什么版式骨架 /
什么主视觉与签名交互 / 它主动回避什么。输出可直接给用户选,也可落成对比板。

用法:
  python engine/concept.py --brief engine/examples/brief.json
  python engine/concept.py --brief engine/examples/brief.json --out docs/demo/concepts.html
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from engine.brief import rank  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

HERO_CN = {"image": "图像", "plate": "图版", "type": "字体", "data": "数据", "product": "产品"}
VOICE_CN = {"serif-vertical": "竖排衬线", "serif-editorial": "编辑衬线",
            "serif-display": "展示衬线", "sans-grotesk": "瑞士无衬线", "sans-ui": "界面无衬线"}


def claim(brief, w):
    goal = brief.get("goal") or "这个页面"
    tone = "、".join(brief.get("tone") or [])
    s = f"以{HERO_CN.get(w.hero, w.hero)}为主视觉，用{w.density}密度把「{goal}」做成{w.arch}骨架的页面"
    if tone:
        s += f"，语气{tone}"
    return s + "。"


def cards(brief, top=3):
    out = []
    for i, r in enumerate(rank(brief, top)):
        w = WORLDS[r["world"]]
        out.append({
            "n": f"{i + 1:02d}",
            "world": w.key, "name": w.name, "status": w.status,
            "arch": w.arch, "type_voice": w.type_voice,
            "voice_cn": VOICE_CN.get(w.type_voice, w.type_voice),
            "palette": dict(w.palette),
            "density": w.density, "hero": w.hero, "motion": w.motion,
            "layout": list(w.layout), "components": list(w.components),
            "score": r["score"], "why": list(r["why"]),
            "avoid": list(w.avoid),
            "claim": claim(brief, w),
        })
    return out


def _wire(layout):
    spans = [6, 3, 3, 2, 4]
    return "".join(
        f'<div class="w" style="grid-column:span {spans[i % len(spans)]}">{x}</div>'
        for i, x in enumerate(layout[:5])
    )


def board(brief, items):
    cs = []
    for c in items:
        p = c["palette"]
        sw = "".join(
            f'<span class="sw"><i style="background:{v}"></i>{k} {v}</span>'
            for k, v in (("bg", p["bg"]), ("ink", p["ink"]), ("accent", p["accent"])))
        why = "".join(f"<li>{x}</li>" for x in c["why"]) or "<li>按架构与密度入围</li>"
        serif = c["type_voice"].startswith("serif")
        stack = ("'Songti SC','Noto Serif CJK SC','STSong',serif" if serif else
                 "'PingFang SC','Noto Sans CJK SC','Microsoft YaHei',sans-serif")
        cs.append(f"""<article class="card">
  <div class="top"><span class="no">{c['n']}</span><span class="chip">{'已建' if c['status'] == 'built' else '计划中'}</span>
    <span class="score num">{c['score']}</span></div>
  <h2>{c['name']}</h2>
  <p class="claim">{c['claim']}</p>
  <div class="sws">{sw}</div>
  <div class="spec" style="font-family:{stack}">夜与花 <span>Aa 0123</span></div>
  <p class="mono">{c['voice_cn']} · {c['arch']} · {c['density']} 密度 · 主视觉 {HERO_CN.get(c['hero'], c['hero'])}</p>
  <div class="wire">{_wire(c['layout'])}</div>
  <ul class="why">{why}</ul>
  <p class="avoid">主动回避：{'、'.join(c['avoid']) or '无特别限制'}</p>
</article>""")
    goal = brief.get("goal", "")
    roles = ["#F4F0E8", "#1A1816", "#A84632"]
    for c in items:
        for k in ("bg", "ink", "accent"):
            v = c["palette"][k]
            if v not in roles:
                roles.append(v)
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="{",".join(roles)}">
<title>CONCEPT — 三个方向 / {goal}</title>
<style>
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:light;scroll-padding-top:64px}}
body{{--bg:#F4F0E8;--ink:#1A1816;--accent:#A84632;--muted:color-mix(in oklab,var(--ink) 60%,var(--bg));
  --line:color-mix(in oklab,var(--ink) 18%,var(--bg));background:var(--bg);color:var(--ink);
  font:400 15px/1.7 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;font-synthesis:none}}
a{{color:inherit}}
.wrap{{max-width:1320px;margin-inline:auto;padding:clamp(28px,5vw,64px) clamp(18px,4vw,56px)}}
.kicker{{font:500 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;letter-spacing:.2em;text-transform:uppercase;color:var(--accent)}}
h1{{font:600 clamp(40px,6vw,76px)/1.05 "Songti SC","Noto Serif CJK SC","STSong",serif;letter-spacing:.01em;margin:12px 0 14px;text-wrap:balance}}
.dek{{max-inline-size:34em;color:var(--muted);font-size:14px;line-height:1.9}}
.board{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(14px,2vw,26px);margin-top:clamp(28px,4vw,48px)}}
.card{{grid-column:span 4;border-top:2px solid var(--ink);padding-top:14px;display:flex;flex-direction:column;gap:10px}}
.card:nth-child(1){{grid-column:span 5}}.card:nth-child(2){{grid-column:span 4}}.card:nth-child(3){{grid-column:span 3}}
.top{{display:flex;align-items:baseline;gap:10px;font:500 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
.no{{font-size:20px;color:var(--accent);font-variant-numeric:tabular-nums}}
.chip{{border:1px solid var(--line);padding:3px 6px;letter-spacing:.08em}}
.score{{margin-left:auto;font-variant-numeric:tabular-nums}}
h2{{font:600 clamp(22px,2.4vw,30px)/1.2 "Songti SC","Noto Serif CJK SC","STSong",serif}}
.claim{{font-size:13px;line-height:1.8;color:var(--muted);max-inline-size:30em}}
.sws{{display:flex;flex-direction:column;gap:2px;margin-top:2px}}
.sw{{display:flex;align-items:center;gap:8px;padding:4px 0;border-bottom:1px solid var(--line);
  font:400 12px/1.4 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
.sw i{{width:22px;height:22px;border:1px solid var(--line);flex:none}}
.spec{{font-size:30px;line-height:1.2;padding:6px 0 2px}}
.spec span{{font:400 12px/1 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;letter-spacing:.06em;color:var(--muted);margin-left:8px}}
.mono{{font:400 12px/1.6 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
.wire{{display:grid;grid-template-columns:repeat(6,1fr);gap:4px;margin-top:2px}}
.w{{border:1px solid var(--line);min-height:26px;padding:4px 5px;font:400 12px/1.2 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
.why{{list-style:none;font-size:12px;line-height:1.7;color:var(--muted);border-top:1px solid var(--line);padding-top:8px}}
.why li::before{{content:"— ";color:var(--accent)}}
.avoid{{font:400 12px/1.6 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted)}}
footer{{border-top:1px solid var(--line);margin-top:clamp(30px,5vw,64px);padding-top:14px;
  font:400 12px/1.7 "SF Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace;color:var(--muted);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
@media (max-width:900px){{
  .board{{display:block}}
  .card{{grid-column:1/-1;margin-top:26px}}
}}
</style></head>
<body><main class="wrap">
<p class="kicker">Concept Board / three directions</p>
<h1>三个方向</h1>
<p class="dek">{goal}。每张卡是一个世界：色彩、字体、版式骨架、主视觉与签名交互都不同。选一个，再进入内容模型。</p>
<div class="board">{''.join(cs)}</div>
<footer><span>CONCEPT / 0.66 · brief → 3 worlds → doc → render</span><span>颜色仅为角色预览，面积以成品页为准</span></footer>
</main></body></html>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    with open(a.brief, encoding="utf-8") as f:
        brief = json.load(f)
    items = cards(brief)
    if a.json:
        print(json.dumps(items, ensure_ascii=False, indent=1))
    if a.out:
        html = board(brief, items)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        print(f"board {len(html)} chars -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
