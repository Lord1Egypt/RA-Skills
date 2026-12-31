#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""元器件选型替代核对与低功耗电流/续航预算（hw-part-selection，纯标准库）。

纪律：
  1. 数字脚序相同不等于功能脚序相同（三极管 SOT-23 脚序映射替换可致整批报废）。
  2. 参数比较必须带单位（做量纲换算）与方向（min/max）；缺参数/缺单位/缺方向一律「未判定」，绝不判过。
  3. 库存为 0 或生命周期停产直接拦截；库存未提供标未判定，不默认有货。
  4. 即使全部通过也只给「可进入打样验证候选」，不替用户下量产切换结论。
"""
from __future__ import annotations

import argparse
import io
import json
import sys

# 单位归一：先统一 lower 并把 µ/μ→u、ω/Ω 统一
_UNIT_RAW = {
    "v": (1.0, "V"), "mv": (1e-3, "V"), "kv": (1e3, "V"),
    "a": (1.0, "A"), "ma": (1e-3, "A"), "ua": (1e-6, "A"), "na": (1e-9, "A"),
    "w": (1.0, "W"), "mw": (1e-3, "W"), "kw": (1e3, "W"), "uw": (1e-6, "W"),
    "ohm": (1.0, "ohm"), "kohm": (1e3, "ohm"), "uohm": (1e-6, "ohm"),
    "hz": (1.0, "Hz"), "khz": (1e3, "Hz"), "mhz": (1e6, "Hz"), "ghz": (1e9, "Hz"),
    "mm": (1.0, "mm"), "um": (1e-3, "mm"), "nm": (1e-6, "mm"), "cm": (10.0, "mm"),
    "s": (1.0, "s"), "ms": (1e-3, "s"), "us": (1e-6, "s"), "ns": (1e-9, "s"),
    "pf": (1e-12, "F"), "nf": (1e-9, "F"), "uf": (1e-6, "F"), "f": (1.0, "F"),
    "c": (1.0, "degC"), "degc": (1.0, "degC"),
    "%": (1.0, "percent"), "percent": (1.0, "percent"),
}


def norm_unit(u):
    s = str(u or "").strip().lower()
    for ch in ("µ", "μ"):
        s = s.replace(ch, "u")
    s = s.replace("ω", "ohm").replace("Ω", "ohm")
    return s


def convert_unit(value, unit):
    """返回 (base_value, dimension) 或抛 ValueError（单位未知/非数值）。"""
    if value is None or isinstance(value, bool):
        raise ValueError("数值为空或非数值")
    v = float(value)
    nu = norm_unit(unit)
    if nu in ("ω", "Ω"):
        nu = "ohm"
    if nu in ("mohm", "兆欧", "毫欧"):
        raise ValueError("电阻单位 MΩ/mΩ 大小写归一后存在兆欧/毫欧歧义，请换算成数值（如 2200000）配单位 'ohm' 再比较")
    if nu not in _UNIT_RAW:
        raise ValueError(f"未识别的单位 {unit!r}（支持 V/mV、A/mA/uA、ohm/kohm、Hz/MHz、mm/um、F/uF、°C、% 等）")
    factor, dim = _UNIT_RAW[nu]
    return v * factor, dim


def _norm_pkg(p):
    return "".join(ch for ch in str(p or "").upper() if ch.isalnum())


def _norm_func(f):
    return str(f or "").strip().upper()


def _finding(id_, sev, detail, action=""):
    return {"id": id_, "severity": sev, "detail": detail, "action": action}


def compare_parts(ref, cand):
    findings, unverified, manual_checks = [], [], []
    mpns = f"{ref.get('mpn', '(参考料号未填)')} -> {cand.get('mpn', '(候选料号未填)')}"

    # 1. 封装比对
    rp, cp = ref.get("package"), cand.get("package")
    if not rp or not cp:
        unverified.append(f"{mpns}：封装字段缺失（ref={rp!r}, cand={cp!r}），未判定焊盘是否一致")
    elif _norm_pkg(rp) != _norm_pkg(cp):
        findings.append(_finding("P-PKG-DIFF", "ERROR",
                                 f"封装不一致：参考料为 {rp!r}，候选料为 {cp!r}（{mpns}）",
                                 "除非已核对封装焊盘图（land pattern）与 3D 干涉确认兼容，否则不可直接沿用同一 PCB 焊盘替换"))

    # 2. 脚序映射：功能脚序而非数字脚序
    rpm = ref.get("pin_map") or {}
    cpm = cand.get("pin_map") or {}
    if not rpm or not cpm:
        unverified.append(f"{mpns}：pin_map（引脚号→功能名，如 1:B）缺失或不完整，未核对引脚功能映射")
    else:
        common = sorted(set(rpm) & set(cpm), key=lambda x: int(x) if str(x).isdigit() else 9999)
        only_ref = sorted(set(rpm) - set(cpm))
        only_cand = sorted(set(cpm) - set(rpm))
        if only_ref or only_cand:
            findings.append(_finding("P-PIN-SET-DIFF", "ERROR",
                                     f"引脚号集合不一致：仅参考料有的脚 {only_ref}，仅候选料有的脚 {only_cand}",
                                     "核对封装引脚数（含散热焊盘 EP）是否一致"))
        diffs, numeric_only = [], []
        for pin in common:
            rf, cf = _norm_func(rpm[pin]), _norm_func(cpm[pin])
            if rf.isdigit() or cf.isdigit():
                numeric_only.append(pin)
            if rf != cf:
                diffs.append((pin, rpm[pin], cpm[pin]))
        if diffs:
            desc = "；".join(f"引脚 {p}：参考为 {a!r}，候选为 {b!r}" for p, a, b in diffs)
            findings.append(_finding("P-PIN-FUNC-MAP", "ERROR",
                                     f"引脚号→功能映射不一致（数字脚序相同但功能脚不同）：{desc}（{mpns}）",
                                     "严禁凭「都是 SOT-23 三极管」直接替换；改 PCB 或换型号并核对官方 datasheet 脚位图（C/B/E、D/G/S）"))
        if numeric_only:
            unverified.append(f"{mpns}：pin_map 中脚 {numeric_only} 的值仍是数字而非功能名（如 B/E/C 或 D/G/S），数字脚序不能证明功能映射一致")
        manual_checks.append(f"{mpns}：额外用原厂 datasheet 确认两侧封装图视角一致（顶视还是底视），以及字母脚序对应的实际极性。")

    # 3. 参数带单位与方向比较
    rparams = ref.get("params") or {}
    cparams = cand.get("params") or {}
    param_results = {}
    if not isinstance(rparams, dict) or not rparams:
        unverified.append(f"{mpns}：参考料未提供 params 参数规格表（空/缺失），未核对任何电气参数余量（fail-closed：不判为可打样）")
    elif not isinstance(cparams, dict) or not cparams:
        unverified.append(f"{mpns}：候选料未提供 params 参数表（空/缺失），全部参数余量未核对（fail-closed：不判为可打样）")
    for name, rspec in rparams.items():
        if not isinstance(rspec, dict):
            unverified.append(f"参数 {name} 参考定义不是 {{value, unit, direction}} 对象，未判定")
            continue
        direction = rspec.get("direction")
        if direction not in ("min", "max"):
            unverified.append(f"参数 {name} 缺少有效 direction（须 'min' 表示候选不得低于参考，或 'max' 表示候选不得高于参考），未判定")
            continue
        cspec = cparams.get(name)
        if not isinstance(cspec, dict) or "value" not in cspec:
            unverified.append(f"参数 {name}：候选料未提供参数值，未判定（参考要求 {direction} {rspec.get('value')} {rspec.get('unit')}）")
            param_results[name] = "UNVERIFIED_MISSING"
            continue
        try:
            rv, rdim = convert_unit(rspec.get("value"), rspec.get("unit"))
            cv, cdim = convert_unit(cspec.get("value"), cspec.get("unit"))
        except (ValueError, TypeError) as e:
            unverified.append(f"参数 {name} 单位/数值校验未通过：{e}；参考={rspec.get('value')} {rspec.get('unit')!r}，候选={cspec.get('value')} {cspec.get('unit')!r}，按未判定处理")
            param_results[name] = "UNVERIFIED_UNIT"
            continue
        if rdim != cdim:
            unverified.append(f"参数 {name} 量纲不一致（参考 {rdim} vs 候选 {cdim}），禁止跨量纲换算，按未判定处理")
            param_results[name] = "UNVERIFIED_DIM_MISMATCH"
            continue
        ok = (cv >= rv - abs(rv) * 1e-9) if direction == "min" else (cv <= rv + abs(rv) * 1e-9)
        ratio = (cv / rv) if rv != 0 else None
        param_results[name] = "PASS" if ok else "FAIL"
        if not ok:
            sym = "≥" if direction == "min" else "≤"
            findings.append(_finding("P-PARAM-FAIL", "ERROR",
                                     f"参数 {name} 不达标：要求 {sym} {rv:.6g} {rdim}，候选实测标称 {cv:.6g} {cdim}（比值 {ratio:.4g}）" if ratio is not None else f"参数 {name} 不达标",
                                     "提高选型档位或重新核算电路余量，不可把方向颠倒后当成满足"))

    # 4. 库存与生命周期
    stock = cand.get("stock")
    if stock is None:
        unverified.append(f"{mpns}：候选料未提供 stock 现货库存数，须向原厂/授权代理核实真实可订量与批次（不默认有货）")
    else:
        try:
            s_val = int(stock)
            if s_val <= 0:
                findings.append(_finding("P-STOCK-ZERO", "ERROR",
                                         f"候选料现货库存为 {s_val}（参考料库存 {ref.get('stock')}）：无现货可订，不能写入正式选料单（{mpns}）",
                                         "更换有现货且生命周期正常的替代型号，或确认原厂交期后再做项目排期"))
            elif s_val < 100:
                findings.append(_finding("P-STOCK-LOW", "WARN", f"候选料现货库存仅 {s_val}，批量采购前须确认批次一致性与后续供货", "核对多仓现货与原厂在途量"))
        except (TypeError, ValueError):
            unverified.append(f"{mpns}：stock 字段不是整数 {stock!r}，未判定库存")

    lc = str(cand.get("lifecycle", "unknown") or "unknown").strip().lower()
    if lc in ("eol", "obsolete", "discontinued", "停产"):
        findings.append(_finding("P-LIFECYCLE-EOL", "ERROR", f"候选料生命周期标记为 {lc}（已停产/淘汰），不可用于新设计量产", "选用 active 状态型号"))
    elif lc in ("nrnd", "not_recommended", "不推荐新设计"):
        findings.append(_finding("P-LIFECYCLE-NRND", "WARN", f"候选料生命周期为 {lc}（不推荐用于新设计）", "优先选 active 替代料，核对长期供货承诺"))
    elif lc in ("unknown", "未知"):
        unverified.append(f"{mpns}：候选料未提供生命周期状态（active/nrnd/eol），按未知处理未判定")

    # 5. 材质/工艺批次切换（高频与射频关键）
    rmat, cmat = ref.get("material"), cand.get("material")
    if (rmat and cmat and rmat != cmat) or bool(cand.get("material_change")):
        findings.append(_finding("P-MATERIAL-BATCH", "WARN",
                                 f"材质/工艺物料发生变化（参考 material={rmat!r}，候选 material={cmat!r}）：铜箔粗糙度与介质材料切换会显著改变高频插损",
                                 "28 GHz 实测案例中铜箔粗糙度物料切换插损相差 31%；高频/射频应用必须实测插损/阻抗与批次一致性，不能只按标称型号替换"))

    errs = sum(1 for f in findings if f["severity"] == "ERROR")
    warns = sum(1 for f in findings if f["severity"] == "WARN")
    status = "reject" if errs else ("conditional_sample_review" if (unverified or warns) else "candidate_for_sample_test")
    return {
        "reference": ref.get("mpn"), "candidate": cand.get("mpn"),
        "selectionStatus": status,
        "summary": {"errors": errs, "warnings": warns, "unverifiedItems": len(unverified)},
        "findings": findings, "paramResults": param_results, "unverified": unverified, "manualChecks": manual_checks,
        "limitsNote": "本核对通过最多说明具备打样对比验证资格；量产切换须经样品实测、批次一致性与供应协议确认，由设计负责人批准。",
    }


def current_budget(profile):
    states = profile.get("states") or []
    if not states:
        raise ValueError("profile.states 不能为空，每项需含 current_uA 与 duration_s")
    cycle_s = 0.0
    charge_uas = 0.0
    state_rows = []
    for st in states:
        i = float(st["current_uA"])
        t = float(st["duration_s"])
        if i < 0 or t <= 0:
            raise ValueError(f"状态 {st.get('name')} 电流须非负、时长须为正")
        cycle_s += t
        charge_uas += i * t
        state_rows.append({"name": st.get("name"), "current_uA": i, "duration_s": t, "dutyPct": None})
    for r in state_rows:
        r["dutyPct"] = round(r["duration_s"] / cycle_s * 100, 4)

    state_avg_ua = charge_uas / cycle_s
    branch_avg_ua = 0.0
    branch_rows = []
    for br in profile.get("branches", []):
        v = float(br["voltage_v"])
        r = float(br["resistance_ohm"])
        if r <= 0:
            raise ValueError(f"支路 {br.get('name')} 电阻必须为正数")
        duty = float(br.get("duty", 1.0))
        if not (0.0 <= duty <= 1.0):
            raise ValueError("支路 duty 必须在 0~1 之间")
        # I = V/R (A) -> µA 乘 1e6
        i_ua = (v / r) * 1e6 * duty
        branch_avg_ua += i_ua
        branch_rows.append({"name": br.get("name"), "voltageV": v, "resistanceOhm": r, "duty": duty, "avgCurrent_uA": round(i_ua, 4)})

    total_avg_ua = state_avg_ua + branch_avg_ua
    out = {
        "cycleTime_s": round(cycle_s, 6),
        "stateOnlyAverageCurrent_uA": round(state_avg_ua, 4),
        "resistiveBranchesAverageCurrent_uA": round(branch_avg_ua, 4),
        "totalAverageCurrent_uA": round(total_avg_ua, 4),
        "branchShareOfTotalPct": round(branch_avg_ua / total_avg_ua * 100, 2) if total_avg_ua > 0 else 0.0,
        "states": state_rows,
        "resistiveBranches": branch_rows,
        "unverified": [
            "各状态电流是否已包含电源芯片静态电流（LDO Iq / DC-DC 轻载静态电流）与传感器/上拉漏电？未含则实际电流更高。",
            "电阻支路电压是否随电池电压或 IO 掉电变化：上拉若接到断电 IO 口或关断的电源轨，实际持续电流会与稳态计算不同。",
            "电池自放电、低温内阻上升与老化容量衰减是否已计入 derating 折扣系数。",
        ],
    }
    bmah = profile.get("battery_mAh")
    years = profile.get("years")
    if bmah is not None and years is not None:
        cap = float(bmah)
        yrs = float(years)
        der = float(profile.get("derating", 1.0))
        if cap <= 0 or yrs <= 0 or not (0 < der <= 1.0):
            raise ValueError("battery_mAh>0、years>0 且 0<derating<=1 才有效")
        eff_mah = cap * der
        req_ua = (eff_mah * 1000.0) / (yrs * 365.25 * 24.0)
        life_y = (eff_mah * 1000.0) / (total_avg_ua * 24.0 * 365.25) if total_avg_ua > 0 else float("inf")
        out["batteryBudget"] = {
            "capacityMah": cap, "derating": der, "effectiveCapacityMah": round(eff_mah, 3), "targetYears": yrs,
            "maxAllowedAvgCurrent_uA": round(req_ua, 3), "estimatedLifeYears": round(life_y, 3),
            "meetsLifeBudget": total_avg_ua <= req_ua,
        }
    return out


def load_json(fp):
    return json.load(io.open(fp, encoding="utf-8-sig"))


def run_offline_selftest():
    checks = 0
    ref = {
        "mpn": "REF-A", "package": "SOT-23", "lifecycle": "active", "stock": 10000,
        "pin_map": {"1": "B", "2": "E", "3": "C"},
        "params": {"vceo": {"value": 40, "unit": "V", "direction": "min"}, "vcesat": {"value": 0.3, "unit": "V", "direction": "max"}},
    }
    good = {
        "mpn": "CAND-GOOD", "package": "SOT23", "lifecycle": "active", "stock": 5000,
        "pin_map": {"1": "B", "2": "E", "3": "C"},
        "params": {"vceo": {"value": 0.05, "unit": "kV", "direction": "min"}, "vcesat": {"value": 250, "unit": "mV", "direction": "max"}},
    }
    r1 = compare_parts(ref, good)
    assert r1["summary"]["errors"] == 0, r1
    checks += 1
    # 经典三极管脚序映射坑：1 脚都是 B，但 2/3 脚 C/E 对调；参数换算刚好也全过 -> 仍必须拦截
    bad_pin = json.loads(json.dumps(good))
    bad_pin["pin_map"] = {"1": "B", "2": "C", "3": "E"}
    r2 = compare_parts(ref, bad_pin)
    assert any(x["id"] == "P-PIN-FUNC-MAP" for x in r2["findings"]) and r2["selectionStatus"] == "reject", r2
    # 单位换算正确性：缺单位必须未判定
    bad_u = json.loads(json.dumps(good))
    bad_u["params"]["vceo"]["unit"] = None
    r3 = compare_parts(ref, bad_u)
    assert r3["summary"]["errors"] == 0 and r3["selectionStatus"] == "conditional_sample_review" and r3["paramResults"]["vceo"] == "UNVERIFIED_UNIT"
    checks += 1
    # 库存为 0 拦截 + 上拉电阻电流核算：3V/2.2MΩ = 1.3636 µA
    zstock = dict(good, stock=0)
    assert any(x["id"] == "P-STOCK-ZERO" for x in compare_parts(ref, zstock)["findings"])
    cb = current_budget({
        "states": [{"name": "sleep", "current_uA": 18.26, "duration_s": 1.0}],
        "branches": [{"name": "pullup_2M2", "voltage_v": 3.0, "resistance_ohm": 2200000}],
        "battery_mAh": 1000, "years": 3, "derating": 0.7,
    })
    assert abs(cb["resistiveBranchesAverageCurrent_uA"] - 1.3636) < 1e-3, cb
    assert abs(cb["totalAverageCurrent_uA"] - (18.26 + 1.36363636)) < 1e-3
    assert cb["batteryBudget"]["meetsLifeBudget"] is True
    checks += 1
    print(f"selftest OK ({checks} checks passed)")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(description="元器件替代封装/功能脚序/带单位参数/库存核对与电流续航预算")
    ap.add_argument("--selftest", action="store_true", help="离线自测并返回退出码 0")
    sub = ap.add_subparsers(dest="cmd")

    cp = sub.add_parser("compare", help="以参考料规格为基准对比一个或多个候选料")
    cp.add_argument("--ref", required=True, help="参考料规格 JSON 路径")
    cp.add_argument("--cand", required=True, nargs="+", help="一个或多个候选料规格 JSON 路径")

    cb = sub.add_parser("budget-current", help="按占空比状态与静态电阻支路核算平均电流与电池续航")
    cb.add_argument("--profile", required=True, help="电流预算 JSON 文件路径")
    return ap


def main(argv=None):
    try:
        args = build_parser().parse_args(sys.argv[1:] if argv is None else list(argv))
    except SystemExit as e:
        return int(e.code or 0)
    if args.selftest:
        return run_offline_selftest()
    try:
        if args.cmd == "compare":
            ref = load_json(args.ref)
            results = [compare_parts(ref, load_json(p)) for p in args.cand]
            results.sort(key=lambda r: (r["summary"]["errors"], r["summary"]["warnings"], r["summary"]["unverifiedItems"]))
            out = {"reference": ref.get("mpn"), "results": results,
                   "recommendedSampleOrder": [r["candidate"] for r in results if r["selectionStatus"] != "reject"],
                   "note": "recommendedSampleOrder 只是进入打样对比验证的建议顺序（已剔除 reject 项），不是量产替换批准。"}
            print(json.dumps(out, ensure_ascii=False, indent=2))
            return 0 if any(r["selectionStatus"] != "reject" for r in results) else 1
        if args.cmd == "budget-current":
            out = current_budget(load_json(args.profile))
            print(json.dumps(out, ensure_ascii=False, indent=2))
            bb = out.get("batteryBudget")
            return 1 if (bb and not bb["meetsLifeBudget"]) else 0
        build_parser().print_help()
        return 2
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
