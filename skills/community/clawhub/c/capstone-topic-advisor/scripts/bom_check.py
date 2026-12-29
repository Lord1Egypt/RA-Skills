#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""毕设 BOM 预算区间核算与约束离线核查器（纯标准库，不联网、不抓实时价格）。

输入：Markdown 表格（.md/.txt）或 CSV（.csv）模块清单。
列名兼容（表头包含任一关键词即可）：
  名称：模块 / 名称 / 器件 / item / module / name（必需）
  价格：单价低 / 最低价 / low ；单价高 / 最高价 / high ；或单列 单价 / 价格 / price（low=high）
  数量：数量 / qty / quantity（缺省 1）
  必需：是否必须 / 必需 / required（填 是/否 或 yes/no，缺省视为必须）
  类别：类别 / category（可选，用于检查主控/传感/电源覆盖）
  电流：电流 / 电流(mA) / current（可选，单位 mA/件；配合 --supply-ma 做供电裕量估算）

增强能力（纯离线）：
  - 负数单价（如 -5、−5）正确判非法并报 PRICE_INVALID，不再被正则吞掉负号；支持单格区间价（如 12~15）
  - 单价低/单价高两列填反时交换并给 WARN PRICE_SWAPPED，不静默掩盖
  - --reuse <已有清单文件>：按精确名称或共有器件型号词扣减已有数量，按净采购量重算预算（毛区间同时保留）
  - --supply-ma <电源额定 mA>：累加「单价电流 × 数量」，超额定报 POWER_OVER(FAIL)，裕量 <20% 报 POWER_TIGHT(WARN)，
    未填电流的条目单独给 POWER_PARTIAL(WARN)，提示以数据手册与实测峰值为准

退出码约定（与文档一致）：
  0  运行完成且无 FAIL（默认模式下 WARN 不导致退出 1）
  1  运行完成但存在 FAIL（单价非法/负值、核心低配合计超预算；或 --strict 下有 WARN）
  2  输入/用法错误（文件不存在、编码错误、缺必需列、无有效行）；不抛 traceback
"""
import argparse
import csv
import io
import json
import math
import os
import re
import sys
import tempfile

DEFAULT_LANG = "en"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEMO_FILE = os.path.join(SCRIPT_DIR, "..", "examples", "demo_bom.md")

MSG = {
    "zh": {
        "title": "BOM 预算区间离线核算报告",
        "out_source": "已拒绝写入：输出路径与输入原文件或其他输出文件重叠（只读保护，--force 不豁免）：{p}",
        "out_exists": "已拒绝覆盖已存在的文件：{p}（请换一个新输出路径，或确认可安全覆盖后加 --force）",
                "err_missing": "找不到文件：{p}",
        "err_ext": "不支持的文件格式：{p}（支持 .csv / .md / .txt）",
        "err_encoding": "文件编码无法识别（请另存为 UTF-8）：{p}",
        "err_header": "缺少必需列（需有名称列与单价列，支持列名：名称/模块、单价/单价低/单价高）：{p}",
        "err_rows": "未解析到任何有效 BOM 行：{p}",
        "err_budget": "--budget 预算必须为非负有限数字",
        "err_supply": "--supply-ma 电源额定电流必须为非负有限数字（单位 mA）",
        "fix_example": "修正示例：python scripts/bom_check.py --demo",
    },
    "en": {
        "title": "BOM Budget Range Offline Check Report",
        "out_source": "Write refused: output path overlaps an input source or another output file (read-only guard; --force never overrides): {p}",
        "out_exists": "Overwrite refused for existing file: {p} (choose a new output path or pass --force to explicitly authorize overwrite)",
                "err_missing": "File not found: {p}",
        "err_ext": "Unsupported file format: {p} (supports .csv / .md / .txt)",
        "err_encoding": "Unrecognized file encoding (please save as UTF-8): {p}",
        "err_header": "Missing required columns (need an item/name column and unit price column): {p}",
        "err_rows": "No valid BOM rows parsed: {p}",
        "err_budget": "--budget must be a non-negative finite number",
        "err_supply": "--supply-ma rated supply current must be a non-negative finite number (mA)",
        "fix_example": "Try: python scripts/bom_check.py --demo --lang en",
    },
}


def disp_path(p):
    """显示用路径：包内文件显示相对路径，避免输出本机绝对路径。"""
    ap = os.path.abspath(p)
    try:
        rel = os.path.relpath(ap)
        if not rel.startswith(".."):
            return rel.replace("\\", "/")
    except ValueError:
        pass
    return os.path.basename(p)


class BomError(Exception):
    def __init__(self, kind, detail=""):
        super().__init__(kind)
        self.kind = kind
        self.detail = detail


def read_raw(path):
    if not os.path.isfile(path):
        raise BomError("missing", path)
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".csv", ".md", ".markdown", ".txt"):
        raise BomError("ext", path)
    with open(path, "rb") as f:
        data = f.read()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(enc), ext
        except UnicodeDecodeError:
            continue
    raise BomError("encoding", path)


def _pick_col(headers, keys):
    for k in keys:
        for i, h in enumerate(headers):
            if k in h.lower():
                return i
    return None


def _table_rows(text, ext):
    if ext == ".csv":
        rows_raw = [r for r in csv.reader(io.StringIO(text)) if any(c.strip() for c in r)]
    else:
        rows_raw = []
        for ln in text.splitlines():
            s = ln.strip()
            if not (s.startswith("|") and s.endswith("|")):
                continue
            if re.match(r"^\|[\s:\-|]+\|$", s):
                continue
            rows_raw.append([c.strip() for c in s.strip("|").split("|")])
    if not rows_raw:
        raise BomError("rows", "")
    headers = [re.sub(r"\s+", " ", h.strip().lower()) for h in rows_raw[0]]
    return rows_raw, headers


def _clean_name(s):
    return re.sub(r"(\*\*|__|`)", "", s).strip()


def _num_signed(x):
    m = re.search(r"-?\d+(?:\.\d+)?", str(x).replace("−", "-").replace("－", "-"))
    if not m:
        raise ValueError(x)
    v = float(m.group(0))
    if not math.isfinite(v) or v < 0:
        raise ValueError(x)
    return v


_RANGE_CELL_RX = re.compile(r"(\d+(?:\.\d+)?)\s*(?:~|～|–|—|至|到|\s+-\s)\s*(\d+(?:\.\d+)?)")


def _price_pair(low_s, high_s, has_high_col):
    """返回 (low, high, swapped_flag)；支持 low 单格写区间 12~15。"""
    mr = _RANGE_CELL_RX.search(low_s.replace("−", "-"))
    if mr and (not has_high_col or not high_s.strip() or high_s.strip() == low_s.strip()):
        a, b = float(mr.group(1)), float(mr.group(2))
        return min(a, b), max(a, b), False
    low = _num_signed(low_s)
    high = _num_signed(high_s) if high_s.strip() else low
    swapped = low > high
    if swapped:
        low, high = high, low
    return low, high, swapped


def parse_table(text, ext, lang):
    rows_raw, headers = _table_rows(text, ext)
    c_name = _pick_col(headers, ["名称", "模块", "器件", "name", "item", "module"])
    c_low = _pick_col(headers, ["单价低", "最低价", "low"])
    c_high = _pick_col(headers, ["单价高", "最高价", "high"])
    c_price = _pick_col(headers, ["单价", "价格", "price"])
    c_qty = _pick_col(headers, ["数量", "qty", "quantity"])
    c_req = _pick_col(headers, ["是否必须", "必需", "required"])
    c_cat = _pick_col(headers, ["类别", "category"])
    c_ma = next((i for i, h in enumerate(headers) if ("电流" in h or "current" in h)), None)
    if c_name is None or (c_low is None and c_price is None):
        raise BomError("header", "")
    items = []
    row_errors = []
    warnings = []
    for idx, cells in enumerate(rows_raw[1:], 2):
        def cell(ci):
            return cells[ci].strip() if ci is not None and ci < len(cells) else ""
        name = _clean_name(cell(c_name))
        if not name:
            continue
        qty_s = cell(c_qty) or "1"
        req_s = cell(c_req).lower()
        required = not req_s.startswith(("否", "no", "n", "可选", "optional"))
        try:
            qty = float(qty_s)
            if not math.isfinite(qty) or qty <= 0:
                raise ValueError("qty<=0")
        except ValueError:
            row_errors.append((idx, name, f"数量非法 '{qty_s}'" if lang == "zh" else f"invalid qty '{qty_s}'"))
            continue
        low_s = cell(c_low) or cell(c_price)
        high_s = cell(c_high) if c_high is not None else ""
        if not high_s:
            high_s = cell(c_price) or low_s
        try:
            low, high, swapped = _price_pair(low_s, high_s, c_high is not None)
        except ValueError:
            row_errors.append((idx, name, f"单价非法或负值 '{low_s}' / '{high_s}'" if lang == "zh" else f"invalid/negative price '{low_s}' / '{high_s}'"))
            continue
        if swapped:
            warnings.append((idx, name, f"单价低高于单价高，已自动交换为 {low:g}–{high:g}" if lang == "zh" else f"unit low and unit high were reversed; swapped to {low:g}-{high:g}"))
        ma_val = None
        if c_ma is not None and cell(c_ma):
            try:
                ma_val = _num_signed(cell(c_ma))
            except ValueError:
                ma_val = None
        items.append({"name": name, "qty": qty, "low": low, "high": high,
                      "required": required, "cat": cell(c_cat), "row": idx,
                      "ma": ma_val, "swap_warn": warnings[-1] if (warnings and warnings[-1][0] == idx) else None})
    return items, row_errors, warnings


def _model_tokens(name):
    s = name.lower().replace("-", "").replace("_", "").replace(" ", "")
    return set(re.findall(r"[a-z]{1,6}\d[a-z0-9]{1,10}", s))


def _norm_name(s):
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", s.lower())


def load_inventory(path):
    """读取已有库存清单（只需名称列，数量列缺省为 1，价格列可省略）。"""
    text, ext = read_raw(path)
    try:
        rows_raw, headers = _table_rows(text, ext)
    except BomError:
        return []
    c_name = _pick_col(headers, ["名称", "模块", "器件", "name", "item", "module"])
    c_qty = _pick_col(headers, ["数量", "qty", "quantity"])
    if c_name is None:
        return []
    out = []
    for cells in rows_raw[1:]:
        nm = _clean_name(cells[c_name]) if c_name < len(cells) else ""
        if not nm:
            continue
        qs = cells[c_qty].strip() if (c_qty is not None and c_qty < len(cells)) else ""
        try:
            q = float(qs) if qs else 1.0
            if not math.isfinite(q) or q <= 0:
                continue
        except ValueError:
            continue
        out.append((nm, q, _norm_name(nm), _model_tokens(nm)))
    return out


def _apply_reuse(items, inv):
    """按名称规范化相等优先、共有器件型号词次之的顺序抵扣库存数量；返回 (净数量列表, 抵扣明细)。"""
    rem = [it["qty"] for it in items]
    deducted = []
    for nm, q, nn, mt in inv:
        left = q
        # 第一轮：规范化名称精确相等
        for idx, it in enumerate(items):
            if left <= 1e-9:
                break
            if rem[idx] > 0 and nn and _norm_name(it["name"]) == nn:
                take = min(left, rem[idx])
                rem[idx] -= take
                left -= take
                deducted.append((it["name"], take))
        # 第二轮：共有明确型号词（如 stm32f103c8t6、dht22）
        if left > 1e-9 and mt:
            for idx, it in enumerate(items):
                if left <= 1e-9:
                    break
                if rem[idx] > 0 and (mt & _model_tokens(it["name"])):
                    take = min(left, rem[idx])
                    rem[idx] -= take
                    left -= take
                    deducted.append((it["name"], take))
    return rem, deducted


CAT_CORE = [
    ("主控 MCU", "MCU / controller", re.compile(r"(主控|mcu|stm32|esp32|单片机|arduino|controller)", re.I)),
    ("传感器", "sensor", re.compile(r"(传感|sensor|dht|mq-|sht|bh1750)", re.I)),
    ("电源/供电", "power supply", re.compile(r"(电源|供电|电池|power|battery|稳压|降压)", re.I)),
]


def evaluate(path, budget, lang, cur=None, reuse=None, supply_ma=None, received=None):
    text, ext = read_raw(path)
    if cur is None:
        cur = "¥" if lang == "zh" else "$"
    items, row_errors, row_warns = parse_table(text, ext, lang)
    if not items:
        raise BomError("rows", path)
    issues = []
    for r, nm, why in row_errors:
        issues.append({"level": "FAIL", "code": "PRICE_INVALID", "msg": (f"第 {r} 行（{nm}）：{why}" if lang == "zh" else f"row {r} ({nm}): {why}")})
    for r, nm, why in row_warns:
        issues.append({"level": "WARN", "code": "PRICE_SWAPPED", "msg": (f"第 {r} 行（{nm}）：{why}" if lang == "zh" else f"row {r} ({nm}): {why}")})
    low_all = sum(i["low"] * i["qty"] for i in items)
    high_all = sum(i["high"] * i["qty"] for i in items)
    low_core = sum(i["low"] * i["qty"] for i in items if i["required"])
    high_core = sum(i["high"] * i["qty"] for i in items if i["required"])
    net_low_all, net_high_all, net_low_core, net_high_core = low_all, high_all, low_core, high_core
    reuse_info = None
    if reuse:
        inv = load_inventory(reuse)
        rem, deducted = _apply_reuse(items, inv)
        net_low_all = sum(it["low"] * q for it, q in zip(items, rem))
        net_high_all = sum(it["high"] * q for it, q in zip(items, rem))
        net_low_core = sum(it["low"] * q for it, q in zip(items, rem) if it["required"])
        net_high_core = sum(it["high"] * q for it, q in zip(items, rem) if it["required"])
        ded_txt = ("、".join(f"{n}×{q:g}" for n, q in deducted[:8]) if lang == "zh"
                   else ", ".join(f"{n} x {q:g}" for n, q in deducted[:8])) or ("无匹配项" if lang == "zh" else "no matching items")
        reuse_info = {"deductedCount": len(deducted), "summary": ded_txt}
        issues.append({"level": "INFO", "code": "REUSE_DEDUCT", "msg": (
            f"已有库存抵扣 {len(deducted)} 项（{ded_txt}）；净采购核心 {cur}{net_low_core:.1f}–{net_high_core:.1f}，净全量 {cur}{net_low_all:.1f}–{net_high_all:.1f}（毛区间仍见上行）"
            if lang == "zh" else
            f"Inventory offset: {len(deducted)} line(s) ({ded_txt}); net required {cur}{net_low_core:.1f}-{net_high_core:.1f}, net full {cur}{net_low_all:.1f}-{net_high_all:.1f}")})
    eff_lc = net_low_core if reuse else low_core
    eff_hc = net_high_core if reuse else high_core
    eff_la = net_low_all if reuse else low_all
    eff_ha = net_high_all if reuse else high_all
    suffix = "（已按抵扣后净采购计）" if (lang == "zh" and reuse) else (" (net of on-hand inventory)" if (lang == "en" and reuse) else "")
    if budget > 0:
        if eff_lc > budget:
            issues.append({"level": "FAIL", "code": "OVER_BUDGET", "msg": (
                f"核心必需件最低合计 {cur}{eff_lc:.1f} 已超预算上限 {cur}{budget:.1f}{suffix}（须换低成本替代或复用已有件）"
                if lang == "zh" else f"Required-only low total {cur}{eff_lc:.1f} exceeds budget {cur}{budget:.1f}{suffix}; substitute cheaper parts or reuse on-hand modules")})
        elif eff_ha > budget:
            issues.append({"level": "WARN", "code": "BUDGET_TIGHT", "msg": (
                f"核心最低 {cur}{eff_lc:.1f} 可覆盖预算，但全量上限 {cur}{eff_ha:.1f} 超预算 {cur}{budget:.1f}{suffix}（可暂缓非必需外设）"
                if lang == "zh" else f"Core minimum {cur}{eff_lc:.1f} fits budget, but full high total {cur}{eff_ha:.1f} exceeds {cur}{budget:.1f}{suffix}; defer optional peripherals")})
        else:
            issues.append({"level": "INFO", "code": "BUDGET_OK", "msg": (
                f"预算 {cur}{budget:.1f} 内可覆盖全量区间（核心 {cur}{eff_lc:.1f}–{eff_hc:.1f}，全量 {cur}{eff_la:.1f}–{eff_ha:.1f}）{suffix}"
                if lang == "zh" else f"Within budget {cur}{budget:.1f} (core {cur}{eff_lc:.1f}-{eff_hc:.1f}, full {cur}{eff_la:.1f}-{eff_ha:.1f}){suffix}")})
    hay = " ".join(i["name"] + " " + i["cat"] for i in items)
    missing_cats = [(z if lang == "zh" else en) for z, en, rx in CAT_CORE if not rx.search(hay)]
    if missing_cats:
        issues.append({"level": "WARN", "code": "CORE_CAT_MISSING", "msg": (
            "清单未覆盖常见基础类目：" + "、".join(missing_cats) + "（若由主控板载集成可忽略）"
            if lang == "zh" else "Missing typical base categories: " + ", ".join(missing_cats))})
    if supply_ma is not None and supply_ma > 0:
        covered = [i for i in items if i["ma"] is not None]
        tot_ma = sum(i["ma"] * i["qty"] for i in covered)
        verify_note = ("（基于已填电流项估算，峰值电流与启动浪涌请以数据手册或实测为准）" if lang == "zh"
                       else " (estimated from filled current rows only; verify peak/inrush current against datasheet or measurement)")
        if tot_ma > supply_ma:
            issues.append({"level": "FAIL", "code": "POWER_OVER", "msg": (
                f"已填项电流合计 {tot_ma:.0f}mA 超电源额定 {supply_ma:.0f}mA（须换更大电源或削减负载）{verify_note}"
                if lang == "zh" else f"Filled-item current sum {tot_ma:.0f}mA exceeds rated supply {supply_ma:.0f}mA{verify_note}")})
        elif tot_ma > supply_ma * 0.8:
            issues.append({"level": "WARN", "code": "POWER_TIGHT", "msg": (
                f"已填项电流合计 {tot_ma:.0f}mA 占额定 {supply_ma:.0f}mA 的 {tot_ma/supply_ma*100:.0f}%（裕量不足 20%）{verify_note}"
                if lang == "zh" else f"Filled-item current {tot_ma:.0f}mA is {tot_ma/supply_ma*100:.0f}% of rated {supply_ma:.0f}mA (<20% margin){verify_note}")})
        else:
            issues.append({"level": "INFO", "code": "POWER_OK", "msg": (
                f"已填项电流合计 {tot_ma:.0f}mA 在额定 {supply_ma:.0f}mA 的 80% 以内{verify_note}"
                if lang == "zh" else f"Filled-item current {tot_ma:.0f}mA is within 80% of rated {supply_ma:.0f}mA{verify_note}")})
        if len(covered) < len(items):
            issues.append({"level": "WARN", "code": "POWER_PARTIAL", "msg": (
                f"仅 {len(covered)}/{len(items)} 项填写了电流，未填项功耗未计入，勿直接当作整机裕量结论"
                if lang == "zh" else f"Only {len(covered)}/{len(items)} rows specify current; unfilled rows are excluded from the sum")})
    if received is not None:
        rinv = load_inventory(received)
        receipt_info = None
        if not rinv:
            issues.append({"level": "WARN", "code": "RECEIPT_PARSE_EMPTY", "msg": (
                f"到货清单未解析到有效名称与数量行，无法判定到货情况（请核对名称/数量列）：{disp_path(received)}"
                if lang == "zh" else f"No valid item/quantity rows parsed from received list; check headers: {disp_path(received)}")})
        else:
            rem_r, _ded = _apply_reuse(items, rinv)
            core_short = [(it["name"], q) for it, q in zip(items, rem_r) if it["required"] and q > 1e-9]
            opt_short = [(it["name"], q) for it, q in zip(items, rem_r) if not it["required"] and q > 1e-9]
            core_s = (", ".join(f"{n} (short {q:g})" for n, q in core_short[:10]) if lang == "en"
                      else "、".join(f"{n}（缺 {q:g}）" for n, q in core_short[:10]))
            opt_s = (", ".join(f"{n} (short {q:g})" for n, q in opt_short[:10]) if lang == "en"
                     else "、".join(f"{n}（缺 {q:g}）" for n, q in opt_short[:10]))
            if core_short:
                issues.append({"level": "FAIL", "code": "RECEIPT_CORE_SHORT", "msg": (
                    f"核心必需件到货缺口 {len(core_short)} 项：{core_s}（关卡 3「元器件全部到手」未过，先催补发或急购替代件）"
                    if lang == "zh" else f"Required parts not fully received ({len(core_short)}): {core_s} (Gate 3 receipt check failed; chase delivery or buy substitutes before integration planning)")})
            if opt_short:
                issues.append({"level": "WARN", "code": "RECEIPT_OPTIONAL_SHORT", "msg": (
                    f"非必需外设到货缺口 {len(opt_short)} 项：{opt_s}（非核心主线，可降级后补或砍项）"
                    if lang == "zh" else f"Optional parts short ({len(opt_short)}): {opt_s} (non-core; defer or cut if needed)")})
            if not core_short and not opt_short:
                issues.append({"level": "INFO", "code": "RECEIPT_OK", "msg": (
                    "采购清单数量全部到货（注意：数量到齐不等于规格正确，仍需核对实物型号丝印与 3.3V/5V 版本）"
                    if lang == "zh" else "All BOM quantities received (note: quantity match does not prove correct part variant; verify markings and 3.3V/5V rating)")})
            receipt_info = {
                "coreShortCount": len(core_short), "optionalShortCount": len(opt_short),
                "coreShort": [{"name": n, "qty": round(q, 4)} for n, q in core_short],
                "optionalShort": [{"name": n, "qty": round(q, 4)} for n, q in opt_short],
            }
    out = {
        "file": disp_path(path), "rows": len(items), "coreRange": [round(low_core, 2), round(high_core, 2)],
        "fullRange": [round(low_all, 2), round(high_all, 2)], "budget": budget, "issues": issues,
    }
    if reuse_info is not None:
        out["reuse"] = reuse_info
        out["netCoreRange"] = [round(net_low_core, 2), round(net_high_core, 2)]
        out["netFullRange"] = [round(net_low_all, 2), round(net_high_all, 2)]
    if received is not None and rinv:
        out["received"] = receipt_info
    return out



def _canon_path(p):
    return os.path.normcase(os.path.normpath(os.path.realpath(os.path.abspath(p))))


def _same_path(a, b):
    if not a or not b:
        return False
    if _canon_path(a) == _canon_path(b):
        return True
    try:
        return os.path.exists(a) and os.path.exists(b) and os.path.samefile(a, b)
    except OSError:
        return False


def _guard_out(out_path, inputs=(), force=False, protected_dirs=(), err_cls=ValueError):
    if not out_path:
        return
    for src in inputs:
        if src and _same_path(out_path, src):
            raise err_cls("out_source", out_path)
    for d in protected_dirs:
        if d:
            cp, cd = _canon_path(out_path), _canon_path(d)
            if cp == cd or cp.startswith(cd + os.sep):
                raise err_cls("out_source", out_path)
    if os.path.exists(out_path) and not force:
        raise err_cls("out_exists", out_path)


def atomic_write(path, content):
    ap = os.path.abspath(path)
    d = os.path.dirname(ap)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".out-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        os.replace(tmp, ap)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def main(argv=None):
    ap = argparse.ArgumentParser(description="BOM 预算区间核算与约束核查 / BOM budget range checker (stdlib only)")
    ap.add_argument("files", nargs="*", help="BOM 清单文件（.csv/.md/.txt）")
    ap.add_argument("--demo", action="store_true", help="对随包示例 examples/demo_bom.md 跑预算核算")
    ap.add_argument("--budget", type=float, default=150.0, help="预算上限（默认 150；0 表示不核对预算）")
    ap.add_argument("--currency", default="", help="币种符号（默认随 --lang：zh=¥，en=$）")
    ap.add_argument("--reuse", default="", help="已有库存/手头模块清单（.csv/.md），按名称或型号词抵扣数量后重算净采购预算")
    ap.add_argument("--received", default="", help="已下单到货清单（.csv/.md/.txt），核对采购件到货缺口（核心缺件 FAIL，非核心 WARN）")
    ap.add_argument("--supply-ma", type=float, default=None, help="电源额定输出电流（mA），配合清单电流列做供电裕量估算")
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=["zh", "en"], help="报告语言")
    ap.add_argument("--format", default="text", choices=["text", "json"], help="输出格式")
    ap.add_argument("--out", default="", help="将报告原子写入指定路径（UTF-8）")
    ap.add_argument("--strict", action="store_true", help="开启后 WARN 也计入退出码 1")
    ap.add_argument("--force", action="store_true", help="显式允许覆盖已存在的非输入输出文件（对输入原文件永远无效） / Allow overwriting existing non-input output files (never overrides input read-only protection)")
    ap.add_argument("--debug", action="store_true", help="异常时输出完整堆栈（调试用）")
    args = ap.parse_args(argv)
    L = MSG[args.lang]
    try:
        if args.budget < 0 or not math.isfinite(args.budget):
            raise BomError("budget", "")
        if args.supply_ma is not None and (args.supply_ma < 0 or not math.isfinite(args.supply_ma)):
            raise BomError("supply", "")
        paths = list(args.files)
        cur = args.currency or ("¥" if args.lang == "zh" else "$")
        if args.demo or not paths:
            demo = DEMO_FILE
            if args.lang == "en":
                alt = os.path.join(os.path.dirname(DEMO_FILE), "demo_bom_en.md")
                if os.path.isfile(alt):
                    demo = alt
            paths = [os.path.normpath(demo)]
        _guard_out(args.out, list(paths) + [args.reuse, args.received], args.force, err_cls=BomError)
        results = [evaluate(p, args.budget, args.lang, cur=cur, reuse=args.reuse or None, supply_ma=args.supply_ma, received=args.received or None) for p in paths]
        fails = sum(1 for r in results for i in r["issues"] if i["level"] == "FAIL")
        warns = sum(1 for r in results for i in r["issues"] if i["level"] == "WARN")
        infos = sum(1 for r in results for i in r["issues"] if i["level"] == "INFO")
        rc = 1 if (fails > 0 or (args.strict and warns > 0)) else 0
        rep = {"summary": {"fail": fails, "warn": warns, "info": infos}, "results": results}
        if args.format == "json":
            text = json.dumps(rep, ensure_ascii=False, indent=2) + "\n"
        else:
            lines = [f"# {L['title']}", ""]
            for r in results:
                if args.lang == "zh":
                    lines.append(f"## {r['file']} ({r['rows']} 项)")
                    lines.append(f"- 核心必需区间: {cur}{r['coreRange'][0]:.1f}–{r['coreRange'][1]:.1f} | 全量区间: {cur}{r['fullRange'][0]:.1f}–{r['fullRange'][1]:.1f}")
                    if "netCoreRange" in r:
                        lines.append(f"- 抵扣后净采购区间: 核心 {cur}{r['netCoreRange'][0]:.1f}–{r['netCoreRange'][1]:.1f} | 净全量 {cur}{r['netFullRange'][0]:.1f}–{r['netFullRange'][1]:.1f}")
                else:
                    lines.append(f"## {r['file']} ({r['rows']} items)")
                    lines.append(f"- Core required range: {cur}{r['coreRange'][0]:.1f}-{r['coreRange'][1]:.1f} | Full range: {cur}{r['fullRange'][0]:.1f}-{r['fullRange'][1]:.1f}")
                    if "netCoreRange" in r:
                        lines.append(f"- Net purchase range after reuse: required {cur}{r['netCoreRange'][0]:.1f}-{r['netCoreRange'][1]:.1f} | net full {cur}{r['netFullRange'][0]:.1f}-{r['netFullRange'][1]:.1f}")
                for i in r["issues"]:
                    lines.append(f"- [{i['level']}][{i['code']}] {i['msg']}")
                lines.append("")
            lines.append(f"Summary: FAIL {fails} / WARN {warns} / INFO {infos}")
            text = "\n".join(lines) + "\n"
        if args.out:
            atomic_write(args.out, text)
        sys.stdout.write(text)
        return rc
    except BomError as e:
        if getattr(e, 'kind', '') in ('out_source', 'out_exists') and not getattr(args, 'debug', False):
            sys.stderr.write('[ERROR][' + e.kind + '] ' + L[e.kind].format(p=e.detail) + '\n')
            return 2
        if args.debug:
            raise
        k = e.kind
        msg = (L["err_missing"] if k == "missing" else L["err_ext"] if k == "ext" else
               L["err_encoding"] if k == "encoding" else L["err_header"] if k == "header" else
               L["err_budget"] if k == "budget" else L["err_supply"] if k == "supply" else L["err_rows"]).format(p=e.detail)
        sys.stderr.write("[ERROR] " + msg + "\n" + L["fix_example"] + "\n")
        return 2
    except Exception as e:
        if args.debug:
            raise
        sys.stderr.write(f"[ERROR] {type(e).__name__}: {e}\n" + L["fix_example"] + "\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
