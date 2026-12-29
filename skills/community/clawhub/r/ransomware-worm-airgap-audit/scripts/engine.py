#!/usr/bin/env python3
"""防勒索备份与洁净室恢复预算审计。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "防勒索不可变备份（WORM Object-Lock）、气隙隔离与洁净室全量恢复时长预算审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核算申报数据，未验证实际配置与演练证据，不构成最终审计结论。"
DEFAULTS = {"dwell_days": "30", "max_copy_days": "7", "max_drill_days": "90"}
CONTROLS = {
    "identity_isolated": ("SHARED_IDENTITY", "生产域管理员身份未隔离"),
    "account_isolated": ("SHARED_ACCOUNT", "备份账户或根凭据未独立"),
    "independent_mfa": ("MFA_BOUNDARY", "缺少独立多因素认证边界"),
}
DEMO = {
    "lock_mode": "GOVERNANCE", "retention_days": 35,
    "identity_isolated": True, "account_isolated": False, "independent_mfa": True,
    "copy_age_days": 3, "drill_age_days": 100,
    "policy": {"dwell_days": 45}, "effective_restore_gbps": 10,
    "tiers": [
        {"id": "P0", "tb": 9, "scan_hours": "0.5", "boot_hours": "0.5", "rto_hours": 3},
        {"id": "P1", "tb": 81, "scan_hours": 2, "boot_hours": 1, "rto_hours": 18},
    ],
}


def raw_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError("须使用普通十进制数，整数最多24位，小数最多12位")
    return D(token)


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 字段重复")
        obj[key] = value
    return obj


def loads(source):
    return json.loads(source, parse_int=raw_number, parse_float=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, D, str)):
        raise ValueError(f"{key} 必须为数值")
    n = value if isinstance(value, D) else raw_number(str(value))
    if (not n.is_finite() or n.as_tuple().exponent < -12 or n.adjusted() >= 24
            or n < 0 or (positive and not n)):
        raise ValueError(f"{key} 数值超界或精度不符")
    return n or D(0)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def fmt(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def duration(n):
    return fmt(n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP))


def recovery(rows, speed, alerts):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("tiers 需含 1 至 1000 层")
    seen = set()
    results = []
    total = overhead = previous = D(0)
    # Cross multiplication keeps the deadline check exact even for recurring quotients.
    divisor = speed * D(3600)
    for row in rows:
        fields(row, ("id", "tb", "scan_hours", "boot_hours", "rto_hours"))
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("层级 ID 格式错误")
        if key in seen:
            raise ValueError("层级 ID 重复")
        seen.add(key)
        tb = number(row["tb"], "tb", True)
        scan = number(row["scan_hours"], "scan_hours")
        boot = number(row["boot_hours"], "boot_hours")
        rto = number(row["rto_hours"], "rto_hours", True)
        if rto < previous:
            raise ValueError("优先级顺序下 RTO 须非递减")
        previous = rto
        total += tb
        overhead += scan + boot
        bits = total * D(8000)
        elapsed = bits + overhead * divisor
        deadline = rto * divisor
        if bits > deadline:
            alerts.append(dict(level="CRITICAL", code="PHYSICAL_RTO",
                               message=f"{key} 累计纯传输已超过 RTO"))
        elif elapsed > deadline:
            alerts.append(dict(level="CRITICAL", code="TOTAL_RTO",
                               message=f"{key} 计入扫描与启动后累计超时"))
        results.append(dict(id=key, tb=fmt(tb), scan_hours=fmt(scan), boot_hours=fmt(boot),
                            rto_hours=fmt(rto), transfer_hours=duration(tb * D(8000) / divisor),
                            completion_hours=duration(elapsed / divisor), meets_rto=elapsed <= deadline))
    return dict(tiers=results, total_tb=fmt(total), physical_seconds=duration(bits / speed),
                physical_hours=duration(bits / divisor), overhead_hours=fmt(overhead),
                total_hours=duration(elapsed / divisor))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("lock_mode", "retention_days", *CONTROLS, "copy_age_days",
                  "drill_age_days", "effective_restore_gbps", "tiers"), ("policy",))
    config = data.get("policy", {})
    fields(config, (), DEFAULTS)
    policy = {k: number(config.get(k, v), k, True) for k, v in DEFAULTS.items()}
    mode = data["lock_mode"]
    if mode not in ("COMPLIANCE", "GOVERNANCE", "NONE"):
        raise ValueError("lock_mode 无效")
    days = number(data["retention_days"], "retention_days")
    speed = number(data["effective_restore_gbps"], "effective_restore_gbps", True)
    alerts = []
    if mode == "GOVERNANCE":
        alerts.append(dict(level="CRITICAL", code="GOVERNANCE_BYPASS",
                           message="治理模式存在特权管理员绕过风险，要求合规模式"))
    elif mode == "NONE":
        alerts.append(dict(level="CRITICAL", code="NO_LOCK", message="未启用不可变锁"))
        if days:
            alerts.append(dict(level="CRITICAL", code="LOCK_CONFLICT", message="未启用锁却申报正保留期"))
    if days < policy["dwell_days"]:
        alerts.append(dict(level="CRITICAL", code="SHORT_LOCK", message="锁定期短于驻留期下限"))
    for key, (code, message) in CONTROLS.items():
        if type(data[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
        if not data[key]:
            alerts.append(dict(level="CRITICAL", code=code, message=message))

    score = D(0)
    ages = {}
    for kind, label in (("copy", "离线气隙副本"), ("drill", "洁净室全量演练")):
        key = kind + "_age_days"
        age = data[key]
        ages[key] = None
        if age is None:
            alerts.append(dict(level="CRITICAL" if kind == "copy" else "WARN",
                               code="NO_" + kind.upper(), message=f"缺少{label}记录"))
            continue
        age = number(age, key)
        ages[key] = fmt(age)
        if age > policy[f"max_{kind}_days"]:
            alerts.append(dict(level="WARN", code="STALE_" + kind.upper(), message=f"{label}超期"))
        else:
            score += D(50)
    plan = recovery(data["tiers"], speed, alerts)
    critical = any(a["level"] == "CRITICAL" for a in alerts)
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG,
                policy={k: fmt(v) for k, v in policy.items()}, lock_mode=mode,
                retention_days=fmt(days), **{k: data[k] for k in CONTROLS}, **ages,
                readiness_score=fmt(score), effective_restore_gbps=fmt(speed), **plan,
                status="CRITICAL" if critical else "WARN" if alerts else "OK", alerts=alerts)


def render_markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"**{r['status']}** · 新鲜度得分 {r['readiness_score']}/100",
             "", f"## 不可变性与就绪度（{TAG}）", "",
             f"- {r['lock_mode']} 锁定 {r['retention_days']} 天，驻留期下限 {p['dwell_days']} 天"]
    for key, label in zip(CONTROLS, ("身份隔离", "账户隔离", "独立 MFA")):
        lines.append(f"- {label} {'是' if r[key] else '否'}")
    for kind, label in (("copy", "气隙副本"), ("drill", "全量演练")):
        age = r[kind + "_age_days"]
        lines.append(f"- {label}距今 {age or '无记录'} 天，上限 {p['max_' + kind + '_days']} 天")
    lines += ["", "## 串行恢复预算（小时）", "",
              f"全量 {r['total_tb']} TB，有效吞吐 {r['effective_restore_gbps']} Gbps，"
              f"传输 {r['physical_seconds']} 秒（{r['physical_hours']} 小时），"
              f"附加 {r['overhead_hours']} 小时，共 {r['total_hours']} 小时。", "",
              "|优先层|TB|传输|扫描|启动|累计完成|RTO|达标|", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for t in r["tiers"]:
        lines.append(f"|`{t['id']}`|{t['tb']}|{t['transfer_hours']}|{t['scan_hours']}|"
                     f"{t['boot_hours']}|{t['completion_hours']}|{t['rto_hours']}|"
                     f"{'是' if t['meets_rto'] else '否'}|")
    lines += ["", "## 风险提示", ""]
    for alert in r["alerts"]:
        message = alert["message"]
        if alert["code"] in ("PHYSICAL_RTO", "TOTAL_RTO"):
            # RTO messages start with a validated ID, which cannot contain spaces or backticks.
            tier_id, detail = message.split(" ", 1)
            message = f"`{tier_id}` {detail}"
        lines.append(f"- **{alert['level']}** {alert['code']} {message}")
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "命令行参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true")
    src.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = DEMO if args.demo else loads(Path(args.input).read_text(encoding="utf-8"))
        report = calculate(data)
    except (OSError, UnicodeError):
        print("输入错误，无法读取 UTF-8 文件", file=sys.stderr)
        return 1
    except (ValueError, DecimalException, RecursionError) as exc:
        print(f"输入错误，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
