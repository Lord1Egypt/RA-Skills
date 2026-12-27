#!/usr/bin/env python3
"""Fact-Lock v2 Anchor Extractor & Diff Auditor.

Protects domain-specific factual and structural anchors across 5 modes:
- `fiction`: Arabic & Chinese numeric quantities, English tokens, dialogue quote pairs
- `article`: numbers, URLs, Markdown headings, English tokens
- `academic`: numbers, citations ([1], (Author, 2024), DOI, Fig./Table), LaTeX math ($...$/$$...$$), URLs, headings
- `marketing`: numbers, prices/discounts (¥99, $19.9, 50% OFF, 满300减50), URLs (incl. UTM), English tokens
- `tech`: numbers, fenced code blocks, inline code (`...`), CLI flags/env vars/API paths/versions, URLs, headings
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from . import rules
    from .scan_ai_tics import detect_language, detect_mode, non_ws_len, scan_text
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import rules  # type: ignore
    from scan_ai_tics import detect_language, detect_mode, non_ws_len, scan_text  # type: ignore


ARABIC_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?%?")
ZH_NUM_QTY_RE = re.compile(r"[零一二两三四五六七八九十百千万亿]{2,}(?:元|两|斤|岁|年|月|日|天|次|层|度|步|寸|米|公里|万|千|百)")
EN_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_-]{2,}(?![A-Za-z0-9_])")
ZH_QUOTES_RE = re.compile(r"“[^”\n]{1,400}”|「[^」\n]{1,400}」|『[^』\n]{1,400}』")
EN_QUOTES_RE = re.compile(r'"[^"\n]{2,400}"')

URL_RE = re.compile(r"https?://[^\s<>\"')\]）】，。]+")
PRICE_RE = re.compile(
    r"(?:[¥$€£]\s*\d+(?:[.,]\d+)?(?:\s*[kKmM万千])?|\d+(?:\.\d+)?\s*(?:元|块|折|%\s*OFF\b)|满\s*\d+\s*减\s*\d+)",
    re.IGNORECASE,
)
CITATION_RE = re.compile(
    r"\[\d+(?:\s*[-,–]\s*\d+)*\]"
    r"|\([A-Z][A-Za-z-]+(?:\s+(?:et\s+al\.|&\s+[A-Z][A-Za-z-]+))?,\s*(?:19|20)\d{2}[a-z]?\)"
    r"|(?:doi:\s*|https?://doi\.org/)10\.\d{4,9}/[^\s,;)]+"
    r"|(?:图|表|Fig\.|Figure|Table|Eq\.)\s*\d+(?:\.\d+)?",
    re.IGNORECASE,
)
EQUATION_RE = re.compile(r"\$\$[\s\S]+?\$\$|(?<!\$)\$(?!\s)[^$\n]{1,120}(?<!\s)\$(?!\$)")
FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]{1,120}`")
CLI_ENV_API_RE = re.compile(
    r"(?:--[a-z][a-z0-9-]{1,32}|(?<![A-Za-z0-9_])[A-Z][A-Z0-9_]{3,32}(?![A-Za-z0-9_])|/api/v\d+/[A-Za-z0-9_/{}-]+|\bv\d+\.\d+(?:\.\d+)?\b)"
)
HEADING_RE = re.compile(r"(?:^|\n)\s*#{1,3}\s+(.+)")


def _norm_code_block(block: str) -> str:
    compact = re.sub(r"\s+", " ", block.strip())
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()[:10]
    first_line = block.strip().splitlines()[0][:24]
    return f"{first_line}#{digest}"


def extract_fact_anchors(
    text: str,
    mode: str = "auto",
    lang: str = "auto",
) -> Dict[str, Any]:
    """Extract all protected Fact-Lock v2 anchors for the active domain mode."""
    detected_lang = lang if lang in ("zh", "en", "ja", "ko") else detect_language(text)
    detected_mode, _ = detect_mode(text, detected_lang, mode)
    active_anchor_types: List[str] = list(rules.MODES.get(detected_mode, {}).get("fact_anchors", ["numbers"]))

    # Strip fenced code blocks before counting prose numbers / English tokens so code edits don't double-count
    no_fenced = FENCED_CODE_RE.sub(" ", text)
    no_code_or_url = URL_RE.sub(" ", INLINE_CODE_RE.sub(" ", no_fenced))

    anchors: Dict[str, List[str]] = {}
    if "numbers" in active_anchor_types:
        num_src = no_code_or_url if detected_mode == "tech" else text
        anchors["numbers"] = ARABIC_NUM_RE.findall(num_src) + ZH_NUM_QTY_RE.findall(num_src)
    if "prices" in active_anchor_types:
        anchors["prices"] = [re.sub(r"\s+", "", m) for m in PRICE_RE.findall(text)]
    if "citations" in active_anchor_types:
        anchors["citations"] = [re.sub(r"\s+", " ", m).strip() for m in CITATION_RE.findall(text)]
    if "equations" in active_anchor_types:
        anchors["equations"] = [re.sub(r"\s+", " ", m).strip() for m in EQUATION_RE.findall(text)]
    if "code_blocks" in active_anchor_types:
        anchors["code_blocks"] = [_norm_code_block(b) for b in FENCED_CODE_RE.findall(text)]
    if "inline_code" in active_anchor_types:
        anchors["inline_code"] = INLINE_CODE_RE.findall(no_fenced)
    if "cli_flags_and_env" in active_anchor_types:
        anchors["cli_flags_and_env"] = CLI_ENV_API_RE.findall(no_fenced)
    if "urls" in active_anchor_types:
        anchors["urls"] = URL_RE.findall(text)
    if "english_tokens" in active_anchor_types and detected_lang == "zh":
        anchors["english_tokens"] = EN_TOKEN_RE.findall(no_code_or_url)
    if "dialogue_quotes" in active_anchor_types:
        q_re = ZH_QUOTES_RE if detected_lang in ("zh", "ja", "ko") else EN_QUOTES_RE
        anchors["dialogue_quotes"] = [f"quote#{i+1}" for i in range(len(q_re.findall(text)))]
    if "markdown_headings" in active_anchor_types:
        anchors["markdown_headings"] = [f"heading#{i+1}" for i in range(len(HEADING_RE.findall(text)))]

    return {
        "schema_version": rules.SCHEMA_VERSION,
        "lang": detected_lang,
        "mode": detected_mode,
        "active_anchor_types": active_anchor_types,
        "anchors": anchors,
        "counts": {k: len(v) for k, v in anchors.items()},
    }


def audit_fact_diff(
    original: str,
    rewritten: str,
    mode: str = "auto",
    model: str = "auto",
    include_unified_diff: bool = False,
) -> Dict[str, Any]:
    before_scan = scan_text(original, mode=mode, model=model)
    lang = before_scan.get("meta", {}).get("lang", "zh")
    resolved_mode = before_scan.get("meta", {}).get("mode", mode if mode != "auto" else "article")
    after_scan = scan_text(rewritten, mode=resolved_mode, model=model, lang=lang)

    orig_ext = extract_fact_anchors(original, mode=resolved_mode, lang=lang)
    new_ext = extract_fact_anchors(rewritten, mode=resolved_mode, lang=lang)

    anchor_checks: Dict[str, Dict[str, Any]] = {}
    all_anchors_pass = True

    for atype in orig_ext["active_anchor_types"]:
        o_list = orig_ext["anchors"].get(atype, [])
        n_list = new_ext["anchors"].get(atype, [])

        if atype == "dialogue_quotes":
            o_cnt, n_cnt = len(o_list), len(n_list)
            passed = (o_cnt == 0) or (abs(n_cnt - o_cnt) <= max(1, round(o_cnt * 0.25)))
            anchor_checks[atype] = {
                "passed": passed,
                "before_count": o_cnt,
                "after_count": n_cnt,
                "missing": [],
                "added": [],
            }
        elif atype == "markdown_headings":
            o_cnt, n_cnt = len(o_list), len(n_list)
            passed = (o_cnt == 0) or (o_cnt == n_cnt)
            anchor_checks[atype] = {
                "passed": passed,
                "before_count": o_cnt,
                "after_count": n_cnt,
                "missing": [],
                "added": [],
            }
        else:
            o_c, n_c = Counter(o_list), Counter(n_list)
            missing = list((o_c - n_c).elements())
            added = list((n_c - o_c).elements())
            passed = (len(missing) == 0 and len(added) == 0)
            anchor_checks[atype] = {
                "passed": passed,
                "before_count": len(o_list),
                "after_count": len(n_list),
                "missing": missing,
                "added": added,
            }
        if not anchor_checks[atype]["passed"]:
            all_anchors_pass = False

    # Backward-compatible summary fields
    num_chk = anchor_checks.get("numbers", {"passed": True, "missing": [], "added": []})
    en_chk = anchor_checks.get("english_tokens", {"passed": True, "missing": [], "added": []})
    q_re = ZH_QUOTES_RE if lang in ("zh", "ja", "ko") else EN_QUOTES_RE
    orig_quotes = len(q_re.findall(original))
    new_quotes = len(q_re.findall(rewritten))
    quote_ok = (orig_quotes == 0) or (abs(new_quotes - orig_quotes) <= max(1, round(orig_quotes * 0.25)))

    orig_len = max(1, non_ws_len(original))
    new_len = non_ws_len(rewritten)
    len_ratio = round(new_len / orig_len, 3)
    len_ok = 0.72 <= len_ratio <= 1.38

    fact_pass = all_anchors_pass and len_ok

    before_score = before_scan.get("summary", {}).get("style_signal_score", 0)
    after_score = after_scan.get("summary", {}).get("style_signal_score", 0)
    before_detail = before_scan.get("summary", {}).get("detail_tic_per_1k", 0.0)
    after_detail = after_scan.get("summary", {}).get("detail_tic_per_1k", 0.0)

    out: Dict[str, Any] = {
        "schema_version": rules.SCHEMA_VERSION,
        "mode": resolved_mode,
        "lang": lang,
        "fact_pass": fact_pass,
        "checks": {
            "digit_exact": num_chk["passed"],
            "missing_numbers": num_chk["missing"],
            "added_numbers": num_chk["added"],
            "english_tokens_preserved": en_chk["passed"],
            "missing_english_tokens": en_chk["missing"],
            "added_english_tokens": en_chk["added"],
            "dialogue_quotes_before": orig_quotes,
            "dialogue_quotes_after": new_quotes,
            "dialogue_quotes_ok": quote_ok,
            "length_ratio": len_ratio,
            "length_ok": len_ok,
        },
        "anchor_checks": anchor_checks,
        "style_delta": {
            "score_before": before_score,
            "score_after": after_score,
            "score_change": after_score - before_score,
            "detail_tic_per_1k_before": before_detail,
            "detail_tic_per_1k_after": after_detail,
        },
    }
    if include_unified_diff:
        diff_lines = list(
            difflib.unified_diff(
                original.splitlines(),
                rewritten.splitlines(),
                fromfile="original",
                tofile="rewritten",
                lineterm="",
                n=1,
            )
        )
        out["unified_diff"] = "\n".join(diff_lines)
    return out


def format_markdown(res: Dict[str, Any]) -> str:
    c = res["checks"]
    d = res["style_delta"]
    ac = res.get("anchor_checks", {})
    lines = [
        f"## 改写事实锁与去 AI 味对照核验（Fact-Lock v2 · `{res.get('mode', 'auto')}`）",
        "",
        f"- **事实锁总体结论**：{'PASS（全部启用锚点与篇幅比例均通过）' if res['fact_pass'] else 'CHECK（存在需人工复核的锚点变动）'}",
        f"- **写法特征指数变化（越低越自然）**：**{d['score_before']} → {d['score_after']}**（{d['score_change']:+d}）；细节腔密度：{d['detail_tic_per_1k_before']} → {d['detail_tic_per_1k_after']} / 千字",
        f"- **字数比例**：{c['length_ratio']}×（{'正常' if c['length_ok'] else '篇幅变化超出 0.72–1.38× 区间'}）",
        "",
        "### 分类锚点核验明细",
    ]
    for atype, detail in ac.items():
        status = "PASS" if detail["passed"] else "FAIL"
        extra = ""
        if detail["missing"] or detail["added"]:
            extra = f" — 缺失 `{detail['missing'][:5]}` / 新增 `{detail['added'][:5]}`"
        lines.append(f"- **`{atype}`**：{status}（{detail['before_count']} → {detail['after_count']}）{extra}")
    if res.get("unified_diff"):
        lines += ["", "```diff", res["unified_diff"], "```"]
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Fact-Lock v2 anchor extractor & rewrite diff auditor")
    parser.add_argument("original", help="Path to original text file")
    parser.add_argument("rewritten", nargs="?", help="Path to rewritten text file (omit with --extract)")
    parser.add_argument("--extract", action="store_true", help="Extract protected Fact-Lock anchors from original only")
    parser.add_argument("--mode", choices=["auto", *rules.VALID_MODES], default="auto")
    parser.add_argument("--model", choices=["auto", "deepseek", "gemini", "claude", "gpt"], default="auto")
    parser.add_argument("--diff", action="store_true", help="Include unified diff output")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = parser.parse_args(argv)

    orig = Path(args.original).read_text(encoding="utf-8")
    if args.extract:
        ext = extract_fact_anchors(orig, mode=args.mode)
        print(json.dumps(ext, ensure_ascii=False, indent=2))
        return 0

    if not args.rewritten:
        parser.error("rewritten file is required unless --extract is specified")

    rew = Path(args.rewritten).read_text(encoding="utf-8")
    res = audit_fact_diff(orig, rew, mode=args.mode, model=args.model, include_unified_diff=args.diff)
    if args.format == "json":
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(res))
    return 0 if res["fact_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
