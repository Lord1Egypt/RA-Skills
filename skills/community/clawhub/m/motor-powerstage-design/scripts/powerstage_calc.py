#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""功率级与采样链路选型计算（L0/L1），纯标准库。

只算可追溯公式的选型量，不做"精确设计"承诺，不算保护阈值
（那是 motor-advanced-control --mode protection 的职责）。

公式来源（开源仓库 awesome-FOC-motor-control）：
  - Rb ≈ Vdc²/Pmax          制动电阻            interview Q17
  - 斩波频率 1~10 kHz                              interview Q17
  - 开启电压下调 20~30V 提前泄放                    interview Q17
  - 采样取电气频率 10~20 倍起步                     checklists/电机选型六步 第5步
  - 电气频率 = 转速 × 极对数 ÷ 60                   checklists/电机选型六步 第5步
  - Tmin ≈ 死区 + 驱动延迟 + 运放建立 + ADC 采样保持  resources/调试与测量经验.md 第2条
  - I²t_trip = I_rated² × τ                        motor-advanced-control protection 模式
输出全部带 source 字段，四态判据：PASS/FAIL/UNVERIFIED/NA。
"""
import argparse
import json
import math
import sys

SCHEMA_VERSION = 1


def check(cond, ok, fail, unverified=None):
    return ok if cond else (unverified or fail)


def brake_resistor(vdc, pmax, v_chop_delta=None):
    """制动电阻初选。Rb ≈ Vdc²/Pmax（Q17）。"""
    if vdc <= 0 or pmax <= 0:
        return {"error": "Vdc 与 Pmax 必须为正", "hint": "Vdc 单位 V，Pmax 单位 W"}
    rb = vdc * vdc / pmax
    i_peak = vdc / rb
    out = {
        "Rb_ohm": round(rb, 3),
        "peak_current_A": round(i_peak, 3),
        "formula": "Rb ≈ Vdc²/Pmax = %.1f²/%.1f = %.3f Ω" % (vdc, pmax, rb),
        "source": "awesome-FOC interview Q17",
    }
    if v_chop_delta is not None:
        # 现场"下调 20~30V"指的是相对【过压保护阈值】，不是相对额定母线电压。
        # 过压阈值按 motor-advanced-control protection 的 1.2×Vbus 口径取，本工具只做初选提示。
        ov_trip = vdc * 1.2
        chop_on = round(ov_trip - v_chop_delta, 2)
        # 2026-12-22 修（ClawHub 复审）：开启电压必须高于额定母线，否则制动电阻会持续导通
        # （母线电压一直被放掉、电阻过热），直接拒绝该输入组合而不是照算。
        if v_chop_delta <= 0:
            return {"error": "--chop-delta 必须为正（收到 %g）" % v_chop_delta,
                    "hint": "开启电压 = 1.2×Vdc − chop_delta，应落在 Vdc 与 1.2×Vdc 之间"}
        if chop_on <= vdc:
            return {"error": "斩波开启电压 %.2fV 不高于额定母线 %.2fV：制动电阻会持续导通/过热，拒绝输出该组合" % (chop_on, vdc),
                    "ov_trip_reference_V": round(ov_trip, 2),
                    "chop_on_voltage_V": chop_on,
                    "hint": "减小 --chop-delta（常用 20~30V）或核对 --vdc"}
        out["ov_trip_reference_V"] = round(ov_trip, 2)
        out["chop_on_voltage_V"] = chop_on
        out["chop_note"] = ("现场常把斩波开启电压相对过压阈值(1.2×Vbus)下调 20~30V 提前泄放（Q17）；"
                            "此处按 %gV 过压参考计算；开启电压必须 > 额定母线" % ov_trip)
    out["chop_freq_range_kHz"] = [1, 10]
    out["caveats"] = [
        "Rb≈Vdc²/Pmax 是初选，功率按最恶劣工况（持续下放/反复急停）校核，不是按峰值那一下",
        "斩波占空比需闭环调压；大功率应改回馈电网/共母线方案（Q17）",
        "不接制动电阻时母线电容可能过压损坏（调试经验第7条）",
    ]
    return out


def sampling_window(deadtime_ns, driver_delay_ns, opamp_settle_ns, adc_hold_ns,
                    window_ns=None):
    """单电阻电流采样的最小有效窗口 Tmin（调试经验第2条）。

    2026-12-22 fix（ClawHub 复审 SDI-1）：
      - 四项延迟任一缺失(<=0) → UNVERIFIED + 列出所缺输入（不再按 0 求和给 PASS）；
      - 仅给出 Tmin（四段延迟和）还不能判定“窗口够不够”：必须同时有实测/设计的
        有效矢量窗口 --window-ns，才给出 PASS/FAIL；没给 window_ns 时结论为
        UNVERIFIED（避免只凭延迟之和就报 PASS 误导选型）。
    """
    vals = [deadtime_ns, driver_delay_ns, opamp_settle_ns, adc_hold_ns]
    if any(v < 0 for v in vals):
        return {"error": "各项延迟不可为负", "hint": "单位 ns"}
    missing = [n for n, v in zip(("--deadtime-ns", "--driver-delay-ns",
                                  "--opamp-settle-ns", "--adc-hold-ns"), vals) if v <= 0]
    if missing:
        return {
            "Tmin_ns": None,
            "Tmin_us": None,
            "verdict": {
                "item": "采样窗口下限",
                "status": "UNVERIFIED",
                "reason": "缺采样时序输入（%s）：缺任何一项都不给结论，不以 0 代替测量值"
                          % "、".join(missing),
            },
            "required_input": missing,
            "source": "awesome-FOC 调试与测量经验 第2条",
        }
    tmin = sum(vals)
    out = {
        "Tmin_ns": tmin,
        "Tmin_us": round(tmin / 1000.0, 4),
        "formula": "Tmin ≈ 死区 + 驱动延迟 + 运放建立 + ADC 采样保持 = %d ns" % tmin,
        "source": "awesome-FOC 调试与测量经验 第2条",
        "caveats": [
            "本工具不计算有效矢量窗口实际长度（与调制策略和占空比相关），需自行用示波器在零矢量区间确认，或传 --window-ns",
            "采样点放在 PWM 中点/下溢时刻（零矢量区间）——开关瞬态已过，采到周期平均电流",
        ],
    }
    if window_ns is None:
        out["verdict"] = {
            "item": "采样窗口下限",
            "status": "UNVERIFIED",
            "reason": "已算出 Tmin=%.1fµs，但未给实际有效矢量窗口 --window-ns："
                      "只有延迟之和还不能判窗口够不够（不凭 Tmin 单独报 PASS）"
                      % (tmin / 1000.0),
        }
        out["required_input"] = ["实测/设计的有效矢量窗口 --window-ns (ns)"]
        return out
    if window_ns <= 0:
        return {"error": "--window-ns 必须为正（单位 ns）"}
    ok = window_ns >= tmin
    out["window_ns"] = window_ns
    out["margin_ns"] = round(window_ns - tmin, 1)
    out["verdict"] = {
        "item": "采样窗口下限",
        "status": "PASS" if ok else "FAIL",
        "reason": "有效窗口 %.1fµs vs Tmin %.1fµs（余量 %.1fµs）%s"
                  % (window_ns / 1000.0, tmin / 1000.0, (window_ns - tmin) / 1000.0,
                     "" if ok else "：窗口不足，低速段会进入不可观测区"),
    }
    return out


def bus_cap_ripple(i_ripple_a, freq_hz, dv_allow=None, esr_ohm=None):
    """母线电容容值反推。

    三角纹波电流（峰峰值 Ipp）流过电容：ΔV_c = Ipp / (8·f·C)  →  C = Ipp / (8·f·ΔV_c)
    ESR 分量：ΔV_esr = Ipp·ESR
    总纹波预算 ΔV_allow = ΔV_c + ΔV_esr。

    2026-12-09 补：此前本入口只回 UNVERIFIED，docstring 写了公式却不算——半成品。
    不给 --dv-allow 仍保持 UNVERIFIED（不拍脑袋给默认容值）。
    """
    if i_ripple_a <= 0 or freq_hz <= 0:
        return {"error": "纹波电流与频率必须为正"}
    out = {
        "source": "电容纹波基本式 ΔV=Ipp/(8·f·C)（三角纹波电流峰峰值口径）；ΔV_esr=Ipp·ESR",
        "verdict": {"item": "母线电容容值", "status": "UNVERIFIED",
                    "reason": "缺 --dv-allow（允许纹波电压），不给默认容值（禁止拍脑袋）"},
    }
    if dv_allow is None:
        out["note"] = "本工具不凭空给容值——请用 --dv-allow 给允许纹波电压后反推"
        out["required_input"] = ["允许纹波电压 ΔV_allow (--dv-allow)", "电解 ESR 目标 (--esr，可选)"]
        return out
    if dv_allow <= 0:
        return {"error": "--dv-allow 必须为正（单位 V）"}
    if esr_ohm is not None and esr_ohm < 0:
        return {"error": "ESR 不可为负"}
    esr = esr_ohm or 0.0
    dv_esr = i_ripple_a * esr
    dv_c = dv_allow - dv_esr
    if dv_c <= 0:
        return {"error": "ESR 纹波 %.3f V 已占满/超过纹波预算 %.3f V，先降 ESR" % (dv_esr, dv_allow),
                "dv_esr_V": round(dv_esr, 6), "esr_max_ohm": round(dv_allow / i_ripple_a, 6)}
    c_min = i_ripple_a / (8.0 * freq_hz * dv_c)
    out.update({
        "I_ripple_pp_A": i_ripple_a,
        "freq_Hz": freq_hz,
        "dv_allow_V": dv_allow,
        "esr_ohm": esr,
        "dv_esr_V": round(dv_esr, 6),
        "dv_cap_V": round(dv_c, 6),
        "C_min_F": c_min,
        "C_min_uF": round(c_min * 1e6, 4),
        "esr_max_ohm": round(dv_allow / i_ripple_a, 6),
        "formula": "C = Ipp/(8·f·(ΔV_allow − Ipp·ESR)) = %g/(8×%g×%g) = %.4g F" % (
            i_ripple_a, freq_hz, dv_c, c_min),
        "verdict": {"item": "母线电容容值", "status": "PASS",
                    "reason": "理论最小容值；实际选型还需叠加偏置电流、温升与寿命降额（通常取 1.5~2 倍）"},
        "caveats": [
            "Ipp 取母线电容承受的纹波电流峰峰值（与相电流纹波、调制比相关），不是电机相电流幅值",
            "电解电容 ESR 随温度/频率变化，低温 ESR 可升数倍",
            "容值是下限：直流偏压下陶瓷电容有效容值可跌 50% 以上",
        ],
    })
    return out


def current_recon(ia, ib, theta_el_deg=None, offset_a=0.0, offset_b=0.0, ic=None, offset_c=0.0):
    """两相采样重构三相与 dq 电流（KCL + 等幅值 Clarke + Park）。

    ia' = ia − offset_a，ib' = ib − offset_b；ic' = −ia' − ib'
    iα = (2ia' − ib' − ic')/3 = ia'；iβ = (ib' − ic')/√3
    id = iα·cosθ + iβ·sinθ；iq = −iα·sinθ + iβ·cosθ
    给了实测 ic 时做三相和校验：ia'+ib'+ic' 应为 0，偏差即零偏或增益失配。
    """
    if ia is None or ib is None:
        return {"error": "current-recon 需要 --ia --ib"}
    a = ia - offset_a
    b = ib - offset_b
    c = -a - b
    ialpha = a
    ibeta = (b - c) / math.sqrt(3.0)
    out = {
        "phase_currents_A": {"ia": round(a, 6), "ib": round(b, 6), "ic": round(c, 6)},
        "alpha_beta_A": {"i_alpha": round(ialpha, 6), "i_beta": round(ibeta, 6)},
        "amplitude_A": round(math.hypot(ialpha, ibeta), 6),
        "source": "KCL ia+ib+ic=0；等幅值 Clarke 变换（2/3 系数）；Park 变换",
        "caveats": [
            "前提是任意时刻三相电流和为零（无零序回路）；开绕组或带中线接法不成立",
            "offset 是静态零偏；温漂零偏需上电后动态标定",
        ],
    }
    if ic is not None:
        c_meas = ic - offset_c
        resid = a + b + c_meas
        out["three_phase_sum_A"] = round(resid, 6)
        out["zero_offset_check"] = {
            "status": "PASS" if abs(resid) < 0.02 * max(1.0, abs(a), abs(b)) else "UNVERIFIED",
            "reason": "ia+ib+ic 残差 %.4f A（超过满量程 2%% 提示零偏/增益失配）" % resid,
        }
    if theta_el_deg is not None:
        th = math.radians(theta_el_deg)
        out["dq_A"] = {"id": round(ialpha * math.cos(th) + ibeta * math.sin(th), 6),
                       "iq": round(-ialpha * math.sin(th) + ibeta * math.cos(th), 6)}
        out["theta_el_deg"] = theta_el_deg
    return out


def mosfet_vds_margin(vbus, spike_v, device_vds=None):
    """功率管耐压裕量判据（Q15）：按母线+尖峰留裕量，档位 1200/1700/3300V。

    2026-12-22 fix（ClawHub 复审 SDI-1）：未给 --spike（None）时不再按 0V 当尖峰
    给出 PASS/档位建议，改为 UNVERIFIED 并列出所缺输入。
    """
    if vbus <= 0 or (spike_v is not None and spike_v < 0):
        return {"error": "Vbus 必须为正、尖峰不可为负"}
    if spike_v is None:
        return {
            "vbus_V": vbus,
            "spike_V": None,
            "min_required_V": None,
            "suggested_tier_V": None,
            "verdict": {"item": "功率管耐压裕量", "status": "UNVERIFIED",
                        "reason": "缺 --spike（开关尖峰电压）：不按 0V 假设尖峰，不给裕量结论与档位建议"},
            "required_input": ["开关尖峰电压 --spike (V)，需实测或按最恶劣工况给出"],
            "source": "awesome-FOC interview Q15",
        }
    need = vbus + spike_v
    tiers = [60, 100, 150, 200, 250, 300, 400, 500, 600, 650, 800, 1200, 1700, 3300]
    pick = next((t for t in tiers if t >= need * 1.2), None)
    out = {
        "vbus_V": vbus,
        "spike_V": spike_v,
        "min_required_V": round(need, 2),
        "suggested_tier_V": pick,
        "source": "awesome-FOC interview Q15",
    }
    if device_vds is not None:
        ok = device_vds >= need * 1.2
        out["verdict"] = {
            "item": "功率管耐压裕量",
            "status": "PASS" if ok else "FAIL",
            "reason": "器件 %gV vs 母线+尖峰 %gV ×1.2 裕量 = %gV" % (device_vds, need, need * 1.2),
        }
    else:
        out["verdict"] = {"item": "功率管耐压裕量", "status": "UNVERIFIED",
                          "reason": "未提供 --vds，不给默认器件"}
    out["caveats"] = [
        "档位按母线+尖峰留裕量；'2000V'不是标准档位，会被当场纠正（Q15）",
        "先排除测量伪影（长地线耦合假振铃），再区分栅极自振/米勒误导通/功率回路耦合",
        "不要张嘴就'加大栅极电阻'——损耗、发热、交越风险都跟着来（Q15）",
    ]
    return out



def _check_positive(**kwargs):
    """物理参数必须为正/非负；无意义输入 fail-closed，不给假结果。"""
    for name, v in kwargs.items():
        if v is None:
            continue
        # psi_f=0 对表贴式永磁机合法（无永磁磁链场景），只要求非负
        if name in ("deadtime", "deadtime_ns", "driver_delay_ns", "opamp_settle_ns",
                    "adc_hold_ns", "psi_f"):
            if v < 0:
                return "--%s 不可为负（收到 %g）" % (name.replace("_", "-"), v)
        elif v <= 0:
            return "--%s 必须为正（收到 %g）" % (name.replace("_", "-"), v)
    return None

def main():
    p = argparse.ArgumentParser(description="功率级与采样链路选型计算（L0/L1）")
    p.add_argument("--calc", required=True,
                   choices=["brake-resistor", "sampling-window", "bus-cap", "vds-margin", "current-recon"])
    # 2026-12-09 补：bus-cap 实算参数 + 两相电流重构参数
    p.add_argument("--dv-allow", type=float, help="bus-cap：允许母线纹波电压 V（峰峰值）")
    p.add_argument("--esr", type=float, help="bus-cap：电容 ESR 目标 Ω（可选）")
    p.add_argument("--ia", type=float, help="current-recon：A 相电流 A")
    p.add_argument("--ib", type=float, help="current-recon：B 相电流 A")
    p.add_argument("--ic", type=float, help="current-recon：C 相实测 A（可选，用于三相和校验）")
    p.add_argument("--theta-el", type=float, help="current-recon：电角度 °（可选，给了出 dq）")
    p.add_argument("--offset-a", type=float, default=0.0, help="current-recon：A 相零偏 A")
    p.add_argument("--offset-b", type=float, default=0.0, help="current-recon：B 相零偏 A")
    p.add_argument("--offset-c", type=float, default=0.0, help="current-recon：C 相零偏 A")
    p.add_argument("--vdc", type=float, help="母线电压 V")
    p.add_argument("--pmax", type=float, help="最大制动功率 W")
    p.add_argument("--chop-delta", type=float, help="制动开启电压下调量 V")
    p.add_argument("--deadtime-ns", type=float, default=0)
    p.add_argument("--driver-delay-ns", type=float, default=0)
    p.add_argument("--opamp-settle-ns", type=float, default=0)
    p.add_argument("--adc-hold-ns", type=float, default=0)
    p.add_argument("--window-ns", type=float, default=None,
                   help="sampling-window：实测/设计的有效矢量窗口 ns（给出才判 PASS/FAIL）")
    p.add_argument("--i-ripple", type=float, default=0)
    p.add_argument("--freq", type=float, default=0)
    p.add_argument("--spike", type=float, default=None, help="开关尖峰 V（必填，缺则 UNVERIFIED）")
    p.add_argument("--vds", type=float, help="待选器件耐压 V")
    args = p.parse_args()
    # 2026-12-09 修复：本 CLI 的 i-ripple/freq 默认 0（仅 bus-cap 需要），
    # 旧代码把它们连同从别处复制来的键一起做全局正性校验，导致 brake-resistor /
    # sampling-window / vds-margin 三个官方示例一律被拦 "--i-ripple 必须为正（收到 0）"。
    # 键列表收敛到本 CLI 真实存在且必须为正的三个量；其余量由各计算函数内部
    # 的 <=0 / <0 校验兜底，护栏不放松。
    _bad = _check_positive(**{k: args.__dict__.get(k) for k in ("vdc", "pmax", "vds", "dv_allow")})
    if _bad:
        print(json.dumps({"error": _bad, "hint": "物理参数无意义时不给假结果，请修正输入"}, ensure_ascii=False))
        return 1
    if args.esr is not None and args.esr < 0:
        print(json.dumps({"error": "--esr 不可为负（收到 %g）" % args.esr}, ensure_ascii=False))
        return 1

    if args.calc == "brake-resistor":
        if args.vdc is None or args.pmax is None:
            print(json.dumps({"error": "brake-resistor 需要 --vdc 与 --pmax"}, ensure_ascii=False))
            return 1
        out = brake_resistor(args.vdc, args.pmax, args.chop_delta)
    elif args.calc == "sampling-window":
        out = sampling_window(args.deadtime_ns, args.driver_delay_ns,
                              args.opamp_settle_ns, args.adc_hold_ns,
                              window_ns=args.window_ns)
    elif args.calc == "bus-cap":
        out = bus_cap_ripple(args.i_ripple, args.freq, dv_allow=args.dv_allow, esr_ohm=args.esr)
    elif args.calc == "current-recon":
        out = current_recon(args.ia, args.ib, args.theta_el, args.offset_a, args.offset_b,
                            ic=args.ic, offset_c=args.offset_c)
    else:
        if args.vdc is None:
            print(json.dumps({"error": "vds-margin 需要 --vdc"}, ensure_ascii=False))
            return 1
        out = mosfet_vds_margin(args.vdc, args.spike, args.vds)

    out["schema"] = SCHEMA_VERSION
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if "error" not in out else 1




def _safe_main():
    """异常护栏（对齐 motor-pid-tuner）：数值/类型异常转 JSON 错误，不吐 traceback。"""
    hint = "运行 python %s --help 查看必需参数与默认值"
    try:
        sys.exit(main() or 0)
    except (ValueError, ZeroDivisionError, ArithmeticError) as e:
        print(json.dumps({"error": "参数校验未通过: %s" % e, "hint": hint % sys.argv[0]}, ensure_ascii=False))
        sys.exit(1)
    except TypeError as e:
        print(json.dumps({"error": "参数类型错误: %s" % e, "hint": hint % sys.argv[0]}, ensure_ascii=False))
        sys.exit(1)


if __name__ == "__main__":
    _safe_main()
