#!/usr/bin/env python3
"""单代号网络图（AON / 逻辑网络图）：一框一工作，箭线只表示逻辑。

和双代号（AOA）的分工：
    双代号  箭线=工作、节点=事件，要造虚工作，画出来紧凑，是报审用的正式图；
    单代号  框=工作、箭线=逻辑，不用虚工作，班组交底和"读逻辑"更直观。

单代号的关键是**逻辑清楚**：框内写编号/名称/工期/时差，箭线上写关系类型与间隔
（FS+7 = 完成后 7 天开始；SS+3 = 开始后 3 天开始），关键线路加粗变红。

布局：按逻辑层级分列（无紧前在第 0 列，其余 = 紧前最大层 + 1），
层内按楼栋、最早开始排序。不是时标图——所以框的位置可以拖，
`--layout` 导出的坐标可以直接改，再用 `--layout-in` 读回来重画。

用法：
    python3 aon_diagram.py 项目配置.json -o 单代号图.svg
    python3 aon_diagram.py 配置.json -o 单代号图.svg --layout 坐标.json
    python3 aon_diagram.py 配置.json -o 单代号图.svg --layout-in 坐标.json
    python3 aon_diagram.py --plan plan.json -o 单代号图.svg --fold
"""

import argparse
import json
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402
import plan_io  # noqa: E402

BW, BH = 178.0, 46.0        # 工作框
GAPX, GAPY = 62.0, 16.0     # 列距/行距
ML, MR, MT, MB = 44.0, 120.0, 96.0, 96.0

C_KEY = "#C00000"
C_WORK = "#1F4E79"
C_LINE = "#5A6474"
C_BG = "#F4F7FB"
C_S = "#7F7F7F"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


def _name_w(s, fs):
    w = 0.0
    for ch in str(s):
        w += fs if ord(ch) > 127 else fs * 0.55
    return w


def _clip(s, maxw, fs):
    if _name_w(s, fs) <= maxw:
        return s
    out = ""
    for ch in str(s):
        if _name_w(out + ch + "…", fs) > maxw:
            return out + "…"
        out += ch
    return out


def _levels(tasks):
    """逻辑层级：无紧前在第 0 列。松弛迭代，环也能收敛（不收敛就按最后一次结果画）。"""
    lv = {t["id"]: 0 for t in tasks}
    for _ in range(len(tasks) + 2):
        changed = False
        for t in tasks:
            v = 0
            for p in t["preds"]:
                if p[0] in lv:
                    v = max(v, lv[p[0]] + 1)
            if v != lv[t["id"]]:
                lv[t["id"]] = v
                changed = True
        if not changed:
            break
    return lv


def layout(tasks, cfg):
    """返回 {id: [x, y]}，以及列数、最大行数。"""
    lv = _levels(tasks)
    cols = {}
    for t in tasks:
        cols.setdefault(lv[t["id"]], []).append(t)
    ncol = max(cols) + 1 if cols else 1
    for c in cols:
        cols[c].sort(key=lambda t: (str(t.get("building") or ""), float(t["es"]), -float(t["dur"])))
    maxrow = max((len(v) for v in cols.values()), default=1)

    pos = {}
    for c, items in cols.items():
        off = (maxrow - len(items)) * (BH + GAPY) / 2.0   # 矮列居中，图面不偏
        for i, t in enumerate(items):
            pos[t["id"]] = [ML + c * (BW + GAPX), MT + off + i * (BH + GAPY)]
    W = ML + ncol * (BW + GAPX) - GAPX + MR
    H = MT + maxrow * (BH + GAPY) - GAPY + MB
    return pos, ncol, maxrow, max(W, 800.0), max(H, 420.0)


def render(tasks, pos, W, H, cfg, start, title="单代号网络图（逻辑网络图）",
           show_tf=True, note=""):
    by = {t["id"]: t for t in tasks}
    succ = {t["id"]: [] for t in tasks}
    for t in tasks:
        for pid, typ, lag in t["preds"]:
            if pid in succ:
                succ[pid].append((t["id"], typ, lag))

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
         f'width="{W:.0f}" height="{H:.0f}" '
         'font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif">',
         f'<rect width="{W:.0f}" height="{H:.0f}" fill="#FFFFFF"/>',
         f'<text x="{ML}" y="34" font-size="15.5" font-weight="700" fill="#111">{esc(cfg.get("project") or "")}</text>',
         f'<text x="{ML}" y="56" font-size="12.5" font-weight="700" fill="#111">{esc(title)}</text>',
         f'<text x="{ML}" y="76" font-size="9.5" fill="#666">工作 {len(tasks)} 项　'
         f'关键工作 {sum(1 for t in tasks if t.get("critical"))} 项　'
         f'逻辑关系 {sum(len(v) for v in succ.values())} 条　'
         f'{esc(note)}</text>']

    # ---------------- 虚拟起点/终点（单代号图要求唯一始点/终点）
    start_ids = [t["id"] for t in tasks if not [p for p in t["preds"] if p[0] in pos]]
    end_ids = [t["id"] for t in tasks if not succ[t["id"]]]
    ys = [pos[t][1] for t in pos]
    y_mid = (min(ys) + max(ys) + BH) / 2.0
    sx = ML - 26.0
    ex = W - MR + 34.0

    def arrow(x1, y1, x2, y2, col, sw, dash=None, head=4.4, a="", b=""):
        xm = x1 + max((x2 - x1) / 2.0, 12.0)
        d = f"M{x1:.1f} {y1:.1f} H{xm:.1f} V{y2:.1f} H{x2 - head:.1f}"
        da = f' stroke-dasharray="{dash}"' if dash else ""
        tag = f' class="rel" data-a="{esc(a)}" data-b="{esc(b)}"'
        return (f'<path{tag} d="{d}" fill="none" stroke="{col}" stroke-width="{sw}"{da} stroke-linejoin="round"/>'
                f'<path{tag} data-head="1" d="M{x2:.1f} {y2:.1f} L{x2 - head:.1f} {y2 - 3.2:.1f} '
                f'L{x2 - head:.1f} {y2 + 3.2:.1f} Z" fill="{col}"/>')

    if start_ids:
        o.append(f'<circle class="hub" data-hub="S" cx="{sx}" cy="{y_mid:.1f}" r="12" fill="#FFFFFF" stroke="{C_S}" stroke-width="1.2"/>')
        o.append(f'<text x="{sx}" y="{y_mid + 3.6:.1f}" font-size="9" fill="{C_S}" text-anchor="middle">S</text>')
        for tid in start_ids:
            x, y = pos[tid]
            o.append(arrow(sx + 12, y_mid, x, y + BH / 2.0, C_LINE, 0.9, a="S", b=tid))

    # ---------------- 逻辑箭线（先画线，框压在上面）
    for t in tasks:
        for sid, typ, lag in t["preds"]:
            if sid not in pos:
                continue
            s = by[sid]
            x1, y1 = pos[sid]
            x2, y2 = pos[t["id"]]
            key = bool(s.get("critical") and t.get("critical")
                       and abs(float(t["es"]) - (float(s["ef"]) + lag)) < 0.6
                       and typ == "FS")
            col = C_KEY if key else C_LINE
            sw = 1.9 if key else 0.95
            o.append(arrow(x1 + BW, y1 + BH / 2.0, x2, y2 + BH / 2.0, col, sw, a=sid, b=t["id"]))
            if typ != "FS" or abs(lag) > 0.01:
                lab = typ + (("%+d" % lag) if abs(lag) > 0.01 else "")
                lx = x1 + BW + max((x2 - x1 - BW) / 2.0, 12.0)
                ly = (y1 + y2) / 2.0 + BH / 2.0
                tw = _name_w(lab, 8) + 8
                o.append(f'<rect x="{lx - tw / 2:.1f}" y="{ly - 11:.1f}" width="{tw:.1f}" height="12.5" '
                         f'rx="2" fill="#FFFFFF" stroke="{col}" stroke-width="0.6" opacity="0.95"/>')
                o.append(f'<text x="{lx:.1f}" y="{ly - 2:.1f}" font-size="8" fill="{col}" '
                         f'text-anchor="middle">{esc(lab)}</text>')

    if end_ids:
        o.append(f'<circle class="hub" data-hub="E" cx="{ex:.1f}" cy="{y_mid:.1f}" r="12" fill="#FFFFFF" stroke="{C_S}" stroke-width="1.2"/>')
        o.append(f'<text x="{ex:.1f}" y="{y_mid + 3.6:.1f}" font-size="9" fill="{C_S}" text-anchor="middle">E</text>')
        for tid in end_ids:
            x, y = pos[tid]
            o.append(arrow(x + BW, y + BH / 2.0, ex - 12, y_mid, C_LINE, 0.9, a=tid, b="E"))

    # ---------------- 工作框
    for t in tasks:
        x, y = pos[t["id"]]
        crit = bool(t.get("critical"))
        o.append(f'<g class="nd" data-id="{esc(t["id"])}" transform="translate({x:.1f},{y:.1f})">')
        o.append(f'<rect x="0" y="0" width="{BW}" height="{BH}" rx="3" '
                 f'fill="{C_BG if not crit else "#FFF5F5"}" stroke="{C_KEY if crit else "#8C99AB"}" '
                 f'stroke-width="{1.6 if crit else 1.0}"/>')
        o.append(f'<line x1="30" y1="0" x2="30" y2="{BH}" '
                 f'stroke="{C_KEY if crit else "#8C99AB"}" stroke-width="0.8"/>')
        lv = int(t.get("level") or 0)
        mark = "◆" if lv == 1 else ("◇" if lv == 2 else "")
        o.append(f'<text x="15" y="{BH / 2 + 3.6:.1f}" font-size="9" '
                 f'fill="{C_KEY if crit else "#666"}" text-anchor="middle">{esc(str(t["id"])[:4])}</text>')
        nm = _clip(mark + str(t["name"]), BW - 40, 9.2)
        o.append(f'<text x="36" y="18" font-size="9.2" '
                 f'fill="{C_KEY if crit else C_WORK}" font-weight="{600 if crit else 400}">{esc(nm)}</text>')
        sub = "工期 %gd" % round(float(t["dur"]))
        if show_tf:
            tf = float(t.get("tf") or 0)
            sub += "　TF%g" % round(tf)
        if start and t.get("_s"):
            sub += "　%s" % t["_s"].strftime("%m-%d")
        o.append(f'<text x="36" y="34" font-size="7.9" fill="#7A828E">{esc(sub)}</text>')
        o.append("</g>")

    # ---------------- 图例 + 图签
    ly = H - 46
    o.append(f'<line x1="{ML}" y1="{ly}" x2="{ML + 30}" y2="{ly}" stroke="{C_KEY}" stroke-width="1.9"/>')
    o.append(f'<text x="{ML + 36}" y="{ly + 3.4:.1f}" font-size="8.6" fill="#555">关键线路（TF=0）</text>')
    o.append(f'<line x1="{ML + 160}" y1="{ly}" x2="{ML + 190}" y2="{ly}" stroke="{C_LINE}" stroke-width="0.95"/>')
    o.append(f'<text x="{ML + 196}" y="{ly + 3.4:.1f}" font-size="8.6" fill="#555">非关键逻辑关系</text>')
    o.append(f'<text x="{ML + 320}" y="{ly + 3.4:.1f}" font-size="8.6" fill="#555">'
             'FS=完成后开始　SS=同时开始　FF=同时完成　+7=间隔 7 天　S/E=虚拟起点/终点</text>')

    bw, bh = 320, 56
    bx, by_ = W - MR - bw + 30, H - bh - 18
    o.append(f'<rect x="{bx:.1f}" y="{by_:.1f}" width="{bw}" height="{bh}" fill="none" stroke="#8A8A8A" stroke-width="0.85"/>')
    o.append(f'<line x1="{bx:.1f}" y1="{by_ + 28:.1f}" x2="{bx + bw:.1f}" y2="{by_ + 28:.1f}" stroke="#8A8A8A" stroke-width="0.6"/>')
    o.append(f'<line x1="{bx + 160:.1f}" y1="{by_:.1f}" x2="{bx + 160:.1f}" y2="{by_ + bh:.1f}" stroke="#8A8A8A" stroke-width="0.6"/>')
    who = cfg.get("resp") or {}
    o.append(f'<text x="{bx + 6:.1f}" y="{by_ + 18:.1f}" font-size="7.6" fill="#333">编制：{esc(who.get("项目经理") or "【待填】")}</text>')
    o.append(f'<text x="{bx + 166:.1f}" y="{by_ + 18:.1f}" font-size="7.6" fill="#333">审核：{esc(who.get("项目总工程师") or "【待填】")}</text>')
    o.append(f'<text x="{bx + 6:.1f}" y="{by_ + 44:.1f}" font-size="7.6" fill="#333">图号：SCH-NET-03（单代号）</text>')
    o.append(f'<text x="{bx + 166:.1f}" y="{by_ + 44:.1f}" font-size="7.6" fill="#333">幅面：按图幅自适应</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser(description="单代号网络图（AON）")
    ap.add_argument("config", nargs="?")
    ap.add_argument("--plan")
    ap.add_argument("-o", "--output", default="单代号图.svg")
    ap.add_argument("--template", default=None)
    ap.add_argument("--fold", action="store_true", help="折叠到楼栋/分部粒度（大计划必用）")
    ap.add_argument("--no-tf", action="store_true", help="框内不写总时差")
    ap.add_argument("--layout", default=None, help="导出各框坐标 JSON（可手改后再 --layout-in 读回）")
    ap.add_argument("--layout-in", default=None, help="读回改过的坐标")
    ap.add_argument("--html", default=None, help="另存一个可拖拽的 HTML，拖完导出坐标")
    args = ap.parse_args()
    if not args.config and not args.plan:
        ap.error("要么给项目配置 JSON，要么给 --plan plan.json")

    tasks, cfg, start, issues, tc = plan_io.load(args.config, args.plan, args.template)
    if args.fold:
        before = len(tasks)
        tasks = pe.fold_tasks(tasks)
        if len(tasks) == before and before > 40:
            # 外部 plan.json 的任务 id 不带 "@F楼层" 标记，折不动。
            # 静默出一张和原图一样大的图，用户会以为 --fold 坏了。
            issues.append("--fold 未生效：任务没有楼层标记（id 里缺 @F），"
                          "按原 %d 项出图；要折叠请先用 plan_engine 出计划" % before)
    tasks = plan_io.order_rows(tasks, cfg)
    if start:
        for t in tasks:
            t["_s"] = start + timedelta(days=int(t["es"]))

    pos, ncol, maxrow, W, H = layout(tasks, cfg)
    if args.layout_in:
        ext = json.load(open(args.layout_in, encoding="utf-8"))
        for tid, xy in (ext.get("pos") or {}).items():
            if tid in pos:
                pos[tid] = [float(xy[0]), float(xy[1])]
        # 读回坐标后按实际范围重算图幅，避免拖出画布外被裁掉
        W = max([p[0] for p in pos.values()] + [800]) + BW + MR - 30
        H = max([p[1] for p in pos.values()] + [400]) + BH + MB - 30

    note = "布局：按逻辑层级分列" + ("（已折叠）" if args.fold else "")
    svg = render(tasks, pos, W, H, cfg, start, show_tf=not args.no_tf, note=note)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)

    if args.layout:
        json.dump({"bw": BW, "bh": BH, "pos": pos,
                   "_说明": "改各框左上角坐标后，用 --layout-in 本文件重画；x 越小越靠左"},
                  open(args.layout, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if args.html:
        from aon_edit import build_html
        open(args.html, "w", encoding="utf-8").write(
            build_html(tasks, pos, cfg, BW, BH, args.output))

    print("已生成 %s（%d 项工作、%d 列 × 最多 %d 行、%d×%dpx）"
          % (args.output, len(tasks), ncol, maxrow, W, H))
    if len(tasks) > 80:
        print("  ⚠ %d 项工作铺成单代号图会很大，改用 --fold 折叠到楼栋/分部粒度" % len(tasks))
    if W > 1680:
        print("  ⚠ 图宽 %dpx 超过 A3 横向（1680px）：按 A2/A1 出图，或 --fold 再折一层"
              % int(W))
    if args.layout:
        print("已生成 %s（可手改坐标后 --layout-in 读回）" % args.layout)
    if args.html:
        print("已生成 %s（浏览器打开可拖动，拖完复制坐标喂 --layout-in）" % args.html)
    for m in issues[:3]:
        print("  ⚠", m)


if __name__ == "__main__":
    import cli

    sys.exit(cli.run(main))
