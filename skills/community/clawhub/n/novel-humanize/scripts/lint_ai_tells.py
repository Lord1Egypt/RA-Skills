#!/usr/bin/env python3
"""小说 AI 味启发式体检（规则驱动，规则在 references/lint-rules.json）。

用法:
    python3 lint_ai_tells.py <稿件.txt> [--genre general|webnovel|romance|mystery|literary]
                             [--json] [--md 报告.md] [--top N] [--rules 自定义规则.json]
    python3 lint_ai_tells.py --batch 目录 [--genre X] [--json] [--md 汇总.md] [--top N]

单文件与批量二选一；批量递归扫描目录下 .txt/.md，逐个摘要 + 汇总表，不并发、按路径排序。
只依赖标准库。输出的是"可疑特征"，不是判决。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_fidelity as fid  # noqa: E402
import safe_io  # noqa: E402
import style_profile as sp  # noqa: E402

WINDOW = 15  # 白名单上下文的左右窗口（字符）
MAX_BATCH_FILES = 100  # 批量目录上限，避免一次吞下整本书
BATCH_SUFFIXES = (".txt", ".md")
ANALYZE_ERRORS = (KeyError, ValueError, TypeError, re.error)


def compile_rules(rules):
    compiled = []
    for r in rules["rules"]:
        compiled.append({
            "id": r["id"], "name": r["name"], "category": r.get("category", "自定义"), "weight": r["weight"],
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
    exempt_genres = th.get("sentence_cv_exempt_genres", [])
    if genre not in exempt_genres and stats["paragraphs"] >= 6 and stats["sentence_cv"] < th["sentence_cv_low"]:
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
    short_limit = th.get("short_sample_chars", 600)
    short_sample = len(text) < short_limit
    return {
        "genre": genre, "paragraphs": len(paras), "chars": len(text),
        "total_score": round(total, 1), "score_per_kilo": round(density, 1), "level": level,
        "short_sample": short_sample,
        "sample_note": ("样本不足 %d 字，密度按千字折算会放大单条命中；指数仅供参考，不要据此判定稿件"
                        % short_limit) if short_sample else "",
        "stats": stats, "structural": structural, "top_ngrams": grams,
        "top": sorted(results, key=lambda r: -r["score"])[:top], "all": results,
    }


def print_report(rep):
    s = rep["stats"]
    print("体裁 %s ｜ 段落 %d ｜ 字数 %d ｜ 机器味指数 %.1f/千字 ｜ 等级：%s%s" % (
        rep["genre"], rep["paragraphs"], rep["chars"], rep["score_per_kilo"], rep["level"],
        "（短样本，仅供参考）" if rep.get("short_sample") else ""))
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
             "- 机器味指数：**%.1f/千字**（等级：%s）" % (rep["score_per_kilo"], rep["level"])]
    if rep.get("sample_note"):
        lines.append("- ⚠️ %s" % rep["sample_note"])
    lines += [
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


def collect_batch_files(directory):
    """递归收集目录下 .txt/.md，按路径排序；返回 (paths, 错误信息)。"""
    root = Path(directory)
    if not root.exists():
        return None, "批量目录不存在：%s（检查路径）" % directory
    if not root.is_dir():
        return None, "批量路径不是目录：%s（单文件请直接传稿件路径，不要加 --batch）" % directory
    paths = sorted((p for p in root.rglob("*")
                    if p.is_file() and p.suffix.lower() in BATCH_SUFFIXES),
                   key=lambda p: str(p))
    if not paths:
        return None, "批量目录里没有 .txt / .md 文件：%s" % directory
    if len(paths) > MAX_BATCH_FILES:
        return None, ("批量目录含 %d 个文本文件，超过上限 %d：%s；请分批后分别运行"
                      % (len(paths), MAX_BATCH_FILES, directory))
    return paths, None


def run_batch(paths, genre="general", top=10, rules=None):
    """逐文件体检，不并发；返回 (rows, errors)。单个文件失败不影响其余文件。"""
    rows, errors = [], []
    for p in paths:
        text, err = safe_io.read_text(str(p), "批量稿件")
        if err:
            errors.append(err)
            continue
        try:
            rep = analyze(text, genre=genre, top=top, rules=rules)
        except ANALYZE_ERRORS as e:
            errors.append("体检失败 %s：%s（检查规则文件是否完整）" % (p, e))
            continue
        rows.append({
            "file": str(p), "chars": rep["chars"], "paragraphs": rep["paragraphs"],
            "score_per_kilo": rep["score_per_kilo"], "level": rep["level"],
            "structural": len(rep["structural"]), "short_sample": rep["short_sample"],
        })
    return rows, errors


def _sorted_rows(rows):
    return sorted(rows, key=lambda r: (-r["score_per_kilo"], r["file"]))


def print_batch_report(rows, errors, found):
    print("批量体检：文本文件 %d ｜ 成功 %d ｜ 失败 %d" % (found, len(rows), len(errors)))
    print("\n逐文件摘要（按路径排序）：")
    for r in rows:
        print("  %s ｜ %d 字 ｜ %.1f/千字 ｜ %s ｜ 结构性问题 %d%s" % (
            r["file"], r["chars"], r["score_per_kilo"], r["level"], r["structural"],
            "（短样本）" if r["short_sample"] else ""))
    print("\n汇总（按机器味指数降序）：")
    print("| 文件 | 字数 | 指数/千字 | 等级 | 结构性问题 |")
    print("|---|---|---|---|---|")
    for r in _sorted_rows(rows):
        print("| %s | %d | %.1f | %s | %d |" % (
            r["file"], r["chars"], r["score_per_kilo"], r["level"], r["structural"]))


def to_batch_markdown(rows, errors, directory, found):
    lines = ["# 批量 AI 味体检报告", "",
             "- 目录：%s ｜ 文本文件 %d ｜ 成功 %d ｜ 失败 %d" % (directory, found, len(rows), len(errors)),
             "", "## 汇总（按机器味指数降序）", "",
             "| 文件 | 字数 | 机器味指数 | 等级 | 结构性问题 |",
             "|---|---|---|---|---|"]
    for r in _sorted_rows(rows):
        lines.append("| %s | %d | %.1f/千字 | %s | %d |" % (
            r["file"], r["chars"], r["score_per_kilo"], r["level"], r["structural"]))
    if errors:
        lines += ["", "## 失败文件", ""] + ["- " + e for e in errors]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="小说 AI 味启发式体检")
    ap.add_argument("file", nargs="?", help="UTF-8 文本稿件（与 --batch 二选一）")
    ap.add_argument("--batch", metavar="目录", help="批量体检目录（递归扫描 .txt/.md，最多 100 个文件）")
    ap.add_argument("--genre", default="general", choices=["general", "webnovel", "romance", "mystery", "literary"])
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--md", metavar="报告.md", help="同时写出 Markdown 报告（批量时为汇总报告）")
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--rules", help="自定义规则 JSON（默认 references/lint-rules.json）")
    a = ap.parse_args(argv)
    if bool(a.file) == bool(a.batch):
        ap.error("请在稿件路径与 --batch 目录之间二选一")
    rules = None
    if a.rules:
        rules, err = sp.load_rules_file(a.rules)
        if err:
            safe_io.warn(err)
            return 2
    if a.batch:
        paths, err = collect_batch_files(a.batch)
        if err:
            safe_io.warn(err)
            return 2
        rows, errors = run_batch(paths, a.genre, a.top, rules)
        for e in errors:
            safe_io.warn(e)
        if a.json:
            print(json.dumps({
                "batch": a.batch, "files_found": len(paths), "files_ok": len(rows),
                "failed": len(errors), "results": rows, "errors": errors,
            }, ensure_ascii=False, indent=2))
        else:
            print_batch_report(rows, errors, len(paths))
        if a.md:
            try:
                Path(a.md).write_text(to_batch_markdown(rows, errors, a.batch, len(paths)), encoding="utf-8")
            except OSError as e:
                safe_io.warn("报告写入失败：%s：%s（检查目录是否存在、是否可写）" % (a.md, e))
                return 2
            if not a.json:
                print("\n批量报告已写入 %s" % a.md)
        return 2 if errors else 0
    text, err = safe_io.read_text(a.file, "稿件")
    if err:
        safe_io.warn(err)
        return 2
    try:
        rep = analyze(text, genre=a.genre, top=a.top, rules=rules)
    except ANALYZE_ERRORS as e:
        safe_io.warn("体检失败：%s（检查规则文件是否从 references/lint-rules.json 复制完整）" % e)
        return 2
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print_report(rep)
    if a.md:
        try:
            Path(a.md).write_text(to_markdown(rep), encoding="utf-8")
        except OSError as e:
            safe_io.warn("报告写入失败：%s：%s（检查目录是否存在、是否可写）" % (a.md, e))
            return 2
        if not a.json:
            print("\n报告已写入 %s" % a.md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
