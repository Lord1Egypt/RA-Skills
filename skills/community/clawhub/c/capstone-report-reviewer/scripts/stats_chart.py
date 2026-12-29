#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实验/测试数据统计与纯 SVG 图表生成器（纯标准库，不联网，不修改输入 CSV）。

原则：正常模式只对用户提供的真实测试 CSV 做算术统计与绘图，绝不编造或填补实验数据；仅显式 --demo 分支使用内置合成样例，并在图表标题中标注「合成演示 / Synthetic demo」。
支持两种图：
  bar  按分类列分组，算样本量 n、均值 mean、样本标准差 SD（n-1），画带误差棒的柱状图
  line 单系列逐样本折线图（指定 --kind line 或数据无分类列时自动使用）
可指定 --target 画目标参考虚线并计算均值偏差百分比。

退出码约定：
  0  正常完成（存在跳过行等 WARN 默认不阻断；加 --strict 时有 WARN 返回 1）
  1  --strict 模式下存在 WARN
  2  输入/用法错误（文件不存在、非 CSV、找不到数值列或全部数据无法解析）；不抛 traceback
"""
import argparse
import csv
import io
import json
import os
import statistics
import sys
import tempfile
from xml.sax.saxutils import escape

DEFAULT_LANG = "en"

L = {
    "zh": {
        "title": "测试数据统计与 SVG 图表报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "file": "数据文件",
        "header": "未找到可用数值列：--value={v}（表头为 {h}）",
        "empty": "没有可统计的有效数值数据行",
        "missing": "文件不存在：{p}",
        "ext": "仅支持 .csv 文件：{p}",
        "STATS_SKIPPED_ROWS": "部分数据行数值缺失或无法解析，已跳过（请核对原始测试记录）",
        "group": "组别", "n": "样本量 n", "mean": "均值", "sd": "样本标准差 SD", "min": "最小", "max": "最大", "dev": "相对目标偏差",
        "sec_table": "描述统计表（Markdown，可直接整理进论文测试章）",
        "sec_line": "逐点数据（共 {n} 个有效点）",
        "svg_saved": "SVG 图表已写入",
        "svg_ready": "SVG 图表已生成并通过 XML 校验（{size} 字节；正式保存请加 --svg-out 图表.svg）",
        "no_sd": "n=1 的组 SD 记为 0 绘制但不代表真实离散度",
        "summary": "汇总：FAIL {fail} / WARN {warn} / INFO {info}",
    },
    "en": {
        "title": "Measured Data Statistics & SVG Chart Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "file": "Data file",
        "header": "Value column not found: --value={v} (headers: {h})",
        "empty": "No valid numeric rows to compute statistics on",
        "missing": "File not found: {p}",
        "ext": "Only .csv files are supported: {p}",
        "STATS_SKIPPED_ROWS": "Some rows had missing or non-numeric values and were skipped (verify raw test logs)",
        "group": "Group", "n": "n", "mean": "Mean", "sd": "Sample SD", "min": "Min", "max": "Max", "dev": "Deviation vs target",
        "sec_table": "Descriptive statistics (Markdown table for your report)",
        "sec_line": "Data points ({n} valid points)",
        "svg_saved": "SVG chart written to",
        "svg_ready": "SVG chart generated and XML-validated ({size} bytes; pass --svg-out chart.svg to save it)",
        "no_sd": "Groups with n=1 plot SD=0 (not a real dispersion estimate)",
        "summary": "Summary: FAIL {fail} / WARN {warn} / INFO {info}",
    },
}


class StatsError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


def read_csv(path):
    if not os.path.isfile(path):
        raise StatsError("missing", path)
    if os.path.splitext(path)[1].lower() != ".csv":
        raise StatsError("ext", path)
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise StatsError("ext", path)
    rows = [r for r in csv.reader(io.StringIO(txt)) if any(c.strip() for c in r)]
    if len(rows) < 2:
        raise StatsError("empty", path)
    return rows[0], rows[1:]


def _try_float(s):
    try:
        v = float(s.strip().replace("%", "").replace(",", ""))
        if v != v or v in (float("inf"), float("-inf")):
            return None
        return v
    except Exception:
        return None


def analyze(csv_path, group_col="", value_col="", kind="auto", target=None, lang=DEFAULT_LANG, title="", xlabel="", ylabel="", synthetic=False):
    T = L[lang]
    headers, raw_rows = read_csv(csv_path)
    hstrip = [h.strip() for h in headers]

    def find_col(name):
        if name in hstrip:
            return hstrip.index(name)
        for i, h in enumerate(hstrip):
            if name.lower() == h.lower():
                return i
        return None

    # pick value column: explicit or first numeric-capable column
    v_idx = find_col(value_col) if value_col else None
    if value_col and v_idx is None:
        raise StatsError("header", value_col)
    if v_idx is None:
        for i in range(len(hstrip)):
            nums = sum(1 for r in raw_rows[:30] if i < len(r) and _try_float(r[i]) is not None)
            if nums >= max(1, min(len(raw_rows), 3) // 2):
                v_idx = i
                break
    if v_idx is None:
        raise StatsError("header", f"{value_col or '-'} ({', '.join(hstrip)})")

    g_idx = find_col(group_col) if group_col else None
    if group_col and g_idx is None:
        raise StatsError("header", group_col)
    if g_idx is None and kind != "line":
        for i in range(len(hstrip)):
            if i != v_idx:
                non_num = sum(1 for r in raw_rows[:30] if i < len(r) and r[i].strip() and _try_float(r[i]) is None)
                if non_num >= 1:
                    g_idx = i
                    break

    groups = {}
    series = []
    skipped = 0
    order = []
    for r in raw_rows:
        raw_v = r[v_idx] if v_idx < len(r) else ""
        v = _try_float(raw_v)
        if v is None:
            skipped += 1
            continue
        if g_idx is not None and kind != "line":
            lbl = (r[g_idx] if g_idx < len(r) else "").strip() or ("(blank)" if lang == "en" else "（空组名）")
            if lbl not in groups:
                groups[lbl] = []
                order.append(lbl)
            groups[lbl].append(v)
        else:
            series.append(v)

    has_sd1 = False
    stats_rows = []
    if groups:
        for lbl in order:
            vals = groups[lbl]
            n = len(vals)
            mn = statistics.mean(vals)
            sd = statistics.stdev(vals) if n >= 2 else 0.0
            if n < 2:
                has_sd1 = True
            dev_pct = ((mn - target) / abs(target) * 100.0) if (target is not None and target != 0) else None
            stats_rows.append({"label": lbl, "n": n, "mean": mn, "sd": sd, "min": min(vals), "max": max(vals), "devPct": dev_pct})
        mode = "bar"
    else:
        if not series:
            raise StatsError("empty", "")
        mn = statistics.mean(series)
        sd = statistics.stdev(series) if len(series) >= 2 else 0.0
        if len(series) < 2:
            has_sd1 = True
        dev_pct = ((mn - target) / abs(target) * 100.0) if (target is not None and target != 0) else None
        stats_rows.append({"label": T["group"], "n": len(series), "mean": mn, "sd": sd, "min": min(series), "max": max(series), "devPct": dev_pct})
        mode = "line"

    svg_str = make_svg_svg(stats_rows, series, mode, target, title, xlabel, ylabel, lang, synthetic=synthetic)
    return {
        "syntheticDemo": bool(synthetic),
        "mode": mode, "valueCol": hstrip[v_idx], "groupCol": hstrip[g_idx] if (g_idx is not None and mode == "bar") else "",
        "target": target, "skippedRows": skipped, "hasSingleSampleGroup": has_sd1,
        "rows": stats_rows, "series": series, "svg": svg_str,
    }


def _nice_bounds(vmin, vmax):
    if vmin == vmax:
        pad = abs(vmin) * 0.2 or 1.0
        return vmin - pad, vmax + pad
    span = vmax - vmin
    lo = min(0.0, vmin) if vmin >= 0 else vmin - span * 0.08
    hi = vmax + span * 0.12
    return lo, hi


def make_svg_svg(stats_rows, series, mode, target, title, xlabel, ylabel, lang, synthetic=False):
    W, H = 720, 420
    Lp, Rp, Tp, Bp = 70, 30, 56, 64
    pw, ph = W - Lp - Rp, H - Tp - Bp
    title = title or ("Measured Mean ± SD" if (mode == "bar" and lang == "en") else ("实测均值 ± 标准差" if mode == "bar" else ("Measured Series" if lang == "en" else "实测数据序列")))
    xlabel = xlabel or ("Group" if lang == "en" else "组别") if mode == "bar" else (xlabel or ("Sample index" if lang == "en" else "样本序号"))
    ylabel = ylabel or ("Measured value" if lang == "en" else "实测值")

    vals = []
    if mode == "bar":
        for r in stats_rows:
            vals.extend([max(0.0, r["mean"] - r["sd"]), r["mean"] + r["sd"]])
        if target is not None:
            vals.append(target)
    else:
        vals.extend(series)
        if target is not None:
            vals.append(target)
    lo, hi = _nice_bounds(min(vals) if vals else 0.0, max(vals) if vals else 1.0)

    def sy(v):
        return Tp + ph - (v - lo) / (hi - lo) * ph

    font = "font-family=\"Arial, Microsoft YaHei, SimSun, sans-serif\" fill=\"#111111\""
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>',
        f'<text x="{W/2:.0f}" y="28" text-anchor="middle" font-size="18" font-weight="bold" {font}>{escape(title)}</text>',
        f'<line x1="{Lp}" y1="{Tp}" x2="{Lp}" y2="{Tp+ph}" stroke="#222222" stroke-width="1.5"/>',
        f'<line x1="{Lp}" y1="{Tp+ph}" x2="{Lp+pw}" y2="{Tp+ph}" stroke="#222222" stroke-width="1.5"/>',
        f'<text x="18" y="{Tp+ph/2:.0f}" font-size="12" transform="rotate(-90 18 {Tp+ph/2:.0f})" text-anchor="middle" {font}>{escape(ylabel)}</text>',
        f'<text x="{Lp+pw/2:.0f}" y="{H-14}" font-size="12" text-anchor="middle" {font}>{escape(xlabel)}</text>',
    ]
    for k in range(5):
        yv = lo + (hi - lo) * k / 4.0
        yy = sy(yv)
        parts.append(f'<line x1="{Lp-4}" y1="{yy:.1f}" x2="{Lp}" y2="{yy:.1f}" stroke="#222222" stroke-width="1"/>')
        parts.append(f'<line x1="{Lp}" y1="{yy:.1f}" x2="{Lp+pw}" y2="{yy:.1f}" stroke="#dddddd" stroke-dasharray="3,3"/>')
        parts.append(f'<text x="{Lp-8}" y="{yy+4:.1f}" text-anchor="end" font-size="11" {font}>{yv:.2f}</text>')

    if target is not None and lo <= target <= hi:
        ty = sy(target)
        parts.append(f'<line x1="{Lp}" y1="{ty:.1f}" x2="{Lp+pw}" y2="{ty:.1f}" stroke="#c0392b" stroke-width="1.5" stroke-dasharray="6,4"/>')
        parts.append(f'<text x="{Lp+pw-4}" y="{ty-5:.1f}" text-anchor="end" font-size="11" fill="#c0392b" font-family="Arial, Microsoft YaHei, sans-serif">target={target:g}</text>')

    if mode == "bar":
        n = len(stats_rows)
        slot = pw / max(1, n)
        bw = min(64.0, slot * 0.55)
        colors = ["#3b6fb6", "#4b9e77", "#d18f3a", "#8a63b8", "#4b92a8"]
        base_y = sy(max(lo, min(hi, 0.0))) if lo <= 0 <= hi else sy(max(0.0, lo))
        for i, r in enumerate(stats_rows):
            cx = Lp + slot * (i + 0.5)
            ytop = sy(r["mean"])
            y0 = base_y
            rect_y, rect_h = min(ytop, y0), abs(y0 - ytop)
            col = colors[i % len(colors)]
            parts.append(f'<rect x="{cx-bw/2:.1f}" y="{rect_y:.1f}" width="{bw:.1f}" height="{max(1.0, rect_h):.1f}" fill="{col}" fill-opacity="0.85"/>')
            y_hi, y_lo = sy(r["mean"] + r["sd"]), sy(r["mean"] - r["sd"])
            parts.append(f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" stroke="#111111" stroke-width="1.6"/>')
            parts.append(f'<line x1="{cx-8:.1f}" y1="{y_hi:.1f}" x2="{cx+8:.1f}" y2="{y_hi:.1f}" stroke="#111111" stroke-width="1.6"/>')
            parts.append(f'<line x1="{cx-8:.1f}" y1="{y_lo:.1f}" x2="{cx+8:.1f}" y2="{y_lo:.1f}" stroke="#111111" stroke-width="1.6"/>')
            lbl = r["label"][:18]
            parts.append(f'<text x="{cx:.1f}" y="{Tp+ph+20}" text-anchor="middle" font-size="12" {font}>{escape(lbl)}</text>')
            parts.append(f'<text x="{cx:.1f}" y="{max(Tp+10, y_hi-6):.1f}" text-anchor="middle" font-size="11" {font}>{r["mean"]:.2f}</text>')
    else:
        n = len(series)
        pts = []
        for i, v in enumerate(series):
            xx = Lp + (pw * i / (n - 1) if n > 1 else pw / 2)
            yy = sy(v)
            pts.append(f"{xx:.1f},{yy:.1f}")
            parts.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="3.5" fill="#3b6fb6"/>')
        if n > 1:
            parts.insert(6, f'<polyline points="{" ".join(pts)}" fill="none" stroke="#3b6fb6" stroke-width="2"/>')
    if synthetic:
        _syn_label = ("Synthetic demo data - not measured evidence" if lang == "en" else "合成演示数据（非实测数据）")
        parts.append(f'<text x="{W-14}" y="{H-14}" text-anchor="end" font-size="12" font-weight="bold" font-family="Arial, Microsoft YaHei, sans-serif" fill="#8a4b00">{escape(_syn_label)}</text>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def format_report(rep, path_label, svg_saved_path, lang):
    T = L[lang]
    lines = [f"# {T['title']}", "", f"- {T['file']}: {path_label}", f"- SVG mode: {rep['mode']}, value={rep['valueCol']}"]
    if rep.get("syntheticDemo"):
        lines.append("- [DEMO] Synthetic demo data (generated for demonstration only, not user measurements)" if lang == "en" else "- [演示] 合成演示数据（仅用于功能演示，非真实测量数据）")
    if rep["skippedRows"]:
        lines.append(f"- [WARN][STATS_SKIPPED_ROWS] {T['STATS_SKIPPED_ROWS']}: {rep['skippedRows']}")
    lines.append("")
    lines.append(f"## {T['sec_table']}")
    head = [T["group"], T["n"], T["mean"], T["sd"], T["min"], T["max"]] + ([T["dev"]] if rep["target"] is not None else [])
    lines.append("| " + " | ".join(head) + " |")
    lines.append("|" + "|".join(["---"] * len(head)) + "|")
    for r in rep["rows"]:
        cells = [r["label"], str(r["n"]), f"{r['mean']:.3f}", f"{r['sd']:.3f}", f"{r['min']:.3f}", f"{r['max']:.3f}"]
        if rep["target"] is not None:
            cells.append(f"{r['devPct']:+.2f}%" if r["devPct"] is not None else "NA")
        lines.append("| " + " | ".join(cells) + " |")
    if rep["hasSingleSampleGroup"]:
        lines.append(f"\n> {T['no_sd']}")
    if rep["target"] is not None:
        lines.append(f"\n- target = {rep['target']:g} (deviation formula: (mean - target) / |target| x 100%)")
    if rep["mode"] == "line":
        lines.append(f"\n## {T['sec_line'].format(n=len(rep['series']))}")
        lines.append(", ".join(f"{i+1}:{v:g}" for i, v in enumerate(rep["series"][:40])))
    lines.append("")
    if svg_saved_path:
        lines.append(f"- {T['svg_saved']}: {svg_saved_path}")
    else:
        lines.append(f"- {T['svg_ready'].format(size=len(rep['svg'].encode('utf-8')))}")
    lines.append(T["summary"].format(fail=0, warn=(1 if rep["skippedRows"] else 0), info=1))
    return "\n".join(lines) + "\n"


def _canon_path(p):
    return os.path.normcase(os.path.normpath(os.path.realpath(os.path.abspath(p))))


def _same_path(a, b):
    if not a or not b:
        return False
    if _canon_path(a) == _canon_path(b):
        return True
    try:
        return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def _guard_out(out_path, inputs=(), force=False, protected_dirs=(), err_cls=ValueError):
    if not out_path:
        return
    for src in inputs:
        if src and _same_path(out_path, src):
            raise err_cls("out_source", out_path)
    for d in protected_dirs:
        if d:
            cp, cd = _canon_path(out_path), _canon_path(d)
            if cp == cd or cp.startswith(cd + os.sep):
                raise err_cls("out_source", out_path)
    if os.path.exists(out_path) and not force:
        raise err_cls("out_exists", out_path)


def atomic_write(path, content):
    ap = os.path.abspath(path)
    d = os.path.dirname(ap)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".out-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, ap)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description="测试数据统计与 SVG 图表生成 / Measured data statistics & SVG chart generator (stdlib only)")
    ap.add_argument("csv_file", nargs="?", default="", help="真实测试数据 CSV 路径（绝不编造或填补数据）")
    ap.add_argument("--demo", action="store_true", help="对内置合成示例数据演示统计与 SVG 生成")
    ap.add_argument("--group", default="", help="分组列名（如方案/工况列；留空自动识别非数值列）")
    ap.add_argument("--value", default="", help="数值列名（如测量值列；留空自动识别数值列）")
    ap.add_argument("--kind", default="auto", choices=["auto", "bar", "line"], help="图表类型：auto 自动、bar 分组均值±SD 误差棒柱状图、line 序列折线图")
    ap.add_argument("--target", default="", help="可选目标参考值（画参考虚线并算均值偏差百分比）")
    ap.add_argument("--title", default="", help="图表标题（可选）")
    ap.add_argument("--xlabel", default="", help="横轴标签（可选）")
    ap.add_argument("--ylabel", default="", help="纵轴标签（可选）")
    ap.add_argument("--svg-out", default="", help="将 SVG 图表原子写入指定文件路径（不给则不往磁盘写 SVG）")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将统计报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="存在 WARN 时返回退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时打印完整堆栈")
    args = ap.parse_args(argv)
    T = L[args.lang]
    tmp = None
    try:
        target = None
        if args.target.strip():
            target = _try_float(args.target)
            if target is None:
                raise StatsError("header", f"target={args.target}")
        if args.demo:
            tmp = tempfile.mkdtemp(prefix="stats_demo_")
            csv_path = os.path.join(tmp, "demo.csv")
            with open(csv_path, "w", encoding="utf-8", newline="\n") as f:
                if args.lang == "zh":
                    f.write("方案,识别率\n对照方案,91.2\n对照方案,90.8\n对照方案,91.5\n改进方案,96.4\n改进方案,96.1\n改进方案,96.7\n")
                else:
                    f.write("scheme,accuracy\nbaseline,91.2\nbaseline,90.8\nbaseline,91.5\nproposed,96.4\nproposed,96.1\nproposed,96.7\n")
            group = args.group or ("方案" if args.lang == "zh" else "scheme")
            value = args.value or ("识别率" if args.lang == "zh" else "accuracy")
        else:
            csv_path = args.csv_file
            if not csv_path:
                raise StatsError("missing", "-")
            group, value = args.group, args.value
        if args.demo and not args.title:
            args.title = "合成演示数据" if args.lang == "zh" else "Synthetic demo"
        _guard_out(args.svg_out, [csv_path] + ([args.out] if args.out else []), args.force, err_cls=StatsError)
        _guard_out(args.out, [csv_path] + ([args.svg_out] if args.svg_out else []), args.force, err_cls=StatsError)
        rep = analyze(csv_path, group_col=group, value_col=value, kind=args.kind, target=target, lang=args.lang,
                      title=args.title, xlabel=args.xlabel, ylabel=args.ylabel, synthetic=bool(args.demo))
        import xml.etree.ElementTree as ET
        ET.fromstring(rep["svg"])  # validate SVG XML before reporting success
        svg_saved = ""
        if args.svg_out:
            atomic_write(args.svg_out, rep["svg"])
            svg_saved = os.path.abspath(args.svg_out)
        rc = 1 if (args.strict and rep["skippedRows"] > 0) else 0
        if args.format == "json":
            out_obj = {k: v for k, v in rep.items() if k != "svg"}
            out_obj["svgBytes"] = len(rep["svg"].encode("utf-8"))
            out_obj["svgSaved"] = svg_saved
            text = json.dumps(out_obj, ensure_ascii=False, indent=2) + "\n"
        else:
            text = format_report(rep, os.path.basename(csv_path) if args.demo else os.path.basename(csv_path), svg_saved, args.lang)
        if args.out:
            atomic_write(args.out, text)
            if args.format != "json":
                text += f"\n[OUT] {os.path.abspath(args.out)}\n"
        sys.stdout.write(text)
        return rc
    except StatsError as e:
        if args.debug:
            raise
        if e.kind in ('out_source', 'out_exists'):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + T[e.kind].format(p=e.detail) + '\n')
            return 2
        msg = T.get(e.kind, T["header"]).format(p=e.detail, v=e.detail, h=e.detail)
        sys.stderr.write("[ERROR] " + msg + "\n")
        return 2
    except Exception as e:  # noqa: BLE001
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n")
        return 2
    finally:
        if tmp:
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
