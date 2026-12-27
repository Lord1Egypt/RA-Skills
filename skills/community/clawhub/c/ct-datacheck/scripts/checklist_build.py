#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
checklist_build.py -- CDE 指导原则 44 号（2026）E4/E8 合规核查清单
ct-datacheck 家族成员。本地、确定性、零依赖、零联网（B 档·不出域）。

锚定 ct-base references/cde_44_electronic_data_checklist.md（该文件为
CDE《药物临床试验计算机化系统和电子数据指导原则》2026 年第 44 号通告的
工程化解读，checklist 条目是审计指针而非法规原文）：

- E4「可穿戴/直采数据须携带元数据：设备版本、设备标识、固件版本、校准
      信息、数据来源方、时间戳」
      → 登记映射：ct-datacheck checklist item (upstream):
        verify metadata presence for device-sourced domains
- E8「基于风险的持续电子数据评审；周期性审计追踪评审以发现异常模式；
      元数据评审作为固定 QC 组件」
      → 登记映射：ct-datacheck (DC rules) + ct-statrev 构成评审层

设计原则（ct-base §17 反幻觉护栏 + §22.3 诚实分类）
──────────────────────────────────────────────────
- **不猜**：缺审计侧车 → UNAVAILABLE（明示补什么输入），不静默通过；
  设备域未检出元数据变量 → GAP（finding_class=gap），提示元数据可能
  承载于 EDC 元层 / design 域 / TS 参数，**不默认不合规**，人工确认。
- **确定性**：只依赖 stdlib；时间戳只认 ISO 8601。
- **只读**：不改动任何数据集与审计文件。

检查面
──────
  C44.E4.1  设备来源域元数据承载变量存在性（按域逐行：PASS/GAP/N-A）
  C44.E8.1  审计侧车可导出性与字段完整性（eventId 唯一 + 必填字段）
  C44.E8.2  周期性评审与异常模式检出（≥2 次运行：issue 数跃升 >2× 且
             绝对增量 >5 → WARNING 人工评审候选）

CLI
───
  python scripts/checklist_build.py --data out/sdtm --audit out/qc/audit_trail.json
  python scripts/checklist_build.py --data out/sdtm --preview

退出码：0 = 无 GAP/WARNING（UNAVAILABLE 不阻塞但需人工关注）；
        1 = 存在 GAP 或 WARNING；2 = 用法/输入错误。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from datetime import datetime

# ---------------------------------------------------------------- 常量

#: E4 设备来源域（SDTM 语义上由仪器/设备直采或强设备依赖的 Findings 域）。
#: 可用 --device-domains 覆盖（含自定义域，如 FA/DD）。
DEFAULT_DEVICE_DOMAINS = ["EG", "VS", "LB", "PC", "PP"]

#: E4 设备元数据承载变量名匹配（E4 明文列举项：版本/标识/固件/校准）。
#: 保守匹配——METHOD 等泛化词不纳入（方法≠设备元数据，避免假 PASS）。
DEFAULT_METADATA_VAR_RE = r"DEV|MODEL|FIRM|CALIB|SERIAL|SENSOR|IDENT|VERSION"

#: E8.1 审计事件必填字段子集（对齐 ct-base assets/audit_event.schema.json
#: 的 required 核心项；清单层面只验可导出性与最小完整性）。
AUDIT_REQUIRED_FIELDS = ["eventId", "timestamp", "actorId", "actorType",
                         "action", "entity", "verdict"]

#: E8.2 异常增长判定阈值（比率 >2× 且绝对增量 >5 条才报，避免噪声）。
ANOMALY_RATIO = 2.0
ANOMALY_ABS_DELTA = 5

_ISO_PREFIX_RE = re.compile(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?")


# ---------------------------------------------------------------- 工具


def parse_iso_datetime(value):
    """解析 ISO 8601 时间戳；失败返回 None（只认 datetime.fromisoformat 可解的子集）。"""
    if not value:
        return None
    s = str(value).strip()
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        m = _ISO_PREFIX_RE.match(s)
        if not m:
            return None
        y, mo, d = m.groups()
        try:
            return datetime(int(y), int(mo) if mo else 1, int(d) if d else 1)
        except ValueError:
            return None


def _load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _safe_path(p, label):
    if not re.match(r"^[A-Za-z0-9_./:\\\-~\s一-龥]+$", p or ""):
        sys.exit("[拒绝] {} 路径含非法字符：{}".format(label, p))
    return p


def _row(item_id, requirement, check, scope, status, evidence="", note="",
         finding_class=None):
    return {
        "item_id": item_id,
        "section": "E4 电子数据生命周期·设备元数据" if item_id.startswith("C44.E4")
                   else "E8 电子数据生命周期·持续评审与审计追踪",
        "requirement": requirement,
        "check": check,
        "scope": scope,
        "status": status,          # PASS / GAP / WARNING / UNAVAILABLE / N-A
        "finding_class": finding_class or "",   # gap = 需人工判读
        "evidence": evidence,
        "note": note,
    }


# ---------------------------------------------------------------- 检查面


def check_e4_metadata(datasets, device_domains, metadata_re):
    """C44.E4.1：设备来源域元数据承载变量存在性。

    逐 configured 设备域返回一行：
    - 域不存在            → N-A
    - 检出元数据变量       → PASS（证据：变量名与行数）
    - 域在、无元数据变量   → GAP（finding_class=gap；不默认不合规）
    """
    rows = []
    req = ("可穿戴/直采数据须携带元数据：设备版本、设备标识、固件版本、"
           "校准信息、数据来源方、时间戳")
    for dom in device_domains:
        dom = dom.upper()
        records = datasets.get(dom)
        if not records:
            rows.append(_row(
                "C44.E4.1", req, "设备来源域元数据承载变量存在性", dom, "N-A",
                evidence="域 {} 不在本次数据集中".format(dom),
                note="该域无数据，无需核查；如研究含该类采集请确认域已导出"))
            continue
        hits = []
        for col in records[0].keys():
            if metadata_re.search(col or ""):
                hits.append(col)
        if hits:
            rows.append(_row(
                "C44.E4.1", req, "设备来源域元数据承载变量存在性", dom, "PASS",
                evidence="{} 行；元数据变量：{}".format(len(records), ", ".join(sorted(hits))),
                note="检出了元数据承载变量；具体内容（版本号/固件/校准）是否完整需人工抽核"))
        else:
            rows.append(_row(
                "C44.E4.1", req, "设备来源域元数据承载变量存在性", dom, "GAP",
                evidence="{} 行；未检出匹配 {} 的变量".format(
                    len(records), metadata_re.pattern),
                finding_class="gap",
                note="E4 元数据可能承载于 EDC 元层 / design 域 / TS 参数而非 Findings 域——"
                     "请人工确认承载位置与完整性，本核查不默认不合规"))
    return rows


def check_e8_audit_trail(audit_events):
    """C44.E8.1：审计侧车可导出性 + 事件必填字段完整性 + eventId 唯一性。"""
    req = ("审计追踪强制：计算机生成、带时间戳，记录原值/新值/操作人/时间/原因，"
           "可导出为动态文件，留存期与源数据一致")
    if audit_events is None:
        return [_row("C44.E8.1", req, "审计侧车可导出性与字段完整性", "audit_trail",
                     "UNAVAILABLE", evidence="未读到审计事件",
                     note="请先运行 datacheck / monitor 生成 audit_trail.json，"
                          "再用 --audit 指向该文件重跑本清单")]
    rows = []
    seen_ids = {}
    n_bad = 0
    for idx, ev in enumerate(audit_events):
        missing = [f for f in AUDIT_REQUIRED_FIELDS if not ev.get(f)]
        eid = ev.get("eventId", "")
        dup = bool(eid) and eid in seen_ids
        if eid:
            seen_ids[eid] = idx
        if missing or dup:
            n_bad += 1
            detail = []
            if missing:
                detail.append("缺字段：" + ", ".join(missing))
            if dup:
                detail.append("eventId 重复（首次出现于第 {} 条）".format(seen_ids.get(eid)))
            rows.append(_row(
                "C44.E8.1", req, "审计侧车可导出性与字段完整性",
                "audit_trail[{}]".format(idx), "GAP",
                evidence="; ".join(detail), finding_class="gap",
                note="审计事件字段不完整或 eventId 重复——电子数据可归因性受损，须人工修复"))
    if n_bad == 0:
        rows.insert(0, _row(
            "C44.E8.1", req, "审计侧车可导出性与字段完整性", "audit_trail", "PASS",
            evidence="{} 条事件；eventId 唯一；必填字段齐全".format(len(audit_events)),
            note="机器可读审计侧车就位（append-only JSON）；内容与原值/新值级审计追踪"
                 "的等价性依赖上层 EDC 系统，本核查只验证本地产物形态"))
    return rows


def check_e8_periodic_review(audit_events):
    """C44.E8.2：周期性评审节奏与异常模式检出（issue 数跃升候选）。"""
    req = ("基于风险的持续电子数据评审；周期性审计追踪评审以发现异常模式；"
           "元数据评审作为固定 QC 组件")
    if audit_events is None:
        return [_row("C44.E8.2", req, "周期性评审与异常模式检出", "run-over-run",
                     "UNAVAILABLE", evidence="未读到审计事件",
                     note="需 ≥2 次运行的 audit_trail.json 才能评审趋势")]
    dated = []
    for ev in audit_events:
        out = ev.get("outputSnapshot") or {}
        n = out.get("issue_count")
        ts = parse_iso_datetime(ev.get("timestamp"))
        if n is None or ts is None:
            continue
        dated.append((ts, n, ev.get("action", "")))
    dated.sort(key=lambda x: x[0])
    if len(dated) < 2:
        return [_row("C44.E8.2", req, "周期性评审与异常模式检出", "run-over-run",
                     "UNAVAILABLE",
                     evidence="仅 {} 次带 issue_count 的运行记录".format(len(dated)),
                     note="CDE44 E8 要求周期性评审——累计 ≥2 次运行后本项可评")]
    rows = []
    n_anom = 0
    for i in range(1, len(dated)):
        ts_prev, n_prev, _ = dated[i - 1]
        ts_cur, n_cur, action = dated[i]
        gap_days = (ts_cur - ts_prev).total_seconds() / 86400.0
        delta = n_cur - n_prev
        evidence = "{}→{}：issue {}→{}（Δ={:+d}，间隔 {:.1f} 天）".format(
            action, ts_cur.date().isoformat(), n_prev, n_cur, delta, gap_days)
        if n_prev > 0 and n_cur >= n_prev * ANOMALY_RATIO and delta > ANOMALY_ABS_DELTA:
            n_anom += 1
            rows.append(_row(
                "C44.E8.2", req, "周期性评审与异常模式检出",
                "run-over-run[{}]".format(i), "WARNING",
                evidence=evidence, finding_class="gap",
                note="issue 数跃升 >{:.0f}× 且增量 >{}——异常模式候选："
                     "可能是真实数据质量恶化、规则变更或新批次入库，须人工评审归因".format(
                         ANOMALY_RATIO, ANOMALY_ABS_DELTA)))
        else:
            rows.append(_row(
                "C44.E8.2", req, "周期性评审与异常模式检出",
                "run-over-run[{}]".format(i), "PASS",
                evidence=evidence,
                note="环比平稳（或跃升有明确批次原因）"))
    if n_anom == 0 and len(rows) == 1:
        pass
    return rows


def run_checklist(datasets, audit_events=None, device_domains=None,
                  metadata_var_re=None):
    """执行 E4/E8 全部检查面，返回 checklist 行列表。"""
    device_domains = device_domains or DEFAULT_DEVICE_DOMAINS
    if metadata_var_re is None:
        metadata_var_re = re.compile(DEFAULT_METADATA_VAR_RE, re.I)
    rows = []
    rows.extend(check_e4_metadata(datasets, device_domains, metadata_var_re))
    if audit_events is not None:
        rows.extend(check_e8_audit_trail(audit_events))
    else:
        rows.extend(check_e8_audit_trail(None))
    rows.extend(check_e8_periodic_review(audit_events))
    return rows


# ---------------------------------------------------------------- 报告

_STATUS_ORDER = ["PASS", "GAP", "WARNING", "UNAVAILABLE", "N-A"]


def render_markdown(rows, datasets_meta):
    lines = ["# CDE 44 号指导原则（2026）E4/E8 合规核查清单", ""]
    lines.append("> ct-datacheck `--cde44-checklist` 产出；锚定 "
                 "ct-base `references/cde_44_electronic_data_checklist.md`"
                 "（工程化解读，非法规原文）。仅覆盖 ct-datacheck 负责条目："
                 "E4 设备元数据 / E8 持续评审与审计追踪。")
    lines.append("")
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in _STATUS_ORDER}
    lines.append("## 汇总")
    lines.append("")
    lines.append("- 数据集域：{}".format(", ".join(sorted(datasets_meta)) or "（空）"))
    lines.append("- " + "｜".join("{} {}".format(s, counts[s]) for s in _STATUS_ORDER))
    lines.append("- 退出码语义：0=无 GAP/WARNING｜1=存在 GAP/WARNING"
                 "（UNAVAILABLE 不阻塞，但需人工关注）")
    lines.append("")
    lines.append("## 明细")
    lines.append("")
    lines.append("| 条目 | 范围 | 状态 | 证据 | 说明 |")
    lines.append("|---|---|---|---|---|")
    for r in rows:
        lines.append("| {} | {} | **{}** | {} | {} |".format(
            r["item_id"], r["scope"], r["status"],
            r["evidence"].replace("|", "\\|"), r["note"].replace("|", "\\|")))
    lines.append("")
    lines.append("## 后续动作")
    lines.append("")
    n_action = sum(1 for r in rows if r["status"] in ("GAP", "WARNING"))
    n_unavail = counts["UNAVAILABLE"]
    if n_action:
        lines.append("- GAP/WARNING 共 {} 行 → 人工评审（finding_class=gap，"
                     "不默认不合规，确认后闭环并留存结论）".format(n_action))
    if n_unavail:
        lines.append("- UNAVAILABLE 共 {} 行 → 按行内 note 补齐输入后重跑".format(n_unavail))
    if not n_action and not n_unavail:
        lines.append("- 全部 PASS/N-A；下次数据批次或审计事件新增后重跑本清单。")
    lines.append("")
    lines.append("> 本清单只读本地数据与审计产物，不替代监管检查；"
                 "提交关键结论前请核对 CDE 通告原文。")
    return "\n".join(lines)


# ---------------------------------------------------------------- CLI


def _load_audit(path):
    if not path:
        return None
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            loaded = json.load(f)
    except (OSError, ValueError):
        return None
    if isinstance(loaded, list):
        return loaded
    return None


def _load_datasets(data_dir):
    datasets = {}
    for fn in sorted(os.listdir(data_dir)):
        if not fn.lower().endswith(".csv"):
            continue
        base = fn[:-4].lower()
        dom = base[5:].upper() if base.startswith("sdtm_") else base.upper()
        datasets[dom] = _load_csv(os.path.join(data_dir, fn))
    return datasets


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="ct-datacheck CDE 44 号（2026）E4/E8 合规核查清单（B 档·不出域）")
    ap.add_argument("--data", help="含各域 CSV 的目录（文件名即域名，如 eg.csv / dm.csv）")
    ap.add_argument("--audit", help="audit_trail.json 路径（可选；缺省记 UNAVAILABLE）",
                    default=None)
    ap.add_argument("--device-domains",
                    help="设备来源域列表，逗号分隔（默认 {}）".format(
                        ",".join(DEFAULT_DEVICE_DOMAINS)), default=None)
    ap.add_argument("--metadata-vars",
                    help="设备元数据变量名匹配正则（默认 {}）".format(
                        DEFAULT_METADATA_VAR_RE), default=None)
    ap.add_argument("--out", default="out/cde44", help="输出目录（CWD 内）")
    ap.add_argument("--preview", action="store_true", help="仅打印概要，不写文件")
    args = ap.parse_args(argv)

    if not args.data:
        ap.error("--data 为必填")

    _safe_path(args.data, "data")
    _safe_path(args.out, "out")
    if args.audit:
        _safe_path(args.audit, "audit")

    device_domains = ([d.strip().upper() for d in args.device_domains.split(",")
                       if d.strip()] if args.device_domains else None)
    try:
        metadata_re = re.compile(args.metadata_vars or DEFAULT_METADATA_VAR_RE, re.I)
    except re.error as e:
        print("ERROR --metadata-vars 正则无法编译：{}".format(e), file=sys.stderr)
        return 2

    if os.path.isdir(args.data):
        datasets = _load_datasets(args.data)
    else:
        dom = os.path.splitext(os.path.basename(args.data))[0].upper()
        dom = dom[5:] if dom.startswith("SDTM_") else dom
        datasets = {dom: _load_csv(args.data)}
    if not datasets:
        print("ERROR 未读到任何数据集", file=sys.stderr)
        return 2

    audit_events = _load_audit(args.audit) if args.audit else None
    rows = run_checklist(datasets, audit_events, device_domains, metadata_re)

    counts = {s: sum(1 for r in rows if r["status"] == s) for s in _STATUS_ORDER}
    print("[CDE44 清单] 域 {} | {}".format(
        sorted(datasets.keys()),
        "｜".join("{} {}".format(s, counts[s]) for s in _STATUS_ORDER)))
    for r in rows:
        if r["status"] in ("GAP", "WARNING"):
            print("  {} {} [{}] {}".format(r["status"], r["item_id"],
                                           r["scope"], r["note"][:60]))

    n_block = counts["GAP"] + counts["WARNING"]
    if args.preview:
        return 1 if n_block else 0

    os.makedirs(args.out, exist_ok=True)
    csv_path = os.path.join(args.out, "cde44_checklist.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["item_id", "section", "requirement",
                                          "check", "scope", "status",
                                          "finding_class", "evidence", "note"])
        w.writeheader()
        w.writerows(rows)
    json_path = os.path.join(args.out, "cde44_checklist.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"artifact": "cde44_checklist", "rows": rows,
                   "counts": counts, "datasets": sorted(datasets)},
                  f, ensure_ascii=False, indent=2)
    md_path = os.path.join(args.out, "cde44_checklist.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(render_markdown(rows, datasets))
    print("[完成] {} / {} / {}".format(csv_path, json_path, md_path))
    return 1 if n_block else 0


if __name__ == "__main__":
    sys.exit(main())
