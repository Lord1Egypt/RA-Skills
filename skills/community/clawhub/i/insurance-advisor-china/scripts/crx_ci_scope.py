""

_CRX_CI_PATTERN_INDICES = (0, 1)

_CRX_CI_NON_ASSERTIVE_HEADS = (
    "介绍", "案例", "科普", "知识", "说明", "问答", "误区", "指南",
    "清单", "列表", "对比", "评测", "解读", "资讯", "新闻", "报道",
    "课程", "培训", "讲座", "答疑", "百科", "技巧", "经验", "心得",
    "总结", "综述", "故事", "干货", "演示", "咨询", "话术", "海报",
    "广告", "示例", "举例", "盘点", "收藏", "宣传", "推广", "手册",
)

_CRX_CI_PHRASE_BREAKS = "：:；;，,。.!！?？、/｜|\n\r\t（）()【】[]「」『』“”\"'"

def _crx_ci_split_phrases(clause):
    ""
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
    ""
    if not phrase or not isinstance(phrase, str):
        return True
    for head in _CRX_CI_NON_ASSERTIVE_HEADS:
        if head in phrase:
            return True
    return False

def _crx_ci_clause_has_only_non_assertive_context(clause):
    ""
    import plan_designer as _pd
    if not clause or not isinstance(clause, str):
        return True
    saw_ci_phrase = False
    for phrase in _crx_ci_split_phrases(clause):
        if not any(tok in phrase for tok in _pd._CRX_CI_CATEGORY_TOKENS):
            continue
        saw_ci_phrase = True
        if not _crx_ci_phrase_has_non_assertive_context(phrase):
            return False
    return True

_CRX_CI_OTHER_OBJECT_CUES = (
    "身故", "死亡", "全残", "伤残", "豁免", "津贴", "等待期", "犹豫期",
    "保费", "续保", "体检", "标准", "轻症", "中症", "住院", "医疗", "护理",
    "年金", "返还", "投保", "职业", "地区", "现金价值", "分红", "门诊",
    "意外", "定期", "终身",
)

_CRX_CI_OBJECT_WINDOW = 12

def _crx_ci_marker_positions(segment):
    ""
    import plan_designer as _pd
    hits = []
    for mk in _pd._CRX_CI_EXCLUSION_MARKERS:
        pos = 0
        while True:
            i = segment.find(mk, pos)
            if i == -1:
                break
            pos = i + len(mk)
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
    ""
    if not segment:
        return False
    for cue in _CRX_CI_OTHER_OBJECT_CUES:
        if cue in segment:
            return True
    return False

def _crx_ci_object_is_ci_subject(obj):
    ""
    import plan_designer as _pd
    if not obj or not isinstance(obj, str):
        return False
    return any(cat in obj for cat in _pd._CRX_CI_CATEGORY_TOKENS)

def _crx_ci_subject_scope_ok(marker, obj, tail_subject):
    ""
    import plan_designer as _pd
    if marker not in _pd._CRX_CI_SUBJECT_SCOPE_MARKERS:
        return True
    if tail_subject:
        return (not obj) or _crx_ci_object_is_ci_subject(obj)
    return _crx_ci_object_is_ci_subject(obj)

def _crx_ci_local_object(text):
    ""
    import plan_designer as _pd
    if not text:
        return ""
    out = []
    for i, ch in enumerate(text[:_CRX_CI_OBJECT_WINDOW]):
        if ch in _pd._CRX_SCOPE_BREAK_CHARS:
            break
        if _pd._crx_scope_starts_with_connector(text[i:]):
            break
        out.append(ch)
    return "".join(out)

