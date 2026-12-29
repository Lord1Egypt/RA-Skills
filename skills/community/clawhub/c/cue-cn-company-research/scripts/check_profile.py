#!/usr/bin/env python3
"""cn-company-research 交付前四道门禁（形制照 cn-annual-report-analyst/scripts/check_report.py，
其上游为 cn-earnings-note/scripts/check_note.py）。

四道（与包面 SKILL.md「四条门禁」逐条对应）：
  ① 声明与 [待人工] 就位：标题后前 5 行须有「AI 初稿」与「不构成…投资建议」；
     涉及评级/目标价的行须同行带 [待人工]（模板占位句式白名单：词全部斜杠邻接且同行 [待人工]）。
  ② 散文数字行逐条要锚：正文散文行（非标题、非豁免）含数字单位者须带〔锚：…〕；
     覆盖率 < --min-anchor（默认 95%）FAIL。豁免三类（照母本）：标题行、列表引导行
     （以 - * 或数字序号引导且自身不含数字单位）、「未检索到与口径」节内。
  ③ 禁语表：观点/评级/目标价/买入/卖出/法律意见 与合规最小集词族，命中即 FAIL。
  ④ 来源 sources.jsonl：给了 --sources 时验 JSONL 契约（id/kind/ref/claim/confidence/asof
     齐全、id 形如 S<n>、asof 为 YYYY-MM-DD），且正文引用的 [S<n>] id 均可解析；
     另验「行数覆盖 ≥ 正文引用数」，不足即 FAIL。id 归一化：S<n> 与 <n> 同折成 int
     （上一枚首跑抓出的 bug 修法已预置——refs 集合与 id 集合同为 int 域，永不错位）。

判定词表以本文件现值为准（BANNED_WORDS / ANCHOR_RE / NUM_UNIT_RE 等），包面只举常见例、不穷尽。

用法：
  python3 check_profile.py <profile.md> [--sources sources.jsonl] [--allow-pending]
  python3 check_profile.py --selftest
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

# 合规最小集＋本域观点/评级词族＋法律意见措辞（照母本形制：一个列表拼一条正则，命中即报原词）
BANNED_WORDS = ["必涨", "稳赚", "零风险", "保证收益", "内幕", "无风险套利", "历史最佳",
                "建议买入", "建议卖出", "强烈推荐", "必中标", "一定能过", "稳过会",
                "法律意见", "胜算确定", "必赢"]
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
# 本域豁免节：未检索到与口径 —— 那一节按设计就是「点名没检索到什么」，不该要锚
EXEMPT_SECTION_RE = re.compile(r"^#{1,6}\s*.*未检索到与口径")

# ---------------------------------------------------------------- 错误码表（照母本五类）
E_LEGEND = {
    "E-FORMAT":   "形制/输入/参数不合式→按该行括号内规格改形制后复跑",
    "E-ANCHOR":   "锚/证据链缺失或断链→补合式锚或删除该条,禁虚构",
    "E-BANWORD":  "禁词/评级/幻觉/待人工域命中→改中性陈述或删除,零豁免区",
    "E-COVERAGE": "计数/覆盖/申报对不上→逐类补账或如实标未检索到",
    "E-SOURCE":   "来源账不符→补 sources.jsonl 行使行数覆盖引用数,禁改引用编号凑数",
}
E_RULES = (
    ("E-BANWORD", r"^\[(禁用词|待人工)\]|评级|目标价|买入|卖出|法律意见"),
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
    """豁免三类：标题行、「未检索到与口径」节内、列表引导行（自身不含数字单位）。"""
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
    """④ sources.jsonl：契约字段齐全＋id/asof 形合＋[S<n>] 可解析＋行数覆盖 ≥ 引用数。"""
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
        # id 归一化（上一枚首跑 bug 的预置修法）：S<n> 与 <n> 同折成 int，与正文 [S<n>] 引用同域比对
        raw_id = str(obj.get("id", ""))
        m = re.fullmatch(r"S?(\d+)", raw_id)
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


GOOD = """# 样例公司研究（600000.SH）——一页纸

> 本文件为 AI 初稿，基于公开信息整理，不构成投资建议，也不构成任何证券买卖推荐。

## 1. 工商与股东

- 全称：样例集团股份有限公司〔锚：企业登记 基本信息〕[S1]
- 统一社会信用代码：91310000XXXXXXXXXX〔锚：企业登记 基本信息〕[S1]
- 注册资本 120,000 万元〔锚：企业登记 基本信息〕[S1]
- 股东结构：控股股东持股比例 35.0%〔锚：企业登记 股东信息〕[S2]

## 2. 司法与涉诉

- 命中买卖合同纠纷 1 件，案件状态：已结案，金额档 1000 万元以下〔锚：司法公开 裁判文书〕[S3]
- 其余案由：未检索到

## 3. 经营与披露

- 主营：金融信息服务〔锚：企业登记 经营范围〕[S1]
- 最新披露要点：年度报告按期披露〔锚：披露 定期报告〕[S4]

## 4. 财务与信用

- 营业收入 120.5 亿元，同比 +12.3%〔锚：年报 合并利润表〕[S4]
- 归母净利润 15.2 亿元〔锚：年报 合并利润表〕[S4]
- 公开信用线索：无失信被执行记录〔锚：司法公开 失信名单〕

## 5. 关注清单

- 股权冻结线索 1 条〔锚：企业登记 股权变更〕[S2]——影响判断 [待人工]
- 评级/目标价/买入/增持/中性/减持/卖出 [待人工]

## 6. 未检索到与口径

- 未检索到：涉诉历史全量清单（司法公开渠道只回命中项）
- 口径：金额档按公开文书档位原样转述
"""

SOURCES = "\n".join(json.dumps({
    "id": f"S{i}", "kind": "registry", "ref": "企业登记",
    "claim": "样例", "confidence": "L1", "asof": "2026-12-20",
}, ensure_ascii=False) for i in range(1, 5))

BAD_CASES = {
    "bad-no-anchor.md": ("数字行无〔锚：…〕",
        GOOD.replace("- 注册资本 120,000 万元〔锚：企业登记 基本信息〕[S1]",
                     "- 注册资本 120,000 万元[S1]")),
    "bad-opinion.md": ("含评级/买卖措辞",
        GOOD.replace("## 5. 关注清单",
                     "## 5. 关注清单\n\n本件建议买入，评级为买入。")),
    "bad-no-source.md": ("sources 行数少于引用数", GOOD),
    "bad-pending.md": ("涉及评级/目标价而无 [待人工] 位",
        GOOD.replace("- 评级/目标价/买入/增持/中性/减持/卖出 [待人工]",
                     "- 评级一节本次未展开，目标价区间 50 至 60 元。")),
    "bad-cn-anchor.md": ("汉字数字单位行无锚（照母本 CN_NUM_UNIT_RE 语义，与阿拉伯数字行同入要锚判据）",
        GOOD.replace("- 注册资本 120,000 万元〔锚：企业登记 基本信息〕[S1]",
                     "- 注册资本一十二亿元，实缴一千二百万")),
}

COUNTEREXAMPLES = {
    "ctl-index-exempt.md": ("豁免节内的数字行不要锚（正控）",
        GOOD + "\n- 未检索到的条目 3 项，占全部条目 30.0%\n"),
    "ctl-list-lead.md": ("列表引导行且自身无数字单位者豁免（正控）",
        GOOD + "\n- 见上表\n"),
    "ctl-slash-enum.md": ("模板占位句式：评级枚举全斜杠邻接且同行 [待人工]（正控）",
        GOOD),
}


def _write(root, name, text):
    p = Path(root) / name
    p.write_text(text, encoding="utf-8")
    return p


def selftest():
    """好样 1·坏样五道·反例 3·临时根自清（母本句式）。"""
    ok = True
    before = set(Path(tempfile.gettempdir()).glob("check_profile_fixture.*"))
    with tempfile.TemporaryDirectory(prefix="check_profile_fixture.") as root:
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
                # 引用 [S1]~[S4] 但只给 1 行来源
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

    after = set(Path(tempfile.gettempdir()).glob("check_profile_fixture.*"))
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
        description="cn-company-research 交付前四道门禁：声明与 [待人工] 就位 / 数字行要锚 / 禁语表（含法律意见）/ 来源账契约与覆盖。",
        epilog="exit 0=过闸；exit 1=FAIL。纯 stdlib、零网络。",
    )
    p.add_argument("profile", nargs="?", help="待检查的公司研究一页纸 <稿.md>")
    p.add_argument("--sources", default=None, help="sources.jsonl；给了则验契约字段、[S<n>] 可解析、行数覆盖引用数")
    p.add_argument("--allow-pending", action="store_true", help="关闭「[待人工] 就位」检查（第 1 道的后半）")
    p.add_argument("--min-anchor", type=float, default=95.0, help="散文数字行带锚覆盖率阈值（默认 95）")
    p.add_argument("--selftest", action="store_true", help="跑包内夹具自检（好样/坏样五道/反例三枚/临时根自清）")
    args = p.parse_args(argv)

    if args.selftest:
        return selftest()
    if not args.profile:
        p.error("需要 profile 路径，或用 --selftest")

    try:
        lines = Path(args.profile).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        print(f"FAIL: 无法读取 {args.profile}: {e}")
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
        print(f"FAIL: {args.profile}（{len(fails)} 条）")
        codes = []
        for f in fails:
            c = ecode(f)
            if c not in codes:
                codes.append(c)
            print(f"  - [{c}] {f}")
        print("  码表: " + "; ".join(f"{c}→{E_LEGEND[c]}" for c in codes))
        return 1
    print(f"PASS: {args.profile}（散文数字行 {tagged}/{total} 已挂锚，四道门禁全过）")
    return 0


if __name__ == "__main__":
    sys.exit(main())