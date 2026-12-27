#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render_audit.py — 0.62 L1 渲染级审美不变量(确定性)。

用 Playwright/Chromium 在固定视口渲染本地页面,采集:
- 溢出/最小字号/字阶数/字重数/圆角/阴影/渐变/非 4px 网格间距
- 正文行长(em)/对比度/触控目标/强调色面积/留白率
输出 JSON + 人读摘要;`--baseline` 与基线比较,`--update-baseline` 写基线。
这一层只做可复算的“审美地板”,不做语义 diff,也不做模型打分。
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CHROME_CANDIDATES = [
    os.environ.get("AESTHETE_CHROME"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


def _chrome():
    for p in CHROME_CANDIDATES:
        if p and os.path.exists(p):
            return p
    return None


JS = r"""
(() => {
  const parse = c => {
    const m = (c || "").match(/rgba?\((\d+),\s*(\d+),\s*(\d+)(?:,\s*([\d.]+))?\)/);
    return m ? {r:+m[1], g:+m[2], b:+m[3], a:m[4]===undefined?1:+m[4]} : null;
  };
  const lum = ({r,g,b}) => {
    const f = c => { c/=255; return c<=0.04045 ? c/12.92 : Math.pow((c+0.055)/1.055,2.4); };
    return 0.2126*f(r)+0.7152*f(g)+0.0722*f(b);
  };
  const ratio = (a,b) => { const x=lum(a), y=lum(b); return +(((Math.max(x,y)+0.05)/(Math.min(x,y)+0.05)).toFixed(2)); };
  const hex = ({r,g,b}) => [r,g,b].map(x=>x.toString(16).padStart(2,"0")).join("").toUpperCase();
  const visible = e => {
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return s.display !== "none" && s.visibility !== "hidden" && +s.opacity > 0.05 && r.width > 1 && r.height > 1;
  };
  const effBg = e => {
    let n = e;
    while (n && n !== document.documentElement) {
      const c = parse(getComputedStyle(n).backgroundColor);
      if (c && c.a > 0.5) return c;
      n = n.parentElement;
    }
    return parse(getComputedStyle(document.body).backgroundColor) || {r:255,g:255,b:255,a:1};
  };
  const all = [document.body, ...document.querySelectorAll("body *")].filter(visible);
  const sizes = {}, weights = {};
  const radii = [], shadows = [], grads = [], offgrid = [], taps = [], overflow = [], contrast = [];
  let maxLine = 0, lineSample = "", textEls = 0;
  for (const e of all) {
    const cs = getComputedStyle(e), r = e.getBoundingClientRect();
    const fs = parseFloat(cs.fontSize);
    const hasText = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (hasText && fs) {
      sizes[fs] = (sizes[fs] || 0) + 1;
      weights[cs.fontWeight] = (weights[cs.fontWeight] || 0) + 1;
      textEls++;
    }
    const br = parseFloat(cs.borderTopLeftRadius) || 0;
    const round = br >= Math.min(r.width, r.height) / 2 - 1;
    if (br > 2.5 && !round) radii.push({tag:e.tagName, cls:(""+e.className).slice(0,40), r:+br.toFixed(1)});
    if (cs.boxShadow && cs.boxShadow !== "none") shadows.push({tag:e.tagName, cls:(""+e.className).slice(0,40)});
    if (/gradient/i.test(cs.backgroundImage || "")) grads.push({tag:e.tagName, cls:(""+e.className).slice(0,40)});
    for (const v of [cs.marginTop,cs.marginRight,cs.marginBottom,cs.marginLeft,
                     cs.paddingTop,cs.paddingRight,cs.paddingBottom,cs.paddingLeft,
                     cs.rowGap,cs.columnGap]) {
      const n = parseFloat(v);
      if (Number.isFinite(n) && n > 0 && n < 200 && Math.abs(n % 4) > 0.5) {
        offgrid.push({tag:e.tagName, v:+n.toFixed(1)});
      }
    }
    const interactive = ["A","BUTTON","INPUT","SELECT","TEXTAREA"].includes(e.tagName)
      || e.getAttribute("role") === "button";
    if (interactive && (r.height < 44 || r.width < 24)) {
      const inNav = !!e.closest("nav,header");
      const cls = (""+e.className);
      if (inNav || /btn|go|hero-link|talk|link/.test(cls)) {
        taps.push({tag:e.tagName, cls:cls.slice(0,40), w:Math.round(r.width), h:Math.round(r.height)});
      }
    }
    if (e.scrollWidth > e.clientWidth + 2 && !/auto|scroll/.test(cs.overflowX)) {
      overflow.push({tag:e.tagName, cls:(""+e.className).slice(0,40), sw:e.scrollWidth, cw:e.clientWidth});
    }
    if (hasText && fs) {
      const fg = parse(cs.color), bg = effBg(e);
      if (fg && bg) {
        const cr = ratio(fg, bg);
        if (cr < 4.5) contrast.push({tag:e.tagName, cls:(""+e.className).slice(0,40), fg:hex(fg), bg:hex(bg), ratio:cr});
      }
      if (["P","LI","BLOCKQUOTE"].includes(e.tagName) && fs >= 14 && e.textContent.trim().length >= 30) {
        const em = r.width / fs;
        if (em > maxLine) { maxLine = em; lineSample = e.textContent.trim().slice(0,24); }
      }
    }
  }
  const doc = document.documentElement;
  return JSON.stringify({
    viewport:{w:innerWidth,h:innerHeight},
    scrollWidth:doc.scrollWidth, clientWidth:doc.clientWidth,
    bodyBg:hex(parse(getComputedStyle(document.body).backgroundColor) || {r:255,g:255,b:255}),
    textEls,
    sizes:Object.entries(sizes).sort((a,b)=>b[1]-a[1]).slice(0,16).map(([k,v])=>({px:+k,n:v})),
    weights:Object.entries(weights).map(([k,v])=>({w:k,n:v})),
    radii:radii.slice(0,12), shadows:shadows.slice(0,12), grads:grads.slice(0,12),
    offgrid:offgrid.slice(0,20), taps:taps.slice(0,12), overflow:overflow.slice(0,12),
    contrast:contrast.slice(0,12),
    maxLine:+maxLine.toFixed(1), lineSample,
    totalEls:all.length
  });
})()
"""


def _near(px, target, tol=36):
    return sum((a - b) ** 2 for a, b in zip(px[:3], target[:3])) ** 0.5 <= tol


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def measure(page_path, width, height, accent):
    from playwright.sync_api import sync_playwright
    url = Path(page_path).resolve().as_uri()
    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox", "--disable-gpu"]}
        exe = _chrome()
        if exe:
            launch["executable_path"] = exe
        browser = p.chromium.launch(**launch)
        ctx = browser.new_context(viewport={"width": width, "height": height},
                                  device_scale_factor=1, locale="zh-CN",
                                  timezone_id="Asia/Shanghai",
                                  reduced_motion="reduce")
        page = ctx.new_page()
        page.goto(url, wait_until="load")
        page.evaluate("document.fonts && document.fonts.ready")
        page.add_style_tag(content="*,*::before,*::after{animation:none!important;"
                                   "transition:none!important;caret-color:transparent!important}")
        page.wait_for_timeout(250)
        data = json.loads(page.evaluate(JS))
        shot = page.screenshot(full_page=True)
        browser.close()

    from PIL import Image
    import io
    im = Image.open(io.BytesIO(shot)).convert("RGB")
    px = im.load()
    w, h = im.size
    body = _rgb(data["bodyBg"])
    accent_rgb = _rgb(accent) if accent else None
    n = w * h
    bg_n = acc_n = 0
    step = max(1, int((n / 400000) ** 0.5))
    sampled = 0
    for y in range(0, h, step):
        for x in range(0, w, step):
            c = px[x, y]
            sampled += 1
            if _near(c, body):
                bg_n += 1
            if accent_rgb and _near(c, accent_rgb, 28):
                acc_n += 1
    data["image"] = {"w": w, "h": h, "whitespace": round(bg_n / max(sampled, 1), 4),
                     "accentShare": round(acc_n / max(sampled, 1), 4) if accent_rgb else None}
    return data


def audit(data, width, accent):
    f = []
    def add(sev, code, msg, **extra):
        f.append(dict(sev=sev, code=code, msg=msg, **extra))

    if data["scrollWidth"] > data["clientWidth"] + 1:
        add("P1", "overflow-page", f"页面横向溢出 {data['scrollWidth']} > {data['clientWidth']}")
    for o in data["overflow"]:
        add("P1", "overflow-el", f"{o['tag']}.{o['cls']} 内容溢出 {o['sw']}>{o['cw']}", el=o)
    if data["sizes"]:
        smallest = min(s["px"] for s in data["sizes"])
        if smallest < 12:
            add("P1", "font-floor", f"最小字号 {smallest}px < 12px")
        if len(data["sizes"]) > 12:
            add("P2", "type-scale", f"字阶 {len(data['sizes'])} 档 > 12")
    if len(data["weights"]) > 3:
        add("P2", "weight-count", f"字重 {len(data['weights'])} 档 > 3")
    if data["radii"]:
        add("P2", "radius", f"圆角 >2px 的元素 {len(data['radii'])} 个", sample=data["radii"][:3])
    if data["shadows"]:
        add("P2", "shadow", f"带阴影的元素 {len(data['shadows'])} 个", sample=data["shadows"][:3])
    if data["grads"]:
        add("P1", "gradient", f"渐变背景 {len(data['grads'])} 个", sample=data["grads"][:3])
    if len(data["offgrid"]) > 20:
        add("P2", "spacing-grid", f"非 4px 网格间距样本 {len(data['offgrid'])} 个")
    if data["contrast"]:
        add("P1", "contrast", f"对比度 <4.5 的文本 {len(data['contrast'])} 处", sample=data["contrast"][:3])
    if data["maxLine"] > 38:
        add("P2", "measure", f"正文行长 {data['maxLine']}em > 38em（{data['lineSample']}）")
    if width <= 600 and data["taps"]:
        add("P2", "tap-target", f"触控目标 <44px 的交互元素 {len(data['taps'])} 个", sample=data["taps"][:3])
    acc = data["image"]["accentShare"]
    if acc is not None:
        if acc > 0.08:
            add("P1", "accent-area", f"强调色面积 {acc*100:.1f}% > 8%")
        elif acc > 0.05:
            add("P2", "accent-area", f"强调色面积 {acc*100:.1f}% > 5%")
    ws = data["image"]["whitespace"]
    if ws < 0.55:
        add("P2", "whitespace", f"留白率 {ws*100:.1f}% < 55%")
    return f


def compare(base, cur):
    out = []
    for key, tol in (("maxLine", 1.5),):
        if key in base and key in cur and abs(base[key] - cur[key]) > tol:
            out.append({"code": "baseline-" + key, "base": base[key], "cur": cur[key]})
    bs = {s["px"]: s["n"] for s in base.get("sizes", [])}
    cs = {s["px"]: s["n"] for s in cur.get("sizes", [])}
    if abs(len(bs) - len(cs)) >= 2:
        out.append({"code": "baseline-type-scale", "base": len(bs), "cur": len(cs)})
    for key in ("whitespace", "accentShare"):
        b = (base.get("image") or {}).get(key)
        c = (cur.get("image") or {}).get(key)
        if b is not None and c is not None and abs(b - c) > 0.03:
            out.append({"code": "baseline-" + key, "base": b, "cur": c})
    return out


def main():
    ap = argparse.ArgumentParser(description="L1 渲染级审美不变量")
    ap.add_argument("page")
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--accent", default=None, help="强调色 hex（用于面积）")
    ap.add_argument("--baseline", default=None, help="基线 JSON")
    ap.add_argument("--update-baseline", default=None, help="写基线 JSON")
    ap.add_argument("--json", default=None, help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="P2 也返回非零")
    args = ap.parse_args()
    if not os.path.exists(args.page):
        print("file not found:", args.page, file=sys.stderr)
        return 2
    data = measure(args.page, args.width, args.height, args.accent)
    findings = audit(data, args.width, args.accent)
    regressions = []
    if args.baseline and os.path.exists(args.baseline):
        base = json.load(open(args.baseline, encoding="utf-8"))
        regressions = compare(base, data)
    p1 = [x for x in findings if x["sev"] == "P1"]
    p2 = [x for x in findings if x["sev"] == "P2"]
    verdict = "FAIL" if p1 or regressions else ("WARN" if p2 else "PASS")
    payload = {"schema": "render-audit/1", "file": os.path.abspath(args.page),
               "viewport": data["viewport"], "verdict": verdict,
               "findings": findings, "regressions": regressions, "metrics": data}
    if args.update_baseline:
        os.makedirs(os.path.dirname(os.path.abspath(args.update_baseline)), exist_ok=True)
        json.dump(data, open(args.update_baseline, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print("baseline written:", args.update_baseline)
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        json.dump(payload, open(args.json, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
    print(f"RENDER AUDIT {verdict} — {os.path.basename(args.page)} @ {args.width}x{args.height}")
    for x in findings:
        print(f"  [{x['sev']}] {x['code']}: {x['msg']}")
    for x in regressions:
        print(f"  [REG] {x['code']}: base={x['base']} cur={x['cur']}")
    if not findings and not regressions:
        print("  L1 审美不变量全过")
    return 1 if verdict == "FAIL" or (args.strict and p2) else 0


if __name__ == "__main__":
    sys.exit(main())
