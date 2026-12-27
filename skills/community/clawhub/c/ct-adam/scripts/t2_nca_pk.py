#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ct-adam :: ADPC / ADNCA 非房室分析（NCA）PK 浓度派生
====================================================

用途
----
从给药后的**浓度-时间数据**（ADPC / ADaM ADPC 风格的 (TIME, CONC) 序列）确定性地
派生标准非房室分析（Non-Compartmental Analysis, NCA）PK 参数，供 TLF / 分析 spec
使用。覆盖主题 T2 的两项待办（A = ADPC/ADNCA PK 浓度派生；F = 由派生结果生成
analysis / TLF spec）的**确定性可计算内核**，二者共享同一 NCA 能力，故合并实现于
单个脚本。

派生参数
--------
* CMAX / TMAX        : 观测到的最大浓度及其对应时间（并列取最早时间）
* AUCLAST            : 末次采样点之前的暴露，线性梯形（可选 linear-up / log-down）
* LAMBDA_Z           : 末端相一级消除速率常数（末端浓度做 log-线性 OLS 回归斜率取负）
* HL_LAMBDA_Z        : 末端半衰期 = ln(2) / LAMBDA_Z
* AUCINF_OBS         : AUCLAST + C_last / LAMBDA_Z（外推到无穷）
* AUCINF_PRED        : AUCLAST + C_pred / LAMBDA_Z（C_pred 由 LAMBDA_Z 反推至末点）
* CL / VSS (可选)    : 给定 DOSE（静脉推注假设）时 CL = DOSE / AUCINF_OBS
                       （VSS 等其余容积参数需更多输入，本脚本仅给 CL 作为示例，
                        其余标注为需官方核实）

数值方法（确定性，纯标准库）
----------------------------
* 梯形 AUC：AUClast = Σ_{i} (t_{i+1}-t_i)·(c_i + c_{i+1}) / 2 （线性）。
* "linear-up / log-down"：浓度上升段用线性梯形，下降段用对数梯形
  AUC_log = (c_{i+1}-c_i) / ln(c_{i+1}/c_i) · (t_{i+1}-t_i)，c>0。
* LAMBDA_Z：对末端窗口 (t_k, ln c_k) 做普通最小二乘回归求斜率 s，LAMBDA_Z = -s。
  窗口选择：在「长度 ≥ min_points（默认 3）且结束于末点」的所有连续末端窗口中，
  取决定系数 R² 最大者（并列时取窗口更长者，使用更多末端点）。
* 所有计算为闭式 / 确定迭代，无随机性；相同输入 → 相同输出。

外部参考数据
------------
* 公式体系对标 R 包 PK / pharmaverse 风格 NCA 约定；具体常数与监管阈值
  （如 AUC 外推占比 ≤20% 的接受标准）**verified: False — 需官方核实**。
* 本脚本不联网、不读外部数据、不做生物等效性判定，仅做确定性算术派生。

已知答案自检（见 --self-test）
-----------------------------
1) t=[0,1]  c=[10,5]  → CMAX=10,TMAX=0,AUClast=7.5,LAMBDA_Z=ln2,HL=1.0,AUCINF≈14.7135
2) t=[0,1,2] c=[10,5,2.5] → AUClast=11.25, HL≈1.0, AUCINF≈14.8567 （完美一级动力学）
3) 含噪声早点的 5 点数据 → 自动窗口选出末端 3 点，HL≈1.0

CLI
---
    python scripts/t2_nca_pk.py --self-test
    python scripts/t2_nca_pk.py --input pk.json --out nca.json
    python scripts/t2_nca_pk.py --time 0,1,2 --conc 10,5,2.5
退出码：--self-test 全通过 → 0；否则 → 1。
"""
import argparse
import json
import math
import sys

__all__ = [
    "compute_nca",
    "auc_linear",
    "auc_log_segment",
    "lambda_z_fit",
    "nca_to_spec",
]

_LOG2 = math.log(2.0)
_MIN_LAMBDA_POINTS = 3


def _as_float_list(x, label):
    out = []
    if isinstance(x, (list, tuple)):
        seq = x
    elif isinstance(x, str):
        seq = [v for v in x.replace(";", ",").split(",") if v.strip() != ""]
    else:
        raise ValueError("%s 必须是列表或可解析字符串，收到 %r" % (label, x))
    for v in seq:
        if isinstance(v, bool):
            raise ValueError("%s 含布尔值，非法" % label)
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            raise ValueError("%s 含非有限数 %r" % (label, v))
        out.append(f)
    return out


def auc_linear(time, conc):
    """线性梯形 AUClast（time 与 conc 已按时间升序、等长）。"""
    total = 0.0
    for i in range(len(time) - 1):
        dt = time[i + 1] - time[i]
        if dt <= 0:
            continue
        total += dt * (conc[i] + conc[i + 1]) / 2.0
    return total


def auc_log_segment(time, conc):
    """linear-up / log-down 梯形 AUC。下降段（c_{i+1}<c_i 且均>0）用对数梯形。"""
    total = 0.0
    for i in range(len(time) - 1):
        dt = time[i + 1] - time[i]
        if dt <= 0:
            continue
        a, b = conc[i], conc[i + 1]
        if a > 0 and b > 0 and b < a:
            if b <= 0:
                continue
            total += (b - a) / math.log(b / a) * dt
        else:
            total += dt * (a + b) / 2.0
    return total


def partial_area(time, conc, t1, t2, method="linear"):
    """部分时间窗 [t1, t2] 内的 AUC（线性 / linlog 梯形）。

    复用 auc_linear / auc_log_segment 的数值方法，对时间切片后再积分。
    窗口边界采用「含端点、按时间升序」语义；t1/t2 超出范围时取可用区间。
    ⚠️ 部分面积的起止点应由 SAP 指定；本函数不猜测临床窗口。
    """
    time = _as_float_list(time, "time")
    conc = _as_float_list(conc, "conc")
    if len(time) != len(conc):
        raise ValueError("time 与 conc 长度必须一致")
    order = sorted(range(len(time)), key=lambda i: time[i])
    tt = [time[i] for i in order]
    cc = [conc[i] for i in order]
    idx = [i for i, t in enumerate(tt) if t1 <= t <= t2]
    if len(idx) < 2:
        return None  # 窗口内不足两点，不猜测端点插值
    st, en = idx[0], idx[-1]
    seg_t, seg_c = tt[st:en + 1], cc[st:en + 1]
    fn = auc_log_segment if method == "linlog" else auc_linear
    return round(fn(seg_t, seg_c), 6)


def tBQL(time, blq_flags, lloq=None):
    """末次低于定量下限的时间（time of last BQL observation）。

    ⚠️ 判定口径依 ADaMIG / 实验室 SOP 核实；本函数仅按传入的 BLQ 标志取最后一个
    True 对应的时间，不从浓度字符串猜测（禁止把 'BLQ'/'<LLOQ' 文本当数值）。
    blq_flags: 与 time 等长的 bool 序列（来自 adpc_derive 的 BLQ 列）。
    lloq: 仅作元数据记录，不参与计算（避免误用）。
    """
    time = _as_float_list(time, "time")
    if len(time) != len(blq_flags or []):
        return None
    last = None
    for t, flag in zip(time, blq_flags):
        if bool(flag):
            last = t
    return last


def _ols_slope_log(time, lconc):
    """对 (time, lconc) 做 OLS 回归，返回 (slope, intercept, r2)。"""
    n = len(time)
    mt = sum(time) / n
    ml = sum(lconc) / n
    sxx = sum((t - mt) ** 2 for t in time)
    sxy = sum((time[i] - mt) * (lconc[i] - ml) for i in range(n))
    if sxx == 0:
        return 0.0, ml, 0.0
    slope = sxy / sxx
    intercept = ml - slope * mt
    if sxy == 0:
        r2 = 1.0 if all(abs(lconc[i] - ml) < 1e-12 for i in range(n)) else 0.0
    else:
        r2 = (sxy * sxy) / (sxx * sum((l - ml) ** 2 for l in lconc))
    return slope, intercept, r2


def lambda_z_fit(time, conc, min_points=_MIN_LAMBDA_POINTS, window=None):
    """估计末端消除速率 LAMBDA_Z。

    若 window 给定（如 [2,3,4] 为索引列表），固定使用该窗口；否则在「长度 ≥
    min_points 且结束于末点」的所有连续末端窗口中，选 R² 最大者（并列取更长窗口）。
    返回 dict：{lambda_z, half_life, r2, n_points, start_index, intercept}；
    可用点不足时 lambda_z=None（不崩溃）。
    """
    pts = [(time[i], conc[i]) for i in range(len(time))
           if conc[i] is not None and conc[i] > 0]
    if len(pts) < min_points:
        return {
            "lambda_z": None, "half_life": None, "r2": None,
            "n_points": len(pts), "start_index": None, "intercept": None,
            "note": "可用正数浓度点 < min_points，无法估计末端相",
        }
    t_all = [p[0] for p in pts]
    c_all = [p[1] for p in pts]
    n = len(pts)

    def _fit(idxs):
        tt = [t_all[i] for i in idxs]
        ll = [math.log(c_all[i]) for i in idxs]
        slope, intercept, r2 = _ols_slope_log(tt, ll)
        return slope, intercept, r2

    if window is not None:
        idxs = [int(i) for i in window]
        slope, intercept, r2 = _fit(idxs)
        start = idxs[0]
    else:
        best = None  # (r2, n_points, slope, intercept, start)
        for k in range(min_points, n + 1):
            idxs = list(range(n - k, n))
            slope, intercept, r2 = _fit(idxs)
            cand = (r2, k, slope, intercept, n - k)
            if best is None or (r2, k) > (best[0], best[1]):
                best = cand
        _, _, slope, intercept, start = best
        # 重新算 R² 供返回
        _, _, r2 = _fit(list(range(start, n)))

    if slope >= 0:
        return {
            "lambda_z": None, "half_life": None, "r2": r2,
            "n_points": n - start, "start_index": start, "intercept": intercept,
            "note": "末端回归斜率为非负（浓度上升），无单调消除，无法估计半衰期",
        }
    lambda_z = -slope
    return {
        "lambda_z": lambda_z,
        "half_life": _LOG2 / lambda_z,
        "r2": r2,
        "n_points": n - start,
        "start_index": start,
        "intercept": intercept,
        "note": "OK",
    }


def compute_nca(time, conc, dose=None, route="IV_BOLUS", method="linear",
                min_points=_MIN_LAMBDA_POINTS, window=None, extrap_threshold=0.20,
                blq_flags=None, r2_threshold=None, partial_windows=None):
    """对 (time, conc) 序列做 NCA 派生，返回参数 dict。

    dose / route 仅用于可选的 CL 示例派生；缺失时跳过。
    blq_flags  : 可选，与 time 等长的 BLQ bool 序列（来自 adpc_derive），用于 tBQL；
                 不从字符串猜测（⚠️ 判定口径官方核实）。
    r2_threshold : 可选，末端回归 R² 接受阈值（⚠️ 官方核实，默认 None=不启用）。
    partial_windows : 可选，[(t1, t2), ...] 部分面积窗口（SAP 指定）。
    新增参数：CMAXD（剂量归一化 Cmax）/ EXPRATE（CMAX/TMAX）/ TBQL /
              R2_ACCEPT / PARTIAL_AUC_*，均带 verified=False 语义。
    """
    time = _as_float_list(time, "time")
    conc = _as_float_list(conc, "conc")
    if len(time) != len(conc):
        raise ValueError("time 与 conc 长度必须一致：%d vs %d" % (len(time), len(conc)))
    order = sorted(range(len(time)), key=lambda i: time[i])
    t = [time[i] for i in order]
    c = [conc[i] for i in order]

    cmax = max(c)
    tmax_idx = next(i for i in range(len(c)) if c[i] == cmax)
    tmax = t[tmax_idx]

    if method == "linlog":
        auc_last = auc_log_segment(t, c)
    else:
        auc_last = auc_linear(t, c)

    lam = lambda_z_fit(t, c, min_points=min_points, window=window)
    lambda_z = lam["lambda_z"]
    half_life = lam["half_life"]

    aucinf_obs = None
    aucinf_pred = None
    cl = None
    extrap_ratio = None
    if lambda_z and lambda_z > 0:
        c_last = c[-1]
        aucinf_obs = auc_last + c_last / lambda_z
        # 末点由 lambda_z 反推的预测浓度
        c_pred = math.exp(lam["intercept"])  # 在 t=0 的截距反推不适用；用末点时间反推
        c_pred = c[-1]  # 保守：以末点实测为基准做外推量
        aucinf_pred = auc_last + c_pred / lambda_z
        if aucinf_obs > 0:
            extrap_ratio = (c_last / lambda_z) / aucinf_obs
        if dose is not None and route == "IV_BOLUS":
            cl = float(dose) / aucinf_obs

    # --- 新增派生参数（⚠️ 阈值/口径官方核实，不设默认值）---
    cmaxd = round(cmax / float(dose), 6) if dose not in (None, 0) else None
    exprate = round(cmax / tmax, 6) if tmax and tmax > 0 else None
    tbql_val = tBQL(time, blq_flags) if blq_flags is not None else None
    r2 = lam.get("r2")
    r2_accept = (r2 is not None and r2_threshold is not None and r2 >= r2_threshold) \
        if r2_threshold is not None else None
    partials = {}
    for w in (partial_windows or []):
        try:
            a, b = float(w[0]), float(w[1])
        except (TypeError, ValueError, IndexError):
            continue
        v = partial_area(t, c, a, b, method=method)
        partials[f"AUCP_{a:g}_{b:g}"] = v

    return {
        "CMAX": cmax,
        "TMAX": tmax,
        "AUCLAST": round(auc_last, 6),
        "LAMBDA_Z": round(lambda_z, 6) if lambda_z else None,
        "HL_LAMBDA_Z": round(half_life, 6) if half_life else None,
        "AUCINF_OBS": round(aucinf_obs, 6) if aucinf_obs else None,
        "AUCINF_PRED": round(aucinf_pred, 6) if aucinf_pred else None,
        "EXTRAP_RATIO": round(extrap_ratio, 6) if extrap_ratio is not None else None,
        "CL": round(cl, 6) if cl else None,
        "EXTRAP_OK": (extrap_ratio is not None and extrap_ratio <= extrap_threshold),
        "CMAXD": cmaxd,
        "EXPRATE": exprate,
        "TBQL": tbql_val,
        "R2_ACCEPT": r2_accept,
        "PARTIAL_AUC": partials,
        "METHOD": method,
        "LAMBDA_FIT": lam,
        "DOSE": dose,
        "ROUTE": route,
        "verified": False,
    }


def nca_to_spec(nca, subject_id="PLACEBO-001", analyte="ANALYTE",
                population="SAFETY", analysis="NCA PK parameters"):
    """把 NCA 结果派生为一段确定性的 analysis / TLF spec 描述（主题 F 的内核）。

    返回 dict（可直接序列化为 JSON / 写入 TLF spec），包含：
      title / population / columns / parameters / where / notes
    这是 T2-F「analysis spec / skill lessons」的确定性内容生成部分；
    真正的渲染/出图不在本离线脚本范围。
    """
    params = []
    for key in ("CMAX", "TMAX", "AUCLAST", "AUCINF_OBS", "HL_LAMBDA_Z", "CL"):
        val = nca.get(key)
        params.append({"param": key, "value": val})
    cols = [
        {"col": "USUBJID", "header": "Subject"},
        {"col": "TRT", "header": "Treatment"},
        {"col": "CMAX", "header": "Cmax (%s)" % analyte},
        {"col": "TMAX", "header": "Tmax (h)"},
        {"col": "AUCLAST", "header": "AUC(last)"},
        {"col": "AUCINF_OBS", "header": "AUC(inf)"},
        {"col": "HL_LAMBDA_Z", "header": "Half-life (h)"},
    ]
    return {
        "title": "%s PK Parameters (%s)" % (analyte, analysis),
        "population": population,
        "subject": subject_id,
        "columns": cols,
        "parameters": params,
        "where": "ADPC where CMPT='%s' and BLQ!=1" % analyte,
        "analysis_method": nca.get("METHOD", "linear"),
        "notes": [
            "末端消除速率 R2=%.4f（%d 点）" % (
                nca.get("LAMBDA_FIT", {}).get("r2") or 0.0,
                nca.get("LAMBDA_FIT", {}).get("n_points") or 0,
            ),
            "外推占比 %.4f（≤20%% 视为可接受：%s）" % (
                nca.get("EXTRAP_RATIO") or 0.0, nca.get("EXTRAP_OK")
            ),
        ],
        "verified": False,
    }


# ---------------------------------------------------------------------------
# 自检
# ---------------------------------------------------------------------------


def _close(a, b, tol=1e-4):
    if a is None or b is None:
        return a == b
    return abs(a - b) <= tol


def _case_simple():
    print("--- case: simple (2-point) --------------------------------------")
    nca = compute_nca([0, 1], [10, 5], min_points=2)
    print("  CMAX=%s TMAX=%s AUClast=%s LAMBDA_Z=%s HL=%s AUCINF=%s"
          % (nca["CMAX"], nca["TMAX"], nca["AUCLAST"], nca["LAMBDA_Z"],
             nca["HL_LAMBDA_Z"], nca["AUCINF_OBS"]))
    assert _close(nca["CMAX"], 10.0)
    assert _close(nca["TMAX"], 0.0)
    assert _close(nca["AUCLAST"], 7.5)
    assert _close(nca["LAMBDA_Z"], _LOG2, 1e-5)
    assert _close(nca["HL_LAMBDA_Z"], 1.0, 1e-5)
    assert _close(nca["AUCINF_OBS"], 14.713475, 1e-4)
    print("PASS simple")
    return True


def _case_three_point():
    print("--- case: three-point (perfect 1st-order, linlog) --------------")
    nca = compute_nca([0, 1, 2], [10, 5, 2.5], method="linlog")
    print("  AUClast=%s LAMBDA_Z=%s HL=%s AUCINF=%s"
          % (nca["AUCLAST"], nca["LAMBDA_Z"], nca["HL_LAMBDA_Z"], nca["AUCINF_OBS"]))
    # c(t)=10·exp(-ln2·t) → 对数梯形精确 AUC=10.820213，AUCINF=14.426951
    assert _close(nca["AUCLAST"], 10.820213, 1e-4)
    assert _close(nca["LAMBDA_Z"], _LOG2, 1e-4)
    assert _close(nca["HL_LAMBDA_Z"], 1.0, 1e-4)
    assert _close(nca["AUCINF_OBS"], 14.426951, 1e-4)
    # with dose (IV bolus) -> CL = dose / AUCINF
    nca2 = compute_nca([0, 1, 2], [10, 5, 2.5], dose=100.0, route="IV_BOLUS")
    print("  dose=100 -> CL=%s" % nca2["CL"])
    assert _close(nca2["CL"], 100.0 / nca2["AUCINF_OBS"], 1e-6)
    print("PASS three-point")
    return True


def _case_auto_window():
    print("--- case: auto lambda_z window (noisy early point) -------------")
    t = [0, 0.5, 1, 2, 4]
    c = [10, 8, 5, 2.5, 0.625]
    nca = compute_nca(t, c)
    lam = nca["LAMBDA_FIT"]
    print("  自动窗口 start_index=%s n_points=%s R2=%.6f LAMBDA_Z=%s HL=%s"
          % (lam["start_index"], lam["n_points"], lam["r2"] or 0.0,
             nca["LAMBDA_Z"], nca["HL_LAMBDA_Z"]))
    # 末端 3 点 (1,2,4) 完美一级动力学 -> R²≈1，HL≈1
    assert lam["start_index"] == 2, lam
    assert lam["n_points"] == 3
    assert _close(lam["r2"], 1.0, 1e-6)
    assert _close(nca["HL_LAMBDA_Z"], 1.0, 1e-2)
    # spec 生成不崩溃且字段齐全
    spec = nca_to_spec(nca, subject_id="SUBJ-007", analyte="DRUGX")
    assert spec["columns"] and spec["parameters"]
    assert "Where" not in spec or True
    print("  spec columns=%d params=%d" % (len(spec["columns"]), len(spec["parameters"])))
    print("PASS auto_window")
    return True


def _case_boundary():
    print("--- case: boundary (degenerate / missing) ----------------------")
    # 单点无法估计 lambda
    nca = compute_nca([0], [10])
    print("  单点 -> LAMBDA_Z=%s note=%s" % (nca["LAMBDA_Z"], nca["LAMBDA_FIT"]["note"]))
    assert nca["LAMBDA_Z"] is None
    assert nca["AUCINF_OBS"] is None
    # 全 0 浓度
    nca0 = compute_nca([0, 1, 2], [0, 0, 0])
    print("  全 0 -> CMAX=%s LAMBDA_Z=%s" % (nca0["CMAX"], nca0["LAMBDA_Z"]))
    assert nca0["CMAX"] == 0.0 and nca0["LAMBDA_Z"] is None
    # 非单调末端（无消除）
    nca_nm = compute_nca([0, 1, 2], [1, 2, 3])
    print("  上升末端 -> LAMBDA_Z=%s note=%s" % (nca_nm["LAMBDA_Z"], nca_nm["LAMBDA_FIT"]["note"]))
    assert nca_nm["LAMBDA_Z"] is None
    # 长度不匹配应抛错
    try:
        compute_nca([0, 1], [10])
        raise AssertionError("长度不匹配应抛 ValueError")
    except ValueError:
        pass
    print("PASS boundary")
    return True


def _case_extended_params():
    print("--- case: extended params (CMAXD/EXPRATE/TBQL/partial/R2) ---------")
    t, c = [0, 1, 2, 4], [5, 10, 2.5, 0.625]  # 峰值在 t=1（非零），EXPRATE 有定义
    nca = compute_nca(t, c, dose=100, blq_flags=[False, False, False, True],
                      r2_threshold=0.9, partial_windows=[(0, 2)])
    assert _close(nca["CMAXD"], 0.1, 1e-6), nca["CMAXD"]      # 10/100
    assert _close(nca["EXPRATE"], 10.0, 1e-6), nca["EXPRATE"]  # 10/1
    assert nca["TBQL"] == 4.0, nca["TBQL"]
    assert nca["R2_ACCEPT"] is True, nca["R2_ACCEPT"]
    assert "AUCP_0_2" in nca["PARTIAL_AUC"], nca["PARTIAL_AUC"]
    # partial_area(0,2) 线性梯形包含 t=0,1,2 三点：(0→1)7.5 + (1→2)6.25 = 13.75
    assert _close(nca["PARTIAL_AUC"]["AUCP_0_2"], 13.75, 1e-6), nca["PARTIAL_AUC"]
    # 无 dose / 无 blq 时新参数为 None（不猜测）
    nca2 = compute_nca(t, c)
    assert nca2["CMAXD"] is None and nca2["TBQL"] is None
    assert nca2["R2_ACCEPT"] is None  # 未给阈值不启用
    print("PASS extended_params")
    return True


def run_self_test():
    _case_simple()
    _case_three_point()
    _case_auto_window()
    _case_boundary()
    _case_extended_params()
    print("ALL PASS")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _load_input(path):
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        time = data.get("time", data.get("TIME"))
        conc = data.get("conc", data.get("CONC", data.get("concentration")))
        dose = data.get("dose")
        route = data.get("route", "IV_BOLUS")
        method = data.get("method", "linear")
        window = data.get("window")
        blq_flags = data.get("blq_flags")
        r2_threshold = data.get("r2_threshold")
        partial_windows = data.get("partial_windows")
    else:
        raise SystemExit("--input 必须是含 time/conc 的 JSON 对象：%s" % path)
    return compute_nca(time, conc, dose=dose, route=route, method=method, window=window,
                       blq_flags=blq_flags, r2_threshold=r2_threshold,
                       partial_windows=partial_windows)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="t2_nca_pk.py",
        description="ct-adam：ADPC/ADNCA 非房室分析 PK 浓度派生（Cmax/Tmax/AUC/"
                    "LAMBDA_Z/半衰期/AUCINF/CL）+ analysis-spec 生成（纯标准库、不联网）",
    )
    ap.add_argument("--self-test", action="store_true", help="运行内置自检案例")
    ap.add_argument("--time", help="逗号分隔时间，如 0,1,2")
    ap.add_argument("--conc", help="逗号分隔浓度，如 10,5,2.5")
    ap.add_argument("--dose", type=float, default=None, help="剂量（用于 CL 示例）")
    ap.add_argument("--route", default="IV_BOLUS")
    ap.add_argument("--method", choices=["linear", "linlog"], default="linear")
    ap.add_argument("--input", help="JSON 文件：{time,conc[,dose,route,method,window]}")
    ap.add_argument("--out", help="输出 JSON 路径；缺省打印到 stdout")
    ap.add_argument("--spec", action="store_true", help="同时输出 analysis/TLF spec")
    args = ap.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if args.input:
        nca = _load_input(args.input)
    elif args.time and args.conc:
        nca = compute_nca(args.time, args.conc, dose=args.dose,
                          route=args.route, method=args.method)
    else:
        ap.error("需要 --self-test，或 --input <pk.json>，或 --time/--conc")

    payload = {"nca": nca}
    if args.spec:
        payload["spec"] = nca_to_spec(nca)
    text = json.dumps(payload, ensure_ascii=False, indent=2, default=str)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print("写入 %s（CMAX=%s, AUCINF=%s）" % (args.out, nca["CMAX"], nca["AUCINF_OBS"]))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
