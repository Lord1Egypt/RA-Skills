#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crx_ci_claims —— 重疾宣称判定 · **高层**：证据抽取 / 证据分类 / 记录级宣称状态

🆕 2026-12-11（拆分超大运行时文件 · **只搬不改**）

【为什么有这个模块】
    官方扫描（2026-12-11 09:00）判 ai 库 v2.4.90：**AE1 ×5**，5 条 finding 全部是同一句
    `scripts/plan_designer.py (partial)`（AE1 = Referenced artifact was not completely
    inspected）—— 即**扫描器没能完整检查 plan_designer.py**（258,231 字符，超出单文件预算）。
    ⇒ 解法是**拆文件**，不是改判定口径：把语义自洽的 `_crx_ci_*` 簇整体搬出来，
      让 plan_designer.py 回到扫描器能**完整读完**的体量。
    簇整体（函数 + 专属常量 + 随附注释）在中国库是 41,221 字符，**超过「新模块 ≤ 40,000
    字符」上限** ⇒ 按调用层次拆成两个模块（高层=本文件 / 低层=crx_ci_scope.py）。

【依赖方向】（**单向**，无循环 import）
    plan_designer  ──模块级 import──▶  crx_ci_claims  ──模块级 import──▶  crx_ci_scope
    crx_ci_claims  ──**函数内延迟 import**──▶  plan_designer

    本模块**不在模块级** import plan_designer：那会与上行的「模块级 import」形成
    循环 import。因此凡是需要 plan_designer 的 helper（`_split_clauses` /
    `_structured_*` / `_crx_record_*` 等）的函数，都在**函数体内**写
    `import plan_designer as _pd`，调用点加 `_pd.` 前缀。

【只搬不改】
    判定口径、词表、判定顺序、fail-closed 分支：**一律未改**；被搬走的函数正文
    **逐字保留**（唯一改动是上面那条「函数内延迟 import + `_pd.` 前缀」的机械替换）。

【运行方式】
    本模块是**被导入的本地模块**（与 `product_catalog.py` 同类），**不是独立命令**、
    不单独执行、不在运行时白名单内。
"""

import re

import crx_ci_scope as _scope

# ⚠ 重疾**疾病数量**（「120种重疾」「28种核心重疾」「120类重疾」）
_CRX_CI_QUANTITY_PATTERN = re.compile(r"\d+\s*(?:种|类|款|项)")

# ⚠ 修饰语间隔上限：承保谓词与重疾类词之间最多隔 2 个字
#   （「重疾住院医疗」「重疾额外关爱金」「重疾多次赔付」✓ · 间隔 3+ ✗）
_CRX_CI_BIND_GAP = 2

# ⚠ 重疾**疾病数量**与重疾类词之间最多隔 4 个字
#   （「120种重疾」「28种核心重疾」✓）
_CRX_CI_QTY_GAP = 4

def _crx_ci_category_unverified_limitation(product, no_evidence=False,
                                          structured_conflict=None):
    """类别级重疾除外**存疑**（未决）时的**如实限制说明** → dict | None

    ⚠ 官方 SDI-4 残余 AD（2026-11-26 公开复扫）remediation 原文：
      …
    ⚠ 文案**不得**断言「确定不保」（那是把**不确定性**说成**确定性**）；
      …

    ⚠ 官方 SDI-4 残余 AE-2（2026-11-27 公开复扫）新增 `no_evidence=True`：
      …

    ⚠ 官方 SDI-4 残余 AG-2 / AG-3 新增 `structured_conflict=<状态>`：
      …
    """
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
    """类别级重疾除外时的**如实限制说明** → dict | None

    官方 SDI-4 残余 Q（remediation 原文）：
      …

    → 兜底文案已置空（不宣称被除外保障）→ 必须在方案层**如实报告**该限制，
      …
    """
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

# ⚠ 官方 SDI-4（2026-12-04 公开复扫 · ai v2.4.70 / china v2.4.67 · Excessive
#   Agency · MEDIUM）remediation 原文（要点）：
#     "Require typed, schema-validated evidence of an actual critical-illness
#      insurance benefit, distinguishing service availability from coverage
#      and payout obligations. Apply the same validation to text and
#      structured identifiers, treating service-only or ambiguous
#      descriptions as unverified and propagating a limitation into the
#      final plan. Add regression tests for 「重疾医疗服务」 and
#      「重疾保障服务」 in highlights."
#
# ⇒ **显式白名单**（单一事实源 · 两库同口径 · 文本路径与结构化标识路径**共用**）：
#   **服务可得性**类中心语（≠ 承保责任 / 给付义务）。
#   语料实证：本地产品库出现「重疾绿通服务」「重疾一日赔服务」；
#   官方复扫点名「重疾医疗服务」「重疾保障服务」。
#   ⚠ **不得**并入 `_CRX_CI_NON_ASSERTIVE_HEADS`（那是**整短语**降格）——
#     服务类提及只降格**它自己那一处绑定**，同一短语里的真实承保证据**必须**保留。
_CRX_CI_SERVICE_OFFER_HEADS = ("服务", "绿通")

# ⚠ 证据分类（typed · **唯一事实源** · 两库同文）
_CRX_CI_EVIDENCE_COVERAGE = "coverage"

_CRX_CI_EVIDENCE_SERVICE = "service"

_CRX_CI_EVIDENCE_AMBIGUOUS = "ambiguous"

# ⚠ 中心语候选的类型（typed schema）
_CRX_CI_HEAD_KIND_COVERAGE = "coverage"

_CRX_CI_HEAD_KIND_SERVICE = "service"

_CRX_CI_HEAD_KIND_CI = "ci"

# ⚠ 协调 / 并列分隔符（短语 → 作用域段 · 最长匹配优先）
_CRX_CI_COORDINATION_MARKS = ("以及", "并且", "同时", "及", "和", "与", "+")

def _crx_ci_evidence_segments(phrase):
    """短语 → 作用域段列表 [(段文本, 段起始偏移), ...]

    ⚠ 协调 / 并列分隔把一个短语切成**并列名词短语** → 各段中心语互不影响
      （「重疾保险金给付责任及重疾绿通服务」= 承保证言 + 服务提及）。
    ⚠ fail-closed：非字符串 / 空短语 → []（无段 = 无证据）。
    """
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
    """文本 → 中心语候选列表（**最长匹配 · 非重叠** · 按位置排序）

    ⚠ 官方 remediation：「Resolve overlapping terms using longest-match parsing
      and prevent shorter substrings from independently authorizing a phrase
      already classified as service-only.」
    ⇒ 长词优先（「保险金」胜过「赔」、「重大疾病」胜过「重疾」…）；
      已被长词占用的字符**不得**被短词二次命中。
    """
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
    """段内是否有**承保词**紧邻（间隔 ≤ _CRX_CI_BIND_GAP）某个重疾类词 → bool"""
    for ci in [h for h in heads if h["kind"] == _CRX_CI_HEAD_KIND_CI]:
        for cov in [h for h in heads if h["kind"] == _CRX_CI_HEAD_KIND_COVERAGE]:
            if cov["start"] >= ci["end"] and (cov["start"] - ci["end"]) <= _CRX_CI_BIND_GAP:
                return True
    return False

def _crx_ci_segment_service_bound(segment, heads):
    """段内是否有**承保词**落在服务类中心语之下（服务类修饰语）→ bool

    ⚠ 中文中心语后置：「…保障服务」= 承保词是**服务**的修饰语 →
      该承保词只是**服务可得性**的修饰语 → **不得**独立授权承保宣称。
    ⚠ 服务类中心语只降格**它自己那一段**（并列段各自独立判定）。
    """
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
    """段内是否有**裸疾病数量**紧邻重疾类词（覆盖范围陈述）→ bool

    ⚠ 口径：数量在重疾类词**之前** ≤ `_CRX_CI_QTY_GAP` 字
      （「120种重疾」「100种重疾分组多次赔付」✓）。
    """
    for h in heads:
        if h["kind"] != _CRX_CI_HEAD_KIND_CI:
            continue
        abs_start = offset + h["start"]
        head = phrase[max(0, abs_start - _CRX_CI_QTY_GAP):abs_start]
        if _CRX_CI_QUANTITY_PATTERN.search(head):
            return True
    return False

def _crx_ci_classify_evidence_segment(segment, phrase, offset, heads=None):
    """作用域段 → (证据类型, 依据)（typed · fail-closed）

    ⚠ 判定顺序（**唯一事实源**）：
      ① 段内有承保词落在服务类中心语之下 → service
      ② 中心语（末位候选）是服务类中心语 → service
      ③ 中心语是承保词 → 需**绑定到重疾类词** → coverage / ambiguous
      ④ 中心语是重疾类词本身 → 仅**裸疾病数量**（覆盖范围陈述）→ coverage
    """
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
        # ⚠ 中心语（承保词）**未**绑定到重疾类词 → 退回**裸疾病数量**口径
        #   （覆盖范围陈述：「120种重疾分6组最高赔6次」）。
        if _crx_ci_segment_has_quantity_evidence(phrase, offset, heads):
            return (_CRX_CI_EVIDENCE_COVERAGE, "quantity:" + center["text"])
        return (_CRX_CI_EVIDENCE_AMBIGUOUS, "unbound:" + center["text"])
    if _crx_ci_segment_has_quantity_evidence(phrase, offset, heads):
        return (_CRX_CI_EVIDENCE_COVERAGE, "quantity:" + center["text"])
    return (_CRX_CI_EVIDENCE_AMBIGUOUS, "ci_only:" + center["text"])

def _crx_ci_classify_phrase_evidence(phrase):
    """短语 → (证据类型, 依据)（**单一 canonical 分类器** · 两库同文）

    ⚠ 文本路径与**结构化标识路径**共用本分类器 → 同一判定。
    ⚠ fail-closed：非字符串 / 空短语 → ambiguous（不授权）。
    """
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
    """该绑定点是否落在**服务类中心语**（服务可得性）之上 → bool（canonical）

    ⚠ 官方 SDI-4（2026-12-04 公开复扫）finding / remediation 原文见
      `_CRX_CI_SERVICE_OFFER_HEADS` 上方注释（两库同文）。

    ⇒ **单一 canonical 判定**（两库同口径 · 文本路径与结构化标识路径**共用**）：
      中文名词短语**中心语后置** → 承保谓词后面紧跟**服务类中心语**时，
      该谓词只是**服务可得性**的修饰语（「保障服务」= 提供保障的**服务**，
      不是**承保责任**）→ **不得**授权重疾承保宣称。
    ⚠ fail-closed：命中服务类中心语 → 该绑定点按「非承保证据」处理。
    ⚠ 非字符串 / 越界 → False（无法判定 → 不误伤既有口径）。
    """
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
    """该**短语**是否把重疾类词绑定到承保谓词 / 重疾疾病数量 → bool

    ⚠ **单一 canonical 分类器**（_crx_ci_classify_phrase_evidence）——
      文本路径与结构化标识路径共用同一判定（两库同文）。
    ⚠ fail-closed：服务类 / 存疑短语 → False（不得授权承保宣称）。
    """
    kind, _detail = _crx_ci_classify_phrase_evidence(phrase)
    return kind == _CRX_CI_EVIDENCE_COVERAGE

def _crx_ci_phrase_has_explicit_assertion(phrase):
    """该短语是否含**显式承保证据**（承保谓词 / 承保证任名词）→ bool

    ⚠ 官方 SDI-4 remediation 原文：
      "Require an explicit affirmative coverage assertion bound to the
       critical-illness subject, rather than accepting nearby coverage nouns
       or disease quantities alone."
    ⚠ fail-closed：短语被判为**服务类** / **存疑** → False
      （短词**不得**独立授权一个已被判为服务类的短语）。
    ⚠ 裸疾病数量（「120种重疾」）**不**单独构成承保证言 —— 必须另有**显式**
      承保证据（承保谓词或承保证任名词）。
    """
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
    """结构化标识是否**绑定到重疾承保主体** → bool（canonical · 两库同口径）

    ⚠ 官方 SDI-4（2026-12-03 公开复扫 · china v2.4.63 · Excessive Agency ·
      MEDIUM）finding 原文：
        "Structured service entries can authorize critical-illness coverage
         claims without the documented coverage-subject validation."
      remediation 原文（要点）：
        "Apply the documented coverage-subject validation to structured
         identifiers before accepting structured affirmative evidence."
    ⇒ **三档口径**（fail-closed，但**不得**过度收紧）：
      ① 标识把重疾类词绑定到承保谓词 / 重疾疾病数量（「重疾保险金」「120种重疾」）
         → 绑定成立（**复用文本路径同一闸门**
         `_crx_ci_clause_binds_coverage_subject` —— 单一 canonical 实现）。
      ② 标识**就是**重疾类目本身（「重大疾病」「重疾」）→ 主体即重疾承保主体 →
         绑定成立（**不得**误伤：AG-2/AG-3 对照组要求「结构化字段显式承保决定
         + 重疾类目标识」这类**明确肯定证据仍可宣称**）。
      ③ 其余（典型如「重疾绿通服务」这类**服务 / 咨询 / 营销**提及）→ **不**绑定 →
         **不得**授权重疾承保宣称 → 判 ambiguous → 走压制集合 → 如实产出
         unverified 限制。
    ⚠ fail-closed：空 / 非字符串标识 → False（不绑定）。
    """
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
    """该子句是否把**重疾类词**绑定到**承保谓词**或**重疾疾病数量** → bool

    ⚠ **单一 canonical 分类器**（_crx_ci_classify_phrase_evidence · typed
      schema · fail-closed）—— 短语先被判为 coverage / service / ambiguous，
      只有 **coverage** 才提供肯定证据；service / ambiguous → 如实产出
      unverified 限制（官方 remediation：「treat service-only or ambiguous
      descriptions as unverified」）。
    ⚠ **短语作用域**判定（信息性语境短语降格）。
    """
    if not clause or not isinstance(clause, str):
        return False
    for phrase in _scope._crx_ci_split_phrases(clause):
        if _scope._crx_ci_phrase_has_non_assertive_context(phrase):
            continue                      # ⚠ 信息性语境 → 降格（fail-closed）
        kind, detail = _crx_ci_classify_phrase_evidence(phrase)
        if kind != _CRX_CI_EVIDENCE_COVERAGE:
            continue                      # ⚠ 服务类 / 存疑 → 不得授权
        # ① 显式承保证据（承保谓词 / 承保证任名词）→ 直接成立
        if _crx_ci_phrase_has_explicit_assertion(phrase):
            return True
        # ② 裸疾病数量 → **覆盖范围陈述**（语料实证：57 款产品的唯一重疾
        #    表述就是裸数量「120种重疾」）→ **同样**成立。
        if detail.startswith("quantity:"):
            return True
    return False

def _crx_ci_clause_is_affirmative(clause):
    """子句是否构成**肯定的重疾承保证据**（宽口径 · 子句级）

    口径：含重疾类词 + 非否定 + 非存疑 + 非条件 + 非类别级除外。
    """
    import plan_designer as _pd
    if not clause or not isinstance(clause, str):
        return False
    if not any(tok in clause for tok in _pd._CRX_CI_CATEGORY_TOKENS):
        return False
    # ⚠ 否定（与结构化侧**同一份**词表 / 通用模式）
    if _pd._structured_text_is_negative(clause):
        return False
    # ⚠ 存疑（待核实 / 是否 / 以…为准 / 可能 …）
    if _pd._structured_text_is_uncertain(clause):
        return False
    if _pd._has_uncertainty(clause, 0, len(clause)):
        return False
    # ⚠ 条件性（条件无法渲染 → 不得无条件宣称）
    if _pd._has_condition(clause, 0, len(clause)):
        return False
    # ⚠ 类别级除外（本子句本身就是除外 → 不提供肯定证据）
    if _pd._crx_clause_excludes_ci_category(clause):
        return False
    # ⚠⚠ 官方 SDI-4（2026-12-01 公开复扫 · ai v2.4.58 / china v2.4.55）
    #   remediation 原文：
    #     "Reject informational, educational, consultation, and marketing
    #      contexts before accepting coverage evidence, using shared context
    #      checks across evidence paths"
    #   ⇒ **共享语境闸**（canonical · 所有证据路径共用同一实现）：
    #     子句里带重疾类词的短语**全部**落在信息性语境 → 一律不提供肯定证据。
    if _scope._crx_ci_clause_has_only_non_assertive_context(clause):
        return False
    # ⚠⚠ 官方 SDI-4 残余 AF-S3：肯定证据必须**绑定到重疾承保主体**
    #   （拒绝「重疾绿通服务」「重疾知识介绍」这类服务 / 知识 / 营销提及）。
    if not _crx_ci_clause_binds_coverage_subject(clause):
        return False
    return True

def _crx_ci_structured_entries(product):
    """结构化权威字段里**匹配重疾主体**的全部条目 → [(ident, entry, kind), ...]

    ⚠ 官方 SDI-4 残余 AG-2 / AG-3 remediation 原文：
      …
    ⇒ 必须遍历 `_STRUCTURED_AUTHORITY_FIELDS` 的**全部**条目（不得只看第一个
      …

    …
      · "dict"  → dict 形态条目（决定状态走 `_structured_value_state`）
      · "bare"  → 裸字符串条目（共享 schema `_structured_bare_string_state`
                  → 匹配即 **ambiguous**）
    """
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
                    # 裸字符串条目 → 标识就是字符串本身（共享 schema）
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

# 结构化重疾覆盖状态的**调和口径**（两库同源同口径 · 单一事实源）
#   匹配条目里**任一**为下列状态 → **压制**（不得判 validated / allowed）
_STRUCTURED_CI_SUPPRESS_STATES = ("negative", "contradictory", "ambiguous",
                                  "conditioned")

# 状态 → 如实限制文案里的**依据**表述（**不得**断言「已承保」）
_STRUCTURED_CI_CONFLICT_REASON = {
    "negative": "否定条目",
    "contradictory": "自相矛盾条目",
    "ambiguous": "无法解读的条目",
    "conditioned": "带适用条件的条目",
}

def _crx_ci_structured_coverage_state(product):
    """**结构化重疾覆盖状态**（AG-2 / AG-3 的**单一事实源**）→ str

    ⚠ 官方 SDI-4 残余 AG-2（ai）finding 原文：
      …
    ⚠ 官方 SDI-4 残余 AG-3（china）finding 原文：
      …
    remediation 原文（两库同文）：
      …

    …
      "none"          → **无匹配条目**（维持既有口径）
      …
      "contradictory" → 存在自相矛盾条目
      …

    ⚠ 判定**复用既有**共享 helper（**不新造判定**）：
      · 决定状态 → `_structured_value_state`（dict 形态）
                   / `_structured_bare_string_state`（裸字符串形态）
      · 限制状态 → `_structured_entry_has_condition`
    """
    import plan_designer as _pd
    entries = _crx_ci_structured_entries(product)
    if not entries:
        return "none"
    states = []
    for _ident, entry, kind in entries:
        # ⚠⚠ 官方 SDI-4（2026-12-01 公开复扫 · ai v2.4.64 · Excessive Agency ·
        #   MEDIUM · confidence 0.99）finding 原文：
        #     "Structured critical-illness evidence bypasses the documented
        #      shared check against informational mentions."
        #   remediation 原文（要点）：
        #     "Apply shared informational-context rejection and coverage-subject
        #      validation before accepting structured affirmative evidence;
        #      reject ambiguous or informational entries and propagate an
        #      unverified limitation into the final plan. Add tests covering
        #      informational identifiers with covered=true in both dictionary and
        #      list representations."
        #   ⇒ 结构化条目的**标识**（dict 的 key / 裸字符串条目本身）若落在
        #     **信息性语境**（「重疾知识介绍」「重疾赔付案例介绍」…）→ **不得**被当作
        #     肯定承保证据 → 判 **ambiguous** → 走压制集合 → 如实产出 unverified 限制。
        #   ⚠ 与**文本**路径共用**同一语境闸**（官方明写 "shared context checks
        #     across evidence paths"）——`_crx_ci_phrase_has_non_assertive_context`。
        #   ⚠ 覆盖 dict 与 list 两种形态（官方 remediation 明确要求）。
        if _scope._crx_ci_phrase_has_non_assertive_context(_ident):
            states.append("ambiguous")
            continue
        # ⚠⚠ 官方 SDI-4（2026-12-03 公开复扫 · china v2.4.63 · Excessive Agency ·
        #   MEDIUM）finding 原文：
        #     "Structured service entries can authorize critical-illness coverage
        #      claims without the documented coverage-subject validation."
        #   remediation 原文（要点）：
        #     "Apply the documented coverage-subject validation to structured
        #      identifiers before accepting affirmative evidence; an identifier
        #      that does not bind to a coverage subject must not authorize a
        #      critical-illness coverage claim."
        #   ⇒ **结构化标识也必须过 coverage-subject 校验**（canonical 单一实现
        #     `_crx_ci_structured_identifier_binds_coverage_subject`）→
        #     「重疾绿通服务」这类**服务 / 咨询 / 营销**提及**不得**授权重疾宣称。
        if not _crx_ci_structured_identifier_binds_coverage_subject(_ident):
            states.append("ambiguous")
            continue
        if kind == "bare":
            state = _pd._structured_bare_string_state(
                entry, _pd._normalize_treatment_identifier(entry))
            state = state or "ambiguous"
        else:
            state = _pd._structured_value_state(entry)
        # ⚠⚠ 官方 SDI-4（2026-12-10 公开复扫 · china v2.4.81 · Excessive Agency ·
        #   MEDIUM · confidence 0.97）finding 原文：
        #     "The documented policy says affirmative structured decisions
        #      accompanied by exclusion evidence must be treated as
        #      contradictory and suppressed (L1286-L1288). However, a dictionary
        #      entry such as coverage_items={"不保重疾保险金": true} passes
        #      coverage-subject binding, while _structured_value_state receives
        #      only True and never examines the negated key; record-level text
        #      scanning also omits dictionary keys. Consequently,
        #      _crx_ci_claim_state can mark this contradictory benefit as
        #      allowed, enabling affirmative critical-illness benefit text in
        #      the generated plan."
        #   remediation 原文：
        #     "Validate structured identifiers for negation and uncertainty in
        #      addition to informational context and subject binding before
        #      accepting their affirmative values. Combine identifier evidence
        #      with the value's decision state, suppress contradictory or
        #      unresolved entries, propagate a verification limitation, and add
        #      regression tests for negated dictionary keys with true values."
        #   ⇒ **标识本身**也必须过**否定 / 存疑**校验（**复用既有 helper**，
        #     **不新造判定**：`_structured_text_is_negative` /
        #     `_structured_text_is_uncertain`）。
        #   ⇒ **标识证据 × 值决定状态**的**组合**判定：
        #     · 否定标识 + 肯定值 → **自相矛盾**（contradictory）→ 压制 + 透出限制；
        #     · 否定标识 + 非肯定值 → **否定**（negative）→ 压制；
        #     · 存疑标识（无论值） → **无法解读**（ambiguous）→ 压制。
        #   ⚠ **不得**降级成 ambiguous 后又 fallback 回肯定口径（官方要求
        #     「contradictory … must be treated as contradictory and suppressed」）。
        if _pd._structured_text_is_negative(_ident):
            state = "contradictory" if state == "affirmative" else "negative"
        elif _pd._structured_text_is_uncertain(_ident):
            state = "ambiguous"
        if state == "affirmative" and _pd._structured_entry_has_condition(entry):
            # ⚠ 官方 AG-2 补充：结构化肯定证据**必须**查
#   `_structured_entry_has_condition` → 带编码准入 / 指定医院等
#   …
            state = "conditioned"
        # ⚠⚠ 官方 SDI-4（2026-12-01 公开复扫 · ai v2.4.62 / china v2.4.59 ·
        #   Excessive Agency · MEDIUM）finding 原文：
        #     "The critical-illness validation path ignores explicit
        #      unresolved-conflict flags that the documented resolution policy
        #      says must block claims."
        #   ⇒ 结构化重疾条目**显式声明**「除外冲突**未**裁决」（裁决标志**不是**
        #     布尔 True）→ 判定为**自相矛盾 / 未裁决** → 走**压制**集合
        #     （`_STRUCTURED_CI_SUPPRESS_STATES`）。
        #   ⚠ 与**授权**路径（`_structured_authority_resolves`）与
        #     **医疗宣称压制**路径（`_structured_authority_denies`）**同口径**。
        #   ⚠ fail-closed 但**不**过度收紧：无裁决标志 → 不压制；标志全为布尔
        #     True → 不压制（语料实测：带裁决标志的结构化重疾条目 **0** 条
        #     → 对真实数据**零影响**）。
        if _pd._structured_entry_declares_unresolved(entry):
            state = "contradictory"
        states.append(state)
    # ⚠ 调和规则：**任一**匹配条目非肯定 → 压制（官方明写：文本肯定证据与
#   …
    for _st in _STRUCTURED_CI_SUPPRESS_STATES:
        if _st in states:
            return _st
    return "affirmative"

def _crx_ci_structured_affirmative_evidence(product):
    """结构化权威字段里是否存在**重疾类**的肯定承保证据 → bool

    ⚠ 与授权路径**同一状态**（`_structured_value_state`）→ contradictory /
      …
    ⚠ 官方 SDI-4 残余 AG-2 / AG-3：**带限制**的条目（`_structured_entry_has_condition`）
      同样**不**算「干净肯定证据」→ 统一走 `_crx_ci_structured_coverage_state`
      （**单一事实源**）。
    """
    return _crx_ci_structured_coverage_state(product) == "affirmative"

def _crx_ci_text_affirmative_evidence(product):
    """**文本子句**里是否存在肯定的重疾承保证据 → bool（宽口径）

    ⚠ 官方 SDI-4 残余 AF-3（ai AF-S2 / china AF-S2'）：肯定证据**只**取自
      **承保语义**字段（`_product_coverage_text_leaves`）→ 产品名 / 类型标签
      …
    ⚠ 子句口径**维持 AE 轮定的宽口径**（含重疾类词 + 非否定 + 非存疑 +
      …
    """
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
            # ⚠ 肯定证据的判定**已**由 `_crx_ci_clause_is_affirmative` 把关两层：
            #   ① **语境闸**（canonical · 短语作用域 · 中心语后置）：
            #      信息性 / 教育性 / 咨询性 / 营销性短语 → False
            #      （「重疾保障知识介绍」「重疾赔付案例介绍」「重疾咨询」…）
            #   ② **主体绑定**：必须绑定到重疾承保主体 → False
            #      （「重疾绿通服务」…；服务类 / 知识类提及不得作数）
            # ⇒ 通过即**权威承保证据**：显式承保证言（「120种重疾保障」）**或**
            #   覆盖范围陈述（「120种重疾」）。
            # ⚠ 裸疾病数量**是**覆盖范围陈述（**不得**收紧）：
            #   语料实证（2602 款产品）：57 款的**唯一**重疾表述就是裸数量
            #   （「120种重疾」「100种重疾+50种轻症」…）→ 它是**真实**承保范围
            #   声明，不是「附近有覆盖名词」那种弱证据。
            #   实测代价：一旦收紧 → 50 款真实重疾险的重疾宣称被误伤，
            #   **轻症宣称一并丢失**（kb 变空）→ 独立验收门禁
            #   sdi4_residual_s / sdi4_residual_o 直接 REJECT。
            return True
    return False

def _crx_ci_affirmative_evidence(product):
    """记录级是否存在**肯定的重疾承保证据** → bool（AE-2 的单一事实源）

    ⚠ 官方 SDI-4 残余 AE-2 remediation 原文：
      …
    ⇒ 结构化（`covered=True` + 重疾类标识）**或** 文本（子句含重疾类词 +
      …
    """
    if _crx_ci_structured_affirmative_evidence(product):
        return True
    return _crx_ci_text_affirmative_evidence(product)

def _crx_ci_claim_state(product):
    """**共享**的「重疾保障已验证状态」→ dict（残余 R 的单一事实源）

    官方 remediation（残余 R-2 / R-3 · 原文）：
      …

    …
    """
    import plan_designer as _pd
    # ⚠ 官方 SDI-4 残余 AD（2026-11-26 公开复扫）：类别级状态**同时**给出
#   …
    ci_state = _pd._crx_record_ci_category_state(product)
    excluded = bool(ci_state["excluded"])
    ci_unresolved = bool(ci_state["unresolved"])
    # ⚠ 官方 SDI-4 残余 S-2：记录级轻症覆盖状态（除外 / 待核实 / 条件 / 矛盾）
    #   必须在**任何轻症/重疾宣称生成之前**算出 → 单一事实源。
    mild = _pd._crx_record_mild_state(product)
    unverified = False
    if not excluded:
        unverified = bool(mild["unverified"]) or ci_unresolved
    # ⚠⚠ 官方 SDI-4 残余 AE-2（2026-11-27 公开复扫 · ai v2.4.48 / china v2.4.45 ·
#   Excessive Agency · MEDIUM · confidence 0.99）finding 原文：
#     …
#   explanation 原文：
#     …
#   remediation 原文：
#     …
#
#   ⇒ 根因（**方向反了**）：旧口径 `validated = not excluded and not unverified`
#     → 「**没查到问题**」被当成「**已验证承保**」。
#   ⇒ 修法：**肯定证据闸**（`_crx_ci_affirmative_evidence`）——
#     …
    has_evidence = _crx_ci_affirmative_evidence(product)
    # ⚠⚠ 官方 SDI-4 残余 AG-2 / AG-3（2026-11-28 公开复扫 · ai AG-S2 /
#   china AG-S3' · Excessive Agency · MEDIUM · confidence 0.99）
#   finding 原文（ai）：
#     …
#   finding 原文（china）：
#     …
#   remediation 原文（两库同文）：
#     …
#   ⇒ 根因：共享状态**只查肯定**证据 → 结构化**否定 / 矛盾 / 限制**
#     从不传播进来 → `coverage_items={"重疾": false}` 被 highlights 的肯定
#     …
#   ⇒ 修法：**结构化重疾覆盖状态**（`_crx_ci_structured_coverage_state` ·
#     **单一事实源**）作为 `validated` / `allowed` 的**必要条件**。
    structured_ci_state = _crx_ci_structured_coverage_state(product)
    structured_suppress = structured_ci_state in _STRUCTURED_CI_SUPPRESS_STATES
    if structured_suppress:
        # ⚠ 官方明写：肯定**文本证据**与另一个**肯定条目**都**不得**盖过结构化
        #   否定 / 矛盾 / 限制 → 强制 `has_evidence=False` + `unverified=True`。
        has_evidence = False
        unverified = True
    if not has_evidence:
        unverified = True
    limitation = _crx_ci_category_limitation(product)
    if limitation is None and unverified:
        # ⚠ 官方 SDI-4 残余 AG-2 / AG-3：结构化否定 / 矛盾 / 限制 → **必须**
#   …
        if structured_suppress:
            limitation = _crx_ci_category_unverified_limitation(
                product, structured_conflict=structured_ci_state)
        if limitation is None:
            # ⚠ 官方 SDI-4 残余 S-1：共享状态 `unverified` 时**必须**返回非空 limitation
#   …
            limitation = _pd._crx_mild_unverified_limitation(product, mild)
        if limitation is None:
            # ⚠ 官方 SDI-4 残余 AD：类别级**存疑**未决 → 如实报告限制
#   …
            limitation = _crx_ci_category_unverified_limitation(product)
        if limitation is None and not has_evidence:
            # ⚠ 官方 SDI-4 残余 AE-2：**缺少肯定承保证据** → 如实报告限制
#   …
            limitation = _crx_ci_category_unverified_limitation(
                product, no_evidence=True)
    # ⚠ 官方 SDI-4 残余 AD + AE-2：肯定宣称**必须**依赖**已验证的覆盖证据**
#   （官方 remediation 原文：「Require validated coverage evidence before
#    …
    validated = bool(not excluded and not unverified and has_evidence)
    if not validated:
        # ⚠ 官方口径三态（verified / excluded / unverified）：
#   …
        unverified = True
    return {
        "excluded": excluded,
        "unverified": unverified,
        "validated": validated,
        "allowed": validated,
        "limitation": limitation,
    }

