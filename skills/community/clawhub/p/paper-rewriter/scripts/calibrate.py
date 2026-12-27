# -*- coding: utf-8 -*-
"""calibrate — 密度阈值校准证据工具（v5.9.0）。

把评分里的密度阈值（em-dash/「——」/段落开头五信号（词密度/段落占比两类））从文档声明变成
可复核证据：在指定语料目录上逐文件实测信号密度，输出「阈值 vs 人稿/AI 稿
分布」校准表。口径与运行时评分完全一致——阈值单一真源 =
`hxt_core.DENSITY_THRESHOLDS`（本工具与 scan() 共用同一张表，不存在第二处
字面量）。

校准判据（机器可验，exit code 承载）：
  - 人稿语料（文件名 human_ 开头）不得触发任何密度信号——触发即 exit 1
    （阈值把正当修辞误伤 = 校准失效，必须回炉）；
  - AI 稿语料（ai_ 开头）触发与否只记录不判定（演示语料非金标，命中数据
    仅供分布参考，不构成检测力声明——本工具不做也不支持「检测器」口径）。

语料：
  - 包内随附精简演示语料 `references/calib_corpus/`（合成演示句段，6 文件，
    非任何真实稿件、非任何外部项目语料）；
  - 开发仓库另有全量 `tests/corpus_*.txt`，用 `--corpus-dir tests` 指定；
  - 任意目录皆可（`--corpus-dir 你的目录`，按 ai_*/human_* 前缀分组）。

零网络、零子进程、只读语料与包内模块、不写盘。

用法：
  python scripts/calibrate.py                 # 人读校准表
  python scripts/calibrate.py --corpus-dir tests
  python scripts/calibrate.py --json          # 机器可读
  python scripts/calibrate.py --sweep         # 词表资产统计（v5.32.0）：双语言词表各键条目数+_meta.lib_version/counts 对账
#   python scripts/calibrate.py --stats                 # 资产盘点口径

# 阈值网格扫描（v5.23.0）：各档位下人稿/AI
                                              # 触发边际表——阈值位置的证据面，不构成检测力声明
"""
import json
import os
import re
import sys
import glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)

import hxt_core

TH = hxt_core.DENSITY_THRESHOLDS


def _scan_file(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    lang = hxt_core.detect_language(text)
    r = hxt_core.scan(text, lang=None, profile="academic", source_ext=".txt")
    st = r.get("stats") or {}
    return {
        "file": os.path.basename(path),
        "group": "human" if "human" in os.path.basename(path).lower() else "ai",
        "lang": r.get("lang") or lang,
        "score": r.get("score"),
        "densities": {sig: st.get(spec[0]) for sig, spec in TH.items()},
        "counts": {sig: st.get(spec[5]) for sig, spec in TH.items()},
        "scales": {sig: (st.get(spec[3]) if spec[3] else None)
                   for sig, spec in TH.items()},
        "hit_categories": sorted(r.get("categories") or {}),
    }


def calibrate(corpus_dir):
    files = sorted(glob.glob(os.path.join(corpus_dir, "*.txt")))
    if not files:
        raise ValueError("语料目录无 .txt：%s" % corpus_dir)
    entries = [_scan_file(f) for f in files]

    rows = []
    for sig, spec in TH.items():
        _, thr, min_hits, scale_key, scale_min, _cnt, desc = spec
        human_hit = [e for e in entries if e["group"] == "human"
                     and e["densities"][sig] is not None
                     and (scale_key is None
                          or (e["scales"][sig] or 0) >= (scale_min or 0))
                     and e["densities"][sig] >= thr
                     and (e["counts"][sig] or 0) >= min_hits]
        human_d = [e["densities"][sig] for e in entries
                   if e["group"] == "human" and e["densities"][sig] is not None]
        ai_d = [e["densities"][sig] for e in entries
                if e["group"] == "ai" and e["densities"][sig] is not None]
        rows.append({
            "signal": sig,
            "threshold": thr,
            "min_hits": min_hits,
            "scale_gate": ("%s≥%s" % (scale_key, scale_min)) if scale_key else "段落≥5",
            "human_max": max(human_d) if human_d else None,
            "ai_values": sorted(ai_d, reverse=True),
            # 与运行时完全同款条件（规模门槛 AND 密度达标 AND 命中数达标）=human_clears False
            # 才算真正触发；只到密度未到命中数的属「贴近但未触发」，不算失效
            "human_clears": not human_hit,
            "human_hit_files": [e["file"] for e in human_hit],
            "desc": desc,
        })

    human_files = [e["file"] for e in entries if e["group"] == "human"]
    if not human_files:
        rows.append({"signal": "__warning__", "threshold": None,
                     "min_hits": None, "scale_gate": None, "human_max": None,
                     "ai_values": [], "human_clears": True,
                     "human_hit_files": [],
                     "desc": "人稿组为空（目录内无 human* 文件）——本次校准无人稿判据，"
                             "CALIBRATION_OK 属空真，请补 human_* 语料后重跑"})
    violations = ["%s: 人稿 %s 触发（密度=%.2f ≥ %.2f 且命中 ≥%d）=校准失效"
                  % (r["signal"], ",".join(r["human_hit_files"]) or "?",
                     r["human_max"], r["threshold"], r["min_hits"])
                  for r in rows if not r["human_clears"]]
    return {"corpus_dir": os.path.relpath(corpus_dir, ROOT),
            "files": entries, "table": rows, "violations": violations}


def _render(rep):
    lines = ["=" * 66,
             "密度阈值校准表（阈值真源 = hxt_core.DENSITY_THRESHOLDS）",
             "语料: %s（%d 文件，ai_*/human_* 前缀分组）" % (
                 rep["corpus_dir"], len(rep["files"])),
             "=" * 66]
    for r in rep["table"]:
        if r["signal"] == "__warning__":
            lines.append("⚠ %s" % r["desc"])
            continue
        hm = "无数据" if r["human_max"] is None else "%.3f" % r["human_max"]
        ai = " ".join("%.2f" % v for v in r["ai_values"]) or "无数据"
        ok = "✓ 人稿未触发" if r["human_clears"] else "✗ 人稿触发: %s（校准失效）" % ",".join(r["human_hit_files"])
        lines.append("信号 %s｜阈值 %s（%s）" % (r["signal"], r["threshold"], r["scale_gate"]))
        lines.append("  %s" % r["desc"])
        lines.append("  人稿最大密度: %s | AI 稿密度: %s → %s" % (hm, ai, ok))
    lines.append("-" * 66)
    if rep["violations"]:
        lines.append("CALIBRATION_FAIL（%d 项）:" % len(rep["violations"]))
        lines.extend("  - " + v for v in rep["violations"])
    else:
        lines.append("CALIBRATION_OK（全部密度信号在人稿语料上低于阈值——校准成立）")
    return "\n".join(lines)


SWEEP_FACTORS = (0.4, 0.6, 0.8, 1.0, 1.2, 1.5)


def _sweep(corpus_dir):
    """阈值网格扫描（v5.23.0）：每个密度信号在现役阈值的 0.4×~1.5× 网格上
    统计人稿/AI 稿触发数（运行时同款条件：规模门槛 AND 密度达标 AND 命中数达标）。
    用途=展示现役档的安全边际（人稿零触发的最宽档位），为阈值复核提供证据面。
    AI 稿触发数只记录不判定（语料非金标，不构成检测力声明）。"""
    files = sorted(glob.glob(os.path.join(corpus_dir, "*.txt")))
    if not files:
        raise ValueError("语料目录无 .txt：%s" % corpus_dir)
    entries = [_scan_file(f) for f in files]
    humans = [e for e in entries if e["group"] == "human"]
    ais = [e for e in entries if e["group"] == "ai"]
    if not humans:
        print("⚠ 人稿组为空——扫描无人稿判据，结果仅作分布参考", file=sys.stderr)

    def _hits_at(sig, spec, factor):
        _, thr, min_hits, scale_key, scale_min, _cnt, _desc = spec
        n_h, n_a = 0, 0
        for e in entries:
            d = e["densities"][sig]
            if d is None:
                continue
            if scale_key is not None and (e["scales"][sig] or 0) < (scale_min or 0):
                continue
            if (e["counts"][sig] or 0) < min_hits:
                continue
            if d >= thr * factor:
                if e["group"] == "human":
                    n_h += 1
                else:
                    n_a += 1
        return n_h, n_a

    table = []
    for sig, spec in TH.items():
        row = {"signal": sig, "threshold": spec[1], "cells": [],
               "human_max": max((e["densities"][sig] or 0) for e in humans) if humans else None,
               "desc": spec[6]}
        for f in SWEEP_FACTORS:
            n_h, n_a = _hits_at(sig, spec, f)
            row["cells"].append({"factor": f, "thr": round(spec[1] * f, 4),
                                 "human": n_h, "ai": n_a,
                                 "current": f == 1.0})
        table.append(row)
    violations = ["%s: 现役档人稿触发 %d 件（校准失效）" % (r["signal"],
                  next(c["human"] for c in r["cells"] if c["current"]))
                  for r in table
                  if next(c["human"] for c in r["cells"] if c["current"]) > 0]
    return {"sweep": True, "corpus_dir": os.path.relpath(corpus_dir, ROOT),
            "files": len(entries), "human_files": len(humans), "ai_files": len(ais),
            "factors": list(SWEEP_FACTORS), "table": table, "violations": violations}


def _render_sweep(rep):
    lines = ["=" * 66,
             "阈值网格扫描（现役阈值 × %s）" % "/".join("%.1f" % f for f in rep["factors"]),
             "语料: %s（%d 文件：人稿 %d / AI 稿 %d；触发条件与运行时同款）" % (
                 rep["corpus_dir"], rep["files"], rep["human_files"], rep["ai_files"]),
             "=" * 66]
    for r in rep["table"]:
        lines.append("信号 %s｜现役阈值 %s｜人稿最大密度 %s" % (
            r["signal"], r["threshold"],
            "无数据" if r["human_max"] is None else "%.3f" % r["human_max"]))
        cells = " | ".join(
            "%s%.2f×=%.3f:人%d/A%d%s" % ("[" if c["current"] else "", c["factor"], c["thr"],
                                          c["human"], c["ai"], "]" if c["current"] else "")
            for c in r["cells"])
        lines.append("  %s" % cells)
    lines.append("-" * 66)
    lines.append("口径：人稿触发数=误伤面证据（现役档应为 0）；AI 触发数只记录不判定"
                 "（语料非金标，不构成检测力声明）。")
    if rep["violations"]:
        lines.append("CALIBRATION_FAIL（现役档 %d 项）:" % len(rep["violations"]))
        lines.extend("  - " + v for v in rep["violations"])
    else:
        lines.append("CALIBRATION_OK（现役档人稿零触发——校准成立；相邻档边际见上表）")
    return "\n".join(lines)


_LEX_KEYS = ("vocabulary", "ai_freq_vocab", "term_guards",
             "auto_fixes", "aggressive_fixes", "regex_signals")


def _lex_stats():
    """词表资产统计（v5.32.0）：双语言词表各键条目数+_meta.lib_version/counts
    对账——counts 与实际不符=资产漂移（exit 1）。盘点口径，非检测力声明。"""
    table, violations = {}, []
    for lang in ("zh", "en"):
        path = os.path.join(HERE, "patterns_%s.json" % lang)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        meta = data.get("_meta") or {}
        counts = {k: len(data.get(k) or []) for k in _LEX_KEYS if k in data}
        declared = meta.get("counts") or {}
        drift = {k: [declared.get(k), counts[k]] for k in counts
                 if declared.get(k) != counts[k]}
        table[lang] = {"lib_version": meta.get("lib_version", "未标注"),
                       "counts": counts, "declared": declared, "drift": drift}
        if drift:
            violations.append("%s 词表 _meta.counts 漂移：%s（改词表须同步 counts——"
                              "资产盘点口径）" % (lang, drift))
        if not meta.get("lib_version"):
            violations.append("%s 词表缺 _meta.lib_version（词表代际戳）" % lang)
    return {"stats": True, "table": table, "violations": violations}


def _render_lex_stats(rep):
    lines = ["=" * 60, "词表资产统计（盘点口径，非检测力声明）", "=" * 60]
    for lang, v in rep["table"].items():
        lines.append("%s 词表：lib_version=%s" % (lang, v["lib_version"]))
        for k, n in v["counts"].items():
            mark = "" if v["declared"].get(k) == n else "  ← declared=%s" % v["declared"].get(k)
            lines.append("  %-18s %3d%s" % (k, n, mark))
    lines.append("-" * 60)
    if rep["violations"]:
        lines.append("LEX_STATS_FAIL（%d 项）:" % len(rep["violations"]))
        lines.extend("  - " + x for x in rep["violations"])
    else:
        lines.append("LEX_STATS_OK（counts 与实际一致——资产对账成立）")
    return "\n".join(lines)


def main():
    argv = sys.argv[1:]
    coverage = "--coverage" in argv
    sweep = "--sweep" in argv
    stats_flag = "--stats" in argv
    if stats_flag and (coverage or sweep):
        print("错误: --stats 与 --coverage/--sweep 互斥", file=sys.stderr)
        sys.exit(2)
    if coverage and sweep:
        print("错误: --coverage 与 --sweep 互斥（词表覆盖统计 vs 阈值网格扫描，二选一）",
              file=sys.stderr)
        sys.exit(2)
    as_json = "--json" in argv
    pos = [a for a in argv if not a.startswith("--")]
    cdir = None
    if "--corpus-dir" in argv:
        i = argv.index("--corpus-dir")
        if i + 1 >= len(argv) or argv[i + 1].startswith("--"):
            print("错误: --corpus-dir 需要目录参数", file=sys.stderr)
            sys.exit(2)
        cdir = argv[i + 1]
    if not cdir:
        bundled = os.path.join(ROOT, "references", "calib_corpus")
        cdir = bundled if os.path.isdir(bundled) else os.path.join(ROOT, "tests")
    if coverage:
        import glob as _g
        _csv_vals = {argv[i + 1] for i, x in enumerate(argv) if x == "--csv-out" and i + 1 < len(argv)}
        _pos_real = [x for x in pos if x not in _csv_vals]
        if _pos_real:
            cdir = _pos_real[0]
        _files = sorted(x for x in _g.glob(os.path.join(cdir, "*.txt")))
        if not _files:
            print("错误: 目录无 .txt（%s）" % cdir, file=sys.stderr)
            sys.exit(2)
        _vocab = (hxt_core.load_patterns("zh", extra=None).get("vocabulary", [])
                  + hxt_core.load_patterns("en", extra=None).get("vocabulary", []))
        _zh_ws = [e["w"] for e in hxt_core.load_patterns("zh").get("vocabulary", [])]
        _en_ws = [e["w"].lower() for e in hxt_core.load_patterns("en").get("vocabulary", [])]
        _hit_zh, _hit_en, _total_zh, _total_en = set(), set(), 0, 0
        for fp in _files:
            try:
                _t = open(fp, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            _is_en = "en" in os.path.basename(fp).lower()
            for w in _zh_ws:
                if w in _t:
                    _hit_zh.add(w)
            for w in _en_ws:
                if re.search(r"\b" + re.escape(w) + r"\b", _t, re.IGNORECASE):
                    _hit_en.add(w)
            if _is_en:
                _total_en += 1
            else:
                _total_zh += 1
        _unhit_zh = [w for w in _zh_ws if w not in _hit_zh]
        _unhit_en = [w for w in _en_ws if w.lower() not in {x.lower() for x in _hit_en}]
        _csv_out = None
        if "--csv-out" in argv:
            _i = argv.index("--csv-out")
            if _i + 1 < len(argv):
                _csv_out = argv[_i + 1]
        rep = {"coverage": True,
               "corpus_dir": os.path.relpath(cdir, ROOT),
               "zh_total": len(_zh_ws), "zh_hit": len(_hit_zh),
               "en_total": len(_en_ws), "en_hit": len(_hit_en),
               "unhit_zh": _unhit_zh[:20], "unhit_en": _unhit_en[:20],
               "violations": [], "files": [], "table": []}
        if as_json:
            print(json.dumps(rep, ensure_ascii=False, indent=1))
        else:
            print("词表覆盖统计（语料 %s）" % rep["corpus_dir"])
            print("  CN 词表 %d 词，语料命中 %d（%d 文件）" % (rep["zh_total"], rep["zh_hit"], _total_zh))
            print("  EN 词表 %d 词，语料命中 %d（%d 文件）" % (rep["en_total"], rep["en_hit"], _total_en))
            print("  未命中样例 ZH: %s" % "、".join(rep["unhit_zh"][:8]))
            print("  未命中样例 EN: %s" % ", ".join(rep["unhit_en"][:8]))
            print("  口径：覆盖统计是词表资产盘点（哪些词在本语料无样本），非检测力声明。")
        if _csv_out:
            import csv as _csvc
            with open(_csv_out, "w", encoding="utf-8-sig", newline="") as cf:
                _cw = _csvc.writer(cf)
                _cw.writerow(["lang", "total", "hit", "unhit_sample"])
                _cw.writerow(["zh", rep["zh_total"], rep["zh_hit"], " ".join(rep["unhit_zh"][:6])])
                _cw.writerow(["en", rep["en_total"], rep["en_hit"], " ".join(rep["unhit_en"][:6])])
            print("覆盖统计 CSV 已写入 %s" % _csv_out, file=sys.stderr)
        sys.exit(0)
    if sweep:
        try:
            rep = _sweep(cdir)
        except ValueError as e:
            print("错误: %s" % e, file=sys.stderr)
            sys.exit(2)
        if as_json:
            print(json.dumps(rep, ensure_ascii=False, indent=1))
        else:
            print(_render_sweep(rep))
        sys.exit(1 if rep["violations"] else 0)
    if stats_flag:
        rep = _lex_stats()
        if as_json:
            print(json.dumps(rep, ensure_ascii=False, indent=1))
        else:
            print(_render_lex_stats(rep))
        sys.exit(1 if rep["violations"] else 0)
    try:
        rep = calibrate(cdir)
    except ValueError as e:
        print("错误: %s" % e, file=sys.stderr)
        sys.exit(2)
    if as_json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        print(_render(rep))
    sys.exit(1 if rep["violations"] else 0)


if __name__ == "__main__":
    main()
