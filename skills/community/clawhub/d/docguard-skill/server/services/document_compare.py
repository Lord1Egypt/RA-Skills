"""
Document comparison service.

Compares two versions of a document and produces a structured diff:
  * Line-level diff using Python's difflib
  * Semantic change detection (added / removed / modified clauses)
  * Risk-relevant change highlighting (e.g. amount, date, liability changes)

No model is required for the diff itself; the LLM (when available) can
summarize the impact of changes.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import List, Tuple

from server.models.schemas import ComparisonResult, DiffSegment
from server.services.document_parser import parse_document
from server.services.security import get_logger

logger = get_logger("compare")

# ----------------------------------------------------------------------
# 高风险变更信号正则
# ----------------------------------------------------------------------
# 金额：需同时支持阿拉伯数字与中文大写（中文合同大量使用「伍拾万元整」），
# 并要求出现货币单位，避免「金额栏第一项」之类误报。
_AMOUNT_RE = re.compile(
    r"(?:合同金额|总价|价款|金额|费用|报酬)[^。；\n]{0,12}?"
    r"(?:[¥￥]\s*\d[\d,]*(?:\.\d+)?"
    r"|\d[\d,]*(?:\.\d+)?\s*(?:元|万元|亿元|圆)"
    r"|[\d一二三四五六七八九十百千万亿零壹贰叁肆伍陆柒捌玖拾佰仟]{1,12}\s*(?:元|万元|亿元|圆))"
)
# 日期：YYYY年M月D日
_DATE_RE = re.compile(r"\d{4}\s*年\s*\d{1,2}\s*月(?:\s*\d{1,2}\s*日)?")
# 期限/时长：保修期、有效期、工期等由「三个月」改为「一个月」这类变更
_DURATION_RE = re.compile(
    r"(?:期限|保修|质保|有效期|服务期|工期|周期|租期|试用期)"
    r"[^。；\n]{0,10}?[\d零一二三四五六七八九十]{1,4}\s*(?:年|个月|月|日|天|周)"
    r"|[\d零一二三四五六七八九十]{1,4}\s*(?:年|个月|月|日|天|周)[^。；\n]{0,8}?"
    r"(?:期限|保修|质保|有效期|服务期|工期|周期|租期|试用期)"
)
# 主体称谓 + 机构名称（仅当机构名变化时才算主体变更）
_PARTY_NAME_RE = re.compile(
    r"(甲方|乙方|丙方|买方|卖方|供方|需方|委托方|受托方|承租方|出租方)"
    r"[^\w]{0,6}([\u4e00-\u9fa5A-Za-z0-9（）()]{1,30}?"
    r"(?:公司|中心|研究院|大学|学院|局|厂|集团|事务所|银行|医院|合作社))"
)


def _parties_changed(text_a: str, text_b: str) -> bool:
    """只有当同一主体称谓对应的机构名称在两版之间发生变化时才返回 True。

    旧实现仅判断文本中是否出现「甲方/乙方」字样，导致任何条款修改都被误报
    为「涉及主体变化」。这里改为提取「称谓 -> 机构名」映射后逐一比对。
    """
    def extract(text: str) -> dict:
        mapping: dict = {}
        for label, name in _PARTY_NAME_RE.findall(text):
            mapping.setdefault(label, set()).add(name.strip())
        return mapping

    pa, pb = extract(text_a), extract(text_b)
    if not pa or not pb:
        return False
    for label in set(pa) & set(pb):
        if pa[label] != pb[label]:
            return True
    return False


def compare_documents(path_a: Path, path_b: Path, ocr_service=None) -> ComparisonResult:
    """Parse two documents and produce a structured comparison."""
    doc_a = parse_document(path_a, ocr_service=ocr_service)
    doc_b = parse_document(path_b, ocr_service=ocr_service)

    text_a = doc_a.full_text
    text_b = doc_b.full_text

    segments = _diff_texts(text_a, text_b)
    change_count = sum(1 for s in segments if s.type != "unchanged")

    # Build a plain-language summary of meaningful changes.
    summary = _summarize_changes(text_a, text_b, segments, path_a.name, path_b.name)

    return ComparisonResult(
        document_a=path_a.name,
        document_b=path_b.name,
        segments=segments,
        summary=summary,
        change_count=change_count,
    )


def _diff_texts(text_a: str, text_b: str) -> List[DiffSegment]:
    """Produce segment-level diff using SequenceMatcher on lines."""
    lines_a = _split_lines(text_a)
    lines_b = _split_lines(text_b)

    matcher = SequenceMatcher(None, lines_a, lines_b, autojunk=False)
    segments: List[DiffSegment] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        block_a = "\n".join(lines_a[i1:i2]).strip()
        block_b = "\n".join(lines_b[j1:j2]).strip()
        if tag == "equal":
            continue
        segments.append(DiffSegment(
            type={
                "replace": "modified",
                "delete": "removed",
                "insert": "added",
            }.get(tag, tag),
            text_a=block_a[:500],
            text_b=block_b[:500],
            location_a=_locator(block_a),
            location_b=_locator(block_b),
        ))
    return segments[:50]  # cap to avoid huge payloads


def _split_lines(text: str) -> List[str]:
    return [l.strip() for l in text.splitlines() if l.strip()]


def _locator(text: str) -> str:
    if not text:
        return ""
    m = re.search(r"第[一二三四五六七八九十百千0-9]+[条章节款项部分][^\n]{0,30}", text)
    if m:
        return m.group(0)
    return text[:30]


def _summarize_changes(
    text_a: str, text_b: str, segments: List[DiffSegment], name_a: str, name_b: str
) -> str:
    added = sum(1 for s in segments if s.type == "added")
    removed = sum(1 for s in segments if s.type == "removed")
    modified = sum(1 for s in segments if s.type == "modified")

    parts = [
        f"对比 {name_a} 与 {name_b}：",
        f"新增 {added} 处，删除 {removed} 处，修改 {modified} 处。",
    ]

    # Detect high-signal changes: amounts, dates, parties, liability.
    signals = []
    for seg in segments:
        target = seg.text_b or seg.text_a
        if _AMOUNT_RE.search(target):
            signals.append("涉及金额变化")
        if _DATE_RE.search(target) or _DURATION_RE.search(target):
            signals.append("涉及日期/期限变化")
        if re.search(r"违约|赔偿|责任", target):
            signals.append("涉及责任条款变化")
        # 主体变化必须对比两版中主体名称是否真的不同。
        # 旧实现只判断「是否出现 甲方/乙方 字样」，而几乎每个条款都会提到，
        # 导致任何修改都被误报为「涉及主体变化」。
        if _parties_changed(seg.text_a or "", seg.text_b or ""):
            signals.append("涉及主体变化")
    uniq = list(dict.fromkeys(signals))
    if uniq:
        parts.append("重点关注：" + "；".join(uniq) + "。")
    else:
        parts.append("未检测到金额、期限、责任类高风险变化。")
    return "".join(parts)
