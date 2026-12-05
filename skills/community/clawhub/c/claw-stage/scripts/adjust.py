# -*- coding: utf-8 -*-
"""按项目资料提出计划调整建议（只出建议，不改用户计划）。

输入：
  施工日志（施工日志标准表式，.md/.txt 均可）——部门：施工管理，字段固定
  周例会/月报纪要（.md/.txt）——取"未完成原因"

输出 xlsx（三页）：
  1 日志台账   每条日志的部位、内容、形象进度、天气、人数、机械、问题
  2 实际进展   部位+内容 归并后，得到实际首末日期、出现天数
  3 偏差与建议 与 plan.json 对比，算滞后天数，给归因与纠偏方向

为什么要"建议"而不是直接改：日志记的是实际发生的事，计划是承诺。
两者差异应当由项目总工判断是"记错"还是"真滞后"。脚本只把差异摆出来。

用法：
  python3 adjust.py --log 日志目录 -o 日志分析.xlsx
  python3 adjust.py --log 日志目录 --plan plan.json --asof 2025-07-20 -o 分析.xlsx
"""

import argparse
import datetime as dt
import json
import os
import re
import sys

import cli

# 日期写法各家不同：施工日志标准表式 用"2026年3月5日"，Excel 导出的用 2026-03-05 / 2026/3/5，
# 有的只写"3月5日"。全都认，无年份的交由 --year 补，补不上就报错不猜。
DATE_RES = [
    re.compile(r"(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"),
    re.compile(r"(\d{4})\s*[-/.]\s*(\d{1,2})\s*[-/.]\s*(\d{1,2})(?!\d)"),
]
DATE_NOMONTH = re.compile(r"(?<!\d)(\d{1,2})\s*月\s*(\d{1,2})\s*日")
DATE_RE = DATE_RES[0]                                   # 兼容旧引用
WEATHER_RE = re.compile(r"天气\s*([^\s|｜]+)\s*气温\s*([^\s|｜]+)\s*风力\s*([^\s|｜]+)")

# 某项目日志（施工日志标准表式 表格）经文本转换后，标签与值有两种排布：
#   ①同一行  "施工部位5#楼（主楼、主楼负一层）当日工程"
#   ②上下两行 "施工部位" / "5#楼基坑"
# 两种都要认，值尾的"当日工程"是相邻单元格粘连，必须切掉。
# 字段同义词：各单位日志表头不一样，认全了才谈得上"通用"。
# 键是内部字段名，值是可能的表头写法，匹配时长词优先，避免"部位"抢了"施工部位"。
FIELD_ALIASES = {
    "施工部位": ("施工部位", "作业部位", "施工区域", "作业面", "施工地点",
                 "施工位置", "部位", "地点", "区域"),
    "施工内容": ("施工内容", "工作内容", "作业内容", "施工项目", "主要工作", "内容"),
    "形象进度": ("形象进度", "形象部位及进度", "完成情况", "进度情况", "进度"),
}
FIELD_LABELS = tuple(a for v in FIELD_ALIASES.values() for a in v)
SECTION_ALIASES = {
    "施工情况": ("当日施工情况", "今日施工情况", "施工情况记录", "施工情况"),
    "劳务班组情况": ("劳务班组情况", "劳动力情况", "人员情况", "班组情况", "劳动力"),
    "施工机械": ("施工机械", "机械设备", "主要机械", "机械情况"),
    "施工检查发现问题": ("施工检查发现问题", "检查发现问题", "存在问题", "问题记录"),
    "技术质量安全工作记录": ("技术质量安全工作记录", "技术质量", "质量安全"),
    "今日材料": ("今日材料", "材料进场", "材料情况"),
}
SECTION_ANCHORS = tuple(a for v in SECTION_ALIASES.values() for a in v)
_FLOOR = r"(?:负?\s*[0-9一二三四五六七八九十]+\s*层)?"
_ZONE = r"(?:\s*\d+\s*区)?"
LOC_RE = re.compile(
    r"(?:主楼|塔楼|裙房|车库|地下室)" + _ZONE + r"\s*" + _FLOOR +      # 主楼5层 / 车库8区 / 裙房4区3层
    r"|\d{1,2}\s*#\s*楼" + _ZONE + r"\s*" + _FLOOR +                # 5#楼 / 9#楼2区
    r"|[A-Za-z]\d+\s*地块" + _ZONE + r"\s*" + _FLOOR +
    r"|(?<!\d)\d+\s*区\s*" + _FLOOR)          # "车库8区、9区负一层"里的裸区号

BAD_WEATHER = ("雨", "雪", "暴雨", "大雨", "中雨", "雷", "冰雹", "雾", "霾", "浮尘", "扬沙")
BLOCK_WORDS = ("停工", "停止", "未施工", "无法施工", "等待图纸", "待图纸", "窝工",
               "停工待", "暂停", "未进场", "未到位", "延误")


_LABEL_TO_STD = {}
for _std, _names in FIELD_ALIASES.items():
    for _n in _names:
        _LABEL_TO_STD[_n] = _std
_ALL_LABELS = sorted(_LABEL_TO_STD, key=len, reverse=True)   # 长词优先

_SEC_TO_STD = {}
for _std, _names in SECTION_ALIASES.items():
    for _n in _names:
        _SEC_TO_STD[_n] = _std
_ALL_SEC = sorted(_SEC_TO_STD, key=len, reverse=True)


def _fields_by_line(txt):
    """取施工部位/施工内容/形象进度。

    兼容三种排布：
      ① 同一行  "施工部位5#楼（主楼、主楼负一层）当日工程"
      ② 上下两行 "施工部位" / "5#楼基坑"
      ③ 表格竖线 "| 当日工程 施工部位 | 9#楼基础 | 当日工程 施工内容 | CFG桩施工 |"
    """
    segs = []
    for ln in txt.split("\n"):
        for seg in re.split(r"[|｜]", ln):
            seg = _norm(seg)
            if seg.startswith("当日工程"):
                seg = _norm(seg[len("当日工程"):])
            if seg:
                segs.append(seg)
    out = {}
    for i, ln in enumerate(segs):
        for lab in _ALL_LABELS:
            std = _LABEL_TO_STD[lab]
            if std in out or not ln.startswith(lab):
                continue
            rest = ln[len(lab):]
            for cut in ("当日工程", "施工情况", "技术质量", "今日材料",
                        "施工部位", "施工内容", "形象进度"):
                rest = rest.split(cut)[0]
            rest = rest.strip(" 　:：|｜`-")
            if not rest and i + 1 < len(segs):
                nxt = segs[i + 1]
                if nxt != "当日工程" and not any(nxt.startswith(x) for x in _ALL_LABELS):
                    rest = nxt
            if rest and rest not in ("-", "/", "无"):
                out[std] = rest
    return out


def _sections(txt):
    """按段落锚点切分，取到下一个锚点为止；去掉"1."这类序号前缀。"""
    # 表头那一行是目录不是正文："施工情况记录（部位项目、机械作业、班组作业、
    # 施工检查发现问题等）："——里面的每个词都会被当成锚点，必须整段跳过
    heads = []
    for m in re.finditer(r"施工情况记录[（(][^）)]*[）)]", txt):
        heads.append((m.start(), m.end()))

    def _in_head(i):
        return any(a <= i < b for a, b in heads)

    pos = []
    for a in _ALL_SEC:
        i = txt.find(a)
        while i >= 0:
            if _in_head(i) or txt[i:i + len(a) + 2].startswith("施工情况记录"):
                i = txt.find(a, i + 1)
                continue
            pos.append((i, a))
            break
    pos.sort()
    out = {}
    for k, (i, a) in enumerate(pos):
        std = _SEC_TO_STD[a]
        j = pos[k + 1][0] if k + 1 < len(pos) else len(txt)
        body = txt[i + len(a):j]
        body = re.sub(r"^[\s:：.．、,，\d]+", "", body)
        body = _norm(body).strip("。 　")
        body = re.sub(r"\s*\d+\s*[.．、]\s*$", "", body).strip()   # 尾部残留的下一条序号
        if std not in out or len(body) > len(out[std]):   # 同一节被多个别名命中时取长的
            out[std] = body
    return out


def _workers(labor, whole):
    """分班组人数求和。'混凝土工21人，钢筋工24人，管理人员10人' → 工人55、管理10。"""
    pairs = re.findall(r"([\u4e00-\u9fa5]{1,8}?)\s*(\d+)\s*人", labor or "")
    teams, total, mgr = [], 0, 0
    for k, n in pairs:
        n = int(n)
        if "管理" in k:
            mgr = max(mgr, n)
        elif k in ("工人", "总人数", "合计"):
            total = max(total, n)
        else:
            teams.append("%s%d" % (k, n))
            total += n
    hit = bool(teams) or bool(re.search(r"\d+\s*人", labor or ""))
    if not total:
        m = re.search(r"工人\s*(\d+)\s*人", whole or "")
        if m:
            total = int(m.group(1))
            hit = True
    return (total if hit else None), (mgr if mgr else None), "、".join(teams)


def _crews(body):
    """把"车库8区（轴号）基础、主楼5层（轴号）顶板养护2人；塔楼1区6层架体搭设18人"拆成工序条目。

    做法：先按分号断句 → 去掉括号里的轴号（纯噪声）→ 按顿号切片 →
    每片剥出部位（车库/主楼/裙房/塔楼/N#楼+楼层）→ 剩下的当动作。
    一句话里多个部位共用一个动作时合并成一条，人数记在句级，不按条目摊分。
    """
    out = []
    for sent in re.split(r"[；;\n]+", body or ""):
        sent = _norm(sent).strip("。 ")
        if not sent:
            continue
        m = re.search(r"(\d+)\s*人\s*$", sent)
        n = int(m.group(1)) if m else None
        core = sent[:m.start()] if m else sent
        core = re.sub(r"[（(][^）)]*[）)]", "", core)      # 轴号不参与识别
        frags = [f.strip(" ，,") for f in re.split(r"[、，]", core) if f.strip(" ，,")]
        pairs = []
        for f in frags:
            locs = LOC_RE.findall(f)
            act = f
            for loc in locs:
                act = act.replace(loc, "")
            act = re.sub(r"^[\s\d.．、]+|[\s\d.．、]+$", "", act)
            if locs:
                pairs.append(["、".join(locs), act])
            elif act:
                if pairs:
                    pairs[-1][1] = (pairs[-1][1] + "、" + act).strip("、")
                else:
                    pairs.append(["", act])
        if not pairs:
            continue
        acts = [p[1] for p in pairs if p[1]]
        if len(pairs) > 1 and len(acts) <= 1:
            out.append({"loc": "、".join(p[0] for p in pairs if p[0]),
                        "act": acts[0] if acts else "", "n": n})
        else:
            for k, (loc, act) in enumerate(pairs):
                out.append({"loc": loc, "act": act[:40],
                            "n": n if (k == len(pairs) - 1 or len(pairs) == 1) else None})
    return out


def _norm(s):
    if s is None:
        return ""
    s = str(s)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    for ch in ("\u3000", "\xa0", "\u200b", "\r"):
        s = s.replace(ch, "")
    return s.strip()


def read_text(p):
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with open(p, encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise ValueError("文件编码无法识别：%s（请另存为 UTF-8）" % p)


def split_blocks(text):
    """按日期行切块。日志一天一块，块头是日期。"""
    lines = text.split("\n")
    blocks, cur = [], None
    for ln in lines:
        m = DATE_RE.search(ln)
        if m:
            if cur:
                blocks.append(cur)
            try:
                d = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                cur = None
                continue
            cur = {"date": d, "lines": [ln]}
        elif cur is not None:
            cur["lines"].append(ln)
    if cur:
        blocks.append(cur)
    return blocks


def parse_block(b, src):
    txt = "\n".join(b["lines"])
    one = txt.replace("\n", " ")
    rec = {"date": b["date"].isoformat(), "src": src}
    fld = _fields_by_line(txt)
    rec["part"] = fld.get("施工部位", "")
    rec["content"] = fld.get("施工内容", "")
    rec["progress"] = fld.get("形象进度", "")
    sec = _sections(txt)
    rec["situation"] = sec.get("施工情况", "")
    rec["labor"] = sec.get("劳务班组情况", "")
    rec["crews"] = _crews(rec["situation"])
    n_worker, n_mgr, teams = _workers(rec["labor"], one)
    rec["workers"] = n_worker
    rec["managers"] = n_mgr
    rec["teams"] = teams
    m = WEATHER_RE.search(one)
    rec["weather"] = _norm(m.group(1)) if m else ""
    rec["temp"] = _norm(m.group(2)) if m else ""
    rec["wind"] = _norm(m.group(3)) if m else ""
    mach = sec.get("施工机械", "")
    for cut in ("施工检查", "技术质量", "今日材料", "劳务班组"):
        if cut in mach:
            mach = mach.split(cut)[0]
    mach = re.sub(r"[\s　|｜]*\d+\s*[.．、]\s*$", "", mach.strip(" 　|｜"))
    rec["machine"] = mach[:30]
    prob = sec.get("施工检查发现问题", "").strip("。 ")
    rec["problem"] = "" if prob in ("无", "/", "-", "无。") else prob[:40]
    # 判定是否受阻
    hit = [w for w in BLOCK_WORDS if w in one]
    rec["blocked"] = "、".join(hit)
    bad = [w for w in BAD_WEATHER if w in rec["weather"]]
    rec["weather_risk"] = "、".join(bad)
    return rec


TEXT_EXT = (".md", ".txt")
TABLE_EXT = (".xlsx", ".xlsm", ".csv")
DOCX_EXT = (".docx",)


def _table_rows(path):
    """把表格型日志读成二维文本。xlsx/xlsm/csv/docx 都转成同样的形态。"""
    ext = os.path.splitext(path)[1].lower()
    rows = []
    if ext == ".csv":
        import csv
        for enc in ("utf-8-sig", "gbk", "gb18030"):
            try:
                with open(path, encoding=enc, newline="") as f:
                    return [[_norm(c) for c in r] for r in csv.reader(f)]
            except UnicodeDecodeError:
                continue
        raise ValueError("CSV 编码无法识别")
    if ext in (".xlsx", ".xlsm"):
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise ImportError("openpyxl（读 xlsx 用）")
        wb = load_workbook(path, data_only=True, read_only=True)
        try:
            for ws in wb.worksheets:
                for row in ws.iter_rows(values_only=True):
                    rows.append(["" if c is None else str(c) for c in row])
        finally:
            wb.close()
        return rows
    if ext == ".docx":
        import import_plan as ip
        for t in ip.read_docx_tables(path):
            rows.extend(t)
        return rows
    raise ValueError("不支持的表格格式：%s" % ext)


def _date_in(cell, year=None):
    """格子里的日期。返回 date 或 None。"""
    v = _norm(cell)
    if not v:
        return None
    for rx in DATE_RES:
        m = rx.search(v)
        if m:
            try:
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            except ValueError:
                return None
    if year:
        m = DATE_NOMONTH.search(v)
        if m:
            try:
                return dt.date(year, int(m.group(1)), int(m.group(2)))
            except ValueError:
                return None
    return None


def table_to_blocks(rows, year=None):
    """表格日志 → 文本块。返回 [{"date":..., "lines":[...]}]，与文本日志同构。

    表头能认就按表头取列（部位/内容/人数/进度）；认不出就按位置：
    日期列之后第一个非空格＝部位，第二个＝内容。宁可少填，不错填。
    """
    if not rows:
        return []
    # 表头：前 8 行里含字段名的行
    hdr_i, cols = -1, {}
    for i, r in enumerate(rows[:8]):
        hit = {}
        for j, c in enumerate(r):
            for lab in _ALL_LABELS:
                if c and (c == lab or c.startswith(lab)):
                    hit.setdefault(_LABEL_TO_STD[lab], j)
                    break
            if c and ("日期" in c or "时间" in c):
                hit.setdefault("_date", j)
            if c and ("人数" in c or "工人" in c or "出勤" in c):
                hit.setdefault("_crew", j)
        if len(hit) >= 2:
            hdr_i, cols = i, hit
            break

    blocks = []
    for r in rows[(hdr_i + 1) if hdr_i >= 0 else 0:]:
        # 日期：优先表头指的那列，否则扫全行
        d = None
        if "_date" in cols and cols["_date"] < len(r):
            d = _date_in(r[cols["_date"]], year)
        if d is None:
            for c in r:
                d = _date_in(c, year)
                if d:
                    break
        if d is None:
            continue
        lines = []
        if cols:
            def g(k):
                j = cols.get(k)
                return _norm(r[j]) if j is not None and j < len(r) else ""
            if g("施工部位"):
                lines.append("施工部位" + g("施工部位"))
            if g("施工内容"):
                lines.append("施工内容" + g("施工内容"))
            if g("形象进度"):
                lines.append("形象进度" + g("形象进度"))
            if "_crew" in cols and g("_crew"):
                lines.append("劳务班组情况" + g("_crew"))
        else:
            # 无表头：按位置取，跳过日期格
            rest = [c for c in r if c and _date_in(c, year) is None]
            if rest:
                lines.append("施工部位" + rest[0])
            if len(rest) > 1:
                lines.append("施工内容" + rest[1])
            if len(rest) > 2 and re.search(r"\d+\s*人", rest[2]):
                lines.append("劳务班组情况" + rest[2])
        if lines:
            blocks.append({"date": d, "lines": lines})
    return blocks


def load_logs(paths, year=None):
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                for f in fs:
                    if f.lower().endswith(TEXT_EXT + TABLE_EXT + DOCX_EXT):
                        files.append(os.path.join(root, f))
        else:
            files.append(p)
    recs = []
    for p in files:
        ext = os.path.splitext(p)[1].lower()
        try:
            if ext in TABLE_EXT + DOCX_EXT:
                blocks = table_to_blocks(_table_rows(p), year)
                if not blocks:
                    print("  · %s 里没找到日期列，按文本再试一次" % os.path.basename(p),
                          file=sys.stderr)
                    for b in split_blocks(read_text(p) if ext in TEXT_EXT else ""):
                        blocks.append(b)
            else:
                blocks = split_blocks(read_text(p))
            for b in blocks:
                recs.append(parse_block(b, os.path.basename(p)))
        except Exception as exc:                      # noqa: BLE001
            print("  · 跳过 %s：%s" % (os.path.basename(p), exc), file=sys.stderr)
    # 同一天同部位同内容的重复页（月日志与日报并存时常见）只留一条
    seen, uniq = set(), []
    for r in recs:
        if not (r["part"] or r["content"] or r["progress"]):
            continue
        k = (r["date"], _flat(r["part"]), _flat(r["content"]))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(r)
    uniq.sort(key=lambda r: r["date"])
    return uniq, len(files)


def _flat(s):
    return re.sub(r"[\s\-—_/、,.，。:：()（）\[\]【】%#]+", "", _norm(s))


def load_plan(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["tasks"]


LOU_RE = re.compile(r"(\d{1,2}\s*#\s*楼|[A-Za-z]\d+\s*#?\s*车库|[A-Za-z]\d+\s*地块)")


def _building(s):
    m = LOU_RE.search(_norm(s).replace("＃", "#"))
    return re.sub(r"\s+", "", m.group(1)) if m else ""


def match_task(rec, tasks):
    """部位+内容 配计划任务。

    两级：①文字覆盖率 ≥0.45 视为同名任务；②否则按楼栋回退（该楼仅一条任务时），
    并标 match="楼栋回退"，提示"计划内容与日志不一致"，供人判断是滞后还是改了做法。
    """
    key = _flat(rec["part"] + rec["content"])
    if not key:
        return None, 0.0, ""
    best, score = None, 0.0
    for t in tasks:
        fn = _flat(t["name"])
        if not fn:
            continue
        hit = sum(1 for i in range(len(fn) - 1) if fn[i:i + 2] in key)
        s = hit / max(1, len(fn) - 1)
        if s > score:
            best, score = t, s
    if best and score >= 0.45:
        return best, round(score, 2), "文字匹配"
    b = _building(rec["part"] + rec["content"])
    if b:
        cands = [t for t in tasks if _building(t["name"]) == b]
        if len(cands) == 1:
            return cands[0], round(score, 2), "楼栋回退"
    return None, round(score, 2), ""


def audit(recs):
    """日志本身的质量检查。不改数据，只列问题，供人判断是否补录或勘误。

    查四类：年份越界、日期缺口、关键字段空缺、人数与内容自相矛盾。
    先排掉年份笔误，再算缺口，否则一天写错年份会刷出上百条假缺口。
    """
    issues = []
    if not recs:
        return issues
    from collections import Counter
    all_d = sorted(dt.date.fromisoformat(r["date"]) for r in recs)
    main_y = Counter(d.year for d in all_d).most_common(1)[0][0]
    for r in recs:
        if dt.date.fromisoformat(r["date"]).year != main_y:
            issues.append(("疑", r["date"], "年份与本批日志不符（本批以 %d 年为主），"
                                          "核对是否笔误" % main_y))
    # ① 日期缺口（只用主流年份）
    dates = sorted(d for d in all_d if d.year == main_y)
    ds = set(dates)
    gaps, cur = [], dates[0]
    while cur <= dates[-1]:
        if cur not in ds:
            gaps.append(cur.isoformat())
        cur += dt.timedelta(days=1)
    for g in gaps:
        issues.append(("缺", g, "该日无日志记录，需确认是否漏记或未施工"))
    # ② 关键字段空缺
    for r in recs:
        miss = [k for k in ("part", "content") if not r.get(k)]
        if miss:
            issues.append(("缺", r["date"], "缺少 %s" % "、".join(
                {"part": "施工部位", "content": "施工内容"}[k] for k in miss)))
    # ③ 人数与内容矛盾：写了实质施工内容却记 0 人
    for r in recs:
        if r.get("workers") == 0 and r.get("content") and "停工" not in r["content"]:
            issues.append(("疑", r["date"],
                           "施工内容为「%s」但记 0 人，核对班组记录" % r["content"][:16]))
    return issues


def analyze(recs, tasks, asof):
    """按任务归并实际首末日，算偏差。"""
    rows = []
    if not tasks:
        return rows
    asof = dt.date.fromisoformat(asof) if isinstance(asof, str) else asof
    for t in tasks:
        hits = [r for r in recs if r.get("_task") == t["id"]]
        if not hits:
            continue
        d0 = dt.date.fromisoformat(min(h["date"] for h in hits))
        d1 = dt.date.fromisoformat(max(h["date"] for h in hits))
        plan_end = t.get("end") or ""
        lag = None
        if plan_end and asof:
            pe = dt.date.fromisoformat(plan_end)
            if d1 > pe or (asof > pe and hits):
                lag = (max(asof, d1) - pe).days
        wrisk = sorted({h["weather_risk"] for h in hits if h["weather_risk"]})
        blocked = sorted({h["blocked"] for h in hits if h["blocked"]})
        rows.append({
            "id": t["id"], "name": t["name"],
            "plan": "%s ~ %s" % (t.get("start", "-"), plan_end or "-"),
            "actual": "%s ~ %s" % (d0.isoformat(), d1.isoformat()),
            "days": len(hits), "lag": lag,
            "weather": "、".join(wrisk), "blocked": "、".join(blocked),
            "workers": max([h["workers"] for h in hits if h["workers"]] or [0]),
            "how": hits[0].get("_how", ""),
            "log_text": "；".join(sorted({(h["part"] + " " + h["content"]).strip()
                                         for h in hits}))[:60],
        })
    rows.sort(key=lambda r: (-(r["lag"] or 0)))
    return rows


def write_xlsx(recs, rows, out, asof, issues=None):
    try:
        import openpyxl
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        raise ImportError("openpyxl（写 Excel 用）")

    wb = openpyxl.Workbook()
    thin = Side(style="thin", color="A6A6A6")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="DCE6F1")

    def sheet(ws, cols, data, widths):
        ws.append(cols)
        for c in range(1, len(cols) + 1):
            cell = ws.cell(row=1, column=c)
            cell.font = Font(bold=True, size=10)
            cell.fill = head_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = bd
        for r in data:
            ws.append(r)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(cols)):
            for cell in row:
                cell.border = bd
                cell.alignment = Alignment(vertical="center")
        ws.freeze_panes = "A2"

    ws1 = wb.active
    ws1.title = "日志台账"
    sheet(ws1,
          ["日期", "施工部位", "施工内容", "形象进度", "天气", "气温", "风力",
           "工人", "管理", "班组明细", "机械", "检查问题", "受阻",
           "当日工序（部位｜工序｜人数）", "来源文件"],
          [[r["date"], r["part"], r["content"], r["progress"], r["weather"],
            r["temp"], r["wind"], r["workers"] if r["workers"] is not None else "",
            r["managers"] or "", r["teams"], r["machine"],
            r["problem"], r["blocked"],
            "\n".join("%s｜%s｜%s" % (c["loc"] or "—", c["act"] or "—",
                                      ("%d人" % c["n"]) if c["n"] else "—")
                       for c in r["crews"]),
            r["src"]] for r in recs],
          [11, 16, 24, 10, 9, 11, 9, 6, 6, 22, 18, 18, 10, 40, 20])

    ws2 = wb.create_sheet("实际进展")
    if rows:
        sheet(ws2, ["任务号", "计划任务", "计划起止", "实际起止", "记录天数",
                    "最高投入人数", "天气影响", "受阻情形", "匹配方式", "日志记载内容"],
              [[r["id"], r["name"], r["plan"], r["actual"], r["days"],
                r["workers"] or "", r["weather"], r["blocked"],
                r["how"], r["log_text"]] for r in rows],
              [8, 30, 22, 22, 9, 12, 12, 14, 10, 34])
    else:
        ws2.append(["未提供 plan.json，或日志未能匹配到计划任务"])

    if issues:
        ws4 = wb.create_sheet("日志质量")
        sheet(ws4, ["级别", "日期", "问题说明"],
              [[lv, d, t] for lv, d, t in issues], [7, 12, 60])

    ws3 = wb.create_sheet("偏差与建议")
    if rows:
        data = []
        for r in rows:
            if not r["lag"]:
                continue
            if r["weather"]:
                cause = "环境因素（%s）" % r["weather"]
                act = "核天气记录，若属不可抗力按合同办理工期顺延；否则在次周计划内补回"
            elif r["blocked"]:
                cause = "受阻（%s）" % r["blocked"]
                act = "查清受阻原因，明确责任方，纳入下周计划纠偏并留书面记录"
            else:
                cause = "待定（日志无异常记录）"
                act = "核对日志与实际进度，确认是记录滞后还是真滞后"
            data.append([r["id"], r["name"], r["plan"], r["actual"],
                         r["lag"], cause, act, ""])
        sheet(ws3, ["任务号", "任务", "计划起止", "实际起止", "滞后天数",
                    "初判归因", "纠偏方向", "责任人（待填）"],
              data, [8, 30, 22, 22, 9, 26, 46, 14])
        note = ws3.cell(row=ws3.max_row + 2, column=1)
        note.value = ("说明：归因按日志自动初判，仅为提示。最终归因须按项目实际在"
                      "「劳动力/机械/材料/设备供应/施工措施/环境/图纸变更/双优化/资金/质量/安全」"
                      "十一类中选定。统计基准日 %s。" % (asof or "未指定"))
    else:
        ws3.append(["未提供 plan.json，无法比对偏差"])

    wb.save(out)


def main():
    ap = argparse.ArgumentParser(description="按施工日志分析实际进展，输出计划调整建议")
    ap.add_argument("--log", required=True, nargs="+",
                    help="日志文件或目录（.md/.txt/.xlsx/.csv/.docx 均可混放）")
    ap.add_argument("--year", type=int, default=None,
                    help="日志里只有'3月5日'没有年份时，用这个年份补")
    ap.add_argument("--plan", help="plan.json（由 import_plan.py 生成）")
    ap.add_argument("--asof", help="统计基准日 YYYY-MM-DD，默认取日志最晚日期")
    ap.add_argument("--audit", action="store_true",
                    help="检查日志本身：日期缺口、年份笔误、字段空缺、人数矛盾")
    ap.add_argument("-o", "--output", "--out", dest="out", default="日志与计划偏差.xlsx", help="输出 xlsx")
    args = ap.parse_args()

    recs, nfile = load_logs(args.log, args.year)
    if not recs:
        raise ValueError("没有解析到任何日志记录。确认是施工日志标准表式 施工日志，"
                         "且含「2025年5月12日」这类日期行。")

    tasks = []
    if args.plan:
        tasks = load_plan(args.plan)
        for r in recs:
            t, s, how = match_task(r, tasks)
            r["_task"] = t["id"] if t else None
            r["_score"] = s
            r["_how"] = how
        hit = sum(1 for r in recs if r["_task"])
        print("✓ 日志 %d 条（%d 个文件），匹配到计划任务 %d 条（%.0f%%）"
              % (len(recs), nfile, hit, 100.0 * hit / len(recs)))
    else:
        print("✓ 日志 %d 条（%d 个文件），未提供 --plan，只出日志台账" % (len(recs), nfile))

    issues = audit(recs) if args.audit else []
    if issues:
        n_miss = sum(1 for i in issues if i[0] == "缺")
        n_doubt = sum(1 for i in issues if i[0] == "疑")
        print("  日志自检：缺 %d 处、疑 %d 处" % (n_miss, n_doubt))
        for lv, d, t in issues[:10]:
            print("    [%s] %s %s" % (lv, d, t))
        if len(issues) > 10:
            print("    …另 %d 条见「日志质量」页" % (len(issues) - 10))

    asof = args.asof or recs[-1]["date"]
    rows = analyze(recs, tasks, asof)
    write_xlsx(recs, rows, args.out, asof, issues)

    bad = [r for r in rows if r["lag"]]
    print("  统计基准日：%s" % asof)
    if rows:
        print("  可比对任务 %d 条，其中滞后 %d 条" % (len(rows), len(bad)))
    for r in bad[:8]:
        print("    · %s 滞后 %d 天（%s）" % (r["name"][:22], r["lag"],
                                         r["weather"] or r["blocked"] or "原因待查"))
    print("  已写出：%s" % os.path.abspath(args.out))
    return 0


if __name__ == "__main__":
    sys.exit(cli.run(main, "adjust"))
