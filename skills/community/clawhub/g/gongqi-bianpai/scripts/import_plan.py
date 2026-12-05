# -*- coding: utf-8 -*-
"""反向解析用户已有的进度计划，转成统一的任务表（plan.json）。

解决什么：用户手里常是一张横道图、一个周计划表、一份 MS Project 文件，
要求"换成网络图""换成 xlsx 表格"。编计划的人不该手工重录一遍。

支持输入（按扩展名自动判）：
  .xlsx / .xlsm   Excel 计划表、百分比式周计划（日格）
  .csv            同上（UTF-8 / GBK 自动试）
  .docx           Word 里的计划表（月计划双表、简式周计划）
  .xml            MS Project 导出的 MSPDI
不支持：.mpp 二进制（需在 Project 里另存为 .xml）、图片横道图（需先 OCR）

输出 plan.json：
  {"meta": {...}, "tasks": [{id, name, start, end, dur, qty, unit, crew,
                             owner, wbs, pred: [{id, type, lag, src}]}]}

关系来源一律标注，便于人工复核：
  显式-紧前列 / 显式-前置工作 / 推断-同组序 / 推断-工序链

用法：
  python3 import_plan.py 用户计划.xlsx -o plan.json
  python3 import_plan.py 周计划.docx -o plan.json --sheet 0 --preview
  python3 import_plan.py 进度计划.xml --mspdi -o plan.json
"""

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import zipfile
from xml.etree import ElementTree as ET

import cli

# ---------------------------------------------------------------- 列名同义词
# 顺序即优先级：靠前的更具体，先匹配
ALIASES = {
    "no": ["序号", "编号", "项次", "序"],
    # "工作名称" 是 plan_engine 总进度计划表自己的列名，漏了它自家 Excel 就读不回来。
    # 装修/专业分包自己的叫法：不加这些，"施工项目"认不出会退到"部位"，
    # 整张表就变成 8 条同名任务（实测：酒店精装表 → 全表都叫「1F大堂」）。
    # 具体列名排在"部位"之前，避免宽泛词先命中。
    "name": ["计划内容", "施工内容", "施工项目", "分项工程名称", "分项工程",
             "任务名称", "工作名称", "工作内容", "工序名称", "工序",
             "工作事项", "事项", "工程项目", "项目名称", "分项名称",
             "工序内容", "工作项目", "装修项目", "子项名称", "作业内容",
             "部位", "任务"],
    "start": ["计划开始时间", "计划开始", "最晚开始", "开始时间", "开始日期", "开始"],
    "end": ["计划结束时间", "计划完成时间", "计划结束", "最迟完成", "结束时间",
            "完成时间", "完成日期", "结束", "完成"],
    "dur": ["工期(天)", "工期", "持续时间", "天数"],
    "pred": ["紧前工作", "紧前任务", "前置工作", "前置任务", "前道工序", "紧前", "前置", "依赖"],
    "qty": ["工程量", "数量", "方量"],
    "unit": ["单位", "计量单位"],
    "crew": ["人员配置", "资源配置", "劳动力配置", "劳动力", "班组人数", "人数", "投入人数"],
    "owner": ["责任人", "负责人", "施工员", "栋号长", "执行人"],
    "note": ["备注", "说明"],
    "status": ["完成情况", "完成百分比", "完成率", "进度%"],
    "wbs": ["楼号", "楼栋", "区域", "施工区域", "单位工程", "地块", "部位"],
}

SKIP_NAME = re.compile(r"^(合计|小计|总计|注[:：]|考核人|被考核人|编制人|审核人|审批人|$)")


def _norm(s):
    """统一全角空格、换行、零宽字符，去首尾空白。"""
    if s is None:
        return ""
    s = str(s)
    for ch in ("\u3000", "\xa0", "\u200b", "\n", "\r", "\t"):
        s = s.replace(ch, "")
    return s.strip()


def _flat(s):
    """比较用：去掉所有空白与标点，仅留汉字数字字母。"""
    return re.sub(r"[\s\-—_/、,.，。:：()（）\[\]【】%]+", "", _norm(s))


# ---------------------------------------------------------------- 各格式读取
def read_docx_tables(path):
    """读 docx 里所有表格，返回 [[table]], table = [[cell,...],...]。

    不依赖 python-docx：直接解 OOXML。

    关键：按 gridSpan / vMerge 展开成等高网格。计划表普遍用横向合并
    （"计划内容"跨 2 列、"计划时间"跨 2 列），不展开会整行错位，
    把"开始"读成"结束"。
    """
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    W = ns["w"]

    def q(tag):
        return "{%s}%s" % (W, tag)

    with zipfile.ZipFile(path) as z:
        try:
            xml = z.read("word/document.xml")
        except KeyError:
            raise ValueError("这个 .docx 里没有 document.xml，可能不是 Word 文件")
    root = ET.fromstring(xml)
    body = root.find("w:body", ns)
    if body is None:
        raise ValueError("docx 结构异常：找不到 body")

    tables = []
    for tbl in body.iter(q("tbl")):
        grid = tbl.find(q("tblGrid"))
        ncol = len(grid.findall(q("gridCol"))) if grid is not None else 0
        rows_raw = []
        for tr in tbl.findall(q("tr")):
            cells = []
            for tc in tr.findall(q("tc")):
                txt = "".join(t.text or "" for t in tc.iter(q("t")))
                span_el = tc.find(q("tcPr") + "/" + q("gridSpan"))
                span = 1
                if span_el is not None:
                    try:
                        span = int(span_el.get(q("val")) or 1)
                    except (TypeError, ValueError):
                        span = 1
                vm = tc.find(q("tcPr") + "/" + q("vMerge"))
                vcont = vm is not None and (vm.get(q("val")) in (None, "continue"))
                cells.append([_norm(txt), span, vcont])
            if cells:
                rows_raw.append(cells)

        if not rows_raw:
            continue
        width = max(ncol, max(sum(c[1] for c in r) for r in rows_raw))
        rows = []
        prev = [""] * width
        for cells in rows_raw:
            line = []
            for txt, span, vcont in cells:
                if vcont and not txt:
                    # 纵向合并的续行：沿用上一行同列文字
                    start = len(line)
                    for k in range(span):
                        j = start + k
                        line.append(prev[j] if j < len(prev) else "")
                else:
                    line.extend([txt] + [""] * (span - 1))
            line = (line + [""] * width)[:width]
            if any(line):
                rows.append(line)
                prev = line
        if rows:
            tables.append(rows)
    return tables


def read_xlsx_tables(path, sheet=None):
    try:
        import openpyxl
    except ImportError:
        raise ImportError("openpyxl（读 Excel 用）")
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    names = wb.sheetnames
    if sheet is not None:
        idx = int(sheet) if str(sheet).isdigit() else names.index(sheet)
        names = [names[idx]]
    out = []
    for nm in names:
        ws = wb[nm]
        rows = []
        for row in ws.iter_rows(values_only=True):
            cells = [_norm(c) if c is not None else "" for c in row]
            if any(cells):
                rows.append(cells)
        if rows:
            out.append(rows)
    wb.close()
    return out


def read_csv_tables(path):
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with open(path, encoding=enc, newline="") as f:
                rows = [[_norm(c) for c in r] for r in csv.reader(f)]
            rows = [r for r in rows if any(r)]
            return [rows] if rows else []
        except UnicodeDecodeError:
            continue
    raise ValueError("CSV 编码无法识别，请在 Excel 里另存为「CSV UTF-8」")


def read_mspdi_tasks(path):
    """MSPDI：Name / Start / Finish / Duration / PredecessorLink。"""
    ns = {"p": "http://schemas.microsoft.com/project"}
    tree = ET.parse(path)
    root = tree.getroot()
    def _f(el, tag):
        e = el.find("p:" + tag, ns)
        return _norm(e.text) if e is not None and e.text else ""
    tasks = []
    for t in root.iter("{%s}Task" % ns["p"]):
        uid = _f(t, "UID")
        name = _f(t, "Name")
        if not name:
            continue
        preds = []
        for pl in t.findall("p:PredecessorLink", ns):
            pid = _f(pl, "PredecessorUID")
            typ = {"1": "FS", "0": "FF", "2": "SS", "3": "SF"}.get(_f(pl, "Type"), "FS")
            lag = _f(pl, "LinkLag")
            try:
                lag_d = round(float(lag) / 4800.0, 2) if lag else 0  # 4800 = 8h*60min*10
            except ValueError:
                lag_d = 0
            if pid:
                preds.append({"id": pid, "type": typ, "lag": lag_d, "src": "显式-紧前列"})
        tasks.append({
            "id": uid or str(len(tasks) + 1),
            "name": name,
            "start": _iso(_f(t, "Start")),
            "end": _iso(_f(t, "Finish")),
            "dur": _dur_days(_f(t, "Duration")),
            "qty": "", "unit": "", "crew": "", "owner": "",
            "wbs": _f(t, "OutlineNumber"), "note": "",
            "pred": preds,
        })
    return tasks


def _iso(s):
    """MSPDI 时间 '2025-06-01T08:00:00' → '2025-06-01'。"""
    s = _norm(s)
    if not s:
        return ""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    return "%s-%s-%s" % m.groups() if m else ""


def _dur_days(s):
    """MSPDI 工期 PT80H0M0S 按 8 小时/天折算；P30D 直接取天。"""
    s = _norm(s)
    if not s:
        return None
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?", s)
    if m and (m.group(1) or m.group(2)):
        h = int(m.group(1) or 0) + int(m.group(2) or 0) / 60.0
        return round(h / 8.0, 2) if h else None
    m = re.match(r"P(\d+)D", s)
    return float(m.group(1)) if m else None


# ---------------------------------------------------------------- 日期解析
DATE_PAT = [
    (re.compile(r"^(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})日?$"), "ymd"),
    (re.compile(r"^(\d{1,2})[月/.-](\d{1,2})日?$"), "md"),
]


def parse_date(v, year_hint=None):
    """返回 date 或 None。支持 2025.6.1 / 2025-06-01 / 6月1日 / Excel 序列号。"""
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    s = _norm(v)
    if not s:
        return None
    # Excel 序列号（1900 起算，含闰年 bug 的通用近似）
    if re.match(r"^\d{5}(\.\d+)?$", s):
        n = float(s)
        if 20000 < n < 80000:
            return (dt.date(1899, 12, 30) + dt.timedelta(days=int(n)))
    for pat, kind in DATE_PAT:
        m = pat.match(s)
        if not m:
            continue
        try:
            if kind == "ymd":
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            y = year_hint or dt.date.today().year
            d = dt.date(y, int(m.group(1)), int(m.group(2)))
            if year_hint is None and d < dt.date.today() - dt.timedelta(days=180):
                d = dt.date(y + 1, int(m.group(1)), int(m.group(2)))
            return d
        except ValueError:
            return None
    return None


def _span_days(a, b):
    if not a or not b:
        return None
    return (b - a).days + 1


# ---------------------------------------------------------------- 表头识别
def match_cols(row):
    """给一行文字，返回 {字段: [列号...]}，按同义词优先级匹配。

    横向合并的单元格展开后，续列是空串（如"计划内容"占 2 列 →
    ["计划内容", ""]）。这里把紧随其后的空列并入该字段，使
    "1#楼" + "筏板浇筑完成" 能拼成一条完整任务名。
    """
    got = {}
    used = set()
    flat = [_flat(c) for c in row]
    for key, names in ALIASES.items():
        hit = None
        for nm in names:
            fn = _flat(nm)
            for i, c in enumerate(flat):
                if not c or i in used:
                    continue
                # 单字别名（如"序"）只认全等：拿"序"做包含匹配会把"工序"整列
                # 当成序号列吃掉，任务名就再也匹配不上
                # （实测：表头「工序|开始|完成」三行数据一条都读不出）
                hit_this = (c == fn) if len(fn) == 1 else (c == fn or fn in c)
                if not hit_this:
                    continue
                hit = i
                break
            if hit is not None:
                break
        if hit is None:
            continue
        span = [hit]
        j = hit + 1
        while j < len(flat) and not flat[j] and j not in used:
            span.append(j)
            j += 1
        used.update(span)
        got[key] = span
    return got


def detect_header(rows, max_scan=6):
    """找表头行。返回 (header_end_idx, colmap, mode)。

    允许两行表头（如"计划时间"在上、"开始/结束"在下），取合并后匹配最多者。
    """
    best = (0, {}, 1)
    for i in range(min(max_scan, len(rows))):
        single = match_cols(rows[i])
        cand = (i, single, 1)
        if i + 1 < len(rows):
            merged = [(_norm(rows[i][c]) + _norm(rows[i + 1][c] if c < len(rows[i + 1]) else ""))
                      for c in range(len(rows[i]))]
            m2 = match_cols(merged)
            if len(m2) > len(single):
                cand = (i + 1, m2, 2)
        if len(cand[1]) > len(best[1]):
            best = cand
    return best


MAP_KEYS = ("name", "start", "end", "dur", "pred", "qty", "unit",
            "crew", "owner", "note", "wbs", "no", "status")


def apply_map(cols, header, spec):
    """按 --map 手工钉列：spec 形如 "name=施工项目,start=开始日期,pred=前置"。

    给"从来没见过的表"留一条确定的路：列名认不出时，用户指哪列是哪列，
    不靠猜。值的写法：表头文字（含片段即可），或列字母（A/B/C…）。
    """
    out = {k: list(v) for k, v in cols.items()}
    flat = [_flat(c) for c in header]
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"--map 片段「{part}」应为 字段=列名，如 name=施工项目")
        k, v = (x.strip() for x in part.split("=", 1))
        key = "end" if k in ("finish", "end_date", "完成") else k
        if key not in MAP_KEYS:
            raise ValueError(f"--map 不认识的字段「{k}」，可用：{'/'.join(MAP_KEYS)}")
        # 先按表头文字找，找不到再当列字母：中文"起"也算字母（isalpha 为真），
        # 按长度判断会把单字列名误当列号。
        idx = None
        for i, c in enumerate(flat):
            if c and (v == c or v in c):
                idx = i
                break
        if idx is None and re.fullmatch(r"[A-Za-z]{1,2}", v):
            idx = ord(v.upper()) - 65
            if idx >= len(flat):
                raise ValueError(f"--map {k}={v}：表只有 {len(flat)} 列")
        if idx is None:
            raise ValueError(f"--map {k}={v}：表头里找不到这一列。实际表头："
                             + " | ".join(x for x in header[:12] if _flat(x)))
        out[key] = [idx]
    return out


def date_columns(row):
    """返回该行里能解析成日期的列号列表（用于识别百分比式日格表）。"""
    out = []
    for i, c in enumerate(row):
        if parse_date(c):
            out.append(i)
    return out


# ---------------------------------------------------------------- 任务装配
def parse_pred(s, idmap):
    """'3' / '3FS+2' / '3,5' / '3SS-1' → (pred 列表, 未能识别的原文)。

    原文留着给 link_by_name 做名称匹配：月计划的"前置工作"列写的是
    "筏板钢筋隐蔽验收"这类文字，不是序号。
    """
    out = []
    left = []
    s = _norm(s)
    if not s or s in ("/", "-", "—", "无"):
        return out, left
    for part in re.split(r"[,，、;；\s]+", s):
        part = _norm(part).upper()
        if not part:
            continue
        m = re.match(r"^([A-Za-z]?\d+(?:[._-]\d+)?)(?:(FS|SS|FF|SF)([+-]?\d+)?)?$", part)
        if not m:
            left.append(part)
            continue
        raw_id, typ, lag = m.group(1), m.group(2) or "FS", m.group(3)
        tid = idmap.get(raw_id) or idmap.get(raw_id.split(".")[0])
        if tid:
            out.append({"id": tid, "type": typ,
                        "lag": float(lag) if lag else 0,
                        "src": "显式-紧前列"})
        else:
            left.append(part)
    return out, left


def _lcs(a, b):
    """最长公共子串长度（字符串都短，直接 DP）。"""
    if not a or not b:
        return 0
    prev = [0] * (len(b) + 1)
    best = 0
    for ca in a:
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b, 1):
            if ca == cb:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def link_by_name(tasks, min_len=3):
    """把"前置工作"里的文字描述连到具体任务上。

    匹配规则：完全相同 > 包含 > 最长公共子串（>=3 字）。
    只认唯一最佳，命中并列时放弃并留痕，避免乱连。
    连不上的写进 external_pred，作为"计划外前置"提示，不硬连、不丢弃。
    """
    added = 0
    pool = [(_flat(t["name"]), t) for t in tasks if _flat(t["name"])]
    for t in tasks:
        txt = t.pop("pred_text", "")
        if not txt:
            continue
        ext = []
        for part in re.split(r"[,，、;；\s]+", txt):
            p = _flat(part)
            if not p:
                continue
            # 短名（"土方""垫层"这类两字工序）按全等直连：名字对上了就是它，
            # 但必须有且只有一个同名任务，否则不乱连。以前一律按 3 字门槛丢掉，
            # 结果整张表"0 条紧前关系"，逻辑全靠日期撑着。
            if len(p) < min_len:
                same = [o for fn, o in pool if fn == p and o is not t]
                if len(same) == 1:
                    t["pred"].append({"id": same[0]["id"], "type": "FS",
                                      "lag": 0, "src": "显式-前置同名"})
                    added += 1
                elif not same:
                    ext.append(part)
                continue
            scored = []
            for fn, o in pool:
                if o is t:
                    continue
                if p in fn or fn in p:
                    scored.append((min(len(p), len(fn)) + 10, o))
                else:
                    l = _lcs(p, fn)
                    if l >= min_len:
                        scored.append((l, o))
            if not scored:
                ext.append(part)
                continue
            scored.sort(key=lambda x: -x[0])
            if len(scored) > 1 and scored[0][0] == scored[1][0]:
                ext.append(part)               # 并列，不乱连
                continue
            t["pred"].append({"id": scored[0][1]["id"], "type": "FS",
                              "lag": 0, "src": "显式-前置工作"})
            added += 1
        if ext:
            t["external_pred"] = ext
    return added


def build_tasks(rows, hdr_end, cols, mode_daily=None, year_hint=None):
    """把表体行转任务列表。mode_daily 为日格列号列表时走百分比式解析。"""
    tasks = []
    seq = 0
    cur_wbs = ""
    for r in rows[hdr_end + 1:]:
        def cell(k):
            idxs = cols.get(k) or []
            parts = [_norm(r[i]) for i in idxs if i < len(r) and _norm(r[i])]
            return " ".join(parts)

        name = cell("name")
        if mode_daily:
            if not name or SKIP_NAME.match(_flat(name)):
                continue
        else:
            if not name or SKIP_NAME.match(_flat(name)):
                continue
            # 只有序号没有名称的续行，并入上一条的备注
            if not re.search(r"[\u4e00-\u9fa5A-Za-z]", name):
                continue

        seq += 1
        no = re.sub(r"[^\d.]", "", cell("no"))
        tid = no if no else str(seq)
        wbs = cell("wbs") or cur_wbs
        if cell("wbs"):
            cur_wbs = cell("wbs")

        if mode_daily:
            # 百分比式：格内有值即视为该日有作业
            hits = []
            for ci in mode_daily:
                if ci < len(r) and _norm(r[ci]):
                    d = parse_date(rows[hdr_end][ci], year_hint)
                    if d:
                        hits.append((d, _norm(r[ci])))
            if not hits:
                continue
            start, end = hits[0][0], hits[-1][0]
            done = any("%" in v and not v.startswith("0") for _, v in hits)
            note = "按周内首末非空日推定" if len(hits) < (end - start).days + 1 else ""
            tasks.append({
                "id": tid, "name": name, "start": start.isoformat(),
                "end": end.isoformat(), "dur": _span_days(start, end),
                "qty": cell("qty"), "unit": cell("unit"), "crew": cell("crew"),
                "owner": cell("owner"), "wbs": wbs,
                "note": (cell("note") + " " + note).strip(),
                "status": "已完成" if done else "",
                "dur_src": "calc",
                "pred": [],
            })
            continue

        s_d = parse_date(cell("start"), year_hint)
        e_d = parse_date(cell("end"), year_hint)
        dur = None
        try:
            if cell("dur"):
                dur = float(re.sub(r"[^\d.]", "", cell("dur")) or 0) or None
        except ValueError:
            dur = None
        dur_given = dur
        if s_d and e_d:
            dur = _span_days(s_d, e_d)
        elif s_d and dur:
            e_d = s_d + dt.timedelta(days=int(dur) - 1)
        elif e_d and dur:
            s_d = e_d - dt.timedelta(days=int(dur) - 1)

        tasks.append({
            "id": tid, "name": name,
            "start": s_d.isoformat() if s_d else "",
            "end": e_d.isoformat() if e_d else "",
            "dur": dur,
            "qty": cell("qty"), "unit": cell("unit"), "crew": cell("crew"),
            "owner": cell("owner") or cell("status"), "wbs": wbs,
            "note": cell("note"),
            "dur_given": dur_given,
            "dur_src": "calc" if (s_d and e_d) else ("given" if dur_given else "calc"),
            "pred_raw": cell("pred"),
            "pred": [],
        })

    # 第二遍解紧前（需要 id → 任务 的映射）
    ids = set()
    for t in tasks:
        base = t["id"]
        k = 1
        while t["id"] in ids:
            k += 1
            t["id"] = "%s_%d" % (base, k)
        ids.add(t["id"])
    idmap = {t["id"]: t["id"] for t in tasks}
    for t in tasks:
        raw = t.pop("pred_raw", "")
        if raw:
            preds, left = parse_pred(raw, idmap)
            t["pred"] = preds
            if left:
                t["pred_text"] = " ".join(left)
    return tasks


# ---------------------------------------------------------------- 推断逻辑
ORDER_HINT = ["桩", "土方", "垫层", "防水", "基础", "底板", "地下室", "结构", "主体",
              "砌体", "二次结构", "抹灰", "地坪", "外墙", "屋面", "安装", "装饰",
              "竣工", "验收", "移交"]

# 任务名里常见的楼栋/区域前缀：9#楼、C7车库、某栋楼、A1北、地下车库
WBS_PAT = re.compile(
    r"^([0-9]{1,2}\s*#[^\s，,：:]{0,3}|[A-Za-z]{1,2}\d+(?:-\d+)?\s*#?(?:楼|车库|地块)?"
    r"|[A-Za-z]\d+\s*北?|[东西南北]区|地下车库|地库)")


def guess_wbs(name):
    """从任务名推楼栋/区域，用于分组，避免不同楼栋被连成一条链。"""
    m = WBS_PAT.match(_norm(name))
    return _norm(m.group(1)) if m else ""


def infer_logic(tasks):
    """无显式紧前时补关系。规则保守：只在同一楼栋/区域分组内、按日期顺序连 FS。

    跨楼栋不连——各楼栋是独立流水，只在里程碑汇合。
    返回新增关系条数。来源标 "推断-同组序"，需人工确认。
    """
    groups = {}
    for t in tasks:
        g = t.get("wbs") or guess_wbs(t.get("name") or "") or "_"
        groups.setdefault(g, []).append(t)
    added = 0
    for _, ts in groups.items():
        ts = [t for t in ts if t.get("start")]
        ts.sort(key=lambda x: (x["start"], x["end"] or ""))
        prev = None
        for t in ts:
            if prev is not None and not t["pred"]:
                t["pred"] = [{"id": prev["id"], "type": "FS", "lag": 0, "src": "推断-同组序"}]
                added += 1
            prev = t
    return added


def probe_mpp(path):
    """查 .mpp 是什么、能不能救，并给下一步动作。

    .mpp 是 OLE2 复合文档，任务表用变长编码 + 字典压缩，非公开结构。
    实测：整文件只能扫到列头文字和时间范围，扫不到一条任务名，因此不做伪解析。
    这里只做体检，让用户确认文件没坏、知道该走哪条路。
    """
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        head = f.read(8)
        f.seek(0)
        blob = f.read()
    lines = ["", "这是一份 .mpp（%.1f MB）。" % (size / 1048576.0)]
    if head[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        lines.append("文件头不是 OLE2，可能不是 Project 文件，或后缀被改过。")
    else:
        lines.append("文件头正常（OLE2 复合文档），文件没坏。")
    # 能读到什么：只认列头与「YYYY年M月D日」这类日期
    txt = re.findall(rb"(?:[\xe4-\xe9][\x80-\xbf]{2}|[A-Za-z0-9#\-\.]){2,40}", blob)
    seen, dates, heads = [], [], []
    for raw in txt:
        try:
            s = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if not s.strip() or s in seen:
            continue
        seen.append(s)
        if re.match(r"^\d{4}年\d{1,2}月\d{1,2}日$", s):
            dates.append(s)
        elif re.match(r"^[\u4e00-\u9fa5]{2,8}$", s):   # 纯中文短词才可能是列头
            heads.append(s)
    if dates:
        dates = sorted(set(dates))
        lines.append("能读到的日期范围：%s ~ %s" % (dates[0], dates[-1]))
    if heads:
        lines.append("能读到的列头：%s" % "、".join(heads[:12]))
    lines.append("任务表（任务名、层级、紧前关系）读不出来——这不是文件问题，")
    lines.append("是 .mpp 的存储结构不公开，纯 Python 无法还原。三条路，按条件选：")
    lines.append("")
    lines.append("  ① 有 MS Project：文件 → 另存为 → 格式选「XML(*.xml)」，")
    lines.append("     然后 python3 import_plan.py 导出的.xml --mspdi -o plan.json --check")
    lines.append("  ② 没有 Project：装 ProjectLibre（免费），打开 .mpp 后再另存为 XML，")
    lines.append("     后续同上。ProjectLibre 首次打开大文件会慢，耐心等。")
    lines.append("  ③ 要批量、无人值守：需装 JRE 17 与 MPXJ（开源），")
    lines.append("     java -jar mpxj-app.jar -i 文件.mpp -o 文件.xml。装 JRE 属系统级改动，需另行授权。")
    lines.append("")
    lines.append("不建议的第四条：用脚本硬扒二进制。实测只有列头，任务名一条也读不到，")
    lines.append("做出来的是假结果，会误导排程，本工具不提供。")
    return "\n".join(lines)


# ---------------------------------------------------------------- 逻辑校核
def _d(s):
    return dt.date.fromisoformat(s) if s else None


# 中国法定节假日：由 assets/calendar-cn.json 载入，载不到就退回纯周末口径
CAL = {"hol": set(), "work": set(), "on": False, "missing": []}


def pe_policy_label(p):
    """节假日口径的中文说明。不依赖 plan_engine，免得导入失败时连提示都出不来。"""
    return {"spring_festival_only": "只扣春节（工地除春节外连续施工）",
            "all_national": "扣全部法定节假日",
            "none": "不扣国家节假日"}.get(p, p)


def load_cal(d0, d1, policy="spring_festival_only"):
    """载入区间内的停工节假日与调休上班日。返回缺年份列表（可能为空）。

    policy 默认只扣春节：工地除春节外基本连续施工，元旦、清明、劳动、端午、
    中秋、国庆至多休一天，按全部法定节假日算会把工期算长得不真实。
    要用全部节假日就传 all_national；一律不扣传 none。
    """
    try:
        import plan_engine as pe
    except ImportError:
        CAL["missing"] = [d0.year]
        return CAL["missing"]
    hol_r, wrk, missing = pe.load_cn_calendar(d0, d1, policy=policy)
    hol = set()
    for a, b in hol_r:
        cur, end = pe.parse_date(a), pe.parse_date(b)
        while cur <= end:
            hol.add(cur)
            cur += dt.timedelta(days=1)
    CAL["hol"] = hol
    CAL["work"] = {pe.parse_date(x) for x in wrk}
    CAL["on"] = bool(hol_r)
    CAL["missing"] = missing
    return missing


def _workdays(s, e, rest):
    """s..e 之间的工作日数（含两端）。

    有日历：跳过法定节假日，调休上班的周末算工作日。
    无日历：只按 rest_weekdays 粗算。
    """
    if not s or not e or e < s:
        return 0
    n = 0
    d = s
    while d <= e:
        if d in CAL["hol"]:
            d += dt.timedelta(days=1)
            continue
        if d.weekday() not in rest or d in CAL["work"]:
            n += 1
        d += dt.timedelta(days=1)
    return n


def cpm_check(tasks, rest=None, skip_dur=False):
    """用用户给的日期反查逻辑矛盾，不改数据，只出清单。

    检查三类：
      1. 环（A 等 B、B 等 A）——计划必错
      2. 起点早于紧前结束（FS 违例）——说明某条日期没跟着改
      3. 工期与起止不符——有法定节假日日历按真实工作日算（容差 5%），
         载不到日历时退回纯周末口径（容差 20%），并在输出里注明是估算

    返回 [(级别, 任务id, 说明)]。
    """
    rest = set(range(7)) if rest is None else set(rest)
    issues = []
    by = {t["id"]: t for t in tasks}
    for t in tasks:
        s, e, dur = _d(t.get("start")), _d(t.get("end")), t.get("dur")
        dur_given = t.get("dur_given")
        if s and e:
            if e < s:
                issues.append(("错", t["id"], "结束早于开始：%s → %s" % (t["start"], t["end"])))
            elif dur_given and not skip_dur:
                wd = _workdays(s, e, rest)
                tol = max(1.0, float(dur_given) * 0.05) if CAL["on"] else max(2.0, float(dur_given) * 0.2)
                if wd and abs(wd - float(dur_given)) > tol:
                    basis = "按法定节假日核算" if CAL["on"] else "按纯周末估算"
                    issues.append(("疑", t["id"],
                                   "工期写 %g 天，起止间工作日为 %d 天（%s）"
                                   % (float(dur_given), wd, basis)))
        # FS 违例
        for p in t.get("pred") or []:
            pt = by.get(p["id"])
            if not pt or p["type"] != "FS":
                continue
            pe, ts = _d(pt.get("end")), s
            if pe and ts:
                need = pe + dt.timedelta(days=int(p.get("lag") or 0))
                if ts < need:
                    issues.append(("错", t["id"],
                                   "开始 %s 早于紧前「%s」结束 %s%s"
                                   % (t["start"], pt["name"][:14], pt["end"],
                                      "，搭接 %s 天" % p["lag"] if p.get("lag") else "")))

    # 环检测
    color = {}

    def dfs(n, stack):
        color[n] = 1
        stack.append(n)
        for p in (by[n].get("pred") or []):
            m = p["id"]
            if m not in by:
                continue
            if color.get(m) == 1:
                cyc = stack[stack.index(m):] if m in stack else [m]
                issues.append(("错", n, "存在循环依赖：" + " → ".join(cyc + [m])))
                return True
            if color.get(m) is None and dfs(m, stack):
                return True
        stack.pop()
        color[n] = 2
        return False

    for tid in by:
        if color.get(tid) is None:
            dfs(tid, [])
    return issues


def to_xlsx(tasks, out, title="进度计划"):
    """导出标准计划表（xlsx），供用户直接编辑或作为横道图数据源。"""
    try:
        import openpyxl
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    except ImportError:
        raise ImportError("openpyxl（写 Excel 用）")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "进度计划"
    cols = ["序号", "任务名称", "楼栋/区域", "开始", "结束", "工期(天)",
            "紧前工作", "关系来源", "工程量", "资源配置", "责任人", "备注"]
    ws.append(cols)
    thin = Side(style="thin", color="A6A6A6")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c in range(1, len(cols) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, size=10)
        cell.fill = PatternFill("solid", fgColor="DCE6F1")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = bd
    for t in tasks:
        predtxt = "; ".join("%s %s%s" % (p["id"], p["type"],
                                         ("%+g" % p["lag"]) if p.get("lag") else "")
                            for p in (t.get("pred") or []))
        srcs = sorted({p.get("src", "") for p in (t.get("pred") or []) if p.get("src")})
        ws.append([t["id"], t["name"], t.get("wbs", ""), t.get("start", ""),
                   t.get("end", ""), t.get("dur", ""), predtxt, "、".join(srcs),
                   t.get("qty", ""), t.get("crew", ""), t.get("owner", ""),
                   t.get("note", "")])
    widths = [7, 34, 12, 11, 11, 8, 18, 16, 12, 20, 9, 16]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(cols)):
        for cell in row:
            cell.border = bd
            cell.alignment = Alignment(vertical="center", wrap_text=(cell.column in (2, 10, 12)))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = "A1:%s%d" % (openpyxl.utils.get_column_letter(len(cols)), ws.max_row)
    wb.save(out)
    return ws.max_row - 1


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="把用户已有的计划文件解析成标准任务表 plan.json")
    ap.add_argument("src", help="输入文件：.xlsx/.xlsm/.csv/.docx/.xml")
    ap.add_argument("-o", "--output", "--out", dest="out", default="plan.json", help="输出 JSON（默认 plan.json）")
    ap.add_argument("--sheet", help="Excel 工作表名或序号，默认取第一个有数据的")
    ap.add_argument("--table", type=int, help="文件里第几个表格（从 0 起），docx 常用")
    ap.add_argument("--mspdi", action="store_true", help="按 MS Project MSPDI 解析（.xml）")
    ap.add_argument("--year", type=int, help="只有「6月1日」这类无年份日期时，指定年份")
    ap.add_argument("--infer", action="store_true", help="无紧前时按同组日期顺序补 FS 关系")
    ap.add_argument("--preview", action="store_true", help="打印前 15 条，便于核对")
    ap.add_argument("--map", default=None,
                    help="手工钉列，逗号分隔：name=施工项目,start=开始日期,"
                         "end=完工日期,dur=天数,pred=前置。列名认不出时用它，不靠猜")
    ap.add_argument("--check", action="store_true", help="校核逻辑矛盾（环、FS 违例、工期不符）")
    ap.add_argument("--to-xlsx", dest="to_xlsx", help="另存为标准计划表 .xlsx")
    ap.add_argument("--rest", default="5,6",
                    help="每周休息日，0=周一…6=周日，默认 5,6（周六日）")
    ap.add_argument("--holiday-policy", dest="holiday_policy",
                    default="spring_festival_only",
                    choices=["spring_festival_only", "all_national", "none"],
                    help="节假日口径：spring_festival_only 只扣春节（默认，贴合工地实际）｜"
                         "all_national 扣全部法定节假日｜none 一天不扣")
    args = ap.parse_args()

    src = os.path.abspath(args.src)
    ext = os.path.splitext(src)[1].lower()
    warnings = []

    if ext == ".mpp":
        print(probe_mpp(src), file=sys.stderr)
        return 2

    in_daily = False
    hdr_end = 0
    if args.mspdi or ext == ".xml":
        tasks = read_mspdi_tasks(src)
        kind = "mspdi"
    else:
        if ext in (".xlsx", ".xlsm"):
            tables = read_xlsx_tables(src, args.sheet)
            kind = "xlsx"
        elif ext == ".csv":
            tables = read_csv_tables(src)
            kind = "csv"
        elif ext == ".docx":
            tables = read_docx_tables(src)
            kind = "docx"
        elif ext == ".xls":
            raise ValueError("老版 .xls 读不了，请在 Excel/WPS 里另存为 .xlsx 再导入")
        else:
            raise ValueError("不认识的扩展名 %s，支持 .xlsx/.xlsm/.csv/.docx/.xml" % ext)

        if not tables:
            raise ValueError("文件里没有表格数据，确认是否选错了文件或工作表")

        # 选表：--table 指定序号；否则取第一个"有任务名列且行数>=3"的表
        if args.table is not None:
            if args.table >= len(tables):
                raise ValueError("文件里只有 %d 个表，--table 给的是 %d" % (len(tables), args.table))
            rows = tables[args.table]
            if len(tables) > 1:
                warnings.append("文件内有 %d 个表，已按 --table 取第 %d 个" % (len(tables), args.table + 1))
        else:
            rows = None
            for i, t in enumerate(tables):
                h, c, _ = detect_header(t)
                if "name" in c and len(t) - h >= 3:
                    rows = t
                    if len(tables) > 1:
                        warnings.append("文件内有 %d 个表，已取第 %d 个；如需其它表用 --table"
                                        % (len(tables), i + 1))
                    break
            if rows is None:
                rows = max(tables, key=len)

        hdr_end, cols, hdr_rows = detect_header(rows)
        if args.map:
            cols = apply_map(cols, rows[hdr_end], args.map)
            warnings.append("已按 --map 手工指定列：" + args.map)
        if "name" not in cols:
            raise ValueError("表头里找不到任务名称列。认得的名称列：%s。表头实际是：%s。"
                             "列名对不上时用 --map name=你的列名,start=…,end=…,pred=…"
                             % ("/".join(ALIASES["name"][:8]),
                                " | ".join(str(x) for x in rows[hdr_end][:8] if x)))

        # 百分比式日格：表头里有 >=3 个日期列
        dcols = date_columns(rows[hdr_end])
        mode_daily = dcols if len(dcols) >= 3 else None
        if mode_daily and "start" in cols:
            mode_daily = None          # 已有显式起止列，按普通表处理

        tasks = build_tasks(rows, hdr_end, cols, mode_daily, args.year)
        if mode_daily:
            in_daily = True
            warnings.append("识别为百分比式周计划：起止日按周内首末非空日推定，"
                            "工期为跨越天数")

    if not tasks:
        raise ValueError("解析出 0 条任务。检查表头是否在文件前 6 行内，"
                         "或数据是否在合并单元格里。")

    n_link = link_by_name(tasks)
    if n_link:
        warnings.append("按名称匹配出 %d 条前置关系（显式-前置工作），需核对" % n_link)

    if args.infer:
        n = infer_logic(tasks)
        warnings.append("已按同组日期顺序补 %d 条 FS 关系（推断-同组序），需人工确认" % n)

    no_date = [t for t in tasks if not t.get("start")]
    if no_date:
        warnings.append("%d 条任务缺开始日期，已保留任务但无法进入网络图" % len(no_date))

    ext_n = sum(len(t.get("external_pred") or []) for t in tasks)
    if ext_n:
        warnings.append("%d 条前置在计划内找不到对应任务（已记入 external_pred），"
                        "需补任务或确认为外部条件" % ext_n)

    seen_names = {}
    for t in tasks:
        k = _flat(t["name"])
        seen_names[k] = seen_names.get(k, 0) + 1
    dup = [k for k, v in seen_names.items() if v > 1]
    if dup:
        warnings.append("%d 个任务名重复出现（如「%s」），源表可能填错，已按原文保留"
                        % (len(dup), dup[0]))
        # 重名多为"选错了名称列"：表里往往还有一列更像工作内容，指一下
        if not args.map:
            cand = [(_flat(c), i) for i, c in enumerate(rows[hdr_end]) if _flat(c)]
            pick = [c for c, i in cand if i not in
                    [j for v in cols.values() for j in v]][:3]
            hint = "、".join(pick[:3])
            warnings.append("若这些重名是因为列选错了，用 --map name=列名 指定；"
                            "表头里没用上的列有：" + (hint or "（无）"))

    explicit = sum(len(t.get("pred") or []) for t in tasks)

    payload = {
        "meta": {
            "source": os.path.basename(src),
            "kind": kind,
            "parsed_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "task_count": len(tasks),
            "relation_count": explicit,
            "header_row": hdr_end + 1,
            "mode": "daily-grid" if in_daily else "table",
            "warnings": warnings,
        },
        "tasks": tasks,
    }

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print("✓ 解析 %s：%d 条任务，%d 条紧前关系" % (os.path.basename(src), len(tasks), explicit))
    for w in warnings:
        print("  · %s" % w)
    print("  已写出：%s" % os.path.abspath(args.out))

    if args.to_xlsx:
        n = to_xlsx(tasks, args.to_xlsx)
        print("  已写出表格：%s（%d 行 × 12 列）" % (os.path.abspath(args.to_xlsx), n))

    if args.check:
        rest = {int(x) for x in str(args.rest).replace("，", ",").split(",") if x.strip().isdigit()}
        ds = [_d(t.get("start")) for t in tasks if t.get("start")]
        de = [_d(t.get("end")) for t in tasks if t.get("end")]
        if ds and de:
            missing = load_cal(min(ds), max(de), args.holiday_policy)
            if CAL["on"]:
                print("  日历：%s，计入停工 %d 天、调休上班日 %d 天"
                      % (pe_policy_label(args.holiday_policy),
                         len(CAL["hol"]), len(CAL["work"])))
            if missing:
                print("  · %s 年放假安排未录入，该年按纯周末估算；"
                      "可在 assets/calendar-cn.json 补录"
                      % "、".join(str(x) for x in missing))
        issues = cpm_check(tasks, rest, skip_dur=(kind == "mspdi"))
        if not issues:
            print("  逻辑校核：未发现矛盾")
        else:
            bad = [i for i in issues if i[0] == "错"]
            guess = [i for i in issues if i[0] == "疑"]
            print("  逻辑校核：%d 处必错，%d 处待确认" % (len(bad), len(guess)))
            for lvl, tid, msg in issues[:20]:
                print("    [%s] %s %s" % (lvl, tid, msg))
            if len(issues) > 20:
                print("    …另有 %d 处，见 plan.json" % (len(issues) - 20))
            keep = [{"level": l, "task": i, "msg": m} for l, i, m in issues]
            with open(os.path.splitext(args.out)[0] + "-校核.json", "w",
                      encoding="utf-8") as f:
                json.dump(keep, f, ensure_ascii=False, indent=2)

    if args.preview:
        print("\n  %-4s %-28s %-11s %-11s %-5s %s" % ("序", "任务", "开始", "结束", "工期", "来源"))
        for t in tasks[:15]:
            src_tag = t["pred"][0]["src"] if t.get("pred") else ""
            print("  %-4s %-28s %-11s %-11s %-5s %s" % (
                t["id"], (t["name"] or "")[:26], t.get("start") or "-",
                t.get("end") or "-", t.get("dur") or "-", src_tag))
    return 0


if __name__ == "__main__":
    sys.exit(cli.run(main, "import_plan"))
