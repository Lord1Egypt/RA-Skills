#!/usr/bin/env python3
"""资源计划：把各工序的劳动力摊到日历天，出资源直方图 + 峰值 + 均衡建议。

为什么单独做：CPM 只算时间，不看"同一天要多少人在现场"。计划算出来合理，
到现场发现第 120 天要 380 人、第 130 天只要 90 人，这就是资源高峰——
塔吊、宿舍、食堂、安全通道全按高峰配，成本就压在峰值上。

三件事：
    1. 逐日汇总：按工序工期把人数摊到每一天（关键工作单独一色，便于看"峰值是不是关键工作撑起来的"）；
    2. 峰值识别：给出峰值、峰值日、峰值持续天数、日均、不均衡系数（峰值/日均）；
    3. 均衡建议：对非关键工作，用它的总时差平移，看能否削峰。只给建议，不改计划——
       平移会影响班组进场顺序、材料到场，必须人来定。

用法：
    python3 resource_plan.py 项目配置.json -o 资源图.svg --xlsx 资源计划.xlsx
    python3 resource_plan.py 配置.json --res 资源覆盖.json -o 资源图.svg
    python3 resource_plan.py --plan plan.json -o 资源图.svg --balance

资源覆盖文件（可选，改个别工序的人数，不必动模板）：
    {"1#楼 主体结构 1层": 45, "地下室结构": {"crew": 120, "trade": "钢筋/木工/砼工"}}
"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402
import plan_io  # noqa: E402

try:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")

C_KEY = "#C00000"
C_NORM = "#4472C4"
C_AXIS = "#7F7F7F"
C_GRID = "#E6EAF0"
C_PEAK = "#D9480F"
C_MEAN = "#2E9E4F"
HDR = "DCE6F1"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))


# ---------------------------------------------------------------- 读人
def crew_of(t):
    """把 crew 字段解析成人数。认不出返回 None——不拿默认值凑数。"""
    v = t.get("crew")
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v) if v > 0 else None
    m = re.search(r"(\d+(?:\.\d+)?)", str(v))
    if not m:
        return None
    f = float(m.group(1))
    return f if f > 0 else None


def load_res(path):
    """资源覆盖：{名称: 人数 | {crew, trade}}"""
    if not path:
        return {}
    doc = json.load(open(path, encoding="utf-8"))
    out = {}
    for k, v in doc.items():
        if isinstance(v, dict):
            out[k] = (crew_of(dict(crew=v.get("crew"), )), v.get("trade") or "")
        else:
            out[k] = (crew_of({"crew": v}), "")
    return out


def norm(s):
    return re.sub(r"[\s\u3000（）()、，,]+", "", str(s or ""))


def match_override(name, over):
    nn = norm(name)
    if not nn:
        return None
    for k, v in over.items():
        kn = norm(k)
        if kn == nn or (len(kn) >= 4 and (kn in nn or nn in kn)):
            return v
    return None


# ---------------------------------------------------------------- 摊到日历天
def spread(tasks, start, ndays, over):
    """返回 (daily_key, daily_all, rows)，daily_* 是长度 ndays 的列表。"""
    daily_all = [0.0] * ndays
    daily_key = [0.0] * ndays
    rows = []
    for t in tasks:
        c = crew_of(t)
        trade = ""
        hit = match_override(t["name"], over)
        if hit:
            c = hit[0] if hit[0] else c
            trade = hit[1]
        t["_crew"] = c
        t["_trade"] = trade
        s = int(round(float(t["es"])))
        e = int(round(float(t["ef"])))
        dur = max(e - s, 1)
        if not c:
            rows.append(dict(t=t, crew=None, trade="", s=s, e=e, mandays=None))
            continue
        for d in range(max(0, s), min(ndays, e)):
            daily_all[d] += c
            if t.get("critical"):
                daily_key[d] += c
        rows.append(dict(t=t, crew=c, trade=trade, s=s, e=e, mandays=c * dur))
    return daily_key, daily_all, rows


# ---------------------------------------------------------------- 均衡建议
def balance(tasks, rows, daily_all, daily_key, ndays, limit=8):
    """用非关键工作的总时差平移削峰。返回建议列表（不落地改计划）。"""
    if not daily_all or max(daily_all) <= 0:
        return [], 0.0, -1
    peak = max(daily_all)
    pd = daily_all.index(peak)
    sugg = []
    for r in rows:
        t = r["t"]
        if not r["crew"] or t.get("critical"):
            continue
        tf = float(t.get("tf") or 0)
        if tf < 1:
            continue
        # 只在"峰值日有投入"的工作里找候选，否则平移也削不到峰
        if not (r["s"] <= pd < r["e"]):
            continue
        best = None
        for k in range(1, int(min(tf, 45)) + 1):
            newmax = 0.0
            nd_at = -1
            for d in range(ndays):
                v = daily_all[d]
                if r["s"] <= d < r["e"]:
                    v -= r["crew"]
                d2 = d - k
                if r["s"] <= d2 < r["e"]:
                    v += r["crew"]
                if v > newmax:
                    newmax, nd_at = v, d
            if newmax < peak - 0.5 and (best is None or newmax < best[1]):
                best = (k, newmax, nd_at)
        if best:
            sugg.append(dict(name=t["name"], crew=r["crew"], tf=tf, k=best[0],
                             new_peak=best[1], cut=peak - best[1], at=best[2]))
    sugg.sort(key=lambda x: (-x["cut"], x["k"]))
    return sugg[:limit], peak, pd


# ---------------------------------------------------------------- SVG
def render_svg(daily_all, daily_key, start, ndays, peak, pd, stat, cfg, sugg):
    W, H = 1600, 420
    ML, MR, MT, MB = 62, 28, 54, 58
    pw, ph = W - ML - MR, H - MT - MB
    ymax = max(peak * 1.18, 10)
    ppd = pw / max(ndays, 1)

    def X(d):
        return ML + d * ppd

    def Y(v):
        return MT + ph - (v / ymax) * ph

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         'font-family="PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>']
    proj = cfg.get("project") or ""
    o.append(f'<text x="{ML}" y="26" font-size="15" font-weight="700" fill="#111">{esc(proj)}　劳动力资源直方图</text>')
    o.append(f'<text x="{ML}" y="44" font-size="10.5" fill="#666">峰值 {peak:.0f} 人（{start + timedelta(days=pd)}）'
             f'　日均 {stat["mean"]:.0f} 人　不均衡系数 {stat["ratio"]:.2f}'
             f'　关键工作占峰值 {stat["key_share"]:.0%}</text>')

    # 横向网格 + 人数刻度
    stepv = max(10, int(round(ymax / 6 / 10.0) * 10))
    v = 0
    while v <= ymax:
        y = Y(v)
        o.append(f'<line x1="{ML}" y1="{y:.1f}" x2="{ML + pw}" y2="{y:.1f}" stroke="{C_GRID}" stroke-width="0.7"/>')
        o.append(f'<text x="{ML - 8}" y="{y + 3.4:.1f}" font-size="9" fill="{C_AXIS}" text-anchor="end">{v:.0f}</text>')
        v += stepv

    # 柱：非关键在下（蓝），关键在上（红）堆叠
    for d in range(ndays):
        a, k = daily_all[d], daily_key[d]
        if a <= 0:
            continue
        x = X(d)
        w = max(ppd - 0.35, 0.5)
        yn = Y(a - k)
        o.append(f'<rect x="{x:.2f}" y="{yn:.2f}" width="{w:.2f}" height="{max(Y(0) - yn, 0):.2f}" fill="{C_NORM}" opacity="0.82"/>')
        if k > 0:
            yk = Y(a)
            o.append(f'<rect x="{x:.2f}" y="{yk:.2f}" width="{w:.2f}" height="{max(yn - yk, 0):.2f}" fill="{C_KEY}" opacity="0.88"/>')

    # 峰值线 / 均值线
    o.append(f'<line x1="{ML}" y1="{Y(peak):.1f}" x2="{ML + pw}" y2="{Y(peak):.1f}" '
             f'stroke="{C_PEAK}" stroke-width="1.2" stroke-dasharray="6,3"/>')
    o.append(f'<text x="{ML + pw - 2}" y="{Y(peak) - 4:.1f}" font-size="9.5" fill="{C_PEAK}" text-anchor="end">'
             f'峰值 {peak:.0f} 人</text>')
    o.append(f'<line x1="{ML}" y1="{Y(stat["mean"]):.1f}" x2="{ML + pw}" y2="{Y(stat["mean"]):.1f}" '
             f'stroke="{C_MEAN}" stroke-width="1.1" stroke-dasharray="3,3"/>')
    o.append(f'<text x="{ML + 4}" y="{Y(stat["mean"]) - 4:.1f}" font-size="9.5" fill="{C_MEAN}">'
             f'日均 {stat["mean"]:.0f} 人</text>')

    # 底轴：按月
    o.append(f'<line x1="{ML}" y1="{MT + ph}" x2="{ML + pw}" y2="{MT + ph}" stroke="{C_AXIS}" stroke-width="0.9"/>')
    d = date(start.year, start.month, 1)
    while d <= start + timedelta(days=ndays - 1):
        if d >= start:
            x = X((d - start).days)
            o.append(f'<line x1="{x:.1f}" y1="{MT + ph}" x2="{x:.1f}" y2="{MT + ph + 4}" stroke="{C_AXIS}" stroke-width="0.8"/>')
            lab = f"{d.year}-{d.month:02d}" if (d.month == 1 or d == date(start.year, start.month, 1)) else f"{d.month}月"
            o.append(f'<text x="{x:.1f}" y="{MT + ph + 16}" font-size="8.6" fill="{C_AXIS}" text-anchor="middle">{lab}</text>')
        d = (d.replace(day=28) + timedelta(days=5)).replace(day=1)

    # 峰值窗口高亮（峰值前后各 3 天）
    x0, x1 = X(max(0, pd - 3)), X(min(ndays, pd + 4))
    o.append(f'<rect x="{x0:.1f}" y="{MT}" width="{max(x1 - x0, 1):.1f}" height="{ph}" fill="{C_PEAK}" opacity="0.06"/>')

    # 图例
    ly = H - 16
    o.append(f'<rect x="{ML}" y="{ly - 8}" width="12" height="9" fill="{C_KEY}" opacity="0.88"/>')
    o.append(f'<text x="{ML + 17}" y="{ly}" font-size="9" fill="#444">关键工作投入</text>')
    o.append(f'<rect x="{ML + 108}" y="{ly - 8}" width="12" height="9" fill="{C_NORM}" opacity="0.82"/>')
    o.append(f'<text x="{ML + 125}" y="{ly}" font-size="9" fill="#444">非关键工作投入</text>')
    note = ("已给出 %d 条削峰建议，见 xlsx「均衡建议」页（只给建议，不自动改计划）" % len(sugg)) if sugg \
        else "未给出削峰建议：无带总时差的非关键工作落在峰值区"
    o.append(f'<text x="{ML + 250}" y="{ly}" font-size="9" fill="#666">{esc(note)}</text>')
    o.append('</svg>')
    return "\n".join(o)


# ---------------------------------------------------------------- xlsx
def write_xlsx(rows, daily_all, daily_key, start, ndays, peak, pd, stat, sugg, path, cfg):
    wb = Workbook()
    ws = wb.active
    ws.title = "日投入"
    ws.sheet_view.showGridLines = False
    ws.cell(1, 1, "%s　劳动力日投入" % (cfg.get("project") or ""))
    ws.cell(1, 1).font = Font(name="微软雅黑", size=13, bold=True)
    ws.merge_cells("A1:E1")
    heads = ["日期", "总人数", "关键工作人数", "非关键人数", "备注"]
    for i, h in enumerate(heads, 1):
        c = ws.cell(3, i, h)
        c.font = Font(name="微软雅黑", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor=HDR)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = Border(*[Side(style="thin", color="9DB2C6")] * 4)
        ws.column_dimensions[get_column_letter(i)].width = [12, 9, 13, 11, 30][i - 1]
    thin = Side(style="thin", color="D9D9D9")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    r = 4
    for d in range(ndays):
        if daily_all[d] <= 0 and not (pd - 5 <= d <= pd + 5):
            continue
        vals = [(start + timedelta(days=d)).isoformat(), round(daily_all[d], 1),
                round(daily_key[d], 1), round(daily_all[d] - daily_key[d], 1),
                "峰值" if d == pd else ""]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v)
            c.font = Font(name="微软雅黑", size=9)
            c.border = bd
            c.alignment = Alignment(horizontal="center" if i < 5 else "left", vertical="center")
        if d == pd:
            for i in range(1, 6):
                ws.cell(r, i).fill = PatternFill("solid", fgColor="FDE8E0")
        r += 1
    ws.freeze_panes = "A4"

    # 页2 工序资源表
    ws2 = wb.create_sheet("工序资源")
    heads2 = ["序号", "工作名称", "关键", "开始", "完成", "工期", "人数", "人日", "工种/班组", "总时差"]
    widths2 = [5, 46, 6, 11, 11, 7, 7, 9, 20, 8]
    ws2.cell(1, 1, "工序资源投入（没填人数的工序列在最后，不编）").font = Font(name="微软雅黑", size=13, bold=True)
    ws2.merge_cells("A1:J1")
    for i, (h, w) in enumerate(zip(heads2, widths2), 1):
        c = ws2.cell(3, i, h)
        c.font = Font(name="微软雅黑", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor=HDR)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(*[Side(style="thin", color="9DB2C6")] * 4)
        ws2.column_dimensions[get_column_letter(i)].width = w
    r = 4
    withc = [x for x in rows if x["crew"]]
    nocw = [x for x in rows if not x["crew"]]
    for k, x in enumerate(withc, 1):
        t = x["t"]
        vals = [k, t["name"], "★" if t.get("critical") else "",
                (start + timedelta(days=x["s"])).isoformat(),
                (start + timedelta(days=x["e"])).isoformat(),
                x["e"] - x["s"], x["crew"], round(x["mandays"], 1),
                x["trade"] or t.get("resp") or "", round(float(t.get("tf") or 0), 1)]
        for i, v in enumerate(vals, 1):
            c = ws2.cell(r, i, v)
            c.font = Font(name="微软雅黑", size=9)
            c.border = bd
            c.alignment = Alignment(horizontal="left" if i in (2, 9) else "center", vertical="center")
        r += 1
    r += 1
    ws2.cell(r, 2, "以下 %d 项工序模板里没配人数（设计要求不是漏项，是还没填）：" % len(nocw)).font = \
        Font(name="微软雅黑", size=9, bold=True, color="C00000")
    r += 1
    for x in nocw:
        ws2.cell(r, 2, x["t"]["name"]).font = Font(name="微软雅黑", size=9, color="808080")
        r += 1
    ws2.freeze_panes = "C4"

    # 页3 均衡建议
    ws3 = wb.create_sheet("均衡建议")
    ws3.cell(1, 1, "资源均衡建议（用非关键工作的总时差平移削峰；只给建议，改计划要人来定）").font = \
        Font(name="微软雅黑", size=13, bold=True)
    ws3.merge_cells("A1:G1")
    heads3 = ["序号", "建议后移的工序", "人数", "总时差", "后移天数", "削峰后峰值", "削掉人数"]
    widths3 = [5, 46, 8, 9, 10, 12, 10]
    for i, (h, w) in enumerate(zip(heads3, widths3), 1):
        c = ws3.cell(3, i, h)
        c.font = Font(name="微软雅黑", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor=HDR)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(*[Side(style="thin", color="9DB2C6")] * 4)
        ws3.column_dimensions[get_column_letter(i)].width = w
    r = 4
    if not sugg:
        ws3.cell(4, 2, "无可执行建议：带总时差的非关键工作没有落在峰值区，或全部工序都在关键线路上。"
                       "这种情况要削峰只能加资源或改方案（如错峰浇筑）。").font = Font(name="微软雅黑", size=9.5)
    for k, x in enumerate(sugg, 1):
        vals = [k, x["name"], x["crew"], round(x["tf"], 1), x["k"],
                round(x["new_peak"], 0), round(x["cut"], 0)]
        for i, v in enumerate(vals, 1):
            c = ws3.cell(r, i, v)
            c.font = Font(name="微软雅黑", size=9)
            c.border = bd
            c.alignment = Alignment(horizontal="left" if i == 2 else "center", vertical="center")
        r += 1
    r += 1
    ws3.cell(r, 2, "说明：后移的前提是该工序的班组可以晚进场、材料可以晚到场；"
                   "后移天数已限制在总时差内，不会推后总工期。逐条执行前请与分包确认。").font = \
        Font(name="微软雅黑", size=9, color="666666")

    try:
        pe.print_setup(ws, title_row=3, paper="A4", orient="landscape", margin=0.5)
        pe.print_setup(ws2, title_row=3, paper="A3", orient="landscape", margin=0.4, fit_w=1)
        pe.print_setup(ws3, title_row=3, paper="A4", orient="landscape", margin=0.5)
    except Exception:
        pass
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description="劳动力资源直方图 + 峰值 + 均衡建议")
    ap.add_argument("config", nargs="?", help="项目配置 JSON")
    ap.add_argument("--plan", help="plan.json")
    ap.add_argument("-o", "--output", default="资源图.svg")
    ap.add_argument("--xlsx", default=None)
    ap.add_argument("--res", default=None, help="资源覆盖 JSON：{工序名: 人数}")
    ap.add_argument("--template", default=None)
    ap.add_argument("--balance", action="store_true", help="算均衡建议（稍慢，最多 8 条）")
    args = ap.parse_args()
    if not args.config and not args.plan:
        ap.error("要么给项目配置 JSON，要么给 --plan plan.json")

    tasks, cfg, start, issues, tc = plan_io.load(args.config, args.plan, args.template)

    if start is None:
        sys.exit("缺 start_date，无法定位日期")
    ndays = int(max(float(t["ef"]) for t in tasks)) + 1
    over = load_res(args.res)
    daily_key, daily_all, rows = spread(tasks, start, ndays, over)

    peak = max(daily_all) if daily_all else 0
    pd = daily_all.index(peak) if peak > 0 else -1
    active = [v for v in daily_all if v > 0]
    mean = (sum(active) / len(active)) if active else 0.0
    stat = dict(mean=mean, ratio=(peak / mean if mean else 0.0),
                key_share=(daily_key[pd] / peak if peak else 0.0))

    sugg = []
    if args.balance and peak > 0:
        sugg, _, _ = balance(tasks, rows, daily_all, daily_key, ndays)

    svg = render_svg(daily_all, daily_key, start, ndays, peak, pd, stat, cfg, sugg)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)
    xp = args.xlsx or str(Path(args.output).with_suffix(".xlsx"))
    write_xlsx(rows, daily_all, daily_key, start, ndays, peak, pd, stat, sugg, xp, cfg)

    nc = sum(1 for x in rows if not x["crew"])
    print("已生成 %s" % args.output)
    print("已生成 %s" % xp)
    if peak <= 0:
        print("⚠ 一项工序都没配人数，直方图是空的。先用 --res 覆盖文件补，或改模板的 crew 字段")
    else:
        print("峰值 %.0f 人（%s）｜日均 %.0f 人｜不均衡系数 %.2f｜关键工作占峰值 %.0f%%"
              % (peak, (start + timedelta(days=pd)).isoformat(), mean, stat["ratio"],
                 stat["key_share"] * 100))
        if sugg:
            print("削峰建议 %d 条，最优：%s 后移 %d 天，峰值 %.0f→%.0f 人"
                  % (len(sugg), sugg[0]["name"], sugg[0]["k"], peak, sugg[0]["new_peak"]))
        elif args.balance:
            print("无削峰建议：峰值区没有带总时差的非关键工作（多在关键线路上）")
        else:
            print("要看削峰建议加 --balance")
    if nc:
        print("⚠ %d 项工序模板未配人数，未计入（不是 0 人，是没填）" % nc)
    for m in issues[:3]:
        print("  ⚠", m)


if __name__ == "__main__":
    import cli

    sys.exit(cli.run(main))
