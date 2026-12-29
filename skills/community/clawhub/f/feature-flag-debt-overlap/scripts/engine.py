#!/usr/bin/env python3
"""离线特性开关注册表审计。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "特性开关（Feature Flag）僵尸清理、灰度规则冲突重叠与技术债合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅作辅助筛查，非最终审计结论。清理前请复核调用、回退及环境配置。"
ZERO, FULL = D("0"), D("100")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段错误，必填 {required}，可选 {optional or '无'}")


def array(value, key, minimum=0):
    require(isinstance(value, list) and len(value) >= minimum, f"{key} 数组无效")
    return value


def ident(value, key):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", value),
            f"{key} 标识无效")
    return value


def register(seen, value, key):
    value = ident(value, key)
    require(value not in seen, f"{key} 重复")
    seen.add(value)
    return value


def number(value, key, percent=False):
    require(not isinstance(value, bool) and isinstance(value, (str, int, D))
            and re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", str(value)),
            f"{key} 须为普通十进制数")
    n = D(value)
    require(n >= ZERO and (n <= FULL if percent else n == n.to_integral_value()),
            f"{key} 超出范围或不是整数")
    return n if n else ZERO


def fmt(n):
    return format(n.normalize(), "f")


def day(value, key):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            f"{key} 日期格式无效")
    return date.fromisoformat(value)


def missing(value):
    return value is None or isinstance(value, str) and not value.strip()


def cycles(graph):
    """两轮迭代深搜，返回含环的强连通分量，避免长链耗尽调用栈。"""
    reverse = {key: [] for key in graph}
    for key, deps in graph.items():
        for dep in deps:
            require(dep in graph, f"{key} 引用未知前置开关")
            reverse[dep].append(key)
    seen, order = set(), []
    for root in graph:
        stack = [(root, False)]
        while stack:
            key, done = stack.pop()
            if done:
                order.append(key)
            elif key not in seen:
                seen.add(key)
                stack.append((key, True))
                stack.extend((dep, False) for dep in graph[key])
    while order:
        root = order.pop()
        if root not in seen:
            continue
        group, todo = [], [root]
        while todo:
            key = todo.pop()
            if key in seen:
                seen.remove(key)
                group.append(key)
                todo.extend(reverse[key])
        if len(group) > 1 or root in graph[root]:
            yield sorted(group)


def targeting(rows, variants, emit):
    # 按人群和所有区间端点切分。星号也代表未列名的剩余人群。
    segments, endpoints = {"*"}, {ZERO, FULL}
    rules, ids = [], set()
    for row in array(rows, "rules"):
        fields(row, "id env segment start_pct end_pct value")
        rid = register(ids, row["id"], "rule.id")
        env = ident(row["env"], "env")
        segment = row["segment"]
        if segment != "*":
            ident(segment, "segment")
        value = ident(row["value"], "value")
        require(not variants or value in variants, "规则取值不在变体中")
        lo, hi = (number(row[k], k, True) for k in ("start_pct", "end_pct"))
        require(lo < hi, "规则区间须递增")
        segments.add(segment)
        endpoints.update((lo, hi))
        rules.append((rid, env, segment, lo, hi, value))

    points = sorted(endpoints)
    won, lost, conflicts = set(), set(), set()
    for audience in sorted(segments):
        active = [r for r in rules if r[2] in ("*", audience)]
        for left, right in zip(points, points[1:]):
            winners = {}
            for rid, env, _, lo, hi, value in active:
                if lo <= left < hi:
                    if env in winners:
                        lost.add(rid)
                    else:
                        won.add(rid)
                        winners[env] = (rid, value)
            previous = []
            for env, (rid, value) in winners.items():
                for other, oid, old in previous:
                    if old != value and (oid, rid) not in conflicts:
                        conflicts.add((oid, rid))
                        label = "其余人群" if audience == "*" else audience
                        emit("ENV_CONFLICT", f"{label} [{fmt(left)},{fmt(right)})% "
                             f"{other}/{oid}={old} 与 {env}/{rid}={value}", True)
                previous.append((env, rid, value))
    for rid, env, *_ in rules:
        if rid in lost:
            if rid in won:
                emit("PARTIAL_OVERLAP", f"{env}/{rid} 部分区间被前序规则覆盖")
            else:
                emit("SHADOWED", f"{env}/{rid} 完全不可达")


def inspect_flag(row, today, ttl, emit):
    kind = row["kind"]
    require(kind in ("release", "operational", "payment", "permanent"), "kind 无效")
    since = day(row["rollout_since"], "rollout_since")
    age = D((today - since).days)
    require(age >= ZERO, "灰度起始日晚于审计日")
    pct = number(row["rollout_pct"], "rollout_pct", True)
    if kind == "release" and pct in (ZERO, FULL):
        limit = ttl["full_days" if pct else "zero_days"]
        if age > limit:
            emit("STALE_RELEASE", f"{fmt(pct)}% 已持续 {fmt(age)} 天，超过 {fmt(limit)} 天")
    if not number(row["evaluations_30d"], "evaluations_30d"):
        emit("NO_EVALUATIONS", "近 30 天无调用")
    for key in ("owner", "ticket", "fallback"):
        if not missing(row.get(key)):
            ident(row[key], key)
    if missing(row.get("owner")):
        emit("MISSING_OWNER", "缺少责任组")
    if not missing(row.get("expires_on")):
        if day(row["expires_on"], "expires_on") < today:
            emit("EXPIRED", "清理期限已过")
    elif kind == "release":
        emit("MISSING_EXPIRY", "缺少清理到期日")
    if kind == "release" and missing(row.get("ticket")):
        emit("MISSING_TICKET", "缺少清理工单")

    variants, total = set(), ZERO
    if "variants" in row:
        for variant in array(row["variants"], "variants", 2):
            fields(variant, "id pct")
            register(variants, variant["id"], "variant.id")
            total += number(variant["pct"], "pct", True)
        if total != FULL:
            emit("VARIANT_SUM", f"变体合计 {fmt(total)}%，应为 100%", True)
    isolated = row.get("isolated", False)
    require(type(isolated) is bool, "isolated 须为布尔值")
    fallback = row.get("fallback")
    if kind in ("payment", "operational"):
        if missing(fallback):
            emit("MISSING_FALLBACK", "缺少回退默认值", True)
        if not isolated:
            emit("NO_ISOLATION", "未确认环境隔离", True)
    if variants and not missing(fallback) and fallback not in variants:
        emit("INVALID_FALLBACK", "回退值不属于已定义变体", True)
    targeting(row.get("rules", []), variants, emit)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 50, ROUND_HALF_UP
        fields(data, "as_of flags", "policy")
        today = day(data["as_of"], "as_of")
        config = data.get("policy", {})
        fields(config, "", "full_days zero_days")
        ttl = {k: number(config.get(k, v), k) for k, v in (("full_days", 30), ("zero_days", 90))}
        graph, alerts, debt, ids = {}, [], set(), set()

        def alert(fid, code, message, critical=False):
            debt.add(fid)
            alerts.append(dict(flag_id=fid, level="CRITICAL" if critical else "WARNING",
                               code=code, message=message))

        for row in array(data["flags"], "flags", 1):
            fields(row, "id kind rollout_pct rollout_since evaluations_30d",
                   "owner ticket expires_on prerequisites rules variants isolated fallback")
            fid = register(ids, row["id"], "flag.id")
            deps = array(row.get("prerequisites", []), "prerequisites")
            unique = set()
            for dep in deps:
                register(unique, dep, "prerequisite")
            graph[fid] = deps
            inspect_flag(row, today, ttl, lambda *args: alert(fid, *args))
        for group in cycles(graph):
            message = "循环依赖成员 " + ", ".join(group)
            for fid in group:
                alert(fid, "PREREQUISITE_CYCLE", message, True)
        count, affected = D(len(ids)), D(len(debt))
        ratio = (affected * FULL / count).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        return dict(title=TITLE, as_of=today.isoformat(), disclaimer=NOTICE,
                    policy=dict(status=POLICY, evaluation_days="30", **{k: fmt(v) for k, v in ttl.items()}),
                    total_flags=fmt(count), debt_flags=fmt(affected), debt_ratio_pct=fmt(ratio),
                    alerts=alerts)


def build_demo_data():
    def flag(fid, kind, **extra):
        return dict(id=fid, kind=kind, rollout_pct=100, rollout_since="2025-01-01",
                    owner="team_a", evaluations_30d=42, **extra)

    def rule(rid, env, end, value):
        return dict(id=rid, env=env, segment="pilot", start_pct=0, end_pct=end, value=value)

    return dict(as_of="2025-04-15", flags=[
        flag("search_ui", "release", prerequisites=["pay_gate"], rules=[
            rule("base", "live", 80, "on"), rule("late", "live", 40, "off"),
            rule("test", "stage", 30, "off")]),
        flag("pay_gate", "payment", prerequisites=["search_ui"], isolated=False,
             variants=[dict(id="on", pct=60), dict(id="off", pct=35)]),
        flag("safe_mode", "operational", isolated=True, fallback="off")])


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"审计日 {r['as_of']}",
             f"策略 {p['status']}，全量超过 {p['full_days']} 天，关闭超过 {p['zero_days']} 天，"
             f"调用窗口 {p['evaluation_days']} 天。", "", "## 技术债", "",
             f"涉及 {r['debt_flags']} / {r['total_flags']} 个开关，占比 {r['debt_ratio_pct']}%。",
             "", "## 风险明细", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** `{a['flag_id']}` `{a['code']}`　{a['message']}")
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 含重复字段")
    return obj


def literal(token):
    require("e" not in token.lower() and token not in ("NaN", "Infinity", "-Infinity"),
            "不接受指数或非有限数")
    require(len(token) <= 26, "数值过长")
    return D(token)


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
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
