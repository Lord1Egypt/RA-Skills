#!/usr/bin/env python3
"""离线复算 CVSS v3.1 并对未修复项排期。"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Context, Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "容器/软件包 CVE 漏洞 CVSS v3.1 精确复算、SLSA 溯源等级与修复优先级 SLA 排序器"
NOTICE = "仅作辅助工具，不构成最终审计结论。利用状态、溯源与验签结果均由输入提供。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DAYS = {"P0": D("7"), "P1": D("30"), "P2": D("60"), "P3": D("90")}
ONE = D("1")
CIA = dict(N="0", L=".22", H=".56")
BASE = {
    "AV": dict(N=".85", A=".62", L=".55", P=".2"),
    "AC": dict(L=".77", H=".44"),
    "PR": dict(N=".85", L=".62", H=".27"),
    "UI": dict(N=".85", R=".62"),
    "S": ("C", "U"), "C": CIA, "I": CIA, "A": CIA,
}
CHANGED_PR = dict(N=".85", L=".68", H=".5")
TIME = {
    "E": dict(X="1", H="1", F=".97", P=".94", U=".91"),
    "RL": dict(X="1", U="1", W=".97", T=".96", O=".95"),
    "RC": dict(X="1", C="1", R=".96", U=".92"),
}
REQ = dict(X="1", M="1", L=".5", H="1.5")
ENV = {"M" + k: (*values, "X") for k, values in BASE.items()}
ENV.update(CR=REQ, IR=REQ, AR=REQ)
ALLOWED = BASE | TIME | ENV


def parse_vector(vector):
    if not isinstance(vector, str) or not vector.startswith("CVSS:3.1/"):
        raise ValueError("向量须以 CVSS:3.1/ 开头")
    metrics = {}
    for token in vector.split("/")[1:]:
        key, sep, value = token.partition(":")
        if not sep or key in metrics or value not in ALLOWED.get(key, ()):
            raise ValueError("向量指标重复或无效")
        metrics[key] = value
    if not BASE.keys() <= metrics.keys():
        raise ValueError("缺少基础指标")
    return metrics


def roundup(n):
    return n.quantize(D(".1"), rounding=ROUND_CEILING)


def components(m, modified):
    def metric(key):
        override = m.get("M" + key, "X") if modified else "X"
        return m[key] if override == "X" else override

    changed = metric("S") == "C"
    remaining = ONE
    for key in "CIA":
        requirement = D(REQ[m.get(key + "R", "X")]) if modified else ONE
        remaining *= ONE - requirement * D(CIA[metric(key)])
    iss = ONE - remaining
    if modified:
        iss = min(iss, D(".915"))
    if changed:
        power = (iss * D(".9731") - D(".02")) ** 13 if modified else (iss - D(".02")) ** 15
        impact = D("7.52") * (iss - D(".029")) - D("3.25") * power
    else:
        impact = D("6.42") * iss
    exploit = D("8.22")
    for key in ("AV", "AC", "PR", "UI"):
        weights = CHANGED_PR if changed and key == "PR" else BASE[key]
        exploit *= D(weights[metric(key)])
    total = (impact + exploit) * (D("1.08") if changed else ONE)
    score = roundup(min(total, D("10"))) if impact > 0 else D("0.0")
    return iss, impact, exploit, score


def fixed(n):
    return format(n if n else n.copy_abs(), "f")


def scores(vector):
    m = parse_vector(vector)
    # MISS has at most 9 fractional places, so the 13th power needs at most 169.
    with localcontext(Context(prec=200, rounding=ROUND_HALF_UP)):
        iss, impact, exploit, base = components(m, False)
        factor = ONE
        for key, weights in TIME.items():
            factor *= D(weights[m.get(key, "X")])
        temporal = fixed(roundup(base * factor)) if TIME.keys() & m.keys() else None
        environmental = None
        if ENV.keys() & m.keys():
            environmental = fixed(roundup(components(m, True)[3] * factor))
        return dict(iss=fixed(iss), impact=fixed(impact), exploitability=fixed(exploit),
                    base=fixed(base), temporal=temporal, environmental=environmental)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]?)(?:\.[0-9])?", str(value)):
        raise ValueError("仅接受最多一位小数的普通十进制数")
    n = D(value)
    if not D("0") <= n <= D("10"):
        raise ValueError("数值超出 0 至 10")
    return n.copy_abs()


def priority(row, base):
    exposed = row["internet_reachable"]
    important = row["tier"] == "critical"
    if row["kev"] or row["active_exploitation"] or (base >= D("9") and (exposed or important)):
        return "P0"
    if base >= D("7") or (exposed and important):
        return "P1"
    if base >= D("4") or exposed or important:
        return "P2"
    return "P3"


FLAGS = "kev active_exploitation internet_reachable production signature_verified"


def assess(row, as_of, seen):
    fields(row, "id artifact vector discovered tier slsa " + FLAGS, "vendor_base")
    for key in ("id", "artifact"):
        if not isinstance(row[key], str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}", row[key]):
            raise ValueError(f"{key} 标识无效")
    if row["id"] in seen:
        raise ValueError("重复 id")
    seen.add(row["id"])
    if any(type(row[key]) is not bool for key in FLAGS.split()):
        raise ValueError("标记须为布尔值")
    if row["tier"] not in ("critical", "standard"):
        raise ValueError("tier 无效")
    level = number(row["slsa"])
    if level not in (D("0"), D("1"), D("2"), D("3")):
        raise ValueError("slsa 须为 0 至 3 的整数")
    start = day(row["discovered"])
    if start > as_of:
        raise ValueError("发现日晚于评估日")
    result = scores(row["vector"])
    base = D(result["base"])
    rank = priority(row, base)
    due = start + timedelta(days=int(DAYS[rank]))
    left = D((due - as_of).days)
    alerts = []
    vendor = None
    if "vendor_base" in row:
        vendor = number(row["vendor_base"])
        gap = abs(vendor - base)
        if gap:
            severity = "CRITICAL" if gap >= D("1") else "WARN"
            alerts.append(dict(level=severity, code="BASE_MISMATCH"))
    if left < 0:
        alerts.append(dict(level="CRITICAL", code="SLA_OVERDUE"))
    if row["production"]:
        if level < D("2"):
            alerts.append(dict(level="CRITICAL", code="LOW_SLSA"))
        if not row["signature_verified"]:
            alerts.append(dict(level="CRITICAL", code="SIGNATURE_UNVERIFIED"))
    return dict(id=row["id"], artifact=row["artifact"], vector=row["vector"],
                discovered=row["discovered"], tier=row["tier"], slsa=int(level),
                **{k: row[k] for k in FLAGS.split()}, **result,
                vendor_base=fixed(vendor) if vendor is not None else None,
                priority=rank, sla_days=int(DAYS[rank]), fix_by=due.isoformat(),
                days_left=int(left), alerts=alerts)


def calculate(data):
    fields(data, "as_of findings")
    as_of = day(data["as_of"])
    if not isinstance(data["findings"], list) or not data["findings"]:
        raise ValueError("findings 须为非空数组")
    seen = set()
    queue = []
    with localcontext(Context(prec=200, rounding=ROUND_HALF_UP)):
        for index, row in enumerate(data["findings"]):
            try:
                queue.append(assess(row, as_of, seen))
            except (ValueError, OverflowError) as exc:
                raise ValueError(f"findings[{index}] 输入或期限无效，{exc}") from exc
        queue.sort(key=lambda r: (r["priority"], r["fix_by"], -D(r["base"]), r["id"]))
    critical = any(a["level"] == "CRITICAL" for r in queue for a in r["alerts"])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=data["as_of"],
                critical=critical, queue=queue)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"评估日 {report['as_of']}。排序、时限和告警门槛均为{POLICY}。",
             "", "## 修复队列", "",
             "|记录|制品|基础分|供应商|时间分|环境分|优先级|时限（天）|截止日|剩余天数|生产|溯源|验签通过|",
             "|---|---|---:|---:|---:|---:|---|---:|---|---:|---|---|---|"]
    for r in report["queue"]:
        values = [r[k] for k in ("id", "artifact", "base", "vendor_base", "temporal",
                                  "environmental", "priority", "sla_days", "fix_by", "days_left")]
        values.extend(["是" if r["production"] else "否", f"L{r['slsa']}",
                       "是" if r["signature_verified"] else "否"])
        lines.append("|" + "|".join("—" if v is None else str(v) for v in values) + "|")
    lines.extend(["", "## 复算与告警", ""])
    for r in report["queue"]:
        lines.extend([f"### {r['id']}", "", r["vector"], "",
                      f"- ISS {r['iss']}，影响 {r['impact']}，可利用性 {r['exploitability']}"])
        for alert in r["alerts"]:
            lines.append(f"- **{alert['level']}** {alert['code']}")
        if not r["alerts"]:
            lines.append("- 无告警")
        lines.append("")
    return "\n".join(lines)


def demo():
    common = dict(kev=False, active_exploitation=False, internet_reachable=False,
                  production=True, signature_verified=True, tier="standard", slsa=3,
                  discovered="2026-03-01")
    vector = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
    return dict(as_of="2026-03-10", findings=[
        dict(common, id="V-01", artifact="image-a", vector=vector + "/E:F/CR:H",
             kev=True, internet_reachable=True, tier="critical", vendor_base="7.0",
             slsa=1, signature_verified=False),
        dict(common, id="V-02", artifact="package-b", vector=vector, vendor_base="9.7"),
        dict(common, id="V-03", artifact="package-c",
             vector="CVSS:3.1/AV:L/AC:H/PR:H/UI:R/S:U/C:L/I:N/A:N")])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=number,
            parse_int=number, parse_constant=number, object_pairs_hook=unique)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
