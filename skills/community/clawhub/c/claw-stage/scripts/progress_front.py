#!/usr/bin/env python3
"""前锋线：把实际进展画到双代号时标网络图上，做检查日进度对比。

标准画法（JGJ/T 121、公司计划管控指引一致）：
    1. 在检查日位置拉一条竖参考线（虚线）；
    2. 每项工作的实际进度点画在"计划开始 + 完成率 × 工期"处，不是画在检查日上；
    3. 各点按行序连成折线——点落在竖线左侧＝滞后，右侧＝超前；
    4. 计划尚未开始的工作不连（连了会把前锋线拽到图外，是常见错误）；
    5. 应开工而未开工的，点落在计划开始处，单独标"未开工"。

用法：
    python3 progress_front.py 项目配置.json --check 2026-11-30 -o 前锋线.svg
    python3 progress_front.py 配置.json --check 2026-11-30 --actual 实际进展.xlsx \\
            -o 前锋线.svg --xlsx 前锋线台账.xlsx
    python3 progress_front.py --plan plan.json --check 2026-11-30 \\
            --pct "主体结构1F=0.6" --pct "筏板基础=1" -o 前锋线.svg

数据来源三选一（可叠加，后者覆盖前者）：
    --actual   xlsx/csv/json，列名含"任务/名称/部位"与"完成率/进度/实际完成日期"
    --pct      "工作名称=0.65"，可重复；按名称模糊匹配，匹配不上会列出来，不硬塞
    --done     "工作名称=2026-11-20"，指定实际完成日期
"""

import argparse
import csv
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_engine as pe  # noqa: E402
import plan_io  # noqa: E402

try:
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit("需要 openpyxl：pip install openpyxl")

HDR_NAME = ("任务名称", "工作名称", "名称", "工序", "部位", "分项", "施工内容", "计划内容")
HDR_PCT = ("完成率", "完成比例", "进度", "完成百分比", "实际进度", "形象进度")
HDR_END = ("实际完成", "完成日期", "实际完成日期", "完成时间", "实际结束")

C_KEY = "C00000"
C_WARN = "ED7D31"
C_OK = "2E9E4F"
C_HEAD = "DCE6F1"


# ---------------------------------------------------------------- 读实际进展
def norm(s):
    """名称归一化：去空白、全角括号转半角、去标点。只用于匹配，不改原值。"""
    s = str(s or "").strip()
    s = s.replace("（", "(").replace("）", ")").replace("～", "~").replace("—", "-")
    s = re.sub(r"[\s\u3000]+", "", s)
    return s


def to_pct(v):
    """把各种写法转成 0-1 的完成率；认不出返回 None（不猜）。"""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f / 100.0 if f > 1.0001 else f
    s = str(v).strip().replace("％", "%")
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s)
    if m:
        return float(m.group(1)) / 100.0
    m = re.search(r"(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", s)
    if m and float(m.group(2)) > 0:
        return float(m.group(1)) / float(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if m:
        f = float(m.group(1))
        return f / 100.0 if f > 1.0001 else f
    return None


def to_date(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):
        n = int(v)
        if 20000 <= n <= 80000:
            return date(1899, 12, 30) + timedelta(days=n)
        return None
    s = str(v).strip()
    m = re.search(r"(20\d{2})\D{1,3}(\d{1,2})\D{1,3}(\d{1,2})", s)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    return None


def _col_of(header, keys):
    for i, h in enumerate(header):
        hn = norm(h)
        if any(k in hn for k in keys):
            return i
    return None


def read_actual(path):
    """返回 [{name, pct, end, src}]，以及读取过程中的问题列表。"""
    out, issues = [], []
    p = Path(path)
    if not p.exists():
        return out, ["实际进展文件不存在：%s" % path]
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        wb = load_workbook(p, data_only=True)
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                continue
            hi = None
            for i, r in enumerate(rows[:12]):
                if _col_of(r, HDR_NAME) is not None and (
                    _col_of(r, HDR_PCT) is not None or _col_of(r, HDR_END) is not None
                ):
                    hi = i
                    break
            if hi is None:
                issues.append("%s!%s 没找到「名称＋完成率/完成日期」表头，跳过" % (p.name, ws.title))
                continue
            header = rows[hi]
            ci, cp, ce = _col_of(header, HDR_NAME), _col_of(header, HDR_PCT), _col_of(header, HDR_END)
            for r in rows[hi + 1:]:
                nm = r[ci] if ci is not None and ci < len(r) else None
                if not nm or not str(nm).strip():
                    continue
                pct = to_pct(r[cp]) if cp is not None and cp < len(r) else None
                end = to_date(r[ce]) if ce is not None and ce < len(r) else None
                if pct is None and end is not None:
                    pct = 1.0
                if pct is None:
                    continue
                out.append(dict(name=str(nm).strip(), pct=pct, end=end,
                                src="%s!%s" % (ws.title, "行%d" % (hi + 2 + len(out)))))
    elif p.suffix.lower() == ".csv":
        with open(p, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.reader(f))
        hi = None
        for i, r in enumerate(rows[:12]):
            if _col_of(r, HDR_NAME) is not None:
                hi = i
                break
        if hi is None:
            return out, ["%s 首 12 行没找到名称列" % p.name]
        header = rows[hi]
        ci, cp, ce = _col_of(header, HDR_NAME), _col_of(header, HDR_PCT), _col_of(header, HDR_END)
        for r in rows[hi + 1:]:
            nm = r[ci] if ci is not None and ci < len(r) else None
            if not nm or not str(nm).strip():
                continue
            pct = to_pct(r[cp]) if cp is not None and cp < len(r) else None
            end = to_date(r[ce]) if ce is not None and ce < len(r) else None
            if pct is None and end is not None:
                pct = 1.0
            if pct is None:
                continue
            out.append(dict(name=str(nm).strip(), pct=pct, end=end, src=p.name))
    elif p.suffix.lower() == ".json":
        doc = json.load(open(p, encoding="utf-8"))
        rows = doc if isinstance(doc, list) else (doc.get("tasks") or doc.get("rows") or [])
        for r in rows:
            nm = r.get("name") or r.get("task") or ""
            if not nm:
                continue
            pct = to_pct(r.get("pct") if r.get("pct") is not None else r.get("progress"))
            end = to_date(r.get("actual_end") or r.get("end_actual"))
            if pct is None and end is not None:
                pct = 1.0
            if pct is None:
                continue
            out.append(dict(name=str(nm).strip(), pct=pct, end=end, src=p.name))
    else:
        issues.append("不支持的实际进展格式：%s（只收 xlsx/csv/json）" % p.suffix)
    return out, issues


# ---------------------------------------------------------------- 名称匹配
def _lcs(a, b):
    """最长公共子串长度——用来认"1F主体结构"与"主体结构1F"这种顺序不同的写法。"""
    if not a or not b:
        return 0
    best, prev = 0, [0] * (len(b) + 1)
    for ca in a:
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b, 1):
            if ca == cb:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def match_name(name, tasks, used):
    """精确 → 去空格包含 → LCS 唯一。认不出返回 None，不猜。"""
    nn = norm(name)
    pool = [(t, norm(t["name"])) for t in tasks]
    for t, tn in pool:
        if tn == nn:
            return t
    for t, tn in pool:
        if t["id"] in used:
            continue
        if nn and (nn in tn or tn in nn):
            return t
    cand = [(t, _lcs(nn, tn)) for t, tn in pool if t["id"] not in used]
    cand = [(t, s) for t, s in cand if s >= max(4, int(len(nn) * 0.55))]
    if len(cand) == 1:
        return cand[0][0]
    if cand:
        cand.sort(key=lambda x: -x[1])
        if cand[0][1] > cand[1][1]:
            return cand[0][0]
    return None


# ---------------------------------------------------------------- 读计划（统一走 plan_io）
def load_tasks(args):
    tasks, cfg, start, issues, tc = plan_io.load(args.config, args.plan, args.template)
    return tasks, cfg, start, list(issues), dict(project=cfg.get("project") or "")


# ---------------------------------------------------------------- 前锋点计算
def front_points(tasks, check_offset, start):
    """返回 (points, rows)。rows 是台账行，含判定与建议。"""
    pts, rows = [], []
    for t in tasks:
        es, dur = float(t["es"]), float(t.get("dur") or 0)
        ef = float(t["ef"])
        rec = t.setdefault("_front", {})
        pct = rec.get("pct")
        if pct is None:
            if es <= check_offset < es + dur:
                state = "缺实际进度"
            elif es + dur <= check_offset:
                state = "缺实际进度（应已完成）"
            else:
                state = "未开工（计划未到）"
            rows.append(dict(t=t, pct=None, state=state, lag=None, x_off=None,
                             advice="补报完成率后重出图，否则这条链路的前锋线是断的"))
            continue

        if pct >= 0.999:
            # 已完成的滞后要拿"实际完成日 vs 计划完成日"比，
            # 不能用"检查日 − 计划完成日"——那样早完工的任务会被算成滞后几十天，
            # 是前锋线最常见的误读。
            ae = rec.get("actual_end")
            if ae:
                # es/ef 都是 0 基偏移（start + es = 开始日，start + ef = 完成日），
                # 所以这里也用 0 基，不能 +1，否则每条完成的工作都凭空多滞后一天。
                x_off = float((ae - start).days)
                lag = x_off - ef
                state = "已完成"
            else:
                x_off = ef
                lag = None
                state = "已完成（完成日未报）"
        elif pct > 0.0005:
            state = "进行中"
            x_off = es + dur * pct
            lag = check_offset - x_off
        else:
            if es <= check_offset:
                state = "应开工未开工"
                x_off = es
                lag = check_offset - es
            else:
                state = "未开工（计划未到）"
                x_off = None
                lag = None

        if state == "未开工（计划未到）":
            rows.append(dict(t=t, pct=pct, state=state, lag=None, x_off=None,
                             advice="—"))
            continue

        tf = float(t.get("tf") or 0)
        crit = bool(t.get("critical"))
        if lag is None:
            advice = "已完成但未报实际完成日期，无法判提前/滞后，补报后重出"
        elif lag <= 0.5:
            advice = "超前 / 按计划"
        elif crit:
            advice = "关键工作滞后 %.0f 天，直接吃总工期，立即加资源或改逻辑" % lag
        elif lag <= tf:
            advice = "滞后 %.0f 天，在总时差 %.0f 天内，暂不调逻辑，盯住" % (lag, tf)
        else:
            advice = "滞后 %.0f 天已超总时差 %.0f 天，将影响总工期，须压后续关键工作" % (lag, tf)

        pts.append(dict(row=int(t["row"]), x_off=round(x_off, 3),
                        lag=(round(lag, 1) if lag is not None else None),
                        state="done" if state.startswith("已完成") else "doing",
                        id=t["id"], name=t["name"]))
        rows.append(dict(t=t, pct=pct, state=state, lag=lag, x_off=x_off, advice=advice))
    return pts, rows


# ---------------------------------------------------------------- 台账
def write_xlsx(rows, pts, path, check, start, tc, cfg, meta):
    wb = Workbook()
    ws = wb.active
    ws.title = "前锋线台账"
    ws.sheet_view.showGridLines = False
    proj = cfg.get("project") or meta.get("project") or ""
    ws.cell(1, 1, "%s　前锋线进度对比（检查日 %s）" % (proj, check.isoformat()))
    ws.cell(1, 1).font = Font(name="微软雅黑", size=14, bold=True)
    ws.merge_cells("A1:L1")
    ws.cell(1, 1).alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    heads = ["序号", "工作名称", "节点级别", "关键", "计划开始", "计划完成", "工期(天)",
             "完成率", "前锋点日期", "滞后(天)", "状态", "处理建议"]
    widths = [5, 42, 9, 6, 11, 11, 8, 8, 12, 8, 14, 52]
    for i, (h, w) in enumerate(zip(heads, widths), 1):
        c = ws.cell(3, i, h)
        c.font = Font(name="微软雅黑", size=10, bold=True)
        c.fill = PatternFill("solid", fgColor=C_HEAD)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = Border(*[Side(style="thin", color="9DB2C6")] * 4)
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[3].height = 30

    thin = Side(style="thin", color="BFBFBF")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    r = 4
    for k, rec in enumerate(rows, 1):
        t = rec["t"]
        lag = rec["lag"]
        vals = [
            k,
            t["name"],
            {1: "一级", 2: "二级"}.get(int(t.get("level") or 0), ""),
            "★" if t.get("critical") else "",
            (start + timedelta(days=int(t["es"]))).isoformat() if start else "",
            (start + timedelta(days=int(t["ef"]))).isoformat() if start else "",
            int(t.get("dur") or 0),
            "" if rec["pct"] is None else rec["pct"],
            (start + timedelta(days=int(round(rec["x_off"])))).isoformat()
            if (start and rec["x_off"] is not None) else "",
            "" if lag is None else round(lag, 1),
            rec["state"],
            rec["advice"],
        ]
        for i, v in enumerate(vals, 1):
            c = ws.cell(r, i, v)
            c.font = Font(name="微软雅黑", size=9)
            c.border = bd
            c.alignment = Alignment(
                horizontal="left" if i in (2, 11, 12) else "center",
                vertical="center", wrap_text=i in (2, 12))
        if rec["pct"] is not None:
            ws.cell(r, 8, rec["pct"]).number_format = "0%"
        if lag is not None:
            if lag > 0.5:
                col = C_KEY if t.get("critical") else C_WARN
                ws.cell(r, 10).font = Font(name="微软雅黑", size=9, bold=True, color=col)
            elif lag < -0.5:
                ws.cell(r, 10).font = Font(name="微软雅黑", size=9, color=C_OK)
        ws.row_dimensions[r].height = 20 if len(str(t["name"])) < 24 else 30
        r += 1

    # 表尾小结
    lag_pts = [p for p in pts if p["lag"] is not None and p["lag"] > 0.5]
    cmap = {x["t"]["id"]: bool(x["t"].get("critical")) for x in rows}
    crit_lag = [p for p in lag_pts if cmap.get(p["id"])]
    tail = ("合计 %d 项工作：已完成 %d、进行中 %d、滞后 %d（其中关键工作滞后 %d）。"
            "最大滞后 %s。"
            % (len(rows),
               sum(1 for x in rows if x["state"] == "已完成"),
               sum(1 for x in rows if x["state"] == "进行中"),
               len(lag_pts), len(crit_lag),
               ("%.0f 天（%s）" % (max(p["lag"] for p in lag_pts),
                                  max(lag_pts, key=lambda p: p["lag"])["name"]))
               if lag_pts else "无"))
    ws.cell(r + 1, 2, tail).font = Font(name="微软雅黑", size=10, bold=True)
    ws.merge_cells(start_row=r + 1, start_column=2, end_row=r + 1, end_column=12)
    ws.cell(r + 1, 2).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.row_dimensions[r + 1].height = 26

    ws.freeze_panes = "C4"
    try:
        pe.print_setup(ws, title_row=3, paper="A3", orient="landscape", margin=0.4, fit_w=1)
    except Exception:
        pass
    wb.save(path)
    return path


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="前锋线：在双代号时标网络图上画检查日进度对比")
    ap.add_argument("config", nargs="?", help="项目配置 JSON（走 plan_engine 算网络）")
    ap.add_argument("--plan", help="plan.json（已导入的计划，日期现成）")
    ap.add_argument("--check", required=True, help="检查日 YYYY-MM-DD（开监理会那天）")
    ap.add_argument("--actual", help="实际进展 xlsx/csv/json")
    ap.add_argument("--pct", action="append", default=[], help='工作=0.65，可重复')
    ap.add_argument("--done", action="append", default=[], help='工作=2026-11-20（实际完成日），可重复')
    ap.add_argument("-o", "--output", default="前锋线.svg")
    ap.add_argument("--xlsx", default=None, help="台账输出，默认同名 .xlsx")
    ap.add_argument("--template", default=None)
    ap.add_argument("--no-legend", action="store_true")
    ap.add_argument("--window", type=int, default=0,
                    help="只保留检查日前后 N 天内有活动的工作（0=不裁）。"
                         "356 项全网络画出来 6300px 高，例会上没人看得清")
    ap.add_argument("--only", default=None, help="按名称正则筛选工作，如 '1#楼|幕墙'")
    args = ap.parse_args()
    if not args.config and not args.plan:
        ap.error("要么给项目配置 JSON，要么给 --plan plan.json")

    tasks, cfg, start, issues, meta = load_tasks(args)
    if start is None:
        sys.exit("配置里没有 start_date，无法定位检查日")

    check = pe.parse_date(args.check)
    check_offset = float((check - start).days)

    ordered = plan_io.order_rows(tasks, cfg)
    for k, t in enumerate(ordered):
        t["row"] = k

    # 1) 收实际进展：两条通道合并，--pct/--done 覆盖 --actual
    actual, aissues = ([], [])
    if args.actual:
        actual, aissues = read_actual(args.actual)
    unmatched = []
    used = set()
    for rec in actual:
        t = match_name(rec["name"], ordered, used)
        if not t:
            unmatched.append(rec["name"])
            continue
        used.add(t["id"])
        t["_front"] = dict(pct=rec["pct"], actual_end=rec["end"])
    for spec, is_pct in [(s, True) for s in args.pct] + [(s, False) for s in args.done]:
        if "=" not in spec:
            sys.exit('--pct/--done 要写成 "工作名称=数值"：%s' % spec)
        nm, val = spec.rsplit("=", 1)
        t = match_name(nm.strip(), ordered, set())
        if not t:
            unmatched.append(nm.strip())
            continue
        cur = t.setdefault("_front", {})
        if is_pct:
            cur["pct"] = to_pct(val)
        else:
            d = to_date(val)
            if not d:
                sys.exit('"%s" 里的日期认不出：%s' % (spec, val))
            cur["actual_end"] = d
            cur["pct"] = 1.0
        if cur.get("pct") is None:
            unmatched.append(nm.strip() + "（数值认不出）")

    # 实际完成日期晚于检查日的，视为尚未完成（不能用未来的事判今天的进度）
    future = []
    for t in ordered:
        fr = t.get("_front")
        if not fr:
            continue
        ae = fr.get("actual_end")
        if ae and ae > check:
            future.append("%s（报的完成日 %s 晚于检查日）" % (t["name"], ae.isoformat()))
            fr["pct"] = None
            fr.pop("actual_end", None)

    # 2) 窗口裁剪（可选）。裁剪发生在"实际进展匹配"之后——匹配要拿全量任务做对照，
    #    否则窗口外的写法会被误判成"没匹配到"。
    clipped = False
    if args.window or args.only:
        pat = re.compile(args.only) if args.only else None

        def keep(t):
            if pat and not pat.search(str(t.get("name") or "")):
                return False
            if args.window:
                lo, hi = check_offset - args.window, check_offset + args.window
                if not (float(t["es"]) <= hi and float(t["ef"]) >= lo):
                    return False
            return True

        before = len(ordered)
        ordered = _subgraph(ordered, keep)
        clipped = len(ordered) != before
        for k, t in enumerate(ordered):
            t["row"] = k
        if not ordered:
            sys.exit("裁剪后一项工作都不剩，把 --window 放大或改 --only")

    pts, rows = front_points(ordered, check_offset, start)
    lacking = [x for x in rows if x["pct"] is None and x["state"].startswith("缺")]
    tc = max(float(t.get("ef") or 0) for t in ordered)

    import zebra_net

    lines = []
    if aissues:
        lines += aissues
    if unmatched:
        lines.append("以下名称没匹配到任何工作（未计入，请核对写法）：" + "；".join(unmatched[:8]))
    if lacking:
        lines.append("有 %d 项已进入施工期但没报完成率，这些位置的前锋线是断的" % len(lacking))
    if future:
        lines.append("以下完成日晚于检查日，已按「未完成」处理：" + "；".join(future[:5]))
    if clipped:
        lines.append("已按窗口裁剪到 %d 项，图上是子网络，跨窗口的紧前关系已砍掉" % len(ordered))

    txt, stat = zebra_net.render(
        ordered, tc, dict(cfg, project=cfg.get("project") or meta.get("project") or ""),
        start, groups=True, legend=not args.no_legend,
        sheet_note="SCH-NET-02（前锋线）",
        nodes=None, arrows=None, ainfo=None,
        frontline=dict(offset=check_offset, check=check.isoformat(), points=pts),
    )
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(txt)

    xp = args.xlsx or str(Path(args.output).with_suffix(".xlsx"))
    write_xlsx(rows, pts, xp, check, start, tc, cfg, meta)

    lag = [p for p in pts if p["lag"] is not None and p["lag"] > 0.5]
    print("已生成 %s（%d 项工作、%d 个前锋点）" % (args.output, len(ordered), len(pts)))
    print("已生成 %s" % xp)
    print("检查日 %s（开工后第 %.0f 天）｜图幅 %d×%dpx" %
          (check.isoformat(), check_offset, stat.get("w", 0), stat.get("h", 0)))
    if lag:
        print("滞后 %d 项，最大 %+.0f 天：%s" % (
            len(lag), max(p["lag"] for p in lag),
            max(lag, key=lambda p: p["lag"])["name"]))
    else:
        print("无滞后项（或有滞后但未报完成率）")
    for m in lines:
        print("  ⚠", m)
    for m in issues[:3]:
        print("  ⚠", m)


if __name__ == "__main__":
    import cli

    sys.exit(cli.run(main))
