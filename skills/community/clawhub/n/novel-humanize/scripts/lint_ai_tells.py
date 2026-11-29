#!/usr/bin/env python3
"""小说 AI 味启发式体检（规则驱动，规则在 references/lint-rules.json）。

用法:
    python3 lint_ai_tells.py <稿件.txt> [--genre general|webnovel|romance|mystery|literary]
                             [--json] [--md 报告.md] [--top N] [--rules 自定义规则.json]

只依赖标准库。输出的是"可疑特征"，不是判决。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_fidelity as fid  # noqa: E402
import style_profile as sp  # noqa: E402

WINDOW = 15  # 白名单上下文的左右窗口（字符）


def compile_rules(rules):
    compiled = []
    for r in rules["rules"]:
        compiled.append({
            "id": r["id"], "name": r["name"], "category": r["category"], "weight": r["weight"],
            "genre_weight": r.get("genre_weight", {}),
            "re": re.compile(r["regex"]),
            "wl": [re.compile(w["context"]) for w in rules.get("whitelist", []) if w["rule"] == r["id"]],
        })
    return compiled


def _whitelisted(par, start, end, patterns):
    if not patterns:
        return False
    window = par[max(0, start - WINDOW): end + WINDOW]
    return any(p.search(window) for p in patterns)


def lint_paragraph(par, compiled, genre):
    hits = []
    for r in compiled:
        mult = r["genre_weight"].get(genre, 1.0)
        if mult == 0:
            continue
        n = sum(1 for m in r["re"].finditer(par) if not _whitelisted(par, m.start(), m.end(), r["wl"]))
        if n:
            hits.append({"rule": r["name"], "id": r["id"], "count": n, "weight": round(r["weight"] * mult * n, 1)})
    return hits


def analyze(text, genre="general", top=10, rules=None):
    rules = rules or sp.load_rules()
    compiled = compile_rules(rules)
    paras = sp.split_paragraphs(text)
    cliche_re = re.compile(rules["cliche4"])
    cliche_w = rules.get("cliche4_weight", {}).get(genre, 2)
    th = rules["stats_thresholds"]

    results = []
    for i, p in enumerate(paras, 1):
        hits = lint_paragraph(p, compiled, genre)
        n4 = len(cliche_re.findall(p))
        if n4 and cliche_w:
            hits.append({"rule": "四字套话堆叠", "id": "cliche4", "count": n4, "weight": round(cliche_w * n4, 1)})
        lens = [len(s) for s in sp.split_sentences(p)]
        if len(lens) >= 4 and (max(lens) - min(lens)) / (sum(lens) / len(lens)) < 0.35:
            hits.append({"rule": "句长过于整齐", "id": "uniform_sentence", "count": 1, "weight": 2})
        if sp.ANY_QUOTE.search(p) and len(sp.ANY_QUOTE.sub("", p).strip()) < 4 and len(p) > 80:
            hits.append({"rule": "整段纯对白，无动作/停顿", "id": "pure_dialogue", "count": 1, "weight": 1})
        results.append({"para": i, "score": round(sum(h["weight"] for h in hits), 1), "chars": len(p),
                        "preview": p[:40], "hits": hits})

    stats = sp.text_stats(text, rules)
    structural = []
    # 网文短段是常态，不做段落均匀性判断
    if genre != "webnovel" and stats["paragraphs"] >= 6 and stats["para_cv"] < th["para_cv_low"]:
        structural.append({"rule": "段落长度过于均匀（CV=%.2f）" % stats["para_cv"], "weight": 3})
    if stats["paragraphs"] >= 6 and stats["sentence_cv"] < th["sentence_cv_low"]:
        structural.append({"rule": "全文句长过于均匀（CV=%.2f）" % stats["sentence_cv"], "weight": 3})
    if stats["dialogue_char_ratio"] < th["dialogue_ratio_low"] and stats["chars"] > 1500:
        structural.append({"rule": "对白占比过低（%.0f%%），叙述独大" % (stats["dialogue_char_ratio"] * 100), "weight": 2})
    if stats["dash_per_kilo"] > th["dash_per_kilo"]:
        structural.append({"rule": "破折号过密（%.1f/千字）" % stats["dash_per_kilo"], "weight": 2})
    if stats["di_per_kilo"] > th["di_per_kilo"]:
        structural.append({"rule": "「X地」副词过密（%.1f/千字）" % stats["di_per_kilo"], "weight": 2})

    grams = sp.top_ngrams(text, rules, extra_stop=fid.auto_names(text))
    if grams:
        structural.append({"rule": "高频短语复现：" + "、".join("%s×%d" % g for g in grams[:5]), "weight": 3})

    kilo = max(1.0, len(text) / 1000.0)
    total = sum(r["score"] for r in results) + sum(s["weight"] for s in structural)
    density = total / kilo
    level = "高" if density >= 15 else ("中" if density >= 6 else "低")
    return {
        "genre": genre, "paragraphs": len(paras), "chars": len(text),
        "total_score": round(total, 1), "score_per_kilo": round(density, 1), "level": level,
        "stats": stats, "structural": structural, "top_ngrams": grams,
        "top": sorted(results, key=lambda r: -r["score"])[:top], "all": results,
    }


def print_report(rep):
    s = rep["stats"]
    print("体裁 %s ｜ 段落 %d ｜ 字数 %d ｜ 机器味指数 %.1f/千字 ｜ 等级：%s" % (
        rep["genre"], rep["paragraphs"], rep["chars"], rep["score_per_kilo"], rep["level"]))
    print("整篇：句长均值 %s（CV %s）｜ 段落中位 %s 字 ｜ 对白占比 %.0f%% ｜ 破折号 %s/千字 ｜ 「地」%s/千字" % (
        s["sentence_mean"], s["sentence_cv"], s["para_median"], s["dialogue_char_ratio"] * 100,
        s["dash_per_kilo"], s["di_per_kilo"]))
    if rep["structural"]:
        print("结构性问题：")
        for x in rep["structural"]:
            print("  - %s" % x["rule"])
    print("\n优先重写的段落：")
    shown = False
    for r in rep["top"]:
        if r["score"] == 0:
            break
        shown = True
        print("  第%d段 [%s分, %d字] %s" % (r["para"], r["score"], r["chars"],
                                      "；".join("%s×%d" % (h["rule"], h["count"]) for h in r["hits"])))
        print("      「%s…」" % r["preview"].replace("\n", " "))
    if not shown:
        print("  （未命中任何规则）")


def to_markdown(rep):
    s = rep["stats"]
    lines = ["# AI 味体检报告", "",
             "- 体裁：%s ｜ 字数：%d ｜ 段落：%d" % (rep["genre"], rep["chars"], rep["paragraphs"]),
             "- 机器味指数：**%.1f/千字**（等级：%s）" % (rep["score_per_kilo"], rep["level"]),
             "- 句长均值 %s / CV %s ｜ 段落中位 %s 字 / CV %s ｜ 对白占比 %.0f%%" % (
                 s["sentence_mean"], s["sentence_cv"], s["para_median"], s["para_cv"], s["dialogue_char_ratio"] * 100),
             ""]
    if rep["structural"]:
        lines += ["## 结构性问题", ""] + ["- " + x["rule"] for x in rep["structural"]] + [""]
    lines += ["## 优先重写的段落", "", "| 段 | 分 | 字数 | 命中 | 开头 |", "|---|---|---|---|---|"]
    for r in rep["top"]:
        if r["score"] == 0:
            break
        lines.append("| %d | %s | %d | %s | %s… |" % (
            r["para"], r["score"], r["chars"],
            "；".join("%s×%d" % (h["rule"], h["count"]) for h in r["hits"]).replace("|", "｜"),
            r["preview"].replace("\n", " ").replace("|", "｜")))
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="小说 AI 味启发式体检")
    ap.add_argument("file", help="UTF-8 文本稿件")
    ap.add_argument("--genre", default="general", choices=["general", "webnovel", "romance", "mystery", "literary"])
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--md", metavar="报告.md", help="同时写出 Markdown 报告")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--rules", help="自定义规则 JSON（默认 references/lint-rules.json）")
    a = ap.parse_args(argv)
    rules = json.loads(Path(a.rules).read_text(encoding="utf-8")) if a.rules else None
    rep = analyze(Path(a.file).read_text(encoding="utf-8"), genre=a.genre, top=a.top, rules=rules)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print_report(rep)
    if a.md:
        Path(a.md).write_text(to_markdown(rep), encoding="utf-8")
        if not a.json:
            print("\n报告已写入 %s" % a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
