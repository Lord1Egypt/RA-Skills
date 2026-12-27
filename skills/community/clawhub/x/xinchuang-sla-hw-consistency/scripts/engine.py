#!/usr/bin/env python3
"""政企信创系统高可用 SLA 与单机/集群硬件配置一致性冲突审计器。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

SKILL_ID = "14_xinchuang_sla_hw_consistency"
TITLE = __doc__.rstrip("。")
YEAR = D("525600")
HA = D("99.95")
HUNDRED = D("100")
POLICY = "PENDING_POLICY_PARAM / 拟议：365天、99.95%高可用门槛、同型节点线性估算及补配方案均待确认。"


def build_demo_data():
    return {
        "sla": {
            "availability_pct": "99.99", "downtime_min": 52,
            "rto_min": 30, "rpo_min": 5, "failover_s": 10,
            "app_failover": True, "db_ha": True,
            "peak_tps": 500, "peak_qps": 800, "headroom_pct": 20,
            "load_limit_pct": 70, "burst_factor": 2, "burst_min": 60,
            "usable_tb": 1000, "public_cdn": True,
        },
        "bom": {
            "app_nodes": 1, "db_nodes": 1, "quorum": False,
            "downtime_min": 53, "rto_min": None, "rpo_min": 6, "failover_s": 12,
            "cores_per_node": 16, "ram_gb_per_node": 64,
            "cpu_demand": 18, "ram_gb_demand": 48,
            "tps_per_node": 500, "qps_per_node": 1000,
            "reserve_nodes": 0, "burst_min": 90,
            "disks": 6, "disk_tb": 4, "raid": "RAID5", "replicas": 1,
            "cpu_arch": "arm64", "os_arch": "arm64", "db_arch": "x86_64",
            "lan_only": True,
        },
    }


# Independent schema, with nullable DB switch target and nullable evidence.
SLA = {
    "availability_pct": "pct", "downtime_min": "num", "rto_min": "num",
    "rpo_min": "num", "failover_s": "optional", "app_failover": "bool",
    "db_ha": "bool", "peak_tps": "num", "peak_qps": "num",
    "headroom_pct": "num", "load_limit_pct": "pct", "burst_factor": "factor",
    "burst_min": "num", "usable_tb": "positive", "public_cdn": "bool",
}
BOM = {
    "app_nodes": "count", "db_nodes": "count", "quorum": "bool",
    "downtime_min": "optional", "rto_min": "optional", "rpo_min": "optional",
    "failover_s": "optional", "cores_per_node": "count", "ram_gb_per_node": "positive",
    "cpu_demand": "num", "ram_gb_demand": "num", "tps_per_node": "positive",
    "qps_per_node": "positive", "reserve_nodes": "zero_count", "burst_min": "optional",
    "disks": "count", "disk_tb": "positive", "raid": "raid", "replicas": "copies",
    "cpu_arch": "arch", "os_arch": "arch", "db_arch": "arch", "lan_only": "bool",
}
# minimum disks per array, disk increment
LAYOUT = {"NONE": (1, 1), "RAID1": (2, 2), "RAID5": (3, 1),
          "RAID6": (4, 1), "RAID10": (4, 2)}


def validate(obj, schema, path):
    if not isinstance(obj, dict):
        raise ValueError(f"{path} 必须是对象")
    missing = sorted(schema.keys() - obj.keys())
    if missing:
        raise ValueError(f"{path} 缺少字段 {', '.join(missing)}")
    if obj.keys() - schema.keys():
        raise ValueError(f"{path} 含未定义字段")
    result = {}
    for key, kind in schema.items():
        field = f"{path}.{key}"
        value = obj[key]
        if isinstance(kind, dict):
            value = validate(value, kind, field)
            valid = True
        elif kind == "bool":
            valid = type(value) is bool
        elif kind == "raid":
            valid = isinstance(value, str) and value in LAYOUT
        elif kind == "arch":
            valid = isinstance(value, str) and value in (
                "arm64", "x86_64", "loongarch64", "riscv64", "sw64", "mips64", "unknown")
        elif kind in ("count", "zero_count", "copies"):
            valid = type(value) is int and 0 <= value <= 10**9
            if kind == "count":
                valid = valid and value > 0
            if kind == "copies":
                valid = valid and value in (1, 3)
        elif kind == "optional" and value is None:
            valid = True
        else:
            if isinstance(value, D) and value.is_finite() and -8 <= value.as_tuple().exponent <= 11:
                value = format(value, "f")
            if not isinstance(value, (str, int)) or not re.fullmatch(
                    r"[0-9]{1,12}(?:\.[0-9]{1,8})?", str(value)):
                raise ValueError(f"{field} 需非负十进制数（整数最多12位，小数最多8位）")
            value = D(value)
            valid = not (kind == "pct" and not 0 < value <= HUNDRED
                         or kind == "positive" and value == 0
                         or kind == "factor" and value < 1)
        if not valid:
            raise ValueError(f"{field} 类型或取值越界，要求 {kind}")
        result[key] = value
    return result


def ceil(value):
    return int(value.to_integral_value(rounding=ROUND_CEILING))


def fmt(value):
    return format(D(value).quantize(D("0.0001"), rounding=ROUND_HALF_UP), "f")


def storage(s, b):
    raid, copies, disk = b["raid"], b["replicas"], b["disk_tb"]
    minimum, step = LAYOUT[raid]
    width, remainder = divmod(b["disks"], copies)
    if remainder or width < minimum or width % step:
        raise ValueError("bom.disks 无法按副本均分为合法 RAID 盘组，请核对最少盘数与奇偶性")
    parity = {"RAID5": 1, "RAID6": 2}.get(raid, 0)
    usable = disk * ((width - parity) // step)
    target_width = max(minimum, ceil(s["usable_tb"] / disk) * step + parity)
    return usable, max(0, target_width - width) * copies


def run_audit(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        validated = validate(data, {"sla": SLA, "bom": BOM}, "input")
        return audit(validated["sla"], validated["bom"])


def audit(s, b):
    checks = []

    def check(code, failed, detail, question, level="CRITICAL"):
        checks.append({"code": code, "severity": level if failed else "OK",
                       "detail": detail, "question": question if failed else ""})

    budget = YEAR * (HUNDRED - s["availability_pct"]) / HUNDRED
    limit = min(budget, s["downtime_min"])
    ha = limit <= YEAR * (HUNDRED - HA) / HUNDRED
    nodes = b["app_nodes"]
    app_min = 2 if ha or s["app_failover"] else 1
    db_required = ha or s["db_ha"] or s["failover_s"] is not None
    db_min = 2 if db_required else 1
    check("APP_HA", nodes < app_min, f"应用独立节点 {nodes} 台，至少需 {app_min} 台",
          "能否增配独立应用节点并明确故障切换和流量接管方式？")
    check("DB_HA", b["db_nodes"] < db_min,
          f"数据库节点 {b['db_nodes']} 台，至少需 {db_min} 台",
          "能否补足数据库节点、同步链路和配套授权？")
    missing_quorum = db_required and not b["quorum"]
    check("DB_QUORUM", missing_quorum,
          f"仲裁{'必需' if db_required else '未强制'}，清单{'已列' if b['quorum'] else '未列'}",
          "请确认独立见证或多数派仲裁方案及网络分区演练条件？")
    for key, label, unit in (
        ("downtime_min", "年停机", "分钟"), ("rto_min", "RTO", "分钟"),
        ("rpo_min", "RPO", "分钟"), ("failover_s", "数据库切换", "秒"),
        ("burst_min", "扩容耗时", "分钟"),
    ):
        target = limit if key == "downtime_min" else s[key]
        if target is None or (key == "burst_min" and s["burst_factor"] == 1):
            continue
        actual = b[key]
        evidence = "待核实" if actual is None else f"{actual:f}{unit}"
        check(key.upper(), actual is None or actual > target,
              f"{label}上限 {target:f}{unit}，方案值 {evidence}",
              f"能否提供{label}的计时口径、验收依据及达标方案？",
              "WARNING" if actual is None else "CRITICAL")

    usable, disks = storage(s, b)
    raw = b["disks"] * b["disk_tb"]
    check("STORAGE", usable < s["usable_tb"],
          f"{b['raid']} × {b['replicas']} 副本，裸容量 {raw:f} TB，可用 {usable:f} TB，需求 {s['usable_tb']:f} TB",
          "请确认本地与云端存储分界、补盘方式及持续费用承担方？")
    required = [app_min]
    for code, label, demand, capacity in (
        ("CPU", "CPU 核", b["cpu_demand"], b["cores_per_node"]),
        ("RAM", "内存 GB", b["ram_gb_demand"], b["ram_gb_per_node"]),
    ):
        total = D(capacity) * nodes
        ratio = demand * HUNDRED / total
        required.append(ceil(demand * HUNDRED / (D(capacity) * s["load_limit_pct"])))
        check(code, demand * HUNDRED > total * s["load_limit_pct"],
              f"{label} 需求 {demand:f} / 物理 {total:f}，负载 {fmt(ratio)}%，上限 {s['load_limit_pct']:f}%"
              + ("，物理超分" if demand > total else ""),
              f"能否补充{label}资源并提交常规负载测算？")
    for metric in ("tps", "qps"):
        per_node = b[metric + "_per_node"]
        target = s["peak_" + metric] * (HUNDRED + s["headroom_pct"]) / HUNDRED
        required.append(ceil(target / per_node))
        check(metric.upper(), per_node * nodes < target,
              f"{metric.upper()} 含余量需求 {target:f}，现有 {per_node * nodes:f}",
              f"可否增配应用节点并提供含余量的 {metric.upper()} 全链路压测方案？")
    base = max(nodes, *required)
    reserve = ceil(base * s["burst_factor"]) - base
    check("BURST", b["reserve_nodes"] < reserve,
          f"补配后基线 {base} 台，扩至 {s['burst_factor']:f} 倍需预留 {reserve} 台，已有 {b['reserve_nodes']} 台",
          "请确认预留节点来源、启动时限及扩容费用归属？")
    arches = [b[k] for k in ("cpu_arch", "os_arch", "db_arch")]
    check("ARCH", len(set(arches) - {"unknown"}) > 1,
          "CPU / OS / DB 架构 " + " / ".join(arches),
          "能否提供同架构系统与数据库版本及适配清单？")
    check("ARCH_EVIDENCE", "unknown" in arches,
          "架构字段" + ("待补" if "unknown" in arches else "齐全"),
          "请补齐处理器和软件包的目标指令集？", "WARNING")
    check("CDN_LAN", s["public_cdn"] and b["lan_only"],
          "公网 CDN 与纯内网隔离" + ("同时要求" if s["public_cdn"] and b["lan_only"] else "未同时出现"),
          "公网 CDN 是否属于独立外网系统，内部验收是否改用内网缓存？")
    summary = {level: sum(c["severity"] == level for c in checks)
               for level in ("CRITICAL", "WARNING", "OK")}
    return {
        "skill_id": SKILL_ID, "version": "1.0.0", "policy": POLICY,
        "overall_severity": next(k for k, v in summary.items() if v),
        "summary": summary,
        "metrics": {"availability_pct": format(s["availability_pct"], "f"),
                    "annual_budget_min": format(budget, "f"), "annual_limit_min": format(limit, "f"),
                    "raw_tb": format(raw, "f"), "usable_tb": format(usable, "f")},
        "checks": checks,
        "minimum_bom_delta": {
            "app_nodes": base - nodes, "db_nodes": max(0, db_min - b["db_nodes"]),
            "quorum_mechanisms": int(missing_quorum), "disks": disks,
            "reserve_nodes": max(0, reserve - b["reserve_nodes"]),
        },
    }


def render_markdown(report):
    m, d, counts = report["metrics"], report["minimum_bom_delta"], report["summary"]
    lines = [f"# {TITLE}", "", report["policy"], "",
             f"**{report['overall_severity']}** · 红线 {counts['CRITICAL']} 项，待核 {counts['WARNING']} 项，通过 {counts['OK']} 项。",
             f"可用率 {m['availability_pct']}% 折算年停机 {m['annual_budget_min']} 分钟，执行上限 {m['annual_limit_min']} 分钟。",
             "", "## 一、逐项核验", "", "| 规则 | 状态 | 核验依据 |", "|---|---|---|"]
    lines.extend(f"| {c['code']} | {c['severity']} | {c['detail']} |" for c in report["checks"])
    lines.extend(["", "## 二、最小补配量（拟议）", "",
                  f"应用 +{d['app_nodes']} 台，数据库 +{d['db_nodes']} 台，仲裁机制 +{d['quorum_mechanisms']} 套，"
                  f"同规格硬盘 +{d['disks']} 块，扩容预留 +{d['reserve_nodes']} 台。",
                  "按同型节点正常运行估算，切换后容量和时限仍需演练验证。",
                  "", "## 三、答疑澄清函草稿", ""])
    lines.extend([f"- [{c['code']}] {c['question']}" for c in report["checks"] if c["question"]]
                 or ["无待澄清项。"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="拟议脱敏演练")
    group.add_argument("--input", type=Path, help="输入 JSON 文件")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在红线时返回 2")
    try:
        args = parser.parse_args(argv)
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, object_pairs_hook=unique_object)
        report = run_audit(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["summary"]["CRITICAL"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
