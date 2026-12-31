#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/repair.py — L4 智能体修复适配器(0.73)。

L1 只说“哪里不合格”;L4 把发现翻成**字面补丁**,备份后应用,再复检:

  font-floor  → <style> 内 <12px 的 font/font-size 提到 12px
  tap-target  → 对应类加 min-height:44px(导航链接改 inline-flex)
  overflow-el → 对应标签/类加 max-width:100% + 行高 1.3
  gradient    → 含 gradient() 的 background 声明改 transparent
  shadow      → box-shadow 改 none
  radius      → >2px 的 border-radius 改 0
  img lazy    → 首图以外的 <img> 补 loading="lazy"

安全边界:只动 CSS 声明与 <img> 属性,不改文字内容;应用前写 .bak;
最多 max_rounds 轮,无新补丁即停;绝不“修到通过”式地删内容。

用法:
  python engine/repair.py page.html                       # 干跑,只给计划
  python engine/repair.py page.html --apply               # 备份→应用→复检
  python engine/repair.py page.html --width 390 --height 844 --accent "#A84632"
"""
import argparse
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

SIZE = re.compile(r"(font(?:-size)?\s*:\s*[^;{}]*?)(\d+(?:\.\d+)?)px", re.I)
RADIUS = re.compile(r"border-radius\s*:\s*([^;}]+)", re.I)


def _style_span(html):
    m = re.search(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)
    return m


def plan(html, data, width, accent):
    """从 L1 度量数据生成补丁列表;每条 {code, why, apply(html)->html}。"""
    import render_audit
    findings = render_audit.audit(data, width, accent)
    codes = {f["code"] for f in findings}
    patches = []

    if "font-floor" in codes:
        def fix_font(h):
            m = _style_span(h)
            if not m:
                return h
            css = m.group(1)

            def sub(mm):
                v = float(mm.group(2))
                return mm.group(1) + ("12px" if v < 12 else mm.group(2) + "px")
            return h[:m.start(1)] + SIZE.sub(sub, css) + h[m.end(1):]
        patches.append({"code": "font-floor", "why": "字号地板 <12px", "apply": fix_font})

    if "tap-target" in codes:
        taps = [t for t in data.get("taps") or [] if t.get("h", 99) < 44]
        sels = []
        for t in taps:
            cls = (t.get("cls") or "").split()
            name = "." + cls[0] if cls else ""
            if not name and t.get("tag") == "A":
                name = "nav a"
            if name and name not in sels:
                sels.append(name)

        def fix_tap(h):
            m = _style_span(h)
            if not m or not sels:
                return h
            rules = "\n/* L4: 触控目标 */\n" + "\n".join(
                f"{s}{{min-height:44px;display:inline-flex;align-items:center;}}" for s in sels)
            return h[:m.end(1)] + rules + h[m.end(1):]
        patches.append({"code": "tap-target", "why": f"触控目标 <44px ×{len(taps)}", "apply": fix_tap})

    if "overflow-el" in codes:
        overs = data.get("overflow") or []
        sels = []
        for o in overs:
            cls = (o.get("cls") or "").split()
            sel = o.get("tag", "").lower() + ("." + cls[0] if cls else "")
            if sel and sel not in sels:
                sels.append(sel)

        def fix_over(h):
            m = _style_span(h)
            if not m or not sels:
                return h
            rules = "\n/* L4: 溢出 */\n" + "\n".join(
                f"{s}{{max-width:100%;line-height:1.3;}}" for s in sels)
            return h[:m.end(1)] + rules + h[m.end(1):]
        patches.append({"code": "overflow-el", "why": "内容溢出 ×%d" % len(overs), "apply": fix_over})

    if "gradient" in codes:
        def fix_grad(h):
            m = _style_span(h)
            if not m:
                return h
            css = re.sub(r"background(?:-image)?\s*:[^;{}]*gradient\([^)]*\)[^;{}]*",
                         "background:transparent", m.group(1), flags=re.I)
            return h[:m.start(1)] + css + h[m.end(1):]
        patches.append({"code": "gradient", "why": "禁渐变", "apply": fix_grad})

    if "shadow" in codes:
        def fix_shadow(h):
            m = _style_span(h)
            if not m:
                return h
            css = re.sub(r"box-shadow\s*:[^;}]*", "box-shadow:none", m.group(1), flags=re.I)
            return h[:m.start(1)] + css + h[m.end(1):]
        patches.append({"code": "shadow", "why": "禁阴影", "apply": fix_shadow})

    if "radius" in codes:
        def fix_radius(h):
            m = _style_span(h)
            if not m:
                return h
            css = RADIUS.sub(lambda mm: "border-radius:0" if _over2(mm.group(1)) else mm.group(0),
                             m.group(1))
            return h[:m.start(1)] + css + h[m.end(1):]
        patches.append({"code": "radius", "why": "圆角 >2px", "apply": fix_radius})

    imgs = re.findall(r"<img\b[^>]*>", html)
    if len(imgs) > 1 and any("loading=" not in t for t in imgs[1:]):
        def fix_lazy(h):
            out, first = [], True
            for tag in re.findall(r"<img\b[^>]*>", h):
                if "loading=" not in tag and not first:
                    tag = tag[:-1] + ' loading="lazy">'
                first = False
                out.append(tag)
            it = iter(out)
            return re.sub(r"<img\b[^>]*>", lambda _m: next(it), h)
        patches.append({"code": "img-lazy", "why": "首屏外图片延迟加载", "apply": fix_lazy})

    return findings, patches


def _over2(val):
    try:
        return any(float(x) > 2.05 for x in re.findall(r"[\d.]+", val.split()[0]) if x)
    except Exception:
        return False


def repair(page, apply=False, width=1440, height=900, accent=None, max_rounds=3):
    import render_audit
    html = open(page, encoding="utf-8").read()
    if accent is None:
        m = re.search(r'name="aesthete-palette" content="([^"]+)"', html)
        accent = ("#" + (m.group(1).split(",")[-1].lstrip("#"))) if m else "#A84632"
    rounds, applied = [], []
    tmp = page + ".l4tmp.html"
    for i in range(max_rounds):
        open(tmp, "w", encoding="utf-8", newline="\n").write(html)
        data = render_audit.measure(tmp, width, height, accent)
        findings, patches = plan(html, data, width, accent)
        if not patches:
            rounds.append({"round": i + 1, "findings": len(findings), "patches": 0})
            break
        new = html
        for p in patches:
            new = p["apply"](new)
        rounds.append({"round": i + 1, "findings": len(findings),
                       "patches": [p["code"] for p in patches]})
        applied += [p["code"] for p in patches]
        if new == html:
            break
        html = new
    if apply:
        shutil.copy2(page, page + ".bak")
        open(page, "w", encoding="utf-8", newline="\n").write(html)
        data = render_audit.measure(page, width, height, accent)
    else:
        open(tmp, "w", encoding="utf-8", newline="\n").write(html)
        data = render_audit.measure(tmp, width, height, accent)
    if os.path.exists(tmp):
        os.remove(tmp)
    after = render_audit.audit(data, width, accent)
    return {"page": page, "applied": applied, "rounds": rounds,
            "after": {"p1": sum(1 for f in after if f["sev"] == "P1"),
                      "p2": sum(1 for f in after if f["sev"] == "P2"),
                      "findings": [f"{f['sev']} {f['code']}: {f['msg']}" for f in after]},
            "preview": None if apply else html}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("page")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--width", type=int, default=1440)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--accent")
    a = ap.parse_args()
    r = repair(a.page, a.apply, a.width, a.height, a.accent)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
