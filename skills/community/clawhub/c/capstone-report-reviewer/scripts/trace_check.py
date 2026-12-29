#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""需求—指标—测试追溯与范围基线离线核查器（纯标准库，不联网，不改输入文件）。

用途：把任务书/开题定下的 Must / Should / Won't 范围基线、目标指标与测试章的实测结果、测试用例号放在
同一张 CSV（或 Markdown）表里，核对「承诺有没有兑现、Must 有没有漏测、范围有没有悄悄膨胀」。
可选 Keywords / 关键词 列用分号分隔多个检索词（如 转速误差;steady-state speed error），配合 --export-baseline
导出 JSON 后供 thesis_check.py / deck_check.py 的 --baseline 直接核查论文与幻灯片数值，或把本 CSV 直接传给 --baseline。

列规范（支持常见中英表头）：
  ID / 需求编号, Priority / 优先级(Must/Should/Won't 或 必须/次要/不做),
  Requirement / 需求描述, Target / 目标指标(如 >=95% 或 <=200ms),
  Measured / 实测值(如 96.2%), TestCase / 测试用例编号, Source / 来源(task-book/proposal/added)

退出码约定：
  0  运行完成且无 FAIL（WARN 默认不阻断；加 --strict 时有 WARN 也返回 1）
  1  存在 FAIL（Must 实测未达标或 Must 缺实测值）
  2  输入/用法错误（文件不存在、缺必需列或无法读取）；不抛 traceback
"""
import argparse
import csv
import io
import json
import os
import re
import sys
import tempfile

DEFAULT_LANG = "en"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEMO_FILE = os.path.join(SCRIPT_DIR, "..", "examples", "demo_trace_matrix.csv")

L = {
    "zh": {
        "title": "需求—指标—测试追溯核查报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "file": "输入文件",
        "missing": "文件不存在：{p}",
        "ext": "暂不支持的文件格式：{p}（支持 .csv / .md）",
        "header": "表格缺少必需列（需包含 ID/需求编号、Priority/优先级、Measured/实测值）：{p}",
        "empty": "表格没有可核查的数据行：{p}",
        "summary": "汇总：FAIL {fail} / WARN {warn} / INFO {info}",
        "must_rate": "Must 达成率：{ok}/{tot}（{pct:.1f}%）",
        "should_rate": "Should 达成率：{ok}/{tot}（{pct:.1f}%）",
        "TARGET_MISS": "Must 实测未达目标",
        "MUST_NO_MEASURED": "Must 需求缺少实测值",
        "TRACE_NO_TESTCASE": "有实测值但未填测试用例编号",
        "SCOPE_CREEP_MUST": "基线外新增 Must 需求（范围蔓延风险）",
        "WONT_EXECUTED": "明确排除（Won't）的条目却填了用例或实测",
        "VALUE_UNPARSEABLE": "目标值或实测值无法解析出数值（跳过数值达标判定）",
        "UNIT_MISMATCH": "目标值与实测值单位不一致（跳过数值判定，请统一单位）",
        "ID_DUP": "需求编号重复（请保持唯一便于追踪）",
    },
    "en": {
        "title": "Requirements-to-Test Traceability & Scope Baseline Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "file": "Input file",
        "missing": "File not found: {p}",
        "ext": "Unsupported file format: {p} (supports .csv / .md)",
        "header": "Table is missing required columns (need ID, Priority and Measured): {p}",
        "empty": "Table contains no data rows to check: {p}",
        "summary": "Summary: FAIL {fail} / WARN {warn} / INFO {info}",
        "must_rate": "Must attainment: {ok}/{tot} ({pct:.1f}%)",
        "should_rate": "Should attainment: {ok}/{tot} ({pct:.1f}%)",
        "TARGET_MISS": "Must requirement measured value misses target",
        "MUST_NO_MEASURED": "Must requirement has no measured value",
        "TRACE_NO_TESTCASE": "Measured value present but TestCase ID is empty",
        "SCOPE_CREEP_MUST": "Must requirement added outside baseline (scope creep risk)",
        "WONT_EXECUTED": "Excluded (Won't) item has TestCase or Measured filled",
        "VALUE_UNPARSEABLE": "Target or Measured value has no parseable number (skipped numeric check)",
        "UNIT_MISMATCH": "Target and Measured units differ (numeric check skipped; unify units)",
        "ID_DUP": "Duplicate requirement ID (keep IDs unique for traceability)",
    },
}

COL_ALIASES = {
    "id": ["需求编号", "编号", "id", "req"],
    "prio": ["优先级", "priority", "级别", "prio"],
    "req": ["需求描述", "需求内容", "需求", "requirement", "description", "feature"],
    "target": ["目标指标", "目标值", "目标", "target", "spec"],
    "measured": ["实测值", "实测结果", "实测", "measured", "actual", "result"],
    "tc": ["测试用例编号", "测试用例", "用例编号", "testcase", "test_case", "case", "tc"],
    "source": ["来源", "source", "origin", "baseline"],
    "keywords": ["关键词", "别名", "keywords", "aliases", "keyword"],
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


class TraceError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


def _read_text(path):
    with open(path, "rb") as f:
        raw = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    raise TraceError("encoding", path)


def _norm_h(s):
    return re.sub(r"\s+", "", s.strip().lower())


def load_rows(path):
    if not os.path.isfile(path):
        raise TraceError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    text = _read_text(path)
    if ext == ".csv":
        table = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    elif ext in (".md", ".markdown", ".txt"):
        table = []
        for ln in text.splitlines():
            s = ln.strip()
            if s.startswith("|") and s.endswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cells):
                    continue
                table.append(cells)
    else:
        raise TraceError("ext", path)
    if not table:
        raise TraceError("header", path)
    headers = [_norm_h(h) for h in table[0]]
    colmap = {}
    for key, aliases in COL_ALIASES.items():
        for al in aliases:
            na = _norm_h(al)
            hit = None
            for i, h in enumerate(headers):
                if h == na:
                    hit = i
                    break
            if hit is None:
                for i, h in enumerate(headers):
                    if na in h:
                        hit = i
                        break
            if hit is not None:
                colmap[key] = hit
                break
    if not {"id", "prio", "measured"}.issubset(colmap):
        raise TraceError("header", path)
    out = []
    for r in table[1:]:
        def c(k):
            i = colmap.get(k)
            return r[i].strip() if i is not None and i < len(r) else ""
        if not c("id") and not c("prio"):
            continue
        out.append({
            "id": c("id"), "prio_raw": c("prio"), "req": c("req"), "target": c("target"),
            "measured": c("measured"), "tc": c("tc"), "source": c("source"), "keywords": c("keywords"),
        })
    if not out:
        raise TraceError("empty", path)
    return out


def norm_prio(raw):
    s = raw.strip().lower()
    if s in ("won't", "wont", "will not", "exclude", "excluded") or any(k in raw for k in ("不做", "排除", "暂不")):
        return "wont"
    if s in ("must", "m") or "必须" in raw or raw.strip() in ("高", "核心") or s == "p0":
        return "must"
    if s in ("should", "s", "could") or "次要" in raw or "应该" in raw or s in ("p1", "p2"):
        return "should"
    return "should"


UNIT_MAP = {"ms": "ms", "s": "s", "sec": "s", "秒": "s", "min": "min", "%": "%", "％": "%"}


def parse_val(s):
    """返回 (op, value, unit)；op 为 >= / <= / ==（无比较符默认 >=）。"""
    s = s.strip()
    if not s:
        return None
    op = ">="
    if s.startswith("<=") or s.startswith("≤"):
        op = "<="
        s = s[2:] if s.startswith("<=") else s[1:]
    elif s.startswith(">=") or s.startswith("≥"):
        op = ">="
        s = s[2:] if s.startswith(">=") else s[1:]
    elif s.startswith("<"):
        op = "<="
        s = s[1:]
    elif s.startswith(">"):
        op = ">="
        s = s[1:]
    elif s.startswith("=") or s.startswith("=="):
        op = "=="
        s = s.lstrip("=")
    m = re.match(r"^\s*([+-]?\d+(?:\.\d+)?)\s*([a-zA-Z%％μ°℃/]+)?", s)
    if not m:
        return ("raw", None, "")
    u = (m.group(2) or "").strip().lower().replace("％", "%")
    u = UNIT_MAP.get(u, u)
    return (op, float(m.group(1)), u)


def meets(target, measured):
    t = parse_val(target)
    m = parse_val(measured)
    if t is None or m is None:
        return ("skip", None, None)
    if t[0] == "raw" or m[0] == "raw":
        return ("unparseable", t, m)
    base_scale = {"s": 1.0, "ms": 0.001}
    tv, mv = t[1], m[1]
    if t[2] and m[2] and t[2] != m[2]:
        if t[2] in base_scale and m[2] in base_scale:
            tv = t[1] * base_scale[t[2]]
            mv = m[1] * base_scale[m[2]]
        else:
            return ("unit", t, m)
    ok = (mv >= tv - 1e-9) if t[0] == ">=" else (mv <= tv + 1e-9 if t[0] == "<=" else abs(mv - tv) <= 1e-9)
    return ("ok", ok, None)


def is_added_source(src):
    s = src.strip().lower()
    return any(k in s for k in ("add", "midterm", "scope-creep", "late")) or any(k in src for k in ("新增", "中途加", "基线外"))


def evaluate(rows):
    issues = []
    ids_seen = {}
    for r in rows:
        rid = r["id"]
        ids_seen[rid] = ids_seen.get(rid, 0) + 1
    for rid, n in ids_seen.items():
        if rid and n > 1:
            issues.append(("WARN", "ID_DUP", f"{rid} (x{n})"))

    must_tot = must_ok = 0
    sh_tot = sh_ok = 0
    creep_ids = []
    for r in rows:
        p = norm_prio(r["prio_raw"])
        if is_added_source(r["source"]) and p == "must":
            creep_ids.append(r["id"])
        if p == "wont":
            if r["tc"] or r["measured"]:
                issues.append(("WARN", "WONT_EXECUTED", f"{r['id']} (tc={r['tc'] or '-'}, measured={r['measured'] or '-'})"))
            continue
        if p == "must":
            must_tot += 1
            if not r["measured"]:
                issues.append(("FAIL", "MUST_NO_MEASURED", f"{r['id']} target={r['target'] or '-'}"))
                continue
            if r["target"]:
                st, ok, meta = meets(r["target"], r["measured"])
                if st == "unparseable":
                    issues.append(("WARN", "VALUE_UNPARSEABLE", f"{r['id']} target={r['target']} measured={r['measured']}"))
                elif st == "unit":
                    issues.append(("WARN", "UNIT_MISMATCH", f"{r['id']} target={r['target']} measured={r['measured']}"))
                elif st == "ok" and not ok:
                    issues.append(("FAIL", "TARGET_MISS", f"{r['id']} target={r['target']} measured={r['measured']} tc={r['tc'] or '-'}"))
                    continue
            must_ok += 1
            if not r["tc"]:
                issues.append(("WARN", "TRACE_NO_TESTCASE", f"{r['id']}"))
        else:
            sh_tot += 1
            if r["measured"]:
                if r["target"]:
                    st, ok, _m = meets(r["target"], r["measured"])
                    if st == "ok" and ok:
                        sh_ok += 1
                else:
                    sh_ok += 1
    if creep_ids:
        issues.append(("WARN", "SCOPE_CREEP_MUST", ", ".join(creep_ids[:10])))
    summary = {
        "mustTotal": must_tot, "mustOk": must_ok,
        "shouldTotal": sh_tot, "shouldOk": sh_ok,
        "fail": sum(1 for x in issues if x[0] == "FAIL"),
        "warn": sum(1 for x in issues if x[0] == "WARN"),
        "info": 0,
    }
    return summary, issues


def format_text(path_label, summary, issues, lang):
    T = L[lang]
    lines = [f"# {T['title']}", "", f"- {T['file']}: {path_label}"]
    sep = "：" if lang == "zh" else ": "
    for lv, code, msg in issues:
        lines.append(f"- [{lv}][{code}] {T.get(code, code)}{sep}{msg}")
    must_pct = (summary["mustOk"] / summary["mustTotal"] * 100.0) if summary["mustTotal"] else 0.0
    sh_pct = (summary["shouldOk"] / summary["shouldTotal"] * 100.0) if summary["shouldTotal"] else 0.0
    lines.append("- " + T["must_rate"].format(ok=summary["mustOk"], tot=summary["mustTotal"], pct=must_pct))
    if summary["shouldTotal"]:
        lines.append("- " + T["should_rate"].format(ok=summary["shouldOk"], tot=summary["shouldTotal"], pct=sh_pct))
    lines.append(T["summary"].format(fail=summary["fail"], warn=summary["warn"], info=summary["info"]))
    return "\n".join(lines) + "\n"


def build_baseline(rows):
    """从追溯矩阵提取可量化指标基准（排除 Won't 与无数字目标项），供 thesis_check/deck_check --baseline 消费。"""
    items = []
    for r in rows:
        p = norm_prio(r["prio_raw"])
        if p == "wont":
            continue
        tp = parse_val(r["target"])
        if not tp or tp[0] == "raw" or tp[1] is None:
            continue
        mp = parse_val(r["measured"]) if r["measured"] else None
        kws = [k.strip() for k in re.split(r"[,，、;；|/]+", r.get("keywords", "")) if k.strip()]
        if not kws:
            req_s = (r["req"] or "").strip()
            if 0 < len(req_s) <= 16 and req_s.lower() not in ("system", "project", "系统", "指标"):
                kws = [req_s]
        items.append({
            "id": r["id"], "priority": p, "requirement": r["req"], "keywords": kws,
            "targetRaw": r["target"], "op": tp[0], "target": tp[1], "unit": tp[2] or "",
            "measuredRaw": r["measured"],
            "measured": (mp[1] if mp and mp[0] != "raw" else None),
            "measuredUnit": (mp[2] if mp and mp[0] != "raw" else ""),
        })
    return {"schema": "capstone-metric-baseline/v1", "generatedBy": "trace_check.py", "items": items}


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


def _atomic_json(path, obj):
    atomic_write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="需求-指标-测试追溯与范围基线核查 / Traceability & scope baseline checker (stdlib only)")
    ap.add_argument("file", nargs="?", default="", help="追溯矩阵 CSV 或 Markdown 表格文件路径")
    ap.add_argument("--demo", action="store_true", help="对随包演示追溯矩阵 examples/demo_trace_matrix.csv 运行")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--export-baseline", default="", help="导出指标基线 JSON（capstone-metric-baseline/v1），可直接传给 thesis_check.py / deck_check.py 的 --baseline")
    ap.add_argument("--strict", action="store_true", help="存在 WARN 时也返回退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时打印完整堆栈")
    args = ap.parse_args(argv)
    T = L[args.lang]
    try:
        path = os.path.normpath(DEMO_FILE) if (args.demo or not args.file) else args.file
        _guard_out(args.out, [path] + ([args.export_baseline] if args.export_baseline else []), args.force, err_cls=TraceError)
        _guard_out(args.export_baseline, [path] + ([args.out] if args.out else []), args.force, err_cls=TraceError)
        rows = load_rows(path)
        summary, issues = evaluate(rows)
        baseline = build_baseline(rows)
        if args.export_baseline:
            _atomic_json(args.export_baseline, baseline)
        rc = 1 if (summary["fail"] > 0 or (args.strict and summary["warn"] > 0)) else 0
        if args.format == "json":
            rep = {"summary": summary, "issues": [{"level": a, "code": b, "msg": c} for a, b, c in issues], "baseline": baseline}
            text = json.dumps(rep, ensure_ascii=False, indent=2) + "\n"
        else:
            text = format_text(disp_path(path), summary, issues, args.lang)
        if args.out:
            atomic_write(args.out, text)
        sys.stdout.write(text)
        return rc
    except TraceError as e:
        if getattr(e, 'kind', '') in ('out_source', 'out_exists') and not getattr(args, 'debug', False):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + T[e.kind].format(p=e.detail) + '\n')
            return 2
        if args.debug:
            raise
        msg = T.get(e.kind, T["missing"]).format(p=e.detail) if e.kind in ("missing", "ext", "header", "empty") else f"{e.kind}: {e.detail}"
        sys.stderr.write("[ERROR] " + msg + "\n")
        return 2
    except Exception as e:  # noqa: BLE001
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
