#!/usr/bin/env python3
"""多云资源利用率与承诺消费静态测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企多云/GPU 算力资源闲置识别、规格降配（Right-Sizing）与包年包月预留实例省钱测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论。变更前请核验业务峰值、备份保留要求与合同报价。"
DEFAULTS = dict(idle_pct="5", down_pct="30", saturation_pct="80", stale_days="90")
ZERO = D("0")
YEAR = D("12")
FIXED = re.compile(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不匹配，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key, places=2, limit=D("999999999999999")):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    raw = str(value)
    if not FIXED.fullmatch(raw):
        raise ValueError(f"{key} 数值格式无效")
    n = D(raw)
    if not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 必须在 0 至 {limit:f}，最多 {places} 位小数")
    return n if n else ZERO


def pct(value, key):
    return number(value, key, 6, D("100"))


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def thresholds(config):
    fields(config, "", " ".join(DEFAULTS))
    p = {k: number(v, k, 0) if k == "stale_days" else pct(v, k)
         for k, v in (DEFAULTS | config).items()}
    if not ZERO < p["idle_pct"] < p["down_pct"] < p["saturation_pct"] or not p["stale_days"]:
        raise ValueError("须满足 0 < idle_pct < down_pct < saturation_pct，stale_days 须为正")
    return p


def classify(row, p):
    cpu, mem, net = (pct(row[k], k) for k in ("cpu_p95", "mem_p95", "net_p95"))
    gpu = pct(row["gpu_p95"], "gpu_p95") if "gpu_p95" in row else ZERO
    if max(cpu, mem, gpu) > p["saturation_pct"]:
        return "SATURATED"
    if max(cpu, gpu, net) < p["idle_pct"]:
        return "IDLE"
    if max(cpu, mem, gpu, net) < p["down_pct"]:
        return "OVERPROVISIONED"
    return "RIGHT_SIZED"


def commitment(plan, baseline):
    fields(plan, "term_months upfront monthly")
    term = number(plan["term_months"], "term_months", 0)
    if not term:
        raise ValueError("term_months 须为正整数")
    upfront = number(plan["upfront"], "upfront")
    monthly = number(plan["monthly"], "monthly")
    delta = baseline - monthly
    net = delta * term - upfront
    # 精确整除和余数，避免先舍入比率导致错误的回本月份。
    month = None
    if delta > ZERO:
        whole, remainder = divmod(upfront, delta)
        month = format(whole + D("1") if remainder else whole, "f")
    return dict(term_months=format(term, "f"), upfront=money(upfront), monthly=money(monthly),
                monthly_difference=money(delta), term_savings=money(net),
                breakeven_months=month, profitable=net > ZERO)


def asset_status(row, p):
    kind = row.get("kind") if isinstance(row, dict) else None
    base = "cloud id monthly kind "
    if kind == "snapshot":
        fields(row, base + "age_days")
        age = number(row["age_days"], "age_days", 0)
        return "STALE_SNAPSHOT" if age > p["stale_days"] else "OK"
    if kind not in ("disk", "eip"):
        raise ValueError("kind 限 disk/eip/snapshot")
    key = "attached" if kind == "disk" else "associated"
    fields(row, base + key)
    if type(row[key]) is not bool:
        raise ValueError(f"{key} 须为布尔值")
    if row[key]:
        return "OK"
    return "ORPHAN_DISK" if kind == "disk" else "UNASSOCIATED_EIP"


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return evaluate(data)


def evaluate(data):
    fields(data, "", "instances assets thresholds")
    p = thresholds(data.get("thresholds", {}))
    seen, rows = set(), []
    spend = idle = cleanup = down = ZERO
    for group in ("instances", "assets"):
        items = data.get(group, [])
        if not isinstance(items, list) or len(items) > 10000:
            raise ValueError(f"{group} 须为最多 10000 项的数组")
        for row in items:
            if group == "instances":
                fields(row, "cloud id monthly cpu_p95 mem_p95 net_p95",
                       "gpu_p95 target_monthly commitment")
                kind = "instance"
                status = classify(row, p)
            else:
                status = asset_status(row, p)
                kind = row["kind"]
            for k in ("cloud", "id"):
                if not isinstance(row[k], str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", row[k]):
                    raise ValueError(f"{k} 须为字母开头的脱敏标识")
            if row["id"] in seen:
                raise ValueError("资源 id 重复")
            seen.add(row["id"])
            cost = number(row["monthly"], "monthly")
            spend += cost
            saving = plan = None
            level = "INFO" if status in ("RIGHT_SIZED", "OK") else "WARNING"
            if status == "IDLE":
                idle += cost
                level = "CRITICAL"
            elif kind != "instance" and status != "OK":
                cleanup += cost
            if "target_monthly" in row:
                target = number(row["target_monthly"], "target_monthly")
                if target >= cost:
                    raise ValueError("降配报价 target_monthly 须低于 monthly")
                if status == "OVERPROVISIONED":
                    saving = cost - target
                    down += saving
            if "commitment" in row:
                plan = commitment(row["commitment"], cost)
                if not plan["profitable"] and level == "INFO":
                    level = "WARNING"
            rows.append(dict(cloud=row["cloud"], id=row["id"], kind=kind, monthly=money(cost),
                             status=status, level=level, commitment=plan,
                             monthly_savings=money(saving) if saving is not None else None,
                             annual_savings=money(saving * YEAR) if saving is not None else None))
    if not rows:
        raise ValueError("至少提供一项资源")
    totals = dict(monthly_spend=money(spend), idle_monthly=money(idle),
                  cleanup_monthly=money(cleanup), monthly_savings=money(down),
                  annual_savings=money(down * YEAR))
    return dict(policy=POLICY, disclaimer=NOTICE, thresholds={k: format(v, "f") for k, v in p.items()},
                resources=rows, totals=totals)


def demo():
    return dict(instances=[
        dict(cloud="A", id="gpu-a", monthly=3600, cpu_p95=2, mem_p95=18, net_p95=1, gpu_p95=0),
        dict(cloud="B", id="vm-b", monthly="480.50", cpu_p95=15, mem_p95=25, net_p95=8,
             target_monthly=300),
        dict(cloud="A", id="vm-c", monthly=800, cpu_p95=55, mem_p95=62, net_p95=9,
             commitment=dict(term_months=12, monthly=500, upfront=1200)),
        dict(cloud="B", id="gpu-d", monthly=4200, cpu_p95=45, mem_p95=58, net_p95=12, gpu_p95=94)],
        assets=[dict(cloud="A", id="disk-a", kind="disk", monthly=88, attached=False),
                dict(cloud="B", id="ip-b", kind="eip", monthly=25, associated=False),
                dict(cloud="B", id="snap-b", kind="snapshot", monthly=36, age_days=120)])


def markdown(r):
    t, p = r["totals"], r["thresholds"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"阈值（{POLICY}）为闲置 {p['idle_pct']}%，降配 {p['down_pct']}%，"
             f"饱和 {p['saturation_pct']}%，快照 {p['stale_days']} 天。", "",
             "## 费用概览（元）", "",
             f"月支出 {t['monthly_spend']}，其中闲置实例 {t['idle_monthly']}，待清理资产 {t['cleanup_monthly']}。",
             f"按已报价的降配候选估算，每月节省 {t['monthly_savings']}，每年节省 {t['annual_savings']}。", "",
             "## 资源明细", "", "|云|资源|类型|月费|状态|级别|降配月省|降配年省|",
             "|---|---|---|---:|---|---|---:|---:|"]
    plans = []
    for item in r["resources"]:
        lines.append("|" + "|".join(item[k] or "—" for k in
                     "cloud id kind monthly status level monthly_savings annual_savings".split()) + "|")
        c = item["commitment"]
        if c:
            month = c["breakeven_months"]
            when = "无正月差额" if month is None else f"回本需 {month} 个月"
            result = "有净节省" if c["profitable"] else "无净节省"
            plans.append(f"- {item['id']} 承诺 {c['term_months']} 个月，预付 {c['upfront']}，"
                         f"月费 {c['monthly']}，月差额 {c['monthly_difference']}，{when}，"
                         f"期内净节省 {c['term_savings']}（{result}）。")
    return "\n".join(lines + ["", "## 预留方案（按原规格独立比较，不与降配叠加）", ""] +
                     (plans or ["未提供方案。"]))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    if not FIXED.fullmatch(token):
        raise ValueError("请使用有限定点十进制数")
    return D(token)


def read_input(path):
    raw = sys.stdin.buffer.read() if path == Path("-") else path.read_bytes()
    return json.loads(raw.decode("utf-8-sig"), parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_input(args.input)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件读取失败、编码错误或数据超限", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(i["level"] == "CRITICAL" for i in report["resources"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
