#!/usr/bin/env python3
"""招标评分矩阵发布前辅助审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招标文件评标办法分值加总错位、价格分权重红线与扣分逻辑冲突审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计或法律意见。请人工核实适用规则，服务价格分上限为拟议参数。"
LABELS = {"price": "价格", "tech": "技术", "commercial": "商务"}
BANDS = {"goods": ("30", "100"), "services": ("10", "30")}
ZERO, FULL = D("0"), D("100")
NUMBER = re.compile(r"-?[0-9]{1,3}(?:\.[0-9]{1,2})?")


def fixed(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def parse_number(token):
    if not NUMBER.fullmatch(token):
        raise ValueError("仅接受最多三位整数、两位小数的普通十进制数")
    return D(token)


def score(value, path):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{path} 需要数值")
    n = parse_number(str(value))
    if not ZERO <= n <= FULL:
        raise ValueError(f"{path} 超出 0 至 100")
    return n.copy_abs()


def fields(obj, path, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"{path} 需要对象，必填 {required}，可选 {optional or '无'}")


def check_item(item, path, seen, alerts):
    fields(item, path, "id max_score declared method quantified", "deduction_cap")
    key = item["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", key):
        raise ValueError(f"{path}.id 格式错误")
    maximum = score(item["max_score"], path + ".max_score")
    cap = score(item.get("deduction_cap", ZERO), path + ".deduction_cap")
    if not maximum:
        raise ValueError(f"{path}.max_score 必须为正")
    if item["declared"] not in ("objective", "subjective") or item["method"] not in (
            "formula", "judgment") or type(item["quantified"]) is not bool:
        raise ValueError(f"{path} 的 declared、method 或 quantified 无效")

    def flag(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, path=path, message=f"{key}：{message}"))

    first = seen.setdefault(key, path)
    if first != path:
        flag("DUPLICATE_ID", f"编号重复，首次出现于 {first}")
    if (item["declared"] == "objective") != (item["method"] == "formula"):
        flag("TYPE_CONFLICT", f"声明 {item['declared']} 与方式 {item['method']} 不符")
    if cap > maximum:
        flag("CAP_EXCEEDED", f"扣分上限 {fixed(cap)} 超过满分 {fixed(maximum)}")
    if not item["quantified"]:
        flag("VAGUE_CRITERIA", "缺少量化标准，请复核评分尺度", "WARNING")
    return maximum


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "root", "kind categories", "policy")
    kind = data["kind"]
    if not isinstance(kind, str) or kind not in BANDS:
        raise ValueError("kind 限 goods 或 services")
    low, high = BANDS[kind]
    band = data.get("policy", dict(min_pct=low, max_pct=high))
    fields(band, "policy", "min_pct max_pct")
    low = score(band["min_pct"], "policy.min_pct")
    high = score(band["max_pct"], "policy.max_pct")
    if low > high:
        raise ValueError("价格权重区间倒置")
    categories = data["categories"]
    fields(categories, "categories", " ".join(LABELS))
    seen, rows, alerts = {}, {}, []
    total = ZERO
    for name in LABELS:
        path = "categories." + name
        category = categories[name]
        fields(category, path, "max_score items")
        maximum = score(category["max_score"], path + ".max_score")
        items = category["items"]
        if not isinstance(items, list) or len(items) > 1000 or bool(items) != bool(maximum):
            raise ValueError(f"{path} 正分须有 1 至 1000 项，零分须为空数组")
        subtotal = sum((check_item(item, f"{path}.items[{i}]", seen, alerts)
                        for i, item in enumerate(items)), ZERO)
        rows[name] = dict(max_score=fixed(maximum), item_sum=fixed(subtotal))
        total += maximum
        if subtotal != maximum:
            alerts.append(dict(level="CRITICAL", code="ITEM_SUM", path=path,
                               message=f"子项合计 {fixed(subtotal)} 与分类满分 {fixed(maximum)} 不符"))
    if not total:
        raise ValueError("总分必须为正")
    if total != FULL:
        alerts.append(dict(level="CRITICAL", code="TOTAL_SCORE", path="categories",
                           message=f"分类合计 {fixed(total)} 与 100.00 不符"))
    # 交叉相乘判界，展示值的舍入不参与比较。
    numerator = D(rows["price"]["max_score"]) * FULL
    if not low * total <= numerator <= high * total:
        direction = "低于下限" if numerator < low * total else "高于上限"
        alerts.append(dict(level="CRITICAL", code="PRICE_BAND", path="categories.price",
                           message=f"未舍入价格权重{direction}（{POLICY}）"))
    return dict(title=TITLE, disclaimer=NOTICE, kind=kind,
                policy=dict(tag=POLICY, source="custom" if "policy" in data else "default",
                            min_pct=fixed(low), max_pct=fixed(high)),
                total_score=fixed(total), price_pct=fixed(numerator / total),
                categories=rows, alerts=alerts)


def render_markdown(report):
    p = report["policy"]
    kind = "货物" if report["kind"] == "goods" else "服务"
    source = "默认" if p["source"] == "default" else "自定义"
    lines = [f"# {TITLE}", "", NOTICE, "", "## 分值复核", "",
             f"{kind}类，分类合计 {report['total_score']} 分，价格权重 {report['price_pct']}%。",
             f"{source}区间 [{p['min_pct']}%, {p['max_pct']}%]（{POLICY}），按未舍入值判断。",
             "", "|分类|分类满分|子项合计|", "|---|---:|---:|"]
    for name, row in report["categories"].items():
        lines.append(f"|{LABELS[name]}|{row['max_score']}|{row['item_sum']}|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['path']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    def item(key, points, **kwargs):
        return dict(id=key, max_score=points, declared="objective", method="formula",
                    quantified=True) | kwargs

    return dict(kind="services", categories={
        "price": dict(max_score=35, items=[item("P", 35)]),
        "tech": dict(max_score=45, items=[item("T", 30, method="judgment", quantified=False),
                                          item("R", 14, deduction_cap=15)]),
        "commercial": dict(max_score=20, items=[item("C", 20)])})


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=parse_number, parse_int=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
