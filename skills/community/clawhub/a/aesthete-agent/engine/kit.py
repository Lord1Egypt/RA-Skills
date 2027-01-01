#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/kit.py — 版式原语 + 组件库(0.65)。

只做三件事:把世界 token 变成 CSS、把内容模型变成组件、把组件装成节。
所有组件输出字符串,无模板引擎、无前端依赖、确定性可 diff。

设计约束(与 Paper & Ink 一致):
- 角色只有 bg/ink/accent;muted/line 由 color-mix 派生,不新增裸色;
- 禁渐变/阴影/大圆角;线用 hairline,强调只给一个点;
- 正文 measure ≤34em;标题 text-wrap:balance;数字 tabular;
- 交互目标 ≥44px;reduced-motion 全退场。
"""
import html as _html
from engine import motion as _motion

FONTS = {
    "serif-vertical": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong",serif',
    "serif-editorial": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","STSong",Georgia,serif',
    "serif-display": '"Songti SC","Noto Serif SC","STSong",Georgia,serif',
    "sans-grotesk": '"Helvetica Neue",Helvetica,Arial,"PingFang SC","Microsoft YaHei",sans-serif',
    "sans-ui": '"PingFang SC","Noto Sans CJK SC","Microsoft YaHei","Segoe UI",sans-serif',
}
MONO = '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace'
SANS = FONTS["sans-ui"]


MOTION_JS = _motion.MOTION_JS


def esc(s):
    return _html.escape(str(s), quote=True)


def tokens(world):
    p = world.palette
    dark = _luminance(p["bg"]) < 0.45
    return {
        "bg": p["bg"], "ink": p["ink"], "accent": p["accent"],
        "dark": dark,
        "serif": FONTS.get(world.type_voice, FONTS["serif-editorial"]),
        "sans": SANS, "mono": MONO,
        "pad": {"low": "clamp(40px,7vw,88px)", "medium": "clamp(36px,5.5vw,72px)",
                "high": "clamp(32px,4.5vw,60px)", "very-high": "clamp(24px,3.5vw,44px)"}.get(world.density, "clamp(32px,4.5vw,60px)"),
    }


def _luminance(hexv):
    h = hexv.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


EXTRA = {
    "cinematic": """
.hero{{grid-template-columns:1.7fr .9fr}}
.hero-art img{{min-height:86svh}}
.hero h1{{font-size:clamp(56px,8vw,122px)}}
.plate img{{height:520px}}
.p1{{grid-column:1/span 8}}.p2{{grid-column:9/span 4}}
""",
    "product": """
.p1 img,.p2 img,.p3 img{{height:340px}}
.kpis{{grid-template-columns:repeat(3,1fr)}}
.stickybar{{margin-top:0}}
""",
    "longform": """
.essay .body{{grid-column:1/span 8}}
h1{{letter-spacing:-.01em}}
""",
    "brandbook": """
h1{{font-size:clamp(64px,10vw,150px);letter-spacing:-.02em;line-height:.95}}
.logos{{border-top:3px solid var(--ink)}}
""",
    "docs": """
.dek{{max-inline-size:40em}}
pre.code{{margin:14px 0}}
""",
    "event": """
.countdown{{margin-bottom:8px}}
.hero h1{{font-size:clamp(52px,7.5vw,110px)}}
""",
}


def css(world, extra=""):
    t = tokens(world)
    return f"""
*{{box-sizing:border-box;margin:0}}
html{{color-scheme:{'dark' if t['dark'] else 'light'};scroll-padding-top:72px}}
body{{--bg:{t['bg']};--ink:{t['ink']};--accent:{t['accent']};
  --muted:color-mix(in oklab,var(--ink) 62%,var(--bg));
  --line:color-mix(in oklab,var(--ink) 20%,var(--bg));
  --line-soft:color-mix(in oklab,var(--ink) 13%,var(--bg));
  background:var(--bg);color:var(--ink);font:400 15px/1.75 {t['sans']};
  font-synthesis:none;text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;
  -webkit-font-smoothing:antialiased}}
a{{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}}
button,input,select{{font:inherit;color:inherit}}
img{{display:block;max-width:100%}}
.skip{{position:absolute;left:-999px;top:8px;z-index:60;background:var(--ink);color:var(--bg);padding:10px 14px}}
.skip:focus{{left:12px}}
:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.wrap{{padding-inline:clamp(18px,4vw,56px);max-width:1280px;margin-inline:auto}}
.kicker{{font:500 12px/1 {t['mono']};letter-spacing:.2em;text-transform:uppercase;color:var(--accent)}}
.dek{{font-size:13px;line-height:1.9;color:var(--muted);max-inline-size:34em}}
h1,h2,h3{{font-family:{t['serif']};font-weight:600;text-wrap:balance}}
h1{{font-size:clamp(48px,7vw,96px);line-height:1.08;letter-spacing:.01em}}
h2{{font-size:clamp(26px,3.4vw,42px);line-height:1.15}}
h3{{font-size:clamp(18px,2vw,24px);line-height:1.25}}
.num{{font-variant-numeric:tabular-nums lining-nums}}
.hair{{border-top:1px solid var(--line)}}
section{{padding-block:{t['pad']};border-top:1px solid var(--line)}}
.shead{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,24px);margin-bottom:clamp(20px,3vw,32px)}}
.shead h2{{grid-column:1/span 4}}
.shead p{{grid-column:6/span 6}}
.btn{{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;
  border:1px solid var(--accent);background:var(--accent);color:var(--bg);
  font:500 12px/1 {t['mono']};letter-spacing:.08em;text-decoration:none;cursor:pointer}}
.btn:hover{{background:var(--ink);border-color:var(--ink);color:var(--bg)}}
.btn.ghost{{background:transparent;color:var(--ink);border-color:var(--line)}}
table{{width:100%;border-collapse:collapse}}
.tbl{{overflow-x:auto}}
th{{font:500 12px/1 {t['mono']};letter-spacing:.12em;text-transform:uppercase;color:var(--muted);
  text-align:left;padding:8px 6px;border-bottom:1px solid var(--ink)}}
td{{font-size:13px;line-height:1.6;padding:12px 6px;border-bottom:1px solid var(--line-soft);color:var(--muted)}}
td b{{color:var(--ink);font-weight:500}}
figure{{margin:0}}
figcaption{{padding-top:8px;font:400 12px/1.6 {t['mono']};color:var(--muted)}}
figcaption b{{display:block;font:600 16px/1.4 {t['serif']};color:var(--ink)}}
.hero{{display:grid;grid-template-columns:1.2fr 1fr;border-bottom:1px solid var(--line)}}
.hero-art{{background:color-mix(in oklab,var(--ink) 8%,var(--bg))}}
.hero-art img{{width:100%;height:100%;object-fit:cover;min-height:66svh}}
.hero-copy{{padding:clamp(26px,4.5vw,56px);display:flex;flex-direction:column;justify-content:center;gap:14px}}
.hero.noart{{grid-template-columns:1fr}}
.hero.noart .hero-copy{{padding-block:clamp(44px,7vw,96px);max-inline-size:60em}}
.hero h1.vert{{writing-mode:vertical-rl;text-orientation:upright;font-size:clamp(64px,7.2vw,110px);
  line-height:1.45;margin-left:auto;white-space:nowrap;max-height:62svh}}
.hmeta{{display:grid;grid-template-columns:1fr 1fr;gap:8px 18px;margin-top:8px;
  font:400 12px/1.6 {t['mono']};color:var(--muted)}}
.hmeta b{{display:block;color:var(--ink);font-weight:500}}
.plates{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(12px,2vw,22px);align-items:start}}
.plate{{position:relative}}
.plate a{{display:block;position:relative}}
.plate img{{width:100%;object-fit:cover;border:1px solid var(--line)}}
.p1{{grid-column:1/span 7}}.p1 img{{height:440px}}
.p2{{grid-column:8/span 5}}.p2 img{{height:320px}}
.p3{{grid-column:span 12}}.p3 img{{height:560px}}
.plate .no{{position:absolute;left:8px;top:8px;background:var(--bg);padding:3px 6px;
  font:500 12px/1 {t['mono']};color:var(--accent)}}
.essay{{display:grid;grid-template-columns:repeat(12,1fr);gap:clamp(16px,2.4vw,30px)}}
.essay .body{{grid-column:1/span 7;font-size:14px;line-height:1.95;max-inline-size:34em}}
.essay .body p+p{{margin-top:14px}}
.pull{{margin:22px 0;padding:14px 0 0;border-top:2px solid var(--accent);
  font:600 22px/1.45 {t['serif']}}}
.essay .side{{grid-column:9/span 4;font:400 12px/1.7 {t['mono']};color:var(--muted)}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));border-top:1px solid var(--ink)}}
.kpi{{padding:16px 0;border-bottom:1px solid var(--line-soft)}}
.kpi span{{font:500 12px/1 {t['mono']};letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}}
.kpi b{{display:block;font:600 34px/1.1 {t['serif']};margin-top:6px}}
.kpi em{{font:400 12px/1.5 {t['mono']};color:var(--muted);font-style:normal}}
.swatches{{display:flex;flex-direction:column;gap:2px;margin-top:12px}}
.sw{{display:flex;align-items:center;gap:9px;padding:6px 0;border-bottom:1px solid var(--line-soft);
  font:400 12px/1.6 {t['mono']};color:var(--muted)}}
.sw i{{width:26px;height:26px;border:1px solid var(--line)}}
.cols{{columns:2;column-gap:clamp(24px,4vw,48px)}}
.cols p{{break-inside:avoid;margin-bottom:12px;font-size:14px;line-height:1.95;max-inline-size:34em}}
pre.code{{margin:0;padding:16px;overflow:auto;border:1px solid var(--line);background:color-mix(in oklab,var(--ink) 4%,var(--bg));
  font:400 12px/1.7 {t['mono']};tab-size:2}}
.callout{{border-left:2px solid var(--accent);padding:12px 16px;background:color-mix(in oklab,var(--accent) 6%,var(--bg))}}
.callout b{{display:block;font:600 15px/1.4 {t['serif']};margin-bottom:4px}}
.callout p{{font-size:13px;line-height:1.8;color:var(--muted)}}
.countdown{{display:grid;grid-template-columns:repeat(4,1fr);border-top:1px solid var(--ink)}}
.cd{{padding:16px 0;border-bottom:1px solid var(--line-soft)}}
.cd b{{display:block;font:600 40px/1.1 {t['serif']};font-variant-numeric:tabular-nums}}
.cd span{{font:500 12px/1 {t['mono']};letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}}
.logos{{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--ink)}}
.logo{{padding:24px 12px;border-bottom:1px solid var(--line-soft);text-align:center;font:600 20px/1.2 {t['serif']}}}
.logo small{{display:block;margin-top:6px;font:400 12px/1.4 {t['mono']};color:var(--muted)}}
.stickybar{{position:sticky;bottom:0;z-index:20;display:flex;justify-content:space-between;align-items:center;
  gap:12px;padding:10px clamp(16px,4vw,28px);background:var(--bg);border-top:1px solid var(--ink)}}
.stickybar b{{font:600 20px/1.2 {t['serif']};font-variant-numeric:tabular-nums}}
.stickybar span{{font:400 12px/1.4 {t['mono']};color:var(--muted)}}
dialog{{border:1px solid var(--ink);padding:0;max-width:min(92vw,1000px);width:100%;background:var(--bg);color:var(--ink)}}
dialog img{{width:100%;height:auto}}
.dcap{{padding:10px 12px;display:flex;justify-content:space-between;gap:12px;font:400 12px/1.6 {t['mono']}}}
.dcap button{{min-height:44px;padding:6px 12px;border:1px solid var(--line);background:transparent;color:var(--ink)}}
::backdrop{{background:rgba(8,12,16,.8)}}
form{{display:grid;grid-template-columns:repeat(12,1fr);gap:12px 16px}}
label{{grid-column:span 6;font:500 12px/1 {t['mono']};letter-spacing:.08em;color:var(--muted);text-transform:uppercase}}
label input,label select{{display:block;width:100%;min-height:44px;margin-top:6px;padding:8px 10px;
  background:transparent;border:1px solid var(--line);border-radius:0;color:var(--ink)}}
@media (max-width:900px){{
  .hero{{display:block}}
  .hero-art img{{min-height:46svh}}
  .hero h1.vert{{writing-mode:horizontal-tb;margin-left:0;max-height:none;font-size:clamp(44px,14vw,72px)}}
  .shead h2,.shead p{{grid-column:1/-1}}
  .plates{{display:flex;flex-direction:column}}
  .p1,.p2,.p3{{grid-column:1/-1}}
  .p1 img,.p2 img,.p3 img{{height:300px}}
  .hero.noart .hero-copy{{padding-block:36px}}
  .cols{{columns:1}}
  .countdown{{grid-template-columns:repeat(2,1fr)}}
  .logos{{grid-template-columns:repeat(2,1fr)}}
  .stickybar{{padding:10px 16px}}
  .stickybar b{{font-size:17px}}
  .essay .body,.essay .side{{grid-column:1/-1}}
  label{{grid-column:1/-1}}
  h1{{font-size:clamp(40px,13vw,64px)}}
}}

/* ---- 手机专门版式(0.72):重排,不缩小 ---- */
@media (max-width:600px){{
  .hero-art img{{min-height:0;aspect-ratio:4/5}}
  .hero-copy{{padding:22px 0 6px}}
  h1{{font-size:clamp(36px,11vw,56px)}}
  .plates{{display:flex;flex-direction:row;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;
    margin-inline:-18px;padding:0 18px 10px}}
  .p1,.p2,.p3{{flex:0 0 78vw;grid-column:auto;scroll-snap-align:start}}
  .p1 img,.p2 img,.p3 img{{height:64vw}}
  .tbl{{overflow:visible}}
  .tbl table{{display:block}}
  .tbl thead{{display:none}}
  .tbl tr{{display:block;padding:10px 0;border-bottom:1px solid var(--line)}}
  .tbl td{{display:grid;grid-template-columns:5.5em 1fr;gap:10px;border:0;padding:3px 0;color:var(--ink)}}
  .tbl td::before{{content:attr(data-label);font:500 12px/1.7 {t['mono']};color:var(--muted)}}
  .tbl td.num{{font-variant-numeric:tabular-nums}}
  .btn{{width:100%}}
  .stickybar .btn{{width:auto}}
  .cols{{columns:1}}
  .essay .side{{border-left:2px solid var(--accent);padding-left:12px}}
  .logos{{grid-template-columns:repeat(2,1fr)}}
}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
{_motion.MOTION_CSS}
{extra}
{EXTRA.get(world.key, "")}
"""


def section(id_, title, lead, inner, kicker=""):
    k = f'<p class="kicker">{esc(kicker)}</p>' if kicker else ""
    lead_html = f'<p class="dek">{esc(lead)}</p>' if lead else ""
    return f'<section id="{esc(id_)}" data-reveal><div class="wrap"><div class="shead"><h2>{esc(title)}</h2>{lead_html}</div>{inner}</div></section>'


def hero(h1, kicker, lead, image, alt, meta=None, vertical=False):
    meta_html = "".join(f"<span><b>{esc(k)}</b>{esc(v)}</span>" for k, v in (meta or []))
    h1cls = ' class="vert"' if vertical else ""
    art = (f'<div class="hero-art"><img src="{esc(image)}" alt="{esc(alt)}" width="1400" height="1050"></div>'
           if image else "")
    cls = "hero" if image else "hero noart"
    return f"""<header class="{cls}" data-reveal>{art}<div class="hero-copy"><p class="kicker">{esc(kicker)}</p><h1{h1cls}>{esc(h1)}</h1>
<p class="dek">{esc(lead)}</p><div class="hmeta">{meta_html}</div></div></header>"""


def plates(items):
    """图版墙:首图 7 列,次图 5 列,其余 4 列;点开走灯箱。"""
    out = []
    for i, it in enumerate(items):
        cls = "p1" if i == 0 else "p2" if i == 1 else "p3"
        out.append(f"""<figure class="plate {cls}"><a href="#" data-img="{esc(it['src'])}" data-cap="{esc(it.get('caption', it['title']))}">
<img src="{esc(it['src'])}" alt="{esc(it.get('alt', it['title']))}" loading="lazy" width="1000" height="1000">
<span class="no">{esc(it.get('no', f'{i+1:02d}'))}</span></a>
<figcaption><b>{esc(it['title'])}</b>{esc(it.get('meta', ''))}</figcaption></figure>""")
    return '<div class="plates">' + "\n".join(out) + "</div>"


def table(head, rows, caption=""):
    h = "".join(f"<th>{esc(x)}</th>" for x in head)
    body = "".join("<tr>" + "".join(
        f'<td class="num" data-label="{esc(head[j] if j < len(head) else "")}">{esc(c)}</td>'
        if j == 0 else
        f'<td data-label="{esc(head[j] if j < len(head) else "")}">{esc(c)}</td>'
        for j, c in enumerate(r)) + "</tr>" for r in rows)
    cap = f"<caption>{esc(caption)}</caption>" if caption else ""
    return (f'<div class="tbl"><table>{cap}<thead><tr>{h}</tr></thead>'
            f"<tbody>{body}</tbody></table></div>")


def essay(paras, quote="", side=""):
    ps = "".join(f"<p>{esc(p)}</p>" for p in paras)
    q = f'<blockquote class="pull">{esc(quote)}</blockquote>' if quote else ""
    aside = f'<aside class="side">{side}</aside>' if side else ""
    return f'<div class="essay"><div class="body">{ps}{q}</div>{aside}</div>'


def form(fields, action="#", submit="提交"):
    out = []
    for f in fields:
        if f.get("type") == "select":
            opts = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in f.get("options", []))
            ctrl = f'<select id="{esc(f["name"])}" name="{esc(f["name"])}">{opts}</select>'
        else:
            ctrl = (f'<input id="{esc(f["name"])}" name="{esc(f["name"])}" type="{esc(f.get("type", "text"))}"'
                    f' placeholder="{esc(f.get("placeholder", ""))}" autocomplete="{esc(f.get("autocomplete", "on"))}">')
        out.append(f'<label for="{esc(f["name"])}">{esc(f["label"])}{ctrl}</label>')
    out.append(f'<button class="btn" type="submit" style="grid-column:1/-1;justify-self:start">{esc(submit)}</button>')
    return f'<form action="{esc(action)}" method="post">' + "".join(out) + "</form>"


def kpis(items):
    return '<div class="kpis">' + "".join(
        f'<div class="kpi"><span>{esc(x["label"])}</span><b class="num">{esc(x["value"])}</b>'
        f'<em>{esc(x.get("note", ""))}</em></div>' for x in items) + "</div>"


def swatches(items):
    return '<div class="swatches">' + "".join(
        f'<span class="sw"><i style="background:{esc(c)}"></i>{esc(n)} {esc(c)}</span>'
        for n, c in items) + "</div>"


def columns(paras):
    return '<div class="cols">' + "".join(f"<p>{esc(p)}</p>" for p in paras) + "</div>"


def codeblock(code, lang=""):
    return (f'<pre class="code" tabindex="0"><code data-lang="{esc(lang)}">'
            f"{esc(code)}</code></pre>")


def callout(title, body):
    return (f'<div class="callout"><b>{esc(title)}</b><p>{esc(body)}</p></div>')


def countdown(items):
    return '<div class="countdown">' + "".join(
        f'<div class="cd"><b>{esc(x["value"])}</b><span>{esc(x["label"])}</span></div>'
        for x in items) + "</div>"


def logos(items):
    return '<div class="logos">' + "".join(
        f'<div class="logo">{esc(x["name"])}<small>{esc(x.get("note", ""))}</small></div>'
        for x in items) + "</div>"


def stickbar(price, note, cta, href="#visit"):
    return (f'<div class="stickybar"><span><b>{esc(price)}</b> {esc(note)}</span>'
            f'<a class="btn" href="{esc(href)}">{esc(cta)}</a></div>')


DIALOG = ('<dialog id="lb"><img id="li" alt="" width="1200" height="900">'
          '<div class="dcap"><span id="lc"></span>'
          '<button onclick="document.getElementById(\'lb\').close()">关闭</button></div></dialog>')

LIGHTBOX = """
const lb=document.getElementById('lb'), li=document.getElementById('li'), lc=document.getElementById('lc');
function openLb(el){
  if (el.startViewTransition) { el.startViewTransition(function(){ el.showModal(); }); }
  else { el.showModal(); }
}
document.querySelectorAll('[data-img]').forEach(a=>a.addEventListener('click',e=>{
  e.preventDefault(); li.src=a.dataset.img; li.alt=a.dataset.cap; lc.textContent=a.dataset.cap; openLb(lb);
}));
lb.addEventListener('click',e=>{ if(e.target===lb) lb.close(); });
"""
