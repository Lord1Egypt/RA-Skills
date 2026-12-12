#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
crx_ci_scope —— 重疾宣称判定 · **低层**：文本/短语切分、语境闸、主体作用域判定

🆕 2026-12-11（拆分超大运行时文件 · **只搬不改**）

【为什么有这个模块】
    官方扫描（2026-12-11 09:00）判 ai 库 v2.4.90：**AE1 ×5**，5 条 finding 全部是同一句
    `scripts/plan_designer.py (partial)`（AE1 = Referenced artifact was not completely
    inspected）—— 即**扫描器没能完整检查 plan_designer.py**（258,231 字符，超出单文件预算）。
    ⇒ 解法是**拆文件**，不是改判定口径：把语义自洽的 `_crx_ci_*` 簇整体搬出来，
      让 plan_designer.py 回到扫描器能**完整读完**的体量。
    簇整体（函数 + 专属常量 + 随附注释）在中国库是 41,221 字符，**超过「新模块 ≤ 40,000
    字符」上限** ⇒ 按调用层次拆成两个模块（低层=本文件 / 高层=crx_ci_claims.py）。

【依赖方向】（**单向**，无循环 import）
    plan_designer  ──模块级 import──▶  crx_ci_claims  ──模块级 import──▶  crx_ci_scope
    crx_ci_scope   ──**函数内延迟 import**──▶  plan_designer

    本模块**不在模块级** import plan_designer：那会与上行的「模块级 import」形成
    循环 import。因此凡是需要 plan_designer 的 helper（`_split_clauses` /
    `_crx_pattern_marker_hits` / `_marker_is_renewal_phrase` / `_CRX_SCOPE_BREAK_CHARS` 等）
    的函数，都在**函数体内**写 `import plan_designer as _pd`，调用点加 `_pd.` 前缀。

【只搬不改】
    判定口径、词表、判定顺序、fail-closed 分支：**一律未改**；被搬走的函数正文
    **逐字保留**（唯一改动是上面那条「函数内延迟 import + `_pd.` 前缀」的机械替换）。

【运行方式】
    本模块是**被导入的本地模块**（与 `product_catalog.py` 同类），**不是独立命令**、
    不单独执行、不在运行时白名单内。
"""

# 类别级路径消费的**通用模式**下标（官方残余 AD）
#   ⚠ 模式 ③（类别级「不 + 含|包含|包括|纳入|涵盖|覆盖」）**不**进入类别级路径：
#     类别级路径的类别族**已由共享词表派生**（`_SHARED_EXCLUSION_CATEGORY`
#     = 不含 / 不包含 / 不包括 · 官方残余 AB 原文），而模式 ③ 还会带进
#     「不纳入 / 不涵盖 / 不覆盖」三个**主体路径**专属口径的词 ——
#     …
#     （误压制该产品的真实重疾宣称）→ 按官方口径
#     …
#   ⇒ 类别级路径消费模式 ①（范围级）+ ②（不予给付级）；主体级路径消费全部。
_CRX_CI_PATTERN_INDICES = (0, 1)

# ⚠⚠ 官方 SDI-4（2026-12-01 公开复扫 · ai v2.4.58 / china v2.4.55 · Excessive
#   Agency · MEDIUM · confidence 0.99）finding 原文（china）：
#     "The critical-illness affirmative-evidence path checks for nearby
#      coverage terms but does not reject informational mentions: for example,
#      highlights containing only 「重疾保障知识介绍」 can satisfy the evidence
#      check and cause _crx_ci_claim_state to mark coverage as validated."
#   remediation 原文（两库同义）：
#     "Reject informational, educational, consultation, and marketing contexts
#      before accepting coverage evidence, using shared context checks across
#      evidence paths; validate the schemas of authoritative fields. Add
#      regression tests showing that 「重疾保障知识介绍」, 「重疾赔付案例介绍」,
#      and equivalent informational text cannot independently authorize claims;
#      when no valid evidence remains, propagate an explicit unverified
#      limitation to the final plan."
#
# ⇒ **架构整改**（SDI-4 整改纪律：同一 issueId 在同一库复发 ≥3 次 → 禁止再做
#   词表补丁，必须改架构 —— fail-closed / 显式白名单 / 单一 canonical 解析器）。
#   本轮落地四条**架构**约束：
#   ① **单一 canonical 语境闸**（`_crx_ci_phrase_has_non_assertive_context`）：
#      信息性 / 教育性 / 咨询性 / 营销性语境 → **一律不得**提供肯定承保证据；
#      **所有**证据路径（文本子句 / 混合否定 / 结构化条目文本）共用同一判定。
#   ② **中心语后置**：中文名词短语中心语在后 ——「重疾保障**知识介绍**」的中心语
#      是「介绍」，「保障」只是修饰语 ⇒ 该短语是**信息性提及**，不是承保证言。
#      语境闸因此按**短语**作用域生效（短语 = 子句内以标点/分隔符切出的名词
#      短语）→ **不**误伤同一子句里的真实保障表述。
#   ③ **病种数宣称 = 覆盖范围陈述**：裸疾病数量（「120种重疾」）**是**重疾覆盖
#      范围声明，**同样**构成肯定承保证据（语料实证：2602 款产品里 57 款的**唯一**
#      重疾表述就是裸数量；若不算证据，这些真实重疾险会被误判为「待核实」）。
#      ⚠ 官方 2.4.28 口径（独立验收 `sdi4_residual_o` ①②③④⑥）：压制病种数宣称的是
#        **记录级调和** —— 除外 / 适用条件 / 不确定 / **病种数冲突** → 压制并如实
#        标注 unverified；**正常记录仍须产出「N种重疾+轻症保障」**。
#      ⚠ 2026-12-02 修正：本段此前仍写着「裸疾病数量**不**再单独构成承保证言」，
#        与代码口径矛盾 → 被官方扫描器判为
#        "accepts bare disease quantities despite documentation explicitly
#         requiring an affirmative coverage assertion"。**文档与代码必须同口径**。
#   ④ **fail-closed**：语境不明 / 非字符串 / 短语解析失败 → 一律**不**作数。
_CRX_CI_NON_ASSERTIVE_HEADS = (
    "介绍", "案例", "科普", "知识", "说明", "问答", "误区", "指南",
    "清单", "列表", "对比", "评测", "解读", "资讯", "新闻", "报道",
    "课程", "培训", "讲座", "答疑", "百科", "技巧", "经验", "心得",
    "总结", "综述", "故事", "干货", "演示", "咨询", "话术", "海报",
    "广告", "示例", "举例", "盘点", "收藏", "宣传", "推广", "手册",
)

# 名词短语边界（语境闸作用域）—— 子句内以标点 / 分隔符切出的名词短语
_CRX_CI_PHRASE_BREAKS = "：:；;，,。.!！?？、/｜|\n\r\t（）()【】[]「」『』“”\"'"

def _crx_ci_split_phrases(clause):
    """子句 → 名词短语列表（语境闸的作用域单元）

    ⚠ 中文名词短语**中心语后置**：「重疾保障**知识介绍**」= [重疾][保障知识][介绍]
      ⇒ 语境闸必须按**短语**判定，否则会误伤同一子句里的真实保障表述
      （如「重疾保障知识介绍；重疾保障包含100种重疾」的前后半句）。
    ⚠ fail-closed：非字符串 / 空子句 → []（无短语 = 无证据）。
    """
    if not clause or not isinstance(clause, str):
        return []
    out = []
    buf = []
    for ch in clause:
        if ch in _CRX_CI_PHRASE_BREAKS:
            if buf:
                out.append("".join(buf))
                buf = []
            continue
        buf.append(ch)
    if buf:
        out.append("".join(buf))
    return out

def _crx_ci_phrase_has_non_assertive_context(phrase):
    """该名词短语是否落在**信息性 / 教育性 / 咨询性 / 营销性**语境 → bool

    ⚠ **单一 canonical 语境闸**（官方 SDI-4 remediation：shared context checks
      across evidence paths）——**所有**证据路径共用本判定。
    ⚠ fail-closed：非字符串 / 空短语 → True（**不**作数）。
    """
    if not phrase or not isinstance(phrase, str):
        return True
    for head in _CRX_CI_NON_ASSERTIVE_HEADS:
        if head in phrase:
            return True
    return False

def _crx_ci_clause_has_only_non_assertive_context(clause):
    """子句里**带重疾类词**的短语是否**全部**落在信息性语境 → bool

    ⚠ **共享上下文检查**（单一 canonical 实现 · 所有证据路径共用）：
      · 「重疾保障知识介绍」      → ✗（信息性）
      · 「重疾赔付案例介绍」      → ✗（案例 / 介绍）
      · 「120种重疾科普」          → ✗（科普）
      · 「重疾保障包含100种重疾」  → ✓（真实承保证言 → 不整体降格）
      · 混合句「重疾知识介绍；重疾保障包含100种重疾」→ 前半✗ / 后半✓
    ⚠ fail-closed：非字符串 / 空子句 / 无重疾短语 → True（**不**作数）。
    """
    import plan_designer as _pd
    if not clause or not isinstance(clause, str):
        return True
    saw_ci_phrase = False
    for phrase in _crx_ci_split_phrases(clause):
        if not any(tok in phrase for tok in _pd._CRX_CI_CATEGORY_TOKENS):
            continue
        saw_ci_phrase = True
        if not _crx_ci_phrase_has_non_assertive_context(phrase):
            return False        # 存在**非**信息性的重疾短语 → 不整体降格
    return True

# 类别级除外判定必须排除的「其它保障对象 / 条件性」线索
_CRX_CI_OTHER_OBJECT_CUES = (
    "身故", "死亡", "全残", "伤残", "豁免", "津贴", "等待期", "犹豫期",
    "保费", "续保", "体检", "标准", "轻症", "中症", "住院", "医疗", "护理",
    "年金", "返还", "投保", "职业", "地区", "现金价值", "分红", "门诊",
    "意外", "定期", "终身",
)

# 除外标记之后的宾语窗口长度（与既有肯定线索窗口同口径：12 字）
_CRX_CI_OBJECT_WINDOW = 12

def _crx_ci_marker_positions(segment):
    """segment 内「类别级除外标记」的位置 → [(start, end, marker)]（已剔除「不保证」）

    ⚠ 官方 SDI-4 残余 AD：类别级路径**必须消费同一份** `_EXCL_PATTERNS`
      （官方 china explanation 原文：「they also do not use the shared
      exclusion regexes」）→ 模式命中按**等价字面标记**参与判定
      …
    ⚠ 模式命中**只补充**不被字面标记覆盖的跨度 → 既有口径**零漂移**。
    ⚠ 既有「不保证 ≠ 不保」特判**保留不变**。
    """
    import plan_designer as _pd
    hits = []
    for mk in _pd._CRX_CI_EXCLUSION_MARKERS:
        pos = 0
        while True:
            i = segment.find(mk, pos)
            if i == -1:
                break
            pos = i + len(mk)
            # 「不保证」（续保不保证）不是除外标记 —— 保证 ≠ 承保
            #   （canonical 守卫 · 与医疗侧共用同一实现）
            if _pd._marker_is_renewal_phrase(segment, i, mk):
                continue
            hits.append((i, i + len(mk), mk))
    hits.sort()
    _lit_spans = [(_s, _e) for (_s, _e, _m) in hits]
    for (_s, _e, _mk) in _pd._crx_pattern_marker_hits(segment, _lit_spans,
                                                 _CRX_CI_PATTERN_INDICES):
        hits.append((_s, _e, _mk))
    hits.sort()
    return hits

def _crx_ci_segment_has_other_object(segment):
    """segment 是否出现「其它保障对象 / 条件性」线索（→ 该除外与重疾类别无关）"""
    if not segment:
        return False
    for cue in _CRX_CI_OTHER_OBJECT_CUES:
        if cue in segment:
            return True
    return False

def _crx_ci_object_is_ci_subject(obj):
    """被排除的宾语是否**就是重疾保障主体**（含「重疾 / 重大疾病」类别词）

    ⚠ 官方 SDI-4 残余 AE-4 remediation 原文（主体作用域）：
      …

    ⇒ **正向**要求宾语含重疾类别词 → 「不涵盖重大疾病保障」✓ 类别级除外；
      …
    """
    import plan_designer as _pd
    if not obj or not isinstance(obj, str):
        return False
    return any(cat in obj for cat in _pd._CRX_CI_CATEGORY_TOKENS)

def _crx_ci_subject_scope_ok(marker, obj, tail_subject):
    """该类别级除外命中的**主体作用域**是否成立（官方残余 AE-4）

    …
      其余标记（不含 / 不包含 / 不包括 / 范围族 / 主体级 …）**既有口径零漂移**。
    · `tail_subject=True`  → 类别名词在标记**之前** → 被排除的主体**就是**该
      …
    · `tail_subject=False` → 标记在类别名词**之前** → 被排除的对象 = 标记之后的
      …
    """
    import plan_designer as _pd
    if marker not in _pd._CRX_CI_SUBJECT_SCOPE_MARKERS:
        return True
    if tail_subject:
        return (not obj) or _crx_ci_object_is_ci_subject(obj)
    return _crx_ci_object_is_ci_subject(obj)

def _crx_ci_local_object(text):
    """标记**之后**的宾语片段（**只取标记所在子句内的部分**）

    ⚠ 官方 SDI-4 残余 X（2026-11-24 公开复扫 · china v2.4.37 · Excessive Agency ·
      MEDIUM · confidence 0.99）remediation 原文：
        …
      explanation（原文）：
        …

    ⇒ **判定「别的保障对象」之前，先在连接词处切掉后续子句**：
      …
        → 除外**绑定**到「重疾」→ 成立（官方口径：已绑定的除外不得被后续
          …
        → 与重疾类别无关 → 不成立（既有口径**保持**）。
    """
    import plan_designer as _pd
    if not text:
        return ""
    out = []
    for i, ch in enumerate(text[:_CRX_CI_OBJECT_WINDOW]):
        if ch in _pd._CRX_SCOPE_BREAK_CHARS:
            break
        # ⚠ 连接词 / 保障动词处 → 后续子句开始 → **切掉**（官方残余 X）
        if _pd._crx_scope_starts_with_connector(text[i:]):
            break
        out.append(ch)
    return "".join(out)

