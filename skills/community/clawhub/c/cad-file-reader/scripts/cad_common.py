"""cad-file-reader 公共工具：多个脚本共用的纯函数。

只放确定等价的纯函数/输出辅助；各专业差异逻辑仍留在对应脚本。
"""
from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any


def compact(value: Any, limit: int = 240) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


COMMON_RULES_PATH = Path(__file__).resolve().parents[1] / "packs" / "_common.json"
_COMMON_CACHE: dict[str, Any] | None = None


def common_rules() -> dict[str, Any]:
    """读取 packs/_common.json（跨 pack 公共正则的唯一定义处），进程内缓存。"""
    global _COMMON_CACHE
    if _COMMON_CACHE is None:
        try:
            _COMMON_CACHE = json.loads(COMMON_RULES_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            _COMMON_CACHE = {}
    return _COMMON_CACHE


def common_pattern(key: str) -> str:
    """取公共正则。缺失就报错，不返回空串——空正则能匹配一切，比报错更危险。"""
    value = common_rules().get(key)
    if not value:
        raise KeyError(f"packs/_common.json 缺 {key}（路径：{COMMON_RULES_PATH}）")
    return str(value)


# 被吞掉的异常统一记账。原来全库 36 处 `except Exception: pass`，
# 出了问题只能在「结果不对」和「本来就没有」之间猜。现在每处都留痕：
# 首次出现写一行 stderr，之后只累加计数，避免逐行刷屏。
SWALLOWED: dict[str, dict[str, Any]] = {}


def swallow(where: str, exc: BaseException) -> None:
    """记录一次「降级而非失败」的异常。调用方随后按原逻辑继续跑。"""
    key = f"{where}|{type(exc).__name__}"
    rec = SWALLOWED.get(key)
    if rec is None:
        rec = SWALLOWED[key] = {"where": where, "type": type(exc).__name__,
                                "count": 0, "message": compact(str(exc), 120)}
        try:
            sys.stderr.write(f"[降级] {where}：{type(exc).__name__}: {rec['message']}\n")
        except (OSError, ValueError) as write_exc:
            # stderr 被关闭或编码不可写：记账照做，只把提示失败写进记录，不再抛
            rec["message"] = f"{rec['message']}（提示写不出去：{type(write_exc).__name__}）"
    rec["count"] += 1


def swallowed_report() -> list[dict[str, Any]]:
    """给输出端用：被跳过的位置与次数，按次数降序。"""
    return sorted((dict(rec) for rec in SWALLOWED.values()),
                  key=lambda r: (-r["count"], r["where"]))


def load_rules(path: Path) -> dict[str, Any]:
    """加载规则 JSON。

    合并顺序（后者覆盖前者，dict 递归一层、其余直接覆盖）：
      1. 顶层 ``extends`` 指向的公共规则（可写字符串或列表，支持多级继承）
      2. 本文件
      3. 同目录 ``rules/*.json`` 主题拆分文件

    ``extends`` 让「公共正则只有一处定义」这句话在数据里也是真的：
    pack 里写 ``"extends": "../_common.json"``，改 _common.json 就全 pack 生效，
    不需要再记「哪个 pack 忘了同步」。以 ``_`` 开头的顶层键视为注释，不参与合并。
    """
    if not path.exists():
        raise FileNotFoundError(f"识图规则不存在：{path}")
    rules = _load_rules_file(path)
    rules_dir = path.parent / "rules"
    if not rules_dir.is_dir():
        return rules
    for jf in sorted(rules_dir.glob("*.json")):
        try:
            part = _read_rule_file(jf)
        except (OSError, ValueError):
            continue
        rules = _merge_rules(rules, part)
    return rules


_EXTENDS_MAX_DEPTH = 8


def _read_rule_file(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"规则文件须为 JSON 对象：{path}")
    return data


def _merge_rules(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    """同名 dict 浅合并一层，list/标量直接覆盖；``_`` 开头的键当注释跳过。"""
    out = dict(base)
    for key, val in extra.items():
        if key.startswith("_"):
            continue
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            merged = dict(out[key])
            merged.update(val)
            out[key] = merged
        else:
            out[key] = val
    return out


def _extends_targets(raw: Any, here: Path) -> list[Path]:
    """把 extends 声明解析成文件路径。相对路径依次按「本文件目录 / 上两级 / 上两级+packs」找。"""
    items = raw if isinstance(raw, list) else [raw]
    targets: list[Path] = []
    for item in items:
        if not isinstance(item, str) or not item.strip():
            continue
        cand = Path(item.strip())
        if cand.is_absolute():
            targets.append(cand)
            continue
        for base in (here.parent, here.parent.parent, here.parent.parent / "packs"):
            probe = (base / cand).resolve()
            if probe.is_file():
                targets.append(probe)
                break
        else:
            # 声明了却找不到，必须报错：静默跳过等于把「继承」变成「没继承」，
            # 而缺键的下游会退回到各自硬编码的旧正则——正是要消除的分叉。
            raise FileNotFoundError(f"{here} 的 extends 指向不存在的文件：{item}")
    return targets


def _load_rules_file(path: Path, depth: int = 0, chain: tuple[Path, ...] = ()) -> dict[str, Any]:
    resolved = path.resolve()
    if resolved in chain:
        raise ValueError("规则 extends 循环：" + " → ".join(str(p) for p in chain + (resolved,)))
    if depth > _EXTENDS_MAX_DEPTH:
        raise ValueError(f"规则 extends 超过 {_EXTENDS_MAX_DEPTH} 层：{resolved}")
    data = _read_rule_file(resolved)
    merged: dict[str, Any] = {}
    for target in _extends_targets(data.get("extends"), resolved):
        merged = _merge_rules(merged, _load_rules_file(target, depth + 1, chain + (resolved,)))
    merged = _merge_rules(merged, data)
    merged.pop("extends", None)
    return merged


def pattern_hit(value: str, pattern: Any) -> bool:
    """短 ASCII 代号按边界匹配，避免 AL 误命中 VALVE 等普通单词。"""
    token = str(pattern).upper()
    if re.fullmatch(r"[A-Z]{1,3}", token):
        if re.search(rf"(?<![A-Z0-9]){re.escape(token)}(?![A-Z0-9])", value):
            return True
        return bool(re.search(rf"(?<![A-Z0-9]){re.escape(token)}\d", value))
    return token in value


def match_rule(text: Any, rules: list[dict[str, Any]], key: str) -> tuple[str, dict[str, Any], str]:
    value = compact(text).upper()
    for rule in rules:
        for pattern in rule.get("patterns") or []:
            if pattern_hit(value, pattern):
                return str(rule.get(key) or ""), rule, str(pattern)
    return "", {}, ""


def segment_length(seg: list[Any] | tuple[Any, ...]) -> float:
    try:
        return math.hypot(float(seg[2]) - float(seg[0]), float(seg[3]) - float(seg[1]))
    except (TypeError, ValueError):
        return 0.0


def polyline_area(points: Any, bulges: Any = None, closed: bool = True) -> float | None:
    """多段线面积（图纸单位²）。支持 LWPOLYLINE 的 bulge 圆弧段。

    纯鞋带公式只认折线：把带 bulge 的圆角、圆弧墙、圆形构件算成内接多边形，
    面积偏小且偏得没规律。这里对每段的弓形面积做带符号累加：

        θ = 4·atan(bulge)   （圆心角，bulge>0 逆时针）
        弓形面积 = r²(θ − sin θ) / 2

    有符号累加的好处是不用先判顶点顺逆时针：多边形整体取绝对值即可，
    内凹的圆弧（bulge<0）会自动扣掉。
    """
    if not isinstance(points, (list, tuple)) or len(points) < 2:
        return None
    pts: list[tuple[float, float]] = []
    for point in points:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            return None
        try:
            pts.append((float(point[0]), float(point[1])))
        except (TypeError, ValueError):
            return None
    bl = [0.0] * len(pts)
    if isinstance(bulges, (list, tuple)):
        for i, b in enumerate(bulges[: len(pts)]):
            try:
                bl[i] = float(b or 0.0)
            except (TypeError, ValueError):
                bl[i] = 0.0
    if closed and len(pts) >= 2 and pts[0] == pts[-1]:
        # 显式闭合点（首尾同点）去掉，否则会多出一条零长边，弓形重复计算
        pts.pop()
        bl = bl[: len(pts)]
    n = len(pts)
    if n < 3 and not any(bl):
        return None
    pairs = [(i, i + 1) for i in range(n - 1)]
    if closed:
        pairs.append((n - 1, 0))
    double_area = 0.0
    for i, j in pairs:
        x1, y1 = pts[i]
        x2, y2 = pts[j]
        double_area += x1 * y2 - x2 * y1
        b = bl[i] if i < len(bl) else 0.0
        if not b:
            continue
        chord = math.hypot(x2 - x1, y2 - y1)
        if chord <= 0:
            continue
        theta = 4.0 * math.atan(b)
        half = math.sin(theta / 2.0)
        if abs(half) < 1e-12:
            continue
        radius = chord / (2.0 * half)
        # 符号取 (sinθ − θ) 而非 (θ − sinθ)：鞋带公式算的是弦围成的多边形，
        # 外凸弧相对弦多出弓形、内凹弧少掉弓形。逆时针多边形（有符号面积为正）里，
        # 外凸对应 θ<0，此时 sinθ−θ>0，正好是「加上」；内凹 θ>0 则为负。
        double_area += radius * radius * (math.sin(theta) - theta)
    return abs(double_area) / 2.0


def _psutil_rss_mb() -> int | None:
    """psutil 当前进程 RSS（MB）；不可用时返回 None（Windows 主路径）。"""
    try:
        import psutil
        return int(psutil.Process(os.getpid()).memory_info().rss / 1048576)
    except Exception:
        return None


def peak_rss_mb() -> int:
    """峰值 RSS（MB）：POSIX 用 resource 且按平台单位换算；Windows/阻断时用 psutil。"""
    if sys.platform != "win32":
        try:
            import resource
            rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            if sys.platform == "darwin":
                return int(rss / 1048576)
            if sys.platform.startswith("linux"):
                return int(rss / 1024)
        except Exception as exc:  # noqa: BLE001 - 记录后降级，走 psutil 兜底
            swallow("peak_rss_mb", exc)
    ps = _psutil_rss_mb()
    return ps if ps is not None else 0


def start_mem_guard(name: str = "cad内存闸", default_cap_mb: int = 4096) -> str:
    """挂 mem_guard 内存看门狗，返回状态串（on:<cap>MB / degraded / off / unavailable:...）。

    整档 ezdwg/ezdxf 解析会吃 GB 级内存，曾导致系统卡死；看门狗超限主动 SIGKILL 自己防整机死机。
    它原本只在底座自己的入口（read_cad / convert_dwg / cad_scan）里启动，下游算量 skill
    直接 import 底座 API 时不经过这些入口，看门狗就不在环里 —— 所以这里给下游一个统一挂载点。
    上限取 CAD_MEM_LIMIT_MB，与 cad_scan 同口径。
    """
    try:
        cap = int(os.environ.get("CAD_MEM_LIMIT_MB", str(default_cap_mb)) or 0)
    except ValueError:
        cap = default_cap_mb
    if cap <= 0:
        return "off"
    try:
        here = str(Path(__file__).resolve().parent)
        if here not in sys.path:
            sys.path.insert(0, here)
        import mem_guard
        t = mem_guard.start(cap, name=name)
        return ("on:%dMB" % cap) if t else "degraded"
    except Exception as exc:                      # 看门狗自身失败不应阻断主流程
        return "unavailable:%s" % exc


def file_name(data: dict[str, Any], value: Any) -> str:
    if isinstance(value, dict):
        return compact(value.get("name") or value.get("path"))
    files = data.get("files") or []
    if isinstance(value, int) and 0 <= value < len(files):
        item = files[value]
        return compact(item.get("name") or item.get("path")) if isinstance(item, dict) else compact(item)
    return compact(value)


# --------------------------------------------------------------- 高程点识别（三专业共用）
#
# 为什么要收到公共模块：cad_elevation / cad_survey / cad_earthwork 三个脚本原先各写了一份
# 「高程点在哪、z 算不算高程」的判断，口径一改就得改三处，改漏一处就出真错误。
# 实测踩过的两记（都在真图上暴露）：
#   ① B5 土石分界图：180 个 POINT 挂在 `ZDH`（占地户）图层，z 82.9~94.2；图上另有 4 个
#      「49.40 / 49.65」被当成高程注记，于是这 180 个点被一票否决——可那 4 个数其实是
#      **图廓坐标的公里写法**（图廓角点 61750 / 49400 写成 61.75 / 49.40），根本不是标高。
#   ② 舜华路方格网：高程全在 GC200 符号块的**插入点 z** 与邻近注记里，POINT 一个没有，
#      只看 POINT 就报「图上没有地形信息」。
# 所以这里把三条通道（POINT.z / 符号块插入点 z / 块+注记）放在一起判，并加两道护栏：
# 图框类图层上的数字不当高程注记；注记样本不足时改用「z 随位置连续变化」自证，不硬否决。

ELEV_NUM_RE = re.compile(r"^\d{1,3}\.\d{2,3}$")
# 图框/图廓/图签上的数字是坐标与图号，量级常与高程撞车（61750→61.75 看着就像标高 61.75）
FRAME_LAYER_RE = re.compile(r"图框|图廓|图签|标题栏|^tk\b|^tk[-_]?\d|^frame$|^border$", re.I)


def label_plausibility(vals: list[float], min_count: int = 20,
                       max_mad_ratio: float = 0.5, band_mad: float = 8.0) -> dict[str, Any]:
    """这批「长得像高程」的数字，到底是不是高程？

    高程注记有个硬指纹：**同一场地的标高一定挤在窄带里**。实测四份真图——
    舜华路 101.45~109.87（MAD/中位 0.01）、B5 82.91~98.97（0.03）、华山 21.45~32.61（0.08）；
    而济南 S3 横断图 349 个「x.xx」数字铺满 0.06~968.08（MAD/中位 0.97），
    那是填挖高度、断面积、宽度全被当成标高收进来了——图上根本没有高程注记。

    判据只用离散度，不设量级上下限：山地标高 1000+ 一样能过，量级砍会误杀真高程。
    返回 plausible=None 表示样本太少判不了（不当成可用）。
    """
    vals = sorted(v for v in vals if v is not None)
    if len(vals) < min_count:
        return {"count": len(vals), "plausible": None, "reason": f"只有 {len(vals)} 个，样本不足不判"}
    med = vals[len(vals) // 2]
    mad = sorted(abs(v - med) for v in vals)[len(vals) // 2]
    ratio = (mad / med) if med > 0 else 9.0
    band = max(mad * band_mad, 5.0)
    lo, hi = med - band, med + band
    outliers = [v for v in vals if v < lo or v > hi]
    ok = ratio <= max_mad_ratio
    return {
        "count": len(vals),
        "median": round(med, 3),
        "mad": round(mad, 3),
        "mad_ratio": round(ratio, 3),
        "band": [round(lo, 2), round(hi, 2)],
        "outliers": len(outliers),
        "outlier_samples": outliers[:8],
        "plausible": ok,
        "reason": (f"{len(vals)} 个标注集中在 {lo:.1f}~{hi:.1f}（MAD/中位 {ratio:.2f}），像高程注记"
                   if ok else
                   f"{len(vals)} 个标注铺满 {vals[0]:.2f}~{vals[-1]:.2f}（MAD/中位 {ratio:.2f}），"
                   f"离散度太大——同图上的尺寸、面积、宽度混进来了，不当高程用"),
    }


def elev_labels(texts: list[dict[str, Any]], rules: dict[str, Any] | None = None,
                exclude_frame: bool = True) -> dict[str, Any]:
    """收图上「长得像高程」的注记，并把图框类图层上的坐标数字剔出去。

    返回 {"labels": [(v, x, y, layer)], "excluded_frame": n, "pattern": ...}
    """
    rules = rules or {}
    pat = rules.get("elev_label_pattern") or r"^\d{1,3}\.\d{2,3}$"
    try:
        num_re = re.compile(pat)
    except re.error:
        num_re = ELEV_NUM_RE
    labels, dropped = [], 0
    for t in texts or []:
        s = str(t.get("text") or "").strip()
        if not num_re.match(s):
            continue
        layer = str(t.get("layer") or "")
        if exclude_frame and FRAME_LAYER_RE.search(layer):
            dropped += 1
            continue
        try:
            v = float(s)
            x, y = float(t["x"]), float(t["y"])
        except Exception:
            continue
        # 高程注记不会是 0（0.00 多是桩号/坐标残片），负高程在此类工程里罕见
        if v > 0.05:
            labels.append((v, x, y, layer))
    return {"labels": labels, "excluded_frame": dropped, "pattern": pat,
            "stats": label_plausibility([l[0] for l in labels])}


def surface_autocorr(points: Any, sample: int = 400, max_ratio: float = 0.6) -> dict[str, Any]:
    """z 是不是「随位置连续变化」——这是判高程点云的最后一招，不依赖任何注记。

    真曲面有个指纹：相邻点的 z 差远小于随机配对的 z 差。实测三份真图——
    舜华路方格网（块插入点 z）0.50 / 2.28、B5 土石分界 0.18 / 2.55、华山土方 0.49 / 1.60，
    比值 0.07~0.30；反过来，z 若是图元厚度、块内绘制偏移这类杂量，邻点不会比随机更接近（比值≈1）。
    只在注记样本不足、无法交叉验证时才用它，且只作为「可用/不可用」的一档，不当精度的证据。
    """
    pts: list[tuple[float, float, float]] = []
    for p in points or []:
        try:
            if isinstance(p, dict):
                pts.append((float(p["x"]), float(p["y"]), float(p["z"])))
            else:
                pts.append((float(p[0]), float(p[1]), float(p[2])))
        except Exception:
            continue
    n = len(pts)
    if n < 30:
        return {"checked": n, "is_surface": None, "ratio": None,
                "reason": f"只有 {n} 个点（<30），不做曲面自检"}
    if n > sample:
        step = n / float(sample)
        pts = [pts[min(n - 1, int(i * step))] for i in range(sample)]
    m = len(pts)
    nb: list[float] = []
    for i in range(m):
        px, py, pz = pts[i]
        best_d, best_j = None, None
        for j in range(m):
            if i == j:
                continue
            qx, qy, _ = pts[j]
            d = (qx - px) ** 2 + (qy - py) ** 2
            if best_d is None or d < best_d:
                best_d, best_j = d, j
        if best_j is not None:
            nb.append(abs(pts[best_j][2] - pz))
    # 确定性伪随机配对（不用 random，保证同一份图每次结论一样）
    rnd = [abs(pts[k][2] - pts[(k * 37 + 11) % m][2]) for k in range(m)]
    nb.sort()
    rnd.sort()
    med_nb = nb[len(nb) // 2]
    med_rnd = rnd[len(rnd) // 2]
    ratio = 0.0 if med_rnd <= 1e-9 else med_nb / med_rnd
    ok = ratio <= max_ratio
    return {
        "checked": m, "neighbor_median": round(med_nb, 3), "random_median": round(med_rnd, 3),
        "ratio": round(ratio, 3), "is_surface": ok,
        "reason": (f"相邻点 z 差中位 {med_nb:.2f}，随机配对 {med_rnd:.2f}，比值 {ratio:.2f}"
                   + ("（远小于 1，z 随位置连续变化 = 曲面）" if ok else
                      "（与随机相当，z 不随位置变化，不是地形）")),
    }


POINT_DEDUPE_TOL = 0.1
"""同一个点被两种载体各解一次时判为重复的距离容差（图纸单位）。

三个入口（cad_elevation / cad_survey / cad_coords）必须用同一个键函数，
否则同一张图会报出三个点数——实测华山土方图 3052 / 3058 / 3066 三个数对不上。
"""


def xy_key(x: float, y: float, tol: float = POINT_DEDUPE_TOL) -> tuple[int, int]:
    """点位去重键：按 tol 分格取整。

    用 `round(v / tol)` 而不是 `round(v, 1)`：后者在 .05 这种进位边界上受浮点影响，
    同一对点在两个脚本里会落到不同的格里，去重结果差一两个点。
    """
    return (int(round(float(x) / tol)), int(round(float(y) / tol)))


def trim_residue(points: list[dict[str, Any]], ratio: float = 0.75) -> tuple[list[dict[str, Any]], int]:
    """剔掉"肯定不是图上点位"的块内定义残留（(0, 0)、(1.5, 0.7) 这类）。

    判据：离坐标中位超过 ratio 个跨度。中位落在测区中间，几万单位外的块原点必掉；
    正常点云周边上的点离中位最多半个跨度，不会被误伤。

    为什么不再用「网格聚簇 + 小簇当孤点删」：华山土方图 NE 角有 7 个真实边缘点，
    因为比场内 5 米格网稀疏、凑不成簇，被那条规则整批删掉，高程就从 3059 掉到 3052。
    坐标表默默少点是查不出来的，所以宁可留一个可疑点，也不删一个真点。
    """
    if len(points) < 20:
        return points, 0
    xs = sorted(float(p["x"]) for p in points)
    ys = sorted(float(p["y"]) for p in points)
    mx, my = xs[len(xs) // 2], ys[len(ys) // 2]
    span = max(xs[-1] - xs[0], ys[-1] - ys[0], 1.0)
    kept = [p for p in points
            if abs(float(p["x"]) - mx) <= span * ratio and abs(float(p["y"]) - my) <= span * ratio]
    if len(kept) < 20:
        return points, 0
    return kept, len(points) - len(kept)


def elevation_point_cloud(texts: list[dict[str, Any]], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    """高程点识别：POINT.z / 符号块插入点 z / 块+注记 三条通道一起判，并逐条给出采信理由。

    返回的 points 是 [(x, y, z, src)]，已去重、已剔块内定义残留；kind 为
    terrain-points（可用作原始地形）/ point-flat（点云存在但地面基本平）/ none（没有可用高程点）。
    """
    rules = rules or {}
    pt = rules.get("point_terrain") or {}
    pats = [re.compile(p) for p in (pt.get("block_patterns")
                                    or rules.get("elev_block_patterns")
                                    or [r"^GC", "高程", r"^BM", r"ELEV"])]
    layer_pat = re.compile(pt.get("layer_pattern")
                           or rules.get("elev_layer_pattern")
                           or r"gcd|高程|地形|dem|elev|等高|标高", re.I)
    rad = float(pt.get("label_radius") or rules.get("elev_label_radius") or 8.0)
    min_points = int(pt.get("min_points", 30))
    min_ratio = float(pt.get("min_nonzero_ratio", 0.8))
    min_distinct = int(pt.get("min_distinct_z", 5))
    agree_tol = float(pt.get("channel_agree_m", 3.0))
    auto_ratio = float(pt.get("surface_ratio_max", 0.6))
    residue_ratio = float(pt.get("residue_span_ratio", 0.75))

    lab = elev_labels(texts, rules)
    labels = lab["labels"]
    lab_vals = sorted(l[0] for l in labels)

    # --- 通道① POINT.z：图层名可信的直接收，其余留待验证
    trusted, untrusted = [], []
    for t in texts or []:
        if str(t.get("kind") or "") != "POINT":
            continue
        try:
            z = float(t.get("z"))
            x, y = float(t["x"]), float(t["y"])
        except Exception:
            continue
        if abs(z) < 1e-6:
            continue
        rec = {"x": x, "y": y, "z": z, "layer": str(t.get("layer") or "")}
        (trusted if layer_pat.search(rec["layer"]) else untrusted).append(rec)

    # --- 通道② 高程点符号块的**插入点 z**（舜华路：635 个 GC200 块，z 101.46~109.87）
    blocks, block_z = [], []
    for t in texts or []:
        if str(t.get("kind") or "") != "INSERT":
            continue
        name = str(t.get("block_name") or t.get("text") or "")
        if not name or not any(p.search(name) for p in pats):
            continue
        try:
            bx, by = float(t["x"]), float(t["y"])
        except Exception:
            continue
        bz = t.get("z")
        blocks.append((name, bx, by, bz))
        try:
            bz = float(bz)
        except Exception:
            bz = 0.0
        if abs(bz) > 1e-6:
            block_z.append({"x": bx, "y": by, "z": bz, "block": name})

    res: dict[str, Any] = {"channels": {}, "points": [], "kind": "none",
                           "labels": len(labels), "labels_excluded_frame": lab["excluded_frame"],
                           "verify": None}
    why: list[str] = []

    # --- 验证 POINT 里的「待验证」：注记够就用注记，不够就用曲面自检
    def _judge_untrusted(recs: list[dict]) -> tuple[bool, dict]:
        vals = sorted(r["z"] for r in recs)
        med_p = vals[len(vals) // 2]
        need = max(5, int(len(recs) * 0.05))
        if len(lab_vals) >= need:
            med_l = lab_vals[len(lab_vals) // 2]
            iqr = max(lab_vals[int(len(lab_vals) * 0.75)] - lab_vals[int(len(lab_vals) * 0.25)], 1.0)
            ok = abs(med_p - med_l) <= max(iqr * 0.5, agree_tol)
            return ok, {"basis": "labels", "median_z": round(med_p, 2), "median_label": round(med_l, 2),
                        "diff": round(abs(med_p - med_l), 2), "tol": round(max(iqr * 0.5, agree_tol), 2),
                        "reason": (f"{len(recs)} 个点的图层不在高程词表内，z 中位 {med_p:.2f} 与图上高程注记"
                                   f"中位 {med_l:.2f} 差 {abs(med_p - med_l):.2f} m（容差 {max(iqr*0.5, agree_tol):.2f}）"
                                   + ("，量级一致，采信" if ok else "，差得太大，判为别的量，丢弃"))}
        surf = surface_autocorr([(r["x"], r["y"], r["z"]) for r in recs])
        ok = bool(surf.get("is_surface"))
        why_no_label = (f"图上只有 {len(lab_vals)} 个高程注记（不足以交叉验证）"
                        + (f"，另有 {lab['excluded_frame']} 个数字在图框/图廓图层上、是坐标不是标高，已剔除"
                           if lab["excluded_frame"] else ""))
        return ok, {"basis": "surface", "median_z": round(med_p, 2), "surface": surf,
                    "reason": (f"{len(recs)} 个点的图层不在高程词表内，{why_no_label}；"
                               f"改用曲面自检：{surf.get('reason')}——"
                               + ("采信" if ok else "不采信"))}

    if untrusted:
        ok, v = _judge_untrusted(untrusted)
        v["layers"] = sorted({r["layer"] for r in untrusted})[:4]
        v["count"] = len(untrusted)
        v["trusted"] = ok
        res["verify"] = v
        if ok:
            trusted.extend(untrusted)

    # --- 通道①②合并去重（同一个点可能既是 POINT 又是块插入点）
    merged: dict[tuple[int, int], dict] = {}
    for r in trusted:
        merged[xy_key(r["x"], r["y"])] = {"x": r["x"], "y": r["y"], "z": r["z"], "src": "POINT.z"}
    if trusted:
        res["channels"]["point_z"] = {
            "count": len(trusted), "distinct": len({round(r["z"], 2) for r in trusted}),
            "z_range": [round(min(r["z"] for r in trusted), 2), round(max(r["z"] for r in trusted), 2)],
            "layers": sorted({r["layer"] for r in trusted})[:4],
        }

    # 块插入点 z：先自检（非零占比、不同值数、曲面），再与 POINT 侧对量级
    if block_z:
        nz_ratio = len(block_z) / max(len(blocks), 1)
        surf = surface_autocorr(block_z)
        zv = sorted({round(b["z"], 2) for b in block_z})
        agree = True
        note = []
        if res["channels"].get("point_z"):
            pz = res["channels"]["point_z"]["z_range"]
            med_b = sorted(b["z"] for b in block_z)[len(block_z) // 2]
            med_p = sorted(r["z"] for r in trusted)[len(trusted) // 2]
            agree = abs(med_b - med_p) <= max(agree_tol, (pz[1] - pz[0]) * 0.5)
            note.append(f"与 POINT 侧 z 中位 {med_p:.2f} 相差 {abs(med_b - med_p):.2f} m")
        ok = (len(block_z) >= min_points and nz_ratio >= min_ratio
              and len(zv) >= min_distinct and surf.get("is_surface") is not False and agree)
        res["channels"]["insert_z"] = {
            "count": len(block_z), "blocks": len(blocks), "nonzero_ratio": round(nz_ratio, 3),
            "distinct": len(zv), "z_range": [zv[0], zv[-1]], "surface": surf,
            "block_names": sorted({b["block"] for b in block_z})[:6],
            "accepted": ok,
            "reason": ("；".join([
                f"{len(block_z)}/{len(blocks)} 个高程点符号块的插入点带 z（{zv[0]:.2f}~{zv[-1]:.2f}，{len(zv)} 种取值）",
                surf.get("reason", ""),
                *note,
                "采信为高程" if ok else "不采信",
            ])),
        }
        if ok:
            for b in block_z:
                k = xy_key(b["x"], b["y"])
                if k not in merged:
                    merged[k] = {"x": b["x"], "y": b["y"], "z": b["z"], "src": f"block:{b['block']}"}

    # --- 通道③ 块 + 邻近注记（块插入点 z 为 0 时才有用：1:500 图式下注记写在符号旁）
    paired, offs = [], []
    if blocks and labels:
        for name, bx, by, bz in blocks:
            try:
                bzf = float(bz)
            except Exception:
                bzf = 0.0
            if abs(bzf) > 1e-6:
                continue                      # 插入点已有 z，不必再从注记取
            best = None
            for v, lx, ly, _layer in labels:
                d = math.hypot(lx - bx, ly - by)
                if d <= rad and (best is None or d < best[0]):
                    best = (d, v)
            if best:
                paired.append({"x": bx, "y": by, "z": best[1], "src": f"block:{name}"})
                offs.append(best[0])
    if paired:
        # 注记可能贴在 0.20、1.50 这类尺寸数字上：用已有 z 范围当尺子筛
        ref = [p["z"] for p in merged.values()]
        if len(ref) >= 5:
            lo, hi = min(ref), max(ref)
            marg = max((hi - lo) * 0.25, 1.0)
            paired = [p for p in paired if lo - marg <= p["z"] <= hi + marg]
        else:
            vals = sorted(p["z"] for p in paired)
            med = vals[len(vals) // 2]
            dev = sorted(abs(v - med) for v in vals)[len(vals) // 2] or 1.0
            paired = [p for p in paired if abs(p["z"] - med) <= 6 * dev]
        offs.sort()
        res["channels"]["block_text"] = {
            "count": len(paired), "blocks": len(blocks),
            "block_names": sorted({p["src"].split(":", 1)[1] for p in paired})[:6],
            "offset_median": round(offs[len(offs) // 2], 2) if offs else None,
            "offset_max": round(offs[-1], 2) if offs else None,
            "reason": f"{len(paired)} 个符号块旁 {rad:g} 单位内配到高程注记",
        }
        for p in paired:
            k = (round(p["x"], 1), round(p["y"], 1))
            if k not in merged:
                merged[k] = p
    elif blocks and not merged:
        res["channels"]["block_text"] = {
            "count": 0, "blocks": len(blocks),
            "block_names": sorted({b[0] for b in blocks})[:6],
            "reason": (f"图上找到 {len(blocks)} 个高程点符号块"
                       f"（{'、'.join(sorted({b[0] for b in blocks})[:4])}），"
                       f"但块插入点 z 为 0、{rad:g} 单位内也没有高程注记——"
                       f"注记可能已转曲/被关图层/整批漏画，取不到高程值"),
        }

    pts = list(merged.values())
    if not pts:
        res["reason"] = ("；".join(c.get("reason", "") for c in res["channels"].values() if c.get("reason"))
                         or "图上没有带 z 的点、也没有高程点符号块（块插入点或注记都没有 z）")
        return res

    # 去块定义残留点：块内定义坐标（(0,0)、(1.5,0.7)）会被当 POINT 解出来，离真实点位几千上万单位，
    # 不剔会把平面范围拉成整幅图。判据与 cad_coords 共用 `trim_residue`（离中位超 0.75 个跨度）。
    #
    # 旧实现是「网格聚簇 + 小簇当孤点删」，在华山土方图上把 NE 角 7 个真边缘点删了（3059→3052）：
    # 那里的点位比场内 5 米格网稀疏，凑不成簇，规则天然会误伤稀疏边缘。已弃用。
    pts, residue = trim_residue(pts, residue_ratio)
    if residue:
        res["dropped_isolated"] = residue

    zs = sorted(p["z"] for p in pts)
    xs = [p["x"] for p in pts]
    ys = [p["y"] for p in pts]
    zvals = sorted({round(z, 2) for z in zs})
    res.update({
        "count": len(pts),
        "z_range": [zvals[0], zvals[-1]],
        "distinct_z": len(zvals),
        "bbox": [round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
        "extent": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2)],
        "sources": sorted({p["src"].split(":", 1)[0] for p in pts}),
        "points": [(p["x"], p["y"], p["z"], p["src"]) for p in pts],
    })
    # 采信后的整片再自检一次：单点、单块都对不上时，整片未必是曲面
    res["surface"] = surface_autocorr(pts, max_ratio=auto_ratio)
    if len(pts) < min_points:
        res["reason"] = f"带高程的点只有 {len(pts)} 个（需 ≥{min_points}），不足铺成地形面"
        return res
    if len(zvals) < min_distinct:
        res.update({"kind": "point-flat",
                    "reason": f"高程只有 {len(zvals)} 种取值（{zvals[0]:.2f}~{zvals[-1]:.2f}），地面是平的，没有起伏可比"})
        return res
    res["kind"] = "terrain-points"
    spread = zvals[-1] - zvals[0]
    src_cn = {"POINT": "POINT.z", "block": "符号块插入点 z"}
    res["reason"] = (f"{len(pts)} 个高程点（来源：{' + '.join(src_cn.get(s, s) for s in res['sources'])}），"
                     f"高程 {zvals[0]:.2f}~{zvals[-1]:.2f} m（高差 {spread:.2f} m、{len(zvals)} 种取值），"
                     f"铺满 {res['extent'][0]:.0f}×{res['extent'][1]:.0f} 单位")
    return res


def import_numpy_pil() -> tuple[Any, Any]:
    """robust numpy+PIL 导入，返回 (numpy, PIL.Image)。

    背景（2026-12-28）：vendor/ 里的 numpy 是 cp313 编译，run_cad 自举到
    3.12 运行时（自带 numpy/PIL）时 vendor 路径在前会抢失败（ABI 不匹配）。
    先按常规导入；失败则剔除 vendor 路径后重试解释器自带实现。
    都没有时抛 ImportError，由调用方转成可读错误。
    """
    try:
        import numpy as np_mod
    except ImportError:
        np_mod = _retry_import_without_vendor("numpy")
    try:
        from PIL import Image as pil_image
    except ImportError:
        pil_image = _retry_import_without_vendor("PIL")
    return np_mod, pil_image


def _retry_import_without_vendor(module: str) -> Any:
    """剔除 vendor 目录后重试导入（vendor ABI 与当前解释器不匹配时的回退）。"""
    vendor = Path(__file__).resolve().parent.parent / "vendor"
    for key in [k for k in sys.modules if k == module or k.startswith(module + ".")]:
        del sys.modules[key]

    def _is_vendor(p: str) -> bool:
        rp = os.path.realpath(p or ".")
        return rp.rstrip("/").endswith("/vendor") or os.path.realpath(vendor) == rp

    saved_path = sys.path[:]
    try:
        sys.path = [p for p in sys.path if not _is_vendor(p)]
        return __import__(module)
    finally:
        sys.path = saved_path
