#!/usr/bin/env python3
"""Local, zero-dependency AI-tic & writing rhythm scanner (v0.2).

Capabilities:
- Auto-detects language (zh / en / ja / ko) and 5 domain profiles:
  `fiction`, `article`, `academic`, `marketing`, `tech`.
- Masks fenced code blocks, inline code, LaTeX math, citations, and pure dialogue so
  technical syntax, academic references, and natural character lines never cause false alarms.
- Synthesizes public multi-domain rules (WP:AISIGNS / Humanizer-zh / qu-ai-wei) with the
  Lite Public 5-Category Chinese Fiction Detail-Tic Density Pool (ROC-AUC 0.9591 on synthetic
  multi-model AI vs human web-novel calibration).
- Reports 0-100 style_signal_score (higher = stronger AI writing pattern density), confidence
  band & evidence units (Bayesian-shrunk on short snippets), single-chapter local N-gram spikes
  with entity filtering, per-model writing-pattern profiles, and separate reader-fatigue notes.
- Supports single file, stdin, directory batch scanning, --changed-since <git-ref>,
  --format markdown|json|sarif (SARIF 2.1.0), and --fail-above CI gate.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from . import rules
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import rules  # type: ignore


ZH_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
JA_KANA_RE = re.compile(r"[\u3040-\u309f\u30a0-\u30ff]")
KO_HANGUL_RE = re.compile(r"[\uac00-\ud7af]")
EN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'-]{1,}")

ZH_DIALOGUE_RE = re.compile(r"“[^”\n]{1,400}”|「[^」\n]{1,400}」|『[^』\n]{1,400}』")
EN_DIALOGUE_RE = re.compile(r'"[^"\n]{2,400}"')
ZH_SENT_SPLIT_RE = re.compile(r"[。！？…]+")
EN_SENT_SPLIT_RE = re.compile(r"[.!?]+(?:\s+|$)")

FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]{1,160}`")
LATEX_BLOCK_RE = re.compile(r"\$\$[\s\S]*?\$\$")
LATEX_INLINE_RE = re.compile(r"(?<!\$)\$(?!\s)[^$\n]{1,120}(?<!\s)\$(?!\$)")
ACADEMIC_CITE_RE = re.compile(
    r"\[\d+(?:\s*[-,–]\s*\d+)*\]"
    r"|\([A-Z][A-Za-z-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z-]+))?,\s*(?:19|20)\d{2}[a-z]?\)"
    r"|(?:doi:\s*|https?://doi\.org/)10\.\d{4,9}/[^\s,;)]+",
    re.IGNORECASE,
)
ACADEMIC_HEADING_RE = re.compile(
    r"(?:^|\n)\s*(?:#{1,3}\s*)?(?:摘要|引言|绪论|文献综述|研究方法|实验结果|讨论与结论|参考文献|"
    r"Abstract|Introduction|Methodology|Related Work|Experimental Results|References)\b",
    re.IGNORECASE,
)
TECH_SIGNAL_RE = re.compile(
    r"(?:--[a-z][a-z0-9-]{2,}|/api/v\d+/[A-Za-z0-9_/{}-]+|\b(?:npm|npx|pip|python3|curl|docker|kubectl|git)\s+[a-z0-9_-]+)"
)
MARKETING_PRICE_RE = re.compile(
    r"(?:[¥$€£]\s*\d+(?:[.,]\d+)?|满\s*\d+\s*减\s*\d+|\d+(?:\.\d+)?\s*折|\d+%\s*OFF\b|\d+(?:\.\d+)?\s*元(?:/[月年次]|起)?)",
    re.IGNORECASE,
)
MARKETING_CTA_RE = re.compile(
    r"(?:限时|立减|立即领取|点击下方|扫码|免费试用|首发福利|闭眼冲|种草|强烈推荐|买一送一|limited[- ]time|buy now|sign up today|claim your|free trial|#[^\s#]{2,20}#)",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://[^\s<>\"')\]）】，。]+")

ZH_FOUR_CHAR_CHAIN_RE = re.compile(r"[\u4e00-\u9fff]{4}[，、][\u4e00-\u9fff]{4}[，、][\u4e00-\u9fff]{4}")
ZH_TRIAD_PREFIX_RE = re.compile(
    r"(?:既[^，。！？\n]{2,16}[，,]\s*又[^，。！？\n]{2,16}[，,]\s*(?:还|更|也)"
    r"|不仅[^，。！？\n]{2,18}[，,]\s*(?:而且|更|还)[^，。！？\n]{2,18}[，,]\s*(?:更|还|甚至)"
    r"|有的[^，。！？\n]{2,14}[，,]\s*有的[^，。！？\n]{2,14}[，,]\s*有的"
    r"|没有[^，。！？\n]{2,12}[，,]\s*没有[^，。！？\n]{2,12}[，,]\s*(?:只有|也没有)"
    r"|或是[^，。！？\n]{2,14}[，,]\s*或是[^，。！？\n]{2,14}[，,]\s*或是)"
)
EN_RULE_OF_THREE_RE = re.compile(
    r"\b[a-z]{3,16},\s+[a-z]{3,16},\s+and\s+[a-z]{3,16}\b", re.IGNORECASE
)
DASH_RE = re.compile(r"——|—|--")
ZH_SUBJECT_VERB_RE = re.compile(r"[说问道笑看听转抬走站坐伸握冷皱的被把给向对一不也却正微]")

SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "build", ".venv", "venv", ".next"}
TEXT_EXTS = {".md", ".txt", ".markdown", ".rst", ".tex"}


def non_ws_len(text: str) -> int:
    return len(re.sub(r"\s+", "", text))


def is_cjk_lang(lang: str) -> bool:
    return lang in ("zh", "ja", "ko")


def count_units(text: str, lang: str) -> int:
    if is_cjk_lang(lang):
        return non_ws_len(text)
    return len(EN_WORD_RE.findall(text))


def detect_language(text: str) -> str:
    prose = FENCED_CODE_RE.sub(" ", text)
    prose = URL_RE.sub(" ", prose)
    zh_count = len(ZH_CHAR_RE.findall(prose))
    ja_kana = len(JA_KANA_RE.findall(prose))
    ko_hangul = len(KO_HANGUL_RE.findall(prose))
    en_words = len(EN_WORD_RE.findall(prose))

    if ja_kana >= 5 and ja_kana / max(1, ja_kana + zh_count + en_words) >= 0.08:
        return "ja"
    if ko_hangul >= 8 and ko_hangul >= zh_count:
        return "ko"
    if zh_count >= 20 and zh_count >= en_words * 1.5:
        return "zh"
    if en_words >= 15 and zh_count < en_words * 0.4:
        return "en"
    if zh_count > en_words:
        return "zh"
    return "en" if en_words > 0 else "zh"


def strip_dialogue(text: str, lang: str) -> Tuple[str, float]:
    """Return (narration_only_text, dialogue_char_ratio)."""
    total = max(1, non_ws_len(text))
    if is_cjk_lang(lang):
        matches = ZH_DIALOGUE_RE.findall(text)
        narration = ZH_DIALOGUE_RE.sub(" ", text)
    else:
        matches = EN_DIALOGUE_RE.findall(text)
        narration = EN_DIALOGUE_RE.sub(" ", text)
    d_chars = sum(non_ws_len(m) for m in matches)
    return narration, round(min(1.0, d_chars / total), 3)


def mask_non_prose(text: str, mode: str) -> str:
    """Strip code blocks, inline code, LaTeX math, citations, and URLs according to domain mode."""
    cleaned = URL_RE.sub(" ", text)
    if mode == "tech":
        cleaned = FENCED_CODE_RE.sub(" ", cleaned)
        cleaned = INLINE_CODE_RE.sub(" ", cleaned)
    elif mode == "academic":
        cleaned = LATEX_BLOCK_RE.sub(" ", cleaned)
        cleaned = LATEX_INLINE_RE.sub(" ", cleaned)
        cleaned = ACADEMIC_CITE_RE.sub(" ", cleaned)
    elif mode in ("article", "marketing"):
        cleaned = FENCED_CODE_RE.sub(" ", cleaned)
    return cleaned


def detect_mode(text: str, lang: str, requested: str) -> Tuple[str, float]:
    _, d_ratio = strip_dialogue(text, lang)
    if requested in rules.VALID_MODES:
        return requested, d_ratio

    # 1. Technical documentation / README / API guide
    fenced_cnt = len(FENCED_CODE_RE.findall(text))
    inline_code_cnt = len(INLINE_CODE_RE.findall(text))
    tech_sig_cnt = len(TECH_SIGNAL_RE.findall(text))
    if fenced_cnt >= 1 or inline_code_cnt >= 3 or (inline_code_cnt >= 1 and tech_sig_cnt >= 2) or tech_sig_cnt >= 3:
        return "tech", d_ratio

    # 2. Academic papers / coursework / literature reviews
    cite_cnt = len(ACADEMIC_CITE_RE.findall(text))
    math_cnt = len(LATEX_BLOCK_RE.findall(text)) + len(LATEX_INLINE_RE.findall(text))
    has_acad_head = bool(ACADEMIC_HEADING_RE.search(text))
    if cite_cnt >= 2 or math_cnt >= 2 or (has_acad_head and (cite_cnt >= 1 or math_cnt >= 1)):
        return "academic", d_ratio

    # 3. Marketing / PR / Xiaohongshu / landing copy
    price_cnt = len(MARKETING_PRICE_RE.findall(text))
    cta_cnt = len(MARKETING_CTA_RE.findall(text))
    if (price_cnt >= 1 and cta_cnt >= 1) or cta_cnt >= 2 or price_cnt >= 3:
        return "marketing", d_ratio

    # 4. Fiction (dialogue / narrative cues)
    if d_ratio >= 0.12:
        return "fiction", d_ratio
    if lang == "zh":
        has_article_headings = bool(re.search(r"(?:^|\n)\s*(?:#{1,3}\s|[一二三四五六七八九十]、|\d+\.\s)", text))
        article_hits = sum(1 for p in rules.ZH_ARTICLE_PHRASES if p in text)
        if has_article_headings or article_hits >= 2:
            return "article", d_ratio
        has_speech_tag = bool(re.search(r"[”」』]\s*[\u4e00-\u9fff]{0,6}[说问道答笑叹喊喃低]", text))
        if d_ratio >= 0.05 or has_speech_tag or len(ZH_DIALOGUE_RE.findall(text)) >= 2:
            return "fiction", d_ratio
        pronouns = len(re.findall(r"[他她]", text))
        if pronouns / max(1, non_ws_len(text)) >= 0.008:
            return "fiction", d_ratio
        detail_cnt = sum(text.count(t) for terms in rules.ZH_FICTION_DETAIL_POOL.values() for t in terms)
        if detail_cnt >= 3 and article_hits == 0:
            return "fiction", d_ratio
    elif lang == "en":
        has_md_headings = bool(re.search(r"(?:^|\n)\s*#{1,3}\s", text))
        article_hits = sum(1 for p in rules.EN_ARTICLE_PHRASES if re.search(rf"\b{re.escape(p)}\b", text, re.I))
        if has_md_headings or article_hits >= 2:
            return "article", d_ratio
        if d_ratio >= 0.05 or len(EN_DIALOGUE_RE.findall(text)) >= 2:
            return "fiction", d_ratio
    elif is_cjk_lang(lang) and d_ratio >= 0.10:
        return "fiction", d_ratio
    return "article", d_ratio


def count_zh_parallelism(text: str) -> int:
    """Count genuine Chinese rule-of-three parallelism / symmetric chains without flagging normal commas."""
    count = len(ZH_FOUR_CHAR_CHAIN_RE.findall(text)) + len(ZH_TRIAD_PREFIX_RE.findall(text))
    for sent in ZH_SENT_SPLIT_RE.split(text):
        clauses = [re.sub(r"[^\u4e00-\u9fff]", "", c) for c in re.split(r"[，、；,;]+", sent)]
        clauses = [c for c in clauses if c]
        i = 0
        while i + 2 < len(clauses):
            c0, c1, c2 = clauses[i], clauses[i + 1], clauses[i + 2]
            lens = (len(c0), len(c1), len(c2))
            if 5 <= min(lens) and max(lens) <= 14 and max(lens) - min(lens) <= 1:
                same_head = (c0[0] == c1[0] == c2[0]) or (c0[:2] == c1[:2] == c2[:2])
                same_tail = c0[-1] == c1[-1] == c2[-1]
                if same_head or same_tail:
                    count += 1
                    i += 3
                    continue
            i += 1
    return count


def split_into_segments_with_lines(text: str, lang: str, mode: str) -> List[Dict[str, Any]]:
    """Split text into prose blocks with 1-based start/end line numbers.
    Keeps fenced code blocks intact (so tech docs can skip them cleanly) and auto-chunks
    single-line walls of prose (>600 CJK chars / >300 EN words) on sentence boundaries."""
    lines = text.split("\n")
    blocks: List[Dict[str, Any]] = []
    in_fence = False
    cur_lines: List[str] = []
    cur_start = 1

    def flush(end_line: int, is_code: bool = False) -> None:
        nonlocal cur_lines
        raw = "\n".join(cur_lines).strip()
        if raw:
            blocks.append({"text": raw, "start_line": cur_start, "end_line": end_line, "is_code_block": is_code})
        cur_lines = []

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            if not in_fence:
                if cur_lines:
                    flush(idx - 1, is_code=False)
                in_fence = True
                cur_start = idx
                cur_lines = [line]
            else:
                cur_lines.append(line)
                flush(idx, is_code=True)
                in_fence = False
            continue
        if in_fence:
            cur_lines.append(line)
            continue
        if not stripped:
            if cur_lines:
                flush(idx - 1, is_code=False)
            continue
        if not cur_lines:
            cur_start = idx
        cur_lines.append(line)
    if cur_lines:
        flush(len(lines), is_code=in_fence)

    # Also split single-newline separated fiction paragraphs (common in Chinese novels)
    expanded: List[Dict[str, Any]] = []
    for b in blocks:
        if b["is_code_block"]:
            expanded.append(b)
            continue
        sublines = b["text"].split("\n")
        if len(sublines) > 1 and mode == "fiction":
            for offset, sl in enumerate(sublines):
                if sl.strip():
                    expanded.append({
                        "text": sl.strip(),
                        "start_line": b["start_line"] + offset,
                        "end_line": b["start_line"] + offset,
                        "is_code_block": False,
                    })
        else:
            expanded.append(b)

    # Auto-chunk giant single-line prose walls (>600 CJK chars / >300 EN words)
    max_units = 600 if is_cjk_lang(lang) else 300
    target_units = 280 if is_cjk_lang(lang) else 140
    segments: List[Dict[str, Any]] = []
    for seg in expanded:
        if seg["is_code_block"]:
            segments.append(seg)
            continue
        p = seg["text"]
        p_units = count_units(p, lang)
        if p_units <= max_units:
            segments.append(seg)
            continue
        if is_cjk_lang(lang):
            pieces = [s for s in re.split(r"(?<=[。！？…”」])", p) if s.strip()]
        else:
            pieces = [s for s in re.split(r"(?<=[.!?])\s+", p) if s.strip()]
        buf: List[str] = []
        buf_units = 0
        for piece in pieces:
            u = count_units(piece, lang)
            if buf and buf_units + u > target_units:
                segments.append({
                    "text": ("" if is_cjk_lang(lang) else " ").join(buf).strip(),
                    "start_line": seg["start_line"],
                    "end_line": seg["end_line"],
                    "is_code_block": False,
                })
                buf = [piece]
                buf_units = u
            else:
                buf.append(piece)
                buf_units += u
        if buf:
            segments.append({
                "text": ("" if is_cjk_lang(lang) else " ").join(buf).strip(),
                "start_line": seg["start_line"],
                "end_line": seg["end_line"],
                "is_code_block": False,
            })
    return segments


def _is_likely_zh_entity(term: str, text: str, count: int) -> bool:
    if count <= 0:
        return False
    subj_hits = 0
    for m in re.finditer(re.escape(term), text):
        start, end = m.start(), m.end()
        prev_ch = text[start - 1] if start > 0 else "\n"
        next_ch = text[end] if end < len(text) else "\n"
        if prev_ch in "\n。！？，、；：“”「」 " and ZH_SUBJECT_VERB_RE.match(next_ch):
            subj_hits += 1
        elif prev_ch in "\n。！？“”「」":
            subj_hits += 1
        elif next_ch in "说问道笑的":
            subj_hits += 1
    if subj_hits / count >= 0.30:
        return True
    if term.endswith(("姑娘", "公子", "小姐", "先生", "大人", "皇帝", "皇后", "王爷", "将军", "掌柜", "师父", "师兄", "师姐", "师弟", "夫人", "老爷", "老祖", "少爷", "太后", "太子", "公主", "首辅", "世子")):
        return True
    return False


def split_sentences(text: str, lang: str) -> List[str]:
    if is_cjk_lang(lang):
        return [s.strip() for s in ZH_SENT_SPLIT_RE.split(text) if non_ws_len(s) >= 2]
    return [s.strip() for s in EN_SENT_SPLIT_RE.split(text) if len(EN_WORD_RE.findall(s)) >= 2]


def compute_rhythm(sentences: List[str], lang: str) -> Dict[str, Any]:
    if not sentences:
        return {"count": 0, "mean": 0.0, "std": 0.0, "cv": None, "uniform_run": 0, "same_starter_run": 0}
    lens = [count_units(s, lang) for s in sentences]
    mean = sum(lens) / len(lens)
    var = sum((x - mean) ** 2 for x in lens) / len(lens)
    std = math.sqrt(var)
    cv = round(std / mean, 3) if mean > 0 else None

    uniform_run = 0
    cur = 0
    low, high = mean * 0.75, mean * 1.25
    for x in lens:
        if mean >= (10 if is_cjk_lang(lang) else 8) and low <= x <= high:
            cur += 1
            uniform_run = max(uniform_run, cur)
        else:
            cur = 0

    starters = []
    for s in sentences:
        clean = re.sub(r"^[“\"「『（(\s]+", "", s)
        if is_cjk_lang(lang):
            starters.append(clean[:1])
        else:
            m = EN_WORD_RE.match(clean)
            starters.append(m.group(0).lower() if m else "")
    same_run = 1
    cur_run = 1
    for i in range(1, len(starters)):
        if starters[i] and starters[i] == starters[i - 1]:
            cur_run += 1
            same_run = max(same_run, cur_run)
        else:
            cur_run = 1
    if len(starters) < 3:
        same_run = 0

    return {
        "count": len(sentences),
        "mean": round(mean, 1),
        "std": round(std, 1),
        "cv": cv,
        "uniform_run": uniform_run,
        "same_starter_run": same_run if same_run >= 3 else 0,
    }


def extract_local_repetition_spikes(text: str, lang: str, paragraphs: List[str]) -> List[Dict[str, Any]]:
    spikes: List[Dict[str, Any]] = []
    if lang == "zh":
        narration, _ = strip_dialogue(text, "zh")
        total_chars = max(1, non_ws_len(narration))
        if total_chars < 220:
            return []
        c2: Counter[str] = Counter()
        c3: Counter[str] = Counter()
        for span in re.findall(r"[\u4e00-\u9fff]{2,}", narration):
            for i in range(len(span) - 1):
                g2 = span[i : i + 2]
                if g2 not in rules.ZH_NGRAM_STOPWORDS and g2[0] != g2[1]:
                    c2[g2] += 1
            for i in range(len(span) - 2):
                g3 = span[i : i + 3]
                if g3 not in rules.ZH_NGRAM_STOPWORDS:
                    c3[g3] += 1

        min_count = 4 if total_chars >= 600 else 3
        raw_candidates: List[Tuple[str, int, float]] = []
        for term, cnt in list(c3.most_common(40)) + list(c2.most_common(60)):
            if cnt < min_count:
                continue
            per_1k = cnt / (total_chars / 1000.0)
            if per_1k < 3.0:
                continue
            if any(ch in "的了在是着地得和与把被让给向从到上中下这那他她它我你" for ch in term):
                continue
            if _is_likely_zh_entity(term, narration, cnt):
                continue
            raw_candidates.append((term, cnt, round(per_1k, 2)))

        raw_candidates.sort(key=lambda x: (-x[1], -len(x[0])))
        chosen: List[Tuple[str, int, float]] = []
        for term, cnt, per_1k in raw_candidates:
            if any((term in prev[0] or prev[0] in term) for prev in chosen):
                continue
            para_hits = [idx + 1 for idx, p in enumerate(paragraphs) if term in p]
            if len(para_hits) >= 2 or cnt >= 4:
                chosen.append((term, cnt, per_1k))
                spikes.append({"term": term, "count": cnt, "per_1k": per_1k, "paragraphs": para_hits[:8]})
            if len(chosen) >= 8:
                break
    elif lang == "en":
        narration, _ = strip_dialogue(text, "en")
        words = [w.lower() for w in EN_WORD_RE.findall(narration) if len(w) >= 4]
        total_words = max(1, len(words))
        if total_words < 120:
            return []
        counts = Counter(w for w in words if w not in rules.EN_NGRAM_STOPWORDS)
        min_count = 4 if total_words >= 300 else 3
        for term, cnt in counts.most_common(20):
            if cnt < min_count:
                continue
            per_1k = cnt / (total_words / 1000.0)
            if per_1k < 5.0:
                continue
            para_hits = [idx + 1 for idx, p in enumerate(paragraphs) if re.search(rf"\b{re.escape(term)}\b", p, re.I)]
            spikes.append({"term": term, "count": cnt, "per_1k": round(per_1k, 2), "paragraphs": para_hits[:8]})
            if len(spikes) >= 8:
                break
    return spikes


def infer_style_profiles(
    text: str, lang: str, mode: str, dash_per_1k: float, parallel_per_1k: float, requested_model: str
) -> Dict[str, Any]:
    """Match recurring writing-pattern habits (DeepSeek / Gemini / Claude / GPT).
    These indicate stylistic tendencies to guide edits, not model provenance proof."""
    lower = text.lower()
    scores: Dict[str, Dict[str, Any]] = {}
    unit_scale = max(0.3, count_units(text, lang) / 1000.0)

    for model_key, prof in rules.MODEL_PROFILES.items():
        hits: List[Dict[str, Any]] = []
        raw_score = 0.0
        if lang == "zh":
            marker_key = "zh_fiction_markers" if mode == "fiction" else "zh_article_markers"
            alt_key = "zh_article_markers" if mode == "fiction" else "zh_fiction_markers"
            for m in prof[marker_key]:
                cnt = text.count(m)
                if cnt > 0:
                    hits.append({"term": m, "count": cnt})
                    raw_score += cnt * 1.4
            for m in prof[alt_key]:
                cnt = text.count(m)
                if cnt > 0:
                    hits.append({"term": m, "count": cnt})
                    raw_score += cnt * 0.5
        elif lang == "en":
            for m in prof["en_markers"]:
                cnt = len(re.findall(rf"\b{re.escape(m)}\b", lower))
                if cnt > 0:
                    hits.append({"term": m, "count": cnt})
                    raw_score += cnt * 1.6

        if model_key == "claude" and mode not in ("tech",):
            dash_thresh = 4.5 if (lang == "zh" and mode == "fiction") else 3.0
            if dash_per_1k >= dash_thresh:
                raw_score += min(4.5, (dash_per_1k - (dash_thresh - 1.0)) * 0.8)
                hits.append({"term": "破折号高频(—/——)", "count": round(dash_per_1k, 1)})
        if model_key == "gpt" and mode not in ("tech",):
            par_thresh = 4.5 if (lang == "zh" and mode == "fiction") else 1.8
            if parallel_per_1k >= par_thresh:
                raw_score += min(4.0, (parallel_per_1k - (par_thresh - 1.0)) * 0.9)
                hits.append({"term": "三连排比/对称结构", "count": round(parallel_per_1k, 1)})

        norm_score = round(raw_score / unit_scale, 2)
        scores[model_key] = {
            "display": prof["display"],
            "score": norm_score,
            "hit_count": len(hits),
            "hits": sorted(hits, key=lambda x: -float(x["count"]))[:6],
            "signature": prof["signature_desc_zh"] if lang == "zh" else prof["signature_desc_en"],
            "rewrite_focus": prof["rewrite_focus_zh"] if lang == "zh" else prof["rewrite_focus_en"],
        }

    ranked = sorted(scores.items(), key=lambda kv: (-kv[1]["score"], -kv[1]["hit_count"]))
    top_key, top_val = ranked[0]
    min_hits = 2 if unit_scale >= 0.4 else 1
    inferred = top_key if (top_val["score"] >= 2.0 and top_val["hit_count"] >= min_hits) else "neutral"
    active_model = requested_model if requested_model in rules.MODEL_PROFILES else inferred
    return {
        "requested": requested_model,
        "inferred": inferred,
        "active": active_model,
        "profiles": scores,
        "ranking": [k for k, v in ranked if v["score"] > 0],
    }


def _is_non_prose_block(seg: Dict[str, Any], mode: str) -> bool:
    if seg.get("is_code_block"):
        return True
    p = seg["text"].strip()
    if not p:
        return True
    # Pure Markdown heading, horizontal rule, image, or table row
    if re.match(r"^(?:#{1,6}\s|[-*_]{3,}$|!\[.*\]\(.*\)$)", p) and "\n" not in p:
        return True
    if p.startswith("|") and p.endswith("|") and "|" in p[1:-1]:
        return True
    # Academic bibliography entry line
    if mode == "academic" and re.match(r"^\[\d+\]\s+[A-Z\u4e00-\u9fff]", p) and len(p) < 260:
        return True
    return False


def analyze_paragraph(
    idx: int,
    seg: Dict[str, Any],
    lang: str,
    mode: str,
    active_model: str,
    spike_terms: List[str],
) -> Dict[str, Any]:
    para = seg["text"]
    start_line = seg["start_line"]
    end_line = seg["end_line"]
    excerpt = para.strip().replace("\n", " ")
    if len(excerpt) > 84:
        excerpt = excerpt[:81] + "..."

    if _is_non_prose_block(seg, mode):
        return {
            "index": idx,
            "start_line": start_line,
            "end_line": end_line,
            "chars": non_ws_len(para),
            "words": len(EN_WORD_RE.findall(para)),
            "dialogue_ratio": 0.0,
            "pure_dialogue": False,
            "skipped_non_prose": True,
            "score": 0,
            "level": "low",
            "reasons": [],
            "hits": [],
            "model_hits": [],
            "reader_fatigue": [],
            "rhythm": {"count": 0, "mean": 0.0, "std": 0.0, "cv": None, "uniform_run": 0, "same_starter_run": 0},
            "excerpt": excerpt,
        }

    prose = mask_non_prose(para, mode)
    chars = non_ws_len(prose)
    words = len(EN_WORD_RE.findall(prose))
    units = chars if is_cjk_lang(lang) else words
    narration, d_ratio = strip_dialogue(prose, lang) if mode == "fiction" else (prose, 0.0)
    narration_units = non_ws_len(narration) if is_cjk_lang(lang) else len(EN_WORD_RE.findall(narration))
    pure_dialogue = mode == "fiction" and (
        d_ratio >= 0.70 or (d_ratio >= 0.45 and narration_units <= (10 if is_cjk_lang(lang) else 4))
    )

    reasons: List[str] = []
    hits: List[Dict[str, Any]] = []
    lexical_pts = 0.0
    structure_pts = 0.0
    rhythm_pts = 0.0

    # 1. Non-fiction profile phrase checks (article / academic / marketing / tech; ZH / EN / JA / KO)
    if mode != "fiction":
        table = rules.PHRASE_TABLES.get((lang, mode), {})
        low = prose.lower()
        for phrase, (cat, w, tip) in table.items():
            if is_cjk_lang(lang):
                cnt = prose.count(phrase)
            else:
                cnt = len(re.findall(rf"\b{re.escape(phrase)}\b", low))
            if cnt > 0:
                lexical_pts += w * cnt
                hits.append({"term": phrase, "category": cat, "count": cnt, "tip": tip})
        if lexical_pts > 0:
            top_terms = "、".join(h["term"] for h in hits[:4])
            reasons.append(f"套话/模板表达命中：{top_terms}")
    else:
        # 2. Fiction mode: Lite Public 5-Category Detail-Tic Density (Chinese)
        if lang == "zh" and not pure_dialogue:
            cats_hit = set()
            total_detail = 0
            detail_hits: List[Tuple[str, str, int]] = []
            for cat, terms in rules.ZH_FICTION_DETAIL_POOL.items():
                for term in terms:
                    cnt = narration.count(term)
                    if cnt > 0:
                        total_detail += cnt
                        cats_hit.add(cat)
                        detail_hits.append((cat, term, cnt))
            para_detail_per_1k = total_detail / max(0.06, non_ws_len(narration) / 1000.0) if chars >= 30 else 0.0
            if total_detail >= 2 and (len(cats_hit) >= 2 or para_detail_per_1k >= 10.0):
                lexical_pts += min(13.0, total_detail * 2.4 + len(cats_hit) * 1.4)
                sample_str = "、".join(f"{t}×{c}" if c > 1 else t for _, t, c in detail_hits[:4])
                reasons.append(f"具体细节腔聚集（{total_detail}处 / {round(para_detail_per_1k,1)}每千字）：{sample_str}")
                for cat, t, c in detail_hits:
                    hits.append({
                        "term": t,
                        "category": cat,
                        "count": c,
                        "tip": f"减少{rules.ZH_FICTION_DETAIL_LABELS[cat]}密度，留最有画面感的一处即可",
                    })
        if lang == "zh":
            for phrase in ("值得注意的是", "总而言之", "综上所述", "不仅如此", "未来可期", "希望这能帮到你"):
                cnt = prose.count(phrase)
                if cnt > 0:
                    lexical_pts += 3.0 * cnt
                    hits.append({"term": phrase, "category": "article_leak", "count": cnt, "tip": "删掉小说里的论文/公文腔"})
                    reasons.append(f"小说混入公文套话：{phrase}")
        elif lang == "en":
            low = prose.lower()
            for phrase in ("delve", "testament to", "tapestry", "beacon of", "pivotal moment", "it is worth noting"):
                cnt = len(re.findall(rf"\b{re.escape(phrase)}\b", low))
                if cnt > 0:
                    lexical_pts += 2.6 * cnt
                    hits.append({"term": phrase, "category": "ai_vocab", "count": cnt, "tip": "Replace stock LLM vocabulary with concrete imagery"})
                    reasons.append(f"Stock LLM phrasing: {phrase}")
            if not pure_dialogue:
                en_slop_hits = []
                low_narr = narration.lower()
                for marker in rules.EN_FICTION_SLOP_POOL:
                    cnt = len(re.findall(rf"\b{re.escape(marker)}\b", low_narr))
                    if cnt > 0:
                        en_slop_hits.append((marker, cnt))
                if len(en_slop_hits) >= 2:
                    lexical_pts += min(10.0, len(en_slop_hits) * 2.2)
                    reasons.append("Stacked stock fiction cues: " + ", ".join(m for m, _ in en_slop_hits[:4]))
                    for m, c in en_slop_hits:
                        hits.append({"term": m, "category": "en_fiction_slop", "count": c, "tip": "Replace repeated genre autopilot cues with scene-specific detail"})

    # 3. Structural patterns
    for rule in rules.FICTION_STRUCTURAL_PATTERNS:
        if rule.lang not in (lang, "both") or mode not in rule.modes:
            continue
        found = re.findall(rule.pattern, prose, re.IGNORECASE)
        if found:
            structure_pts += rule.weight * len(found)
            hits.append({"term": rule.label, "category": rule.category, "count": len(found), "tip": rule.tip})
            reasons.append(f"{rule.label}（{len(found)}处）")

    # Parallelism & dashes (skip dash penalty on tech mode because CLI `--flags` and separators are normal)
    if lang == "zh":
        p_cnt = count_zh_parallelism(prose)
        if p_cnt > 0:
            structure_pts += min(5.0, p_cnt * 2.2)
            reasons.append(f"三连排比/四字对称链（{p_cnt}处）")
    elif lang == "en":
        p_cnt = len(EN_RULE_OF_THREE_RE.findall(prose))
        if p_cnt > 0:
            structure_pts += min(5.0, p_cnt * 2.0)
            reasons.append(f"Rule-of-three list pattern ({p_cnt})")

    if mode != "tech":
        dashes = len(DASH_RE.findall(prose))
        if dashes >= 2 and units >= 40:
            structure_pts += min(4.0, dashes * 1.1)
            reasons.append(f"高频破折号插入（{dashes}处）")

    # 4. Rhythm metrics
    rhythm_text = narration if (mode == "fiction" and not pure_dialogue) else prose
    sents = split_sentences(rhythm_text, lang)
    rhythm = compute_rhythm(sents, lang)
    if not pure_dialogue and rhythm["count"] >= 3 and mode != "tech":
        if rhythm["cv"] is not None and rhythm["cv"] < 0.25 and rhythm["mean"] >= (12 if is_cjk_lang(lang) else 10):
            rhythm_pts += 3.5
            reasons.append(f"句长节奏过于均一（CV={rhythm['cv']}, 均长{rhythm['mean']}）")
        if rhythm["uniform_run"] >= 4:
            rhythm_pts += 2.5
            reasons.append(f"连续 {rhythm['uniform_run']} 句长度高度齐整")
        if rhythm["same_starter_run"] >= 3:
            rhythm_pts += 2.2
            reasons.append(f"连续 {rhythm['same_starter_run']} 句同主语/同字起手")

    # 5. Local chapter repetition spike overlap
    para_spikes = []
    spike_pts = 0.0
    for st in spike_terms:
        cnt = prose.count(st) if lang == "zh" else len(re.findall(rf"\b{re.escape(st)}\b", prose, re.I))
        if cnt >= 2:
            para_spikes.append(f"{st}×{cnt}")
            spike_pts += 1.2 * min(3, cnt - 1)
    if para_spikes:
        lexical_pts += min(3.2, spike_pts)
        reasons.append("单段局部复读：" + "、".join(para_spikes[:3]))

    # 6. Active model-pattern marker boost (only for fiction/article)
    model_hits = []
    if active_model in rules.MODEL_PROFILES and lang in ("zh", "en") and mode in ("fiction", "article"):
        prof = rules.MODEL_PROFILES[active_model]
        m_list = (
            prof["zh_fiction_markers"] if (lang == "zh" and mode == "fiction")
            else prof["zh_article_markers"] if lang == "zh"
            else prof["en_markers"]
        )
        for m in m_list:
            cnt = prose.count(m) if lang == "zh" else len(re.findall(rf"\b{re.escape(m)}\b", prose, re.I))
            if cnt > 0:
                model_hits.append(f"{m}×{cnt}" if cnt > 1 else m)
        if len(model_hits) >= 2:
            lexical_pts += min(4.0, len(model_hits) * 1.0)
            reasons.append(f"{prof['display']} 常见写法特征：" + "、".join(model_hits[:4]))

    # 7. Reader-fatigue tier (SEPARATE, does NOT add to AI score!)
    fatigue_hits: List[str] = []
    for label, pat, r_lang in rules.READER_FATIGUE_PATTERNS:
        if r_lang != lang:
            continue
        if re.search(pat, prose, re.IGNORECASE):
            fatigue_hits.append(label)

    raw_total = lexical_pts + structure_pts + rhythm_pts
    scale = max(1.0, (max(1, units) / (180.0 if is_cjk_lang(lang) else 90.0)) ** 0.55)
    score = min(100, round((raw_total / scale) * 7.5))
    level = "high" if score >= 55 else ("medium" if score >= 28 else "low")

    return {
        "index": idx,
        "start_line": start_line,
        "end_line": end_line,
        "chars": non_ws_len(para),
        "words": len(EN_WORD_RE.findall(para)),
        "dialogue_ratio": d_ratio,
        "pure_dialogue": pure_dialogue,
        "skipped_non_prose": False,
        "score": score,
        "level": level,
        "reasons": reasons,
        "hits": hits[:10],
        "model_hits": model_hits,
        "reader_fatigue": fatigue_hits,
        "rhythm": rhythm,
        "excerpt": excerpt,
    }


def _compute_confidence(evidence_units: int, lang: str) -> Tuple[str, float, Optional[str]]:
    if is_cjk_lang(lang):
        conf_score = round(min(1.0, evidence_units / 600.0), 2)
        if evidence_units >= 600:
            return "high", conf_score, None
        if evidence_units >= 220:
            return "medium", conf_score, None
        return "low", conf_score, f"样本较短（仅 {evidence_units} 字有效正文），建议结合具体命中项判断或提供 ≥300 字上下文。"
    conf_score = round(min(1.0, evidence_units / 300.0), 2)
    if evidence_units >= 300:
        return "high", conf_score, None
    if evidence_units >= 100:
        return "medium", conf_score, None
    return "low", conf_score, f"Short snippet ({evidence_units} prose words); rely on specific phrase hits or provide >=150 words for stable scoring."


def scan_text(
    text: str,
    mode: str = "auto",
    model: str = "auto",
    lang: str = "auto",
    top_k: int = 5,
    file_path: Optional[str] = None,
) -> Dict[str, Any]:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not cleaned:
        return {"error": "empty_input", "message": "Input text is empty."}

    detected_lang = lang if lang in ("zh", "en", "ja", "ko") else detect_language(cleaned)
    detected_mode, dialogue_ratio = detect_mode(cleaned, detected_lang, mode)
    segments = split_into_segments_with_lines(cleaned, detected_lang, detected_mode)
    prose_all = mask_non_prose(cleaned, detected_mode)
    total_chars = non_ws_len(cleaned)
    total_words = len(EN_WORD_RE.findall(cleaned))
    evidence_units = count_units(prose_all, detected_lang)
    confidence, confidence_score, short_note = _compute_confidence(evidence_units, detected_lang)

    # Bayesian shrinkage denominator prevents 1 dash in a 40-char line from inflating per-1k rate
    shrink_1k = max(0.35, evidence_units / 1000.0)
    raw_1k = max(0.1, evidence_units / 1000.0)

    total_dashes = 0 if detected_mode == "tech" else len(DASH_RE.findall(prose_all))
    dash_per_1k = round(total_dashes / raw_1k, 2)
    dash_shrunk_1k = total_dashes / shrink_1k
    if detected_lang == "zh":
        total_parallel = count_zh_parallelism(prose_all)
    elif detected_lang == "en":
        total_parallel = len(EN_RULE_OF_THREE_RE.findall(prose_all))
    else:
        total_parallel = 0
    parallel_per_1k = round(total_parallel / raw_1k, 2)
    parallel_shrunk_1k = total_parallel / shrink_1k

    detail_total = 0
    detail_by_cat: Dict[str, int] = {}
    detail_top_terms: Counter[str] = Counter()
    narration_chars_all = max(1, non_ws_len(prose_all))
    if detected_lang == "zh":
        narration_all, _ = strip_dialogue(prose_all, "zh")
        narration_chars_all = max(1, non_ws_len(narration_all))
        for cat, terms in rules.ZH_FICTION_DETAIL_POOL.items():
            cat_sum = 0
            for t in terms:
                c = narration_all.count(t)
                if c > 0:
                    cat_sum += c
                    detail_top_terms[t] += c
            if cat_sum > 0:
                detail_by_cat[cat] = cat_sum
                detail_total += cat_sum
    detail_per_1k = round(detail_total / max(0.1, total_chars / 1000.0), 2) if detected_lang == "zh" else 0.0
    detail_narr_per_1k = round(detail_total / max(0.1, narration_chars_all / 1000.0), 2) if detected_lang == "zh" else 0.0

    prose_para_texts = [s["text"] for s in segments if not s.get("is_code_block")]
    spikes = extract_local_repetition_spikes(prose_all, detected_lang, prose_para_texts)
    spike_terms = [s["term"] for s in spikes]

    style_profile_info = infer_style_profiles(
        prose_all, detected_lang, detected_mode, dash_shrunk_1k, parallel_shrunk_1k, model
    )
    active_model = style_profile_info["active"]

    rhythm_src = strip_dialogue(prose_all, detected_lang)[0] if detected_mode == "fiction" else prose_all
    global_rhythm = compute_rhythm(split_sentences(rhythm_src, detected_lang), detected_lang)

    para_results = [
        analyze_paragraph(i + 1, seg, detected_lang, detected_mode, active_model, spike_terms)
        for i, seg in enumerate(segments)
    ]

    active_paras = [pr for pr in para_results if not pr["skipped_non_prose"]]
    weighted_para = (
        sum(pr["score"] * max(30, pr["chars"]) for pr in active_paras)
        / max(1, sum(max(30, pr["chars"]) for pr in active_paras))
    )

    if detected_lang == "zh" and detected_mode == "fiction":
        cats_hit_global = len(detail_by_cat)
        detail_density_pts = min(36.0, max(0.0, detail_narr_per_1k - 0.8) * 7.2) if detail_total >= 2 else 0.0
        cat_spread_pts = 0.0
        if detail_total >= 2 and detail_narr_per_1k >= 1.2:
            if cats_hit_global >= 4:
                cat_spread_pts = 20.0
            elif cats_hit_global == 3:
                cat_spread_pts = 13.0
            elif cats_hit_global == 2:
                cat_spread_pts = 5.0
        dash_pts = min(18.0, max(0.0, dash_shrunk_1k - 0.9) * 5.2) if total_dashes >= 2 else 0.0
        par_pts = min(8.0, max(0.0, parallel_shrunk_1k - 2.4) * 2.4) if total_parallel >= 2 else 0.0
        spike_pts = min(6.0, len(spikes) * 2.0) if len(spikes) >= 2 else 0.0
        non_dlg_scores = sorted((pr["score"] for pr in active_paras if not pr["pure_dialogue"]), reverse=True)
        top_q = non_dlg_scores[: max(1, len(non_dlg_scores) // 4)] if non_dlg_scores else [0]
        hot_para_avg = sum(top_q) / len(top_q)
        para_blend = min(22.0, (0.55 * hot_para_avg + 0.45 * weighted_para) * 0.28)
        overall_score = min(100, round(detail_density_pts + cat_spread_pts + dash_pts + par_pts + spike_pts + para_blend))
    else:
        global_bonus = 0.0
        if len(spikes) >= 2:
            global_bonus += min(8.0, len(spikes) * 2.0)
        if detected_mode != "tech" and dash_shrunk_1k >= 2.5 and total_dashes >= 2:
            global_bonus += min(12.0, (dash_shrunk_1k - 2.0) * 3.0)
        if detected_mode != "tech" and global_rhythm["cv"] is not None and global_rhythm["cv"] < 0.30 and global_rhythm["count"] >= 6:
            global_bonus += 8.0
        sorted_scores = sorted((pr["score"] for pr in active_paras), reverse=True)
        top_q = sorted_scores[: max(1, len(sorted_scores) // 4)] if sorted_scores else [0]
        hot_avg = sum(top_q) / len(top_q)
        overall_score = min(100, round((0.40 * hot_avg + 0.60 * weighted_para) * 0.85 + global_bonus))

    overall_level = "high" if overall_score >= 55 else ("medium" if overall_score >= 28 else "low")

    ranked_paras = sorted(active_paras, key=lambda r: (-r["score"], r["index"]))
    priority = [p for p in ranked_paras if p["score"] >= 28][:top_k]
    if not priority:
        priority = [p for p in ranked_paras if p["score"] > 0][: min(3, top_k)]

    fatigue_counter: Counter[str] = Counter()
    for pr in active_paras:
        for f in pr["reader_fatigue"]:
            fatigue_counter[f] += 1

    priority_chars = sum(p["chars"] for p in priority)
    est_full_credits = max(25, math.ceil((total_chars / 1000.0) * 40)) if detected_lang == "zh" and total_chars >= 30 else None
    est_priority_credits = (
        max(25, math.ceil((priority_chars / 1000.0) * 40)) if detected_lang == "zh" and priority_chars >= 30 else None
    )

    profile_slug = f"{detected_lang}-{detected_mode}"
    mode_meta = rules.MODES.get(detected_mode, {})

    out: Dict[str, Any] = {
        "schema_version": rules.SCHEMA_VERSION,
        "meta": {
            "file": file_path,
            "lang": detected_lang,
            "mode": detected_mode,
            "profile": profile_slug,
            "mode_label_zh": mode_meta.get("label_zh", detected_mode),
            "mode_label_en": mode_meta.get("label_en", detected_mode),
            "dialogue_ratio": dialogue_ratio,
            "chars": total_chars,
            "words": total_words,
            "evidence_units": evidence_units,
            "confidence": confidence,
            "confidence_score": confidence_score,
            "short_text_note": short_note,
            "paragraphs": len(segments),
            "prose_paragraphs": len(active_paras),
        },
        "summary": {
            "style_signal_score": overall_score,
            "score_direction": "higher_means_stronger_ai_patterns",
            "level": overall_level,
            "detail_tic_per_1k": detail_per_1k,
            "detail_tic_total": detail_total,
            "detail_tic_by_category": {
                rules.ZH_FICTION_DETAIL_LABELS.get(k, k): v for k, v in detail_by_cat.items()
            },
            "detail_tic_top_terms": [{"term": t, "count": c} for t, c in detail_top_terms.most_common(8)],
            "dash_per_1k": dash_per_1k,
            "parallel_per_1k": parallel_per_1k,
            "global_rhythm": global_rhythm,
            "local_repetition_spikes": spikes,
            "high_risk_paragraphs": sum(1 for p in active_paras if p["level"] == "high"),
            "medium_risk_paragraphs": sum(1 for p in active_paras if p["level"] == "medium"),
        },
        "style_profile": style_profile_info,
        "model_fingerprint": style_profile_info,  # backward-compatible alias
        "priority_paragraphs": priority,
        "reader_fatigue_notes": [{"pattern": k, "paragraphs": v} for k, v in fatigue_counter.most_common(8)],
        "rewrite_estimate": {
            "api_supported": detected_lang == "zh",
            "api_recommended_direct": bool(detected_lang == "zh" and mode_meta.get("api_recommended_zh", True)),
            "protected_anchors": mode_meta.get("fact_anchors", ["numbers"]),
            "full_text_chars": total_chars,
            "full_text_est_credits": est_full_credits,
            "priority_only_chars": priority_chars,
            "priority_only_est_credits": est_priority_credits,
            "api_keys_url": f"https://maliangwriter.com/developer/api-keys?source=deai-cli&profile={profile_slug}",
            "rate_note": "40 credits / 1,000 non-whitespace Chinese chars (25 credits min; free accounts include 1,000 credits/month)",
        },
        "paragraphs": para_results,
    }
    return out


def collect_target_files(
    target: Path,
    glob_pattern: str = "**/*.md",
    changed_since: Optional[str] = None,
    max_files: int = 100,
) -> List[Path]:
    files: List[Path] = []
    if changed_since:
        proc = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=ACMR", changed_since],
            cwd=str(target if target.is_dir() else target.parent),
            capture_output=True,
            text=True,
            check=False,
        )
        root = target if target.is_dir() else target.parent
        for line in proc.stdout.splitlines():
            p = (root / line.strip()).resolve()
            if p.is_file() and p.suffix.lower() in TEXT_EXTS:
                files.append(p)
        return files[:max_files]

    if target.is_file():
        return [target]

    for p in sorted(target.glob(glob_pattern)):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.stat().st_size > 2_000_000:
            continue
        files.append(p)
        if len(files) >= max_files:
            break
    return files


def scan_workspace(
    root: Path,
    glob_pattern: str = "**/*.md",
    changed_since: Optional[str] = None,
    mode: str = "auto",
    model: str = "auto",
    lang: str = "auto",
    top_k: int = 5,
    max_files: int = 100,
) -> Dict[str, Any]:
    files = collect_target_files(root, glob_pattern=glob_pattern, changed_since=changed_since, max_files=max_files)
    reports: List[Dict[str, Any]] = []
    for fp in files:
        try:
            content = fp.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        rel = str(fp.relative_to(root)) if root.is_dir() and fp.is_relative_to(root) else str(fp)
        rep = scan_text(content, mode=mode, model=model, lang=lang, top_k=top_k, file_path=rel)
        if "error" not in rep:
            reports.append(rep)

    reports.sort(key=lambda r: (-r["summary"]["style_signal_score"], r["meta"]["file"] or ""))
    return {
        "schema_version": rules.SCHEMA_VERSION,
        "workspace": str(root),
        "files_scanned": len(reports),
        "high_risk_files": sum(1 for r in reports if r["summary"]["level"] == "high"),
        "medium_risk_files": sum(1 for r in reports if r["summary"]["level"] == "medium"),
        "max_score": max((r["summary"]["style_signal_score"] for r in reports), default=0),
        "files": reports,
    }


def to_sarif(reports: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Convert one or more scan reports into SARIF 2.1.0 for GitHub Code Scanning / CI PR review."""
    results: List[Dict[str, Any]] = []
    for rep in reports:
        uri = rep["meta"].get("file") or "stdin"
        mode = rep["meta"]["mode"]
        for p in rep["priority_paragraphs"]:
            if p["score"] < 28:
                continue
            level = "error" if p["level"] == "high" else "warning"
            reason_txt = "; ".join(p["reasons"]) if p["reasons"] else "Elevated AI-style writing density"
            results.append({
                "ruleId": f"maliang-deai/{mode}-hotspot",
                "level": level,
                "message": {
                    "text": f"[score {p['score']}/100 ({p['level']})] {reason_txt}"
                },
                "locations": [{
                    "physicalLocation": {
                        "artifactLocation": {"uri": uri},
                        "region": {"startLine": p["start_line"], "endLine": p["end_line"]},
                    }
                }],
            })
    return {
        "version": "2.1.0",
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "runs": [{
            "tool": {
                "driver": {
                    "name": "maliang-deai",
                    "version": rules.SCHEMA_VERSION,
                    "informationUri": "https://maliangwriter.com/developers/de-ai/",
                    "rules": [
                        {
                            "id": f"maliang-deai/{m}-hotspot",
                            "shortDescription": {"text": f"High-density AI writing patterns in {m} prose"},
                        }
                        for m in rules.VALID_MODES
                    ],
                }
            },
            "results": results,
        }],
    }


def format_markdown(report: Dict[str, Any]) -> str:
    if "error" in report:
        return f"Error: {report.get('message', report['error'])}"
    if "files" in report:
        lines = [
            f"## 批量 AI 味与写法特征体检报告（maliang-deai v{report['schema_version']}）",
            "",
            f"- **扫描目录**：`{report['workspace']}`（共 **{report['files_scanned']}** 个文件 · 高危 **{report['high_risk_files']}** · 中危 **{report['medium_risk_files']}** · 最高分 **{report['max_score']}/100**）",
            "",
            "| 文件 | Profile | 写法指数 (越高越像AI) | 分级 | 置信度 | 高危段数 |",
            "|---|---|---:|---|---|---:|",
        ]
        for rep in report["files"]:
            m = rep["meta"]
            s = rep["summary"]
            lines.append(
                f"| `{m['file']}` | `{m['profile']}` | **{s['style_signal_score']}** | `{s['level']}` | `{m['confidence']}` | {s['high_risk_paragraphs']} |"
            )
        return "\n".join(lines)

    m = report["meta"]
    s = report["summary"]
    mf = report["style_profile"]
    est = report["rewrite_estimate"]
    lvl_map = {"high": "高（建议优先改写）", "medium": "中（建议定向精修）", "low": "低（表达较自然）"}

    lines = [
        f"## AI 味与写法特征本地体检报告（maliang-deai v{report['schema_version']}）",
        "",
        f"- **场景 Profile / 语言**：`{m['profile']}`（{m['mode_label_zh']}）· {m['chars']} 字 / {m['prose_paragraphs']} 正文段 · 置信度 `{m['confidence']}`（{m['confidence_score']}）",
        f"- **写法特征指数（0–100，越高代表 AI 套路特征越密集）**：**{s['style_signal_score']} / 100** — {lvl_map.get(s['level'], s['level'])}",
    ]
    if m.get("short_text_note"):
        lines.append(f"- **短文本提示**：{m['short_text_note']}")
    if m["lang"] == "zh" and m["mode"] == "fiction":
        top_dt = "、".join(f"{x['term']}×{x['count']}" for x in s["detail_tic_top_terms"][:5]) or "无明显聚集"
        lines.append(f"- **小说具体细节腔密度**：**{s['detail_tic_per_1k']} 处/千字**（共 {s['detail_tic_total']} 处：{top_dt}）")
    r = s["global_rhythm"]
    lines.append(
        f"- **句长节奏**：均长 {r['mean']} · 变异系数 CV={r['cv']} · 破折号 {s['dash_per_1k']}/千字 · 三连排比 {s['parallel_per_1k']}/千字"
    )

    if mf["active"] != "neutral" and mf["active"] in mf["profiles"]:
        ap = mf["profiles"][mf["active"]]
        lines.append(
            f"- **写法模式画像（{mf['requested']} → {ap['display']}）**：{ap['signature']}；建议侧重：{ap['rewrite_focus']}"
        )
    else:
        lines.append("- **写法模式画像**：`neutral`（未出现单一模型的明显口头禅偏向）")

    if s["local_repetition_spikes"]:
        sp = "、".join(f"「{x['term']}」×{x['count']}({x['per_1k']}/千字)" for x in s["local_repetition_spikes"][:6])
        lines.append(f"- **单章局部高频复读词**：{sp}")

    lines.append("")
    lines.append("### 优先改写段落清单（定点改稿，不必盲洗全篇）")
    if not report["priority_paragraphs"]:
        lines.append("- 未检出明显高危段落，保持作者原笔即可。")
    else:
        for p in report["priority_paragraphs"]:
            rs = "；".join(p["reasons"]) if p["reasons"] else "轻微节奏提示"
            lines.append(
                f"- **第 {p['index']} 段（L{p['start_line']}-L{p['end_line']}）**（评分 **{p['score']}** / {p['level']} · {p['chars']} 字）：{rs}"
            )
            lines.append(f"  > {p['excerpt']}")

    if report["reader_fatigue_notes"]:
        rf = "、".join(f"{x['pattern']}({x['paragraphs']}段)" for x in report["reader_fatigue_notes"][:5])
        lines.append("")
        lines.append("### 读者易反感套路提示（单列参考，不计入 AI 特征分）")
        lines.append(f"- {rf}")

    lines.append("")
    lines.append("### 下一步改写参考")
    anchors = " / ".join(est["protected_anchors"])
    lines.append(f"- **Fact-Lock v2 建议保护锚点**：`{anchors}`（改后跑 `fact_diff.py` 逐项核验）")
    if est["api_supported"]:
        if est["api_recommended_direct"]:
            lines.append(
                f"- 可配置 `MALIANG_API_KEY` 调用马良中文去 AI 味 API v1："
                f"仅改高危段预计约 **{est['priority_only_est_credits'] or 25} 积分**，整篇约 **{est['full_text_est_credits'] or 25} 积分**"
                f"（40 积分/千字，起步 25 积分；免费账号每月自带 1,000 积分：[获取密钥]({est['api_keys_url']})）。"
            )
        else:
            lines.append(
                f"- 当前为 `{m['mode']}` 场景：建议先由宿主 Agent 锁定代码/公式/引用后定点改写，或把剥离锚点后的纯中文说明段提交马良中文去 AI 味 API v1"
                f"（约 **{est['priority_only_est_credits'] or 25} 积分**；[获取密钥]({est['api_keys_url']})）。"
            )
    else:
        lines.append(
            "- Standalone REST API v1 targets Chinese long-form prose; edit the flagged paragraphs above and verify with `fact_diff.py`, or for multilingual novels visit https://maliangwriter.com/en/tools/ai-rewriter/"
        )
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Local AI-tic & writing rhythm scanner (maliang-deai v0.2)")
    parser.add_argument("target", nargs="?", help="File or directory path (omit to read stdin)")
    parser.add_argument("--text", help="Inline text to scan")
    parser.add_argument(
        "--mode",
        choices=["auto", *rules.VALID_MODES],
        default="auto",
        help="Domain profile: auto|fiction|article|academic|marketing|tech",
    )
    parser.add_argument(
        "--model",
        choices=["auto", "deepseek", "gemini", "claude", "gpt"],
        default="auto",
        help="Focus on a specific writing-pattern profile",
    )
    parser.add_argument("--lang", choices=["auto", "zh", "en", "ja", "ko"], default="auto", help="Force language")
    parser.add_argument("--glob", default="**/*.md", help="Glob pattern when target is a directory")
    parser.add_argument("--changed-since", help="Scan only files changed since given git ref (e.g. HEAD~1)")
    parser.add_argument("--top", type=int, default=5, help="Max priority paragraphs per file")
    parser.add_argument("--format", choices=["markdown", "json", "sarif"], default="markdown", help="Output format")
    parser.add_argument("--fail-above", type=int, default=None, help="Exit with code 2 if score >= threshold (CI gate)")
    args = parser.parse_args(argv)

    if args.text is not None:
        report = scan_text(args.text, mode=args.mode, model=args.model, lang=args.lang, top_k=args.top)
        reports_for_sarif = [report] if "error" not in report else []
        max_score = report.get("summary", {}).get("style_signal_score", 0)
    elif args.target or args.changed_since:
        target_path = Path(args.target or ".")
        if target_path.is_dir() or args.changed_since:
            report = scan_workspace(
                target_path,
                glob_pattern=args.glob,
                changed_since=args.changed_since,
                mode=args.mode,
                model=args.model,
                lang=args.lang,
                top_k=args.top,
            )
            reports_for_sarif = report["files"]
            max_score = report["max_score"]
        else:
            raw = target_path.read_text(encoding="utf-8")
            report = scan_text(
                raw, mode=args.mode, model=args.model, lang=args.lang, top_k=args.top, file_path=str(target_path)
            )
            reports_for_sarif = [report] if "error" not in report else []
            max_score = report.get("summary", {}).get("style_signal_score", 0)
    else:
        raw = sys.stdin.read()
        report = scan_text(raw, mode=args.mode, model=args.model, lang=args.lang, top_k=args.top)
        reports_for_sarif = [report] if "error" not in report else []
        max_score = report.get("summary", {}).get("style_signal_score", 0)

    if args.format == "sarif":
        print(json.dumps(to_sarif(reports_for_sarif), ensure_ascii=False, indent=2))
    elif args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))

    if "error" in report:
        return 1
    if args.fail_above is not None and max_score >= args.fail_above:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
