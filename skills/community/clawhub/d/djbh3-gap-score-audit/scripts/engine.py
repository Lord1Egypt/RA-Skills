#!/usr/bin/env python3
"""等保二级、三级十大安全域离线辅助自查。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "等保 2.0（二级/三级）十大安全域测评项量化打分、高危否决项与整改优先级审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助自查，不构成正式测评结论或等保测评机构证书。"
ZERO, ONE, HUNDRED = D("0"), D("1"), D("100")
DAYS = D("180")
FACTORS = {"conformed": ONE, "partial": D("0.5"), "non_conformed": ZERO}
DOMAINS = ("安全物理环境", "安全通信网络", "安全区域边界", "安全计算环境", "安全管理中心",
           "安全管理制度", "安全管理机构", "安全管理人员", "安全建设管理", "安全运维管理")
# 域索引、核验目标、整改及复核动作。固定目录防止漏报或替换否决项。
CONTROLS = {
    "access": (0, "机房出入受控", "落实出入审批并抽查门禁记录"),
    "encryption": (1, "敏感传输加密", "启用加密通道并核验敏感链路配置"),
    "firewall": (2, "边界防火墙有效", "部署边界防火墙并复核放行规则"),
    "admin": (3, "管理员无默认或弱口令", "更换默认及弱口令并复核管理员口令策略"),
    "backup": (3, "异地备份可用", "实施异地备份并验证恢复结果"),
    "logs": (4, "审计日志留存", "配置至少 180 天留存并抽查最早可检索日志"),
    "monitor": (4, "集中监测有效", "接入关键设备并验证集中告警"),
    "policy": (5, "制度定期复审", "组织制度复审并归档审批记录"),
    "roles": (6, "安全岗位职责明确", "明确岗位分工并核验授权记录"),
    "training": (7, "人员安全培训", "补齐岗位培训并留存考核记录"),
    "acceptance": (8, "上线安全验收", "补齐上线验收与问题复测记录"),
    "patch": (9, "补丁管理闭环", "核对补丁清单并记录变更验证结果"),
}
VETO = {"firewall", "encryption", "admin", "logs", "backup"}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(value)
    return n if n else ZERO


def parse_items(items, level):
    if not isinstance(items, list):
        raise ValueError("items 须为数组")
    expected = set(CONTROLS)
    if level == 2:
        expected.remove("monitor")
    parsed = {}
    for row in items:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("缺少字符串 id")
        key = row["id"]
        if key not in expected or key in parsed:
            raise ValueError("控制项未知、等级不符或 id 重复")
        fields(row, ("id", "days" if key == "logs" else "status"), ("weight",))
        weight = number(row.get("weight", 1), "weight")
        if not ZERO < weight <= D("1000000"):
            raise ValueError("weight 须大于 0 且不超过 1000000")
        if key == "logs":
            days = number(row["days"], "days")
            if days != days.to_integral_value() or not ZERO <= days <= D("9999999"):
                raise ValueError("days 须为 0 至 9999999 的整数")
            status = "conformed" if days >= DAYS else "non_conformed"
        else:
            status = row["status"]
            if not isinstance(status, str) or status not in FACTORS:
                raise ValueError(f"{key} 状态无效")
        parsed[key] = (weight, status)
    if expected != parsed.keys():
        raise ValueError("缺少控制项 " + ", ".join(sorted(expected - parsed.keys())))
    return parsed, format(days.to_integral_value(), "f")


def score(earned, weight):
    return format((earned * HUNDRED / weight).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, ("level", "items"), ("threshold",))
    level = data["level"]
    if type(level) is not int or level not in (2, 3):
        raise ValueError("level 须为整数 2 或 3")
    threshold = number(data.get("threshold", 75), "threshold")
    if threshold not in (D("70"), D("75"), D("80")):
        raise ValueError("threshold 限 70、75、80")
    items, days = parse_items(data["items"], level)
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        earned = dict.fromkeys(DOMAINS, ZERO)
        weights = dict.fromkeys(DOMAINS, ZERO)
        plan = []
        for key, (index, target, action) in CONTROLS.items():
            if key not in items:
                continue
            weight, status = items[key]
            domain = DOMAINS[index]
            points = weight * FACTORS[status]
            weights[domain] += weight
            earned[domain] += points
            if status != "conformed":
                priority = "P0" if key in VETO else ("P1" if status == "non_conformed" else "P2")
                plan.append(dict(id=key, domain=domain, target=target, status=status,
                                 priority=priority, loss=format(weight - points, "f"), action=action))
        plan.sort(key=lambda p: (p["priority"], -D(p["loss"]), p["id"]))
        risks = [p["id"] for p in plan if p["priority"] == "P0"]
        total = sum(earned.values(), ZERO)
        maximum = sum(weights.values(), ZERO)
        met = total * HUNDRED >= threshold * maximum
        alerts = [dict(level="CRITICAL", code=key) for key in risks]
        if not met:
            alerts.append(dict(level="CRITICAL", code="LOW_SCORE"))
        alerts.extend(dict(level="WARNING", code=p["id"]) for p in plan if p["priority"] != "P0")
        domains = [dict(domain=d, earned=format(earned[d], "f"), weight=format(weights[d], "f"),
                        score=score(earned[d], weights[d])) for d in DOMAINS]
        return dict(policy=POLICY, disclaimer=NOTICE, level=level, threshold=format(threshold, "f"),
                    log_min_days=format(DAYS, "f"), log_days=days, score=score(total, maximum),
                    threshold_met=met, high_risk_ids=risks, readiness="PASS" if met and not risks else "FAIL",
                    domains=domains, alerts=alerts, remediation=plan)


def build_demo_data():
    states = {"admin": "non_conformed", "training": "partial"}
    return dict(level=3, items=[dict(id=k, days=179) if k == "logs" else
                               dict(id=k, status=states.get(k, "conformed")) for k in CONTROLS])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"## {r['level']} 级准备度 {r['readiness']}（{r['score']} 分）", "",
             f"规则与门槛均为{r['policy']}。总分须 ≥ {r['threshold']} 且高危项为零。",
             f"舍入前分数{'达标' if r['threshold_met'] else '未达标'}。"
             f"审计日志留存 {r['log_days']} 天，要求至少 {r['log_min_days']} 天。",
             "高危否决项 " + ("、".join(r["high_risk_ids"]) or "无"), "",
             "## 十大安全域", "", "|安全域|加权得分|权重|百分制|", "|---|---:|---:|---:|"]
    lines.extend("|{domain}|{earned}|{weight}|{score}|".format(**d) for d in r["domains"])
    lines += ["", "## 风险提示", ""]
    lines.extend("- **{level}** {code}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 整改优先级", ""]
    lines.extend("- **{priority}** {domain} · {target}（{id}，{status}，加权损失 {loss}）"
                 "。{action}。".format(**p) for p in r["remediation"])
    if not r["remediation"]:
        lines.append("无待整改项。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,7}\.[0-9]{1,6}", token):
        raise ValueError("须为有限定点小数，整数最多七位，小数最多六位")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["readiness"] == "FAIL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
