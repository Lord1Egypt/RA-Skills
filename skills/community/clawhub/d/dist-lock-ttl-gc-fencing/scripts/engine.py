#!/usr/bin/env python3
"""分布式锁租约、续租与下游写入保护的离线审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分布式锁（Redis/etcd/ZK）租约 TTL、GC 停顿安全裕度与 Fencing Token 脑裂审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM（安全系数严格大于 1，续租间隔至多 TTL 的 1/3，续租次数须有界，含风险分级）"
NOTICE = "本辅助工具仅核对申报配置，不能证明互斥或替代故障演练与最终审计。"
BUDGET = ("critical_section_p99_ms", "max_gc_pause_ms", "max_network_rtt_ms",
          "clock_drift_margin_ms")
CHOICES = {
    "backend": ("redis", "etcd", "zk"),
    "topology": ("single", "async_single_master", "consensus"),
    "release": ("compare_and_delete", "del"),
    "workload": ("financial", "inventory", "other"),
}
FLAGS = ("auto_renew", "non_idempotent", "monotonic_token", "storage_validates_token")
REQUIRED = {"id", "lock_ttl_ms", "renew_interval_ms", "max_renewals",
            *BUDGET, *CHOICES, *FLAGS}


def number(value, key, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数字格式无效")
    n = D(value)
    if (not n.is_finite() or n.as_tuple().exponent < -6
            or not D(0) <= n <= D("1000000000000000") or (positive and not n)):
        raise ValueError(f"{key} 超出允许范围或精度")
    return n if n else D(0)


def validate(row, seen):
    if not isinstance(row, dict) or row.keys() != REQUIRED:
        raise ValueError("锁记录字段缺失或多余")
    name = row["id"]
    if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", name)
            or name.lower() in {"nan", "inf", "infinity"}
            or re.search(r"1[3-9][0-9]{9}", name.replace("-", "").replace("_", ""))):
        raise ValueError("id 必须为脱敏短标识")
    if name in seen:
        raise ValueError("id 重复")
    seen.add(name)
    for key, choices in CHOICES.items():
        if row[key] not in choices:
            raise ValueError(f"{key} 枚举值无效")
    for key in FLAGS:
        if type(row[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
    item = row.copy()
    for key in (*BUDGET, "lock_ttl_ms"):
        item[key] = number(row[key], key, positive=key == "lock_ttl_ms")
    if row["auto_renew"]:
        item["renew_interval_ms"] = number(row["renew_interval_ms"], "renew_interval_ms",
                                           positive=True)
        if row["max_renewals"] is not None:
            cap = number(row["max_renewals"], "max_renewals", positive=True)
            if cap != cap.to_integral_value():
                raise ValueError("max_renewals 须为正整数或 null")
            item["max_renewals"] = cap
    elif row["renew_interval_ms"] is not None or row["max_renewals"] is not None:
        raise ValueError("关闭续租时，间隔与次数须同时为 null")
    return item


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def audit(item):
    ttl = item["lock_ttl_ms"]
    budget = sum((item[k] for k in BUDGET), D(0))
    margin = ttl - budget
    alerts = []

    def flag(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if margin <= D(0):
        flag("CRITICAL", "TTL_EXHAUSTED", "停顿后旧持有者可能与新持有者并发写入。请增加 TTL 或缩短临界区。")
    if item["auto_renew"]:
        interval = item["renew_interval_ms"]
        if interval * D(3) > ttl:
            level = "CRITICAL" if interval >= ttl else "WARNING"
            flag(level, "LATE_RENEWAL", "请将续租间隔缩短到 TTL 的三分之一以内（含）。")
        if item["max_renewals"] is None:
            flag("WARNING", "UNBOUNDED_RENEWAL", "请限制续租次数，避免僵死任务持续占锁。")
    if item["release"] == "del":
        flag("CRITICAL", "UNSAFE_RELEASE", "无条件 DEL 可能误删新锁。请原子比较持有者令牌并删除。")
    if item["non_idempotent"] and not (item["monotonic_token"] and item["storage_validates_token"]):
        level = "WARNING" if item["workload"] == "other" else "CRITICAL"
        flag(level, "MISSING_FENCING", "非幂等写须使用单调递增令牌，下游应在写入时原子拒绝旧令牌。")
    if item["topology"] == "async_single_master":
        flag("CRITICAL", "ASYNC_FAILOVER", "异步副本晋升可能丢失已确认的锁。请复核故障切换与写入隔离。")
    return dict(config=item, budget_ms=budget, margin_ms=margin,
                safety_factor=(ttl / budget).quantize(D("0.000001")) if budget else None,
                alerts=alerts)


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"locks"}:
        raise ValueError("顶层仅允许 locks")
    if not isinstance(data["locks"], list) or not data["locks"]:
        raise ValueError("locks 必须为非空数组")
    seen = set()
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        results = []
        for index, row in enumerate(data["locks"]):
            try:
                results.append(audit(validate(row, seen)))
            except ValueError as exc:
                raise ValueError(f"locks[{index}] {exc}") from exc
        levels = {a["level"] for r in results for a in r["alerts"]}
        status = "CRITICAL" if "CRITICAL" in levels else "WARNING" if levels else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status, results=results)


def build_demo_data():
    normal = dict(id="leader", backend="etcd", topology="consensus", lock_ttl_ms=3000,
                  critical_section_p99_ms=800, max_gc_pause_ms=400, max_network_rtt_ms=90,
                  clock_drift_margin_ms=10, auto_renew=True, renew_interval_ms=1000,
                  max_renewals=5, release="compare_and_delete", workload="financial",
                  non_idempotent=True, monotonic_token=True, storage_validates_token=True)
    risky = dict(normal, id="stock", backend="redis", topology="async_single_master",
                 lock_ttl_ms=1300, renew_interval_ms=500, max_renewals=None,
                 release="del", workload="inventory", storage_validates_token=False)
    return {"locks": [normal, risky]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"总体等级 **{report['status']}**", "", POLICY, "", NOTICE, "",
             "## 租约裕度（毫秒）", "", "预算为临界区 P99、最长 GC 停顿、最大 RTT 与时钟漂移之和。"
             "安全系数仅供展示，按未舍入裕度判定。", "",
             "|锁|后端|TTL|预算|裕度|安全系数|续租间隔|次数上限|", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for result in report["results"]:
        c = result["config"]
        factor = result["safety_factor"]
        interval = fixed(c["renew_interval_ms"]) if c["auto_renew"] else "关闭"
        cap = fixed(c["max_renewals"]) if c["max_renewals"] else ("无限" if c["auto_renew"] else "—")
        lines.append(f"|`{c['id']}`|{c['backend']}|{fixed(c['lock_ttl_ms'])}|{fixed(result['budget_ms'])}|"
                     f"{fixed(result['margin_ms'])}|{fixed(factor) if factor is not None else '无预算'}|"
                     f"{interval}|{cap}|")
    lines.extend(["", "## 逐锁风险", ""])
    for result in report["results"]:
        name = f"`{result['config']['id']}`"
        if not result["alerts"]:
            lines.append(f"- {name} 未触发规则。")
        for a in result["alerts"]:
            lines.append(f"- {name} **{a['level']}** {a['code']}　{a['message']}")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token.lower():
        raise ValueError("请使用普通十进制记法")
    return number(token, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_number,
            parse_int=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 无法读取或解析 UTF-8 JSON", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
