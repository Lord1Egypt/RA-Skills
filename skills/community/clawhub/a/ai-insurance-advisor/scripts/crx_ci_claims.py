""

import re

import crx_ci_scope as _scope

_CRX_CI_QUANTITY_PATTERN = re.compile(r"\d+\s*(?:种|类|款|项)")

_CRX_CI_BIND_GAP = 2

_CRX_CI_QTY_GAP = 4

def _crx_ci_category_unverified_limitation(product, no_evidence=False,
                                          structured_conflict=None):
    ""
    import plan_designer as _pd
    if not product:
        return None
    if structured_conflict:
        basis = ("产品记录中存在与重疾保障相关的结构化%s"
                 % _STRUCTURED_CI_CONFLICT_REASON.get(structured_conflict,
                                                      "存疑条目"))
    elif no_evidence:
        basis = "产品记录中缺少对重疾保障范围的肯定证据"
    else:
        if not _pd._crx_record_ci_category_state(product)["unresolved"]:
            return None
        basis = "产品记录中存在重疾保障范围待核实的表述"
    return {
        "type": "coverage_limit",
        "product_type": "重疾险",
        "product": product.get("name"),
        "requirement": "重疾保障责任",
        "reason": (basis + "，重疾保障范围待核实，"
                   "已不作对外宣称；保费在预算内仅说明预算可行，不代表保障范围已核实"),
    }

def _crx_ci_category_limitation(product):
    ""
    import plan_designer as _pd
    if not product or not _pd._crx_record_ci_category_excluded(product):
        return None
    return {
        "type": "coverage_limit",
        "product_type": "重疾险",
        "product": product.get("name"),
        "requirement": "重疾保障责任",
        "reason": ("产品记录中存在重疾类别级除外表述，重疾保障范围待核实，已不作对外宣称；"
                   "保费在预算内仅说明预算可行，不代表保障范围已核实"),
    }

_CRX_CI_SERVICE_OFFER_HEADS = ("服务", "绿通")

_CRX_CI_EVIDENCE_COVERAGE = "coverage"

_CRX_CI_EVIDENCE_SERVICE = "service"

_CRX_CI_EVIDENCE_AMBIGUOUS = "ambiguous"

_CRX_CI_HEAD_KIND_COVERAGE = "coverage"

_CRX_CI_HEAD_KIND_SERVICE = "service"

_CRX_CI_HEAD_KIND_CI = "ci"

_CRX_CI_COORDINATION_MARKS = ("以及", "并且", "同时", "及", "和", "与", "+")

def _crx_ci_evidence_segments(phrase):
    ""
    if not phrase or not isinstance(phrase, str):
        return []
    segments = []
    buf = []
    start = 0
    i = 0
    while i < len(phrase):
        mark = None
        for m in _CRX_CI_COORDINATION_MARKS:
            if phrase.startswith(m, i):
                mark = m
                break
        if mark is not None:
            if buf:
                segments.append(("".join(buf), start))
                buf = []
            start = i + len(mark)
            i += len(mark)
            continue
        buf.append(phrase[i])
        i += 1
    if buf:
        segments.append(("".join(buf), start))
    return segments

def _crx_ci_head_candidates(text):
    ""
    import plan_designer as _pd
    if not text or not isinstance(text, str):
        return []
    vocab = []
    for head in _CRX_CI_SERVICE_OFFER_HEADS:
        vocab.append((head, _CRX_CI_HEAD_KIND_SERVICE))
    for term in _pd._CRX_CI_BOUND_COVERAGE_TERMS:
        vocab.append((term, _CRX_CI_HEAD_KIND_COVERAGE))
    for noun in _pd._CRX_CI_COVERAGE_NOUNS:
        vocab.append((noun, _CRX_CI_HEAD_KIND_COVERAGE))
    for tok in _pd._CRX_CI_CATEGORY_TOKENS:
        vocab.append((tok, _CRX_CI_HEAD_KIND_CI))
    vocab.sort(key=lambda kv: (-len(kv[0]), kv[0]))
    taken = [False] * len(text)
    out = []
    for word, kind in vocab:
        idx = text.find(word)
        while idx >= 0:
            if not any(taken[idx:idx + len(word)]):
                for k in range(idx, idx + len(word)):
                    taken[k] = True
                out.append({
                    "text": word,
                    "kind": kind,
                    "start": idx,
                    "end": idx + len(word),
                })
            idx = text.find(word, idx + 1)
    out.sort(key=lambda c: c["start"])
    return out

def _crx_ci_segment_binds_ci_subject(segment, heads):
    ""
    for ci in [h for h in heads if h["kind"] == _CRX_CI_HEAD_KIND_CI]:
        for cov in [h for h in heads if h["kind"] == _CRX_CI_HEAD_KIND_COVERAGE]:
            if cov["start"] >= ci["end"] and (cov["start"] - ci["end"]) <= _CRX_CI_BIND_GAP:
                return True
    return False

def _crx_ci_segment_service_bound(segment, heads):
    ""
    service_starts = [h["start"] for h in heads
                      if h["kind"] == _CRX_CI_HEAD_KIND_SERVICE]
    if not service_starts:
        return False
    for cov in [h for h in heads if h["kind"] == _CRX_CI_HEAD_KIND_COVERAGE]:
        for s in service_starts:
            if s > cov["start"]:
                return True
    return False

def _crx_ci_segment_has_quantity_evidence(phrase, offset, heads):
    ""
    for h in heads:
        if h["kind"] != _CRX_CI_HEAD_KIND_CI:
            continue
        abs_start = offset + h["start"]
        head = phrase[max(0, abs_start - _CRX_CI_QTY_GAP):abs_start]
        if _CRX_CI_QUANTITY_PATTERN.search(head):
            return True
    return False

def _crx_ci_classify_evidence_segment(segment, phrase, offset, heads=None):
    ""
    if not segment or not isinstance(segment, str):
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, "empty")
    if heads is None:
        heads = _crx_ci_head_candidates(segment)
    if not heads:
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, "no_head")
    if _crx_ci_segment_service_bound(segment, heads):
        return (_CRX_CI_EVIDENCE_SERVICE, "service_bound")
    center = heads[-1]
    if center["kind"] == _CRX_CI_HEAD_KIND_SERVICE:
        return (_CRX_CI_EVIDENCE_SERVICE, "service:" + center["text"])
    if center["kind"] == _CRX_CI_HEAD_KIND_COVERAGE:
        if _crx_ci_segment_binds_ci_subject(segment, heads):
            return (_CRX_CI_EVIDENCE_COVERAGE, "coverage:" + center["text"])
        if _crx_ci_segment_has_quantity_evidence(phrase, offset, heads):
            return (_CRX_CI_EVIDENCE_COVERAGE, "quantity:" + center["text"])
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, "unbound:" + center["text"])
    if _crx_ci_segment_has_quantity_evidence(phrase, offset, heads):
        return (_CRX_CI_EVIDENCE_COVERAGE, "quantity:" + center["text"])
    return (_CRX_CI_EVIDENCE_AMBIGUOUS, "ci_only:" + center["text"])

def _crx_ci_classify_phrase_evidence(phrase):
    ""
    if not phrase or not isinstance(phrase, str):
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, "empty")
    ambiguous = None
    for segment, offset in _crx_ci_evidence_segments(phrase):
        kind, detail = _crx_ci_classify_evidence_segment(
            segment, phrase, offset)
        if kind == _CRX_CI_EVIDENCE_COVERAGE:
            return (_CRX_CI_EVIDENCE_COVERAGE, detail)
        if kind == _CRX_CI_EVIDENCE_AMBIGUOUS:
            ambiguous = detail
    if ambiguous is not None:
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, ambiguous)
    return (_CRX_CI_EVIDENCE_SERVICE, "service")

def _crx_ci_binding_is_service_offer(segment, pos, term_len):
    ""
    if not segment or not isinstance(segment, str):
        return False
    if pos < 0 or term_len <= 0 or pos + term_len > len(segment):
        return False
    tail = segment[pos + term_len:]
    for head in _CRX_CI_SERVICE_OFFER_HEADS:
        if tail.startswith(head):
            return True
    return False

def _crx_ci_phrase_binds_coverage_subject(phrase):
    ""
    kind, _detail = _crx_ci_classify_phrase_evidence(phrase)
    return kind == _CRX_CI_EVIDENCE_COVERAGE

def _crx_ci_phrase_has_explicit_assertion(phrase):
    ""
    import plan_designer as _pd
    if not phrase or not isinstance(phrase, str):
        return False
    kind, _detail = _crx_ci_classify_phrase_evidence(phrase)
    if kind != _CRX_CI_EVIDENCE_COVERAGE:
        return False
    for term in _pd._CRX_CI_BOUND_COVERAGE_TERMS:
        if term in phrase:
            return True
    for noun in _pd._CRX_CI_COVERAGE_NOUNS:
        if noun in phrase:
            return True
    return False

def _crx_ci_structured_identifier_binds_coverage_subject(ident):
    ""
    import plan_designer as _pd
    if not ident or not isinstance(ident, str):
        return False
    if _crx_ci_clause_binds_coverage_subject(ident):
        return True
    stripped = "".join(
        ch for ch in ident
        if not ch.isspace()
        and ch not in "\uFF1A:\uFF1B;\uFF0C,\u3002.!\uFF01?\uFF1F\u3001/|\uFF08\uFF09()\u3010\u3011[]\u300C\u300D\u300E\u300F\u201C\u201D\"'"
    )
    for tok in _pd._CRX_CI_CATEGORY_TOKENS:
        if stripped == tok:
            return True
    return False

def _crx_ci_clause_binds_coverage_subject(clause):
    ""
    if not clause or not isinstance(clause, str):
        return False
    for phrase in _scope._crx_ci_split_phrases(clause):
        if _scope._crx_ci_phrase_has_non_assertive_context(phrase):
            continue
        kind, detail = _crx_ci_classify_phrase_evidence(phrase)
        if kind != _CRX_CI_EVIDENCE_COVERAGE:
            continue
        if _crx_ci_phrase_has_explicit_assertion(phrase):
            return True
        if detail.startswith("quantity:"):
            return True
    return False

def _crx_ci_clause_is_affirmative(clause):
    ""
    import plan_designer as _pd
    if not clause or not isinstance(clause, str):
        return False
    if not any(tok in clause for tok in _pd._CRX_CI_CATEGORY_TOKENS):
        return False
    if _pd._structured_text_is_negative(clause):
        return False
    if _pd._structured_text_is_uncertain(clause):
        return False
    if _pd._has_uncertainty(clause, 0, len(clause)):
        return False
    if _pd._has_condition(clause, 0, len(clause)):
        return False
    if _pd._crx_clause_excludes_ci_category(clause):
        return False
    if _scope._crx_ci_clause_has_only_non_assertive_context(clause):
        return False
    if not _crx_ci_clause_binds_coverage_subject(clause):
        return False
    return True

def _crx_ci_structured_entries(product):
    ""
    import plan_designer as _pd
    out = []
    if not isinstance(product, dict):
        return out
    for field in _pd._STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, entry in value.items():
                if not isinstance(key, str) or not key.strip():
                    continue
                if not any(tok in key for tok in _pd._CRX_CI_CATEGORY_TOKENS):
                    continue
                out.append((key, entry, "dict"))
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, str):
                    if not any(tok in item for tok in _pd._CRX_CI_CATEGORY_TOKENS):
                        continue
                    out.append((item, item, "bare"))
                    continue
                if not isinstance(item, dict):
                    continue
                ident = _pd._structured_item_identifier(item)
                if not isinstance(ident, str) or not ident.strip():
                    continue
                if not any(tok in ident for tok in _pd._CRX_CI_CATEGORY_TOKENS):
                    continue
                out.append((ident, item, "dict"))
    return out

_STRUCTURED_CI_SUPPRESS_STATES = ("negative", "contradictory", "ambiguous",
                                  "conditioned")

_STRUCTURED_CI_CONFLICT_REASON = {
    "negative": "否定条目",
    "contradictory": "自相矛盾条目",
    "ambiguous": "无法解读的条目",
    "conditioned": "带适用条件的条目",
}

def _crx_ci_structured_coverage_state(product):
    ""
    import plan_designer as _pd
    entries = _crx_ci_structured_entries(product)
    if not entries:
        return "none"
    states = []
    for _ident, entry, kind in entries:
        if _scope._crx_ci_phrase_has_non_assertive_context(_ident):
            states.append("ambiguous")
            continue
        if not _crx_ci_structured_identifier_binds_coverage_subject(_ident):
            states.append("ambiguous")
            continue
        if kind == "bare":
            state = _pd._structured_bare_string_state(
                entry, _pd._normalize_treatment_identifier(entry))
            state = state or "ambiguous"
        else:
            state = _pd._structured_value_state(entry)
        if _pd._structured_text_is_negative(_ident):
            state = "contradictory" if state == "affirmative" else "negative"
        elif _pd._structured_text_is_uncertain(_ident):
            state = "ambiguous"
        if state == "affirmative" and _pd._structured_entry_has_condition(entry):
            state = "conditioned"
        if _pd._structured_entry_declares_unresolved(entry):
            state = "contradictory"
        states.append(state)
    for _st in _STRUCTURED_CI_SUPPRESS_STATES:
        if _st in states:
            return _st
    return "affirmative"

def _crx_ci_structured_affirmative_evidence(product):
    ""
    return _crx_ci_structured_coverage_state(product) == "affirmative"

def _crx_ci_text_affirmative_evidence(product):
    ""
    import plan_designer as _pd
    if not isinstance(product, dict):
        return False
    for text in _pd._product_coverage_text_leaves(product):
        if not isinstance(text, str) or not text.strip():
            continue
        if not any(tok in text for tok in _pd._CRX_CI_CATEGORY_TOKENS):
            continue
        for clause in _pd._split_clauses(text):
            if not _crx_ci_clause_is_affirmative(clause):
                continue
            return True
    return False

def _crx_ci_affirmative_evidence(product):
    ""
    if _crx_ci_structured_affirmative_evidence(product):
        return True
    return _crx_ci_text_affirmative_evidence(product)

def _crx_ci_claim_state(product):
    ""
    import plan_designer as _pd
    ci_state = _pd._crx_record_ci_category_state(product)
    excluded = bool(ci_state["excluded"])
    ci_unresolved = bool(ci_state["unresolved"])
    mild = _pd._crx_record_mild_state(product)
    unverified = False
    if not excluded:
        unverified = bool(mild["unverified"]) or ci_unresolved
    has_evidence = _crx_ci_affirmative_evidence(product)
    structured_ci_state = _crx_ci_structured_coverage_state(product)
    structured_suppress = structured_ci_state in _STRUCTURED_CI_SUPPRESS_STATES
    if structured_suppress:
        has_evidence = False
        unverified = True
    if not has_evidence:
        unverified = True
    limitation = _crx_ci_category_limitation(product)
    if limitation is None and unverified:
        if structured_suppress:
            limitation = _crx_ci_category_unverified_limitation(
                product, structured_conflict=structured_ci_state)
        if limitation is None:
            limitation = _pd._crx_mild_unverified_limitation(product, mild)
        if limitation is None:
            limitation = _crx_ci_category_unverified_limitation(product)
        if limitation is None and not has_evidence:
            limitation = _crx_ci_category_unverified_limitation(
                product, no_evidence=True)
    validated = bool(not excluded and not unverified and has_evidence)
    if not validated:
        unverified = True
    return {
        "excluded": excluded,
        "unverified": unverified,
        "validated": validated,
        "allowed": validated,
        "limitation": limitation,
    }

_COVERAGE_CLAIM_PATTERNS = (
    r"(\d+(?:\.\d+)?)万(?=保额|意外|医疗|重疾|身故|赔付|保障)",
    r"(\d+(?:\.\d+)?)万(?=，(?:仅需|含|含质子))",
    r"百万医疗",
)

