#!/usr/bin/env python3
"""CDN 整月双计费与回源风险试算。"""

import argparse
import calendar
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "CDN 缓存命中率（CHR）、回源保护与 95 峰值带宽 vs 流量双计费账单激增核算器"
ZERO = D(0)
HUNDRED = D(100)
WARN = D(80)
CRITICAL = D(60)


class CacheConflict(ValueError):
    """请求和字节命中量各自在范围内，但两者互相矛盾。"""


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段应为 {names}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n < D("1e18") or not -12 <= n.as_tuple().exponent <= 18:
        raise ValueError(f"{key} 数值越界")
    return n if n else ZERO


def count(value, key):
    n = number(value, key)
    if n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    return n


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def pct(part, total):
    return plain((part * HUNDRED / total).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def records(rows, limit):
    if not isinstance(rows, list) or not 1 <= len(rows) <= limit:
        raise ValueError("记录数组为空、类型错误或超长")
    return rows


def telemetry(month, rows):
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month) or month.startswith("0000"):
        raise ValueError("month 应为有效 YYYY-MM")
    days = calendar.monthrange(int(month[:4]), int(month[5:]))[1]
    size = D(days) * D(288)
    samples, seen = [], set()
    for row in records(rows, size):
        fields(row, "id start slots mbps")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in seen:
            raise ValueError("采样 ID 无效或重复")
        seen.add(key)
        start = count(row["start"], "start")
        length = count(row["slots"], "slots")
        if start != len(samples) or not length or start + length > size:
            raise ValueError("采样须从 0 起连续有序且在月内")
        samples.extend([number(row["mbps"], "mbps")] * int(length))
    if len(samples) != size:
        raise ValueError("采样未覆盖整月")
    return samples


def tariff(rows):
    tiers = []
    lower = ZERO
    for i, row in enumerate(records(rows, 100), 1):
        fields(row, "upto_gb usd_per_gb")
        upper = row["upto_gb"]
        if (upper is None) != (i == len(rows)):
            raise ValueError("仅末档上限须为 null")
        if upper is not None:
            upper = number(upper, "upto_gb")
            if upper <= lower:
                raise ValueError("阶梯上限必须严格递增")
            lower = upper
        tiers.append((upper, number(row["usd_per_gb"], "usd_per_gb")))
    return tiers


def bill(samples, discard, tiers, commit, rate, extra):
    peak = sorted(samples, reverse=True)[int(discard)]
    gb = sum(samples, ZERO) * D(300) / D(8000)
    lower = total = ZERO
    for upper, price in tiers:
        end = min(upper, gb) if upper is not None else gb
        total += (end - lower) * price
        if end == gb:
            break
        lower = end
    over = max(ZERO, peak - commit)
    bandwidth = money(commit * rate + over * extra)
    traffic = money(total)
    mode = "TIE" if bandwidth == traffic else ("P95" if bandwidth < traffic else "TRAFFIC")
    return dict(gb=plain(gb), tb=plain(gb / D(1000)), p95_mbps=plain(peak),
                overage_mbps=plain(over), p95_usd=format(bandwidth, "f"),
                traffic_usd=format(traffic, "f"), recommend=mode,
                savings_usd=format(abs(bandwidth - traffic), "f"))


def cache_report(obj, gb, alerts):
    fields(obj, "hit_gb requests hit_requests shield_pct query_bust cookie_bust")
    hit = number(obj["hit_gb"], "hit_gb")
    requests = count(obj["requests"], "requests")
    hits = count(obj["hit_requests"], "hit_requests")
    shield = number(obj["shield_pct"], "shield_pct")
    if not gb or not requests or hit > gb or hits > requests or shield > HUNDRED:
        raise ValueError("总流量和请求须为正，命中或保护量不得越界")
    flags = (("query_bust", "查询串"), ("cookie_bust", "Cookie"))
    for key, _ in flags:
        if type(obj[key]) is not bool:
            raise ValueError(f"{key} 须为布尔值")
    if (not hits and hit) or (hits == requests and hit != gb):
        raise CacheConflict("请求与字节命中量冲突")
    for name, part, total in (("BYTE_CHR", hit, gb), ("REQUEST_CHR", hits, requests)):
        if part * HUNDRED < WARN * total:
            level = "CRITICAL" if part * HUNDRED < CRITICAL * total else "WARN"
            label = "字节命中率" if name == "BYTE_CHR" else "请求命中率"
            threshold = CRITICAL if level == "CRITICAL" else WARN
            alerts.append(dict(level=level, code=name, message=f"{label}低于拟议阈值 {threshold}%"))
    for key, label in flags:
        if obj[key]:
            alerts.append(dict(level="WARN", code=key.upper(), message=f"已标记{label}导致缓存失效"))
    origin = gb - hit
    saved = origin * shield / HUNDRED
    return dict(byte_chr_pct=pct(hit, gb), request_chr_pct=pct(hits, requests),
                origin_gb=plain(origin), shield_pct=plain(shield),
                saved_gb=plain(saved), protected_origin_gb=plain(origin - saved))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        fields(data, "month samples tiers commit_mbps commit_rate overage_rate cache burst")
        samples = telemetry(data["month"], data["samples"])
        size = D(len(samples))
        discard = size * D("0.05") // D(1)
        prices = (discard, tariff(data["tiers"]), number(data["commit_mbps"], "commit_mbps"),
                  number(data["commit_rate"], "commit_rate"), number(data["overage_rate"], "overage_rate"))
        base = bill(samples, *prices)
        alerts = []
        event = data["burst"]
        fields(event, "start slots multiplier")
        start = count(event["start"], "start")
        slots = count(event["slots"], "slots")
        multiplier = number(event["multiplier"], "multiplier")
        if not slots or start + slots > size or multiplier < D(1):
            raise ValueError("突发须在月内、时长为正且倍数至少为 1")
        cache = cache_report(data["cache"], D(base["gb"]), alerts)
        target = max(samples) * multiplier
        samples[int(start):int(start + slots)] = [target] * int(slots)
        projected = bill(samples, *prices)
        burst = dict(start=int(start), slots=int(slots), multiplier=plain(multiplier),
                     target_mbps=plain(target), exceeds_window=slots > discard,
                     p95_rises=D(projected["p95_mbps"]) > D(base["p95_mbps"]))
        for key in ("p95_usd", "traffic_usd"):
            burst["delta_" + key] = format(D(projected[key]) - D(base[key]), "f")
        if burst["p95_rises"]:
            alerts.append(dict(level="WARN", code="P95_RISE", message="突发后计费带宽上升，需复核保底与超额费"))
        return dict(policy="拟议 / PENDING_POLICY_PARAM",
                    disclaimer="仅为辅助试算工具，不构成最终审计结论，须按合同复核。",
                    month=data["month"], sample_count=int(size), dropped=int(discard),
                    grace_minutes=int(discard * D(5)), base=base, cache=cache,
                    burst=burst, projected=projected, alerts=alerts)


def build_demo_data():
    return dict(month="2026-06", samples=[dict(id="A", start=0, slots=8280, mbps=100),
                                         dict(id="B", start=8280, slots=360, mbps=200)],
                tiers=[dict(upto_gb=30000, usd_per_gb="0.04"), dict(upto_gb=None, usd_per_gb="0.03")],
                commit_mbps=100, commit_rate=10, overage_rate=15,
                cache=dict(hit_gb=16875, requests=1000000, hit_requests=850000,
                           shield_pct=40, query_bust=True, cookie_bust=False),
                burst=dict(start=0, slots=72, multiplier=5))


def render_markdown(r):
    c, b = r["cache"], r["burst"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数与阈值均为{r['policy']}。{r['month']} 共 {r['sample_count']} 点，"
             f"剔除最高 {r['dropped']} 点（{r['grace_minutes']} 分钟）。",
             "", "## 月账单对比（美元）", "",
             "|情景|流量 TB|P95 Mbps|超额 Mbps|带宽费|流量费|建议|节省|",
             "|---|---:|---:|---:|---:|---:|---|---:|"]
    for key, label in (("base", "基线"), ("projected", "突发")):
        row = r[key]
        mode = {"TRAFFIC": "流量", "P95": "带宽", "TIE": "持平"}[row["recommend"]]
        lines.append(f"|{label}|{row['tb']}|{row['p95_mbps']}|{row['overage_mbps']}|"
                     f"{row['p95_usd']}|{row['traffic_usd']}|{mode}|{row['savings_usd']}|")
    lines += ["", "## 缓存与回源", "",
              f"字节命中率 {c['byte_chr_pct']}%，请求命中率 {c['request_chr_pct']}%。"
              f"原始回源 {c['origin_gb']} GB，保护层削减 {c['shield_pct']}%（{c['saved_gb']} GB），"
              f"预计剩余回源 {c['protected_origin_gb']} GB。",
              "", "命中率按百分数四舍五入至最多六位小数。告警按舍入前的原值判定，显示值可能恰好等于阈值。",
              "", "## 突发模拟", "",
              f"从第 {b['start']} 号点起连续 {b['slots']} 点设为月最大值的 {b['multiplier']} 倍"
              f"（{b['target_mbps']} Mbps），{'超过' if b['exceeds_window'] else '未超过'}剔除窗口，"
              f"P95 {'上升' if b['p95_rises'] else '不变'}。"
              f"带宽费增加 {b['delta_p95_usd']} 美元，流量费增加 {b['delta_traffic_usd']} 美元。",
              "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=lambda token: number(token, "JSON 数值"),
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, OverflowError):
        print("[ERROR] 无法读取文件或输入超出处理范围", file=sys.stderr)
        return 1
    except CacheConflict as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
