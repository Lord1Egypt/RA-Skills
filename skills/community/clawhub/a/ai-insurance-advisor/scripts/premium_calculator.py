""

import json
import os
import math
import re
import sys

import os as _os_mod, sys as _sys_mod
_SCRIPTS_DIR = _os_mod.path.dirname(_os_mod.path.abspath(__file__))
if _SCRIPTS_DIR not in _sys_mod.path:
    _sys_mod.path.insert(0, _SCRIPTS_DIR)

from product_catalog import load_product_catalog

_RE_DELIST_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

_DISCONTINUED_VALIDITY = ("已停售", "DISCONTINUED")

_COVERAGE_PERIOD_VERIFIED_QUALITIES = ("parsed", "parsed_long")
_COVERAGE_PERIOD_UNIT_YEAR = "year"
_COVERAGE_PERIOD_UNIT_TO_AGE = "to_age"

class CoverageYearError(ValueError):
    ""

def _validate_coverage_year(coverage_year):
    ""
    if coverage_year is None:
        return None
    if isinstance(coverage_year, bool) or not isinstance(coverage_year, int):
        raise CoverageYearError(
            "coverage_year 必须是 None 或正整数（单位：年），实际收到：%r"
            % (coverage_year,))
    if coverage_year <= 0:
        raise CoverageYearError(
            "coverage_year 必须是正整数（单位：年），实际收到：%r" % (coverage_year,))
    return coverage_year

_LEGACY_PAYMENT_TERMS_FIELD = "payment_terms"
_PAYMENT_CHOICES_FIELD = "payment_choices"
_DEFAULT_PAYMENT_TERMS = ("年交",)
_PAYMENT_SCHEDULE_UNAVAILABLE_REASON = (
    "产品库缴费期字段（payment_choices）缺失或无效 → 缴费期无法验证"
    "（未产出任何缴费期报价；不编造默认缴费期）")

class PaymentTermError(ValueError):
    ""

def _validate_payment_term(payment_term):
    ""
    if payment_term is None:
        return None
    if not isinstance(payment_term, str) or not payment_term.strip():
        raise PaymentTermError(
            "payment_term 必须是 None 或非空字符串（缴费期，如「10年」/「趸交」），"
            "实际收到：%r" % (payment_term,))
    return payment_term.strip()

def _normalize_payment_terms(raw):
    ""
    if not isinstance(raw, (list, tuple)):
        return []
    out = []
    for item in raw:
        if not isinstance(item, str):
            continue
        term = item.strip()
        if term and term not in out:
            out.append(term)
    return out

def _available_payment_terms(product):
    ""
    if not isinstance(product, dict):
        return []
    choices = _normalize_payment_terms(product.get(_PAYMENT_CHOICES_FIELD))
    if choices:
        return choices
    legacy = _normalize_payment_terms(product.get(_LEGACY_PAYMENT_TERMS_FIELD))
    if legacy:
        return legacy
    return []

def _product_supports_payment_term(product, payment_term):
    ""
    if payment_term is None:
        return True
    terms = _available_payment_terms(product)
    if not terms:
        return False
    return payment_term in terms

_COVERAGE_RENEWAL_CUE_PATTERN = re.compile(r"(?:保证续保|可续保|续保)(?:至)?")
_COVERAGE_RENEWAL_CONNECTOR_CHARS = frozenset("期间内限年为是：:至，,、；;")
_COVERAGE_INSURANCE_PERIOD_MARKERS = (
    "保险期间", "保障期间", "承保期间", "保险期限", "保障期限", "承保期限",
    "保险期", "保障期", "承保期",
)
_COVERAGE_PERIOD_BINDING_FILLERS = frozenset("为是：:于的")
_COVERAGE_CLAUSE_DELIMITERS = "，,、；;。！!？?\n"

def _coverage_clause_bounds(text, pos):
    ""
    start = 0
    end = len(text)
    for index, char in enumerate(text):
        if char in _COVERAGE_CLAUSE_DELIMITERS:
            if index < pos:
                start = index + 1
            else:
                end = index
                break
    return start, end

def _coverage_candidate_tokens(text):
    ""
    if not isinstance(text, str) or not text:
        return []
    return [
        (m.start(), m.end(), m.lastgroup)
        for m in _COVERAGE_DURATION_TOKEN_PATTERN.finditer(text)
    ]

def _coverage_renewal_cue_spans(text):
    ""
    if not isinstance(text, str) or not text:
        return []
    return [(m.start(), m.end()) for m in _COVERAGE_RENEWAL_CUE_PATTERN.finditer(text)]

def _coverage_period_bound_token(text, tokens, pos, forward):
    ""
    if forward:
        for idx, (start, end, _kind) in enumerate(tokens):
            if start < pos:
                continue
            gap = text[pos:start]
            if gap and not all(ch in _COVERAGE_PERIOD_BINDING_FILLERS for ch in gap):
                return None
            return idx
    for idx in range(len(tokens) - 1, -1, -1):
        start, end, _kind = tokens[idx]
        if end > pos:
            continue
        gap = text[end:pos]
        if gap and not all(ch in _COVERAGE_PERIOD_BINDING_FILLERS for ch in gap):
            return None
        return idx
    return None

def _coverage_explicit_period_tokens(text, tokens):
    ""
    bound = set()
    if not isinstance(text, str) or not text:
        return bound
    for marker in _COVERAGE_INSURANCE_PERIOD_MARKERS:
        pos = text.find(marker)
        while pos >= 0:
            m_start, m_end = pos, pos + len(marker)
            idx = _coverage_period_bound_token(text, tokens, m_end, forward=True)
            if idx is None:
                idx = _coverage_period_bound_token(text, tokens, m_start, forward=False)
            if idx is not None:
                bound.add(idx)
            pos = text.find(marker, pos + 1)
    return bound

def _coverage_preceding_renewal_token(text, tokens, cue_start, protected):
    ""
    for idx in range(len(tokens) - 1, -1, -1):
        start, end, _kind = tokens[idx]
        if end > cue_start:
            continue
        gap = text[end:cue_start]
        if any(ch in _COVERAGE_CLAUSE_DELIMITERS for ch in gap):
            return None
        if gap and not all(ch in _COVERAGE_RENEWAL_CONNECTOR_CHARS for ch in gap):
            return None
        if idx in protected:
            return None
        return idx
    return None

def _coverage_following_renewal_token(text, tokens, cue_end, protected, same_clause):
    ""
    clause_start, clause_end = _coverage_clause_bounds(text, cue_end)
    for idx, (start, end, _kind) in enumerate(tokens):
        if start < cue_end:
            continue
        if same_clause:
            if not (clause_start <= start and end <= clause_end):
                continue
        else:
            gap = text[cue_end:start]
            if gap and not all(ch in _COVERAGE_RENEWAL_CONNECTOR_CHARS for ch in gap):
                return None
        if idx in protected:
            return None
        return idx
    return None

def _coverage_renewal_token_indices(text, tokens=None, cues=None):
    ""
    if not isinstance(text, str) or not text:
        return set()
    if tokens is None:
        tokens = _coverage_candidate_tokens(text)
    if cues is None:
        cues = _coverage_renewal_cue_spans(text)
    protected = _coverage_explicit_period_tokens(text, tokens)
    renewal = set()
    claimed = set()
    for cue_start, cue_end in cues:
        forward = _coverage_following_renewal_token(
            text, tokens, cue_end, protected | claimed, same_clause=False)
        if forward is None:
            forward = _coverage_following_renewal_token(
                text, tokens, cue_end, protected | claimed, same_clause=True)
        overlap = None
        for idx, (start, end, _kind) in enumerate(tokens):
            if start < cue_end and cue_start < end:
                overlap = idx
                break
        reverse = _coverage_preceding_renewal_token(
            text, tokens, cue_start, protected | claimed)
        fwd = forward if forward is not None else overlap
        target = None
        if text[cue_end - 1:cue_end] == "至":
            target = fwd if fwd is not None else reverse
        elif fwd is not None and reverse is not None:
            fwd_kind = tokens[fwd][2]
            rev_kind = tokens[reverse][2]
            if fwd_kind == "lifetime" and rev_kind != "lifetime":
                target = fwd
            elif rev_kind == "lifetime" and fwd_kind != "lifetime":
                target = reverse
            else:
                target = None
        elif reverse is not None:
            target = reverse
        else:
            target = fwd
        if target is not None:
            renewal.add(target)
            claimed.add(target)
    for idx, (start, end, _kind) in enumerate(tokens):
        if idx in renewal:
            continue
        for cue_start, cue_end in cues:
            if start < cue_end and cue_start < end:
                renewal.add(idx)
                break
    for cue_start, cue_end in cues:
        clause_start, clause_end = _coverage_clause_bounds(text, cue_end)
        bound_in_clause = False
        leftover_lifetime = []
        for idx, (start, end, kind) in enumerate(tokens):
            if not (clause_start <= start and end <= clause_end):
                continue
            if idx in renewal:
                if kind != "lifetime":
                    bound_in_clause = True
                continue
            if kind == "lifetime":
                leftover_lifetime.append(idx)
        if bound_in_clause and leftover_lifetime:
            for idx in leftover_lifetime:
                renewal.add(idx)
    return renewal

def _coverage_duration_token_role(text, cues, start, end):
    ""
    tokens = _coverage_candidate_tokens(text)
    renewal = _coverage_renewal_token_indices(text, tokens, cues)
    for idx, (token_start, token_end, _kind) in enumerate(tokens):
        if token_start == start and token_end == end:
            return "renewal" if idx in renewal else "insurance"
    return "insurance"
_COVERAGE_DURATION_NUM_EXPR = r"(?<![0-9.\uff0e])(?:\d+(?:[.\uff0e,\uff0c]\d+)*|[.\uff0e]\d+)"
_COVERAGE_DURATION_NUMBER_PATTERN = re.compile(_COVERAGE_DURATION_NUM_EXPR)
_COVERAGE_DURATION_TOKEN_PATTERN = re.compile(
    r"(?P<to_age>\u81f3\s*" + _COVERAGE_DURATION_NUM_EXPR + r"\s*(?:\u5468\u5c81|\u5c81))"
    r"|(?P<year>" + _COVERAGE_DURATION_NUM_EXPR + r"\s*\u5e74)"
    r"|(?P<month>" + _COVERAGE_DURATION_NUM_EXPR + r"\s*(?:\u4e2a\u6708|\u6708))"
    r"|(?P<day>" + _COVERAGE_DURATION_NUM_EXPR + r"\s*(?:\u5929|\u65e5))"
    r"|(?P<lifetime>\u7ec8\u8eab|\u4fdd\u7ec8\u8eab|\u4e00\u751f)"
    r"|(?P<age>" + _COVERAGE_DURATION_NUM_EXPR + r"\s*(?:\u5468\u5c81|\u5c81))"
)
_COVERAGE_DURATION_UNIT_TOKEN = {
    _COVERAGE_PERIOD_UNIT_YEAR: "year",
    _COVERAGE_PERIOD_UNIT_TO_AGE: "to_age",
}

_COVERAGE_ALTERNATIVE_SEPARATORS = ("/", "／", "、", "或", "|")
_COVERAGE_RANGE_SEPARATORS = "-–—－~～至到"
_COVERAGE_DURATION_UNIT_CHARS = ("年", "个月", "月", "天", "日")
_COVERAGE_AGE_UNIT_CHARS = ("周岁", "岁")
_COVERAGE_RANGE_EXPRESSION_PATTERN = re.compile(
    _COVERAGE_DURATION_NUM_EXPR
    + r"\s*(?P<u1>年|个月|月|天|日|周岁|岁)?"
    + r"\s*(?P<sep>[" + re.escape(_COVERAGE_RANGE_SEPARATORS) + r"])\s*"
    + _COVERAGE_DURATION_NUM_EXPR
    + r"\s*(?P<u2>年|个月|月|天|日|周岁|岁)?"
)

def _coverage_is_duration_unit(unit):
    ""
    return bool(unit) and unit in _COVERAGE_DURATION_UNIT_CHARS

def _coverage_expression_is_ambiguous(text):
    ""
    if not isinstance(text, str) or not text:
        return False
    if any(sep in text for sep in _COVERAGE_ALTERNATIVE_SEPARATORS):
        return True
    for match in _COVERAGE_RANGE_EXPRESSION_PATTERN.finditer(text):
        if _coverage_is_duration_unit(match.group("u1")):
            return True
        if _coverage_is_duration_unit(match.group("u2")):
            return True
    return False

"""在 premium_calculator 中新增 canonical 续保年限解析器（两库同口径）。

为什么需要（main 2026-12-27 自查 · D 项）：
  · 结构化字段 duration_value 的语义**随形态而变**：
    「20年保证续保」时它是**续保年限**；
    「1年（保证续保20年）」时它是**保险期间**（1 年），续保年限是 20 年。
    ⇒ 只看结构化字段无法区分。
  · ai 库此前自带一份**原文正则**旁路 ⇒ 与 premium_calculator 的 canonical
    解析器构成**两个事实源** ⇒ SDI-4 反复复发；
    china 库则只用结构化字段 ⇒ 把「保证续保20年」误判成「1年保证续保」
    （实测 41 款判错 ⇒ 「保证续保≥6年」筛选错误排除 41 款合格医疗险）。
  ⇒ 正确修法：**两库都改用 canonical 解析器**读原文续保年限
    （单一事实源），而不是各自维护一份正则或字段假设。
"""
import re

_RE_GUARANTEED_YEARS = re.compile(r"guaranteed_renewable_(\d+)\s*年")
_RE_LONG_TERM_MARK = re.compile(r"long_term_with_guaranteed_renewable")

def _coverage_text_has_affirmative_renewal_guarantee(text):
    ""
    if not isinstance(text, str) or not text:
        return False
    for start, end in _coverage_renewal_cue_spans(text):
        if not text[start:end].startswith("保证续保"):
            continue
        prefix = text[max(0, start - 1):start]
        if prefix and prefix[-1] in ("不", "未", "非", "无", "否", "免"):
            continue
        return True
    return False

def _coverage_renewal_duration_years(text):
    ""
    if not isinstance(text, str) or not text:
        return None
    compact = re.sub(r"\s+", "", text)
    if _coverage_expression_is_ambiguous(compact):
        return None
    cues = _coverage_renewal_cue_spans(compact)
    if not cues:
        return None
    tokens = _coverage_candidate_tokens(compact)
    renewal_idx = _coverage_renewal_token_indices(compact, tokens, cues)
    years = []
    for idx in sorted(renewal_idx):
        start, end, kind = tokens[idx]
        span = compact[start:end]
        if kind == "lifetime":
            return None
        if kind in ("month", "day"):
            return None
        if kind != "year":
            continue
        m = _COVERAGE_DURATION_NUMBER_PATTERN.search(span)
        if not m:
            continue
        num_text = m.group(0)
        if not num_text.isdecimal():
            continue
        years.append(int(num_text))
    if not years:
        return None
    if len(set(years)) > 1:
        return None
    value = years[0]
    return value if value > 0 else None

def _product_renewal_duration_years(product):
    ""
    if not isinstance(product, dict):
        return None
    notes = product.get("coverage_period_parse_notes")
    if notes is None:
        notes = []
    elif isinstance(notes, str):
        notes = [notes]
    elif isinstance(notes, (list, tuple)):
        notes = [str(n) for n in notes]
    else:
        notes = []
    for note in notes:
        if _RE_LONG_TERM_MARK.search(note):
            return None
    for note in notes:
        m = _RE_GUARANTEED_YEARS.search(note)
        if m:
            return int(m.group(1))

    raw = product.get("coverage_period")
    if isinstance(raw, str):
        if "长期保证续保" in raw:
            return None
        if _coverage_text_has_affirmative_renewal_guarantee(raw):
            years = _coverage_renewal_duration_years(raw)
            if years is not None:
                return years
        if "续保" in raw:
            return None

    if product.get("coverage_period_guaranteed_renewable") is not True:
        return None
    if product.get("coverage_period_is_lifetime") is True:
        return None
    unit = (product.get("coverage_period_duration_unit") or "").strip().lower()
    if unit == "long_term":
        return None
    value = product.get("coverage_period_duration_value")
    if unit == "year" and isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value) if value > 0 else None
    return None

def _canonical_coverage_duration_tokens(text):
    ""
    if not isinstance(text, str) or not text:
        return []
    if _coverage_expression_is_ambiguous(text):
        return [("unsupported", None)]
    cues = _coverage_renewal_cue_spans(text)
    tokens = []
    for match in _COVERAGE_DURATION_TOKEN_PATTERN.finditer(text):
        kind = match.lastgroup
        raw_value = match.group(kind)
        if cues and _coverage_duration_token_role(
            text, cues, match.start(), match.end()
        ) == "renewal":
            continue
        if kind == "lifetime":
            tokens.append((kind, None))
            continue
        num_match = _COVERAGE_DURATION_NUMBER_PATTERN.search(raw_value)
        num_text = num_match.group(0) if num_match else ""
        if not num_text.isdecimal():
            tokens.append(("unsupported", None))
            continue
        tokens.append((kind, int(num_text)))
    return tokens

def _canonical_single_lifetime_matches(text):
    ""
    if not isinstance(text, str) or not text:
        return False
    compact = re.sub(r"\s+", "", text)
    tokens = _canonical_coverage_duration_tokens(compact)
    return len(tokens) == 1 and tokens[0][0] == "lifetime"

def _canonical_single_duration_matches(text, unit, value):
    ""
    expected_kind = _COVERAGE_DURATION_UNIT_TOKEN.get(unit)
    if expected_kind is None:
        return False
    tokens = _canonical_coverage_duration_tokens(text)
    matched = [token for token in tokens if token[0] == expected_kind]
    if len(matched) != 1:
        return False
    if matched[0][1] != value:
        return False
    return len(tokens) == 1

def _raw_duration_matches_structured(product, unit, value):
    ""
    raw = product.get("coverage_period") if isinstance(product, dict) else None
    if not isinstance(raw, str):
        return False
    text = re.sub(r"\s+", "", raw)
    if not text or text.lower() == "none" or text in ("未明确", "按约定"):
        return False
    return _canonical_single_duration_matches(text, unit, value)

def _verified_coverage_duration(product, age=None):
    ""
    if not isinstance(product, dict):
        return ("unverifiable", None)
    raw_period = product.get("coverage_period")
    quality = product.get("coverage_period_parse_quality")
    unit = product.get("coverage_period_duration_unit")
    value = product.get("coverage_period_duration_value")

    if product.get("coverage_period_is_lifetime") is True:
        raw_text = raw_period if isinstance(raw_period, str) else ""
        raw_single_lifetime = _canonical_single_lifetime_matches(raw_text)
        structured_conflict = (
            isinstance(value, int) and not isinstance(value, bool) and value > 0
        )
        if raw_text and not raw_single_lifetime:
            return ("unverifiable", None)
        if structured_conflict:
            return ("unverifiable", None)
        if quality in _COVERAGE_PERIOD_VERIFIED_QUALITIES or raw_single_lifetime:
            return ("lifetime", None)
        return ("unverifiable", None)

    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return ("unverifiable", None)
    verified_by_quality = quality in _COVERAGE_PERIOD_VERIFIED_QUALITIES
    verified_by_source = _raw_duration_matches_structured(product, unit, value)
    raw_text = raw_period if isinstance(raw_period, str) else ""
    if raw_text.strip():
        if not verified_by_source:
            return ("unverifiable", None)
    elif not verified_by_quality:
        return ("unverifiable", None)

    if unit == _COVERAGE_PERIOD_UNIT_YEAR:
        return ("years", value)
    if unit == _COVERAGE_PERIOD_UNIT_TO_AGE:
        if (
            isinstance(age, bool)
            or not isinstance(age, (int, float))
            or not float(age).is_integer()
            or age <= 0
        ):
            return ("unverifiable", None)
        years = value - int(age)
        if years <= 0:
            return ("unverifiable", None)
        return ("years", years)
    return ("unverifiable", None)

def _product_meets_coverage_year(product, coverage_year, age=None):
    ""
    if coverage_year is None:
        return True
    status, years = _verified_coverage_duration(product, age)
    if status == "lifetime":
        return True
    if status == "years":
        return years >= coverage_year
    return False

def _extract_quality_hints(product):
    ""
    raw_coverage = product.get("coverage_period")
    coverage_quality = product.get("coverage_period_quality")
    if coverage_quality is None:
        raw_text = str(raw_coverage or "").strip()
        coverage_quality = (
            "missing" if not raw_text or raw_text.lower() == "none"
            or raw_text == "未明确" else "unknown"
        )
    listing_quality = product.get("listing_time_quality")
    if listing_quality is None:
        listing_quality = "unknown" if product.get("listing_time") else "missing"

    result = {
        "skip_for_recommendation": False,
        "disclaimers": [],
        "coverage_period": raw_coverage,
        "data_quality": product.get("data_quality"),
        "coverage_period_quality": coverage_quality,
        "listing_time_quality": listing_quality,
    }

    if product.get("data_quality") == "garbage":
        result["skip_for_recommendation"] = True
        result["disclaimers"].append(
            "⚠️ 此产品信息未完全核实，请联系保险公司确认详情"
        )

    if coverage_quality == "missing":
        result["coverage_period"] = "未明确"
        result["disclaimers"].append(
            "⚠️ 保险期间未明确，建议联系保险公司确认"
        )
    elif coverage_quality == "unknown":
        result["disclaimers"].append(
            "ℹ️ 产品库未提供独立的保险期间质量标记；展示原始期限信息，"
            "期限匹配仅接受可由原始文字交叉验证的结构化数据"
        )

    if listing_quality == "estimated":
        result["disclaimers"].append(
            "ℹ️ 上市时间为估算值（年/月推测），仅作参考"
        )
    elif listing_quality == "missing":
        result["disclaimers"].append(
            "ℹ️ 上市时间不详，建议咨询保险公司最新产品"
        )
    elif listing_quality == "unknown":
        result["disclaimers"].append(
            "ℹ️ 上市时间缺少独立核验标记，建议联系保险公司确认"
        )
    return result

def _product_validity_disclaimer(product):
    ""
    status = product.get("validity_status")
    checked_at = (
        product.get("validity_checked_at")
        or product.get("validity_status_verified_at")
        or product.get("validity_status_last_updated")
    )
    status_text = str(status).strip() if status not in (None, "") else "未提供"
    active_labels = {"在售老品", "在售新品", "在售常规"}

    if status_text in active_labels:
        if checked_at:
            return (
                f"ℹ️ 产品库记录状态为「{status_text}」，最近记录时间为 "
                f"{str(checked_at)[:10]}；这是静态数据，不代表实时在售或当前仍可投保。"
                "投保前请向保险公司确认。"
            )
        return (
            f"⚠️ 产品库记录状态为「{status_text}」，但缺少该产品独立核查日期；"
            "不能据此确认当前仍可投保，请向保险公司核实。"
        )

    return (
        f"⚠️ 产品库状态为「{status_text}」，未提供明确、可核验的在售依据；"
        "本次不将该状态解释为已确认在售，投保前请向保险公司核实。"
    )

def is_discontinued(product):
    ""
    if product.get("is_active") is False:
        return True
    if product.get("validity_status") in _DISCONTINUED_VALIDITY:
        return True
    delisting = str(product.get("delisting_time") or "").strip()
    if delisting == "已停售":
        return True
    if delisting and _RE_DELIST_DATE.match(delisting):
        return True
    return False

def is_eligible_for_pool(product, filter_garbage=True, include_discontinued=False):
    ""
    if filter_garbage:
        if _extract_quality_hints(product)["skip_for_recommendation"] is not False:
            return False
    if product.get("is_duplicate") is True:
        return False
    if not include_discontinued and is_discontinued(product):
        return False
    return True

def load_products(filter_garbage=True, include_discontinued=False):
    ""
    product_file = os.path.join(os.path.dirname(__file__), "../references/products.json")
    data = load_product_catalog(product_file)
    products = [
        p for p in data["products"]
        if is_eligible_for_pool(p, filter_garbage=filter_garbage,
                                include_discontinued=include_discontinued)
    ]
    return products

def load_product_stats(include_discontinued=False):
    ""
    product_file = os.path.join(os.path.dirname(__file__), "../references/products.json")
    data = load_product_catalog(product_file)
    all_products = data["products"]
    meta = data.get("_meta") or {}

    garbage = [p for p in all_products if p.get("data_quality") == "garbage"]
    duplicates = [p for p in all_products if p.get("is_duplicate") is True]
    discontinued = [p for p in all_products if is_discontinued(p)]
    eligible = [
        p for p in all_products
        if is_eligible_for_pool(
            p, filter_garbage=True, include_discontinued=include_discontinued
        )
    ]
    return {
        "total_products": len(all_products),
        "garbage_excluded": len(garbage),
        "duplicate_excluded": len(duplicates),
        "discontinued_excluded": len(discontinued),
        "eligible_products": len(eligible),
        "include_discontinued": include_discontinued,
        "data_quality_unclassified": sum(p.get("data_quality") is None for p in all_products),
        "coverage_period_quality_unclassified": sum(
            p.get("coverage_period_quality") is None for p in all_products
        ),
        "listing_time_quality_unclassified": sum(
            p.get("listing_time_quality") is None for p in all_products
        ),
        "policy_validity_check_at": meta.get("policy_validity_check_at"),
        "catalog_last_refreshed_at": meta.get("last_refreshed_at"),
    }

def _pool_disclaimers(stats):
    ""
    disclaimers = []
    if stats["include_discontinued"]:
        disclaimers.append(
            f"ℹ️ 本次显式包含已停售/已下架产品（产品库共 {stats['total_products']} 款，"
            f"其中 {stats['discontinued_excluded']} 款已停售/已下架），"
            f"这些产品不可投保，仅供历史查询参考"
        )
    elif stats["discontinued_excluded"]:
        disclaimers.append(
            f"ℹ️ 已排除 {stats['discontinued_excluded']} 款已停售/已下架产品"
            f"（产品库全部 {stats['total_products']} 款，"
            f"本次可对比 {stats['eligible_products']} 款）；"
            f"如需查询停售产品请显式传 include_discontinued=true"
        )
    if stats["garbage_excluded"]:
        disclaimers.append(
            f"ℹ️ 已排除 {stats['garbage_excluded']} 款明确标记为数据质量不达标"
            "（data_quality=garbage）的产品"
        )
    if stats["duplicate_excluded"]:
        disclaimers.append(
            f"ℹ️ 已排除 {stats['duplicate_excluded']} 款重复记录（is_duplicate=true）"
        )

    missing_quality = {
        "data_quality": stats.get("data_quality_unclassified", 0),
        "coverage_period_quality": stats.get("coverage_period_quality_unclassified", 0),
        "listing_time_quality": stats.get("listing_time_quality_unclassified", 0),
    }
    if any(missing_quality.values()):
        details = "、".join(
            f"{field} {count} 款"
            for field, count in missing_quality.items() if count
        )
        disclaimers.append(
            f"⚠️ 产品库缺少独立质量标签：{details}。"
            "缺少标签不代表数据已经核验；本次仅按实际可用字段进行过滤，"
            "关键条款和在售状态仍须以保险公司最新资料确认为准。"
        )

    checked_at = stats.get("policy_validity_check_at")
    if checked_at:
        disclaimers.append(
            f"ℹ️ 产品库的批次有效性核查记录日期为 {str(checked_at)[:10]}；"
            "该日期不代表所有产品均在该日核验，也不构成实时在售保证。"
        )
    else:
        disclaimers.append(
            "⚠️ 产品库未提供批次有效性核查日期，投保前须向保险公司确认产品状态。"
        )
    disclaimers.append(
        "⚠️ 产品库为静态数据。结果会同时展示产品库记录的状态及单品核查日期；"
        "“在售”标记并非实时核保或可投保承诺，购买前须向保险公司再次确认。"
    )
    if stats.get("catalog_last_refreshed_at"):
        disclaimers.append(
            f"ℹ️ 产品库数据文件最近更新时间为 {str(stats['catalog_last_refreshed_at'])[:10]}；"
            "数据文件更新时间不等同于每款产品的在售状态核验时间。"
        )
    return disclaimers

_PRICING_BASIS = "heuristic_estimate"
_RATE_UNAVAILABLE_REASON = "产品库缺少该产品的费率数据，未编造兜底价"

_RATE_ALLOWED_UNITS = ('', '元', '元/万', '元/元万', '元/元万保额')

def _parse_rate_text(value):
    ""
    if not isinstance(value, str):
        return None
    s = value.strip()
    if not s:
        return None
    if s[0] in "+-":
        if s[0] == "-":
            return None
        s = s[1:].strip()
        if not s:
            return None
    i = 0
    while i < len(s) and s[i] in "0123456789.":
        i += 1
    num, unit = s[:i], s[i:].strip()
    if not num or num.count(".") > 1 or unit not in _RATE_ALLOWED_UNITS:
        return None
    try:
        f = float(num)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f) or f <= 0:
        return None
    return f

def _parse_rate_per_10k(value):
    ""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            f = float(value)
        except (TypeError, ValueError, OverflowError):
            return None
        if not math.isfinite(f) or f <= 0:
            return None
        return f
    if isinstance(value, str):
        return _parse_rate_text(value)
    return None
def _product_rate_available(product):
    ""
    if not isinstance(product, dict):
        return False
    if product.get("type") in ("医疗险", "意外险"):
        return True
    return _parse_rate_per_10k(product.get("premium_per_10k")) is not None

def calculate_premium(product, age, gender, coverage_amount, payment_term=None, coverage_year=None):
    ""
    if coverage_year is not None:
        coverage_year = _validate_coverage_year(coverage_year)
        if not _product_meets_coverage_year(product, coverage_year, age):
            raise CoverageYearError(
                "产品「%s」的保障期限无法验证或不足 %d 年，不得用于该期限的报价"
                % (product.get("name") or product.get("id") or "?", coverage_year))
    product_type = product.get("type")

    age_factor = 1.0
    if age >= 18 and age <= 30:
        age_factor = 0.8
    elif age >= 31 and age <= 40:
        age_factor = 1.0
    elif age >= 41 and age <= 50:
        age_factor = 1.3
    elif age >= 51 and age <= 55:
        age_factor = 1.6
    elif age > 55:
        age_factor = 2.0

    gender_factor = 1.0
    if gender in ["女", "女性"]:
        gender_factor = 0.85
    elif gender in ["男", "男性"]:
        gender_factor = 1.0

    payment_term_factor = 1.0
    if product_type in ["重疾险", "定期寿险", "储蓄险"]:
        if payment_term == "趸交":
            payment_term_factor = 0.85
        elif payment_term == "3年":
            payment_term_factor = 0.95
        elif payment_term == "5年":
            payment_term_factor = 1.0
        elif payment_term == "10年":
            payment_term_factor = 1.05
        elif payment_term == "20年":
            payment_term_factor = 1.15
        elif payment_term == "30年":
            payment_term_factor = 1.25

    if product_type == "医疗险":
        if age <= 30:
            annual_premium = coverage_amount * 0.0003
        elif age <= 40:
            annual_premium = coverage_amount * 0.0004
        elif age <= 50:
            annual_premium = coverage_amount * 0.0006
        elif age <= 60:
            annual_premium = coverage_amount * 0.001
        else:
            annual_premium = coverage_amount * 0.0015
        return max(annual_premium, 200)

    if product_type == "意外险":
        annual_premium = coverage_amount * 0.001
        return max(annual_premium, 100)

    rate = _parse_rate_per_10k(product.get("premium_per_10k"))
    if rate is None:
        return None

    base_premium = (coverage_amount / 10000) * rate

    total_premium = base_premium * age_factor * gender_factor * payment_term_factor

    return round(total_premium, 2)

def calculate_all_premiums(age, gender, coverage_amount, product_types=None, payment_term=None,
                           coverage_year=None, include_discontinued=False):
    ""
    coverage_year = _validate_coverage_year(coverage_year)
    payment_term = _validate_payment_term(payment_term)
    products = load_products(include_discontinued=include_discontinued)
    stats = load_product_stats(include_discontinued=include_discontinued)
    pool_disclaimers = _pool_disclaimers(stats)
    coverage_filtered_out = 0
    payment_term_filtered_out = 0
    rate_unavailable_count = 0
    payment_schedule_unavailable_count = 0

    results = {}
    for product in products:
        if product_types:
            if product.get("type") not in product_types:
                continue

        if age > 55 and product.get("type") in ["定期寿险", "储蓄险"]:
            continue
        if age > 60 and product.get("type") == "意外险":
            continue

        if coverage_year is not None and not _product_meets_coverage_year(
                product, coverage_year, age):
            coverage_filtered_out += 1
            continue

        if payment_term is not None and not _product_supports_payment_term(
                product, payment_term):
            payment_term_filtered_out += 1
            continue

        premiums_by_term = {}
        rate_unavailable = False
        payment_schedule_unavailable = False
        if payment_term is not None:
            available_terms = [payment_term]
        else:
            available_terms = _available_payment_terms(product)
            if not available_terms:
                payment_schedule_unavailable = True

        for term in available_terms:
            if product.get("type") in ["医疗险", "意外险"]:
                term_premium = calculate_premium(product, age, gender, coverage_amount, "年交")
            else:
                term_premium = calculate_premium(product, age, gender, coverage_amount, term)

            if term_premium is None:
                rate_unavailable = True
                continue

            term_name = term
            premiums_by_term[term_name] = term_premium

        if rate_unavailable:
            rate_unavailable_count += 1
        if payment_schedule_unavailable:
            payment_schedule_unavailable_count += 1

        hints = _extract_quality_hints(product)
        product_disclaimers = list(hints["disclaimers"])
        if payment_schedule_unavailable:
            product_disclaimers.append(
                "⚠️ 该产品缴费期无法验证（产品库缴费期字段缺失或无效）"
                "→ 未产出任何缴费期报价（不编造默认缴费期）")
        if is_discontinued(product):
            product_disclaimers.append(
                "⚠️ 该产品已停售/已下架（仅在显式查询停售产品时返回），不可投保"
            )

        product_disclaimers.append(_product_validity_disclaimer(product))

        if payment_term is not None:
            results[product.get("id")] = {
                "name": product.get("name"),
                "company": product.get("company"),
                "type": product.get("type"),
                "annual_premium": premiums_by_term.get(payment_term),
                "payment_term": payment_term,
                "pricing_basis": _PRICING_BASIS,
                "premium_is_estimate": True,
                "premium_unavailable": rate_unavailable,
                "premium_unavailable_reason": (_RATE_UNAVAILABLE_REASON
                                               if rate_unavailable else ""),
                "payment_schedule_unavailable": payment_schedule_unavailable,
                "payment_schedule_unavailable_reason": (
                    _PAYMENT_SCHEDULE_UNAVAILABLE_REASON
                    if payment_schedule_unavailable else ""),
                "coverage_amount": coverage_amount,
                "coverage_period": hints["coverage_period"],
                "waiting_period": product.get("waiting_period"),
                "core_coverage": ", ".join(product.get("key_benefits", [])) if isinstance(product.get("key_benefits"), list) else product.get("core_coverage", ""),
                "notes": product.get("notes", ""),
                "data_quality": hints["data_quality"],
                "coverage_period_quality": hints["coverage_period_quality"],
                "listing_time_quality": hints["listing_time_quality"],
                "validity_status": product.get("validity_status"),
                "validity_checked_at": (
                    product.get("validity_checked_at")
                    or product.get("validity_status_verified_at")
                    or product.get("validity_status_last_updated")
                ),
                "validity_reason": product.get("validity_reason"),
                "status_is_realtime_verified": False,
                "disclaimers": product_disclaimers,
                "is_discontinued": is_discontinued(product),
            }
        else:
            results[product.get("id")] = {
                "name": product.get("name"),
                "company": product.get("company"),
                "type": product.get("type"),
                "premiums_by_term": premiums_by_term,
                "pricing_basis": _PRICING_BASIS,
                "premium_is_estimate": True,
                "premium_unavailable": rate_unavailable,
                "premium_unavailable_reason": (_RATE_UNAVAILABLE_REASON
                                               if rate_unavailable else ""),
                "payment_schedule_unavailable": payment_schedule_unavailable,
                "payment_schedule_unavailable_reason": (
                    _PAYMENT_SCHEDULE_UNAVAILABLE_REASON
                    if payment_schedule_unavailable else ""),
                "coverage_amount": coverage_amount,
                "coverage_period": hints["coverage_period"],
                "waiting_period": product.get("waiting_period"),
                "core_coverage": ", ".join(product.get("key_benefits", [])) if isinstance(product.get("key_benefits"), list) else product.get("core_coverage", ""),
                "notes": product.get("notes", ""),
                "data_quality": hints["data_quality"],
                "coverage_period_quality": hints["coverage_period_quality"],
                "listing_time_quality": hints["listing_time_quality"],
                "validity_status": product.get("validity_status"),
                "validity_checked_at": (
                    product.get("validity_checked_at")
                    or product.get("validity_status_verified_at")
                    or product.get("validity_status_last_updated")
                ),
                "validity_reason": product.get("validity_reason"),
                "status_is_realtime_verified": False,
                "disclaimers": product_disclaimers,
                "is_discontinued": is_discontinued(product),
            }

    returned_count = len([k for k in results if k != "_meta"])
    if coverage_year is not None and returned_count == 0:
        raise CoverageYearError(
            "按保障期限 %d 年筛选后没有任何产品满足条件"
            "（产品池 %d 款，其中 %d 款因保障期限无法验证或不足被排除）"
            % (coverage_year, stats["eligible_products"], coverage_filtered_out))

    if payment_term is not None and returned_count == 0:
        raise PaymentTermError(
            "按缴费期 %s 筛选后没有任何产品满足条件"
            "（产品池 %d 款，其中 %d 款因不支持该缴费期或缴费期无法验证被排除）"
            % (payment_term, stats["eligible_products"], payment_term_filtered_out))

    coverage_disclaimers = []
    if coverage_year is not None:
        coverage_disclaimers.append(
            "ℹ️ 保障期限筛选依据产品库已验证的 `coverage_period_*` 字段"
            "（要求 ≥ %d 年）；已排除 %d 款保障期限无法验证或不足的产品"
            % (coverage_year, coverage_filtered_out))
        coverage_disclaimers.append(
            "ℹ️ 保费按各产品自身费率计算，未按保障期限加权"
            "（产品库无按保障期限分档的费率表）")

    payment_term_disclaimers = []
    if payment_term is not None:
        payment_term_disclaimers.append(
            "ℹ️ 缴费期筛选依据产品库 `payment_choices` 字段（要求支持 %s）；"
            "已排除 %d 款不支持该缴费期或缴费期无法验证的产品"
            % (payment_term, payment_term_filtered_out))
        payment_term_disclaimers.append(
            "ℹ️ 仅返回支持 %s 的产品的该缴费期报价（未回退为全部缴费期）"
            % payment_term)

    payment_schedule_disclaimers = []
    if payment_term is None:
        payment_schedule_disclaimers.append(
            "ℹ️ 缴费期取自产品库 `payment_choices` 字段的**已验证真实缴费期**"
            "（未指定缴费期时按真实缴费期逐期计算；缴费期无法验证的产品不产出报价）")
    if payment_schedule_unavailable_count:
        payment_schedule_disclaimers.append(
            "ℹ️ 有 %d 款产品的缴费期数据缺失或无效 → 缴费期**无法验证**"
            "（已标记 `payment_schedule_unavailable`，未产出任何缴费期报价；"
            "不编造默认缴费期）"
            % payment_schedule_unavailable_count)

    pricing_disclaimers = [
        "ℹ️ 保费为**非绑定启发式估算**：年龄 / 性别 / 缴费期系数为启发式乘数，"
        "医疗险 / 意外险使用通用费率；本结果不构成保险公司的承保报价、不具约束力，"
        "实际保费须以保险公司核保出单为准"
    ]
    if rate_unavailable_count:
        pricing_disclaimers.append(
            "ℹ️ 有 %d 款产品缺少费率数据，已标记为保费不可用（缺费率不编造兜底价）"
            % rate_unavailable_count)

    results["_meta"] = {
        "total_products": stats["total_products"],
        "eligible_products": stats["eligible_products"],
        "returned_products": returned_count,
        "discontinued_excluded": stats["discontinued_excluded"],
        "garbage_excluded": stats["garbage_excluded"],
        "duplicate_excluded": stats["duplicate_excluded"],
        "include_discontinued": include_discontinued,
        "coverage_year": coverage_year,
        "coverage_year_filtered_out": coverage_filtered_out,
        "payment_term": payment_term,
        "payment_term_filtered_out": payment_term_filtered_out,
        "pricing_basis": _PRICING_BASIS,
        "premium_is_estimate": True,
        "rate_unavailable_count": rate_unavailable_count,
        "payment_schedule_unavailable_count": payment_schedule_unavailable_count,
        "disclaimers": (pool_disclaimers + coverage_disclaimers
                        + payment_term_disclaimers
                        + payment_schedule_disclaimers
                        + pricing_disclaimers),
    }

    return results

def compare_payment_terms(products_list, age, gender, coverage_amount, include_discontinued=False):
    ""
    products = load_products(include_discontinued=include_discontinued)
    comparison = []

    for product in products:
        if product.get("id") not in products_list:
            continue

        row = {
            "product_id": product.get("id"),
            "name": product.get("name"),
            "company": product.get("company"),
            "type": product.get("type")
        }

        row["pricing_basis"] = _PRICING_BASIS
        row["premium_is_estimate"] = True
        pc_terms = _available_payment_terms(product)
        row["payment_schedule_unavailable"] = not pc_terms
        row["payment_schedule_unavailable_reason"] = (
            _PAYMENT_SCHEDULE_UNAVAILABLE_REASON if not pc_terms else "")
        for term in pc_terms:
            if product.get("type") in ["医疗险", "意外险"]:
                annual = calculate_premium(product, age, gender, coverage_amount, "年交")
            else:
                annual = calculate_premium(product, age, gender, coverage_amount, term)
            if annual is None:
                row["premium_unavailable"] = True
                row["premium_unavailable_reason"] = _RATE_UNAVAILABLE_REASON
                row[term] = None
                continue
            row[term] = annual

        comparison.append(row)

    return comparison

EXAMPLE_PREMIUM_INPUT = {
    "age": 35,
    "gender": "男",
    "coverage_amount": 500000,
    "product_types": None,
    "payment_term": "20年",
    "coverage_year": None
}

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
    if not raw:
        sys.stderr.write("⚠️ 未提供输入，以下为示例数据（示例档案，非真实客户数据）：\n")
        sys.stderr.write(json.dumps(EXAMPLE_PREMIUM_INPUT, ensure_ascii=False, indent=2) + "\n")
        params = EXAMPLE_PREMIUM_INPUT
    else:
        try:
            params = json.loads(raw)
        except Exception as e:
            print(json.dumps({"error": str(e)}, ensure_ascii=False))
            return 1
    try:
        results = calculate_all_premiums(
            params.get("age", 35),
            params.get("gender", "男"),
            params.get("coverage_amount", 500000),
            params.get("product_types"),
            params.get("payment_term"),
            params.get("coverage_year"),
            params.get("include_discontinued", False)
        )
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
