#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""qc_fix — 质检结果的自动修复器

只做**确定性替换**（原词→新词一一对应，或纯标点/格式操作）。
不做需要判断的改写（那是模型层的活）。

能修的：
  - 标点：冒号→逗号、破折号→逗号、双引号→「」
  - AI 词：填充短语删除、连接词删除、踩雷词→平实说法
  - 禁用标点与堆叠副词的一处保留
  - NNY 变体拆解
  - 自问自答老师腔删问句

不能修（只在报告里列出）：
  - 需要重写的句子、需要作者判断的方言/风格问题、情节问题

用法:
    python qc_fix.py chapter.txt --genre webnovel
    python qc_fix.py chapter.txt --out fixed.txt --diff
    python qc_fix.py chapter.txt --json
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import qc_rules as Q  # noqa: E402

# ---------------------------------------------------------------- 替换表

# 踩雷词 → 平实说法
KILL_REPLACEMENTS = [
    ("说白了", ""),
    ("这意味着", "也就是说"),
    ("本质上", "说到底"),
    ("换句话说", ""),
    ("不可否认的是", ""),
    ("不可否认，", ""),
    ("综上所述，", ""),
    ("综上所述", ""),
    ("总的来说，", ""),
    ("总的来说", ""),
    ("值得注意的是，", ""),
    ("值得注意的是", ""),
    ("不难发现，", ""),
    ("不难发现", ""),
    ("让我们来看看", ""),
    ("接下来让我们", ""),
    ("值得一提的是，", ""),
    ("值得一提的是", ""),
    ("从某种意义上说，", ""),
    ("从某种意义上说", ""),
    ("毋庸置疑，", ""),
    ("毋庸置疑", ""),
    ("众所周知，", ""),
    ("众所周知", ""),
    ("毫无疑问，", ""),
    ("毫无疑问", ""),
    ("不得不说，", ""),
    ("坦率地说，", ""),
    ("客观来讲，", ""),
    ("需要指出的是，", ""),
    ("基于以上分析，", ""),
    ("总而言之，", ""),
    ("由此可见，", ""),
    ("由此可见", ""),
]

# 虚假宣告 → 具体化占位（需要作者填，标 [待具体化]）
VAGUE_DECLARE = Q.AI_VAGUE_DECLARE

# 连接词：整句删或换
CONNECTOR_DROP = [
    "此外，", "此外", "与此同时，", "与此同时",
    "值得注意的是，", "需要指出的是，", "不难发现，",
    "基于以上分析，", "综上所述，", "总而言之，",
    "首先，", "其次，", "最后，",
    "一方面，", "另一方面，",
    "从某种意义上说，", "在当今社会，",
    "进一步来说，", "换言之，", "由此可见，",
]

# 三字鉴定词 → 具体描写
THREE_CHAR = [
    ("声音很平", "声音没有起伏"),
    ("目光一凛", "目光一沉"),
    ("眼神一凛", "眼神一沉"),
    ("指节泛白", "指节捏得发白"),
]

# 深度 -ing → 陈述
DEPTH_SUFFIX = [
    ("彰显了", "说明"),
    ("诠释着", "说明"),
    ("折射出", "说明"),
    ("印证了", "说明"),
    ("承载着", "装着"),
    ("凝聚着", "积着"),
]

# 服务腔 → 直接
SERVICE_TONE = [
    ("我会稳稳地接住你", "我接着"),
    ("不逃，不躲，不闪避", "我不躲"),
    ("你的观察很敏锐", "你说得对"),
    ("我理解你的感受", "我懂"),
    ("你现在的状态其实很稳", "你状态还行"),
    ("如果你愿意，我可以再帮你", "要不要我再看看"),
    ("先给你一个结论", "结论先说"),
    ("希望这对你有帮助", ""),
]


def _apply(text, pairs, changes, kind, reasons=None):
    for old, new in pairs:
        if old not in text:
            continue
        cnt = text.count(old)
        text = text.replace(old, new)
        changes.append({
            "kind": kind,
            "before": old,
            "after": new if new else "（删除）",
            "count": cnt,
            "reason": (reasons or {}).get(old, "确定性替换"),
        })
    return text


def fix_punctuation(text, genre, changes):
    if not genre.get("allow_colon"):
        n = text.count(":") + text.count("：")
        if n:
            text = text.replace(":", "，").replace("：", "，")
            changes.append({"kind": "punct", "before": ":/：",
                            "after": "，", "count": n, "reason": "该文体禁冒号"})
    if not genre.get("allow_dash"):
        n = text.count("——")
        if n:
            text = text.replace("——", "，")
            changes.append({"kind": "punct", "before": "——",
                            "after": "，", "count": n, "reason": "该文体禁破折号"})
    if not genre.get("allow_double_quote"):
        # 双引号 → 「」，注意闭合顺序
        out = []
        open_q = True
        for ch in text:
            if ch in "\"\"":
                out.append("「" if open_q else "」")
                open_q = not open_q
            else:
                out.append(ch)
        if text.count("\"") + text.count("“") + text.count("”"):
            changes.append({"kind": "punct", "before": "双引号",
                            "after": "「」", "count": text.count("\"") + text.count("“") + text.count("”"),
                            "reason": "该文体禁双引号"})
        text = "".join(out)
    return text


def fix_nny(text, changes):
    def _rep(m):
        changes.append({"kind": "nny", "before": m.group(0),
                        "after": "（拆解为直接陈述）", "count": 1,
                        "reason": "NNY 变体是 AI 制造悬念的套路"})
        return m.group(0).split("只是")[-1] if "只是" in m.group(0) else m.group(0)
    return Q.NNY_PATTERN.sub(_rep, text)


def fix_teacher_tone(text, changes):
    pairs = [
        (r"这叫什么？\s*这叫", "这叫"),
        (r"这叫什么，这叫", "这叫"),
        (r"说明什么？\s*说明", "说明"),
        (r"说明什么，说明", "说明"),
        (r"怎么办到的？\s*", ""),
        (r"看明白了吗[？?]?", ""),
        (r"看到没有[？?]?", ""),
        (r"你品一下[。.]?", ""),
    ]
    for pat, rep in pairs:
        if re.search(pat, text):
            before = re.search(pat, text).group(0)
            text = re.sub(pat, rep, text)
            changes.append({"kind": "teacher-tone", "before": before,
                            "after": rep if rep else "（删除）", "count": 1,
                            "reason": "自问自答老师腔"})
    return text


def fix_contradict_you(text, changes):
    """只删「你以为」这个壳，保留后面原本的句子（可能是有效提问）。"""
    def _rep(m):
        before = m.group(0)
        after = m.group(1) + m.group(2)
        changes.append({"kind": "contradict-you", "before": before,
                        "after": after, "count": 1,
                        "reason": "「你以为」是把读者当傻子的壳，删掉它保留原句"})
        return after
    return re.sub(r"(你以为)([^，。！？]{2,30}?)([，。！？])\s*(实际上[^，。！？]{2,30})",
                  lambda m: _rep2(m, changes), text)


def _rep2(m, changes):
    before = m.group(0)
    after = m.group(2) + m.group(3) + m.group(4)
    changes.append({"kind": "contradict-you", "before": before,
                    "after": after, "count": 1,
                    "reason": "「你以为」是把读者当傻子的壳，删掉它保留原句"})
    return after


def fix_stacked_adverbs(text, changes):
    """一段内重复的堆叠副词，只留一处。"""
    for para in Q.split_paragraphs(text):
        cnt = {w: para.count(w) for w in Q.AI_STACKED_ADVERBS if para.count(w) > 1}
        if not cnt:
            continue
        new_para = para
        for w, c in cnt.items():
            # 保留第一处，删掉其余
            for _ in range(c - 1):
                idx = new_para.find(w, new_para.find(w) + len(w))
                if idx == -1:
                    break
                new_para = new_para[:idx] + new_para[idx + len(w):]
            changes.append({"kind": "stacked-adverb", "before": f"{w}×{c}",
                            "after": f"{w}×1", "count": c - 1,
                            "reason": "一段内重复即 AI，保留一处"})
        text = text.replace(para, new_para, 1)
    return text


def fix_all(text: str, genre: dict) -> tuple[str, list[dict]]:
    changes: list[dict] = []
    text = fix_punctuation(text, genre, changes)
    text = _apply(text, KILL_REPLACEMENTS, changes, "kill-word")
    text = _apply(text, THREE_CHAR, changes, "three-char")
    text = _apply(text, DEPTH_SUFFIX, changes, "depth-suffix")
    text = _apply(text, SERVICE_TONE, changes, "service-tone")
    text = fix_nny(text, changes)
    text = fix_teacher_tone(text, changes)
    text = fix_contradict_you(text, changes)
    text = fix_stacked_adverbs(text, changes)

    # 连接词：全文超过 3 处时，只保留前 3 处
    total = sum(text.count(w) for w in CONNECTOR_DROP)
    if total > 3:
        keep = 3
        for w in CONNECTOR_DROP:
            while text.count(w) > 0 and keep > 0:
                keep -= 1
                text = text.replace(w, "", 1)
            if keep <= 0:
                break
        changes.append({"kind": "connector", "before": f"连接词共 {total} 处",
                        "after": "保留 3 处", "count": total - 3,
                        "reason": "AI 连接词全文不宜超过 3 处"})

    # 清理空替换残留
    text = re.sub(r"[，,]{2,}", "，", text)
    text = re.sub(r"^[，,、]\s*", "", text, flags=re.M)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text, changes


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="质检结果自动修复器：只做确定性替换。")
    p.add_argument("file", nargs="?")
    p.add_argument("--genre", default="webnovel")
    p.add_argument("--out")
    p.add_argument("--diff", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    if args.file and args.file != "-":
        text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    else:
        text = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    if not text.strip():
        print("输入为空。", file=sys.stderr)
        return 2

    genre = Q.get_genre(args.genre)
    after, changes = fix_all(text, genre)

    if args.out:
        Path(args.out).write_text(after, encoding="utf-8")
        print(f"已写入 {args.out}（{len(changes)} 类改动）")
        for c in changes:
            print(f"  [{c['kind']}] {c['before']} → {c['after']}  ({c['reason']})")
        if args.diff:
            print("".join(difflib.unified_diff(
                text.splitlines(keepends=True), after.splitlines(keepends=True),
                fromfile="before", tofile="after", n=1)))
        return 0

    if args.json:
        print(json.dumps({
            "genre": args.genre,
            "change_count": len(changes),
            "changes": changes,
            "rewritten": after,
        }, ensure_ascii=False, indent=2))
        return 0

    print(after)
    print(f"\n---- 自动修复 {len(changes)} 类 ----")
    for i, c in enumerate(changes, 1):
        print(f"{i}. [{c['kind']}] {c['before']} → {c['after']}  ({c['reason']})")
    if args.diff:
        print("\n---- diff ----")
        print("".join(difflib.unified_diff(
            text.splitlines(keepends=True), after.splitlines(keepends=True),
            fromfile="before", tofile="after", n=1)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
