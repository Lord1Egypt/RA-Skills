#!/usr/bin/env python3
"""cn-annual-report-analyst 交付前四道门禁（形制照 cn-earnings-note/scripts/check_note.py）。

四道（与包面 SKILL.md「四条门禁」逐条对应）：
  ① 声明与 [待人工] 就位：标题后前 5 行须有「AI 初稿」与「不构成…投资建议」；
     涉及评级/目标价的行须同行带 [待人工]（模板占位句式白名单：词全部斜杠邻接且同行 [待人工]）。
  ② 散文数字行逐条要锚：正文散文行（非标题、非豁免）含数字单位者须带〔锚：…〕；
     覆盖率 < --min-anchor（默认 95%）FAIL。豁免三类（照母本）：标题行、列表引导行
     （以 - * 或数字序号引导且自身不含数字单位）、「未取到与口径」节内。
  ③ 禁语表：观点/评级/目标价/买入/卖出 与合规最小集词族，命中即 FAIL。
  ④ 来源 sources.jsonl：给了 --sources 时验 JSONL 契约（id/kind/ref/claim/confidence/asof
     齐全、asof 为 YYYY-MM-DD），且正文引用的 [S<n>] id 均可解析；
     另验「行数覆盖 ≥ 正文引用数」，不足即 FAIL。

判定词表以本文件现值为准（BANNED_WORDS / ANCHOR_RE / NUM_UNIT_RE 等），包面只举常见例、不穷尽。

用法：
  python3 check_report.py <report.md> [--sources sources.jsonl] [--allow-pending]
  python3 check_report.py --selftest
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

# 合规最小集＋本域观点/评级词族（照母本形制：一个列表拼一条正则，命中即报原词）
BANNED_WORDS = ["必涨", "稳赚", "零风险", "保证收益", "内幕", "无风险套利", "历史最佳",
                "建议买入", "建议卖出", "强烈推荐", "必中标", "一定能过", "稳过会"]
BANNED_RE = re.compile("|".join(BANNED_WORDS))

RATING_WORD_RE = re.compile(r"(?:评级| Rating)\s*(?:为|是|:|：)?\s*(?:买入|增持|中性|减持|卖出|AAA|AA\+?|AA-|A\+?|BBB)")
TARGET_VALUE_RE = re.compile(r"目标价[^。\n]*?\d+(?:\.\d+)?\s*(?:元|港元|美元|RMB|HKD|USD)", re.IGNORECASE)
RATING_ENUM_RE = re.compile(r"(?:买入|增持|中性|减持|卖出)/(?:买入|增持|中性|减持|卖出)")
PENDING_RE = re.compile(r"\[待人工\]")

# ② 的锚与数字单位（照母本词族，另加本件的〔锚：…〕形）
ANCHOR_RE = re.compile(r"〔锚[：:][^〕]{1,80}〕")
NUM_UNIT_RE = re.compile(r"\d(?:[.,]\d+)?\s*(?:%|percent|个百分点|亿元|万元|千元|百万|万股|亿股|亿|元(?!年)|倍|股)", re.IGNORECASE)
CN_NUM_UNIT_RE = re.compile(r"[一二三四五六七八九十百两]+(?:千万|百万|万|亿|千)(?:元(?!年)|股)|[一二三四五六七八九十百两]+倍")
SRC_REF_RE = re.compile(r"\[S(\d+)\]")
HEADING_RE = re.compile(r"^#{1,6}\s")
LIST_LEAD_RE = re.compile(r"^\s*(?:[-*]|\d+[.)、])\s+")
# 本域豁免节：未取到与口径 —— 那一节按设计就是「点名没取到什么」，不该要锚
EXEMPT_SECTION_RE = re.compile(r"^#{1,6}\s*.*未取到与口径")

# ---------------------------------------------------------------- 错误码表（照母本五类）
E_LEGEND = {
    "E-FORMAT":   "形制/输入/参数不合式→按该行括号内规格改形制后复跑",
    "E-ANCHOR":   "锚/证据链缺失或断链→补合式锚或删除该条,禁虚构",
    "E-BANWORD":  "禁词/评级/幻觉/待人工域命中→改中性陈述或删除,零豁免区",
    "E-COVERAGE": "计数/覆盖/申报对不上→逐类补账或如实标未检索到",
    "E-SOURCE":   "来源账不符→补 sources.jsonl 行使行数覆盖引用数,禁改引用编号凑数",
}
E_RULES = (
    ("E-BANWORD", r"^\[(禁用词|待人工)\]|评级|目标价|买入|卖出"),
    ("E-ANCHOR",  r"^\[锚\]|锚行"),
    ("E-SOURCE",  r"^\[来源\]|sources\.jsonl|行数覆盖"),
    ("E-COVERAGE", r"^\[数字\]|覆盖率|可回查|未检索"),
    ("E-FORMAT",  r"^\[(声明|参数|形制)\]"),
)


def ecode(msg: str) -> str:
    for code, pat in E_RULES:
        if re.search(pat, msg):
            return code
    return "E-FORMAT"


def classify_lines(lines):
    """豁免三类：标题行、「未取到与口径」节内、列表引导行（自身不含数字单位）。"""
    exempt = [False] * len(lines)
    in_section = False
    for i, line in enumerate(lines):
        if HEADING_RE.match(line):
            in_section = bool(EXEMPT_SECTION_RE.match(line))
            exempt[i] = True
            continue
        if in_section:
            exempt[i] = True
            continue
        if LIST_LEAD_RE.match(line) and not (NUM_UNIT_RE.search(line) or CN_NUM_UNIT_RE.search(line)):
            exempt[i] = True
    return exempt


def check_declaration(lines):
    fails = []
    title_idx = next((i for i, l in enumerate(lines) if HEADING_RE.match(l)), None)
    if title_idx is None:
        return ["[声明] 未找到标题行（# 开头），AI 初稿声明无从挂靠"]
    window = "".join(lines[title_idx + 1: title_idx + 6])
    if "AI 初稿" not in window:
        fails.append(f"[声明] 标题后前 5 行内未出现「AI 初稿」（实际扫描行 {title_idx + 2}–{title_idx + 6}）")
    if not re.search(r"不构成.{0,12}投资建议", window):
        fails.append("[声明] 标题后前 5 行内未出现「不构成…投资建议」免责句")
    return fails


def _all_ratings_slash_adjacent(line):
    hits = [m.start() for m in re.finditer(r"买入|增持|中性|减持|卖出", line)]
    if not hits:
        return True
    for pos in hits:
        after = line[pos + 2: pos + 4]
        before = line[pos - 2: pos]
        if not (after.startswith("/") or before.endswith("/")):
            return False
    return True


def check_pending(lines, index_exempt):
    fails = []
    for i, line in enumerate(lines):
        if index_exempt[i] or not line.strip():
            continue
        has_kw = ("评级" in line) or ("目标价" in line)
        if not has_kw:
            continue
        if has_kw and PENDING_RE.search(line) and RATING_ENUM_RE.search(line) \
                and _all_ratings_slash_adjacent(line):
            continue  # 模板占位句式白名单
        if RATING_WORD_RE.search(line) or TARGET_VALUE_RE.search(line):
            fails.append(f"[待人工] 第 {i + 1} 行给出了具体评级/目标价：{line.strip()[:60]}")
        elif not PENDING_RE.search(line):
            fails.append(f"[待人工] 第 {i + 1} 行涉及评级/目标价但未见 [待人工]：{line.strip()[:60]}")
    return fails


def check_banned(lines):
    fails = []
    for i, line in enumerate(lines):
        m = BANNED_RE.search(line)
        if m:
            fails.append(f"[禁用词] 第 {i + 1} 行命中「{m.group(0)}」：{line.strip()[:60]}")
    return fails


def check_anchors(lines, index_exempt, min_anchor):
    """② 散文数字行逐条要〔锚：…〕；覆盖率低于阈值即 FAIL。"""
    fails = []
    stat_rows = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or index_exempt[i]:
            continue
        has_num = bool(NUM_UNIT_RE.search(line) or CN_NUM_UNIT_RE.search(line))
        if not has_num:
            continue
        stat_rows.append((i, line))
        if not ANCHOR_RE.search(line):
            fails.append(f"[锚] 第 {i + 1} 行含数字结论但无〔锚：…〕：{stripped[:60]}")

    total = len(stat_rows)
    tagged = total - sum(1 for f in fails if f.startswith("[锚]"))
    coverage = 1.0 if total == 0 else tagged / total
    if coverage * 100 + 1e-9 < min_anchor:
        fails.insert(0, f"[数字] 可回查覆盖率 {coverage * 100:.1f}% < 阈值 {min_anchor:.0f}%"
                        f"（{tagged}/{total}）")
    return fails, total, tagged


def check_sources_jsonl(path, refs_in_note):
    """④ sources.jsonl：契约字段齐全＋asof 形合＋[S<n>] 可解析＋行数覆盖 ≥ 引用数。"""
    fails = []
    ids = set()
    rows = 0
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except OSError as e:
        return [f"[来源] 无法读取 sources.jsonl {path}: {e}"]
    need = {"id", "kind", "ref", "claim", "confidence", "asof"}
    for ln, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            fails.append(f"[来源] 第 {ln} 行不是合法 JSON：{e}")
            continue
        rows += 1
        missing = need - set(obj)
        if missing:
            fails.append(f"[来源] 第 {ln} 行缺字段：{'、'.join(sorted(missing))}")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(obj.get("asof", ""))):
            fails.append(f"[来源] 第 {ln} 行 asof 不是 YYYY-MM-DD：{obj.get('asof')!r}")
        m = re.fullmatch(r"S(\d+)", str(obj.get("id", "")))
        if m:
            ids.add(int(m.group(1)))
        else:
            ids.add(obj.get("id"))
    if rows < len(refs_in_note):
        fails.append(f"[来源] sources.jsonl 行数 {rows} < 正文引用的 [S<n>] 数 {len(refs_in_note)}"
                     f"（行数须覆盖引用数）")
    for rid in sorted(refs_in_note):
        if rid not in ids:
            fails.append(f"[来源] 正文引用 [S{rid}] 在 sources.jsonl 中无对应行")
    return fails


GOOD = """# 样例公司（600000.SH）2025 年年度报告分析

> 本文件为 AI 初稿，基于公开披露整理，不构成投资建议，也不构成任何证券买卖推荐。

## 1. 年报卡

- 主体：样例集团股份有限公司〔锚：年报 封面〕
- 报告期：2025 年度〔锚：年报 第一节〕
- 意见类型：标准无保留意见〔锚：审计报告〕

## 2. 经营讨论

管理层讨论与分析章节的骨架化要点，逐条挂源。

## 3. 财务概览

- 营业收入 120.5 亿元，同比 +12.3%〔锚：年报 第八节 合并利润表〕[S1]
- 归母净利润 15.2 亿元，同比 +8.0%〔锚：年报 第八节 合并利润表〕[S1]
- 经营活动现金流净额 18.0 亿元〔锚：年报 第八节 合并现金流量表〕[S2]
- 总资产 210.0 亿元、净资产 96.0 亿元〔锚：年报 第八节 合并资产负债表〕[S3]

## 4. 科目异动

| 科目 | 本期 | 上期 | 异动率 |
| --- | --- | --- | --- |
| 应收账款（亿元） | 30.0 | 22.0 | +36.4%〔锚：年报 第八节 合并资产负债表〕[S3] |

## 5. 风险与关注

- 审计意见为标准无保留意见，未见持续经营重大不确定性段落〔锚：审计报告〕
- 诉讼事项披露 2 项，涉案金额合计 0.5 亿元〔锚：年报 第十一节〕

## 6. 同业对照槽

[待人工]

## 7. 未取到与口径

- 未取到：分季度经营数据（年报未单列）
- 口径：异动率阈值 ±30%，本期按该阈值筛出 1 项
"""

SOURCES = "\n".join(json.dumps({
    "id": i, "kind": "annual-report", "ref": "年报 第八节",
    "claim": "样例", "confidence": "L1", "asof": "2026-04-20",
}, ensure_ascii=False) for i in range(1, 4))

BAD_CASES = {
    "bad-no-anchor.md": ("数字行无〔锚：…〕",
        GOOD.replace("营业收入 120.5 亿元，同比 +12.3%〔锚：年报 第八节 合并利润表〕",
                     "营业收入 120.5 亿元，同比 +12.3%")),
    "bad-opinion.md": ("含评级/买卖措辞",
        GOOD.replace("## 6. 同业对照槽\n\n[待人工]",
                     "## 6. 同业对照槽\n\n本件建议买入，评级为买入。")),
    "bad-no-source.md": ("sources 行数少于引用数", GOOD),
    "bad-pending.md": ("涉及评级而无 [待人工] 位",
        GOOD.replace("## 6. 同业对照槽\n\n[待人工]",
                     "## 6. 同业对照槽\n\n评级一节本次未展开。")),
    "bad-cn-anchor.md": ("汉字数字单位行无锚（照母本 CN_NUM_UNIT_RE 语义，与阿拉伯数字行同入要锚判据）",
        GOOD.replace("- 总资产 210.0 亿元、净资产 96.0 亿元〔锚：年报 第八节 合并资产负债表〕[S3]",
                     "- 营收十五点二亿元，同比增长一成二")),
}

COUNTEREXAMPLES = {
    "ctl-index-exempt.md": ("豁免节内的数字行不要锚（正控）",
        GOOD + "\n- 未取到的科目 3 项，占全部科目 30.0%\n"),
    "ctl-list-lead.md": ("列表引导行且自身无数字单位者豁免（正控）",
        GOOD + "\n- 见上表\n"),
    "ctl-slash-enum.md": ("模板占位句式：评级枚举全斜杠邻接且同行 [待人工]（正控）",
        GOOD.replace("## 6. 同业对照槽\n\n[待人工]",
                     "## 6. 同业对照槽\n\n买入/增持/中性/减持/卖出 [待人工]\n")),
}


def _write(root, name, text):
    p = Path(root) / name
    p.write_text(text, encoding="utf-8")
    return p


def selftest():
    """好样 1·坏样五道·反例 3·临时根自清（母本句式）。"""
    ok = True
    before = set(Path(tempfile.gettempdir()).glob("check_report_fixture.*"))
    with tempfile.TemporaryDirectory(prefix="check_report_fixture.") as root:
        good = _write(root, "good.md", GOOD)
        src = _write(root, "sources.jsonl", SOURCES)

        rc = _run([str(good), "--sources", str(src)])
        if rc == 0:
            print("  ok   好样（带 --sources）exit 0")
        else:
            print(f"  FAIL 好样应 exit 0，实得 {rc}"); ok = False

        for name, (desc, text) in BAD_CASES.items():
            p = _write(root, name, text)
            extra = []
            if name == "bad-no-source.md":
                # 引用 [S1]~[S3] 但只给 1 行来源
                s2 = _write(root, "few.jsonl", SOURCES.splitlines()[0])
                extra = ["--sources", str(s2)]
            rc = _run([str(p)] + extra)
            if rc == 1:
                print(f"  ok   {desc} exit 1")
            else:
                print(f"  FAIL {desc} 应 exit 1，实得 {rc}"); ok = False

        for name, (desc, text) in COUNTEREXAMPLES.items():
            p = _write(root, name, text)
            rc = _run([str(p), "--sources", str(src)])
            if rc == 0:
                print(f"  ok   反例（正控）{desc} exit 0 不误伤")
            else:
                print(f"  FAIL 反例 {desc} 应 exit 0（不误伤），实得 {rc}"); ok = False

    after = set(Path(tempfile.gettempdir()).glob("check_report_fixture.*"))
    leaked = after - before
    if leaked:
        print(f"  FAIL 临时根未自清，残留 {len(leaked)} 枚"); ok = False
    else:
        print("  ok   临时根自清（跑后不增）")

    print("selftest: " + ("ALL GREEN（好样 1 枚·坏样五道·反例 3 枚·临时根自清）" if ok else "有 FAIL"))
    return 0 if ok else 1


def _run(argv):
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        rc = main(argv)
    return rc


def main(argv=None):
    p = argparse.ArgumentParser(
        description="cn-annual-report-analyst 交付前四道门禁：声明与 [待人工] 就位 / 散文数字行要锚 / 禁语表 / 来源账覆盖。",
        epilog="exit 0=过闸；exit 1=FAIL。纯 stdlib、零网络。",
    )
    p.add_argument("report", nargs="?", help="待检查的 report.md")
    p.add_argument("--sources", default=None, help="sources.jsonl；给了则验契约字段、[S<n>] 可解析、行数覆盖引用数")
    p.add_argument("--allow-pending", action="store_true", help="关闭「[待人工] 就位」检查（第 1 道的后半）")
    p.add_argument("--min-anchor", type=float, default=95.0, help="散文数字行带锚覆盖率阈值（默认 95）")
    p.add_argument("--selftest", action="store_true", help="跑包内夹具自检（好样/坏样五道/反例三枚/临时根自清）")
    args = p.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.report:
        p.error("需要 report 路径，或用 --selftest")

    try:
        lines = Path(args.report).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        print(f"FAIL: 无法读取 {args.report}: {e}")
        return 1

    index_exempt = classify_lines(lines)
    fails = []
    fails += check_declaration(lines)
    if not args.allow_pending:
        fails += check_pending(lines, index_exempt)
    fails += check_banned(lines)
    anchor_fails, total, tagged = check_anchors(lines, index_exempt, args.min_anchor)
    fails += anchor_fails
    if args.sources:
        refs = set()
        for i, line in enumerate(lines):
            if index_exempt[i]:
                continue
            for rid in SRC_REF_RE.findall(line):
                refs.add(int(rid))
        fails += check_sources_jsonl(args.sources, refs)

    if fails:
        print(f"FAIL: {args.report}（{len(fails)} 条）")
        codes = []
        for f in fails:
            c = ecode(f)
            if c not in codes:
                codes.append(c)
            print(f"  - [{c}] {f}")
        print("  码表: " + "; ".join(f"{c}→{E_LEGEND[c]}" for c in codes))
        return 1
    print(f"PASS: {args.report}（散文数字行 {tagged}/{total} 已挂锚，四道门禁全过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())