#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""事实保全守卫：比对原文与改写稿，逐句 flag 一切改变事实范围的变更。

只做保全，不做改写、不做去 AI 味、不判断文笔。设计对标
processmission/agent-skills 的 compare_claims.py，用纯标准库重写。

检查维度：
  number      数字内容变化
  identifier  反引号标识符 / 拉丁标识符增删替换
  modality    模态词变化（必须/不得/应该/可以/可能/通常...）
  negation    否定数量变化
  polarity    否定数量不变但否定被绕着改写（句子重排）
  quantifier  量词变化（所有/部分/仅/唯一...）
  punctuation 仅标点/空格变化（低风险，仍列出）
  unlicensed  改写没有被任何已授权规则解释——要么给理由，要么撤回
  added       改写稿新增句子（守卫从不发明文本，新增必须说明来源）
  deleted     原文句子被删（必须说明是元文本/被规则命中）

退出码：0=无待说明变更；1=有待说明变更；2=用法/输入错误。
输入文件永不被修改。
"""
import argparse
import difflib
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = 1
SIMILARITY_DEFAULT = 0.55

# 授权规则白名单：规则键 -> 它可豁免的变更类型（逐类显式映射）。
# 未在表里的规则名一律不产生豁免；事实类变更（数字/标识符/模态/否定/
# 量词/polarity/unlicensed）永远不在任何规则的覆盖范围内。
# 2026-12-22 修（ClawHub 复审 SDI-4）：旧实现按「规则名包含 kind 子串」匹配，
# 调用方传 --licensed-rule number 就能压掉数字变更。
LICENSED_RULE_SCOPE = {
    "style-punctuation": ("punctuation",),
}
FACTUAL_KINDS = frozenset((
    "number", "identifier", "modality", "negation", "polarity",
    "quantifier", "added", "deleted", "unlicensed",
))


def exempted_kinds(licensed_rules):
    """返回被授权规则覆盖的 kind 集合（显式白名单；未知规则名忽略）。"""
    out = set()
    for r in licensed_rules or []:
        for k in LICENSED_RULE_SCOPE.get(str(r).strip(), ()):
            if k not in FACTUAL_KINDS:
                out.add(k)
    return out

# 句子切分：中文句末标点 + 英文句点（避开小数与常见缩写）
SENTENCE_PATTERN = re.compile(
    r".+?(?:[。！？；]+|[!?]+|(?<!\d)(?<!\be\.g)(?<!\bi\.e)(?<!\betc)\.(?=\s|$)|(?<!\d)\.(?=\s+[\"“'‘「]?[A-Z])|$)",
    re.S,
)

NUMBER = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?")
IDENTIFIER = re.compile(
    r"`([^`\n]+)`|\b([A-Za-z_][A-Za-z0-9_]*[._][A-Za-z0-9_.]*|[A-Z][A-Z0-9_]{2,})\b"
)
NEGATION = {
    "zh": re.compile(r"(?:不|未|非|无|没)[\u4e00-\u9fff]"),
    "en": re.compile(r"\b(?:not|no|never|without|cannot|n't)\b", re.IGNORECASE),
}
MODALITY = {
    "zh": re.compile(r"必须|不得|不应|应当|应该|可以|可能|尽量|通常|一般|至少|最多|恰好|要求|允许|禁止"),
    "en": re.compile(
        r"\b(?:must|must\s+not|should|may|can|cannot|may\s+not|usually|as\s+much\s+as\s+possible"
        r"|at\s+least|at\s+most|exactly|only|required?|allowed?)\b",
        re.IGNORECASE,
    ),
}
QUANTIFIER = {
    "zh": re.compile(r"所有|全部|任何|每个|每一个|部分|某些|唯一|若干|只|仅"),
    "en": re.compile(r"\b(?:all|every|each|any|some|only|exactly|none)\b", re.IGNORECASE),
}
CJK_PUNCT = "，。、；：！？（）「」『』《》,.;:!?()[]{}\"' \t\u3000"


def split_sentences(text):
    """按句末标点切句，返回 [(行号, 句子原文)]；空句丢弃。"""
    out = []
    for m in SENTENCE_PATTERN.finditer(text):
        s = m.group(0).strip()
        if not s:
            continue
        line = text.count("\n", 0, m.start()) + 1
        out.append((line, s))
    return out


def lang_of(s):
    """句子主语种：汉字多于拉丁字母则 zh，否则 en。"""
    han = len(re.findall(r"[\u4e00-\u9fff]", s))
    lat = len(re.findall(r"[A-Za-z]", s))
    return "zh" if han > lat else "en"


def tokens(pattern, s):
    return sorted(m.group(0) for m in pattern.finditer(s))


def strip_punct(s):
    return "".join(ch for ch in s if ch not in CJK_PUNCT)


def compare_pair(before, after):
    """比对一对句子，返回变更类型列表（可能多个）。"""
    kinds = []

    n_before, n_after = tokens(NUMBER, before), tokens(NUMBER, after)
    if n_before != n_after:
        kinds.append("number")

    id_before = tokens(IDENTIFIER, before)
    id_after = tokens(IDENTIFIER, after)
    # tokens() 返回整串匹配，反引号内容会被原样保留；比较集合即可
    if id_before != id_after:
        kinds.append("identifier")

    lang = lang_of(after) if lang_of(after) == lang_of(before) else lang_of(before)
    # 模态/量词必须比【集合】，不能只比数量：
    # "必须→可以"、"所有→部分" 数量相同但事实范围完全相反（实测踩过）
    for kind, table in (("modality", MODALITY), ("quantifier", QUANTIFIER)):
        a, b = tokens(table[lang], before), tokens(table[lang], after)
        if a != b:
            kinds.append(kind)

    neg_before, neg_after = tokens(NEGATION[lang], before), tokens(NEGATION[lang], after)
    if neg_before != neg_after:
        kinds.append("negation")

    # 否定词没变但句子被大幅重排 → 可能把否定绕着改写了
    if "negation" not in kinds and neg_before and neg_after:
        ratio = difflib.SequenceMatcher(None, strip_punct(before), strip_punct(after)).ratio()
        if ratio < SIMILARITY_DEFAULT:
            kinds.append("polarity")

    if not kinds and strip_punct(before) == strip_punct(after):
        kinds.append("punctuation")

    return kinds


def align(before_sents, after_sents, threshold):
    """贪心对齐：按 SequenceMatcher 相似度配对，剩余为新增/删除。"""
    used = set()
    pairs = []
    for i, (_, b) in enumerate(before_sents):
        best_j, best_score = None, 0.0
        for j, (_, a) in enumerate(after_sents):
            if j in used:
                continue
            score = difflib.SequenceMatcher(None, b, a).ratio()
            if score > best_score:
                best_j, best_score = j, score
        if best_j is not None and best_score >= threshold:
            used.add(best_j)
            pairs.append((i, best_j, best_score))
    added = [j for j in range(len(after_sents)) if j not in used]
    deleted = [i for i in range(len(before_sents)) if i not in {p[0] for p in pairs}]
    return pairs, added, deleted


def check(original, revised, threshold=SIMILARITY_DEFAULT, licensed_rules=None):
    """主入口。licensed_rules: 规则白名单键列表（LICENSED_RULE_SCOPE）。

    只有白名单内的规则名生效，且只豁免其映射的非事实类变更（如
    style-punctuation -> punctuation）；事实类与 unlicensed 永不豁免。"""
    licensed_rules = licensed_rules or []
    covered = exempted_kinds(licensed_rules)
    b = split_sentences(original)
    a = split_sentences(revised)
    pairs, added, deleted = align(b, a, threshold)
    findings = []

    for i, j, score in pairs:
        b_line, b_text = b[i]
        a_line, a_text = a[j]
        if b_text == a_text:
            continue
        kinds = compare_pair(b_text, a_text)
        if not kinds:
            kinds = ["unlicensed"]
        # 授权豁免只认显式白名单：每条 kind 都必须落在某条已授权规则的覆盖类型里，
        # 且事实类（含 unlicensed）永不在覆盖范围内。
        if kinds and all(k in covered for k in kinds):
            continue
        findings.append({
            "type": "changed",
            "kinds": kinds,
            "before": {"line": b_line, "text": b_text},
            "after": {"line": a_line, "text": a_text},
            "similarity": round(score, 3),
            "needs_reason": True,
        })

    for j in added:
        findings.append({
            "type": "added",
            "after": {"line": a[j][0], "text": a[j][1]},
            "needs_reason": True,
            "reason_hint": "守卫从不发明文本——新增句子必须能追溯到原文/用户/可核来源",
        })

    for i in deleted:
        findings.append({
            "type": "deleted",
            "before": {"line": b[i][0], "text": b[i][1]},
            "needs_reason": True,
            "reason_hint": "删除需说明：是元文本，还是被哪条规则命中",
        })

    return {
        "schema": SCHEMA_VERSION,
        "summary": {
            "original_sentences": len(b),
            "revised_sentences": len(a),
            "paired": len(pairs),
            "added": len(added),
            "deleted": len(deleted),
            "findings": len(findings),
            "clean": len(findings) == 0,
        },
        "settings": {"similarity_threshold": threshold,
                     "licensed_rules": licensed_rules,
                     "licensed_rules_effective": sorted(covered),
                     "licensed_rules_ignored": sorted(
                         r for r in licensed_rules if r not in LICENSED_RULE_SCOPE)},
        "findings": findings,
    }


def render_text(report):
    s = report["summary"]
    lines = [
        "事实保全报告",
        "原文 %d 句 / 改写 %d 句 / 配对 %d / 新增 %d / 删除 %d / 待说明 %d"
        % (s["original_sentences"], s["revised_sentences"], s["paired"],
           s["added"], s["deleted"], s["findings"]),
    ]
    if s["clean"]:
        lines.append("结论：无待说明变更。")
        return "\n".join(lines)
    lines.append("结论：以下变更需要逐条说明理由，否则撤回。")
    for n, f in enumerate(report["findings"], 1):
        if f["type"] == "changed":
            lines.append("\n[%d] 改写 %s  L%d → L%d" % (
                n, "/".join(f["kinds"]), f["before"]["line"], f["after"]["line"]))
            lines.append("  原文: " + f["before"]["text"])
            lines.append("  改写: " + f["after"]["text"])
        elif f["type"] == "added":
            lines.append("\n[%d] 新增  L%d" % (n, f["after"]["line"]))
            lines.append("  改写: " + f["after"]["text"])
            lines.append("  " + f["reason_hint"])
        else:
            lines.append("\n[%d] 删除  L%d" % (n, f["before"]["line"]))
            lines.append("  原文: " + f["before"]["text"])
            lines.append("  " + f["reason_hint"])
    return "\n".join(lines)


def main():
    p = argparse.ArgumentParser(description="事实保全守卫：比对原文与改写稿，flag 所有改变事实的变更")
    p.add_argument("--original", required=True, help="原文路径")
    p.add_argument("--revised", required=True, help="改写稿路径")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--threshold", type=float, default=SIMILARITY_DEFAULT, help="句子配对相似度阈值")
    p.add_argument("--licensed-rule", action="append", default=[],
                   help="已授权的规则键（可重复），仅支持白名单内的非事实类规则"
                        "（如 style-punctuation），其余规则名被忽略")
    args = p.parse_args()

    if not 0 < args.threshold <= 1:
        print(json.dumps({"error": "--threshold 必须在 (0, 1] 区间"}, ensure_ascii=False))
        return 2
    for name, path in (("原文", args.original), ("改写稿", args.revised)):
        if not Path(path).is_file():
            print(json.dumps({"error": "%s文件不存在: %s" % (name, path)}, ensure_ascii=False))
            return 2

    original = Path(args.original).read_text(encoding="utf-8-sig")
    revised = Path(args.revised).read_text(encoding="utf-8-sig")
    report = check(original, revised, args.threshold, args.licensed_rule)

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(render_text(report))
    return 0 if report["summary"]["clean"] else 1


if __name__ == "__main__":
    sys.exit(main())
