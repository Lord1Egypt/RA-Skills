#!/usr/bin/env python3
"""按独立故障域复核多数派、接管容量及出站费用。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "多活/两地三中心容灾架构脑裂仲裁（Quorum）、跨区流量成本与单区故障承压核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作架构核算辅助工具，不构成最终审计结论。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
PLANS = {"active_active": "多活", "active_passive": "主备"}
SCOPES = {"az": "可用区", "region": "地域"}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", value):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= D("1000000000000000") or n.as_tuple().exponent < -8:
        raise ValueError(f"{key} 超出非负数范围或超过八位小数")
    return n if n else ZERO


def fixed(n):
    return format(n if n else ZERO, "f")


def two_places(n):
    value = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return value.copy_abs() if value.is_zero() else value


def rounded(n):
    return format(two_places(n), "f")


def vote_count(value, key):
    n = number(value, key)
    count = n.to_integral_value(rounding=ROUND_HALF_UP)
    if n != count:
        raise ValueError("投票数必须为整数")
    return count


def topology(rows, consensus):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("zones 需要 1 至 1000 条记录")
    zones, regions = {}, {}
    voting_regions = set()
    for row in rows:
        fields(row, "az region voters capacity_qps", "witnesses")
        az, region = row["az"], row["region"]
        for key in (az, region):
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
                raise ValueError("az 和 region 需为有效脱敏标识")
        if az in zones:
            raise ValueError("az 重复")
        voters = vote_count(row["voters"], "voters")
        witnesses = vote_count(row.get("witnesses", 0), "witnesses")
        capacity = number(row["capacity_qps"], "capacity_qps")
        if not (voters or witnesses or capacity):
            raise ValueError("空可用区无效")
        if voters:
            voting_regions.add(region)
        zones[az] = dict(region=region, voters=voters, witnesses=witnesses, capacity_qps=capacity)
        group = regions.setdefault(region, dict(voters=ZERO, witnesses=ZERO, capacity_qps=ZERO))
        for key in group:
            group[key] += zones[az][key]

    votes = sum((g["voters"] + g["witnesses"] for g in regions.values()), ZERO)
    capacity = sum((g["capacity_qps"] for g in regions.values()), ZERO)
    if consensus and not voting_regions or not consensus and votes:
        raise ValueError("共识模式需要普通投票节点，无状态模式禁止投票节点和见证")
    if not capacity:
        raise ValueError("业务总容量必须为正")
    independent = any(g["witnesses"] and name not in voting_regions for name, g in regions.items())
    return zones, regions, votes, capacity, len(voting_regions) == 2 and not independent


def costs(data):
    fields(data, "az_rate region_rate active_active active_passive")
    az_rate = number(data["az_rate"], "az_rate")
    region_rate = number(data["region_rate"], "region_rate")
    result = dict(az_rate=fixed(az_rate), region_rate=fixed(region_rate))
    annual_delta = ZERO
    for plan in PLANS:
        row = data[plan]
        fields(row, "replication_gb api_gb")
        replication = number(row["replication_gb"], "replication_gb")
        api = number(row["api_gb"], "api_gb")
        az_fee, region_fee = replication * az_rate, api * region_rate
        monthly = az_fee + region_fee
        annual = two_places(monthly * D("12"))
        annual_delta += annual if plan == "active_active" else -annual
        result[plan] = dict(replication_gb=fixed(replication), api_gb=fixed(api),
                            az_monthly=fixed(az_fee), region_monthly=fixed(region_fee),
                            monthly=fixed(monthly), annual=format(annual, "f"))
    result["annual_delta"] = rounded(annual_delta)
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "mode zones peak_qps traffic", "surge_pct cap_pct")
    mode = data["mode"]
    if mode not in ("consensus", "stateless"):
        raise ValueError("mode 仅限 consensus 或 stateless")
    peak = number(data["peak_qps"], "peak_qps")
    surge = number(data.get("surge_pct", 0), "surge_pct")
    cap = number(data.get("cap_pct", 80), "cap_pct")
    if not peak or not ZERO < cap <= HUNDRED:
        raise ValueError("峰值必须为正，利用率上限须大于 0 且不超过 100")
    demand = peak * (HUNDRED + surge) / HUNDRED
    zones, regions, votes, capacity, missing = topology(data["zones"], mode == "consensus")
    quorum = votes // D("2") + ONE if votes else None
    alerts, outages = [], []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if votes and votes % D("2") == ZERO:
        alert("WARNING", "EVEN_VOTES", "总票数为偶数，请复核对半分区风险。")
    if missing:
        alert("WARNING", "NO_INDEPENDENT_WITNESS", "普通投票节点分布在两个地域，缺少第三地域见证。")

    for scope, groups in (("az", zones), ("region", regions)):
        for name, group in groups.items():
            remaining = votes - group["voters"] - group["witnesses"]
            healthy = capacity - group["capacity_qps"]
            usable = healthy * cap / HUNDRED
            margin = usable - demand
            ok = remaining >= quorum if quorum is not None else None
            label = f"{SCOPES[scope]} {name} 失效"
            if ok is False:
                alert("CRITICAL", "QUORUM_LOST", f"{label}后余 {fixed(remaining)} 票，低于多数派。")
            if margin < ZERO:
                alert("CRITICAL", "OVERLOAD", f"{label}后缺口 {fixed(-margin)} QPS。")
            outages.append(dict(scope=scope, id=name, remaining_votes=fixed(remaining),
                                quorum_ok=ok, healthy_qps=fixed(healthy), usable_qps=fixed(usable),
                                utilization_pct=rounded(demand * HUNDRED / healthy) if healthy else None,
                                margin_qps=fixed(margin)))
    return dict(policy=POLICY, disclaimer=NOTICE, mode=mode, peak_qps=fixed(peak),
                surge_pct=fixed(surge), cap_pct=fixed(cap), demand_qps=fixed(demand),
                total_votes=fixed(votes), quorum=fixed(quorum) if quorum else None,
                zones=[dict(az=az, region=z["region"], voters=fixed(z["voters"]),
                            witnesses=fixed(z["witnesses"]), capacity_qps=fixed(z["capacity_qps"]))
                       for az, z in zones.items()],
                outages=outages, costs=costs(data["traffic"]), alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数均为{r['policy']}。峰值 {r['peak_qps']} QPS，切换增幅 {r['surge_pct']}%，"
             f"接管需求 {r['demand_qps']} QPS，利用率上限 {r['cap_pct']}%。",
             "", "## 仲裁与风险", "",
             f"模式 {r['mode']}，总票数 {r['total_votes']}，多数派 {r['quorum'] or '不适用'}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "|地域|可用区|普通票|见证票|容量 QPS|", "|---|---|---:|---:|---:|"]
    for z in r["zones"]:
        lines.append("|{region}|{az}|{voters}|{witnesses}|{capacity_qps}|".format(**z))
    lines += ["", "## 单域故障推演（QPS）", "",
              "|故障域|余票|多数派|健康容量|上限内容量|利用率|余量|", "|---|---:|---|---:|---:|---:|---:|"]
    for o in r["outages"]:
        status = {None: "不适用", True: "满足", False: "丢失"}[o["quorum_ok"]]
        util = o["utilization_pct"]
        lines.append(f"|{SCOPES[o['scope']]} {o['id']}|{o['remaining_votes']}|{status}|"
                     f"{o['healthy_qps']}|{o['usable_qps']}|{util+'%' if util else '无容量'}|{o['margin_qps']}|")
    c = r["costs"]
    lines += ["", "## 出站费用（元）", "",
              f"跨区复制 {c['az_rate']} 元/GB，跨地域 API {c['region_rate']} 元/GB。", "",
              "|方案|复制 GB/月|API GB/月|复制月费|API 月费|月合计|年合计|", "|---|---:|---:|---:|---:|---:|---:|"]
    for plan, label in PLANS.items():
        lines.append(f"|{label}|" + "{replication_gb}|{api_gb}|{az_monthly}|{region_monthly}|{monthly}|{annual}|".format(**c[plan]))
    return "\n".join(lines + ["", f"年度差额（多活减主备）为 {c['annual_delta']} 元。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def build_demo_data():
    return dict(mode="consensus", peak_qps=8000, surge_pct=20,
                zones=[dict(az="A1", region="R1", voters=2, capacity_qps=7000),
                       dict(az="A2", region="R1", voters=1, capacity_qps=6000),
                       dict(az="B1", region="R2", voters=1, capacity_qps=6000)],
                traffic=dict(az_rate="0.02", region_rate="0.35",
                             active_active=dict(replication_gb=30000, api_gb=8000),
                             active_passive=dict(replication_gb=20000, api_gb=500)))


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            # 保留数字原文，让 number() 在 Decimal 转换前统一校验数字和字符串。
            data = json.loads(raw.decode("utf-8-sig"), parse_float=str, parse_int=str,
                              parse_constant=D, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
