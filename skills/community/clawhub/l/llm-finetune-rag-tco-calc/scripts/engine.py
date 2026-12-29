#!/usr/bin/env python3
"""企业大模型架构成本与容量测算。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业大模型微调（LoRA/全参）vs RAG vs Prompt 工程 12 个月全周期 TCO 盈亏平衡器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助预算测算，不构成最终审计或采购结论。"
ZERO = D("0")
MILLION = D("1000000")
HOURS = D("730")
LIMIT = D("30")
CADENCE = {"weekly": D("52"), "quarterly": D("4")}
ROOT = "monthly_requests tokens_per_request peak_ratio api_per_million rag_extra_tokens embedding_per_million vector_monthly refresh_monthly"
MODEL = "curation initial_gpu_hours retrain_gpu_hours training_hour_price gpu_count inference_hour_price tokens_per_gpu_hour"


def demo():
    return dict(monthly_requests=500000, tokens_per_request=2000, peak_ratio=2,
                api_per_million=30, rag_extra_tokens=800, embedding_per_million="0.5",
                vector_monthly=1800, refresh_monthly=1200,
                models=[dict(id="adapter", mode="lora", cadence="quarterly",
                             curation=30000, initial_gpu_hours=120, retrain_gpu_hours=30,
                             training_hour_price=20, gpu_count=4, inference_hour_price=10,
                             tokens_per_gpu_hour=2000000),
                        dict(id="dense", mode="full", cadence="weekly",
                             curation=60000, initial_gpu_hours=800, retrain_gpu_hours=160,
                             training_hour_price=20, gpu_count=2, inference_hour_price=18,
                             tokens_per_gpu_hour=2000000)])


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"须且仅须提供 {names}")


def numeric(obj, names, counts, positive):
    result = {}
    for key in names.split():
        value = obj[key]
        if isinstance(value, bool) or not isinstance(value, (str, int, D)):
            raise ValueError(f"{key} 必须为十进制数")
        if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,8})?", value):
            raise ValueError(f"{key} 格式错误")
        n = D(value)
        if (not n.is_finite() or not ZERO <= n < D("1e15")
                or n.as_tuple().exponent < -8 or (key in positive and not n)
                or (key in counts and n != n.to_integral_value())):
            raise ValueError(f"{key} 数值或精度无效")
        result[key] = n if n else ZERO
    return result


def fixed(n):
    return format(n, "f")


def amount(n):
    return fixed(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def stack(**items):
    items["total"] = sum(items.values(), ZERO)
    return {key: amount(value) for key, value in items.items()}


def crossing(cost, base, slope, tokens, capacity):
    # 成本差 / 周期内每增加一个月均请求的增量成本。整除保留严格不等号。
    gap = cost - base
    equality = None
    if slope and gap >= ZERO:
        equality = dict(numerator=fixed(gap), denominator=fixed(slope))
    if gap < ZERO:
        first = ZERO
    elif slope:
        first = gap // slope + D("1")
    else:
        first = None
    return dict(equal_requests=equality, always_equal=not slope and not gap,
                first_requests=fixed(first) if first is not None else None,
                first_tokens=fixed(first * tokens) if first is not None else None,
                feasible=first is not None and first * tokens <= capacity)


def evaluate(row, x, months, hosted, unit_a, unit_b, rag_fixed):
    fields(row, MODEL + " id mode cadence")
    name, mode, cadence = row["id"], row["mode"], row["cadence"]
    if not isinstance(name, str) or not re.fullmatch("[a-z][a-z_-]{0,31}", name):
        raise ValueError("模型 id 格式错误")
    if mode not in ("lora", "full") or not isinstance(cadence, str) or cadence not in CADENCE:
        raise ValueError("mode 或 cadence 无效")
    m = numeric(row, MODEL, {"gpu_count", "tokens_per_gpu_hour"},
                {"gpu_count", "tokens_per_gpu_hour", "initial_gpu_hours", "retrain_gpu_hours"})
    tokens = x["tokens_per_request"]
    demand = x["monthly_requests"] * tokens
    hours = HOURS * m["gpu_count"]
    supply = hours * m["tokens_per_gpu_hour"]
    capacity = supply // x["peak_ratio"]
    risks = []
    if demand * D("100") < LIMIT * supply:
        risks.append("LOW_LOAD")
    if demand * x["peak_ratio"] > supply:
        risks.append("PEAK_OVERLOAD")
    initial = m["initial_gpu_hours"] * m["training_hour_price"]
    serving = hours * m["inference_hour_price"] * months
    fixed_cost = m["curation"] + initial + serving
    matrix = {}
    for frequency, annual in CADENCE.items():
        runs = annual * months / D("12")
        retraining = runs * m["retrain_gpu_hours"] * m["training_hour_price"]
        cost = fixed_cost + retraining
        matrix[frequency] = dict(
            runs=fixed(runs),
            C=stack(curation=m["curation"], initial_training=initial,
                    retraining=retraining, inference=serving),
            vs_A=crossing(cost, ZERO, unit_a * months, tokens, capacity),
            vs_B=crossing(cost, rag_fixed, unit_b * months, tokens, capacity),
            cheaper_than=[key for key, value in hosted.items() if cost < value])
    return dict(id=name, mode=mode, cadence=cadence,
                load_pct=fixed((demand * D("100") / supply).quantize(D("0.000001"))),
                max_requests=fixed(capacity // tokens), critical=risks, sensitivity=matrix)


def calculate(data):
    with localcontext(Context(prec=128, rounding=ROUND_HALF_UP)):
        fields(data, ROOT + " models")
        x = numeric(data, ROOT, {"monthly_requests", "tokens_per_request", "rag_extra_tokens"},
                    {"tokens_per_request"})
        if x["peak_ratio"] < D("1"):
            raise ValueError("peak_ratio 须至少为 1")
        rows = data["models"]
        if not isinstance(rows, list) or not rows:
            raise ValueError("models 须为非空数组")
        req, tokens = x["monthly_requests"], x["tokens_per_request"]
        unit_a = tokens * x["api_per_million"] / MILLION
        rag_api = (tokens + x["rag_extra_tokens"]) * x["api_per_million"] / MILLION
        embedding = tokens * x["embedding_per_million"] / MILLION
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, low_load_pct=fixed(LIMIT),
                      monthly_requests=fixed(req), monthly_tokens=fixed(req * tokens), periods=[])
        for months in (D("12"), D("24")):
            volume = req * months
            vector = x["vector_monthly"] * months
            refresh = x["refresh_monthly"] * months
            hosted = {"A": volume * unit_a, "B": volume * (rag_api + embedding) + vector + refresh}
            models = [evaluate(row, x, months, hosted, unit_a, rag_api + embedding,
                               vector + refresh) for row in rows]
            if len({model["id"] for model in models}) != len(models):
                raise ValueError("模型 id 重复")
            report["periods"].append(dict(
                months=fixed(months), A=stack(api=hosted["A"]),
                B=stack(api=volume * rag_api, embedding=volume * embedding,
                        vector=vector, refresh=refresh), models=models))
        return report


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"月请求 {r['monthly_requests']}，基础 Token {r['monthly_tokens']}。金额单位为元。",
             f"平均负载低于 {fixed(LIMIT)}% 或峰值超过容量触发 CRITICAL（{POLICY}）。",
             "成本比较按未舍入值。超载时自建报价仅供参考，需扩容后重算。"]
    for p in r["periods"]:
        a, b = p["A"], p["B"]
        lines += ["", f"## {p['months']} 个月", "",
                  f"- A 提示工程 API 合计 {a['total']}",
                  f"- B 检索增强 API {b['api']}，嵌入 {b['embedding']}，向量库 {b['vector']}，"
                  f"刷新 {b['refresh']}，合计 {b['total']}"]
        for model in p["models"]:
            lines += ["", f"### C {model['id']}（{model['mode']}）",
                      f"平均负载 {model['load_pct']}%，峰均比约束下月请求上限 {model['max_requests']}。"]
            for risk in model["critical"]:
                label = "专用 GPU 闲置" if risk == "LOW_LOAD" else "峰值超载"
                lines.append(f"- **CRITICAL** {risk} {label}（{POLICY}）")
            for freq, s in model["sensitivity"].items():
                c = s["C"]
                label = "每周" if freq == "weekly" else "每季度"
                mark = "（基准）" if freq == model["cadence"] else ""
                comparison = ("成本低于方案 " + "、".join(s["cheaper_than"])
                              if s["cheaper_than"] else "与两种托管方案相比均未节省成本")
                lines += ["", f"**{label}{mark}** 数据整理 {c['curation']}，首次训练 {c['initial_training']}，"
                          f"重训 {s['runs']} 次共 {c['retraining']}，推理 {c['inference']}，"
                          f"合计 {c['total']}。按当前用量，{comparison}。"]
                for key in ("A", "B"):
                    v = s["vs_" + key]
                    eq = v["equal_requests"]
                    tie = f"{eq['numerator']}/{eq['denominator']}" if eq else (
                        "始终相等" if v["always_equal"] else "无")
                    win = "无"
                    if v["first_requests"] is not None:
                        win = f"{v['first_requests']} 请求 / {v['first_tokens']} Token"
                        win += "（容量可达）" if v["feasible"] else "（超出容量）"
                    lines.append(f"- 对比 {key}，等成本月请求量 {tie}，首次严格节省的月用量 {win}。")
    return "\n".join(lines)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_int=D,
                              parse_constant=D, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2))
    critical = any(m["critical"] for m in report["periods"][0]["models"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
