#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gen-wall.py — 生成「风格总览墙」HTML（看图筛选用）
读取 library/INDEX.json，每张卡一格：demo 缩略图 + 卡名 + 一句 vibe + 引擎/状态标签。
无图的卡（imagegen 草稿）用文字占位卡。
用法: python3 scripts/gen-wall.py [输出路径]
"""
import json, os, sys

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(SKILL_DIR, "library", "INDEX.json")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(SKILL_DIR, "examples", "风格总览墙.html")

d = json.load(open(INDEX))
cards = d["cards"]

def img_src(path):
    """Return a relative asset path instead of embedding image bytes in HTML."""
    p = os.path.join(SKILL_DIR, path)
    if not os.path.exists(p):
        return None
    return os.path.relpath(p, os.path.dirname(OUT)).replace(os.sep, "/")

cells = []
for c in cards:
    name = c["name"]
    vibe = c.get("vibe", "")
    engine = c.get("engine", "?")
    verified = c.get("verified", False)
    ref = c.get("reference", "")
    tags = c.get("tags", [])
    exs = c.get("examples", [])
    eng_label = {"html": "HTML", "html-anim": "动图", "imagegen": "生图"}.get(engine, engine)
    status = "已验" if verified else "草稿"

    img = None
    if ref:
        img = img_src(ref)

    eng_key = {"html": "HTML", "html-anim": "动图", "imagegen": "生图"}.get(engine, engine)
    status_key = "已验" if verified else "草稿"
    uc = " ".join(c.get("use_cases", []))
    data_attr = f'data-engine="{eng_key}" data-status="{status_key}" data-uc="{uc}"'

    if img:
        cell = (
            f'<figure class="cell" {data_attr}>'
            f'<div class="imgwrap"><img src="{img}" alt="{name}" loading="lazy"></div>'
            f'<figcaption>'
            f'<div class="cap-top"><span class="name">{name}</span>'
            f'<span class="badge {"ok" if verified else "draft"}">{status}</span></div>'
            f'<div class="vibe">{vibe}</div>'
            + (f'<div class="exs">例：{" · ".join(exs[:3])}</div>' if exs else '')
            + f'<div class="meta">{eng_label}'
            + ("".join(f'<span class="tag">{t}</span>' for t in tags[:5]))
            + '</div></figcaption></figure>'
        )
    else:
        # 无图草稿 → 文字占位卡
        cell = (
            f'<figure class="cell placeholder" {data_attr}>'
            f'<div class="phbox"><span class="phname">{name}</span>'
            f'<span class="phnote">待出图</span></div>'
            f'<figcaption>'
            f'<div class="cap-top"><span class="name">{name}</span>'
            f'<span class="badge draft">{status}</span></div>'
            f'<div class="vibe">{vibe}</div>'
            + (f'<div class="exs">例：{" · ".join(exs[:3])}</div>' if exs else '')
            + f'<div class="meta">{eng_label}'
            + ("".join(f'<span class="tag">{t}</span>' for t in tags[:5]))
            + '</div></figcaption></figure>'
        )
    cells.append(cell)

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>style-card 风格总览墙 · {len(cards)} 张</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ background:#f4f1ea; color:#1f1d1a; font-family:'Noto Sans SC','PingFang SC',sans-serif; padding:32px; }}
h1 {{ font-size:24px; font-weight:900; margin-bottom:4px; }}
.sub {{ color:#8a857a; font-size:14px; margin-bottom:28px; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(240px,1fr)); gap:20px; }}
.cell {{ background:#fff; border:1px solid #e5e0d6; border-radius:8px; overflow:hidden; }}
.imgwrap {{ background:#faf8f3; display:flex; align-items:center; justify-content:center; min-height:180px; }}
.imgwrap img {{ width:100%; height:auto; display:block; }}
.placeholder .phbox {{ min-height:180px; background:repeating-linear-gradient(45deg,#f0ece2,#f0ece2 10px,#e9e4d8 10px,#e9e4d8 20px); display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; }}
.phname {{ font-size:20px; font-weight:900; color:#8a857a; }}
.phnote {{ font-size:12px; color:#b5aea0; letter-spacing:2px; }}
figcaption {{ padding:12px 14px 14px; }}
.cap-top {{ display:flex; align-items:center; justify-content:space-between; gap:8px; }}
.name {{ font-size:15px; font-weight:700; }}
.badge {{ font-size:11px; padding:2px 8px; border-radius:10px; white-space:nowrap; }}
.badge.ok {{ background:#e7f2e4; color:#3a7d44; }}
.badge.draft {{ background:#f5ebe0; color:#b0763a; }}
.vibe {{ font-size:12.5px; color:#6d6a62; line-height:1.5; margin:8px 0 6px; }}
.exs {{ font-size:11.5px; color:#b0763a; line-height:1.5; margin:0 0 8px; }}
.meta {{ font-size:11px; color:#a29c8e; display:flex; flex-wrap:wrap; gap:5px; align-items:center; }}
.tag {{ background:#efece4; color:#7a7568; padding:1px 7px; border-radius:4px; }}
/* 筛选器 */
.filterbar {{ position:sticky; top:0; z-index:10; background:#f4f1ea; padding:12px 0 16px; margin-bottom:8px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; }}
.filterbar .grp {{ display:flex; align-items:center; gap:6px; }}
.filterbar .grp-label {{ font-size:12px; color:#8a857a; white-space:nowrap; }}
.fbtn {{ font-size:13px; padding:6px 12px; border:1px solid #d9d2c4; background:#fff; color:#4a463f; border-radius:16px; cursor:pointer; transition:all .15s; }}
.fbtn:hover {{ border-color:#b5aea0; }}
.fbtn.on {{ background:#1f1d1a; color:#fff; border-color:#1f1d1a; }}
.fbtn.ucbtn {{ }}
#count {{ font-size:12px; color:#8a857a; margin-left:auto; }}
.cell.hidden {{ display:none; }}
</style>
</head>
<body>
<h1>style-card 风格总览墙</h1>
<div class="sub">{len(cards)} 张卡 · 看图挑风格（无图的 3 张为生图草稿，待人工出图验证）</div>
<div class="filterbar">
  <div class="grp"><span class="grp-label">引擎</span>
    <button class="fbtn eng on" data-eng="全部">全部</button>
    <button class="fbtn eng" data-eng="HTML">HTML</button>
    <button class="fbtn eng" data-eng="生图">生图</button>
    <button class="fbtn eng" data-eng="动图">动图</button>
  </div>
  <div class="grp"><span class="grp-label">状态</span>
    <button class="fbtn st on" data-st="全部">全部</button>
    <button class="fbtn st" data-st="已验">已验</button>
    <button class="fbtn st" data-st="草稿">草稿</button>
  </div>
  <div class="grp"><span class="grp-label">选题</span>
    <button class="fbtn uc on" data-uc="全部">全部</button>
    <button class="fbtn uc" data-uc="书评">书评</button>
    <button class="fbtn uc" data-uc="观点">观点输出</button>
    <button class="fbtn uc" data-uc="科普">科普</button>
    <button class="fbtn uc" data-uc="清单">清单/盘点</button>
    <button class="fbtn uc" data-uc="封面">封面</button>
    <button class="fbtn uc" data-uc="金句">金句</button>
  </div>
  <span id="count"></span>
</div>
<div class="grid">
{chr(10).join(cells)}
</div>
<script>
(function(){{
  var eng="全部", st="全部", uc="全部";
  var cells=Array.prototype.slice.call(document.querySelectorAll('.cell'));
  function apply(){{
    var n=0;
    cells.forEach(function(c){{
      var okE = eng==="全部" || c.getAttribute('data-engine')===eng;
      var okS = st==="全部" || c.getAttribute('data-status')===st;
      var okU = uc==="全部" || c.getAttribute('data-uc').indexOf(uc)>=0;
      var show = okE && okS && okU;
      c.classList.toggle('hidden', !show);
      if(show) n++;
    }});
    document.getElementById('count').textContent = '显示 '+n+' / '+cells.length+' 张';
  }}
  function bind(sel, key){{
    document.querySelectorAll(sel).forEach(function(b){{
      b.addEventListener('click', function(){{
        document.querySelectorAll(sel).forEach(function(x){{x.classList.remove('on');}});
        b.classList.add('on');
        if(key==='eng') eng=b.getAttribute('data-eng');
        if(key==='st') st=b.getAttribute('data-st');
        if(key==='uc') uc=b.getAttribute('data-uc');
        apply();
      }});
    }});
  }}
  bind('.eng','eng'); bind('.st','st'); bind('.uc','uc');
  apply();
}})();
</script>
</body>
</html>"""

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print(f"✓ 图墙已生成: {OUT}")
print(f"  卡片数: {len(cards)} · 大小: {os.path.getsize(OUT)/1024:.0f}KB")
