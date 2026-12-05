#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qc_check — 网文/文案硬核对质检器

这是「机器可判定」的质检层：全部用确定性规则跑，不靠模型主观判断。
输出三样东西：
  1. 分级问题清单（ERROR/WARN/INFO，每条带定位、原句、判据、建议改法）
  2. 机器可判的维度分（AI味、细节密度、节奏、标点、对话、词汇、句式）
  3. 过稿判定（门禁：是否存在一票否决项 + 总分阈值）

模型负责的是「读起来像不像人」那一层，本脚本负责的是「机器筛查会不会挑出来」。
两者互补，不可互相替代。

用法:
    python qc_check.py chapter.txt
    python qc_check.py chapter.txt --genre webnovel
    python qc_check.py chapter.txt --json
    type chapter.txt | python qc_check.py -

退出码: 存在 ERROR（一票否决项）返回 1，否则 0。
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qc_rules as Q  # noqa: E402

# ---------------------------------------------------------------- 报告


class Report:
    def __init__(self, text: str, genre: dict):
        self.text = text
        self.genre = genre
        self.items: list[dict] = []

    def add(self, severity: str, code: str, pos: int, message: str,
            fix: str = "", fixable: bool = False, veto: bool = False):
        self.items.append({
            "severity": severity,
            "code": code,
            "line": Q.line_of(self.text, pos),
            "snippet": Q.snippet(self.text, pos),
            "message": message,
            "fix": fix,
            "fixable": fixable,
            "veto": veto,
        })

    def count(self, severity: str) -> int:
        return sum(1 for i in self.items if i["severity"] == severity)

    def vetoes(self) -> list[dict]:
        return [i for i in self.items if i["veto"]]


# ---------------------------------------------------------------- 词表检查


def _scan_words(text, rep, words, code, level, msg_tpl, fix, veto=False):
    """扫描词表命中。同位置的长词优先，避免「攥紧」和「攥」重复报。"""
    spans = []
    for w in sorted(words, key=len, reverse=True):
        for m in re.finditer(re.escape(w), text):
            s, e = m.start(), m.end()
            if any(not (e <= bs or s >= be) for bs, be in spans):
                continue
            spans.append((s, e))
            rep.add(level, code, s, msg_tpl.format(w=w, n=w),
                    fix, fixable=(code in ("ai-word-l1", "ai-word-kill")), veto=veto)


def check_ai_words(text, rep):
    _scan_words(text, rep, Q.AI_WORDS_KILL, "ai-word-kill", "ERROR",
                "「{w}」是 AI 标志性用词，一出现就暴露",
                "删掉，直接说内容", veto=True)
    _scan_words(text, rep, Q.AI_WORDS_L1, "ai-word-l1", "WARN",
                "「{w}」是 AI 高频词（一级），检查密度",
                "换成具体动作或直接删除")
    _scan_words(text, rep, Q.AI_WORDS_L2, "ai-word-l2", "INFO",
                "「{w}」是 2026 新版 AI 特征词，高频即 AI",
                "换成平实说法")
    _scan_words(text, rep, Q.AI_VAGUE_DECLARE, "ai-vague-declare", "WARN",
                "「{w}」只宣布重要性，不指明内容",
                "写出具体是什么")
    _scan_words(text, rep, Q.AI_SERVICE_TONE, "ai-service-tone", "ERROR",
                "「{w}」是讨好腔/客服腔，AI 味极重",
                "换成有具体内容的回应", veto=True)
    _scan_words(text, rep, Q.AI_SCIENCE_OPENER, "ai-science-opener", "WARN",
                "「{w}」是科普区起手式",
                "删掉，直接进入内容")
    _scan_words(text, rep, Q.AI_FAKE_CITATION, "ai-fake-citation", "WARN",
                "「{w}」疑似无法核实的数据/引用",
                "换成真实可查来源，或删掉引用只留结论")
    _scan_words(text, rep, Q.AI_DIALOGUE_TAGS, "ai-dialogue-tag", "WARN",
                "「{w}」是 AI 惯用对话标签",
                "用动作或上下文替代说话方式描写")
    _scan_words(text, rep, Q.AI_THREE_CHAR_JUDGE, "ai-three-char", "WARN",
                "「{w}」是三字鉴定词，读者见之即鉴定 AI",
                "换成具体描写")
    _scan_words(text, rep, Q.AI_DEPTH_SUFFIX, "ai-depth-suffix", "WARN",
                "「{w}」是句末虚假深度分析",
                "直接陈述事实，不做 -ing 式升华")
    for w in Q.AI_CONNECTORS:
        pat = re.escape(w)
        if w in Q.AI_CONNECTOR_STANDALONE:
            # 独立成词才算连接词：前面不是汉字，后面不是汉字
            pat = r"(?<![\u4e00-\u9fff])" + pat + r"(?![\u4e00-\u9fff])"
        for m in re.finditer(pat, text):
            rep.add("INFO", "ai-connector", m.start(),
                    f"「{m.group(0)}」是 AI 连接词，全篇不宜超过 2 处",
                    "改成隐性连接或删掉")
    _scan_words(text, rep, Q.AI_STACKED_ADVERBS, "ai-stacked-adverb", "WARN",
                "「{w}」是高频堆叠副词",
                "一段内只留最必要的一处")


def check_stacked_adverb_density(text, rep):
    """堆叠副词一段内重复出现即 AI。"""
    for para in Q.split_paragraphs(text):
        hits = []
        for w in Q.AI_STACKED_ADVERBS:
            c = para.count(w)
            if c:
                hits.append((w, c))
        total = sum(c for _, c in hits)
        if total >= 3:
            pos = text.find(para)
            detail = "、".join(f"{w}×{c}" for w, c in hits)
            rep.add("WARN", "ai-adverb-burst", pos,
                    f"本段堆叠副词共 {total} 处（{detail}），一段内重复即 AI",
                    "只留一处，其余删掉")


def _connector_count(text: str) -> int:
    total = 0
    for w in Q.AI_CONNECTORS:
        pat = re.escape(w)
        if w in Q.AI_CONNECTOR_STANDALONE:
            pat = r"(?<![\u4e00-\u9fff])" + pat + r"(?![\u4e00-\u9fff])"
        total += len(re.findall(pat, text))
    return total


def check_connector_density(text, rep):
    total = _connector_count(text)
    if total > 3:
        rep.add("WARN", "ai-connector-density", -1,
                f"AI 连接词共 {total} 处，全文不宜超过 3 处",
                "保留 1-2 处最必要的，其余改为隐性连接")


# ---------------------------------------------------------------- 三毒


def check_not_but(text, rep):
    """「不是A而是B」三毒：假靶子 / 同义替换 / 无关硬凑。"""
    for m in Q.NNY_PATTERN.finditer(text):
        rep.add("ERROR", "nny-variant", m.start(),
                "「不是X。不是Y。只是Z。」是 NNY 变体，AI 制造悬念的固定套路",
                "删掉脚手架，直接说 Z", fixable=True, veto=True)

    for m in Q.BUT_NOT_PATTERN.finditer(text):
        a = m.group("a") or ""
        b = m.group("b") or ""
        lead = m.group("lead") or ""
        # 毒2 同义替换
        syn = False
        for group in Q.SYNONYM_PAIRS:
            if a in group and b in group and a != b:
                syn = True
        if syn:
            rep.add("WARN", "but-not-synonym", m.start(),
                    f"「不是{a}，而是{b}」是同义替换（A=B），转折是假的",
                    "合并成一句，只说结论")
            continue
        # 毒1 假靶子：否定的是没人做过的判断
        if lead or (len(a) <= 6 and not re.search(r"[，。]", a)):
            rep.add("WARN", "but-not-fake-target", m.start(),
                    f"「不是{a}，而是{b}」疑似假靶子：否定了一个没人做过的判断",
                    "删掉前半句，只留后半句；或改成「不仅是A，更是B」")

    for m in Q.NOT_ONLY_PATTERN.finditer(text):
        a = m.group("a")
        b = m.group("b")
        for group in Q.SYNONYM_PAIRS:
            if a in group and b in group and a != b:
                rep.add("WARN", "but-not-synonym", m.start(),
                        f"「不是在{a}，而是在{b}」是同义替换（A=B）",
                        "合并成一句")
                break


def check_teacher_tone(text, rep):
    for m in re.finditer(r"(这叫什么|说明什么|怎么办到的|看明白了吗|看到没有|你品一下|你品|是不是很)", text):
        rep.add("ERROR", "ai-teacher-tone", m.start(),
                f"「{m.group(0)}」是自问自答老师腔，AI 扮老师上瘾",
                "删掉提问，直接陈述观点", fixable=True, veto=True)


def check_contradict_you(text, rep):
    for m in re.finditer(r"(你以为|你以为是|很多人以为|不少人以为)[^，。！？]{2,30}[，。！？]\s*实际上", text):
        pass
    for m in re.finditer(r"(你以为[^，。！？]{2,30}?)[，。！？]\s*(实际上[^，。！？]{2,30})", text):
        rep.add("WARN", "ai-contradict-you", m.start(),
                "「你以为A，实际上B」把读者当傻子",
                "删掉「你以为」前半句，直接说 B", fixable=True)


# ---------------------------------------------------------------- 标点


def check_punctuation(text, rep, genre):
    if not genre.get("allow_colon"):
        for m in re.finditer(r"[:：]", text):
            rep.add("ERROR", "punct-colon", m.start(),
                    "冒号在该文体禁用", "改成逗号", fixable=True, veto=True)
    else:
        n = len(re.findall(r"[:：]", text))
        limit = 2 * max(1, Q.cjk_count(text) // 1000)
        if n > limit:
            rep.add("WARN", "punct-colon-density", -1,
                    f"冒号 {n} 处，每千字上限约 {limit} 处",
                    "冒号留给对话引出与字段，其余改逗号")

    dash_max = genre.get("dash_max_per_chapter", 3)
    dashes = len(re.findall(r"——", text))
    if not genre.get("allow_dash"):
        for m in re.finditer(r"——", text):
            rep.add("ERROR", "punct-dash", m.start(),
                    "破折号在该文体禁用", "删掉或改逗号", fixable=True, veto=True)
    elif dashes > dash_max:
        rep.add("WARN", "punct-dash-density", -1,
                f"破折号 {dashes} 处，上限 {dash_max} 处（破折号是 AI 的语法拐杖）",
                "能用逗号句号断句就不要用破折号")

    if not genre.get("allow_double_quote"):
        for m in re.finditer(r"[\"\"“”]", text):
            rep.add("ERROR", "punct-quote", m.start(),
                    "双引号在该文体禁用", "改成「」或不加引号", fixable=True, veto=True)


# ---------------------------------------------------------------- 认知过滤与心理


def check_cognitive_filters(text, rep, genre):
    total = 0
    for w in Q.COGNITIVE_FILTERS:
        for m in re.finditer(re.escape(w), text):
            total += 1
            rep.add("WARN", "cognitive-filter", m.start(),
                    f"「{w}」是认知过滤词，把读者从角色身体里推出来",
                    "直接写看到/听到的内容，删掉这个壳")
    density = Q.per_1k(text, total)
    limit = genre.get("cognitive_filter_per_1k_max", 4.0)
    if density > limit:
        rep.add("WARN", "cognitive-filter-density", -1,
                f"认知过滤词每千字 {density:.1f} 处，上限 {limit}",
                "网文默认中距离偏近，砍掉大部分「他看到/觉得/意识到」")


def check_psychology_ratio(text, rep, genre):
    psych = sum(text.count(w) for w in Q.PSYCHOLOGY_WORDS)
    body = sum(text.count(w) for w in Q.BODY_SIGNALS)
    total = psych + body
    if total == 0:
        return
    ratio = psych / total
    limit = genre.get("psychology_ratio_max", 0.12)
    if ratio > limit:
        rep.add("WARN", "psychology-heavy", -1,
                f"心理直述占 {ratio:.0%}，上限 {limit:.0%}；展示而非讲述没做到",
                "把「他很X」换成身体动作：攥紧、僵住、呼吸变化、视线落点")
    if psych and body == 0:
        rep.add("WARN", "no-body-signal", -1,
                "全文没有身体信号词，情绪只靠标签传达",
                "补身体动作：手在抖、肩膀垮下、喉结滚动")


# ---------------------------------------------------------------- 细节


def check_detail_chain(text, rep):
    """双重细节渲染：一个动作后跟两层以上细节。"""
    for m in Q.DETAIL_CHAIN.finditer(text):
        rep.add("WARN", "double-detail", m.start(),
                "一个动作后堆了多层细节（双重/三重渲染），AI 味重",
                "保留一层最有用的，其余删掉")
    # 通用版：逗号切出的小句里，身体/触感细节词占了一半以上
    for para in Q.split_paragraphs(text):
        parts = [x for x in re.split(r"[，。；：、,;:]", para) if x.strip()]
        if len(parts) < 4:
            continue
        detail_hits = sum(1 for x in parts
                          if any(w in x for w in Q.BODY_DETAIL_WORDS))
        if detail_hits >= 3 and detail_hits / len(parts) >= 0.5:
            rep.add("WARN", "double-detail", text.find(para),
                    f"一段里堆了 {detail_hits} 个身体/触感细节小句（双重渲染），AI 味重",
                    "保留最有信息量的一层，其余删掉")
            break


def check_fake_precision(text, rep):
    for pat, why in Q.FAKE_PRECISION:
        for m in re.finditer(pat, text):
            rep.add("WARN", "fake-precision", m.start(),
                    f"「{m.group(0)}」是{why}，假装严谨",
                    "删掉假精确数字，或换成正常表达")


def check_cliche_metaphor(text, rep):
    for w in Q.CLICHED_METAPHORS:
        for m in re.finditer(re.escape(w), text):
            rep.add("WARN", "cliche-metaphor", m.start(),
                    f"「{w}」是陈词滥调比喻",
                    "删掉或白描")


def check_vague_tool(text, rep):
    for m in re.finditer(r"某个(?:AI工具|模型|工具|产品)|某款(?:工具|软件)|AI工具|某个大模型", text):
        rep.add("WARN", "vague-tool-name", m.start(),
                f"「{m.group(0)}」是空泛工具名",
                "换成具体名称")


# ---------------------------------------------------------------- 结构与节奏


def check_closing(text, rep):
    paras = Q.split_paragraphs(text)
    if not paras:
        return
    last = paras[-1]
    pos = text.rfind(last)
    for w in Q.CLOSING_CLICHED:
        if w in last:
            rep.add("WARN", "ending-cliche", pos,
                    f"结尾出现「{w}」，是 AI 的温暖闭环收束",
                    "用具体事件悬念收尾：门口传来敲门声，不是快递")
    sentiment = sum(last.count(w) for w in Q.CLOSING_SENTIMENT)
    if sentiment >= 2:
        rep.add("WARN", "ending-sentiment", pos,
                "结尾是「小事件 + 小感慨」式升华，AI 被训练成要满足读者",
                "把感慨换成未完成的动作或具体信息")


def check_telegraph(text, rep):
    """电报体：每句独立成段。"""
    paras = Q.split_paragraphs(text)
    if not paras:
        return
    single = sum(1 for p in paras if len(Q.split_sentences(p)) <= 1)
    ratio = single / len(paras)
    if len(paras) >= 6 and ratio > 0.6:
        rep.add("WARN", "telegraph-style", -1,
                f"{ratio:.0%} 的段落只有一句话（电报体），过度修正",
                "把承接句合回一段，只在真正需要强调处断段")


def check_paragraph_length(text, rep):
    for para in Q.split_paragraphs(text):
        sents = Q.split_sentences(para)
        if len(sents) > 5:
            rep.add("INFO", "long-paragraph", text.find(para),
                    f"段落 {len(sents)} 句偏长（超过 5 句）",
                    "拆成两段，或把其中一句提到独立成段")


def check_sentence_rhythm(text, rep, genre):
    sents = Q.split_sentences(text)
    lens = [len(s) for s in sents]
    if len(lens) < 4:
        return
    sd = statistics.pstdev(lens)
    target = genre.get("target_sentence_len_stdev", 6.0)
    if sd < target:
        rep.add("WARN", "flat-rhythm", -1,
                f"句长标准差 {sd:.1f}（目标 {target}），节奏单调",
                "打散：把长句拆短，短句后接一个长句，让长短交替")
    longest = max(lens)
    if longest > 120:
        rep.add("WARN", "overlong-sentence", -1,
                f"最长句 {longest} 字，超过 120 字",
                "拆成两句")


def check_dialogue_ratio(text, rep, genre):
    target = genre.get("target_dialogue_ratio", 0.0)
    if target <= 0:
        return
    quotes = len(re.findall(r"[\"\"“][^\"\"”]{1,}[\"\"”]", text))
    sents = len(Q.split_sentences(text))
    if not sents:
        return
    ratio = quotes / sents
    if ratio < target * 0.5:
        rep.add("WARN", "low-dialogue", -1,
                f"对话占比约 {ratio:.0%}，该文体建议 ≥{target:.0%}",
                "加人物对话推进信息，对话要有潜台词")


def check_reversal_density(text, rep):
    total = 0
    for a, b in Q.AI_REVERSAL:
        total += len(re.findall(re.escape(a) + r"[^。！？]{0,20}" + re.escape(b), text))
    paras = len(Q.split_paragraphs(text))
    if paras and total / paras > 0.2:
        rep.add("WARN", "reversal-density", -1,
                f"反转剖析句式 {total} 处，每段 {total/paras:.2f} 处（>0.2 即 AI）",
                "直接陈述，删掉「看似…实则…」的剖析框架")


def check_parallelism(text, rep):
    """连续三句以上同结构排比。"""
    paras = Q.split_paragraphs(text)
    for para in paras:
        sents = Q.split_sentences(para)
        for i in range(len(sents) - 2):
            trio = sents[i:i + 3]
            heads = []
            for s in trio:
                m = re.match(r"([一-龥]{2,4})", s)
                heads.append(m.group(1) if m else "")
            if len(set(heads)) == 1 and heads[0]:
                rep.add("INFO", "parallel-trio", text.find(para),
                        f"连续三句同结构排比：{heads[0]}…（Rule of Three）",
                        "保留最强的一句，另两句改写或删掉")


def check_setup_dump(text, rep):
    for para in Q.split_paragraphs(text):
        hits = sum(para.count(w) for w in Q.SETUP_NOUNS)
        if hits >= 3:
            rep.add("WARN", "info-dump", text.find(para),
                    f"一段里出现 {hits} 个设定类名词（信息灌肠）",
                    "拆开，一段只交代一个设定，或用对话带出")


def check_dialect(text, rep, genre):
    mode = genre.get("allow_dialect", "character_only")
    if mode is False:
        for w in ["咋办", "咋回事", "搁以前", "瞅", "整活", "整明白", "贼快",
                  "啥玩意儿", "得瑟", "忽悠", "埋汰", "老鼻子了", "一个劲儿地", "一股脑"]:
            for m in re.finditer(re.escape(w), text):
                rep.add("WARN", "dialect-voice", m.start(),
                        f"「{w}」是方言词，该文体要求标准普通话",
                        "换成普通话对应说法")
        return
    if mode == "character_only":
        # 叙述层（不在引号内）出现方言即 AI 味
        pat = r'[^"“”「」\n]{0,30}(咋办|咋回事|搁以前|瞅|整活|整明白|贼快|啥玩意儿|得瑟|忽悠|埋汰|老鼻子了)'
        for m in re.finditer(pat, text):
            if '"' in m.group(0) or "“" in m.group(0):
                continue
            rep.add("INFO", "dialect-narration", m.start(),
                    f"「{m.group(1)}」出现在叙述层，方言只应在人物台词里",
                    "换成普通话")


def check_meme(text, rep, genre):
    mode = genre.get("allow_meme", "character_only")
    if mode is False:
        for w in ["白嫖", "上强度", "打嘴炮", "吃牢饭", "狂喜", "破防", "绷不住", "这波不亏"]:
            for m in re.finditer(re.escape(w), text):
                rep.add("WARN", "meme-voice", m.start(),
                        f"「{w}」是网络梗，该文体禁止",
                        "换成平实说法")
        return
    if mode == "character_only":
        pat = r'[^"“”「」\n]{0,30}(白嫖|上强度|打嘴炮|吃牢饭|狂喜|破防|绷不住)'
        for m in re.finditer(pat, text):
            if '"' in m.group(0) or "“" in m.group(0):
                continue
            rep.add("INFO", "meme-narration", m.start(),
                    f"「{m.group(1)}」出现在叙述层，网络梗慎用",
                    "换成平实说法")


def check_abstract_conclusion(text, rep):
    """观感结论：说「震撼」不如说「什么让他震撼」。"""
    for w in Q.ABSTRACT_ADJECTIVES:
        for m in re.finditer(re.escape(w), text):
            rep.add("WARN", "abstract-conclusion", m.start(),
                    f"「{w}」是观感结论，不是可读的内容",
                    "写出被评价的那个东西：颜色/材质/尺寸/动作/身体反应")


def check_sensory_layer(text, rep, genre):
    """感官层：只靠视觉的段落是平的。"""
    n = Q.cjk_count(text)
    if n < 200:
        return
    counts = {k: sum(text.count(w) for w in ws) for k, ws in Q.SENSE_WORDS.items()}
    density = {k: round(v * 1000.0 / n, 1) for k, v in counts.items()}
    if density["auditory"] < 2.0 and density["tactile"] < 2.0:
        rep.add("INFO", "sensory-thin", -1,
                f"听觉 {density['auditory']}/千字、触觉 {density['tactile']}/千字，感官层偏薄",
                "加一层非视觉：环境声（脚步、嗡鸣、雨声）、触感（冷、湿、粗粝）")
    if density["olfactory"] == 0 and n >= 800:
        rep.add("INFO", "no-olfaction", -1,
                "全文没有嗅觉信号，环境缺少气味维度",
                "在关键场景加一个气味（霉味、烟味、血腥），只加一处就够")


def check_detail_three_questions(text, rep):
    """细节三问：跟冲突无关 + 跟悬念无关 + 删了剧情还能推进 = 无效细节。"""
    from qc_rules import split_paragraphs
    deco_markers = ("空气", "阳光", "天空", "夜色", "微风", "寂静", "远处",
                    "窗外", "光线", "光芒", "微凉", "淡淡", "柔和")
    conflict_markers = ("刀", "血", "拳", "打", "喊", "吼", "退", "逃", "追",
                         "挡", "推", "摔", "撞", "抓", "掐", "刺", "毒", "死",
                         "怕", "怒", "怕", "Money", "钱", "命")
    for para in split_paragraphs(text):
        deco = sum(para.count(w) for w in deco_markers)
        conflict = sum(para.count(w) for w in conflict_markers)
        if deco >= 3 and conflict == 0:
            rep.add("INFO", "decorative-detail", text.find(para),
                    "整段都是环境装饰，没有一个细节参与冲突或悬念",
                    "删掉一半，或把其中一个细节换成与冲突相关的物件")
            break


# ---------------------------------------------------------------- 词汇重复


def check_word_repeat(text, rep):
    seen = {}
    for m in re.finditer(r"[一-龥]{2,4}", text):
        w = m.group(0)
        prev = seen.get(w)
        seen[w] = m.start()
        if prev is not None and m.start() - prev < 200:
            rep.add("INFO", "word-repeat", m.start(),
                    f"「{w}」在 200 字内重复，词穷",
                    "换同义说法或删掉一次")


# ---------------------------------------------------------------- 评分


def score_report(text: str, rep: Report, genre: dict) -> dict:
    n = Q.cjk_count(text) or 1
    paras = Q.split_paragraphs(text)
    sents = Q.split_sentences(text)

    # 维度 1：AI 味（密度制：每千字命中数，8 处/千字为满分惩罚线）
    ai_hits = sum(1 for i in rep.items if i["code"].startswith("ai-"))
    ai_density = ai_hits * 1000.0 / n
    s_ai = max(0.0, 1 - ai_density / 8.0) * 25

    # 维度 2：标点规范
    s_punct = 25.0
    s_punct -= sum(6 for i in rep.items if i["code"].startswith("punct-") and i["severity"] == "ERROR")
    s_punct -= sum(2 for i in rep.items if i["code"].startswith("punct-") and i["severity"] == "WARN")
    s_punct = max(0.0, s_punct)

    # 维度 3：展示而非讲述
    psych = sum(text.count(w) for w in Q.PSYCHOLOGY_WORDS)
    body = sum(text.count(w) for w in Q.BODY_SIGNALS)
    ratio = psych / (psych + body) if (psych + body) else 0
    s_show = max(0.0, 1 - ratio / 0.25) * 25

    # 维度 4：细节节制
    over = sum(1 for i in rep.items if i["code"] in ("double-detail", "fake-precision", "cliche-metaphor"))
    s_detail = max(0.0, 1 - over * 0.12) * 25

    # 维度 5：节奏
    lens = [len(s) for s in sents]
    sd = statistics.pstdev(lens) if len(lens) >= 2 else 0
    target = genre.get("target_sentence_len_stdev", 6.0)
    rhythm = min(sd / (target * 1.6), 1.0) if target else 0.6
    tele = sum(1 for i in rep.items if i["code"] == "telegraph-style")
    s_rhythm = max(0.0, rhythm - tele * 0.3) * 25

    total = round(min(100.0, s_ai + s_punct + s_show + s_detail + s_rhythm), 1)
    return {
        "total": total,
        "bands": {
            "AI味控制": round(s_ai, 1),
            "标点规范": round(s_punct, 1),
            "展示而非讲述": round(s_show, 1),
            "细节节制": round(s_detail, 1),
            "节奏变化": round(s_rhythm, 1),
        },
        "metrics": {
            "chars": n,
            "paragraphs": len(paras),
            "sentences": len(sents),
            "avg_sentence_len": round(statistics.mean(lens), 1) if lens else 0,
            "sentence_len_stdev": round(sd, 1),
            "psychology_ratio": round(ratio, 3),
            "body_signal_hits": body,
            "dialogue_ratio": round(
                len(re.findall(r"[\"\"“][^\"\"”]{1,}[\"\"”]", text)) / max(1, len(sents)), 3),
            "dash_count": len(re.findall(r"——", text)),
            "colon_count": len(re.findall(r"[:：]", text)),
        },
    }


def gate(rep: Report, score: dict, genre: dict) -> dict:
    """过稿门禁。"""
    vetoes = rep.vetoes()
    errors = rep.count("ERROR")
    warns = rep.count("WARN")
    reasons = []
    if vetoes:
        codes = sorted({i["code"] for i in vetoes})
        reasons.append(f"存在 {len(vetoes)} 处一票否决项：{'、'.join(codes)}")
    if errors:
        reasons.append(f"ERROR 级问题 {errors} 处")
    if score["total"] < 60:
        reasons.append(f"总分 {score['total']} 低于 60 分门槛")
    if warns >= 15:
        reasons.append(f"WARN 级问题 {warns} 处，超过 15 处")

    if vetoes or errors or score["total"] < 60:
        verdict = "REJECT"
    elif warns >= 10 or score["total"] < 75:
        verdict = "REVISE"
    else:
        verdict = "PASS"

    return {
        "verdict": verdict,
        "pass": verdict == "PASS",
        "reasons": reasons,
        "veto_count": len(vetoes),
        "error_count": errors,
        "warn_count": warns,
        "info_count": rep.count("INFO"),
    }


# ---------------------------------------------------------------- 主流程


def analyze(text: str, genre: dict) -> Report:
    rep = Report(text, genre)
    check_ai_words(text, rep)
    check_stacked_adverb_density(text, rep)
    check_connector_density(text, rep)
    check_not_but(text, rep)
    check_teacher_tone(text, rep)
    check_contradict_you(text, rep)
    check_punctuation(text, rep, genre)
    check_cognitive_filters(text, rep, genre)
    check_psychology_ratio(text, rep, genre)
    check_detail_chain(text, rep)
    check_fake_precision(text, rep)
    check_cliche_metaphor(text, rep)
    check_vague_tool(text, rep)
    check_closing(text, rep)
    check_telegraph(text, rep)
    check_paragraph_length(text, rep)
    check_sentence_rhythm(text, rep, genre)
    check_dialogue_ratio(text, rep, genre)
    check_reversal_density(text, rep)
    check_parallelism(text, rep)
    check_setup_dump(text, rep)
    check_dialect(text, rep, genre)
    check_meme(text, rep, genre)
    check_word_repeat(text, rep)
    check_abstract_conclusion(text, rep)
    check_sensory_layer(text, rep, genre)
    check_detail_three_questions(text, rep)

    dedup, seen = [], set()
    for it in rep.items:
        key = (it["severity"], it["code"], it["line"], it["message"])
        if key in seen:
            continue
        seen.add(key)
        dedup.append(it)
    rep.items = sorted(dedup, key=lambda i: (
        {"ERROR": 0, "WARN": 1, "INFO": 2}[i["severity"]], i["line"]))
    return rep


def print_human(rep: Report, score: dict, g: dict, stream=sys.stdout):
    label = {"ERROR": "错误", "WARN": "警告", "INFO": "提示"}
    if not rep.items:
        print("未发现机器可判的问题。", file=stream)
    for sev in ("ERROR", "WARN", "INFO"):
        group = [i for i in rep.items if i["severity"] == sev]
        if not group:
            continue
        print(f"\n[{label[sev]}] {len(group)} 条", file=stream)
        for it in group:
            loc = f"L{it['line']}" if it["line"] else "全文"
            flag = "  ⛔一票否决" if it["veto"] else ""
            print(f"  {loc} <{it['code']}> {it['message']}{flag}", file=stream)
            if it["snippet"]:
                print(f"      > {it['snippet']}", file=stream)
            if it["fix"]:
                print(f"      改法: {it['fix']}", file=stream)

    print(f"\n---- 机器质检分 {score['total']} / 100（文体：{g['display_name']}）----", file=stream)
    for k, v in score["bands"].items():
        print(f"  {k}: {v}/25", file=stream)
    m = score["metrics"]
    print(f"\n  字数 {m['chars']} | 段落 {m['paragraphs']} | 句数 {m['sentences']} "
          f"| 平均句长 {m['avg_sentence_len']} | 句长标准差 {m['sentence_len_stdev']}", file=stream)
    print(f"  心理词占比 {m['psychology_ratio']:.0%} | 对话占比 {m['dialogue_ratio']:.0%} "
          f"| 破折号 {m['dash_count']} | 冒号 {m['colon_count']}", file=stream)


def read_input(arg):
    if arg and arg != "-":
        return Path(arg).read_text(encoding="utf-8", errors="replace")
    return sys.stdin.buffer.read().decode("utf-8", errors="replace")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="网文/文案硬核对质检器：机器可判的 AI 味与结构问题。")
    p.add_argument("file", nargs="?", help="文本文件；用 - 或省略则读标准输入")
    p.add_argument("--genre", default="webnovel",
                   help="文体档案（webnovel/gongzhonghao/techdoc/shortstory），影响标点与方言阈值")
    p.add_argument("--json", action="store_true")
    p.add_argument("--list-genres", action="store_true")
    args = p.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if args.list_genres:
        for k, v in Q.load_genres().items():
            if k.startswith("_"):
                continue
            print(f"{k:14s} {v['display_name']}")
        return 0

    text = read_input(args.file)
    if not text.strip():
        print("输入为空。", file=sys.stderr)
        return 2

    genre = Q.get_genre(args.genre)
    rep = analyze(text, genre)
    score = score_report(text, rep, genre)
    g = gate(rep, score, genre)

    if args.json:
        print(json.dumps({
            "genre": args.genre,
            "genre_name": genre["display_name"],
            "score": score,
            "gate": g,
            "counts": {"error": rep.count("ERROR"), "warn": rep.count("WARN"), "info": rep.count("INFO")},
            "findings": rep.items,
        }, ensure_ascii=False, indent=2))
        return 1 if rep.count("ERROR") else 0

    print_human(rep, score, genre)
    print(f"\n---- 过稿判定：{g['verdict']} ----", file=sys.stdout)
    if g["reasons"]:
        for r in g["reasons"]:
            print(f"  · {r}", file=sys.stdout)
    else:
        print("  无阻断项，机器筛查层面可通过", file=sys.stdout)
    print("  注：本判定只覆盖机器可判项。情节质量、人物逻辑、文学价值需人工审稿。", file=sys.stdout)

    return 1 if rep.count("ERROR") else 0


if __name__ == "__main__":
    raise SystemExit(main())
