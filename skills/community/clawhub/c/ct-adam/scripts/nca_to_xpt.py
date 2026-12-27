#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""nca_to_xpt.py — 把 t2_nca_pk.py 的 NCA 结果投影为 CDISC PK 域并导出 XPT。

B 档·本地·不联网。对齐 ct-adam「确定性优先」：仅做列投影与格式导出，
所有 PK 参数由 t2_nca_pk.compute_nca() 计算，本脚本不重算、不改数值。

数据流：
  nca.json（t2_nca_pk 产物 {"nca": {...}}）
    → PP.xpt（参数级 BDS：每 PARAMCD 一行）
    → ADPC.xpt（浓度级，若提供 --adpc CSV）

边界：
  - 不生成 DM/EX（属上游 SDTM 层）
  - 数据集名显式传给 export_to_xpt()，不从文件名推断
  - 列映射见 references/pk_domain_colmap.md（⚠️ ADaMIG 官方核实）

用法：
  python nca_to_xpt.py --nca out/nca.json --out out/adam
  python nca_to_xpt.py --nca out/nca.json --adpc out/adpc.csv --out out/adam --version v5
"""
import argparse
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import xport_export as X  # noqa: E402

# NCA 参数键 → (PARAMCD, PARAM, 单位后缀)。映射见 references/pk_domain_colmap.md。
_PARAM_MAP = {
    "CMAX": ("CMAX", "Maximum Concentration", "concentration"),
    "TMAX": ("TMAX", "Time of Maximum Concentration", "time"),
    "AUCLAST": ("AUCLAST", "Area Under Curve to Last Observation", "auc"),
    "AUCINF_OBS": ("AUCINF", "Area Under Curve to Infinity (Observed)", "auc"),
    "AUCINF_PRED": ("AUCINFP", "Area Under Curve to Infinity (Predicted)", "auc"),
    "HL_LAMBDA_Z": ("HL", "Terminal Half-life", "time"),
    "LAMBDA_Z": ("LAMBDAZ", "Terminal Elimination Rate Constant", "inv_time"),
    "CL": ("CL", "Clearance", "clearance"),
    "CMAXD": ("CMAXD", "Dose-normalized Cmax", "dn_conc"),
    "EXPRATE": ("EXPRATE", "Exposure Rate (Cmax/Tmax)", "exp_rate"),
}


def build_pp_rows(nca, studyid="CT-STUDY", usubjid="SUBJ-001"):
    """从 NCA 参数 dict 构造 PP 域行（参数级 BDS）。

    参数
    ----
    nca      : dict  t2_nca_pk 的 nca 结果（{"nca":{...}} 或直接参数 dict）
    studyid  : str   研究 ID（本地合成/脱敏值时用占位）
    usubjid  : str   受试者 ID（同上；真实值由调用方提供，B 档不外发）
    """
    params = nca.get("nca", nca) if isinstance(nca, dict) else {}
    mismatch = params.get("METHOD")
    rows = []
    fields = ["STUDYID", "USUBJID", "PARAMCD", "PARAM", "AVAL", "AVALU",
              "AVISIT", "AVISITN", "SRCDOM", "SRCSEQ", "TRACE"]
    seq = 1
    for key, (paramcd, param, unit_kind) in _PARAM_MAP.items():
        val = params.get(key)
        if val is None or isinstance(val, bool):
            continue
        # 非数值（如 METHOD / LAMBDA_FIT dict）跳过，不猜测单位
        if not isinstance(val, (int, float)):
            continue
        rows.append({
            "STUDYID": studyid,
            "USUBJID": usubjid,
            "PARAMCD": paramcd,
            "PARAM": param,
            "AVAL": val,
            "AVALU": "",  # 单位须由调用方按 CONCU/TIMEU 填；不猜（⚠️ 官方核实）
            "AVISIT": "NCA",
            "AVISITN": 0,
            "SRCDOM": "PC",
            "SRCSEQ": seq,
            "TRACE": f"t2_nca_pk.{key}" + (f";method={mismatch}" if mismatch else ""),
        })
        seq += 1
    return rows, fields


def _csv_rows_from_adpc(adpc_csv, usubjid_col="USUBJID"):
    """读取 adpc_derive 产物 CSV，返回 (rows, fields)；不动数据值。"""
    with open(adpc_csv, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = list(reader)
    return rows, fields


def export_domains(nca_json, out_dir, adpc_csv=None, version="v5",
                   studyid="CT-STUDY", usubjid="SUBJ-001"):
    """主入口：从 nca.json（+ 可选 adpc.csv）导出 PP.xpt / ADPC.xpt。

    返回：{domain: export_to_xpt 结果 dict}
    """
    os.makedirs(out_dir, exist_ok=True)
    with open(nca_json, encoding="utf-8") as f:
        nca = json.load(f)
    results = {}

    # PP：参数级
    pp_rows, pp_fields = build_pp_rows(nca, studyid=studyid, usubjid=usubjid)
    pp_csv = os.path.join(out_dir, "adam_pp.csv")
    with open(pp_csv, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=pp_fields)
        w.writeheader()
        for r in pp_rows:
            w.writerow(r)
    results["PP"] = X.export_to_xpt(pp_csv, os.path.join(out_dir, "pp.xpt"),
                                    version=version, dataset_name="PP")

    # ADPC：浓度级（可选，来自 adpc_derive）
    if adpc_csv:
        adpc_rows, adpc_fields = _csv_rows_from_adpc(adpc_csv)
        adpc_out = os.path.join(out_dir, "adam_adpc.csv")
        with open(adpc_out, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=adpc_fields)
            w.writeheader()
            for r in adpc_rows:
                w.writerow(r)
        results["ADPC"] = X.export_to_xpt(adpc_out, os.path.join(out_dir, "adpc.xpt"),
                                          version=version, dataset_name="ADPC")
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description="NCA→CDISC PK 域 XPT（B 档·本地）")
    ap.add_argument("--nca", required=True, help="t2_nca_pk.py 产物 nca.json")
    ap.add_argument("--adpc", help="可选：adpc_derive 产物 CSV，导出 ADPC.xpt")
    ap.add_argument("--out", default="out/adam", help="输出目录")
    ap.add_argument("--version", default="v5", choices=["v5", "v8"], help="XPT 版本")
    ap.add_argument("--studyid", default="CT-STUDY", help="研究 ID（脱敏占位）")
    ap.add_argument("--usubjid", default="SUBJ-001", help="受试者 ID（脱敏占位）")
    args = ap.parse_args(argv)
    try:
        res = export_domains(args.nca, args.out, adpc_csv=args.adpc,
                             version=args.version, studyid=args.studyid,
                             usubjid=args.usubjid)
    except (OSError, ValueError) as e:
        sys.stderr.write(f"[nca_to_xpt] 失败：{e!r}\n")
        return 2
    for ds, info in res.items():
        print(f"[导出] {ds}: {info['rows']} 行 / {len(info['variables'])} 变量 "
              f"(version={info['version']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
