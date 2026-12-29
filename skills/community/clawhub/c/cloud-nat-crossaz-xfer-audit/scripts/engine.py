#!/usr/bin/env python3
"""单区域、单月云网络费用审计。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "云端 NAT 网关、VPC 对等与跨可用区（Cross-AZ）隐形流量费审计与架构省钱测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论。请核实双端计费、端点可达性及容灾约束。"
ZERO = D("0")
PLANS = {"endpoint": "VPC 端点", "local": "区内路由", "private": "私有服务端点"}
RATES = "nat_hour nat_gb az_gb public_gb"
LIMITS = {"storage_gb": "1000", "chatter_gb": "500"}


class MobilityConflict(ValueError):
    """各字段合法，但路径不支持声明的改造。"""


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) and value.is_finite() else str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:[.][0-9]{1,9})?", token):
        raise ValueError(f"{key} 仅允许普通十进制，整数至多18位，小数至多9位")
    n = D(token)
    if n < ZERO:
        raise ValueError(f"{key} 不可为负")
    return n or ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿][A-Za-z0-9_.一-鿿-]{0,63}", value):
        raise ValueError("标识符无效")
    return value


def rows(items, required, optional=""):
    if not isinstance(items, list) or len(items) > 100000:
        raise ValueError("须为不超过十万条的数组")
    seen = set()
    for item in items:
        fields(item, "id " + required, optional)
        key = identifier(item["id"])
        if key in seen:
            raise ValueError(f"重复 ID {key}")
        seen.add(key)
        yield key, item


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(abs(rounded) if not rounded else rounded, "f")


def benefits(gross, recurring, setup):
    result = dict(gross=money(gross), recurring=money(recurring), setup=money(setup))
    for period, months in (("month", D("1")), ("year", D("12"))):
        cost = recurring * months + setup
        net = gross * months - cost
        result[period + "_net"] = money(net)
        result[period + "_roi_pct"] = money(net * D("100") / cost) if cost else None
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "rates gateways flows", "thresholds plans")
    fields(data["rates"], RATES)
    rates = {k: number(data["rates"][k], k) for k in RATES.split()}
    limits = data.get("thresholds", {})
    fields(limits, "", " ".join(LIMITS))
    limits = {k: number(limits.get(k, v), k) for k, v in LIMITS.items()}
    if not all(limits.values()):
        raise ValueError("阈值须为正")
    plans = data.get("plans", {})
    fields(plans, "", " ".join(PLANS))
    gateways = {}
    hourly = ZERO
    for key, g in rows(data["gateways"], "hours"):
        hours = number(g["hours"], "hours")
        if not ZERO < hours <= D("744"):
            raise ValueError("网关月小时须在 (0,744]")
        charge = hours * rates["nat_hour"]
        hourly += charge
        gateways[key] = dict(hours=plain(hours), fee=money(charge))

    alerts, details = [], []
    pairs = {}
    gross = dict.fromkeys(PLANS, ZERO)
    volume = dict.fromkeys(PLANS, ZERO)
    storage = nat = public = cross = ZERO

    def alert(level, code, subject, gb, message):
        alerts.append(dict(level=level, code=code, subject=subject, gb=plain(gb), message=message))

    for key, f in rows(data["flows"], "src dst src_az dst_az route target gb movable", "gateway"):
        src, dst, a, b = (identifier(f[k]) for k in ("src", "dst", "src_az", "dst_az"))
        route, target = f["route"], f["target"]
        if route not in ("nat", "public", "peer", "lb", "direct", "endpoint"):
            raise ValueError("route 无效")
        if target not in ("storage", "registry", "api", "service", "other"):
            raise ValueError("target 无效")
        if route == "nat":
            if identifier(f.get("gateway")) not in gateways:
                raise ValueError("未知网关")
        elif "gateway" in f:
            raise ValueError("仅 NAT 可关联网关")
        gb = number(f["gb"], "gb")
        movable = f["movable"]
        if type(movable) is not bool:
            raise ValueError("movable 必须是布尔值")
        action = None
        if route == "nat" and target in ("storage", "registry", "api"):
            action = "endpoint"
        elif route == "public" and target == "service":
            action = "private"
        elif route in ("peer", "lb", "direct") and a != b:
            action = "local"
        if movable and not action:
            raise MobilityConflict(f"{key} 路径与可改造标记冲突")
        n = gb * rates["nat_gb"] if route == "nat" else ZERO
        p = gb * rates["public_gb"] if route == "public" else ZERO
        x = gb * rates["az_gb"] * D("2") if a != b else ZERO
        nat += n
        public += p
        cross += x
        if movable:
            volume[action] += gb
            # 端点替代只抵扣对应处理费，跨区费保守保留。
            gross[action] += {"endpoint": n, "private": p, "local": x}[action]
            if action == "endpoint" and target == "storage":
                storage += gb
            if action == "local" and x:
                pair = " ↔ ".join(sorted((src, dst)))
                pairs[pair] = pairs.get(pair, ZERO) + gb
        if route == "lb" and x:
            alert("WARNING", "LB_BOTH_SIDES", key, gb, "负载均衡跨区，核对收发两端费用")
        details.append(dict(id=key, src=src, dst=dst, src_az=a, dst_az=b, route=route,
                            target=target, gateway=f.get("gateway"), gb=plain(gb),
                            action=action if movable else None, nat=money(n), public=money(p),
                            cross_az=money(x), total=money(n + p + x)))
    if not details and not gateways:
        raise ValueError("至少提供一条流量或一个网关")
    if storage >= limits["storage_gb"] and rates["nat_gb"]:
        alert("CRITICAL", "NAT_STORAGE", "storage", storage, "可改道的对象存储 NAT 流量达到红线")
    for pair, gb in pairs.items():
        if gb >= limits["chatter_gb"]:
            alert("WARNING", "AZ_CHATTER", pair, gb, "检查服务拓扑感知与区内优先路由")

    savings = {}
    recurring = setup = ZERO
    for name in PLANS:
        spec = plans.get(name, {})
        fields(spec, "", "monthly per_gb setup")
        fixed, unit, once = (number(spec.get(k, 0), k) for k in ("monthly", "per_gb", "setup"))
        cost = fixed + unit * volume[name]
        recurring += cost
        setup += once
        savings[name] = dict(gb=plain(volume[name]), **benefits(gross[name], cost, once))
    avoided = sum(gross.values(), ZERO)
    baseline = hourly + nat + public + cross
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                thresholds={k: plain(v) for k, v in limits.items()}, gateways=gateways,
                flows=details, alerts=alerts, plans=savings, combined=benefits(avoided, recurring, setup),
                monthly=dict(hourly=money(hourly), nat=money(nat), public=money(public),
                             cross_az=money(cross), baseline=money(baseline),
                             proposed=money(baseline - avoided + recurring)))


def demo():
    def flow(key, dst, route, target, gb, zone, movable=True):
        row = dict(id=key, src="应用", dst=dst, src_az="A", dst_az=zone,
                   route=route, target=target, gb=gb, movable=movable)
        if route == "nat":
            row["gateway"] = "G"
        return row
    return dict(rates=dict(nat_hour="0.3", nat_gb="0.32", az_gb="0.07", public_gb="0.5"),
                gateways=[dict(id="G", hours=720)],
                flows=[flow("F1", "归档", "nat", "storage", 2000, "A"),
                       flow("F2", "消息集群", "peer", "service", 900, "B"),
                       flow("F3", "数据库", "lb", "service", 200, "B"),
                       flow("F4", "检索", "public", "service", 300, "A"),
                       flow("F5", "缓存", "direct", "service", 500, "A", False)],
                plans=dict(local=dict(setup=300), private=dict(monthly=30, per_gb="0.05")))


def markdown(r):
    m, t = r["monthly"], r["thresholds"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"阈值与方案均为{POLICY}。存储 {t['storage_gb']} GB，服务对 {t['chatter_gb']} GB。",
             "", "## 月度账单（元）", "",
             f"当前 **{m['baseline']}**，改造后经常性费用 **{m['proposed']}**。",
             f"NAT 小时费 {m['hourly']}，处理费 {m['nat']}，公网 {m['public']}，跨区 {m['cross_az']}。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['subject']}`（{a['gb']} GB）{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 流量明细", "", "|ID|路径|类型|GB|NAT|公网|跨区|建议|", "|---|---|---|---:|---:|---:|---:|---|"]
    for f in r["flows"]:
        lines.append(f"|`{f['id']}`|`{f['src']}`(`{f['src_az']}`) → `{f['dst']}`(`{f['dst_az']}`)|"
                     f"{f['route']}/{f['target']}|{f['gb']}|{f['nat']}|{f['public']}|{f['cross_az']}|"
                     f"{PLANS.get(f['action'], '保留')}|")
    lines += ["", "## 改造收益（元）", "", "首月和首年均计一次投入。无投入时 ROI 记为 —。", "",
              "|方案|月毛节省|月成本|一次投入|首月净节省|首月 ROI %|首年净节省|首年 ROI %|",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for k, s in {**r["plans"], "combined": r["combined"]}.items():
        lines.append(f"|{PLANS.get(k, '合计')}|{s['gross']}|{s['recurring']}|{s['setup']}|"
                     f"{s['month_net']}|{s['month_roi_pct'] or '—'}|{s['year_net']}|{s['year_roi_pct'] or '—'}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 重复字段")
    return obj


def load(raw):
    return json.loads(raw, parse_int=number, parse_float=number, parse_constant=number,
                      object_pairs_hook=unique)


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
        data = demo() if args.demo else load(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    except MobilityConflict as exc:
        print(f"[ERROR] 值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
