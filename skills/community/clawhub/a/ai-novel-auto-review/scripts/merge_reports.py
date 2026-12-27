#!/usr/bin/env python3
"""合并逐章质检 JSON，生成 Markdown 质检报告（v3：含读者视角四维）。

用法:
    python merge_reports.py --input <chapters_dir> --out <report.md> [--title 书名]

输入目录下每个 C*.json 为「逐章质检核心提示词」的返回结果，
允许被 ```json 代码块包裹，脚本会自动剥离。
v2 的旧格式（无四维字段）也能合并，缺失项显示 “—”。
"""

import argparse
import json
import re
import sys
from pathlib import Path

SEVERITY_ORDER = {"S1": 0, "S2": 1, "S3": 2, "S4": 3}

# 计分维度：(key, 标签, 权重)
SCORED_DIMS = [
    ("structure", "结构", 12),
    ("character", "人物", 14),
    ("consistency", "一致性", 10),
    ("language_ai_flavor", "语言AI味", 8),
    ("prose_craft", "文笔", 14),
    ("narrative_force", "叙事力度", 14),
    ("core_hook_clarity", "核心看点", 14),
    ("story_appeal", "故事吸引力", 14),
]

# 诊断维度：不进总分
DIAG_DIMS = [
    ("dialogue", "对话"),
    ("pov", "视角"),
    ("pacing", "节奏"),
    ("foreshadowing", "伏笔"),
    ("compliance_originality", "合规原创"),
]

FOUR_DIMS = [
    ("prose_craft", "文笔"),
    ("narrative_force", "叙事力度"),
    ("core_hook_clarity", "核心看点"),
    ("story_appeal", "故事吸引力"),
]


def load_json(path: Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace").strip()
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
    text = re.sub(r"\s*```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                pass
    print(f"[warn] 无法解析 JSON: {path}", file=sys.stderr)
    return None


def natural_key(p: Path):
    nums = re.findall(r"\d+", p.stem)
    return (int(nums[0]) if nums else 10**9, p.stem)


def norm_text(s: str) -> str:
    return re.sub(r"[\s，。、“”‘’！？；：,.!?;:()（）\[\]【】\"'—\-…]+", "", str(s or ""))


def cell(s, limit=60) -> str:
    text = str(s if s is not None else "").replace("\n", " ").replace("|", "／").strip()
    if len(text) > limit:
        text = text[:limit] + "…"
    return text or "—"


def num(v):
    return v if isinstance(v, (int, float)) else None


def weighted_total(ch: dict):
    """按 8 个计分维加权；字段齐全才计算，否则返回 None。"""
    ds = ch.get("dimension_scores") or {}
    parts, total_w = 0.0, 0
    for key, _, w in SCORED_DIMS:
        v = num(ds.get(key))
        if v is None:
            return None
        parts += v * w
        total_w += w
    return round(parts / total_w, 1) if total_w else None


def chapter_score(ch: dict):
    v = num(ch.get("overall_score"))
    if v is not None:
        return v
    return weighted_total(ch)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="逐章质检 JSON 所在目录")
    ap.add_argument("--out", required=True, help="输出的 Markdown 报告路径")
    ap.add_argument("--title", default="", help="书名，用于报告标题")
    args = ap.parse_args()

    in_dir = Path(args.input).expanduser()
    if not in_dir.is_dir():
        print(f"[error] 目录不存在: {in_dir}", file=sys.stderr)
        return 1

    skip = (".state.json", ".evidence.json", ".style.json", ".prose.json")
    files = sorted([p for p in in_dir.glob("C*.json") if not p.name.endswith(skip)], key=natural_key)
    if not files:
        print(f"[error] {in_dir} 下没有 C*.json", file=sys.stderr)
        return 1

    chapters = []
    for p in files:
        data = load_json(p)
        if isinstance(data, dict):
            data.setdefault("chapter_id", p.stem)
            ev_path = p.with_name(p.stem + ".evidence.json")
            if ev_path.is_file():
                ev = load_json(ev_path) or {}
                invalid = {
                    r.get("issue_id")
                    for r in (ev.get("results") or [])
                    if isinstance(r, dict) and r.get("evidence_valid") is False
                }
                for it in data.get("issues") or []:
                    if isinstance(it, dict) and it.get("id") in invalid:
                        it["_evidence_invalid"] = True
            chapters.append(data)
        else:
            chapters.append({"chapter_id": p.stem, "_broken": True, "issues": []})

    title = args.title or "小说"
    lines = [f"# {title} 质检报告", ""]

    valid = [c for c in chapters if not c.get("_broken")]
    scores = [s for s in (chapter_score(c) for c in valid) if s is not None]
    all_issues = []
    for c in chapters:
        for it in c.get("issues") or []:
            if isinstance(it, dict):
                item = dict(it)
                item["_chapter"] = c.get("chapter_id", "")
                all_issues.append(item)

    total_s1 = sum(1 for i in all_issues if str(i.get("severity", "")).startswith("S1"))
    total_s2 = sum(1 for i in all_issues if str(i.get("severity", "")).startswith("S2"))
    invalid_ev = sum(1 for i in all_issues if i.get("_evidence_invalid"))
    avg = round(sum(scores) / len(scores), 1) if scores else "—"

    tiers = [str(c.get("quality_tier") or "").strip() for c in valid if str(c.get("quality_tier") or "").strip()]
    tier_txt = " / ".join(f"{t}×{tiers.count(t)}" for t in dict.fromkeys(tiers)) if tiers else "—"

    selling = ""
    for c in valid:
        sp = c.get("core_hook") or {}
        if sp.get("one_line_selling_point"):
            selling = str(sp.get("one_line_selling_point"))
            break

    # 三查统计
    dull_counts = {"flatness": 0, "redundancy": 0, "slow_pace": 0}
    triple_hit_chapters, capped_chapters = [], []
    for c in valid:
        dc = c.get("dullness_check") or {}
        for key in dull_counts:
            if isinstance(dc.get(key), dict) and (dc.get(key) or {}).get("hit"):
                dull_counts[key] += 1
        if dc.get("triple_hit"):
            triple_hit_chapters.append(c.get("chapter_id", ""))
        if num(dc.get("score_cap")) is not None:
            capped_chapters.append(c.get("chapter_id", ""))
    dull_txt = f"平淡 {dull_counts['flatness']} 章 / 拖沓 {dull_counts['redundancy']} 章 / 慢 {dull_counts['slow_pace']} 章"

    lines += [
        "## 一、概览",
        "",
        f"- 章节数：{len(chapters)}（成功解析 {len(valid)}）",
        f"- 加权均分：{avg}",
        f"- 综合质量四档：{tier_txt}",
        f"- 一句话卖点：{cell(selling, 60) if selling else '—（未产出，需跑 22. 看点专项）'}",
        f"- 三查命中：{dull_txt}" + (f"｜三查全中：{'、'.join(triple_hit_chapters)}" if triple_hit_chapters else ""),
        f"- 问题总数：{len(all_issues)}（S1 {total_s1} 条 / S2 {total_s2} 条）",
        f"- 证据待核：{invalid_ev} 条（evidence 在原文中无法定位，应丢弃或人工复核）",
        "- 人工复核必看：S1、S2 全部条目，以及合规风险段落",
        "",
        "| 章节 | 总分 | 四档 | 文笔 | 力度 | 看点 | 吸引力 | 问题数 | S1 | S2 | 章末钩子 | 三查 |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for c in chapters:
        issues = c.get("issues") or []
        s1 = sum(1 for i in issues if isinstance(i, dict) and str(i.get("severity", "")).startswith("S1"))
        s2 = sum(1 for i in issues if isinstance(i, dict) and str(i.get("severity", "")).startswith("S2"))
        hook = c.get("chapter_hook") or {}
        hook_txt = "有" if hook.get("has_hook") else ("无" if hook else "—")
        if c.get("_broken"):
            lines.append(f"| {c.get('chapter_id')} | 解析失败 | — | — | — | — | — | — | — | — | — | — |")
            continue
        ds = c.get("dimension_scores") or {}
        cells = " | ".join(str(ds.get(k, "—")) for k, _ in FOUR_DIMS)
        dc = c.get("dullness_check") or {}
        marks = [
            tag
            for key, tag in (("flatness", "平"), ("redundancy", "拖"), ("slow_pace", "慢"))
            if isinstance(dc.get(key), dict) and (dc.get(key) or {}).get("hit")
        ]
        dull_txt = "、".join(marks) if marks else "—"
        if dc.get("triple_hit"):
            dull_txt += "（全中）"
        lines.append(
            f"| {c.get('chapter_id')} | {chapter_score(c) if chapter_score(c) is not None else '—'} "
            f"| {cell(c.get('quality_tier'), 8)} | {cells} | {len(issues)} | {s1} | {s2} | {hook_txt} | {dull_txt} |"
        )

    # 维度均分
    lines += ["", "## 二、维度均分（计分维）", "", "| 维度 | 权重 | 均分 |", "|---|---:|---:|"]
    for key, label, w in SCORED_DIMS:
        vals = []
        for c in valid:
            v = num((c.get("dimension_scores") or {}).get(key))
            if v is not None:
                vals.append(v)
        lines.append(f"| {label} | {w} | {round(sum(vals) / len(vals), 1) if vals else '—'} |")

    diag_rows = []
    for key, label in DIAG_DIMS:
        vals = []
        for c in valid:
            v = num((c.get("dimension_scores") or {}).get(key))
            if v is not None:
                vals.append(v)
        if vals:
            diag_rows.append(f"| {label} | {round(sum(vals) / len(vals), 1)} |")
    if diag_rows:
        lines += ["", "诊断维（不进总分）：", "", "| 维度 | 均分 |", "|---|---:|"] + diag_rows

    # 读者视角四维
    lines += ["", "## 三、读者视角四维", ""]
    any_four = any(
        (c.get("prose_review") or c.get("narrative_force_review") or c.get("core_hook") or c.get("story_appeal"))
        for c in valid
    )
    if not any_four:
        lines.append("未产出四维明细（旧版格式或未跑 21./22. 专项），建议补跑后重生成。")
    else:
        lines += [
            "| 章节 | 文笔结论 | 力度结论 | 卖点兑现 | 追更欲 | 弃书风险 |",
            "|---|---|---|---|---|---|",
        ]
        for c in valid:
            pr = c.get("prose_review") or {}
            nf = c.get("narrative_force_review") or {}
            ch_hook = c.get("core_hook") or {}
            ap_ = c.get("story_appeal") or {}
            delivered = ch_hook.get("delivered_this_chapter")
            delivered_txt = "兑现" if delivered is True else ("未兑现" if delivered is False else "—")
            mismatch = ch_hook.get("mismatch_note")
            if mismatch:
                delivered_txt += f"（{cell(mismatch, 24)}）"
            lines.append(
                f"| {c.get('chapter_id')} | {cell(pr.get('verdict_line'), 40)} "
                f"| {cell(nf.get('verdict_line'), 40)} | {delivered_txt} "
                f"| {cell(ap_.get('want_next_score'), 4)} | {cell(ap_.get('drop_risk'), 6)} |"
            )

        # 卖点一览
        sp_rows = []
        for c in valid:
            ch_hook = c.get("core_hook") or {}
            sp = ch_hook.get("one_line_selling_point")
            if sp:
                sp_rows.append(
                    f"| {c.get('chapter_id')} | {cell(sp, 40)} | {cell(ch_hook.get('category_promise'), 30)} "
                    f"| {cell(ch_hook.get('clarity'), 4)} | {cell(ch_hook.get('prominence'), 4)} |"
                )
        if sp_rows:
            lines += [
                "",
                "**各章卖点与看点分**",
                "",
                "| 章节 | 一句话卖点 | 品类最瘾那一刀 | 清晰度 | 突出度 |",
                "|---|---|---|---:|---:|",
            ] + sp_rows

        # 伪文笔 / 塌陷点汇总
        fake, collapse = [], []
        for c in valid:
            for it in (c.get("prose_review") or {}).get("fake_good_prose") or []:
                if isinstance(it, dict):
                    pattern = it.get("pattern") or it.get("problem") or ""
                    fake.append(f"- {c.get('chapter_id')}｜{cell(pattern, 20)}：{cell(it.get('evidence'), 30)} → {cell(it.get('fix'), 60)}")
            for it in (c.get("narrative_force_review") or {}).get("weak_beats") or []:
                if isinstance(it, dict):
                    collapse.append(f"- {c.get('chapter_id')}｜{cell(it.get('problem'), 60)}：{cell(it.get('evidence'), 30)} → {cell(it.get('fix'), 60)}")
        if fake:
            lines += ["", "**假好文笔清单**", ""] + fake
        if collapse:
            lines += ["", "**力度塌陷点**", ""] + collapse

    # 三查明细
    lines += ["", "## 四、平淡 · 拖沓 · 慢 三查", ""]
    any_dull = any(isinstance(c.get("dullness_check"), dict) and c.get("dullness_check") for c in valid)
    if not any_dull:
        lines.append("未产出三查结果（旧版格式或未跑 23. 专项），建议补跑后重生成。")
    else:
        lines += [
            "| 章节 | 平淡 | 拖沓 | 慢 | 可从第几段开始跳读 | 封顶 |",
            "|---|---|---|---|---|---:|",
        ]
        jump_points = []
        for c in valid:
            dc = c.get("dullness_check") or {}
            if not isinstance(dc, dict):
                continue
            marks = []
            for key in ("flatness", "redundancy", "slow_pace"):
                sub = dc.get(key)
                hit = isinstance(sub, dict) and sub.get("hit")
                sev = (sub or {}).get("severity", "") if isinstance(sub, dict) else ""
                marks.append(f"命中（{sev}）" if hit else "—")
            loc = ""
            for key in ("flatness", "redundancy", "slow_pace"):
                sub = dc.get(key) or {}
                if isinstance(sub, dict) and sub.get("hit"):
                    loc = sub.get("from_location") or sub.get("first_turn_at") or sub.get("location") or ""
                    if loc:
                        break
            if loc:
                jump_points.append(f"- {c.get('chapter_id')}：{cell(loc, 40)}｜{cell(dc.get('summary'), 80)}")
            lines.append(
                f"| {c.get('chapter_id')} | {marks[0]} | {marks[1]} | {marks[2]} "
                f"| {cell(loc, 30)} | {dc.get('score_cap') if dc.get('score_cap') is not None else '—'} |"
            )
        if jump_points:
            lines += ["", "**读者开始跳读的位置**", ""] + jump_points
        trend = [c for c in valid if isinstance(c.get("dullness_trend"), dict)]
        if trend:
            dt = trend[0]["dullness_trend"]
            lines += [
                "",
                f"- 系统性判断：{cell(dt.get('systemic_issue'), 100)}",
                f"- verdict 上限：{cell(dt.get('verdict_cap'), 20)}",
            ]

    # 问题清单
    lines += ["", "## 五、问题清单（按严重级别）", ""]
    if not all_issues:
        lines.append("未发现带证据的问题，仍需人工抽检。")
    else:
        ordered = sorted(
            all_issues,
            key=lambda i: (SEVERITY_ORDER.get(str(i.get("severity", ""))[:2], 9), -float(i.get("confidence") or 0)),
        )
        lines += [
            "| 级别 | 章节 | 编号 | 类别 | 定位 | 原文证据 | 问题 | 修改建议 | 置信度 |",
            "|---|---|---|---|---|---|---|---|---:|",
        ]
        for i in ordered:
            pb = ("⚠证据待核｜" if i.get("_evidence_invalid") else "") + str(i.get("problem") or "")
            lines.append(
                "| {sev} | {ch} | {id} | {cat} | {loc} | {ev} | {pb} | {fx} | {cf} |".format(
                    sev=cell(i.get("severity", "—"), 6),
                    ch=cell(i.get("_chapter"), 10),
                    id=cell(i.get("id"), 12),
                    cat=cell(i.get("category"), 16),
                    loc=cell(i.get("location"), 30),
                    ev=cell(i.get("evidence"), 40),
                    pb=cell(pb, 80),
                    fx=cell(i.get("fix"), 80),
                    cf=cell(i.get("confidence"), 6),
                )
            )

    # 跨章重复
    groups = {}
    for i in all_issues:
        key = (str(i.get("category", "")), norm_text(i.get("problem"))[:24])
        groups.setdefault(key, []).append(i)
    repeated = {k: v for k, v in groups.items() if len({x["_chapter"] for x in v}) > 1}
    lines += ["", "## 六、跨章重复 / 系统性问题", ""]
    if not repeated:
        lines.append("未发现跨章重复问题。")
    else:
        for (cat, _), items in sorted(repeated.items(), key=lambda kv: -len(kv[1])):
            chs = "、".join(sorted({str(x["_chapter"]) for x in items}, key=len))
            lines.append(f"- [{cat}] 涉及 {chs}：{cell(items[0].get('problem'), 100)}（{len(items)} 处）")

    # 人工复核
    manual = [
        i
        for i in all_issues
        if str(i.get("severity", "")).startswith(("S1", "S2")) or i.get("manual_review") or i.get("_evidence_invalid")
    ]
    lines += ["", "## 七、人工复核清单", ""]
    if not manual:
        lines.append("无强制复核条目；建议按 5% 比例随机抽检。")
    else:
        for i in manual:
            lines.append(
                f"- [{i.get('severity', '—')}] {i.get('_chapter', '')} {i.get('id', '')}："
                f"{cell(i.get('problem'), 80)} → {cell(i.get('fix'), 80)}"
            )

    # Top 优先级
    lines += ["", "## 八、Top 修改优先级", ""]
    prio = sorted(
        all_issues,
        key=lambda i: (
            1 if i.get("_evidence_invalid") else 0,
            SEVERITY_ORDER.get(str(i.get("severity", ""))[:2], 9),
            -float(i.get("confidence") or 0),
        ),
    )[:10]
    if not prio:
        lines.append("无待修问题。")
    else:
        for n, i in enumerate(prio, 1):
            tag = "（证据待核，先核再改）" if i.get("_evidence_invalid") else ""
            lines.append(f"{n}. [{i.get('severity', '—')}] {i.get('_chapter', '')}：{cell(i.get('problem'), 90)}{tag}")

    lines += [
        "",
        "---",
        "",
        "> 本报告为 AI 初筛结果，不能替代人工终审、查重工具和法律判断。S1/S2、合规风险与四维分数必须人工确认。",
        "",
    ]

    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"报告已生成: {out}（章节 {len(chapters)}，问题 {len(all_issues)}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())