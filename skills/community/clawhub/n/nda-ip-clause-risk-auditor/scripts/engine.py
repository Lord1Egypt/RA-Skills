#!/usr/bin/env python3
"""结构化合同条款辅助初筛。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企外包与定制开发合同知识产权归属、禁转分包、期满数据清退与保密条款合规核验器"
NOTICE = "仅供法务运营辅助初筛，不构成正式法律意见或最终审计结论。"
TAG = "拟议 / PENDING_POLICY_PARAM"
DEFAULTS = dict(max_days="30", min_years="5", min_cap_pct="100")
FLAGS = {
    "buyer_ip_transfer": ("IP", "定制成果权利转让给买方", "列明定制成果、转让权利范围与生效节点"),
    "oss_warranty": ("OSS", "开源许可兼容性保证", "补充许可兼容保证、组件清单及替换责任"),
    "ban_subcontract": ("SUBCONTRACT", "禁止分包", "明确禁止分包及违规处置"),
    "ban_assignment": ("ASSIGNMENT", "禁止转让转包", "明确禁止合同转让及整体转包"),
}
REQUIRED = set(FLAGS) | {"contract_value", "liability_cap", "survival_years",
                         "sanitize_days", "handover_days", "components", "sla_remedy_clear"}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("对象字段缺失或多余")


class NumericToken(str):
    """保留 JSON 数字原文，区别于 ID 字符串。"""


def number(value, key, upper, places=0, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?", raw):
        raise ValueError(f"{key} 数字格式错误")
    n = D(raw)
    unit = D("0.01") if places else D("1")
    if n < 0 or n > D(upper) or (positive and not n) or (not places and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或精度不符")
    return abs(n).quantize(unit, rounding=ROUND_HALF_UP)


def component_risks(rows):
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("components 须为最多 1000 项的数组")
    seen = set()
    risks = []
    for row in rows:
        fields(row, {"id", "license", "proprietary_delivery"})
        ident = row["id"]
        if type(ident) is not str or not re.fullmatch(r"C[0-9]{4}", ident) or ident in seen:
            raise ValueError("组件 ID 无效或重复")
        seen.add(ident)
        if row["license"] not in ("GPL", "OTHER") or type(row["proprietary_delivery"]) is not bool:
            raise ValueError("组件许可类别或交付标识无效")
        if row["license"] == "GPL" and row["proprietary_delivery"]:
            risks.append(ident)
    return sorted(risks)


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, REQUIRED, {"policy"})
    overrides = data.get("policy", {})
    fields(overrides, set(), DEFAULTS)
    params = DEFAULTS | overrides
    days = number(params["max_days"], "max_days", "36500")
    years = number(params["min_years"], "min_years", "100", positive=True)
    pct = number(params["min_cap_pct"], "min_cap_pct", "10000", 2, True)
    price = number(data["contract_value"], "contract_value", "9999999999999999.99", 2, True)
    cap = number(data["liability_cap"], "liability_cap", "9999999999999999.99", 2)
    ratio = (cap * D("100") / price).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    risks = component_risks(data["components"])
    checks = []

    def check(code, label, actual, target, passed, action, severity="CRITICAL"):
        level = "PASS" if passed else severity
        checks.append(dict(code=code, label=label, actual=actual, target=target, level=level,
                           action="" if passed else action))

    for key in (*FLAGS, "sla_remedy_clear"):
        if type(data[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
    for key, (code, label, action) in FLAGS.items():
        check(code, label, "有" if data[key] else "无", "有", data[key], action)
    check("GPL", "专有交付涉及 GPL 的组件", "、".join(risks) or "无", "无", not risks,
          "逐项复核许可版本、组合和分发方式，协商替换或调整授权方案")
    for key, code, label in (("sanitize_days", "SANITIZE", "数据清退"),
                             ("handover_days", "HANDOVER", "数据移交"),
                             ("survival_years", "NDA", "保密存续")):
        term = data[key]
        nda = code == "NDA"
        unit = "年" if nda else "天"
        target = f"≥{years}年" if nda else f"≤{days}天"
        n = None if term is None else number(term, key, "100" if nda else "36500")
        check(code, label, "未约定" if n is None else f"{n}{unit}", target,
              n is not None and (n >= years if nda else n <= days),
              f"约定期满或终止后{label}{target}，明确起算点及举证方式")
    # 以未舍入金额交叉相乘，显示比例不参与判断。
    check("CAP", "责任上限", f"{cap}元（约{ratio}%）", f"≥合同额的{pct}%",
          cap * D("100") >= price * pct, f"将责任上限提高至合同额的{pct}%或以上")
    clear = data["sla_remedy_clear"]
    check("SLA", "SLA 救济", "明确" if clear else "不明确", "明确", clear,
          "写明服务指标、违约触发条件、补救时限及赔付算法", "WARNING")
    weights = {"PASS": D("0"), "WARNING": D("5"), "CRITICAL": D("10")}
    score = sum((weights[c["level"]] for c in checks), D("0"))
    status = max((c["level"] for c in checks), key=weights.get)
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG,
                policy=dict(max_days=str(days), min_years=str(years), min_cap_pct=str(pct)),
                contract_value=str(price), liability_cap=str(cap), cap_pct=str(ratio),
                risk_score=str(score), status=status, checks=checks)


def demo():
    return dict(contract_value="800000", liability_cap="400000", buyer_ip_transfer=True,
                oss_warranty=True, ban_assignment=True, ban_subcontract=False,
                sanitize_days=45, handover_days=30, survival_years=5, sla_remedy_clear=False,
                components=[dict(id="C0001", license="GPL", proprietary_delivery=True)])


def markdown(r):
    p = r["policy"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"阈值及评分均为{TAG}。",
             f"清退及移交最长 {p['max_days']} 天，保密至少 {p['min_years']} 年，"
             f"责任上限最低比例 {p['min_cap_pct']}%。", "",
             f"合同额 {r['contract_value']} 元，风险分 {r['risk_score']}，等级 **{r['status']}**。",
             "", "## 条款核验", "", "|编号|事项|实际|目标|等级|", "|---|---|---|---|---|"]
    for c in r["checks"]:
        lines.append("|{code}|{label}|{actual}|{target}|{level}|".format(**c))
    lines += ["", "## 红线与协商清单", ""]
    lines.extend("- [ ] {level} {code}　{action}".format(**c) for c in r["checks"] if c["action"])
    if r["status"] == "PASS":
        lines.append("本次未发现待协商项。")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--demo", action="store_true", help="脱敏演示")
    src.add_argument("--input", type=Path, help="UTF-8 JSON 路径")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="遇红线返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=NumericToken, parse_float=NumericToken, parse_constant=reject_constant)
        report = audit(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 文件不可读或 JSON 无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
