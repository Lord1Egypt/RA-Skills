#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adtte_derive.py -- ADTTE（time-to-event 分析数据集）派生辅助（本地·不联网）

对标参考：
  - RConsortium admiral 生态（2026-08-29  admiral-adtte）
  - SIM-ONC-001 Mock Submission（2026-10-26 评估纳入）
    核心范式移植：PFS 事件 = min(PD, Death)；PFS 删失 = max(LastResp, EOS)；
    AVAL = ADT - STARTDT + 1；CNSR = 0/1（事件/删失）；EVNTDESC 区分事件类型

ADTTE 关键变量**确定性派生**：

  PARAMCD/PARAM         终点编码与名称（OS=总生存期、PFS=无进展生存期等）
  STARTDT               起始日期（默认随机化/入组日期）
  ADT                   事件或审查日期
  AVAL                  ADT - STARTDT + 1（分析时间，日）
  CNSR                  删失标志：0=事件，1=删失（ADaM IG 标准）
  EVNTDESC              事件描述（区分 "Disease progression" / "Death"）
  CNSDTDSC              删失描述
  ANL01FL               分析标志（FAS 人群 = Y）
  EVENT / CENSOR        事件/审查标志（兼容旧接口）
  SRCDOM/SRCVAR         事件来源域/变量

输入：主数据集 CSV（USUBJID + STARTDT 必含）+ 可选事件表 CSV。
PFS 模式：需要 ADRS 数据（含 PD 日期 + 末次评估日期）+ ADSL（含 EOSDT/DTHDT）。
OS 模式：需要 ADSL（含 DTHDT/EOSDT）。
纯标准库、不联网。

用法示例：
  python adtte_derive.py --main adsl.csv --events ds.csv \
      --event-codes "DEATH" --start-var RFSTDTC --date-var DSSTDTC \
      --paramcd OS --param "Overall Survival" --out adtte.csv

  python adtte_derive.py --main adsl.csv --adrs adrs.csv \
      --paramcd PFS --param "Progression-Free Survival" --out adtte_pfs.csv \
      --pfs-mode
"""
import argparse
import csv
import json
import os
import sys
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple


def _parse_date(v):
    """解析常见日期格式（ISO YYYY-MM-DD / YYYYMMDD / 部分日期 YYYY-MM）。"""
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # 部分日期 YYYY-MM / YYYY 取月/日下限
    for fmt in ("%Y-%m", "%Y"):
        try:
            d = datetime.strptime(s, fmt)
            return d.date().replace(day=1) if fmt == "%Y-%m" else d.date().replace(month=1, day=1)
        except ValueError:
            continue
    return None


def _read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _fmt_date(d):
    return d.isoformat() if d else ""


def derive(main_rows, event_rows, cfg):
    """核心派生逻辑（可被导入复用）。返回 (输出行列表, 统计 dict)。"""
    start_var = cfg["start_var"]
    date_var = cfg.get("date_var", "")
    event_codes = {str(c).strip().upper() for c in cfg["event_codes"]}
    event_code_var = cfg.get("event_code_var", "DSDECOD")
    censor_date = _parse_date(cfg.get("censor_date"))
    end_var = cfg.get("end_var", "")  # 主数据集的可用末日期（无事件时审查用）

    # 事件表按 USUBJID 索引：取首个命中事件编码的日期
    event_by_subj = {}
    for r in event_rows:
        subj = r.get("USUBJID", "")
        if not subj:
            continue
        code = str(r.get(event_code_var, "")).strip().upper()
        if event_codes and code not in event_codes:
            continue
        d = _parse_date(r.get(date_var, "")) if date_var else _parse_date(r.get("DSSTDTC", ""))
        if d is None:
            continue
        prev = event_by_subj.get(subj)
        if prev is None or d < prev:
            event_by_subj[subj] = d

    out = []
    stats = {"rows": 0, "events": 0, "censored": 0, "missing_start": 0, "missing_date": 0}
    for r in main_rows:
        subj = r.get("USUBJID", "")
        start = _parse_date(r.get(start_var, ""))
        if start is None:
            stats["missing_start"] += 1
            continue

        event_date = event_by_subj.get(subj)
        if event_date is None:
            # 无事件 → 审查：优先 censor_date，其次主数据集 ENDDT/末日期，否则跳过
            cdt = censor_date
            if cdt is None and end_var:
                cdt = _parse_date(r.get(end_var, ""))
            if cdt is None:
                stats["missing_date"] += 1
                continue
            adt, event, censor, cnsdt = cdt, 0, 1, _fmt_date(cdt)
        else:
            adt, event, censor, cnsdt = event_date, 1, 0, ""

        adurn = (adt - start).days + 1
        row = {
            "USUBJID": subj,
            "PARAMCD": cfg["paramcd"],
            "PARAM": cfg["param"],
            "STARTDT": _fmt_date(start),
            "ADT": _fmt_date(adt),
            "ADURN": adurn,
            "EVENT": event,
            "CENSOR": censor,
            "CNSDT": cnsdt,
            "CNSDTC": cnsdt,
            "SRCDOM": cfg.get("srcdom", "DS"),
            "SRCVAR": cfg.get("srcvar", event_code_var),
        }
        out.append(row)
        stats["rows"] += 1
        stats["events" if event else "censored"] += 1
    return out, stats


# ============================================================================
# SIM-ONC-001 范式移植（2026-10-26）
# PFS: event = min(PD, Death); censor = max(LastResp, EOS)
# OS : event = Death; censor = EOSDT
# AVAL = ADT - STARTDT + 1; CNSR = 0/1; EVNTDESC 区分事件类型
# ============================================================================

def _build_adrs_index(adrs_rows: List[dict], date_var: str = "ADT",
                       result_var: str = "AVALC", flag_var: str = "ANL01FL",
                       flag_value: str = "Y") -> Dict[str, dict]:
    """
    从 ADRS 构建受试人索引：PD 日期（最早）+ 末次评估日期（最晚）。
    
    Returns
    -------
    dict
        {USUBJID: {"pddt": date|None, "lastrs": date|None}}
    """
    pd_dates = {}
    lastrs_dates = {}
    for r in adrs_rows:
        if _up(r.get(flag_var, "")) != flag_value:
            continue
        subj = r.get("USUBJID", "")
        if not subj:
            continue
        d = _parse_date(r.get(date_var, ""))
        if d is None:
            continue
        result = _up(r.get(result_var, ""))
        if result == "PD":
            prev_pd = pd_dates.get(subj)
            if prev_pd is None or d < prev_pd:
                pd_dates[subj] = d
        prev_last = lastrs_dates.get(subj)
        if prev_last is None or d > prev_last:
            lastrs_dates[subj] = d
    out = {}
    for subj in set(pd_dates) | set(lastrs_dates):
        out[subj] = {"pddt": pd_dates.get(subj), "lastrs": lastrs_dates.get(subj)}
    return out


def derive_pfs(adsl_rows: List[dict], adrs_index: Dict[str, dict],
               start_var: str = "RANDDT",
               dth_var: str = "DTHDT", eos_var: str = "EOSDT",
               dthfl_var: str = "DTHFL", fas_var: str = "FASFL") -> Tuple[List[dict], dict]:
    """
    PFS 派生（SIM-001 范式）。
    
    事件日期 = min(PD, Death)
    删失日期 = max(LastResponse, EOSDT)  （无事件时）
    AVAL = ADT - STARTDT + 1
    CNSR = 0 (事件) / 1 (删失)
    EVNTDESC = "Disease progression" / "Death" / ""
    """
    out = []
    stats = {"rows": 0, "events": 0, "censored": 0, "missing_start": 0}
    for r in adsl_rows:
        subj = r.get("USUBJID", "")
        start = _parse_date(r.get(start_var, ""))
        if start is None:
            stats["missing_start"] += 1
            continue
        
        adrs = adrs_index.get(subj, {})
        pddt = adrs.get("pddt")
        lastrs = adrs.get("lastrs")
        dthdt = _parse_date(r.get(dth_var, "")) if _yn(r.get(dthfl_var, "")) else None
        eosdt = _parse_date(r.get(eos_var, ""))
        
        # 事件日期 = min(PD, Death)
        event_dates = [d for d in [pddt, dthdt] if d is not None]
        if event_dates:
            adt = min(event_dates)
            cnsr = 0
            evntdesc = "Disease progression" if adt == pddt else "Death"
            cnsdtdsc = ""
        else:
            # 删失日期 = max(LastResp, EOS)
            censor_candidates = [d for d in [lastrs, eosdt] if d is not None]
            if censor_candidates:
                adt = max(censor_candidates)
            else:
                adt = start
            cnsr = 1
            evntdesc = ""
            cnsdtdsc = "Censored at last response assessment"
        
        aval = (adt - start).days + 1
        row = {
            "USUBJID": subj,
            "PARAMCD": "PFS",
            "PARAM": "Progression-Free Survival",
            "STARTDT": _fmt_date(start),
            "ADT": _fmt_date(adt),
            "AVAL": aval,
            "CNSR": cnsr,
            "EVNTDESC": evntdesc,
            "CNSDTDSC": cnsdtdsc,
            "ANL01FL": "Y" if _yn(r.get(fas_var, "")) else "",
        }
        out.append(row)
        stats["rows"] += 1
        stats["events" if cnsr == 0 else "censored"] += 1
    return out, stats


def derive_os(adsl_rows: List[dict],
              start_var: str = "RANDDT",
              dth_var: str = "DTHDT", eos_var: str = "EOSDT",
              dthfl_var: str = "DTHFL", fas_var: str = "FASFL") -> Tuple[List[dict], dict]:
    """
    OS 派生（SIM-001 范式）。
    
    事件日期 = DTHDT（当 DTHFL = Y）
    删失日期 = EOSDT（当 DTHFL ≠ Y）
    AVAL = ADT - STARTDT + 1
    CNSR = 0 (事件) / 1 (删失)
    EVNTDESC = "Death" / ""
    """
    out = []
    stats = {"rows": 0, "events": 0, "censored": 0, "missing_start": 0}
    for r in adsl_rows:
        subj = r.get("USUBJID", "")
        start = _parse_date(r.get(start_var, ""))
        if start is None:
            stats["missing_start"] += 1
            continue
        
        dthdt = _parse_date(r.get(dth_var, "")) if _yn(r.get(dthfl_var, "")) else None
        eosdt = _parse_date(r.get(eos_var, ""))
        
        if dthdt is not None:
            adt = dthdt
            cnsr = 0
            evntdesc = "Death"
            cnsdtdsc = ""
        else:
            adt = eosdt if eosdt is not None else start
            cnsr = 1
            evntdesc = ""
            cnsdtdsc = "Censored at last known alive date"
        
        aval = (adt - start).days + 1
        row = {
            "USUBJID": subj,
            "PARAMCD": "OS",
            "PARAM": "Overall Survival",
            "STARTDT": _fmt_date(start),
            "ADT": _fmt_date(adt),
            "AVAL": aval,
            "CNSR": cnsr,
            "EVNTDESC": evntdesc,
            "CNSDTDSC": cnsdtdsc,
            "ANL01FL": "Y" if _yn(r.get(fas_var, "")) else "",
        }
        out.append(row)
        stats["rows"] += 1
        stats["events" if cnsr == 0 else "censored"] += 1
    return out, stats


def main():
    ap = argparse.ArgumentParser(description="ADTTE 时间-事件分析数据集派生（本地）")
    ap.add_argument("--main", required=True, help="主数据集 CSV（USUBJID + 起始日期）")
    ap.add_argument("--events", help="事件表 CSV（USUBJID + 事件日期/编码，可选，传统模式）")
    ap.add_argument("--adrs", help="ADRS CSV（PFS 模式：含 PD 日期 + ANL01FL）")
    ap.add_argument("--event-codes", default="DEATH",
                    help="事件编码集合（逗号分隔，默认 DEATH；传统模式）")
    ap.add_argument("--start-var", default="RFSTDTC", help="起始日期变量（默认 RFSTDTC）")
    ap.add_argument("--date-var", default="DSSTDTC", help="事件表日期变量（默认 DSSTDTC）")
    ap.add_argument("--event-code-var", default="DSDECOD", help="事件表编码变量（默认 DSDECOD）")
    ap.add_argument("--paramcd", default="OS", help="终点编码（默认 OS；PFS/OS 模式自动覆盖）")
    ap.add_argument("--param", default="Overall Survival", help="终点名称")
    ap.add_argument("--censor-date", help="统一审查日期（ISO；未指定时用主数据集 ENDDT）")
    ap.add_argument("--end-var", default="", help="主数据集末日期变量（无事件时审查用，如 EOSDT）")
    ap.add_argument("--srcdom", default="DS", help="事件来源域（默认 DS）")
    ap.add_argument("--out", required=True, help="输出 ADTTE CSV 路径")
    ap.add_argument("--pfs-mode", action="store_true",
                    help="PFS 派生模式（使用 SIM-001 范式，需 --adrs）")
    ap.add_argument("--os-mode", action="store_true",
                    help="OS 派生模式（使用 SIM-001 范式，仅需 --main）")
    args = ap.parse_args()

    main_rows = _read_csv(args.main)

    if args.pfs_mode:
        if not args.adrs:
            print("ERROR: --pfs-mode 需要 --adrs 参数（ADRS CSV）", file=sys.stderr)
            return 1
        adrs_rows = _read_csv(args.adrs)
        adrs_index = _build_adrs_index(adrs_rows)
        # 支持自定义变量名映射
        start_var = args.start_var if args.start_var != "RFSTDTC" else "RANDDT"
        out, stats = derive_pfs(main_rows, adrs_index, start_var=start_var)
    elif args.os_mode:
        start_var = args.start_var if args.start_var != "RFSTDTC" else "RANDDT"
        out, stats = derive_os(main_rows, start_var=start_var)
    else:
        # 传统模式（兼容旧接口）
        event_rows = _read_csv(args.events) if args.events else []
        cfg = {
            "start_var": args.start_var,
            "date_var": args.date_var,
            "event_codes": [c for c in args.event_codes.split(",") if c.strip()],
            "event_code_var": args.event_code_var,
            "paramcd": args.paramcd,
            "param": args.param,
            "censor_date": args.censor_date,
            "end_var": args.end_var,
            "srcdom": args.srcdom,
            "srcvar": args.event_code_var,
        }
        out, stats = derive(main_rows, event_rows, cfg)

    # 根据输出内容自动判断字段集
    if out and "AVAL" in out[0]:
        # PFS/OS 模式（新范式）
        fieldnames = ["USUBJID", "PARAMCD", "PARAM", "STARTDT", "ADT", "AVAL",
                      "CNSR", "EVNTDESC", "CNSDTDSC", "ANL01FL"]
    else:
        # 传统模式（向后兼容）
        fieldnames = ["USUBJID", "PARAMCD", "PARAM", "STARTDT", "ADT", "ADURN",
                      "EVENT", "CENSOR", "CNSDT", "CNSDTC", "SRCDOM", "SRCVAR"]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in out:
            w.writerow(r)

    print(f"OK ADTTE 派生完成：{stats['rows']} 行（事件 {stats['events']} / 删失 {stats['censored']}）"
          f"；缺失起始日期 {stats['missing_start']}"
          f" -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
