#!/usr/bin/env python3
"""第三方土方软件表对量：读导出 xlsx，与我方部位台账逐部位比差，并复算明细公式。

为什么单独成一个脚本：Excel 是外部格式，落地口径、放坡系数、结构占体积的算法
与我们的内核不同。这里不做换算，只做四件事——
  1. 复算明细页的不变量（挖深、上宽、上口长、面积、棱台体积），找公式错误；
  2. 汇总页与明细页交叉核对，找「汇总用了手工常数、与明细页不一致」的部位；
  3. 与 earthwork-ledger/v1 逐部位对量，找差异与缺项；
  4. 找表外的补充量（厂区内填土、挖方-填方平衡行），提示外运量是否被高估。

原则：只报事实与差额，不替对方改数。判「须改」必须违反几何不变量；
数值不同但可能只是口径不同时，只判「差异」或「待确认」。

退出码
  0   完成（有问题也返回 0，问题写在 findings 里）
  22  输入不合规：xlsx 打不开、找不到汇总页、台账结构不对
  24  xlsx 里没有缓存值（公式未计算），无法读取数字
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

EXIT_OK = 0
EXIT_BAD_INPUT = 22
EXIT_NO_CACHE = 24

TOL_ABS = 0.5          # m³，绝对容差
TOL_REL = 0.01         # 1%，相对容差
BIG_REL = 0.05         # 5%，判「差异大」
STRONG = 2.2           # 名称匹配强度达到此值才算同名同范围

METRICS = ("挖方", "填方", "余方弃置", "回填方")

HEADER_WORDS = {
    "长度": "长度", "宽度": "宽度", "下宽": "下宽", "下长": "下长", "下场": "下长",
    "上场": "上口长", "上口长": "上口长", "图纸高度": "图纸高度",
    "设计标高": "设计标高", "现状标高": "现状标高", "现浇标高": "现状标高",
    "需挖填高度": "需挖填高度", "上宽": "上宽", "上面积": "上面积",
    "下面积": "下面积", "中面积": "中面积", "体积": "体积",
    "余方弃置": "余方弃置", "回填方": "回填方", "面积": "面积", "底面积": "底面积",
}

UNIT_RE = re.compile(r"工程量|单位|^m[23]$|m³|m²")
EXTRA_KEYS = ("挖方-填方", "挖填差", "外购土", "厂区内填土", "场内填土")


# ---------------------------------------------------------------- 文本工具


def norm_text(v) -> str:
    if v is None:
        return ""
    return unicodedata.normalize("NFKC", str(v)).strip()


def norm_name(v) -> str:
    s = norm_text(v)
    s = re.sub(r"[（(][^）)]*[）)]", "", s)
    # 「×10」「x10个」是数量后缀，不是名称的一部分；「1200×1200」不是后缀，不受影响
    s = re.sub(r"[×x*]\s*\d+\s*个?$", "", s)
    s = re.sub(r"[\s\-_/·、,，.。:：*×]", "", s)
    return s.lower()


def stem(v) -> str:
    s = norm_name(v)
    for suf in ("基础外填土", "土方开挖", "土方", "基础", "工程", "开挖", "回填",
                "部分", "外填土"):
        if s.endswith(suf) and len(s) > len(suf):
            s = s[: -len(suf)]
    return s


def match_score(a, b) -> float:
    """名称相似度：精确 3 > 词干相等 2.5 > 同字符异序 2.2 > 包含 1。"""
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return 0
    if na == nb:
        return 3
    sa, sb = stem(a), stem(b)
    if sa and sa == sb:
        return 2.5
    if len(sa) >= 3 and len(sb) >= 3 and sorted(sa) == sorted(sb):
        return 2.2
    if len(sa) >= 3 and len(sb) >= 3 and (sa in sb or sb in sa):
        return 1
    return 0


def num(v) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = norm_text(v).replace(",", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def fmt(v, nd=1) -> str:
    return "—" if v is None else f"{v:,.{nd}f}"


def pct(a, b) -> str:
    if a is None or b is None or not b:
        return "—"
    return f"{a / b * 100:+.1f}%"


def close(a, b) -> bool:
    return abs(a - b) <= max(0.02, abs(b) * 0.005)


def verdict(diff, base) -> str:
    if diff is None:
        return "无法比对"
    if base is None or base == 0:
        return "一致" if abs(diff) <= TOL_ABS else "差异大"
    limit = max(TOL_ABS, abs(base) * TOL_REL)
    if abs(diff) <= limit:
        return "一致"
    if abs(diff) <= max(abs(base) * BIG_REL, limit):
        return "偏差"
    return "差异大"


# ---------------------------------------------------------------- 读表


def load_book(path: str):
    try:
        from openpyxl import load_workbook
    except ImportError:
        print("缺 openpyxl：pip install openpyxl", file=sys.stderr)
        raise SystemExit(EXIT_BAD_INPUT)
    p = Path(path)
    if not p.exists():
        print(f"找不到文件：{path}", file=sys.stderr)
        raise SystemExit(EXIT_BAD_INPUT)
    try:
        return (load_workbook(str(p), data_only=False),
                load_workbook(str(p), data_only=True))
    except Exception as exc:  # noqa: BLE001
        print(f"打不开 xlsx：{exc}", file=sys.stderr)
        raise SystemExit(EXIT_BAD_INPUT) from exc


def sheet_text(ws) -> dict[tuple[int, int], str]:
    out = {}
    for row in ws.iter_rows():
        for c in row:
            t = norm_text(c.value)
            if t:
                out[(c.row, c.column)] = t
    return out


def find_summary_sheet(wbf, wbv) -> str:
    """有「部位」表头的优先，其次按「挖方/填方」出现次数，名称含汇总加权。

    不能只数指标词——明细页每块都有这两个表头，会压过真正的汇总页。
    """
    best, best_score = None, -1
    for name in wbf.sheetnames:
        txt = sheet_text(wbv[name])
        hits = sum(1 for t in txt.values() if norm_name(t) in METRICS)
        if hits < 2:
            continue
        has_part = any(norm_name(t) in ("部位", "工程部位", "项目名称") for t in txt.values())
        score = (40 if has_part else 0) + (20 if "汇总" in name else 0) + min(hits, 12)
        if score > best_score:
            best, best_score = name, score
    if not best:
        print("找不到汇总页（需同时含「挖方」「填方」）", file=sys.stderr)
        raise SystemExit(EXIT_BAD_INPUT)
    return best


def parse_summary(ws_v, ws_f) -> dict:
    """解析汇总页，两种版式都吃。

    转置式（土方软件常见）：一行「部位」横排各部位，下面「挖方/填方/余方弃置」成行。
    该表头常跨两行——第一行是「部位 / 工程量(m³)」，第二行才是部位名，所以名称行要在
    「部位」所在行及其后两行里，选「文本型单元格」最多的那一行（数值行不能当表头）。
    列表式：一列「部位」，旁边各指标成列。
    """
    txt = sheet_text(ws_v)
    if not txt:
        return {"layout": "empty", "parts": [], "total": {}}

    anchor = next(((r, c) for (r, c), t in sorted(txt.items())
                   if norm_name(t) in ("部位", "工程部位", "项目名称")), None)
    parts: list[dict] = []
    total: dict[str, float] = {}
    layout = "transposed"

    if anchor:
        r0, c0 = anchor
        names: list[tuple[int, str]] = []
        names_row, best = r0, -1
        for rr in range(r0, min(r0 + 3, ws_v.max_row + 1)):
            cols = [(c, norm_text(ws_v.cell(row=rr, column=c).value))
                    for c in range(c0 + 1, ws_v.max_column + 1)
                    if isinstance(ws_v.cell(row=rr, column=c).value, str)
                    and not UNIT_RE.search(norm_text(ws_v.cell(row=rr, column=c).value))]
            if len(cols) > best:
                best, names, names_row = len(cols), cols, rr
        metric_rows: dict[str, int] = {}
        for (r, c), t in sorted(txt.items()):
            if r > names_row and c <= c0 + 1 and norm_name(t) in METRICS:
                metric_rows.setdefault(norm_name(t), r)
        if not names or not metric_rows:
            return {"layout": "unknown", "parts": [], "total": {}}

        for c, t in names:
            item: dict = {"name": t}
            for m, r in metric_rows.items():
                v = num(ws_v.cell(row=r, column=c).value)
                if v is not None:
                    item[m] = v
            item["formulas"] = {
                m: norm_text(ws_f.cell(row=r, column=c).value)
                for m, r in metric_rows.items()
                if norm_text(ws_f.cell(row=r, column=c).value)}
            if norm_name(t) == "合计":
                total = {m: item[m] for m in METRICS if m in item}
                continue
            parts.append(item)
    else:
        header = None
        for r in range(1, ws_v.max_row + 1):
            vals = {norm_name(ws_v.cell(row=r, column=c).value): c
                    for c in range(1, ws_v.max_column + 1)}
            if "挖方" in vals and "填方" in vals and "部位" in vals:
                header = (r, vals)
                break
        if not header:
            return {"layout": "unknown", "parts": [], "total": {}}
        hr, cols = header
        layout = "columnar"
        for r in range(hr + 1, ws_v.max_row + 1):
            nm = norm_text(ws_v.cell(row=r, column=cols["部位"]).value)
            if not nm:
                continue
            item = {"name": nm}
            for m in METRICS:
                if m in cols:
                    item[m] = num(ws_v.cell(row=r, column=cols[m]).value)
            if norm_name(nm) == "合计":
                total = {m: item[m] for m in METRICS if item.get(m) is not None}
                continue
            parts.append(item)

    return {"layout": layout, "parts": parts, "total": total}


def parse_detail_blocks(ws_v) -> list[dict]:
    """解析参数化明细页。表头行以「长度/下宽/下长/面积」等词识别，标签取 A 列。

    表头重名：同一块出现两个「下长」（常见是 B 列「下场」+ I 列「下长」）时，
    第二列按上口长对待并记一条标签缺陷——上口长必须单独有列，几何对错留给复算。
    """
    blocks: list[dict] = []
    cur = None
    for r in range(1, ws_v.max_row + 1):
        cells = {c: norm_text(ws_v.cell(row=r, column=c).value)
                 for c in range(1, ws_v.max_column + 1)}
        heads: dict[str, int] = {}
        dup: list[str] = []
        for c, t in cells.items():
            key = HEADER_WORDS.get(re.sub(r"[（(].*?[)）]", "", t).strip())
            if not key:
                continue
            if key in heads:
                if key == "下长" and "上口长" not in heads:
                    dup.append(f"第 {c} 列「{t}」与第 {heads[key]} 列重名，按上口长处理")
                    key = "上口长"
                else:
                    continue
            heads[key] = c
        is_header = len(heads) >= 4 and any(k in heads for k in ("长度", "下宽", "面积", "底面积"))
        if is_header:
            count = 1
            for t in cells.values():
                m = re.search(r"[（(](\d+)\s*个", t)
                if m:
                    count = max(count, int(m.group(1)))
            cur = {"label": cells.get(1, ""), "heads": heads, "rows": [],
                   "count": count, "header_row": r, "label_notes": dup}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        vals = {}
        for key, c in cur["heads"].items():
            v = num(ws_v.cell(row=r, column=c).value)
            if v is not None:
                vals[key] = v
        if not vals:
            if not any(cells.values()):
                cur = None
            continue
        vals["_row"] = r
        cur["rows"].append(vals)
    return [b for b in blocks if b["rows"]]


# ---------------------------------------------------------------- 复算


def wall_spread(k: float, depth: float, support: str = "slope",
                levels: int = 1, berm: float = 0.0) -> float:
    """单侧开口增量：放坡 = k·H，直壁 = 0，分级 = k·H + 马道×(级数−1)。

    与 volume_calc 的 pit_volume / trench_area 同一套三态口径。直壁时若按
    放坡复算，整块台账都会被误判成"上宽不符"，把真问题淹没。
    """
    if support == "vertical":
        return 0.0
    s = max(0.0, float(k)) * depth
    if support == "benched":
        s += max(0.0, float(berm)) * max(0, int(levels) - 1)
    return s


def support_label(k: float, support: str, levels: int, berm: float) -> str:
    if support == "vertical":
        return "直壁支护"
    if support == "benched":
        return f"分级×{levels}（放坡 1:{k:g}，马道 {berm:g}m）"
    return f"放坡 1:{k:g}"


def infer_k(blocks: list[dict]) -> tuple[float | None, list[str]]:
    """从表内「上宽/下宽/挖深」反解坡率，取中位数。

    表里没写坡率时，不替对方假设一个数——先反解，再把这个反解值写进报告，
    让人看见"复算是基于什么坡率"的。表内坡率不统一时逐条报出来。
    """
    ks: list[float] = []
    for b in blocks:
        for v in b.get("rows") or []:
            if not all(x in v for x in ("上宽", "下宽")):
                continue
            depth = None
            if "需挖填高度" in v:
                depth = -v["需挖填高度"]
            elif all(x in v for x in ("设计标高", "现状标高", "图纸高度")):
                depth = v["现状标高"] - (v["设计标高"] - v["图纸高度"])
            if depth is None or depth <= 1e-9:
                continue
            ks.append((v["上宽"] - v["下宽"]) / (2 * depth))
    if not ks:
        return None, ["表内无法反解坡率（缺上宽/下宽/挖深组合），须用 --k 显式给定"]
    ks.sort()
    mid = ks[len(ks) // 2]
    notes = [f"未给 --k，坡率由表内上宽/下宽/挖深反解，中位数 K={mid:.3f}（{len(ks)} 行样本）"]
    if ks[0] < mid - 0.05 or ks[-1] > mid + 0.05:
        spread = f"{ks[0]:.3f}~{ks[-1]:.3f}"
        notes.append(f"表内坡率不统一（{spread}），按中位数复算会把个别差异算成「上宽不符」，"
                     "须逐行核对坡率取值依据")
    return mid, notes


def recompute(block: dict, k: float, support: str = "slope",
              levels: int = 1, berm: float = 0.0) -> list[dict]:
    """按不变量复算。hard=True 表示几何上不可能，必须回表改公式。"""
    out = []
    label, count = block["label"], block["count"]
    sup = support_label(k, support, levels, berm)

    def add(item, sheet_v, calc_v, why, hard=False, row=None):
        if sheet_v is None or calc_v is None or close(sheet_v, calc_v):
            return
        out.append({"block": label, "row": row, "item": item, "sheet": sheet_v,
                    "calc": calc_v, "diff": sheet_v - calc_v, "why": why, "hard": hard})

    for v in block["rows"]:
        r = v["_row"]

        # 挖深：表内以负值表示下挖
        depth = None
        if "需挖填高度" in v:
            depth = -v["需挖填高度"]
            if depth <= 0:
                out.append({"block": label, "row": r, "item": "需挖填高度为正",
                            "sheet": v["需挖填高度"], "calc": None, "diff": 0,
                            "why": "本表约定负值表示下挖；出现正值意味着填方，"
                                   "但整块按挖方棱台计算，口径冲突", "hard": True})
                continue
        elif all(x in v for x in ("设计标高", "现状标高", "图纸高度")):
            depth = v["现状标高"] - (v["设计标高"] - v["图纸高度"])
        if depth is None or depth <= 0:
            continue

        if all(x in v for x in ("需挖填高度", "设计标高", "现状标高", "图纸高度")):
            add("需挖填高度", v["需挖填高度"], -depth,
                "挖深 = 现状标高 −（设计标高 − 图纸高度）", True, r)

        spread = wall_spread(k, depth, support, levels, berm)
        up_w = v.get("上宽")
        if up_w is not None and "下宽" in v:
            add("上宽", up_w, v["下宽"] + 2 * spread,
                f"上宽 = 下宽 + 2×{spread:.3f}（单侧开口增量，{sup}）", False, r)

        # 上口长：与上宽用同一个开口增量，最容易写反 ± 号
        up_l = v.get("上口长")
        exp_l = None
        if "下长" in v:
            exp_l = v["下长"] + 2 * spread
            if up_l is not None:
                if up_l <= v["下长"]:
                    out.append({
                        "block": label, "row": r, "item": "上口长反号",
                        "sheet": up_l, "calc": exp_l, "diff": up_l - exp_l, "hard": True,
                        "why": f"上口长 {up_l:.3f} 反而小于下长 {v['下长']:.3f}；"
                               f"按{sup}开口后应为 {exp_l:.3f}，多半是 ± 号写反"})
                else:
                    add("上口长", up_l, exp_l,
                        f"上口长 = 下长 + 2×{spread:.3f}（{sup}）", False, r)

        # 面积：先判断表内是否自洽，再看列名是否互换
        if "下长" in v and "下宽" in v:
            own_a1 = v["下宽"] * v["下长"]
            own_a2 = up_w * up_l if (up_w is not None and up_l is not None) else None
            s_up, s_dn = v.get("上面积"), v.get("下面积")
            if own_a2 is not None and s_up is not None and s_dn is not None:
                direct = close(s_up, own_a2) and close(s_dn, own_a1)
                flipped = close(s_up, own_a1) and close(s_dn, own_a2)
                if flipped and not direct:
                    out.append({"block": label, "row": r, "item": "面积列名互换",
                                "sheet": s_up, "calc": own_a2, "diff": s_up - own_a2,
                                "hard": False,
                                "why": "「上面积」列装的是下口面积、「下面积」列装的是上口面积；"
                                       "数值自洽，只是列名颠倒"})
                elif not direct:
                    add("上面积", s_up, own_a2, "上面积 = 上宽 × 上口长", False, r)
                    add("下面积", s_dn, own_a1, "下面积 = 下宽 × 下长", False, r)
            if own_a2 is not None:
                add("中面积", v.get("中面积"), (own_a1 + own_a2) / 2,
                    "中面积 = (上面积 + 下面积) / 2", False, r)

        # 体积：按修好几何后的尺寸复算，上口长的错会体现在体积差上
        vol, formula = None, ""
        if "下长" in v and "下宽" in v:
            a1 = v["下宽"] * v["下长"]
            a2 = (v["下宽"] + 2 * spread) * (v["下长"] + 2 * spread)
            am = (a1 + a2) / 2
            vol = depth / 6 * (a1 + a2 + 4 * am) * count
            formula = "棱台 V = H/6×(A₁+A₂+4Am) "
            if support == "benched":
                formula += "（按等效上口计，未逐级累加）"
        elif "长度" in v and "下宽" in v:
            up = v["下宽"] + 2 * spread
            vol = (v["下宽"] + up) / 2 * depth * v["长度"]
            formula = "平均断面 (下宽+上宽)/2×深×长 "
        elif "面积" in v or "底面积" in v:
            vol = (v.get("面积") or v.get("底面积")) * depth
            formula = "面积×挖深 "
        if vol is not None and "体积" in v:
            add("体积", v["体积"], vol,
                "按" + formula + "复算" + (f"，含 {count} 个" if count > 1 else ""), False, r)
    return out


def block_findings(blocks: list[dict]) -> list[dict]:
    """块级检查：表头重名、余方弃置常数被套用。"""
    out = []
    for b in blocks:
        for note in b.get("label_notes") or []:
            out.append({"block": b["label"], "row": b["header_row"], "item": "表头重名",
                        "sheet": None, "calc": None, "diff": 0, "hard": False,
                        "why": note + "；建议把这列改名为「上口长」"})

    buckets: dict[float, list[dict]] = {}
    for b in blocks:
        for v in b["rows"]:
            if "余方弃置" in v and (v.get("下长") or v.get("长度")):
                buckets.setdefault(round(v["余方弃置"], 2), []).append(
                    {"block": b["label"], "row": v["_row"],
                     "size": (v.get("下长"), v.get("下宽"), v.get("长度"))})
    for val, items in buckets.items():
        if len(items) >= 2 and val > 0 and len({it["size"] for it in items}) >= 2:
            names = "、".join(f"{it['block']}(第{it['row']}行)" for it in items)
            out.append({"block": items[0]["block"], "row": items[0]["row"],
                        "item": "余方弃置重复", "sheet": val, "calc": None, "diff": 0,
                        "hard": False,
                        "why": f"{names} 的余方弃置都是 {val:.2f}，但基础尺寸不同；"
                               "多为复制公式未改引用，须逐块核对结构占体积"})
    return out


def scan_extra(ws) -> list[dict]:
    """找表外的补充量：厂区内填土块、挖方-填方平衡行。"""
    txt = sheet_text(ws)
    found = []
    for (r, c), t in sorted(txt.items()):
        if not any(k in t for k in EXTRA_KEYS):
            continue
        found.append({"row": r, "col": c, "text": t,
                      "value": num(ws.cell(row=r, column=c + 1).value)})
    for (r, c), t in sorted(txt.items()):
        if "总体积" not in t:
            continue
        total, rows = 0.0, []
        for rr in range(r + 1, ws.max_row + 1):
            v = num(ws.cell(row=rr, column=c).value)
            if v is None:
                break
            if rows and abs(v - total) <= 0.01:
                break          # 这一行是块自己的小计，不能再加一遍
            total += v
            rows.append(rr)
        if rows:
            found.append({"row": r, "col": c, "text": "总体积列求和",
                          "value": round(total, 3), "rows": rows})
    return found


# ---------------------------------------------------------------- 归并与对量


def detail_aggregate(blocks: list[dict]) -> list[dict]:
    """同名明细块归并（两段 1200 沟、两块电池仓），得到每部位的挖/填/余。"""
    out: list[dict] = []
    for b in blocks:
        if not stem(b["label"]):
            continue
        slot = next((s for s in out if match_score(s["label"], b["label"]) >= 2.5), None)
        if slot is None:
            slot = {"label": b["label"], "挖方": 0.0, "填方": 0.0,
                    "余方弃置": 0.0, "blocks": 0}
            out.append(slot)
        slot["blocks"] += 1
        for v in b["rows"]:
            slot["挖方"] += v.get("体积") or 0
            slot["填方"] += v.get("回填方") or 0
            slot["余方弃置"] += v.get("余方弃置") or 0
    return out


def match_slots(name: str, aggs: list[dict]) -> dict | None:
    """汇总页的「电缆沟」可能对应三块明细，取同类最高分的全部相加。"""
    scored = [(match_score(name, a["label"]), a) for a in aggs]
    if not scored:
        return None
    best = max(s for s, _ in scored)
    if best < 1:
        return None
    picked = [a for s, a in scored if s == best]
    return {"label": picked[0]["label"], "blocks": sum(p["blocks"] for p in picked),
            "挖方": sum(p["挖方"] for p in picked),
            "填方": sum(p["填方"] for p in picked),
            "余方弃置": sum(p["余方弃置"] for p in picked)}


def match_parts(summary_parts: list[dict], rows: list[dict]) -> tuple[list, list, list]:
    """贪心匹配，返回 (配对, 仅表内, 仅台账)。配对带 score，低于 STRONG 视为范围待确认。"""
    pairs, used = [], set()
    for p in summary_parts:
        best, best_s = None, 0
        for i, r in enumerate(rows):
            if i in used:
                continue
            s = match_score(p["name"], r.get("name"))
            if s > best_s:
                best, best_s = i, s
        if best is not None and best_s >= 1:
            used.add(best)
            pairs.append((p, rows[best], best_s))
        else:
            pairs.append((p, None, 0))
    leftover = [r for i, r in enumerate(rows) if i not in used]
    only_book = [p for p, r, _ in pairs if r is None]
    return [(p, r, s) for p, r, s in pairs if r is not None], only_book, leftover


def compare(book_parts, ledger_rows, basis: str) -> dict:
    pairs, only_book, only_ledger = match_parts(book_parts, ledger_rows)
    strong, weak = [], []
    for p, r, s in pairs:
        mine_cut = r.get("construct" if basis == "construct" else "bill")
        row = {"name": p["name"], "ledger_name": r.get("name"), "code": r.get("code"),
               "form": r.get("form"), "book_cut": p.get("挖方"),
               "book_fill": p.get("填方"), "book_spoil": p.get("余方弃置"),
               "mine_cut": mine_cut, "mine_fill": r.get("backfill_natural"),
               "mine_spoil": r.get("spoil"), "mine_bill": r.get("bill"), "score": s}
        for k, a, b in (("d_cut", "book_cut", "mine_cut"),
                        ("d_fill", "book_fill", "mine_fill"),
                        ("d_spoil", "book_spoil", "mine_spoil")):
            row[k] = None if (row[a] is None or row[b] is None) else row[a] - row[b]
        row["verdict"] = verdict(row["d_cut"], mine_cut or row["book_cut"])
        if basis == "construct" and row["verdict"] != "一致" and row.get("mine_bill"):
            if verdict(None if row["book_cut"] is None else row["book_cut"] - row["mine_bill"],
                       row["mine_bill"]) == "一致":
                row["verdict"] = "口径不同（对得上清单量）"
        if s < STRONG:
            row["verdict"] = "名称相近，范围待确认"
            weak.append(row)
        else:
            strong.append(row)
    return {"pairs": strong, "weak": weak, "only_book": only_book,
            "only_ledger": only_ledger}


# ---------------------------------------------------------------- 输出


def _sum_matched(rows, key) -> float | None:
    vals = [r[key] for r in rows if r.get(key) is not None]
    return round(sum(vals), 3) if vals else None


def render_md(result: dict) -> str:
    meta, cmp = result["meta"], result["compare"]
    L = ["# 第三方土方表对量报告", ""]
    L += [f"- 源表：`{meta['source']}`  ",
          f"- 汇总页：`{meta['sheet']}`（{meta['layout']}）  ",
          f"- 我方台账：`{meta['ledger']}`  ",
          f"- 挖方口径：**{meta['basis_cn']}**；放坡系数 k = {meta['k']}  ",
          f"- 生成时间：{meta['generated_at']}", ""]

    t = result["delta"]
    L += ["## 一、差异总览", "",
          "「同部位小计」只统计两边都有的部位，用来判断算法差；总表口径含各自独有部位。", "",
          "| 项目 | 对方 | 我方 | 差额 | 相对差 |",
          "|---|---:|---:|---:|---:|"]
    for key, cn in (("cut", "挖方"), ("fill", "填方"), ("spoil", "余方弃置")):
        b, m = t[key]["book"], t[key]["mine"]
        L.append(f"| {cn} | {fmt(b)} | {fmt(m)} | "
                 f"{fmt(None if b is None or m is None else b - m)} | "
                 f"{pct(None if b is None or m is None else b - m, m)} |")
    L.append("")
    if t.get("mid"):
        L += ["**同部位小计**（配对成功部分的双方合计，可直接比）：", "",
              "| 项目 | 对方 | 我方 | 差额 | 相对差 |", "|---|---:|---:|---:|---:|"]
        for key, cn in (("cut", "挖方"), ("fill", "填方"), ("spoil", "余方弃置")):
            b, m = t["mid"][key]["book"], t["mid"][key]["mine"]
            L.append(f"| {cn} | {fmt(b)} | {fmt(m)} | "
                     f"{fmt(None if b is None or m is None else b - m)} | "
                     f"{pct(None if b is None or m is None else b - m, m)} |")
        L.append("")

    L += ["## 二、逐部位对量", "",
          "| 部位 | 编号 | 对方挖方 | 我方施工量 | 差额 | 相对差 | "
          "对方填方 | 我方回填 | 对方余方 | 我方余方 | 判定 |",
          "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for r in cmp["pairs"]:
        L.append(f"| {r['name']} | {r.get('code') or '—'} | {fmt(r['book_cut'])} | "
                 f"{fmt(r['mine_cut'])} | {fmt(r['d_cut'])} | {pct(r['d_cut'], r['mine_cut'])} | "
                 f"{fmt(r['book_fill'])} | {fmt(r['mine_fill'])} | "
                 f"{fmt(r['book_spoil'])} | {fmt(r['mine_spoil'])} | {r['verdict']} |")
    L.append("")

    if cmp["weak"]:
        L += ["## 三、名称相近但范围可能不同", "",
              "这些部位名字像、范围未必一样（例如对方把三段电缆沟合成「电缆沟」，"
              "我方只算了一段），差额不代表算错，先确认范围再比。", "",
              "| 表内部位 | 台账部位 | 编号 | 表内挖方 | 我方施工量 | 差额 |",
              "|---|---|---|---:|---:|---:|"]
        for r in cmp["weak"]:
            L.append(f"| {r['name']} | {r.get('ledger_name')} | {r.get('code') or '—'} | "
                     f"{fmt(r['book_cut'])} | {fmt(r['mine_cut'])} | {fmt(r['d_cut'])} |")
        L.append("")

    if cmp["only_book"]:
        L.append("**表内有、台账没有的部位**（需补算或确认不属本次范围）：")
        for p in cmp["only_book"]:
            L.append(f"- {p['name']}：挖 {fmt(p.get('挖方'))} / 填 {fmt(p.get('填方'))} / "
                     f"余 {fmt(p.get('余方弃置'))}")
        L.append("")
    if cmp["only_ledger"]:
        L.append("**台账有、表内没有的部位**（需确认是否漏项）：")
        for r in cmp["only_ledger"]:
            L.append(f"- {r.get('code')} {r.get('name')}：施工量 {fmt(r.get('construct'))}")
        L.append("")

    if result["summary_check"]:
        L += ["## 四、汇总页与明细页交叉核对", "",
              "| 部位 | 汇总挖方 | 明细挖方 | 差 | 汇总填方 | 明细填方 | 差 | 结论 |",
              "|---|---:|---:|---:|---:|---:|---:|---|"]
        for s in result["summary_check"]:
            L.append(f"| {s['name']} | {fmt(s['book_cut'])} | {fmt(s['detail_cut'])} | "
                     f"{fmt(s['d_cut'])} | {fmt(s['book_fill'])} | {fmt(s['detail_fill'])} | "
                     f"{fmt(s['d_fill'])} | {s['verdict']} |")
        L.append("")

    if result["findings"]:
        L += ["## 五、明细公式复算", ""]
        fs = result["findings"]
        for f in [x for x in fs if x["hard"]] + [x for x in fs if not x["hard"]]:
            tag = "**须改**" if f["hard"] else "建议核"
            if f.get("calc") is None:
                L.append(f"- {tag}｜{f['block']} 第 {f['row']} 行 **{f['item']}**：{f['why']}")
            else:
                L.append(f"- {tag}｜{f['block']} 第 {f['row']} 行 **{f['item']}**："
                         f"表内 {f['sheet']:.3f}，复算 {f['calc']:.3f}，"
                         f"差 {f['diff']:+.3f}（{f['why']}）")
        L.append("")

    if result["extra"]:
        L += ["## 六、表外补充量与平衡", ""]
        for e in result["extra"]:
            if e.get("value") is None:
                L.append(f"- 第 {e['row']} 行 `{e['text']}`（右侧无数字）")
            else:
                L.append(f"- 第 {e['row']} 行 `{e['text']}`：{e['value']:,.3f}")
        L.append("")

    if result["notes"]:
        L += ["## 七、口径说明与提示", ""]
        L += [f"- {n}" for n in result["notes"]]
        L.append("")
    return "\n".join(L)


def render_xlsx(path: Path, result: dict) -> bool:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        return False

    def _r(v, nd=1):
        return round(v, nd) if isinstance(v, (int, float)) else None

    head = PatternFill("solid", fgColor="E8E6DF")
    warn = PatternFill("solid", fgColor="FBE3DC")
    bold = Font(bold=True)

    def headrow(ws, cols):
        ws.append(cols)
        for c in range(1, len(cols) + 1):
            ws.cell(row=1, column=c).font = bold
            ws.cell(row=1, column=c).fill = head
            ws.cell(row=1, column=c).alignment = Alignment(horizontal="center")

    wb = Workbook()
    ws = wb.active
    ws.title = "对量差异"
    cols = ["部位", "编号", "对方挖方", "我方施工量", "差额", "相对差",
            "对方填方", "我方回填", "对方余方", "我方余方", "判定"]
    headrow(ws, cols)

    def put(ws, r):
        ws.append([r["name"], r.get("code") or "",
                   round(r["book_cut"], 1) if r["book_cut"] is not None else None,
                   round(r["mine_cut"], 1) if r["mine_cut"] is not None else None,
                   round(r["d_cut"], 1) if r["d_cut"] is not None else None,
                   round(r["d_cut"] / r["mine_cut"] * 100, 1)
                   if r["d_cut"] is not None and r["mine_cut"] else None,
                   round(r["book_fill"], 1) if r["book_fill"] is not None else None,
                   round(r["mine_fill"], 1) if r["mine_fill"] is not None else None,
                   round(r["book_spoil"], 1) if r["book_spoil"] is not None else None,
                   round(r["mine_spoil"], 1) if r["mine_spoil"] is not None else None,
                   r["verdict"]])
        if r["verdict"] == "差异大":
            for c in range(1, len(cols) + 1):
                ws.cell(row=ws.max_row, column=c).fill = warn

    for r in result["compare"]["pairs"]:
        put(ws, r)
    mid = result["delta"]["mid"]
    ws.append(["同部位小计", "", _r(mid["cut"]["book"]), _r(mid["cut"]["mine"]), "", "",
               _r(mid["fill"]["book"]), _r(mid["fill"]["mine"]),
               _r(mid["spoil"]["book"]), _r(mid["spoil"]["mine"]),
               "仅统计配对成功部位"])
    for c in range(1, len(cols) + 1):
        ws.cell(row=ws.max_row, column=c).font = bold
    for i, w in enumerate([26, 9, 13, 13, 10, 9, 12, 11, 12, 11, 22], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    if result["compare"]["weak"]:
        ws1 = wb.create_sheet("名称相近待确认")
        headrow(ws1, ["表内部位", "台账部位", "编号", "表内挖方", "我方施工量", "差额", "说明"])
        for r in result["compare"]["weak"]:
            ws1.append([r["name"], r.get("ledger_name"), r.get("code") or "",
                        _r(r["book_cut"]), _r(r["mine_cut"]), _r(r["d_cut"]),
                        "名称相近但范围可能不同，差额不代表算错"])
        for i, w in enumerate([24, 24, 9, 12, 13, 10, 38], start=1):
            ws1.column_dimensions[get_column_letter(i)].width = w

    ws2 = wb.create_sheet("汇总明细核对")
    h2 = ["部位", "汇总挖方", "明细挖方", "差", "汇总填方", "明细填方", "差", "结论"]
    headrow(ws2, h2)
    for s in result["summary_check"]:
        ws2.append([s["name"], _r(s["book_cut"]), _r(s["detail_cut"]), _r(s["d_cut"]),
                    _r(s["book_fill"]), _r(s["detail_fill"]), _r(s["d_fill"]), s["verdict"]])
        if s["verdict"] != "一致":
            for c in range(1, len(h2) + 1):
                ws2.cell(row=ws2.max_row, column=c).fill = warn
    for i, w in enumerate([26, 12, 12, 10, 12, 12, 10, 26], start=1):
        ws2.column_dimensions[get_column_letter(i)].width = w

    ws3 = wb.create_sheet("公式复算")
    h3 = ["明细块", "行号", "项目", "表内值", "复算值", "差", "等级", "说明"]
    headrow(ws3, h3)
    for f in sorted(result["findings"], key=lambda x: (not x["hard"], x["block"], x["row"] or 0)):
        ws3.append([f["block"], f["row"], f["item"],
                    round(f["sheet"], 3) if f["sheet"] is not None else "—",
                    round(f["calc"], 3) if f["calc"] is not None else "—",
                    round(f["diff"], 3), "须改" if f["hard"] else "建议核", f["why"]])
        if f["hard"]:
            for c in range(1, len(h3) + 1):
                ws3.cell(row=ws3.max_row, column=c).fill = warn
    for i, w in enumerate([24, 7, 14, 12, 12, 10, 8, 52], start=1):
        ws3.column_dimensions[get_column_letter(i)].width = w

    ws4 = wb.create_sheet("说明")
    rows = [["源表", result["meta"]["source"]],
            ["汇总页", result["meta"]["sheet"]],
            ["挖方口径", result["meta"]["basis_cn"]],
            ["放坡系数", result["meta"]["k"]],
            ["判定规则", f"|Δ| ≤ max({TOL_ABS} m³, {TOL_REL*100:.0f}%) 判一致；"
                         f"≤ {BIG_REL*100:.0f}% 判偏差；否则差异大"],
            ["复算口径", "挖深 = 现状 −（设计 − 图纸高度）；上宽 = 下宽 + 2k·挖深；"
                         "上口长 = 下长 + 2k·挖深；体积按棱台 1/6 或平均断面"],
            ["边界", "只报差额与不变量，不改对方数；判「须改」的须回原表确认"]]
    rows += [["提示", n] for n in result["notes"]]
    for line in rows:
        ws4.append(line)
    ws4.column_dimensions["A"].width = 14
    ws4.column_dimensions["B"].width = 78
    for row in ws4.iter_rows(min_row=1, max_row=ws4.max_row, min_col=2, max_col=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(path))
    return True


# ---------------------------------------------------------------- 主流程


def main() -> int:
    ap = argparse.ArgumentParser(description="第三方土方表对量")
    ap.add_argument("--xlsx", required=True, help="第三方土方软件导出的 xlsx")
    ap.add_argument("--ledger", required=True, help="我方台账结果 earthwork-ledger/v1")
    ap.add_argument("--out", default=None, help="结果 json")
    ap.add_argument("--md", default=None, help="报告 md")
    ap.add_argument("--xlsx-out", default=None, help="差异表 xlsx")
    ap.add_argument("--k", type=float, default=None,
                    help="放坡系数；不给则由表内上宽/下宽/挖深反解并在报告中注明")
    ap.add_argument("--support", default="slope", choices=["slope", "vertical", "benched"],
                    help="坑壁形态：slope 放坡 / vertical 直壁（排桩、土钉墙、钢板桩）/ benched 分级")
    ap.add_argument("--levels", type=int, default=1, help="分级级数（--support benched 需 ≥2）")
    ap.add_argument("--berm-width", type=float, default=None, help="级间马道宽 m")
    ap.add_argument("--basis", choices=("construct", "bill"), default="construct",
                    help="对方挖方对应我方哪个口径，默认施工量")
    args = ap.parse_args()

    wbf, wbv = load_book(args.xlsx)
    sheet = find_summary_sheet(wbf, wbv)
    summary = parse_summary(wbv[sheet], wbf[sheet])
    if summary["layout"] in ("unknown", "empty") or not summary["parts"]:
        print("汇总页结构无法识别，请确认含「部位 / 挖方 / 填方」", file=sys.stderr)
        return EXIT_BAD_INPUT
    if not any(p.get(m) is not None for p in summary["parts"] for m in METRICS):
        print("汇总页一个数字都读不到：多半是公式没算过值。"
              "请用 Excel/WPS 打开另存一次，让缓存值写进文件后重跑。", file=sys.stderr)
        return EXIT_NO_CACHE

    blocks, detail_sheets = [], []
    for name in wbf.sheetnames:
        if name == sheet:
            continue
        b = parse_detail_blocks(wbv[name])
        if b:
            blocks.extend(b)
            detail_sheets.append(name)

    levels = max(1, int(args.levels or 1))
    berm = float(args.berm_width or 0.0)
    if args.support == "benched" and (levels < 2 or berm <= 0):
        print("--support benched 需 --levels ≥ 2 且 --berm-width > 0，"
              "否则逐级轮廓与单级放坡等价", file=sys.stderr)
        return EXIT_BAD_INPUT

    k = args.k
    k_notes: list[str] = []
    if k is None:
        if args.support == "vertical":
            k, k_notes = 0.0, ["按直壁支护复算，坡率不参与几何"]
        else:
            k, k_notes = infer_k(blocks)
            if k is None:
                print("表内反解不出坡率，请用 --k 显式给定（可由边坡支护设计或定额取得）",
                      file=sys.stderr)
                return EXIT_BAD_INPUT

    findings = []
    for b in blocks:
        findings.extend(recompute(b, k, args.support, levels, berm))
    findings.extend(block_findings(blocks))

    ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    rows = ledger.get("rows") or []
    if not rows:
        print("台账没有 rows", file=sys.stderr)
        return EXIT_BAD_INPUT

    aggs = detail_aggregate(blocks)
    sumchk = []
    for p in summary["parts"]:
        a = match_slots(p["name"], aggs)
        if not a:
            continue
        s = {"name": p["name"], "book_cut": p.get("挖方"),
             "detail_cut": round(a["挖方"], 3), "book_fill": p.get("填方"),
             "detail_fill": round(a["填方"], 3), "blocks": a["blocks"]}
        s["d_cut"] = None if p.get("挖方") is None else round(p["挖方"] - s["detail_cut"], 3)
        s["d_fill"] = None if p.get("填方") is None else round(p["填方"] - s["detail_fill"], 3)
        v1, v2 = verdict(s["d_cut"], s["detail_cut"]), verdict(s["d_fill"], s["detail_fill"])
        s["verdict"] = "一致" if v1 == "一致" and v2 == "一致" else \
            "汇总与明细不一致（" + "/".join(sorted({v1, v2} - {"一致"})) + "）"
        sumchk.append(s)

    cmp = compare(summary["parts"], rows, args.basis)
    extra = scan_extra(wbv[sheet])

    bk = {"cut": "挖方", "fill": "填方", "spoil": "余方弃置"}
    mk = {"cut": "construct" if args.basis == "construct" else "bill",
          "fill": "backfill_natural", "spoil": "spoil"}
    mine_t = ledger.get("totals") or {}
    delta, mid = {}, {}
    for key in ("cut", "fill", "spoil"):
        b = summary["total"].get(bk[key])
        if b is None:
            b = sum(p.get(bk[key]) or 0 for p in summary["parts"]) or None
        delta[key] = {"book": b, "mine": mine_t.get(mk[key])}
        mid[key] = {"book": _sum_matched(cmp["pairs"], "book_" + key),
                    "mine": _sum_matched(cmp["pairs"], "mine_" + key)}
    delta["mid"] = mid

    notes = list(k_notes)
    if len(detail_sheets) > 1:
        notes.append(f"明细页：{'、'.join(detail_sheets)}；跨页同名块按名称归并。")
    ext = [p["name"] for p in summary["parts"]
           if any("[" in f for f in (p.get("formulas") or {}).values())]
    if ext:
        notes.append("公式引用外部工作簿，量无法在本表内复核：" + "、".join(ext) + "。")
    const = [p["name"] for p in summary["parts"]
             if p.get("formulas")
             and not any(re.search(r"[A-Za-z]\d", f) for f in p["formulas"].values())]
    if const:
        notes.append("汇总页用常数直接相乘、未引用明细页，与明细复算可能不一致："
                     + "、".join(const) + "。")
    if any(f["hard"] for f in findings):
        notes.append("标「须改」的项违反几何不变量（如挖方上口小于下口），"
                     "回原表改公式后重算，不要按现值结算。")
    fill_sum = next((e["value"] for e in extra
                     if "总体积" in (e.get("text") or "") and e.get("value")), None)
    spoil = summary["total"].get("余方弃置")
    if fill_sum:
        tail = f"；按余方 {fmt(spoil)} 扣减后实际外运约 {fmt(spoil - fill_sum)}" \
            if spoil is not None else ""
        notes.append(f"表内另有「厂区内填土」补充块合计 {fill_sum:,.1f} m³，"
                     f"未计入余方弃置行{tail}。这部分土若由本工程余方供给，"
                     "报外运量时应先扣减。")
    notes.append("余方弃置两边口径通常不同：本表按「挖方 − 该部位回填」，"
                 "我方按「施工挖方 − 场内可利用回填」，差额需逐条看。")

    now = datetime.now().astimezone().isoformat(timespec="seconds")
    result = {
        "spec": "xlsx-compare/v1", "generated_at": now,
        "meta": {"source": Path(args.xlsx).name, "sheet": sheet,
                 "layout": summary["layout"], "ledger": Path(args.ledger).name,
                 "k": k, "k_source": "given" if args.k is not None else "inferred_from_sheet",
                 "wall_support": args.support,
                 "levels": levels if args.support == "benched" else 1,
                 "berm_width_m": berm if args.support == "benched" else 0.0,
                 "basis": args.basis,
                 "basis_cn": "施工量（含放坡与工作面）" if args.basis == "construct" else "清单量",
                 "generated_at": now},
        "delta": delta, "compare": cmp, "summary_check": sumchk,
        "findings": findings, "extra": extra, "notes": notes,
    }

    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
    md = render_md(result)
    if args.md:
        Path(args.md).write_text(md, encoding="utf-8")
    if args.xlsx_out:
        if not render_xlsx(Path(args.xlsx_out), result):
            Path(args.xlsx_out).with_suffix(".csv").write_text(md, encoding="utf-8-sig")

    print(f"汇总页 {sheet}（{summary['layout']}），部位 {len(summary['parts'])} 个，"
          f"明细块 {len(blocks)} 个")
    print(f"  复算口径：{support_label(k, args.support, levels, berm)}"
          f"{'（坡率取自表内反解）' if args.k is None and args.support != 'vertical' else ''}")
    for key, cn in (("cut", "挖方"), ("fill", "填方"), ("spoil", "余方弃置")):
        b, m = delta[key]["book"], delta[key]["mine"]
        print(f"  {cn}: 对方 {fmt(b)} / 我方 {fmt(m)} / "
              f"差 {fmt(None if b is None or m is None else b - m)}")
    print(f"  对量：{len(cmp['pairs'])} 配对，范围待确认 {len(cmp['weak'])}，"
          f"表内独有 {len(cmp['only_book'])}，台账独有 {len(cmp['only_ledger'])}")
    hard = [f for f in findings if f["hard"]]
    print(f"  汇总/明细不一致 {sum(1 for s in sumchk if s['verdict'] != '一致')} 处，"
          f"公式复算须改 {len(hard)} 项、建议核 {len(findings) - len(hard)} 项，"
          f"表外补充块 {len(extra)} 条")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
