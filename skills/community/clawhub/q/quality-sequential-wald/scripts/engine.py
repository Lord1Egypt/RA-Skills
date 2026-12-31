#!/usr/bin/env python3
"""质量序贯抽样收拒边界核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "质量序贯抽样收拒边界核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供抽样复核辅助使用，不替代最终验收或审计结论。"
PARAMS = ("p_good", "p_bad", "alpha", "beta")
LABELS = {"ACCEPT": "接收", "REJECT": "拒收", "CONTINUE": "继续抽样"}
ONE = D(1)
PLACES = 64
MAX_SAMPLES = 10000


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须为普通十进制数")
    if isinstance(value, D):
        n = value
    else:
        token = str(value)
        if "e" in token or "E" in token or not re.fullmatch(
                r"-?[0-9]+(?:\.[0-9]+)?", token):
            raise ValueError("数值格式错误，禁止指数或非有限值")
        n = D(token)
    if not n.is_finite() or not 0 <= n <= ONE or n.as_tuple().exponent < -PLACES:
        raise ValueError("数值须在 [0,1] 内，最多 64 位小数")
    return n if n else D(0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=number, parse_int=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def validate(data):
    keys = set(PARAMS) | {"outcomes"}
    if not isinstance(data, dict) or not keys <= data.keys() <= keys | {"sample_ids"}:
        raise ValueError("必填 p_good、p_bad、alpha、beta、outcomes，仅 sample_ids 可选")
    good, bad, alpha, beta = (number(data[k]) for k in PARAMS)
    if not 0 < good < bad < ONE:
        raise ValueError("须满足 0 < p_good < p_bad < 1")
    if not alpha or not beta or alpha + beta >= ONE:
        raise ValueError("alpha、beta 须为正且合计小于 1")
    raw = data["outcomes"]
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_SAMPLES:
        raise ValueError("outcomes 须为 1 至 10000 项的有序数组")
    outcomes = [number(v) for v in raw]
    if any(v not in (0, ONE) for v in outcomes):
        raise ValueError("每项结果只能为 0 或 1")
    if "sample_ids" in data:
        ids = data["sample_ids"]
        if not isinstance(ids, list) or len(ids) != len(raw):
            raise ValueError("sample_ids 须与 outcomes 等长")
        for key in ids:
            if (not isinstance(key, str) or not key or key != key.strip()
                    or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                           or c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff
                           for c in key)):
                raise ValueError("样本标识为空或含非法字符")
        if len(set(ids)) != len(ids):
            raise ValueError("样本标识重复")
    return good, bad, alpha, beta, outcomes


def display(value):
    with localcontext() as ctx:
        ctx.prec = max(34, value.adjusted() + 16)
        rounded = value.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
        return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def cross_difference(good, bad, defects, clean, numerator, denominator):
    """精确比较似然比和有理边界。每个因子至多有 PLACES 位小数。"""
    with localcontext() as ctx:
        ctx.prec = PLACES * (defects + clean + 1) + 2
        ctx.Emin = -ctx.prec
        left = bad ** defects * (ONE - bad) ** clean * denominator
        right = good ** defects * (ONE - good) ** clean * numerator
        return left - right


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = PLACES + 48
        ctx.rounding = ROUND_HALF_UP
        good, bad, alpha, beta, outcomes = validate(data)
        lower = beta.ln() - (ONE - alpha).ln()
        upper = (ONE - beta).ln() - alpha.ln()
        defect_step = bad.ln() - good.ln()
        clean_step = (ONE - bad).ln() - (ONE - good).ln()
        # 对数绝对值小于 148，至多一万次累加。此范围只触发精确复核。
        guard = ONE.scaleb(16 - ctx.prec)
        llr = D(0)
        defects = 0
        decision = "CONTINUE"
        for index, outcome in enumerate(outcomes, 1):
            if outcome:
                defects += 1
                llr += defect_step
                delta = llr - upper
                if abs(delta) <= guard:
                    delta = cross_difference(good, bad, defects, index - defects,
                                             ONE - beta, alpha)
                if delta >= 0:
                    decision = "REJECT"
                    break
            else:
                llr += clean_step
                delta = llr - lower
                if abs(delta) <= guard:
                    delta = cross_difference(good, bad, defects, index - defects,
                                             beta, ONE - alpha)
                if delta <= 0:
                    decision = "ACCEPT"
                    break
        return dict(policy=POLICY, disclaimer=NOTICE, decision=decision,
                    severity={"REJECT": "CRITICAL", "ACCEPT": "OK",
                              "CONTINUE": "WARNING"}[decision],
                    first_index=None if decision == "CONTINUE" else index,
                    examined=index, defects=defects, lower=display(lower),
                    upper=display(upper), llr=display(llr))


def render_markdown(r):
    return "\n".join([
        f"# {TITLE}", "", f"**{LABELS[r['decision']]}**（{r['decision']}，{r['severity']}）",
        "", f"已检 {r['examined']} 件，缺陷 {r['defects']} 件，首次触界序号为 {r['first_index'] or '无'}。",
        "", f"## 收拒边界（{r['policy']}）", "",
        "|接收下界|累计对数似然比|拒收上界|", "|---:|---:|---:|",
        f"|{r['lower']}|{r['llr']}|{r['upper']}|", "",
        "按未舍入值判定，显示值最多保留 12 位小数。", "", r["disclaimer"]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="拒收时返回 2")
    args = parser.parse_args(argv)
    try:
        data = (dict(p_good="0.02", p_bad="0.10", alpha="0.05", beta="0.10",
                     outcomes=[0, 0, 1, 0, 1, 0]) if args.demo else
                load_json(args.input.read_text(encoding="utf-8-sig")))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["severity"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
