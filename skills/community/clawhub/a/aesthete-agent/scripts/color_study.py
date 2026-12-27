#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""color_study.py — 配色对照:同一段字、四套色、版式不动。

每套色都由 paper_ink 派生纸/墨/强调角色,并给出实测对比度;
用来回答“配色优势在哪”:不是写死一组米色,而是任意色板都能派生可验收的纸墨关系。
"""
import os
import sys
from string import Template

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import palette_forge as pf  # noqa: E402
from art_direction import paper_ink  # noqa: E402

PALETTES = [
    ("01 / 宣纸朱砂", "F3E7D4,D7AF70,937D64,585B56,EA526F", "默认纸墨:暖纸、墨字、朱红一点"),
    ("02 / 钴蓝骨白", "F1EDE4,1F3A5F,C9A227,6B7280,D1495B", "冷纸、深蓝、金与一点莓红"),
    ("03 / 酒红沙", "EDE3D5,5A1E28,C08A5A,6E6259,D9A441", "酒红压场、沙色回温、琥珀一点"),
    ("04 / 墨绿铜", "E9E4D6,23352E,A67C52,6A6F68,C4553D", "墨绿纸、铜色、陶红一点"),
]

CSS = Template(r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:light}
body{background:$paper;color:$ink;font:400 15px/1.75 $sans;font-synthesis:none;
  text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;-webkit-font-smoothing:antialiased}
a{color:inherit}
.wrap{max-width:1200px;margin:0 auto;padding:0 clamp(20px,4vw,56px)}
header{padding:26px 0 20px;border-bottom:1px solid $line}
.k{font:500 12px/1 $mono;letter-spacing:.2em;text-transform:uppercase;color:$accent}
h1{font:600 clamp(34px,5vw,64px)/1.08 $serif;color:$ink;margin:14px 0 16px;max-inline-size:16em;text-wrap:balance}
.deck{font-size:14px;line-height:1.8;color:$muted;max-inline-size:32em}
.band{background:var(--bp);color:var(--bi);border-bottom:1px solid var(--bline)}
.band .wrap{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);
  padding-top:clamp(36px,5vw,64px);padding-bottom:clamp(36px,5vw,64px);align-items:end}
.lab{grid-column:1/span 3;font:500 12px/1 $mono;letter-spacing:.16em;color:var(--ba)}
.specimen{grid-column:4/span 6}
.specimen h2{font:600 clamp(34px,4.6vw,58px)/1.05 $serif;color:var(--bi);letter-spacing:.02em}
.specimen h2 span{color:var(--ba)}
.specimen p{font-size:13px;line-height:1.8;color:var(--bi);max-inline-size:24em;margin-top:12px}
.metrics{grid-column:10/span 3;font:400 12px/1.8 $mono;letter-spacing:.04em;color:var(--bi)}
.metrics b{display:block;font-weight:500;color:var(--ba);margin-bottom:4px}
footer{padding:22px 0;font:400 12px/1.7 $mono;letter-spacing:.06em;color:$muted;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
@media (max-width:800px){
  .lab,.specimen,.metrics{grid-column:1/-1}
  .metrics{margin-top:12px}
}
""")

HTML = Template(r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="$meta">
<title>配色对照 — 同一段字，四套色</title>
<style>$css</style></head>
<body>
<header><div class="wrap">
  <p class="k">Color study / 04</p>
  <h1>同一段字，四套色。<br>版式不动，只看颜色。</h1>
  <p class="deck">四套色都由同一套角色派生：纸、墨、一个强调色。每套都给出实测对比度;强调面积都 ≤5%。</p>
</div></header>
<main>
$bands
</main>
<footer><div class="wrap"><span>AESTHETE / COLOR STUDY</span><span>纸 · 墨 · 一个强调色</span><span>2026.12.12</span></div></footer>
</body></html>""")


def build(out=None):
    base = paper_ink([h.strip().upper().lstrip("#") for h in PALETTES[0][1].split(",")])
    d = {"paper": base["paper"], "ink": base["ink"], "muted": base["ink2"],
         "accent": base["accent"], "line": pf.hex_from_oklch(0.84, 0.008, 80),
         "serif": '"Songti SC","Noto Serif CJK SC","STSong",serif',
         "sans": '"PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif',
         "mono": '"SF Mono",Consolas,monospace'}
    bands = []
    meta = []
    for label, hexes, note in PALETTES:
        c = paper_ink([h.strip().upper().lstrip("#") for h in hexes.split(",")])
        meta += [c[k] for k in ("paper","paper2","ink","ink2","ink3","accent","dark","on_dark")]
        ink_cr = pf.contrast_ratio(c["ink"], c["paper"])
        acc_cr = pf.contrast_ratio(c["accent"], c["paper"])
        bline = pf.hex_from_oklch(0.82, 0.01, 80)
        bands.append(f'''<section class="band" style="--bp:#{c["paper"]};--bi:#{c["ink"]};--ba:#{c["accent"]};--bline:#{bline}">
  <div class="wrap">
    <div class="lab">{label}<br><span>{note}</span></div>
    <div class="specimen"><h2>美是<span>秩序</span>。</h2>
      <p>同一段话，换纸、换墨、换一个强调色，气质就变了。结构不动，颜色负责把语气推到该去的地方。</p></div>
    <div class="metrics"><b>实测</b>墨/纸 {ink_cr:.1f}:1<br>强调/纸 {acc_cr:.1f}:1<br>强调面积 ≤5%</div>
  </div>
</section>''')
    d["bands"] = "\n".join(bands)
    d["meta"] = ",".join(meta)
    d["css"] = CSS.substitute(**d)
    html = HTML.substitute(**d)
    if out:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        open(out, "w", encoding="utf-8", newline="\n").write(html)
    return html


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    h = build(a.out)
    print("color study:", len(h), "chars ->", a.out or "(stdout)")
