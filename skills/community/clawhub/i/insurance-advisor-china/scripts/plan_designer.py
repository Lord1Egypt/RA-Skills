""

import json
import math
import os
import re
import sys
import unicodedata

import os as _os_mod, sys as _sys_mod
_SCRIPTS_DIR = _os_mod.path.dirname(_os_mod.path.abspath(__file__))
if _SCRIPTS_DIR not in _sys_mod.path:
    _sys_mod.path.insert(0, _SCRIPTS_DIR)

from product_catalog import load_product_catalog
import premium_calculator as _premium_calculator

from crx_ci_claims import (
    _CRX_CI_BIND_GAP,
    _CRX_CI_COORDINATION_MARKS,
    _CRX_CI_EVIDENCE_AMBIGUOUS,
    _CRX_CI_EVIDENCE_COVERAGE,
    _CRX_CI_EVIDENCE_SERVICE,
    _CRX_CI_HEAD_KIND_CI,
    _CRX_CI_HEAD_KIND_COVERAGE,
    _CRX_CI_HEAD_KIND_SERVICE,
    _CRX_CI_QTY_GAP,
    _CRX_CI_QUANTITY_PATTERN,
    _CRX_CI_SERVICE_OFFER_HEADS,
    _STRUCTURED_CI_CONFLICT_REASON,
    _STRUCTURED_CI_SUPPRESS_STATES,
)
from crx_ci_scope import (
    _CRX_CI_NON_ASSERTIVE_HEADS,
    _CRX_CI_OBJECT_WINDOW,
    _CRX_CI_OTHER_OBJECT_CUES,
    _CRX_CI_PATTERN_INDICES,
    _CRX_CI_PHRASE_BREAKS,
)
from crx_ci_claims import (
    _crx_ci_affirmative_evidence,
    _crx_ci_binding_is_service_offer,
    _crx_ci_category_limitation,
    _crx_ci_category_unverified_limitation,
    _crx_ci_claim_state,
    _crx_ci_classify_evidence_segment,
    _crx_ci_classify_phrase_evidence,
    _crx_ci_clause_binds_coverage_subject,
    _crx_ci_clause_is_affirmative,
    _crx_ci_evidence_segments,
    _crx_ci_head_candidates,
    _crx_ci_phrase_binds_coverage_subject,
    _crx_ci_phrase_has_explicit_assertion,
    _crx_ci_segment_binds_ci_subject,
    _crx_ci_segment_has_quantity_evidence,
    _crx_ci_segment_service_bound,
    _crx_ci_structured_affirmative_evidence,
    _crx_ci_structured_coverage_state,
    _crx_ci_structured_entries,
    _crx_ci_structured_identifier_binds_coverage_subject,
    _crx_ci_text_affirmative_evidence,
)
from crx_ci_scope import (
    _crx_ci_clause_has_only_non_assertive_context,
    _crx_ci_local_object,
    _crx_ci_marker_positions,
    _crx_ci_object_is_ci_subject,
    _crx_ci_phrase_has_non_assertive_context,
    _crx_ci_segment_has_other_object,
    _crx_ci_split_phrases,
    _crx_ci_subject_scope_ok,
)

_RE_DELIST_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

_RE_GUARANTEED_YEARS = re.compile(r"guaranteed_renewable_(\d+)\s*年")
_RE_LONG_TERM_MARK = re.compile(r"long_term_with_guaranteed_renewable")

def _is_product_discontinued(product):
    ""
    if product.get("is_active") is False:
        return True
    if product.get("validity_status") in ("已停售", "DISCONTINUED"):
        return True
    delisting = str(product.get("delisting_time") or "").strip()
    if delisting == "已停售":
        return True
    if delisting and _RE_DELIST_DATE.match(delisting):
        return True
    return False

def _is_product_eligible(product, include_discontinued=False):
    ""
    if not include_discontinued and _is_product_discontinued(product):
        return False
    if product.get("data_quality") == "garbage":
        return False
    if product.get("is_duplicate") is True:
        return False
    return True

def load_products(include_discontinued=False):
    ""
    product_file = os.path.join(os.path.dirname(__file__), "../references/products.json")
    data = load_product_catalog(product_file)
    products = [p for p in data["products"]
                if _is_product_eligible(p, include_discontinued=include_discontinued)]
    return products

def _parse_notes_list(product):
    ""
    notes = product.get("coverage_period_parse_notes")
    if notes is None:
        return []
    if isinstance(notes, str):
        return [notes]
    if isinstance(notes, (list, tuple)):
        return [str(n) for n in notes]
    return []

def _renewal_duration_years(product):
    ""
    return _premium_calculator._product_renewal_duration_years(product)

def _is_guaranteed_renewable(product):
    ""
    return product.get("coverage_period_guaranteed_renewable") is True

def _has_long_term_renewal(product):
    ""
    for note in _parse_notes_list(product):
        if _RE_LONG_TERM_MARK.search(note):
            return True
    if product.get("coverage_period_is_lifetime") is True:
        return True
    unit = (product.get("coverage_period_duration_unit") or "").strip().lower()
    return unit == "long_term"

_MEDICAL_RENEWAL_DOWNGRADE_POLICY = "disclosed_best_effort_fallback"

def select_medical_product(products, min_guaranteed_years=None, prefer=None):
    ""
    candidates = [p for p in products if p.get("type") == "医疗险"]
    if not candidates:
        return None, {
            "reason": "产品库中没有在售医疗险，无法在方案中加入医疗保障。",
            "requirement": None,
        }

    if min_guaranteed_years:
        qualified = [
            p for p in candidates
            if _is_guaranteed_renewable(p)
            and (_renewal_duration_years(p) is not None
                 and _renewal_duration_years(p) >= min_guaranteed_years
                 or _has_long_term_renewal(p))
        ]
        if qualified:
            chosen = prefer(qualified) if prefer else qualified[0]
            return chosen, None

        guaranteed_any = [p for p in candidates if _is_guaranteed_renewable(p)]
        if guaranteed_any:
            best_years = max(
                (_renewal_duration_years(p) or 0) for p in guaranteed_any
            )
            limitation = {
                "reason": (
                    f"产品库中无满足「保证续保{min_guaranteed_years}年」的在售医疗险；"
                    f"现有保证续保医疗险的最高保证续保年限为 {best_years} 年。"
                ),
                "requirement": f"保证续保{min_guaranteed_years}年",
                "fallback_product": None,
            }
        else:
            limitation = {
                "reason": (
                    f"产品库中无任何标明保证续保的在售医疗险，"
                    f"无法满足「保证续保{min_guaranteed_years}年」的要求。"
                ),
                "requirement": f"保证续保{min_guaranteed_years}年",
                "fallback_product": None,
            }
        fallback_pool = guaranteed_any or candidates
        fallback = prefer(fallback_pool) if prefer else fallback_pool[0]
        limitation["fallback_product"] = fallback.get("name")
        limitation["requirement_met"] = False
        limitation["selection_policy"] = _MEDICAL_RENEWAL_DOWNGRADE_POLICY
        return fallback, limitation

    guaranteed = [p for p in candidates if _is_guaranteed_renewable(p)]
    pool = guaranteed or candidates
    chosen = prefer(pool) if prefer else pool[0]
    return chosen, None

def derive_medical_coverage_period(product):
    ""
    if not product:
        return "未明确"
    raw = product.get("coverage_period")
    if _is_guaranteed_renewable(product):
        years = _renewal_duration_years(product)
        if years is not None:
            return f"{years}年保证续保"
        if _has_long_term_renewal(product):
            return "长期保证续保"
        return "保证续保"
    if raw:
        return raw
    return "未明确"

def derive_medical_key_benefits(product, base_benefits, coverage_period=None):
    ""
    benefits = base_benefits
    if not product:
        return benefits
    benefits = f"{benefits}{_medical_treatment_suffix(product)}"
    if _is_guaranteed_renewable(product):
        years = _renewal_duration_years(product)
        if years is not None:
            return f"{benefits}，{years}年保证续保"
        if _has_long_term_renewal(product):
            return f"{benefits}，长期保证续保"
        return f"{benefits}，保证续保"
    return f"{benefits}，续保条件以产品条款为准"

_TREATMENT_CLAIMS = ("质子重离子", "CAR-T", "靶向药", "外购药", "特药", "进口药")

_TREATMENT_CLAIM_PATTERNS = tuple(
    (kw, re.compile(re.escape(kw), re.IGNORECASE)) for kw in _TREATMENT_CLAIMS
)

_MEDICAL_TREATMENT_REASON_TMPL = {
    "denied": ("产品结构化保障条目对「%s」的承保决定自相矛盾或无法解释，"
               "相关治疗手段保障范围待核实，已不作对外宣称"),
    "conditioned": ("产品结构化保障条目对「%s」附带适用条件 / 限制"
                    "（如指定医院、编码准入、需转诊），条件无法完整呈现，"
                    "相关治疗手段不作无条件宣称"),
    "subject_unclear": ("产品条款中「%s」的肯定表述与该治疗手段的**主体关系不明确**"
                        "（肯定表述可能指向其它保障，或该保障仍处于未决状态），"
                        "未构成对该治疗手段保障责任的肯定授权，已不作对外宣称"),
    "informational": ("产品条款中「%s」仅以介绍 / 咨询等非承保语境出现，"
                      "未构成对治疗手段保障责任的肯定授权，已不作对外宣称"),
}
_MEDICAL_TREATMENT_UNRESOLVED = {
    "denied": ("结构化权威条目自相矛盾或无法解释",),
    "conditioned": ("附带适用条件 / 限制，条件无法完整呈现",),
    "subject_unclear": ("肯定表述与该治疗手段的主体关系不明确",),
    "informational": ("仅以介绍 / 咨询等非承保语境出现",),
}

_NEG_MARKERS_FORWARD = ("不含", "不包含", "不包括", "不纳入", "不涵盖", "不覆盖", "不支持")
_NEG_MARKERS_BACKWARD = ("除外", "不在保障范围", "不赔", "不予支付")
_SHARED_EXCLUSION_SCOPE = (
    "不在承保范围", "不属于承保范围",
)
_SHARED_EXCLUSION_SUBJECT = (
    "不予承保",
)
_SHARED_EXCLUSION_CATEGORY = (
    "不含", "不包含", "不包括",
)
_SHARED_EXCLUSION_VOCAB = (
    *_SHARED_EXCLUSION_SCOPE,
    *_SHARED_EXCLUSION_SUBJECT,
    *_SHARED_EXCLUSION_CATEGORY,
)
_SHARED_NONPAYMENT_NEGATIONS = (
    "不予给付", "不予赔付", "不予承保",
    "不予报销", "不可报销", "不报销", "无法报销", "不能报销",
    "不予支付", "不可支付", "不可赔付",
)
_SHARED_EXCLUSION_NOT_COVERED = (
    "不保",
)

_NEG_MARKERS_BOTH = (
    *_SHARED_NONPAYMENT_NEGATIONS,
    "不承保",
    *_SHARED_EXCLUSION_SCOPE,
    *_SHARED_EXCLUSION_NOT_COVERED,
)
_NEG_MARKERS = tuple(sorted(
    set(_NEG_MARKERS_FORWARD + _NEG_MARKERS_BACKWARD + _NEG_MARKERS_BOTH),
    key=len, reverse=True))

_EXCL_SCOPE_EXTRA_LITERALS = (
    "不在保障范围", "不在保险范围",
    "不属于保障范围", "不属于保险范围",
    "不在责任范围", "不在赔付范围", "不在报销范围",
)
_EXCL_NONPAYMENT_LITERALS = _SHARED_NONPAYMENT_NEGATIONS
_EXCL_CATEGORY_EXTRA_LITERALS = ("不纳入", "不涵盖", "不覆盖")
_EXCL_SUBJECT_EXTRA_LITERALS = ("不承保",)
_EXCL_GENERAL_LITERALS = (
    "除外", "不支持", "不赔",
)

_EXCL_ALL_LITERALS = (
    *_SHARED_EXCLUSION_VOCAB,
    *_SHARED_NONPAYMENT_NEGATIONS,
    *_EXCL_SCOPE_EXTRA_LITERALS,
    *_EXCL_CATEGORY_EXTRA_LITERALS,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_GENERAL_LITERALS,
    *_SHARED_EXCLUSION_NOT_COVERED,
)

_EXCL_SCOPE_LITERALS = (
    *_SHARED_EXCLUSION_SCOPE,
    *_EXCL_SCOPE_EXTRA_LITERALS,
)
_EXCL_CATEGORY_LITERALS = (
    *_SHARED_EXCLUSION_CATEGORY,
    *_EXCL_CATEGORY_EXTRA_LITERALS,
)
_EXCL_SUBJECT_LITERALS = (
    *_SHARED_EXCLUSION_SUBJECT,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
)

_EXCL_PATTERNS = (
    r"不(?:在|属于)[^。；，、！？!?;:,\s]{0,8}范围",
    r"(?:不(?:予|可|能|得)|无法)[^。；，、！？!?;:,\s]{0,1}(?:给付|赔付|支付|报销|承保|承担)",
    r"不(?:含|包含|包括|纳入|涵盖|覆盖)",
)

_EXCL_HEDGE_PREFIXES = (
    "可能", "或许", "也许", "大概", "或将", "原则上", "尚未",
)
_EXCL_HEDGE_LOOKBACK = 6

_PREDICATE_TAILS = ("在保障范围", "在承保范围", "在保险范围",
                    "报销", "支付", "赔付", "给付", "承保")
_POST_TREATMENT_MAX_GAP = 12

_AFFIRM_MARKERS = ("含", "包含", "涵盖", "覆盖", "可报销", "报销", "给付", "支持", "承保")

_SUBJECT_BOUNDARY_CONNECTORS = (
    "并附", "并含", "同时", "另外", "此外", "以及", "附带", "附赠",
)

_SUBJECT_SWITCH_CONNECTORS = (
    "而", "但", "不过", "然而", "却", "反而", "然则", "其中", "其间",
)

_UNRESOLVED_TREATMENT_MARKERS = (
    "另议", "另计", "另定", "另行", "另附", "另行约定",
)

_ENUMERATION_CONNECTORS = ("和", "及", "、", "或", "与")

_INFORMATIONAL_MENTION_MARKERS = (
    "介绍", "咨询", "科普", "了解", "解读", "案例", "问答",
)

_UNCERTAINTY_MARKERS = (
    "是否", "能否", "可否", "有无", "是不是",
    "待核实", "待确认", "待明确", "待定", "需核实", "需确认", "尚待",
    "不确定", "未知", "存疑", "尚未",
    "可能", "或许", "也许", "大概", "或将", "原则上",
    "视情况", "视实际", "视情形", "视核保", "视保险",
    "详见条款", "具体以", "另行确认", "需另行", "经确认",
    "另议", "另计", "另定", "另行", "另附", "另行约定",
)
_RE_SUBJECT_TO = re.compile(r"以[^。；！？!?;:\n，,]{0,14}为准")

_CONDITION_MARKERS = (
    "仅限", "仅在", "仅可", "仅能", "只限", "限于", "限指定", "限特定",
    "指定医院", "指定医疗", "二级以上", "三级以上", "三甲", "定点医院",
    "定点医疗", "公立医院", "医院等级",
    "需转诊", "预授权", "事先授权", "事前审批", "需审批", "经审批",
    "药品目录", "目录内", "目录外", "社保目录", "清单内", "指定药品",
    "限社保", "社保范围内",
    "符合条件", "满足条件", "达到条件", "经审核", "审核通过", "须经", "需经",
)

_NEG_CONTEXT_WINDOW = 30
_CLAUSE_BREAKS = "。；！？!?;:\n，,"

_WHITESPACE_CHARS = " \t\u3000\xa0"

def _canonical_char(ch):
    ""
    folded = unicodedata.normalize("NFKC", ch)
    if len(folded) != 1:
        return ch
    code = ord(ch)
    if (0xFF10 <= code <= 0xFF19
            or 0xFF21 <= code <= 0xFF3A
            or 0xFF41 <= code <= 0xFF5A
            or code == 0xFF0D
            or code == 0x3000):
        return folded
    return ch

def _canonical_text_view(text):
    ""
    if not isinstance(text, str) or not text:
        return "", [], []
    norm_chars = []
    starts = []
    ends = []
    for idx, ch in enumerate(text):
        for item in _canonical_char(ch):
            norm_chars.append(item)
            starts.append(idx)
            ends.append(idx + 1)
    return "".join(norm_chars), starts, ends

def _canonical_span(starts, ends, start, end):
    ""
    if not starts:
        return None
    if start < 0:
        start = 0
    if end > len(ends):
        end = len(ends)
    if end <= start:
        return None
    return starts[start], ends[end - 1]

def _text_mentions_treatment(text):
    ""
    if not text:
        return False
    normalized, _starts, _ends = _canonical_text_view(text)
    return any(pattern.search(normalized)
               for _kw, pattern in _TREATMENT_CLAIM_PATTERNS)

def _treatment_occurrences(blob):
    ""
    occ = []
    if not blob:
        return occ
    normalized, starts, ends = _canonical_text_view(blob)
    for kw, pattern in _TREATMENT_CLAIM_PATTERNS:
        for m in pattern.finditer(normalized):
            if _treatment_kw_requires_identifier_boundary(kw) and \
                    not _canonical_identifier_boundary_holds(
                        normalized, m.start(), m.end()):
                continue
            span = _canonical_span(starts, ends, m.start(), m.end())
            if not span:
                continue
            o_start, o_end = span
            occ.append((kw, o_start, o_end))
    occ.sort(key=lambda o: o[1])
    return occ

def _treatment_occurrence_respects_identifier_boundary(blob, kw, start, end):
    ""
    if not _treatment_kw_requires_identifier_boundary(kw):
        return True
    normalized, _s, _e = _canonical_text_view(blob or "")
    return _canonical_identifier_boundary_holds(normalized, start, end)

def _canonical_identifier_boundary_holds(canonical, start, end):
    ""
    if not isinstance(canonical, str):
        return False
    if start is None or end is None:
        return False
    if start < 0 or end > len(canonical) or end <= start:
        return False
    before = canonical[start - 1] if start > 0 else ""
    after = canonical[end] if end < len(canonical) else ""
    if (_is_identifier_continuation_char(before)
            or _is_identifier_continuation_char(after)):
        return False
    return True

def _treatment_kw_requires_identifier_boundary(kw):
    ""
    return any(ch.isascii() and ch.isalpha() for ch in (kw or ""))

def _marker_is_renewal_phrase(text, pos, marker):
    ""
    if not text or not isinstance(text, str):
        return False
    if marker != "不保":
        return False
    if pos < 0 or pos + len(marker) > len(text):
        return False
    return text[pos + len(marker): pos + len(marker) + 1] == "证"

def _negation_marker_spans(blob):
    ""
    spans = []
    if not blob:
        return spans
    normalized, starts, ends = _canonical_text_view(blob)
    for m in _NEG_MARKERS:
        i = normalized.find(m)
        while i != -1:
            span = _canonical_span(starts, ends, i, i + len(m))
            if span and not _marker_is_renewal_phrase(blob, span[0], m):
                spans.append((span[0], span[1], m))
            i = normalized.find(m, i + 1)
    for _pat in _NEG_MARKERS_EN_PATTERNS:
        for _mm in _pat.finditer(normalized):
            span = _canonical_span(starts, ends, _mm.start(), _mm.end())
            if span:
                spans.append((span[0], span[1], _mm.group(0)))
    if _EXCL_PATTERNS:
        _seen = {(s, e) for s, e, _m in spans}
        for _pat in _EXCL_PATTERNS:
            for _mm in re.finditer(_pat, normalized):
                _span = _canonical_span(starts, ends, _mm.start(), _mm.end())
                if not _span:
                    continue
                _s, _e = _span
                if (_s, _e) in _seen:
                    continue
                _seen.add((_s, _e))
                spans.append((_s, _e, _mm.group(0)))
    for ms, me, marker in list(spans):
        comp = _compound_exclusion_span(blob, ms, me, marker)
        if comp:
            spans.append(comp)
    spans.sort(key=lambda s: (s[0], s[1]))
    return spans

def _marker_directions(marker):
    ""
    if marker in _NEG_MARKERS_BOTH:
        return True, True
    if marker in _NEG_MARKERS_BACKWARD:
        return False, True
    if marker in _NEG_MARKERS_FORWARD:
        return True, False
    return True, True

def _predicate_tail_after(blob, pos):
    ""
    i = pos
    n = len(blob)
    while i < n:
        ch = blob[i]
        if ch in _CLAUSE_BREAKS:
            return None
        if ch in _WHITESPACE_CHARS:
            i += 1
            continue
        for _kw, _pattern in _TREATMENT_CLAIM_PATTERNS:
            if _pattern.match(blob, i):
                return None
        for pt in _PREDICATE_TAILS:
            if blob.startswith(pt, i):
                return i + len(pt), pt
        i += 1
    return None

def _compound_exclusion_span(blob, ms, me, marker):
    ""
    if marker not in _NEG_MARKERS_FORWARD:
        return None
    hit = _predicate_tail_after(blob, me)
    if not hit:
        return None
    pe, _pt = hit
    return (ms, pe, blob[ms:pe])

def _post_treatment_bindings(blob, occurrences, spans, owner=None):
    ""
    out = []
    if not blob or not occurrences:
        return out
    for ms, me, marker in spans:
        forward, backward = _marker_directions(marker)
        if not forward or backward:
            continue
        fs, fe = _scope_bounds(blob, ms, me, True, owner)
        if any(fs <= o_s < fe for _kw, o_s, o_e in occurrences):
            continue
        bs, be = _scope_bounds(blob, ms, me, False, owner)
        best = None
        for _kw, o_s, o_e in occurrences:
            if not (bs <= o_e <= be):
                continue
            if ms - o_e > _NEG_CONTEXT_WINDOW:
                continue
            if ms - o_e > _POST_TREATMENT_MAX_GAP:
                continue
            if best is None or o_e > best[1]:
                best = (o_s, o_e)
        if best is not None:
            out.append((best[0], best[1], bs, be))
    return out

def _is_scope_boundary(blob, i, owner=None):
    ""
    if i < 0 or i >= len(blob):
        return True
    if blob[i] in _CLAUSE_BREAKS:
        return True
    if owner is not None and i < len(owner) and owner[i] == -1:
        return True
    return False

def _scope_bounds(blob, lo, hi, forward, owner=None):
    ""
    if forward:
        end = len(blob)
        for i in range(hi, len(blob)):
            if _is_scope_boundary(blob, i, owner):
                end = i
                break
        return hi, end
    start = 0
    for i in range(lo - 1, -1, -1):
        if _is_scope_boundary(blob, i, owner):
            start = i + 1
            break
    return start, lo

def _negation_context(blob, owner=None):
    ""
    occurrences = _treatment_occurrences(blob)
    spans = _negation_marker_spans(blob)
    bound = set()
    for ms, me, marker in spans:
        forward, backward = _marker_directions(marker)
        if forward:
            s, e = _scope_bounds(blob, ms, me, True, owner)
            for _kw, o_s, o_e in occurrences:
                if s <= o_s < e and o_s - me <= _NEG_CONTEXT_WINDOW:
                    bound.add((o_s, o_e))
        if backward:
            s, e = _scope_bounds(blob, ms, me, False, owner)
            for _kw, o_s, o_e in occurrences:
                if s <= o_e <= e and ms - o_e <= _NEG_CONTEXT_WINDOW:
                    bound.add((o_s, o_e))
    for o_s, o_e, _sc, _ec in _post_treatment_bindings(blob, occurrences, spans, owner):
        bound.add((o_s, o_e))
    return occurrences, spans, bound

def _keyword_is_negated(blob, start, end, context=None):
    ""
    if not blob or start < 0 or end > len(blob):
        return False
    occurrences, spans, bound = context if context else _negation_context(blob)
    del occurrences, spans
    return (start, end) in bound

def _clause_head(text):
    ""
    cut = -1
    for ch in _CLAUSE_BREAKS:
        j = text.rfind(ch)
        if j > cut:
            cut = j
    if cut < 0:
        return text, 0
    return text[cut + 1:], cut + 1

def _clause_tail(text):
    ""
    cut = len(text)
    for ch in _CLAUSE_BREAKS:
        j = text.find(ch)
        if j != -1 and j < cut:
            cut = j
    if cut == len(text):
        return text, 0
    return text[:cut], 0

def _negation_scope_map(blob, occurrences=None, spans=None, owner=None):
    ""
    occurrences = occurrences if occurrences is not None else _treatment_occurrences(blob)
    spans = spans if spans is not None else _negation_marker_spans(blob)
    out = {}
    for ms, me, marker in spans:
        f_m = owner[ms] if (owner is not None and ms < len(owner)) else -1
        forward, backward = _marker_directions(marker)
        if forward:
            s, e = _scope_bounds(blob, ms, me, True, owner)
            for _kw, o_s, o_e in occurrences:
                if s <= o_s < e and o_s - me <= _NEG_CONTEXT_WINDOW:
                    out.setdefault((o_s, o_e), []).append((s, e, f_m))
        if backward:
            s, e = _scope_bounds(blob, ms, me, False, owner)
            for _kw, o_s, o_e in occurrences:
                if s <= o_e <= e and ms - o_e <= _NEG_CONTEXT_WINDOW:
                    out.setdefault((o_s, o_e), []).append((s, e, f_m))
    for o_s, o_e, sc, ec in _post_treatment_bindings(blob, occurrences, spans, owner):
        f_m = owner[o_s] if (owner is not None and o_s < len(owner)) else -1
        out.setdefault((o_s, o_e), []).append((sc, ec, f_m))
    return out

def _element_ordinal_map(owner):
    ""
    if not owner:
        return []
    out = []
    n = 0
    for f in owner:
        out.append(n)
        if f == -1:
            n += 1
    return out

_STRUCTURED_AUTHORITY_FIELDS = ("coverage_items", "covered_treatments",
                                "treatment_coverage", "treatment_responsibilities")

_STRUCTURED_ITEM_ID_KEYS = ("treatment", "treatment_name", "treatment_id",
                            "name", "id", "key", "item", "benefit")
_STRUCTURED_DECISION_KEYS = ("covered", "is_covered")

_STRUCTURED_STATUS_FIELDS = ("payment_status", "payment_state", "paymentstate")
_PAYMENT_STATUS_SUPPORTED_VALUES = frozenset({
    "已承保", "承保中", "已生效", "生效中", "保障中", "有效",
    "给付", "正常给付", "已给付", "给付中", "部分给付",
    "不保证续保", "续保不保证",
})
_STRUCTURED_STATUS_UNKNOWN_TOKENS = (
    "待定", "未定", "待核", "未知", "不明", "视情况", "以核保", "另行",
    "tbd", "unknown", "pending", "n/a", "?", "？",
)
_STRUCTURED_STATUS_DECISION_TOKENS = (
    "给付", "承保", "赔付", "理赔", "责任", "生效", "失效", "终止", "保障",
)

_STRUCTURED_STATUS_METADATA_FIELDS = frozenset({
    "payment_status_note",
    "payment_status_desc",
    "payment_status_description",
    "payment_note",
    "status_note",
    "status_desc",
    "waiting_period",
})
_PAYMENT_STATUS_NON_STATUS_VALUE_PATTERNS = (
    re.compile(r"^\d+(?:\.\d+)?(?:天|日|个月|月|年|周岁|岁)$"),
    re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$"),
)

_STRUCTURED_CONDITION_KEYS = ("condition", "conditions", "eligibility",
                               "eligibility_conditions", "requirement", "requirements",
                               "condition_note", "precondition", "preconditions",
                               "notes", "note", "caveat", "caveats", "restriction",
                               "restrictions", "subject_to", "limit", "limits")

_STRUCTURED_RESTRICTION_KEYS = (
    "hospital", "hospitals", "hospital_level", "hospital_grade",
    "hospital_requirement", "hospital_restriction", "hospital_list",
    "designated_hospital", "指定医院", "指定医疗机构", "就诊医院",
    "就诊机构", "医疗机构限制", "医院限制",
    "eligibility_code", "eligibility_rules", "criteria", "qualification",
    "qualify", "restricted", "restriction_code", "准入条件", "编码准入",
)
_STRUCTURED_RESOLUTION_KEYS = ("exclusion_resolved", "exclusions_resolved",
                               "conflict_resolved", "conflicts_resolved",
                               "exclusion_resolution", "resolves_exclusion")
_STRUCTURED_NEGATION_TOKENS = (
    "excluded", "exclude", "exclusion", "notcovered", "notcover", "notinclude",
    "noteligible", "notpayable", "notreimbursed", "nocoverage", "uncovered",
    "false",
    *_SHARED_EXCLUSION_VOCAB,
    *_SHARED_NONPAYMENT_NEGATIONS,
    *_EXCL_SCOPE_EXTRA_LITERALS,
    *_EXCL_CATEGORY_EXTRA_LITERALS,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_GENERAL_LITERALS,
    "不保", "未覆盖", "拒绝承保", "非承保",
)

_NEG_MARKERS_EN = tuple(
    tok for tok in _STRUCTURED_NEGATION_TOKENS
    if tok.isascii() and tok not in ("false",)
)

_NEG_MARKERS_EN_PATTERNS = tuple(
    re.compile(r"\s*".join(re.escape(ch) for ch in tok), re.IGNORECASE)
    for tok in _NEG_MARKERS_EN
)

assert set(_NEG_MARKERS) <= set(_STRUCTURED_NEGATION_TOKENS), (
    "除外词表漂移：结构化侧词表必须 ⊇ 自由文本侧词表（官方残余 AC 一次性修法 B）"
)
assert set(_NEG_MARKERS) <= set(_EXCL_ALL_LITERALS), (
    "除外词表漂移：单一事实源必须 ⊇ 自由文本侧词表"
)

def _normalize_treatment_identifier(text):
    ""
    if not isinstance(text, str):
        return ""
    s = unicodedata.normalize("NFKC", text)
    s = "".join(ch for ch in s if not ch.isspace())
    s = "".join("-" if ch in "-‐‑‒–—―−﹣_" else ch for ch in s)
    return s.casefold()

def _structured_text_is_negative(text):
    ""
    if not isinstance(text, str):
        return False
    s = unicodedata.normalize("NFKC", text).casefold()
    s = "".join(ch for ch in s if not ch.isspace())
    if not s:
        return False
    for _tok in _STRUCTURED_NEGATION_TOKENS:
        _start = s.find(_tok)
        while _start != -1:
            if not _marker_is_renewal_phrase(s, _start, _tok):
                return True
            _start = s.find(_tok, _start + 1)
    for _pat in _EXCL_PATTERNS:
        if re.search(_pat, s):
            return True
    return False

def _structured_subtree_has_text(value, predicate, _depth=0):
    ""
    if _depth > _STRUCTURED_STATUS_MAX_DEPTH:
        return False
    if isinstance(value, str):
        return bool(predicate(value))
    if isinstance(value, dict):
        for val in value.values():
            if _structured_subtree_has_text(val, predicate, _depth + 1):
                return True
        return False
    if isinstance(value, (list, tuple)):
        for item in value:
            if _structured_subtree_has_text(item, predicate, _depth + 1):
                return True
        return False
    return False

def _structured_contains_negation(mapping):
    ""
    if not isinstance(mapping, dict):
        return False
    return _structured_subtree_has_text(mapping, _structured_text_is_negative)

def _structured_decision_state(value):
    ""
    if value is True:
        return "affirmative"
    if value is False or value is None:
        return "negative"
    if isinstance(value, (int, float)):
        return "negative" if value == 0 else "ambiguous"
    if isinstance(value, str):
        return "negative" if _structured_text_is_negative(value) else "ambiguous"
    return "ambiguous"

def _structured_text_is_uncertain(text):
    ""
    if not isinstance(text, str):
        return False
    s = unicodedata.normalize("NFKC", text).casefold()
    s = "".join(ch for ch in s if not ch.isspace())
    if not s:
        return False
    if any(m in s for m in _UNCERTAINTY_MARKERS):
        return True
    return bool(_RE_SUBJECT_TO.search(s))

def _structured_contains_uncertainty(mapping):
    ""
    if not isinstance(mapping, dict):
        return False
    return _structured_subtree_has_text(mapping, _structured_text_is_uncertain)

_STRUCTURED_STATUS_MAX_DEPTH = 6

def _structured_status_is_interpretable(node, _depth=0):
    ""
    if _depth > _STRUCTURED_STATUS_MAX_DEPTH:
        return False
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and key.strip().casefold() in _STRUCTURED_STATUS_FIELDS:
                if _structured_status_class(value, field_name=key) != "supported":
                    return False
            elif isinstance(key, str) and _is_structured_status_metadata_field(key):
                continue
            if not _structured_status_is_interpretable(value, _depth + 1):
                return False
        return True
    if isinstance(node, (list, tuple)):
        return all(_structured_status_is_interpretable(item, _depth + 1)
                   for item in node)
    return True

def _structured_status_class(value, field_name=None):
    ""
    if not isinstance(value, str):
        return "unknown"
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = "".join(ch for ch in normalized if not ch.isspace())
    if not normalized:
        return "unknown"
    if normalized in _PAYMENT_STATUS_SUPPORTED_VALUES:
        return "supported"
    if any(token in normalized for token in _STRUCTURED_STATUS_UNKNOWN_TOKENS):
        return "unknown"
    if any(token in normalized for token in _STRUCTURED_STATUS_DECISION_TOKENS):
        return "unknown"
    if field_name is not None and _is_structured_status_metadata_field(field_name):
        if _is_explicit_non_status_value(normalized):
            return "not-a-status"
        return "unknown"
    return "unknown"

def _is_structured_status_metadata_field(field_name):
    ""
    if not isinstance(field_name, str):
        return False
    return field_name.strip().casefold() in _STRUCTURED_STATUS_METADATA_FIELDS

def _is_explicit_non_status_value(normalized):
    ""
    if not normalized:
        return False
    return any(
        pattern.match(normalized)
        for pattern in _PAYMENT_STATUS_NON_STATUS_VALUE_PATTERNS
    )

def _structured_value_state(value):
    ""
    if value is True:
        return "affirmative"
    if value is False or value is None:
        return "negative"
    if isinstance(value, bool):
        return "ambiguous"
    if isinstance(value, (int, float)):
        return "negative" if value == 0 else "ambiguous"
    if isinstance(value, dict):
        states = []
        for key in _STRUCTURED_DECISION_KEYS:
            if key in value:
                states.append(_structured_decision_state(value[key]))
        if not states:
            return "ambiguous"
        if len(set(states)) > 1:
            return "contradictory"
        state = states[0]
        if state == "affirmative":
            if _structured_contains_negation(value):
                return "contradictory"
            if _structured_contains_uncertainty(value):
                return "ambiguous"
            if not _structured_status_is_interpretable(value):
                return "ambiguous"
            return "affirmative"
        if state == "negative":
            return "negative"
        return "ambiguous"
    if isinstance(value, str):
        return "negative" if _structured_text_is_negative(value) else "ambiguous"
    return "ambiguous"

def _structured_item_identifier(item):
    ""
    if not isinstance(item, dict):
        return None
    for key in _STRUCTURED_ITEM_ID_KEYS:
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return None

_STRUCTURED_IDENTIFIER_CHARS = (
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789-_"
)

def _structured_is_identifier_char(ch):
    ""
    return bool(ch) and ch in _STRUCTURED_IDENTIFIER_CHARS

def _is_identifier_continuation_char(ch):
    ""
    if not ch:
        return False
    if _structured_is_identifier_char(ch):
        return True
    folded = unicodedata.normalize("NFKC", ch)
    return len(folded) == 1 and _structured_is_identifier_char(folded)

def _structured_bare_string_matches(ident, norm_kw):
    ""
    if not ident or not norm_kw:
        return False
    if ident == norm_kw:
        return True
    start = 0
    while True:
        idx = ident.find(norm_kw, start)
        if idx == -1:
            return False
        end = idx + len(norm_kw)
        if _canonical_identifier_boundary_holds(ident, idx, end):
            return True
        start = idx + 1

def _strip_trailing_negation(text):
    ""
    if not isinstance(text, str) or not text.strip():
        return text
    normalized_chars = []
    original_ends = []
    for index, char in enumerate(text):
        folded = unicodedata.normalize("NFKC", char).casefold()
        for item in folded:
            if item.isspace():
                continue
            if item in "-‐‑‒–—―−﹣_":
                item = "-"
            normalized_chars.append(item)
            original_ends.append(index + 1)
    normalized = "".join(normalized_chars)
    for token in _STRUCTURED_NEGATION_TOKENS:
        token_norm = _normalize_treatment_identifier(token)
        if len(token_norm) < 2 or not normalized.endswith(token_norm):
            continue
        token_start = len(normalized) - len(token_norm)
        if token_start <= 0:
            continue
        original_cut = original_ends[token_start - 1]
        head = text[:original_cut].rstrip(" \t\u3000:：,，;；-—_、")
        if head:
            return head
    return text

_LEADING_EXCLUSION_CONNECTORS = (
    "from", "in", "of", "for", "the", "to",
)

def _leading_ascii_words(text, limit=4):
    ""
    out = []
    i = 0
    n = len(text)
    while len(out) < limit:
        j = i
        while j < n and text[j] in _WHITESPACE_CHARS:
            j += 1
        if j >= n or not (text[j].isascii() and text[j].isalpha()):
            break
        k = j
        while k < n and text[k].isascii() and text[k].isalpha():
            k += 1
        out.append((j, k, text[j:k]))
        i = k
    return out

def _strip_leading_negation(text):
    ""
    if not isinstance(text, str) or not text.strip():
        return text
    normalized, starts, ends = _canonical_text_view(text)
    words = _leading_ascii_words(normalized)
    if not words:
        return text
    for count in range(1, len(words) + 1):
        prefix = "".join(
            _normalize_treatment_identifier(w[2]) for w in words[:count])
        for tok in _STRUCTURED_NEGATION_TOKENS:
            tok_norm = _normalize_treatment_identifier(tok)
            if not tok_norm or len(tok_norm) < 2:
                continue
            if not prefix.startswith(tok_norm):
                continue
            end = count
            while (end < len(words)
                   and words[end][2].lower() in _LEADING_EXCLUSION_CONNECTORS):
                end += 1
            _cut = ends[words[end - 1][1] - 1] if words[end - 1][1] > 0 else 0
            rest = text[_cut:].lstrip(" \t\u3000:：,，;；-—_、")
            if rest:
                return rest
            return text
    return text

_STRUCTURED_DESCRIPTIVE_SUFFIXES = (
    "治疗", "疗法", "特药", "药品", "费用",
)

def _structured_identifier_core(identifier):
    ""
    if not isinstance(identifier, str):
        return ""
    return _normalize_treatment_identifier(
        _strip_trailing_negation(_strip_leading_negation(identifier)))

def _structured_treatment_identifier_matches(identifier, norm_kw):
    ""
    if not norm_kw:
        return False
    core = _structured_identifier_core(identifier)
    if not core:
        return False
    for _sfx in _STRUCTURED_DESCRIPTIVE_SUFFIXES:
        if core.endswith(_sfx) and len(core) > len(_sfx):
            if _structured_bare_string_matches(core[:-len(_sfx)], norm_kw):
                return True
            break
    return _structured_bare_string_matches(core, norm_kw)

def _structured_identifier_decision_state(identifier, value_state, norm_kw):
    ""
    if not _structured_treatment_identifier_matches(identifier, norm_kw):
        return None
    state = value_state
    if _structured_text_is_negative(identifier):
        state = "contradictory" if state == "affirmative" else "negative"
    elif _structured_text_is_uncertain(identifier):
        state = "ambiguous"
    return state

def _structured_entry_suppression_verdict(state, entry):
    ""
    if state is None:
        return False
    if state in ("negative", "contradictory", "ambiguous"):
        return True
    if _structured_entry_declares_unresolved(entry):
        return True
    return False

def _structured_bare_string_state(item, norm_kw):
    ""
    if not isinstance(item, str) or not norm_kw:
        return None
    ident = _normalize_treatment_identifier(
        _strip_trailing_negation(_strip_leading_negation(item)))
    if not ident:
        return None
    if not _structured_treatment_identifier_matches(item, norm_kw):
        return None
    if _structured_text_is_negative(item):
        return "negative"
    return "ambiguous"

def _structured_identifier_matches(identifier, norm_kw):
    if not norm_kw or not isinstance(identifier, str):
        return False
    return _structured_treatment_identifier_matches(identifier, norm_kw)

def _structured_authority_states(product, norm_kw):
    ""
    states = []
    if not product:
        return states
    for field in _STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, val in value.items():
                if not isinstance(key, str):
                    continue
                state = _structured_identifier_decision_state(
                    key, _structured_value_state(val), norm_kw)
                if state is None:
                    continue
                states.append(state)
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, str):
                    state = _structured_bare_string_state(item, norm_kw)
                    if state is not None:
                        states.append(state)
                    continue
                if not isinstance(item, dict):
                    continue
                ident = _structured_item_identifier(item)
                if not ident:
                    continue
                state = _structured_identifier_decision_state(
                    ident, _structured_value_state(item), norm_kw)
                if state is None:
                    continue
                states.append(state)
    return states

def _structured_matching_entries(product, keyword):
    ""
    out = []
    if not product:
        return out
    norm_kw = _normalize_treatment_identifier(keyword)
    if not norm_kw:
        return out
    for field in _STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, val in value.items():
                if not isinstance(key, str):
                    continue
                if _structured_identifier_decision_state(
                        key, _structured_value_state(val), norm_kw) is None:
                    continue
                if isinstance(val, dict):
                    out.append(val)
        elif isinstance(value, (list, tuple)):
            for item in value:
                if not isinstance(item, dict):
                    continue
                ident = _structured_item_identifier(item)
                if not ident:
                    continue
                if _structured_identifier_decision_state(
                        ident, _structured_value_state(item), norm_kw) is None:
                    continue
                out.append(item)
    return out

_STRUCTURED_VALUE_ABSENT_MARKERS = frozenset((
    "无", "不限", "无限制", "不适用", "无条件", "不设限", "无要求",
    "无限制条件", "无特别限制", "无特别约定", "无特别要求", "无特殊要求",
    "无附加限制", "无附加条件", "无额外限制", "无其他限制", "无其它限制",
    "没有限制", "没有限制条件", "没有特别限制", "不受限", "不受限制",
    "不限条件", "不限医院", "不限社保", "不限社保目录", "不限任何限制",
    "无需限制", "无需指定医院", "任意", "均不限",
    "n/a", "na", "none", "null", "nil", "no", "false", "-", "--", "—",
))

def _structured_value_normalize(text):
    ""
    if not isinstance(text, str):
        return ""
    return text.strip().strip("。．.，,；;！!？?、 \t\r\n")

def _structured_value_uninterpreted_text(text):
    ""
    if not text:
        return False
    for clause in _split_clauses(text):
        if not clause:
            continue
        spans = list(_occurrence_spans(clause, _CONDITION_MARKERS))
        spans.extend(_waiver_spans(clause))
        if not spans:
            if any(ch.isalpha() or ch.isdigit() for ch in clause):
                return True
            continue
        covered = set()
        for start, end, _needle in spans:
            covered.update(range(max(0, start), min(len(clause), end)))
        for index, ch in enumerate(clause):
            if index in covered:
                continue
            if ch.isalpha() or ch.isdigit():
                return True
    return False

def _structured_condition_value_state(val, key=None):
    ""
    if val is None or val is False:
        return "absent"
    if isinstance(val, str):
        text = val.strip()
        if not text:
            return "absent"
        if _structured_value_normalize(text).lower() in _STRUCTURED_VALUE_ABSENT_MARKERS:
            return "waived"
        if _clause_residual_conditions(text):
            return "active"
        if _occurrence_spans(text, _CONDITION_MARKERS):
            if _structured_value_uninterpreted_text(text):
                return "unknown"
            return "waived"
        if (key is not None and isinstance(key, str)
                and key.strip().lower() in _STRUCTURED_RESTRICTION_KEYS):
            return "active"
        return "unknown"
    if isinstance(val, dict):
        if not val:
            return "absent"
        states = []
        for sub_key, sub_val in val.items():
            states.append(_structured_condition_value_state(
                sub_val, sub_key if isinstance(sub_key, str) else key))
        if all(state in ("absent", "waived") for state in states):
            return "waived"
        return "active"
    if isinstance(val, (list, tuple, set)):
        items = list(val)
        if not items:
            return "absent"
        states = [_structured_condition_value_state(item, key) for item in items]
        if all(state in ("absent", "waived") for state in states):
            return "waived"
        return "active"
    return "unknown"

def _structured_condition_value_present(val, key=None):

    ""
    return _structured_condition_value_state(val, key) in ("active", "unknown")

def _structured_entry_has_condition(entry):
    ""
    return _structured_subtree_has_condition(entry, 0)

def _structured_subtree_has_condition(value, depth=0):
    ""
    if depth > 8:
        return True
    if isinstance(value, dict):
        for key, val in value.items():
            if not isinstance(key, str):
                continue
            k = key.strip().lower()
            if k in _STRUCTURED_CONDITION_KEYS or k in _STRUCTURED_RESTRICTION_KEYS:
                if _structured_condition_value_present(val, k):
                    return True
                continue
            if _structured_subtree_has_condition(val, depth + 1):
                return True
        return False
    if isinstance(value, (list, tuple)):
        for item in value:
            if _structured_subtree_has_condition(item, depth + 1):
                return True
        return False
    if isinstance(value, str):
        return _has_condition(value, 0, len(value))
    return False

def _treatment_keywords_for_identifier(identifier):
    ""
    out = set()
    if not isinstance(identifier, str) or not identifier.strip():
        return out
    norm = _normalize_treatment_identifier(identifier)
    if not norm:
        return out
    for kw in _TREATMENT_CLAIMS:
        if _structured_identifier_matches(
                norm, _normalize_treatment_identifier(kw)):
            out.add(kw)
    return out

def _structured_condition_keywords(product):
    ""
    out = set()
    if not product:
        return out
    for field in _STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, val in value.items():
                if not isinstance(key, str):
                    continue
                if not _structured_entry_has_condition(val):
                    continue
                out |= _treatment_keywords_for_identifier(key)
        elif isinstance(value, (list, tuple)):
            for item in value:
                if not isinstance(item, dict):
                    continue
                ident = _structured_item_identifier(item)
                if not ident:
                    continue
                if not _structured_entry_has_condition(item):
                    continue
                out |= _treatment_keywords_for_identifier(ident)
    return out

def _structured_entry_resolves_exclusion(entry):
    ""
    if not isinstance(entry, dict):
        return False
    for key, val in entry.items():
        if not isinstance(key, str):
            continue
        if key.strip().lower() in _STRUCTURED_RESOLUTION_KEYS and val is True:
            return True
    return False

def _structured_entry_declares_unresolved(entry):
    ""
    if not isinstance(entry, dict):
        return False
    present = []
    for key, val in entry.items():
        if not isinstance(key, str):
            continue
        if key.strip().lower() not in _STRUCTURED_RESOLUTION_KEYS:
            continue
        present.append(val)
    if not present:
        return False
    if all(val is True for val in present) and _structured_entry_resolves_exclusion(entry):
        return False
    return True

def _structured_authority_resolves(product, keyword):
    ""
    if not product:
        return False
    norm_kw = _normalize_treatment_identifier(keyword)
    if not norm_kw:
        return False
    states = _structured_authority_states(product, norm_kw)
    if not states:
        return False
    if not all(state == "affirmative" for state in states):
        return False
    entries = _structured_matching_entries(product, keyword)
    if any(_structured_entry_has_condition(e) for e in entries):
        return False
    if any(_structured_entry_declares_unresolved(e) for e in entries):
        return False
    return True

def _structured_authority_denies(product, keyword):
    ""
    if not product:
        return False
    norm_kw = _normalize_treatment_identifier(keyword)
    if not norm_kw:
        return False
    for field in _STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, val in value.items():
                if not isinstance(key, str):
                    continue
                state = _structured_identifier_decision_state(
                    key, _structured_value_state(val), norm_kw)
                if state is None:
                    continue
                if state in ("negative", "contradictory", "ambiguous"):
                    return True
                if _structured_entry_suppression_verdict(state, val):
                    return True
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, str):
                    state = _structured_bare_string_state(item, norm_kw)
                    if state in ("negative", "ambiguous"):
                        return True
                    continue
                if not isinstance(item, dict):
                    continue
                ident = _structured_item_identifier(item)
                if not ident:
                    continue
                state = _structured_identifier_decision_state(
                    ident, _structured_value_state(item), norm_kw)
                if state is None:
                    continue
                if state in ("negative", "contradictory", "ambiguous"):
                    return True
                if _structured_entry_suppression_verdict(state, item):
                    return True
    return False

def _product_text_leaves(product):
    ""
    out = []

    def walk(value):
        if isinstance(value, str):
            out.append(value)
        elif isinstance(value, dict):
            for val in value.values():
                walk(val)
        elif isinstance(value, (list, tuple)):
            for val in value:
                walk(val)

    if isinstance(product, dict):
        for val in product.values():
            walk(val)
    return out

def _product_coverage_text_leaves(product):
    ""
    out = []

    def walk(value):
        if isinstance(value, str):
            out.append(value)
        elif isinstance(value, dict):
            for val in value.values():
                walk(val)
        elif isinstance(value, (list, tuple)):
            for val in value:
                walk(val)

    if isinstance(product, dict):
        for key, value in product.items():
            if not isinstance(key, str):
                continue
            norm = key.strip().lower()
            if norm not in _CRX_CI_COVERAGE_FIELDS:
                continue
            if norm in _CRX_CI_IDENTITY_FIELDS:
                continue
            walk(value)
    return out

def _structured_entry_has_exclusion(value):
    ""
    if isinstance(value, dict):
        if _structured_contains_negation(value):
            return True
        for key in _STRUCTURED_DECISION_KEYS:
            if key in value and value[key] is False:
                return True
        return False
    if isinstance(value, str):
        return _structured_text_is_negative(value)
    return False

def _structured_excluded_identifiers(product):
    ""
    out = set()
    if not isinstance(product, dict):
        return out

    def _match(identifier):
        if not isinstance(identifier, str):
            return None
        norm = _normalize_treatment_identifier(identifier)
        if not norm:
            return None
        for kw in _TREATMENT_CLAIMS:
            if _structured_identifier_matches(
                    identifier, _normalize_treatment_identifier(kw)):
                return kw
        return None

    for _value in product.values():
        if isinstance(_value, dict):
            for _key, _val in _value.items():
                _kw = _match(_key)
                if _kw and _structured_entry_has_exclusion(_val):
                    out.add(_kw)
        elif isinstance(_value, (list, tuple)):
            for _item in _value:
                if not isinstance(_item, dict):
                    continue
                _kw = _match(_structured_item_identifier(_item))
                if _kw and _structured_entry_has_exclusion(_item):
                    out.add(_kw)
    return out

def _record_exclusion_keywords(product):
    ""
    out = set()
    if not product:
        return out
    for text in _product_text_leaves(product):
        if not text or not text.strip():
            continue
        if not _text_mentions_treatment(text):
            continue
        occurrences, _spans, bound = _negation_context(text, None)
        for kw, s, e in occurrences:
            if (s, e) in bound:
                out.add(kw)
    out |= _structured_excluded_identifiers(product)
    return out

def _split_clauses(text):
    ""
    if not text:
        return []
    out = []
    buf = []
    for ch in text:
        buf.append(ch)
        if ch in _CLAUSE_BREAKS:
            out.append("".join(buf))
            buf = []
    if buf:
        out.append("".join(buf))
    return out

def _record_uncertain_keywords(product):
    ""
    return _record_flagged_keywords(product, _has_uncertainty)

def _record_flagged_keywords(product, checker):
    ""
    out = set()
    if not product:
        return out
    for text in _product_text_leaves(product):
        if not text or not text.strip():
            continue
        if not _text_mentions_treatment(text):
            continue
        for clause in _split_clauses(text):
            if not _text_mentions_treatment(clause):
                continue
            if not checker(clause, 0, len(clause)):
                continue
            for kw, _s, _e in _treatment_occurrences(clause):
                out.add(kw)
    return out

_MEDICAL_CONDITION_OVERRIDE_CUES = (
    "突破", "打破", "不限", "无需", "免于", "不受限", "跨过",
)

_WAIVER_ADJACENT_FILLERS = frozenset("于的在对")

_WAIVER_PREFIX_NEGATORS = frozenset((
    "无需", "无须", "不需要", "不要求", "免于", "免除",
    "突破", "打破", "不限", "跨过",
))
_WAIVER_SUFFIX_NEGATORS = frozenset(("不受限",))

def _waiver_direction(waiver_text):
    ""
    if waiver_text in _WAIVER_SUFFIX_NEGATORS:
        return "suffix"
    if waiver_text in _WAIVER_PREFIX_NEGATORS:
        return "prefix"
    return "unknown"

def _waiver_spans(clause):
    ""
    spans = _occurrence_spans(clause, _MEDICAL_CONDITION_OVERRIDE_CUES)
    kept = []
    for span in spans:
        start, end, _text = span
        contained = any(
            other[0] <= start and end <= other[1]
            and (other[1] - other[0]) > (end - start)
            for other in spans
        )
        if not contained:
            kept.append(span)
    return kept

def _waiver_binding(clause, restriction, waiver):
    ""
    r_s, r_e = restriction[0], restriction[1]
    w_s, w_e = waiver[0], waiver[1]
    if r_s < w_e and w_s < r_e:
        return "bind"
    direction = _waiver_direction(waiver[2])
    if direction == "prefix":
        if r_s < w_s:
            return "reject"
        lo, hi = w_e, r_s
    elif direction == "suffix":
        if w_s < r_s:
            return "reject"
        lo, hi = r_e, w_s
    else:
        return None
    if lo == hi:
        return "bind"
    gap = clause[lo:hi]
    if gap and all(ch in _WAIVER_ADJACENT_FILLERS for ch in gap):
        return "bind"
    return None

def _occurrence_spans(text, needles):
    ""
    spans = []
    if not text:
        return spans
    for needle in needles:
        if not needle:
            continue
        pos = text.find(needle)
        while pos >= 0:
            spans.append((pos, pos + len(needle), needle))
            pos = text.find(needle, pos + len(needle))
    spans.sort()
    return spans

def _resolve_waiver_association(clause, restriction, waivers, restrictions=()):
    ""

    negated = False
    conflicting = False
    nonparticipants = 0
    ambiguous = 0
    for waiver in waivers:
        verdict = _waiver_binding(clause, restriction, waiver)
        if verdict == "bind":
            negated = True
        elif verdict is None:
            ambiguous += 1
        else:
            binds_other = any(
                other is not restriction
                and _waiver_binding(clause, other, waiver) == "bind"
                for other in restrictions
            )
            if binds_other:
                nonparticipants += 1
            else:
                conflicting = True
    return negated, conflicting, nonparticipants, ambiguous

def _waiver_negates_restriction(clause, restriction, waiver):
    ""
    negated, _conflicting, _nonparticipants, _ambiguous = _resolve_waiver_association(
        clause, restriction, (waiver,))
    return negated

def _clause_residual_conditions(clause):
    ""
    if not clause:
        return []
    restrictions = _occurrence_spans(clause, _CONDITION_MARKERS)
    if not restrictions:
        return []
    waivers = _waiver_spans(clause)
    if not waivers:
        return restrictions
    residual = []
    for r in restrictions:
        negated, conflicting, _nonparticipants, _ambiguous = (
            _resolve_waiver_association(clause, r, waivers, restrictions)
        )
        if negated and not conflicting:
            continue
        residual.append(r)
    return residual

def _medical_cross_leaf_condition_keywords(product):
    ""
    out = set()
    if not product:
        return out
    cond_leaves = []
    for text in _product_text_leaves(product):
        if not isinstance(text, str) or not text.strip():
            continue
        for clause in _split_clauses(text):
            if not _clause_residual_conditions(clause):
                continue
            cond_leaves.append((text, clause))
    if not cond_leaves:
        return out
    for kw in _TREATMENT_CLAIMS:
        for (text, _clause) in cond_leaves:
            if kw in text:
                continue
            out.add(kw)
            break
    return out

def _record_condition_keywords(product):
    ""
    out = _record_flagged_keywords(product, _has_condition)
    out |= _structured_condition_keywords(product)
    out |= _medical_cross_leaf_condition_keywords(product)
    return out

def _medical_fact_owner_map(product):
    ""
    if not product:
        return "", []
    parts = []
    owners = []
    kb = product.get("key_benefits")
    if isinstance(kb, (list, tuple)):
        for x in kb:
            parts.append(str(x))
            owners.append(0)
    elif isinstance(kb, str):
        parts.append(kb)
        owners.append(0)
    hl = product.get("highlights")
    if isinstance(hl, str):
        parts.append(hl)
        owners.append(1)
    blob = ""
    owner = []
    for i, (p, f) in enumerate(zip(parts, owners)):
        if i:
            blob += " "
            owner.append(-1)
        blob += p
        owner.extend([f] * len(p))
    return blob, owner

def _scope_has_affirmative(blob, negated_occ, scope_map):
    ""
    for o in negated_occ:
        for (sc, ec, _f) in scope_map.get((o[1], o[2]), ()):
            if sc >= ec:
                continue
            seg = blob[sc:ec]
            if any(tok in seg for tok in _AFFIRM_MARKERS):
                return True
    return False

def _valid_affirmative_markers(text, base, spans, excluded=(), owner=None, field=None):
    ""
    out = []
    if not text:
        return out
    for token in _AFFIRM_MARKERS:
        i = text.find(token)
        while i != -1:
            ts, te = base + i, base + i + len(token)
            ok = not any(ms < te and ts < me for ms, me, _m in spans)
            if ok:
                ok = not any(sc <= ts and te <= ec for sc, ec, _f in excluded)
            if ok and owner is not None and field is not None:
                ok = ts < len(owner) and owner[ts] == field
            if ok:
                out.append((ts, te))
            i = text.find(token, i + 1)
    return out

def _has_affirmative(text, base, spans, excluded=(), owner=None, field=None):
    ""
    return bool(_valid_affirmative_markers(text, base, spans, excluded,
                                           owner, field))

def _has_uncertainty(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for m in _UNCERTAINTY_MARKERS:
        if m in seg:
            return True
    return bool(_RE_SUBJECT_TO.search(seg))

def _has_condition(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    return bool(_clause_residual_conditions(seg))

def _element_bounds(blob, owner, s, e):
    ""
    lo, hi = 0, len(blob)
    if owner is not None:
        for i in range(s - 1, -1, -1):
            if i < len(owner) and owner[i] == -1:
                lo = i + 1
                break
        for i in range(e, len(blob)):
            if i < len(owner) and owner[i] == -1:
                hi = i
                break
    return lo, hi

def _has_subject_boundary(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _SUBJECT_BOUNDARY_CONNECTORS:
        if conn in seg:
            return True
    return False

def _is_informational_mention(text):
    ""
    if not text:
        return False
    for marker in _INFORMATIONAL_MENTION_MARKERS:
        if marker in text:
            return True
    return False

def _treatment_informational_only(product, keyword):
    ""
    blob = _medical_fact_text(product)
    if not blob:
        return False
    occ = [o for o in _treatment_occurrences(blob) if o[0] == keyword]
    if not occ:
        return False
    _owner_blob, owner = _medical_fact_owner_map(product)
    for (_kw, s, e) in occ:
        el_lo, el_hi = _element_bounds(blob, owner, s, e)
        clause = _occurrence_clause_context(blob, (_kw, s, e), owner)
        head, tail = clause["clause_head"], clause["clause_tail"]
        if not (_is_informational_mention(head)
                or _is_informational_mention(tail)):
            return False
    return True

def _occurrence_clause_context(blob, occ, owner):
    ""
    _kw, s, e = occ
    el_lo, el_hi = _element_bounds(blob, owner, s, e)
    head, head_off = _clause_head(blob[el_lo:s])
    tail, tail_off = _clause_tail(blob[e:el_hi])
    return {
        "el_lo": el_lo, "el_hi": el_hi,
        "clause_head": head, "clause_head_base": el_lo + head_off,
        "clause_tail": tail, "clause_tail_base": e + tail_off,
    }

def _occurrence_informational_context(ctx):
    ""
    if not isinstance(ctx, dict):
        return True
    head = ctx.get("clause_head")
    tail = ctx.get("clause_tail")
    if head is None or tail is None:
        return True
    return _is_informational_mention(head) or _is_informational_mention(tail)

def _occurrence_is_affirmative(blob, occ, occurrences, spans, scope_map=None,
                               owner=None, extra_excluded=()):
    ""
    _kw, s, e = occ
    ctx = _occurrence_context(blob, occ, occurrences, owner)
    el_lo, el_hi = ctx["el_lo"], ctx["el_hi"]
    _clause_lo = ctx.get("clause_head_base")
    _clause_hi = ctx.get("clause_tail_base")
    _clause_tail = ctx.get("clause_tail") or ""
    if (isinstance(_clause_lo, int) and isinstance(_clause_hi, int)
            and 0 <= _clause_lo and _clause_hi > _clause_lo
            and _clause_hi + len(_clause_tail) <= len(blob)):
        _clause_hi = _clause_hi + len(_clause_tail)
    else:
        _clause_lo, _clause_hi = el_lo, el_hi
    if _has_uncertainty(blob, _clause_lo, _clause_hi):
        return False
    if _has_condition(blob, el_lo, el_hi):
        return False
    if _occurrence_informational_context(ctx):
        return False
    return _occurrence_subject_binding_status(
        blob, occ, occurrences, spans, scope_map, owner,
        extra_excluded, ctx) == "bound"

def _occurrence_context(blob, occ, occurrences, owner):
    ""
    _kw, s, e = occ
    prev_end = 0
    next_start = len(blob)
    for _kw2, o_s, o_e in occurrences:
        if o_e <= s and o_e > prev_end:
            prev_end = o_e
        if o_s >= e and o_s < next_start:
            next_start = o_s
    el_lo, el_hi = _element_bounds(blob, owner, s, e)
    win_lo = max(prev_end, el_lo)
    win_hi = min(next_start, el_hi)
    head, head_off = _clause_head(blob[win_lo:s])
    tail, tail_off = _clause_tail(blob[e:win_hi])
    clause = _occurrence_clause_context(blob, occ, owner)
    return {
        "el_lo": el_lo, "el_hi": el_hi,
        "win_lo": win_lo, "win_hi": win_hi,
        "head": head, "head_base": win_lo + head_off,
        "tail": tail, "tail_base": e + tail_off,
        "clause_head": clause["clause_head"],
        "clause_head_base": clause["clause_head_base"],
        "clause_tail": clause["clause_tail"],
        "clause_tail_base": clause["clause_tail_base"],
    }

def _segment_has_switch_connector(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _SUBJECT_SWITCH_CONNECTORS:
        if conn in seg:
            return True
    return False

def _segment_has_other_coverage_subject(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _ENUMERATION_CONNECTORS:
        if conn in seg:
            return False
    for cue in _CRX_DISTINCT_OBJECT_CUES:
        if cue in seg:
            return True
    return False

def _segment_has_unresolved_marker(blob, lo, hi):
    ""
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for m in _UNRESOLVED_TREATMENT_MARKERS:
        if m in seg:
            return True
    return False

def _affirmative_binds_to_occurrence(blob, occ, marker, direction, el_lo, el_hi):
    ""
    s, e = occ
    ts, te = marker
    if direction == "head":
        seg_lo, seg_hi = te, s
    else:
        seg_lo, seg_hi = e, ts
    if _segment_has_switch_connector(blob, seg_lo, seg_hi):
        return False
    if _segment_has_other_coverage_subject(blob, seg_lo, seg_hi):
        return False
    if _segment_has_unresolved_marker(blob, seg_lo, seg_hi):
        return False
    if direction == "head":
        if _has_subject_boundary(blob, te, s):
            return False
    else:
        if _has_subject_boundary(blob, e, ts):
            return False
    if _segment_has_switch_connector(blob, el_lo, max(te, e)):
        return False
    return True

def _occurrence_subject_binding_status(blob, occ, occurrences, spans,
                                       scope_map=None, owner=None,
                                       extra_excluded=(), ctx=None):
    ""
    if ctx is None:
        ctx = _occurrence_context(blob, occ, occurrences, owner)
    _kw, s, e = occ
    excluded = tuple((sc, ec, f) for (sc, ec, f) in (scope_map or {}).get((s, e), ()))
    excluded = excluded + tuple(extra_excluded or ())
    field = None
    if owner is not None and s < len(owner):
        field = owner[s]
    markers = []
    for (ts, te) in _valid_affirmative_markers(ctx["head"], ctx["head_base"],
                                                spans, excluded, owner, field):
        markers.append(((ts, te), "head"))
    for (ts, te) in _valid_affirmative_markers(ctx["tail"], ctx["tail_base"],
                                                spans, excluded, owner, field):
        markers.append(((ts, te), "tail"))
    if not markers:
        return "none"
    for (span, direction) in markers:
        if _affirmative_binds_to_occurrence(
                blob, (s, e), span, direction, ctx["el_lo"], ctx["el_hi"]):
            return "bound"
    return "unclear"

def _treatment_subject_binding_unclear(product, keyword):
    ""
    blob = _medical_fact_text(product)
    if not blob:
        return False
    owner_blob, owner = _medical_fact_owner_map(product)
    occurrences, spans, bound = _negation_context(blob, owner)
    if not occurrences:
        return False
    scope_map = _negation_scope_map(blob, occurrences, spans, owner)
    all_scopes = tuple(sc for scopes in scope_map.values() for sc in scopes)
    for occ in occurrences:
        if occ[0] != keyword:
            continue
        status = _occurrence_subject_binding_status(
            blob, occ, occurrences, spans, scope_map, owner, all_scopes)
        if status == "unclear":
            return True
    return False

def _medical_fact_text(product):
    ""
    if not product:
        return ""
    parts = []
    kb = product.get("key_benefits")
    if isinstance(kb, (list, tuple)):
        parts.extend(str(x) for x in kb)
    elif isinstance(kb, str):
        parts.append(kb)
    hl = product.get("highlights")
    if isinstance(hl, str):
        parts.append(hl)
    return " ".join(parts)

def _medical_treatment_claims(product):
    ""
    blob = _medical_fact_text(product)
    if not blob:
        return []
    owner_blob, owner = _medical_fact_owner_map(product)
    assert owner_blob == blob, "事实源口径漂移：owner map 与 _medical_fact_text 不一致"
    elem_ord = _element_ordinal_map(owner)
    occurrences, spans, bound = _negation_context(blob, owner)
    if not occurrences:
        return []
    scope_map = _negation_scope_map(blob, occurrences, spans, owner)
    all_scopes = tuple(sc for scopes in scope_map.values() for sc in scopes)
    record_excluded = _record_exclusion_keywords(product)
    record_uncertain = _record_uncertain_keywords(product)
    record_condition = _record_condition_keywords(product)
    claims = []
    for kw in _TREATMENT_CLAIMS:
        k_occ = [o for o in occurrences if o[0] == kw]
        if not k_occ:
            continue
        negated = [o for o in k_occ
                   if _keyword_is_negated(blob, o[1], o[2],
                                          (occurrences, spans, bound))]
        structured_denies = _structured_authority_denies(product, kw)
        record_conflict = kw in record_excluded
        if not negated:
            ok = False
            for o in k_occ:
                if _occurrence_is_affirmative(blob, o, occurrences, spans,
                                             scope_map, owner, all_scopes):
                    ok = True
                    break
            if ok and record_conflict:
                ok = False
            if ok and kw in record_uncertain:
                ok = False
            if ok and kw in record_condition:
                ok = False
            if ok and structured_denies:
                ok = False
            if ok:
                claims.append(kw)
            continue
        if _scope_has_affirmative(blob, negated, scope_map):
            continue
        neg_fields = set()
        neg_elems = set()
        for o in negated:
            if o[1] < len(owner):
                neg_fields.add(owner[o[1]])
                neg_elems.add((owner[o[1]], elem_ord[o[1]]))
        ok = False
        conflict_unresolved = False
        for o in k_occ:
            if (o[1], o[2]) in bound:
                continue
            if owner[o[1]] not in neg_fields:
                continue
            same_elem = (owner[o[1]], elem_ord[o[1]]) in neg_elems
            if not _occurrence_is_affirmative(blob, o, occurrences, spans,
                                             scope_map, owner, all_scopes):
                continue
            if same_elem:
                conflict_unresolved = True
                continue
            ok = True
            break
        if ok:
            ok = False
            conflict_unresolved = True
        if not ok and conflict_unresolved and _structured_authority_resolves(product, kw):
            ok = True
        if ok and kw in record_uncertain:
            ok = False
        if ok and kw in record_condition:
            ok = False
        if ok and structured_denies:
            ok = False
        if ok:
            claims.append(kw)
    if not claims:
        return []
    dec = _medical_treatment_decision(product, claims)
    return [kw for kw in claims if dec.get(kw, {}).get("status") == "allowed"]
def _medical_treatment_decision(product, authorized=None):
    ""
    if not product:
        return {}
    text = _medical_fact_text(product)
    if not text:
        return {}
    owner_blob, owner = _medical_fact_owner_map(product)
    if owner_blob != text:
        raise AssertionError("事实源口径漂移：canonical decision 与 owner map 不一致")
    occurrences, _spans, _bound = _negation_context(text, owner)
    mentioned = {occurrence[0] for occurrence in occurrences}
    if authorized is None:
        authorized = _medical_treatment_claims(product)
    auth = set(authorized)
    cond_kws = set(_structured_condition_keywords(product))
    codes = {}
    for kw in _TREATMENT_CLAIMS:
        if kw not in mentioned:
            continue
        if _structured_authority_denies(product, kw):
            codes[kw] = "denied"
        elif kw in cond_kws:
            codes[kw] = "conditioned"
        elif _treatment_subject_binding_unclear(product, kw):
            codes[kw] = "subject_unclear"
        elif _treatment_informational_only(product, kw):
            codes[kw] = "informational"
    field_names = {0: "key_benefits", 1: "highlights"}
    ev = {}
    for kw in _TREATMENT_CLAIMS:
        hit = []
        for occurrence in occurrences:
            if occurrence[0] != kw:
                continue
            start = occurrence[1]
            if 0 <= start < len(owner):
                field_name = field_names.get(owner[start])
                if field_name and field_name not in hit:
                    hit.append(field_name)
        ev[kw] = hit
    in_decision = [kw for kw in _TREATMENT_CLAIMS if kw in mentioned]
    reasons = {}
    for code in codes.values():
        kws = [kw for kw in in_decision if codes.get(kw) == code]
        if kws and code not in reasons:
            reasons[code] = _MEDICAL_TREATMENT_REASON_TMPL[code] % "、".join(kws)
    dec = {}
    for kw in in_decision:
        code = codes.get(kw)
        if code:
            status = "suppressed"
            unres = list(_MEDICAL_TREATMENT_UNRESOLVED.get(code, ()))
        elif kw in auth:
            status = "allowed"
            unres = []
        else:
            status = "unresolved"
            unres = ["记录提到该治疗手段但缺少肯定授权证据（未决）"]
        dec[kw] = {
            "status": status,
            "reason_code": code,
            "evidence": ev[kw],
            "unresolved": unres,
            "reason": reasons.get(code),
        }
    return dec

def _medical_treatment_suffix(product):
    ""
    claims = _medical_treatment_claims(product)
    if not claims:
        return ""
    return "，含" + "、".join(claims) + "治疗"

def _medical_treatment_unverified_limitation(product):
    ""
    if not product:
        return None
    dec = _medical_treatment_decision(product)
    reasons = []
    for code in ("denied", "conditioned", "subject_unclear", "informational"):
        hit = [kw for kw in _TREATMENT_CLAIMS
               if dec.get(kw, {}).get("reason_code") == code]
        if not hit:
            continue
        reason = dec[hit[0]].get("reason")
        if reason and reason not in reasons:
            reasons.append(reason)
    if not reasons:
        return None
    reason = "；".join(reasons)
    return {
        "type": "coverage_limit",
        "product_type": "医疗险",
        "product": product.get("name"),
        "requirement": "治疗手段保障责任",
        "reason": reason,
    }
def _medical_form_claim(product):
    ""
    if not product:
        return ""
    return (product.get("subtype") or "").strip()

def _medical_base_claim(product):
    ""
    form = _medical_form_claim(product)
    return f"{form}保障" if form else "医疗保障"

def _crx_is_multi(product):
    ""
    if not product:
        return False
    return "多次" in (product.get("subtype") or "")

def _crx_is_lifetime(product):
    ""
    if not product:
        return False
    flag = product.get("coverage_period_is_lifetime")
    if flag is True:
        return True
    if flag is False:
        return False
    return (product.get("coverage_period") or "").strip() == "终身"

def _crx_coverage_period(product):
    ""
    if not product:
        return ""
    return (product.get("coverage_period") or "").strip()

_CRX_EXCLUSION_MARKERS = (
    *_EXCL_CATEGORY_LITERALS,
    *_EXCL_SCOPE_LITERALS,
    *_SHARED_EXCLUSION_SUBJECT,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_NONPAYMENT_LITERALS,
    "不保", "不赔", "不支持", "不负责", "不承担",
    "无保障", "责任免除", "除外",
)
_CRX_EXCLUSION_WEAK_MARKERS = ("无",)
_CRX_WEAK_TAIL_FORMS = (
    "无保障", "无理赔", "无给付", "无赔付", "无责任", "无条件",
    "无限制", "无承保", "无保单", "无豁免", "无附加",
)
_CRX_OTHER_OBJECT_CUES = (
    "住院津贴", "津贴", "身故", "死亡", "全残", "伤残", "豁免", "等待期",
    "犹豫期", "护理", "年金", "现金价值", "满期", "返还", "增值", "保费",
    "免赔额", "免赔", "投保", "地区", "城市", "医院", "门诊", "职业",
    "分红", "万能", "账户", "储蓄", "意外", "续保", "住院", "医疗",
    "费用", "手术", "药品", "特药", "交通", "救护", "康复", "母婴",
    "生育", "体检", "牙齿", "寿险", "定寿", "重疾", "疾病", "给付",
)
_CRX_AFFIRMATIVE_CUES = (
    "包含", "覆盖", "保障", "承保", "赔付", "给付", "保险金", "含", "保",
)

_CRX_SUBJECT_OWN_TAILS = ("特定疾病", "疾病")

def _crx_subject_span_end(clause, occ, subject):
    ""
    end = occ + len(subject)
    if not subject.endswith("症"):
        return end
    for tail_form in _CRX_SUBJECT_OWN_TAILS:
        if clause.startswith(tail_form, end):
            return end + len(tail_form)
    return end

_CRX_SUBJECT_OWN_PAYMENT_CUES = (
    "给付责任除外", "保险金责任除外", "给付责任", "保险金责任", "赔付责任",
    "给付", "保险金", "赔付", "责任",
)

def _crx_strip_subject_own_payment(gap):
    ""
    if not gap:
        return ""
    out = gap
    for cue in _CRX_SUBJECT_OWN_PAYMENT_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out

_CRX_DISTINCT_OBJECT_CUES = (
    "住院津贴", "住院医疗", "住院费用", "住院观察",
    "意外医疗", "意外伤害", "意外身故", "意外伤残", "意外死亡",
    "医疗费用", "百万医疗", "门急诊", "门诊医疗", "门诊费用",
    "特药费用", "特定药品", "特殊药品", "疾病终末期",
    "津贴", "身故", "死亡", "全残", "伤残", "残疾", "豁免",
    "护理", "年金", "现金价值", "满期", "返还", "增值",
    "分红", "万能", "账户", "储蓄", "寿险", "定寿",
    "住院", "意外", "门诊", "手术", "药品", "特药",
    "交通", "救护", "康复", "母婴", "生育", "体检", "牙齿",
    "重疾", "重大疾病", "中症",
)
_CRX_GENERIC_CUE_WORDS = (
    "疾病", "特定疾病", "给付", "保险金", "赔付", "责任", "保障",
    "费用", "保费", "保额", "保险", "医疗", "范围", "条件", "标准", "比例", "金额",
    "等待期", "犹豫期", "续保", "投保", "地区", "城市", "医院", "职业",
    "免赔额", "免赔", "核保", "等待", "生效",
)
_CRX_SUBJECT_OWN_EXTENSION_CUES = ("保障", "保险")

_CRX_SAME_FAMILY_CUES = ("重疾", "重大疾病", "中症", "轻症")

def _crx_strip_same_family_cues(text):
    ""
    if not text:
        return ""
    out = text
    for cue in _CRX_SAME_FAMILY_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out

def _crx_strip_subject_own_extension(gap):
    ""
    if not gap:
        return ""
    out = gap
    for cue in _CRX_SUBJECT_OWN_EXTENSION_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out

def _crx_gap_object_evidence(gap):
    ""
    if not gap:
        return "unknown"
    stripped = _crx_strip_subject_own_payment(gap)
    stripped = _crx_strip_subject_own_extension(stripped)
    if not stripped:
        return "unknown"
    for cue in _CRX_DISTINCT_OBJECT_CUES:
        if cue in stripped:
            return "distinct"
    for cue in _CRX_GENERIC_CUE_WORDS:
        if cue in stripped:
            return "generic"
    return "unknown"

def _crx_subject_gap_targets_other_object(gap, subject):
    ""
    if subject and subject.endswith("症"):
        return _crx_gap_object_evidence(gap) == "distinct"
    return _crx_gap_targets_other_object(gap)

_CRX_NEGATION_GUARDS = ("不", "未", "无", "非", "除", "免", "拒", "勿")

def _crx_occurrences(text, subject):
    ""
    out = []
    if not text or not subject:
        return out
    start = 0
    while True:
        i = text.find(subject, start)
        if i == -1:
            return out
        out.append(i)
        start = i + len(subject)

def _crx_gap_targets_other_object(gap):
    ""
    if not gap:
        return False
    for cue in _CRX_OTHER_OBJECT_CUES:
        if cue in gap:
            return True
    return False

_CRX_POSTPOSED_EXCLUSION_MARKERS = (
    "责任免除", "除外", "不在保障范围", "无保障",
    *_SHARED_EXCLUSION_SCOPE,
)
_CRX_BACKWARD_BINDING_MARKERS = (
    "不在保障责任范围", "不在保障范围", "无保障", "责任免除", "除外",
    "不予给付", "不予赔付", "不予支付",
    *_SHARED_EXCLUSION_SCOPE,
)
_CRX_SCOPE_BREAK_CHARS = "，。；！？、,;!?"
_CRX_SCOPE_CONNECTORS = (
    "但", "而", "且", "并", "同时", "另", "以及", "不过", "然而", "其中",
    "则", "还", "也", "含", "包含", "覆盖", "涵盖", "包括", "保障", "承保",
    "赠送", "可选", "提供",
)
_CRX_ADJACENT_OBJECT_WINDOW = 12

def _crx_scope_starts_with_connector(text):
    ""
    if not text:
        return False
    for conn in _CRX_SCOPE_CONNECTORS:
        if text.startswith(conn):
            return True
    return False

def _crx_adjacent_object(text):
    ""
    if not text:
        return ""
    out = []
    for ch in text[:_CRX_ADJACENT_OBJECT_WINDOW]:
        if ch in _CRX_SCOPE_BREAK_CHARS:
            break
        out.append(ch)
    return "".join(out)

def _crx_preceding_object(text):
    ""
    if not text:
        return ""
    frag = ""
    for ch in reversed(text[-_CRX_ADJACENT_OBJECT_WINDOW:]):
        if ch in _CRX_SCOPE_BREAK_CHARS:
            break
        frag = ch + frag
    if _crx_scope_starts_with_connector(frag):
        return ""
    return frag

def _crx_preceding_binds_other_object(text, pos, subject):
    ""
    frag = _crx_preceding_object(text[:pos])
    if not frag:
        return False
    if subject and subject in frag:
        return False
    if subject and subject.endswith("症"):
        frag = _crx_strip_same_family_cues(frag)
        if not frag:
            return False
    return _crx_subject_gap_targets_other_object(frag, subject)

_CRX_PATTERN_EQUIV_MARKER = (
    "不在保障范围",
    "不予给付",
    "不含",
)

def _crx_pattern_marker_hits(segment, exclude_spans=(), pattern_indices=None):
    ""
    hits = []
    if not segment:
        return hits
    for _i, _pat in enumerate(_EXCL_PATTERNS):
        if _i >= len(_CRX_PATTERN_EQUIV_MARKER):
            break
        if pattern_indices is not None and _i not in pattern_indices:
            continue
        for _m in re.finditer(_pat, segment):
            _s, _e = _m.start(), _m.end()
            if any(not (_e <= _xs or _s >= _xe) for _xs, _xe in exclude_spans):
                continue
            hits.append((_s, _e, _CRX_PATTERN_EQUIV_MARKER[_i]))
    hits.sort(key=lambda h: (h[0], -h[1]))
    _uniq = []
    _last_end = -1
    for _h in hits:
        if _h[0] < _last_end:
            continue
        _uniq.append(_h)
        _last_end = _h[1]
    return _uniq

def _crx_excl_hit_is_ambiguous(clause, start):
    ""
    if not clause or start <= 0:
        return False
    lo = max(0, start - _EXCL_HEDGE_LOOKBACK)
    prefix = clause[lo:start]
    if not prefix:
        return False
    for _b in _CLAUSE_BREAKS:
        if _b in prefix:
            return False
    return any(prefix.endswith(_h) for _h in _EXCL_HEDGE_PREFIXES)

def _crx_clause_excludes_subject(clause, subject):
    ""
    if not clause or not subject:
        return False
    _is_mild = bool(subject.endswith("症"))
    for occ in _crx_occurrences(clause, subject):
        head = clause[:occ]
        tail = clause[_crx_subject_span_end(clause, occ, subject):]

        _head_hits = []
        for mk in _CRX_EXCLUSION_MARKERS:
            pos = head.rfind(mk)
            while pos != -1:
                _head_hits.append((pos, pos + len(mk), mk))
                pos = head.rfind(mk, 0, pos)
        _head_hits.sort(key=lambda h: (-h[0], h[1]))
        _lit_head = [(_s, _e) for (_s, _e, _m) in _head_hits]
        for (_s, _e, _mk) in _crx_pattern_marker_hits(head, _lit_head):
            _head_hits.append((_s, _e, _mk))
        _head_hits.sort(key=lambda h: (-h[0], h[1]))
        for (pos, _mk_end, mk) in _head_hits:
            gap = head[pos + len(mk):]
            if _is_mild and _crx_preceding_binds_other_object(head, pos, subject):
                continue
            if (mk in _CRX_BACKWARD_BINDING_MARKERS
                    and _crx_subject_gap_targets_other_object(head[:pos], subject)):
                continue
            if not _crx_subject_gap_targets_other_object(gap, subject):
                if _crx_excl_hit_is_ambiguous(clause, occ + pos):
                    continue
                return True
        if head.rstrip().endswith(_CRX_EXCLUSION_WEAK_MARKERS):
            return True

        hits = []
        for mk in _CRX_EXCLUSION_MARKERS:
            start = 0
            while True:
                pos = tail.find(mk, start)
                if pos == -1:
                    break
                hits.append((pos, pos + len(mk), mk))
                start = pos + len(mk)
        hits.sort(key=lambda h: (h[0], -h[1]))
        _uniq = []
        _last_end = -1
        for _h in hits:
            if _h[0] < _last_end:
                continue
            _uniq.append(_h)
            _last_end = _h[1]
        hits = _uniq
        _lit_tail = [(_s, _e) for (_s, _e, _m) in hits]
        for (_s, _e, _mk) in _crx_pattern_marker_hits(tail, _lit_tail):
            hits.append((_s, _e, _mk))
        hits.sort(key=lambda h: (h[0], -h[1]))
        _uniq = []
        _last_end = -1
        for _h in hits:
            if _h[0] < _last_end:
                continue
            _uniq.append(_h)
            _last_end = _h[1]
        hits = _uniq
        for i, (s, e, mk) in enumerate(hits):
            before = tail[hits[i - 1][1] if i else 0:s]
            after = tail[e:]
            if _crx_subject_gap_targets_other_object(before, subject):
                continue
            _abs_start = _crx_subject_span_end(clause, occ, subject) + s
            if _crx_excl_hit_is_ambiguous(clause, _abs_start):
                continue
            if _is_mild:
                if mk in _CRX_POSTPOSED_EXCLUSION_MARKERS:
                    return True
                adj = _crx_adjacent_object(after)
                if adj and not _crx_scope_starts_with_connector(adj):
                    if _crx_subject_gap_targets_other_object(adj, subject):
                        continue
                return True
            if mk in _CRX_BACKWARD_BINDING_MARKERS:
                return True
            if _crx_subject_gap_targets_other_object(after, subject):
                continue
            return True
        if tail == "无" or any(tail.startswith(f) for f in _CRX_WEAK_TAIL_FORMS):
            return True
    return False

def _crx_has_affirmative_cue(seg):
    ""
    if not seg:
        return False
    for cue in _CRX_AFFIRMATIVE_CUES:
        start = 0
        while True:
            pos = seg.find(cue, start)
            if pos == -1:
                break
            start = pos + len(cue)
            pre = seg[max(0, pos - 2):pos]
            if any(g in pre for g in _CRX_NEGATION_GUARDS):
                continue
            return True
    return False

def _crx_clause_affirms_subject(clause, subject):
    ""
    if not clause or not subject:
        return False
    for occ in _crx_occurrences(clause, subject):
        lo = max(0, occ - 12)
        hi = min(len(clause), occ + len(subject) + 12)
        if _crx_has_affirmative_cue(clause[lo:hi]):
            return True
        pre = clause[max(0, occ - 4):occ].rstrip()
        if pre.endswith("种"):
            return True
    return False

def _crx_record_contradiction(product, subject):
    ""
    if not product or not subject:
        return False
    affirmative = False
    excluded = False
    for text in _product_text_leaves(product):
        if not isinstance(text, str) or subject not in text:
            continue
        for clause in _split_clauses(text):
            if subject not in clause:
                continue
            if _crx_clause_excludes_subject(clause, subject):
                excluded = True
            if _crx_clause_affirms_subject(clause, subject):
                affirmative = True
    return affirmative and excluded

_CRX_DISEASE_COUNT_RE = re.compile(r"(\d+)\s*种重疾")
_CRX_GENERIC_COUNT_TOKENS = (
    "病种数", "病种数量", "疾病数量", "疾病种类", "重疾种类", "重疾病种", "保障病种",
)
_CRX_COUNT_OTHER_OBJECT_CUES = (
    "住院津贴", "津贴", "身故", "死亡", "全残", "伤残", "豁免", "等待期",
    "犹豫期", "护理", "年金", "现金价值", "满期", "返还", "增值", "保费",
    "免赔额", "免赔", "投保", "地区", "城市", "医院", "门诊", "职业",
    "分红", "万能", "账户", "储蓄", "意外", "续保", "住院", "医疗",
    "费用", "手术", "药品", "特药", "交通", "救护", "康复", "母婴",
    "生育", "体检", "牙齿", "寿险", "定寿",
    "轻症", "中症", "少儿特定疾病",
)
_CRX_COUNT_OBJECT_WINDOW = 12

def _crx_record_disease_counts(product):
    ""
    out = set()
    if not product:
        return out
    for text in _product_text_leaves(product):
        if not isinstance(text, str):
            continue
        for m in _CRX_DISEASE_COUNT_RE.finditer(text):
            out.add(m.group(1))
    return out

def _crx_count_object_is_other(segment):
    ""
    if not segment:
        return False
    for cue in _CRX_COUNT_OTHER_OBJECT_CUES:
        if cue in segment:
            return True
    return False

def _crx_clause_excludes_disease_count(clause, subject):
    ""
    if not clause or not subject:
        return False
    for occ in _crx_occurrences(clause, subject):
        head = clause[:occ]
        tail = clause[occ + len(subject):]

        for mk in _CRX_EXCLUSION_MARKERS:
            pos = head.rfind(mk)
            while pos != -1:
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    if not _crx_count_object_is_other(head[:pos]):
                        return True
                    pos = head.rfind(mk, 0, pos)
                    continue
                gap = head[pos + len(mk):]
                if not _crx_count_object_is_other(gap):
                    return True
                pos = head.rfind(mk, 0, pos)
        if head.rstrip().endswith(_CRX_EXCLUSION_WEAK_MARKERS):
            return True

        hits = []
        for mk in _CRX_EXCLUSION_MARKERS:
            start = 0
            while True:
                pos = tail.find(mk, start)
                if pos == -1:
                    break
                hits.append((pos, pos + len(mk), mk))
                start = pos + len(mk)
        hits.sort()
        for _s, e, mk in hits:
            if mk in _CRX_BACKWARD_BINDING_MARKERS:
                if _crx_count_object_is_other(tail[:_s]):
                    continue
                return True
            after = tail[e:e + _CRX_COUNT_OBJECT_WINDOW]
            if _crx_count_object_is_other(after):
                continue
            return True
        if tail == "无" or any(tail.startswith(f) for f in _CRX_WEAK_TAIL_FORMS):
            return True
    return False

_CRX_CI_CATEGORY_TOKENS = ("重大疾病", "重疾")

_CRX_CI_IDENTITY_FIELDS = (
    "name", "type", "subtype", "id", "company", "tags", "category",
    "brand", "product_name", "product_id", "product_code", "series",
    "series_name", "company_name", "product_category", "insurer",
    "channel", "sales_area",
)

_CRX_CI_COVERAGE_FIELDS = (
    "highlights",
    "key_benefits",
    "coverage_description",
    "coverage_items",
    "covered_treatments",
    "treatment_coverage",
    "treatment_responsibilities",
)

assert not (set(_CRX_CI_COVERAGE_FIELDS) & set(_CRX_CI_IDENTITY_FIELDS))

_CRX_CI_BOUND_COVERAGE_TERMS = (
    "保障", "责任", "保险金", "给付", "赔付", "赔", "医疗",
    "关爱金", "津贴", "覆盖", "保额",
)

_CRX_CI_MAX_TERM_LEN = max(len(t) for t in _CRX_CI_BOUND_COVERAGE_TERMS)

_CRX_CI_COVERAGE_NOUNS = ("保障", "责任", "保险金", "给付", "赔付")
_CRX_CI_SUBJECT_SCOPE_MARKERS = (
    *_EXCL_CATEGORY_EXTRA_LITERALS,
)

_CRX_CI_EXCLUSION_MARKERS = (
    *_EXCL_SCOPE_LITERALS,
    *_SHARED_EXCLUSION_SUBJECT,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_NONPAYMENT_LITERALS,
    *_SHARED_EXCLUSION_CATEGORY,
    *_CRX_CI_SUBJECT_SCOPE_MARKERS,
    "不在保障责任范围", "不承担", "不负责", "不保", "不赔",
    "责任免除", "除外", "无保障",
)

_CRX_CI_CONDITIONAL_CUES = (
    "等待期", "犹豫期", "未满", "未达到", "达到标准", "符合标准",
    "若", "如果",
)
_CRX_CI_BRIDGE_MAX = 4

def _crx_clause_ci_category_hits(clause):
    ""
    hits = []
    if not clause:
        return hits
    if _CRX_DISEASE_COUNT_RE.search(clause):
        return hits
    for cue in _CRX_CI_CONDITIONAL_CUES:
        if cue in clause:
            return hits
    for cat in _CRX_CI_CATEGORY_TOKENS:
        start = 0
        while True:
            i = clause.find(cat, start)
            if i == -1:
                break
            start = i + len(cat)
            if cat == "重疾" and i > 0 and clause[i - 1] == "轻":
                continue
            tail = clause[i + len(cat):]
            for (s, e, mk) in _crx_ci_marker_positions(tail):
                bridge = tail[:s]
                if len(bridge) > _CRX_CI_BRIDGE_MAX:
                    continue
                if _crx_ci_segment_has_other_object(bridge):
                    continue
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    hits.append((i + len(cat) + s, i + len(cat) + e, mk))
                    continue
                obj = _crx_ci_local_object(tail[e:])
                if _crx_ci_segment_has_other_object(obj):
                    continue
                if not _crx_ci_subject_scope_ok(mk, obj, tail_subject=True):
                    continue
                hits.append((i + len(cat) + s, i + len(cat) + e, mk))
            head = clause[:i]
            for (s, e, mk) in _crx_ci_marker_positions(head):
                bridge = head[e:]
                if len(bridge) > _CRX_CI_BRIDGE_MAX:
                    continue
                if _crx_ci_segment_has_other_object(bridge):
                    continue
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    if _crx_ci_segment_has_other_object(head[:s]):
                        continue
                    hits.append((s, e, mk))
                    continue
                obj = _crx_ci_local_object(clause[e:])
                if _crx_ci_segment_has_other_object(obj):
                    continue
                if not _crx_ci_subject_scope_ok(mk, obj, tail_subject=False):
                    continue
                hits.append((s, e, mk))
    return hits

def _crx_clause_ci_category_unresolved(clause):
    ""
    for (s, _e, _mk) in _crx_clause_ci_category_hits(clause):
        if _crx_excl_hit_is_ambiguous(clause, s):
            return True
    return False

def _crx_clause_ci_coverage_unresolved(clause):
    ""
    if not clause or not isinstance(clause, str):
        return False
    if not any(tok in clause for tok in _CRX_CI_CATEGORY_TOKENS):
        return False
    if not any(noun in clause for noun in _CRX_CI_COVERAGE_NOUNS):
        return False
    if _structured_text_is_uncertain(clause):
        return True
    if _has_uncertainty(clause, 0, len(clause)):
        return True
    return False

def _crx_clause_excludes_ci_category(clause):
    ""
    for (s, _e, _mk) in _crx_clause_ci_category_hits(clause):
        if not _crx_excl_hit_is_ambiguous(clause, s):
            return True
    return False

def _crx_record_ci_category_state(product):
    ""
    excluded = False
    unresolved = False
    if not product:
        return {"excluded": False, "unresolved": False}
    for text in _product_text_leaves(product):
        if not isinstance(text, str):
            continue
        if "重疾" not in text and "重大疾病" not in text:
            continue
        for clause in _split_clauses(text):
            if _crx_clause_excludes_ci_category(clause):
                excluded = True
            elif _crx_clause_ci_category_unresolved(clause):
                unresolved = True
            elif _crx_clause_ci_coverage_unresolved(clause):
                unresolved = True
    return {"excluded": excluded, "unresolved": unresolved}

def _crx_record_ci_category_excluded(product):
    ""
    return bool(_crx_record_ci_category_state(product)["excluded"])

def _crx_record_disease_count_issue(product, subject):
    ""
    if not product:
        return ""
    if len(_crx_record_disease_counts(product)) > 1:
        return "conflicting-count"
    for text in _product_text_leaves(product):
        if not isinstance(text, str):
            continue
        for clause in _split_clauses(text):
            m = _CRX_DISEASE_COUNT_RE.search(clause)
            if m:
                if _crx_clause_excludes_disease_count(clause, m.group(0)):
                    return "excluded"
                if _has_condition(clause, 0, len(clause)):
                    return "conditional"
                if _has_uncertainty(clause, 0, len(clause)):
                    return "uncertain"
                continue
            if not any(tok in clause for tok in _CRX_GENERIC_COUNT_TOKENS):
                continue
            if "重疾" not in clause:
                continue
            if _has_condition(clause, 0, len(clause)):
                return "conditional"
            if _has_uncertainty(clause, 0, len(clause)):
                return "uncertain"
    subj = re.sub(r"\s+", "", subject or "")
    if subj and _crx_record_contradiction(product, subj):
        return "contradiction"
    if _crx_record_ci_category_excluded(product):
        return "category-excluded"
    return ""

def _crx_subject_unconfirmed(text, subject):
    ""
    if not text or not subject:
        return False
    for clause in _split_clauses(text):
        if subject not in clause:
            continue
        if _crx_clause_excludes_subject(clause, subject):
            return True
        if _has_condition(clause, 0, len(clause)):
            return True
        if _has_uncertainty(clause, 0, len(clause)):
            return True
    return False

def _crx_disease_claim(product):
    ""
    if not product:
        return ""
    hl = product.get("highlights")
    if not isinstance(hl, str) or "轻症" not in hl:
        return ""
    m = re.search(r"(\d+)\s*种重疾", hl)
    if not m:
        return ""
    if _crx_subject_unconfirmed(hl, "轻症"):
        return ""
    if _crx_subject_unconfirmed(hl, m.group(0)):
        return ""
    if _crx_record_contradiction(product, "轻症"):
        return ""
    if _crx_record_mild_state(product)["unverified"]:
        return ""
    if _crx_record_disease_count_issue(product, m.group(0)):
        return ""
    if not _crx_ci_claim_state(product).get("allowed"):
        return ""
    return f"{m.group(1)}种重疾+轻症保障"

def _crx_key_benefits(product, coverage, style="standard"):
    ""
    coverage = int(coverage or 0)
    amount = coverage // 10000
    multi = _crx_is_multi(product)
    lifetime = _crx_is_lifetime(product)

    state = _crx_ci_claim_state(product)
    if not state["allowed"]:
        return ""

    if style == "premium":
        parts = []
        if multi:
            parts.append("重疾多次赔付")
        if lifetime:
            parts.append("终身保障")
        if parts:
            return "，".join(parts) + f"，保额{amount}万"
        return f"重疾保障，保额{amount}万"

    disease = _crx_disease_claim(product)
    if disease:
        return f"{disease}，确诊即赔付{amount}万"
    return f"重疾保障，确诊即赔付{amount}万"

_CRX_MILD_CONDITIONAL_RE = re.compile(
    r"(需|须|应|必须|符合|满足|达到|限于|限定|仅限|只限)[^，,。；;！!？?\n]{0,4}条件")

def _crx_record_mild_state(product):
    ""
    excluded = bool(_crx_record_mild_excluded(product))
    uncertain = False
    for text in _product_text_leaves(product):
        if not isinstance(text, str) or "轻症" not in text:
            continue
        for clause in _split_clauses(text):
            if "轻症" not in clause:
                continue
            if _has_uncertainty(clause, 0, len(clause)):
                uncertain = True
            elif _has_condition(clause, 0, len(clause)):
                uncertain = True
            elif _CRX_MILD_CONDITIONAL_RE.search(clause):
                uncertain = True
    conflict = bool(_crx_record_contradiction(product, "轻症"))
    return {
        "excluded": excluded,
        "uncertain": uncertain,
        "conflict": conflict,
        "unverified": bool(excluded or uncertain or conflict),
    }

def _crx_mild_unverified_limitation(product, mild_state=None):
    ""
    if not product:
        return None
    st = mild_state if mild_state is not None else _crx_record_mild_state(product)
    if not st.get("unverified"):
        return None
    if st.get("excluded"):
        basis = "产品记录中存在轻症保障除外表述"
    else:
        basis = "产品记录中轻症保障存在待核实或条件性表述"
    return {
        "type": "coverage_limit",
        "product_type": "重疾险",
        "product": product.get("name"),
        "requirement": "轻症保障责任",
        "reason": (basis + "，轻症保障范围待核实，已不作对外宣称；"
                   "保费在预算内仅说明预算可行，不代表保障范围已核实"),
    }

def _crx_record_mild_excluded(product):
    ""
    if not product:
        return False
    for text in _product_text_leaves(product):
        if not isinstance(text, str) or "轻症" not in text:
            continue
        for clause in _split_clauses(text):
            if "轻症" not in clause:
                continue
            if _crx_clause_excludes_subject(clause, "轻症"):
                return True
    return False

def _crx_plan_ci_allowed(plan_products, product_records):
    ""
    if not plan_products or not product_records:
        return True
    by_name = {}
    for rec in product_records:
        if isinstance(rec, dict):
            nm = rec.get("name")
            if nm and nm not in by_name:
                by_name[nm] = rec
    for entry in plan_products:
        if not isinstance(entry, dict) or entry.get("type") != "重疾险":
            continue
        rec = by_name.get(entry.get("product_name"))
        if rec is None:
            continue
        if not _crx_ci_claim_state(rec)["allowed"]:
            return False
    return True

def _crx_feature(product):
    ""
    if not product:
        return "重疾保障按实际需求配置"
    state = _crx_ci_claim_state(product)
    if not state["allowed"]:
        return "重疾保障范围待核实"
    if _crx_is_lifetime(product):
        return "重疾险提供终身保障，确诊即赔付"
    return "重疾险确诊即赔付"

def select_products(products, product_type, criteria="recommended"):
    ""
    filtered = [p for p in products if p["type"] == product_type]
    if not filtered:
        return []
    if criteria == "cheapest":
        return sorted(filtered, key=lambda x: x.get("premium_per_10k", 999))
    elif criteria == "recommended":
        return sorted(filtered, key=lambda x: x.get("premium_per_10k", 999))
    return filtered

def _plan_product_has_supported_pricing(product):
    ""
    product_type = product.get("type")
    if not _premium_calculator._product_rate_available(product):
        return False
    if product_type in ("医疗险", "意外险"):
        return _premium_calculator._product_supports_payment_term(product, "1年")
    if product_type in ("定期寿险", "重疾险", "储蓄险"):
        required_term = "10年" if product_type == "储蓄险" else "20年"
        return _premium_calculator._product_supports_payment_term(product, required_term)
    return True

def _plan_coverage_period_label(product):
    ""
    raw = product.get("coverage_period")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    if product.get("coverage_period_is_lifetime") is True:
        return "终身"
    unit = str(product.get("coverage_period_duration_unit") or "").strip().lower()
    value = product.get("coverage_period_duration_value")
    if unit == "to_age" and isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"至{value:g}周岁"
    if unit == "year" and isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
        return f"{value:g}年"
    return "未明确（产品库未提供保障期限）"

def design_plan(plan_type, age, gender, annual_income, annual_budget, coverage_needs):
    ""
    all_products = load_products()
    products = [p for p in all_products if _plan_product_has_supported_pricing(p)]
    excluded_for_pricing = len(all_products) - len(products)

    if plan_type == "基础版":
        plan = design_basic_plan(age, gender, annual_income, annual_budget, coverage_needs, products)
    elif plan_type == "标准版":
        plan = design_standard_plan(age, gender, annual_income, annual_budget, coverage_needs, products)
    elif plan_type == "全面版":
        plan = design_premium_plan(age, gender, annual_income, annual_budget, coverage_needs, products)
    else:
        return None

    if plan is not None:
        plan.setdefault("limitations", [])
        if excluded_for_pricing:
            plan["limitations"].append({
                "type": "pricing_data",
                "product_count": excluded_for_pricing,
                "reason": (
                    f"有 {excluded_for_pricing} 款候选产品缺少可用费率或不支持方案默认缴费期，"
                    "未纳入方案测算；未使用默认费率补价。"
                ),
            })
        plan["limitations"].append({
            "type": "pricing_basis",
            "reason": (
                "本方案保费由产品数据和统一启发式估算器计算，不构成保险公司正式报价；"
                "实际保费以保险公司核保及出单结果为准。"
            ),
        })
        plan["limitations"].append({
            "type": "product_validity",
            "reason": (
                "产品状态来自静态产品库记录，并非实时在售或可投保确认；"
                "请在投保前核对产品库状态、单品核查日期及保险公司最新信息。"
            ),
        })
    return plan

def calculate_product_premium(product, age, gender, coverage, payment_term):
    ""
    if payment_term == "年交":
        payment_term = "1年"
    return _premium_calculator.calculate_premium(
        product, age, gender, coverage, payment_term
    )

_CORE_COVERAGE_TYPES = ("重疾险", "定期寿险")

def _product_index(products):
    ""
    return {(p.get("type"), p.get("name")): p for p in products}

_COVERAGE_UNIT_FACTORS = {
    "元": 1,
    "万元": 10000,
}

def _coverage_unit_factor(product):
    ""
    if not product:
        return None, "unit_missing"
    unit = product.get("coverage_unit")
    if unit is None or not isinstance(unit, str):
        return None, "unit_missing"
    unit = unit.strip()
    if not unit:
        return None, "unit_missing"
    if unit not in _COVERAGE_UNIT_FACTORS:
        return None, "unit_unsupported"
    return _COVERAGE_UNIT_FACTORS[unit], "ok"

def _coverage_floor(product, entry):
    ""
    current = entry.get("coverage") or 0
    floor = None
    if product:
        raw_min = product.get("min_coverage")
        if raw_min is not None:
            factor, _unit_status = _coverage_unit_factor(product)
            if factor is not None:
                try:
                    floor = float(raw_min) * factor
                except (TypeError, ValueError):
                    floor = None
    if not floor or floor <= 0:
        return current * 0.6
    return min(floor, current)

def _coverage_cap_status(product):
    ""
    if not product:
        return None, "no_product"
    raw = product.get("max_coverage")
    if raw is None:
        return None, "max_coverage_missing"
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None, "max_coverage_invalid"
    if value <= 0:
        return None, "max_coverage_invalid"
    factor, unit_status = _coverage_unit_factor(product)
    if unit_status == "unit_missing":
        return None, "unit_untrusted"
    if unit_status == "unit_unsupported":
        return None, "unit_unsupported"
    if factor is None:
        return None, "unit_untrusted"
    return int(value * factor), "ok"

def _coverage_cap(product):
    ""
    cap, _status = _coverage_cap_status(product)
    return cap

def _apply_coverage_cap(plan, product, desired_coverage, entry_type=None, entry_name=None):
    ""
    cap, cap_status = _coverage_cap_status(product)
    desired = int(desired_coverage or 0)
    if cap is None:
        plan.setdefault("budget_adjustments", []).append({
            "type": "coverage_cap_unknown",
            "product": entry_name,
            "product_type": entry_type,
            "requested_coverage": desired,
            "cap_status": cap_status,
            "max_coverage": (product or {}).get("max_coverage"),
            "coverage_unit": (product or {}).get("coverage_unit"),
            "reason": "该产品在产品库中未提供可核实的可售保额上限"
                      "（max_coverage 缺失/非数值/非正数，或保额单位不可信/不受支持），"
                      "此保额未经可售上限核实，请以保险公司正式测算为准",
        })
        return desired, False
    if desired <= cap:
        return desired, False
    plan.setdefault("budget_adjustments", []).append({
        "type": "coverage_capped",
        "product": entry_name,
        "product_type": entry_type,
        "requested_coverage": desired,
        "capped_to": cap,
        "max_coverage": product.get("max_coverage"),
        "coverage_unit": product.get("coverage_unit"),
        "reason": "方案保额超过该产品在产品库的可售保额上限（max_coverage），已按上限下调",
    })
    return cap, True

def _build_coverage_disclaimers(plan):
    ""
    unknown = [a for a in (plan.get("budget_adjustments") or [])
               if isinstance(a, dict) and a.get("type") == "coverage_cap_unknown"]
    if not unknown:
        return []

    final_names = {p.get("product_name") for p in (plan.get("products") or [])}
    if not final_names:
        return []
    unknown = [a for a in unknown if a.get("product") in final_names]
    if not unknown:
        return []

    seen = []
    details = []
    for adj in unknown:
        label = adj.get("product_type") or "险种"
        name = adj.get("product")
        key = (label, name)
        if key in seen:
            continue
        seen.append(key)
        detail = f"{label}" + (f"「{name}」" if name else "")
        details.append(detail)

    n = len(details)
    plural = "、".join(details)
    return [
        f"本方案中有 {n} 个险种（{plural}）的可售保额上限未在产品库中核实："
        "产品库未提供可售保额上限，或保额单位不可信/不受支持，无法确认其可售上限。"
        "上述险种的建议保额**未经可售上限核实**，请以保险公司正式测算结果为准。",
    ]

def _refresh_coverage_text(entry, from_coverage, to_coverage):
    ""
    kb = entry.get("key_benefits")
    if not isinstance(kb, str):
        return
    old_wan = from_coverage // 10000
    new_wan = to_coverage // 10000
    if old_wan and f"{old_wan}万" in kb:
        entry["key_benefits"] = kb.replace(f"{old_wan}万", f"{new_wan}万")

def _coverage_claim_text(coverage):
    ""
    wan = coverage // 10000
    if wan >= 1:
        return f"{wan}万"
    qian = round(coverage / 1000)
    return f"{qian}千" if qian else "保额较低"

def _normalize_coverage_claim(text, coverage):
    ""
    if not isinstance(text, str) or not text:
        return text

    claim = _coverage_claim_text(coverage)

    def _sub_num(m):
        return claim + m.group(2)

    out = re.sub(r"(\d+(?:\.\d+)?)万(保额|高保额|意外|医疗|重疾|身故|赔付|保障|，)",
                 _sub_num, text)
    out = re.sub(r"(\d+(?:\.\d+)?)万(，(?:仅需|含|含质子))",
                 _sub_num, out)
    out = re.sub(r"((?:医疗险|意外险|重疾险|寿险))(\d+(?:\.\d+)?)万",
                 lambda m: m.group(1) + claim, out)
    if "百万医疗" in out and coverage < 1000000:
        out = out.replace("百万医疗", f"{claim}医疗")
    if "百万" in out and coverage < 1000000:
        out = out.replace("百万", claim)
    return out

_TYPE_LABELS = (
    ("定期寿险", "定期寿险"),
    ("重疾险", "重疾保障"),
    ("医疗险", "医疗保障"),
    ("意外险", "意外保障"),
    ("储蓄险", "养老储蓄规划"),
)

_TYPE_BANNED_WORDS = {
    "定期寿险": ("寿险",),
    "重疾险": ("重疾",),
    "医疗险": ("医疗",),
    "意外险": ("意外",),
    "储蓄险": ("养老", "储蓄"),
}

def _build_plan_description(plan_name, products, product_records=None):
    ""
    present = {p.get("type") for p in (products or [])}
    if not present:
        return f"{plan_name}：当前预算不足以配置任何险种，方案暂不覆盖具体保障责任"

    if ("重疾险" in present
            and not _crx_plan_ci_allowed(products, product_records)):
        present = present - {"重疾险"}
        if not present:
            return f"{plan_name}：重疾保障范围待核实，方案暂不覆盖具体保障责任"

    labels = [label for ptype, label in _TYPE_LABELS if ptype in present]
    scope = "、".join(labels)

    if plan_name == "全面版":
        if "储蓄险" in present:
            others = [l for ptype, l in _TYPE_LABELS
                      if ptype in present and ptype != "储蓄险"]
            other_scope = "、".join(others)
            return (f"高保额全方位保障（{other_scope}），另含养老储蓄规划")
        return f"高保额全方位保障（{scope}）"

    if plan_name == "标准版":
        if "重疾险" in present:
            return f"保障全面，含重疾保障（{scope}），适合大多数家庭"
        return f"保障基础，含{scope}，适合大多数家庭"

    return f"以最低成本建立基础保障，覆盖核心风险（{scope}）"

def _prune_plan_features(plan, features):
    ""
    present = {p.get("type") for p in plan.get("products", [])}
    kept = []
    for feat in features or []:
        if not isinstance(feat, str):
            continue
        drop = False
        for ptype, words in _TYPE_BANNED_WORDS.items():
            if ptype in present:
                continue
            if any(w in feat for w in words):
                drop = True
                break
        if not drop:
            kept.append(feat)
    return kept

def _sync_features_coverage_claims(plan):
    ""
    feats = _prune_plan_features(plan, plan.get("features") or [])
    if not feats:
        return feats

    type_words = {
        "医疗险": "医疗险", "意外险": "意外险", "重疾险": "重疾险",
        "定期寿险": "定期寿险", "寿险": "定期寿险", "储蓄险": "储蓄险",
    }
    cov_by_type = {}
    for e in plan.get("products", []):
        t = e.get("type")
        if t and t not in cov_by_type:
            cov_by_type[t] = e.get("coverage") or 0

    out = []
    for feat in feats:
        if not isinstance(feat, str):
            out.append(feat)
            continue
        matched = None
        for word, ptype in type_words.items():
            if word in feat and ptype in cov_by_type:
                matched = cov_by_type[ptype]
                break
        if matched is None:
            out.append(feat)
            continue
        out.append(_normalize_coverage_claim(feat, matched))
    return out

_INCOME_MULTIPLE_CLAIM_RE = re.compile(
    r"(?P<ptype>定期寿险|储蓄险|重疾险|医疗险|意外险|寿险)保额"
    r"(?:高达|可达|达|为)?年收入(?P<mult>\d+(?:\.\d+)?)倍")

_FEATURE_TYPE_WORDS = {
    "医疗险": "医疗险", "意外险": "意外险", "重疾险": "重疾险",
    "定期寿险": "定期寿险", "寿险": "定期寿险", "储蓄险": "储蓄险",
}

def _format_income_multiple(value):
    ""
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.1f}"

def _income_multiple_fallback(ptype, coverage):
    ""
    claim = _coverage_claim_text(coverage)
    if claim == "保额较低":
        return f"{ptype}保额较低"
    return f"{ptype}保额{claim}"

def _sync_features_income_multiple_claims(plan, annual_income):
    ""
    feats = plan.get("features") or []
    if not feats:
        return feats

    cov_by_type = {}
    for e in plan.get("products", []):
        t = e.get("type")
        if t and t not in cov_by_type:
            cov_by_type[t] = e.get("coverage") or 0
    if not cov_by_type:
        return feats

    def _rewrite(text):
        def _one(m):
            ptype = _FEATURE_TYPE_WORDS.get(m.group("ptype"))
            if ptype is None or ptype not in cov_by_type:
                return m.group(0)
            coverage = cov_by_type[ptype]
            claimed = float(m.group("mult"))
            if not annual_income or annual_income <= 0:
                return _income_multiple_fallback(m.group("ptype"), coverage)
            ratio = coverage / annual_income
            if ratio >= claimed:
                return m.group(0)
            new_mult = round(ratio, 1)
            if new_mult > ratio:
                new_mult = math.floor(ratio * 10) / 10
            if new_mult < 0.1:
                return _income_multiple_fallback(m.group("ptype"), coverage)
            return (f"{m.group('ptype')}保额为年收入"
                    f"{_format_income_multiple(new_mult)}倍")
        return _INCOME_MULTIPLE_CLAIM_RE.sub(_one, text)

    return [_rewrite(f) if isinstance(f, str) else f for f in feats]

def _enforce_budget(plan, budget, annual_income, age=None, gender=None,
                    product_index=None, removal_order=None):
    ""
    plan.setdefault("budget_adjustments", [])
    adjustments = plan["budget_adjustments"]
    product_index = product_index or {}
    removal_order = removal_order or []

    if budget is None:
        return plan
    if budget <= 0:
        for entry in list(plan.get("products", [])):
            adjustments.append({
                "type": "product_removed",
                "product": entry.get("product_name"),
                "product_type": entry.get("type"),
                "removed_coverage": entry.get("coverage"),
                "removed_premium": round(entry.get("annual_premium", 0), 2),
                "reason": "年度保费上限为 0，无法配置任何险种，方案置为不可行",
            })
        plan["products"] = []
        plan["annual_premium"] = 0
        plan["total_coverage"] = 0
        return plan

    for entry in reversed(list(plan.get("products", []))):
        if plan["annual_premium"] <= budget:
            break
        product = product_index.get((entry.get("type"), entry.get("product_name")))
        if product is None or age is None or gender is None:
            continue
        current_coverage = entry.get("coverage") or 0
        floor = _coverage_floor(product, entry)
        if current_coverage <= floor:
            continue

        payment_term = entry.get("payment_term")

        def total_at(coverage, _entry=entry, _product=product, _term=payment_term):
            ""
            premium = calculate_product_premium(_product, age, gender, coverage, _term)
            return plan["annual_premium"] - _entry["annual_premium"] + premium

        lo, hi = int(floor), int(current_coverage)
        best = int(floor)
        while lo <= hi:
            mid = (lo + hi) // 2
            if total_at(mid) <= budget:
                best = mid
                lo = mid + 1
            else:
                hi = mid - 1

        old_coverage = current_coverage
        old_premium = entry["annual_premium"]
        entry["coverage"] = best
        entry["annual_premium"] = calculate_product_premium(product, age, gender, best, payment_term)
        plan["annual_premium"] = plan["annual_premium"] - old_premium + entry["annual_premium"]
        plan["total_coverage"] = plan.get("total_coverage", 0) - (old_coverage - best)
        _refresh_coverage_text(entry, old_coverage, best)
        adjustments.append({
            "type": "coverage_downscale",
            "product": entry.get("product_name"),
            "product_type": entry.get("type"),
            "from_coverage": old_coverage,
            "to_coverage": best,
            "premium_before": round(old_premium, 2),
            "premium_after": round(entry["annual_premium"], 2),
            "reason": "超出年度保费预算，按比例下调保额",
        })

    def _remove_entry(idx, reason, level):
        ""
        entry = plan["products"].pop(idx)
        premium = entry.get("annual_premium", 0)
        plan["annual_premium"] -= premium
        plan["total_coverage"] -= entry.get("coverage", 0)
        adjustments.append({
            "type": "product_removed",
            "product": entry.get("product_name"),
            "product_type": entry.get("type"),
            "removed_coverage": entry.get("coverage"),
            "removed_premium": round(premium, 2),
            "reason": reason,
            "coverage_level": level,
        })

    for product_type in removal_order:
        if plan["annual_premium"] <= budget:
            break
        for idx in range(len(plan.get("products", [])) - 1, -1, -1):
            entry = plan["products"][idx]
            if entry.get("type") != product_type:
                continue
            is_core = product_type in _CORE_COVERAGE_TYPES
            _remove_entry(
                idx,
                ("超出年度保费预算且保额已降至可售最小保额仍超上限，兜底移除该核心险种"
                 if is_core else
                 "超出年度保费预算且保额无可下调空间，移除该可选险种"),
                "core" if is_core else "optional",
            )
            break

    while plan["annual_premium"] > budget and plan.get("products"):
        entry = plan["products"][-1]
        _remove_entry(
            len(plan["products"]) - 1,
            "超出年度保费上限，兜底移除该险种以保证方案不超预算",
            "core" if entry.get("type") in _CORE_COVERAGE_TYPES else "optional",
        )

    plan["annual_premium"] = max(0.0, round(plan["annual_premium"], 2))
    plan["total_coverage"] = max(0, plan.get("total_coverage", 0))
    return plan

def _attach_budget_planning(plan, budget, annual_income, ratio, note=""):
    ""
    premium = round(plan["annual_premium"], 2)
    cap = round(budget, 2)
    in_budget = premium <= cap + 0.01
    plan["budget_planning"] = {
        "年度保费上限": cap,
        "方案年保费": premium,
        "占年收入比": round(premium / annual_income * 100, 1) if annual_income else None,
        "是否在预算内": in_budget,
        "说明": "保费上限 = min(年度预算, 年收入×比例)；超出部分已自动下调保额、"
                "移除可选险种，必要时兜底移除核心险种（重疾险→定期寿险）",
        "上限口径": f"min(年度预算 {budget}, 年收入 × {int(ratio * 100)}%)",
    }
    if not plan.get("products"):
        removed_core = [a for a in plan.get("budget_adjustments", [])
                        if a.get("type") == "product_removed"
                        and a.get("product_type") in _CORE_COVERAGE_TYPES]
        if removed_core:
            detail = ("核心险种（重疾险/定期寿险）已降至可售最小保额仍超上限，"
                      "兜底移除后方案为空")
        else:
            detail = "年度保费上限过低，任何一个险种（含最低保额）都无法在上限内配置"
        plan["budget_planning"]["方案可行性"] = (
            f"不可行：{detail}。当前方案年保费已置为 0，"
            "请提高年度保费预算，或仅在预算内配置基础医疗/意外保障后再行评估。"
        )
        plan["budget_planning"]["方案状态"] = "不可行"
    else:
        removed_core = [a for a in plan.get("budget_adjustments", [])
                        if a.get("type") == "product_removed"
                        and a.get("product_type") in _CORE_COVERAGE_TYPES]
        if removed_core:
            plan["budget_planning"]["方案可行性"] = (
                "可行（已按预算上限调整）：因年度保费上限偏低，"
                f"已移除核心险种 {'、'.join(a.get('product_type') for a in removed_core)}，"
                "剩余保障不足以覆盖该险种责任，请知悉保障缺口。"
            )
        else:
            plan["budget_planning"]["方案可行性"] = "可行：方案年保费在年度保费上限内"
        plan["budget_planning"]["方案状态"] = "可行"
    if note:
        plan["budget_planning"]["备注"] = note
    return plan

def design_basic_plan(age, gender, annual_income, annual_budget, coverage_needs, products):
    ""
    budget = min(annual_budget, annual_income * 0.10)
    plan = {
        "plan_name": "基础版",
        "description": "以最低成本建立基础保障，覆盖核心风险",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.10, age, gender, products)
    tl_product = min(tl_products, key=lambda x: x.get("premium_per_10k", 999))
    tl_coverage = min(coverage_needs.get("death", 500000), 1000000)
    tl_coverage, _capped = _apply_coverage_cap(
        plan, tl_product, tl_coverage, "定期寿险", tl_product.get("name"))
    tl_premium = calculate_product_premium(tl_product, age, gender, tl_coverage, "20年")
    if plan["annual_premium"] + tl_premium <= budget:
        plan["products"].append({
            "type": "定期寿险",
            "product_name": tl_product["name"],
            "company": tl_product["company"],
            "coverage": tl_coverage,
            "annual_premium": tl_premium,
            "payment_term": "20年",
            "coverage_period": _plan_coverage_period_label(tl_product),
            "key_benefits": "身故/全残保障，保护家人"
        })
        plan["annual_premium"] += tl_premium
        plan["total_coverage"] += tl_coverage

    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = min(ac_products, key=lambda x: x.get("premium_per_10k", 999))
        ac_coverage = min(annual_income * 5, 3000000)
        ac_coverage, _capped = _apply_coverage_cap(
            plan, ac_product, ac_coverage, "意外险", ac_product.get("name"))
        ac_premium = calculate_product_premium(ac_product, age, gender, ac_coverage, "年交")
        if plan["annual_premium"] + ac_premium <= budget:
            plan["products"].append({
                "type": "意外险",
                "product_name": ac_product["name"],
                "company": ac_product["company"],
                "coverage": ac_coverage,
                "annual_premium": ac_premium,
                "payment_term": "1年",
                "coverage_period": _plan_coverage_period_label(ac_product),
                "key_benefits": "意外身故/伤残/医疗，100万保额仅需几百元"
            })
            plan["annual_premium"] += ac_premium
            plan["total_coverage"] += ac_coverage

    mi_product, mi_limitation = select_medical_product(products, min_guaranteed_years=None)
    if mi_product:
        mi_coverage = 2000000
        mi_coverage, _capped = _apply_coverage_cap(
            plan, mi_product, mi_coverage, "医疗险", mi_product.get("name"))
        mi_premium = calculate_product_premium(mi_product, age, gender, mi_coverage, "年交")
        if plan["annual_premium"] + mi_premium <= budget:
            mi_coverage_period = derive_medical_coverage_period(mi_product)
            plan["products"].append({
                "type": "医疗险",
                "product_name": mi_product["name"],
                "company": mi_product["company"],
                "coverage": mi_coverage,
                "annual_premium": mi_premium,
                "payment_term": "1年",
                "coverage_period": mi_coverage_period,
                "key_benefits": derive_medical_key_benefits(
                    mi_product, _medical_base_claim(mi_product), mi_coverage_period)
            })
            plan["annual_premium"] += mi_premium
            plan["total_coverage"] += mi_coverage
            if mi_limitation:
                plan.setdefault("limitations", []).append({
                    "type": "coverage_limit",
                    "product_type": "医疗险",
                    "product": mi_product["name"],
                    "requirement": mi_limitation["requirement"],
                    "reason": mi_limitation["reason"],
                    "actual_coverage_period": mi_coverage_period,
                })
            _mi_treat_lim = _medical_treatment_unverified_limitation(mi_product)
            if _mi_treat_lim:
                plan.setdefault("limitations", []).append(_mi_treat_lim)
        else:
            plan.setdefault("budget_adjustments", []).append({
                "type": "product_skipped",
                "product": mi_product["name"],
                "product_type": "医疗险",
                "reason": "加入医疗险后累计保费将超出年度保费上限，未加入",
            })

    return _finalize_plan(plan, budget, annual_income, 0.10, age, gender, products,
                          removal_order=["医疗险", "意外险", "定期寿险"])

def design_standard_plan(age, gender, annual_income, annual_budget, coverage_needs, products):
    ""
    budget = min(annual_budget, annual_income * 0.15)
    plan = {
        "plan_name": "标准版",
        "description": "保障全面，含重疾保障，适合大多数家庭",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.15, age, gender, products)
    tl_product = next((p for p in tl_products if "星" in p["name"]), tl_products[0])
    tl_coverage = min(coverage_needs.get("death", 1000000), 2000000)
    tl_coverage, _capped = _apply_coverage_cap(
        plan, tl_product, tl_coverage, "定期寿险", tl_product.get("name"))
    tl_premium = calculate_product_premium(tl_product, age, gender, tl_coverage, "20年")
    plan["products"].append({
        "type": "定期寿险",
        "product_name": tl_product["name"],
        "company": tl_product["company"],
        "coverage": tl_coverage,
        "annual_premium": tl_premium,
        "payment_term": "20年",
        "coverage_period": _plan_coverage_period_label(tl_product),
        "key_benefits": "身故/全残保障，保费低保障高"
    })
    plan["annual_premium"] += tl_premium
    plan["total_coverage"] += tl_coverage

    crx_products = [p for p in products if p["type"] == "重疾险"]
    crx_products_nonempty = [p for p in crx_products
                              if (p.get("coverage_period") or "").strip()]
    crx_product = None
    if crx_products:
        crx_product = next(
            (p for p in crx_products
             if "福" in p["name"] and "终身" in (p.get("coverage_period") or "")),
            (crx_products_nonempty or crx_products)[0])
        crx_coverage = min(coverage_needs.get("critical_illness", annual_income * 3), 500000)
        crx_coverage, _capped = _apply_coverage_cap(
            plan, crx_product, crx_coverage, "重疾险", crx_product.get("name"))
        crx_premium = calculate_product_premium(crx_product, age, gender, crx_coverage, "20年")
        plan["products"].append({
            "type": "重疾险",
            "product_name": crx_product["name"],
            "company": crx_product["company"],
            "coverage": crx_coverage,
            "annual_premium": crx_premium,
            "payment_term": "20年",
            "coverage_period": _crx_coverage_period(crx_product),
            "key_benefits": _crx_key_benefits(crx_product, crx_coverage, "standard")
        })
        _crx_lim = _crx_ci_claim_state(crx_product).get("limitation")
        if _crx_lim:
            plan.setdefault("limitations", []).append(_crx_lim)
        plan["annual_premium"] += crx_premium
        plan["total_coverage"] += crx_coverage

    mi_product, mi_limitation = select_medical_product(products, min_guaranteed_years=20)
    if mi_product:
        mi_coverage = 4000000
        mi_coverage, _capped = _apply_coverage_cap(
            plan, mi_product, mi_coverage, "医疗险", mi_product.get("name"))
        mi_premium = calculate_product_premium(mi_product, age, gender, mi_coverage, "年交")
        mi_coverage_period = derive_medical_coverage_period(mi_product)
        plan["products"].append({
            "type": "医疗险",
            "product_name": mi_product["name"],
            "company": mi_product["company"],
            "coverage": mi_coverage,
            "annual_premium": mi_premium,
            "payment_term": "1年",
            "coverage_period": mi_coverage_period,
            "key_benefits": derive_medical_key_benefits(
                mi_product, _medical_base_claim(mi_product), mi_coverage_period)
        })
        plan["annual_premium"] += mi_premium
        plan["total_coverage"] += mi_coverage
        if mi_limitation:
            plan.setdefault("limitations", []).append({
                "type": "coverage_limit",
                "product_type": "医疗险",
                "product": mi_product["name"],
                "requirement": mi_limitation["requirement"],
                "reason": mi_limitation["reason"],
                "actual_coverage_period": mi_coverage_period,
            })
        _mi_treat_lim = _medical_treatment_unverified_limitation(mi_product)
        if _mi_treat_lim:
            plan.setdefault("limitations", []).append(_mi_treat_lim)

    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = next((p for p in ac_products if "百万" in p["name"]), ac_products[0])
        ac_coverage = min(annual_income * 5, 3000000)
        ac_coverage, _capped = _apply_coverage_cap(
            plan, ac_product, ac_coverage, "意外险", ac_product.get("name"))
        ac_premium = calculate_product_premium(ac_product, age, gender, ac_coverage, "年交")
        plan["products"].append({
            "type": "意外险",
            "product_name": ac_product["name"],
            "company": ac_product["company"],
            "coverage": ac_coverage,
            "annual_premium": ac_premium,
            "payment_term": "1年",
            "coverage_period": _plan_coverage_period_label(ac_product),
            "key_benefits": "含猝死保障，意外医疗不限社保"
        })
        plan["annual_premium"] += ac_premium
        plan["total_coverage"] += ac_coverage

    mi_entry = next((e for e in plan["products"] if e["type"] == "医疗险"), None)
    if mi_entry:
        mi_feature = f"医疗险{mi_entry['coverage_period']}"
    else:
        mi_feature = "本方案未包含医疗险"
    _crx_state = _crx_ci_claim_state(crx_product)
    _scope_types = ["寿险", "重疾", "医疗", "意外"]
    if not _crx_state["allowed"]:
        _scope_types = [t for t in _scope_types if t != "重疾"]
    plan["features"] = [
        "保障全面：" + "+".join(_scope_types),
        _crx_feature(crx_product),
        mi_feature,
        "定期寿险覆盖家庭经济责任期",
        "年保费已按年度保费上限（min(年度预算, 年收入×15%））校验"
    ]

    return _finalize_plan(plan, budget, annual_income, 0.15, age, gender, products,
                          removal_order=["意外险", "医疗险", "重疾险", "定期寿险"])

def design_premium_plan(age, gender, annual_income, annual_budget, coverage_needs, products):
    ""
    budget = min(annual_budget, annual_income * 0.20)
    plan = {
        "plan_name": "全面版",
        "description": "高保额全方位保障，另含养老储蓄规划",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.20, age, gender, products)
    tl_product = tl_products[0]
    tl_coverage = min(coverage_needs.get("death", 2000000), 5000000)
    tl_coverage, _capped = _apply_coverage_cap(
        plan, tl_product, tl_coverage, "定期寿险", tl_product.get("name"))
    tl_premium = calculate_product_premium(tl_product, age, gender, tl_coverage, "20年")
    plan["products"].append({
        "type": "定期寿险",
        "product_name": tl_product["name"],
        "company": tl_product["company"],
        "coverage": tl_coverage,
        "annual_premium": tl_premium,
        "payment_term": "20年",
        "coverage_period": _plan_coverage_period_label(tl_product),
        "key_benefits": f"高保额{tl_coverage//10000}万，覆盖所有家庭责任"
    })
    plan["annual_premium"] += tl_premium
    plan["total_coverage"] += tl_coverage

    crx_products = [p for p in products if p["type"] == "重疾险"
                    and _crx_is_multi(p)]
    crx_multi_selected = bool(crx_products)
    if not crx_products:
        crx_products = [p for p in products if p["type"] == "重疾险"]
        crx_products_nonempty = [p for p in crx_products
                                  if (p.get("coverage_period") or "").strip()]
        crx_products = crx_products_nonempty or crx_products
    crx_product = None
    if crx_products:
        crx_product = crx_products[0]
        crx_coverage = min(coverage_needs.get("critical_illness", annual_income * 5), 500000)
        crx_coverage, _capped = _apply_coverage_cap(
            plan, crx_product, crx_coverage, "重疾险", crx_product.get("name"))
        crx_premium = calculate_product_premium(crx_product, age, gender, crx_coverage, "20年")
        plan["products"].append({
            "type": "重疾险",
            "product_name": crx_product["name"],
            "company": crx_product["company"],
            "coverage": crx_coverage,
            "annual_premium": crx_premium,
            "payment_term": "20年",
            "coverage_period": _crx_coverage_period(crx_product),
            "key_benefits": _crx_key_benefits(crx_product, crx_coverage, "premium")
        })
        _crx_lim = _crx_ci_claim_state(crx_product).get("limitation")
        if _crx_lim:
            plan.setdefault("limitations", []).append(_crx_lim)
        plan["annual_premium"] += crx_premium
        plan["total_coverage"] += crx_coverage
        if not crx_multi_selected:
            plan.setdefault("limitations", []).append({
                "type": "coverage_limit",
                "product_type": "重疾险",
                "product": crx_product["name"],
                "requirement": "含多次给付责任的重疾险",
                "reason": "当前产品库在售重疾险中无符合该责任结构的产品，已选保障范围最接近者",
            })

    def _prefer_600w(pool):
        return next((p for p in pool if "600" in (p.get("core_coverage") or "")), pool[0])

    mi_product, mi_limitation = select_medical_product(
        products, min_guaranteed_years=None, prefer=_prefer_600w)
    if mi_product:
        mi_coverage = 6000000
        mi_coverage, _capped = _apply_coverage_cap(
            plan, mi_product, mi_coverage, "医疗险", mi_product.get("name"))
        mi_premium = calculate_product_premium(mi_product, age, gender, mi_coverage, "年交")
        mi_coverage_period = derive_medical_coverage_period(mi_product)
        plan["products"].append({
            "type": "医疗险",
            "product_name": mi_product["name"],
            "company": mi_product["company"],
            "coverage": mi_coverage,
            "annual_premium": mi_premium,
            "payment_term": "1年",
            "coverage_period": mi_coverage_period,
            "key_benefits": derive_medical_key_benefits(
                mi_product, f"{_coverage_claim_text(mi_coverage)}高保额", mi_coverage_period)
        })
        plan["annual_premium"] += mi_premium
        plan["total_coverage"] += mi_coverage
        if mi_limitation:
            plan.setdefault("limitations", []).append({
                "type": "coverage_limit",
                "product_type": "医疗险",
                "product": mi_product["name"],
                "requirement": mi_limitation["requirement"],
                "reason": mi_limitation["reason"],
                "actual_coverage_period": mi_coverage_period,
            })
        _mi_treat_lim = _medical_treatment_unverified_limitation(mi_product)
        if _mi_treat_lim:
            plan.setdefault("limitations", []).append(_mi_treat_lim)

    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = next((p for p in ac_products if "百万" in p["name"]), ac_products[0])
        ac_coverage = 1000000
        ac_coverage, _capped = _apply_coverage_cap(
            plan, ac_product, ac_coverage, "意外险", ac_product.get("name"))
        ac_premium = calculate_product_premium(ac_product, age, gender, ac_coverage, "年交")
        plan["products"].append({
            "type": "意外险",
            "product_name": ac_product["name"],
            "company": ac_product["company"],
            "coverage": ac_coverage,
            "annual_premium": ac_premium,
            "payment_term": "1年",
            "coverage_period": _plan_coverage_period_label(ac_product),
            "key_benefits": "100万意外+猝死保障，意外医疗不限社保"
        })
        plan["annual_premium"] += ac_premium
        plan["total_coverage"] += ac_coverage

    if age <= 45:
        sa_products = [p for p in products if p["type"] == "储蓄险" and "养老" in (p.get("notes") or "")]
        if not sa_products:
            sa_products = [p for p in products if p["type"] == "储蓄险"]
        if sa_products and plan["annual_premium"] + 10000 <= budget:
            sa_product = sa_products[0]
            sa_coverage = 100000
            sa_coverage, _capped = _apply_coverage_cap(
                plan, sa_product, sa_coverage, "储蓄险", sa_product.get("name"))
            sa_premium = calculate_product_premium(sa_product, age, gender, sa_coverage, "10年")
            plan["products"].append({
                "type": "储蓄险",
                "product_name": sa_product["name"],
                "company": sa_product["company"],
                "coverage": sa_coverage,
                "annual_premium": sa_premium,
                "payment_term": "10年",
                "coverage_period": _plan_coverage_period_label(sa_product),
                "key_benefits": "强制储蓄，养老规划，兼具保障和收益"
            })
            plan["annual_premium"] += sa_premium

    mi_entry = next((e for e in plan["products"] if e["type"] == "医疗险"), None)
    if mi_entry:
        mi_feature = (f"医疗险{mi_entry['coverage'] // 10000}万保额，"
                      f"{mi_entry['coverage_period']}"
                      f"{_medical_treatment_suffix(mi_product)}")
    else:
        mi_feature = "本方案未包含医疗险"
    _crx_state = _crx_ci_claim_state(crx_product)
    _scope_types = ["寿险", "重疾", "医疗", "意外"]
    if not _crx_state["allowed"]:
        _scope_types = [t for t in _scope_types if t != "重疾"]
    _features = ["全方位高保额保障：" + "+".join(_scope_types)]
    if _crx_state["allowed"]:
        _features.append("重疾险保额高达年收入5倍")
    _features += [
        mi_feature,
        "定期寿险高保额，覆盖所有家庭财务责任",
        "可选储蓄险，为养老做准备",
        "年保费已按年度保费上限（min(年度预算, 年收入×20%））校验"
    ]
    plan["features"] = _features

    return _finalize_plan(plan, budget, annual_income, 0.20, age, gender, products,
                          removal_order=["意外险", "医疗险", "储蓄险", "重疾险", "定期寿险"])

def _finalize_plan(plan, budget, annual_income, ratio, age, gender, products,
                   removal_order=None):
    ""
    plan.setdefault("budget_adjustments", [])
    _enforce_budget(plan, budget, annual_income, age=age, gender=gender,
                    product_index=_product_index(products),
                    removal_order=removal_order or ["医疗险", "意外险", "定期寿险"])
    _attach_budget_planning(plan, budget, annual_income, ratio)
    if budget and plan["annual_premium"] > budget + 0.01:
        raise AssertionError(
            f"方案年保费 {plan['annual_premium']} 超过年度保费上限 {budget}（{plan.get('plan_name')}）"
        )
    plan["total_coverage"] = sum(p.get("coverage", 0) or 0
                                 for p in plan.get("products", []))
    plan["description"] = _build_plan_description(
        plan.get("plan_name", ""), plan.get("products", []), products)
    if plan.get("features"):
        plan["features"] = _prune_plan_features(plan, plan["features"])
    for _entry in plan.get("products", []):
        _cov = _entry.get("coverage") or 0
        _entry["key_benefits"] = _normalize_coverage_claim(
            _entry.get("key_benefits"), _cov)
    if plan.get("features"):
        plan["features"] = _sync_features_coverage_claims(plan)
    if plan.get("features"):
        plan["features"] = _sync_features_income_multiple_claims(plan, annual_income)
    _coverage_disclaimers = _build_coverage_disclaimers(plan)
    if _coverage_disclaimers:
        plan["coverage_disclaimers"] = _coverage_disclaimers
    else:
        plan.pop("coverage_disclaimers", None)
    return plan

def _validate_plan_inputs(age, gender, annual_income, annual_budget, coverage_needs):
    ""
    for field, value in (
        ("age", age), ("annual_income", annual_income), ("annual_budget", annual_budget)
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} 必须是数值")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"{field} 必须是有限非负数")
    if age > 120:
        raise ValueError("age 超出合理范围（0-120）")
    if not isinstance(gender, str) or not gender.strip():
        raise ValueError("gender 必须是非空字符串")
    if not isinstance(coverage_needs, dict):
        raise ValueError("coverage_needs 必须是对象")
    for field, value in coverage_needs.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"coverage_needs[{field!r}] 必须是数值")
        if not math.isfinite(value) or value < 0:
            raise ValueError(f"coverage_needs[{field!r}] 必须是有限非负数")

def generate_all_plans(age, gender, annual_income, annual_budget, coverage_needs):
    ""
    _validate_plan_inputs(age, gender, annual_income, annual_budget, coverage_needs)
    plans = {
        "基础版": design_plan("基础版", age, gender, annual_income, annual_budget, coverage_needs),
        "标准版": design_plan("标准版", age, gender, annual_income, annual_budget, coverage_needs),
        "全面版": design_plan("全面版", age, gender, annual_income, annual_budget, coverage_needs)
    }

    return plans

EXAMPLE_PLAN_INPUT = {
    "age": 35,
    "gender": "男",
    "annual_income": 500000,
    "annual_budget": 500000,
    "coverage_needs": {
        "death": 2000000,
        "critical_illness": 1500000,
        "hospital": 4000000
    }
}

REQUIRED_PLAN_INPUT_FIELDS = (
    "age",
    "gender",
    "annual_income",
    "annual_budget",
    "coverage_needs",
)

def resolve_plan_input(params, is_demo=False):
    ""
    if not isinstance(params, dict):
        return False, {
            "error": "输入必须是 JSON 对象",
            "error_code": "invalid_input",
        }
    if is_demo:
        demo = EXAMPLE_PLAN_INPUT
        return True, (
            demo["age"],
            demo["gender"],
            demo["annual_income"],
            demo["annual_budget"],
            demo["coverage_needs"],
        )
    missing = [
        field for field in REQUIRED_PLAN_INPUT_FIELDS
        if field not in params or params[field] is None
    ]
    if missing:
        return False, {
            "error": (
                "缺少必需客户属性：" + "、".join(missing)
                + "；示例档案仅适用于「无输入」演示，部分输入不会被示例值静默补齐"
            ),
            "error_code": "missing_required_fields",
            "missing_fields": missing,
            "required_fields": list(REQUIRED_PLAN_INPUT_FIELDS),
        }
    coverage_needs = params["coverage_needs"]
    if not isinstance(coverage_needs, dict):
        return False, {
            "error": "coverage_needs 必须是 JSON 对象",
            "error_code": "invalid_input",
        }
    return True, (
        params["age"],
        params["gender"],
        params["annual_income"],
        params["annual_budget"],
        coverage_needs,
    )

def _read_stdin_text():
    ""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return ""
        return sys.stdin.read() or ""
    except Exception:
        return ""

def main():
    raw = _read_stdin_text().strip()
    is_demo = False
    if not raw:
        sys.stderr.write("⚠️ 未提供输入，以下为示例数据（示例档案，非真实客户数据）：\n")
        sys.stderr.write(json.dumps(EXAMPLE_PLAN_INPUT, ensure_ascii=False, indent=2) + "\n")
        params = EXAMPLE_PLAN_INPUT
        is_demo = True
    else:
        try:
            params = json.loads(raw)
        except Exception as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            return 1
    ok, payload = resolve_plan_input(params, is_demo=is_demo)
    if not ok:
        print(json.dumps(payload, ensure_ascii=False))
        return 1
    age, gender, annual_income, annual_budget, coverage_needs = payload
    try:
        plans = generate_all_plans(
            age, gender, annual_income, annual_budget, coverage_needs
        )
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(plans, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
