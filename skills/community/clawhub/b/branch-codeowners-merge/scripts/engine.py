"""单次合并快照的离线核验。"""

import argparse
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from fnmatch import fnmatchcase
import json
from pathlib import Path
import re
import sys


TITLE = "代码分支保护与合并审批核验"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助工具，须由专业人员复核，不构成最终审计结论。"


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError("数量与时序须为非负整数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:\.0{1,36})?", raw):
        raise ValueError("仅支持非负普通整数，整数部分和小数部分各最多 36 位")
    n = Decimal(raw)
    if n < 0:
        raise ValueError("数量或时序为负")
    with localcontext() as ctx:
        ctx.prec = 80
        return n.copy_abs().quantize(Decimal("1"), rounding=ROUND_HALF_UP)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def string(s):
    if (not isinstance(s, str) or not s or s != s.strip()
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in s)):
        raise ValueError("字符串为空、首尾空白或含非法字符")
    return s


def identifier(s):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", string(s)):
        raise ValueError("标识符格式错误")
    return s


def rows(value):
    if not isinstance(value, list):
        raise ValueError("需要数组")
    return value


def unique(values, validator=identifier):
    result = [validator(v) for v in rows(values)]
    if len(result) != len(set(result)):
        raise ValueError("数组中有重复项")
    return result


def path(s):
    if "\\" in string(s) or any(p in ("", ".", "..") for p in s.split("/")):
        raise ValueError("需要规范仓库相对路径")
    return s


def pattern_parts(pattern):
    directory = string(pattern).endswith("/")
    body = path(pattern.removeprefix("/").removesuffix("/"))
    parts = body.split("/")
    if (body.startswith(("!", "#")) or "[" in body or "]" in body
            or any("**" in p and p != "**" for p in parts)):
        raise ValueError("不支持该归属模式")
    if "/" not in pattern:
        parts.insert(0, "**")
    if directory:
        parts.extend(["*", "**"])
    elif parts[-1] == "**":
        # 末尾递归模式至少消费文件名，避免 src/** 命中同名文件 src。
        parts.append("*")
    return parts


def matches(parts, segments):
    # 可达位置表示已消费的路径段数，双星号可跨越任意多个完整段。
    positions = {0}
    for part in parts:
        if not positions:
            return False
        if part == "**":
            positions = range(min(positions), len(segments) + 1)
        else:
            positions = {i + 1 for i in positions if i < len(segments)
                         and fnmatchcase(segments[i], part)}
    return len(segments) in positions


def review_results(reviews, author, eligible, head, end):
    seen = set()
    latest = {}
    evidence = []
    previous = None
    for row in rows(reviews):
        fields(row, "id reviewer at state", "dismissed_at")
        rid = identifier(row["id"])
        who = identifier(row["reviewer"])
        at = number(row["at"])
        state = row["state"]
        if rid in seen or state not in ("APPROVED", "CHANGES_REQUESTED", "COMMENTED"):
            raise ValueError("审批 ID 重复或状态非法")
        if at > end or (previous is not None and at <= previous):
            raise ValueError("审批时序须严格递增且不晚于合并")
        seen.add(rid)
        previous = at
        dismissed = "dismissed_at" in row
        if dismissed and not at <= number(row["dismissed_at"]) <= end:
            raise ValueError("撤销时间超出范围")
        item = dict(id=rid, reviewer=who, result=state)
        evidence.append(item)
        if state == "COMMENTED":
            continue
        if who in latest:
            latest[who]["result"] = "SUPERSEDED"
        latest[who] = item
        if dismissed:
            item["result"] = "DISMISSED"
        elif at < head:
            item["result"] = "STALE"
        elif who == author:
            item["result"] = "AUTHOR"
        elif who not in eligible:
            item["result"] = "INELIGIBLE"
    approved = sorted(who for who, item in latest.items() if item["result"] == "APPROVED")
    return approved, evidence


def calculate(data):
    fields(data, "branch author head_at merged_at paths rules eligible reviews required_checks checks",
           "min_reviews require_owners bypass")
    branch = path(data["branch"])
    author = identifier(data["author"])
    head, end = number(data["head_at"]), number(data["merged_at"])
    if head > end:
        raise ValueError("最新提交晚于合并")
    minimum = number(data.get("min_reviews", 1))
    required = data.get("require_owners", True)
    if type(required) is not bool:
        raise ValueError("require_owners 须为布尔值")
    paths = unique(data["paths"], path)
    if not paths:
        raise ValueError("变更路径不能为空")
    rules = []
    for rule in rows(data["rules"]):
        fields(rule, "pattern owners")
        rules.append((pattern_parts(rule["pattern"]), rule["pattern"], unique(rule["owners"])))
    approved, evidence = review_results(data["reviews"], author, set(unique(data["eligible"])),
                                        head, end)
    alerts = []

    def alert(code, target, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, target=target))

    count = Decimal(len(approved))
    if count < minimum:
        alert("INSUFFICIENT_REVIEWS", branch)
    for item in evidence:
        if item["result"] == "CHANGES_REQUESTED":
            alert("CHANGES_REQUESTED", item["id"])

    files = []
    for filename in paths:
        segments = filename.split("/")
        pattern, owners = next(((p, o) for parts, p, o in reversed(rules)
                                if matches(parts, segments)), (None, []))
        signed = sorted(set(approved).intersection(owners))
        files.append(dict(path=filename, pattern=pattern, owners=owners, approved_by=signed))
        if not owners:
            alert("UNCOVERED", filename, "CRITICAL" if required else "WARN")
        elif required and not signed:
            alert("OWNER_APPROVAL_MISSING", filename)

    statuses = {}
    for check in rows(data["checks"]):
        fields(check, "name at status")
        name = string(check["name"])
        at = number(check["at"])
        status = check["status"]
        if name in statuses or at > end or status not in ("SUCCESS", "FAILURE", "PENDING"):
            raise ValueError("检查名称重复、时间超界或状态非法")
        statuses[name] = "STALE" if at < head else status
    checks = []
    for name in unique(data["required_checks"], string):
        result = statuses.get(name, "MISSING")
        checks.append(dict(name=name, result=result))
        if result != "SUCCESS":
            alert("CHECK_" + result, name)

    bypass = data.get("bypass")
    if "bypass" in data:
        fields(bypass, "actor authorized reason")
        actor = identifier(bypass["actor"])
        string(bypass["reason"])
        if type(bypass["authorized"]) is not bool:
            raise ValueError("authorized 须为布尔值")
        if bypass["authorized"]:
            alert("BYPASS_EXCEPTION", actor, "WARN")
        else:
            alert("UNAUTHORIZED_BYPASS", actor)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, branch=branch,
                min_reviews=str(minimum), require_owners=required, review_count=str(count),
                approved=approved, reviews=evidence, files=files, checks=checks,
                bypass=bypass, alerts=alerts)


def demo():
    return dict(branch="release", author="dev_a", head_at=20, merged_at=40,
                paths=["src/core.py", "docs/guide.md", "config.yml"],
                rules=[dict(pattern="*.py", owners=["dev_b"]),
                       dict(pattern="/src/", owners=["dev_c"]),
                       dict(pattern="docs/**", owners=["dev_b"])],
                eligible=["dev_b", "dev_c"], min_reviews=2,
                reviews=[dict(id="r1", reviewer="dev_b", at=10, state="APPROVED"),
                         dict(id="r2", reviewer="dev_b", at=22, state="APPROVED", dismissed_at=30),
                         dict(id="r3", reviewer="dev_c", at=25, state="APPROVED")],
                required_checks=["build", "test"],
                checks=[dict(name="build", at=28, status="SUCCESS")],
                bypass=dict(actor="ops_a", authorized=True, reason="紧急回退"))


def md(value):
    return re.sub(r"([\\|`*_<>\[\]&#~])", r"\\\1", value) if value else "—"


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"规则与门槛均为{POLICY}。",
             f"分支 {md(r['branch'])}，独立审批 {r['review_count']} / {r['min_reviews']}，"
             f"强制归属审批{'开启' if r['require_owners'] else '关闭'}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{md(a['target'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    b = r["bypass"]
    if b:
        lines.append(f"- 绕过原因　{md(b['reason'])}")
    lines += ["", "## 文件归属", "", "|路径|命中模式|负责人|有效负责人审批|", "|---|---|---|---|"]
    for f in r["files"]:
        cells = [f["path"], f["pattern"], ", ".join(f["owners"]), ", ".join(f["approved_by"])]
        lines.append("|" + "|".join(map(md, cells)) + "|")
    lines += ["", "## 审批明细", "", f"有效审批人　{md(', '.join(r['approved']))}"]
    lines.extend(f"- {md(i['id'])}　{md(i['reviewer'])}　{i['result']}" for i in r["reviews"])
    lines += ["", "## 必需检查", ""]
    lines.extend(f"- {md(c['name'])}　{c['result']}" for c in r["checks"])
    if not r["checks"]:
        lines.append("未配置必需检查。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件或 - 读取标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
