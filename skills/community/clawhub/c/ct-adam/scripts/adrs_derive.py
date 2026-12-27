#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
adrs_derive.py -- ADRS（肿瘤应答分析数据集）派生辅助（本地·不联网）

对标参考（2026-09-29 增量）：RConsortium/pharma-skills 新增 `admiral-adrs`
——以 {admiral}+{admiralonco} 由 SDTM RS 派生 ADRS（RECIST 1.1 总体应答 /
确认应答 / BOR）。此处以**纯 Python 标准库**实现等价的确定性派生，不引入
R 依赖、不联网，便于本地直接产出可核对的 ADRS。

实现的 RECIST 1.1 规则（iRECIST 变体未含）：
  靶病灶应答 TRGRESP（基于靶病灶最长径之和 TSLD 与基线/最小和 nadir）：
    CR  全部靶病灶消失（TSLD=0 或缺失视为 0 且标记 CR 由数据集给出）
    PR  相对基线下降 >= 30%
    PD  相对最小和(nadir)上升 >= 20% 且绝对值上升 >= 5mm
    SD  介于 PR 与 PD 之间
    NE  数据不足（无基线或无可测量值）
  非靶病灶应答 NTRGRESP：CR / NONCR（Non-CR/Non-PD）/ PD / NE
  新病灶 NEWL：出现新病灶 -> 直接判 PD
  总体应答 OVRRESP（优先级从高到低）：
    新病灶存在 -> PD；靶 PD -> PD；非靶 PD -> PD；
    靶 CR 且非靶 CR -> CR；靶 CR 且非靶非 CR -> PR；
    靶 PR 且非靶非 PD -> PR；其余 -> SD；信息不足 -> NE
  确认应答 CONFRESP：CR/PR 需在 >= --confirm-weeks（默认 28 天）后的访视复测
    仍为 CR/PR 方确认，否则回退为 SD。
  BORRESP：受试者级别最佳总体应答（CR > PR > SD > PD > NE），PD 之后仍取最优。

输入：SDTM RS 长表 CSV，含列
    USUBJID, RSDTC, RSTESTCD, RSORRES（可选 VISITNUM / RSEVAL）
  其中 RSTESTCD 语义：
    TSUM  靶病灶最长径之和（mm，数值）
    NTR   非靶病灶应答（CR / NONCR / PD / NE）
    NEWL  新病灶（0/1 或 YES/NO）
输出：ADRS 宽表 CSV（每受试者每访视一行）+ 可选 JSON 摘要。

用法示例：
  python adrs_derive.py --rs rs.csv --out adrs.csv
  python adrs_derive.py --rs rs.csv --out adrs.csv --summary adrs.json \
      --confirm-weeks 28 --baseline-visit BASELINE
"""
import argparse
import csv
import json
import os
import sys
from datetime import datetime

# 靶病灶/非靶/新病灶的 RSTESTCD 取值（可通过参数覆盖）
DEFAULT_TSUM = "TSUM"
DEFAULT_NTR = "NTR"
DEFAULT_NEWL = "NEWL"

RESP_RANK = {"CR": 5, "PR": 4, "SD": 3, "PD": 2, "NE": 1}  # 越大越优（用于 BOR）
OVR_ORDER = ["CR", "PR", "SD", "PD", "NE"]

TRUTHY = {"1", "Y", "YES", "TRUE", "T", "NEW", "PRESENT"}


def _parse_date(v):
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d", "%Y-%m"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def _fmt_date(d):
    return d.strftime("%Y-%m-%d") if d else ""


def _as_float(v):
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _as_flag(v):
    if v is None:
        return False
    return str(v).strip().upper() in TRUTHY


def _norm_ntr(v):
    """非靶应答归一化到 CR / NONCR / PD / NE。"""
    if v is None:
        return "NE"
    s = str(v).strip().upper().replace(" ", "").replace("-", "")
    if s in ("CR", "COMPLETERESPONSE"):
        return "CR"
    if s in ("NONCR", "NONCRNONPD", "NONPD", "SD", "STABLE"):
        return "NONCR"
    if s in ("PD", "PROGRESSION", "PROGRESSIVEDISEASE"):
        return "PD"
    if s in ("NE", "NA", "NOTEVALUABLE", "UNKNOWN", ""):
        return "NE"
    return "NE"


def read_rs(path, cd_tsum, cd_ntr, cd_newl):
    """读 RS 长表 -> {USUBJID: [visit_dict, ...]}，按日期排序。"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("empty RS input: %s" % path)
    required = {"USUBJID", "RSDTC", "RSTESTCD", "RSORRES"}
    missing = required - set(rows[0].keys())
    if missing:
        raise SystemExit("RS 缺少必需列: %s（实际列: %s）"
                         % (", ".join(sorted(missing)), ", ".join(rows[0].keys())))
    subj = {}
    for r in rows:
        u = (r.get("USUBJID") or "").strip()
        if not u:
            continue
        subj.setdefault(u, {})
        dt = _parse_date(r.get("RSDTC"))
        key = _fmt_date(dt) if dt else (r.get("RSDTC") or "").strip() or "NA"
        rec = subj[u].setdefault(key, {"ADT": key, "TSLD": None, "NTR": "NE",
                                       "NEWL": False, "VISITNUM": r.get("VISITNUM", "")})
        cd = (r.get("RSTESTCD") or "").strip().upper()
        val = r.get("RSORRES")
        if cd == cd_tsum.upper():
            rec["TSLD"] = _as_float(val)
        elif cd == cd_ntr.upper():
            rec["NTR"] = _norm_ntr(val)
        elif cd == cd_newl.upper():
            rec["NEWL"] = _as_flag(val)
        if r.get("VISITNUM"):
            rec["VISITNUM"] = r.get("VISITNUM")
    for u in subj:
        subj[u] = [subj[u][k] for k in sorted(subj[u].keys())]
    return subj


def target_response(tsld, baseline, nadir, cr_flag=False):
    """靶病灶应答：CR/PR/PD/SD/NE。"""
    if cr_flag:
        return "CR"
    if tsld is None or baseline is None:
        return "NE"
    if tsld == 0:
        return "CR"
    if baseline <= 0:
        return "NE"
    change = (tsld - baseline) / baseline * 100.0
    if change <= -30.0:
        return "PR"
    ref = nadir if nadir is not None else baseline
    if tsld - ref >= 5.0 and ref > 0 and (tsld - ref) / ref * 100.0 >= 20.0:
        return "PD"
    return "SD"


def overall_response(trg, ntr, newl):
    if newl:
        return "PD"
    if trg == "PD" or ntr == "PD":
        return "PD"
    if trg == "CR" and ntr == "CR":
        return "CR"
    if trg == "CR":
        return "PR"
    if trg == "PR" and ntr in ("CR", "NONCR"):
        return "PR"
    if trg in ("CR", "PR", "SD") or ntr in ("CR", "NONCR"):
        return "SD"
    return "NE"


def best_response(values):
    vals = [v for v in values if v in RESP_RANK]
    if not vals:
        return "NE"
    return max(vals, key=lambda v: RESP_RANK[v])


def derive_subject(visits, confirm_days=28):
    """单受试者：逐访视派生 TRGRESP/NTRGRESP/OVRRESP + CONFRESP + BORRESP。"""
    baseline = None
    nadir = None
    out = []
    for v in visits:
        tsld = v["TSLD"]
        if baseline is None and tsld is not None:
            baseline = tsld
        if tsld is not None:
            nadir = tsld if nadir is None else min(nadir, tsld)
        trg = target_response(tsld, baseline, nadir)
        ntr = v["NTR"]
        ovr = overall_response(trg, ntr, v["NEWL"])
        out.append({
            "USUBJID": None,  # 由调用方回填
            "ADT": v["ADT"],
            "VISITNUM": v.get("VISITNUM", ""),
            "TSLD": "" if tsld is None else tsld,
            "NTRGRESP": ntr,
            "NEWL": "Y" if v["NEWL"] else "N",
            "TRGRESP": trg,
            "OVRRESP": ovr,
        })
    # 确认应答：CR/PR 需在 confirm_days 天后复测仍为 CR/PR
    for i, row in enumerate(out):
        if row["OVRRESP"] not in ("CR", "PR"):
            row["CONFRESP"] = row["OVRRESP"]
            continue
        d_i = _parse_date(row["ADT"])
        confirmed = False
        for j in range(i + 1, len(out)):
            d_j = _parse_date(out[j]["ADT"])
            if d_i and d_j and (d_j - d_i).days >= confirm_days:
                confirmed = out[j]["OVRRESP"] in ("CR", "PR")
                break
        row["CONFRESP"] = row["OVRRESP"] if confirmed else "SD"
    bor = best_response([r["OVRRESP"] for r in out])
    for r in out:
        r["BORRESP"] = bor
    return out


def derive(rs_path, out_path, summary_path=None, confirm_weeks=4,
           cd_tsum=DEFAULT_TSUM, cd_ntr=DEFAULT_NTR, cd_newl=DEFAULT_NEWL):
    subj = read_rs(rs_path, cd_tsum, cd_ntr, cd_newl)
    confirm_days = int(confirm_weeks) * 7
    rows = []
    for u, visits in sorted(subj.items()):
        for r in derive_subject(visits, confirm_days):
            r["USUBJID"] = u
            rows.append(r)
    fields = ["USUBJID", "ADT", "VISITNUM", "TSLD", "NTRGRESP", "NEWL",
              "TRGRESP", "OVRRESP", "CONFRESP", "BORRESP"]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    summary = {
        "input": os.path.abspath(rs_path),
        "output": os.path.abspath(out_path),
        "subjects": len(subj),
        "rows": len(rows),
        "bor_distribution": {},
        "confirm_weeks": confirm_weeks,
    }
    for r in rows:
        summary["bor_distribution"].setdefault(r["BORRESP"], 0)
    # BOR 为受试者级别，按受试者计数
    per_subj = {}
    for r in rows:
        per_subj[r["USUBJID"]] = r["BORRESP"]
    dist = {}
    for v in per_subj.values():
        dist[v] = dist.get(v, 0) + 1
    summary["bor_distribution"] = dist
    if summary_path:
        with open(summary_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    return rows, summary


def main(argv=None):
    ap = argparse.ArgumentParser(description="ADRS 肿瘤应答派生（RECIST 1.1，本地不联网）")
    ap.add_argument("--rs", required=True, help="输入 SDTM RS 长表 CSV")
    ap.add_argument("--out", required=True, help="输出 ADRS 宽表 CSV")
    ap.add_argument("--summary", help="输出 JSON 摘要路径（可选）")
    ap.add_argument("--confirm-weeks", type=int, default=4,
                    help="CR/PR 确认所需间隔周数（默认 4 周 = 28 天）")
    ap.add_argument("--cd-tsum", default=DEFAULT_TSUM, help="靶病灶和的 RSTESTCD（默认 TSUM）")
    ap.add_argument("--cd-ntr", default=DEFAULT_NTR, help="非靶应答的 RSTESTCD（默认 NTR）")
    ap.add_argument("--cd-newl", default=DEFAULT_NEWL, help="新病灶的 RSTESTCD（默认 NEWL）")
    a = ap.parse_args(argv)
    rows, summary = derive(a.rs, a.out, a.summary, a.confirm_weeks,
                           a.cd_tsum, a.cd_ntr, a.cd_newl)
    print("[OK] ADRS 派生：%d 受试者 / %d 行 -> %s" % (summary["subjects"], len(rows), a.out))
    print("     BOR 分布：%s" % json.dumps(summary["bor_distribution"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
