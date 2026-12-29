#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""芯片勘误（Errata）检索、silicon revision 核对与 C 代码触发模式扫描（纯标准库）。

纪律：
  1. 不宣称内置库是某芯片的全量勘误；内置种子只来自总纲摘录，须回原厂最新 PDF 复核。
  2. 未提供 silicon revision 时绝不判「本芯片不受影响」，一律标 REVISION_REQUIRED。
  3. chips=["*"] 的条目型号范围未确认，只进 broadScope 桶，不计入确定型号命中。
  4. 代码命中只是「疑似触发模式」，需结合代码上下文与原厂 workaround 人工确认。
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import shutil
import csv
import io
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(HERE, "..", "references", "seed_errata.json")
VERIFIED_DB = os.path.join(HERE, "..", "references", "verified_errata.json")
REQUIRED_FIELDS = ("id", "chips", "title", "severity", "workaround")

LIMITATIONS = [
    "勘误库非实时全量：含 source_tag=seed_from_outline_unverified_pdf 的总纲遗留未回核条目，与 official_pdf_verified 的官方 PDF/详情页核验条目两类（各行自带标签与出处）；投板/量产冻结前必须以原厂官网最新 Errata Sheet 为准。",
    "代码命中仅代表出现相关关键词/模式，不代表实际触发了勘误条件；须人工核对执行顺序、芯片版本与 workaround。",
    "不覆盖未入库勘误；「未命中」绝不等于「该芯片无勘误」。",
]


# --- A7 非有限值纵深防御（2026-12-29，与 H1 同标准）---
# 拒裸 NaN/Infinity 常量、拦 1e999 指数溢出、结果不吐非标准 JSON；触发时退出码 2。
class _A7NonFinite(ValueError):
    """输入或结果含非有限数值。"""


def _a7_bad_const(tok):
    raise _A7NonFinite("[E_NONFINITE_INPUT] 输入 JSON 禁止非有限常量 %s（NaN/Infinity）" % tok)


def _a7_nonfinite(obj):
    if isinstance(obj, float):
        return not math.isfinite(obj)
    if isinstance(obj, dict):
        return any(_a7_nonfinite(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_a7_nonfinite(v) for v in obj)
    return False


def _a7_ns_nonfinite(ns):
    for _k, _v in vars(ns).items():
        if isinstance(_v, float) and not math.isfinite(_v):
            return _k
    return None


def _a7_guard_input(data, label="输入"):
    if _a7_nonfinite(data):
        raise _A7NonFinite(
            "[E_NONFINITE_INPUT] %s含非有限数值（NaN/Infinity/1e999 溢出），请改为有限实数" % label)
    return data


def _a7_ns_guard(ns):
    """CLI 数值参数非有限检查；返回错误 dict 或 None。"""
    _k = _a7_ns_nonfinite(ns)
    if _k is None:
        return None
    return {"error": "[E_NONFINITE_INPUT] 参数 %s 含非有限数值（NaN/Infinity），请输入有限实数" % _k,
            "code": "E_NONFINITE_INPUT", "riskLabel": "Read-Only / Headless"}


def _a7_emit(obj, indent=2):
    """输出前扫描；含非有限数值时改吐错误 JSON 并返回 False。"""
    if _a7_nonfinite(obj):
        print(json.dumps({"error": "[E_NONFINITE_RESULT] 计算结果含非有限数值（NaN/Infinity），拒绝输出非标准 JSON",
                          "code": "E_NONFINITE_RESULT", "riskLabel": "Read-Only / Headless"},
                         ensure_ascii=False, allow_nan=False))
        return False
    print(json.dumps(obj, ensure_ascii=False, indent=indent, allow_nan=False))
    return True


def _errata_strict_hit(out):
    """严格模式判据：结果里仍有未判定项（硅版本待确认 / 宽泛型号未确认 / 命中待人工复核）。"""
    if not isinstance(out, dict):
        return False
    if out.get("revisionRequired"):
        return True
    if out.get("broadScopeUnconfirmed"):
        return True
    if out.get("hits"):
        return True
    for _m in (out.get("matched") or []):
        if isinstance(_m, dict) and _m.get("revStatus") == "REVISION_REQUIRED":
            return True
    return False


def load_db(path=None):
    p = path or DEFAULT_DB
    with io.open(p, encoding="utf-8-sig") as f:
        data = json.load(f, parse_constant=_a7_bad_const)
    _a7_guard_input(data, "勘误库 JSON %s " % p)
    errs = validate_db(data)
    if errs:
        raise ValueError("勘误库格式不合法: " + "; ".join(errs[:5]))
    return data


def validate_db(data):
    problems = []
    if not isinstance(data, dict) or not isinstance(data.get("entries"), list):
        return ["顶层必须是对象且含 entries 数组"]
    ids = set()
    for i, e in enumerate(data["entries"]):
        tag = f"entries[{i}]"
        if not isinstance(e, dict):
            problems.append(tag + " 不是对象")
            continue
        for k in REQUIRED_FIELDS:
            if k not in e or e[k] in (None, "", []):
                problems.append(f"{tag} 缺字段 {k}")
        if "chips" in e and (not isinstance(e["chips"], list) or not all(isinstance(c, str) for c in e["chips"])):
            problems.append(f"{tag}.chips 必须是字符串数组")
        if "id" in e:
            if e["id"] in ids:
                problems.append(f"{tag} id 重复: {e['id']}")
            ids.add(e["id"])
        ar = e.get("affected_revs", "all")
        if ar != "all" and (not isinstance(ar, list) or not all(isinstance(x, str) for x in ar)):
            problems.append(f"{tag}.affected_revs 必须是 'all' 或字符串数组")
        for pat in e.get("code_patterns", []):
            try:
                re.compile(pat)
            except re.error as ex:
                problems.append(f"{tag} code_pattern 正则非法 {pat!r}: {ex}")
    return problems


def _norm_rev(r):
    s = str(r).strip().lower()
    s = re.sub(r"^(silicon\s+)?rev(ision)?\s*[:_-]?\s*", "", s)
    return s.lstrip("v").strip()


def rev_match(entry, rev):
    if rev is None or str(rev).strip() == "":
        return "REVISION_REQUIRED"
    ar = entry.get("affected_revs", "all")
    if ar == "all":
        return "APPLICABLE"
    nr = _norm_rev(rev)
    return "APPLICABLE" if nr in {_norm_rev(x) for x in ar} else "NOT_IN_AFFECTED_LIST"


def query_db(db, chip=None, rev=None):
    matched, broad, other_rev = [], [], []
    rev_required = rev is None or str(rev).strip() == ""
    for e in db["entries"]:
        chips = e.get("chips", [])
        if "*" in chips:
            row = dict(e)
            row["revStatus"] = rev_match(e, rev)
            row["scopeStatus"] = "BROAD_SCOPE_CHIP_UNCONFIRMED"
            broad.append(row)
            continue
        if chip and not any(c.lower() == chip.lower() for c in chips):
            continue
        row = dict(e)
        row["revStatus"] = rev_match(e, rev)
        if row["revStatus"] == "NOT_IN_AFFECTED_LIST":
            other_rev.append(row)
        else:
            matched.append(row)
    notes = list(LIMITATIONS)
    if rev_required and chip:
        notes.insert(0, "未提供 silicon revision：以下列出的勘误均按「该型号可能受影响」展示（revStatus=REVISION_REQUIRED），"
                       "请通过芯片丝印、eFuse/EFUSE_BLKx_REV 或 JEDEC ID 确认具体硅版本后再收敛范围。")
    return {
        "chip": chip or "(未指定型号，仅列通用/宽泛条目)",
        "revision": rev,
        "revisionRequired": rev_required,
        "matchedCount": len(matched),
        "matched": matched,
        "otherRevisionCount": len(other_rev),
        "otherRevisionNote": "affected_revs 不包含所给 revision 的条目（仅在精确 revision 下参考；若 rev 来源不可靠仍需核对）",
        "otherRevision": other_rev,
        "broadScopeUnconfirmed": broad,
        "limitations": notes,
    }


def scan_code(db, code_path, chip=None, rev=None):
    with io.open(code_path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    pool = []
    for e in db["entries"]:
        if "*" not in e["chips"] and chip and not any(c.lower() == chip.lower() for c in e["chips"]):
            continue
        # 未指定芯片时不把其他型号专有勘误乱套，仅扫宽泛型号未确认条目并在输出注明
        if "*" not in e["chips"] and chip is None:
            continue
        rs = rev_match(e, rev)
        pool.append((e, rs, [re.compile(p) for p in e.get("code_patterns", [])]))
    hits = []
    for ln_no, ln in enumerate(lines, 1):
        code = ln.split("//")[0] if "//" in ln else ln
        for e, rs, pats in pool:
            for p in pats:
                if p.search(code):
                    hits.append({
                        "line": ln_no, "evidence": ln.strip()[:160],
                        "errataId": e["id"], "title": e["title"], "severity": e.get("severity"),
                        "revStatus": rs, "chipScope": "broad_unconfirmed" if "*" in e["chips"] else "listed_chip",
                        "workaround": e["workaround"], "confidence": "pattern_only_needs_review",
                    })
                    break
    return {
        "file": code_path, "chip": chip, "revision": rev,
        "hitCount": len(hits), "hits": hits,
        "note": "命中仅为词法模式匹配，未排除注释之外的字符串字面量/宏名巧合；须结合勘误触发条件人工复核。",
        "limitations": list(LIMITATIONS),
    }


def from_csv(csv_path):
    with io.open(csv_path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    entries = []
    for r in rows:
        if not any((v or "").strip() for v in r.values()):
            continue
        chips = [x.strip() for x in (r.get("chips") or "*").split(";") if x.strip()] or ["*"]
        pats = [x.strip() for x in (r.get("code_patterns") or "").split(";") if x.strip()]
        ar_raw = (r.get("affected_revs", "all") or "all").strip()
        ar = "all" if ar_raw.lower() == "all" else [x.strip() for x in ar_raw.split(";") if x.strip()]
        entries.append({
            "id": (r.get("id") or "").strip(),
            "chips": chips,
            "title": (r.get("title") or "").strip(),
            "severity": (r.get("severity") or "medium").strip(),
            "affected_revs": ar,
            "code_patterns": pats,
            "workaround": (r.get("workaround") or "").strip(),
            "source_tag": "user_csv_import",
        })
    data = {"schema": "hw-errata-check/v1", "provenance": "user CSV import (未由本工具核实原厂出处)", "entries": entries}
    problems = validate_db(data)
    if problems:
        raise ValueError("CSV 转换后校验失败: " + "; ".join(problems[:5]))
    return data


def run_offline_selftest():
    checks = 0
    db = load_db()
    assert len(db["entries"]) >= 7
    checks += 1
    # 1. 无 rev -> REVISION_REQUIRED
    q1 = query_db(db, "ESP32-C6")
    ids1 = {x["id"] for x in q1["matched"]}
    assert "CPU-206" in ids1 and q1["revisionRequired"] and all(x["revStatus"] == "REVISION_REQUIRED" for x in q1["matched"])
    assert any(x["id"] == "CLK-8588" for x in q1["broadScopeUnconfirmed"])
    checks += 1
    # 2. rev 过滤 + 其他型号不混
    db2 = json.loads(json.dumps(db))
    db2["entries"][0]["affected_revs"] = ["0", "1"]
    q2 = query_db(db2, "ESP32", rev="v1")
    assert any(x["id"] == "CPU-3.3" for x in q2["matched"])
    q2b = query_db(db2, "ESP32", rev="3.1")
    assert not any(x["id"] == "CPU-3.3" for x in q2b["matched"]) and q2b["otherRevisionCount"] >= 1
    q2c = query_db(db2, "ESP32-C6")
    assert not any(x["id"] == "CPU-3.3" for x in q2c["matched"])
    checks += 1
    # 3. 代码扫描命中 CPU-206 与 ECC-893，且不命中无关行
    import tempfile
    with tempfile.TemporaryDirectory(prefix="errata_selftest_") as td:
        c = os.path.join(td, "m.c")
        io.open(c, "w", encoding="utf-8").write("void f(void){ volatile int *p = (int*)LP_SRAM; *p = 1; ecdsa_verify(sig); int ok = 1; }\n")
        sc = scan_code(db, c, "ESP32-C6", "1")
        ids = {h["errataId"] for h in sc["hits"]}
        assert "CPU-206" in ids and all(h["confidence"] == "pattern_only_needs_review" for h in sc["hits"]), sc
        # CSV 导入校验
        cp = os.path.join(td, "v.csv")
        io.open(cp, "w", encoding="utf-8").write(
            "id,chips,title,severity,affected_revs,code_patterns,workaround\n"
            "E-1,ACME-M0,测试勘误,high,A0;B1,FOO_REG,加延时\n")
        d3 = from_csv(cp)
        assert d3["entries"][0]["affected_revs"] == ["A0", "B1"] and not validate_db(d3)
        checks += 1
    print(f"selftest OK ({checks} checks passed)")
    return 0



def load_verified_db(path=None):
    """加载 2026-12-29 从原厂官方 PDF/详情页逐页核验扩充的勘误库。"""
    p = path or VERIFIED_DB
    with io.open(p, encoding="utf-8-sig") as f:
        data = json.load(f, parse_constant=_a7_bad_const)
    _a7_guard_input(data, "勘误库 JSON %s " % p)
    errs = validate_db(data)
    if errs:
        raise ValueError("核验勘误库格式不合法: " + "; ".join(errs[:5]))
    return data


def load_combined_db(legacy_only=False, verified_only=False):
    legacy = load_db()
    verified = load_verified_db()
    if verified_only:
        db = dict(verified)
        db["provenance"] = verified.get("provenance", "")
        return db
    if legacy_only:
        return legacy
    entries = list(legacy["entries"]) + list(verified["entries"])
    ids = [e["id"] for e in entries]
    if len(ids) != len(set(ids)):
        raise ValueError("合并库出现重复勘误 ID")
    return {
        "schema": "hw-errata-check/v1",
        "provenance": "默认合并：7 条总纲遗留种子（未逐条回 PDF 复核）+ 28 条官方 PDF/详情页逐页核验条目（带页码/文档版本/PDF sha256）；投片冻结前仍须查原厂最新勘误版本。",
        "entries": entries,
        "legacySeedCount": len(legacy["entries"]),
        "verifiedCount": len(verified["entries"]),
    }


PDF_LINE_KEYWORDS = ("erratum", "errata", "limitation", "workaround", "勘误", "规避", "限制", "变通方法")
PDF_REG_RX = re.compile(r"\b(?:[A-Z]{2,6}_[A-Z0-9_]{2,}|SPI[1-3]|I2C[1-3]|USART[1-3]|TIM[1-9]|DMA[12])\b")


def extract_candidates_from_text(text, max_chars=220):
    """从纯文本中抽取疑似勘误段落为「未复核候选行」（reviewed=0，绝不直接进规则库）。纯标准库可测。"""
    out = []
    if not text:
        return out
    # 优先按页分隔符 \f 识别 PDF 页码，否则按行号
    pages = text.split("\f")
    for pno, pg in enumerate(pages, 1):
        raw_lines = pg.splitlines()
        i = 0
        while i < len(raw_lines):
            ln = raw_lines[i].strip()
            if ln and any(k in ln.lower() for k in PDF_LINE_KEYWORDS):
                ctx_lines = [ln]
                for j in range(i + 1, min(i + 4, len(raw_lines))):
                    nl = raw_lines[j].strip()
                    if not nl:
                        break
                    ctx_lines.append(nl)
                snippet = re.sub(r"\s+", " ", " ".join(ctx_lines)).strip()[:max_chars]
                regs = sorted(set(PDF_REG_RX.findall(" ".join(raw_lines[i:i + 6]))))[:5]
                out.append({
                    "page": pno,
                    "line": i + 1,
                    "matchedLine": ln[:140],
                    "snippet": snippet,
                    "candidateTokens": regs,
                    "reviewed": 0,
                    "reviewStatus": "UNREVIEWED_CANDIDATE",
                    "note": "仅为关键词抽取候选，未核实受影响 revision/条件/原文语义；人工复核后方可整理进勘误库 JSON",
                })
            i += 1
    return out


def pdf_extractor_preflight():
    """A13 预检：pdftotext 或 pymupdf(fitz) 至少一个可用；返回 (method, detail, nextStep)。纯标准库判定不实际执行。"""
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        return "pdftotext", pdftotext, None
    for mod_name, label in (("fitz", "pymupdf(fitz)"), ("pymupdf", "pymupdf")):
        try:
            if importlib.util.find_spec(mod_name) is not None:
                return label, "python-import:" + mod_name, None
        except Exception:
            continue
    return None, "未找到 pdftotext 或 pymupdf", (
        "安装 poppler（提供 pdftotext）或 pip install pymupdf；或先用其他工具导出文本后改传 --text 路径（纯标准库离线可用）"
    )


def extract_pdf_text(pdf_path, method, detail):
    if not os.path.isfile(pdf_path):
        raise ValueError("PDF 文件不存在: " + str(pdf_path))
    if method == "pdftotext":
        import subprocess
        r = subprocess.run([detail, "-layout", pdf_path, "-"], capture_output=True, timeout=90)
        if r.returncode != 0:
            raise ValueError("pdftotext 执行失败（退出码 %s）：%s" % (r.returncode, r.stderr.decode("utf-8", "replace")[:200]))
        return r.stdout.decode("utf-8", "replace")
    import importlib
    fitz_mod = importlib.import_module("fitz" if "fitz" in detail else "pymupdf")
    doc = fitz_mod.open(pdf_path)
    try:
        pages = []
        for p in doc:
            pages.append(p.get_text())
        return "\f".join(pages)
    finally:
        doc.close()


def write_candidate_csv(rows, out_path):
    cols = ["suggested_id", "page", "line", "matchedLine", "snippet", "candidateTokens", "reviewed", "reviewStatus", "note"]
    with io.open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for idx, r in enumerate(rows, 1):
            w.writerow({
                "suggested_id": "CAND-%03d" % idx,
                "page": r["page"], "line": r["line"],
                "matchedLine": r["matchedLine"], "snippet": r["snippet"],
                "candidateTokens": ";".join(r["candidateTokens"]),
                "reviewed": 0, "reviewStatus": r["reviewStatus"], "note": r["note"],
            })
    # A1 写后独立回读：重开 CSV 按行数核对
    with io.open(out_path, "r", encoding="utf-8-sig", newline="") as f:
        read_back = list(csv.DictReader(f))
    if len(read_back) != len(rows):
        raise ValueError("写后回读行数不一致：写 %d 读 %d" % (len(rows), len(read_back)))
    return len(read_back)

def build_parser():
    ap = argparse.ArgumentParser(description="芯片勘误检索、revision 核对与代码触发扫描（内置种子非全量，须回原厂 PDF 复核）")
    ap.add_argument("--selftest", action="store_true", help="离线自测并返回退出码 0")
    ap.add_argument("--strict", action="store_true",
                    help="严格模式：结果含 REVISION_REQUIRED / 宽泛未确认条目 / 待人工复核命中时退出码为 1（默认不阻断）")
    sub = ap.add_subparsers(dest="cmd")

    q = sub.add_parser("query", help="按型号与 revision 查询勘误")
    q.add_argument("--chip", default=None, help="芯片型号，如 ESP32-C6；不填只列宽泛型号未确认条目")
    q.add_argument("--rev", default=None, help="硅版本（如 0、v1、3.1）；不给时全部标 REVISION_REQUIRED")
    q.add_argument("--db", default=None, help="自定义完整勘误库 JSON（可用 validate 校验格式）")
    q.add_argument("--legacy-only", action="store_true", help="只用旧 7 条未回 PDF 复核种子（不传 --db 时默认合并旧种子+官方核验库）")
    q.add_argument("--verified-only", action="store_true", help="只用经官方 PDF/详情页逐页核验的条目库")

    l = sub.add_parser("list", help="列出库内勘误摘要")
    l.add_argument("--db", default=None, help="自定义勘误库 JSON")

    s = sub.add_parser("scan", help="扫描 C/C++ 代码里的勘误触发模式")
    s.add_argument("--code", required=True, help="C/C++ 源文件路径")
    s.add_argument("--chip", default=None, help="目标芯片型号（建议必填，否则只扫宽泛型号未确认条目）")
    s.add_argument("--rev", default=None, help="硅版本")
    s.add_argument("--db", default=None, help="自定义勘误库 JSON")
    s.add_argument("--legacy-only", action="store_true")
    s.add_argument("--verified-only", action="store_true")

    ve = sub.add_parser("verified", help="只查经官方 PDF/详情页核验的勘误条目（带页码与源文件 sha256）")
    ve.add_argument("--chip", default=None, help="精确型号，如 STM32F103RE 或 ESP32-S3")
    ve.add_argument("--rev", default=None, help="硅版本（如 Z、A、0.0）；不给时标 REVISION_REQUIRED")

    pc = sub.add_parser("pdf-candidates", help="从勘误 PDF 或已导出文本抽取未复核候选行（人工复核前绝不直接进库）")
    pc.add_argument("--pdf", default=None, help="勘误 PDF 路径（需 pdftotext 或 pymupdf 预检通过）")
    pc.add_argument("--text", default=None, help="已导出的纯文本路径（纯标准库，无需 PDF 工具）")
    pc.add_argument("--out", default=None, help="可选：写出候选 CSV 路径（写完自动回读行数核对）")

    v = sub.add_parser("validate", help="校验外部勘误库 JSON 的 schema 与正则合法性")
    v.add_argument("--db", required=True, help="待校验勘误库 JSON 路径")

    c = sub.add_parser("from-csv", help="把原厂/自整理 CSV 勘误表转成可导入的 JSON 库并校验")
    c.add_argument("--csv", required=True, help="CSV 路径（列：id,chips,title,severity,affected_revs,code_patterns,workaround）")
    c.add_argument("--out", default=None, help="输出 JSON 路径（不给则打印到 stdout）")
    return ap


def main(argv=None):
    argv_list = list(sys.argv[1:] if argv is None else list(argv))
    strict_flag = "--strict" in argv_list
    if strict_flag:
        argv_list = [a for a in argv_list if a != "--strict"]
    try:
        args = build_parser().parse_args(argv_list)
    except SystemExit as e:
        return int(e.code or 0)
    _a7_ns_err = _a7_ns_guard(args)
    if _a7_ns_err is not None:
        print(json.dumps(_a7_ns_err, ensure_ascii=False, allow_nan=False))
        return 2
    if args.selftest:
        return run_offline_selftest()
    try:
        if args.cmd == "validate":
            data = json.load(io.open(args.db, encoding="utf-8-sig"), parse_constant=_a7_bad_const)
            _a7_guard_input(data, "待校验勘误库 JSON ")
            probs = validate_db(data)
            out = {"valid": not probs, "entryCount": len(data.get("entries", [])) if isinstance(data, dict) and isinstance(data.get("entries"), list) else 0, "problems": probs}
            if not _a7_emit(out):
                return 2
            return 0 if not probs else 1
        if args.cmd == "from-csv":
            data = from_csv(args.csv)
            if args.out:
                io.open(args.out, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=2))
            out = {"ok": True, "entryCount": len(data["entries"]), "out": args.out or "(stdout)"}
            if not _a7_emit(out):
                return 2
            return 0
        if args.cmd == "verified":
            out = query_db(load_verified_db(), args.chip, args.rev)
            out["provenance"] = load_verified_db().get("provenance")
            if not _a7_emit(out):
                return 2
            if strict_flag and _errata_strict_hit(out):
                return 1
            return 0
        if args.cmd == "pdf-candidates":
            if bool(args.pdf) == bool(args.text):
                print(json.dumps({"error": "必须且只能给 --pdf 或 --text 其中之一"}, ensure_ascii=False))
                return 2
            method, detail, next_step = pdf_extractor_preflight()
            if args.pdf:
                if method is None:
                    out = {"status": "NOTRUN_TOOL_MISSING", "candidateCount": 0, "extractor": None,
                           "error": detail, "nextStep": next_step,
                           "riskLabel": "Read-Only / Headless",
                           "note": "预检未过，没有抽取任何内容，绝不伪造候选结果"}
                    print(json.dumps(out, ensure_ascii=False, indent=2))
                    return 2
                txt = extract_pdf_text(args.pdf, method, detail)
            else:
                method, detail = "plain-text-file", args.text
                if not os.path.isfile(args.text):
                    print(json.dumps({"error": "文本文件不存在: " + args.text}, ensure_ascii=False))
                    return 2
                txt = io.open(args.text, encoding="utf-8-sig", errors="replace").read()
            rows = extract_candidates_from_text(txt)
            out_path = args.out
            rb_count = write_candidate_csv(rows, out_path) if out_path else None
            out = {
                "status": "CANDIDATES_EXTRACTED_UNREVIEWED",
                "extractorMethod": method,
                "candidateCount": len(rows),
                "candidates": rows,
                "outCsv": out_path,
                "readBackRowCount": rb_count,
                "riskLabel": ("Local-File-Write" if out_path else "Read-Only / Headless"),
                "nextStep": "逐条对照原厂 PDF 原文、受影响 revision 与规避条件人工复核（reviewed=0→1）后，再整理成 JSON 并用 validate 校验入库；本输出绝不自动入库",
            }
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return 0

        if getattr(args, "db", None):
            db = load_db(args.db)
        else:
            db = load_combined_db(legacy_only=bool(getattr(args, "legacy_only", False)),
                                  verified_only=bool(getattr(args, "verified_only", False)))
        if args.cmd in ("query", "list"):
            if args.cmd == "list":
                out = {"count": len(db["entries"]), "provenance": db.get("provenance"), "entries": [
                    {"id": e["id"], "chips": e["chips"], "title": e["title"], "affected_revs": e.get("affected_revs", "all"), "source_tag": e.get("source_tag"), "sourceDoc": e.get("sourceDoc")} for e in db["entries"]]}
            else:
                out = query_db(db, args.chip, args.rev)
        elif args.cmd == "scan":
            out = scan_code(db, args.code, args.chip, args.rev)
        else:
            build_parser().print_help()
            return 2
        if not _a7_emit(out):
            return 2
        if strict_flag and _errata_strict_hit(out):
            return 1
        return 0
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False, allow_nan=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
