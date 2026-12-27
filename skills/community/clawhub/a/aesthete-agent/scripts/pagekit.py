#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pagekit.py — 0.63 顶级页面公共件:字体栈、基础 CSS、灯箱、写入。"""
import os

FONTS = {
    "serif": '"Songti SC","Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","STSong","SimSun",Georgia,serif',
    "sans": '"PingFang SC","Noto Sans CJK SC","Noto Sans SC","Microsoft YaHei","Source Han Sans SC","Segoe UI",sans-serif',
    "mono": '"SF Mono","JetBrains Mono",Consolas,"PingFang SC","Microsoft YaHei",monospace',
    "swiss": '"Helvetica Neue",Helvetica,Arial,"PingFang SC","Microsoft YaHei",sans-serif',
}

BASE = """
*{box-sizing:border-box;margin:0}
html{scroll-padding-top:64px}
body{--accent:@ACCENT@;--ink:@INK@;--mono:@MONO@;font-synthesis:none;text-autospace:normal;font-kerning:normal;font-optical-sizing:auto;
  -webkit-font-smoothing:antialiased}
a{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}
button,input,select{font:inherit}
img{display:block;max-width:100%}
.skip{position:absolute;left:-999px;top:8px;padding:8px 12px;z-index:60}
.skip:focus{left:12px}
:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
dialog{border:1px solid var(--ink);padding:0;max-width:min(92vw,1000px);width:100%}
dialog img{width:100%;height:auto;display:block}
dialog .dcap{padding:10px 12px;font:400 12px/1.6 var(--mono);display:flex;justify-content:space-between;gap:12px}
dialog button{border:1px solid var(--ink);background:transparent;color:inherit;padding:6px 10px;
  font:600 12px/1 var(--mono);cursor:pointer}
::backdrop{background:rgba(8,12,16,.8)}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
"""

LIGHTBOX = """
const lb=document.getElementById('lb'), li=document.getElementById('li'), lc=document.getElementById('lc');
document.querySelectorAll('[data-img]').forEach(a=>a.addEventListener('click',e=>{
  e.preventDefault(); li.src=a.dataset.img; li.alt=a.dataset.cap; lc.textContent=a.dataset.cap; lb.showModal();
}));
lb.addEventListener('click',e=>{ if(e.target===lb) lb.close(); });
"""

DIALOG = ('<dialog id="lb"><img id="li" alt="" width="1200" height="900">'
          '<div class="dcap"><span id="lc"></span>'
          '<button onclick="document.getElementById(\'lb\').close()">关闭</button></div></dialog>')


def css(tokens, extra=""):
    s = BASE + extra
    for k, v in tokens.items():
        s = s.replace("@%s@" % k.upper(), v)
    return s


def write(path, html):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return len(html)
