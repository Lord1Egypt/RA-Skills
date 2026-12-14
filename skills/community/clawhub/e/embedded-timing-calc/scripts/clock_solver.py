# -*- coding: utf-8 -*-
"""时钟树求解器：晶振 + 目标主频 → PLL 整链 + 总线分频 + Flash 等待 + 校验。

设计原则：
  - 只做「能算准」的部分；芯片表逐条引 RM/DS，未收录芯片明确拒绝。
  - 输出每个方案都带公式、判定与来源；无解时指出是哪条约束卡住。
  - 不联网、不依赖第三方库。
"""
from __future__ import annotations

import copy
import glob
import json
import os
import re

CHIP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "chips")

# AHB/APB 允许的分频系数（Cortex-M 常见档位）
AHB_DIVS = (1, 2, 4, 8, 16, 64, 128, 256, 512)
APB_DIVS = (1, 2, 4, 8, 16)


class ClockError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def list_chips():
    out = []
    for p in sorted(glob.glob(os.path.join(CHIP_DIR, "*.json"))):
        try:
            d = json.load(open(p, encoding="utf-8"))
            out.append(d.get("chip", os.path.basename(p)))
        except (OSError, ValueError):
            continue
    return out


def load_chip(name):
    if not name:
        raise ClockError("E_CHIP", "必须给 --chip（例：STM32F407）")
    key = name.strip().upper()
    for p in glob.glob(os.path.join(CHIP_DIR, "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        names = [d.get("chip", "")] + list(d.get("aliases") or [])
        for n in names:
            if n and (key == n.upper() or key.startswith(n.upper())):
                d["_path"] = p
                return d
    raise ClockError(
        "E_CHIP_UNKNOWN",
        "未收录芯片 %s。当前只收录：%s。未收录时不猜，请查 RM/DS 后自行核对。"
        % (name, "、".join(list_chips()) or "（空）"))


def _iter_flash_ranges(chip):
    fw = chip.get("flash_wait")
    if not fw:
        return []
    ranges = fw.get("ranges")
    if ranges:
        return list(ranges)
    return [fw]


def _select_flash_range(chip, vdd=None, warns=None, notes=None):
    """按 VDD 选 Flash 等待档。相邻电压档交界取更高电压档（等待更少）。

    未给 VDD 时走芯片表默认 voltage（现有表为 2.7-3.6 V），多档表写入 notes（说明，不视为失败）。
    """
    if chip.get("_flash_range"):
        return chip["_flash_range"]
    fw = chip.get("flash_wait")
    if not fw:
        return None
    ranges = _iter_flash_ranges(chip)
    default_label = fw.get("voltage") or fw.get("default_voltage")
    if vdd is None:
        chosen = None
        for r in ranges:
            if r.get("voltage") == default_label:
                chosen = r
                break
        if chosen is None:
            chosen = ranges[0] if ranges else None
        if notes is not None and fw.get("ranges") and chosen:
            notes.append("未指定 VDD，已按 %s 查 Flash 等待表" % chosen.get("voltage", default_label))
        return chosen
    candidates = []
    for r in ranges:
        vmin, vmax = r.get("vmin"), r.get("vmax")
        if vmin is None or vmax is None:
            continue
        if vmin <= vdd <= vmax:
            candidates.append(r)
    if not candidates:
        if warns is not None:
            warns.append("VDD %g V 不在已收录的 Flash 等待电压档内" % vdd)
        return None
    # 2.7/2.4/2.1 V 交界：取 vmin 更大的更高电压档
    candidates.sort(key=lambda r: (r.get("vmin") or 0, r.get("vmax") or 0), reverse=True)
    return candidates[0]


def _chip_for_voltage(chip, vdd=None, warns=None, notes=None):
    """返回按电压调整过的芯片表副本，不修改 load_chip 的缓存对象。"""
    out = copy.deepcopy(chip)
    out["_vdd"] = vdd
    out["_vdd_specified"] = vdd is not None
    fw = _select_flash_range(out, vdd, warns, notes)
    if fw:
        out["_flash_range"] = fw
        if fw.get("sysclk_max"):
            out["sysclk_max"] = min(out["sysclk_max"], fw["sysclk_max"])
    return out


def _flash_wait(chip, hclk, vdd=None):
    if vdd is None:
        vdd = chip.get("_vdd")
    fw = _select_flash_range(chip, vdd)
    if not fw:
        return None
    for limit, ws in fw.get("table", []):
        if hclk <= limit:
            return ws
    return None


def _bus_divs(chip):
    """按上限选最小分频（性能最高且不超限）。"""
    bus = chip["bus"]
    return bus


def _pick_div(freq, limit, divs):
    for d in divs:
        if freq / d <= limit:
            return d
    return None


def _base_solution(chip, sysclk):
    bus = _bus_divs(chip)
    ahb = _pick_div(sysclk, bus["AHB_max"], AHB_DIVS)
    if ahb is None:
        return None
    hclk = sysclk / ahb
    apb1 = _pick_div(hclk, bus["APB1_max"], APB_DIVS)
    apb2 = _pick_div(hclk, bus["APB2_max"], APB_DIVS)
    if apb1 is None or apb2 is None:
        return None
    pclk1 = hclk / apb1
    pclk2 = hclk / apb2
    return {
        "sysclk": sysclk,
        "hclk": hclk,
        "pclk1": pclk1,
        "pclk2": pclk2,
        "ahb_div": ahb,
        "apb1_div": apb1,
        "apb2_div": apb2,
        "flash_ws": _flash_wait(chip, hclk),
        "flash_voltage": (_select_flash_range(chip) or {}).get("voltage"),
        "overdrive": bool(
            chip.get("sysclk_max_no_overdrive")
            and sysclk > chip["sysclk_max_no_overdrive"] + 1
            and (chip.get("_flash_range") or {}).get("overdrive", True)
        ),
    }


def _solve_f4(chip, xtal, target, need_usb):
    pll = chip["pll"]
    sols = []
    bind = {"m": 0, "n": 0, "p": 0, "q": 0}
    for m in range(pll["m"][0], pll["m"][1] + 1):
        fin = xtal / m
        if not (pll["input"][0] <= fin <= pll["input"][1]):
            continue
        bind["m"] += 1
        for n in range(pll["n"][0], pll["n"][1] + 1):
            vco = fin * n
            if not (pll["vco"][0] <= vco <= pll["vco"][1]):
                continue
            bind["n"] += 1
            for p in pll["p"]:
                sysclk = vco / p
                if sysclk > chip["sysclk_max"]:
                    continue
                bind["p"] += 1
                q = None
                if need_usb:
                    qs = [qq for qq in range(pll["q"][0], pll["q"][1] + 1)
                          if abs(vco / qq - 48e6) <= 48e6 * 0.002]
                    if not qs:
                        continue
                    q = min(qs, key=lambda qq: abs(vco / qq - 48e6))
                    bind["q"] += 1
                base = _base_solution(chip, sysclk)
                if not base:
                    continue
                sol = dict(base)
                sol.update({"m": m, "n": n, "p": p, "q": q, "vco": vco, "fin": fin,
                            "src": "HSE"})
                sol["errors"], sol["warnings"] = _check_solution(chip, sol, need_usb)
                sols.append(sol)
    return sols, bind


def _solve_g4(chip, xtal, target, need_usb):
    pll = chip["pll"]
    sols = []
    bind = {"m": 0, "n": 0, "p": 0, "q": 0}
    for m in range(pll["m"][0], pll["m"][1] + 1):
        fin = xtal / m
        if not (pll["input"][0] <= fin <= pll["input"][1]):
            continue
        bind["m"] += 1
        for n in range(pll["n"][0], pll["n"][1] + 1):
            vco = fin * n
            if not (pll["vco"][0] <= vco <= pll["vco"][1]):
                continue
            bind["n"] += 1
            for p in range(pll["p"][0], pll["p"][1] + 1):
                sysclk = vco / p
                if sysclk > chip["sysclk_max"]:
                    continue
                bind["p"] += 1
                q = None
                if need_usb:
                    qs = [qq for qq in range(pll["q"][0], pll["q"][1] + 1)
                          if abs(vco / qq - 48e6) <= 48e6 * 0.002]
                    if not qs:
                        continue
                    q = min(qs, key=lambda qq: abs(vco / qq - 48e6))
                    bind["q"] += 1
                base = _base_solution(chip, sysclk)
                if not base:
                    continue
                sol = dict(base)
                sol.update({"m": m, "n": n, "p": p, "q": q, "vco": vco, "fin": fin,
                            "src": "HSE"})
                sol["errors"], sol["warnings"] = _check_solution(chip, sol, need_usb)
                sols.append(sol)
    return sols, bind


def _solve_f1(chip, xtal, target, need_usb):
    pll = chip["pll"]
    sols = []
    bind = {"mul": 0}
    for src_name, src_hz, div2 in (("HSE", xtal, False),
                                   ("HSE/2", xtal / 2, True),
                                   ("HSI/2", 4e6, False)):
        for mul in range(pll["mul"][0], pll["mul"][1] + 1):
            sysclk = src_hz * mul
            if sysclk > chip["sysclk_max"]:
                continue
            bind["mul"] += 1
            if need_usb and sysclk not in chip["usb"]["allowed_pll_hz"]:
                continue
            base = _base_solution(chip, sysclk)
            if not base:
                continue
            sol = dict(base)
            sol.update({"mul": mul, "src": src_name, "hse_div2": div2,
                        "vco": sysclk, "fin": src_hz,
                        "m": None, "n": None, "p": None, "q": None})
            sol["errors"], sol["warnings"] = _check_solution(chip, sol, need_usb)
            sols.append(sol)
    return sols, bind


def _solve_generic(chip, xtal, target, need_usb):
    """通用 PLL 求解：使用芯片表里的 M/N/P/Q 范围与 VCO 窗（H5/H7 这类）。

    对目标主频只试 vco/target 附近的 P，避免 M×N×P 全枚举。
    """
    pll = chip["pll"]
    p_lo, p_hi = pll["p"]

    def _p_ok(p):
        if pll.get("p_even_or_one"):
            return p == 1 or p % 2 == 0
        if pll.get("p_even"):
            return p % 2 == 0
        return True

    sols = []
    bind = {"m": 0, "n": 0, "p": 0, "q": 0}
    for m in range(pll["m"][0], pll["m"][1] + 1):
        fin = xtal / m
        if not (pll["input"][0] <= fin <= pll["input"][1]):
            continue
        bind["m"] += 1
        for n in range(pll["n"][0], pll["n"][1] + 1):
            vco = fin * n
            if not (pll["vco"][0] <= vco <= pll["vco"][1]):
                continue
            bind["n"] += 1
            if target:
                p0 = int(round(vco / target))
                cands = [p for p in (p0 - 2, p0 - 1, p0, p0 + 1, p0 + 2)
                         if p_lo <= p <= p_hi and _p_ok(p)]
            else:
                cands = [p for p in range(p_lo, p_hi + 1) if _p_ok(p)]
            for p in cands:
                sysclk = vco / p
                if sysclk > chip["sysclk_max"]:
                    continue
                bind["p"] += 1
                q = None
                if need_usb:
                    qs = [qq for qq in range(pll["q"][0], pll["q"][1] + 1)
                          if abs(vco / qq - 48e6) <= 48e6 * 0.002]
                    if not qs:
                        continue
                    q = min(qs, key=lambda qq: abs(vco / qq - 48e6))
                    bind["q"] += 1
                base = _base_solution(chip, sysclk)
                if not base:
                    continue
                sol = dict(base)
                sol.update({"m": m, "n": n, "p": p, "q": q, "vco": vco, "fin": fin,
                            "src": "HSE"})
                sol["errors"], sol["warnings"] = _check_solution(chip, sol, need_usb)
                sols.append(sol)
    return sols, bind


def _solve_u5(chip, xtal, target, need_usb):
    """U5：SYSCLK 来自 PLL1R（1 或偶数 2–128），不是 PLL1P。"""
    pll = chip["pll"]
    sols = []
    bind = {"m": 0, "n": 0, "r": 0}
    for m in range(pll["m"][0], pll["m"][1] + 1):
        fin = xtal / m
        if not (pll["input"][0] <= fin <= pll["input"][1]):
            continue
        bind["m"] += 1
        for n in range(pll["n"][0], pll["n"][1] + 1):
            vco = fin * n
            if not (pll["vco"][0] <= vco <= pll["vco"][1]):
                continue
            bind["n"] += 1
            r0 = int(round(vco / target)) if target else 2
            cands = [r for r in (r0 - 2, r0 - 1, r0, r0 + 1, r0 + 2)
                     if r == 1 or (2 <= r <= pll["r"][1] and r % 2 == 0)]
            for r in cands:
                sysclk = vco / r
                if sysclk > chip["sysclk_max"]:
                    continue
                bind["r"] += 1
                base = _base_solution(chip, sysclk)
                if not base:
                    continue
                sol = dict(base)
                sol.update({"m": m, "n": n, "p": None, "q": None, "r": r,
                            "vco": vco, "fin": fin, "src": "HSE"})
                sol["errors"], sol["warnings"] = _check_solution(chip, sol, need_usb)
                sols.append(sol)
    return sols, bind


def _check_solution(chip, sol, need_usb, skip_bus=()):
    errs = []
    warns = []
    sysclk = sol["sysclk"]
    if sysclk > chip["sysclk_max"]:
        errs.append("SYSCLK %.3f MHz 超过上限 %.3f MHz" % (sysclk / 1e6, chip["sysclk_max"] / 1e6))
    bus = chip["bus"]
    if "AHB" not in skip_bus and sol["hclk"] > bus["AHB_max"] + 1:
        errs.append("HCLK 超 AHB 上限")
    if "APB1" not in skip_bus and sol["pclk1"] > bus["APB1_max"] + 1:
        errs.append("PCLK1 超 APB1 上限")
    if "APB2" not in skip_bus and sol["pclk2"] > bus["APB2_max"] + 1:
        errs.append("PCLK2 超 APB2 上限")
    if sol.get("flash_ws") is None and chip.get("flash_wait"):
        errs.append("Flash 等待周期超出表范围")
    if need_usb:
        if chip["model"] == "f1":
            if sysclk not in chip["usb"]["allowed_pll_hz"]:
                errs.append("USB 需要 PLL=48/72 MHz，当前 %.3f MHz" % (sysclk / 1e6))
        else:
            if not sol.get("q"):
                errs.append("USB 需要 PLLQ，当前 VCO 无法整除出 48 MHz")
            else:
                f = sol["vco"] / sol["q"]
                if abs(f - 48e6) > 48e6 * 0.002:
                    errs.append("USB 时钟偏差超 0.2%%（%.3f MHz）" % (f / 1e6))
    if not chip.get("flash_wait"):
        warns.append(chip.get("flash_note") or "该芯片 Flash 等待周期未收录，需查 RM")
    return errs, warns


def solve(chip_name, xtal, target=None, need_usb=False, top=3, vdd=None):
    chip = load_chip(chip_name)
    volt_warns = []
    volt_notes = []
    chip = _chip_for_voltage(chip, vdd, volt_warns, volt_notes)
    if not chip.get("solve", True):
        raise ClockError(
            "E_SOLVE_UNSUPPORTED",
            "%s 已支持 .ioc 校验，但 PLL 整数/VCO 窗待复核，暂不支持从晶振反推；"
            "请用 --ioc 校验现有配置，或先补芯片表。" % chip["chip"])
    if xtal <= 0:
        raise ClockError("E_ARG", "晶振频率必须为正数")
    if not (chip["xtal"]["min"] <= xtal <= chip["xtal"]["max"]):
        raise ClockError(
            "E_XTAL",
            "晶振 %g MHz 不在 %s 的 HSE 范围 %.1f–%.1f MHz"
            % (xtal / 1e6, chip["chip"], chip["xtal"]["min"] / 1e6, chip["xtal"]["max"] / 1e6))
    target = target or chip["sysclk_max"]
    if target <= 0:
        raise ClockError("E_ARG", "目标主频必须为正数")

    model = chip["model"]
    if model == "f1":
        sols, bind = _solve_f1(chip, xtal, target, need_usb)
    elif model == "f4":
        sols, bind = _solve_f4(chip, xtal, target, need_usb)
    elif model == "g4":
        sols, bind = _solve_g4(chip, xtal, target, need_usb)
    elif model in ("h5", "h7", "u0"):
        sols, bind = _solve_generic(chip, xtal, target, need_usb)
    elif model == "u5":
        sols, bind = _solve_u5(chip, xtal, target, need_usb)
    else:
        raise ClockError("E_MODEL", "芯片 %s 的 PLL 模型 %s 未实现" % (chip["chip"], model))

    sols = [s for s in sols if not s["errors"]]
    pref = chip.get("preferred_input")
    if pref:
        sols.sort(key=lambda s: (abs(s["sysclk"] - target), abs(s.get("fin", 0) - pref),
                                 s["vco"], (s.get("m") or 0) + (s.get("n") or 0)))
    else:
        sols.sort(key=lambda s: (abs(s["sysclk"] - target), s["vco"],
                                 (s.get("m") or 0) + (s.get("n") or 0)))
    # 同一 sysclk 只留一个最优
    uniq = []
    seen = set()
    for s in sols:
        k = (round(s["sysclk"]), s.get("q"))
        if k in seen:
            continue
        seen.add(k)
        uniq.append(s)
    if not uniq:
        binding = _explain_binding(chip, xtal, target, need_usb, bind)
        raise ClockError("E_NO_SOLUTION", binding)
    return {
        "chip": chip["chip"],
        "model": model,
        "xtal": xtal,
        "target": target,
        "need_usb": need_usb,
        "solutions": uniq[:top],
        "warnings": ([
            "目标 %.3f MHz 超过 %s 的 SYSCLK 上限 %.3f MHz，以下为最接近的可行值"
            % (target / 1e6, chip["chip"], chip["sysclk_max"] / 1e6)
        ] if target > chip["sysclk_max"] else []) + volt_warns,
        "sources": chip.get("sources", []),
        "flash_note": chip.get("flash_note"),
        "vdd": vdd,
        "notes": volt_notes,
    }


def _explain_binding(chip, xtal, target, need_usb, bind):
    msgs = []
    if target > chip["sysclk_max"]:
        msgs.append("目标 %.3f MHz 超过 %s 的 SYSCLK 上限 %.3f MHz"
                    % (target / 1e6, chip["chip"], chip["sysclk_max"] / 1e6))
    if not bind.get("m") and not bind.get("mul"):
        msgs.append("晶振 %.3f MHz 无法分频到 PLL 允许的输入窗" % (xtal / 1e6))
    if not bind.get("n") and chip["model"] in ("f4", "g4"):
        msgs.append("PLL 倍频后没有落在 VCO 窗内的组合")
    if not bind.get("p") and chip["model"] in ("f4", "g4"):
        msgs.append("PLL 输出分频后没有不超过 SYSCLK 上限的组合")
    if need_usb and not bind.get("q") and chip["model"] in ("f4", "g4"):
        msgs.append("VCO 无法用 PLLQ 整除出 48 MHz（USB 要求）")
    if need_usb and chip["model"] == "f1":
        msgs.append("F1 的 USB 要求 PLL=48 或 72 MHz，当前目标无法命中")
    if not msgs:
        msgs.append("约束组合无解；请放宽目标或核对晶振/PLL 参数")
    return "；".join(msgs)


def flash_wait(chip, hclk, vdd=None):
    return _flash_wait(chip, hclk, vdd)


def parse_ioc(path):
    data = {}
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip()
    return data


def _trail_int(value, default=None):
    import re
    if value is None:
        return default
    m = re.search(r"(\d+)\s*$", str(value))
    return int(m.group(1)) if m else default


def _freq_int(ioc, *keys):
    """从 .ioc 频率键取 Hz；支持 8000000 / 8M / 8 MHz 写法。"""
    for k in keys:
        v = ioc.get(k)
        if v is None:
            continue
        s = str(v).strip()
        m = re.match(r"^([0-9]+(?:\.[0-9]+)?)\s*([kKmM]?)\s*(?:Hz)?$", s)
        if m:
            val = float(m.group(1))
            u = m.group(2).lower()
            if u == "k":
                val *= 1e3
            elif u == "m":
                val *= 1e6
            return int(val)
        try:
            return int(float(s))
        except ValueError:
            pass
    return None


def _source_hz(chip, cfg):
    """PLL 源：HSE / HSE2 / HSI / HSI2；返回 (名字, Hz 或 None)。"""
    src = str(cfg.get("source") or "").upper()
    if "HSI" in src:
        hsi = chip.get("hsi") or 16e6
        if "DIV2" in src:
            return "HSI/2", hsi / 2
        return "HSI", hsi
    xtal = cfg.get("xtal")
    if xtal:
        if cfg.get("hse_div2"):
            return "HSE/2", xtal / 2
        return "HSE", xtal
    return "HSE", None


def config_from_ioc(ioc):
    """把 CubeMX .ioc 的 RCC 段转成统一配置。

    真实 CubeMX 的坑（本机 113 个真实 .ioc 实测）：
      - F4/G4 常常不写 RCC.PLLP/PLLQ，只写输出频率；
      - G4 的 RCC.PLLM 是 RCC_PLLM_DIV3 这种字符串；
      - F103 常常不写 RCC.HSE_VALUE（用默认 8MHz）。
    所以 P/Q 按 VCO 与声明频率反推，HSE 缺失时按默认值校验并标注假设。
    """
    cfg = {"raw": ioc}
    cfg["mcu"] = ioc.get("Mcu.Name") or ioc.get("Mcu.UserName")
    cfg["xtal"] = _freq_int(ioc, "RCC.HSE_VALUE")
    cfg["source"] = ioc.get("RCC.PLLSourceVirtual") or ioc.get("RCC.PLLSource")
    cfg["sysclk_source"] = ioc.get("RCC.SYSCLKSource")
    cfg["m"] = _trail_int(ioc.get("RCC.PLLM")) or _trail_int(ioc.get("RCC.PLL1M"))
    cfg["n"] = _trail_int(ioc.get("RCC.PLLN")) or _trail_int(ioc.get("RCC.PLL1N"))
    cfg["p"] = _trail_int(ioc.get("RCC.PLLP"))
    cfg["q"] = _trail_int(ioc.get("RCC.PLLQ")) or _trail_int(ioc.get("RCC.PLL1Q"))
    cfg["mul"] = _trail_int(ioc.get("RCC.PLLMUL"))
    cfg["hse_div2"] = "DIV2" in str(ioc.get("RCC.PLLXTPRE", "")).upper()
    cfg["ahb_div"] = _trail_int(ioc.get("RCC.AHBCLKDivider"), 1)
    cfg["apb1_div"] = _trail_int(ioc.get("RCC.APB1CLKDivider"), 1)
    cfg["apb2_div"] = _trail_int(ioc.get("RCC.APB2CLKDivider"), 1)
    cfg["ahb_div_given"] = "RCC.AHBCLKDivider" in ioc
    cfg["apb1_div_given"] = "RCC.APB1CLKDivider" in ioc
    cfg["apb2_div_given"] = "RCC.APB2CLKDivider" in ioc
    cfg["declared"] = {
        "sysclk": _freq_int(ioc, "RCC.SYSCLKFreq_VALUE", "RCC.PLLCLKFreq_Value",
                            "RCC.PLLPoutputFreq_Value"),
        "hclk": _freq_int(ioc, "RCC.HCLKFreq_Value", "RCC.AHBFreq_Value",
                          "RCC.AHB12Freq_Value", "RCC.AHB4Freq_Value"),
        "pclk1": _freq_int(ioc, "RCC.APB1Freq_Value", "RCC.APBFreq_Value"),
        "pclk2": _freq_int(ioc, "RCC.APB2Freq_Value", "RCC.APBFreq_Value"),
    }
    cfg["q_freq"] = _freq_int(ioc, "RCC.PLLQCLKFreq_Value", "RCC.PLLQoutputFreq_Value")
    cfg["usb_freq"] = _freq_int(ioc, "RCC.USBFreq_Value", "RCC.USB48Freq_Value")
    cfg["vco_in"] = _freq_int(ioc, "RCC.VCOInputFreq_Value", "RCC.VCOInput1Freq_Value")
    cfg["vco_out"] = _freq_int(ioc, "RCC.VCOOutputFreq_Value", "RCC.VCO1OutputFreq_Value")
    # 真实 CubeMX 在不写 PLLSourceVirtual 时默认走 HSI（本机 113 个 .ioc 实测）
    if not cfg["source"]:
        cfg["source"] = "HSI"
    # P/Q 反推：VCO / 声明输出频率
    src_hz = cfg["xtal"]
    if src_hz and cfg["m"] and cfg["n"]:
        vco = src_hz / cfg["m"] * cfg["n"]
        if not cfg["p"] and cfg["declared"]["sysclk"]:
            p = round(vco / cfg["declared"]["sysclk"])
            if p and abs(vco / p - cfg["declared"]["sysclk"]) / cfg["declared"]["sysclk"] < 0.02:
                cfg["p"] = p
                cfg["p_derived"] = True
        qf = cfg["q_freq"] or cfg["usb_freq"]
        if not cfg["q"] and qf and abs(qf - (cfg["declared"]["sysclk"] or 0)) > 1:
            q = round(vco / qf)
            if q and abs(vco / q - qf) / qf < 0.02:
                cfg["q"] = q
                cfg["q_derived"] = True
    return cfg


def validate_config(chip, cfg):
    """校验一份配置（来自 .ioc 或手工），返回 (ok, lines, data)。"""
    model = chip["model"]
    declared = cfg.get("declared") or {}
    errs, warns, assumptions = [], [], []
    source_name, src_hz = _source_hz(chip, cfg)
    if src_hz is None:
        src_hz = 8e6
        cfg["xtal"] = src_hz
        cfg["xtal_assumed"] = True
        assumptions.append("HSE_VALUE 未记录，按默认 8 MHz 校验；实际晶振不同请给 --xtal")
    # CubeMX 的 VCO 输入/输出频率是权威值：优先用它反推 M/N/P/Q
    vco_in = cfg.get("vco_in")
    vco_out = cfg.get("vco_out")
    if vco_in and src_hz:
        m = round(src_hz / vco_in)
        if m and abs(src_hz / m - vco_in) / vco_in < 0.02:
            cfg["m"] = m
    if vco_in and vco_out:
        cfg["n"] = round(vco_out / vco_in)
        if declared.get("sysclk"):
            p = round(vco_out / declared["sysclk"])
            if p and abs(vco_out / p - declared["sysclk"]) / declared["sysclk"] < 0.02:
                cfg["p"] = p
        qf = cfg.get("q_freq") or cfg.get("usb_freq")
        if qf and abs(qf - (declared.get("sysclk") or 0)) > 1:
            q = round(vco_out / qf)
            if q and abs(vco_out / q - qf) / qf < 0.02:
                cfg["q"] = q
    if "HSE" in source_name and not (chip["xtal"]["min"] <= src_hz <= chip["xtal"]["max"]):
        raise ClockError("E_XTAL", "HSE %.3f MHz 超出 %s 的允许范围" % (src_hz / 1e6, chip["chip"]))
    chip["_xtal"] = src_hz

    src_sel = str(cfg.get("sysclk_source") or "").upper()
    non_pll = bool(src_sel) and "PLL" not in src_sel and any(x in src_sel for x in ("HSI", "CSI", "HSE"))
    if not src_sel and declared.get("sysclk"):
        raw = cfg.get("raw") or {}
        hsi = _freq_int(raw, "RCC.HSI_VALUE")
        if declared["sysclk"] == hsi or declared["sysclk"] == cfg.get("xtal"):
            non_pll = True
    if non_pll:
        sysclk = declared.get("sysclk")
        if not sysclk:
            raise ClockError("E_IOC", "SYSCLK 非 PLL 源，但 .ioc 没写 SYSCLKFreq_VALUE")
        src_label = "HSI" if "HSI" in src_sel else ("HSE" if "HSE" in src_sel else "")
        if not src_label:
            raw = cfg.get("raw") or {}
            hsi = _freq_int(raw, "RCC.HSI_VALUE")
            src_label = "HSI" if sysclk == hsi else ("HSE" if sysclk == cfg.get("xtal") else "非 PLL")
        sol = {"sysclk": sysclk, "src": src_label, "m": None, "n": None,
               "p": None, "q": None, "vco": sysclk, "non_pll": True}
        assumptions.append("SYSCLK 来自 %s（非 PLL），未校验 PLL 参数" % src_label)
    elif model == "f1":
        mul = cfg.get("mul")
        if not mul:
            raise ClockError("E_IOC", ".ioc 里没有 RCC.PLLMUL，无法校验 F1 时钟")
        sysclk_calc = src_hz * mul
        sysclk = sysclk_calc
        sol = {"sysclk": sysclk, "src": source_name, "mul": mul,
               "hse_div2": cfg.get("hse_div2"), "vco": sysclk,
               "m": None, "n": None, "p": None, "q": None}
        if not (2 <= mul <= 16):
            errs.append("PLLMUL=%d 超出 2–16" % mul)
        if declared.get("sysclk") and abs(sysclk_calc - declared["sysclk"]) / declared["sysclk"] > 0.02:
            errs.append("计算 SYSCLK %.3f MHz 与 .ioc 声明 %.3f MHz 不一致（>2%%）"
                        % (sysclk_calc / 1e6, declared["sysclk"] / 1e6))
    else:
        m, n, p, q = cfg.get("m"), cfg.get("n"), cfg.get("p"), cfg.get("q")
        if not (m and n):
            if cfg.get("vco_in") and cfg.get("vco_out"):
                n = round(cfg["vco_out"] / cfg["vco_in"])
                m = round(src_hz / cfg["vco_in"]) if src_hz else 1
            else:
                raise ClockError("E_IOC", ".ioc 缺少 PLLM/PLLN，且无 VCOInput/VCOOutput 可反推")
        fin = cfg.get("vco_in") or (src_hz / m)
        vco = cfg.get("vco_out") or (fin * n)
        if not p:
            if declared.get("sysclk"):
                p = round(vco / declared["sysclk"])
                if p and abs(vco / p - declared["sysclk"]) / declared["sysclk"] < 0.02:
                    cfg["p"] = p
                    cfg["p_derived"] = True
            if not p:
                raise ClockError("E_IOC", ".ioc 缺 PLLP 且无法从 SYSCLKFreq_VALUE 反推")
        sysclk_calc = vco / p
        sysclk = sysclk_calc
        if declared.get("sysclk") and abs(sysclk_calc - declared["sysclk"]) / declared["sysclk"] > 0.02:
            errs.append("计算 SYSCLK %.3f MHz 与 .ioc 声明 %.3f MHz 不一致（>2%%）"
                        % (sysclk_calc / 1e6, declared["sysclk"] / 1e6))
        sol = {"sysclk": sysclk, "src": source_name, "m": m, "n": n, "p": p, "q": q,
               "vco": vco, "fin": fin}
        if not (chip["pll"]["input"][0] <= fin <= chip["pll"]["input"][1]):
            errs.append("PLL 输入 %.3f MHz 超出 %.2f–%.2f MHz"
                        % (fin / 1e6, chip["pll"]["input"][0] / 1e6, chip["pll"]["input"][1] / 1e6))
        vco_range = chip["pll"].get("vco")
        if vco_range:
            if not (vco_range[0] <= vco <= vco_range[1]):
                errs.append("VCO %.3f MHz 超出 %.1f–%.1f MHz"
                            % (vco / 1e6, vco_range[0] / 1e6, vco_range[1] / 1e6))
        else:
            warns.append("该芯片 VCO 窗未收录，只校验 SYSCLK/总线上限，不判 VCO 是否越界")
        if model == "f4" and p not in chip["pll"]["p"]:
            errs.append("PLLP=%s 不是 F4 允许的 %s" % (p, chip["pll"]["p"]))

    # 总线：优先用 .ioc 声明频率；没有声明再按分频算。
    # 关键：缺分频键 ≠ 分频就是 1（CubeMX 常省略默认值）。没有证据时标 unverified，
    # 不能凭“键缺失”判超频。
    ahb_div = cfg.get("ahb_div", 1)
    apb1_div = cfg.get("apb1_div", 1)
    apb2_div = cfg.get("apb2_div", 1)
    unverified = []
    if declared.get("hclk"):
        hclk = declared["hclk"]
        ahb_div = max(1, round(sol["sysclk"] / hclk))
    elif cfg.get("ahb_div_given"):
        hclk = sol["sysclk"] / ahb_div
    else:
        hclk = sol["sysclk"]
        if hclk > chip["bus"]["AHB_max"] + 1:
            unverified.append("AHB")
            warns.append("AHB 分频未记录；若为 /1 则 HCLK 超限，需查 SystemClock_Config")
    if declared.get("pclk1"):
        pclk1 = declared["pclk1"]
        apb1_div = max(1, round(hclk / pclk1))
    elif cfg.get("apb1_div_given"):
        pclk1 = hclk / apb1_div
    else:
        pclk1 = hclk
        if hclk > chip["bus"]["APB1_max"] + 1:
            unverified.append("APB1")
            warns.append("APB1 分频未记录；若为 /1 则 PCLK1 超限，需查 SystemClock_Config")
    if declared.get("pclk2"):
        pclk2 = declared["pclk2"]
        apb2_div = max(1, round(hclk / pclk2))
    elif cfg.get("apb2_div_given"):
        pclk2 = hclk / apb2_div
    else:
        pclk2 = hclk
        if hclk > chip["bus"]["APB2_max"] + 1:
            unverified.append("APB2")
            warns.append("APB2 分频未记录；若为 /1 则 PCLK2 超限，需查 SystemClock_Config")
    sol.update({"hclk": hclk, "pclk1": pclk1, "pclk2": pclk2,
                "ahb_div": ahb_div, "apb1_div": apb1_div, "apb2_div": apb2_div,
                "unverified_bus": unverified})
    sol["flash_ws"] = _flash_wait(chip, hclk)
    sol["flash_voltage"] = (_select_flash_range(chip) or {}).get("voltage")
    sol["overdrive"] = bool(
        chip.get("sysclk_max_no_overdrive")
        and sol["sysclk"] > chip["sysclk_max_no_overdrive"] + 1
        and (chip.get("_flash_range") or {}).get("overdrive", True)
    )
    need_usb = (cfg.get("q_freq") == 48e6 or cfg.get("usb_freq") == 48e6)
    if need_usb and (chip.get("usb") or {}).get("skip_check"):
        warns.append(chip["usb"].get("note") or "该芯片 USB 不走主 PLL Q，跳过 USB 时钟校验")
        need_usb = False
    e2, w2 = _check_solution(chip, sol, need_usb, skip_bus=tuple(unverified))
    errs.extend(e2)
    warns.extend(w2)
    if cfg.get("p_derived") and sol.get("p"):
        assumptions.append("PLLP 由 VCO / 声明 SYSCLK 反推 = %d" % sol["p"])
    if cfg.get("q_derived") and sol.get("q"):
        assumptions.append("PLLQ 由 VCO / 声明 Q 输出反推 = %d" % sol["q"])
    lines = _render_solution_lines(chip, sol, errs, warns + assumptions)
    data = {"chip": chip["chip"], "config": cfg, "solution": sol,
            "declared": declared, "assumptions": assumptions,
            "errors": errs, "warnings": warns, "ok": not errs}
    return (not errs), lines, data


def _fmt_mhz(hz):
    return "%.3f MHz" % (hz / 1e6)


def _render_solution_lines(chip, s, errs, warns):
    def mark(name, ok):
        if name in s.get("unverified_bus", []):
            return "?"
        return "✓" if ok else "✗"
    lines = []
    if s.get("non_pll"):
        lines.append("SYSCLK：来自 %s %.3f MHz（非 PLL，未校验 PLL 参数）"
                     % (s.get("src", "非 PLL"), s["sysclk"] / 1e6))
    elif chip["model"] == "f1":
        lines.append("PLL：%s × %d = %s" % (s.get("src", "HSE"), s.get("mul", 0), _fmt_mhz(s["sysclk"])))
    else:
        div_name = "R" if s.get("r") else "P"
        div_val = s.get("r") or s.get("p") or 0
        lines.append("PLL：%s %s → /M(%d) = %s → ×N(%d) = VCO %s → /%s(%d) = %s"
                     % (s.get("src", "HSE"),
                        _fmt_mhz(chip.get("_xtal", 0) or 0) if chip.get("_xtal") else "",
                        s.get("m") or 0, _fmt_mhz(s.get("fin", 0)) if s.get("fin") else "-",
                        s.get("n") or 0, _fmt_mhz(s.get("vco", 0)),
                        div_name, div_val, _fmt_mhz(s["sysclk"])))
    lines.append("总线：AHB /%d = %s（上限 %s）%s"
                 % (s["ahb_div"], _fmt_mhz(s["hclk"]), _fmt_mhz(chip["bus"]["AHB_max"]),
                    mark("AHB", s["hclk"] <= chip["bus"]["AHB_max"] + 1)))
    lines.append("      APB1 /%d = %s（上限 %s）%s"
                 % (s["apb1_div"], _fmt_mhz(s["pclk1"]), _fmt_mhz(chip["bus"]["APB1_max"]),
                    mark("APB1", s["pclk1"] <= chip["bus"]["APB1_max"] + 1)))
    lines.append("      APB2 /%d = %s（上限 %s）%s"
                 % (s["apb2_div"], _fmt_mhz(s["pclk2"]), _fmt_mhz(chip["bus"]["APB2_max"]),
                    mark("APB2", s["pclk2"] <= chip["bus"]["APB2_max"] + 1)))
    if chip["model"] != "f1" and s.get("q"):
        lines.append("USB：VCO/PLLQ(%d) = %s（目标 48.000 MHz）%s"
                     % (s["q"], _fmt_mhz(s["vco"] / s["q"]),
                        "✓" if abs(s["vco"] / s["q"] - 48e6) <= 48e6 * 0.002 else "✗"))
    if s.get("flash_ws") is not None:
        volt = s.get("flash_voltage") or (chip.get("flash_wait") or {}).get("voltage") or ""
        lines.append("Flash 等待：%d WS（%s）" % (s["flash_ws"], volt))
    else:
        lines.append("Flash 等待：未收录 —— " + (chip.get("flash_note") or "需查 RM"))
    if s.get("overdrive"):
        lines.append("过驱：需要（RM0090 Rev 22 §5.1.4，Scale 1 + ODEN/ODSWEN）")
    for e in errs:
        lines.append("✗ " + e)
    for w in warns:
        lines.append("! " + w)
    for src in chip.get("sources", []):
        lines.append("依据：" + src)
    return lines


def render_solution(chip_name, sol):
    chip = load_chip(chip_name)
    chip["_xtal"] = sol.get("xtal") or (sol.get("fin", 0) * (sol.get("m") or 1))
    return _render_solution_lines(chip, sol, sol.get("errors", []), sol.get("warnings", []))


def _rge_macro(family, fin):
    mhz = fin / 1e6
    if family == "u5":
        return "RCC_PLLVCIRANGE_0" if mhz <= 8 else "RCC_PLLVCIRANGE_1"
    idx = 0 if mhz <= 2 else 1 if mhz <= 4 else 2 if mhz <= 8 else 3
    if family == "h5":
        return "RCC_PLL1_VCIRANGE_%d" % idx
    return "RCC_PLL1VCIRANGE_%d" % idx


def _generate_rcc_high(chip, sol):
    """H5/H7/U5/U0 的 HAL RCC 代码（字段名来自 ST 官方 HAL 头/Cube 例程）。"""
    model = chip["model"]
    m = sol.get("m") or 1
    n = sol.get("n") or 1
    p = sol.get("p") or 2
    q = sol.get("q") or 2
    r = sol.get("r") or 2
    if model == "u0":
        m_txt = "RCC_PLLM_DIV%d" % max(1, min(8, m))
        p_txt = "RCC_PLLP_DIV%d" % max(2, min(32, p))
        q_txt = "RCC_PLLQ_DIV%d" % max(2, min(8, q))
        r_txt = "RCC_PLLR_DIV%d" % max(2, min(8, r))
    else:
        m_txt, p_txt, q_txt, r_txt = str(m), str(p), str(q), str(r)

    src = "RCC_PLL1_SOURCE_HSE" if model == "h5" else "RCC_PLLSOURCE_HSE"
    rge = _rge_macro(model, sol.get("fin") or 0)
    vcosel = ""
    if model == "h5":
        vcosel = "RCC_OscInitStruct.PLL.PLLVCOSEL = RCC_PLL1_VCORANGE_WIDE;\n"
    elif model == "h7":
        vcosel = "RCC_OscInitStruct.PLL.PLLVCOSEL = RCC_PLL1VCOWIDE;\n"
    boost = "RCC_OscInitStruct.PLL.PLLMBOOST = RCC_PLLMBOOST_DIV1;\n" if model == "u5" else ""
    rge_line = "" if model == "u0" else "RCC_OscInitStruct.PLL.PLLRGE = %s;\n" % rge
    fracn = "" if model == "u0" else "RCC_OscInitStruct.PLL.PLLFRACN = 0;\n"
    ws = sol.get("flash_ws")
    latency = "FLASH_LATENCY_%d" % ws if ws is not None else "FLASH_LATENCY_0  /* 需按 RM 核对 */"

    if model == "h5":
        clk_type = "RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |\n                              RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2 | RCC_CLOCKTYPE_PCLK3"
        ahb = "RCC_SYSCLK_DIV%d" % sol.get("ahb_div", 1)
        apb1 = "RCC_HCLK_DIV%d" % sol.get("apb1_div", 1)
        apb2 = "RCC_HCLK_DIV%d" % sol.get("apb2_div", 1)
        apb3 = "RCC_HCLK_DIV%d" % sol.get("apb2_div", 1)
        apb_lines = ("RCC_ClkInitStruct.APB1CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB2CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB3CLKDivider = %s;\n" % (apb1, apb2, apb3))
        sys_div = ""
    elif model == "h7":
        clk_type = ("RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_D1PCLK1 |\n"
                    "                              RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2 | "
                    "RCC_CLOCKTYPE_D3PCLK1")
        ahb = "RCC_HCLK_DIV%d" % sol.get("ahb_div", 1)
        apb1 = "RCC_APB1_DIV%d" % sol.get("apb1_div", 1)
        apb2 = "RCC_APB2_DIV%d" % sol.get("apb2_div", 1)
        apb3 = "RCC_APB3_DIV%d" % sol.get("apb2_div", 1)
        apb4 = "RCC_APB4_DIV%d" % sol.get("apb2_div", 1)
        apb_lines = ("RCC_ClkInitStruct.APB3CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB1CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB2CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB4CLKDivider = %s;\n" % (apb3, apb1, apb2, apb4))
        sys_div = "RCC_ClkInitStruct.SYSCLKDivider = RCC_SYSCLK_DIV1;\n"
    elif model == "u5":
        clk_type = "RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |\n                              RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2 | RCC_CLOCKTYPE_PCLK3"
        ahb = "RCC_SYSCLK_DIV%d" % sol.get("ahb_div", 1)
        apb1 = "RCC_HCLK_DIV%d" % sol.get("apb1_div", 1)
        apb2 = "RCC_HCLK_DIV%d" % sol.get("apb2_div", 1)
        apb_lines = ("RCC_ClkInitStruct.APB1CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB2CLKDivider = %s;\n"
                     "RCC_ClkInitStruct.APB3CLKDivider = %s;\n" % (apb1, apb2, apb2))
        sys_div = ""
    else:  # u0
        clk_type = "RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK | RCC_CLOCKTYPE_PCLK1"
        ahb = "RCC_SYSCLK_DIV%d" % sol.get("ahb_div", 1)
        apb1 = "RCC_HCLK_DIV%d" % sol.get("apb1_div", 1)
        apb_lines = "RCC_ClkInitStruct.APB1CLKDivider = %s;\n" % apb1
        sys_div = ""

    head = ("/* 由 embedded-timing-calc 生成；芯片 %s，SYSCLK %.3f MHz。\n"
            " * HAL 字段按 ST 官方 HAL 头文件/Cube 例程；烧录前请用 CubeMX 或手册复核。\n"
            " * VCO %.3f MHz，Flash %s。 */\n"
            % (chip["chip"], sol["sysclk"] / 1e6, sol.get("vco", 0) / 1e6, latency))
    body = """RCC_OscInitTypeDef RCC_OscInitStruct = {0};
RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
RCC_OscInitStruct.HSEState = RCC_HSE_ON;
RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
RCC_OscInitStruct.PLL.PLLSource = %s;
%sRCC_OscInitStruct.PLL.PLLM = %s;
RCC_OscInitStruct.PLL.PLLN = %d;
RCC_OscInitStruct.PLL.PLLP = %s;
RCC_OscInitStruct.PLL.PLLQ = %s;
RCC_OscInitStruct.PLL.PLLR = %s;
%s%s%sif (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK) { Error_Handler(); }

RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};
RCC_ClkInitStruct.ClockType = %s;
RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
%sRCC_ClkInitStruct.AHBCLKDivider = %s;
%sif (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, %s) != HAL_OK) { Error_Handler(); }
""" % (src, boost, m_txt, n, p_txt, q_txt, r_txt, rge_line, vcosel, fracn,
       clk_type, sys_div, ahb, apb_lines, latency)
    return head + body


def generate_rcc(chip_name, sol):
    chip = load_chip(chip_name)
    if chip["model"] in ("h5", "h7", "u5", "u0"):
        return _generate_rcc_high(chip, sol)
    ws = sol.get("flash_ws")
    ws_macro = "FLASH_LATENCY_%d" % ws if ws is not None else "FLASH_LATENCY_0  /* 需按 RM 核对 */"
    od_note = ""
    if sol.get("overdrive"):
        od_note = (" * 180 MHz 按 RM0090 Rev 22 §5.1.4 生成 Scale 1 + Over-drive"
                   "（ODEN/ODRDY、ODSWEN/ODSWRDY）。\n")
    head = ("/* 由 embedded-timing-calc 生成；芯片 %s，目标 %.3f MHz。\n"
            " * 依据：%s\n"
            "%s"
            " * 注意：这是起始配置，烧录前请用 CubeMX/手册复核。 */\n"
            % (chip["chip"], sol["sysclk"] / 1e6, "；".join(chip.get("sources", [])), od_note))
    if chip["model"] == "f1":
        div2 = "RCC_PLL_HSE_XTAL_DIV2" if sol.get("hse_div2") else "RCC_PLL_HSE_XTAL"
        body = """RCC_OscInitTypeDef RCC_OscInitStruct = {0};
RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
RCC_OscInitStruct.HSEState = RCC_HSE_ON;
RCC_OscInitStruct.HSEPredivValue = %s;
RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
RCC_OscInitStruct.PLL.PLLMUL = RCC_PLL_MUL%d;
if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK) { Error_Handler(); }

RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};
RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                              RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV%d;
RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV%d;
RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV%d;
if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, %s) != HAL_OK) { Error_Handler(); }
""" % (div2, sol.get("mul", 2), sol["ahb_div"], sol["apb1_div"], sol["apb2_div"], ws_macro)
    else:
        q_line = ""
        if sol.get("q"):
            q_line = "RCC_OscInitStruct.PLL.PLLQ = %d;\n" % sol["q"]
        od_prefix = ""
        od_mid = ""
        if sol.get("overdrive"):
            od_prefix = (
                "__HAL_RCC_PWR_CLK_ENABLE();\n"
                "__HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);\n\n"
            )
            od_mid = (
                "\n/* RM0090 Rev 22 §5.1.4 步骤 3–5：置 ODEN 等 ODRDY，再置 ODSWEN 等 ODSWRDY */\n"
                "if (HAL_PWREx_EnableOverDrive() != HAL_OK) { Error_Handler(); }\n"
            )
        body = """%sRCC_OscInitTypeDef RCC_OscInitStruct = {0};
RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
RCC_OscInitStruct.HSEState = RCC_HSE_ON;
RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
RCC_OscInitStruct.PLL.PLLM = %d;
RCC_OscInitStruct.PLL.PLLN = %d;
RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV%d;
%sif (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK) { Error_Handler(); }
%s
RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};
RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK |
                              RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV%d;
RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV%d;
RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV%d;
if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, %s) != HAL_OK) { Error_Handler(); }
""" % (od_prefix, sol.get("m") or 1, sol.get("n") or 1, sol.get("p") or 2, q_line, od_mid,
            sol["ahb_div"], sol["apb1_div"], sol["apb2_div"], ws_macro)
    return head + body
