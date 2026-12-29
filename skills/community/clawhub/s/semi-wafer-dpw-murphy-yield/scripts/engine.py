#!/usr/bin/env python3
"""晶圆固定网格、缺陷良率及封装良品成本测算。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "半导体晶圆单片裸片数（DPW）与泊松/墨菲缺陷密度良率模型及单颗芯片成本核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供晶圆工程辅助测算，不构成最终审计结论或实际良率承诺。"
PI = D("3.1415926535" "8979323846" "2643383279" "5028841971" "6939937510")
ZERO, ONE = D(0), D(1)
LIMITS = {
    "diameter_mm": ("1", "500"),
    "edge_exclusion_mm": ("0", "250"),
    "die_x_mm": ("0.01", "500"),
    "die_y_mm": ("0.01", "500"),
    "kerf_x_mm": ("0", "500"),
    "kerf_y_mm": ("0", "500"),
    "reticle_x_mm": ("0.000000000001", "500"),
    "reticle_y_mm": ("0.000000000001", "500"),
    "d0_per_cm2": ("0", "1000"),
    "alpha": ("0.000000000001", "1000000"),
    "wafer_cost": ("0", "1000000000000000"),
    "probe_cost_per_wafer": ("0", "1000000000000000"),
    "packaging_cost_per_die": ("0", "1000000000000000"),
    "final_test_yield": ("0.000000000001", "1"),
    "yield_floor": ("0", "1"),
}


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,15})(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多 16 位，小数最多 12 位")
    return D(raw) or ZERO


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = value if isinstance(value, D) else token(str(value))
    low, high = LIMITS[key]
    if (not n.is_finite() or n.as_tuple().exponent < -12
            or not D(low) <= n <= D(high)):
        raise ValueError(f"{key} 超出范围 [{low}, {high}] 或精度限制")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_data(path):
    raw = sys.stdin.buffer.read().decode("utf-8-sig") if str(path) == "-" else path.read_text(encoding="utf-8-sig")
    return json.loads(raw, parse_float=token,
                      parse_int=token, parse_constant=token, object_pairs_hook=unique_object)


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def display(n, digits=40):
    # 保留极低但非零的良率，避免固定小数位将其显示为零。
    with localcontext(Context(prec=digits, rounding=ROUND_HALF_UP)):
        return plain(+n)


def geometry(radius, width, height, px, py):
    """每行只检查最外侧角，利用左右和上下对称性。"""
    half_x, half_y = width / 2, height / 2
    total = row = ZERO
    while (y := half_y + row * py) <= radius:
        reach = (radius * radius - y * y).sqrt()
        if reach < half_x:
            break
        columns = (reach - half_x) // px
        total += (2 * columns + ONE) * (2 if row else ONE)
        row += ONE
    cell = px * py
    approx = PI * radius * radius / cell - 2 * PI * radius / (2 * cell).sqrt()
    return total, max(ZERO, approx)


def yield_ratios(load, alpha):
    """保留良率的分子和分母，计费时无需对舍入后的良率再求倒数。"""
    poisson = (-load).exp()
    murphy = ((ONE - poisson) ** 2, load * load) if load else (ONE, ONE)
    # 在回到工作精度前保留保护位，避免多步运算使等于下限的结果偏低。
    with localcontext() as ctx:
        ctx.prec += 30
        base = ONE + load / alpha
        if alpha == alpha.to_integral_value():
            factor = base ** alpha
        else:
            factor = (alpha * base.ln()).exp()
    return {"poisson": (poisson, ONE), "murphy": murphy, "negative_binomial": (ONE, factor)}


def scenario(key, p, alerts, format_value):
    radius = p["diameter_mm"] / 2 - p["edge_exclusion_mm"]
    if radius <= ZERO:
        raise ValueError("边缘排除后半径须为正")
    w, h = p["die_x_mm"], p["die_y_mm"]
    area = w * h / 100
    load = area * p["d0_per_cm2"]
    if load > 1000:
        raise ValueError("D0 × A 超出支持范围 [0, 1000]")
    count, approx = geometry(radius, w, h, w + p["kerf_x_mm"], h + p["kerf_y_mm"])

    def critical(code, message, model=None):
        alerts.append(dict(level="CRITICAL", id=key, code=code, model=model, message=message))

    if w > p["reticle_x_mm"] or h > p["reticle_y_mm"]:
        critical("RETICLE_EXCEEDED", "裸片尺寸超过对应曝光场上限")
    if not count:
        critical("NO_DIE", "可用圆内无完整裸片，无法分摊成本")
    models = {}
    floor, final = p["yield_floor"], p["final_test_yield"]
    wafer_total = p["wafer_cost"] + p["probe_cost_per_wafer"]
    with localcontext() as ctx:
        # log10(e) < 1/2。保留 exp(−λ) 对墨菲良率及数量的影响，避免误取上界 1/λ²。
        ctx.prec += int(load // 2)
        for name, (num, den) in yield_ratios(load, p["alpha"]).items():
            rate = num / den
            if rate < floor:
                critical("YIELD_BELOW_FLOOR", "晶圆良率低于拟议下限", name)
            good_num = count * num
            kgd = packaged = None
            if good_num:
                cost_num = wafer_total * den
                kgd = format_value(cost_num / good_num)
                packaged = format_value((cost_num + p["packaging_cost_per_die"] * good_num)
                                        / (good_num * final))
            models[name] = dict(wafer_yield=format_value(rate), expected_kgd=format_value(good_num / den),
                                expected_packaged=format_value(good_num * final / den),
                                cost_per_kgd=kgd, cost_per_good_package=packaged)
    return dict(id=key, parameters={k: plain(v) for k, v in p.items()},
                usable_radius_mm=plain(radius), area_cm2=plain(area), defect_load=plain(load),
                gross_dpw=int(count), approx_dpw=display(approx), models=models)


def calculate(data, *, format_value=display):
    if not isinstance(data, dict) or set(data) != {"cases"}:
        raise ValueError("根对象只能包含 cases")
    rows = data["cases"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise ValueError("cases 须为 1 至 50 个方案的数组")
    seen, results, alerts = set(), [], []
    with localcontext(Context(prec=90, rounding=ROUND_HALF_UP)):
        for row in rows:
            if not isinstance(row, dict) or set(row) != set(LIMITS) | {"id"}:
                raise ValueError("方案字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿_.-]{0,63}", key):
                raise ValueError("方案 ID 无效")
            if key in seen:
                raise ValueError("方案 ID 重复")
            seen.add(key)
            params = {k: number(row[k], k) for k in LIMITS}
            results.append(scenario(key, params, alerts, format_value))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results, alerts=alerts)


def build_demo_data():
    base = dict(id="常规", diameter_mm=300, edge_exclusion_mm=3, die_x_mm=10, die_y_mm=8,
                kerf_x_mm="0.08", kerf_y_mm="0.1", reticle_x_mm=26, reticle_y_mm=33,
                d0_per_cm2="0.12", alpha="2.5", wafer_cost=12000, probe_cost_per_wafer=600,
                packaging_cost_per_die="3.2", final_test_yield="0.98", yield_floor="0.8")
    return {"cases": [base, dict(base, id="越限", diameter_mm=200, die_x_mm=27,
                                 die_y_mm=20, d0_per_cm2="0.4")]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"曝光场上限与良率下限均为{POLICY}。良率为比例，成本单位为元。"]
    for row in report["results"]:
        p = row["parameters"]
        lines += ["", f"## {row['id']}", "",
                  f"可用半径 {row['usable_radius_mm']} mm，裸片面积 {row['area_cm2']} cm²，"
                  f"缺陷期望数 {row['defect_load']}。",
                  f"网格 DPW **{row['gross_dpw']}**，解析估算 {row['approx_dpw']}。",
                  f"曝光场上限 {p['reticle_x_mm']} × {p['reticle_y_mm']} mm，"
                  f"良率下限 {p['yield_floor']}，终测良率 {p['final_test_yield']}。", "",
                  "|模型|晶圆良率|预计裸片良品|预计封装良品|裸片良品单价|封装良品单价|",
                  "|---|---:|---:|---:|---:|---:|"]
        for model, values in row["models"].items():
            lines.append(f"|{model}|" + "|".join(display(D(v), 10) if v is not None else "不可算"
                                                 for v in values.values()) + "|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['id']} {a['model'] or ''} {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else read_data(args.input)
        # Markdown 直接从工作精度取 10 位，避免先取 40 位产生二次舍入。
        report = calculate(data, format_value=plain if args.format == "md" else display)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
