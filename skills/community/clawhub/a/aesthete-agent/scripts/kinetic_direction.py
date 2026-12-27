#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kinetic_direction.py — 0.63 视觉世界实验:KINETIC TYPE FIELD。

一张可滚动的视觉体验,不是文档:
- 全屏 canvas 粒子场,粒子组成“美 / 秩序 / 留白”,随滚动变形;
- 骨白粒子 + 5% 朱红;近黑底;无渐变/阴影/圆角;
- 鼠标/触摸排斥;reduced-motion 静态成图;
- 覆盖层只放少量文字,让画面当主角。
"""
import os
from string import Template

CSS = r"""
*{box-sizing:border-box;margin:0}
html{color-scheme:dark;scroll-behavior:smooth;scroll-padding-top:78px}
body{background:#0E0D0B;color:#EFE7D8;font:400 16px/1.7 "PingFang SC","Noto Sans CJK SC","Microsoft YaHei",sans-serif;
  font-synthesis:none;text-autospace:normal;-webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:inherit;text-underline-offset:.18em;text-decoration-thickness:1px}
.skip{position:absolute;left:-999px;top:12px;background:#EFE7D8;color:#0E0D0B;padding:12px 16px;z-index:20}
.skip:focus{left:16px}
:focus-visible{outline:2px solid #D6472F;outline-offset:3px}
#field{position:fixed;inset:0;width:100%;height:100%;z-index:0;display:block}
.progress{position:fixed;left:0;top:0;height:2px;width:0;background:#D6472F;z-index:10}
header{position:fixed;left:0;right:0;top:0;z-index:11;background:#0E0D0B;display:flex;justify-content:space-between;align-items:center;
  gap:20px;padding:18px clamp(20px,4vw,56px);border-bottom:1px solid rgba(239,231,216,.16)}
.brand{font:600 18px/1 "Songti SC","Noto Serif CJK SC","STSong",serif;letter-spacing:.08em}
.brand small{display:block;margin-top:5px;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.2em;color:#A8A296}
.nav{display:flex;gap:22px;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.12em;color:#A8A296}
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:4px}
.nav a:hover{border-bottom-color:#D6472F}
main{position:relative;z-index:2}
.screen{min-height:100svh;display:flex;align-items:flex-end;padding:clamp(80px,10vh,120px) clamp(20px,5vw,72px) clamp(40px,8vh,90px)}
.screen.right{justify-content:flex-end;text-align:right}
.copy{max-width:min(520px,86vw)}
.kicker{font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.22em;text-transform:uppercase;color:#D6472F}
h1{font:600 clamp(34px,4.6vw,64px)/1.12 "Songti SC","Noto Serif CJK SC","STSong",serif;letter-spacing:.02em;margin:16px 0 18px;text-wrap:balance}
h2{font:600 clamp(40px,6vw,86px)/1.05 "Songti SC","Noto Serif CJK SC","STSong",serif;letter-spacing:.02em;margin:12px 0 14px;text-wrap:balance}
.no{display:block;font:600 clamp(54px,8vw,112px)/1 "Songti SC","Noto Serif CJK SC","STSong",serif;color:#D6472F;margin-bottom:6px}
.deck{font-size:14px;line-height:1.85;color:#B9B2A6;max-inline-size:28em}
.meta{display:flex;gap:18px;flex-wrap:wrap;margin-top:22px;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.12em;color:#A8A296}
.hint{position:fixed;right:clamp(16px,3vw,40px);bottom:18px;z-index:11;font:400 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.14em;color:#A8A296}
.final{justify-content:center;text-align:center;align-items:center}
.final .copy{max-width:640px}
.final h2{font-size:clamp(46px,7vw,96px)}
.cta{display:inline-block;margin-top:24px;padding:14px 22px;border:1px solid #D6472F;color:#EFE7D8;text-decoration:none;
  font:500 12px/1 "SF Mono",Consolas,monospace;letter-spacing:.12em;min-height:44px}
.cta:hover{background:#D6472F;color:#0E0D0B}
footer{position:relative;z-index:2;border-top:1px solid rgba(239,231,216,.16);padding:22px clamp(20px,5vw,72px);
  font:400 12px/1.7 "SF Mono",Consolas,monospace;letter-spacing:.08em;color:#A8A296;display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
@media (max-width:700px){
  header{padding:14px 20px}
  .nav{gap:14px}
  .brand small{display:none}
  .screen{padding:90px 20px 56px}
  .screen.right{text-align:left;justify-content:flex-start}
  .hint{display:none}
}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{animation:none!important;transition:none!important}}
"""

JS = r"""
(() => {
  const canvas = document.getElementById('field');
  const ctx = canvas.getContext('2d', {alpha:false});
  const progress = document.querySelector('.progress');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const BONE = [239,231,216], RED = [214,71,47];
  const phases = [
    {text:'美', scale:.58},
    {text:'秩序', scale:.44},
    {text:'留白', scale:.44}
  ];
  let W=0,H=0,DPR=1, parts=[], targets=[], phase=0, mouse={x:-9999,y:-9999};
  const FONT = '"Songti SC","Noto Serif CJK SC","STSong",serif';

  function sample(phase) {
    const off = document.createElement('canvas');
    off.width = Math.max(2, Math.round(W));
    off.height = Math.max(2, Math.round(H));
    const c = off.getContext('2d');
    c.clearRect(0,0,off.width,off.height);
    let size = Math.round(Math.min(W,H) * phase.scale);
    c.font = `600 ${size}px ${FONT}`;
    c.textAlign = 'center'; c.textBaseline = 'middle';
    const tw = c.measureText(phase.text).width;
    if (tw > W * 0.86) {
      size = Math.round(size * (W * 0.86) / tw);
      c.font = `600 ${size}px ${FONT}`;
    }
    c.fillStyle = '#fff';
    c.fillText(phase.text, W/2, H/2);
    const data = c.getImageData(0,0,off.width,off.height).data;
    const step = Math.max(3, Math.round(Math.min(W,H) / 190));
    const pts = [];
    for (let y=0; y<off.height; y+=step) {
      for (let x=0; x<off.width; x+=step) {
        if (data[(y*off.width+x)*4+3] > 128) pts.push([x,y]);
      }
    }
    return pts;
  }

  function build() {
    DPR = Math.min(2, window.devicePixelRatio || 1);
    W = window.innerWidth; H = window.innerHeight;
    canvas.width = Math.round(W*DPR); canvas.height = Math.round(H*DPR);
    canvas.style.width = W+'px'; canvas.style.height = H+'px';
    ctx.setTransform(DPR,0,0,DPR,0,0);
    targets = phases.map(sample);
    const N = Math.min(5200, Math.max(1600, targets[0].length));
    parts = [];
    for (let i=0;i<N;i++) {
      const t = targets[0][i % targets[0].length];
      parts.push({
        x: W/2 + (Math.random()-.5)*W*.6,
        y: H/2 + (Math.random()-.5)*H*.6,
        tx: t[0], ty: t[1],
        vx: 0, vy: 0,
        red: Math.random() < .055,
        r: .8 + Math.random()*1.2
      });
    }
    setPhase(0, true);
  }

  function setPhase(i, instant) {
    phase = i;
    const pts = targets[i];
    parts.forEach((p,k) => {
      const t = pts[k % pts.length];
      p.tx = t[0]; p.ty = t[1];
      if (instant) { p.x = p.tx; p.y = p.ty; }
    });
  }

  function draw() {
    ctx.fillStyle = '#0E0D0B';
    ctx.fillRect(0,0,W,H);
    for (const p of parts) {
      p.vx += (p.tx - p.x) * .018;
      p.vy += (p.ty - p.y) * .018;
      const dx = p.x - mouse.x, dy = p.y - mouse.y;
      const d2 = dx*dx + dy*dy;
      if (d2 < 14000) {
        const d = Math.sqrt(d2) || 1;
        p.vx += (dx/d) * (1 - d/118) * 3.6;
        p.vy += (dy/d) * (1 - d/118) * 3.6;
      }
      p.vx *= .90; p.vy *= .90;
      p.x += p.vx; p.y += p.vy;
      const c = p.red ? RED : BONE;
      ctx.fillStyle = `rgba(${c[0]},${c[1]},${c[2]},${p.red ? .95 : .72})`;
      ctx.beginPath(); ctx.arc(p.x,p.y,p.r,0,6.2832); ctx.fill();
    }
  }

  let raf = 0;
  function loop() { draw(); raf = requestAnimationFrame(loop); }

  function onScroll() {
    const max = document.documentElement.scrollHeight - innerHeight;
    const p = max > 0 ? Math.min(1, Math.max(0, scrollY / max)) : 0;
    progress.style.width = (p*100)+'%';
    const i = p < .34 ? 0 : (p < .68 ? 1 : 2);
    if (i !== phase) setPhase(i, false);
  }

  addEventListener('resize', () => { cancelAnimationFrame(raf); build(); if(!reduce) loop(); });
  addEventListener('scroll', onScroll, {passive:true});
  addEventListener('pointermove', e => { mouse.x=e.clientX; mouse.y=e.clientY; }, {passive:true});
  addEventListener('pointerleave', () => { mouse.x=-9999; mouse.y=-9999; });

  const ready = () => {
    build(); onScroll();
    if (reduce) { draw(); } else { loop(); }
  };
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(ready); else ready();
})();
"""

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="aesthete-palette" content="0E0D0B,EFE7D8,A8A296,D6472F,B9B2A6">
<title>Aesthete — 看不见的秩序 / KINETIC 2026</title>
<style>__CSS__</style></head>
<body data-direction="kinetic">
<a class="skip" href="#main">跳到主内容</a>
<canvas id="field" aria-hidden="true"></canvas>
<div class="progress"></div>
<header><a class="brand" href="#top">AESTHETE<small>KINETIC TYPE FIELD — 2026</small></a>
<nav class="nav" aria-label="主导航"><a href="#one">看什么</a><a href="#two">排什么</a><a href="#three">留白</a></nav></header>
<main id="main">
<section class="screen" id="top"><div class="copy"><p class="kicker">Experience / 01</p>
<h1>看得见的美，<br>来自看不见的秩序。</h1>
<p class="deck">粒子先散开，再归位。你先看到“美”，再看到它背后的网格、间距和顺序。</p>
<div class="meta"><span>5,200 particles</span><span>1 accent</span><span>0 decoration</span></div></div></section>
<section class="screen right" id="one"><div class="copy"><span class="no">01</span><h2>先决定<br>看什么。</h2>
<p class="deck">一页只允许一个主角。主角之外，全部退后；退得越干净，主角越站得住。</p></div></section>
<section class="screen" id="two"><div class="copy"><span class="no">02</span><h2>再决定<br>怎么排。</h2>
<p class="deck">大、小、空、密，要有呼吸。每加一个层级，就删掉一个装饰。</p></div></section>
<section class="screen right" id="three"><div class="copy"><span class="no">03</span><h2>最后才是<br>颜色。</h2>
<p class="deck">纸、墨、一个强调色，够了。颜色不负责救场。</p></div></section>
<section class="screen final"><div class="copy"><p class="kicker">End / 04</p><h2>美是秩序。</h2>
<p class="deck">滚动到这里，粒子第一次完全归位。你看到的不是装饰，是顺序。</p>
<a class="cta" href="#top">回到开头 ↑</a></div></section>
</main>
<footer><span>AESTHETE / KINETIC TYPE FIELD</span><span>Canvas · 0 dependencies · reduced-motion fallback</span><span>2026</span></footer>
<div class="hint">移动鼠标 / 触摸 → 粒子避让</div>
<script>__JS__</script>
</body></html>"""


def build(out=None):
    html = HTML.replace("__CSS__", CSS).replace("__JS__", JS)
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
    print("kinetic:", len(h), "chars ->", a.out or "(stdout)")
