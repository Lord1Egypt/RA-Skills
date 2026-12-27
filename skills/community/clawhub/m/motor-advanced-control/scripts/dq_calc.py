#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""dq 轴转矩与工作点轨迹计算（2026-12-09 补）。纯标准库。

背景：专家人设与 README 声称覆盖"弱磁 / MTPA"，诊断树 fieldweakening-mtpa 也以此命名，
但全仓没有 MTPA / 磁阻转矩 / 电压圆电流圆交点的量化公式；原 fieldweak 模式只按
SPMSM 单电感口径。本模块补齐 IPMSM 的 dq 轴计算。

公式：
  转矩       Te = 1.5·p·[ψf·iq + (Ld − Lq)·id·iq]
             （Microchip MCAF 5.52：https://microchiptech.github.io/mcaf-doc/8.0.1/algorithms/flux_control/mtpa.html）
  MTPA       id = (−ψf + √(ψf² + (4·L1·iq)²)) / (4·L1)，L1 = (Ld − Lq)/2
             （Microchip MCAF 5.53，同上；Ld≈Lq 时退化为 id=0）
  电压极限   (Rs·iq + ωe·(ψf + Ld·id))² + (ωe·Lq·iq − Rs·id)² ≤ (Vbus/√3)²
             （稳态 dq 电压方程，忽略交叉项以外的非线性）
  电流极限   id² + iq² ≤ Imax²
"""

import math


def torque(pole_pairs, psi_f, ld, lq, id_, iq):
    """转矩分解：永磁转矩 + 磁阻转矩。"""
    _check_common(pole_pairs, psi_f, ld, lq)
    k = 1.5 * pole_pairs * iq
    t_pm = k * psi_f
    t_rel = k * (ld - lq) * id_
    return {
        "Te_Nm": t_pm + t_rel,
        "Te_pm_Nm": t_pm,
        "Te_reluctance_Nm": t_rel,
        "reluctance_share_percent": round(100.0 * t_rel / (t_pm + t_rel), 3) if (t_pm + t_rel) else None,
        "I_peak_A": round(math.hypot(id_, iq), 6),
        "source": "Te = 1.5·p·[ψf·iq + (Ld−Lq)·id·iq]（Microchip MCAF 5.52）",
    }


def mtpa(pole_pairs, psi_f, ld, lq, iq=None, is_=None, imax=None):
    """给定 iq 或电流幅值 Is，求 MTPA 工作点。

    iq 与 is_ 二选一；给 is_ 时用二分法反解 iq（MTPA 轨迹上 Is 随 iq 单调增）。
    凸极率 ξ = Lq/Ld；ξ 接近 1（|L1|/Ld < 1e-6）时按 MCAF 实现说明直接取 id=0。
    """
    _check_common(pole_pairs, psi_f, ld, lq)
    if (iq is None) == (is_ is None):
        raise ValueError("iq 与 is_ 必须且只能给一个")
    L1 = (ld - lq) / 2.0
    salient = abs(L1) / ld >= 1e-6
    if iq is not None:
        if iq < 0:
            raise ValueError("iq 不可为负（电动工况取正，反转由速度指令给负）")
        id_ = _mtpa_id(psi_f, L1, iq, salient)
    else:
        if is_ <= 0:
            raise ValueError("is_ 必须为正")
        lo, hi = 0.0, is_
        for _ in range(80):
            mid = (lo + hi) / 2.0
            if math.hypot(_mtpa_id(psi_f, L1, mid, salient), mid) <= is_:
                lo = mid
            else:
                hi = mid
        iq = (lo + hi) / 2.0
        id_ = _mtpa_id(psi_f, L1, iq, salient)
    te = 1.5 * pole_pairs * (psi_f * iq + (ld - lq) * id_ * iq)
    i_amp = math.hypot(id_, iq)
    # 同转矩下 id=0 控制所需电流
    iq_id0 = te / (1.5 * pole_pairs * psi_f) if te else 0.0
    out = {
        "id_A": id_,
        "iq_A": iq,
        "I_peak_A": i_amp,
        "Te_Nm": te,
        "saliency_ratio_Lq_over_Ld": round(lq / ld, 6),
        "is_salient": salient,
        "id0_control_iq_A": iq_id0,
        "current_saving_percent": round(100.0 * (1.0 - i_amp / iq_id0), 3) if iq_id0 > 0 else None,
        "formula": ("id = (−ψf + √(ψf² + (4·L1·iq)²)) / (4·L1)，L1=(Ld−Lq)/2" if salient
                    else "凸极率≈1，退化为 id=0（MCAF 5.53 实现说明）"),
        "source": "Microchip MCAF 5.53 Maximum Torque Per Ampere",
        "caveats": [
            "公式假设 Ld/Lq 恒定；重载饱和时电感可缩水 30% 以上，量产应按饱和电感或台架转矩表查表",
            "id<0 存在去磁风险，须核对磁钢去磁拐点电流（特征电流 ich=−ψf/Ld 的绝对值）",
        ],
    }
    if imax is not None:
        if imax <= 0:
            raise ValueError("imax 必须为正")
        out["current_limit_A"] = imax
        out["within_current_limit"] = bool(i_amp <= imax * (1 + 1e-9))
    return out


def _mtpa_id(psi_f, L1, iq, salient):
    if not salient:
        return 0.0
    return (-psi_f + math.sqrt(psi_f * psi_f + (4.0 * L1 * iq) ** 2)) / (4.0 * L1)


def dq_trajectory(pole_pairs, psi_f, ld, lq, vbus, imax, rpm_list, rs=0.0, id_points=801):
    """各转速下"电压极限 ∩ 电流极限"内的最大转矩工作点。

    对每个转速在 id∈[−Imax, 0] 上扫描，取满足电压极限的最大 iq（即最大转矩）。
    分区：
      恒转矩区  电压未受限（Te 只受电流极限约束）
      弱磁区    电压受限、电流未到极限（深度弱磁，对应 MTPV 轨迹）
      电压+电流同时受限  位于电流极限圆与电压极限椭圆交点
      不可达    该转速下任何 id 都无解（超过理论最高转速）
    rs>0 时电压极限不是椭圆，按完整二次不等式求 iq 上界。
    """
    _check_common(pole_pairs, psi_f, ld, lq)
    if vbus <= 0 or imax <= 0 or rs < 0 or id_points < 51:
        raise ValueError("vbus / imax 必须为正、rs 非负、id_points >= 51")
    vmax = vbus / math.sqrt(3.0)
    # 仅电流圆约束下的最大转矩（MTPA 极限），用作“电压是否起作用”的基准
    te_cur_limit = 0.0
    for k in range(id_points):
        id_c = -imax + imax * k / (id_points - 1)
        iq_c0 = math.sqrt(max(imax * imax - id_c * id_c, 0.0))
        te_c = 1.5 * pole_pairs * (psi_f * iq_c0 + (ld - lq) * id_c * iq_c0)
        if te_c > te_cur_limit:
            te_cur_limit = te_c
    pts = []
    for rpm in rpm_list:
        if rpm <= 0:
            raise ValueError("rpm 必须为正")
        omega_e = pole_pairs * 2.0 * math.pi * rpm / 60.0
        v_lim = vmax          # 电压极限在电压域比较：|u| ≤ Vbus/√3
        best = None
        for k in range(id_points):
            id_ = -imax + imax * k / (id_points - 1)      # [−Imax, 0]
            rem = imax * imax - id_ * id_
            if rem < 0:
                continue
            iq_c = math.sqrt(rem)
            iq_v = _iq_voltage_limit(id_, v_lim, rs, psi_f, ld, lq, omega_e)
            if iq_v is None or iq_v <= 0:
                continue
            iq = min(iq_c, iq_v)
            te = 1.5 * pole_pairs * (psi_f * iq + (ld - lq) * id_ * iq)
            if best is None or te > best[0]:
                best = (te, id_, iq, iq_c, iq_v)
        if best is None:
            pts.append({"rpm": rpm, "omega_e_rad_s": round(omega_e, 3),
                        "reachable": False, "reason": "任何 id∈[−Imax,0] 均不满足电压极限，超过理论最高转速"})
            continue
        te, id_, iq, iq_c, iq_v = best
        # 电压是否真正起作用：比较「受电压约束的最大转矩」与「仅受电流圆约束的最大转矩」。
        # 2026-12-22 修（ClawHub 复审）：旧判据 (id_ < -1e-9*imax) 会把凸极机在恒转矩区的
        # 正常 MTPA 工作点（本来就需要 id<0）误标成弱磁区；普通工作点不应被分类成弱磁。
        v_limited = te < te_cur_limit * (1 - 1e-6)
        i_limited = math.hypot(id_, iq) >= imax * (1 - 1e-6)
        if not v_limited:
            region = "恒转矩区"
        elif not i_limited:
            region = "弱磁区(MTPV)"
        else:
            region = "电压+电流同时受限(基速附近)"
        vd = rs * id_ - omega_e * lq * iq
        vq = rs * iq + omega_e * (psi_f + ld * id_)
        pts.append({
            "rpm": rpm,
            "omega_e_rad_s": round(omega_e, 3),
            "reachable": True,
            "region": region,
            "id_A": round(id_, 6),
            "iq_A": round(iq, 6),
            "I_peak_A": round(math.hypot(id_, iq), 6),
            "Te_max_Nm": round(te, 6),
            "Vdq_amplitude_V": round(math.hypot(vd, vq), 4),
            "V_limit_V": round(vmax, 4),
            "voltage_utilization": round(math.hypot(vd, vq) / vmax, 4),
        })
    reach = [p for p in pts if p["reachable"]]
    base = next((p["rpm"] for p in reach if p["region"] != "恒转矩区"), None)
    return {
        "Vmax_phase_V": round(vmax, 6),
        "Imax_A": imax,
        "characteristic_current_A": round(-psi_f / ld, 6),
        "base_speed_rpm_first_grid_point": base,
        "points": pts,
        "method": "每个转速在 id∈[−Imax,0] 扫描，取电压极限与电流极限内转矩最大的工作点",
        "source": ("Te=1.5p[ψf·iq+(Ld−Lq)·id·iq]；稳态电压方程 ud=Rs·id−ωe·Lq·iq，uq=Rs·iq+ωe·(ψf+Ld·id)；"
                   "电压极限 |u|≤Vbus/√3；电流极限圆 id²+iq²≤Imax²（Microchip MCAF 5.52；"
                   "《电气传动》dqcd25897 电压极限椭圆同式）"),
        "caveats": [
            "Ld/Lq 取恒定值，不含饱和与交叉饱和；弱磁区实测转矩通常低于本估算",
            "rs=0 时电压极限退化为椭圆，结果偏乐观；默认请给真实 Rs",
        ],
    }


def _iq_voltage_limit(id_, v_lim, rs, psi_f, ld, lq, omega_e):
    """求满足电压极限的 iq 上界；无解返回 None。

    (Rs·iq + ωe·ψd)² + (ωe·Lq·iq − Rs·id)² ≤ v_lim²，ψd = ψf + Ld·id
    展开：A·iq² + B·iq + C ≤ 0
    """
    psi_d = psi_f + ld * id_
    A = rs * rs + (omega_e * lq) ** 2
    B = 2.0 * rs * omega_e * psi_d - 2.0 * omega_e * lq * rs * id_
    C = (omega_e * psi_d) ** 2 + (rs * id_) ** 2 - v_lim * v_lim
    disc = B * B - 4.0 * A * C
    if disc < 0:
        return None
    iq_hi = (-B + math.sqrt(disc)) / (2.0 * A)
    return iq_hi if iq_hi > 0 else None


def _check_common(pole_pairs, psi_f, ld, lq):
    if pole_pairs < 1:
        raise ValueError("pole_pairs 必须 >= 1")
    if psi_f <= 0 or ld <= 0 or lq <= 0:
        raise ValueError("psi_f / ld / lq 必须为正")
