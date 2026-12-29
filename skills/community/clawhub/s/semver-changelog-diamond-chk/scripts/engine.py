#!/usr/bin/env python3
"""离线核对发布版本、候选日志和共享依赖。"""
import argparse
import json
import re
import sys
import unicodedata
from collections import defaultdict, deque
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "软件发布列车语义化版本（SemVer）、变更日志一致性与菱形依赖冲突校验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为发布辅助工具，不构成最终审计结论或上线授权。"
NUM = r"(?:0|[1-9][0-9]*)"
CORE = rf"({NUM})\.({NUM})\.({NUM})"
PARTS = r"[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*"
VERSION = rf"{CORE}(?:-({PARTS}))?(?:\+({PARTS}))?"
LEVELS = ("none", "patch", "minor", "major")
FENCE_OPEN = re.compile(r" {0,3}(\x60{3,}(?=[^\x60]*$)|~{3,})")
# 仅成对的行内字面量可以遮蔽注释起点。单词内的撇号不作引号。
INLINE = re.compile(
    r"""<!--|(?<!\w)'(?:[^']|(?<=\w)'(?=\w))*'(?!\w)|"""
    # 引号外先匹配反斜杠对及转义双引号，避免把转义双引号当作起点。
    r'\\[\\"]|"(?:[^"\\]|\\.)*"|'
    r"(?<!\x60)(\x60+)(?!\x60).*?(?<!\x60)\1(?!\x60)"
)
PLACEHOLDER = re.compile(r"(?:TODO|TBD|待补充|占位|\.\.\.)(?:[\s:：].*)?", re.I)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def lines(value, key):
    if not isinstance(value, list):
        raise ValueError(f"{key} 须为数组")
    return value


def clean(value, empty=False):
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError("需要非空字符串")
    if any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in '\u2028\u2029'
           or 0xd800 <= ord(c) <= 0xdfff for c in value):
        raise ValueError("字符串包含控制符或非法字符")
    return value


def numeric(token):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
        raise ValueError("仅允许普通十进制数")
    return D(token)


def penalty(value):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("扣分须为十进制数")
    n = value if isinstance(value, D) else numeric(str(value))
    if not n.is_finite() or not 0 <= n <= 100 or not -6 <= n.as_tuple().exponent <= 0:
        raise ValueError("扣分须在 0 至 100，最多六位小数")
    return n if n else D(0)


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def core(match):
    parts = match.group(1, 2, 3)
    if any(len(x) > 128 for x in parts):
        raise ValueError("版本核心分量超过 128 位")
    return tuple(map(D, parts))


def tag(value):
    m = re.fullmatch("v?" + VERSION, clean(value))
    if not m:
        raise ValueError("标签不符合 SemVer")
    ids = []
    if m[4]:
        for part in m[4].split("."):
            if part.isdigit():
                if part != "0" and part.startswith("0"):
                    raise ValueError("预发布数字标识不能有前导零")
                ids.append((False, D(part)))
            else:
                ids.append((True, part))
    return core(m), not ids, tuple(ids)


def dotted(parts):
    return ".".join(map(fmt, parts))


def increment(parts, index):
    return tuple(x if i < index else x + D(1) if i == index else D(0)
                 for i, x in enumerate(parts))


def commits(rows):
    result = {}
    for row in lines(rows, "commits"):
        fields(row, "pr subject", "footers")
        pr = clean(row["pr"])
        if not re.fullmatch(r"#[1-9][0-9]*", pr) or pr in result:
            raise ValueError("PR 编号无效或重复")
        m = re.fullmatch(r"([A-Za-z][A-Za-z0-9_-]*)(?:\([^() ]+\))?(!)?: +(\S.*)",
                         clean(row["subject"]))
        if not m:
            raise ValueError("提交标题格式无效")
        breaking = bool(m[2])
        for line in lines(row.get("footers", []), "footers"):
            if re.fullmatch(r"BREAKING[ -]CHANGE: +\S.*", clean(line)):
                breaking = True
        result[pr] = "major" if breaking else {
            "feat": "minor", "fix": "patch"}.get(m[1].lower(), "none")
    return result


def visible(rows):
    """忽略整块代码及 HTML 注释，行内字面量不作为结构标记。"""
    fence = None
    comment = False
    for raw in lines(rows, "changelog"):
        line = clean(raw, True).rstrip()
        if line.startswith("    "):
            continue
        if fence:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{%d,}" % len(fence), line):
                fence = None
            continue
        if not comment:
            m = FENCE_OPEN.match(line)
            if m:
                fence = m[1]
                continue
        out = []
        pos = 0
        while pos < len(line):
            if comment:
                end = line.find("-->", pos)
                if end < 0:
                    break
                comment = False
                pos = end + 3
                continue
            m = INLINE.search(line, pos)
            if not m:
                out.append(line[pos:])
                break
            comment = m[0] == "<!--"
            stop = m.start() if comment else m.end()
            out.append(line[pos:stop])
            pos = m.end()
        line = "".join(out).rstrip()
        if line and not line.startswith("    "):
            yield line.lstrip()


def strip_note_marks(text):
    return "".join(c for c in text if unicodedata.category(c) not in {"Cf", "Mn", "Me"}
                   and c not in "\u115f\u1160\u2800\u3164\uffa0")


def note_text(text):
    """仅清理说明和占位文本，不拼接版本号、PR 编号或结构标记。"""
    # 先移除可能与正文合成的标记，再移除 NFKC 新生成的标记（如 U+FF9E → U+3099）。
    normalized = unicodedata.normalize("NFKC", strip_note_marks(text))
    return strip_note_marks(normalized).strip()


def check_notes(data, changes, alert):
    target = data["candidate_tag"].removeprefix("v")
    day = clean(data["release_date"])
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day) or date.fromisoformat(day).isoformat() != day:
        raise ValueError("发布日期无效")
    active = found = False
    documented = set()
    section = None
    for line in visible(data["changelog"]):
        heading = re.match(r"^(#{1,6})(?: +|$)", line)
        if active and heading and section:
            alert("WARNING", "EMPTY_SECTION", f"候选日志存在空栏目 {section}")
            section = None
        if heading and len(heading[1]) <= 2:
            active = False
            header = re.fullmatch(r"## +(\[)?v?([^ \[\]]+)(?(1)\])(?: +- +(\S+))?", line)
            if header and header[2] == target:
                if found:
                    raise ValueError("候选版本标题重复")
                active = found = True
                if header[3] != day:
                    alert("CRITICAL", "DATE_MISMATCH", f"候选日志应标注 {day}")
            continue
        if not active:
            continue
        if section and not note_text(line):
            continue
        section = heading[1] if heading else None
        entry = re.fullmatch(r"[-*+] +(?:(BREAKING(?: CHANGE)?): +)?(#[1-9][0-9]*) +(.*)", line)
        if entry:
            description = note_text(entry[3])
            if PLACEHOLDER.fullmatch(description):
                alert("WARNING", "PLACEHOLDER", f"{entry[2]} 说明待补充")
            elif description and (entry[1] or changes.get(entry[2]) != "major"):
                documented.add(entry[2])
        else:
            body = re.sub(r"^(?:[-*+]|#{3,6}) +", "", line)
            if PLACEHOLDER.fullmatch(note_text(body)):
                alert("WARNING", "PLACEHOLDER", "候选日志仍含占位项")
    if section:
        alert("WARNING", "EMPTY_SECTION", f"候选日志存在空栏目 {section}")
    if not found:
        alert("CRITICAL", "MISSING_HEADER", f"缺少 {target} 的发布标题")
    for pr, level in changes.items():
        if level != "none" and pr not in documented:
            breaking = level == "major"
            alert("CRITICAL" if breaking else "WARNING",
                  "MISSING_BREAKING" if breaking else "MISSING_PR",
                  f"缺少 {pr} 的破坏性变更说明" if breaking else f"缺少 {pr} 的变更说明")


def bounds(expr):
    low, high = (D(0),) * 3, None
    for token in clean(expr).split():
        m = re.fullmatch(r"(?:>=|<|\^|~)" + CORE, token)
        if not m:
            raise ValueError("依赖范围语法无效")
        v = core(m)
        if token.startswith("<"):
            limit = v
        else:
            low = max(low, v)
            if token.startswith(">="):
                continue
            index = 1 if token.startswith("~") else next((i for i, x in enumerate(v) if x), 2)
            limit = increment(v, index)
        high = limit if high is None else min(high, limit)
    if high is not None and low >= high:
        raise ValueError("单条依赖范围为空或倒置")
    return low, high


def package(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", clean(value)):
        raise ValueError("包标识无效")
    return value


def solve(data, alert):
    root = package(data["root"])
    incoming = defaultdict(dict)
    children = defaultdict(list)
    for edge in lines(data["dependencies"], "dependencies"):
        fields(edge, "from to range")
        parent, child = package(edge["from"]), package(edge["to"])
        if parent in incoming[child] or child == root:
            raise ValueError("重复依赖边或根节点存在入边")
        incoming[child][parent] = bounds(edge["range"])
        children[parent].append(child)
    degree = {node: len(req) for node, req in incoming.items()}
    queue = deque([root])
    while queue:
        for child in children[queue.popleft()]:
            degree[child] -= 1
            if not degree[child]:
                queue.append(child)
    if any(degree.values()):
        raise ValueError("存在环或根节点不可达的依赖")
    diamonds = []
    for child, req in sorted(incoming.items()):
        if len(req) < 2:
            continue
        low = max(a for a, _ in req.values())
        high = min((b for _, b in req.values() if b is not None), default=None)
        conflict = high is not None and low >= high
        diamonds.append(dict(package=child, parents=sorted(req), lower=dotted(low),
                             upper=dotted(high) if high else None, conflict=conflict))
        if conflict:
            alert("CRITICAL", "DIAMOND_CONFLICT", f"{child} 的共享依赖范围交集为空")
    return diamonds


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        fields(data, "previous_tag candidate_tag release_date commits changelog root dependencies",
               "warning_cost")
        cost = penalty(data.get("warning_cost", "5"))
        prev, cand = tag(data["previous_tag"]), tag(data["candidate_tag"])
        changes = commits(data["commits"])
        required = max(changes.values(), key=LEVELS.index, default="none")
        minimum = prev[0] if required == "none" else increment(
            prev[0], {"patch": 2, "minor": 1, "major": 0}[required])
        alerts = []

        def alert(level, code, message):
            alerts.append(dict(level=level, code=code, message=message))

        if cand <= prev:
            alert("CRITICAL", "NON_MONOTONIC", "候选标签优先级未递增")
        if cand[0] < minimum:
            alert("CRITICAL", "INSUFFICIENT_BUMP", f"{required} 要求核心版本至少为 {dotted(minimum)}")
        elif required != "none" and cand[0] > minimum:
            alert("WARNING", "EXCESS_BUMP", f"核心版本超过最小值 {dotted(minimum)}")
        check_notes(data, changes, alert)
        diamonds = solve(data, alert)
        critical = any(a["level"] == "CRITICAL" for a in alerts)
        score = D(0) if critical else max(D(0), D(100) - cost * D(len(alerts)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    previous_tag=data["previous_tag"], candidate_tag=data["candidate_tag"],
                    release_date=data["release_date"], required_bump=required,
                    minimum_core=dotted(minimum), diamonds=diamonds, alerts=alerts,
                    warning_cost=fmt(cost), readiness_score=fmt(score.quantize(D("0.01"), rounding=ROUND_HALF_UP)))


def render_markdown(r):
    result = [f"# {TITLE}", "", NOTICE, "", f"评分规则为{POLICY}，每条警告扣 {r['warning_cost']} 分，严重项清零。",
              "", f"## 发布就绪度 {r['readiness_score']} / 100", "",
              f"{r['previous_tag']} → {r['candidate_tag']}（{r['release_date']}）",
              f"最低升级 {r['required_bump']}，最低核心版本 {r['minimum_core']}。",
              "", "## 版本与日志及依赖风险", ""]
    result.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        result.append("无预警。")
    result += ["", "## 共享依赖交集", "", "|包|上游|含下界|不含上界|状态|", "|---|---|---|---|---|"]
    for d in r["diamonds"]:
        result.append(f"|{d['package']}|{', '.join(d['parents'])}|{d['lower']}|"
                      f"{d['upper'] or '无限'}|{'空集' if d['conflict'] else '可行'}|")
    if not r["diamonds"]:
        result.append("|无|—|—|—|—|")
    return "\n".join(result)


def demo():
    return dict(previous_tag="v1.2.3", candidate_tag="v1.3.0", release_date="2026-04-08",
                commits=[dict(pr="#1", subject="feat!: 变更接口"),
                         dict(pr="#2", subject="fix: 修复排序")],
                changelog=["## [1.3.0] - 2026-04-08", "- #2 修复排序", "- TODO"],
                root="app", dependencies=[
                    {"from": a, "to": b, "range": c} for a, b, c in [
                        ("app", "left", "^1.0.0"), ("app", "right", "~1.2.0"),
                        ("left", "shared", "^1.0.0"), ("right", "shared", ">=2.0.0")]])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.read() if str(args.input) == "-" else args.input.read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_int=numeric, parse_float=numeric,
                              parse_constant=numeric, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="strict" if stream is sys.stdin else "backslashreplace")
    raise SystemExit(main())
