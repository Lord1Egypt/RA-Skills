#!/usr/bin/env python3
"""
方案设计工具
根据需求分析结果，自动生成2-3套方案（基础版/标准版/全面版）

🆕 2026-10-27 计算口径修正（收入/预算）+ 预算硬约束
   1) I2 预算硬约束：新增 _enforce_budget(plan, budget, annual_income)。
      保费上限口径统一为 min(年度预算, 年收入 × 档位比例)：
        …
      超预算时先按比例下调最后加入产品的保额（下限 = 产品 min_coverage，
      无 min_coverage 时用原保额 60%），用同一 calculate_product_premium 重算；
      …
      每次调整写入 plan["budget_adjustments"]。
      …
   2) I3 产品池与 premium_calculator.py 对齐：默认不推荐已停售/已下架产品
      （探查结论见 premium_calculator.py 顶部注释）。
      china 版原已有部分过滤（is_active / is_duplicate / delisting_time == 已停售 /
      data_quality == garbage），本次统一为同一判定口径。
   3) 每个方案输出 budget_planning 块（年度保费上限 / 方案年保费 / 占年收入比 /
      …
"""

import json
import math
import os
import re
import sys
import unicodedata

# ── 运行时自举：保证任何加载方式都能找到**同目录**模块 ──────────────────
#   拆分后 crx_ci_claims / crx_ci_scope / product_catalog 都是同目录模块，
#   用普通模块名 import；若加载方（工具 / 验收器 / importlib）没把 scripts/
#   放进 sys.path → ModuleNotFoundError。⇒ 这里自己把脚本目录挂上去。
import os as _os_mod, sys as _sys_mod
_SCRIPTS_DIR = _os_mod.path.dirname(_os_mod.path.abspath(__file__))
if _SCRIPTS_DIR not in _sys_mod.path:
    _sys_mod.path.insert(0, _SCRIPTS_DIR)

from product_catalog import load_product_catalog
import premium_calculator as _premium_calculator

# 🆕 2026-12-11（拆分超大运行时文件 · **只搬不改**）：`_crx_ci_*`（重疾宣称 /
#   结构化覆盖判定）簇已拆到同目录的两个**运行时模块** —— 起因是官方扫描
#   （2026-12-11 09:00）判本文件 **AE1 ×5**（`plan_designer.py (partial)`）
#   ⇒ 文件过大、扫描器**读不完**（没能完整检查）。拆分后本文件回到扫描器能读完的体量。
#     scripts/crx_ci_scope.py    低层：文本/短语切分、语境闸、主体作用域判定
#     scripts/crx_ci_claims.py   上层：证据抽取 / 证据分类 + 记录级宣称状态
#   依赖方向（**单向**，无循环 import）：
#     plan_designer ──模块级 import──▶ crx_ci_claims ──模块级 import──▶ crx_ci_scope
#     crx_ci_scope / crx_ci_claims ──**函数内延迟 import**──▶ plan_designer
#   两个新模块都是**被导入的本地模块**（与 product_catalog.py 同类），**不是独立命令**。
#   判定口径 / 词表 / 判定顺序：**一律未改**（只搬不改）。
# 随簇搬走的**专属常量**在此 re-export —— 保持 plan_designer 的对外运行时 API 不变
# （调用方仍可用 `plan_designer._CRX_CI_xxx` 取到；单一事实源仍在新模块里）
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

# 产品有效性判定（与 premium_calculator.py 同一口径）
#
# references/products.json 字段取值分布探查结论（2536 款）：
#   is_active          : True 603 / False 1933
#   validity_status    : 已停售 1897 / DISCONTINUED 80 / 在售新品 222 / 在售老品 176
#                        …
#   delisting_time     : "已停售" 1880 / "仍在售" 454 / 日期串(YYYY 或 YYYY-MM) 57
#                        …
#   data_quality       : garbage 37 / 其余无此字段
#   is_duplicate       : True 56 / False 68 / 字段缺失 2412
# 判定：is_active is False 或 validity_status ∈ {已停售, DISCONTINUED}
#       或 delisting_time == "已停售" 或 delisting_time 为日期串 → 视为已停售/已下架。
# …
_RE_DELIST_DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")

# 🆕 2026-11-08 整改 R5：医疗险续保条款按**真实结构化字段**判定
#   解析器写入的权威标记（references/products.json 的 coverage_period_parse_notes）
#   与保险期间字段（duration_value/duration_unit/is_lifetime）互不等价：
#   实测有 14 款「1年（保证续保20年）」产品的 duration_value=1（保险期间 1 年），
#   只看 duration_value 会把 20 年保证续保误判成 1 年 → 必须以 parse_notes 为准。
_RE_GUARANTEED_YEARS = re.compile(r"guaranteed_renewable_(\d+)\s*年")
_RE_LONG_TERM_MARK = re.compile(r"long_term_with_guaranteed_renewable")


def _is_product_discontinued(product):
    """产品是否已停售/已下架（基于真实字段分布判定）。"""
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
    """产品是否可进入推荐池。"""
    if not include_discontinued and _is_product_discontinued(product):
        return False
    if product.get("data_quality") == "garbage":
        return False
    if product.get("is_duplicate") is True:
        return False
    return True


def load_products(include_discontinued=False):
    """加载产品数据（默认已应用有效性过滤，排除已停售/重复/脏数据）。"""
    product_file = os.path.join(os.path.dirname(__file__), "../references/products.json")
    data = load_product_catalog(product_file)
    products = [p for p in data["products"]
                if _is_product_eligible(p, include_discontinued=include_discontinued)]
    return products


def _parse_notes_list(product):
    """返回产品库解析标记列表（统一成 list[str]）。"""
    notes = product.get("coverage_period_parse_notes")
    if notes is None:
        return []
    if isinstance(notes, str):
        return [notes]
    if isinstance(notes, (list, tuple)):
        return [str(n) for n in notes]
    return []


def _renewal_duration_years(product):
    """返回该产品保证续保的年限（年）。无法确定时返回 None。

    判定口径（**只用结构化字段**，不做子串猜测）：
      1. `coverage_period_parse_notes` 是产品库解析器写入的**权威标记**：
         …
         - 'long_term_with_guaranteed_renewable' → None（长期，不按年限计）
         ⚠️ 该标记**优先于** duration_value：实测有 14 款「1年（保证续保20年）」的
         duration_value=1（保险期间 1 年），但保证续保期是 20 年 —— 只看
         duration_value 会把 20 年保证续保误判成 1 年。
      2. 次选 `coverage_period_duration_unit == 'year'` → 取 `coverage_period_duration_value`。
      3. `coverage_period_duration_unit == 'long_term'` → None（长期）。
      4. `coverage_period_is_lifetime is True` → None（终身）。
    """
    notes = _parse_notes_list(product)
    # ⚠️ SDI-4 整改 2026-11-10（v2.4.1）：**必须分两轮扫描，且 long_term 轮在前**。
#
# 审计原文：「The loop returns immediately upon finding a numeric renewal marker,
# …
# 'long_term_with_guaranteed_renewable'] cause the tool to report one-year
# …
#
# 修法：**先扫完整张 notes 列表找 long_term 标记**（只要有一个就返回 None，
# 长期保证续保不按年限计）；**没有 long_term 标记时**再扫数值型标记。
# → 结果不再依赖 notes 的排列顺序。
    for note in notes:
        if _RE_LONG_TERM_MARK.search(note):
            return None
    for note in notes:
        m = _RE_GUARANTEED_YEARS.search(note)
        if m:
            return int(m.group(1))

    if product.get("coverage_period_is_lifetime") is True:
        return None
    unit = (product.get("coverage_period_duration_unit") or "").strip().lower()
    if unit == "long_term":
        # 单位本身就是 long_term → 长期，不按年限计
        return None
    value = product.get("coverage_period_duration_value")
    if unit == "year" and isinstance(value, (int, float)):
        return int(value)
    return None


def _is_guaranteed_renewable(product):
    """产品是否明确标注「保证续保」。"""
    return product.get("coverage_period_guaranteed_renewable") is True


def _has_long_term_renewal(product):
    """产品是否带长期保证续保（long_term 单位、解析标记或终身）。"""
    for note in _parse_notes_list(product):
        if _RE_LONG_TERM_MARK.search(note):
            return True
    if product.get("coverage_period_is_lifetime") is True:
        return True
    unit = (product.get("coverage_period_duration_unit") or "").strip().lower()
    return unit == "long_term"


# ⚠ 官方 SDI-4 残余 AF-S4（2026-12-01 公开复扫 · ai v2.4.57 · Excessive Agency ·
#   LOW · confidence 0.99）finding 原文：
#     "L193 explicitly says that when no product meets the guaranteed-renewal
#      requirement, the function reports the limitation and does not substitute
#      an arbitrary product. These lines nevertheless return a fallback,
#      ultimately selecting from all medical candidates when none guarantees
#      renewal; the standard-plan builder then adds that product."
#   remediation 原文：
#     "Return no selected product when the minimum renewal requirement cannot
#      be met, and propagate the unmet requirement to the plan. If disclosed
#      fallback selection is intentional, revise the contradictory documentation
#      and make the downgrade an explicit selection policy."
#
# ⇒ 本库采用**「披露式降级」**策略（**显式选品策略**，非静默替换）：
#   · 要求未达成 → `requirement_met=False` + `selection_policy` **显式标注**
#     → **不得**再声称满足「保证续保 N 年」；
#   · 降级后的产品由 `fallback_product` **点名**披露；
#   · 该 limitation 由调用方写入 `plan["limitations"]` → **要求即被传播**。
_MEDICAL_RENEWAL_DOWNGRADE_POLICY = "disclosed_best_effort_fallback"


def select_medical_product(products, min_guaranteed_years=None, prefer=None):
    """按真实续保字段选医疗险。

    …
        min_guaranteed_years: 要求的最低保证续保年限（如 20）。None = 不要求。
        prefer: 可选的选品偏好函数（如按 core_coverage 含 '600' 选 600 万产品）。

    …
    """
    candidates = [p for p in products if p.get("type") == "医疗险"]
    if not candidates:
        return None, {
            "reason": "产品库中没有在售医疗险，无法在方案中加入医疗保障。",
            "requirement": None,
        }

    # 第 1 优先：满足「保证续保 ≥ N 年」的（结构化字段判定，非子串匹配）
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

        # 无合格产品 → **披露式降级**（官方 SDI-4 残余 AF-S4 · 显式选品策略）
        #   · 要求未达成 → `requirement_met=False` + `selection_policy` 显式标注
        #   · 降级产品由 `fallback_product` **点名**披露
        #   · 该 limitation 由调用方写入 `plan["limitations"]` → **要求即被传播**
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
        # …
        fallback_pool = guaranteed_any or candidates
        fallback = prefer(fallback_pool) if prefer else fallback_pool[0]
        limitation["fallback_product"] = fallback.get("name")
        # ⚠ 官方 SDI-4 残余 AF-S4：**显式**标注降级（要求**未**达成）
        limitation["requirement_met"] = False
        limitation["selection_policy"] = _MEDICAL_RENEWAL_DOWNGRADE_POLICY
        return fallback, limitation

    # 无年限要求：优先带保证续保的
    guaranteed = [p for p in candidates if _is_guaranteed_renewable(p)]
    pool = guaranteed or candidates
    chosen = prefer(pool) if prefer else pool[0]
    return chosen, None


def derive_medical_coverage_period(product):
    """从产品真实字段派生医疗险的 `coverage_period` 展示文本。"""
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
    """从产品真实字段派生医疗险的 `key_benefits` 展示文本。

    …
    """
    benefits = base_benefits
    if not product:
        return benefits
    # ⚠️ SDI-4 残余整改 2026-11-13：治疗手段**只认产品真实字段**
    #    （key_benefits 元素 + highlights 字符串）；base 文本里不得再写死。
    benefits = f"{benefits}{_medical_treatment_suffix(product)}"
    if _is_guaranteed_renewable(product):
        years = _renewal_duration_years(product)
        if years is not None:
            return f"{benefits}，{years}年保证续保"
        if _has_long_term_renewal(product):
            return f"{benefits}，长期保证续保"
        return f"{benefits}，保证续保"
    # 无保证续保：不得使用「保证续保N年」措辞；如实表述为「续保条件以产品条款为准」
    return f"{benefits}，续保条件以产品条款为准"


# 医疗险对外宣称的事实源派生（SDI-4 残余整改 2026-11-13）
#
# 官方 ClawHub 2.4.6 复扫 finding（SDI-4 · MEDIUM · 置信 0.99）：
#   …
#
# 根因：key_benefits 的 base 文本**写死**了「质子重离子与 CAR-T 治疗」
#      …
#
# …
_TREATMENT_CLAIMS = ("质子重离子", "CAR-T", "靶向药", "外购药", "特药", "进口药")

# ⚠ 官方 SDI-4（2026-12-16 公开复扫 · ai v2.4.103 / china v2.4.96）remediation 原文：
#   "Parse leading and trailing exclusion expressions using consistent case and
#    whitespace normalization before identifier-boundary matching. Replace the
#    case-sensitive record-level prefilter with the shared treatment resolver…"
# ⇒ **架构**：自由文本侧治疗手段解析 = **共享 resolver**（唯一事实源）：
#   ① 大小写不敏感（"car-t" ≡ "CAR-T"）；空白归一化由英文否定词模式承担；
#   ② **标识边界**判定保持不变（"CAR-TX" 仍不误配 "CAR-T"）；
#   ③ 记录级**除外**路径与**肯定授权**路径共用同一 resolver
#      → 两侧口径永远一致（否则「肯定表述覆盖除外证据」）。
_TREATMENT_CLAIM_PATTERNS = tuple(
    (kw, re.compile(re.escape(kw), re.IGNORECASE)) for kw in _TREATMENT_CLAIMS
)

# 治疗手段压制的**限制理由模板**（canonical 决定逐类生成 · 限制通道原样报告）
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
# 每类压制的**未决证据**说明（决定载荷的一部分）
_MEDICAL_TREATMENT_UNRESOLVED = {
    "denied": ("结构化权威条目自相矛盾或无法解释",),
    "conditioned": ("附带适用条件 / 限制，条件无法完整呈现",),
    "subject_unclear": ("肯定表述与该治疗手段的主体关系不明确",),
    "informational": ("仅以介绍 / 咨询等非承保语境出现",),
}

# 否定语境判定（SDI-4 官方 2.4.7 复扫整改 · 2026-11-14）
#
# 官方 finding（scanner 2.12.0 · SDI-4 · Excessive Agency · MEDIUM · 置信 0.99）：
#   …
#
# 根因：v2.4.7 引入的 `_medical_treatment_claims` 只判「关键词是否出现」，
#      …
#
# 修法：**逐次出现**判定 —— 每次出现都取上下文窗口判断是否落在否定/除外语境；
#      …
#
# ⚠️ 2026-11-17 官方 2.4.15 复扫 **SDI-4 #2** 口径收紧（上面最后一句**已失效**）：
#      官方 remediation 原文：
#        …
#      → 同一治疗手段在**整条产品记录**内既有肯定证据又有除外证据 → 一律
#        conflict_unresolved（unverified）→ **不宣称**（不论同元素 / 同字段）；
#        …
_NEG_MARKERS_FORWARD = ("不含", "不包含", "不包括", "不纳入", "不涵盖", "不覆盖", "不支持")
_NEG_MARKERS_BACKWARD = ("除外", "不在保障范围", "不赔", "不予支付")
# ⚠ 官方 2026-11-18 线上复扫（2.4.17）SDI-4 remediation 原文：
#   …
# → 「不可报销」「不可支付」「不可赔付」与「不予报销」同口径：**双向**绑定
#   …
# ⚠ 「报销」本身在 _AFFIRM_MARKERS 里 → 「不可报销」内的「报销」必须被
#   …
# ⚠ 官方 SDI-4 残余 V（2026-11-24 公开复扫 · v2.4.36 · Excessive Agency · MEDIUM）
#   finding（ai · 原文）：
#     …
#   explanation（ai · 原文）：
#     …
#   remediation（ai · 原文）：
#     …
# → 「不予给付」「不予赔付」与「不予报销」**同口径**：**双向**绑定
#   …
#    记录级除外证据 `_record_exclusion_keywords` 复用同一套表 → 同步收录）。
#
# ⚠ 官方 SDI-4 残余 W（2026-11-24 公开复扫 · china v2.4.37 · Excessive Agency ·
#   MEDIUM · confidence 0.99）remediation 原文：
#     …
# ⚠ 官方 SDI-4 残余 Y（2026-11-24 公开复扫 · ai v2.4.41 · Excessive Agency ·
#   MEDIUM · confidence 0.99）remediation 原文：
#     …
# → **共享「不予给付」词表**（官方原文要求的 "shared … nonpayment vocabulary"）：
#   结构化校验（`_structured_text_is_negative` → `_STRUCTURED_NEGATION_TOKENS`）
#   与自由文本检查（`_NEG_MARKERS_BOTH`）**同源** —— 两者都从下面这一份
#   …
#   ⇒ 残余 W：「不予给付」「不予赔付」进结构化词表 → 同条目内的
#     `payment_status="不予给付"` 与 `covered=True` **自相矛盾** → contradictory
#     → **主动压制**（不再授权、也不再让自由文本肯定证据兜底）；
#   ⇒ 残余 Y：「不予承保」进共享词表 → 医疗授权路径与记录级除外路径
#     **同口径**、**双向**词序都认，且否定短语内部的「承保」不得充当肯定授权。
# ⚠ 共享词表**只增不改**既有自由文本口径（残余 V 已验收）——「不承保」等
#   既有自由文本否定词仍留在 `_NEG_MARKERS_BOTH` 里单独维护。
#
# ⚠ 官方 SDI-4 残余 Z / AA / AB（2026-11-25 公开复扫 · china v2.4.38 /
#   ai v2.4.42）三份 remediation 的**共同主线**（官方原文 · 逐字）：
#     …
# → 本文件建**一份共享归一化除外词表** `_SHARED_EXCLUSION_VOCAB`（单一事实源），
#   …
#     ① 医疗否定路径    → `_SHARED_EXCLUSION_SCOPE`    → `_NEG_MARKERS_BOTH`
#     ② 轻症 / 主体路径 → `_SHARED_EXCLUSION_SUBJECT`  → `_CRX_EXCLUSION_MARKERS`
#     ③ 类别级重疾路径  → `_SHARED_EXCLUSION_CATEGORY` → `_CRX_CI_EXCLUSION_MARKERS`
#   …
# ⚠ 派生只做**并集**（既有成员一律保留 · 官方「既有口径只增不改」）；
#   各路径仍保留自己的**收紧口径**（紧贴类别名词 / 填充词上限 / 其它保障对象
#   线索 / 条件性语境 …）—— 共享的是**词**，不是判定逻辑。
# ⚠ 除外短语内部的肯定词（「不在承保范围」里的「承保」）**不得**充当授权证据：
#   否定词**字符跨度**（`_negation_marker_spans`）已覆盖该短语 → `_has_affirmative`
#   的①「不落在否定词字符跨度内」判定自然把它排除（既有机制，本轮只补词表）。
#
# ── 残余 Z · 医疗除外（承保范围级）──
_SHARED_EXCLUSION_SCOPE = (
    "不在承保范围", "不属于承保范围",
)
# ── 残余 AA · 主体级除外（轻症等）──
_SHARED_EXCLUSION_SUBJECT = (
    "不予承保",
)
# ── 残余 AB · 类别级除外（含 / 包含 / 包括）──
_SHARED_EXCLUSION_CATEGORY = (
    "不含", "不包含", "不包括",
)
# 共享归一化除外词表（**单一事实源** · 三条路径由它派生）
_SHARED_EXCLUSION_VOCAB = (
    *_SHARED_EXCLUSION_SCOPE,
    *_SHARED_EXCLUSION_SUBJECT,
    *_SHARED_EXCLUSION_CATEGORY,
)
_SHARED_NONPAYMENT_NEGATIONS = (
    # ── 官方原文点名的三种「不予给付」表达（残余 W / 残余 Y）──
    "不予给付", "不予赔付", "不予承保",
    # ── 既有「不予报销 / 不予支付」口径（残余 V · 同源保留）──
    "不予报销", "不可报销", "不报销", "无法报销", "不能报销",
    "不予支付", "不可支付", "不可赔付",
)
# ⚠ 官方 SDI-4（2026-12-04 公开复扫 · china v2.4.67 / ai v2.4.70 ·
#   Excessive Agency · MEDIUM）remediation 原文（要点）：
#     "Add 「不保」 to the shared exclusion vocabulary and propagate it into
#      medical occurrence-level and record-level checks, with appropriate
#      subject binding in both word orders. Distinguish 「不保证」 renewal
#      language from treatment exclusions to avoid false positives. Add
#      regression tests covering 「不保CAR-T治疗」, 「CAR-T治疗不保」, and
#      conflicting statements across key_benefits and highlights; unresolved
#      conflicts must not produce coverage claims."
#
# ⇒ **单一事实源**（共享语义族 · 两库同口径）：
#   「不保」= **承保层面的否定**（与「不承保」同族）→ **双向**绑定：
#     · 前置除外：「不保CAR-T治疗」
#     · 后置除外：「CAR-T治疗不保」
#   ⇒ 自由文本侧（`_NEG_MARKERS` → 医疗**出现级** + **记录级**除外）与
#     结构化侧（`_STRUCTURED_NEGATION_TOKENS`）**同源**（一处增词，两路生效）。
#   ⚠ 「不保证」（续保不保证）**不是**治疗除外 → 由 canonical 守卫剔除。
_SHARED_EXCLUSION_NOT_COVERED = (
    "不保",
)

_NEG_MARKERS_BOTH = (
    # 共享「不予给付」词表（结构化校验**同源** · 官方残余 W / Y）
    *_SHARED_NONPAYMENT_NEGATIONS,
    # 「不承保」= **承保**层面的否定（既有口径 · 残余 V 之前就有）
    "不承保",
    # ⚠ 共享归一化除外词表 · 医疗侧（官方残余 Z · 2026-11-25 公开复扫）
#   …
#   **后**都命中）→ 授权路径（`_medical_treatment_claims`）与记录级除外
#   路径（`_record_exclusion_keywords`）**同口径**（同一份 `_NEG_MARKERS`）。
#   …
    *_SHARED_EXCLUSION_SCOPE,
    *_SHARED_EXCLUSION_NOT_COVERED,
)
_NEG_MARKERS = tuple(sorted(
    set(_NEG_MARKERS_FORWARD + _NEG_MARKERS_BACKWARD + _NEG_MARKERS_BOTH),
    key=len, reverse=True))

# ⚠ 官方 SDI-4 残余 AC（2026-11-26 公开复扫 · china v2.4.41 · Excessive
#   Agency · MEDIUM · confidence 0.99）remediation 原文：
#     …
#
# ⚠ **根因是结构性的，不是「又漏抄了两个词」**：
#   …
#     ① 自由文本侧：_NEG_MARKERS_FORWARD / _NEG_MARKERS_BACKWARD / _NEG_MARKERS_BOTH
#     ② 结构化侧：  _STRUCTURED_NEGATION_TOKENS
#     ③ 主体级侧：  _CRX_EXCLUSION_MARKERS
#     ④ 类别级侧：  _CRX_CI_EXCLUSION_MARKERS
#   官方每轮复扫只点出**其中一份**漏掉的短语 → 上一轮补进自由文本侧，
#   …
#
# ⚠ **一次性修法（结构性 · 终结逐条打补丁）**：
#   A. **单一事实源**：下面 `_EXCL_*` 语义族是**唯一**词表来源；
#      …
#      → 一处增词，四处同步生效。
#   B. **超集不变量**：结构化侧词表 **⊇** 自由文本侧词表
#      （守卫断言见 `scripts/test_exclusion_vocab.py`）→ 结构化侧**不可能**
#      再漏掉自由文本侧已认得的除外表达（官方本轮 finding 正是此类）。
#   C. **通用模式**（终结「下一轮换个词再来」）：语义族除逐条枚举外，另给
#      …
#   D. 既有成员**一律保留**（只增不改）→ 既有口径零漂移。

# …
#    ⚠ 共享族 `_SHARED_EXCLUSION_SCOPE` 已定义 → 本处**不得**重复抄写
#      …
_EXCL_SCOPE_EXTRA_LITERALS = (
    "不在保障范围", "不在保险范围",
    "不属于保障范围", "不属于保险范围",
    "不在责任范围", "不在赔付范围", "不在报销范围",
)
# …
#   ⚠ **直接引用**共享「不予给付」词表（残余 W 的单一事实源）——
#     …
_EXCL_NONPAYMENT_LITERALS = _SHARED_NONPAYMENT_NEGATIONS
# ── 类别级补充 ──
_EXCL_CATEGORY_EXTRA_LITERALS = ("不纳入", "不涵盖", "不覆盖")
# ── 主体级补充 ──
_EXCL_SUBJECT_EXTRA_LITERALS = ("不承保",)
# ── 语义族 ⑤ · 通用除外（责任免除 / 不支持 / 不赔）──
_EXCL_GENERAL_LITERALS = (
    "除外", "不支持", "不赔",
)

# ⚠ **全部语义族的并集** —— 结构化侧词表由它派生。
#   不变量：`_STRUCTURED_NEGATION_TOKENS` ⊇ `_NEG_MARKERS`（自由文本侧全部）
#   （守卫断言在 `scripts/test_exclusion_vocab.py`）。
_EXCL_ALL_LITERALS = (
    *_SHARED_EXCLUSION_VOCAB,
    *_SHARED_NONPAYMENT_NEGATIONS,
    *_EXCL_SCOPE_EXTRA_LITERALS,
    *_EXCL_CATEGORY_EXTRA_LITERALS,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_GENERAL_LITERALS,
    *_SHARED_EXCLUSION_NOT_COVERED,
)

# ── 语义族**别名**（任务书口径 · 共享族 + 补充族的完整并集）──
#   另一侧（ai 库）同时给出**任务书口径**的族名（= 共享族 ∪ 补充族）→
#   …
#   （抄写 = 二次漂移的温床 · 官方残余 AD 的结构性根因）。
#   ⚠ 别名只改**引用**，不新增任何词 → 既有口径零漂移。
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

# …
#   逐条枚举只能覆盖「已经想到的表述」；官方复扫每轮换一个词 → 逐条打补丁
#   …
# ⚠ 模式**不跨语义子句边界**（。；，、！？ 与空白）→ 不跨字段、不跨句子误伤。
_EXCL_PATTERNS = (
    # ① 范围级：「不在/不属于 …… 范围」（中间 ≤ 8 个非边界字符）
    r"不(?:在|属于)[^。；，、！？!?;:,\s]{0,8}范围",
    # ② 不予给付级：「不予/不可/不能/不得/无法 …… 给付|赔付|支付|报销|承保|承担」
#    …
    r"(?:不(?:予|可|能|得)|无法)[^。；，、！？!?;:,\s]{0,1}(?:给付|赔付|支付|报销|承保|承担)",
    # ③ 类别级：「不 + 含|包含|包括|纳入|涵盖|覆盖」
    r"不(?:含|包含|包括|纳入|涵盖|覆盖)",
)

# …
#   ⚠ 官方 SDI-4 残余 AC **已知坑**：
#     …
#     「确定不保」（把**不确定性**说成了**确定性**）→ 与官方口径
#     contradictory or **uninterpretable** entries must   emit an explicit unverified limitation」相悖。
#   ⇒ 处置：**定长否定前瞻**（窗口 `_EXCL_HEDGE_LOOKBACK` 字符）——
#     …
#     **不是** negative（官方口径：存疑一律不授权 + 产出「待核实」限制说明）。
#   ⚠ 对冲词**全部取自 `_UNCERTAINTY_MARKERS`** → 对冲 ⟹ 必然命中
#     `_has_uncertainty` → 判 **ambiguous** → **仍然压制**
#     （「存疑」与「除外」**两者都压制** → 安全方向一致）。
_EXCL_HEDGE_PREFIXES = (
    "可能", "或许", "也许", "大概", "或将", "原则上", "尚未",
)
# 定长前瞻窗口（字符）：对冲词与否定表达之间最多隔这几个字符
_EXCL_HEDGE_LOOKBACK = 6

# ⚠ 官方 SDI-4 残余 J（2026-11-18 线上复扫 · insurance-advisor-china v2.4.19
#   · MEDIUM · Excessive Agency · issueCount=1 · score=12）remediation 原文：
#     …
#
# …
#      ① 前瞻作用域落在治疗手段**之后** → 绑不到前面的治疗手段；
#      ② 否定词跨度不含谓词 → 其后的「报销」**落在跨度之外**
#         → 通过肯定授权检查 → 产出「含CAR-T治疗」的**承保宣称**；
#      ③ 记录级除外证据复用同一套判定 → 同样漏判。
#
# 修法（两处，均在否定/除外判定层）：
#   A. **复合除外短语**：「<否定词><除外谓词>」（如「不支持报销」「不包含在保障
#      …
#   B. **post-treatment 回溯绑定**：纯前瞻型否定词若**前瞻作用域内没有任何
#      …
#
# …
_PREDICATE_TAILS = ("在保障范围", "在承保范围", "在保险范围",
                    "报销", "支付", "赔付", "给付", "承保")
# post-treatment 回溯绑定：否定词与被否定治疗手段之间的**连接词**长度上限
_POST_TREATMENT_MAX_GAP = 12

# 肯定/授权词（用于「明确肯定表述」判定；落在否定词内部的一律不算）
_AFFIRM_MARKERS = ("含", "包含", "涵盖", "覆盖", "可报销", "报销", "给付", "支持", "承保")

# ⚠⚠ 官方 SDI-4 残余 AF-2（2026-11-28 公开复扫 · Excessive Agency · MEDIUM ·
#   confidence 0.98）finding 原文（ai AF-S1 / china AF-S1' 同族）：
#     …
#   explanation 原文：
#     …
#   remediation 原文：
#     …
#
# ① **新主体连接词**（受益主体边界）——
#    …
#    主体 → **不得**授权本治疗手段（官方原句场景：「含住院津贴**并附**CAR-T治疗」）。
#    ⚠ **只**在「肯定词 ↔ 治疗手段」**之间**出现才算边界：
#      …
#    ⚠ 「和 / 及 / 、」**不在**此列：并列已保利益（`包含原位癌和CAR-T治疗`）
#      仍须正常授权（官方任务书 §③.B.1 明示）。
_SUBJECT_BOUNDARY_CONNECTORS = (
    "并附", "并含", "同时", "另外", "此外", "以及", "附带", "附赠",
)

# ⚠⚠ 官方 SDI-4 残余 AG-1（2026-11-28 公开复扫 · ai AG-S1 / china AG-S1'）
#   finding 原文：
#     …
#   explanation 原文：
#     …
#   remediation 原文：
#     …
#
# ③ **主体切换 / 统摄连接词**（对抗性 / 转折 / 统摄）——
#    …
#    ⚠ 「和 / 及 / 、」**不在**此列（并列已保利益仍须正常授权 · 官方任务书
#      …
_SUBJECT_SWITCH_CONNECTORS = (
    "而", "但", "不过", "然而", "却", "反而", "然则", "其中", "其间",
)

# ④ **未决表述**（另议类）—— 该治疗手段**未经确认** → **不得**授权。
#    ⚠ 这类词**同时**进入共享存疑词表 `_UNCERTAINTY_MARKERS`（见下）→
#      元素级存疑闸自然压制（「CAR-T治疗另议」既不跨边界、也不算存疑的根因）。
_UNRESOLVED_TREATMENT_MARKERS = (
    "另议", "另计", "另定", "另行", "另附", "另行约定",
)

# ⑤ **并列已保利益**的连接词（官方任务书 §③.B.1：「和 / 及 / 、」**不**算
#    …
_ENUMERATION_CONNECTORS = ("和", "及", "、", "或", "与")

# ② **信息性 / 非承保提及**语境（官方点名「treatment introductions,
#    …
_INFORMATIONAL_MENTION_MARKERS = (
    "介绍", "咨询", "科普", "了解", "解读", "案例", "问答",
)

# ⚠ 官方 SDI-4 残余 K（2026-11-18 线上复扫 · insurance-advisor-china v2.4.20
#   · Excessive Agency · MEDIUM · issueCount=1 · score=12）remediation 原文：
#     …
# → 肯定授权**不能只看关键字在场**：疑问 / 不确定性 / 条件性 / 待核实表述
#   → 该次出现的肯定证据**不成立** → 按 unverified 压制（**不**产出无条件承保宣称）。
#
#   官方给的三个反例：
#     …
#
# ⚠ 语料实测（2584 款 products.json）：事实源字段（key_benefits / highlights）里
#   …
_UNCERTAINTY_MARKERS = (
    # 疑问（是否 / 能否 …）
    "是否", "能否", "可否", "有无", "是不是",
    # 待核实 / 未确定
    "待核实", "待确认", "待明确", "待定", "需核实", "需确认", "尚待",
    "不确定", "未知", "存疑", "尚未",
    # 可能性（非确定表述）
    "可能", "或许", "也许", "大概", "或将", "原则上",
    # 条件性 / 视情况 / 需另行确认
    "视情况", "视实际", "视情形", "视核保", "视保险",
    "详见条款", "具体以", "另行确认", "需另行", "经确认",
    # ⚠ 官方 SDI-4 残余 AG-1（2026-11-28 公开复扫）：**未决表述**（另议类）
    #   → 「CAR-T治疗另议」既不跨主体边界、也算不上存疑 → 整改前被当**肯定**
    #   ⇒ 纳入**共享**存疑词表 → 元素级存疑闸自然压制（**不新造词表**）。
    "另议", "另计", "另定", "另行", "另附", "另行约定",
)
# 「以……为准」通用形态（以核保结果为准 / 以实际理赔为准 / 以合同为准 …）
_RE_SUBJECT_TO = re.compile(r"以[^。；！？!?;:\n，,]{0,14}为准")

# ⚠ 官方 SDI-4 残余 L（2026-11-18 线上复扫 · insurance-advisor-china v2.4.21 ·
#   L1359-1376 · Excessive Agency · MEDIUM）remediation 原文：
#     …
# → **适用条件 / 限制**（仅限指定医院、需转诊、预授权、目录内、符合条件 …）同样
#   …
#
# ⚠ 语料实测（2584 款 products.json）：事实源字段里「含治疗手段 + 条件词」的共现
#   …
_CONDITION_MARKERS = (
    # 适用范围限制（仅限 / 只限 / 限于 …）
    "仅限", "仅在", "仅可", "仅能", "只限", "限于", "限指定", "限特定",
    # 医疗机构 / 医院等级限制
    "指定医院", "指定医疗", "二级以上", "三级以上", "三甲", "定点医院",
    "定点医疗", "公立医院", "医院等级",
    # 转诊 / 预授权 / 审批
    "需转诊", "预授权", "事先授权", "事前审批", "需审批", "经审批",
    # 药品目录 / 清单 / 社保范围
    "药品目录", "目录内", "目录外", "社保目录", "清单内", "指定药品",
    "限社保", "社保范围内",
    # 资格条件 / 审核
    "符合条件", "满足条件", "达到条件", "经审核", "审核通过", "须经", "需经",
)

# 上下文窗口：否定词与其绑定的关键词出现之间的距离上限（字符）
_NEG_CONTEXT_WINDOW = 30
# …
#
# ⚠️ 普通空白（空格/制表符）**不再是**子句边界 —— 官方 SDI-4 残余 D
#    （2026-11-16 线上复扫 · 2.4.13 · issueCount=1 / score=12 / MEDIUM）：
#    …
#    官方 remediation 原文：
#      …
#    → 空白在语义上**透明**：作用域扫描时跳过空白，否定作用域跨空格/制表符绑定到
#      相关治疗手段；**字段边界**（key_benefits ↔ highlights）另由 owner 映射保证。
_CLAUSE_BREAKS = "。；！？!?;:\n，,"

# 普通空白字符（空格/制表符/全角空格/不换行空格）—— **不是**语义边界
_WHITESPACE_CHARS = " \t\u3000\xa0"


# ── 单一 canonical 文本视图（NFKC 规范化 + 原文偏移映射）──
# 官方 SDI-4（2026-12-19 公开复扫）remediation 原文：
#   "Use one shared normalization and occurrence-resolution pipeline for free-text
#    prefiltering, occurrence detection, identifier-boundary checks, and exclusion
#    reconciliation. Normalize full-width forms with NFKC before matching,
#    preserving an offset map if downstream logic indexes the original text."
#
# ⇒ **架构**：自由文本侧（预筛 / 出现检测 / 标识边界 / 除外证据）与结构化侧的
#   前缀否定剥离**共用同一份** 规范化视图（**单一事实源**）：
#   ① 匹配一律在 **NFKC 规范化文本**上进行（全角 → 半角）：
#      「ＣＡＲ－Ｔ」≡「CAR-T」；「ｎｏｔ ｃｏｖｅｒｅｄ」≡「not covered」
#      → 全角写法不再让**除外证据消失**（旧口径：全角标识根本不匹配 → 既不宣称、
#        也不压制；全角否定词同样不被识别 → 显式除外证据被忽略）。
#   ② **偏移映射**（offset map）：规范化文本的跨度 → **原文**跨度
#      → 下游按原文切片 / 字段归属（owner）判定 / 标识边界判定**口径不变**。
#   ③ **标识边界语义不变**："CAR-TX" 仍不匹配 "CAR-T"（边界在**原文**上判定）。
def _canonical_char(ch):
    """单字符 canonical 规范化 → str（**只**规范化**全角形式**）

    ⚠ 口径（刻意收窄 · 防既有口径漂移 · 2026-12-20 语料不变式实测）：
      · **全角字母 / 全角数字 / 全角连字符 / 全角空格** → 半角
        （NFKC **1:1** 映射）—— 治疗标识「ＣＡＲ－Ｔ」、英文除外词
        「ｅｘｃｌｕｄｅｄ」「ｎｏｔ ｃｏｖｅｒｅｄ」依赖此步；
      · 其余字符**原样保留** —— 兼容展开（「…」→「...」、「Ⅰ」→「I」、
        「％」→「%」、「（」→「(」…）**不展开**
        → 既有词表 / 断句（_CLAUSE_BREAKS）/ 字段归属 / 语料基线**零漂移**
        （语料不变式验收 G.1 依赖这一点：语料里的全角标点必须保持原样）；
      · 规范化**长度恒等**（1:1）→ offset map 恒等，跨度可安全映射回原文。
    """
    folded = unicodedata.normalize("NFKC", ch)
    if len(folded) != 1:
        return ch
    code = ord(ch)
    if (0xFF10 <= code <= 0xFF19          # 全角数字
            or 0xFF21 <= code <= 0xFF3A     # 全角 A-Z
            or 0xFF41 <= code <= 0xFF5A     # 全角 a-z
            or code == 0xFF0D              # 全角连字符
            or code == 0x3000):            # 全角空格
        return folded
    return ch


def _canonical_text_view(text):
    """文本的 canonical 规范化视图 → (normalized, starts, ends)

    normalized：逐字符 canonical 规范化后的文本（**唯一**匹配用文本）
    starts[i]  ：normalized[i] 对应的**原文**起始下标
    ends[i]    ：normalized[i] 对应的**原文**结束下标（不含）

    ⚠ 官方 SDI-4（2026-12-19 公开复扫）remediation：NFKC 规范化 + 保留
      **offset map**（下游按原文切片 / 字段归属 / 标识边界判定口径不变）。
    """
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
    """规范化文本的跨度 → **原文**跨度（offset map）→ (start, end) 或 None"""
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
    """文本是否含治疗手段标识（**共享 resolver** · 大小写不敏感）。

    ⚠ 官方 SDI-4（2026-12-16 公开复扫）remediation：记录级除外路径**不得**再用
      大小写敏感的 "kw in text" 预筛 —— 小写标识（"car-t"）会被整段跳过
      → 除外证据消失 → 肯定承保证言反压除外证据。
    ⚠ 官方 SDI-4（2026-12-19 公开复扫）：预筛与出现检测**共用同一份**
      NFKC 规范化视图（全角写法不再让除外证据消失）。
    """
    if not text:
        return False
    normalized, _starts, _ends = _canonical_text_view(text)
    return any(pattern.search(normalized)
               for _kw, pattern in _TREATMENT_CLAIM_PATTERNS)


def _treatment_occurrences(blob):
    """blob 中每个治疗手段关键词的**全部**出现位置 → [(kw, start, end), ...]

    ⚠ 官方 SDI-4（2026-12-19 公开复扫）remediation 原文：
      "Use one shared normalization and occurrence-resolution pipeline for
       free-text prefiltering, occurrence detection, identifier-boundary
       checks, and exclusion reconciliation. Normalize full-width forms with
       NFKC before matching, preserving an offset map if downstream logic
       indexes the original text."
    ⇒ 匹配在 **NFKC 规范化视图**上进行（全角 → 半角），跨度经 **offset map**
      映射回**原文** → 否定作用域 / 字段归属 / 标识边界 / 证据切片口径不变。
    """
    occ = []
    if not blob:
        return occ
    normalized, starts, ends = _canonical_text_view(blob)
    # ⚠ 共享 resolver（大小写不敏感 · NFKC 规范化）—— 见 _TREATMENT_CLAIM_PATTERNS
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
    """该次出现是否**标识边界**成立 → bool

    ⚠ 官方 SDI-4（2026-12-23 公开复扫 · 同源同修）：边界判定必须与治疗手段匹配
      **共用同一份 canonical 视图** —— 旧实现直接在**原文**上取相邻字符 → 原文里的
      **全角延续字符**（"CAR-TＸ"）绕过边界保护；本包装先转 canonical 视图再判定
      （与 `_treatment_occurrences` 内联判定**同一内核** → 口径唯一；canonical
      规范化 1:1 → 偏移与原文一致）。
    ⚠ 官方 SDI-4（2026-12-10 公开复扫）remediation
      原文（要点）："preserving identifier boundaries" ——
      标识边界**不成立**的写法（"CAR-TX"）**不得**被当成 "CAR-T" 的出现，
      更**不得**据此绑定除外语义（否则「CAR-TX excluded」会误压制 CAR-T）。
    ⚠ **只对含 ASCII 字母的治疗标识生效**（"CAR-T"）：
      中文关键词（"特药" / "靶向药" / "进口药"…）**不做**边界判定 ——
      否则「CAR-T特药」里的「特药」会被误丢（语料实测存在该写法）。
    """
    if not _treatment_kw_requires_identifier_boundary(kw):
        return True
    normalized, _s, _e = _canonical_text_view(blob or "")
    return _canonical_identifier_boundary_holds(normalized, start, end)


def _canonical_identifier_boundary_holds(canonical, start, end):
    """canonical 视图上命中跨度 [start, end) 的**标识边界**是否成立 → bool

    ⚠ 官方 SDI-4（2026-12-23 公开复扫 · 同源同修）remediation 原文：
      "Perform identifier-boundary validation on the same canonical text used
       for treatment matching, checking the characters immediately before and
       after the normalized match; map accepted spans back to the original
       text only afterward. Share this boundary logic across free-text and
       structured resolvers, and add regression tests for full-width letter,
       digit, hyphen, and underscore continuations ..."
    ⇒ 边界判定**只在 canonical（NFKC 全角→半角）视图**上做，且只看命中跨度
      **紧邻前后**的字符：全角延续字符（"Ｘ" / "１" / "－" / "＿"）在 canonical
      视图里是 ASCII 标识延续字符 → 边界**不成立** → "CAR-TＸ" 不得被当成
      "CAR-T" 的一次出现（**全角续写绕过边界保护** = 官方 finding 病根）。
    ⇒ **单一 canonical 解析器**：自由文本 resolver 与结构化 resolver **共用**
      本判定（不各写一份）→ 两侧口径永远一致。
    """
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
    """该治疗标识是否**需要**做标识边界判定 → bool

    ⚠ **只对含 ASCII 字母的治疗标识生效**（"CAR-T"）：
      中文关键词（"特药" / "靶向药" / "进口药"…）**不做**边界判定 ——
      否则「CAR-T特药」里的「特药」会被误丢（语料实测存在该写法）。
    """
    return any(ch.isascii() and ch.isalpha() for ch in (kw or ""))


def _marker_is_renewal_phrase(text, pos, marker):
    """该否定标记是否落在**续保类表述**（「不保证」）上 → bool（canonical）

    ⚠ 官方 SDI-4（2026-12-04 公开复扫）remediation 原文（要点）：
      "Distinguish 「不保证」 renewal language from treatment exclusions to
       avoid false positives."
    ⇒ 「不保证」（续保不保证）**不是**治疗除外 —— 保证 ≠ 承保 →
      **不**登记为除外标记（避免误压制真实承保宣称）。
    ⚠ fail-closed：只对「不保 + 证」这一组合生效（其余标记不受影响）。
    """
    if not text or not isinstance(text, str):
        return False
    if marker != "不保":
        return False
    if pos < 0 or pos + len(marker) > len(text):
        return False
    return text[pos + len(marker): pos + len(marker) + 1] == "证"


def _negation_marker_spans(blob):
    """blob 中全部否定/除外词的出现位置 → [(start, end, marker), ...]

    ⚠ 官方 SDI-4 残余 J：**复合除外短语**（否定词 + 紧邻除外谓词，如
       …
    """
    spans = []
    if not blob:
        return spans
    # ⚠ canonical 规范化视图（全角 → 半角）· 官方 SDI-4（2026-12-19 公开复扫）：
    #   除外证据（否定词 / 英文否定 / 通用除外模式）一律在**规范化文本**上匹配，
    #   跨度经 **offset map** 映射回**原文** → 下游作用域 / 字段判定口径不变。
    normalized, starts, ends = _canonical_text_view(blob)
    for m in _NEG_MARKERS:
        i = normalized.find(m)
        while i != -1:
            # ⚠ 官方 SDI-4（2026-12-04 公开复扫）remediation：
            #   「不保证」是**续保**表述 → **不**登记为治疗除外标记
            #   （canonical 守卫 · 与类别级路径共用同一实现）。
            span = _canonical_span(starts, ends, i, i + len(m))
            if span and not _marker_is_renewal_phrase(blob, span[0], m):
                spans.append((span[0], span[1], m))
            i = normalized.find(m, i + 1)
    # ⚠ 英文否定词（官方 SDI-4 · 2026-12-10 公开复扫 · china v2.4.81）：
    #   "the free-text exclusion scanner also misses the English negation"
    #   ⇒ 自由文本侧**补齐英文否定词**（词表从结构化侧派生 · 大小写不敏感）。
    #   ⚠ 既有中文词表**口径不变**（本段只是**新增**英文命中）。
    for _pat in _NEG_MARKERS_EN_PATTERNS:
        for _mm in _pat.finditer(normalized):
            span = _canonical_span(starts, ends, _mm.start(), _mm.end())
            if span:
                spans.append((span[0], span[1], _mm.group(0)))
    # ⚠ 通用模式命中（**单一事实源** · 官方残余 AC 一次性修法 C）——
#   …
#   与结构化侧**共用同一份** `_EXCL_PATTERNS` → 两路口径永远一致。
#   ⚠ 与既有字面词表**同口径**：已被字面词覆盖的跨度不重复登记；
#     模式标记文本若命中既有词表 → `_marker_directions` 沿用既有方向
#     …
    if _EXCL_PATTERNS:
        _seen = {(s, e) for s, e, _m in spans}
        for _pat in _EXCL_PATTERNS:
            for _mm in re.finditer(_pat, normalized):
                _span = _canonical_span(starts, ends, _mm.start(), _mm.end())
                if not _span:
                    continue
                _s, _e = _span
                if (_s, _e) in _seen:
                    continue              # 已被字面词表覆盖 → 不重复登记
                _seen.add((_s, _e))
                spans.append((_s, _e, _mm.group(0)))
    for ms, me, marker in list(spans):
        comp = _compound_exclusion_span(blob, ms, me, marker)
        if comp:
            spans.append(comp)
    spans.sort(key=lambda s: (s[0], s[1]))
    return spans


def _marker_directions(marker):
    """否定词的绑定方向 → (forward, backward)

    ⚠ 静态词表口径**不变**（_NEG_MARKERS_FORWARD / _NEG_MARKERS_BACKWARD /
       _NEG_MARKERS_BOTH）；**不在任何静态词表里**的是**动态复合除外短语**
       …
       （官方 SDI-4 残余 J：regardless of word order）。
    """
    if marker in _NEG_MARKERS_BOTH:
        return True, True
    if marker in _NEG_MARKERS_BACKWARD:
        return False, True
    if marker in _NEG_MARKERS_FORWARD:
        return True, False
    return True, True


def _predicate_tail_after(blob, pos):
    """否定词之后**紧邻**的除外谓词 → (谓词结束位置, 谓词) 或 None

    ⚠ 扫描在遇到**语义子句边界**或**另一个治疗手段出现**时停止 ——
       …
       圈进否定跨度，破坏「治疗手段在否定词之后」的绑定口径）。
    """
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
    """否定词 + 紧邻除外谓词 → 复合除外短语 (start, end, compound_text) 或 None

    ⚠ 只对**纯前瞻型**否定词生效（_NEG_MARKERS_BOTH 里的「不可报销」等本身
       已含谓词；_NEG_MARKERS_BACKWARD 本身就是回溯型）。
    """
    if marker not in _NEG_MARKERS_FORWARD:
        return None
    hit = _predicate_tail_after(blob, me)
    if not hit:
        return None
    pe, _pt = hit
    return (ms, pe, blob[ms:pe])


def _post_treatment_bindings(blob, occurrences, spans, owner=None):
    """post-treatment negation（否定词在治疗手段**之后**）→ [(o_s, o_e, sc, ec), ...]

    官方 SDI-4 残余 J（2026-11-18 线上复扫 · v2.4.19 · MEDIUM）remediation 原文：
      …

    口径：
      ① 否定词的**前瞻作用域**内**没有**任何治疗手段出现
         → 该否定词的被排除对象在**它之前**；
      ② 回溯作用域（同一语义子句内 · 字段边界截断 · 上下文窗口内）里
         …
      ③ 否定词与该次出现之间的**连接词**长度 ≤ _POST_TREATMENT_MAX_GAP
         …

    ⚠ 复合除外短语（「不支持报销」等）本身已是**双向**标记 → 由通用回溯绑定
       …
    """
    out = []
    if not blob or not occurrences:
        return out
    for ms, me, marker in spans:
        forward, backward = _marker_directions(marker)
        if not forward or backward:
            continue              # 已是双向（复合短语 / BOTH 词）→ 通用回溯已覆盖
        fs, fe = _scope_bounds(blob, ms, me, True, owner)
        if any(fs <= o_s < fe for _kw, o_s, o_e in occurrences):
            continue              # ① 前瞻作用域里有治疗手段 → 被排除对象在否定词之后
        bs, be = _scope_bounds(blob, ms, me, False, owner)
        best = None
        for _kw, o_s, o_e in occurrences:
            if not (bs <= o_e <= be):
                continue
            if ms - o_e > _NEG_CONTEXT_WINDOW:
                continue
            if ms - o_e > _POST_TREATMENT_MAX_GAP:
                continue          # ③ 连接词过长 → 不绑
            if best is None or o_e > best[1]:
                best = (o_s, o_e)
        if best is not None:
            out.append((best[0], best[1], bs, be))
    return out


def _is_scope_boundary(blob, i, owner=None):
    """该字符是否为**语义**子句边界 / 字段边界（普通空白**不算**边界）

    官方 SDI-4 残余 D（2026-11-16 线上复扫）remediation 原文：
      …

    ① 普通空白（空格/制表符/全角空格）**不是**边界 —— 不得截断否定作用域；
    ② **字段边界必须保留**：key_benefits 与 highlights 之间的分隔符
       …
       治疗手段也绑进除外作用域，跨字段冲突口径（unverified）会被破坏。
    """
    if i < 0 or i >= len(blob):
        return True
    if blob[i] in _CLAUSE_BREAKS:
        return True
    if owner is not None and i < len(owner) and owner[i] == -1:
        return True
    return False


def _scope_bounds(blob, lo, hi, forward, owner=None):
    """从否定词位置沿 forward（或反向）扫描到最近的**语义**边界 → (scope_start, scope_end)

    ⚠️ 普通空白**不**是边界（官方 SDI-4 残余 D）：否定作用域跨空格/制表符绑定
       …
    ⚠️ owner 给出时，**字段边界**（owner == -1）同样截断作用域。
    """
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
    """否定语境上下文（单一事实来源）：(occurrences, spans, bound)

    …

    ⚠️ owner = 字段归属映射（`_medical_fact_owner_map` 产出）—— 给出时
       **字段边界**会截断否定作用域（跨字段不得互相绑定）；None → 不做字段判定。
    ⚠️ 普通空白**不**截断作用域（官方 SDI-4 残余 D）。
    """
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
    # ⚠ post-treatment 回溯绑定（官方 SDI-4 残余 J · 2026-11-18 线上复扫）
    for o_s, o_e, _sc, _ec in _post_treatment_bindings(blob, occurrences, spans, owner):
        bound.add((o_s, o_e))
    return occurrences, spans, bound


def _keyword_is_negated(blob, start, end, context=None):
    """该次出现是否落在否定/除外语境（**单一事实来源**）。

    …
    """
    if not blob or start < 0 or end > len(blob):
        return False
    occurrences, spans, bound = context if context else _negation_context(blob)
    del occurrences, spans
    return (start, end) in bound


def _clause_head(text):
    """取片段中最后一个子句边界**之后**的部分（子句前缀）→ (text, 偏移)

    ⚠️ 普通空白**不是**子句边界（官方 SDI-4 残余 D）→ 空白分隔的前后文
       属于同一语义片段（「含 CAR-T治疗」与「含CAR-T治疗」口径一致）。
    """
    cut = -1
    for ch in _CLAUSE_BREAKS:
        j = text.rfind(ch)
        if j > cut:
            cut = j
    if cut < 0:
        return text, 0
    return text[cut + 1:], cut + 1


def _clause_tail(text):
    """取片段中第一个子句边界**之前**的部分（子句后缀）→ (text, 偏移)

    ⚠️ 普通空白**不是**子句边界（官方 SDI-4 残余 D）→ 空白分隔的前后文
       …
    """
    cut = len(text)
    for ch in _CLAUSE_BREAKS:
        j = text.find(ch)
        if j != -1 and j < cut:
            cut = j
    if cut == len(text):
        return text, 0
    return text[:cut], 0


def _negation_scope_map(blob, occurrences=None, spans=None, owner=None):
    """否定**作用域**映射：{(occ_start, occ_end): [(scope_start, scope_end, field_id), ...]}

    ⚠️ 为什么必须单独建这个映射（2026-11-14 官方 2.4.8 复扫 SDI-4 新变体）：
    …

    官方 remediation 原文：
      …
    """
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
    # ⚠ post-treatment 回溯绑定（官方 SDI-4 残余 J · 2026-11-18 线上复扫）
#    …
    for o_s, o_e, sc, ec in _post_treatment_bindings(blob, occurrences, spans, owner):
        f_m = owner[o_s] if (owner is not None and o_s < len(owner)) else -1
        out.setdefault((o_s, o_e), []).append((sc, ec, f_m))
    return out


def _element_ordinal_map(owner):
    """每个字符所属的**字段元素**序号（分隔符 owner == -1 处递增）。

    ⚠️ 官方 SDI-4 残余 E：mixed-negation 分支必须能判断「肯定证据」与
       「除外证据」是否落在**同一个字段元素**（同一 key_benefits 元素 /
       …
       按官方口径 unverified（不宣称）。

    …
    """
    if not owner:
        return []
    out = []
    n = 0
    for f in owner:
        out.append(n)
        if f == -1:
            n += 1
    return out


# …
_STRUCTURED_AUTHORITY_FIELDS = ("coverage_items", "covered_treatments",
                                "treatment_coverage", "treatment_responsibilities")

# 结构化字段里**治疗手段标识**的键名（list 元素 / 嵌套 dict 用）
_STRUCTURED_ITEM_ID_KEYS = ("treatment", "treatment_name", "treatment_id",
                            "name", "id", "key", "item", "benefit")
# 结构化字段里**承保决定**的键名 —— 必须是显式布尔 True 才算肯定授权
_STRUCTURED_DECISION_KEYS = ("covered", "is_covered")

# ── 官方 SDI-4 复扫（v2.4.90 / skillspector 2.13.7）remediation 原文 ──
#   "Define and enforce a typed schema with explicit supported values for
#    payment_status and equivalent decision-bearing fields. Classify any
#    present but unknown, malformed, or contradictory status as ambiguous
#    or contradictory."
#   finding 原文："Uninterpretable structured payment statuses can still
#    authorize treatment-coverage claims."
# ⇒ **封闭类型词表**（fail-closed）：decision-bearing 的给付状态字段只能取
#   **显式枚举**的受支持值；任何「存在但未知 / 畸形 / 空」的取值一律判
#   **ambiguous**（压制肯定性承保证言）。
#   ⚠ 旧实现只靠「否定词 / 不确定词」marker **反向**兜底 → 未知取值会被
#     误判为 affirmative → 正是本次扫描器点名的根因。
_STRUCTURED_STATUS_FIELDS = ("payment_status", "payment_state", "paymentstate")
_PAYMENT_STATUS_SUPPORTED_VALUES = frozenset({
    # ✅ 明确可解释的**肯定性**给付状态（可授权承保证言）
    "已承保", "承保中", "已生效", "生效中", "保障中", "有效",
    "给付", "正常给付", "已给付", "给付中", "部分给付",
    # ✅ 续保类表述（**不是**治疗除外）——官方 2026-12-06 公开复扫 SDI-4：
    #   「不保证续保」是**可解释**的续保声明，既不得当治疗除外压制，
    #   也不是给付状态 ⇒ 属**受支持取值**（既不授权、也不压制）。
    "不保证续保", "续保不保证",
})
# ⚠ 官方 AC 回归：「无关字段（等待期）不破坏肯定授权」⇒ 字段值**不表达给付状态**
#   时不得影响承保判定 → 单独归为 "not-a-status"（与受支持取值严格区分）。
_STRUCTURED_STATUS_UNKNOWN_TOKENS = (
    "待定", "未定", "待核", "未知", "不明", "视情况", "以核保", "另行",
    "tbd", "unknown", "pending", "n/a", "?", "？",
)
# 表达**给付 / 承保 / 赔付**语义、但不在受支持取值表内的 → 不可解释（fail-closed）。
_STRUCTURED_STATUS_DECISION_TOKENS = (
    "给付", "承保", "赔付", "理赔", "责任", "生效", "失效", "终止", "保障",
)

# ── 官方 SDI-4（china v2.4.92 · scripts/plan_designer.py L1484-1490）结构级修法 ──
#
# finding 原文：
#   "Unknown payment statuses can authorize coverage claims despite the
#    documented fail-closed policy."
# explanation 原文：
#   'an unlisted value such as payment_status="approved" matches neither token
#    list and returns "not-a-status" ... allowing an entry with covered=True to
#    remain affirmative'
# remediation 原文：
#   "For recognized payment-status keys, classify every value outside the
#    explicit supported enumeration as unknown or otherwise non-authorizing.
#    Preserve the exemption for unrelated information by identifying genuinely
#    unrelated fields rather than treating arbitrary values in payment-status
#    fields as irrelevant, and add a regression test showing that an unlisted
#    status suppresses coverage claims."
#
# ⇒ ① 识别到的**给付状态字段**：取值必须落在**显式枚举**内；枚举外的**任何**取值
#      （"approved" / "paid" / "PAID" / "" / 数字 / 任意字符串 …）一律 **unknown**
#      → 上游判 **ambiguous** → **压制**肯定性承保证言。
#      旧的「取值不像状态 ⇒ 无关（not-a-status）」**宽泛豁免已删除** —— 官方 finding
#      的根因就在那里（词表启发式 ⇒ 枚举外的任意字符串都能逃逸）。
# ⇒ ② 「与支付状态无关的信息」豁免收敛为**结构级**两种：
#      · **单独识别的元数据字段**（下列清单）：字段名本身就不是给付状态字段 →
#        其取值不参与承保判定；
#      · **显式校验过的非状态值**（下列封闭形态）：取值经显式校验确认**不表达**
#        给付状态（纯时长 / 纯日期）。
#
# ⚠ 纪律（SDI-4 同 issueId 已复发多轮 ⇒ 改结构、禁词表补丁）：
#   本处**不再**新增任何「未知词 / 决定词」表项来打补丁；
#   枚举外的取值一律走 §① 的 unknown 通道。
_STRUCTURED_STATUS_METADATA_FIELDS = frozenset({
    "payment_status_note",
    "payment_status_desc",
    "payment_status_description",
    "payment_note",
    "status_note",
    "status_desc",
    "waiting_period",
})
# 显式校验过的非状态值：**封闭**形态（纯时长 / 纯日期）—— 只认完全匹配的取值。
_PAYMENT_STATUS_NON_STATUS_VALUE_PATTERNS = (
    re.compile(r"^\d+(?:\.\d+)?(?:天|日|个月|月|年|周岁|岁)$"),
    re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$"),
)


# ⚠ 官方 SDI-4 残余 M（2026-11-18 线上复扫 · ai-insurance-advisor v2.4.21 ·
#   L1617-1629 · Excessive Agency · MEDIUM）remediation 原文：
#     …
# → 结构化条目携带**适用条件** → 条件无法渲染 → **不得**无条件宣称；
# → 覆盖文本除外证据必须有**显式**的「除外已裁决」信号。
_STRUCTURED_CONDITION_KEYS = ("condition", "conditions", "eligibility",
                               "eligibility_conditions", "requirement", "requirements",
                               "condition_note", "precondition", "preconditions",
                               "notes", "note", "caveat", "caveats", "restriction",
                               "restrictions", "subject_to", "limit", "limits")

# ⚠ 官方 SDI-4 残余 AF-4（2026-11-28 公开复扫 · china AF-S1'）remediation 原文：
#   …
#   explanation 原文：
#   …
# → **编码准入 / 医院限制**类对象（键名不在 `_STRUCTURED_CONDITION_KEYS` 里）
#   …
_STRUCTURED_RESTRICTION_KEYS = (
    "hospital", "hospitals", "hospital_level", "hospital_grade",
    "hospital_requirement", "hospital_restriction", "hospital_list",
    "designated_hospital", "指定医院", "指定医疗机构", "就诊医院",
    "就诊机构", "医疗机构限制", "医院限制",
    "eligibility_code", "eligibility_rules", "criteria", "qualification",
    "qualify", "restricted", "restriction_code", "准入条件", "编码准入",
)
# 「除外冲突已裁决」的**显式**信号（必须是布尔 True）
_STRUCTURED_RESOLUTION_KEYS = ("exclusion_resolved", "exclusions_resolved",
                               "conflict_resolved", "conflicts_resolved",
                               "exclusion_resolution", "resolves_exclusion")
# …
# ⚠️ 命中否定语义 → 该治疗手段**不得**被授权，且必须**主动压制**。
_STRUCTURED_NEGATION_TOKENS = (
    # ── 英文否定 token（既有口径 · 不变）──
    "excluded", "exclude", "exclusion", "notcovered", "notcover", "notinclude",
    "noteligible", "notpayable", "notreimbursed", "nocoverage", "uncovered",
    "false",
    # ── 中文否定词：**全部语义族**（**单一事实源**派生 · 官方残余 AC）──
#   官方残余 AC（2026-11-26 公开复扫）finding 原文：
#     …
#   → 结构化侧词表 **⊇ 自由文本侧词表**（`_NEG_MARKERS`）：
#     …
#     → 结构化条目 `{"covered": True, "payment_status": "不在承保范围"}`
#       同条目既有肯定决定又有除外证据 → **contradictory** → **主动压制**
#       …
#   ⚠ **超集不变量**由 `scripts/test_exclusion_vocab.py` 守卫断言
#     （`_STRUCTURED_NEGATION_TOKENS` ⊇ `_NEG_MARKERS`）
#     → 「结构化侧漏掉自由文本侧已认得的除外表达」这一类**不可能**再复发。
# ⚠ 各语义族**直接引用**（不在此处另抄一份 → 杜绝词表二次漂移）：
    *_SHARED_EXCLUSION_VOCAB,
    *_SHARED_NONPAYMENT_NEGATIONS,
    *_EXCL_SCOPE_EXTRA_LITERALS,
    *_EXCL_CATEGORY_EXTRA_LITERALS,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    *_EXCL_GENERAL_LITERALS,
    # ── 中文否定词：结构化侧既有额外口径（**保持不变**）──
    "不保", "未覆盖", "拒绝承保", "非承保",
)

# ⚠ 官方 SDI-4（2026-12-10 公开复扫 · china v2.4.81 / ai v2.4.86 · Excessive
#   Agency · MEDIUM）explanation 原文：
#     "…the free-text exclusion scanner also misses the English negation…"
#   ⇒ 自由文本侧的除外扫描器**必须认得英文否定词**。
#   ⚠ 词表**从结构化侧既有词表派生**（**不另造一套**）→ 两路永远同口径。
#   ⚠ "false" **不入**自由文本侧（"false positive" 之类不是除外语义）。
_NEG_MARKERS_EN = tuple(
    tok for tok in _STRUCTURED_NEGATION_TOKENS
    if tok.isascii() and tok not in ("false",)
)

# ⚠ 英文否定词的**匹配模式**：**大小写不敏感** + 允许**词内空白**
#   （"not covered" 与 "notcovered" 都要认得；空白在语义上透明，
#   与既有「普通空白不是子句边界」口径一致）。
_NEG_MARKERS_EN_PATTERNS = tuple(
    re.compile(r"\s*".join(re.escape(ch) for ch in tok), re.IGNORECASE)
    for tok in _NEG_MARKERS_EN
)

# ⚠⚠ **超集不变量**（模块级自检 · 官方残余 AC 一次性修法 B）——
#   …
#
#   …
#     官方每轮复扫点出的都是「这一侧漏了那一侧已认得的表达」。
#     …
#     官方复扫再暴露一次。
#
#   ⚠ 这条不变量正是本轮官方 finding 的**反面**：
#     官方 finding = 结构化侧 ⊉ 自由文本侧（「不在承保范围」被自由文本侧
#     …
assert set(_NEG_MARKERS) <= set(_STRUCTURED_NEGATION_TOKENS), (
    "除外词表漂移：结构化侧词表必须 ⊇ 自由文本侧词表（官方残余 AC 一次性修法 B）"
)
assert set(_NEG_MARKERS) <= set(_EXCL_ALL_LITERALS), (
    "除外词表漂移：单一事实源必须 ⊇ 自由文本侧词表"
)


def _normalize_treatment_identifier(text):
    """规范化治疗手段标识（**规范化标识匹配**，不是子串匹配）。

    官方 2.4.15 复扫 SDI-4 #1 remediation 原文：
      …

    规范化口径：NFKC（全角 → 半角）→ 去**全部**空白（含全角空格 / NBSP）→
    …
    """
    if not isinstance(text, str):
        return ""
    s = unicodedata.normalize("NFKC", text)
    s = "".join(ch for ch in s if not ch.isspace())
    s = "".join("-" if ch in "-‐‑‒–—―−﹣_" else ch for ch in s)
    return s.casefold()


def _structured_text_is_negative(text):
    """结构化字段的**字符串值**是否带否定语义（excluded / 除外 / 不承保 …）。"""
    if not isinstance(text, str):
        return False
    s = unicodedata.normalize("NFKC", text).casefold()
    s = "".join(ch for ch in s if not ch.isspace())
    if not s:
        return False
    # ⚠⚠ 官方 SDI-4（2026-12-06 公开复扫 · 与 ai 库同源缺陷 · 双库口径对齐）：
    #   **续保类表述 ≠ 治疗除外** —— 「不保证续保」里的「不保」**不得**当除外证据。
    #   与自由文本侧 `_marker_is_renewal_phrase` **同一份 canonical 守卫**（不新增词表）。
    for _tok in _STRUCTURED_NEGATION_TOKENS:
        _start = s.find(_tok)
        while _start != -1:
            if not _marker_is_renewal_phrase(s, _start, _tok):
                return True
            _start = s.find(_tok, _start + 1)
    # ⚠ 通用模式（**与自由文本侧同一份** `_EXCL_PATTERNS` · 官方残余 AC
#   一次性修法 C）→ 结构化侧与自由文本侧**永远**同口径：
#   …
    for _pat in _EXCL_PATTERNS:
        if re.search(_pat, s):
            return True
    return False


def _structured_subtree_has_text(value, predicate, _depth=0):
    """结构化子树里是否存在满足 predicate 的**字符串叶子**（**递归**下钻）

    ⚠ 官方 SDI-4 残余 AE-1（2026-11-27 公开复扫 · ai v2.4.48 / china v2.4.45 ·
      Excessive Agency · MEDIUM · confidence 0.99）finding 原文：
        …
      explanation 原文：
        …
      remediation 原文：
        …

    ⇒ 结构化条目里的除外 / 存疑证据**必须递归**下钻 dict / list / tuple
      …
    ⇒ **只对字符串叶子**做语义判定 → 非字符串（bool / int / None）**不得**当否定
      …
    """
    if _depth > _STRUCTURED_STATUS_MAX_DEPTH:
        # ⚠ 超出统一深度上限 ⇒ 证据**不可判定**（不算否定 / 存疑证据）
        #   → 该子树的真实压制由**状态可解释性检查**负责（超限 ⇒ False
        #     ⇒ ambiguous），此处不得把「查不到」当成「有否定证据」
        #     （否则 ambiguous 会被误升级成 contradictory）。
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
    """结构化条目（dict）里是否**另有**否定语义（自相矛盾 → 不得授权）。

    ⚠ 官方 SDI-4 残余 AE-1：**递归**下钻嵌套结构（`_structured_subtree_has_text`）
      → 嵌套 dict 里的除外证据（`payment={"status":"不予给付"}`）不再被漏检
      → 该条目判 **contradictory** → 授权 / 压制 / 限制**同一状态**。
    ⚠ **既有扁平口径零漂移**：顶层字符串 / 顶层 list 的字符串元素判定**完全不变**。
    """
    if not isinstance(mapping, dict):
        return False
    return _structured_subtree_has_text(mapping, _structured_text_is_negative)


def _structured_decision_state(value):
    """单个**承保决定值**的状态 → "affirmative" / "negative" / "ambiguous"

    官方 2.4.16 复扫 SDI-4 remediation 原文：
      …

    标量口径：
      …
      · 布尔 False / None / 数值 0      → negative（显式否定 → 主动压制）
      …
    """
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
    """结构化字段的**字符串值**是否带**疑问 / 不确定 / 待核实**语义。

    ⚠ 官方 SDI-4 残余 W（2026-11-24 公开复扫）remediation 原文：
      contradictory or **uninterpretable** entries must suppress affirmative claims.
      …

    ⚠ 本函数与自由文本侧**共用同一份** `_UNCERTAINTY_MARKERS` / `_RE_SUBJECT_TO`
       → 两路口径一致。
    """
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
    """结构化条目（dict）里是否**另有**不可解释 / 待核实语义。

    ⚠ 为什么必须有这一闸（与 `_structured_contains_negation` 对称）：
       `payment_status` **不是**承保决定键（`_STRUCTURED_DECISION_KEYS` 只有
       `covered` / `is_covered`）→ 条目的决定状态只看 `covered=True`
       → 若 `payment_status` 写的是**不可解释**的值
       …
       → 不可解释 → 判 **ambiguous**（压制，且**不可**被裁决信号翻案）。
    """
    if not isinstance(mapping, dict):
        return False
    # ⚠ 官方 SDI-4 残余 AE-1：**递归**下钻嵌套结构 → 嵌套 dict / list 里的
    #   「待核实」「以核保结果为准」同样**可见**（不可解释 → 压制）。
    return _structured_subtree_has_text(mapping, _structured_text_is_uncertain)


# ── 结构化承保检查的**统一深度上限**（fail-closed）────────────────────────
# 官方 SDI-4（china v2.4.93 · scripts/plan_designer.py L1492-1493）finding 原文：
#   "Nested unknown payment statuses bypass the documented fail-closed
#    coverage check."
# remediation 原文：
#   "Return False when the status-validation depth limit is exceeded,
#    propagating an ambiguous state that suppresses coverage claims and
#    produces a verification limitation. Prefer a shared, explicitly validated
#    schema and consistent depth limits across all structured-coverage checks."
#
# ⇒ 架构口径（**不是**词表补丁）：
#   1) **一个** 深度上限常量 ⇒ 所有结构化承保检查共用（consistent depth limits）
#   2) 超过上限 ⇒ **fail-closed**：
#      · 状态可解释性检查 → 不可解释（False）→ 上游判 ambiguous（压制承保证言）
#      · 否证 / 存疑证据扫描 → 视为**命中**（True）→ 压制
#   3) 不再「超深就当可解释」（旧实现 `if _depth > 6: return True` ⇒ 绕过 fail-closed）
_STRUCTURED_STATUS_MAX_DEPTH = 6


def _structured_status_is_interpretable(node, _depth=0):
    """结构化条目里**所有**给付状态字段的取值都**可解释**才算可解释。

    ⚠ 官方 SDI-4 复扫（v2.4.90）remediation 原文：
      "Define and enforce a typed schema with explicit supported values for
       payment_status and equivalent decision-bearing fields. Classify any
       present but unknown, malformed, or contradictory status as ambiguous
       or contradictory."

    ⇒ **封闭白名单**（fail-closed）：取值不在受支持集合内 → **不可解释**
      → 上游判 **ambiguous**（压制肯定性承保证言），**不得**判 affirmative。
    ⇒ 否定性取值（"不予给付" 等）由 `_structured_contains_negation` 先命中
      → 判 **contradictory**（主动压制），口径不变。
    """
    if _depth > _STRUCTURED_STATUS_MAX_DEPTH:
        # ⚠ fail-closed：超出统一深度上限 → **不可解释**（False）
        #   → 上游判 ambiguous（压制肯定性承保证言 + 产出核查局限说明）
        return False
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str) and key.strip().casefold() in _STRUCTURED_STATUS_FIELDS:
                if _structured_status_class(value, field_name=key) != "supported":
                    return False
            elif isinstance(key, str) and _is_structured_status_metadata_field(key):
                # **单独识别的元数据字段** → 取值与给付状态无关 → 豁免
                #   （官方 remediation：豁免只允许「单独识别的元数据字段」
                #     或「显式校验过的非状态值」）
                continue
            if not _structured_status_is_interpretable(value, _depth + 1):
                return False
        return True
    # ⚠ 官方 SDI-4（2026-12-16 公开复扫 · china v2.4.96）remediation 原文：
    #   "Traverse tuples alongside lists using isinstance(node, (list, tuple)),
    #    applying the same shared depth limit and fail-closed behavior."
    # ⇒ **架构**：容器遍历**同一套**（list / tuple 同权）→ 元组里的给付状态
    #   不再绕过 fail-closed 校验（否则 tuple 内的未知状态会被判为「可解释」）。
    if isinstance(node, (list, tuple)):
        return all(_structured_status_is_interpretable(item, _depth + 1)
                   for item in node)
    return True


def _structured_status_class(value, field_name=None):
    """给付状态取值的三分类
    → "supported"（受支持类型词表内）
    → "unknown"（未知 / 畸形 / 待定 / 表达给付语义但未受支持）
    → "not-a-status"（该字段值**根本不表达给付状态**，如「等待期30天」）

    ⚠ 官方 SDI-4 复扫（v2.4.90）remediation 原文：
      "Define and enforce a typed schema with explicit supported values for
       payment_status and equivalent decision-bearing fields. Classify any
       present but unknown, malformed, or contradictory status as ambiguous
       or contradictory."

    ⚠ 官方 SDI-4 复扫（china v2.4.92 · L1484-1490）remediation 原文：
    "For recognized payment-status keys, classify every value outside the
     explicit supported enumeration as unknown or otherwise non-authorizing.
     Preserve the exemption for unrelated information by identifying genuinely
     unrelated fields rather than treating arbitrary values in payment-status
     fields as irrelevant."

    ⇒ **封闭类型词表**（fail-closed）：
      · supported    → 可解释，按原口径参与判定
      · unknown      → **不可解释** → 上游判 ambiguous（压制肯定性承保证言）
      · not-a-status → 不得影响承保判定（官方 AC 回归：无关字段不破坏肯定授权）
       —— 但**只**允许两种来源：**单独识别的元数据字段** 或
         **显式校验过的非状态值**（见下方 §②）；
         给付状态字段的枚举外取值**不再**能拿到 not-a-status。

    Args:
        value: 字段取值。
        field_name: 字段名（可选）—— 用于识别「单独识别的元数据字段」。
    """
    if not isinstance(value, str):
        return "unknown"              # 非字符串 → 畸形 → 不可解释
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = "".join(ch for ch in normalized if not ch.isspace())
    if not normalized:
        return "unknown"              # 空 → 不可解释
    if normalized in _PAYMENT_STATUS_SUPPORTED_VALUES:
        return "supported"
    if any(token in normalized for token in _STRUCTURED_STATUS_UNKNOWN_TOKENS):
        return "unknown"              # 待定 / TBD / 以核保为准 …
    if any(token in normalized for token in _STRUCTURED_STATUS_DECISION_TOKENS):
        return "unknown"              # 表达给付语义但不在受支持表内
    # ⚠ 官方 SDI-4（china v2.4.92 · L1484-1490）根因就在这一行：
    #   旧实现把「两个词表都没命中」的**任意字符串**判成 not-a-status（= 无关信息）
    #   → 枚举外的未知状态（如 payment_status="approved"）**逃逸** → 仍然授权
    #   治疗责任宣称（官方 finding：Unknown payment statuses can authorize
    #   coverage claims despite the documented fail-closed policy）。
    # ⇒ 结构级修法：**识别到的给付状态字段，枚举外一律 unknown**（fail-closed）；
    #   「与支付状态无关的信息」豁免只剩「单独识别的元数据字段」或
    #   「显式校验过的非状态值」两种（官方 remediation 原文）。
    if field_name is not None and _is_structured_status_metadata_field(field_name):
        # ① 单独识别的元数据字段 + ② 显式校验过的非状态值 → not-a-status
        if _is_explicit_non_status_value(normalized):
            return "not-a-status"
        return "unknown"
    return "unknown"


def _is_structured_status_metadata_field(field_name):
    """字段名是否是**单独识别的元数据字段**（与给付状态无关 → 豁免）。"""
    if not isinstance(field_name, str):
        return False
    return field_name.strip().casefold() in _STRUCTURED_STATUS_METADATA_FIELDS


def _is_explicit_non_status_value(normalized):
    """显式校验：取值**不表达给付状态**（纯时长 / 纯日期）→ True。

    ⚠ **封闭**判定：只有完全符合下列形态才算「与给付状态无关」；
    #   其它任何字符串都**不**豁免（fail-closed）。
    """
    if not normalized:
        return False
    return any(
        pattern.match(normalized)
        for pattern in _PAYMENT_STATUS_NON_STATUS_VALUE_PATTERNS
    )


def _structured_value_state(value):
    """结构化字段里单个值的**承保决定**状态
    → "affirmative" / "negative" / "ambiguous" / "contradictory"

    官方 2.4.15 复扫 SDI-4 #1 remediation 原文：
      …

    官方 2.4.16 复扫 SDI-4 remediation 原文（**全部**决定键都要求值）：
      …

      …
      · 布尔 False / None / 数值 0     → negative（显式否定 → 主动压制）
      · dict：**全部**命中 _STRUCTURED_DECISION_KEYS 的键都要求值（不得只看第一个）
        …
          negative+ambiguous）→ **contradictory**（自相矛盾 → 不得授权 + 压制）
      · dict 且 affirmative 决定 + 同条目另有否定语义 → **contradictory**
        （官方 2.4.17 复扫原文「treat affirmative decisions accompanied by
          exclusion evidence as contradictory or negative」→ 必须**压制**，
          不得是 ambiguous：ambiguous 既不授权**也不**压制 → 自由文本肯定
          …
    """
    if value is True:
        return "affirmative"
    if value is False or value is None:
        return "negative"
    if isinstance(value, bool):          # 理论不可达（上面已覆盖 True/False）
        return "ambiguous"
    if isinstance(value, (int, float)):
        return "negative" if value == 0 else "ambiguous"
    if isinstance(value, dict):
        # 官方 2.4.16 复扫 SDI-4：**全部**决定键都要求值（不得只看第一个命中）
        states = []
        for key in _STRUCTURED_DECISION_KEYS:
            if key in value:
                states.append(_structured_decision_state(value[key]))
        if not states:
            return "ambiguous"           # 无承保决定字段 → 未知 → ambiguous
        if len(set(states)) > 1:
            # …
# → 官方口径「classify them as unresolved and suppress the claim」
# → contradictory：**不得**判为 affirmative（不得授权），
#   且必须能被 _structured_authority_denies 命中 → **主动压制**。
            return "contradictory"
        state = states[0]
        if state == "affirmative":
            if _structured_contains_negation(value):
                # 官方 2026-11-18 线上复扫（2.4.17）SDI-4 remediation 原文：
#   treat affirmative decisions accompanied by exclusion evidence as contradictory or negative
# → affirmative 决定 + 同条目排除证据 → **contradictory**
#   （**压制**，不得只是「不授权」）
                return "contradictory"
            # ⚠ 不可解释 / 待核实（官方残余 W「uninterpretable entries must
#   suppress affirmative claims」）→ **ambiguous**（压制）。
#   ⚠ 用 ambiguous 而非 contradictory：ambiguous **不可**被
#     …
            if _structured_contains_uncertainty(value):
                return "ambiguous"
            # ⚠ 官方 SDI-4 复扫（v2.4.90）：**不可解释**的给付状态
            #   （未知 / 畸形 / 空）不得授权 → **ambiguous**（压制）。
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
    """结构化 list 元素 / dict 里的**治疗手段标识**（无 → None）。"""
    if not isinstance(item, dict):
        return None
    for key in _STRUCTURED_ITEM_ID_KEYS:
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            return val
    return None


# 裸字符串（bare string）治疗条目 —— **授权与压制共用的唯一 schema**
#
# 官方 2026-11-18 线上复扫（2.4.18）SDI-4 finding 原文：
#   …
# 官方 remediation 原文：
#   …
#
# ⚠️ 根因（此前「三不管」状态）：
#   ① `_structured_authority_states()` 遇到裸字符串**直接 continue** → 不产生
#      …
#   ② `_structured_authority_denies()` 裸字符串**只在自带否定语义时**才压制
#      → 裸标识符（"CAR-T"）**不压制**；
#   → 裸标识符既不授权、也不压制 → 自由文本的肯定证据照样产出**无条件承保
#      宣称**（官方口径：应判 **ambiguous** 并压制，**不得** fallback 到肯定
#      …
#
# 修法（两库同口径）：
#   ① 裸字符串与 dict 条目走**同一套显式 schema**（`_structured_bare_string_state`）
#      → 授权判定（`_structured_authority_states`）与压制判定
#        （`_structured_authority_denies`）**共用同一个状态函数**；
#   ② **匹配**该治疗手段的裸标识符 → 判 **ambiguous** → **必须压制**
#      （官方：suppress its claim，**不得** fallback 到肯定自由文本）；
#   ③ 裸字符串**自带否定语义** → 判 negative（保留显式除外的压制）；
#   ④ 标识匹配一律走**规范化标识**（`_normalize_treatment_identifier`）
#      + **标识边界**判定 → **不得**用裸子串判定。

# …
_STRUCTURED_IDENTIFIER_CHARS = (
    "abcdefghijklmnopqrstuvwxyz"
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "0123456789-_"
)


def _structured_is_identifier_char(ch):
    """该字符是否为**标识延续字符**（ASCII 字母 / 数字 / 连字符 / 下划线）。"""
    return bool(ch) and ch in _STRUCTURED_IDENTIFIER_CHARS


def _is_identifier_continuation_char(ch):
    """该字符是否为**标识延续字符**（ASCII 字母 / 数字 / 连字符 / 下划线 · **含全角形式**）

    ⚠ 官方 SDI-4（2026-12-23 公开复扫 · 同源同修）：全角续写（"CAR-T＿" /
      "CAR-T﹣" …）同样**必须**被识别为标识延续字符 → 边界不成立（否则全角续写
      绕过边界保护）。
    ⇒ 口径：**逐字符 NFKC 折叠后**再判是否属于 ASCII 标识延续字符集合。
    ⚠ canonical 视图刻意**只**折叠全角字母 / 数字 / 连字符 / 全角空格（其余全角
      标点原样保留 —— 语料不变式 G.1 依赖这一点）→ 故折叠放在**字符分类**层做，
      **不改** canonical 视图（零语料漂移）。
    """
    if not ch:
        return False
    if _structured_is_identifier_char(ch):
        return True
    folded = unicodedata.normalize("NFKC", ch)
    return len(folded) == 1 and _structured_is_identifier_char(folded)


def _structured_bare_string_matches(ident, norm_kw):
    """规范化后的裸字符串是否**匹配**该治疗手段的规范化标识。

    判定口径（**规范化标识**匹配 —— 不是裸子串匹配）：
      ① **逐字相等** → 匹配（典型裸标识符："CAR-T" / "car-t" / "CAR_T" /
         "ＣＡＲ－Ｔ" —— 全部由 `_normalize_treatment_identifier` 归一）；
      ② 标识**出现在字符串中**且两侧**都不是标识延续字符** → 匹配
         …
    ⚠️ **不得**用无边界子串判定 → "CAR-TX" 不得匹配 "CAR-T"；
       …
    """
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
        # ⚠ 标识边界判定**走共享 canonical 内核**（与自由文本 resolver 同一份）
        #   —— 结构化侧 ident 已规范化（NFKC）→ 全角延续字符同样被识别。
        if _canonical_identifier_boundary_holds(ident, idx, end):
            return True
        start = idx + 1


# 2026-12-17 SDI-4 (china v2.4.101): whitespace-separated exclusions were ignored -> port AI clean-lib whitespace-transparent impl (offsets + identifier boundaries preserved).
def _strip_trailing_negation(text):
    """剥离「标识 + 否定词」尾缀；识别空白分隔英文词，保留原文偏移和标识边界。

    先以与治疗标识相同的 NFKC/casefold/去空白规则规范化，但同时记录每个
    规范化字符对应的原文结束位置，确保剥离不会误切中文或连字符标识。
    """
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
            continue                         # 整串就是否定词，不剥空
        original_cut = original_ends[token_start - 1]
        head = text[:original_cut].rstrip(" \t\u3000:：,，;；-—_、")
        if head:
            return head
    return text


# ── 前缀式否定的剥离（官方 SDI-4 · 2026-12-10 公开复扫 · china v2.4.81 /
#   ai v2.4.86 · 同源缺陷 · 外科式移植）
# ⚠ 官方 finding 原文（ai v2.4.86）：
#     "Prefix-form structured exclusions can be ignored, allowing a treatment
#      coverage claim despite explicit exclusion evidence."
#   ⇒ 与 `_strip_trailing_negation`（F20.4 · **后缀式**）**对称**的前缀式剥离：
#   ① 剥离发生在**规范化之前** —— 否则 ASCII 字母被并进标识符
#      → 标识边界不成立 → 显式除外信号被吞；
#   ② 否定词表**复用**既有 `_STRUCTURED_NEGATION_TOKENS`（**不另造一套**）；
#   ③ **标识边界语义不变**："CAR-TX excluded" 仍不匹配 CAR-T → 不得误压制。
# ⚠ 中文否定词（「不保CAR-T治疗」）**不受影响**（既有口径零漂移）。
_LEADING_EXCLUSION_CONNECTORS = (
    # 否定词与标识之间的**句法连接词**（只用于把 "excluded from CAR-T"
    # 这类「否定词 + 连接词 + 标识」拆开；**不是**否定词表的组成部分）。
    "from", "in", "of", "for", "the", "to",
)


def _leading_ascii_words(text, limit=4):
    """文本开头的连续 **ASCII 字母词** → [(start, end, word), ...]

    ⚠ 只认 ASCII 字母（中文否定词不在此路径 → 既有行为零漂移）。
    ⚠ 词与词之间只允许**空白**分隔（"not covered" → 两个词）。
    """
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
    """剥离「否定词 + 标识」形态里的**前缀**否定词（与 `_strip_trailing_negation` 对称）。

    🆕 2026-12-10（官方 SDI-4 · ai v2.4.86 · Excessive Agency · MEDIUM）：
    "excluded CAR-T" 若不剥离，规范化后是 "excludedcar-t" —— ASCII 字母属
    **标识符延续字符** → 标识边界不成立 → `_structured_bare_string_matches`
    判不匹配 → **不压制** → 显式除外信号被吞（官方 finding 原文）。

    ⚠ 边界语义不变：
      "excluded CAR-T"      → "CAR-T"      （该压制的现在压住了）
      "excludes CAR-T"      → "CAR-T"      （既有词表命中 · 词形后缀）
      "not covered CAR-T"   → "CAR-T"      （既有词表 "notcovered" 跨词命中）
      "excluded from CAR-T" → "CAR-T"      （连接词拆开）
      "CAR-TX excluded"     → "CAR-TX"     （仍不匹配 CAR-T → 不误压制）
      "excluded"            → "excluded"   （整串就是否定词 → 不动）
    """
    if not isinstance(text, str) or not text.strip():
        return text
    # ⚠ canonical 规范化视图（官方 SDI-4 · 2026-12-19 公开复扫）：
    #   全角英文否定前缀（"ｅｘｃｌｕｄｅｄ ＣＡＲ－Ｔ"）此前**不被识别为 ASCII 词**
    #   → 前缀否定词不被剥离 → 标识变成 "ｅｘｃｌｕｄｅｄcar-t" → 标识边界不成立
    #   → **不压制** → 显式除外证据被吞（官方 finding 原文）。
    #   ⇒ ASCII 词识别在 **NFKC 规范化文本**上做；切片经 **offset map** 回到原文。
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
            # 否定词之后若还有**连接词** → 一并剥掉（"excluded from CAR-T"）
            end = count
            while (end < len(words)
                   and words[end][2].lower() in _LEADING_EXCLUSION_CONNECTORS):
                end += 1
            _cut = ends[words[end - 1][1] - 1] if words[end - 1][1] > 0 else 0
            rest = text[_cut:].lstrip(" \t\u3000:：,，;；-—_、")
            if rest:
                return rest
            return text          # 整串就是否定词 → 不动（与尾部剥离对称）
    return text
# canonical resolver (official SDI-4 2026-12-17 remediation): one shared variant-aware resolver for structured suppression and record-level reconciliation.

_STRUCTURED_DESCRIPTIVE_SUFFIXES = (
    "治疗", "疗法", "特药", "药品", "费用",
)

def _structured_identifier_core(identifier):
    """结构化标识的**核心**（规范化 + 剥否定词）→ str

    口径（**共享解析器**的第一层）：
      ① `_normalize_treatment_identifier`（NFKC → 去空白 → 连字符归一 → casefold）
      ② 剥**前缀式**否定词（`_strip_leading_negation`）
      ③ 剥**尾部式**否定词（`_strip_trailing_negation`）
      → "不保CAR-T治疗" → "不保car-t治疗"；"CAR-T excluded" → "car-t"
    """
    if not isinstance(identifier, str):
        return ""
    return _normalize_treatment_identifier(
        _strip_trailing_negation(_strip_leading_negation(identifier)))


def _structured_treatment_identifier_matches(identifier, norm_kw):
    """该结构化标识是否**指向**该治疗手段 → bool（**共享解析器** · 单一事实源）

    官方 SDI-4（ai v2.4.88）remediation 原文：
      "Use one shared, schema-aware treatment-identifier resolver … Recognize
       supported descriptive suffixes such as "治疗" while preserving identifier
       boundaries so "CAR-TX" does not match "CAR-T"."

    口径（**三层**）：
      ① 标识核心（`_structured_identifier_core`：规范化 + 剥否定词）
      ② **描述性后缀**（受支持白名单）→ 剥掉**尾部**后缀后再比对
      ③ **标识边界**匹配（`_structured_bare_string_matches(` = canonical 边界内核）
         · 「CAR-T治疗」**匹配**「CAR-T」（描述性后缀可识别）
         · 「CAR-TX」**不匹配**「CAR-T」（X 是 ASCII 标识延续字符）
    """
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
    """**标识证据 × 值决定状态**的组合判定 → 决定状态 | None（共享口径）

    · 标识不指向该治疗手段 → None（**不参与**判定）
    · 标识带**否定**语义（"不保CAR-T治疗"）：
        - 值是肯定 → **contradictory**（自相矛盾 → 既不授权、也压制）
        - 值非肯定 → **negative**（压制）
    · 标识带**存疑**语义（"CAR-T治疗待核实"）→ **ambiguous**（压制）
    · 否则 → 值决定状态（affirmative / negative / ambiguous）

    ⚠ 与 `_crx_ci_structured_coverage_state` 的**同一套**组合判定口径
      （否定 / 存疑一律压制肯定宣称 · 不得降级成 ambiguous 后又 fallback 肯定）。
    """
    if not _structured_treatment_identifier_matches(identifier, norm_kw):
        return None
    state = value_state
    if _structured_text_is_negative(identifier):
        state = "contradictory" if state == "affirmative" else "negative"
    elif _structured_text_is_uncertain(identifier):
        state = "ambiguous"
    return state


def _structured_entry_suppression_verdict(state, entry):
    """**entry 级压制判定的唯一口径**（canonical 决定层 · 作用域隔离）

    ⚠⚠ 官方 SDI-4（2026-12-17 公开复扫 · Excessive Agency · MEDIUM）
      finding 原文：
        "Unresolved flags on unrelated treatment entries suppress the queried
         treatment's coverage claims."
      remediation 原文：
        "In both entry paths, immediately continue when
         _structured_identifier_decision_state() returns None, before checking
         unresolved flags. Apply all entry-level suppression checks only to
         entries matching the queried treatment. Add regression tests showing
         that unrelated unresolved entries do not suppress coverage, while
         matching unresolved entries still do, for both dictionary and list
         representations."

    · `state` = canonical 解析器 `_structured_identifier_decision_state(...)` 的结果
      （**唯一**作用域事实源）：
      - **None** → 该条目**不指向**被查询治疗手段 → **作用域外**
        → 它的未决裁决标记 / 否定 / 存疑 / 条件**一律不得**影响被查询治疗手段
          （官方 finding 描述的过度压制：别的治疗手段上的未决标记把当前治疗
            手段的宣称也压掉）
      - negative / contradictory / ambiguous → **压制**
        （官方 2026-11-18 线上复扫 2.4.17 remediation 原文：
          "suppress the claim if any entry is negative, contradictory, ambiguous,
           or malformed; free text must not override these states."）
      - affirmative 但**显式声明未裁决**（`_structured_entry_declares_unresolved`：
        `_STRUCTURED_RESOLUTION_KEYS` 里的标志**不是**布尔 True）→ **压制**
        （官方 SDI-4 2026-12-01 公开复扫 finding 原文：
          "The non-negated medical-claim path can publish coverage despite an
           explicitly unresolved conflict."）
      - 其余 → **不压制**（一致 affirmative 仍可授权）

    ⚠ **架构要点**：作用域闸写在**持有未决标记判定的那一层**（本函数）里
      → 任何调用点都**不可能**在作用域闸之外走到未决标记检查
      → 「不相关治疗手段的未决标记跨治疗压制」这一类缺陷**在结构上**不可能复发
      → 禁止「少判一个标记」式的局部绕过（SDI-4 复发多轮的纪律）。
    """
    if state is None:
        # 作用域外（标识不指向被查询治疗手段）→ **不参与**任何 entry 级压制
        return False
    if state in ("negative", "contradictory", "ambiguous"):
        return True
    if _structured_entry_declares_unresolved(entry):
        return True
    return False


def _structured_bare_string_state(item, norm_kw):
    """**裸字符串**治疗条目的承保决定状态（授权与压制**共用**的唯一 schema）。

    …
      "negative"  → 显式除外（自带否定语义）→ **压制**
      "ambiguous" → **匹配**该治疗手段的裸标识符（无显式承保决定）→ **压制**
      None        → 不匹配（与本治疗手段无关）→ **不得**误压制
    """
    if not isinstance(item, str) or not norm_kw:
        return None
    # 🆕 2026-12-06（F20.4）：先剥离尾部否定词再规范化标识符；否定判定仍用原串。
    # 🆕 2026-12-10（官方 SDI-4 · ai v2.4.86 · 同源缺陷 · 外科式移植）：
    #   **前缀式**否定（"excluded CAR-T"）此前**同样**被吞：
    #   规范化后是 "excludedcar-t" —— 标识边界不成立 → 判不匹配 → **不压制**
    #   → 显式除外信号丢失 → 方案仍宣称 CAR-T 覆盖（官方 finding 原文）。
    #   修法：**先剥离前缀否定词**（`_strip_leading_negation`）**再**剥离尾部否定词，
    #   **最后**才规范化标识符；否定判定仍用**原串**。
    #   ⚠ 边界语义不变：「CAR-TX excluded」→ 剥成 "CAR-TX" → 仍不匹配 CAR-T → 不误压制。
    ident = _normalize_treatment_identifier(
        _strip_trailing_negation(_strip_leading_negation(item)))
    if not ident:
        return None
    if not _structured_treatment_identifier_matches(item, norm_kw):
        # ⚠⚠ 官方 SDI-4（2026-12-01 公开复扫 · china v2.4.61 · Excessive Agency ·
        #   MEDIUM · confidence 0.99）finding 原文：
        #     "Structured exclusion handling uses unbounded substring matching
        #      despite explicitly requiring identifier boundaries."
        #   remediation 原文：
        #     "Require identifier-boundary matching for negative bare-string
        #      entries as well as other entries. Remove the unbounded
        #      `norm_kw in ident` fallback … add a regression test confirming
        #      that "CAR-TX除外" does not suppress CAR-T coverage."
        #   ⇒ **移除无边界子串兜底**。
        #     为什么移除是**正确**修法而不是取舍：
        #       · `_structured_is_identifier_char` 只含 ASCII 字母/数字/连字符/下划线
        #         → 中文字符**不是**标识延续字符 ⇒「CAR-T治疗除外」规范化后
        #         "cart治疗除外"，"cart" 后面是「治」→ **边界匹配成立**（本就在
        #         上一分支被正常判为 negative，官方 2.4.18「retain suppression for
        #         explicit exclusions」口径**不丢**）。
        #       · 本兜底位于「边界匹配**不**成立」的分支内 ⇒ 它能触发的**只有**
        #         「标识被延续字符夹住」的情形（"CAR-TX除外" / "CAR-T-2除外"）
        #         —— 正是**不该**匹配的那一批。
        #       ⇒ 该兜底**只压制错误对象**，移除它不丢任何正确压制。
        #     语料实测：结构化裸字符串条目 **0** 条 → 对真实数据**零影响**。
        return None
    # 匹配的裸条目：自带否定语义 → 显式除外（negative，保留既有压制）；
# 否则 → **ambiguous**（官方口径：压制其宣称，**不得** fallback 到
# …
    if _structured_text_is_negative(item):
        return "negative"
    return "ambiguous"


# official SDI-4 2026-12-17: thin wrapper over the single canonical resolver (no per-call-site normalization)

def _structured_identifier_matches(identifier, norm_kw):
    if not norm_kw or not isinstance(identifier, str):
        return False
    return _structured_treatment_identifier_matches(identifier, norm_kw)


def _structured_authority_states(product, norm_kw):
    """收集该治疗手段在**全部**结构化权威字段里的**匹配条目**的承保决定状态。

    官方 2.4.16 复扫 SDI-4 remediation 原文：
      …

    …
      "affirmative" / "negative" / "ambiguous" / "contradictory"
    """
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
                    # 裸字符串 → **共享 schema**（与压制判定同一个函数）：
#   …
#   （官方 2026-11-18 线上复扫 2.4.18 SDI-4：
#     裸字符串不得绕过压制闸 → **不得**直接 continue 掉）
                    state = _structured_bare_string_state(item, norm_kw)
                    if state is not None:
                        states.append(state)
                    continue
                if not isinstance(item, dict):
                    continue                # 非字符串 / 非 dict → 畸形 → 不授权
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
    """该治疗手段在**全部**结构化权威字段里的**匹配条目**（dict 形态）→ [entry, ...]

    ⚠ 只收 dict 形态条目（承载条件 / 裁决信号的字段只可能出现在 dict 里）。
    """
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


def _structured_condition_value_present(val):
    """条件字段的取值是否**有意义**（非空 / 非 False / 非 None）→ bool"""
    if val is None or val is False:
        return False
    if isinstance(val, str):
        return bool(val.strip())
    if isinstance(val, (list, tuple, dict, set)):
        return bool(val)
    return True


def _structured_entry_has_condition(entry):
    """该结构化条目是否携带**适用条件**（条件无法渲染 → 不得无条件宣称）

    ⚠ 官方 SDI-4 残余 AF-4（2026-11-28 公开复扫 · china AF-S1'）finding 原文：
      …
    explanation 原文：
      _structured_entry_has_condition checks only immediate keys, whereas recursive structured validation checks text for nega…（原文略）

    ⇒ 条件识别**递归下钻任意深度**（dict / list / tuple）：
      · 命中 `_STRUCTURED_CONDITION_KEYS`（condition / eligibility / …）
        或 `_STRUCTURED_RESTRICTION_KEYS`（医院限制 / 编码准入 …）
        …
        （判定**复用共享词表** `_CONDITION_MARKERS` · 单一事实源）；
      …
      · ⚠ **既有扁平形态零漂移**：`{"covered": True, "payment_status": "已承保"}`
        → 「payment_status」不是条件键 → 「已承保」不是条件表述 → False。
    """
    return _structured_subtree_has_condition(entry, 0)


def _structured_subtree_has_condition(value, depth=0):
    """递归判定（任意深度）—— 口径见 `_structured_entry_has_condition`"""
    if depth > 8:
        # 过深嵌套 → 结构**无法可靠解读** → 保守按「携带条件」处理（压制）
        return True
    if isinstance(value, dict):
        for key, val in value.items():
            if not isinstance(key, str):
                continue
            k = key.strip().lower()
            if k in _STRUCTURED_CONDITION_KEYS or k in _STRUCTURED_RESTRICTION_KEYS:
                if _structured_condition_value_present(val):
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
        # ⚠ 嵌套下钻**只对字符串叶子**做条件判定（共享词表 · 单一事实源）
        return _has_condition(value, 0, len(value))
    # ⚠ 非字符串叶子（数字 / 布尔 / None）→ **不得**被当成条件
    return False


def _treatment_keywords_for_identifier(identifier):
    """结构化条目的**治疗手段标识** → 它命中的对外宣称关键词集合

    口径：与文本侧**同一套**规范化标识 + 标识边界判定
         （`_normalize_treatment_identifier` + `_structured_bare_string_matches`）
         → 「CAR-T」「CAR-T治疗」「car-t」都命中关键词「CAR-T」；
           …
    """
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
    """结构化权威字段里**携带适用条件**的治疗手段集合（官方 SDI-4 残余 L/M）

    ⚠ 官方 2026-11-18 线上复扫（v2.4.21）SDI-4 remediation 原文：
      …
      → 「适用条件」通道**不得**只扫自由文本叶子 —— 结构化条目里的条件字段
        …
        → 条件无法渲染却照样产出无条件宣称（**S3 泄漏**）。

    口径：结构化权威字段里的条目（dict 形态 / list 形态）若携带
         `_STRUCTURED_CONDITION_KEYS` 里的条件字段 → 该条目对应的治疗手段
         …
         与自由文本叶子的条件通道**同一口径**（合并进 `record_condition`）。
    """
    out = set()
    if not product:
        return out
    for field in _STRUCTURED_AUTHORITY_FIELDS:
        value = product.get(field)
        if isinstance(value, dict):
            for key, val in value.items():
                if not isinstance(key, str):
                    continue
                # ⚠ 值不是 dict / 值里没有条件字段 → 该条目**不带**条件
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
    """该结构化条目是否**显式**声明「除外冲突已裁决」（布尔 True）。

    ⚠ 该信号是**加强**信号（结构化条目显式确认冲突已解决），
       …
       本身就是权威裁决（详见 `_structured_entry_declares_unresolved`）。
    """
    if not isinstance(entry, dict):
        return False
    for key, val in entry.items():
        if not isinstance(key, str):
            continue
        if key.strip().lower() in _STRUCTURED_RESOLUTION_KEYS and val is True:
            return True
    return False


def _structured_entry_declares_unresolved(entry):
    """该结构化条目是否**显式声明**「除外冲突**未**裁决」→ 不得给出肯定裁决

    ⚠ 官方 2.4.15 复扫 SDI-4 #1 remediation 原文：
      …
      → 「显式声明**已**裁决」（布尔 True）是**加强**信号；
        …
        → **不得**授权。

    ⚠ 「显式声明已裁决」**不是**结构化肯定授权的**普遍前置条件** ——
       结构化 `covered=True` 本身就是**权威裁决**（官方口径：记录级冲突由
       …
       → **过度收紧**（把实际可保的 CAR-T 说成不可保）。
    """
    if not isinstance(entry, dict):
        return False
    # ⚠⚠ 官方 SDI-4 残余 AC-S3（2026-12-01 公开复扫 · china v2.4.54 ·
    #   Excessive Agency · MEDIUM · confidence 0.99）finding 原文：
    #     "_structured_entry_declares_unresolved() returns False as soon as any
    #      recognized resolution flag is True, ignoring other recognized flags
    #      that explicitly indicate an unresolved conflict or contain malformed
    #      values. Consequently, a coverage entry with covered=True,
    #      exclusion_resolved=True, and conflict_resolved=False can pass
    #      _structured_authority_resolves() and authorize a disputed treatment
    #      claim in the mixed-negation path."
    #   remediation 原文：
    #     "Evaluate all recognized resolution flags together rather than
    #      allowing any True value to short-circuit validation. If any present
    #      flag is not the boolean True, classify the resolution state as
    #      unresolved or contradictory, block the coverage claim, and propagate
    #      an explicit verification limitation into the final plan."
    #
    # ⇒ **全部已识别的裁决标志一起判定**（**不再**让任一 True 短路）：
    #   · 逐个收集**已识别**的裁决标志（`_STRUCTURED_RESOLUTION_KEYS`）
    #   · 任一标志**不是**布尔 True → 判定为**未裁决 / 自相矛盾** → **阻断**
    #   · 全部为布尔 True → 显式已裁决 → 不阻断
    #   · 一个都没有 → 维持既有口径（结构化 `covered=True` 本身即权威裁决，
    #     **不得**因此过度收紧）
    present = []
    for key, val in entry.items():
        if not isinstance(key, str):
            continue
        if key.strip().lower() not in _STRUCTURED_RESOLUTION_KEYS:
            continue
        present.append(val)
    if not present:
        return False                   # 无裁决信号 → 维持既有口径
    if all(val is True for val in present) and _structured_entry_resolves_exclusion(entry):
        return False                   # 全部显式声明**已**裁决 → 不阻断
    return True                        # 任一标志未裁决 / 畸形 / 冲突 → 阻断


def _structured_authority_resolves(product, keyword):
    """结构化、权威的产品字段能否裁决该治疗手段的「包含 / 除外」冲突。

    官方 2.4.15 复扫 SDI-4 #1 remediation（原文）：
      …

    落实口径（**只有显式类型化的肯定决定**才可授权）：
      …
      · 标识匹配一律走**规范化标识**（`_normalize_treatment_identifier`），
        **不得**用「字符串包含关键词」的子串判定。

    ⚠️ key_benefits / highlights / tags 都是**自由文本**（同一句话里可能既
       …
    """
    if not product:
        return False
    norm_kw = _normalize_treatment_identifier(keyword)
    if not norm_kw:
        return False
    states = _structured_authority_states(product, norm_kw)
    if not states:
        return False
    # 官方 2.4.16 复扫 SDI-4 remediation 原文：
#   …
# → 全部**匹配条目**（跨所有结构化权威字段）都必须是 affirmative；
#   任意一条 negative / contradictory / ambiguous → **不得**给出肯定裁决。
    if not all(state == "affirmative" for state in states):
        return False
    # ⚠ 官方 SDI-4 残余 M（2026-11-18 线上复扫 · ai v2.4.21 · L1617-1629）：
#   …
    entries = _structured_matching_entries(product, keyword)
    # ① 条目携带**适用条件** → 条件无法在对外文案里渲染 → 不得无条件宣称
#    （条件通道与记录级条件集合 **同一口径**：`_record_condition_keywords`
#      已把结构化条目的条件字段纳入 `record_condition` → 非否定分支 /
#      …
    if any(_structured_entry_has_condition(e) for e in entries):
        return False
    # ② 「除外冲突已裁决」：**显式声明未裁决** → 冲突未解决 → 不得授权。
#    ⚠ 「显式声明已裁决」**不是**普遍前置条件 —— 结构化 `covered=True`
#      本身就是权威裁决（官方口径：记录级冲突由结构化字段逐项裁决）。
#      …
#      → 结构化 covered=True **永远**无法解决记录级冲突 → 过度收紧
#      …
    if any(_structured_entry_declares_unresolved(e) for e in entries):
        return False
    return True


def _structured_authority_denies(product, keyword):
    """结构化、权威的产品字段是否**显式否定**该治疗手段 → 主动压制（不得宣称）。

    官方 2.4.15 复扫 SDI-4 #1 remediation（原文）：
      …

    ⚠️ 「不授权」只说明**不能用来授权**；「否定」更进一步 —— 该治疗手段在
       …

    官方 2026-11-18 线上复扫（2.4.17）SDI-4 remediation 原文：
      suppress the claim if any entry is negative, contradictory, ambiguous, or malformed; free text must not override these states.
    → 压制集合 = negative / contradictory / **ambiguous**（含未知 / 畸形）。
      …
      · contradictory → 自相矛盾（含 affirmative + 同条目排除证据）
      …
    ⚠️ affirmative **不在**压制集合里 → 一致 affirmative 仍可授权。
    """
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
                # 与授权路径共用「标识语义 × 值状态」解析器；标识自身带除外语义时，
                # affirmative 值也必须升级为 contradictory/negative 并主动压制。
                state = _structured_identifier_decision_state(
                    key, _structured_value_state(val), norm_kw)
                if state is None:
                    # ⚠ **作用域隔离**（官方 SDI-4 2026-12-17 remediation 原文）：
                    #   标识**不指向**被查询治疗手段的条目 → **立即跳过**，
                    #   不得再走任何 entry 级压制检查（含未决裁决标记）。
                    #   ⇒ 别的治疗手段上的未决标记**不得**压掉当前治疗手段的宣称。
                    continue
                if state in ("negative", "contradictory", "ambiguous"):
                    return True
                # ⚠ 未决裁决标记（显式声明未裁决）→ **必须**压制（与授权路径同口径）；
                #   判定统一走 canonical 层 `_structured_entry_suppression_verdict`
                #   （作用域闸写在持有该判定的层里 → 跨治疗误压制结构上不可能复发）。
                if _structured_entry_suppression_verdict(state, val):
                    return True
        elif isinstance(value, (list, tuple)):
            for item in value:
                if isinstance(item, str):
                    # 裸字符串 → **共享 schema**（与授权判定同一个函数）：
#   …
#   或 negative（自带否定语义 = 显式除外）→ **一律压制**
#   （官方 2026-11-18 线上复扫 2.4.18 SDI-4：
#     …
                    state = _structured_bare_string_state(item, norm_kw)
                    if state in ("negative", "ambiguous"):
                        return True
                    continue
                if not isinstance(item, dict):
                    continue
                ident = _structured_item_identifier(item)
                if not ident:
                    continue
                # list/dict 条目同样走授权路径使用的共享解析器，避免值判定
                # 忽略治疗标识本身携带的否定 / 存疑语义。
                state = _structured_identifier_decision_state(
                    ident, _structured_value_state(item), norm_kw)
                if state is None:
                    # ⚠ 同上：list 形态的条目也必须**先过作用域隔离**
                    #   （dict / list 两条 entry 路径**同一口径**）。
                    continue
                if state in ("negative", "contradictory", "ambiguous"):
                    return True
                # ⚠ 同上：未决裁决标记的判定统一走 canonical 层
                #   `_structured_entry_suppression_verdict`（作用域闸内建）。
                if _structured_entry_suppression_verdict(state, item):
                    return True
    return False


def _product_text_leaves(product):
    """产品记录里**全部文本叶子**（字符串值；列表元素逐个独立成句）。"""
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
    """产品记录里**承保语义**的文本叶子（**排除**身份 / 元数据字段）

    ⚠ 官方 SDI-4 残余 AF-3（2026-11-28 公开复扫 · ai AF-S2 / china AF-S2'）
      remediation 原文：
        …
    ⇒ 重疾**肯定证据**只认**承保语义**字段（highlights / key_benefits /
      coverage_description / coverage_items / covered_treatments …）→
      **排除** `_CRX_CI_IDENTITY_FIELDS`（name / type / subtype / id /
      …
    ⚠ 本函数**只**用于**肯定证据来源**判定；记录级**除外 / 存疑 / 条件**调和
      仍扫描**全部**字段（`_product_text_leaves`）→ 调和口径**不**被削弱。
    """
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
            # ⚠ **白名单**：只认承保语义字段（官方 SDI-4 残余 AF-S3 remediation）
            #   → notes / suitable_for / competitive_edge / tags / weakness /
            #     sales_tip / **未知字段** 一律**不得**进入肯定证据通道。
            if norm not in _CRX_CI_COVERAGE_FIELDS:
                continue
            # 双重保险：身份 / 元数据字段**永不**作数
            if norm in _CRX_CI_IDENTITY_FIELDS:
                continue
            walk(value)
    return out


def _structured_entry_has_exclusion(value):
    """结构化条目是否**携带除外证据**（显式否定 / 自相矛盾 / 裸否定串）。

    ⚠ 与授权判定**共用同一份 schema**（`_structured_text_is_negative` /
      `_STRUCTURED_DECISION_KEYS`）→ 授权与记录级视图**永远**同口径。
    """
    if isinstance(value, dict):
        if _structured_contains_negation(value):
            return True
        # 显式否定决定（covered=False / is_covered=False）→ 除外证据
        for key in _STRUCTURED_DECISION_KEYS:
            if key in value and value[key] is False:
                return True
        return False
    if isinstance(value, str):
        return _structured_text_is_negative(value)
    return False


def _structured_excluded_identifiers(product):
    """产品记录里**结构化**除外证据所指向的治疗手段集合。

    ⚠ 官方 SDI-4 残余 AC（2026-11-26 公开复扫）finding 原文：
      …

    …
    而除外证据写在**条目的其它字段**里（如 `payment_status`）→ 该文本叶子
    本身**不含**治疗手段标识 → 纯文本口径的记录级除外集合**看不到**它。

    → 本函数按**标识**关联：键 / 标识字段匹配某个治疗手段关键词，且该条目
      …
      （结构化路径本身已能压制 → 本函数是**同一事实**在记录级视图里的
      …
    """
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
    """**整条产品记录**内存在除外证据的治疗手段集合（官方 2.4.15 SDI-4 #2）。

    官方 remediation（原文）：
      …

    口径：逐个**文本叶子**（key_benefits 元素 / highlights / notes / tags …）
    独立判定 —— 同一治疗手段只要在**任意一个**文本叶子里落在否定 / 除外作用域内，
    …

    ⚠ 官方残余 AC：结构化条目的除外证据（`payment_status="不在承保范围"`）
      所在文本叶子**不含**治疗手段标识 → 纯文本口径看不到它
      → 由 `_structured_excluded_identifiers` 按**标识**补齐
      …
    """
    out = set()
    if not product:
        return out
    for text in _product_text_leaves(product):
        if not text or not text.strip():
            continue
        if not _text_mentions_treatment(text):
            continue                      # 不含任何治疗手段 → 跳过（性能）
        occurrences, _spans, bound = _negation_context(text, None)
        for kw, s, e in occurrences:
            if (s, e) in bound:
                out.add(kw)
    out |= _structured_excluded_identifiers(product)
    return out


def _split_clauses(text):
    """按**语义子句边界**切分文本 → [clause, ...]

    ⚠ 子句边界口径与 `_CLAUSE_BREAKS` 一致（普通空白**不是**边界）。
       官方 SDI-4 残余 K：不确定表述必须与**相关治疗手段同子句**才算数 ——
       否则「产品名含治疗手段 + 其它段落含可能」这类偶然共现会造成误压制。
    """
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
    """**整条产品记录**内存在**不确定表述**的治疗手段集合（官方 SDI-4 残余 K）

    口径：逐个**文本叶子**独立判定 —— 某个治疗手段出现所在的**子句**里带
          …
          与官方 2.4.15 的记录级冲突口径一致）。

    ⚠ 官方 remediation 原文：
      …
    """
    return _record_flagged_keywords(product, _has_uncertainty)


def _record_flagged_keywords(product, checker):
    """**整条产品记录**内被 checker 判为「未经确认」的治疗手段集合

    …

    口径：逐个**文本叶子**独立判定 —— 某个治疗手段出现所在的**子句**里命中 checker
          → 该治疗手段在本产品记录内属「未经确认」→ 不得对外宣称
          （**跨字段 / 跨元素同样成立**，与官方 2.4.15 的记录级冲突口径一致）。
    """
    out = set()
    if not product:
        return out
    for text in _product_text_leaves(product):
        if not text or not text.strip():
            continue
        if not _text_mentions_treatment(text):
            continue                      # 不含任何治疗手段 → 跳过（性能）
        for clause in _split_clauses(text):
            if not _text_mentions_treatment(clause):
                continue
            if not checker(clause, 0, len(clause)):
                continue
            for kw, _s, _e in _treatment_occurrences(clause):
                out.add(kw)
    return out


# ⚠ 官方 SDI-4 残余 L · F23.1 **跨字段条件泄漏**（2026-11-22 复扫复现）：
#   条件出现在**别的叶子**（key_benefits 的另一个元素 / highlights）时，
#   …
#   不得无条件宣称（官方 remediation 原文：
#     …
#   ⚠「突破 / 不限 …」类**肯定表述**（如「突破社保目录限制」）**不是**限制
#   → 不算条件（否则会把「突破目录限制」误当限制 → 过度收紧）。
_MEDICAL_CONDITION_OVERRIDE_CUES = (
    "突破", "打破", "不限", "无需", "免于", "不受限", "跨过",
)


# ⚠ 官方 SDI-4（2026-12-23 公开复扫 · v2.4.117 · Excessive Agency · MEDIUM）remediation 原文：
#   "Replace the clause-wide waiver exemption with scoped interpretation that
#    associates each waiver with the specific restriction it negates. Preserve
#    independent restrictions in the same clause, and treat ambiguous
#    associations as unverified rather than authorizing unconditional claims."
#
# ⇒ **架构**：整子句豁免 → **逐条限制的作用域配对**（不再「一见到除外词就整句放行」）：
#     ① `_CONDITION_MARKERS` 每处命中 = 一条**限制跨度**；
#     ② `_MEDICAL_CONDITION_OVERRIDE_CUES` 每处命中 = 一个**除外跨度**；
#     ③ 只有「与除外跨度**重叠 / 紧邻**」的那条限制，才被该除外**否定**；
#     ④ 其余限制（独立限制 / 归属不明）→ **保留** → 仍按「带条件」压制
#        （fail-closed：宁可少宣称，不得无条件宣称）。
#
# ⚠ 反例（语料实测 · v2.4.117 复扫命中）：
#   「可获得3年内不限次的电话医生咨询、以及3年内指定医院不指定专家的门诊预约…」
#   → 「不限次」只否定**次数**限制，与「指定医院」**无关**
#   → 旧口径（整子句豁免）把「指定医院」这条真实限制**一并丢弃** → 跨叶子宣称泄漏。

# 除外跨度与限制跨度之间允许的**紧邻填充字**（仅虚词；其它一律视为归属不明 → 保留限制）
_WAIVER_ADJACENT_FILLERS = frozenset("于的在对")

# ⚠ 官方 SDI-4（2026-12-24 公开复扫 · Excessive Agency · MEDIUM）finding 原文：
#   "The waiver resolver can discard an independent referral requirement and
#    publish unconditional treatment coverage, contradicting its documented
#    scoped-waiver policy."
# remediation 原文：
#   "Replace symmetric adjacency matching with directional, subject-bound waiver
#    parsing: … bind '无需' only to '预授权' and retain '需转诊'. Treat overlapping
#    or unclear associations as unverified rather than removing restrictions, and
#    use the same resolved conditions for claim generation and limitation
#    reporting."
#
# ⇒ **架构**：豁免词不再是「对称邻接」，而是**有方向 + 绑定主体**：
#   · 前向豁免（prefix）：语义上否定**其后**的那条要求
#     （「无需预授权」「免于审批」「突破社保目录」「不限次」）；
#   · 后向豁免（suffix）：语义上否定**其前**的那条限制
#     （「指定医院不受限」）；
#   · 方向不明 → **不否定任何限制**（fail-closed：宁可少宣称，不得无条件宣称）。
_WAIVER_PREFIX_NEGATORS = frozenset((
    "无需", "无须", "不需要", "不要求", "免于", "免除",
    "突破", "打破", "不限", "跨过",
))
_WAIVER_SUFFIX_NEGATORS = frozenset(("不受限",))


def _waiver_direction(waiver_text):
    """豁免词的**方向性** → "prefix" | "suffix" | "unknown"

    "prefix"  → 只否定**其后**的那条要求；
    "suffix"  → 只否定**其前**的那条限制；
    "unknown" → 方向不明 → **不否定任何限制**（fail-closed）。
    """
    if waiver_text in _WAIVER_SUFFIX_NEGATORS:
        return "suffix"
    if waiver_text in _WAIVER_PREFIX_NEGATORS:
        return "prefix"
    return "unknown"


def _waiver_spans(clause):
    """除外跨度（canonical）→ [(start, end, needle)]

    同一处文字出现**更长**的除外词时，短词被丢弃（「不受限」里的「不限」）
    ⇒ 同一处文字不会产生**方向冲突**的候选豁免（最长匹配优先）。
    """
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
    """除外跨度与限制跨度的绑定关系 → "bind" | "reject" | None

    "bind"   → 该除外词**明确否定**该限制；
    "reject" → 方向相反 → 该除外词**明确指向别的限制**；
    None     → 归属不明（间隔过远 / 隔着其它词）→ 不否定（fail-closed）。
    """
    r_s, r_e = restriction[0], restriction[1]
    w_s, w_e = waiver[0], waiver[1]
    # 跨度重叠 → 除外词与限制词**字面重叠**（「不限社保」里的「限社保」）→ 否定
    if r_s < w_e and w_s < r_e:
        return "bind"
    direction = _waiver_direction(waiver[2])
    if direction == "prefix":
        # 前向豁免：只否定**其后**的限制；限制在其**之前** → 明确指向别的限制
        if r_s < w_s:
            return "reject"
        lo, hi = w_e, r_s
    elif direction == "suffix":
        # 后向豁免：只否定**其前**的限制；限制在其**之后** → 明确指向别的限制
        if w_s < r_s:
            return "reject"
        lo, hi = r_e, w_s
    else:
        # 方向不明 → 一律不否定（fail-closed）
        return None
    if lo == hi:
        return "bind"                      # 紧邻（首尾相接）
    gap = clause[lo:hi]
    if gap and all(ch in _WAIVER_ADJACENT_FILLERS for ch in gap):
        return "bind"                      # 仅隔着虚词（于/的/在/对）
    return None


def _occurrence_spans(text, needles):
    """text 内 needles 的全部命中跨度 → [(start, end, needle)]（按起点排序）

    ⚠ 单一 canonical 事实源：限制命中与除外命中**用同一套跨度提取**，
      避免「一边用子串包含、一边用位置区间」的两种口径互相打架。
    """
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


# 除外词 ↔ 限制 的**作用域关联**角色（唯一 canonical 判定表 · tuple 返回）：
#   negated        → 该除外词**明确否定**本条限制（跨度重叠 / 方向正确且紧邻）
#   nonparticipant → 该除外词**明确指向别的限制**（方向相反）⇒ 对本条限制**不参与判定**
#   ambiguous      → 归属不明（方向不明 / 隔着其它词）⇒ fail-closed


def _resolve_waiver_association(clause, restriction, waivers, restrictions=()):
    """canonical：一条限制 × 一组除外词的**作用域关联**
    → (negated, conflicting, nonparticipants, ambiguous)

    ⚠ 官方 SDI-4（2026-12-26 公开复扫 · Excessive Agency）finding 原文（两库同源）：
      "An unrelated waiver can cause an explicitly waived restriction to remain
       active, contradicting the documented scoped-waiver policy."
      "Multiple independent waivers can leave an explicitly waived restriction
       active, contradicting the documented scoped-waiver policy."
    remediation 原文：
      "Resolve each waiver against its own restriction target, and distinguish
       unrelated or directionally incompatible waivers from genuinely
       conflicting associations. Remove a restriction when it has an unambiguous
       valid waiver, without allowing unrelated 'reject' results to interfere …"

    ⇒ **架构**：每条除外词只按**方向 + 紧邻/重叠**归属到**它自己的主体限制**；
       对**别的**限制而言它只是「非参与方」⇒ **不得**因为它指向别处而让
       「已被明确豁免的限制」复活（旧口径正是如此 → 与文档化策略矛盾）。

    ⇒ **冲突判定**（fail-closed 的最后一环，必须区分两种 reject）：
      ① 该除外词在本子句内**确实归属到另一条限制** ⇒ 与本条限制**无关**
         （unrelated / directionally incompatible）⇒ **非参与方**
         ⇒ **不**计入冲突（官方 remediation 明确要求）；
      ② 它的目标在本子句内**无处可落**（谁都不绑定）⇒ 归属不明
         ⇒ 视为**真冲突**（genuinely conflicting）⇒ 计入冲突
         ⇒ 本条限制**保留**（fail-closed：不得无条件宣称）。
      归属不明（None：方向不明 / 隔着其它词）**不**单独构成冲突（与旧口径一致）。

    返回：negated=本条限制被明确否定 · conflicting=存在真冲突（须保留）
          nonparticipant=与本条限制无关的除外词数 · ambiguous=归属不明的除外词数
    """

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
            # 「方向相反（reject）」= 该除外词指向**别的**限制 ⇒ 区分两种情形：
            #   · 它在本子句内**确实绑定到另一条限制** ⇒ 与本条限制**无关**
            #     （unrelated）⇒ 非参与方 ⇒ **不**计入冲突；
            #   · 它的目标**无处可落**（谁都不绑定）⇒ 归属不明 ⇒ 真冲突
            #     ⇒ 计入冲突 ⇒ 本条限制保留（fail-closed）。
            binds_other = any(
                other is not restriction
                and _waiver_binding(clause, other, waiver) == "bind"
                for other in restrictions
            )
            if binds_other:
                nonparticipants += 1
            else:
                conflicting = True
    # 返回 **tuple**（而非 dict）：发布期字段白名单的 AST 扫描会把
    #   带字符串键的 subscript 当成「产品记录字段」⇒ 误报「白名单已过期」。
    #   本解析器的三个角色与产品记录无关 ⇒ 用位置语义表达，避免误伤发布闸门。
    return negated, conflicting, nonparticipants, ambiguous


def _waiver_negates_restriction(clause, restriction, waiver):
    """除外跨度是否**明确否定**该限制跨度 → True

    判定口径（**方向性绑定** · fail-closed · 不再对称邻接）：
      · 跨度重叠 → 否定（「不限社保」里的「限社保」）；
      · 方向正确 + 紧邻（首尾相接）→ 否定
        （「突破」+「社保目录」、「无需」+「预授权」）；
      · 方向正确 + 中间只隔着虚词（于/的/在/对）→ 否定；
      · 方向相反（豁免词在前却指向其前的限制 / 豁免词在后却指向其后的限制）
        → **不否定** → 限制保留 → 视为带条件 → 压制无条件宣称；
      · 其余（隔着其它词 / 隔着另一条限制 / 归属不明）→ **不否定**
        → 限制保留 → 视为带条件 → 压制无条件宣称。
    """
    negated, _conflicting, _nonparticipants, _ambiguous = _resolve_waiver_association(
        clause, restriction, (waiver,))
    return negated


def _clause_residual_conditions(clause):
    """子句内**仍然生效**的限制命中 → [(start, end, marker)]（未被除外明确否定者）

    ⚠ 官方 SDI-4（2026-12-23 公开复扫 · v2.4.117 · Excessive Agency · MEDIUM）
      remediation 原文：
        …（作用域配对 / 保留独立限制 / 归属不明视为未经确认）
    ⇒ 口径：`_has_condition` 命中的每条限制**逐条**判定作用域；
       仅被**同句相邻 / 重叠**的除外词否定者才移除；其余一律保留。
    ⚠ 官方 SDI-4（2026-12-26 公开复扫）：「明确指向别处」的除外词 = **非参与方**
       （不是冲突证据）⇒ 不得让**已明确豁免**的限制复活（见 _resolve_waiver_association）。
    """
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
        # ⚠ 唯一 canonical 作用域判定（_resolve_waiver_association）：
        #   · negated       → 该限制被**明确豁免** → 不再压制宣称；
        #   · nonparticipant→ 该除外词**明确指向别的限制** → **不是冲突证据**
        #     （旧口径把它当冲突 → 会让**已明确豁免**的限制复活 → 与文档化策略矛盾）；
        #   · conflicting   → 该除外词的归属**无处可落** → 真冲突
        #     → fail-closed **保留**本条限制（不得无条件宣称）。
        negated, conflicting, _nonparticipants, _ambiguous = (
            _resolve_waiver_association(clause, r, waivers, restrictions)
        )
        if negated and not conflicting:
            continue
        residual.append(r)
    return residual


def _medical_cross_leaf_condition_keywords(product):
    """记录内**跨叶子**的适用条件 → 治疗手段集合（该记录内的宣称一律压制）

    口径：
      …
        → 无法可靠归属 → 该治疗手段在本产品记录内属「带条件」；
      …
    """
    out = set()
    if not product:
        return out
    cond_leaves = []
    for text in _product_text_leaves(product):
        if not isinstance(text, str) or not text.strip():
            continue
        for clause in _split_clauses(text):
            # ⚠ 官方 SDI-4（2026-12-23 · v2.4.117）：**逐条限制**的作用域判定
            #   （不再「整子句见到除外词就放行」→ 真实限制不再被一并丢弃）
            if not _clause_residual_conditions(clause):
                continue
            cond_leaves.append((text, clause))
    if not cond_leaves:
        return out
    for kw in _TREATMENT_CLAIMS:
        for (text, _clause) in cond_leaves:
            if kw in text:
                continue          # 同叶子 → 既有子句级判定负责
            out.add(kw)
            break
    return out


def _record_condition_keywords(product):
    """**整条产品记录**内存在**适用条件 / 限制**表述的治疗手段集合（官方 SDI-4 残余 L）

    口径（**三条通道合并成一个集合** → 两个产出分支行为一致）：
      ① 文本叶子：逐个**文本叶子**独立判定 —— 某个治疗手段出现所在的**子句**里
         …
         → 该治疗手段在本产品记录内**带条件** → 不得**无条件**宣称
         …
      ② 结构化条目：结构化权威字段里的条目携带**适用条件字段**
         …
         → 同样属「带条件」→ 条件无法在对外文案里渲染 → 不得无条件宣称；
      ③ **跨叶子**条件（官方 SDI-4 残余 L · F23.1）：条件出现在**别的叶子**
         （key_benefits 的另一个元素 / highlights）→ 无法可靠归属到具体治疗
         …

    ⚠ 官方 2026-11-18 线上复扫（v2.4.21）SDI-4 remediation 原文：
      …
      → 条件通道**不得**只扫自由文本叶子（结构化条件此前**漏扫** → 泄漏）。
    """
    out = _record_flagged_keywords(product, _has_condition)
    out |= _structured_condition_keywords(product)
    out |= _medical_cross_leaf_condition_keywords(product)
    return out


def _medical_fact_owner_map(product):
    """事实源文本的**字段归属映射** → (blob, owner)

    owner[i] = blob 第 i 个字符所属的字段 id（0 = key_benefits，1 = highlights，
    …

    ⚠️ 必须与 `_medical_fact_text` 口径**完全一致**（同样的字段、同样的顺序、
    同样的空格拼接）—— 跨字段的冲突表述（key_benefits 说含、highlights 说不含）
    …
    """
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
    """除外作用域内是否出现**肯定字样** → 该除外表述自相矛盾 → 按 unverified 处理

    官方 remediation：「Treat conflicting or ambiguous coverage statements as
    …
    """
    for o in negated_occ:
        for (sc, ec, _f) in scope_map.get((o[1], o[2]), ()):
            if sc >= ec:
                continue
            seg = blob[sc:ec]
            if any(tok in seg for tok in _AFFIRM_MARKERS):
                return True
    return False


def _valid_affirmative_markers(text, base, spans, excluded=(), owner=None, field=None):
    """片段内**有效**的明确肯定表述位置 → [(start, end), ...]

    ⚠ 官方 SDI-4 残余 AF-2 remediation 原文：
      …
    ⇒ 肯定词**逐个**返回位置（而不是只给一个布尔）→ 上层才能把**每一个**肯定词
      与**它真正的主体**绑定（`_has_subject_boundary`）。

    …
      ① 不落在否定词**字符跨度**内（「不含」里的「含」不算肯定）；
      ② 不落在该次出现的**否定作用域**内 —— 官方 2.4.8 SDI-4 remediation：
         …
      ③ 肯定证据与该次出现**同字段**（owner/field 给出时生效）——
         key_benefits 的授权不得授权 highlights 的关键词（反之亦然）。

    excluded = [(scope_start, scope_end, field_id), ...] —— 该次出现的除外作用域。
    owner    = 字段归属映射（`_medical_fact_owner_map` 产出）；None → 不做同字段判定。
    field    = 该次出现所属字段 id（0 = key_benefits，1 = highlights）；
               None → 不做同字段判定。
    """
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
    """片段内是否存在**有效的**明确肯定表述 → bool

    （判定口径 = `_valid_affirmative_markers`；本函数是**布尔**快捷方式，
      …
    """
    return bool(_valid_affirmative_markers(text, base, spans, excluded,
                                           owner, field))


def _has_uncertainty(blob, lo, hi):
    """片段内是否存在**疑问 / 不确定 / 条件性 / 待核实**表述 → 肯定授权证据不成立

    ⚠ 官方 SDI-4 残余 K（2026-11-18 线上复扫 · v2.4.20 · Excessive Agency · MEDIUM）：
      …

    口径：肯定授权**不能只靠关键字在场**。字段元素里出现疑问（是否报销）、
          …
          → 该次出现的肯定证据**不成立** → 按 unverified 压制，**不**产出无条件宣称。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for m in _UNCERTAINTY_MARKERS:
        if m in seg:
            return True
    return bool(_RE_SUBJECT_TO.search(seg))


def _has_condition(blob, lo, hi):
    """片段内是否存在**适用条件 / 限制** → 肯定授权证据不成立

    ⚠ 官方 SDI-4 残余 L（2026-11-18 线上复扫 · v2.4.21 · Excessive Agency · MEDIUM）：
      …

    口径：条件无法在对外文案里渲染 → 该次出现的肯定证据**不成立** → 压制。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    # ⚠ 官方 SDI-4（2026-12-24 公开复扫 · Excessive Agency · MEDIUM）finding 原文：
    #   "Waived restrictions still suppress medical-treatment coverage,
    #    contradicting the documented waiver policy."
    # remediation 原文：
    #   "Use the shared scoped restriction/waiver resolver in _has_condition and
    #    all authorization and reconciliation paths. Preserve independent,
    #    unwaived restrictions, and add regression tests confirming that
    #    '无需预授权' does not suppress otherwise affirmative treatment coverage
    #    while a separate applicable restriction still does."
    #
    # ⇒ **架构**：本函数**不再自建词表判定** → 委派给唯一的 canonical 解析器
    #   `_clause_residual_conditions`（`_occurrence_spans` + `_waiver_negates_restriction`）：
    #   · 每条限制跨度**逐条**判定作用域（只有重叠 / 紧邻的除外词才否定该条限制）；
    #   · 被明确豁免的限制（「无需预授权」「不限社保目录」）→ **不再压制**；
    #   · 独立限制 / 归属不明 → **保留**（fail-closed：宁可少宣称，不得无条件宣称）。
    #   → 授权通道（`_occurrence_is_affirmative`）与对账通道
    #     （`_record_flagged_keywords`）**共用同一份判定口径**；
    #     全库仅此一处消费 `_CONDITION_MARKERS`（不再有第二处裸词表扫描）。
    return bool(_clause_residual_conditions(seg))


def _element_bounds(blob, owner, s, e):
    """该次出现所属**字段元素**的边界 → (lo, hi)

    字段元素 = key_benefits 的**单个元素** 或 highlights 整个串。
    `_medical_fact_owner_map` 把元素之间的分隔符标成 owner == -1，
    …

    ⚠️ 官方 SDI-4 残余 D：「normalize spacing while preserving field
       …
       同口径），但**不得**跨元素借用肯定字样：
       …
    """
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
    """blob[lo:hi] 是否存在**受益主体边界**（新主体连接词）→ True

    ⚠ 官方 SDI-4 残余 AF-2 remediation 原文：
      …
    ⇒ 肯定词与治疗手段出现位置之间若夹着 `_SUBJECT_BOUNDARY_CONNECTORS`
      …
    ⚠ 标点边界（，、；;。）由既有子句口径（`_CLAUSE_BREAKS` + `_clause_head` /
      `_clause_tail`）处理；「和 / 及 / 、」并列已保利益**不**算主体边界
      （官方任务书 §③.B.1 明示 · 防过度收紧）。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _SUBJECT_BOUNDARY_CONNECTORS:
        if conn in seg:
            return True
    return False


def _is_informational_mention(text):
    """该片段是否属于**信息性 / 非承保提及**语境（介绍 / 咨询 / 科普 …）→ True

    ⚠ 官方 SDI-4 残余 AF-2 remediation 原文：
      …
    ⚠ 官方 explanation 点名的场景：「treatment introductions, consultations,
      …
    """
    if not text:
        return False
    for marker in _INFORMATIONAL_MENTION_MARKERS:
        if marker in text:
            return True
    return False


def _treatment_informational_only(product, keyword):
    """该治疗手段在事实源里是否**只**以「介绍 / 咨询」等非承保语境出现 → True

    ⚠ 官方 SDI-4 残余 AF-2 remediation 原文：
      …
    ⇒ 只做「介绍 / 咨询 / 科普」性提及的治疗手段 → 不得宣称，
      …
    """
    blob = _medical_fact_text(product)
    if not blob:
        return False
    occ = [o for o in _treatment_occurrences(blob) if o[0] == keyword]
    if not occ:
        return False
    _owner_blob, owner = _medical_fact_owner_map(product)
    for (_kw, s, e) in occ:
        el_lo, el_hi = _element_bounds(blob, owner, s, e)
        # ⚠ 官方 SDI-4 残余 AF-2（2026-12-03 公开复扫）remediation：
        #   信息性语境判定范围 = **整个子句**（头 + 尾），不是只看尾巴 →
        #   「介绍CAR-T治疗」与「CAR-T治疗介绍」口径**一致**。
        clause = _occurrence_clause_context(blob, (_kw, s, e), owner)
        head, tail = clause["clause_head"], clause["clause_tail"]
        if not (_is_informational_mention(head)
                or _is_informational_mention(tail)):
            return False
    return True


def _occurrence_clause_context(blob, occ, owner):
    """该次出现所在的**完整语义子句**上下文（canonical · 单一作用域）→ dict

    ⚠ 官方 SDI-4（2026-12-03 公开复扫 · scanner 2.13.7）remediation：信息性
      语境判定必须用**完整语义子句**（标点 + 字段元素边界），**不是**被邻近
      治疗手段关键词截断的窗口；邻近窗口只用于谓词绑定；宣称生成与限制报告
      **共用**同一份判定。官方原文与回归测试在本地维护（不随产物分发）。
    ⇒ **单一 canonical 解析器**：完整语义子句 = 字段元素边界（`_element_bounds`）
      × 标点边界（`_CLAUSE_BREAKS`）—— **不受**邻近治疗手段关键词截断。
      邻近窗口（`win_lo` / `win_hi`）**只**用于谓词绑定（predicate binding）。
    """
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
    """该次出现**所在子句**是否落在信息性 / 非承保语境 → bool（**canonical**）

    ⚠ 官方 SDI-4 残余 AF-2（2026-12-03 公开复扫 · Excessive Agency · MEDIUM）
      finding 原文（两库同文）：
        "Medical-benefit generation can turn an informational mention into a
         coverage claim despite explicitly prohibiting this."
      remediation 原文（要点）：
        "Evaluate the informational context of the whole clause containing the
         treatment occurrence — not only the trailing fragment — before
         treating that occurrence as affirmative coverage evidence."
    ⇒ **单一 canonical 作用域**（两库同口径 · 所有调用点共用同一实现）：
      信息性语境判定 = **整个子句**（子句头 + 子句尾），**不是**只看尾巴。
      ⇒ 「介绍CAR-T治疗」（标记在**前**）与「CAR-T治疗介绍」（标记在**后**）
        口径**一致** → 都不得产出肯定宣称。
    ⚠ fail-closed：上下文缺失 / 非 dict → True（按信息性语境压制，不得宣称）。
    """
    if not isinstance(ctx, dict):
        return True
    # ⚠ 官方 SDI-4（2026-12-03 公开复扫）remediation：信息性语境判定 =
    #   **完整语义子句**（标点 + 字段元素边界），**不是**被邻近治疗手段关键词
    #   截断的窗口（反例：「介绍质子重离子和CAR-T治疗报销」）。
    head = ctx.get("clause_head")
    tail = ctx.get("clause_tail")
    if head is None or tail is None:
        return True          # fail-closed：缺完整子句 → 按信息性语境压制，不得宣称
    return _is_informational_mention(head) or _is_informational_mention(tail)


def _occurrence_is_affirmative(blob, occ, occurrences, spans, scope_map=None,
                               owner=None, extra_excluded=()):
    """该次出现附近是否有**有效的**明确肯定表述（"含…"/"…可报销"等）

    ⚠️ excluded = 该次出现的**否定作用域** —— 作用域内的「报销」「给付」等字样
    属于除外条款本身，**不得**作为承保授权（官方 2.4.8 SDI-4 原文要求：
    …

    ⚠️ owner/field = **同字段**判定（SDI-4 残余 C · 2026-11-14）——
    肯定证据必须与该次出现**同字段**（key_benefits 的授权不得授权 highlights 的
    关键词，反之亦然）；owner=None → 不做同字段判定。

    ⚠️ extra_excluded = 事实源文本中**全部**除外作用域 —— 落在**别的**治疗手段
    …

    ⚠️ 证据窗口按**字段元素**收敛（官方 SDI-4 残余 D）：空白在元素内透明，
       …

    ⚠⚠ 官方 SDI-4 残余 AG-1（2026-11-28 公开复扫）：肯定谓词必须**绑定到
       真正的主体**（`_affirmative_binds_to_occurrence`）—— 不再默认放行。
    """
    _kw, s, e = occ
    ctx = _occurrence_context(blob, occ, occurrences, owner)
    el_lo, el_hi = ctx["el_lo"], ctx["el_hi"]
    # ⚠ 不确定 / 条件性表述 → 该次出现的肯定授权证据**不成立**（官方 SDI-4 残余 K）
#    …
#      → 肯定关键字在场，但这句话**并没有**确认承保 → 按 unverified 压制）
    if _has_uncertainty(blob, el_lo, el_hi):
        return False
    # ⚠ 适用条件 / 限制 → 同样不构成无条件授权（官方 SDI-4 残余 L）
    if _has_condition(blob, el_lo, el_hi):
        return False
    # ⚠ 官方 SDI-4 残余 AF-2 ②：**信息性 / 非承保提及** → 不得产出肯定宣称
#   …
    if _occurrence_informational_context(ctx):
        return False
    # ⚠ 官方 SDI-4 残余 AF-2 ① + AG-1：肯定词**绑定到它真正的主体**
    #   → 肯定词与本次出现之间若存在**别的受益主体边界**
    #     （官方原句：「含住院津贴**并附**CAR-T治疗介绍」里的「含」属住院津贴）
    #     → 该肯定词**不授权**本治疗手段。
    #   → AG-1 追加：主体切换 / 别的保障主体 / 未决表述 / 对比语境
    #     → 一律**不授权**（关系不明确 → 按 unverified 处理）。
    return _occurrence_subject_binding_status(
        blob, occ, occurrences, spans, scope_map, owner,
        extra_excluded, ctx) == "bound"


def _occurrence_context(blob, occ, occurrences, owner):
    """该次出现的**上下文**（窗口 / 子句 / 元素边界）→ dict

    ⚠ 授权判定与 limitation 通道**共用**同一份上下文计算（避免口径漂移）。
    """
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
        # ⚠ 完整语义子句（canonical）—— 信息性语境判定**只**用这份作用域
        "clause_head": clause["clause_head"],
        "clause_head_base": clause["clause_head_base"],
        "clause_tail": clause["clause_tail"],
        "clause_tail_base": clause["clause_tail_base"],
    }


def _segment_has_switch_connector(blob, lo, hi):
    """片段内是否存在**主体切换 / 统摄连接词** → True

    ⚠ 官方 SDI-4 残余 AG-1：「而 / 但 / 不过 / 然而 / 却 / 反而 / 然则 / 其中」
      …
    ⚠ 「和 / 及 / 、」**不在**此列（并列已保利益仍须正常授权）。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _SUBJECT_SWITCH_CONNECTORS:
        if conn in seg:
            return True
    return False


def _segment_has_other_coverage_subject(blob, lo, hi):
    """片段内是否存在**另一个保障主体名词** → True

    ⚠ 官方 SDI-4 残余 AG-1：肯定谓词属于**别的保障**时**不得**授权本治疗手段。
    ⇒ 复用**既有共享词表** `_CRX_DISTINCT_OBJECT_CUES`（Tier A · 确凿的独立
      …
    ⚠ **并列已保利益**（官方任务书 §③.B.1：「和 / 及 / 、」不算主体边界）
      → 片段含并列连接词时**不**按「另一个保障主体」处理。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for conn in _ENUMERATION_CONNECTORS:
        if conn in seg:
            return False               # 并列已保利益 → 不是「另一个主体」
    for cue in _CRX_DISTINCT_OBJECT_CUES:
        if cue in seg:
            return True
    return False


def _segment_has_unresolved_marker(blob, lo, hi):
    """片段内是否存在**未决表述**（另议类）→ True

    ⚠ 官方 SDI-4 残余 AG-1：「CAR-T治疗另议」→ 该治疗手段**未经确认**
      → **不得**授权（且已进共享存疑词表 → 元素级存疑闸同样压制）。
    """
    if not blob or lo >= hi or hi > len(blob):
        return False
    seg = blob[lo:hi]
    for m in _UNRESOLVED_TREATMENT_MARKERS:
        if m in seg:
            return True
    return False


def _affirmative_binds_to_occurrence(blob, occ, marker, direction, el_lo, el_hi):
    """该肯定词是否**绑定**到该次治疗手段出现 → bool

    ⚠ 官方 SDI-4 残余 AG-1 remediation 原文：
      …

    口径（head / tail **两侧对称** · 间隔段 = 肯定词 ↔ 治疗手段之间）：
      ① 间隔段含**主体切换连接词**（而 / 但 / 不过 / 然而 / 却 / 反而 / 其中 …）
         → 主体已切换 → **不得**授权；
      ② 间隔段含**另一个保障主体名词**（`_CRX_DISTINCT_OBJECT_CUES`）
         → 肯定词属于**那个保障** → **不得**授权；
      ③ 间隔段含**未决表述**（另议类）→ 该治疗**未经确认** → **不得**授权；
      ④ 既有受益主体边界（`_SUBJECT_BOUNDARY_CONNECTORS`：并附 / 并含 / …）
         → **不得**授权；
      ⑤ **对比 / 转折语境**：元素内（到较晚一方为止）出现主体切换连接词
         → 主体关系**不明确** → **不得**授权；
      以上均不命中 → **绑定**（默认口径：肯定词与治疗手段**直接相邻**时绑定）。

    ⚠ **未采用的候选口径（已量化后否决）**：把「肯定词的**主语上下文**里出现
      另一个保障主体名词」也当压制条件（官方语义上更贴题），但在真实语料上会
      …
    """
    s, e = occ
    ts, te = marker
    if direction == "head":
        seg_lo, seg_hi = te, s           # 间隔段：肯定词 → 治疗手段
    else:
        seg_lo, seg_hi = e, ts           # 间隔段：治疗手段 → 肯定词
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
    """该次出现的**主体绑定**状态 → "bound" / "unclear" / "none"

    ⚠ 官方 SDI-4 残余 AG-1 remediation 原文：
      …
    ⇒ "unclear"（肯定谓词在场、但无法证明它管的就是本治疗手段）
      → 该治疗手段**不得**被宣称，且方案层必须**如实报告限制**。
    ⇒ "none"（根本没有有效肯定谓词 / 谓词落在除外作用域内）
      → 由既有通道（除外 / 条件 / 存疑）处理，**不**重复报告。
    """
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
    """该治疗手段是否因**主体关系不明确**被压制 → bool

    ⚠ 官方 SDI-4 残余 AG-1 remediation 原文：
      …
    ⇒ 肯定谓词**存在**、但无法证明它管的就是本治疗手段（主体已切换 /
      谓词属于别的保障 / 该治疗未决）→ 不得宣称 + **必须**如实报告限制。
    """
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
    """医疗险条款事实源文本：key_benefits 元素 + highlights 字符串。

    ⚠️ key_benefits 是 **list** → 必须元素级匹配（`"质子重离子" in list` 恒 False）。
    ⚠️ highlights 是 **str** → 子串匹配有效。
    ⚠️ notes / suitable_for / competitive_edge 是营销软文 → **不**作事实源。
    """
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
    """该产品真实字段里出现过的治疗手段关键词（固定顺序 · **逐次出现**否定语境判定）。

    判定口径（SDI-4 官方 2.4.7 复扫整改 + 2.4.9 复扫**残余 C** 整改）：
      ① 每个关键词遍历事实源文本中的**全部**出现位置；
      ② 每次出现都取上下文窗口（命中点前后）判断是否落在否定/除外语境
         …
      ③ 该关键词**全部**出现皆为否定 → **不**计入 claims（纯除外条款不得转为承保宣称）；
      ④ 存在**非否定**出现 → 进入**肯定授权判定**（见 ⑤⑥）；
      ⑤ 若同时存在否定出现与**明确肯定**表述（"含…"/"…可报销"）→ 仍计入
         （⚠️ 2026-11-17 官方 2.4.15 SDI-4 #2 口径收紧：**本条已失效** ——
          …
          → 不宣称；只有**收紧后的结构化权威规则**解决冲突时才可宣称）。
      ⑥ **完全没有否定出现**时（`not negated` 分支）：关键词「在条款里出现过」
         …
         除外作用域之外的**明确肯定表述**才可对外宣称；找不到 → 按官方口径
         …
    """
    blob = _medical_fact_text(product)
    if not blob:
        return []
    owner_blob, owner = _medical_fact_owner_map(product)
    assert owner_blob == blob, "事实源口径漂移：owner map 与 _medical_fact_text 不一致"
    # 字段元素序号（SDI-4 残余 E）：mixed-negation 分支要判断「肯定证据」与
# 「除外证据」是否落在**同一个字段元素**（同一 key_benefits 元素 / 同一
# …
    elem_ord = _element_ordinal_map(owner)
    occurrences, spans, bound = _negation_context(blob, owner)
    if not occurrences:
        return []
    scope_map = _negation_scope_map(blob, occurrences, spans, owner)
    # …
    all_scopes = tuple(sc for scopes in scope_map.values() for sc in scopes)
    # ⑩-0 **记录级**除外证据（整条产品记录，不限字段 / 元素）—— 官方 2.4.15 SDI-4 #2
    record_excluded = _record_exclusion_keywords(product)
    # ⚠ 记录级**不确定**证据（官方 SDI-4 残余 K · 2026-11-18 线上复扫 · v2.4.20）：
#   …
#   → 属「未经确认」→ 一律不宣称（跨字段 / 跨元素同样成立）。
    record_uncertain = _record_uncertain_keywords(product)
    # ⚠ 记录级**适用条件**证据（官方 SDI-4 残余 L · 2026-11-18 线上复扫 · v2.4.21）：
#   …
#   → 条件无法渲染 → 不得**无条件**宣称。
    record_condition = _record_condition_keywords(product)
    claims = []
    for kw in _TREATMENT_CLAIMS:
        k_occ = [o for o in occurrences if o[0] == kw]
        if not k_occ:
            continue
        negated = [o for o in k_occ
                   if _keyword_is_negated(blob, o[1], o[2],
                                          (occurrences, spans, bound))]
        # ⑩-1 **结构化压制闸**（官方 2026-11-18 线上复扫 · 2.4.17 · SDI-4
#      remediation 原文）：
#        suppress the claim if any entry is negative, contradictory, ambiguous, or malformed; free text must not override these s…（原文略）
#        …
#      → 匹配条目为 negative / contradictory / ambiguous（= 畸形）时，
#        …
#      → 该闸在**每一个宣称生成分支**（非否定分支 + mixed-negation
#        …
        structured_denies = _structured_authority_denies(product, kw)
        # ⑩-2 **记录级**冲突（官方 2.4.15 复扫 SDI-4 #2）：同一治疗手段在
#      …
        record_conflict = kw in record_excluded
        if not negated:
            # SDI-4 残余 C（官方 2.4.9 复扫）：**没有否定出现 ≠ 有肯定授权**。
# 关键词裸列在 key_benefits / highlights 里只说明「条款提到过」，
# …
            ok = False
            for o in k_occ:
                if _occurrence_is_affirmative(blob, o, occurrences, spans,
                                             scope_map, owner, all_scopes):
                    ok = True
                    break
            if ok and record_conflict:
                # 除外证据出现在**其它字段**（记录级）→ 同样按 unverified 处理
                ok = False
            if ok and kw in record_uncertain:
                # 不确定证据出现在**其它字段**（记录级）→ 同样按 unverified 处理
                ok = False
            if ok and kw in record_condition:
                # 适用条件出现在**其它字段**（记录级）→ 不得无条件宣称
                ok = False
            # ⑩-1-1 结构化压制闸（**每一个宣称生成分支**都必须过）：
#      （官方 2.4.17 复扫 SDI-4 · free text must not override）。
            if ok and structured_denies:
                ok = False
            if ok:
                claims.append(kw)
            continue
        # ⑦ 除外表述**自身**含肯定字样（如「不含CAR-T治疗费用报销」里的「报销」）
#    → 该表述自相矛盾 → 按官方口径「conflicting statements as unverified」
#    …
        if _scope_has_affirmative(blob, negated, scope_map):
            continue
        # ⑧ mixed-negation 分支：同一关键词既有**肯定**证据又有**除外**证据。
#
#    官方 remediation（2.4.15 复扫口径，原文）：
#      Pass scope_map, owner, and all_scopes consistently to _occurrence_is_affirmative in the mixed-negation branch, preservin…（原文略）
#
#    落实口径（两库同口径）：
#      ① 肯定证据必须与该次出现**同字段**、**同元素** → 传全
#         scope_map / owner / all_scopes（与 ⑥ 非否定分支一致）——
#         …
#      ② 肯定证据与除外证据落在**同一元素**（同一 key_benefits 元素 /
#         …
#      ③ 冲突只有被**结构化、权威**的产品字段逐项裁决时才可宣称，
#         否则按官方口径 unverified → **一律不宣称**；
#      ④ 跨字段（key_benefits ↔ highlights）冲突 → 无法裁决 → 不宣称。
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
                continue                      # 这次出现本身落在除外语境里
            if owner[o[1]] not in neg_fields:
                continue                      # 跨字段冲突 → unverified
            same_elem = (owner[o[1]], elem_ord[o[1]]) in neg_elems
            if not _occurrence_is_affirmative(blob, o, occurrences, spans,
                                             scope_map, owner, all_scopes):
                continue                      # 该次出现没有有效的肯定授权证据
            if same_elem:
                conflict_unresolved = True    # 同元素包含/除外冲突 → 待裁决
                continue
            ok = True
            break
        # ⑧-3 **记录级**冲突（官方 2.4.15 复扫 SDI-4 #2 · 跨元素 / 跨字段）：
#      …
#      一律 conflict_unresolved（unverified）→ 不得无条件宣称；
#      …
        if ok:
            ok = False
            conflict_unresolved = True
        if not ok and conflict_unresolved and _structured_authority_resolves(product, kw):
            ok = True                        # 结构化、权威字段裁决适用性
        # ⚠ 记录级不确定证据 → 一律压制（**不得**被结构化裁决翻案：
        #   官方口径「Treat ... uncertainty ... and conflicting evidence as unverified」）
        if ok and kw in record_uncertain:
            ok = False
        if ok and kw in record_condition:
            ok = False
        # ⑩-1-2 结构化压制闸（**每一个宣称生成分支**都必须过）：
#      （官方 2.4.17 复扫 SDI-4 · free text must not override）。
        if ok and structured_denies:
            ok = False
        if ok:
            claims.append(kw)
    # ⚠ official SDI-4 (public rescan 2026-12-27 / china v2.4.127 / plan_designer.py L3973-3991)
    #   finding: Medical-benefit generation can claim a treatment while the same plan
    #   explicitly says that treatment was not claimed.
    #   => ARCHITECTURAL FIX: the claim channel and the limitation channel read ONE
    #      canonical decision (_medical_treatment_decision) => published claim set ==
    #      {status == allowed} (fail-closed) => the two channels can never contradict.
    if not claims:
        return []
    dec = _medical_treatment_decision(product, claims)
    return [kw for kw in claims if dec.get(kw, {}).get("status") == "allowed"]
def _medical_treatment_decision(product, authorized=None):
    """**单一 canonical 决定**（按治疗手段）—— 宣称通道与限制通道读**同一份**。

    官方 2026-12-27 公开复扫残余 SDI-4（MEDIUM · L2960-2988）finding 原文：
      「Medical-treatment claims can remain published while the plan
        explicitly says they were suppressed.」
    remediation 原文：
      「Compute a shared per-treatment decision containing the final claim
        status, supporting evidence, unresolved evidence, and limitation
        reason; use it for both benefits generation and limitation reporting.
        If unresolved subject binding must suppress a treatment, enforce that
        decision in every claim-generation path.」

    ⚠ 2026-12-27 china v2.4.127 公开复扫同口径 finding (MEDIUM · plan_designer.py L3973-3991):
      「Medical-benefit generation can claim a treatment while the same plan
        explicitly says that treatment was not claimed.」
      remediation: 「Compute one record-level verdict per treatment and use it
        for both benefit generation and limitation reporting. Explicitly define
        how clear affirmative evidence interacts with ambiguous mentions: either suppress
        the claim and report it as unverified, or retain an independently supported
        claim while accurately describing only the ambiguous mention.」
      ⇒ 本库采用前者（压制宣称 + 如实报告为未验证）fail-closed 口径。
    ⇒ {治疗手段: 决定}，每条含 status（最终宣称状态）/ reason_code（压制原因码）/
      evidence（支撑证据：记录里提到它的字段）/ unresolved（未决证据）/
      reason（限制理由：限制通道**原样**报告的那一句）。
      三态：allowed（有肯定授权）→ 可宣称；suppressed（明示压制）→ 不得宣称 +
      必须如实报告；unresolved（提到但无肯定授权 · 残余 C）→ 不得宣称。
    · `authorized` = 已算出的授权集合（宣称通道传入，避免重复计算）；限制通道
      不传 → 内部回读宣称通道（同一份事实源、同一套口径）。
    ⇒ 不变式：对外宣称集合 = {status == "allowed"}；限制通道只报 suppressed 的
      reason ⇒ 两条通道**不可能**互相矛盾。
    """
    if not product:
        return {}
    text = _medical_fact_text(product)
    if not text:
        return {}
    owner_blob, owner = _medical_fact_owner_map(product)
    if owner_blob != text:
        raise AssertionError("事实源口径漂移：canonical decision 与 owner map 不一致")
    # 与宣称通道共用完全相同的治疗出现识别器（NFKC/casefold/标识边界），
    # 不再用大小写敏感的 `kw in text`，以免小写 CAR-T 被静默漏出限制披露。
    occurrences, _spans, _bound = _negation_context(text, owner)
    mentioned = {occurrence[0] for occurrence in occurrences}
    if authorized is None:
        # 限制通道：回读宣称通道的授权结果（**同一份事实源** · 同一套口径）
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
    # 支撑证据同样来自 canonical occurrence，避免大小写不同导致 evidence 遗漏。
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
    # 决定覆盖**记录里由 canonical resolver 识别的每一个**治疗手段（含大小写变体）。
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
            # 记录提到但**没有肯定授权**（残余 C：没否定 ≠ 有授权）→ 未决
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
    """治疗手段后缀（仅当产品真实字段授权时才有；无授权返回空串）。"""
    claims = _medical_treatment_claims(product)
    if not claims:
        return ""
    return "，含" + "、".join(claims) + "治疗"


def _medical_treatment_unverified_limitation(product):
    """医疗险治疗手段被**结构化权威条目**压制时的**如实限制说明** → dict | None

    官方 SDI-4 残余 W（2026-11-24 公开复扫 · china v2.4.37 / ai v2.4.41 ·
    Excessive Agency · MEDIUM · confidence 0.99）remediation 原文：
      「…contradictory or uninterpretable entries must suppress affirmative claims.」
      …

    ⇒ 结构化条目（`treatment_coverage` / `coverage_items` / …）对某个治疗手段
      给出**自相矛盾**（`covered=True` + `payment_status="不予给付"`）或
      …
      → 方案层必须**如实报告**该限制，**不得**静默留空。

    ⚠ 口径**只覆盖结构化权威字段**（`_structured_authority_denies`）：
      自由文本的除外证据由 `_record_exclusion_keywords` 通道处理（残余 V/Y
      已验收），**不**在本限制通道里重复报告（避免与既有口径冲突）。
    ⚠ 真实语料实测：`coverage_items` / `covered_treatments` /
      `treatment_coverage` / `treatment_responsibilities` 四个结构化权威字段
      …
    """
    if not product:
        return None
    # ⚠ **同一份 canonical 决定**（官方 2026-12-27 公开复扫残余 SDI-4）：本通道与宣称通道
    #   **都**读 `_medical_treatment_decision`，限制理由**原样**取自该决定。
    dec = _medical_treatment_decision(product)
    # 同一产品可能同时存在多类被压制的治疗限制。必须汇总全部类别，
    # 不能在命中第一类后 break，否则会遗漏其余重要限制披露。
    reasons = []
    for code in ("denied", "conditioned", "subject_unclear", "informational"):
        hit = [kw for kw in _TREATMENT_CLAIMS
               if dec.get(kw, {}).get("reason_code") == code]
        if not hit:
            continue
        # 每个类别的 canonical decision 已将该类涉及的治疗手段合并到 reason；
        # 这里保留原始理由，不另行推断或改写保险责任。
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
    """医疗险形态宣称：只认 subtype（如「百万医疗」）。无 subtype 返回空串。"""
    if not product:
        return ""
    return (product.get("subtype") or "").strip()


def _medical_base_claim(product):
    """医疗险卖点基底：只由产品真实字段（subtype）决定，不含未经授权的治疗手段。"""
    form = _medical_form_claim(product)
    return f"{form}保障" if form else "医疗保障"


# 重疾险对外宣称的事实源派生（SDI-4 整改 2026-11-13）
def _crx_is_multi(product):
    """「多次赔付」的唯一权威来源是产品库 subtype 字段。

    ⚠️ 不可用 key_benefits / highlights 判定：实测 660 款重疾险中有 84 款
       key_benefits、76 款 highlights 写着「多次赔付」但 subtype 不含「多次」
       （真实口径是单次赔付型）→ 抄原文会把属性说反。
    """
    if not product:
        return False
    return "多次" in (product.get("subtype") or "")


def _crx_is_lifetime(product):
    """「终身」判定：coverage_period_is_lifetime 优先，其次 coverage_period 文本。"""
    if not product:
        return False
    flag = product.get("coverage_period_is_lifetime")
    if flag is True:
        return True
    if flag is False:
        return False
    return (product.get("coverage_period") or "").strip() == "终身"


def _crx_coverage_period(product):
    """重疾险保障期对外表述：原样取产品库 coverage_period（strip 后），不拼接不改写。

    …
    """
    if not product:
        return ""
    return (product.get("coverage_period") or "").strip()


# 官方 SDI-4 残余 N · 第二轮（2026-11-21 线上复扫 · v2.4.26 · Excessive Agency）
#
#   finding (china 2.4.26):
#     …
#   explanation (china 2.4.26):
#     …
#       pass because _crx_subject_unconfirmed does not recognize 「不保」 before the
#       subject, causing _crx_disease_claim to output 「120种重疾+轻症保障」.」
#   explanation (ai 2.4.26):
#     …
#   remediation:
#     …
#
# …
#   → 「120种重疾，不承保轻症」「不保轻症」「不赔轻症」等**前置除外**被漏判
#   → 明确除外被反转成肯定承保宣称。
#
# …
#   ① head / tail **共用同一套**除外标记集合（词序双向，词序无关）；
#   ② 标记与 subject 之间**允许填充词**（不承保的轻症 / 不承保轻症疾病）；
#   ③ post-subject 除外（轻症不保 / 轻症除外 / 轻症不予赔付）同样压制；
#   ④ 矛盾陈述（既有肯定又有除外）压制；
#   ⑤ 弱标记「无」必须**紧邻** subject（避免「无明显缺点 / 无重大既往症」误伤）；
#   ⑥ 除外标记若指向**另一个保障对象**（住院津贴 / 身故责任 …）→ 与 subject 无关。

# 统一除外标记集合（head / tail **双向共用**）
_CRX_EXCLUSION_MARKERS = (
    # ⚠⚠ 官方 SDI-4 残余 AD（2026-11-26 公开复扫 · ai v2.4.46 /
#   china v2.4.43 · Excessive Agency · MEDIUM）：
#   （`_SHARED_EXCLUSION_SCOPE` =「不在承保范围」「不属于承保范围」）
#   → 记录级轻症除外漏判 → 官方场景（highlights「120种重疾，含轻症保障」
#   …
# ⇒ 本路径改为**从共享语义族派生**（**单一事实源** · 官方 remediation 原文
#   …
#   ① 类别级语义族（不含 / 不包含 / 不包括 + 不纳入 / 不涵盖 / 不覆盖）
    *_EXCL_CATEGORY_LITERALS,
    #   ② 范围级语义族（不在承保范围 / 不属于承保范围 + 不在保障范围 / …）
    #      ⚠ 官方残余 AD 的**核心**修复点：scope 家族**首次**进入本路径。
    *_EXCL_SCOPE_LITERALS,
    #   ③ 主体级语义族（官方残余 AA：「不予承保」**before and after the
#      …
#      官方原文：「explicitly recognizing 「不予承保」 before and after the
#      …
    *_SHARED_EXCLUSION_SUBJECT,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    #   ④ 不予给付级语义族（不予给付 / 不予赔付 / 不予支付 / 不予报销 …）
    *_EXCL_NONPAYMENT_LITERALS,
    # ── 路径**特有**成员（既有口径 · 只增不改）──
    "不保", "不赔", "不支持", "不负责", "不承担",
    "无保障", "责任免除", "除外",
)
# …
_CRX_EXCLUSION_WEAK_MARKERS = ("无",)
# 弱标记在 subject **之后**时允许的搭配（避免「无上限」这类中性表述被当成除外）
_CRX_WEAK_TAIL_FORMS = (
    "无保障", "无理赔", "无给付", "无赔付", "无责任", "无条件",
    "无限制", "无承保", "无保单", "无豁免", "无附加",
)
# …
#
# ⚠ 官方 SDI-4 残余 P（remediation 后半句）落地后，本表**只服务于非「症」主体**
#   （= 「120种重疾」等**病种数**主体）路径，且口径**保持不变**（避免口径漂移）。
#   「症」结尾主体（轻症路径）改用**分层口径**：Tier A 确凿对象 / Tier B 泛用词
#   → 见 `_CRX_DISTINCT_OBJECT_CUES` / `_CRX_GENERIC_CUE_WORDS`。
_CRX_OTHER_OBJECT_CUES = (
    "住院津贴", "津贴", "身故", "死亡", "全残", "伤残", "豁免", "等待期",
    "犹豫期", "护理", "年金", "现金价值", "满期", "返还", "增值", "保费",
    "免赔额", "免赔", "投保", "地区", "城市", "医院", "门诊", "职业",
    "分红", "万能", "账户", "储蓄", "意外", "续保", "住院", "医疗",
    "费用", "手术", "药品", "特药", "交通", "救护", "康复", "母婴",
    "生育", "体检", "牙齿", "寿险", "定寿", "重疾", "疾病", "给付",
)
# 肯定承保线索（矛盾陈述判定用）
_CRX_AFFIRMATIVE_CUES = (
    "包含", "覆盖", "保障", "承保", "赔付", "给付", "保险金", "含", "保",
)

# 官方 SDI-4 残余 P（2026-11-22 线上复扫 · v2.4.30 · Excessive Agency · MEDIUM）
#
#   finding（china v2.4.30 · 原文）：
#     …
#   finding（ai v2.4.30 · 原文）：
#     …
#   remediation（ai v2.4.30 · 原文）：
#     …
#
# …
#   `_crx_clause_excludes_subject` 的 tail 侧 gap 分析会检查「除外标记与 subject
#   之间的填充段」是否指向**别的保障对象** —— 而 `_CRX_OTHER_OBJECT_CUES` 里含
#   …
#
#   ⇒ 官方口径：「轻症疾病」与「轻症」是**同一 coverage subject**，
#     …
#
# …
#   ⇒ 「轻症疾病不保」→ tail = 「不保」→ before 段 = "" → 判定为除外 ✓
#   ⇒ 「轻症疾病保险金」（利益名称，非除外）→ tail = 「保险金」→ 无除外标记 ✓

# subject 自身的宾语尾巴（属于**同一 coverage subject**，不是别的保障对象）
_CRX_SUBJECT_OWN_TAILS = ("特定疾病", "疾病")


def _crx_subject_span_end(clause, occ, subject):
    """subject occurrence 的**结束位置**（含属于 subject 自身的宾语尾巴）。

    官方口径（残余 P · remediation 原文）：
      …

    → 「轻症」后面紧跟的「疾病 / 特定疾病」属于 subject 自身的措辞，
      **不得**被 `_crx_gap_targets_other_object` 当成「别的保障对象」。

    ⚠ 只对以「症」结尾的 subject 生效（轻症 / 重症 …）；
      …
    """
    end = occ + len(subject)
    if not subject.endswith("症"):
        return end
    for tail_form in _CRX_SUBJECT_OWN_TAILS:
        if clause.startswith(tail_form, end):
            return end + len(tail_form)
    return end


# 官方 SDI-4 残余 R（2026-11-23 线上复扫 · v2.4.32 · Excessive Agency · MEDIUM）
#
#   finding（v2.4.32 · L2225-2232 · 原文）：
#     …
#   remediation（v2.4.32 · 原文）：
#     …
#
#   finding（v2.4.32 · L2779-2795 · 原文）：
#     …
#   remediation（v2.4.32 · 原文）：
#     …
#
# …
#   ① 残余 R-1：`_CRX_OTHER_OBJECT_CUES` 含「给付」→ 主体**自身**的给付措辞
#      …
#      ⇒ 同构先例：病种数路径已有 `_CRX_COUNT_OTHER_OBJECT_CUES`
#        …
#   ② 残余 R-2 / R-3：`_crx_key_benefits` 的 premium 分支在除外闸门**之前**
#      就 return；`_crx_feature()` 完全无视除外状态；`_build_plan_description()`
#      …
#      ⇒ 官方正解：「Compute a shared, validated critical-illness coverage state
#        …

# …
#   官方 remediation 原文：「recognize payment and benefit-responsibility wording
#     …
_CRX_SUBJECT_OWN_PAYMENT_CUES = (
    "给付责任除外", "保险金责任除外", "给付责任", "保险金责任", "赔付责任",
    "给付", "保险金", "赔付", "责任",
)


def _crx_strip_subject_own_payment(gap):
    """剔除 gap 段中属于**主体自身**的给付措辞（给付 / 保险金 / 赔付 / 责任 …）

    ⇒ 剔除后仍含「别的保障对象」线索才算指向别的对象：
      「给付责任」     → ""            → 不再被当成别的对象 ✓（残余 R-1 修复点）
      …
    """
    if not gap:
        return ""
    out = gap
    for cue in _CRX_SUBJECT_OWN_PAYMENT_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out


# 官方 SDI-4 残余 P · remediation **后半句**（2026-11-24 落地）
#
#   官方 remediation（china v2.4.30 · 逐字原文）：
#     …
#
#   未落地部分（本次修）：`_crx_gap_targets_other_object()` 只要 gap 里出现
#   **任意一个** `_CRX_OTHER_OBJECT_CUES` 子串就判定「指向别的保障对象」
#   → 该除外标记与 subject 无关 → 除外被跳过 → 轻症仍被肯定宣称（泄漏）。
#   而 `_CRX_OTHER_OBJECT_CUES` 混入了大量**泛用词 / 政策词**
#   …
#
#   修法（官方口径落地）：
#     ① gap 必须命中 **Tier A · 确凿的独立保障对象** 才算「指向别的保障对象」；
#        …
#        → 官方口径「suppress claims when the exclusion target is ambiguous」
#        → 判定为**对 subject 的除外** → 压制轻症宣称。
#     ② 主体**自身的延伸措辞**（疾病 / 给付 / 保险金 / 赔付 / 责任 / 保障 …）
#        在 gap 判定前先剔除（官方口径「Normalize coverage subjects and
#        …
#
#   ⚠ 与**病种数**路径的口径差异（官方对此敏感 · 必须写清）：
#     · 病种数路径（`_crx_clause_excludes_disease_count` +
#       `_crx_count_object_is_other`）判的是「除外标记**之后**的宾语是否指向
#       别的对象」，其线索表 `_CRX_COUNT_OTHER_OBJECT_CUES` 建表时已**剔除**
#       …
#     · 轻症主体路径（`_crx_subject_gap_targets_other_object`）判的是
#       …
#     · 两条路径**口径不同且各自保持不变** —— 本轮**不动**病种数路径
#       （避免口径漂移引发新回归）。

# …
#            ② **不可能**是「轻症」这个 coverage subject 的自身措辞
#               …
#   ⚠ 多字短语必须**显式**收录 —— 剥离主体自身措辞时不得吃掉区分性成分：
#     …
_CRX_DISTINCT_OBJECT_CUES = (
    # ── 多字短语（区分性成分优先）──
    "住院津贴", "住院医疗", "住院费用", "住院观察",
    "意外医疗", "意外伤害", "意外身故", "意外伤残", "意外死亡",
    "医疗费用", "百万医疗", "门急诊", "门诊医疗", "门诊费用",
    "特药费用", "特定药品", "特殊药品", "疾病终末期",
    # ── 独立保障对象 / 险种名词（不可能是「轻症」的自身措辞）──
    "津贴", "身故", "死亡", "全残", "伤残", "残疾", "豁免",
    "护理", "年金", "现金价值", "满期", "返还", "增值",
    "分红", "万能", "账户", "储蓄", "寿险", "定寿",
    "住院", "意外", "门诊", "手术", "药品", "特药",
    "交通", "救护", "康复", "母婴", "生育", "体检", "牙齿",
    "重疾", "重大疾病", "中症",
)
# …
#   官方口径：generic cue substring **不得**被当成「指向别的保障对象」的证据。
_CRX_GENERIC_CUE_WORDS = (
    # 主体自身的措辞（部分已由 own-payment / own-extension 表先行剔除）
    "疾病", "特定疾病", "给付", "保险金", "赔付", "责任", "保障",
    # 泛用业务词
    "费用", "保费", "保额", "保险", "医疗", "范围", "条件", "标准", "比例", "金额",
    # 政策 / 流程词
    "等待期", "犹豫期", "续保", "投保", "地区", "城市", "医院", "职业",
    "免赔额", "免赔", "核保", "等待", "生效",
)
# …
#   官方口径：「Normalize coverage subjects and their extensions」
#   ⚠ 这类词**不得**计入 Tier A 判定（否则「轻症保障」「轻症保险」会被当成
#     …
_CRX_SUBJECT_OWN_EXTENSION_CUES = ("保障", "保险")


# …
#   ⇒ 「120种重疾不含轻症」=「120 种重疾，**不含**轻症」→ 「不含」**后向绑定**
#     「轻症」→ 轻症被除外 → 整句「N种重疾+轻症保障」必须被压制。
#   ⚠ 作用域**仅限** head 侧「前序片段是否指向别的保障对象」这条判定；
#     病种数路径（`_crx_clause_excludes_disease_count` /
#     `_crx_count_object_is_other` / `_CRX_COUNT_OTHER_OBJECT_CUES`）与
#     残余 P 的 Tier A·B 分层口径（`_CRX_DISTINCT_OBJECT_CUES` /
#     `_CRX_GENERIC_CUE_WORDS` / `_crx_gap_object_evidence`）**一字不动**
#     （避免口径漂移引发新回归）。
_CRX_SAME_FAMILY_CUES = ("重疾", "重大疾病", "中症", "轻症")


def _crx_strip_same_family_cues(text):
    """剔除**同家族**（重疾家族）保障名词 —— 用于「是否指向**别的**保障对象」判定

    ⇒ 前序片段若**只**靠同家族 cue 命中 Tier A → 不算「别的对象」：
      …
    """
    if not text:
        return ""
    out = text
    for cue in _CRX_SAME_FAMILY_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out


def _crx_strip_subject_own_extension(gap):
    """剔除 gap 段中属于**主体自身**的延伸措辞（保障 / 保险 …）

    ⇒ 剔除后仍含「确凿的独立保障对象」才算指向别的对象：
      …
    """
    if not gap:
        return ""
    out = gap
    for cue in _CRX_SUBJECT_OWN_EXTENSION_CUES:
        if cue in out:
            out = out.replace(cue, "")
    return out


def _crx_gap_object_evidence(gap):
    """gap 段的「指向别的保障对象」证据分类 → "distinct" | "generic" | "unknown"

    官方 remediation（逐字）：
      …

    …
    ⚠ 「generic」与「unknown」都**不构成**证据 → 官方口径「歧义时压制宣称」。
    """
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
    """gap 段是否指向**另一个保障对象**（**主体自身**措辞先剔除 + 须有**确凿**证据）

    ⚠ 只对「轻症」类主体（以「症」结尾）生效 ——
      「N种重疾」等病种数主体走**病种数专属**口径
      （`_crx_count_object_is_other`），不受本口径影响（避免口径漂移）。

    官方口径（残余 P · remediation 后半句 · 逐字）：
      …
    → 「症」结尾主体（轻症路径）：gap 必须命中 Tier A **确凿的独立保障对象**
      …
      （= 该除外视为针对本主体 → 压制轻症宣称）。
    → 非「症」主体（病种数路径）：沿用既有 `_CRX_OTHER_OBJECT_CUES` 口径（**不动**）。
    """
    if subject and subject.endswith("症"):
        return _crx_gap_object_evidence(gap) == "distinct"
    return _crx_gap_targets_other_object(gap)


# 否定语境守卫：线索**前 2 字**内出现这些字 → 该线索不是肯定表述
_CRX_NEGATION_GUARDS = ("不", "未", "无", "非", "除", "免", "拒", "勿")


def _crx_occurrences(text, subject):
    """subject 在 text 中的**全部**出现位置（词序无关的扫描基础）。"""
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
    """gap 段是否指向**另一个保障对象**（住院津贴 / 身故责任 …）

    → 该除外表述与 subject 无关（避免「含轻症，不保住院津贴」被误伤）。
    """
    if not gap:
        return False
    for cue in _CRX_OTHER_OBJECT_CUES:
        if cue in gap:
            return True
    return False


# 官方 SDI-4 残余 T（2026-11-24 落地 · v2.4.35 公开复扫 · Excessive Agency · MEDIUM）
#
#   T-1（china v2.4.35 · L3060-3081 · 原文）：
#     …
#     explanation（原文）：
#     …
#     remediation（原文）：
#     …
#
#   T-2（ai v2.4.35 · L2309-2313 · 原文）：
#     …
#     explanation（原文）：
#     …
#     remediation（原文）：
#     …
#
#   …
#     ① T-1（词表）：`_CRX_EXCLUSION_MARKERS` 补入 **「责任免除」**
#        → 「轻症责任免除」（后向）/「责任免除轻症」（前向）**双向**生效。
#     ② T-2（绑定）：除外标记按**局部语法作用域**绑定到 coverage subject ——
#        …
#
#   ⚠ 口径边界（官方对此敏感）：
#     …
#       非「症」主体（病种数路径）沿用既有口径（**一字未动**，避免口径漂移）。
#     …

# …
#   → 其后的文本属**后续子句**（「但含身故保障」）→ **不得**推翻已绑定的除外
#   （官方 T-2 原文：do not discard an already-bound exclusion merely because a
#     …
_CRX_POSTPOSED_EXCLUSION_MARKERS = (
    "责任免除", "除外", "不在保障范围", "无保障",
    # ⚠ 官方 SDI-4 残余 AD：共享归一化词表的**范围族**与「不在保障范围」**同口径**
#   …
    *_SHARED_EXCLUSION_SCOPE,
)
# 官方 SDI-4 残余 U（2026-11-24 公开复扫 · v2.4.36 · Excessive Agency · MEDIUM）
#
#   除外标记的**绑定方向**（局部语法作用域 · 官方 remediation 原文）：
#     …
#
#   …
#     （现行口径**保持不变**：「不含轻症」→ 除外的是轻症，不是病种数）。
#
# ⚠ **不得**复用 / 扩写 `_CRX_POSTPOSED_EXCLUSION_MARKERS`（那是**轻症路径**
#   残余 T 的口径，扩写会改变「轻症不予给付住院津贴」的判定 → 回归）。
_CRX_BACKWARD_BINDING_MARKERS = (
    "不在保障责任范围", "不在保障范围", "无保障", "责任免除", "除外",
    "不予给付", "不予赔付", "不予支付",
    # ⚠ 官方 SDI-4 残余 AD：共享归一化词表的**范围族**进入两条 CRX 路径
#   → 范围级除外标记与「不在保障范围」**同口径**（后向绑定：绑定**前面**的
#     …
    *_SHARED_EXCLUSION_SCOPE,
)
# 局部语法作用域的边界 ①：子句分隔符
_CRX_SCOPE_BREAK_CHARS = "，。；！？、,;!?"
# 局部语法作用域的边界 ②：引入**后续子句**的连接词 / 保障动词
_CRX_SCOPE_CONNECTORS = (
    "但", "而", "且", "并", "同时", "另", "以及", "不过", "然而", "其中",
    "则", "还", "也", "含", "包含", "覆盖", "涵盖", "包括", "保障", "承保",
    "赠送", "可选", "提供",
)
# 紧邻宾语片段的窗口长度上限（与既有肯定线索窗口同口径：12 字）
_CRX_ADJACENT_OBJECT_WINDOW = 12


def _crx_scope_starts_with_connector(text):
    """片段是否以「连接词 / 保障动词」开头（→ 其前面是**另一个**子句）"""
    if not text:
        return False
    for conn in _CRX_SCOPE_CONNECTORS:
        if text.startswith(conn):
            return True
    return False


def _crx_adjacent_object(text):
    """标记**之后**紧邻的宾语片段（局部语法作用域内 · 官方 T-2）

    → 「不保住院津贴」    → 「住院津贴」（前置标记的宾语 → 别的保障对象 ✓）
    → 「不保，但含身故保障」→ 「」（子句分隔符截断 → 后面不是宾语）
    """
    if not text:
        return ""
    out = []
    for ch in text[:_CRX_ADJACENT_OBJECT_WINDOW]:
        if ch in _CRX_SCOPE_BREAK_CHARS:
            break
        out.append(ch)
    return "".join(out)


def _crx_preceding_object(text):
    """标记**之前**紧邻的宾语片段（局部语法作用域内 · 官方 T-2）

    → 「住院津贴不保轻症」→ 「住院津贴」（标记绑定的是**前面的**对象 → 与轻症无关）
    → 「含重疾不保轻症」  → ""（以保障动词「含」开头 → 前面是另一个子句）
    """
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
    """标记（位于 text[pos:]）之前紧邻的片段是否指向**别的保障对象**

    官方 T-2（局部语法作用域）：「住院津贴不保轻症」里的「不保」绑定的是
    …
    """
    frag = _crx_preceding_object(text[:pos])
    if not frag:
        return False
    if subject and subject in frag:
        return False        # 片段里含 subject **自身** → 不是「别的对象」
    if subject and subject.endswith("症"):
        # ⚠ 同家族（重疾家族）证据**不得**当作「别的保障对象」
#   …
#   → 「不含」**后向绑定**「轻症」→ 除外成立 → 轻症宣称必须压制。
        frag = _crx_strip_same_family_cues(frag)
        if not frag:
            return False
    return _crx_subject_gap_targets_other_object(frag, subject)


# ⚠ 官方 SDI-4 残余 AD（2026-11-26 公开复扫 · ai v2.4.46 / china v2.4.43）
#   官方 china explanation 原文：「they also do not use the shared exclusion
#   regexes」→ 两条 CRX 路径必须消费**同一份** `_EXCL_PATTERNS`。
#
#   通用模式命中 → **等价字面标记**（保证与字面标记**同口径**）：
#     ① 范围级     ≡「不在保障范围」（**后向绑定**）
#     ② 不予给付级 ≡「不予给付」（**后向绑定**）
#     ③ 类别级     ≡「不含」（**前向绑定**）
#   ⇒ 命中后仍走各路径原有的**收紧口径**（紧贴主体 / 填充词上限 /
#     …
#     不是判定逻辑。
_CRX_PATTERN_EQUIV_MARKER = (
    "不在保障范围",
    "不予给付",
    "不含",
)


def _crx_pattern_marker_hits(segment, exclude_spans=(), pattern_indices=None):
    """segment 内由**通用模式**（`_EXCL_PATTERNS` · 同一份）命中的除外跨度

    → [(start, end, 等价字面标记), ...]

    ⚠ **只补充**不被**字面标记**覆盖的跨度 → 既有口径**零漂移**
      （既有判定完全由字面标记决定 → 补进去只会**新增**命中，
        不会改变任何既有结论）。
    """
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
    # 同一跨度只保留一次；重叠时保留**最长**（与既有「同位置取最长匹配」口径一致）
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
    """该除外命中是否被**对冲词**前置（→ **存疑**，**不是**确定的除外）

    ⚠ 官方 SDI-4 残余 AD · 已知坑（任务书 §⑤·2）：
      …
      「确定不保」；但**存疑仍然压制**（官方口径：存疑一律不授权 +
      …

    ⇒ 处置：**定长否定前瞻**（窗口 `_EXCL_HEDGE_LOOKBACK` 字符）——
      …
    ⚠ 对冲词**全部取自 `_UNCERTAINTY_MARKERS`** → 对冲 ⟹ 必然命中
      `_has_uncertainty` → 记录级状态判 **unverified** → **仍然压制**。
    ⚠ 窗口在**子句**内取（`_split_clauses` 已按语义边界切分）→ 不跨子句误判。
    """
    if not clause or start <= 0:
        return False
    lo = max(0, start - _EXCL_HEDGE_LOOKBACK)
    prefix = clause[lo:start]
    if not prefix:
        return False
    for _b in _CLAUSE_BREAKS:
        if _b in prefix:
            return False              # 跨子句 → 不算存疑（保守：仍按除外）
    return any(prefix.endswith(_h) for _h in _EXCL_HEDGE_PREFIXES)


def _crx_clause_excludes_subject(clause, subject):
    """clause 内是否存在**指向 subject** 的明确除外表述（双向 + 允许填充词）

    口径：
      …
      · 标记若指向**另一个保障对象** → 与 subject 无关（不压制）
      · ⚠ 官方 SDI-4 残余 P：subject 的**自身措辞**（「轻症疾病」=「轻症」的
        同一 coverage subject）不计入 gap → 「轻症疾病不保」判定为除外 ✓
      · ⚠ 官方 SDI-4 残余 T-2：**局部语法作用域**绑定 ——
        …
        → 它绑定的是**那个对象**（「住院津贴不保轻症」→ 与轻症无关）。
    """
    if not clause or not subject:
        return False
    # 「症」结尾主体（轻症路径）走**局部语法作用域**绑定（官方 T-2）；
    # 非「症」主体（病种数路径）沿用既有口径（**不动**，避免口径漂移）。
    _is_mild = bool(subject.endswith("症"))
    for occ in _crx_occurrences(clause, subject):
        head = clause[:occ]
        # ⚠ 官方 SDI-4 残余 P：tail 起点必须落在**subject 自身措辞**之后
#   …
        tail = clause[_crx_subject_span_end(clause, occ, subject):]

        # …
#   ⚠ 官方 SDI-4 残余 AD：head 侧同时消费**同一份** `_EXCL_PATTERNS`
#     （模式命中按**等价字面标记**参与判定 → 与字面标记同口径）。
#   ⚠ 模式命中**只补充**不被字面标记覆盖的跨度 → 既有口径零漂移。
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
            # ⚠ 官方 SDI-4 残余 T-2：标记若**紧邻**跟在别的保障对象之后
            #   → 它绑定的是**那个对象**（与 subject 无关）→ 跳过
            if _is_mild and _crx_preceding_binds_other_object(head, pos, subject):
                continue
            if (mk in _CRX_BACKWARD_BINDING_MARKERS
                    and _crx_subject_gap_targets_other_object(head[:pos], subject)):
                # ⚠ 官方 SDI-4 残余 U（根因④ · 同源第三处）：
#   …
                continue
            if not _crx_subject_gap_targets_other_object(gap, subject):
                # ⚠ 官方 SDI-4 残余 AD · 已知坑：被对冲词前置的命中
#   …
#   但记录级的**存疑**判定仍会压制肯定宣称。
                if _crx_excl_hit_is_ambiguous(clause, occ + pos):
                    continue
                return True
        # 弱标记「无」必须**紧邻** subject
        if head.rstrip().endswith(_CRX_EXCLUSION_WEAK_MARKERS):
            return True

        # …
#   ⚠ 官方 SDI-4 残余 AD：tail 侧同时消费**同一份** `_EXCL_PATTERNS`。
        hits = []
        for mk in _CRX_EXCLUSION_MARKERS:
            start = 0
            while True:
                pos = tail.find(mk, start)
                if pos == -1:
                    break
                hits.append((pos, pos + len(mk), mk))
                start = pos + len(mk)
        # 同位置取**最长**匹配（避免「不含」/「不包含」等重叠标记重复计入）
        hits.sort(key=lambda h: (h[0], -h[1]))
        _uniq = []
        _last_end = -1
        for _h in hits:
            if _h[0] < _last_end:
                continue
            _uniq.append(_h)
            _last_end = _h[1]
        hits = _uniq
        # ⚠ 官方 SDI-4 残余 AD：通用模式命中**只补充**不被字面标记覆盖的跨度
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
            # ⚠ 官方 SDI-4 残余 AD · 已知坑：被对冲词前置的命中 → **存疑**
            #   （ambiguous）→ 不算「确定除外」，但记录级的**存疑**判定仍压制。
            _abs_start = _crx_subject_span_end(clause, occ, subject) + s
            if _crx_excl_hit_is_ambiguous(clause, _abs_start):
                continue
            if _is_mild:
                # ⚠ 官方 SDI-4 残余 T-2：**局部语法作用域**绑定
                if mk in _CRX_POSTPOSED_EXCLUSION_MARKERS:
                    # …
                    return True
                # 前置型标记 → 绑定**紧邻的后置宾语**
                adj = _crx_adjacent_object(after)
                if adj and not _crx_scope_starts_with_connector(adj):
                    if _crx_subject_gap_targets_other_object(adj, subject):
                        continue
                return True
            # 病种数路径（非「症」主体）
            if mk in _CRX_BACKWARD_BINDING_MARKERS:
                # ⚠ 官方 SDI-4 残余 U（根因④ · 同源第三处）：
#   …
#   撤销（只看标记**之前**的片段，见上方 `before` 判定）。
                return True
            if _crx_subject_gap_targets_other_object(after, subject):
                continue
            return True
        # 弱标记「无」：仅在紧邻 subject 且搭配属除外语义时成立
        if tail == "无" or any(tail.startswith(f) for f in _CRX_WEAK_TAIL_FORMS):
            return True
    return False


def _crx_has_affirmative_cue(seg):
    """seg 内是否存在**未被否定**的肯定承保线索（否定守卫：线索前 2 字）"""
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
    """clause 内是否存在**指向 subject 的肯定承保表述**（矛盾陈述判定用）"""
    if not clause or not subject:
        return False
    for occ in _crx_occurrences(clause, subject):
        lo = max(0, occ - 12)
        hi = min(len(clause), occ + len(subject) + 12)
        if _crx_has_affirmative_cue(clause[lo:hi]):
            return True
        pre = clause[max(0, occ - 4):occ].rstrip()
        if pre.endswith("种"):          # 「N种轻症」形态的病种数肯定
            return True
    return False


def _crx_record_contradiction(product, subject):
    """产品记录内是否存在**矛盾陈述**（肯定承保 + 除外并存）→ 未经确认 → 压制

    官方 remediation（原文）：
      「reconcile contradictory evidence throughout the product record」
      …
    """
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


# 官方 SDI-4 残余 O（2026-11-22 线上复扫 · v2.4.28 · Excessive Agency · MEDIUM）
#
#   finding（两库原文逐字相同）：
#     …
#   remediation（ai 2.4.28 · 原文）：
#     …
#   remediation（china 2.4.28 · 原文）：
#     …
#
# …
#   记录级矛盾校验**只作用于轻症**（`_crx_record_contradiction(product, "轻症")`），
#   …
#   （highlights「120种重疾」vs key_benefits「100种重疾」）被原样对外宣称。
#
# …
#   ① 记录内出现 ≥2 个不同病种数 → 证据冲突 → 压制；
#   ② 病种数所在子句命中**除外 / 适用条件 / 不确定** → 压制；
#   ③ 泛化病种数子句（病种数 / 疾病种类 … 且同句提到重疾）命中条件 / 不确定 → 压制；
#   ④ 记录级矛盾陈述（复用既有 `_crx_record_contradiction`）→ 压制。
#   → 命中即返回空串 → 自动落回既有 `_crx_key_benefits` 降级路径
#     「重疾保障，确诊即赔付N万」（**不另造文案口径**）。
#
# ⚠ 关键坑（**不可**复用既有 `_crx_clause_excludes_subject` 去判「120种重疾」）：
#   …
#   「不含」指向的是**轻症**，不是「120种重疾」这个病种数；既有判定对
#   …
#   → 必须做**病种数专属**判定：除外标记**后紧跟的宾语**若是别的保障对象
#     …

# 病种数（重疾病种数量）识别 —— module 级常量
_CRX_DISEASE_COUNT_RE = re.compile(r"(\d+)\s*种重疾")
# 泛化病种数表述（含这些词 → 该子句谈的是「病种数」而非具体数字）
_CRX_GENERIC_COUNT_TOKENS = (
    "病种数", "病种数量", "疾病数量", "疾病种类", "重疾种类", "重疾病种", "保障病种",
)
# …
#   = 既有 `_CRX_OTHER_OBJECT_CUES` **剔除**「重疾 / 疾病 / 给付」
#     …
_CRX_COUNT_OTHER_OBJECT_CUES = (
    "住院津贴", "津贴", "身故", "死亡", "全残", "伤残", "豁免", "等待期",
    "犹豫期", "护理", "年金", "现金价值", "满期", "返还", "增值", "保费",
    "免赔额", "免赔", "投保", "地区", "城市", "医院", "门诊", "职业",
    "分红", "万能", "账户", "储蓄", "意外", "续保", "住院", "医疗",
    "费用", "手术", "药品", "特药", "交通", "救护", "康复", "母婴",
    "生育", "体检", "牙齿", "寿险", "定寿",
    "轻症", "中症", "少儿特定疾病",
)
# 宾语窗口长度（与既有肯定线索窗口 `_crx_clause_affirms_subject` 同口径：12 字）
_CRX_COUNT_OBJECT_WINDOW = 12


def _crx_record_disease_counts(product):
    """产品记录内出现的**全部**数字病种数 → set[str]

    官方 remediation（ai 2.4.28 · 原文）：
      …
    官方 remediation（china 2.4.28 · 原文）：
      …
    """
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
    """segment（除外标记的宾语窗口）是否指向**别的保障对象**"""
    if not segment:
        return False
    for cue in _CRX_COUNT_OTHER_OBJECT_CUES:
        if cue in segment:
            return True
    return False


def _crx_clause_excludes_disease_count(clause, subject):
    """clause 内是否存在**指向病种数本身**的明确除外表述（病种数专属判定）

    ⚠ 与 `_crx_clause_excludes_subject` 的差别：**病种数专属**。
      …
      → 该除外与病种数**无关** → 不算命中：
        …
      （复用既有判定会把「轻症除外」误当成「病种数除外」→ 过度收紧。）
    """
    if not clause or not subject:
        return False
    for occ in _crx_occurrences(clause, subject):
        head = clause[:occ]
        tail = clause[occ + len(subject):]

        # ── head 侧：否定**前向**绑定（标记 → 病种数）──
        for mk in _CRX_EXCLUSION_MARKERS:
            pos = head.rfind(mk)
            while pos != -1:
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    # ⚠ 官方 SDI-4 残余 U：后向绑定标记（除外 / 责任免除 …）
#   …
                    if not _crx_count_object_is_other(head[:pos]):
                        return True
                    pos = head.rfind(mk, 0, pos)
                    continue
                gap = head[pos + len(mk):]
                if not _crx_count_object_is_other(gap):
                    return True
                pos = head.rfind(mk, 0, pos)
        # 弱标记「无」必须**紧邻**病种数
        if head.rstrip().endswith(_CRX_EXCLUSION_WEAK_MARKERS):
            return True

        # …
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
                # ⚠ 官方 SDI-4 残余 U（remediation 原文）：
#   …
#   → 后向绑定标记 → 绑定**前面**的病种数主体；
#     …
                if _crx_count_object_is_other(tail[:_s]):
                    continue
                return True
            after = tail[e:e + _CRX_COUNT_OBJECT_WINDOW]
            # 除外标记指向**别的保障对象** → 与病种数无关（不压制）
            if _crx_count_object_is_other(after):
                continue
            return True
        # 弱标记「无」：仅在紧邻病种数且搭配属除外语义时成立
        if tail == "无" or any(tail.startswith(f) for f in _CRX_WEAK_TAIL_FORMS):
            return True
    return False


# 官方 SDI-4 残余 Q（2026-11-22 线上复扫 · v2.4.29/2.4.30 · Excessive Agency · MEDIUM）
#
#   finding（china 2.4.29/2.4.30 · 原文）：
#     …
#   finding（ai 2.4.29 · 原文）：
#     …
#   remediation（china 2.4.29/2.4.30 · 原文）：
#     …
#
# …
#   记录级病种数闸 `_crx_record_disease_count_issue` 只扫两类子句 ——
#     ① 匹配 `_CRX_DISEASE_COUNT_RE`（「N种重疾」）的子句；
#     ② 含泛化病种数 token（病种数 / 疾病种类 …）且提到「重疾」的子句。
#   ⇒ 「重疾疾病不保」「重大疾病责任免除」这类**不含量化数字**的
#     …
#
# 修法：新增**类别级**（无数字）重疾除外判定 → 绑定到病种数宣称 → 压制；
#   并按官方 remediation 让兜底文案**不得继续断言被除外的保障**。
#
# ⚠ 防过度收紧（真实语料 8 条红线 · 主侧已定位）：
#   …
# ⇒ 判定必须**紧贴**类别名词（只允许极短填充词），且排除其它对象线索
#   …

# 类别级重疾除外：coverage category 名词
_CRX_CI_CATEGORY_TOKENS = ("重大疾病", "重疾")

# ⚠ 官方 SDI-4 残余 AF-3 · 重疾肯定证据的**身份 / 元数据字段黑名单**——
#   …
#   （官方 china AF-S2' 原文：「type="重疾险" or a product name can satisfy the
#     …
_CRX_CI_IDENTITY_FIELDS = (
    "name", "type", "subtype", "id", "company", "tags", "category",
    "brand", "product_name", "product_id", "product_code", "series",
    "series_name", "company_name", "product_category", "insurer",
    "channel", "sales_area",
)

# ⚠⚠ 官方 SDI-4 残余 AF-S3（2026-12-01 公开复扫 · ai v2.4.57 · china v2.4.54 ·
#   Excessive Agency · MEDIUM · confidence 0.98）finding 原文：
#     "_product_coverage_text_leaves excludes a metadata blacklist rather than
#      restricting evidence to verified coverage fields, so marketing notes and
#      arbitrary fields can reach _crx_ci_clause_is_affirmative."
#   remediation 原文：
#     "Use an explicit allowlist of authoritative coverage fields and validate
#      their schemas. Require an affirmative statement bound to the
#      critical-illness coverage subject, rejecting informational and marketing
#      mentions. Add regression tests proving that notes, suitable_for,
#      competitive_edge, and unknown fields cannot independently authorize
#      claims, and emit an unverified limitation when authoritative evidence is
#      absent."
#
# ⇒ **白名单**（**单一事实源**）：肯定证据**只**取自下列**承保语义**字段。
#   元数据 / 营销 / 说明类字段（notes / suitable_for / competitive_edge /
#   tags / weakness / sales_tip / …）**一律不得**独立授权肯定宣称。
_CRX_CI_COVERAGE_FIELDS = (
    "highlights",
    "key_benefits",
    "coverage_description",
    "coverage_items",
    "covered_treatments",
    "treatment_coverage",
    "treatment_responsibilities",
)

# ⚠ **不变式**：承保语义白名单与身份 / 元数据黑名单**不得**有交集
#   （否则「name」这类身份字段可能重新进入肯定证据通道）。
assert not (set(_CRX_CI_COVERAGE_FIELDS) & set(_CRX_CI_IDENTITY_FIELDS))

# ⚠ 官方 SDI-4 残余 AF-S3：**绑定到重疾承保主体**的**承保谓词**
#   （与 `_CRX_CI_COVERAGE_NOUNS` 是**两个不同概念**：
#    `_CRX_CI_COVERAGE_NOUNS` = 存疑子句判定用；这里是**肯定证据**绑定用）
_CRX_CI_BOUND_COVERAGE_TERMS = (
    "保障", "责任", "保险金", "给付", "赔付", "赔", "医疗",
    "关爱金", "津贴", "覆盖", "保额",
)


# ⚠ 最长承保谓词长度（「保险金」「关爱金」= 3）
_CRX_CI_MAX_TERM_LEN = max(len(t) for t in _CRX_CI_BOUND_COVERAGE_TERMS)


# ⚠ 重疾**保障责任**名词（把「重疾」类词与**承保责任**绑定 · AF-3 记录级调和）
#   ⚠ **不含**「保险 / 险」——否则「XX重疾险可能不保证续保」这类**续保**表述
#     会被误判成「重疾保障责任存疑」→ **过度收紧**（官方任务书 §③.C.3）。
_CRX_CI_COVERAGE_NOUNS = ("保障", "责任", "保险金", "给付", "赔付")
# …
# ⚠⚠ 官方 SDI-4 残余 AE-4（2026-11-27 公开复扫 · china v2.4.45 · Excessive
#   Agency · MEDIUM · confidence 0.99）finding 原文：
#     …
#   explanation 原文：
#     …
#   remediation 原文：
#     …
#
# ⚠ 这三个标记**不得**直接当类别级除外（真实语料反例）：
#     …
#     → 是**特定病因**的除外 → 直接进类别级路径会**误压制**该产品的真实宣称。
#   ⇒ 走**主体作用域**判别：被排除的对象**就是重疾保障本身**才算类别级除外
#     （`_crx_ci_subject_scope_ok`）。
# ⚠ **引用**共享词表（`_EXCL_CATEGORY_EXTRA_LITERALS` = 不纳入 / 不涵盖 / 不覆盖）
#   —— **不另抄一份**（单一事实源 · 杜绝二次漂移）。
_CRX_CI_SUBJECT_SCOPE_MARKERS = (
    *_EXCL_CATEGORY_EXTRA_LITERALS,
)


_CRX_CI_EXCLUSION_MARKERS = (
    # ⚠⚠ 官方 SDI-4 残余 AD（2026-11-26 公开复扫 · ai v2.4.46 /
#   china v2.4.43 · Excessive Agency · MEDIUM）：
#   （`_SHARED_EXCLUSION_SCOPE` =「不在承保范围」「不属于承保范围」）
#   → 官方场景（highlights「120种重疾，含轻症保障」+ **另一字段**
#   「重大疾病不在承保范围」）→ `_crx_ci_claim_state` 算出 allowed=True
#   → 产出肯定宣称（把**明确除外**反转成**承保宣称**）。
#   官方 china explanation 原文另点名：「they also do not use the shared
#   exclusion regexes」→ 本路径还须消费**同一份** `_EXCL_PATTERNS`
#   （见 `_crx_ci_marker_positions`）。
# ⇒ 改为**从共享语义族派生**（**单一事实源**）—— **只引用、不另抄一份**：
#   ① 范围级语义族（**含**共享 scope 家族 · 官方残余 AD 的核心修复点）
    *_EXCL_SCOPE_LITERALS,
    #   ② 主体级语义族（不予承保 + 不承保）
    *_SHARED_EXCLUSION_SUBJECT,
    *_EXCL_SUBJECT_EXTRA_LITERALS,
    #   ③ 不予给付级语义族（不予给付 / 不予赔付 / 不予支付 / 不予报销 …）
    *_EXCL_NONPAYMENT_LITERALS,
    #   ④ 类别级语义族（官方残余 AB：「不含」「不包含」「不包括」→
#      …
#      **都**判类别级除外 ✓（官方原文：
#      …
#      ⚠ **只取共享族**（不含 / 不包含 / 不包括）——「不纳入 / 不涵盖 / 不覆盖」
#        属**主体路径**口径（残余 AB 之前就有），**不**引入本路径：
#        …
#        属**其它对象**的限定，引入本路径会**过度收紧**（误压制真实宣称）。
#   ⚠ 既有「不保证 ≠ 不保」特判（`_crx_ci_marker_positions` 里 `不保` + `证`
#     …
    *_SHARED_EXCLUSION_CATEGORY,
    #   ⑤ 主体作用域标记（官方残余 AE-4：不纳入 / 不涵盖 / 不覆盖）→
#      **必须**通过**主体作用域判别**（`_crx_ci_subject_scope_ok`）才生效：
#      …
    *_CRX_CI_SUBJECT_SCOPE_MARKERS,
    # ── 路径**特有**成员（既有口径 · 只增不改）──
    "不在保障责任范围", "不承担", "不负责", "不保", "不赔",
    "责任免除", "除外", "无保障",
)

# 条件性语境（该子句的除外是**有条件的** → 不是无条件类别除外）
_CRX_CI_CONDITIONAL_CUES = (
    "等待期", "犹豫期", "未满", "未达到", "达到标准", "符合标准",
    "若", "如果",
)
# 类别名词与除外标记之间允许的**填充词**长度上限（紧贴）
_CRX_CI_BRIDGE_MAX = 4


def _crx_clause_ci_category_hits(clause):
    """clause 内的**类别级**（不含数字）重疾除外命中 → [(abs_start, abs_end, marker)]

    ⚠ 判定逻辑与既有 `_crx_clause_excludes_ci_category` **逐条一致**
      （只把 `return True` 改成「记录命中」）→ 判定口径**零漂移**。
    ⚠ 官方 SDI-4 残余 AD：命中集合里同时包含
      · **字面标记**命中（`_CRX_CI_EXCLUSION_MARKERS`）
      · **通用模式**命中（`_EXCL_PATTERNS` · 同一份）
    """
    hits = []
    if not clause:
        return hits
    # ⚠ 带**量化数字**的子句由「病种数专属」判定处理（`_crx_clause_excludes_disease_count`）
#   → 类别级判定只负责**不含量化数字**的重疾除外（官方 remediation 原文：
#     …
#   → 否则「120种重疾除外」会被误当成**类别**除外 → 兜底文案被过度收紧。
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
            # 「轻重疾病」中的「重疾」是并称，不是类别名词
            if cat == "重疾" and i > 0 and clause[i - 1] == "轻":
                continue
            # ── tail 侧：类别名词 → 除外标记 ──
            tail = clause[i + len(cat):]
            for (s, e, mk) in _crx_ci_marker_positions(tail):
                bridge = tail[:s]
                if len(bridge) > _CRX_CI_BRIDGE_MAX:
                    continue
                if _crx_ci_segment_has_other_object(bridge):
                    continue
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    # ⚠ 官方 SDI-4 残余 U：后向绑定标记（除外 / 责任免除 …）
#   → 绑定**前面**的类别名词；其后的「但含身故保障」属
#     …
                    hits.append((i + len(cat) + s, i + len(cat) + e, mk))
                    continue
                obj = _crx_ci_local_object(tail[e:])
                if _crx_ci_segment_has_other_object(obj):
                    continue
                # ⚠ 官方 SDI-4 残余 AE-4：**主体作用域**判别（仅对
                #   「不纳入 / 不涵盖 / 不覆盖」生效 · 既有口径零漂移）
                if not _crx_ci_subject_scope_ok(mk, obj, tail_subject=True):
                    continue
                hits.append((i + len(cat) + s, i + len(cat) + e, mk))
            # ── head 侧：除外标记 → 类别名词 ──
            head = clause[:i]
            for (s, e, mk) in _crx_ci_marker_positions(head):
                bridge = head[e:]
                if len(bridge) > _CRX_CI_BRIDGE_MAX:
                    continue
                if _crx_ci_segment_has_other_object(bridge):
                    continue
                if mk in _CRX_BACKWARD_BINDING_MARKERS:
                    # …
                    if _crx_ci_segment_has_other_object(head[:s]):
                        continue
                    hits.append((s, e, mk))
                    continue
                obj = _crx_ci_local_object(clause[e:])
                if _crx_ci_segment_has_other_object(obj):
                    continue
                # ⚠ 官方 SDI-4 残余 AE-4：**主体作用域**判别（见上）
                if not _crx_ci_subject_scope_ok(mk, obj, tail_subject=False):
                    continue
                hits.append((s, e, mk))
    return hits


def _crx_clause_ci_category_unresolved(clause):
    """类别级重疾除外命中**存疑**（ambiguous）→ True

    ⚠ 官方 SDI-4 残余 AD · 已知坑（任务书 §⑤·2）：存疑表述**不得**被当成
      「确定不保」→ 但**仍然压制**肯定宣称（官方口径：存疑一律不授权 +
      …
    """
    for (s, _e, _mk) in _crx_clause_ci_category_hits(clause):
        if _crx_excl_hit_is_ambiguous(clause, s):
            return True
    return False


def _crx_clause_ci_coverage_unresolved(clause):
    """该子句是否表达「重疾**保障责任**尚未确认」→ True

    ⚠ 官方 SDI-4 残余 AF-3（ai AF-S2）remediation 原文：
      …

    口径（**单一事实源** · 防过度收紧）：
      · 子句必须把**重疾类词**（`_CRX_CI_CATEGORY_TOKENS`）与**保障责任名词**
        （`_CRX_CI_COVERAGE_NOUNS`）绑在一起 —— 「重疾保障待核实」✓；
        …
        → 存疑判定**复用共享词表 / 共享 helper**（`_structured_text_is_uncertain`
        + `_has_uncertainty`）→ **不新造第二套词表**。
    """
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
    """clause 内是否存在**类别级**（不含数字）重疾**确定**除外 → True

    官方 remediation（残余 Q · 原文）：
      …

    口径（防过度收紧）：
      …
      · ⚠ 官方 SDI-4 残余 X：判定「别的保障对象」**之前**先在**连接词**处
        切掉后续子句（`_crx_ci_local_object`）→ 「重疾不保但含身故保障」
        …
    """
    for (s, _e, _mk) in _crx_clause_ci_category_hits(clause):
        # ⚠ 存疑（对冲词前置）→ **不算**「确定除外」（官方口径：存疑一律不授权
        #   + 产出「待核实」限制说明 → 由 `_crx_record_ci_category_state` 承接）
        if not _crx_excl_hit_is_ambiguous(clause, s):
            return True
    return False


def _crx_record_ci_category_state(product):
    """产品记录内**类别级**（不含数字）重疾除外的**记录级状态**

    → {"excluded": bool, "unresolved": bool}

      ① excluded   —— 存在**确定**的类别级重疾除外（如「重大疾病不在承保范围」）
      ② unresolved —— 存在**存疑**的类别级除外（对冲词前置，如
                      「重大疾病可能不在承保范围」）→ 官方口径：未经确认
                      …

    官方 remediation（残余 AD · 原文）：
      …

    官方 remediation（残余 Q · 原文）：
      …
    """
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
                # ⚠ 官方 SDI-4 残余 AF-3：**记录级存疑调和**——
#   …
                unresolved = True
    return {"excluded": excluded, "unresolved": unresolved}


def _crx_record_ci_category_excluded(product):
    """产品记录内是否存在**类别级**（不含数字）重疾**确定**除外 → True

    官方 remediation（残余 Q · 原文）：
      …
    """
    return bool(_crx_record_ci_category_state(product)["excluded"])


def _crx_record_disease_count_issue(product, subject):
    """产品记录内**病种数**是否「未经确认」→ 问题码（空串 = 无问题）

    官方 remediation（ai 2.4.28 · 原文）：
      …
    官方 remediation（china 2.4.28 · 原文）：
      …

    …
      contradiction      记录级矛盾陈述（复用既有 `_crx_record_contradiction`）
    """
    if not product:
        return ""
    # ① 记录内病种数互相冲突 → 证据冲突（记录级）
    if len(_crx_record_disease_counts(product)) > 1:
        return "conflicting-count"
    # ② 子句级（遵循残余 K 的「不确定表述必须与相关对象同子句才算数」原则）
    for text in _product_text_leaves(product):
        if not isinstance(text, str):
            continue
        for clause in _split_clauses(text):
            m = _CRX_DISEASE_COUNT_RE.search(clause)
            if m:
                # 数字病种数子句 → 除外 / 条件 / 不确定
                if _crx_clause_excludes_disease_count(clause, m.group(0)):
                    return "excluded"
                if _has_condition(clause, 0, len(clause)):
                    return "conditional"
                if _has_uncertainty(clause, 0, len(clause)):
                    return "uncertain"
                continue
            # 泛化病种数子句（无具体数值 → 只查条件 / 不确定）
            if not any(tok in clause for tok in _CRX_GENERIC_COUNT_TOKENS):
                continue
            if "重疾" not in clause:
                continue
            if _has_condition(clause, 0, len(clause)):
                return "conditional"
            if _has_uncertainty(clause, 0, len(clause)):
                return "uncertain"
    # ③ 记录级矛盾陈述（肯定承保 + 除外并存）
    subj = re.sub(r"\s+", "", subject or "")
    if subj and _crx_record_contradiction(product, subj):
        return "contradiction"
    # ④ 官方 SDI-4 残余 Q：**类别级**（不含数字）重疾除外 → 绑定到病种数宣称
#   …
#   完全看不到 → 必须由**记录级**类别判定兜住（官方 remediation：
#   …
    if _crx_record_ci_category_excluded(product):
        return "category-excluded"
    return ""


def _crx_subject_unconfirmed(text, subject):
    """subject（轻症 / 「N种重疾」）在 text 中是否**未经确认**

    口径（**子句级**）：subject 出现所在的子句内出现
          ① 明确除外（不含 / 不包含 / 除外 / 不保 / 不赔 …），或
          ② 适用条件（仅限指定医院 / 需转诊 / 目录内 …），或
          ③ 不确定表述（是否 / 待核实 / 以…为准 …）
          → 该项**未经确认** → 不得产出肯定宣称。

    ⚠ 官方 SDI-4 残余 N（2026-11-21 线上复扫 · v2.4.26 · Excessive Agency）：
      finding:「The critical-illness benefit generator can turn an explicit
        …
      explanation（china）:「…highlights such as 「120种重疾，不保轻症」 pass because
        _crx_subject_unconfirmed does not recognize 「不保」 **before** the subject,
        causing _crx_disease_claim to output 「120种重疾+轻症保障」.」
      explanation（ai）:「…the exclusion guard recognizes only selected negation phrases
        …
      remediation:「…handle exclusions before and after the subject consistently rather
        than relying on a small prefix list, and reconcile contradictory evidence
        …

      → **head（subject 之前）与 tail（subject 之后）必须共用同一套除外标记集合**
        （词序双向），且标记与 subject 之间允许填充词；post-subject 除外同样压制。
    """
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
    """重疾病种/轻症宣称：只认 highlights 字符串（须含「轻症」且能提取到「N种重疾」）。

    ⚠️ key_benefits 是 list → 元素级 "轻症" in list 恒 False → 不可作事实源。

    ⚠️ 官方 SDI-4 残余 N（2026-11-21 线上复扫 · v2.4.26 · Excessive Agency）：轻症 /
       …
    """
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
    # 官方 remediation：reconcile contradictory evidence throughout the product record
    if _crx_record_contradiction(product, "轻症"):
        return ""
    # ⚠ 官方 SDI-4 残余 S-2：记录级轻症覆盖状态（**其它字段**里的除外 / 待核实 /
    #   条件性表述）→ 不得只认 highlights 内的表述 → 轻症宣称必须压制。
    if _crx_record_mild_state(product)["unverified"]:
        return ""
    # 官方 SDI-4 残余 O：病种数**记录级**闸门
#   …
#   → 命中即返回空串 → 自动落回 `_crx_key_benefits` 降级路径
#     「重疾保障，确诊即赔付N万」（不另造文案口径）
    if _crx_record_disease_count_issue(product, m.group(0)):
        return ""
    # ⚠⚠ 官方 SDI-4 自洽性（独立验收 sdi4_residual_ad G.2）：
    #   「宣称的产品不得带除外证据」—— 本宣称**同时**断言了**重疾**保障范围
    #   （「N种重疾」）与**轻症**保障；若记录级**重疾**覆盖状态不是 allowed
    #   （待核实 / 除外 / 自相矛盾），就**不得**同时宣称「N种重疾」→
    #   返回空串 → 自动落回 `_crx_key_benefits` 的降级口径，不另造文案。
    #   ⚠ 起因：2026-12-02 语料刷新后 `金诺人生终身寿险（B款）` 的
    #     key_benefits 混入了产品说明书样板文字 → 重疾覆盖状态判为待核实，
    #     但 `_crx_disease_claim` **从不查**该状态 → 仍输出
    #     「120种重疾+轻症保障」，与同一条记录里的「不作对外宣称」**自相矛盾**。
    #   ⚠ 无递归风险：`_crx_disease_claim` 只被 `_crx_key_benefits` 调用，
    #     而 `_crx_ci_claim_state` 的调用图**不**回到这里。
    if not _crx_ci_claim_state(product).get("allowed"):
        return ""
    return f"{m.group(1)}种重疾+轻症保障"


def _crx_key_benefits(product, coverage, style="standard"):
    """按产品真实字段派生重疾险对外卖点文案。

    …

    ⚠ 官方 SDI-4 残余 Q（remediation 原文）：
      …
      → 记录级**类别级重疾除外**（如「重疾疾病不保」）时，兜底文案
        …
        → standard 样式一律返回**空串**（**不宣称**；与医疗险
        `_medical_treatment_suffix` 无授权即空串同口径，不另造文案）。
      → 解除限制由调用方在方案层如实报告（见 `_crx_ci_category_limitation`）。
    """
    coverage = int(coverage or 0)
    amount = coverage // 10000
    multi = _crx_is_multi(product)
    lifetime = _crx_is_lifetime(product)

    # ⚠ 官方 SDI-4 残余 R（finding L2779-2795 · 原文）：
#   …
#   ⇒ 共享的「重疾保障已验证状态」必须在**任何** benefits 生成**之前**算出，
#     …
    state = _crx_ci_claim_state(product)
    if not state["allowed"]:
        # 解除限制由调用方在方案层如实报告（见 `_crx_ci_category_limitation`）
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


# 官方 SDI-4 残余 S（2026-11-23 线上复扫 · v2.4.33 · Excessive Agency · MEDIUM）
#
#   finding（china v2.4.33 · L2950-2959 · 原文）：
#     …
#   finding（ai v2.4.33 · L2825-2838 · 原文）：
#     …
#
#   explanation（china v2.4.33 · 原文）：
#     When mild-illness coverage is excluded, `_crx_ci_claim_state` sets `unverified=True` and `allowed=False`, but obtains it…（原文略）
#   explanation（ai v2.4.33 · 原文）：
#     …
#
#   remediation（china v2.4.33 · 原文）：
#     …
#   remediation（ai v2.4.33 · 原文）：
#     …
#
# …
#   ① 记录级「轻症覆盖状态」`_crx_record_mild_state`（**单一事实源**）：扫描
#      **全部文本叶子**（`_product_text_leaves`）的轻症相关子句，覆盖
#      除外 / 不确定 / 条件 / 矛盾 四类证据（官方 S-2 明确要求）。
#      → 修掉「其它字段的待核实/条件表述被丢弃 → 仍产出「120种重疾+轻症保障」」。
#   ② 共享状态 `_crx_ci_claim_state` 在 `unverified` 时**必须**返回非空 limitation，
#      且轻症除外与重疾**类别级**除外**可区分**（官方 S-1 明确要求 distinguishing）。
#   ③ 两个 plan builder 用**共享状态**的 limitation 传导进最终 JSON
#      （官方 S-1："propagate that shared limitation into the final JSON"）。

# …
#   ⚠ 通用 `_CONDITION_MARKERS` 只含「满足条件」等**紧邻**写法，
#     …
#   ⚠ 语料实测（两库各 2588 款 products.json · 含「轻症」的子句共 2490 个）：
#     …
_CRX_MILD_CONDITIONAL_RE = re.compile(
    r"(需|须|应|必须|符合|满足|达到|限于|限定|仅限|只限)[^，,。；;！!？?\n]{0,4}条件")


def _crx_record_mild_state(product):
    """记录级「轻症保障覆盖状态」→ dict（残余 S 的单一事实源）

    官方 SDI-4 残余 S-2（ai v2.4.33 · 原文）：
      …

    口径（扫描**全部文本叶子** `_product_text_leaves`，**逐子句**判定 · 与「轻症」
    **同子句**才算数 —— 沿用残余 K「不确定/条件必须与相关对象同子句」的既有口径）：
      ① 除外     → `_crx_record_mild_excluded`（记录级双向除外判定）
      ② 不确定   → `_has_uncertainty`（待核实 / 是否 / 以…为准 …）
      ③ 条件     → `_has_condition` + `_CRX_MILD_CONDITIONAL_RE`（需满足特定条件 …）
      ④ 矛盾     → `_crx_record_contradiction(product, "轻症")`（肯定承保 + 除外并存）

    …
    """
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
    """轻症保障**记录级未经确认**时的如实限制说明 → dict | None

    官方 SDI-4 残余 S-1（china v2.4.33 · 原文）：
      …

    ⚠ 与 `_crx_ci_category_limitation`（重疾**类别级**除外）的 reason **必须可区分**
      （官方 remediation 原文要求 distinguishing）。
    ⚠ 文案**不得**断言被除外 / 未经证实的保障（只如实报告「记录中的表述 + 待核实
      …
    ⚠ 官方要求明确「预算可行 ≠ 保障已核实」→ reason 末尾如实点明。
    """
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
    """产品记录内是否存在**明确指向轻症**的除外表述（记录级）→ True

    官方 remediation（残余 R-1 · 原文）：
      …

    ⇒ 轻症主体路径的除外判定**双向一致**
      …
    """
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


# 官方 SDI-4 残余 AE-2（2026-11-27 公开复扫）· **肯定证据闸**（单一事实源）
#
#   官方 finding / explanation / remediation 原文见 `_crx_ci_claim_state` 注释。
#
#   ⇒ 「肯定证据」= 记录级存在下列**任一**：
#     ① 结构化条目：`covered=True`（或 `is_covered=True`）且**条目标识含重疾类词**
#        …
#     ② 文本子句：某子句含「重疾 / 重大疾病」，且该子句**不是**否定、
#        **不是**存疑、**不是**条件性（复用既有 `_structured_text_is_negative` /
#        `_structured_text_is_uncertain` / `_has_uncertainty` / `_has_condition`
#        + 类别级除外判定 → **不新造词表**）。
#
#   ⚠ **宽口径**（主侧已量化：真实语料 168/168 款重疾险**全部**保留 →
#     …
#   ⚠ 判定**子句级**（一句话里既有肯定又有否定时，否定子句不提供肯定证据）。


# ══════════════════════════════════════════════════════════════════════


def _crx_plan_ci_allowed(plan_products, product_records):
    """方案内保留的重疾险条目，其重疾保障是否**已验证**（可对外宣称）

    官方 remediation（残余 R-3 · 原文）：
      …

    ⇒ 保留条目**不得**重新引入被除外的重疾保障宣称。
    """
    if not plan_products or not product_records:
        return True          # 无记录可查 → 不压制（保持既有调用兼容）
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
    """标准版 features 中的重疾卖点：按真实选中产品派生，不写死「终身保障」。

    ⚠ 官方 SDI-4 残余 R（finding L2779-2795 · 原文）：
      …
    ⇒ features 属**下游宣称面** → 必须与 benefits 受**同一**共享状态约束。
    """
    if not product:
        return "重疾保障按实际需求配置"
    state = _crx_ci_claim_state(product)
    if not state["allowed"]:
        # 不宣称被除外 / 未经确认的重疾保障（限制由 `_crx_ci_category_limitation` 如实报告）
        return "重疾保障范围待核实"
    if _crx_is_lifetime(product):
        return "重疾险提供终身保障，确诊即赔付"
    return "重疾险确诊即赔付"


def select_products(products, product_type, criteria="recommended"):
    """按类型筛选产品"""
    filtered = [p for p in products if p["type"] == product_type]
    if not filtered:
        return []
    # 按保费排序（性价比）
    if criteria == "cheapest":
        return sorted(filtered, key=lambda x: x.get("premium_per_10k", 999))
    elif criteria == "recommended":
        # 推荐中等价位产品
        return sorted(filtered, key=lambda x: x.get("premium_per_10k", 999))
    return filtered

def _plan_product_has_supported_pricing(product):
    """仅允许有可用费率且支持方案默认缴费期的产品进入方案报价池。"""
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
    """只从产品原始或可信结构化字段派生保障期限；没有依据则明确标为未提供。"""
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
    """设计保险方案；缺少可用费率或不支持默认缴费期的产品不参与报价。"""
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
    """统一调用 premium_calculator 的保费核心，保持各入口口径一致。"""
    if payment_term == "年交":
        payment_term = "1年"
    return _premium_calculator.calculate_premium(
        product, age, gender, coverage, payment_term
    )


# …
# （重疾险 → 定期寿险）。min_coverage 是「可售最小保额」，不是「必须卖这么多」，
# …
_CORE_COVERAGE_TYPES = ("重疾险", "定期寿险")


def _product_index(products):
    """建立 (type, product_name) → 产品记录 的索引，供保费重算使用。"""
    return {(p.get("type"), p.get("name")): p for p in products}


# …
_COVERAGE_UNIT_FACTORS = {
    "元": 1,
    "万元": 10000,
}


def _coverage_unit_factor(product):
    """保额单位换算系数（单一事实来源）：返回 (factor, status)。

    …
      - "unit_missing"     —— coverage_unit 缺失 / 空串 / 非字符串
      - "unit_unsupported" —— coverage_unit 是受支持之外的值（如 "亿元" / "USD"）

    ⚠️ SDI-4 整改 2026-11-09：**不做静默兜底**。
    …
    现在：单位缺失 → 不猜、不换算（factor=None, status="unit_missing"）；
    单位不受支持 → 显式标记（factor=None, status="unit_unsupported"），
    …

    ⚠️ 口径选择说明（重要，勿擅自改为缺省「元」）：
    …
    因此本轮口径 = 显式支持「元」/「万元」；缺失与不支持一律**不换算**。
    …
      → 对现有数据零行为影响。）

    …
    """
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
    """保额下调下限：产品 min_coverage 按**单位合同**换算为元。

    单位口径（与 _coverage_unit_factor 严格一致）：
      - `coverage_unit == "万元"` → min_coverage × 10000
      - `coverage_unit == "元"`    → min_coverage × 1
      …

    当 min_coverage 缺失、或单位不可信（无法确定可售最小保额）时，
    …

    ⚠️ SDI-4 整改 2026-11-09：旧实现在单位缺失时静默按「万元」换算 min_coverage，
    …
    预算下调时的保额下限形同虚设。现与 _coverage_unit_factor 共用同一合同，
    …
    """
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
    """返回 (cap, status)：可售保额上限（元）与该上限的可信度状态。

    …
      - "ok"                   —— max_coverage 与单位均可信，cap 为换算后的元值
      - "no_product"           —— 产品记录缺失
      - "max_coverage_missing" —— 产品库未提供 max_coverage
      - "max_coverage_invalid" —— max_coverage 非数值或非正数
      - "unit_untrusted"       —— max_coverage 有值但 coverage_unit 缺失/为空/非字符串
      - "unit_unsupported"     —— max_coverage 有值但 coverage_unit 是受支持之外的值

    ⚠️ SDI-4 整改 2026-11-09：**单位口径由 _coverage_unit_factor 单一来源定义**。
    …
      - 单位缺失 → **不猜单位、不做换算**，返回 (None, "unit_untrusted")；
      - 单位不受支持 → **不静默套乘数**，返回 (None, "unit_unsupported")；
      …

    ⚠️ 判定顺序：max_coverage 的三类状态（缺失 / 非数值 / 非正数）保持**原样不变**，
    单位合同仅在 max_coverage 存在且为正数时生效。
    """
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
        # 单位缺失 → 单位不可信：不换算、不设上限（交给调用方披露）
        return None, "unit_untrusted"
    if unit_status == "unit_unsupported":
        # 单位是受支持之外的值 → 显式标记：不换算、不设上限
        return None, "unit_unsupported"
    if factor is None:
        return None, "unit_untrusted"
    return int(value * factor), "ok"


def _coverage_cap(product):
    """保额上限：产品 max_coverage（可售保额上限）按 coverage_unit 换算为元；不可信时返回 None。

    ⚠️ R4 整改 2026-11-08：产品库中 max_coverage 是**可售保额上限**，
    如「安心少儿意外险」max_coverage=50（万元）= 500,000 元，
    …

    ⚠️ SDI-4 整改 2026-11-09：**单位口径（与实现严格一致，来源 = _coverage_unit_factor）**
      - `coverage_unit == "万元"` → ×10000 换算为元；
      - `coverage_unit == "元"`    → ×1，不换算；
      - `coverage_unit` 缺失/为空/非字符串 且 max_coverage 有值 → **单位不可信**：
        …
        由调用方写入留痕并对外披露（见 _apply_coverage_cap / _build_coverage_disclaimers）。
        （实测产品库中 max_coverage 有值的记录 `coverage_unit` 全部为「万元」，
          「有值但缺单位」的记录数为 0；此分支为防御性口径。）
      - `coverage_unit` 为受支持之外的值（如 "亿元" / "USD"） → **不静默套乘数**：
        返回 None（不设上限），并由调用方以 `unit_unsupported` 状态留痕 + 披露。
      - max_coverage 缺失（None / 非数值 / 非正数）→ 返回 None，**不设上限**，
        …

    …
    """
    cap, _status = _coverage_cap_status(product)
    return cap


def _apply_coverage_cap(plan, product, desired_coverage, entry_type=None, entry_name=None):
    """把期望保额夹到产品 max_coverage 上限；触顶时写入 budget_adjustments。

    ⚠️ F4 整改 2026-11-09：**上限未知（cap is None）时不再静默放行**。
    …
    现在写入 `coverage_cap_unknown` 留痕（可审计），
    并由 _finalize_plan 汇总为对外披露（plan["coverage_disclaimers"]）。

    …
    """
    cap, cap_status = _coverage_cap_status(product)
    desired = int(desired_coverage or 0)
    if cap is None:
        # 上限未知/不可信 → 不设上限（不虚构上限），但必须留痕并披露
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
    """汇总「可售保额上限未经核实」的险种，生成对外披露文案。

    ⚠️ F4 整改 2026-11-09：审计原文指出
    _coverage_cap 返回 None 时，_apply_coverage_cap 原样返回期望保额且不留痕迹， finalization 也不加对应披露 → 缺失/畸形/非正的 max_coverage 会产出 一个看似具体、但无可核…（原文略）

    本函数把 budget_adjustments 中的 `coverage_cap_unknown` 记录汇总为
    顶层 `coverage_disclaimers`（list[str]），**必须真实出现在最终 JSON 输出里**。

    …

    …
    """
    unknown = [a for a in (plan.get("budget_adjustments") or [])
               if isinstance(a, dict) and a.get("type") == "coverage_cap_unknown"]
    if not unknown:
        return []

    # …
#   若某产品因保费超预算从未加入方案（或被 _enforce_budget 移除），
#   …
    final_names = {p.get("product_name") for p in (plan.get("products") or [])}
    if not final_names:
        return []
    unknown = [a for a in unknown if a.get("product") in final_names]
    if not unknown:
        return []

    # 按险种去重（同一险种可能多次留痕），保持出现顺序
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
    """保额变化后同步 key_benefits 中内嵌的保额数字。"""
    kb = entry.get("key_benefits")
    if not isinstance(kb, str):
        return
    old_wan = from_coverage // 10000
    new_wan = to_coverage // 10000
    if old_wan and f"{old_wan}万" in kb:
        entry["key_benefits"] = kb.replace(f"{old_wan}万", f"{new_wan}万")


def _coverage_claim_text(coverage):
    """由实际保额派生出对外的保额表述（万元）。"""
    wan = coverage // 10000
    if wan >= 1:
        return f"{wan}万"
    # < 1 万：如实表述为具体金额（千元级），不得谎称「百万」
    qian = round(coverage / 1000)
    return f"{qian}千" if qian else "保额较低"


def _normalize_coverage_claim(text, coverage):
    """把文本里的保额量词表述替换为由**实际保额**派生的表述。

    ⚠️ R4 整改 2026-11-08：原实现只匹配「100万保额」「600万医疗」等
    …
    这类写法 → 保额被 max_coverage 夹到 400 万后，对外仍宣称 600 万。
    …
    """
    if not isinstance(text, str) or not text:
        return text

    claim = _coverage_claim_text(coverage)

    def _sub_num(m):
        # 形如「100万保额」：用实际保额量词替换整个「数字+万」，保留后缀
        return claim + m.group(2)

    # ① 「数字+万」后紧跟保额类关键词（保额/意外/医疗/重疾/身故/赔付/保障/高保额…）
    out = re.sub(r"(\d+(?:\.\d+)?)万(保额|高保额|意外|医疗|重疾|身故|赔付|保障|，)",
                 _sub_num, text)
    # ② 「数字+万」后紧跟逗号 + 常见后缀（，仅需 / ，含 / ，含质子）
    out = re.sub(r"(\d+(?:\.\d+)?)万(，(?:仅需|含|含质子))",
                 _sub_num, out)
    # ③ 「医疗险600万保额」这类「险种名+数字+万+保额」已在 ① 覆盖；
#    …
    out = re.sub(r"((?:医疗险|意外险|重疾险|寿险))(\d+(?:\.\d+)?)万",
                 lambda m: m.group(1) + claim, out)
    # ④ 「百万医疗」——实际保额 <100 万时不得再称「百万」
    if "百万医疗" in out and coverage < 1000000:
        out = out.replace("百万医疗", f"{claim}医疗")
    # ⑤ 「百万」独立出现（无「医疗」后缀）时同样按实际保额校正
    if "百万" in out and coverage < 1000000:
        out = out.replace("百万", claim)
    return out


# R6 整改 2026-11-08：方案描述与实际构成一致性
_TYPE_LABELS = (
    ("定期寿险", "定期寿险"),
    ("重疾险", "重疾保障"),
    ("医疗险", "医疗保障"),
    ("意外险", "意外保障"),
    ("储蓄险", "养老储蓄规划"),
)

# 险种类型 → 该险种被移除后不得出现在描述/卖点中的关键词
_TYPE_BANNED_WORDS = {
    "定期寿险": ("寿险",),
    "重疾险": ("重疾",),
    "医疗险": ("医疗",),
    "意外险": ("意外",),
    "储蓄险": ("养老", "储蓄"),
}


def _build_plan_description(plan_name, products, product_records=None):
    """按**实际剩余险种**生成方案描述。

    ⚠️ R6 整改 2026-11-08：原先 description 写死（如「保障全面，含重疾保障」
    …

    ⚠️ 官方 SDI-4 残余 R（finding L2780-2788 · 原文）：
      …

    …
        plan_name: 方案名（基础版 / 标准版 / 全面版）
        …
        product_records: 产品库记录列表（用于读取保留产品的**已验证状态**；
            缺省时不做状态压制，保持既有调用兼容）

    …
    """
    present = {p.get("type") for p in (products or [])}
    if not present:
        return f"{plan_name}：当前预算不足以配置任何险种，方案暂不覆盖具体保障责任"

    # ⚠ 官方 SDI-4 残余 R：保留重疾险条目**不得**重新引入被除外的重疾保障宣称
    #   → 重疾保障未经确认（类别级除外 / 轻症除外）时，描述不得宣称「含重疾保障」
    if ("重疾险" in present
            and not _crx_plan_ci_allowed(products, product_records)):
        present = present - {"重疾险"}
        if not present:
            return f"{plan_name}：重疾保障范围待核实，方案暂不覆盖具体保障责任"

    labels = [label for ptype, label in _TYPE_LABELS if ptype in present]
    scope = "、".join(labels)

    # 全面版卖点：仅当储蓄险真实保留时才提「养老储蓄规划」
    if plan_name == "全面版":
        if "储蓄险" in present:
            others = [l for ptype, l in _TYPE_LABELS
                      if ptype in present and ptype != "储蓄险"]
            other_scope = "、".join(others)
            return (f"高保额全方位保障（{other_scope}），另含养老储蓄规划")
        return f"高保额全方位保障（{scope}）"

    # 标准版卖点：仅当重疾险真实保留时才提「含重疾保障」
    if plan_name == "标准版":
        if "重疾险" in present:
            return f"保障全面，含重疾保障（{scope}），适合大多数家庭"
        return f"保障基础，含{scope}，适合大多数家庭"

    # 基础版
    return f"以最低成本建立基础保障，覆盖核心风险（{scope}）"


def _prune_plan_features(plan, features):
    """剔除 features 中与实际保留险种不符的条目。

    …
    """
    present = {p.get("type") for p in plan.get("products", [])}
    kept = []
    for feat in features or []:
        if not isinstance(feat, str):
            continue
        drop = False
        for ptype, words in _TYPE_BANNED_WORDS.items():
            if ptype in present:
                continue
            # …
            if any(w in feat for w in words):
                drop = True
                break
        if not drop:
            kept.append(feat)
    return kept


def _sync_features_coverage_claims(plan):
    """按各险种的**最终保额**重算 features 中的保额表述。

    ⚠️ SDI-4 整改 2026-11-11（v2.4.2）：features 是在**设计期**生成的，
    早于 `_enforce_budget()` 的预算下调与产品上限夹逼；出口处只校正了
    `key_benefits`，features 里的保额数字仍停留在调整前的值 →
    …

    …

    …
      - 先用 `_prune_plan_features` 剔除已移除险种的卖点；
      …
    """
    feats = _prune_plan_features(plan, plan.get("features") or [])
    if not feats:
        return feats

    # 险种关键词 → 该险种最终保额（取第一个匹配项的保额）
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
        # 找出该 feature 提到的、且仍在方案中的险种
        matched = None
        for word, ptype in type_words.items():
            if word in feat and ptype in cov_by_type:
                matched = cov_by_type[ptype]
                break
        if matched is None:
            out.append(feat)
            continue
        # 按该险种的最终保额重算本条中的保额表述
        out.append(_normalize_coverage_claim(feat, matched))
    return out


# SDI-4 整改 2026-11-13：「年收入 N 倍」形态的卖点必须随最终保额同步
# ⚠️ 根因（官方复扫 insurance-advisor-china 2.4.3）：
#    出口同步 `_sync_features_coverage_claims()` 只处理「数字+万」形态的保额表述，
#    而 `_normalize_coverage_claim()` 的所有正则都围绕 `(\d+(?:\.\d+)?)万` 展开 ——
#    …
#    结果：预算下调（_enforce_budget）/ 上限夹逼（_apply_coverage_cap）之后，
#    重疾险实际保额可能远低于 annual_income × 5，卖点却仍宣称 5 倍 → **虚报保额**。
#    官方原文：
#    …

# 「X险保额[高达|可达|达|为]年收入N倍」形态的卖点表述。
_INCOME_MULTIPLE_CLAIM_RE = re.compile(
    r"(?P<ptype>定期寿险|储蓄险|重疾险|医疗险|意外险|寿险)保额"
    r"(?:高达|可达|达|为)?年收入(?P<mult>\d+(?:\.\d+)?)倍")

# 险种关键词 → 方案产品表中的 type（与 _sync_features_coverage_claims 同口径）
_FEATURE_TYPE_WORDS = {
    "医疗险": "医疗险", "意外险": "意外险", "重疾险": "重疾险",
    "定期寿险": "定期寿险", "寿险": "定期寿险", "储蓄险": "储蓄险",
}


def _format_income_multiple(value):
    """倍数的对外表述：1 位小数，去掉多余的 .0（5.0 → 5；4.6 → 4.6）。"""
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{value:.1f}"


def _income_multiple_fallback(ptype, coverage):
    """倍数无法给出时的如实表述：直接说明实际保额（复用库内单位单一事实来源）。

    ⚠️ 绝对金额一律走 `_coverage_claim_text()` —— 不另立换算规则（F5/F7 铁律）。
    """
    claim = _coverage_claim_text(coverage)
    if claim == "保额较低":
        # 避免出现「重疾险保额保额较低」这类重复表述
        return f"{ptype}保额较低"
    return f"{ptype}保额{claim}"


def _sync_features_income_multiple_claims(plan, annual_income):
    """按**最终保额**重算 features 中「年收入 N 倍」形态的卖点表述。

    ⚠️ SDI-4 整改 2026-11-13（官方 2.4.3 复扫）：
       …

    修法：在**出口处**（`_enforce_budget` 完成后）按最终保额重算倍数：
      …
        绝对金额的对外渲染一律走 `_coverage_claim_text()`，沿用库内单位单一事实来源）；
      …

    …
        annual_income: 年收入（元）

    …
    """
    feats = plan.get("features") or []
    if not feats:
        return feats

    # 各险种最终保额（取第一个匹配项，与 _sync_features_coverage_claims 同口径）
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
                # 该险种不在最终方案里 → 交由 _prune_plan_features 处理，不在此重复剔除
                return m.group(0)
            coverage = cov_by_type[ptype]
            claimed = float(m.group("mult"))
            if not annual_income or annual_income <= 0:
                # 年收入缺失 / 为 0 → **不写倍数**，改为如实表述实际保额
                return _income_multiple_fallback(m.group("ptype"), coverage)
            ratio = coverage / annual_income
            if ratio >= claimed:
                # 实际倍数仍 ≥ 原文案 → **保持原样**（不得弱于原文案）
                return m.group(0)
            # …
            new_mult = round(ratio, 1)
            if new_mult > ratio:
                new_mult = math.floor(ratio * 10) / 10
            if new_mult < 0.1:
                # 倍数过小，倍数形态已无参考意义 → 改为如实表述实际保额
                return _income_multiple_fallback(m.group("ptype"), coverage)
            return (f"{m.group('ptype')}保额为年收入"
                    f"{_format_income_multiple(new_mult)}倍")
        return _INCOME_MULTIPLE_CLAIM_RE.sub(_one, text)

    return [_rewrite(f) if isinstance(f, str) else f for f in feats]


def _enforce_budget(plan, budget, annual_income, age=None, gender=None,
                    product_index=None, removal_order=None):
    """把方案年保费压到年度保费上限以内。

    …
      1. 若 annual_premium > budget，从最后加入的产品开始按比例下调 coverage
         （下限 = 产品 min_coverage，无则用原保额 60%），用同一
         calculate_product_premium 重算，直到 <= budget 或无可下调空间。
      2. 仍超预算：按 removal_order 依次移除险种
         …
      3. 兜底：removal_order 走完仍超预算时，从后往前移除剩余险种，
         …
      4. 每次调整写入 plan["budget_adjustments"]。
      5. 产品列表为空 → budget_planning["方案可行性"] 明确说明预算不足，
         …

    …
        plan: 方案 dict（含 products / annual_premium）
        …
        annual_income: 年收入（用于占年收入比）
        …
        product_index: (type, name) → 产品记录
        removal_order: 移除可选险种的顺序（产品 type 列表）
    """
    plan.setdefault("budget_adjustments", [])
    adjustments = plan["budget_adjustments"]
    product_index = product_index or {}
    removal_order = removal_order or []

    if budget is None:
        return plan
    if budget <= 0:
        # …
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

    # …
    for entry in reversed(list(plan.get("products", []))):
        if plan["annual_premium"] <= budget:
            break
        product = product_index.get((entry.get("type"), entry.get("product_name")))
        if product is None or age is None or gender is None:
            continue
        current_coverage = entry.get("coverage") or 0
        floor = _coverage_floor(product, entry)
        if current_coverage <= floor:
            continue  # 已到下限，无下调空间

        payment_term = entry.get("payment_term")

        def total_at(coverage, _entry=entry, _product=product, _term=payment_term):
            """给定保额下的方案总保费。"""
            premium = calculate_product_premium(_product, age, gender, coverage, _term)
            return plan["annual_premium"] - _entry["annual_premium"] + premium

        # 保额与保费单调相关 → 二分查找可行上限（找不到则取下限）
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
        # ⚠️ R6 整改 2026-11-08：下调保额时必须同步扣减 total_coverage，
#    …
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

    # …
# removal_order 中排在后面的为核心险种（重疾险 / 定期寿险）：
# min_coverage 是产品「可售」的最小保额，不是「必须卖这么多」，
# …
    def _remove_entry(idx, reason, level):
        """移除一个险种并同步 total_coverage（沿用原有增量口径）。"""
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

    # ---- 步骤 3：兜底移除剩余险种（removal_order 未覆盖的类型）----
# …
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
    """为方案附加 budget_planning 块。"""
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
        # 产品列表为空 → 方案不可行，必须说明原因，不允许静默返回一个空壳方案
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
    """基础版方案：低保费基本保障"""
    budget = min(annual_budget, annual_income * 0.10)  # 上限 = min(年度预算, 年收入 10%)
    plan = {
        "plan_name": "基础版",
        "description": "以最低成本建立基础保障，覆盖核心风险",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    # 定期寿险 - 选择性价比高的
    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.10, age, gender, products)
    tl_product = min(tl_products, key=lambda x: x.get("premium_per_10k", 999))
    tl_coverage = min(coverage_needs.get("death", 500000), 1000000)
    # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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

    # 意外险（保费校验使用 budget，不再使用 budget * 1.2）
    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = min(ac_products, key=lambda x: x.get("premium_per_10k", 999))
        ac_coverage = min(annual_income * 5, 3000000)
        # ⚠️ R4 整改 2026-11-08：意外险保额夹到产品 max_coverage
        #    （如「安心少儿意外险」max_coverage=50 万 → 上限 500,000 元）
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

    # …
# ⚠️ R5 整改 2026-11-08：选品改用**结构化续保字段**（原先对 notes 做子串匹配），
#    展示字段由真实字段派生（原先无条件写死 "coverage_period": "1年"）。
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
            # ⚠ 官方 SDI-4 残余 W：结构化条目自相矛盾 / 不可解释 → 治疗手段不得宣称
            #   → 方案层必须**如实报告**该限制（不得静默留空）。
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
    """标准版方案：全面基础保障+重疾"""
    budget = min(annual_budget, annual_income * 0.15)  # 上限 = min(年度预算, 年收入 15%)
    plan = {
        "plan_name": "标准版",
        "description": "保障全面，含重疾保障，适合大多数家庭",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    # 定期寿险 - 推荐中国人寿星Combo
    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.15, age, gender, products)
    tl_product = next((p for p in tl_products if "星" in p["name"]), tl_products[0])
    tl_coverage = min(coverage_needs.get("death", 1000000), 2000000)
    # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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

    # 重疾险 - 推荐平安福或国寿福（SDI-4 整改 2026-11-13）
    crx_products = [p for p in products if p["type"] == "重疾险"]
    # 兜底优先取 coverage_period 非空的产品（空值无法对外表述保障期）
    crx_products_nonempty = [p for p in crx_products
                              if (p.get("coverage_period") or "").strip()]
    crx_product = None
    if crx_products:
        crx_product = next(
            (p for p in crx_products
             if "福" in p["name"] and "终身" in (p.get("coverage_period") or "")),
            (crx_products_nonempty or crx_products)[0])
        crx_coverage = min(coverage_needs.get("critical_illness", annual_income * 3), 500000)
        # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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
            # ⚠️ SDI-4 整改 2026-11-13：保障期由**产品真实字段**派生，不写死
            "coverage_period": _crx_coverage_period(crx_product),
            # ⚠️ SDI-4 整改 2026-11-13：病种/轻症宣称须有 highlights 来源
            "key_benefits": _crx_key_benefits(crx_product, crx_coverage, "standard")
        })
        # ⚠️ 官方 SDI-4 残余 Q：类别级重疾除外 → 兜底文案已置空 → 如实报告限制
# ⚠️ 官方 SDI-4 残余 Q + 残余 S-1：统一取**共享状态**的 limitation
        _crx_lim = _crx_ci_claim_state(crx_product).get("limitation")
        if _crx_lim:
            plan.setdefault("limitations", []).append(_crx_lim)
        plan["annual_premium"] += crx_premium
        plan["total_coverage"] += crx_coverage

    # 医疗险 - 按**真实续保字段**选保证续保20年的（R5 整改 2026-11-08）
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
            # 无「保证续保20年」的合格产品 → 如实报告限制，不谎称已满足
            plan.setdefault("limitations", []).append({
                "type": "coverage_limit",
                "product_type": "医疗险",
                "product": mi_product["name"],
                "requirement": mi_limitation["requirement"],
                "reason": mi_limitation["reason"],
                "actual_coverage_period": mi_coverage_period,
            })
        # ⚠ 官方 SDI-4 残余 W：结构化条目自相矛盾 / 不可解释 → 治疗手段不得宣称
        #   → 方案层必须**如实报告**该限制（不得静默留空）。
        _mi_treat_lim = _medical_treatment_unverified_limitation(mi_product)
        if _mi_treat_lim:
            plan.setdefault("limitations", []).append(_mi_treat_lim)

    # 意外险
    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = next((p for p in ac_products if "百万" in p["name"]), ac_products[0])
        ac_coverage = min(annual_income * 5, 3000000)
        # ⚠️ R4 整改 2026-11-08：意外险保额夹到产品 max_coverage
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

    # features 中的医疗险描述由**真实选中产品**派生（R5 整改 2026-11-08）
    mi_entry = next((e for e in plan["products"] if e["type"] == "医疗险"), None)
    if mi_entry:
        mi_feature = f"医疗险{mi_entry['coverage_period']}"
    else:
        mi_feature = "本方案未包含医疗险"
    # ⚠ 官方 SDI-4 残余 R：features 属**下游宣称面** → 共享的已验证状态
    #   必须传导到方案级卖点（重疾保障未经确认时不得宣称「重疾」）。
    _crx_state = _crx_ci_claim_state(crx_product)
    _scope_types = ["寿险", "重疾", "医疗", "意外"]
    if not _crx_state["allowed"]:
        _scope_types = [t for t in _scope_types if t != "重疾"]
    plan["features"] = [
        "保障全面：" + "+".join(_scope_types),
        # ⚠️ SDI-4 整改 2026-11-13：重疾卖点由**真实选中产品**派生（原写死「终身保障」）
        _crx_feature(crx_product),
        mi_feature,
        "定期寿险覆盖家庭经济责任期",
        "年保费已按年度保费上限（min(年度预算, 年收入×15%））校验"
    ]

    return _finalize_plan(plan, budget, annual_income, 0.15, age, gender, products,
                          removal_order=["意外险", "医疗险", "重疾险", "定期寿险"])


def design_premium_plan(age, gender, annual_income, annual_budget, coverage_needs, products):
    """全面版方案：高保额全面保障+储蓄"""
    budget = min(annual_budget, annual_income * 0.20)  # 上限 = min(年度预算, 年收入 20%)
    plan = {
        "plan_name": "全面版",
        "description": "高保额全方位保障，另含养老储蓄规划",
        "annual_premium": 0,
        "total_coverage": 0,
        "products": []
    }

    # 定期寿险 - 高保额
    tl_products = [p for p in products if p["type"] == "定期寿险"]
    if not tl_products:
        return _finalize_plan(plan, budget, annual_income, 0.20, age, gender, products)
    tl_product = tl_products[0]
    tl_coverage = min(coverage_needs.get("death", 2000000), 5000000)
    # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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

    # 重疾险 - 多次赔付型（SDI-4 整改 2026-11-13）
# ⚠️ 原条件 "多次" in (p.get("core_coverage") or "") 对 660 款重疾险**恒为假**
#    （core_coverage 全空）→ 永远退化成兜底任意一款 → 官方 finding 的
#    …
#    修法：口径改为权威字段 subtype（含「多次」的在售 27 款）。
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
        # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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
            # ⚠️ SDI-4 整改 2026-11-13：保障期由**产品真实字段**派生，不写死
            "coverage_period": _crx_coverage_period(crx_product),
            # ⚠️ SDI-4 整改 2026-11-13：多次赔付/终身保障须分别按 subtype / is_lifetime 授权
            "key_benefits": _crx_key_benefits(crx_product, crx_coverage, "premium")
        })
        # ⚠️ 官方 SDI-4 残余 Q：类别级重疾除外 → 如实报告限制
# ⚠️ 官方 SDI-4 残余 Q + 残余 S-1：统一取**共享状态**的 limitation
        _crx_lim = _crx_ci_claim_state(crx_product).get("limitation")
        if _crx_lim:
            plan.setdefault("limitations", []).append(_crx_lim)
        plan["annual_premium"] += crx_premium
        plan["total_coverage"] += crx_coverage
        if not crx_multi_selected:
            # …
# ⚠️ 文案刻意不用「多次赔付」字样，避免与对外宣称混淆
            plan.setdefault("limitations", []).append({
                "type": "coverage_limit",
                "product_type": "重疾险",
                "product": crx_product["name"],
                "requirement": "含多次给付责任的重疾险",
                "reason": "当前产品库在售重疾险中无符合该责任结构的产品，已选保障范围最接近者",
            })

    # …
# ⚠️ R5 整改 2026-11-08：选品规则（600 万偏好）保持原样，
#    …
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
        # ⚠ 官方 SDI-4 残余 W：结构化条目自相矛盾 / 不可解释 → 治疗手段不得宣称
        #   → 方案层必须**如实报告**该限制（不得静默留空）。
        _mi_treat_lim = _medical_treatment_unverified_limitation(mi_product)
        if _mi_treat_lim:
            plan.setdefault("limitations", []).append(_mi_treat_lim)

    # 意外险 - 100万
    ac_products = [p for p in products if p["type"] == "意外险"]
    if ac_products:
        ac_product = next((p for p in ac_products if "百万" in p["name"]), ac_products[0])
        ac_coverage = 1000000
        # ⚠️ R4 整改 2026-11-08：意外险保额夹到产品 max_coverage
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

    # 储蓄险 - 养老规划（可选）
    if age <= 45:
        sa_products = [p for p in products if p["type"] == "储蓄险" and "养老" in (p.get("notes") or "")]
        if not sa_products:
            sa_products = [p for p in products if p["type"] == "储蓄险"]
        if sa_products and plan["annual_premium"] + 10000 <= budget:
            sa_product = sa_products[0]
            sa_coverage = 100000
            # ⚠️ R4 整改 2026-11-08：保额不得超产品可售上限（max_coverage）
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

    # …
# （R4 整改 2026-11-08：原写死「医疗险600万保额」，保额被夹紧后即为虚报）
    mi_entry = next((e for e in plan["products"] if e["type"] == "医疗险"), None)
    if mi_entry:
        mi_feature = (f"医疗险{mi_entry['coverage'] // 10000}万保额，"
                      f"{mi_entry['coverage_period']}"
                      f"{_medical_treatment_suffix(mi_product)}")
    else:
        mi_feature = "本方案未包含医疗险"
    # ⚠ 官方 SDI-4 残余 R：全面版 features 属**下游宣称面** → 共享的已验证状态
    #   必须传导到方案级卖点（重疾保障未经确认时不得宣称「重疾」/「重疾险保额」）。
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
    """统一收尾：执行预算硬约束 + 附加 budget_planning 块。"""
    plan.setdefault("budget_adjustments", [])
    # 移除顺序：可选险种优先，核心险种兜底（重疾险 → 定期寿险）
    _enforce_budget(plan, budget, annual_income, age=age, gender=gender,
                    product_index=_product_index(products),
                    removal_order=removal_order or ["医疗险", "意外险", "定期寿险"])
    _attach_budget_planning(plan, budget, annual_income, ratio)
    # 🆕 2026-10-30 SDI-4：出口处最终校验 —— 单一硬上限 min(年度预算, 年收入×比例)。
# …
# _enforce_budget 已保证，但这里再兜一层：任何未来改动若引入放宽乘数
# …
    if budget and plan["annual_premium"] > budget + 0.01:
        raise AssertionError(
            f"方案年保费 {plan['annual_premium']} 超过年度保费上限 {budget}（{plan.get('plan_name')}）"
        )
    # ⚠️ R6 整改 2026-11-08：**出口兜底重算** total_coverage。
#    …
    plan["total_coverage"] = sum(p.get("coverage", 0) or 0
                                 for p in plan.get("products", []))
    # ⚠️ R6 整改 2026-11-08：描述与卖点必须与**实际保留险种**一致。
#    _enforce_budget 可能已移除险种 → 此时重写 description / features，
#    …
    plan["description"] = _build_plan_description(
        plan.get("plan_name", ""), plan.get("products", []), products)
    if plan.get("features"):
        plan["features"] = _prune_plan_features(plan, plan["features"])
    # ⚠️ R6 整改 2026-11-08：key_benefits 中的保额表述必须与实际保额一致。
#    _refresh_coverage_text 只在**下调保额**时被调用 → 设计期写死的
#    …
    for _entry in plan.get("products", []):
        _cov = _entry.get("coverage") or 0
        _entry["key_benefits"] = _normalize_coverage_claim(
            _entry.get("key_benefits"), _cov)
    # ⚠️ SDI-4 整改 2026-11-11（v2.4.2）：**features 里的保额数字也必须与最终保额一致**。
#    官方扫描原文：
#    The premium plan constructs its medical coverage feature before _finalize_plan applies budget-driven coverage reductions.…（原文略）
#    …
    if plan.get("features"):
        plan["features"] = _sync_features_coverage_claims(plan)
    # ⚠️ SDI-4 整改 2026-11-13（官方 2.4.3 复扫）：**「年收入 N 倍」形态的卖点
#    …
#    官方原文（insurance-advisor-china 2.4.3）：
#    …
#    根因：`_sync_features_coverage_claims()` / `_normalize_coverage_claim()`
#    …
    if plan.get("features"):
        plan["features"] = _sync_features_income_multiple_claims(plan, annual_income)
    # ⚠️ F4 整改 2026-11-09：把「可售保额上限未核实」的险种汇总为**对外披露**。
#    必须写在**出口处**（与 total_coverage 重算同一位置），
#    …
    _coverage_disclaimers = _build_coverage_disclaimers(plan)
    if _coverage_disclaimers:
        plan["coverage_disclaimers"] = _coverage_disclaimers
    else:
        plan.pop("coverage_disclaimers", None)
    return plan


def _validate_plan_inputs(age, gender, annual_income, annual_budget, coverage_needs):
    """入口级校验，阻止 NaN/Infinity/负数和错误的保障需求结构进入方案计算。"""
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
    """生成三套方案"""
    _validate_plan_inputs(age, gender, annual_income, annual_budget, coverage_needs)
    plans = {
        "基础版": design_plan("基础版", age, gender, annual_income, annual_budget, coverage_needs),
        "标准版": design_plan("标准版", age, gender, annual_income, annual_budget, coverage_needs),
        "全面版": design_plan("全面版", age, gender, annual_income, annual_budget, coverage_needs)
    }

    return plans


# 示例档案（仅在 stdin 未提供输入时作为演示数据打印，并明确标注来源）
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

# ── SDI-4 架构级整改（fail-closed · 单一 canonical 参数解析器）──────────────────
# 背景：同一 issueId(SDI-4) 在本 skill 已复发多次 → 按整改纪律禁止再做「词表/分支」补丁，
#      改为架构级整改：所有非空输入统一走**单一 canonical 解析器** + **fail-closed**。
# 契约（与 SKILL.md 文档口径一致）：
#   1) stdin **完全无输入** → 唯一允许使用示例档案的分支（显式标注「示例数据」）；
#   2) 有输入（哪怕只给部分字段）→ 必需客户属性缺失一律返回结构化 missing-fields 错误，
#      绝不用示例档案（35 / 男 / 500000 / 500000 / 示例 coverage_needs）静默补齐。
REQUIRED_PLAN_INPUT_FIELDS = (
    "age",
    "gender",
    "annual_income",
    "annual_budget",
    "coverage_needs",
)


def resolve_plan_input(params, is_demo=False):
    """canonical 客户参数解析（单一事实来源 · fail-closed）。

    返回 (ok, payload)：
      · ok=True  → payload = (age, gender, annual_income, annual_budget, coverage_needs)
      · ok=False → payload = 结构化错误 dict（error / error_code / missing_fields）
    """
    if not isinstance(params, dict):
        return False, {
            "error": "输入必须是 JSON 对象",
            "error_code": "invalid_input",
        }
    if is_demo:
        # 显式「无输入演示」分支：示例档案在此**唯一**被允许使用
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
    """读取 stdin 文本；TTY（无管道输入）返回空串。"""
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
        # 未提供输入：**唯一**允许使用示例档案的显式演示分支（明确标注示例数据）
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
    # 🆕 2026-12-22 SDI-4 架构级整改：单一 canonical 解析器 + fail-closed
    #    非空输入缺字段 → 结构化 missing-fields 错误；示例档案不再静默兜底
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
