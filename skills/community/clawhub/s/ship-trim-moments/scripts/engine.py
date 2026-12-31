#!/usr/bin/env python3
"""船舶移载纵倾变化核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "船舶移载纵倾变化核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或装载、航行许可。"
ZERO = D("0")
CM = D("100")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, signed=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 格式无效，整数最多16位，小数最多6位")
    n = D(token)
    if positive and n <= ZERO:
        raise ValueError(f"{key} 必须为正")
    if not signed and n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值", signed=True)


def invalid_constant(token):
    raise ValueError("禁止非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_input(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=invalid_constant, object_pairs_hook=unique_object)


def show(n):
    value = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def moments(rows, span):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("moves 需要 1 至 1000 条记录")
    seen = set()
    total = ZERO
    details = []
    for row in rows:
        fields(row, "id tonnes shift_m")
        ident = row["id"]
        if not isinstance(ident, str) or not re.fullmatch(r"[\w.-]{1,64}", ident):
            raise ValueError("移载 ID 无效")
        if ident in seen:
            raise ValueError("移载 ID 重复")
        seen.add(ident)
        tonnes = number(row["tonnes"], "tonnes", positive=True)
        shift = number(row["shift_m"], "shift_m", signed=True)
        if abs(shift) > span:
            raise ValueError("移载距离超过跨度")
        moment = tonnes * shift
        total += moment
        details.append(dict(id=ident, tonnes=show(tonnes), shift_m=show(shift),
                            moment_tm=show(moment)))
    return total, details


def calculate(data):
    with localcontext() as ctx:
        # 最多 1000 项，每个因子最多 22 位有效数字。乘积和交叉比较均保留全精度。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "fore_m aft_m pivot_fore_m pivot_aft_m mtc_tm_per_cm moves",
           "limit_cm readings")
    fore = number(data["fore_m"], "fore_m")
    aft = number(data["aft_m"], "aft_m")
    f = number(data["pivot_fore_m"], "pivot_fore_m")
    a = number(data["pivot_aft_m"], "pivot_aft_m")
    span = f + a
    if not span:
        raise ValueError("跨度必须为正")
    mtc = number(data["mtc_tm_per_cm"], "mtc_tm_per_cm", positive=True)
    total, rows = moments(data["moves"], span)
    alerts = []
    limit = None
    if "limit_cm" in data:
        limit = number(data["limit_cm"], "limit_cm", positive=True)
        bound = limit * mtc
        if abs(total) >= bound:
            level = "WARNING" if abs(total) == bound else "CRITICAL"
            alerts.append(dict(level=level, code="TRIM_LIMIT",
                               message="纵倾变化绝对值达到拟议限值" if level == "WARNING"
                               else "纵倾变化绝对值超过拟议限值"))

    # 用共同分母计算两端，避免循环小数在临界值上造成误判。
    denominator = mtc * span * CM
    fore_num = fore * denominator - total * f
    aft_num = aft * denominator + total * a
    if min(fore_num, aft_num) < ZERO:
        raise ValueError("预测吃水为负，请核对输入或模型适用性")
    check = None
    if "readings" in data:
        readings = data["readings"]
        fields(readings, "fore_m aft_m tolerance_m")
        tolerance = number(readings["tolerance_m"], "tolerance_m")
        check = dict(tolerance_m=show(tolerance))
        for side, label, predicted in (("fore", "艏", fore_num), ("aft", "艉", aft_num)):
            key = side + "_m"
            observed = number(readings[key], key)
            difference = observed * denominator - predicted
            check[key] = show(observed)
            check[side + "_error_m"] = show(difference / denominator)
            if abs(difference) > tolerance * denominator:
                alerts.append(dict(level="CRITICAL", code=side.upper() + "_CONFLICT",
                                   message=f"{label}吃水读数偏差超过拟议容差"))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, moves=rows,
                fore_m=show(fore), aft_m=show(aft), pivot_fore_m=show(f),
                pivot_aft_m=show(a), span_m=show(span), mtc_tm_per_cm=show(mtc),
                total_moment_tm=show(total), trim_change_cm=show(total / mtc),
                fore_change_m=show(-total * f / denominator),
                aft_change_m=show(total * a / denominator),
                final_fore_m=show(fore_num / denominator), final_aft_m=show(aft_num / denominator),
                initial_trim_cm=show((aft - fore) * CM),
                final_trim_cm=show((aft_num - fore_num) * CM / denominator),
                limit_cm=show(limit) if limit is not None else None, readings=check, alerts=alerts)


def demo():
    return dict(fore_m="5.2", aft_m="5.4", pivot_fore_m=60, pivot_aft_m=40,
                mtc_tm_per_cm=100, limit_cm=20,
                moves=[dict(id="A", tonnes=120, shift_m=20),
                       dict(id="B", tonnes=40, shift_m=-10)],
                readings=dict(fore_m="5.08", aft_m="5.51", tolerance_m="0.01"))


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"阈值均为{POLICY}。向艉为正，纵倾按艉减艏计算。",
             "", "## 移载明细", "", "|编号|重量 (t)|位移 (m)|力矩 (t·m)|", "|---|---:|---:|---:|"]
    lines.extend(f"|{m['id']}|{m['tonnes']}|{m['shift_m']}|{m['moment_tm']}|" for m in r["moves"])
    lines += ["", f"合力矩 {r['total_moment_tm']} t·m，系数 {r['mtc_tm_per_cm']} t·m/cm，"
              f"跨度 {r['span_m']} m。", "", "## 吃水核对", "",
              "|端点|距支点 (m)|初始 (m)|变化 (m)|预测 (m)|实测 (m)|偏差 (m)|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    check = r["readings"] or {}
    for side, label in (("fore", "艏"), ("aft", "艉")):
        key = side + "_m"
        lines.append(f"|{label}|{r['pivot_'+key]}|{r[key]}|{r[side+'_change_m']}|"
                     f"{r['final_'+key]}|{check.get(key, '—')}|{check.get(side+'_error_m', '—')}|")
    lines += ["", f"纵倾从 {r['initial_trim_cm']} cm 变为 {r['final_trim_cm']} cm，"
              f"变化 {r['trim_change_cm']} cm。", "",
              f"变化绝对值限值（cm）{r['limit_cm'] or '未设置'}，"
              f"读数容差（m）{check.get('tolerance_m', '未核对')}。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("已启用的检查未触发预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
