#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
monitor_build.py -- 临床试验监查支持引擎（CRA 面向 · SDV/SDR + AE 时效 + LPLV）
ct-datacheck 家族成员。本地、确定性、零依赖、零联网（B 档·不出域）。

来源：2026-10-17 ct-update SkillHub 竞品扫描——CRA 监查执行层已被外部技能占据
（`user_431f2b4a` CRA 全能助手 / `user_a614173f` SDV-SDR 九环节），而 ct-* 链条
（protocol→sdtm→datacheck→analysis→tlf→csr）全在纸面与数据侧，运营执行层空白。
决策：**不新建技能**，在 ct-datacheck 内加 `--monitor-mode` 子模式——SDV/SDR 与
数据核查同层（同一份受试者级数据、同一份 B 档安全模型），受众差异用子命令隔离。

与既有引擎的分工（避免重复造轮子）
─────────────────────────────────
· `datacheck_build.py`  按规则跑数据质控（DM 视角：问题清单）
· `domain_checks.py`    域结构自检（CDISC 形态）
· `monitor_build.py`   **监查视角**：把同一份数据转成 CRA 可执行的
                      SDV 清单 / SDR 九环节 / AE 时效 / LPLV——只读数据集，
                      不做任何数据修改。

检查面（确定性、纯本地）
──────────────────────
  MN.001 sae_24h_timeliness   SAE 24h 报告时效（需 --sae-log；缺日志则明确"无法核查"）
  MN.002 sae_onset_missing    SAE 记录缺起病日期（时效无从谈起 → Error）
  MN.003 lplv                  末例末次访视（LPLV）计算 + 入组收口状态
  MN.004 sdv_critical_missing  SDV 关键字段缺失（AE/LB/VS/EX 的关键字段）
  MN.005 sdr_nine_stages       SDR 九环节报告骨架（数据可推导项自动填充）

设计原则（ct-base §17 反幻觉护栏 + §5 安全模型）
────────────────────────────────────────────
· **不猜**：时效计算只能用数据里真实存在的日期；缺字段 → 显式"无法核查"，
  绝不脑补默认值。
· **确定性**：只依赖 stdlib；日期解析只认 ISO 8601 前缀（YYYY[-MM[-DD[Thh:mm]]]）；
  `--as-of` 固定参考日期保证测试可复现。
· **离线**：无任何网络调用；受试者级数据不外传至不可控第三方。

CLI
───
  python scripts/monitor_build.py --data out/sdtm --out out/monitor
  python scripts/monitor_build.py --data out/sdtm --sae-log sae_report_log.csv --as-of 2026-10-17

退出码：0 = 无 ERROR；1 = 存在 ERROR；2 = 用法/输入错误。
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from datetime import date, datetime

# ---------------------------------------------------------------- 常量

#: SAE 24h 报告时限（ICH-GCP E6(R2) 4.11：研究者应立即报告 SAE；通行 SOP 为 24h）
SAE_REPORT_DEADLINE_HOURS = 24

#: SDV 关键字段（按域）：缺失即进 SDV 核查队列（监查核查优先级最高的字段）
SDV_CRITICAL_VARS = {
    "AE": ["AESER", "AESTDTC", "AEDECOD"],
    "LB": ["LBTESTCD", "LBORRES", "LBDTC"],
    "VS": ["VSTESTCD", "VSORRES", "VSDTC"],
    "EX": ["EXTRT", "EXDOSE", "EXSTDTC"],
}

#: LPLV 候选日期变量（按优先级：先 DM 参考期，后各域记录日期）
LPLV_DATE_VARS = {
    "DM": ["RFENDTC", "RFSTDTC"],
    "EX": ["EXENDTC", "EXSTDTC"],
    "AE": ["AEENDTC", "AESTDTC"],
    "LB": ["LBDTC"],
    "VS": ["VSDTC"],
    "DS": ["DSSTDTC"],
}

#: SDR 九环节（源数据评审）
SDR_STAGES = [
    ("S1", "受试者身份与知情同意核对",
     "USUBJID/SUBJID 与源文件一致；ICF 签署日期先于任何研究程序",
     "data"),
    ("S2", "访视时间窗核对",
     "各访视实际日期在方案窗口内；超窗记录为方案违背候选",
     "data"),
    ("S3", "源数据核对（病历/实验室/影像）",
     "CRF 录入值与原始报告一致（本报告只定位待核字段，不替代核对本身）",
     "data"),
    ("S4", "入排标准符合性核对",
     "入选/排除均满足；转 ct-eligibility 跑结构化机检",
     "manual"),
    ("S5", "合并用药核对",
     "CM 记录完整（名称/剂量/起止）；禁用药冲突 → 转 ct-datacheck 主流程",
     "data"),
    ("S6", "不良事件/SAE 核对",
     "AE 与病历一致；SAE 报告时效见 MN.001/MN.002",
     "data"),
    ("S7", "方案违背核对",
     "超窗/漏访/违禁用药汇总为方案违背清单（PD）",
     "data"),
    ("S8", "数据质疑与解答核对",
     "Query 清单已闭环；未闭环项转 DM 团队",
     "manual"),
    ("S9", "监查报告提交与跟进",
     "本报告 + SDV 清单 + 待办事项归档；跟进项设定关闭期限",
     "manual"),
]

_ISO_DATE_RE = re.compile(
    r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?(?:[T ](\d{2}):(\d{2}))?")


# ---------------------------------------------------------------- 工具


def parse_iso_prefix(value):
    """解析 ISO 8601 前缀，返回 date 或 None（只认 YYYY[-MM[-DD[Thh:mm]]]）。"""
    if not value:
        return None
    m = _ISO_DATE_RE.match(str(value).strip())
    if not m:
        return None
    y, mo, d, hh, mm = m.groups()
    try:
        return date(int(y), int(mo) if mo else 1, int(d) if d else 1)
    except ValueError:
        return None


def parse_iso_datetime(value):
    """解析到 datetime（秒级不足时补 00）；失败返回 None。"""
    if not value:
        return None
    m = _ISO_DATE_RE.match(str(value).strip())
    if not m:
        return None
    y, mo, d, hh, mm = m.groups()
    try:
        return datetime(int(y), int(mo) if mo else 1, int(d) if d else 1,
                        int(hh) if hh else 0, int(mm) if mm else 0)
    except ValueError:
        return None


def is_blank(v):
    return v is None or str(v).strip() == ""


def _load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _safe_path(p, label):
    if not re.match(r"^[A-Za-z0-9_./:\\\-~\s一-龥]+$", p or ""):
        sys.exit(f"[拒绝] {label} 路径含非法字符：{p}")
    return p


# ---------------------------------------------------------------- 检查面


def check_sae_onset_missing(datasets):
    """MN.002：SAE 记录缺起病日期 → 时效无从谈起。返回 issues 列表。"""
    issues = []
    for r in datasets.get("AE", []):
        if str(r.get("AESER", "")).strip().upper() != "Y":
            continue
        if is_blank(r.get("AESTDTC", "")):
            issues.append({
                "rule_id": "MN.002", "severity": "Error",
                "domain": "AE", "usubjid": r.get("USUBJID", ""),
                "variable": "AESTDTC",
                "message": "SAE 记录缺起病日期（AESTDTC），24h 报告时效无法核查",
            })
    return issues


def check_sae_timeliness(datasets, sae_log, as_of=None):
    """MN.001：SAE 24h 报告时效。

    需要 --sae-log（CSV：USUBJID, AESTDTC, RPTDTC）。日志缺失或某条缺
    RPTDTC 时显式记 'UNAVAILABLE'，不静默通过、不脑补。
    """
    issues = []
    sae_rows = [r for r in datasets.get("AE", [])
                if str(r.get("AESER", "")).strip().upper() == "Y"]

    if not sae_log:
        return issues, {
            "status": "UNAVAILABLE",
            "note": "未提供 --sae-log（SAE 报告日志），MN.001 无法核查；"
                    "请提供含 USUBJID/AESTDTC/RPTDTC 的 CSV",
            "n_sae": len(sae_rows),
        }

    log_index = {}
    for row in sae_log:
        log_index.setdefault(row.get("USUBJID", ""), []).append(row)

    n_checked = n_breach = n_unavail = 0
    for r in sae_rows:
        uid = r.get("USUBJID", "")
        onset = parse_iso_datetime(r.get("AESTDTC", ""))
        entries = log_index.get(uid, [])
        report_dt = None
        for e in entries:
            report_dt = parse_iso_datetime(e.get("RPTDTC", ""))
            if report_dt:
                break
        if onset is None or report_dt is None:
            n_unavail += 1
            issues.append({
                "rule_id": "MN.001", "severity": "Warning",
                "domain": "AE", "usubjid": uid, "variable": "AESTDTC/RPTDTC",
                "message": "SAE 时效无法核查：缺 AESTDTC 或报告日志中无对应 RPTDTC",
            })
            continue
        n_checked += 1
        gap_h = (report_dt - onset).total_seconds() / 3600.0
        if gap_h > SAE_REPORT_DEADLINE_HOURS:
            n_breach += 1
            issues.append({
                "rule_id": "MN.001", "severity": "Error",
                "domain": "AE", "usubjid": uid, "variable": "RPTDTC",
                "message": f"SAE 报告超时：起病→报告 {gap_h:.1f}h > {SAE_REPORT_DEADLINE_HOURS}h",
            })
    return issues, {
        "status": "CHECKED", "n_sae": len(sae_rows), "n_checked": n_checked,
        "n_breach": n_breach, "n_unavailable": n_unavail,
    }


def compute_lplv(datasets, as_of=None):
    """MN.003：末例末次访视（LPLV）+ 入组收口状态。

    LPLV = 全部受试者中「末次研究相关日期」的最大值（DM.RFENDTC 优先，
    依次回退 EX/AE/LB/VS/DS 的记录日期）。部分日期（YYYY / YYYY-MM）
    参与比较但报告中标注精度。
    """
    latest = None
    latest_var = None
    latest_precision = None
    per_subject = {}

    for domain, vars_ in LPLV_DATE_VARS.items():
        for r in datasets.get(domain, []):
            uid = r.get("USUBJID", "")
            for var in vars_:
                raw = r.get(var, "")
                if is_blank(raw):
                    continue
                d = parse_iso_prefix(raw)
                if d is None:
                    continue
                cur = per_subject.get(uid)
                if cur is None or d > cur[0]:
                    per_subject[uid] = (d, domain, var)
                if latest is None or d > latest:
                    latest, latest_var = d, f"{domain}.{var}"
                    s = str(raw).strip()
                    latest_precision = "day" if len(s) >= 10 else ("month" if len(s) >= 7 else "year")

    if latest is None:
        return {"status": "UNAVAILABLE",
                "note": "数据集中无可用研究日期（RFENDTC/EXENDTC/… 全缺）"}

    as_of = as_of or date.today()
    days_since = (as_of - latest).days
    if days_since < 0:
        closure = "FUTURE_DATE"
        note = "LPLV 晚于参考日期——请检查 --as-of 或数据日期录入"
    elif days_since <= 90:
        closure = "ACTIVE"
        note = "90 天内有访视活动，入组/随访仍在进行"
    else:
        closure = "LIKELY_CLOSED"
        note = "超过 90 天无访视记录，入组可能已收口（需与中心确认）"

    return {
        "status": "OK",
        "lplv": latest.isoformat(),
        "lplv_source_var": latest_var,
        "precision": latest_precision,
        "as_of": as_of.isoformat(),
        "days_since_lplv": days_since,
        "closure_status": closure,
        "note": note,
        "n_subjects_with_dates": len(per_subject),
    }


def build_sdv_checklist(datasets):
    """MN.004：SDV 关键字段缺失 → 核查队列（CSV 行）。"""
    rows = []
    for domain, crit_vars in SDV_CRITICAL_VARS.items():
        for r in datasets.get(domain, []):
            for var in crit_vars:
                if var in r and is_blank(r.get(var, "")):
                    rows.append({
                        "rule_id": "MN.004", "severity": "Error",
                        "domain": domain, "usubjid": r.get("USUBJID", ""),
                        "variable": var,
                        "message": f"SDV 关键字段缺失（{domain}.{var}），须源数据核查",
                    })
    return rows


def build_sdr_report(datasets, mn002, mn003, sdv_rows, mn001_summary):
    """MN.005：SDR 九环节报告（数据可推导项自动填充，其余标 manual）。"""
    n_subjects = len({r.get("USUBJID", "") for d in datasets.values() for r in d})
    n_ae = len(datasets.get("AE", []))
    n_sae = sum(1 for r in datasets.get("AE", [])
                if str(r.get("AESER", "")).strip().upper() == "Y")
    n_cm = len(datasets.get("CM", []))
    auto = {
        "S1": f"受试者 {n_subjects} 名（按 USUBJID 去重）",
        "S2": "访视日期核对需方案窗口定义（转 ct-protocol 时间窗表）",
        "S3": f"SDV 待核字段 {len(sdv_rows)} 处（见 sdv_checklist.csv）",
        "S4": "入排符合性 → ct-eligibility validate",
        "S5": f"CM 记录 {n_cm} 条",
        "S6": f"AE {n_ae} 条，其中 SAE {n_sae} 条；"
              f"时效：{mn001_summary.get('status')}"
              f"（超时 {mn001_summary.get('n_breach', '—')} 条）",
        "S7": "方案违背清单需结合方案时间窗（本报告不含推导）",
        "S8": "Query 闭环状态不在本数据集内",
        "S9": "提交本报告 + sdv_checklist.csv + 待办清单",
    }
    stages = []
    for code, title, guidance, kind in SDR_STAGES:
        stages.append({
            "stage": code, "title": title, "guidance": guidance,
            "auto_finding": auto.get(code, ""), "kind": kind,
        })
    return {
        "n_subjects": n_subjects, "n_ae": n_ae, "n_sae": n_sae,
        "lplv": mn003.get("lplv") if mn003.get("status") == "OK" else None,
        "stages": stages,
    }


# ---------------------------------------------------------------- 报告


def _render_markdown(issues, summaries):
    lines = ["# 监查支持报告（ct-datacheck --monitor-mode）", ""]
    lplv = summaries.get("MN.003", {})
    sae = summaries.get("MN.001", {})
    lines.append(f"- LPLV：{lplv.get('lplv', 'N/A')}"
                 f"（源 {lplv.get('lplv_source_var', '—')}，精度 {lplv.get('precision', '—')}）"
                 f"｜收口状态：{lplv.get('closure_status', 'N/A')}")
    lines.append(f"- SAE 时效：{sae.get('status', 'N/A')}"
                 f"｜超时 {sae.get('n_breach', '—')} / 已核 {sae.get('n_checked', '—')}")
    n_err = sum(1 for i in issues if i["severity"] == "Error")
    n_warn = sum(1 for i in issues if i["severity"] == "Warning")
    lines.append(f"- issue 合计 {len(issues)}（Error={n_err} Warning={n_warn}）")
    lines.append("")
    if issues:
        lines.append("## Issue 清单")
        lines.append("")
        lines.append("| 规则 | 严重级 | 域 | 受试者 | 变量 | 说明 |")
        lines.append("|---|---|---|---|---|---|")
        for i in issues:
            lines.append(f"| {i['rule_id']} | {i['severity']} | {i['domain']} "
                         f"| {i['usubjid']} | {i['variable']} | {i['message']} |")
    else:
        lines.append("未发现 ERROR/Warning 级 issue。")
    lines.append("")
    lines.append("## SDR 九环节")
    lines.append("")
    for st in summaries.get("MN.005", {}).get("stages", []):
        lines.append(f"- **{st['stage']} {st['title']}**（{st['kind']}）：{st['auto_finding']}")
    lines.append("")
    lines.append("> 本报告只读数据集、定位待核项，不替代 CRA 的源数据核查本身；"
                 "受试者级数据全程本地。")
    return "\n".join(lines)


def run_monitor(datasets, sae_log=None, as_of=None):
    """执行全部 MN 检查面，返回 (issues, summaries)。"""
    issues = []
    mn002 = check_sae_onset_missing(datasets)
    issues.extend(mn002)
    mn001_issues, mn001_summary = check_sae_timeliness(datasets, sae_log, as_of)
    issues.extend(mn001_issues)
    mn003 = compute_lplv(datasets, as_of)
    sdv_rows = build_sdv_checklist(datasets)
    issues.extend(sdv_rows)
    mn005 = build_sdr_report(datasets, mn002, mn003, sdv_rows, mn001_summary)
    summaries = {"MN.001": mn001_summary, "MN.002": {"n_missing_onset": len(mn002)},
                 "MN.003": mn003, "MN.004": {"n_sdv_rows": len(sdv_rows)},
                 "MN.005": mn005}
    return issues, summaries


# ---------------------------------------------------------------- CLI


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="ct-datacheck 监查支持模式（SDV/SDR + AE 时效 + LPLV · B 档·不出域）")
    ap.add_argument("--data", help="含各域 CSV 的目录（文件名即域名，如 ae.csv / dm.csv）")
    ap.add_argument("--sae-log", help="SAE 报告日志 CSV（USUBJID,AESTDTC,RPTDTC），可选")
    ap.add_argument("--as-of", help="参考日期 YYYY-MM-DD（默认今天；测试时固定以保证可复现）")
    ap.add_argument("--out", default="out/monitor", help="输出目录（CWD 内）")
    ap.add_argument("--preview", action="store_true", help="仅打印概要，不写文件")
    args = ap.parse_args(argv)

    if not args.data:
        ap.error("--data 为必填")

    _safe_path(args.data, "data")
    _safe_path(args.out, "out")
    if args.sae_log:
        _safe_path(args.sae_log, "sae-log")

    as_of = None
    if args.as_of:
        as_of = parse_iso_prefix(args.as_of)
        if as_of is None:
            print(f"ERROR --as-of 日期无法解析：{args.as_of}", file=sys.stderr)
            return 2

    # 读数据集（文件名 → 域名）
    datasets = {}
    if os.path.isdir(args.data):
        for fn in sorted(os.listdir(args.data)):
            if not fn.lower().endswith(".csv"):
                continue
            dom = os.path.splitext(fn)[0].upper()
            if dom.startswith("SDTM_"):
                dom = dom[5:]
            datasets[dom] = _load_csv(os.path.join(args.data, fn))
    else:
        dom = os.path.splitext(os.path.basename(args.data))[0].upper()
        datasets[dom] = _load_csv(args.data)

    if not datasets:
        print("ERROR 未读到任何数据集", file=sys.stderr)
        return 2

    sae_log = _load_csv(args.sae_log) if args.sae_log else None
    issues, summaries = run_monitor(datasets, sae_log, as_of)

    n_err = sum(1 for i in issues if i["severity"] == "Error")
    n_warn = sum(1 for i in issues if i["severity"] == "Warning")
    lplv = summaries["MN.003"]
    sae = summaries["MN.001"]

    print(f"[监查概要] 域 {sorted(datasets.keys())} | issue {len(issues)} "
          f"(Error={n_err} Warning={n_warn})")
    print(f"  MN.001 SAE 时效：{sae.get('status')}"
          + (f"（超时 {sae.get('n_breach')} / 已核 {sae.get('n_checked')}）"
             if sae.get("status") == "CHECKED" else f"（{sae.get('note', '')}）"))
    print(f"  MN.003 LPLV：{lplv.get('lplv', 'N/A')} → {lplv.get('closure_status', 'N/A')}"
          f"（{lplv.get('note', '')}）")
    print(f"  MN.004 SDV 待核：{summaries['MN.004']['n_sdv_rows']} 处")

    if args.preview:
        return 0 if n_err == 0 else 1

    os.makedirs(args.out, exist_ok=True)
    iss_path = os.path.join(args.out, "monitor_issues.csv")
    with open(iss_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rule_id", "severity", "domain",
                                          "usubjid", "variable", "message"])
        w.writeheader()
        w.writerows(issues)
    # SDV 核查队列（MN.004 单列，CRA 拿着这张表去中心做源数据核查）
    sdv_path = os.path.join(args.out, "sdv_checklist.csv")
    with open(sdv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rule_id", "severity", "domain",
                                          "usubjid", "variable", "message"])
        w.writeheader()
        w.writerows([i for i in issues if i["rule_id"] == "MN.004"])
    rep_path = os.path.join(args.out, "monitor_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump({"issues": issues, "summaries": summaries,
                   "n_error": n_err, "n_warning": n_warn},
                  f, ensure_ascii=False, indent=2)
    md_path = os.path.join(args.out, "monitor_report.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(_render_markdown(issues, summaries))
    print(f"[完成] {iss_path} / {sdv_path} / {rep_path} / {md_path}")
    return 0 if n_err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
