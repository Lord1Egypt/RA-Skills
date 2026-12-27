#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PDF 识图候选的工程标注语义层（独立脚本，零侵入）。

输入 cad_pdf_ocr 输出的 *.pdf识图.json（cad-file-reader/v0 契约），从其中的
文字候选里识别工程图纸高频标注（标高/比例/坐标/钢筋/尺寸/构件编号/轴号/
门窗/混凝土强度等级），并把 markdown 表格行聚合成表格候选。

只做候选语义标注，不输出量、不判合规、不改原候选：
- 每条标注必须在候选原文里找到确切子串，带 page_index / 行级 bbox / 原文证据；
- 宁可漏报不可误报，歧义项进 review_required 并写明原因；
- final_quantity 恒为 false。

用法：
    python3 scripts/run_cad.py cad_pdf_annotations 图纸.pdf识图.json --out-dir 标注
    python3 scripts/cad_pdf_annotations.py 识图.json --format json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = "cad-file-reader/pdf-annotations/v1"
SOURCE_SCHEMA = "cad-file-reader/v0"

# (kind, 中文名, 正则, 单位或None, 是否在review, 说明)
# 保守原则：正则尽量带上下文或强特征；歧义类别默认进 review。
ANNOTATION_RULES: list[tuple[str, str, str, str | None, bool, str]] = [
    ("elevation", "标高", r"(?<![\d.])(?:[±+\-]\s*)?\d{1,3}\.\d{3}(?![\d])", "m", True,
     "三位小数值，疑似标高；若为坐标/里程请人工排除"),
    ("scale", "比例", r"1\s*[:：]\s*\d{2,4}\b", None, False,
     "图面比例候选"),
    ("coordinate", "坐标", r"\b[XY]\s*=\s*\d{5,8}\.\d{1,3}", None, True,
     "测量坐标标注；X北Y东，仅候选，不做坐标转换"),
    ("rebar", "钢筋", r"(?:[Φφ\u03a6]\s*\d{1,2}\s*@\s*\d{2,3}|HRB[E]?\s*\d{3}|HPB\s*\d{3})", None, False,
     "钢筋规格/牌号候选"),
    ("dimension", "尺寸", r"\b\d{2,5}\s*[×xX]\s*\d{2,5}\b|\b\d{3,5}\s*mm\b", "mm", False,
     "截面/几何尺寸候选"),
    ("concrete_grade", "混凝土强度", r"(?<![A-Za-z0-9])C(?:15|20|25|30|35|40|45|50|55|60)(?![0-9])", None, True,
     "疑似混凝土强度等级；可能与构件/型号冲突，人工核对"),
    ("component", "构件编号", r"\b(?:KL|WKL|KZ|KB|LL|QL|GL|TB|DB)\s*\d{1,3}(?:\(\d+\))?", None, False,
     "双字母前缀构件编号候选（梁/柱/板/梯等）"),
    ("door_window", "门窗编号", r"\b(?:FM[甲乙丙]?|M)\s*\d{3,4}\b", None, True,
     "疑似门编号；单字母 M+数字易与型号冲突，人工核对"),
]

# 轴号：整行严格为单个大写字母（跳过 I/O 以免混淆），歧义高 → review
AXIS_LINE_RE = re.compile(r"^[A-HJ-NP-Z]$")
TABLE_LINE_RE = re.compile(r"^\s*\|.*\|\s*$")


def _stable_id(*parts: object) -> str:
    return hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:16]


def _iter_candidates(payload: dict) -> list[dict]:
    """兼容 v0 契约与直接候选列表两种输入。"""
    if isinstance(payload, list):
        return [c for c in payload if isinstance(c, dict)]
    contract = payload.get("contract") or {}
    out: list[dict] = []
    for key in ("candidates", "review_candidates"):
        for c in (contract.get(key) or []):
            if isinstance(c, dict):
                out.append(c)
    return out


def _row_bbox(cand: dict) -> list[float] | None:
    b = cand.get("page_bbox") or cand.get("bbox")
    if isinstance(b, (list, tuple)) and len(b) >= 4:
        try:
            return [round(float(v), 3) for v in b[:4]]
        except (TypeError, ValueError):
            return None
    return None


def _make_annotation(kind: str, label: str, matched: str, row_text: str, cand: dict,
                     unit: str | None, review: bool, note: str) -> dict:
    page = cand.get("page_index") or cand.get("page") or 1
    bbox = _row_bbox(cand)
    review_reasons = []
    if bbox is None:
        review_reasons.append("no_page_bbox")
    if review:
        review_reasons.append("ambiguous_annotation")
    evidence = []
    for ev in (cand.get("evidence") or []):
        if isinstance(ev, dict):
            evidence.append(ev)
    if not evidence:
        evidence = [{"source": "pdf-annotation", "file": cand.get("source_id", ""),
                     "page": page, "method": "row-text", "text": row_text[:240]}]
    return {
        "id": _stable_id(kind, matched, page, row_text, cand.get("id", "")),
        "kind": kind,
        "kind_label": label,
        "value": matched.strip(),
        "unit": unit,
        "text": matched.strip(),
        "row_text": row_text[:240],
        "page_index": page,
        "bbox": bbox,          # 行级 bbox，非子串级；子串坐标不可得
        "page_bbox": bbox,
        "bbox_scope": "row",   # 明确标注为行级，避免被误当子串精确定位
        "evidence": evidence,
        "source_candidate_id": cand.get("id"),
        "confidence": 0.7 if review else 0.9,
        "confidence_tier": "review_required" if review else "inferred_candidate",
        "review_reasons": review_reasons,
        "review_notes": note,
        "source_schema": SOURCE_SCHEMA,
        "final_quantity": False,
    }


def annotate(candidates: list[dict]) -> tuple[list[dict], list[dict]]:
    annotations: list[dict] = []
    tables: list[dict] = []
    # 表格聚合：连续以 | 开头的行（同页）合并为一张表候选
    table_buf: list[dict] = []
    table_page: int | None = None

    def flush_table() -> None:
        nonlocal table_buf, table_page
        if len(table_buf) >= 2:
            rows = [c.get("text", "").strip() for c in table_buf]
            pages = sorted({(c.get("page_index") or 1) for c in table_buf})
            bboxes = [_row_bbox(c) for c in table_buf if _row_bbox(c)]
            tables.append({
                "id": _stable_id("table", table_page, "|".join(rows)),
                "kind": "table",
                "kind_label": "表格",
                "row_count": len(rows),
                "rows": rows,
                "page_index": table_page,
                "pages": pages,
                "bbox_union": _union(bboxes) if bboxes else None,
                "source_candidate_ids": [c.get("id") for c in table_buf],
                "confidence": 0.9,
                "confidence_tier": "inferred_candidate",
                "review_reasons": [] if bboxes else ["no_page_bbox"],
                "review_notes": "markdown 表格行聚合候选；列对齐/表头需人工核对，不解析为工程量。",
                "source_schema": SOURCE_SCHEMA,
                "final_quantity": False,
            })
        table_buf = []
        table_page = None

    for cand in candidates:
        text = str(cand.get("text") or "").strip()
        if not text:
            continue
        page = cand.get("page_index") or cand.get("page") or 1
        # 表格行处理
        if TABLE_LINE_RE.match(text):
            if table_buf and page != table_page:
                flush_table()
            table_buf.append(cand)
            table_page = page
            continue
        flush_table()
        # 轴号：整行单字母
        if AXIS_LINE_RE.match(text):
            annotations.append(_make_annotation(
                "axis", "轴号", text, text, cand, None, True,
                "单字母整行，疑似轴号；也可能是图例/单位缩写，人工核对"))
        # 规则标注
        for kind, label, pattern, unit, review, note in ANNOTATION_RULES:
            for m in re.finditer(pattern, text):
                matched = m.group(0)
                if not matched or not matched.strip():
                    continue
                annotations.append(_make_annotation(
                    kind, label, matched, text, cand, unit, review, note))

    flush_table()
    # 去重：同页同类型同值同候选
    seen: set[str] = set()
    uniq: list[dict] = []
    for a in annotations:
        key = (a["page_index"], a["kind"], a["value"], a.get("source_candidate_id"))
        if key in seen:
            continue
        seen.add(key)
        uniq.append(a)
    return uniq, tables


def _union(bboxes: list[list[float]]) -> list[float]:
    xs0 = min(b[0] for b in bboxes); ys0 = min(b[1] for b in bboxes)
    xs1 = max(b[2] for b in bboxes); ys1 = max(b[3] for b in bboxes)
    return [round(xs0, 3), round(ys0, 3), round(xs1, 3), round(ys1, 3)]


def build_payload(source: str, candidates: list[dict], annotations: list[dict], tables: list[dict]) -> dict:
    by_kind: dict[str, int] = OrderedDict()
    for a in annotations:
        by_kind[a["kind"]] = by_kind.get(a["kind"], 0) + 1
    return {
        "schema": SCHEMA,
        "source": source,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_candidate_count": len(candidates),
        "summary": {
            "annotation_count": len(annotations),
            "table_count": len(tables),
            "by_kind": by_kind,
            "confirmed_evidence": sum(1 for a in annotations if a["confidence_tier"] == "confirmed_evidence"),
            "inferred_candidate": sum(1 for a in annotations if a["confidence_tier"] == "inferred_candidate"),
            "review_required": sum(1 for a in annotations if a["confidence_tier"] == "review_required"),
        },
        "annotations": annotations,
        "tables": tables,
        "boundary": (
            "只从 PDF 识图文字候选中提取工程标注语义候选与表格行候选。"
            "bbox 为行级（bbox_scope=row），非子串精确定位；不改原候选、不输出量、"
            "不判合规，final_quantity=false。歧义项进 review_required，需人工核对。"
        ),
    }


def to_markdown(payload: dict) -> str:
    s = payload["summary"]
    lines = [
        "# PDF 工程标注候选",
        "",
        f"- 输入候选：{payload['input_candidate_count']}",
        f"- 标注候选：{s['annotation_count']}（待核对 {s['review_required']}）",
        f"- 表格候选：{payload['summary'].get('table_count', 0)}",
        "",
        "> 本文件只输出识图候选（bbox 为行级），final_quantity=false；不输出工程量、材料量或造价。",
        "",
        "## 标注明细",
    ]
    for a in payload["annotations"]:
        loc = f"p{a['page_index']}" + (f" @ {a['bbox']}" if a.get("bbox") else " @ 无坐标")
        lines.append(f"- [{a['kind_label']}] {a['value']} — {loc} — {a['confidence_tier']}")
        lines.append(f"  - 原文：{a['row_text']}")
        if a.get("review_notes"):
            lines.append(f"  - 说明：{a['review_notes']}")
    if payload["tables"]:
        lines += ["", "## 表格候选"]
        for t in payload["tables"]:
            lines.append(f"- 表格 p{t['page_index']}，{t['row_count']} 行（{t['confidence_tier']}）")
            for row in t["rows"][:12]:
                lines.append(f"  - {row}")
            if t["row_count"] > 12:
                lines.append(f"  - … 另 {t['row_count'] - 12} 行")
    return "\n".join(lines)


def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    ap = argparse.ArgumentParser(description="PDF 识图候选的工程标注语义层")
    ap.add_argument("input", help="*.pdf识图.json（v0 契约）或候选列表 JSON")
    ap.add_argument("--out-dir", default=None, help="输出目录；默认与输入同目录")
    ap.add_argument("--format", choices=["json", "md"], default="json", help="stdout 输出格式")
    ap.add_argument("--json-out", default=None, help="额外写出 JSON 路径")
    args = ap.parse_args()

    src = Path(args.input)
    if not src.exists():
        print(json.dumps({"error": f"输入不存在: {src}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    try:
        payload = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(json.dumps({"error": f"JSON 解析失败: {exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    candidates = _iter_candidates(payload)
    annotations, tables = annotate(candidates)
    result = build_payload(str(src), candidates, annotations, tables)

    out_dir = Path(args.out_dir) if args.out_dir else src.parent
    if args.out_dir or args.json_out:
        out_dir.mkdir(parents=True, exist_ok=True)
        json_path = Path(args.json_out) if args.json_out else out_dir / f"{src.stem}.标注.json"
        json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        (out_dir / f"{src.stem}.标注.md").write_text(to_markdown(result), encoding="utf-8")

    if args.format == "md":
        print(to_markdown(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
