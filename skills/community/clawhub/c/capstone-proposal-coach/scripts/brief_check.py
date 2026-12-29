#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毕业设计任务书（Assignment Brief）硬性要求提取与开题计划对照（纯标准库，只读不改原文件）。

用途：把学校/导师下发的任务书里的硬性规定动作（义务词句子、数字约束、指定交付物）逐条拆出来；
若给出 --plan（开题报告/计划文本），启发式核对每条要求在开题中是否有对应表述，防止漏做任务书规定项。

边界：这是离线文本关键词与数值信号的启发式自查，不是语义证明；「未检出」只代表计划里没出现对应词或数值，
须由学生对照任务书原文人工确认。绝不代写开题内容。

退出码约定：
  0  正常完成（默认 WARN 不阻断）
  1  指定 --strict 且存在疑似未覆盖 WARN
  2  输入/用法错误（文件不存在、格式不支持或任务书提取不到要求条目）；不抛 traceback
"""
import argparse
import json
import os
import re
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

DEFAULT_LANG = "en"

L = {
    "zh": {
        "title": "任务书硬性要求提取与开题对照报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "brief": "任务书文件", "plan": "开题计划文件",
        "missing": "文件不存在：{p}", "ext": "不支持的文件格式：{p}（支持 .md / .txt / .docx）",
        "empty": "未从任务书中提取到含义务词的硬性要求条目（请确认文档包含「必须/应/不少于/提交」等表述）：{p}",
        "sec_req": "任务书提取到的硬性要求清单",
        "no_plan_note": "未指定 --plan，仅输出要求提取清单；加 --plan ./开题报告.docx 可做逐条覆盖对照。",
        "shortfall": "计划中的数值可能低于/高于任务书门槛（BRIEF_NUM_SHORTFALL）",
        "hit": "计划中检出对应信号", "miss": "计划中未检出明显对应信号（请人工核对是否漏写）",
        "BRIEF_PLAN_GAP": "开题计划疑似未覆盖此任务书硬要求（启发式提示，非最终结论）",
        "quant": "数字约束",
        "summary_no_plan": "汇总：提取硬性要求 {n} 条（未做计划对照）",
        "summary_plan": "汇总：硬性要求 {n} 条 / 检出对应信号 {hit} 条 / 疑似未覆盖 {miss} 条 / WARN {warn}",
        "grade_hint": "硬要求中的指定交付物与量化指标建议在开题「研究内容/技术指标/进度安排」中原词对应出现，方便导师核对。",
    },
    "en": {
        "title": "Assignment Brief Requirements & Proposal Coverage Check",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "brief": "Brief file", "plan": "Plan file",
        "missing": "File not found: {p}", "ext": "Unsupported format: {p} (supports .md / .txt / .docx)",
        "empty": "No obligation statements found in the brief (look for 'must/shall/required/at least/submit'): {p}",
        "sec_req": "Hard requirements extracted from brief",
        "no_plan_note": "No --plan given; listing requirements only. Pass --plan ./proposal.docx for coverage mapping.",
        "shortfall": "Numeric threshold mismatch (BRIEF_NUM_SHORTFALL)",
        "hit": "Signal found in plan", "miss": "No matching signal found in plan (verify manually)",
        "BRIEF_PLAN_GAP": "Requirement from the brief appears uncovered in the proposal plan (heuristic hint only)",
        "quant": "Numeric constraint",
        "summary_no_plan": "Summary: {n} hard requirement(s) extracted (plan check not run)",
        "summary_plan": "Summary: {n} requirements / {hit} with matching signals / {miss} potential gap(s) / WARN {warn}",
        "grade_hint": "Repeat deliverable names and numeric thresholds from the brief verbatim in your proposal objectives and milestones.",
    },
}

OBLIGATION_ZH = re.compile(r"(必须|应当|应完成|应能|须|不得|至少|不少于|要求|提交|完成|包含|不少于)")
OBLIGATION_EN = re.compile(r"\b(must|shall|required|should|at least|no fewer than|submit|submitting|deliver|include|expected to|minimum)\b", re.I)

# 常见交付物/主题概念词典：(规范键, 中文匹配正则, 英文匹配正则)
CONCEPTS = [
    ("proposal", r"开题|立项", r"\bproposal\b|\bproject\s+brief\b"),
    ("midterm", r"中期|期中", r"\bmid-?term\b|\binterim\b|\bprogress\s+report\b"),
    ("report", r"论文|毕业设计说明|报告", r"\bthesis\b|\bdissertation\b|\bfinal\s+report\b|\bproject\s+report\b|\breport\b"),
    ("code", r"代码|源码|程序|软件", r"\bsource\s+code\b|\bcode\b|\brepository\b|\bimplementation\b"),
    ("literature", r"文献|综述|参考文献", r"\bliterature\b|\breferences\b|\bbibliography\b|\bcitations?\b"),
    ("testing", r"测试|实验|验证|指标", r"\btest(?:ing|s)?\b|\bexperiment(?:s|al)?\b|\bevaluation\b|\bmetrics?\b"),
    ("prototype", r"原型|样机|实物|系统", r"\bprototype\b|\bworking\s+(?:demo|system)\b|\bsystem\b"),
    ("ethics", r"伦理|知情同意|隐私", r"\bethics?\b|\binformed\s+consent\b|\bdata\s+protection\b"),
    ("poster", r"海报", r"\bposter\b"),
    ("video", r"视频|演示录像", r"\bvideo\b|\brecording\b"),
    ("presentation", r"答辩|汇报|演示", r"\bpresentation\b|\bviva\b|\bdefense\b|\bdemo\b"),
    ("log", r"日志|周报|会议纪要", r"\blogbook\b|\bweekly\s+log\b|\bmeeting\s+minutes\b"),
]

RX_MIN_ZH = re.compile(r"(?:不少于|至少|不低于|最少)\D{0,5}?(\d+(?:\.\d+)?)")
RX_MAX_ZH = re.compile(r"(?:不超过|不多于|最多|不高于|控制在)\D{0,5}?(\d+(?:\.\d+)?)")
RX_CMP = re.compile(r"(>=|≤|≥|<=)\s*(\d+(?:\.\d+)?)")
RX_UNIT_NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(字|词|页|篇|周|个月|weeks?|words?|pages?|references?|papers?|features?|modules?)", re.I)
RX_MIN_EN = re.compile(r"(?:at\s+least|no\s+fewer\s+than|minimum\s+of)\s+(\d+(?:\.\d+)?)", re.I)
RX_MAX_EN = re.compile(r"(?:no\s+more\s+than|not\s+exceeding|up\s+to|maximum\s+of)\s+(\d+(?:\.\d+)?)", re.I)
RX_WEEK_BY = re.compile(r"(?:by\s+week|week)\s+(\d+)", re.I)


def extract_num_specs(text):
    """提取量化约束 [(op, val_float, raw_str)]；op 为 min / max / exact。"""
    out = []
    for rx, op in ((RX_MIN_ZH, "min"), (RX_MIN_EN, "min"), (RX_MAX_ZH, "max"), (RX_MAX_EN, "max")):
        for m in rx.finditer(text):
            out.append((op, float(m.group(1)), m.group(1)))
    for m in RX_CMP.finditer(text):
        op = "min" if m.group(1) in (">=", "≥") else "max"
        out.append((op, float(m.group(2)), m.group(2)))
    for m in RX_UNIT_NUM.finditer(text):
        unit = m.group(2).lower()
        # bare unit numbers like "15 篇" are minimums when preceded by 参考文献 or cited near min; treat >=100 units as min too
        before = text[max(0, m.start() - 12):m.start()]
        if re.search(r"(?:不少于|至少|至少\s*|minimum|least)$", before):
            continue  # already captured by RX_MIN_*
        op = "min" if (unit in ("字", "词", "words", "references", "papers", "篇") or m.group(1) and float(m.group(1)) >= 100) else "exact"
        out.append((op, float(m.group(1)), m.group(1)))
    for m in RX_WEEK_BY.finditer(text):
        out.append(("exact", float(m.group(1)), m.group(1)))
    # deduplicate by (op, raw)
    seen, res = set(), []
    for op, v, raw in out:
        if (op, raw) not in seen:
            seen.add((op, raw))
            res.append((op, v, raw))
    return res[:5]


STOP_EN = {"this", "that", "with", "from", "your", "must", "shall", "should", "their", "have", "will", "into", "them", "they", "each", "project", "student", "report", "include", "required"}


class BriefError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


def read_text_units(path):
    if not os.path.isfile(path):
        raise BriefError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".markdown", ".txt"):
        with open(path, "rb") as f:
            raw = f.read()
        for enc in ("utf-8-sig", "gb18030"):
            try:
                txt = raw.decode(enc)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise BriefError("ext", path)
        lines = []
        for ln in txt.splitlines():
            s = ln.strip()
            if s and not s.startswith("|--"):
                s = re.sub(r"^#{1,6}\s+", "", s)
                lines.append(s)
        return lines
    if ext == ".docx":
        try:
            with zipfile.ZipFile(path) as zf:
                data = zf.read("word/document.xml")
        except Exception:
            raise BriefError("ext", path)
        w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        root = ET.fromstring(data)
        return ["".join(t.text or "" for t in p.iter(w + "t")).strip() for p in root.iter(w + "p") if "".join(t.text or "" for t in p.iter(w + "t")).strip()]
    raise BriefError("ext", path)


NUM_LINE_RX = re.compile(r"^\s*(?:\d+[.、)]|\(\d+\)|（\d+）|[①-⑩]|[-*•]|\b(?:\d+\.\d+)\b)\s*")


def extract_requirements(path, lang):
    lines = read_text_units(path)
    raw_reqs = []
    for s in lines:
        if re.match(r"^#{1,3}\s", s) and len(s) < 20:
            continue
        clean = NUM_LINE_RX.sub("", s).strip()
        if len(clean) < 8:
            continue
        has_num = bool(NUM_LINE_RX.match(s))
        is_obl = bool(OBLIGATION_ZH.search(clean) or OBLIGATION_EN.search(clean))
        if is_obl and (has_num or len(clean) >= 14):
            raw_reqs.append(clean)
        elif has_num and len(clean) >= 18:
            # numbered task-book list items are deliverable specs even when phrased tersely
            if re.search(r"(交付|提交|设计|实现|撰写|完成|报告|论文|代码|deliver|submit|design|implement|write|develop)", clean, re.I):
                raw_reqs.append(clean)
    # deduplicate identical strings preserving order
    seen = set()
    uniq = []
    for r in raw_reqs:
        if r not in seen:
            seen.add(r)
            uniq.append(r)
    if not uniq:
        raise BriefError("empty", path)

    reqs = []
    for i, text in enumerate(uniq, 1):
        concepts = []
        for key, zrx, erx in CONCEPTS:
            if re.search(zrx, text) or re.search(erx, text, re.I):
                concepts.append(key)
        specs = extract_num_specs(text)
        nums = [raw for _op, _v, raw in specs]
        # english content words (for plans with English text)
        en_words = [w.lower() for w in re.findall(r"\b[A-Za-z][a-z]{3,}\b", text) if w.lower() not in STOP_EN][:6]
        # chinese 2-4 gram keywords from long tokens (rough segmentation via common suffixes)
        zh_terms = re.findall(r"[\u4e00-\u9fff]{2,6}(?:系统|设计|模块|算法|模型|报告|论文|方案|功能|指标|数据|测试)", text)[:4]
        reqs.append({
            "id": f"B{i}", "text": text, "concepts": concepts, "numbers": nums, "numSpecs": specs,
            "enWords": en_words, "zhTerms": zh_terms,
        })
    return reqs


def match_plan(req, plan_lines, lang):
    full = "\n".join(plan_lines)
    full_low = full.lower()
    reasons = []
    # numeric constraint check: threshold-aware (min/max direction + unit pool)
    num_specs = req.get("numSpecs") or []
    num_shortfall = False
    num_missing = False
    plan_nums_all = [float(x) for x in re.findall(r"(?<!\d)(\d+(?:\.\d+)?)(?!\d)", full)]
    word_nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:字|词|words?)", full, re.I)]
    ref_nums = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:篇|references?|papers?)", full, re.I)]
    for op, val, raw in num_specs:
        if re.search(r"(?<!\d)" + re.escape(raw) + r"(?!\d)", full):
            continue
        txt_i = req["text"]
        if any(k in txt_i for k in ("字", "词", "words")) and val >= 50:
            pool = word_nums
        elif any(k in txt_i for k in ("篇", "文献", "reference", "papers")):
            pool = ref_nums
        else:
            pool = plan_nums_all
        if pool and ((op == "min" and max(pool) >= val) or (op == "max" and min(pool) <= val)):
            continue  # plan proposes a figure meeting the threshold (e.g. 18000 for >=15000)
        if pool and op in ("min", "max"):
            num_shortfall = True
        else:
            num_missing = True
    if not (num_shortfall or num_missing):
        reasons.append("number")
    # concept hits (same concept dictionary on plan text)
    plan_concepts = set()
    for key, zrx, erx in CONCEPTS:
        if re.search(zrx, full) or re.search(erx, full, re.I):
            plan_concepts.add(key)
    shared_c = [c for c in req["concepts"] if c in plan_concepts]
    if shared_c:
        reasons.append("concepts")
    # en words: need >=2 distinct specific words or 1 if no other signal
    en_hits = [w for w in req["enWords"] if w in full_low]
    if len(en_hits) >= 2:
        reasons.append("words")
    # zh specific terms (substring or 2-char overlap of the head noun)
    zh_hit = False
    for t in req["zhTerms"]:
        if t in full:
            zh_hit = True
        elif len(t) >= 4 and t[:2] in full and t[-2:] in full:
            zh_hit = True
    if zh_hit:
        reasons.append("terms")

    # Decision: numeric thresholds must be satisfied and topic context must align
    if num_shortfall:
        covered = False
        reasons.append("num_shortfall")
    elif num_missing:
        covered = False
        reasons.append("num_missing")
    elif num_specs:
        covered = ("number" in reasons and ("concepts" in reasons or "terms" in reasons or "words" in reasons))
    else:
        covered = ("concepts" in reasons or "terms" in reasons or "words" in reasons)
    return covered, reasons


def run_check(brief_path, plan_path=None, lang=DEFAULT_LANG):
    T = L[lang]
    reqs = extract_requirements(brief_path, lang)
    plan_lines = read_text_units(plan_path) if plan_path else None
    items = []
    gaps = 0
    for r in reqs:
        covered = None
        shortfall = False
        if plan_lines is not None:
            covered, why = match_plan(r, plan_lines, lang)
            shortfall = "num_shortfall" in why
            if not covered:
                gaps += 1
        items.append({**r, "covered": covered, "numShortfall": shortfall})
    summary = {
        "total": len(items),
        "checkedPlan": plan_lines is not None,
        "gaps": gaps if plan_lines is not None else 0,
        "warn": gaps if plan_lines is not None else 0,
        "fail": 0,
    }
    return {"summary": summary, "requirements": items, "briefLabel": os.path.basename(brief_path), "planLabel": os.path.basename(plan_path) if plan_path else ""}


def format_text(rep, lang):
    T = L[lang]
    s = rep["summary"]
    out = [f"# {T['title']}", "", f"- {T['brief']}: {rep['briefLabel']}"]
    if rep["planLabel"]:
        out.append(f"- {T['plan']}: {rep['planLabel']}")
    out.append("")
    out.append(f"## {T['sec_req']} ({s['total']})")
    for it in rep["requirements"]:
        nums_s = (f" | {T['quant']}: {', '.join(it['numbers'])}" if it["numbers"] else "")
        if s["checkedPlan"]:
            st = T["hit"] if it["covered"] else T["miss"]
            tag = "OK" if it["covered"] else ("WARN BRIEF_NUM_SHORTFALL" if it.get("numShortfall") else "WARN BRIEF_PLAN_GAP")
            st_txt = (T["shortfall"] if it.get("numShortfall") else st)
            out.append(f"- [{tag}] {it['id']}: {it['text']}{nums_s} -> {st_txt}")
        else:
            out.append(f"- {it['id']}: {it['text']}{nums_s}")
    out.append("")
    if s["checkedPlan"]:
        out.append("- " + T["grade_hint"])
        out.append(T["summary_plan"].format(n=s["total"], hit=s["total"] - s["gaps"], miss=s["gaps"], warn=s["warn"]))
    else:
        out.append("- " + T["no_plan_note"])
        out.append(T["summary_no_plan"].format(n=s["total"]))
    return "\n".join(out) + "\n"



import csv as _csv
import datetime as _dt

LEDGER_ZH = {
    "title": "进度承诺台账离线核查报告（导师四色风险）",
    "ledger": "台账文件", "today": "核查基准日", "defense": "答辩日期", "not_given": "未提供",
    "days": "天", "risk": "风险等级",
    "risk_label": {
        "red": "红警 RED（距答辩不足 6 周且核心未通：立即评估最小可答辩系统）",
        "orange": "橙警 ORANGE（落后 >2 周或连续 2 次未完成承诺：启动砍功能预案）",
        "yellow": "黄警 YELLOW（落后 ≤2 周：点名并要求重新排期）",
        "green": "绿警 GREEN（正常：里程碑内）",
    },
    "RISK_RED": "触发红警：距答辩 <6 周（不足 42 天）且核心项未有效交付",
    "RISK_ORANGE": "触发橙警：最大落后超过 14 天，或最近已兑现/已逾期序列连续未完成承诺 ≥2 次",
    "RISK_YELLOW": "触发黄警：存在到期未交付承诺，最大逾期 1–14 天",
    "RISK_GREEN": "未触发黄/橙/红条件，按里程碑正常推进",
    "LEDGER_EVIDENCE_MISSING": "声明完成但验收物为空或仍是占位符，按未完成计入承诺核查（验收靠验收物不靠口头）",
    "LEDGER_OVERDUE": "逾期未交付承诺项（导师须追问原因并要求给出新日期+验收物）",
    "LEDGER_NO_DEFENSE_DATE": "未提供 --defense 答辩日期，无法核查「距答辩 <6 周且核心未通」红警条件",
    "LEDGER_DEFENSE_PASSED": "基准日已超过给定答辩日期，请核对 --today / --defense 是否填错",
    "LEDGER_NO_DUE_COL": "台账缺少截止日（due）列：无法计算逾期天数，仅按明确状态统计未完成承诺",
    "LEDGER_NO_EVIDENCE_COL": "台账没有「验收物」列，本次未做无证据降级；建议加验收物列落实口头无效原则",
    "LEDGER_BAD_DATE": "存在无法解析的日期单元格（要求 YYYY-MM-DD 完整日期），该行未参与逾期天数计算",
    "action_title": "按风险等级必须给出的规定动作（不是安慰，是动作）",
    "actions": {
        "red": "【红警处置】1) 立即与学生敲定「最小可答辩系统」（只保 Must 核心闭环，先问核心哪一环还没通）；2) 列出明确砍掉/降级为非演示项的功能清单并写进台账；3) 按剩余天数重排新里程碑（每条带具体日期+验收物），下次对话先验这批验收物。",
        "orange": "【橙警处置】启动砍功能预案：保 Must 主线，砍/缓 Should 加分项；对所有失信未完成项逐条重新排期（新截止日 + 可验收物），并追问卡点属于硬件/驱动/逻辑哪一层。",
        "yellow": "【黄警处置】点名逾期未交付项，要求学生给出重新排期日期（哪天交、交什么验收物）；同步检查未到期项是否有被拖累的风险。",
        "green": "【正常推进】保持现有节奏；每次对话继续先过台账三问，核对「有效交付」必须带验收物。",
    },
    "stats_fmt": "承诺总数 {total} | 有效交付（含验收物） {done} | 失信未完成 {failed} | 最大逾期 {delay} 天 | 最近序列连续未完成 {consec} 次 | 核心未通 {core}",
    "sec_items": "逐条承诺核查结果（only 有效交付才算完成）",
    "summary_fmt": "Summary: FAIL {fail} / WARN {warn} / INFO {info}",
    "ledger_empty": "台账中未解析到可核查的承诺记录行（需要表头 + 承诺事项/状态行）：{p}",
    "bad_date_arg": "--today / --defense 日期格式非法，请使用 YYYY-MM-DD：{p}",
}

LEDGER_EN = {
    "title": "Progress Ledger Offline Check Report (Four-Tier Mentor Risk)",
    "ledger": "Ledger file", "today": "As-of date", "defense": "Defense date", "not_given": "not set",
    "days": "days", "risk": "Risk level",
    "risk_label": {
        "red": "RED ALERT (<6 weeks to defense AND core not working: cut down to minimum defensible system)",
        "orange": "ORANGE (>2 weeks behind OR >=2 consecutive missed commitments: activate feature-cut plan)",
        "yellow": "YELLOW (<=2 weeks behind: call out and reschedule)",
        "green": "GREEN (on track within milestones)",
    },
    "RISK_RED": "RED risk triggered: fewer than 42 days to defense and core deliverables are not effectively completed",
    "RISK_ORANGE": "ORANGE risk triggered: max overdue delay >14 days, or >=2 consecutive missed commitments",
    "RISK_YELLOW": "YELLOW risk triggered: overdue undelivered commitments with max delay 1-14 days",
    "RISK_GREEN": "No yellow/orange/red trigger fired; progressing within milestones",
    "LEDGER_EVIDENCE_MISSING": "Marked done but evidence/artifact cell is empty or placeholder; counted as incomplete (evidence, not words)",
    "LEDGER_OVERDUE": "Overdue undelivered commitment (mentor must ask why and require a new date + concrete artifact)",
    "LEDGER_NO_DEFENSE_DATE": "No --defense date given; cannot evaluate the '<6 weeks to defense' RED condition",
    "LEDGER_DEFENSE_PASSED": "As-of date is past the given defense date; check --today / --defense",
    "LEDGER_NO_DUE_COL": "Ledger lacks a due-date column: overdue days cannot be computed; only explicit status is used",
    "LEDGER_NO_EVIDENCE_COL": "Ledger has no evidence/artifact column; done claims were not downgraded, consider adding one",
    "LEDGER_BAD_DATE": "Unparseable date cell found (use full YYYY-MM-DD); overdue days skipped for that row",
    "action_title": "Mandatory mentor actions for this risk level",
    "actions": {
        "red": "RED protocol: 1) Agree on the minimum defensible system (keep Must core loop only; identify which core link is still broken); 2) Write down explicitly cut/de-scoped features in the ledger; 3) Rebuild a day-by-day milestone plan to defense where every item has a date and verifiable artifact; check those artifacts first next session.",
        "orange": "ORANGE protocol: Start feature-cut plan — protect Must scope, cut/defer Should items; reschedule every missed commitment with a new due date and concrete artifact, and pin the blocker to hardware, driver, or logic layer.",
        "yellow": "YELLOW protocol: Call out overdue items; require rescheduled dates and concrete artifacts (what is delivered on which day); check whether upcoming milestones are now threatened.",
        "green": "GREEN protocol: Keep current pace; run the three ledger questions every session and verify artifacts, not verbal claims.",
    },
    "stats_fmt": "Total {total} | effectively done (with artifact) {done} | missed commitments {failed} | max overdue {delay} days | consecutive missed {consec} | core unfinished {core}",
    "sec_items": "Per-commitment check (only effective completion counts as done)",
    "summary_fmt": "Summary: FAIL {fail} / WARN {warn} / INFO {info}",
    "ledger_empty": "No checkable commitment rows parsed from ledger (need header + commitment/status rows): {p}",
    "bad_date_arg": "Invalid --today / --defense date; use YYYY-MM-DD: {p}",
}

LEDGER_TEXT = {"zh": LEDGER_ZH, "en": LEDGER_EN}

L_DONE_RX = re.compile(
    r"(已完成|完成|已交付|已验收|已通过|done|complete[sd]?|pass(?:ed)?|yes|true|\bok\b)", re.I)
L_NOT_DONE_RX = re.compile(
    r"(未完成|未通过|没做完|未做完|进行中|部分|延期|推迟|卡住|受阻|pending|in\s*progress|partial|not\s+done|unfinished|blocked|delayed|failed|\bno\b)", re.I)
L_EXPLICIT_FAIL_RX = re.compile(
    r"(未完成|未通过|没做完|未做完|失败|卡住|受阻|延期|failed|not\s+done|unfinished|blocked)", re.I)
L_PLACEHOLDER_RX = re.compile(r"(待补|待定|tbd|todo|【需|\[fill)", re.I)
L_CORE_YES_RX = re.compile(r"(是|yes|^y$|^1$|true|核心|必做|must)", re.I)


def _ledger_done(status):
    s = (status or "").strip()
    if not s or L_NOT_DONE_RX.search(s):
        return False
    return bool(L_DONE_RX.search(s))


def _parse_iso_day(text):
    s = (text or "").strip()
    m = re.search(r"((?:19|20)\d{2})[-/.年](\d{1,2})[-/.月](\d{1,2})日?", s)
    if not m:
        return None
    try:
        return _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _ledger_col(headers, exacts, subs):
    norm = [h.strip().lower() for h in headers]
    for ex in exacts:
        for i, h in enumerate(norm):
            if h == ex.lower():
                return i
    for sub in subs:
        for i, h in enumerate(norm):
            if sub.lower() in h:
                return i
    return None


def read_ledger_records(path, lang, today):
    if not os.path.isfile(path):
        raise BriefError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".csv", ".md", ".markdown", ".txt"):
        raise BriefError("ext", path)
    with open(path, "rb") as f:
        raw = f.read()
    txt = None
    for enc in ("utf-8-sig", "gb18030"):
        try:
            txt = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if txt is None:
        raise BriefError("ext", path)
    table = []
    if ext == ".csv":
        for row in _csv.reader(txt.splitlines()):
            cells = [c.strip() for c in row]
            if not cells or all(not c for c in cells):
                continue
            if all(set(c) <= set("-: ") for c in cells):
                continue
            table.append(cells)
    else:
        for ln in txt.splitlines():
            s = ln.strip()
            if s.startswith("|") and s.endswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(set(c) <= set("-: ") for c in cells):
                    continue
                table.append(cells)
    if len(table) < 2:
        raise BriefError("ledger_empty", path)
    headers = table[0]
    c_item = _ledger_col(headers, ["commitment", "承诺事项", "承诺", "任务", "事项", "里程碑", "item", "task", "milestone"], ["承诺", "任务", "commitment", "task"])
    c_due = _ledger_col(headers, ["due", "截止日", "截止日期", "deadline", "due date"], ["截止", "due", "deadline"])
    c_st = _ledger_col(headers, ["status", "状态", "完成情况"], ["状态", "status"])
    c_ev = _ledger_col(headers, ["evidence", "artifact", "验收物", "交付物", "证据", "proof"], ["验收物", "证据", "evidence", "artifact"])
    c_core = _ledger_col(headers, ["core", "核心", "关键", "key"], ["核心", "core"])
    c_gate = _ledger_col(headers, ["gate", "关卡", "阶段", "stage"], ["关卡", "gate"])
    if c_item is None or c_st is None:
        raise BriefError("ledger_empty", path)
    out = []
    for r in table[1:]:
        def cell(idx):
            return r[idx] if (idx is not None and idx < len(r)) else ""
        item = cell(c_item)
        st = cell(c_st)
        due_raw = cell(c_due)
        due = _parse_iso_day(due_raw) if due_raw else None
        bad_due = bool(due_raw and due is None)
        if not item and not st:
            continue
        done = _ledger_done(st)
        ev = cell(c_ev)
        ev_missing = bool(done and c_ev is not None and (not ev.strip() or L_PLACEHOLDER_RX.search(ev)))
        eff_done = bool(done and not ev_missing)
        explicit_fail = bool(L_EXPLICIT_FAIL_RX.search(st)) and not done
        # failed commitment: not effectively done AND (past due OR explicitly marked failed/not-done)
        is_failed = (not eff_done) and (explicit_fail or (due is not None and due < today))
        out.append({
            "commitment": item, "due": due.isoformat() if due else "", "dueObj": due, "status": st,
            "evidence": ev, "evidenceMissing": ev_missing, "effectiveDone": eff_done,
            "failedCommit": bool(is_failed), "badDue": bad_due,
            "core": bool(L_CORE_YES_RX.search(cell(c_core))) if c_core is not None else False,
            "gate": cell(c_gate),
        })
    if not out:
        raise BriefError("ledger_empty", path)
    return out, {"due": c_due is not None, "evidence": c_ev is not None, "core": c_core is not None, "gate": c_gate is not None}




def run_ledger_check(ledger_path, lang, today_str="", defense_str="", core_unfinished_flag=False, fail_on="red"):
    T = LEDGER_TEXT[lang]
    today = _parse_iso_day(today_str) if today_str else _dt.date.today()
    if today is None:
        raise BriefError("bad_date_arg", today_str)
    defense = _parse_iso_day(defense_str) if defense_str else None
    if defense_str and defense is None:
        raise BriefError("bad_date_arg", defense_str)
    rows, cols = read_ledger_records(ledger_path, lang, today)
    days_to_def = (defense - today).days if defense else None
    issues = []

    def add(level, code, msg):
        issues.append({"level": level, "code": code, "msg": msg})

    overdue_items = [r for r in rows if r["failedCommit"] and r["dueObj"] is not None and r["dueObj"] < today]
    overdue_days_list = [(today - r["dueObj"]).days for r in overdue_items]
    max_delay = max(overdue_days_list) if overdue_days_list else 0
    done_count = sum(1 for r in rows if r["effectiveDone"])
    failed_count = sum(1 for r in rows if r["failedCommit"])
    # consecutive missed: walk backwards over decided commitments (done or failed), skipping future in-progress rows
    decided = [r for r in rows if r["effectiveDone"] or r["failedCommit"]]
    consec = 0
    for r in reversed(decided):
        if r["failedCommit"]:
            consec += 1
        else:
            break
    if cols["core"]:
        core_unfin = any((not r["effectiveDone"]) and r["core"] for r in rows)
    elif cols["gate"]:
        core_unfin = any((not r["effectiveDone"]) and ("3" in r["gate"] or "中期" in r["gate"] or "midterm" in r["gate"].lower()) for r in rows)
    else:
        core_unfin = False
    if core_unfinished_flag:
        core_unfin = True

    if not cols["due"]:
        add("WARN", "LEDGER_NO_DUE_COL", T["LEDGER_NO_DUE_COL"])
    if not cols["evidence"]:
        add("WARN", "LEDGER_NO_EVIDENCE_COL", T["LEDGER_NO_EVIDENCE_COL"])
    bad_due_n = sum(1 for r in rows if r["badDue"])
    if bad_due_n:
        add("WARN", "LEDGER_BAD_DATE", T["LEDGER_BAD_DATE"] + ("（" if lang == "zh" else " (") + str(bad_due_n) + (" 处）" if lang == "zh" else ")"))
    if days_to_def is None:
        add("WARN", "LEDGER_NO_DEFENSE_DATE", T["LEDGER_NO_DEFENSE_DATE"])
    elif days_to_def < 0:
        add("WARN", "LEDGER_DEFENSE_PASSED", T["LEDGER_DEFENSE_PASSED"])
    ev_miss_n = sum(1 for r in rows if r["evidenceMissing"])
    if ev_miss_n:
        detail = "; ".join(r["commitment"][:28] for r in rows if r["evidenceMissing"])[:120]
        add("WARN", "LEDGER_EVIDENCE_MISSING", T["LEDGER_EVIDENCE_MISSING"] + (": " if lang == "en" else "：") + detail)
    for r in overdue_items[:6]:
        od = (today - r["dueObj"]).days
        add("WARN", "LEDGER_OVERDUE", T["LEDGER_OVERDUE"] + (": " if lang == "en" else "：") + f"{r['commitment'][:36]}（{r['due']}，{od} {T['days']}）" if lang == "zh" else f"{r['commitment'][:36]} (due {r['due']}, {od} {T['days']} overdue)")

    if days_to_def is not None and days_to_def < 42 and core_unfin:
        level = "red"
    elif max_delay > 14 or consec >= 2:
        level = "orange"
    elif max_delay >= 1:
        level = "yellow"
    else:
        level = "green"

    risk_code = {"red": "RISK_RED", "orange": "RISK_ORANGE", "yellow": "RISK_YELLOW", "green": "RISK_GREEN"}[level]
    if level == "green":
        r_level = "INFO"
    elif level == "yellow":
        r_level = "WARN"
    elif level == "orange":
        r_level = "FAIL" if fail_on == "orange" else "WARN"
    else:
        r_level = "INFO" if fail_on == "none" else "FAIL"
    add(r_level, risk_code, T[risk_code])
    s = {"fail": sum(1 for i in issues if i["level"] == "FAIL"),
         "warn": sum(1 for i in issues if i["level"] == "WARN"),
         "info": sum(1 for i in issues if i["level"] == "INFO")}
    pub_items = [{k: v for k, v in r.items() if k != "dueObj"} for r in rows]
    return {
        "mode": "ledger", "today": today.isoformat(),
        "defenseDate": defense.isoformat() if defense else "", "daysToDefense": days_to_def,
        "summary": s,
        "risk": {"level": level, "label": T["risk_label"][level], "maxDelayDays": max_delay,
                 "consecutiveMissed": consec, "coreUnfinished": core_unfin, "daysToDefense": days_to_def},
        "stats": {"total": len(rows), "effectiveDone": done_count, "failedCommitments": failed_count},
        "action": T["actions"][level],
        "issues": issues, "items": pub_items,
        "ledgerLabel": os.path.basename(ledger_path),
    }


def format_ledger_text(rep, lang):
    T = LEDGER_TEXT[lang]
    out = [f"# {T['title']}", ""]
    out.append(f"- {T['ledger']}: {rep['ledgerLabel']}")
    out.append(f"- {T['today']}: {rep['today']}")
    dd = rep["daysToDefense"]
    dd_s = (f"{rep['defenseDate']}（距答辩 {dd} 天）" if lang == "zh" else f"{rep['defenseDate']} ({dd} days to defense)") if rep["defenseDate"] else T["not_given"]
    out.append(f"- {T['defense']}: {dd_s}")
    out.append(f"- {T['risk']}: {rep['risk']['level'].upper()} — {rep['risk']['label']}")
    out.append("")
    for i in rep["issues"]:
        out.append(f"- [{i['level']}][{i['code']}] {i['msg']}")
    out.append("")
    out.append(f"## {T['action_title']}")
    out.append("- " + rep["action"])
    st = rep["stats"]; rk = rep["risk"]
    out.append("- " + T["stats_fmt"].format(total=st["total"], done=st["effectiveDone"], failed=st["failedCommitments"],
               delay=rk["maxDelayDays"], consec=rk["consecutiveMissed"], core=rk["coreUnfinished"]))
    out.append("")
    s = rep["summary"]
    out.append(T["summary_fmt"].format(fail=s["fail"], warn=s["warn"], info=s["info"]))
    return "\n".join(out) + "\n"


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
    ap = argparse.ArgumentParser(description="任务书硬要求提取与开题对照 / Assignment brief & proposal coverage checker (stdlib only)")
    ap.add_argument("brief", nargs="?", default="", help="任务书文件路径（.docx/.md/.txt）")
    ap.add_argument("--plan", default="", help="可选：开题报告/计划文件路径，用于逐条覆盖对照")
    ap.add_argument("--ledger", default="", help="进度承诺台账（.csv/.md 表格），离线核查四色风险（与任务书模式互斥）")
    ap.add_argument("--ledger-demo", nargs="?", const="ok", default="", choices=["ok", "red"], help="运行随包进度台账演示（ok=正常绿警，red=红警示例；固定基准日 2026-04-01 可复现）")
    ap.add_argument("--today", default="", help="台账核查基准日 YYYY-MM-DD（默认系统今天）")
    ap.add_argument("--defense", default="", help="答辩日期 YYYY-MM-DD（用于计算距答辩周数与红警）")
    ap.add_argument("--core-unfinished", action="store_true", help="显式声明核心功能尚未跑通（无 Core 列时用于红警判定）")
    ap.add_argument("--fail-on", default="red", choices=["red", "orange", "none"], help="台账风险达到哪一档返回退出码 1（默认 red：红警退出 1，橙黄为 WARN）")
    ap.add_argument("--demo", action="store_true", help="使用随包示例任务书与开题计划演示")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="存在疑似未覆盖 WARN 时返回退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时打印完整堆栈")
    args = ap.parse_args(argv)
    T = L[args.lang]
    try:
        if args.ledger or args.ledger_demo:
            if args.ledger_demo:
                base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
                is_red_demo = args.ledger_demo == "red"
                if args.lang == "en":
                    cands = (["demo_ledger_red_en.csv", "demo_ledger_red.csv"] if is_red_demo else ["demo_ledger_en.csv", "demo_ledger.csv"])
                else:
                    cands = ["demo_ledger_red.csv", "demo_ledger_red_en.csv"] if is_red_demo else ["demo_ledger.csv", "demo_ledger_en.csv"]
                lpath = next(os.path.join(base, c) for c in cands if os.path.isfile(os.path.join(base, c)))
            else:
                lpath = args.ledger
            t_arg = args.today or ("2026-04-01" if args.ledger_demo else "")
            d_arg = args.defense or ("2026-04-20" if args.ledger_demo else "")
            _guard_out(args.out, [lpath], args.force, err_cls=BriefError)
            rep = run_ledger_check(lpath, args.lang, today_str=t_arg, defense_str=d_arg,
                                   core_unfinished_flag=args.core_unfinished, fail_on=args.fail_on)
            rc = 1 if (rep["summary"]["fail"] > 0 or (args.strict and rep["summary"]["warn"] > 0)) else 0
            text = (json.dumps(rep, ensure_ascii=False, indent=2) + "\n") if args.format == "json" else format_ledger_text(rep, args.lang)
            if args.out:
                atomic_write(args.out, text)
                if args.format != "json":
                    text += "\n[OUT] " + os.path.abspath(args.out) + "\n"
            sys.stdout.write(text)
            return rc
        if args.demo:
            base = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "examples"))
            brief = os.path.join(base, "demo_brief.md")
            plan = args.plan or os.path.join(base, "demo_plan.md")
        else:
            brief = args.brief
            if not brief:
                sys.stderr.write("[ERROR] " + T["missing"].format(p="-") + "\n")
                return 2
            plan = args.plan or None
        _guard_out(args.out, [brief, plan or ""], args.force, err_cls=BriefError)
        rep = run_check(brief, plan, args.lang)
        rc = 1 if (args.strict and rep["summary"]["warn"] > 0) else 0
        text = (json.dumps(rep, ensure_ascii=False, indent=2) + "\n") if args.format == "json" else format_text(rep, args.lang)
        if args.out:
            atomic_write(args.out, text)
            if args.format != "json":
                text += f"\n[OUT] {os.path.abspath(args.out)}\n"
        sys.stdout.write(text)
        return rc
    except BriefError as e:
        if args.debug:
            raise
        if e.kind in ('out_source', 'out_exists'):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + T[e.kind].format(p=e.detail) + '\n')
            return 2
        if e.kind == "ledger_empty":
            msg = LEDGER_TEXT[args.lang]["ledger_empty"].format(p=e.detail)
        elif e.kind == "bad_date_arg":
            msg = LEDGER_TEXT[args.lang]["bad_date_arg"].format(p=e.detail)
        else:
            msg = T.get(e.kind, T["missing"]).format(p=e.detail)
        sys.stderr.write("[ERROR] " + msg + "\n")
        return 2
    except Exception as e:  # noqa: BLE001
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
