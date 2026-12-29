#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""答辩问答演练「复练池」离线追踪器（纯标准库、不联网、无隐藏状态文件）。

规则（与 SKILL.md 中英口径一致，全部按整数总分精确判定，不做 0.5 分四舍五入）：
  - 三维各打整数 1–5 分（结论清晰 / 证据扎实 / 没埋雷），总分 = a+b+c（满分 15）
  - 入池：总分 < 9（即精确均值 < 3.0）或任一轴 <= 2
  - 在池期间：单次达标 = 总分 >= 12（均值 >= 4.0）且最低轴分 >= 4（无轴 <= 3）
  - 出池：在池状态下连续 2 次考核单次达标（未达标的考核会把连续计数清零）
  - 复练优先级：池内按最近一次总分从低到高排序（最薄弱的先练）

输入：历史成绩 CSV（每行一次考核），列名兼容：
  题号/题目/问题/question/qid（必需，短编号如 Q1）；
  轮次/round（必需，正整数）；结论/conclusion、证据/evidence、没埋雷/mines（必需，1–5 整数）。
  同一题同一轮出现多行时取文件中最后一条并给 WARN DUP_ROUND（方便把更正行直接追加到 CSV 末尾）。

退出码：
  0 运行成功（复练池非空也返回 0，除非指定 --fail-if-pool 或 --strict 下有 WARN）
  1 指定 --fail-if-pool 且当前复练池非空，或 --strict 下存在 WARN
  2 输入/用法错误（文件不存在、缺列、分数非 1–5 整数、--add 参数不全或非法）；不抛 traceback
"""
import argparse
import csv
import io
import json
import os
import sys
import tempfile
import re
import zipfile
import xml.etree.ElementTree as ET

DEFAULT_LANG = "en"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEMO_FILE = os.path.join(SCRIPT_DIR, "..", "examples", "demo_drill_history.csv")

HEADERS = ["题号", "轮次", "结论", "证据", "没埋雷"]

MSG = {
    "zh": {
        "title": "答辩演练复练池追踪报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "refs_title": "引用文献短板自测清单（检验「引用但不熟」）",
        "missing": "找不到文件：{p}",
        "ext": "复练记录仅支持 .csv 文件：{p}",
        "encoding": "CSV 编码无法识别（请另存为 UTF-8）：{p}",
        "header": "缺少必需列（需有：题号、轮次、结论、证据、没埋雷）：{detail}",
        "row": "第 {row} 行数据非法（{detail}）：分数须为 1–5 整数、轮次为正整数",
        "add_arg": "--add 需同时给出合法 --round（正整数）与 --scores（3 个 1–5 整数，如 4,4,5），且需指定明确的 CSV 路径（不能与 --demo 默认路径混用写回）",
        "empty": "历史记录为空（没有任何有效考核行）：{p}",
        "fix": "修正示例：python scripts/drill_tracker.py --demo",
        "log_label": "记录文件",
        "sec_pool": "当前复练池（薄弱优先）",
        "pool_empty": "空（没有需要复练的题目）",
        "sec_q": "逐题状态",
        "in_pool": "在池",
        "not_pool": "不在池",
        "streak": "连续达标 {s} 次",
        "fix_add_done": "已原子写入成绩记录（UTF-8）：{p}",
    },
    "en": {
        "title": "Mock-Defense Re-drill Pool Tracker",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "refs_title": "Citation Familiarity Self-Check (find cited-but-not-understood refs)",
        "missing": "File not found: {p}",
        "ext": "Drill log must be a .csv file: {p}",
        "encoding": "Cannot decode CSV (please save as UTF-8): {p}",
        "header": "Missing required columns (question, round, conclusion, evidence, no-mines): {detail}",
        "row": "Invalid row {row} ({detail}): scores must be integers 1-5 and round a positive integer",
        "add_arg": "--add requires a positive --round, --scores with 3 integers in 1-5 (e.g. 4,4,5), and an explicit CSV path (cannot write back to --demo default)",
        "empty": "Log has no valid drill attempts: {p}",
        "fix": "Try: python scripts/drill_tracker.py --demo --lang en",
        "log_label": "Log file",
        "sec_pool": "Current re-drill pool (weakest first)",
        "pool_empty": "Empty (no questions currently need re-drilling)",
        "sec_q": "Per-question status",
        "in_pool": "in pool",
        "not_pool": "not in pool",
        "streak": "consecutive cleared = {s}",
        "fix_add_done": "Atomically wrote drill log (UTF-8): {p}",
    },
}


def disp_path(p):
    ap = os.path.abspath(p)
    try:
        rel = os.path.relpath(ap)
        if not rel.startswith(".."):
            return rel.replace("\\", "/")
    except ValueError:
        pass
    return os.path.basename(p)


class DrillError(Exception):
    def __init__(self, kind, detail="", row=0):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail
        self.row = row


def read_csv_rows(path):
    if not os.path.isfile(path):
        raise DrillError("missing", path)
    if os.path.splitext(path)[1].lower() != ".csv":
        raise DrillError("ext", path)
    with open(path, "rb") as f:
        raw = f.read()
    text = None
    for enc in ("utf-8-sig", "gb18030"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise DrillError("encoding", path)
    return [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]


def _pick_col(headers, keys):
    for k in keys:
        for i, h in enumerate(headers):
            if k in h:
                return i
    return None


def _parse_axis(s):
    s = s.strip()
    if not s.isdigit():
        raise ValueError(s)
    v = int(s)
    if v < 1 or v > 5:
        raise ValueError(s)
    return v


def parse_log(path, lang):
    rows = read_csv_rows(path)
    if not rows:
        raise DrillError("header", path)
    headers = [c.strip().lower() for c in rows[0]]
    c_q = _pick_col(headers, ["题号", "题目", "问题", "question", "qid"])
    c_r = _pick_col(headers, ["轮次", "round"])
    c_a1 = _pick_col(headers, ["结论", "conclusion"])
    c_a2 = _pick_col(headers, ["证据", "evidence"])
    c_a3 = _pick_col(headers, ["没埋雷", "埋雷", "mines", "mine"])
    if None in (c_q, c_r, c_a1, c_a2, c_a3):
        raise DrillError("header", path)
    recs = []
    for idx, cells in enumerate(rows[1:], 2):
        def cell(ci):
            return cells[ci].strip() if ci is not None and ci < len(cells) else ""
        qid = cell(c_q)
        try:
            rs = cell(c_r)
            if not rs.isdigit() or int(rs) < 1:
                raise ValueError(rs)
            rnd = int(rs)
            a1, a2, a3 = _parse_axis(cell(c_a1)), _parse_axis(cell(c_a2)), _parse_axis(cell(c_a3))
        except ValueError:
            raise DrillError("row", (f"题号={qid or '-'}" if lang == "zh" else f"qid={qid or '-'}"), row=idx)
        if not qid:
            raise DrillError("row", ("题号为空" if lang == "zh" else "empty question id"), row=idx)
        recs.append({"qid": qid, "round": rnd, "a": (a1, a2, a3), "seq": idx})
    return recs


def compute(recs, lang):
    # 同一 (题号, 轮次) 取文件内最后一条并记 WARN
    latest = {}
    dup_warns = []
    for r in recs:
        key = (r["qid"], r["round"])
        if key in latest:
            dup_warns.append(key)
        latest[key] = r
    issues = []
    for qid, rnd in dup_warns:
        msg_d = (f"{qid} 第 {rnd} 轮记录了多次，已按最后一条覆盖前一次" if lang == "zh"
                 else f"{qid} round {rnd} appeared multiple times; using the last entry")
        issues.append({"level": "WARN", "code": "DUP_ROUND", "msg": msg_d})
    by_q = {}
    for r in latest.values():
        by_q.setdefault(r["qid"], []).append(r)
    questions = []
    pool = []
    for qid in sorted(by_q.keys()):
        attempts = sorted(by_q[qid], key=lambda x: (x["round"], x["seq"]))
        in_pool = False
        streak = 0
        ever = False
        exits = 0
        events = []
        last = None
        for a in attempts:
            s1, s2, s3 = a["a"]
            tot = s1 + s2 + s3
            mn = min(s1, s2, s3)
            collapsed = (tot < 9 or mn <= 2)
            good_round = (tot >= 12 and mn >= 4)
            last = (a["round"], tot, a["a"], good_round)
            if not in_pool:
                if collapsed:
                    in_pool = True
                    streak = 0
                    ever = True
                    events.append("enter")
                else:
                    streak = 0
                    events.append("clear_or_borderline_out")
            else:
                if good_round:
                    streak += 1
                    if streak >= 2:
                        in_pool = False
                        streak = 0
                        exits += 1
                        events.append("exit_cleared")
                    else:
                        events.append("cleared_1_of_2")
                else:
                    streak = 0
                    events.append("relapse" if collapsed else "streak_reset")
        qinfo = {
            "qid": qid,
            "attempts": len(attempts),
            "inPool": in_pool,
            "everEntered": ever,
            "clearedExits": exits,
            "streak": streak,
            "lastRound": last[0],
            "lastTotal": last[1],
            "lastScores": list(last[2]),
            "events": events,
        }
        questions.append(qinfo)
        if in_pool:
            pool.append(qinfo)
    pool.sort(key=lambda q: (q["lastTotal"], q["qid"]))
    warns = sum(1 for i in issues if i["level"] == "WARN")
    return {"summary": {"fail": 0, "warn": warns, "info": 1, "poolCount": len(pool)},
            "pool": [q["qid"] for q in pool], "questions": questions, "issues": issues}


def format_text(rep, lang, path_label, wrote_note=None):
    L = MSG[lang]
    out = [f"# {L['title']}", "", f"- {L['log_label']}: {path_label}"]
    if wrote_note:
        out.append(f"- {wrote_note}")
    for i in rep["issues"]:
        out.append(f"- [{i['level']}][{i['code']}] {i['msg']}")
    out.append("")
    out.append(f"## {L['sec_pool']}: {', '.join(rep['pool']) if rep['pool'] else L['pool_empty']}")
    out.append(f"## {L['sec_q']} ({len(rep['questions'])})")
    for q in rep["questions"]:
        st = L["in_pool"] if q["inPool"] else L["not_pool"]
        scores = "/".join(str(x) for x in q["lastScores"])
        if lang == "zh":
            out.append(f"- {q['qid']}：{st} | {L['streak'].format(s=q['streak'])} | 最近第 {q['lastRound']} 轮 {scores}（均分 {q['lastTotal']/3:.2f}）")
        else:
            out.append(f"- {q['qid']}: {st} | {L['streak'].format(s=q['streak'])} | last R{q['lastRound']} {scores} (avg {q['lastTotal']/3:.2f})")
    s = rep["summary"]
    out.append("")
    if lang == "zh":
        out.append(f"汇总：复练池 {s['poolCount']} 题 / WARN {s['warn']} / FAIL {s['fail']}")
    else:
        out.append(f"Summary: pool={s['poolCount']} / WARN {s['warn']} / FAIL {s['fail']}")
    return "\n".join(out) + "\n"


REFS_HEAD_RX = re.compile(r"^\s*(?:#+\s*)?(?:参考文献|references|bibliography)\s*$", re.I)


def read_paper_paragraphs(path):
    if not os.path.isfile(path):
        raise DrillError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext in (".md", ".markdown", ".txt"):
        with open(path, "rb") as f:
            raw = f.read()
        for enc in ("utf-8-sig", "gb18030"):
            try:
                return [ln.strip() for ln in raw.decode(enc).splitlines() if ln.strip()]
            except UnicodeDecodeError:
                continue
        raise DrillError("encoding", path)
    if ext == ".docx":
        try:
            with zipfile.ZipFile(path) as zf:
                xml_bytes = zf.read("word/document.xml")
        except Exception:
            raise DrillError("refs_docx", path)
        w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        root = ET.fromstring(xml_bytes)
        paras = []
        for pel in root.iter(w + "p"):
            txt = "".join(t.text or "" for t in pel.iter(w + "t")).strip()
            if txt:
                paras.append(txt)
        return paras
    raise DrillError("refs_ext", path)


def _cite_nums_in(text):
    out = set()
    for m in re.finditer(r"\[(\d+(?:\s*[,，\-–—]\s*\d+)*)\]", text):
        for part in re.split(r"\s*[,，]\s*", m.group(1)):
            rm = re.match(r"^(\d+)\s*[-–—]\s*(\d+)$", part)
            if rm:
                a, b = int(rm.group(1)), int(rm.group(2))
                if 0 < a <= b and b - a <= 200:
                    out.update(range(a, b + 1))
            elif part.strip().isdigit():
                out.add(int(part.strip()))
    return out


def _sentences(text):
    parts = re.split(r"(?<=[。！？.!?])\s*", text)
    return [x for x in parts if x.strip()]


def extract_literature_drills(path, lang):
    paras = read_paper_paragraphs(path)
    in_refs = False
    has_refs_head = any(REFS_HEAD_RX.match(x) for x in paras)
    entries = []  # [num, text]
    body_paras = []
    for s in paras:
        if REFS_HEAD_RX.match(s):
            in_refs = True
            continue
        if in_refs and re.match(r"^(?:#+\s+|第[一二三四五六七八九十0-9]+章\s+|\d+\s+(?:Appendix|附录|致谢|Acknowledg))", s):
            in_refs = False
        m = re.match(r"^\s*\[(\d+)\]\s*(\S.*)$", s)
        if m and (in_refs or not has_refs_head):
            entries.append([int(m.group(1)), m.group(2)])
            continue
        if in_refs and entries and not m:
            entries[-1][1] = entries[-1][1] + " " + s
            continue
        if not in_refs:
            body_paras.append(s)
    if not entries:
        raise DrillError("refs_empty", path)
    items = []
    for num, body in sorted(entries, key=lambda x: x[0]):
        ctx = []
        for bp in body_paras:
            if num in _cite_nums_in(bp):
                for sent in _sentences(bp):
                    if num in _cite_nums_in(sent) and sent not in ctx:
                        ctx.append(sent)
        ctx_txt = " ".join(ctx[:2])[:220]
        items.append({
            "qid": f"LIT-{num}", "refNum": num,
            "entry": body[:150], "context": ctx_txt, "foundInBody": bool(ctx),
        })
    return {
        "source": disp_path(path), "total": len(items),
        "notCitedInBody": sum(1 for x in items if not x["foundInBody"]),
        "items": items,
    }


def format_refs_text(rep, lang):
    T = MSG[lang]
    out = [f"# {T['refs_title']}", "", f"- Source: {rep['source']}" if lang == "en" else f"- 来源文件：{rep['source']}",
           (f"- Total entries: {rep['total']} | no in-text [n] match found: {rep['notCitedInBody']}" if lang == "en"
            else f"- 文献条目：{rep['total']} 条 | 正文未找到对应 [n] 引用句：{rep['notCitedInBody']} 条"), ""]
    for it in rep["items"]:
        out.append(f"## {it['qid']} · [{it['refNum']}]")
        out.append(("- Entry: " if lang == "en" else "- 文献条目：") + it["entry"])
        if it["foundInBody"]:
            out.append(("- Your sentence citing it: " if lang == "en" else "- 你正文中的引用句：") + it["context"])
        else:
            out.append(("- No in-text sentence with [n] found (check for uncited bibliography entry or citation-format mismatch)" if lang == "en"
                        else "- 正文中未找到含 [n] 的引用句（请先检查是否为文后孤立文献或引用格式未标 [n]）"))
        if lang == "zh":
            out.append("- 自测 1（方法）：这篇文献用了什么核心方法或模型、解决了什么问题？能否不看摘要一句话说清？")
            out.append("- 自测 2（对比与局限）：它和你的方案差在哪、局限是什么？为什么不能直接照搬它的结论？")
            out.append("- 自测 3（引用依据）：你上面那句引用具体依据的是它的哪条结论、哪组数据或哪个公式？")
        else:
            out.append("- Self-check 1 (method): What core method or model did it use, and what problem did it solve (in one sentence)?")
            out.append("- Self-check 2 (contrast/limits): How does it differ from your design, and what is its limitation?")
            out.append("- Self-check 3 (evidence): Which specific claim, number or formula in it backs your sentence above?")
        out.append("")
    if lang == "zh":
        out.append("答完后把薄弱文献录入复练池（例）：python scripts/drill_tracker.py ./drill_log.csv --add LIT-1 --round 1 --scores 3,3,4")
    else:
        out.append("Log weak items into your drill pool (example): python scripts/drill_tracker.py ./drill_log.csv --add LIT-1 --round 1 --scores 3,3,4")
    return "\n".join(out) + "\n"


def append_record(path, qid, rnd, scores):
    """原子写回 CSV（先完整读取并规范化为 UTF-8，避免不同编码混写或半截文件）。"""
    if os.path.exists(path):
        rows = read_csv_rows(path)
        data_rows = rows[1:] if rows else []
    else:
        data_rows = []
    row = [qid, str(rnd)] + [str(s) for s in scores]
    data_rows.append(row)
    ap = os.path.abspath(path)
    os.makedirs(os.path.dirname(ap), exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADERS)
    for r in data_rows:
        w.writerow(r)
    tmp = ap + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(buf.getvalue())
    os.replace(tmp, ap)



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
    ap = argparse.ArgumentParser(description="答辩问答复练池离线追踪 / Mock-defense re-drill pool tracker (stdlib only)")
    ap.add_argument("log", nargs="?", default="", help="演练成绩历史 CSV 文件路径")
    ap.add_argument("--demo", action="store_true", help="对随包演示记录 examples/demo_drill_history.csv 运行")
    ap.add_argument("--add", default="", help="追加一条成绩记录的题号标识（需配合 --round、--scores 与明确的 log 路径）")
    ap.add_argument("--from-refs", dest="from_refs", default="", help="读取论文 .docx/.md/.txt，生成「引用但不熟」文献自测清单（不改动任何文件）")
    ap.add_argument("--round", dest="round_no", type=int, default=None, help="--add 的考核轮次（正整数）")
    ap.add_argument("--scores", default="", help="--add 的三维得分，如 4,4,5（各 1–5 整数）")
    ap.add_argument("--fail-if-pool", action="store_true", help="当前复练池非空时返回退出码 1（默认池非空也返回 0）")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="存在 WARN 时返回退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时打印完整堆栈")
    args = ap.parse_args(argv)
    L = MSG[args.lang]
    try:
        _guard_out(args.out, [args.log, args.from_refs, DEMO_FILE], args.force, err_cls=DrillError)
        if args.from_refs:
            if args.add or args.demo:
                raise DrillError("refs_conflict", "")
            rrep = extract_literature_drills(args.from_refs, args.lang)
            text = (json.dumps(rrep, ensure_ascii=False, indent=2) + "\n") if args.format == "json" else format_refs_text(rrep, args.lang)
            if args.out:
                atomic_write(args.out, text)
            sys.stdout.write(text)
            return 0
        wrote_note = None
        if args.add:
            if not args.log or args.demo:
                raise DrillError("add_arg", "")
            if args.round_no is None or args.round_no < 1 or not args.scores.strip():
                raise DrillError("add_arg", "")
            parts = [x.strip() for x in args.scores.replace("，", ",").split(",") if x.strip()]
            try:
                if len(parts) != 3:
                    raise ValueError("len")
                sc = [_parse_axis(p) for p in parts]
            except ValueError:
                raise DrillError("add_arg", "")
            if not args.add.strip():
                raise DrillError("add_arg", "")
            append_record(args.log, args.add.strip(), args.round_no, sc)
            wrote_note = L["fix_add_done"].format(p=disp_path(args.log))
        path = args.log
        if args.demo or not path:
            if args.demo:
                path = os.path.normpath(DEMO_FILE)
            elif not args.add:
                raise DrillError("missing", "(未指定 CSV 路径，或加 --demo)")
        recs = parse_log(path, args.lang)
        if not recs:
            raise DrillError("empty", path)
        rep = compute(recs, args.lang)
        if wrote_note:
            rep["wrote"] = wrote_note
        rc = 1 if ((args.fail_if_pool and bool(rep["pool"])) or (args.strict and rep["summary"]["warn"] > 0)) else 0
        text = json.dumps(rep, ensure_ascii=False, indent=2) + "\n" if args.format == "json" else format_text(rep, args.lang, disp_path(path), wrote_note)
        if args.out:
            atomic_write(args.out, text)
        sys.stdout.write(text)
        return rc
    except DrillError as e:
        if getattr(e, 'kind', '') in ('out_source', 'out_exists') and not getattr(args, 'debug', False):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + L[e.kind].format(p=e.detail) + '\n')
            return 2
        if args.debug:
            raise
        if e.kind == "refs_ext":
            msg = ("论文仅支持 .docx/.md/.txt：" if args.lang == "zh" else "Paper must be .docx/.md/.txt: ") + e.detail
        elif e.kind == "refs_docx":
            msg = ("无法解析 Word 文件（非有效 docx 或损坏）：" if args.lang == "zh" else "Cannot parse docx archive: ") + e.detail
        elif e.kind == "refs_empty":
            msg = ("未在论文中找到以 [n] 开头的参考文献条目（请确认有参考文献区且按编号排列）：" if args.lang == "zh" else "No [n] bibliography entries found in paper: ") + e.detail
        elif e.kind == "refs_conflict":
            msg = ("--from-refs 不能与 --add 或 --demo 同时使用（请单独运行生成文献自测单）" if args.lang == "zh" else "--from-refs cannot be combined with --add or --demo; run it on its own")
        elif e.kind == "missing":
            msg = L["missing"].format(p=e.detail)
        elif e.kind == "ext":
            msg = L["ext"].format(p=e.detail)
        elif e.kind == "encoding":
            msg = L["encoding"].format(p=e.detail)
        elif e.kind == "header":
            msg = L["header"].format(detail=e.detail)
        elif e.kind == "row":
            msg = L["row"].format(row=e.row, detail=e.detail)
        elif e.kind == "empty":
            msg = L["empty"].format(p=e.detail)
        else:
            msg = L["add_arg"]
        sys.stderr.write("[ERROR] " + msg + "\n" + L["fix"] + "\n")
        return 2
    except Exception as e:  # noqa: BLE001
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n" + L["fix"] + "\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
