#!/usr/bin/env python3
"""OpenTelemetry 指标、日志与链路月度预算审计。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "OpenTelemetry 指标高基数（Cardinality）爆炸、Trace 采样率与可观测性账单激增审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作预算辅助工具，假设标签组合全部活跃，非最终审计结论或实际账单。"
RISK = {"user_id", "request_id", "trace_id", "email", "url_path"}
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
LIMIT = D("1000000000000000")


def number(value, key, *, count=False, positive=False, maximum=LIMIT):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(raw)
    if n > maximum or n < ZERO or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    if count and n != n.to_integral_value():
        raise ValueError(f"{key} 必须是整数")
    return n.normalize() if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.:-]{0,127}", name):
        raise ValueError("指标或标签标识无效")
    return name


def parse_metrics(rows):
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("metrics 应为最多 1000 项的数组")
    result = {}
    for row in rows:
        fields(row, "id labels", "buckets target_buckets")
        name = identifier(row["id"])
        if name in result:
            raise ValueError("指标 ID 重复")
        labels = row["labels"]
        if not isinstance(labels, dict) or len(labels) > 32:
            raise ValueError("labels 应为最多 32 项的对象")
        factors = {}
        base = ONE
        for label, value in labels.items():
            identifier(label)
            if "buckets" in row and label == "le":
                raise ValueError("直方图不得重复计入 le")
            factors[label] = number(value, label, count=True, positive=True)
            base *= factors[label]
        if "buckets" in row:
            buckets = number(row["buckets"], "buckets", count=True, positive=True)
            target = buckets
            if "target_buckets" in row:
                target = number(row["target_buckets"], "target_buckets",
                                count=True, positive=True, maximum=buckets)
            # 经典直方图包含所有桶及 sum、count 两条序列。
            current, reduced = buckets + D(2), target + D(2)
        elif "target_buckets" in row:
            raise ValueError("target_buckets 缺少 buckets")
        else:
            current = reduced = ONE
        result[name] = dict(labels=factors, series=base * current,
                            multiplier=current, target=reduced)
    return result


def log_bill(rows, days):
    if not isinstance(rows, list) or len(rows) > 1000:
        raise ValueError("logs 应为最多 1000 项的数组")
    tiers = {}
    for row in rows:
        fields(row, "retention_days daily_gb usd_per_gb")
        retention = number(row["retention_days"], "retention_days", count=True, positive=True)
        if retention in tiers:
            raise ValueError("日志留存档位重复")
        gb = number(row["daily_gb"], "daily_gb") * days
        rate = number(row["usd_per_gb"], "usd_per_gb")
        tiers[retention] = dict(retention_days=retention, gb=gb, usd_per_gb=rate, usd=gb * rate)
    return list(tiers.values())


def remediate(metrics, total, fee):
    remaining = {name: row["series"] for name, row in metrics.items()}
    candidates = {(name, label): factor for name, row in metrics.items()
                  for label, factor in row["labels"].items() if factor > ONE}
    drops = []
    for _ in range(5):
        if not candidates:
            break

        def saving(pair):
            series = remaining[pair[0]]
            return series - series / candidates[pair]

        pair = min(candidates, key=lambda item: (-saving(item), item))
        name, label = pair
        delta = saving(pair)
        del candidates[pair]
        remaining[name] -= delta
        drops.append(dict(id=name, label=label, removed_series=delta,
                          saved_usd=fee(total) - fee(total - delta)))
        total -= delta
    final = sum((remaining[k] / m["multiplier"] * m["target"]
                 for k, m in metrics.items()), ZERO)
    return drops, total, final


def calculate(data):
    # 32 个至多 10^15 的标签，再乘桶数、指标数和单价，保留足够小数位。
    with localcontext(Context(prec=640, rounding=ROUND_HALF_UP)):
        return audit(data)


def audit(data):
    fields(data, "days compute_usd policy metrics logs traces")
    days = number(data["days"], "days", positive=True, count=True, maximum=D(31))
    compute = number(data["compute_usd"], "compute_usd", positive=True)
    p = data["policy"]
    fields(p, "metric_cap cluster_cap included_series usd_per_series warn_pct critical_pct")
    policy = {k: number(v, k, count=k.endswith("_cap") or k == "included_series",
                        positive=k.endswith("_cap")) for k, v in p.items()}
    if policy["warn_pct"] >= policy["critical_pct"]:
        raise ValueError("warn_pct 必须小于 critical_pct")

    def fee(series):
        return max(ZERO, series - policy["included_series"]) * policy["usd_per_series"]

    alerts = []

    def alert(code, detail, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, detail=detail))

    metrics = parse_metrics(data["metrics"])
    counts = []
    for name, row in metrics.items():
        risky = sorted(k for k in row["labels"] if k.lower() in RISK)
        counts.append(dict(id=name, series=row["series"], risky_labels=risky))
        if risky:
            alert("UNBOUNDED_LABEL", f"{name} 含高风险标签 {', '.join(risky)}")
        if row["series"] > policy["metric_cap"]:
            alert("METRIC_CAP", f"{name} 超过单指标上限")
    total = sum((m["series"] for m in counts), ZERO)
    if total > policy["cluster_cap"]:
        alert("CLUSTER_CAP", "集群活跃序列超过上限")
    logs = log_bill(data["logs"], days)
    logs_usd = sum((tier["usd"] for tier in logs), ZERO)
    t = data["traces"]
    fields(t, "mode daily_gb usd_per_gb error_pct head_pct tail_error_pct tail_ok_pct")
    mode = t["mode"]
    if mode not in ("head", "tail"):
        raise ValueError("mode 仅允许 head 或 tail")
    pct = {k: number(v, k, maximum=HUNDRED) for k, v in t.items() if k.endswith("_pct")}
    if pct["tail_error_pct"] < pct["tail_ok_pct"]:
        raise ValueError("尾采样错误保留率不得低于正常保留率")
    raw = number(t["daily_gb"], "daily_gb") * days
    rate = number(t["usd_per_gb"], "usd_per_gb")
    tail = (pct["error_pct"] * pct["tail_error_pct"] +
            (HUNDRED - pct["error_pct"]) * pct["tail_ok_pct"]) / HUNDRED
    plans = {}
    for key, sample in (("head", pct["head_pct"]), ("tail", tail)):
        gb = raw * sample / HUNDRED
        bill = logs_usd + fee(total) + gb * rate
        ratio = (bill * HUNDRED / compute).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        plans[key] = dict(sample_pct=sample, trace_gb=gb, trace_usd=gb * rate,
                          total_usd=bill, spend_pct=ratio)
    current = plans[mode]["total_usd"]
    for level in ("CRITICAL", "WARN"):
        if current * HUNDRED > compute * policy[level.lower() + "_pct"]:
            alert("SPEND_RATIO", "当前月费占计算费比例超过对应阈值", level)
            break
    drops, after, final = remediate(metrics, total, fee)
    optimized = fee(final) + logs_usd + plans["tail"]["trace_usd"]
    savings = dict(drops=drops, after_drop_series=after, final_series=final,
                   labels_usd=fee(total) - fee(after), buckets_usd=fee(after) - fee(final),
                   tail_usd=current - plans["tail"]["total_usd"],
                   optimized_usd=optimized, saved_usd=current - optimized)
    return dict(title=TITLE, policy_status=POLICY, disclaimer=NOTICE, policy=policy,
                days=days, compute_usd=compute, metrics=counts, active_series=total,
                overage_series=max(ZERO, total - policy["included_series"]), metric_usd=fee(total),
                logs=logs, log_gb=sum((tier["gb"] for tier in logs), ZERO), log_usd=logs_usd,
                mode=mode, raw_trace_gb=raw, plans=plans, savings=savings, alerts=alerts)


def plain(value):
    if isinstance(value, D):
        s = format(value, "f") if value else "0"
        return s.rstrip("0").rstrip(".") if "." in s else s
    if isinstance(value, dict):
        return {key: plain(v) for key, v in value.items()}
    if isinstance(value, list):
        return [plain(v) for v in value]
    return value


def markdown(r):
    p, s = r["policy"], r["savings"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 策略（{POLICY}）", "",
             f"单指标上限 {p['metric_cap']}，集群上限 {p['cluster_cap']}。"
             f"免费序列 {p['included_series']}，超额每条每月 {p['usd_per_series']} USD。",
             f"计算费 {r['compute_usd']} USD，预警 > {p['warn_pct']}%，严重 > {p['critical_pct']}%。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['detail']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 活跃序列", "", "|指标|序列数|风险标签|", "|---|---:|---|"]
    lines.extend(f"|{m['id']}|{m['series']}|{', '.join(m['risky_labels']) or '无'}|"
                 for m in r["metrics"])
    lines += ["", f"共 {r['active_series']} 条，超额 {r['overage_series']} 条，月费 {r['metric_usd']} USD。",
              "", f"## 月度账单（{r['days']} 天，USD）", "",
              f"日志 {r['log_gb']} GB，费用 {r['log_usd']}。原始链路 {r['raw_trace_gb']} GB，当前策略 {r['mode']}。", ""]
    lines.extend(f"- 留存 {t['retention_days']} 天，{t['gb']} GB × {t['usd_per_gb']} = {t['usd']}"
                 for t in r["logs"])
    lines += ["", "|策略|采样率|链路 GB|链路费|总月费|占计算费|", "|---|---:|---:|---:|---:|---:|"]
    for key, v in r["plans"].items():
        lines.append(f"|{key}|{v['sample_pct']}%|{v['trace_gb']}|{v['trace_usd']}|"
                     f"{v['total_usd']}|{v['spend_pct']}%|")
    lines += ["", "## 整改月节省（USD，负数表示增支）", ""]
    lines.extend(f"- 移除 {d['id']} 的 {d['label']}，减少 {d['removed_series']} 条，节省 {d['saved_usd']}"
                 for d in s["drops"])
    lines += ["", f"删标签后 {s['after_drop_series']} 条，节省 {s['labels_usd']}。"
              f"合并桶后 {s['final_series']} 条，再省 {s['buckets_usd']}。"
              f"采用尾采样节省 {s['tail_usd']}。", "",
              f"整改后月费 {s['optimized_usd']}，合计节省 **{s['saved_usd']}**。"]
    return "\n".join(lines)


def demo():
    return dict(days=30, compute_usd=8000,
                policy=dict(metric_cap=50000, cluster_cap=60000, included_series=4,
                            usd_per_series="0.004", warn_pct=10, critical_pct=25),
                metrics=[dict(id="queue_depth", labels=dict(zone=3, worker=4)),
                         dict(id="latency", labels=dict(user_id=2000, method=4, status=3),
                              buckets=10, target_buckets=4)],
                logs=[dict(retention_days=7, daily_gb=20, usd_per_gb="0.2"),
                      dict(retention_days=30, daily_gb=2, usd_per_gb="0.5")],
                traces=dict(mode="head", daily_gb=100, usd_per_gb="0.5", error_pct=2,
                            head_pct=20, tail_error_pct=100, tail_ok_pct=5))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("不接受科学计数或非有限数")
    return raw


def decode(source):
    return json.loads(source, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = plain(calculate(data))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
