# -*- coding: utf-8 -*-
"""scanner — 扫描引擎（v5.50.0 重构三期·拆分一期）：scan 主链自 hxt_core 拆出。

职责单一：全量扫描（scan/scan_md/scan_sections/scan_chunked）+ 结构统计
（_structural_stats）+ 评分（_score/LEVEL_* 阈值）+ 文本基元（分句/语言识别/
术语守卫）。hxt_core 保留同名薄包装再导出——api 契约零变化（scripts/tests
仍一律 `hxt_core.scan` 调用）。行为等价硬闸 = goldset 逐字段 + 全量电池 +
calibrate --sweep 人稿零触发 + golden B1-B6。
断言迁移纪律（playbook §三.2）：随本拆分，发布件中指向 hxt_core 的
「节奏均一信号」「zh_aifreq」两断言同轮迁至本文件。
依赖仅 patterns_loader/density（无 hxt_core 反向依赖，无环）。
"""
import re
import time

from density import DENSITY_THRESHOLDS
from patterns_loader import load_patterns, load_user_guards

from _sections_block import (_SECTION_PATTERNS, _is_heading_line,  # noqa: F401
                         _normalize_heading)

# markdown 结构正则（strip_markdown 用）
_MD_CODE_FENCE_RX = re.compile(r"```.*?```", re.S)
_MD_TABLE_ROW_RX = re.compile(r"^\|.*\|$", re.M)
_MD_HEAD_RX = re.compile(r"^#{1,6}\s*", re.M)
_MD_UL_RX = re.compile(r"^\s*[-*+]\s+", re.M)
_MD_OL_RX = re.compile(r"^\s*\d+\.\s+", re.M)
_MD_BOLD_RX = re.compile(r"\*\*([^*]+)\*\*")

# ---------------------------------------------------------------------------
# 语言识别与基础切分
# ---------------------------------------------------------------------------

_CJK_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]")

def cjk_ratio(text):
    if not text:
        return 0.0
    return len(_CJK_RE.findall(text)) / max(1, len(text))


def detect_language(text):
    """返回 'zh' | 'en' | 'mix'（两类字符都显著的混合文本，两种词库都扫）。"""
    r = cjk_ratio(text)
    if r < 0.05:
        return "en"
    if r > 0.45:
        return "zh"
    return "mix"


def split_sentences(text):
    """中英混合分句。按 。！？；!?; 与英文句号+空白切分（小数点后无空白不切），保留非空句。"""
    parts = re.split(r"(?<=[。！？；!?;])\s*|(?<=\.)\s+|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


def count_units(text, lang):
    """评分单元：英文=单词数；中文=汉字数/2（量纲对齐，500字≈250词）。"""
    if lang == "zh":
        return max(1, len(_CJK_RE.findall(text)) / 2.0)
    words = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
    en_share = 1.0 - cjk_ratio(text)
    return max(1.0, len(words) * max(0.35, en_share) + len(_CJK_RE.findall(text)) / 2.0 * 0.5)


# ---------------------------------------------------------------------------
# 术语保护（学术正当用法白名单）
# ---------------------------------------------------------------------------

def guard_hit(hit_text, before="", after="", guards=None):
    """判断一次词库命中是否属于正当用法（应豁免）。

    guards: patterns_xx.json 里的 term_guards 列表，每项：
      {"term": "landscape", "allow_before": ["mutational", ...], "allow_after": [...]}
    before/after 是命中词左右各 ~30 字符的上下文。
    """
    if not guards:
        return None
    low = hit_text.lower()
    before_low = before.lower()
    after_low = after.lower()
    for g in guards:
        if g.get("term", "").lower() != low:
            continue
        for w in g.get("allow_before", []):
            if re.search(re.escape(w.lower()) + r"[\u4e00-\u9fff\-]?\s*$", before_low):
                return w
        for w in g.get("allow_after", []):
            if re.search(r"^\s*[\u4e00-\u9fff\-]?\s*" + re.escape(w.lower()), after_low):
                return w
    return None


# ---------------------------------------------------------------------------
# 扫描引擎
# ---------------------------------------------------------------------------


# 人工核对过的中文连接词（用于连接词密度统计；不进替换词库）
_ZH_CONNECTORS = ["因此", "然而", "此外", "与此同时", "总之", "综上", "首先", "其次",
                  "最后", "另外", "同时", "并且", "而且", "不仅", "而且", "从而",
                  "进而", "由此可见", "换言之", "总的来说", "总而言之", "一方面", "另一方面"]
_EN_CONNECTORS = ["however", "moreover", "furthermore", "additionally", "in addition",
                  "therefore", "thus", "consequently", "nevertheless", "overall",
                  "in conclusion", "firstly", "secondly", "finally", "meanwhile"]


# 单次 scan 的墙钟预算（v2.4.0，stability 处方「显式超时」）：扫描内部在
# 词表/正则/统计三类阶段后检查时钟，超预算立即中止并给处置建议——
# 正常 50MB 上限内文件远用不满（78KB≈0.06s），预算只兜未知 pathological 输入。
SCAN_TIME_BUDGET = 120.0  # 秒



def strip_markdown(text):
    """剥离 markdown 结构标记（代码块/表格行/标题井号/列表符/粗体），返回 (正文, 结构统计)。

    表格行整行剥离——表格是数据不是散文；统计随报告单列（不计风格分）。"""
    stats = {"code_blocks": len(_MD_CODE_FENCE_RX.findall(text)),
             "table_rows": len(_MD_TABLE_ROW_RX.findall(text)),
             "headings": len(_MD_HEAD_RX.findall(text))}
    # v4.9.0 审计 P1：行数保持剥离——代码围栏/表格行按换行 1:1 置换为空行
    # （原实现整删+压缩空行+strip，.md 输入的命中行号相对原文系统性错位）
    def _keep_lines(m):
        return "\n" * m.group(0).count("\n")
    t = _MD_CODE_FENCE_RX.sub(_keep_lines, text)
    stats["table_rows"] = len(_MD_TABLE_ROW_RX.findall(t))
    t = _MD_TABLE_ROW_RX.sub(_keep_lines, t)
    stats["headings"] = len(_MD_HEAD_RX.findall(t))
    t = _MD_HEAD_RX.sub("", t)
    t = _MD_UL_RX.sub("", t)
    t = _MD_OL_RX.sub("", t)
    t = _MD_BOLD_RX.sub(r"\1", t)
    t = t.replace("|", "，")
    return t, stats



def scan_md(text, lang=None, profile="academic", source_ext=""):
    """markdown 感知扫描：结构剥离后扫描正文；结果附 md_struct 统计与
    md_stripped=True 标记（detect/pipeline/stylecheck/plan 对 .md 输入自动启用，
    --raw-markdown 可保留旧行为）。"""
    body, stats = strip_markdown(text)
    r = scan(body, lang=lang, profile=profile, source_ext=source_ext)
    r["md_stripped"] = True
    r["md_struct"] = stats
    return r





def _chunk_spans(text, max_chars=800_000, overlap=2000):
    """与 chunk_text 同一切点，返回 (start, end, ov_start) 三元组列表。

    ov_start 是本块与上一块之间 2000 字符重叠窗的起点（首块为 None，起点对齐
    到最近的段边界）。重叠窗让跨块边界的结构信号（排比正则、跨段句式）在下一块
    里完整重现——v2.2.0 分块口径的核心修正；scan_chunked 借此做总量守恒。"""
    if len(text) <= max_chars:
        return [(0, len(text), None)]
    spans = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_chars, n)
        if end < n:
            # 回退到最近的段落边界（\n\n 或 \n），找不到就硬切；
            # cut 须给本块留 ≥1000 字符，防「每行 1 字符」退化输入裂成海量小块
            cut = text.rfind("\n\n", start, end)
            if cut <= start + 1000:
                cut = text.rfind("\n", start + 1000, end)
            if cut > start + 1000:
                end = cut + 1
        ov_start = None
        if spans and start > 0:
            ov_start = max(start - overlap, 0)
            nl = text.find("\n", ov_start, start)
            if nl != -1 and nl + 1 < start:
                ov_start = nl + 1  # 对齐段边界，重叠窗落在自然段落语境里
            if ov_start >= start:
                ov_start = max(start - overlap, 0)
        spans.append((start, end, ov_start))
        start = end
    return spans


def chunk_text(text, max_chars=800_000):
    """超大文本按段落边界分块（v1.4.0 stability 处方）。

    分块使扫描内存峰值恒定（O(max_chars)）；合并去重由 scan_chunked 完成。
    verify.py 守卫不可分块（红线语义要求整文比对），此处只服务诊断扫描。
    """
    return [text[s:e] for s, e, _ in _chunk_spans(text, max_chars)]


def _merge_cat_counts(r, merged, weighted, sign=1):
    """把一次 scan 结果的类别计数并入 merged/weighted；sign=-1 用于重叠窗扣减。

    计数下探到 0 为止：重叠窗两端的骑缝信号可能造成极小负差，钳位防负数。"""
    for cid, c in r["categories"].items():
        m = merged.setdefault(cid, {"label": c["label"], "count": 0,
                                    "weight": 0.0, "samples": [],
                                    "auto_fixable": c["auto_fixable"]})
        m["count"] = max(0, m["count"] + sign * c["count"])
        m["weight"] = c["weight"]  # 同类同权
        # v4.7.0 审计 P1：可解释层 rationale 随合并搬运（>1MB 分块主路径不再丢依据）
        if c.get("rationale") and "rationale" not in m:
            m["rationale"] = c["rationale"]
        if sign > 0:
            for smp in c["samples"]:
                if smp not in m["samples"]:
                    m["samples"] = (m["samples"] + [smp])[:6]
        weighted[cid] = max(0.0, weighted.get(cid, 0.0)
                            + sign * c["weight"] * c["count"])


def scan_chunked(text, lang=None, profile="academic", source_ext="",
                 max_chars=800_000, overlap=2000, time_budget=None, degrade=False):
    """分块扫描（v2.2.0 重叠缝合口径）：各块独立 scan 后合并。

    degrade（v3.9.0 降级机制，stability 反馈「单块超时导致整体失败」）：
    True 时单块超时先以 2× 预算重试一次，仍超时则把该块标记为降级（跳过其
    命中、继续其余块），结果带 degraded_chunks=[{start,end,chars,retried}]，
    不再抛异常中止整体。False 保持 v2.2-3.8 行为（单块超时=整体 ValueError）。
    降级是「部分覆盖」而非完整扫描——调用方必须显著标注（detect/pipeline
    的报告与 --exit-verdict 均按 fail-closed 处理）。

    块间 2000 字符重叠窗让跨块边界的结构信号完整进入下一块；完全落在重叠窗内
    的命中会被相邻两块各计一次，通过「对重叠窗单独扫描一次并扣减」保持总量
    守恒（公式：合并 = Σ块 − Σ重叠窗）。节奏统计（句长变异系数等）改为在
    整文上直接计算，与整文扫描同口径。

    time_budget 为每块独立预算（k 块最坏 k×budget）；重叠窗扫描共用同预算。

    残余边界：恰好骑在重叠窗两端的信号仍可能少量偏差，报告会标注；
    这已比 v2.1.x 的无重叠口径（跨块信号整段漏检）显著改善。
    """
    time_budget = time_budget or SCAN_TIME_BUDGET
    spans = _chunk_spans(text, max_chars=max_chars, overlap=overlap)
    if len(spans) == 1:
        return scan(text, lang=lang, profile=profile, source_ext=source_ext,
                    time_budget=time_budget)
    merged = {}
    total_units = 0.0
    weighted = {}
    all_guards = []
    all_sug = {}
    degraded_chunks = []

    def _scan_or_degrade(segment, s, e, is_overlap):
        """单块扫描 + 降级（v3.9.0）：超时→2×预算重试一次→仍超时按 degrade
        处置（is_overlap 的重叠窗超时按无降级扫描处理——重叠窗只影响扣减，
        跳过它只是保守多计，不影响「继续跑完」）。返回结果 dict 或 None(降级)。"""
        # v4.9.0 行号换算：块样本的 L{行号} 直接对齐用户原文——
        # 基准 = 全文里块起点（或重叠窗起点）之前的换行数 + 1
        base = text.count("\n", 0, ov if (is_overlap is False and ov is not None) else s) + 1
        try:
            return scan(segment, lang=lang, profile=profile,
                        source_ext=source_ext, time_budget=time_budget,
                        base_line=base)
        except ValueError:
            if not degrade:
                raise
        try:
            return scan(segment, lang=lang, profile=profile,
                        source_ext=source_ext, time_budget=time_budget * 2)
        except ValueError:
            if is_overlap:
                return None
            degraded_chunks.append({"start": s, "end": e, "chars": e - s,
                                    "retried": True})
            return None

    for s, e, ov in spans:
        # 带重叠头扫描（v2.2.0 缝合核心）：块 i>0 从重叠窗起点开始，
        # 跨块骑缝信号在块内完整重现；随后对重叠窗 [ov:s] 单独扫描一次并扣减，
        # 抵消重叠区被相邻两块各计一次的重复量（公式：合并 = Σ(带重叠块) − Σ重叠窗）。
        r = _scan_or_degrade(text[ov if ov is not None else s:e], s, e, is_overlap=False)
        if r is not None:
            total_units += r["units"]
            _merge_cat_counts(r, merged, weighted, sign=1)
            _g_off = ov if ov is not None else s
            _g_base = text.count("\n", 0, _g_off) + 1
            for g in r["guards_applied"]:
                # v5.0.0 审计遗留收口：position 从块内相对坐标换算全文绝对坐标+行号
                g = dict(g)
                if isinstance(g.get("position"), int):
                    g["position"] = _g_off + g["position"]
                    g["line"] = _g_base + text.count("\n", _g_off, g["position"])
                all_guards.append(g)
            for su in r["suggestions"]:
                all_sug[su["from"]] = su
        # 重叠窗扣减仅在本块扫描成功时执行（v3.9.0 审计 P1）：块降级时其窗内
        # 特征从未被加过，再扣减会把上一块贡献的窗内特征静默清零（非保守漏检）
        if r is not None and ov is not None:
            ro = _scan_or_degrade(text[ov:s], s, e, is_overlap=True)
            if ro is not None:
                total_units = max(0.0, total_units - ro["units"])
                _merge_cat_counts(ro, merged, weighted, sign=-1)
    if degraded_chunks and len(degraded_chunks) == len(spans):
        # 全部分块超时（含 2× 重试）——没有可报告的内容，部分覆盖的降级语义
        # 不成立，响亮失败（fail-closed）比输出空报告诚实
        raise ValueError(
            "全部分块扫描超时（预算 %.0f 秒，已自动以 2× 预算重试仍未恢复）——"
            "文件可能过大或内容病态，请按章节拆分后分节处理，或调大 --step-timeout"
            % time_budget)
    pts = sum(weighted.values())
    critical = any(k.startswith(("model_artifact", "chatbot", "cutoff")) and c["count"]
                   for k, c in merged.items())
    all_sents = split_sentences(text)
    eff_lang = lang or detect_language(text)  # v4.2.0 评测 P1：>800k auto 模式不再硬编码 zh
    # v4.6.0 审计 P1：评分入参此前仍硬编码 zh（连接词统计/_LANG_K 归一化双失真，
    # EN 大文件跨 1M 阈值 score 虚增 39 分实测）——stats/_score 与返回字段统一吃 eff_lang
    stats = _structural_stats(text, all_sents, eff_lang)
    stats["notes"].append(
        "超大文本已自动分块（%d 块，块间 2000 字符重叠缝合）——跨块边界信号已缝合，"
        "恰骑重叠窗两端的极端信号仍可能少量偏差" % len(spans))
    if degraded_chunks:
        missed = sum(c["chars"] for c in degraded_chunks)
        cov = 100.0 * (1.0 - missed / max(1, len(text)))
        stats["notes"].append(
            "⚠ 降级：%d 块超时未评分（重试未恢复），本报告实际覆盖约 %.0f%% 正文——"
            "缺失块内特征可能漏检，勿当完整报告使用" % (len(degraded_chunks), cov))
    score, level, _ = _score(pts, stats, total_units, merged, eff_lang)
    return {
        "lang_detected": eff_lang,
        "lang": eff_lang,
        "profile": profile,
        "score": score,
        "level": level,
        "critical_hit": critical,
        "units": round(total_units, 1),
        "sentences": len(all_sents),  # v2.8.0 修复：整文分句计数（原为 None → detect %d 崩溃）
        "categories": merged,
        "guards_applied": all_guards,
        "stats": stats,
        "suggestions": list(all_sug.values())[:12],
        "chunked": len(spans),
        "degraded_chunks": degraded_chunks,
        "honest_note": "本地启发式风格特征评分，非任何官方检测分数",
    }



def detect_sections(text):
    """识别学术论文结构（IMRaD 及中文学位论文常见章节）。

    返回 [(section_key, start, end)]；无法识别的部分归入 "body"。
    标题行判定：模式命中且该行较短（≤40 字符，排除正文句）。
    口径（v1.7.0）：同名章节只取首现区间；支持编号式标题（1 引言/2. Methods）；
    口径（v2.2.0）：支持 markdown 标题（## 摘要）与整行加粗标题（**方法**）。
    """
    sections = []
    lines = text.split("\n")
    offset = 0
    marks = []
    for ln in lines:
        # 偏移逐行推进（v2.2.0 修正：原实现把 += 放在 continue 之后，
        # 非标题行不推进 → 章节切点整体漂移，scan_sections 错位切分）
        offset += len(ln) + 1
        stripped = ln.strip()
        if not _is_heading_line(stripped):
            continue
        norm, _ = _normalize_heading(stripped)
        for key, rx in _SECTION_PATTERNS:
            if rx.match(norm):
                marks.append((key, offset - len(ln) - 1))
                break
    if not marks:
        return [("body", 0, len(text))]
    seen = {}
    for key, pos in marks:
        if key not in seen:
            seen[key] = pos
    order = sorted(seen.items(), key=lambda kv: kv[1])
    result = []
    if order[0][1] > 0:
        result.append(("preamble", 0, order[0][1]))
    for i, (key, pos) in enumerate(order):
        end = order[i + 1][1] if i + 1 < len(order) else len(text)
        if end > pos:
            result.append((key, pos, end))
    return result


def scan_sections(text, lang=None, profile="academic", source_ext="", lexicon=None):
    """章节感知扫描：分章节独立 scan，按章节性质加权。

    方法/结果段的固定句式是文体常态，特征分降权（方法 ×0.5、结果 ×0.7）；
    摘要/引言/讨论全权重；参考文献不扫描。"""
    SECTION_LABEL = {"abstract": "摘要", "introduction": "引言", "methods": "方法",
                     "results": "结果", "discussion": "讨论", "conclusion": "结论",
                     "references": "参考文献", "preamble": "题引", "body": "正文"}
    SECTION_W = {"methods": 0.5, "results": 0.7}
    secs = detect_sections(text)
    out_sections = []
    wsum, ssum = 0.0, 0.0
    any_critical = False
    for key, start, end in secs:
        if key == "references":
            out_sections.append({"key": key, "label": SECTION_LABEL.get(key, key),
                                 "score": None, "level": "-", "chars": end - start})
            continue
        seg = text[start:end]
        if not seg.strip():
            continue
        w = SECTION_W.get(key, 1.0)
        r = scan(seg, lang=lang, profile=profile, source_ext=source_ext, lexicon=lexicon)
        any_critical = any_critical or bool(r["critical_hit"])
        out_sections.append({"key": key, "label": SECTION_LABEL.get(key, key),
                             "score": r["score"], "level": r["level"],
                             "critical": bool(r["critical_hit"]),
                             "chars": end - start})
        wsum += w
        ssum += r["score"] * w
    overall_score = int(round(ssum / wsum)) if wsum else 0
    # critical 硬特征不参与加权平均（方法段降权/短段折减都不许稀释它）：
    # 任一章节命中模型残留 → 综合档位直接拉到极高（与整文 _score 口径一致）
    if any_critical:
        overall_score = max(overall_score, 88)
    if overall_score >= LEVEL_MAX_THRESHOLD:
        level = "极高"
    elif overall_score >= LEVEL_HIGH_THRESHOLD:
        level = "高"
    elif overall_score >= LEVEL_MID_THRESHOLD:
        level = "中"
    else:
        level = "低"
    present = {k for k, _, _ in secs}
    missing = [k for k in ("abstract", "introduction", "methods", "results", "discussion")
               if k not in present]
    return {"overall_score": overall_score, "overall_level": level,
            "critical_hit": any_critical,
            "sections": out_sections, "missing_sections": missing}



AUTO_FIXABLE = {"model_artifact_zh", "model_artifact_en", "chatbot_zh", "chatbot_en",
                "cutoff_zh", "cutoff_en", "zh_punct", "en_filler", "markdown"}



def scan(text, lang=None, profile="academic", source_ext="",
         time_budget=SCAN_TIME_BUDGET, base_line=1, lexicon=None):
    """全量扫描。返回结构化 dict：
    {
      lang, score, level, critical_hit, units, sentences,
      categories: {cat_id: {label, count, weight, samples: [...]}},
      guards_applied, stats, suggestions, hints?
    }
    time_budget: 墙钟预算秒（v2.4.0）；超时抛 ValueError 带处置建议。
    base_line: 行号基准（v4.9.0 分块换算入口——scan_chunked 各块传其在全文
    中的起始行号，命中样本的 L{行号} 直接对齐用户原文；单稿调用恒 1）。
    """
    if lang not in ("zh", "en", "mix", None):
        raise ValueError("lang 参数只接受 zh/en/mix/None（省略则按文本自动判断）")
    if profile not in ("academic", "general"):
        raise ValueError("profile 必须是 academic（默认，论文口径）或 general（非学术文本）")
    t0 = time.monotonic()

    # 命中定位（v4.9.0）：换行位置预计算 + bisect 行号——样本带 L{行号}，
    # 大文本 O(命中数×log n) 而非逐命中 O(n) 全扫
    import bisect as _bisect
    _nl, _pos = [], text.find("\n")
    while _pos >= 0:
        _nl.append(_pos)
        _pos = text.find("\n", _pos + 1)

    def _line(pos):
        return base_line + _bisect.bisect_right(_nl, pos)

    def _tick(stage):
        if time_budget and (time.monotonic() - t0) > time_budget:
            raise ValueError(
                "扫描超时（预算 %.0f 秒，阶段：%s）——文件可能过大或内容病态，"
                "请拆分后分节处理" % (time_budget, stage))

    detected = detect_language(text)
    lang = lang if lang in ("zh", "en") else detected

    cats = {}
    guards_applied = []
    pts_acc = [0.0]  # 逐命中累计分：每类的存储 weight 仅作展示，评分必须逐条计权
    vocab_stats = {}  # word -> [hits, guarded]：改写建议必须排除被守卫豁免的词

    def add_cat(cat_id, label, weight, n, samples, count_points=True):
        c = cats.setdefault(cat_id, {"label": label, "count": 0, "weight": weight,
                                     "samples": [], "auto_fixable": cat_id in AUTO_FIXABLE})
        c["count"] += n
        if count_points:
            pts_acc[0] += weight * n
        else:
            c["weight"] = weight
        c["samples"] = (c["samples"] + samples)[:6]

    user_guards = load_user_guards()

    def scan_simple_list(key, cat_id, label, weight, pats):
        # chatbot/knowledge cutoff/model artifacts：内置设计=不做术语保护（无正当用法）；
        # v2.8.0：但接受【用户自 learn 的守卫】豁免——2026-10 二轮真实测试实锤
        # "Hope this helps" 是人类论坛高频用语（critical 误报 88 分），
        # learn_guards 固化后应能豁免。内置 term_guards 仍不参与 critical 类。
        for item in pats:
            for m in item["_re"].finditer(text):
                hit = m.group(0).strip()
                if user_guards:
                    g = guard_hit(hit, text[max(0, m.start() - 30):m.start()],
                                  text[m.end():m.end() + 30], user_guards)
                    if g:
                        guards_applied.append({"hit": hit, "guard": g, "position": m.start()})
                        continue
                add_cat(cat_id, label, weight, 1, ["L%d: %s" % (_line(m.start()), hit)])

    zh_pats = load_patterns("zh", extra=lexicon) if lang in ("zh", "mix") else None
    en_pats = load_patterns("en", extra=lexicon) if lang in ("en", "mix") else None

    # --- critical：模型残留 / 聊天客套 / 知识截止 ---
    for pats, tag in ((zh_pats, "zh"), (en_pats, "en")):
        if not pats:
            continue
        scan_simple_list("model_artifacts", "model_artifact_%s" % tag,
                         "模型残留 bug" if tag == "zh" else "model artifacts", 3.0,
                         pats["model_artifacts"])
        scan_simple_list("chatbot_artifacts", "chatbot_%s" % tag,
                         "聊天客套/免责声明" if tag == "zh" else "chatbot artifacts", 3.0,
                         pats["chatbot_artifacts"])
        scan_simple_list("knowledge_cutoff", "cutoff_%s" % tag,
                         "知识截止声明" if tag == "zh" else "knowledge cutoff", 3.0,
                         pats["knowledge_cutoff"])

    # --- 词表类（带术语保护） ---
    guards_zh = zh_pats.get("term_guards", []) if zh_pats else []
    guards_en = en_pats.get("term_guards", []) if en_pats else []

    def scan_vocab(pats, guards, cat_id, label, zh_mode):
        if not pats:
            return
        for entry in pats.get("vocabulary", []):
            w = entry["w"]
            flags = re.IGNORECASE if not zh_mode else 0
            # 中文无词边界：裸子串匹配，正当用法交给 term_guards 豁免；
            # 英文用 \b 防止 delve 误命中 diligently 这类长词内部。
            # v5.57.0 实测结论：合并单遍正则会因 finditer 非重叠消费丢掉
            # 「词组+词组内嵌词」的历史双计口径（goldset 6 项漂移实锤）——
            # 分数语义稳定优先于微优化，逐词扫保持；线性复杂度基线见 faq。
            pat = re.escape(w) if zh_mode else r"\b" + re.escape(w) + r"\b"
            for m in re.finditer(pat, text, flags):
                s, e = m.span()
                hit = m.group(0)
                g = guard_hit(hit, text[max(0, s - 30):s], text[e:e + 30], guards)
                st = vocab_stats.setdefault(w, [0, 0])
                if g:
                    st[1] += 1
                    guards_applied.append({"hit": hit, "guard": g, "position": s})
                    continue
                st[0] += 1
                alt = entry.get("alt", "")
                add_cat(cat_id, label, float(entry.get("weight", 1.0)), 1,
                        ["L%d: %s → %s" % (_line(s), hit, alt)] if alt
                        else ["L%d: %s" % (_line(s), hit)])

    scan_vocab(zh_pats, guards_zh, "zh_jargon", "中文 AI 黑话", True)
    scan_vocab(en_pats, guards_en, "en_vocab", "AI vocabulary", False)

    # --- 正则结构信号 ---
    for pats in (zh_pats, en_pats):
        if not pats:
            continue
        for item in pats.get("regex_signals", []):
            # .md 输入：原生 markdown 语法是合法标记，跳过 markdown 残留类
            if item.get("cat") == "markdown" and source_ext == ".md":
                continue
            # 参考文献行豁免：zh_punct 类跳过含 PMID/DOI/文献编号模式的行
            if item.get("cat") == "zh_punct" and re.search(r"(?m)^\[?\d+\]?\s", text):
                # 只对参考文献样式的行跳过半角标点检测（文献著录的半角标点合法）
                lines_to_check = [ln for ln in text.split("\n")
                                  if not re.match(r"^\[?\d+\]?\s", ln.strip())]
                n = sum(len(item["_re"].findall(ln)) for ln in lines_to_check)
                if n:
                    w0 = float(item.get("weight", 0.6))
                    add_cat(item["cat"], item["label"], w0, n, [item["label"]])
                continue
            n = len(item["_re"].findall(text))
            if n:
                w0 = float(item.get("weight", 0.6))
                # general 模式：学术八股/公文过渡/模板结构在人写博客、公文里是
                # 文体常态，降权 60%（v4.8.0 矩阵扩全——密度信号外全部结构组，
                # v4.7 宣称的代码级补全；en_hedge/en_symmetry 等英文模板组同权）
                if profile == "general" and item.get("cat") in (
                        "zh_eightleg", "zh_trans", "zh_opening", "zh_jargon_struct",
                        "en_para", "en_symmetry", "en_opening", "en_hedge"):
                    w0 *= 0.4
                if item.get("show_hits"):
                    add_cat(item["cat"], item["label"], w0, n,
                            ["L%d: %s" % (_line(m.start()), m.group(0)[:40])
                             for m in item["_re"].finditer(text)][:4])
                else:
                    add_cat(item["cat"], item["label"], w0, n, [item["label"]])
    _tick("词表/正则信号")

    # --- 统计特征 ---
    sentences = split_sentences(text)
    units = count_units(text, lang)
    _tick("统计特征")
    stats = _structural_stats(text, sentences, lang)

    # --- 密度阈值信号（v4.5.0，2026 高发特征接入评分；形态层自研归纳，溯源见词表 _meta）---
    # 与逐命中类不同：密度型只在超过校准阈值时按「一次触发」计分——
    # 阈值以下属于正常修辞区间（em-dash 单两处/副词开头段落偶见都正常），
    # 不因存在而扣分，只因过载而扣分。样本带实测密度值，可复核。
    _gw = 0.4 if profile == "general" else 1.0  # v4.7.0 general 降权矩阵：密度/结构信号在非学术文本是文体常态
    if lang == "en":
        # 密度信号校准（v4.5.0）：两类信号门槛不同——
        # em-dash 是绝对密度：全文 ≥400 词才启用（短文一两个破折号就爆表），
        # 且实际个数 ≥3 才计分（400 词 2 个破折号是正常会议摘要写法）；
        # 阈值 5.0/千词=「泛滥」区间（正常学术 <1，2026 高发 5-15）。
        _dt_en_dash = DENSITY_THRESHOLDS["en_dash"]
        if stats.get("words_en", 0) >= (_dt_en_dash[4] or 0):
            em_d = stats.get(_dt_en_dash[0])
            if em_d is not None and em_d >= _dt_en_dash[1] and stats.get("em_dash_count", 0) >= _dt_en_dash[2]:
                _mult = min(3, int(em_d // _dt_en_dash[1]))
                add_cat("en_dash", "em-dash 密度过载", round(0.8 * _gw, 4), _mult,
                        ["%d 处、密度 %.1f/千词（阈值 %s 且 ≥%d 处）——"
                         "改用逗号/括号/分号拆分" % (stats["em_dash_count"], em_d, _dt_en_dash[1], _dt_en_dash[2])])
            _tick("密度信号")
        # 段落开头占比是相对信号：统计层已保证 ≥5 段，占比本身跨规模稳定，
        # 不套词数门槛；且命中段 ≥3 才计分（5 段 2 段的 0.4 太弱，However 类
        # 正当段首不算框架化副词——opener 表已收窄）
        _dt_en_po = DENSITY_THRESHOLDS["en_paraopen"]
        po = stats.get(_dt_en_po[0])
        if po is not None and po >= _dt_en_po[1] and stats.get("para_open_hits", 0) >= _dt_en_po[2]:
            add_cat("en_paraopen", "段落开头副词均匀化", round(0.9 * _gw, 4), 1,
                    ["%.0f%% 段落以框架化副词开头（%d/%d，阈值 %.0f%% 且 ≥%d 段）——"
                     "部分段落直接以内容起句" % (po * 100,
                                                stats.get("para_open_hits", 0),
                                                max(1, len([p for p in re.split(r"\n\s*\n|\n", text) if p.strip()])),
                                                _dt_en_po[1] * 100, _dt_en_po[2])])
    if lang in ("zh", "mix"):
        # 中文密度阈值（v4.6.0，镜像 EN 校准哲学：阈值以下属正常修辞）——
        # 「——」：≥400 汉字才启用、≥4/千字且 ≥3 处才计分（正常学术 <1/千字）；
        # 段落开头公式词：占比 ≥40% 且 ≥3 段才计分
        _dt_zh_dash = DENSITY_THRESHOLDS["zh_dash"]
        if stats.get("zh_chars", 0) >= (_dt_zh_dash[4] or 0):
            zd = stats.get(_dt_zh_dash[0])
            if zd is not None and zd >= _dt_zh_dash[1] and stats.get("zh_dash_count", 0) >= _dt_zh_dash[2]:
                _mult = min(3, int(zd // _dt_zh_dash[1]))
                add_cat("zh_dash", "「——」连接滥用", round(0.8 * _gw, 4), _mult,
                        ["%d 处、密度 %.1f/千字（阈值 %s 且 ≥%d 处）——"
                         "句间改用句号或分号；解释插入保留一处即可"
                         % (stats["zh_dash_count"], zd, _dt_zh_dash[1], _dt_zh_dash[2])])
            _tick("密度信号")
        _dt_zh_po = DENSITY_THRESHOLDS["zh_paraopen"]
        zpo = stats.get(_dt_zh_po[0])
        if zpo is not None and zpo >= _dt_zh_po[1] and stats.get("zh_para_open_hits", 0) >= _dt_zh_po[2]:
            add_cat("zh_paraopen", "段落开头公式化", round(0.9 * _gw, 4), 1,
                    ["%.0f%% 段落以「随着…/近年来/为了…/针对…」类公式词开头"
                     "（%d/%d，阈值 %.0f%% 且 ≥%d 段）——部分段落直接以内容起句"
                     % (zpo * 100,
                        stats.get("zh_para_open_hits", 0),
                        max(1, len([p for p in re.split(r"\n\s*\n|\n", text) if p.strip()])),
                        _dt_zh_po[1] * 100, _dt_zh_po[2])])
        # v5.10.0（真实使用反馈：高信号 ZH 段得分偏低=中文弱信号覆盖偏薄）：
        # AI 高频软词密度信号——此外/至关重要/深入探讨 等单次出现是正当行文，
        # 不逐命中扣分；堆叠（密度阈值+最低命中数）才计分。阈值证据走 calibrate。
        _dt_zh_af = DENSITY_THRESHOLDS["zh_aifreq"]
        if stats.get("zh_chars", 0) >= (_dt_zh_af[4] or 0):
            _af_n = 0
            for _af_e in ((zh_pats or {}).get("ai_freq_vocab") or []):
                for _af_m in re.finditer(re.escape(_af_e["w"]), text):
                    _af_g = guard_hit(_af_e["w"],
                                      text[max(0, _af_m.start() - 30):_af_m.start()],
                                      text[_af_m.end():_af_m.end() + 30], guards_zh)
                    if _af_g:
                        guards_applied.append({"hit": _af_e["w"], "guard": _af_g,
                                               "position": _af_m.start()})
                    else:
                        _af_n += 1
            stats["zh_aifreq_count"] = _af_n
            stats["zh_aifreq_density"] = round(_af_n / max(1, stats["zh_chars"]) * 1000, 2)
            if _af_n >= _dt_zh_af[2] and stats["zh_aifreq_density"] >= _dt_zh_af[1]:
                add_cat("zh_aifreq", "AI 高频软词堆叠", round(0.7 * _gw, 4), 1,
                        ["%d 处、密度 %.1f/千字（阈值 %s 且 ≥%d 处）——高词频族"
                         "（此外/值得注意的是/至关重要 等）堆叠是模板腔特征：删一半，"
                         "或换成与内容直接相关的衔接" % (_af_n, stats["zh_aifreq_density"],
                                                        _dt_zh_af[1], _dt_zh_af[2])])
            _tick("密度信号")

    # v5.48.0 节奏均一信号（密度表 uniformity；2026 检测研究多样性方向接入计分）：
    # 人写句长自然参差（373 文件统计通道+随包校准语料实测：人稿 cv≥0.36、
    # 中位带集中度≤0.611），AI 稿节奏均一（cv≤0.36、带≥0.733）。规模门槛防
    # 短文误报：zh≥400 字 / en≥300 词（mix 任一达标即可）；≥8 句在统计层保证。
    _dt_uni = DENSITY_THRESHOLDS["uniformity"]
    if stats.get("uniform_signal") and (
            stats.get("zh_chars", 0) >= 400 or stats.get("words_en", 0) >= 300):
        add_cat("structural_uniformity", "句长节奏均一", round(0.5 * _gw, 4), 1,
                ["burstiness_cv=%s、中位带集中度=%s（%d 句）——句长缺乏自然波动，"
                 "部分长句拆分或相邻短句合并即可恢复自然节奏"
                 % (stats.get("burstiness_cv"), stats.get("band_conc"), len(sentences))])
        _tick("密度信号")

    pts = pts_acc[0]

    score, level, critical = _score(pts, stats, units, cats, lang)

    # v7.0.0 major：信号功能分层（信息层，不参与评分/档位/类别）
    if en_pats and en_pats.get("signal_strata"):
        _strata = en_pats["signal_strata"].get("strata") or {}
        _counts = {k: 0 for k in _strata}
        for _k, _pats in _strata.items():
            for _pt in _pats:
                try:
                    _counts[_k] += len(re.findall(_pt, text, re.IGNORECASE))
                except re.error:
                    pass
        r_strata = {"attribution_reliable": False,
                    "note": "功能分层自查；2026-12 研究实证前沿模型风格趋同，不据此归属具体模型",
                    "counts": _counts}
    else:
        r_strata = None

    # ── 特征可解释层（v4.7.0）：每命中类附「为什么这是信号」的依据 ──
    # 依据口径=公开写作风格共识+本项目多轮真实语料实测（373 文件统计通道/
    # 医学知识库实测/2026-10 二轮实测），词表按语义族给据，正则组逐组给据。
    for pats, pref in ((zh_pats, "zh_"), (en_pats, "en_")):
        if not pats:
            continue
        fams = pats.get("families") or {}
        for item in pats.get("regex_signals", []):
            c = cats.get(item.get("cat"))
            if c and item.get("rationale") and "rationale" not in c:
                c["rationale"] = item["rationale"]
        fam_hit = {}
        for w, st in vocab_stats.items():
            if not st[0]:
                continue
            for e in pats.get("vocabulary", []):
                if e["w"] == w and e.get("fam") in fams:
                    fam_hit[e["fam"]] = fam_hit.get(e["fam"], 0) + st[0]
                    break
        if fam_hit:
            top_fam = max(fam_hit, key=fam_hit.get)
            target = cats.get(pref + "jargon" if pref == "zh_" else "en_vocab")
            if target:
                target["rationale"] = (
                    "%s（主导族，命中 %d 处）：%s" % (
                        fams[top_fam]["label"], fam_hit[top_fam],
                        fams[top_fam]["rationale"]))
    _BUILTIN_RATIONALE = {
        "en_dash": "破折号在正式学术文体正常频率 <1/千词，高频连用是模型生成文本的典型形态特征",
        "en_paraopen": "框架化副词开头的段落占比过高反映段落组织的模板化",
        "zh_dash": "中文破折号正常用法为解释性插入（<1/千字），句间高密度连用是模型生成中文的典型形态特征",
        "zh_paraopen": "「随着…/为了…/针对…」类公式开场段落占比过高反映段落组织的模板化",
        "structural_uniformity": "人写句长自然参差，节奏高度均一是模型生成文本的典型统计形态（阈值证据见 calibration.md；规整文体如文献摘要可能触发，属倾向信号）",
        # 残留三类（硬信号）：模型输出特有、无正当学术用途——命中即自明级依据
        "model_artifact_zh": "模型输出特有的引用残渣/标记（无正当用途），命中即硬信号",
        "model_artifact_en": "Model-output citation residue with no legitimate use — hard signal on hit",
        "chatbot_zh": "聊天客套/免责声明是会话机器人输出特征，正式学术文本不出现",
        "chatbot_en": "Chatbot filler/disclaimers never appear in formal academic prose — hard signal",
        "cutoff_zh": "知识截止声明是模型对话的直接残留",
        "cutoff_en": "Knowledge-cutoff statements are direct chatbot residue",
    }
    for cid, why in _BUILTIN_RATIONALE.items():
        if cid in cats:
            cats[cid]["rationale"] = why

    suggestions = []
    if zh_pats:
        for entry in zh_pats.get("vocabulary", []):
            st = vocab_stats.get(entry["w"], [0, 0])
            if entry.get("alt") and st[0] > st[1]:
                suggestions.append({"from": entry["w"], "to": entry["alt"]})

    return {
        "signal_strata": r_strata,
        "lang_detected": detected,
        "lang": lang,
        "profile": profile,
        "score": score,
        "level": level,
        "critical_hit": critical,
        "units": round(units, 1),
        "sentences": len(sentences),
        "categories": cats,
        "guards_applied": guards_applied,
        "stats": stats,
        "suggestions": suggestions[:12],
        "honest_note": "本地启发式风格特征评分，非任何官方检测分数",
    }



def _structural_stats(text, sentences, lang):
    stats = {"burstiness_cv": None, "para_variance": None, "connector_density": None,
             "em_dash_density": None, "notes": []}
    lens = [len(s) for s in sentences]
    if len(lens) >= 8:
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        cv = (var ** 0.5) / mean if mean else 0
        stats["burstiness_cv"] = round(cv, 3)
        stats["sentence_mean_len"] = round(mean, 1)
        # v2.8.0 统计通道实验定案（373 文件实测：AI23 语料 0.676/0.723 vs 人写
        # 0.478/0.465；保守阈值 41% 检出 @ 3% 人写标注率——低于现行误报基线）：
        # 句长带集中度 + 规整旗。只做信息标注，绝不改评分/档位/退出码。
        med = sorted(lens)[len(lens) // 2]
        band = (sum(1 for x in lens if abs(x - med) <= 0.3 * med) / len(lens)) if med else 0
        stats["band_conc"] = round(band, 3)
        # v5.48.0 计分层消费键（密度表 uniformity）：0/1 型旗值，阈值语义=「旗已立」
        stats["uniform_signal"] = 1.0 if (band >= 0.65 or cv <= 0.30) else 0.0
        if band >= 0.65 or cv <= 0.30:
            stats["uniform_flag"] = True
            stats["notes"].append(
                "节奏规整旗：句长高度集中于中位带（band %.2f，cv %.2f）——统计倾向信号，"
                "规整文体（如文献摘要）也可能触发，非检测结论" % (band, cv))
    paras = [p for p in re.split(r"\n\s*\n|\n", text) if p.strip()]
    plens = [len(p.strip()) for p in paras]
    if len(plens) >= 4:
        mean = sum(plens) / len(plens)
        stats["para_variance"] = round(sum((x - mean) ** 2 for x in plens) / max(1, len(plens)), 1)
    # v5.48.0 词汇丰富度跨段波动（信息层，不改评分）：段间 TTR 极差过小=用词
    # 均匀倾向（2026 检测研究「多样性信号」方向的本地口径）；≥3 个 ≥20 词元
    # 的段落才计算，规模不足时输出 None
    if paras:
        _ttrs = []
        for _p in paras:
            if lang == "zh":
                _toks = re.findall(r"[\u4e00-\u9fff]", _p)
            elif lang == "en":
                _toks = [t.lower() for t in re.findall(r"[A-Za-z]+", _p)]
            else:
                _toks = re.findall(r"[\u4e00-\u9fff]|[A-Za-z]+", _p)
            if len(_toks) >= 20:
                _ttrs.append(len(set(_toks)) / len(_toks))
        if len(_ttrs) >= 3:
            _rng = max(_ttrs) - min(_ttrs)
            stats["ttr_range"] = round(_rng, 3)
            stats["ttr_paras"] = len(_ttrs)
            if _rng <= 0.10:
                stats["ttr_uniform_flag"] = True
                stats["notes"].append(
                    "词汇丰富度跨段波动极小（TTR 极差 %.2f，%d 段）——统计倾向信号，"
                    "非检测结论" % (_rng, len(_ttrs)))
    # v6.2.0 论证流统计（纯信息层，IDEALENS idea-provenance 方向的本地化尝试）：
    # 段间逻辑连接词分布（每段连接词数/均值）。**不设阈值不评分**——随包语料
    # 实测无分离证据（AI 样本 cv 1.29-1.46 与人写重叠；人稿多为全零连接词，
    # cv 无意义），原型在自造均匀样本上的「分离」属自造样本假象。数据透出供
    # 深改 agent 参考论证节奏；诚实口径见 calibration.md。
    if paras:
        _ZH_CONN = ["因此", "然而", "此外", "同时", "进而", "总之", "综上", "由此可见",
                    "换言之", "首先", "其次", "最后", "并且", "而且", "但"]
        _EN_CONN = ["however", "therefore", "moreover", "furthermore", "in addition",
                    "thus", "nevertheless", "overall", "in conclusion"]
        _pc = []
        for _p in paras:
            n = sum(len(re.findall(re.escape(w), _p)) for w in _ZH_CONN)
            n += sum(len(re.findall(r"\b" + w + r"\b", _p, re.IGNORECASE))
                     for w in _EN_CONN)
            _pc.append(n)
        stats["para_flow"] = _pc
        stats["para_flow_mean"] = round(sum(_pc) / len(_pc), 2) if len(_pc) >= 4 else None
    n_conn = 0
    if lang in ("zh", "mix"):
        for w in _ZH_CONNECTORS:
            n_conn += len(re.findall(re.escape(w), text))
    if lang in ("en", "mix"):
        for w in _EN_CONNECTORS:
            n_conn += len(re.findall(r"\b" + re.escape(w) + r"\b", text, re.IGNORECASE))
    if sentences:
        stats["connector_density"] = round(n_conn / len(sentences), 2)
    # em-dash 是英文 AI 特征（Wikipedia）；仅统计英文语境且排除数字相邻
    # （6–8 / 50–100 这类数值范围不是修辞破折号；中文「——」是正当标点）
    if lang == "en":
        words = max(1, len(re.findall(r"[A-Za-z]+", text)))
        n_em = len(re.findall(r"(?<!\d)—(?!\d)", text))
        stats["em_dash_density"] = round(n_em / words * 1000, 2)
        stats["em_dash_count"] = n_em
        stats["words_en"] = words
        # v4.5.0 段落开头均匀化（2026 高发特征：框架化副词开头的段落占比）：
        # 只统计英文语境、≥5 段才有效；信息层统计，计分阈值在 scan 密度段
        # v4.6.0 审计 P1：切段口径含单换行——docx/PDF 复制稿段落间只有单 \n，
        # 原口径（仅空行）对这类输入整文 1 段、段落信号全盲
        paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text) if p.strip()]
        if len(paras) >= 5:
            _opener = re.compile(
                r"^(Moreover|Furthermore|Additionally|Consequently|Therefore|Thus"
                r"|Overall|In addition|Notably|Importantly|Specifically|Ultimately"
                r"|Meanwhile|Subsequently)[,;:]")
            n_open = sum(1 for p in paras if _opener.match(p))
            stats["para_open_ratio"] = round(n_open / len(paras), 3)
            stats["para_open_hits"] = n_open
    if lang in ("zh", "mix"):
        # v4.6.0 中文密度镜像（与 EN 侧同一校准哲学：阈值以下不扣分）：
        # ①「——」滥用密度——正常中文破折号做解释插入频率很低（<1/千字），
        #   AI 高发拿它连接两个独立句；数值区间（2018—2020）不统计
        # ②段落开头公式词占比（随着…的发展/近年来/在…背景下/为了/针对…）：
        #   段落级模板化开场的中文形态；≥5 段才有效
        zh_chars = max(1, len(re.findall(r"[\u4e00-\u9fff]", text)))
        n_zd = len(re.findall(r"(?<!\d)——(?!\d)", text))
        stats["zh_dash_density"] = round(n_zd / zh_chars * 1000, 2)
        stats["zh_dash_count"] = n_zd
        stats["zh_chars"] = zh_chars
        zh_paras = [p.strip() for p in re.split(r"\n\s*\n|\n", text) if p.strip()]
        if len(zh_paras) >= 5:
            _zh_opener = re.compile(
                r"^(随着.{2,20}的|近年来[，,]|在.{1,16}(背景|形势|语境)之?下[，,]"
                r"|为了|针对|考虑到|基于(以上|上述|此)|与此同时[，,])")
            n_open = sum(1 for p in zh_paras if _zh_opener.match(p))
            stats["zh_para_open_ratio"] = round(n_open / len(zh_paras), 3)
            stats["zh_para_open_hits"] = n_open
    return stats



# 各语言归一化系数：同等「密度」的中英文，词表稀疏度不同（中文黑话稀疏但更致命），
# 校准基准：四条语料机器腔 ≥55（高），自然文 ≤10（低）。见 tests/test_offline.py
_LANG_K = {"zh": 7.0, "en": 3.2, "mix": 5.0}

# 档位阈值（v2.3.0 起单一真相源）：_score / scan_sections / pipeline 深改简报 /
# --exit-verdict 全部引用这里，禁止各处再硬编码
LEVEL_MID_THRESHOLD = 28   # 中 档下限
LEVEL_HIGH_THRESHOLD = 50  # 高 档下限
LEVEL_MAX_THRESHOLD = 75   # 极高 档下限

# --exit-verdict 机器退出码档位（v2.3.0）：与 _score 的 level 阈值同源
VERDICT_WORK_THRESHOLD = LEVEL_MID_THRESHOLD



def verdict_exit_code(score, critical_hit=False, verify_ok=None):
    """自动化集成退出码（--exit-verdict 时的契约，v2.3.0）。

    1 = 完整性守卫 FAIL（仅当调用方传入 verify_ok=False；数字/引用/术语被改）
    4 = 命中模型残留（critical，优先于分数档）
    3 = 风格特征中及以上（≥28，需要深改）
    0 = 干净（低档且无 critical）

    不带 --exit-verdict 时各脚本维持既有契约：verify.py 独占 0/1/2，
    其余脚本完成即 0（判定写在报告里）。用法错误在任何模式下都是 2。
    """
    if verify_ok is False:
        return 1
    if critical_hit:
        return 4
    if score >= VERDICT_WORK_THRESHOLD:
        return 3
    return 0



def _score(pts, stats, units, cats, lang):
    """加权命中 → 0-100 分。critical 直接拉到「极高」档并给出依据。"""
    critical = any(k.startswith(("model_artifact", "chatbot", "cutoff")) and c["count"]
                   for k, c in cats.items())
    per100 = pts / units * 100.0
    # 短文本置信折减：8 个字命中一个黑话就判「极高」是评分退福——词表密度
    # 只有在足量文本上才有统计意义。20 单元以下线性折减。
    confidence = min(1.0, units / 20.0)
    score = min(100.0, per100 * _LANG_K.get(lang, 5.0)) * confidence

    bonus = 0.0
    cv = stats.get("burstiness_cv")
    if cv is not None:
        if cv < 0.30:
            bonus += 6
            stats["notes"].append("句长高度均匀（burstiness 低，AI 典型节奏）")
        elif cv < 0.42:
            bonus += 3
    cd = stats.get("connector_density")
    if cd is not None and cd > 0.8:
        bonus += 5
        stats["notes"].append("连接词密度 %.2f/句，明显高于自然写作（正式学术散文 0.6-0.8 属正常）" % cd)
    em = stats.get("em_dash_density")
    if em is not None and em > 6.0:
        bonus += 6
        stats["notes"].append("破折号密度 %.1f/千词，Em-dash 爱好者特征" % em)
    score = min(100.0, score + bonus)

    if critical:
        score = max(score, 88.0)
    score = int(round(score))
    if score >= LEVEL_MAX_THRESHOLD or critical:
        level = "极高"
    elif score >= LEVEL_HIGH_THRESHOLD:
        level = "高"
    elif score >= LEVEL_MID_THRESHOLD:
        level = "中"
    else:
        level = "低"
    if units < 15 and not critical:
        stats["notes"].append("文本过短（<15 单元），评分仅供参考")
    return score, level, critical


