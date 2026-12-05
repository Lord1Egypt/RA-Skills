#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pattern_extract — 从爆款原文中蒸馏句式模板与风格指纹

网文市场扫描 skill 的模式 D 要求「抓 2-3 本同品类头部作品原文章节，
提取 8-10 个可直接替换场景的句式模板」。这件事人是能做的，但慢且不稳。

本脚本做三件机器能做且比人稳的事：
  1. 句式模板蒸馏——按场景类型分类，抽出句子的**骨架**（保留结构，
     把具体人名/名词抽象成槽位），产出可直接套用的模板
  2. 风格指纹——平均句长、对话占比、标点分布、感官密度、心理词占比等
     可量化指标，用于判断「这篇像不像这个品类的头部作品」
  3. 品类惯例对齐——对照目标品类的硬指标（字数、对话占比、钩子位置、
     段落节奏），给出偏差清单

用法:
    python pattern_extract.py ref1.txt ref2.txt --genre webnovel
    python pattern_extract.py ref1.txt --slots --out templates.md
    python pattern_extract.py ref1.txt --json

注意：本脚本只做「蒸馏与量化」，不做风格评价，也不模仿具体作家。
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

# ---------------------------------------------------------------- 场景分类

SCENE_OPEN = "开场"
SCENE_DIALOGUE = "对话"
SCENE_ACTION = "动作带状态"
SCENE_DETAIL = "细节一句"
SCENE_TRANSITION = "过渡转场"
SCENE_CLOSING = "结尾断章"

# 结尾断章的特征词
CLOSING_HOOK = [
    "却", "突然", "忽然", "就在这时", "还没", "却听", "竟", "不料",
    "话音", "身后", "背后", "门口", "抬头", "愣住", "僵住", "脸色",
]


def classify_scene(sentence: str, is_first: bool, is_last: bool) -> str:
    has_quote = bool(re.search(r"[\"\"“][^\"\"”]{1,}[\"\"”]", sentence))
    has_body = any(w in sentence for w in Q.BODY_SIGNALS)
    has_env = any(w in sentence for w in ("风", "雨", "光", "影", "声", "夜", "天", "地", "墙", "路", "街", "屋"))
    if is_first:
        return SCENE_OPEN
    if is_last:
        return SCENE_CLOSING
    if has_quote:
        return SCENE_DIALOGUE
    if has_body:
        return SCENE_ACTION
    if has_env and len(sentence) <= 40:
        return SCENE_DETAIL
    return SCENE_TRANSITION


# ---------------------------------------------------------------- 槽位抽象

# 人名/地名常见模式：中文书名号内、常见姓氏开头、引号外的专名
NAME_PAT = re.compile(r"[一-龥]{2,4}(?=[说道问答走跑看站坐拿放打开退前后面里上下])")
PROPER_NOUN = re.compile(r"[一-龥]{2,4}(?:阁|楼|城|山|门|殿|宗|派|府|殿|局|司|院|会|店|楼)(?![子])")
TIME_WORD = re.compile(r"(?:清晨|傍晚|深夜|午后|正午|半夜|凌晨|黄昏|入夜|次日|三天后|片刻后|半晌|许久)")
NUM_WORD = re.compile(r"\d+|[一二三四五六七八九十两]+(?=[个只把条张次年天月人])")

# 动词骨架
VERB = re.compile(
    r"(看向|走向|站在|站在|坐在|走到|跑去|抬起|放下|拿起|抓住|推开|关上|"
    r"皱了|笑了|点头|摇头|沉默|低声|开口|抬头|回头|转身|停下|站住|"
    r"盯着|望着|看着|听见|听到|发现|察觉|意识到|问道|答道|喊道|笑道)"
)


def abstract_sentence(sentence: str) -> str:
    """把句子抽象成可复用骨架。"""
    s = sentence.strip()
    s = PROPER_NOUN.sub("{地点}", s)
    s = TIME_WORD.sub("{时间}", s)
    s = NUM_WORD.sub("{数}", s)
    s = VERB.sub("{动作}", s)
    # 连续 2-4 字疑似人名（对话标签后）
    s = re.sub(r"([一-龥]{2,4})(?=说道|问道|答道|笑道|喊道|开口|低声|沉声)",
               "{人物}", s)
    return s


def template_of(sentence: str) -> str:
    """生成句式结构描述（不是原文，是可套用的骨架）。"""
    s = sentence.strip()
    parts = []

    # 对话型
    if re.search(r"[\"\"“][^\"\"”]{1,}[\"\"”]", s):
        q = re.search(r"[\"\"“]([^\"\"”]{1,}[\"\"”])", s)
        pre = s[:q.start()].strip()
        post = s[q.end():].strip()
        if pre:
            parts.append(f"前置交代（{len(pre)}字）：{_shape(pre)}")
        parts.append(f"对话（{len(q.group(1))}字，{'命令' if '！' in q.group(1) else '陈述'}）")
        if post:
            parts.append(f"后置交代（{len(post)}字）：{_shape(post)}")
        return " + ".join(parts)

    # 动作型
    m = VERB.search(s)
    if m:
        pre = s[:m.start()].strip()
        act = m.group(0)
        post = s[m.end():].strip()
        if pre:
            parts.append(f"主体+前置（{_shape(pre)}）")
        parts.append(f"核心动作「{act}」")
        if post:
            parts.append(f"动作后置（{_shape(post)}）")
        return " + ".join(parts)

    parts.append(_shape(s))
    return " ".join(parts)


def _shape(fragment: str) -> str:
    """把片段描述成结构类型而非内容。"""
    f = fragment.strip()
    if not f:
        return ""
    if re.search(r"[\"\"“]", f):
        return "含对话"
    if any(w in f for w in ("风", "雨", "光", "影", "夜", "天", "墙", "地")):
        return "环境交代"
    if any(w in f for w in Q.BODY_SIGNALS):
        return "身体状态"
    if len(f) <= 8:
        return "短句定场"
    return "叙述"


# ---------------------------------------------------------------- 风格指纹


def style_fingerprint(text: str) -> dict:
    sents = Q.split_sentences(text)
    paras = Q.split_paragraphs(text)
    lens = [len(s) for s in sents]

    dialogue = len(re.findall(r"[\"\"“][^\"\"”]{1,}[\"\"”]", text))
    dashes = len(re.findall(r"——", text))
    colons = len(re.findall(r"[:：]", text))
    ellipsis = len(re.findall(r"…{1,}|\.{3,}", text))

    psych = sum(text.count(w) for w in Q.PSYCHOLOGY_WORDS)
    body = sum(text.count(w) for w in Q.BODY_SIGNALS)
    senses = sum(text.count(w) for w in (
        "声", "响", "雨", "风", "冷", "热", "湿", "粗", "软", "硬", "烫",
        "味", "香", "臭", "抖", "颤", "僵", "踉跄", "喘"))
    names = len(re.findall(r"[\"\"“][^\"\"”]{1,}[\"\"”]", text))

    return {
        "chars": Q.cjk_count(text),
        "paragraphs": len(paras),
        "sentences": len(sents),
        "avg_sentence_len": round(statistics.mean(lens), 1) if lens else 0,
        "sentence_len_stdev": round(statistics.pstdev(lens), 1) if len(lens) >= 2 else 0,
        "median_sentence_len": round(statistics.median(lens), 1) if lens else 0,
        "short_sentence_ratio": round(sum(1 for x in lens if x <= 10) / max(1, len(lens)), 3),
        "long_sentence_ratio": round(sum(1 for x in lens if x >= 35) / max(1, len(lens)), 3),
        "avg_paragraph_sentences": round(len(sents) / max(1, len(paras)), 2),
        "dialogue_ratio": round(dialogue / max(1, len(sents)), 3),
        "dash_per_1k": round(Q.per_1k(text, dashes), 2),
        "colon_per_1k": round(Q.per_1k(text, colons), 2),
        "ellipsis_per_1k": round(Q.per_1k(text, ellipsis), 2),
        "psychology_ratio": round(psych / max(1, psych + body), 3),
        "body_signal_per_100": round(body * 100 / max(1, Q.cjk_count(text)), 2),
        "sensory_per_100": round(senses * 100 / max(1, Q.cjk_count(text)), 2),
        "single_sentence_paragraph_ratio": round(
            sum(1 for p in paras if len(Q.split_sentences(p)) <= 1) / max(1, len(paras)), 3),
    }


# ---------------------------------------------------------------- 模板提取


def extract_templates(text: str, source: str, max_per_scene: int = 4) -> list[dict]:
    sents = Q.split_sentences(text)
    if not sents:
        return []
    buckets: dict[str, list[dict]] = {}
    for i, s in enumerate(sents):
        scene = classify_scene(s, i == 0, i == len(sents) - 1)
        buckets.setdefault(scene, []).append({
            "原文": s,
            "句式结构": template_of(s),
            "骨架": abstract_sentence(s),
        })

    out = []
    idx = 1
    for scene, items in buckets.items():
        # 按「结构多样性」排序：优先选骨架不同的
        seen_skel = set()
        picked = []
        for it in items:
            key = it["句式结构"]
            if key in seen_skel:
                continue
            seen_skel.add(key)
            picked.append(it)
            if len(picked) >= max_per_scene:
                break
        for it in picked:
            out.append({
                "编号": f"模板{idx}",
                "用途": scene,
                "来源": source,
                "原文": it["原文"],
                "句式结构": it["句式结构"],
                "可套用骨架": it["骨架"],
            })
            idx += 1
    return out


# ---------------------------------------------------------------- 品类惯例对齐

GENRE_CONVENTIONS = {
    "webnovel": {
        "display": "网文",
        "min_chars": 2000,
        "dialogue_ratio": (0.25, 0.50),
        "avg_sentence_len": (12, 30),
        "first_hook_chars": 500,
        "psychology_ratio_max": 0.12,
        "dash_max": 3,
    },
    "shortstory": {
        "display": "短篇/盐选",
        "min_chars": 1500,
        "dialogue_ratio": (0.15, 0.40),
        "avg_sentence_len": (10, 28),
        "first_hook_chars": 400,
        "psychology_ratio_max": 0.10,
        "dash_max": 2,
    },
    "gongzhonghao": {
        "display": "公众号长文",
        "min_chars": 800,
        "dialogue_ratio": (0.0, 0.05),
        "avg_sentence_len": (14, 32),
        "first_hook_chars": 300,
        "psychology_ratio_max": 0.08,
        "dash_max": 1,
    },
    "techdoc": {
        "display": "技术文档",
        "min_chars": 300,
        "dialogue_ratio": (0.0, 0.02),
        "avg_sentence_len": (14, 34),
        "first_hook_chars": 200,
        "psychology_ratio_max": 0.03,
        "dash_max": 2,
    },
}


def check_convention(fp: dict, genre: str, raw_text: str) -> list[dict]:
    c = GENRE_CONVENTIONS.get(genre, GENRE_CONVENTIONS["webnovel"])
    issues = []

    if fp["chars"] < c["min_chars"]:
        issues.append({
            "项": "篇幅",
            "期望": f"≥{c['min_chars']} 字",
            "实际": f"{fp['chars']} 字",
            "严重": "高",
        })

    lo, hi = c["dialogue_ratio"]
    if not (lo <= fp["dialogue_ratio"] <= hi):
        issues.append({
            "项": "对话占比",
            "期望": f"{lo:.0%}–{hi:.0%}",
            "实际": f"{fp['dialogue_ratio']:.0%}",
            "严重": "中",
        })

    lo, hi = c["avg_sentence_len"]
    if not (lo <= fp["avg_sentence_len"] <= hi):
        issues.append({
            "项": "平均句长",
            "期望": f"{lo}–{hi} 字",
            "实际": f"{fp['avg_sentence_len']} 字",
            "严重": "中",
        })

    if fp["psychology_ratio"] > c["psychology_ratio_max"]:
        issues.append({
            "项": "心理词占比",
            "期望": f"≤{c['psychology_ratio_max']:.0%}",
            "实际": f"{fp['psychology_ratio']:.0%}",
            "严重": "中",
        })

    if fp["dash_per_1k"] > c["dash_max"]:
        issues.append({
            "项": "破折号密度",
            "期望": f"≤{c['dash_max']}/千字",
            "实际": f"{fp['dash_per_1k']}/千字",
            "严重": "低",
        })

    # 开头钩子：前 N 字内是否出现具体事件信号
    head = raw_text[: c["first_hook_chars"]]
    hook_signals = ("忽然", "却", "突然", "已经", "死人", "血", "退婚", "离婚",
                    "分手", "结婚", "电话", "门", "盯着", "笑", "跪", "打")
    if not any(s in head for s in hook_signals):
        issues.append({
            "项": "开头钩子",
            "期望": f"前 {c['first_hook_chars']} 字内出现具体事件",
            "实际": "未检出事件信号",
            "严重": "高",
        })

    return issues


# ---------------------------------------------------------------- 主流程


def render_templates(templates: list[dict]) -> str:
    lines = ["## 句式模板库", ""]
    by_scene: dict[str, list[dict]] = {}
    for t in templates:
        by_scene.setdefault(t["用途"], []).append(t)
    for scene, items in by_scene.items():
        lines.append(f"### {scene}（{len(items)} 条）")
        lines.append("")
        for t in items:
            lines.append(f"**{t['编号']}**（来源：{t['来源']}）")
            lines.append(f"- 原文：{t['原文']}")
            lines.append(f"- 句式结构：{t['句式结构']}")
            lines.append(f"- 可套用骨架：`{t['可套用骨架']}`")
            lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="从爆款原文蒸馏句式模板与风格指纹。")
    p.add_argument("files", nargs="+", help="原文文件（1-3 本同品类头部作品的章节）")
    p.add_argument("--genre", default="webnovel")
    p.add_argument("--max-per-scene", type=int, default=4)
    p.add_argument("--slots", action="store_true", help="输出句式模板库")
    p.add_argument("--out")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    all_text = []
    templates = []
    fingerprints = []
    for f in args.files:
        pth = Path(f)
        text = pth.read_text(encoding="utf-8", errors="replace")
        all_text.append(text)
        fp = style_fingerprint(text)
        fp["文件"] = pth.name
        fingerprints.append(fp)
        templates.extend(extract_templates(text, pth.name, args.max_per_scene))

    merged_text = "\n".join(all_text)
    merged_fp = style_fingerprint(merged_text)
    issues = check_convention(merged_fp, args.genre, merged_text)

    if args.json:
        print(json.dumps({
            "genre": args.genre,
            "files": [str(Path(f).name) for f in args.files],
            "merged_fingerprint": merged_fp,
            "per_file_fingerprints": fingerprints,
            "convention_issues": issues,
            "templates": templates,
        }, ensure_ascii=False, indent=2))
        return 0

    if args.slots:
        out = render_templates(templates)
        if args.out:
            Path(args.out).write_text(out, encoding="utf-8")
            print(f"已写入 {args.out}（{len(templates)} 个模板）")
        else:
            print(out)
        return 0

    print(f"---- 风格指纹（合并 {len(args.files)} 份）----")
    for k, v in merged_fp.items():
        print(f"  {k}: {v}")
    print("\n---- 分文件指纹 ----")
    for fp in fingerprints:
        print(f"  {fp['文件']}: 字数 {fp['chars']} | 平均句长 {fp['avg_sentence_len']} "
              f"| 对话 {fp['dialogue_ratio']:.0%} | 心理词 {fp['psychology_ratio']:.0%} "
              f"| 短句占比 {fp['short_sentence_ratio']:.0%}")

    print("\n---- 品类惯例对齐 ----")
    if not issues:
        print("  全部对齐，无偏差。")
    for it in issues:
        print(f"  [{it['严重']}] {it['项']}：期望 {it['期望']}，实际 {it['实际']}")

    print(f"\n---- 蒸馏出 {len(templates)} 个句式模板 ----")
    by_scene: dict[str, int] = {}
    for t in templates:
        by_scene[t["用途"]] = by_scene.get(t["用途"], 0) + 1
    for scene, n in by_scene.items():
        print(f"  {scene}: {n} 条")
    print("  用 --slots 查看模板全文，或 --out 导出模板库。")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
