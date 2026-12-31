#!/usr/bin/env python3
"""cad_floor_table.py — 从结构图「层高表」提取楼层表。

回答一个问题：这张结构图上写着几层、每层结构/建筑标高多少、层高多少。
只抄图上的数，不改、不验算楼层数是否符合规范。

为什么层号不能直接用：部分字体把数字编码到符号区，读回来是 `@L` / `䱀ۀ` 这类乱码，
而标高是普通数字、始终可读。所以层号读不出来时按标高推序，并在每条记录上标明
`name_source`，让人一眼看出这个「3F」是图上写的还是推出来的。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

RULES = Path(__file__).resolve().parent.parent / "rules" / "floor_table.json"

NUM_RE = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def load_rules() -> dict:
    try:
        return json.loads(RULES.read_text(encoding="utf-8"))
    except Exception:
        return {}


def norm(s: str) -> str:
    """统一全角/半角括号、去空白、%%p → ±。"""
    t = str(s or "").strip()
    t = t.replace("（", "(").replace("）", ")").replace("　", " ")
    t = re.sub(r"\s+", "", t)
    t = t.replace("%%p", "±").replace("%%P", "±")
    return t


def to_num(s: str) -> float | None:
    """把标高文字转成数。`%%P0.000`→0.0，`+3.000`→3.0，非数字返回 None。"""
    t = norm(s)
    if not t:
        return None
    t = t.replace("±", "").replace("+", "")
    if t in ("", "-", "—"):
        return 0.0
    m = NUM_RE.match(t)
    if not m:
        return None
    try:
        return float(t)
    except ValueError:
        return None


def dedup(texts: list[dict]) -> list[dict]:
    """同一文字同坐标会重复出现（块被多次插入或读取重复），去重。"""
    seen = set()
    out = []
    for t in texts:
        key = (norm(t.get("text")), round(float(t.get("x") or 0), 1),
               round(float(t.get("y") or 0), 1))
        if key in seen:
            continue
        seen.add(key)
        out.append(t)
    return out


def median(vals: list[float]) -> float:
    v = sorted(vals)
    if not v:
        return 0.0
    n = len(v)
    return v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2.0


def row_pitch(texts: list[dict]) -> float:
    """估算行距：相邻不同 y 的中位间隔。无单位依赖（mm/m 都行）。"""
    ys = sorted({round(float(t.get("y") or 0), 1) for t in texts})
    gaps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1) if ys[i + 1] - ys[i] > 0]
    return median(gaps) if gaps else 0.0


def _header_kind(txt: str, cfg: dict) -> str | None:
    n = norm(txt).lower()
    n = re.sub(r"\((m|mm)\)$", "", n)
    hdr = cfg.get("header") or {}
    for kind in ("floor_no", "elev_arch", "elev_struct", "height", "elev_any", "concrete"):
        for alias in hdr.get(kind) or []:
            if n == norm(alias).lower():
                return kind
    return None


def header_candidates(texts: list[dict], cfg: dict, pitch: float) -> list[list[dict]]:
    """枚举候选表头组。

    不能只用「全图行距」做 y 容差——层高表的表头未必齐平（合并单元格会让
    「砼强度等级」高出几百），而全图行距常被标注文字拉低到几十。所以用几档
    由紧到松的容差各聚一次，把所有可能的分组都交出去，由“能不能解析出楼层”来挑。
    """
    cand = []
    for t in texts:
        k = _header_kind(t.get("text"), cfg)
        if k:
            cand.append({"kind": k, "x": float(t["x"]), "y": float(t["y"]),
                         "text": str(t["text"]).strip()})
    if not cand:
        return []
    cand.sort(key=lambda d: d["y"])
    base = pitch if pitch > 0 else 1.0
    seen: set[tuple] = set()
    groups: list[list[dict]] = []
    for mult in (0.6, 2.0, 6.0, 15.0):
        tol = base * mult
        cur: list[list[dict]] = []
        for c in cand:
            if cur and c["y"] - cur[-1][-1]["y"] <= tol:
                cur[-1].append(c)
            else:
                cur.append([c])
        for g in cur:
            if len(g) < 2:
                continue
            # 同 kind 只留一个（避免 '墙柱' 之类重复），按 x 排序
            uniq, used = [], set()
            for c in sorted(g, key=lambda d: d["x"]):
                if c["kind"] in used:
                    continue
                used.add(c["kind"])
                uniq.append(c)
            if len(uniq) < 2:
                continue
            key = tuple((c["kind"], round(c["x"], 1)) for c in uniq)
            if key in seen:
                continue
            seen.add(key)
            groups.append(uniq)
    groups.sort(key=lambda g: (len({c["kind"] for c in g}), len(g)), reverse=True)
    return groups


def find_header(texts: list[dict], cfg: dict, pitch: float) -> list[dict]:
    """兼容旧调用：返回第一个候选表头组。"""
    gs = header_candidates(texts, cfg, pitch)
    return gs[0] if gs else []


def _has_number(t: dict) -> bool:
    s = norm(t.get("text"))
    if not s:
        return False
    if to_num(s) is not None:
        return True
    if _pure_int(s) is not None:
        return True
    return bool(re.search(r"[CＣ]\d{2,3}", s))  # 混凝土等级 C35 之类


def _only_data_rows(cand: list[dict]) -> list[dict]:
    """按 y 聚行，丢掉不含数字的行（标题、旁注）。行容差用相邻 y 间隙中位数的 0.6 倍。"""
    if len(cand) < 2:
        return cand
    ys = sorted(float(t["y"]) for t in cand)
    gaps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1) if ys[i + 1] - ys[i] > 1e-6]
    if not gaps:
        return cand
    tol = median(gaps) * 0.6
    rows: list[list[dict]] = []
    for t in sorted(cand, key=lambda t: float(t["y"])):
        if rows and float(t["y"]) - float(rows[-1][-1]["y"]) <= tol:
            rows[-1].append(t)
        else:
            rows.append([t])
    keep = [t for row in rows if any(_has_number(x) for x in row) for t in row]
    return keep if keep else cand


def _x_clusters(texts: list[dict], tol: float) -> list[list[dict]]:
    """按 x 把文字聚成列簇（列内对齐方式不同、x 会有小幅偏移）。"""
    rows = sorted(texts, key=lambda t: float(t["x"]))
    out: list[list[dict]] = []
    for t in rows:
        if out and float(t["x"]) - float(out[-1][-1]["x"]) <= tol:
            out[-1].append(t)
        else:
            out.append([t])
    return out


def assign_columns(texts: list[dict], header: list[dict], pitch: float,
                   cfg: dict | None = None) -> dict:
    """把数据文字分到列。

    表头与数据的对齐方式不总一致（表头居中、数据右对齐或左对齐时 x 能差半个列宽），
    只按「离表头最近且在 45% 列距内」会把整列漂到相邻列（北塔「标高H」列整列落进
    「层号」列，层号就成了 -5.950、标高全空）。所以改成两步：
    ① 数据按 x 聚成列簇；② 簇数等于列数时按 x 顺序与表头一一对应（不依赖对齐），
    簇数不等时退回「簇中心→最近表头」的贪心匹配。
    """
    cfg = cfg if cfg is not None else load_rules()
    hdr = sorted(header, key=lambda h: float(h["x"]))
    cols: dict[str, list[dict]] = {}
    uniq, used = [], set()
    for h in hdr:
        if h["kind"] in used:
            continue
        used.add(h["kind"])
        uniq.append(h)
    hdr = uniq
    for h in hdr:
        cols[h["kind"]] = []
    if not hdr:
        return cols
    xs = [float(h["x"]) for h in hdr]
    gaps = [xs[i + 1] - xs[i] for i in range(len(xs) - 1) if xs[i + 1] > xs[i]]
    mingap = min(gaps) if gaps else (pitch * 2 if pitch > 0 else 1.0)
    tol = max(mingap * 0.45, 1e-6)
    # 只取表头横向范围内的数据文字（表头所在的 y 附近以外的都算候选，行聚类后面再筛）
    lo, hi = xs[0] - mingap * 2.2, xs[-1] + mingap * 2.2
    cand = []
    for t in texts:
        tx = float(t["x"])
        if not (lo <= tx <= hi):
            continue
        k = _header_kind(t.get("text"), cfg)
        if k is not None:
            continue  # 表头/组标题文字不算数据
        cand.append(t)
    # 先按 y 聚成行，只保留「含数字」的数据行：表头下方的组标题（「结构层楼面标高」
    # 「结构层高」）、旁注（「底部加强区」「裙房柱：C40」）会被当作数据簇，把列对齐带偏。
    cand = _only_data_rows(cand)
    clusters = _x_clusters(cand, tol)
    # 不含任何数字的簇是旁注（「底部加强部位」这类），会抢层号列；直接剔除
    clusters = [cl for cl in clusters if any(_has_number(t) for t in cl)]
    if len(clusters) == len(hdr):
        for h, cl in zip(hdr, clusters):
            cols[h["kind"]].extend(cl)
        return cols
    # 簇数不等：簇中心→最近表头贪心（每个表头只用一次）
    centers = []
    for cl in clusters:
        cx = sum(float(t["x"]) for t in cl) / len(cl)
        centers.append((cx, cl))
    pairs = sorted(((abs(cx - float(h["x"])), ci, hi) for ci, (cx, _) in enumerate(centers)
                    for hi, h in enumerate(hdr) if abs(cx - float(h["x"])) <= mingap * 1.2))
    used_c, used_h = set(), set()
    for d, ci, hi in pairs:
        if ci in used_c or hi in used_h:
            continue
        used_c.add(ci)
        used_h.add(hi)
        cols[hdr[hi]["kind"]].extend(centers[ci][1])
    return cols


def cluster_rows(cols: dict, pitch: float) -> list[float]:
    """由标高/层高列的 y 聚成行。容差取这些 y 自身间隙的中位数，不用全图行距。"""
    ys = []
    for k in ("elev_struct", "elev_arch", "elev_any", "height"):
        for t in cols.get(k) or []:
            ys.append(float(t["y"]))
    ys = sorted(set(round(y, 1) for y in ys))
    if not ys:
        return []
    gaps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1) if ys[i + 1] - ys[i] > 0]
    tol = max(median(gaps) * 0.6 if gaps else pitch * 0.6, 1e-6)
    rows: list[list[float]] = [[ys[0]]]
    for y in ys[1:]:
        if y - rows[-1][-1] <= tol:
            rows[-1].append(y)
        else:
            rows.append([y])
    return [sum(r) / len(r) for r in rows]


def pick(col: list[dict], y: float, tol: float) -> dict | None:
    best, bd = None, None
    for t in col:
        d = abs(float(t["y"]) - y)
        if d <= tol and (bd is None or d < bd):
            best, bd = t, d
    return best


def _pure_int(s: str) -> int | None:
    """只认纯整数层号（'4'、'-1'）。'4.000'、'@L' 都不算。"""
    t = norm(s)
    if not t:
        return None
    neg = t[0] == "-"
    core = t[1:] if t[0] in "+-" else t
    if not core or not core.isdigit():
        return None
    return -int(core) if neg else int(core)


def _num_to_name(v: int) -> str:
    if v < 0:
        return f"B{abs(v)}"
    return "1F" if v == 0 else f"{v}F"


def infer_names(names_raw: list[str], elevs: list[float | None],
                archs: list[float | None] | None = None) -> tuple[list[str], list[str]]:
    """层名：图上可读就抄图上的；读不出来按「同侧可读层号锚点 + 行序」推。

    两个坑：
    - 只按标高推会漏掉夹层、基础顶这类行，推出来的序号和图上的对不上；
    - 层号在 ±0 处断档（-1 之后直接是 1），线性推算不能跨过这条线。
    所以先按标高把行分成地上/地下两侧，各自用可读层号做锚点推。
    """
    n = len(names_raw)
    archs = archs or [None] * n
    side: list[str | None] = []
    for i in range(n):
        z = archs[i] if archs[i] is not None else elevs[i]
        side.append("b" if (z is not None and z < -0.05) else ("a" if z is not None else None))

    anchors: dict[int, int] = {}
    for i, raw in enumerate(names_raw):
        v = _pure_int(raw)
        if v is not None:
            anchors[i] = v

    out, src = [], []
    for i, raw in enumerate(names_raw):
        nrm = norm(raw)
        if i in anchors:
            out.append(_num_to_name(anchors[i]))
            src.append("drawing_no")
            continue
        if nrm and _looks_like_floor_label(nrm):
            out.append(nrm)
            src.append("drawing_label")
            continue
        s = side[i]
        if s is None:
            out.append("?")
            src.append("unknown")
            continue
        pos_same = [j for j in range(n) if side[j] == s]
        idx = pos_same.index(i)
        same_anchor = [k for k in anchors if side[k] == s]
        if same_anchor:
            k = min(same_anchor, key=lambda k: abs(k - i))
            delta = idx - pos_same.index(k)
            out.append(_num_to_name(anchors[k] + delta))
            src.append("inferred_from_anchor")
        elif s == "b":
            out.append(f"B{len(pos_same) - idx}")
            src.append("inferred_from_elevation")
        else:
            out.append(f"{idx + 1}F")
            src.append("inferred_from_elevation")
    return out, src


def _looks_like_floor_label(s: str) -> bool:
    return any(k in s for k in ("层", "屋面", "屋顶", "机房", "地下", "首层", "标准"))


def parse_table(texts: list[dict], cfg: dict) -> dict:
    """枚举候选表头组，挑第一组能解析出 ≥2 行的。

    只看「列头最全」会挑错：一张图里常有暗柱表、钢筋表也带「层号/标高」列头，
    而真正的层高表表头因为合并单元格不齐平。用「能不能读出楼层」当判据最稳。
    """
    pitch = row_pitch(texts)
    groups = header_candidates(texts, cfg, pitch)
    if not groups:
        return {"ok": False, "reason": "未找到「层号/建筑标高/结构标高/层高」表头，无法定位列"}

    reasons = []
    for header in groups:
        res = _parse_with_header(texts, header, pitch, cfg)
        if res.get("ok") and res.get("row_count", 0) >= 2:
            return res
        reasons.append(res.get("reason") or f"只读出 {res.get('row_count', 0)} 行")
    return {"ok": False,
            "reason": f"试了 {len(groups)} 组候选表头，都没能读出完整的楼层行：" + "；".join(reasons[:3])}


def _pick_ladder(rows_y: list[float], header_y: float) -> list[float]:
    """从表头往一侧取「间距均匀的连续梯段」。

    同一 x 道上常有别的表（详图里的桩基表、钢筋表），只按 x 归列会把它们混进来，
    于是标高出现 750 → 500 这种跳变。楼层是等间距的一摞，取最长等距段即可。
    """
    if not rows_y:
        return []
    above = [y for y in rows_y if y >= header_y]
    below = [y for y in rows_y if y < header_y]
    side = above if len(above) >= len(below) else below
    side = sorted(side)
    if len(side) < 3:
        return side
    gaps = [side[i + 1] - side[i] for i in range(len(side) - 1)]
    med = median([g for g in gaps if g > 0]) or 1.0
    best, cur = [0], [0]
    for i, g in enumerate(gaps):
        if 0.25 * med <= g <= 3.0 * med:
            cur.append(i + 1)
        else:
            if len(cur) > len(best):
                best = cur
            cur = [i + 1]
    if len(cur) > len(best):
        best = cur
    return [side[i] for i in best]


def _parse_with_header(texts: list[dict], header: list[dict], pitch: float, cfg: dict) -> dict:
    cols = assign_columns(texts, header, pitch, cfg)
    rows_y = cluster_rows(cols, pitch)
    if not rows_y:
        return {"ok": False, "row_count": 0, "reason": "表头定位到了，但列内没有数值行"}
    header_y = median([h["y"] for h in header])
    rows_y = _pick_ladder(rows_y, header_y)
    if not rows_y:
        return {"ok": False, "row_count": 0, "reason": "表头定位到了，但列内没有连续楼层行"}
    gaps = [rows_y[i + 1] - rows_y[i] for i in range(len(rows_y) - 1) if rows_y[i + 1] > rows_y[i]]
    ytol = max(median(gaps) * 0.6 if gaps else pitch * 0.6, 1e-6)

    recs = []
    for y in rows_y:
        rec = {}
        for k in ("floor_no", "elev_arch", "elev_struct", "elev_any", "height"):
            tt = pick(cols.get(k) or [], y, ytol)
            rec[k] = str(tt.get("text")).strip() if tt else ""
        rec["_y"] = y
        recs.append(rec)

    # 只保留楼层行：有数字标高、或写着整数层号（「基顶」这种标高是文字、
    # 但层号 -3 明确，仍是一层，不能丢）、或写了层高。
    recs = [r for r in recs
            if to_num(r["elev_struct"]) is not None or to_num(r["elev_arch"]) is not None
            or to_num(r["elev_any"]) is not None or _pure_int(r["floor_no"]) is not None
            or to_num(r["height"]) is not None]
    if not recs:
        return {"ok": False, "reason": "找到了表头与列，但所有行的标高都读不成数字"}

    recs.sort(key=lambda r: r["_y"])          # 图上是自下而上，标高随 y 增大

    elev_s = [to_num(r["elev_struct"]) if to_num(r["elev_struct"]) is not None
              else to_num(r["elev_any"]) for r in recs]
    elev_a = [to_num(r["elev_arch"]) for r in recs]
    heights = [to_num(r["height"]) for r in recs]

    # 单位自检：层高按米记一般 2~6；若普遍 >20 说明图上是毫米
    scale = 1.0
    hs = [h for h in heights if h]
    if hs and median(hs) > 20:
        scale = 0.001

    # 结构校验（放在单位换算之后，否则毫米图会被当成 2950 米）：楼层标高必须随行
    # 单调递增、且不重复。这条挡住「楼号+标高」这类旁表——它们也带「层号/标高」
    # 列头，数字却跳来跳去（14# 就撞过）。
    _zs = [z * scale for z in (s_ if s_ is not None else a_
                               for s_, a_ in zip(elev_s, elev_a)) if z is not None]
    for a, b in zip(_zs, _zs[1:]):
        if b - a < -0.6 or b - a > 20:
            return {"ok": False, "row_count": 0,
                    "reason": f"标高不随楼层递增（{a:.2f} → {b:.2f}），不像层高表"}
    if len(_zs) >= 3 and len({round(z, 2) for z in _zs}) < len(_zs) * 0.7:
        return {"ok": False, "row_count": 0, "reason": "标高大量重复，不像层高表"}

    # 结构标高优先；写着「基础顶」这类非数字时用建筑标高兜底，否则这一行会被推成「?」
    elev_main = []
    for s_, a_ in zip(elev_s, elev_a):
        z = s_ if s_ is not None else a_
        elev_main.append(None if z is None else round(z * scale, 3))
    names, nsrc = infer_names([r["floor_no"] for r in recs], elev_main,
                              [None if z is None else round(z * scale, 3) for z in elev_a])

    floors = []
    for i, r in enumerate(recs):
        h = heights[i]
        floors.append({
            "name": names[i],
            "name_source": nsrc[i],
            "raw_no": r["floor_no"] or None,
            "elev_m": elev_main[i],
            "elev_struct_m": None if elev_s[i] is None else round(elev_s[i] * scale, 3),
            "elev_arch_m": None if elev_a[i] is None else round(elev_a[i] * scale, 3),
            "height_m": None if h is None else round(h * scale, 3),
            "height_source": None if h is None else "drawing",
        })

    # 层高交叉校验：本层—上层标高差 vs 本层行层高列。
    # 层高表惯例是「某行的层高 = 上一层标高 − 本层标高」（本层净高），所以拿 h[i] 对
    # elev[i+1]-elev[i]（拿 h[i] 对 elev[i]-elev[i-1] 会整体错一位）。最后一行的层高
    # 没有上一行可比，只保留不校验。
    # 不等且差异悬殊（层高列 < 0.6 倍或 > 1.6 倍标高差）时，判为层高列读错列/错位
    # （南塔 2F 读到夹层文字 2.0，而真实层高 6.000），按标高差校正并留痕，不静默改数。
    checks = []
    for i in range(0, len(floors) - 1):
        a, b = floors[i]["elev_m"], floors[i + 1]["elev_m"]
        h = floors[i]["height_m"]
        if a is None or b is None or h is None:
            continue
        diff = round(b - a, 3)
        if abs(diff - h) > 0.15:
            item = {"floor": floors[i]["name"], "elev_diff_m": diff, "height_m": h}
            if h > 0 and diff > 0 and (h < 0.6 * diff or h > 1.6 * diff):
                floors[i]["height_raw_m"] = h
                floors[i]["height_m"] = diff
                floors[i]["height_source"] = "elev_diff"
                item["corrected_to_m"] = diff
            checks.append(item)

    noisy = sum(1 for f in floors if str(f["name_source"]).startswith("inferred"))
    return {
        "ok": True,
        "header": {h["kind"]: {"x": round(h["x"], 1), "y": round(h["y"], 1),
                               "text": h["text"]} for h in header},
        "units": "mm" if scale != 1.0 else "m",
        "row_count": len(floors),
        "floors": floors,
        "height_checks": checks,
        "name_inferred_count": noisy,
        "name_unreadable": noisy > 0,
    }


def collect(detail: dict, cfg: dict) -> tuple[list[dict], list[str]]:
    notes: list[str] = []
    texts = dedup(list(detail.get("text_records") or []))
    kws = [k for k in (cfg.get("layer_keywords") or []) if k]
    cand = [t for t in texts if any(k in str(t.get("layer") or "") for k in kws)]
    if not cand:
        # 图层名不叫层高表时，退一步：全图找「层号 + 层高/标高」表头。
        # 注意候选集必须是全图文字——只拿表头文字进解析，数据行根本没进来，
        # 必然报「列内没有数值行」（14# 报审版就是这样漏掉的）。
        has_header = any(_header_kind(t.get("text"), cfg) for t in texts)
        if not has_header:
            layers = [str(x) for x in (detail.get("layers") or [])]
            inside = [l for l in layers if any(k in l for k in kws)]
            if inside:
                notes.append(f"图层表里有 {'、'.join(inside[:3])}，但文字全在块定义内、没被读出来 —— "
                             "层高表画成了块。需要时用 --with-block-expand 重扫，或直接看图纸。")
            else:
                notes.append("图层表里没有「层高表」，文字里也没有「层号/建筑标高/层高」表头。"
                             "总图、平面图通常不含层高表——需要楼层数据时请给结构图的「层高表」页。")
            return [], notes
        cand = texts
        notes.append("图层名不含「层高表」，按表头文字（层号/建筑标高/层高）定位，已识别到。")

    tables = []
    body = cand
    res = parse_table(body, cfg)
    if res.get("ok"):
        tables.append(res)
    else:
        notes.append(f"层高表文字 {len(body)} 条，但解析失败：{res.get('reason')}")
    return tables, notes


def render_md(res: dict, cfg: dict, src: str) -> str:
    L = ["# 楼层表（结构图层高表）", ""]
    disc = (cfg.get("wording") or {}).get("disclaimer", "")
    if disc:
        L += [f"> {disc}", ""]
    L += [f"> 源：`{Path(src).name}`", ""]

    tabs = res.get("tables") or []
    if not tabs:
        L += ["**未读到层高表。**", ""]
        for n in res.get("notes") or []:
            L += [f"- {n}"]
        L.append("")
        absent = any(str(n).startswith("图层表里没有") for n in (res.get("notes") or []))
        if absent:
            L.append("本图确实没有层高表（不是读失败）。要按楼层分段时，换结构图的「层高表」页重跑；"
                     "或手工写 `{\"floors\":[{\"name\":\"1F\",\"elev_m\":0.0}]}` 用 `--elevation` 并入。")
        else:
            L.append("这不是「图上没有层高表」，而是本次没读到。可换 `cad_scan --with-block-expand` 重扫，"
                     "或直接按图纸人工填 `{\"floors\":[{\"name\":\"1F\",\"elev_m\":0.0}]}` 供 `--elevation` 使用。")
        return "\n".join(L)

    for ti, t in enumerate(tabs, 1):
        if len(tabs) > 1:
            L += [f"## 表 {ti}", ""]
        L.append(f"- 行数：**{t['row_count']}**（单位：{t['units']}）")
        if t.get("name_unreadable"):
            L.append(f"- ⚠ 层号列有 {t['name_inferred_count']} 行读不出文字（字体编码问题），"
                     "这些行的层名**按标高推序**，见「来源」列")
        L.append("")
        L.append("| 层 | 结构标高 m | 建筑标高 m | 层高 m | 图上层号 | 层名来源 |")
        L.append("|---|---|---|---|---|---|")
        for f in t["floors"]:
            def g(v):
                return "—" if v is None else f"{v:.3f}"
            srcmap = {"drawing_no": "图上层号", "drawing_label": "图上标注",
                      "inferred_from_anchor": "**按层号锚点推**",
                      "inferred_from_elevation": "**按标高推**", "unknown": "?"}
            L.append(f"| {f['name']} | {g(f['elev_struct_m'])} | {g(f['elev_arch_m'])} | "
                     f"{g(f['height_m'])} | {f['raw_no'] or '—'} | "
                     f"{srcmap.get(f['name_source'], f['name_source'])} |")
        L.append("")
        ch = t.get("height_checks") or []
        if ch:
            L.append("**层高与相邻标高差不一致的行（夹层/错层、或层高列读错）：**")
            L.append("")
            for c in ch[:8]:
                extra = (f" → 已按标高差校正为 {c['corrected_to_m']:.3f} m（原读 {c['height_m']:.3f}）"
                         if c.get("corrected_to_m") is not None else "（保留图面值，请人工复核）")
                L.append(f"- {c['floor']}：上下标高差 {c['elev_diff_m']:.3f} m，"
                         f"层高列写 {c['height_m']:.3f} m{extra}")
            L.append("")
        else:
            L.append("*层高列与相邻标高差一致（误差 ≤0.15 m）。*")
            L.append("")

    fl = res.get("floors") or []
    if fl:
        L.append("## 供下游使用")
        L.append("")
        L.append("工期计划按楼层分段时，一条记录即一层：")
        L.append("")
        L.append("```json")
        L.append(json.dumps({"floors": [{"name": f["name"], "elev_m": f["elev_m"],
                                        "height_m": f["height_m"]} for f in fl]},
                            ensure_ascii=False)[:1200])
        L.append("```")
        L.append("")
        L.append("也可直接：`cad_construction_joint.sh <detail.json> --elevation <本文件>.json`")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description="从结构图层高表提取楼层表")
    ap.add_argument("detail", help="cad_scan 产出的 detail JSON")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--prefix", default="")
    ap.add_argument("--blocks-json", default="",
                    help="块展开文本 JSON（geometry-blocks/v1，含 text_records）："
                         "detail 模型空间无层高表时（层高表画在块定义内）用它补读")
    ap.add_argument("--roi", default="",
                    help="限定文本框 x0,y0,x1,y1：同一张图里有多处层高表（多图幅重复块、"
                         "主楼/裙楼表）时只解析该区域")
    args = ap.parse_args()

    def _clip(d: dict) -> dict:
        if not args.roi:
            return d
        x0, y0, x1, y1 = (float(v) for v in args.roi.split(","))
        recs = [t for t in (d.get("text_records") or [])
                if x0 <= float(t.get("x") or 0) <= x1 and y0 <= float(t.get("y") or 0) <= y1]
        return dict(d, text_records=recs)

    p = Path(args.detail)
    detail = _clip(json.loads(p.read_text(encoding="utf-8")))
    cfg = load_rules()

    tables, notes = collect(detail, cfg)
    # 块定义内的层高表（南塔结构图：主楼层高/裙楼层高画在块里，模型空间没有文字）
    if not tables and args.blocks_json:
        bp = Path(args.blocks_json)
        if bp.is_file():
            bd = _clip(json.loads(bp.read_text(encoding="utf-8")))
            t2, n2 = collect(bd, cfg)
            if t2:
                tables, notes = t2, ["层高表画在块定义内，模型空间没有；由块展开文本补读（--blocks-json）"] + n2
            else:
                notes = notes + [f"块展开文本（{bp.name}）也没解析出层高表：" + "；".join(n2[:2])]
    srcs = detail.get("source_paths") or []
    src = srcs[0] if isinstance(srcs, list) and srcs else str(detail.get("source_path") or p)

    res = {
        "schema": "cad-floor-table/1",
        "source_path": src,
        "final_quantity": False,
        "tables": tables,
        "floors": tables[0]["floors"] if tables else [],
        "notes": notes,
        "wording_disclaimer": (cfg.get("wording") or {}).get("disclaimer", ""),
    }

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = (args.prefix + "." if args.prefix else "") + "floor-table"
    (out / f"{stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    (out / f"{stem}.md").write_text(render_md(res, cfg, src) + "\n", encoding="utf-8")
    if res["floors"]:
        with (out / f"{stem}.csv").open("w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["层", "结构标高_m", "建筑标高_m", "层高_m", "图上层号", "层名来源"])
            for f in res["floors"]:
                w.writerow([f["name"], f["elev_struct_m"], f["elev_arch_m"],
                            f["height_m"], f["raw_no"] or "", f["name_source"]])

    print(render_md(res, cfg, src))
    return 0 if res["floors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
