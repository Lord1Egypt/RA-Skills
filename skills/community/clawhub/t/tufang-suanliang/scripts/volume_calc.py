#!/usr/bin/env python3
"""土方量计算内核：TIN 差值、方格网、基坑棱台、土类分账、计算书。

输入：earthwork-contract/v1 契约 + 设计面（水平面或设计面点集）+ 可选基坑参数
输出：quantity-result.json（可被下游消费）+ 计算书 .md（可对账）

原则：
  1. 每个量必须能倒推到「哪个三角形/哪一格、原地面多少、设计面多少、面积多少」。
  2. 挖填分开统计，不相互抵消。
  3. 清单量与施工量分列：全场面差法是净量（等价清单量）；基坑法两者都出。
  4. 土类分账只在挖方区做，填方区不摊土层。

退出码
  0   成功
  22  契约无效或设计面不可用
  24  数据不足以计算（控制点不足、无有效面）
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import statistics
import sys
from datetime import datetime
from pathlib import Path

EXIT_OK = 0
EXIT_BAD_INPUT = 22
EXIT_INSUFFICIENT = 24

MIN_TIN_POINTS = 4

# 墓碑三角形的共享占位元组。每次删三角形都新建一个 (-1,-1,-1) 会产生上万个
# 短命小对象（10 万点约 20 万个），共用一个即可；判定只按 t[0] < 0 认，内容无关。
_DEAD_TRI = (-1, -1, -1)


# ---------------------------------------------------------------- 几何基础


def convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """单调链凸包，用作计算边界（无显式边界时的默认值）。"""
    pts = sorted(set(points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def polygon_area(poly: list[tuple[float, float]]) -> float:
    """鞋带公式，先平移到首顶点再累加。

    直接拿绝对坐标算，在带号坐标（东 1e6、北 3e6）上会灾难性抵消：每项乘积
    1.2e13，乘完相减只剩 4e4 量级，double 的 16 位有效数字被吃掉 9 位，面积
    相对误差到 1e-8。平移后坐标差只有几十米，同样的 double 满额可用。面积对
    平移不变，所以这不是近似。
    """
    if len(poly) < 3:
        return 0.0
    x0, y0 = poly[0][0], poly[0][1]
    m = len(poly)
    terms = []
    for i in range(m):
        x1 = poly[i][0] - x0
        y1 = poly[i][1] - y0
        j = i + 1 if i + 1 < m else 0
        x2 = poly[j][0] - x0
        y2 = poly[j][1] - y0
        terms.append(x1 * y2 - x2 * y1)
    return abs(math.fsum(terms)) / 2.0


def point_in_polygon(p: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xin = (x2 - x1) * (y - y1) / (y2 - y1 + 1e-18) + x1
            if x < xin:
                inside = not inside
    return inside


def orient2d(ax: float, ay: float, bx: float, by: float,
             cx: float, cy: float) -> float:
    """叉积：> 0 表示 a→b→c 逆时针。"""
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)


def incircle(ax: float, ay: float, bx: float, by: float,
             cx: float, cy: float, dx: float, dy: float) -> float:
    """a、b、c 逆时针时，返回值 > 0 表示 d 落在 abc 外接圆内。

    用行列式而不是"先解圆心再比距离"：圆心由两次除法得出，细长三角形的
    圆心坐标误差会被外推成半径误差，「四点共圆」的临界情形下判定随机翻面，
    于是该删的三角形没删、不该删的删了，三角网在凸包边附近留下空洞。行列式
    没有除法，符号在退化时仍然可信。

    返回值本身没有绝对量级：它按 `点到 d 的距离⁴` 缩放。所以判定不能拿一个
    固定的绝对阈值去卡（见 `incircle_sign`）。
    """
    adx, ady = ax - dx, ay - dy
    bdx, bdy = bx - dx, by - dy
    cdx, cdy = cx - dx, cy - dy
    ad = adx * adx + ady * ady
    bd = bdx * bdx + bdy * bdy
    cd = cdx * cdx + cdy * cdy
    return (adx * (bdy * cd - bd * cdy)
            - ady * (bdx * cd - bd * cdx)
            + ad * (bdx * cdy - bdy * cdx))


# 相对误差常数。浮点内接圆行列式的舍入误差上界正比于三项绝对值之和（下面的
# "永久项"），比例系数按 Shewchuk 的 filtered predicate 取 (10+96ε)ε 量级即
# ~1e-15；这里放宽到 1e-13，多两个数量级的余量换"绝不误判"。
_INC_REL = 1e-13


def incircle_sign(ax: float, ay: float, bx: float, by: float,
                  cx: float, cy: float, dx: float, dy: float) -> int:
    """相对外接圆的位置：+1 圆内、−1 圆外、0 共圆（落在误差界内）。

    **判定用相对误差界，不用绝对阈值。**

    为什么不能拿绝对阈值卡：`incircle` 的返回值按"点到 d 的距离⁴"缩放，没有
    绝对量级。旧实现用 `1e-12 × 跨度³` 当阈值，跨度 100m 的场地就是 1e-6；而
    两点相距 1e-9 时行列式只有 1e-36 量级——判据分辨率比被测对象粗 30 个数量
    级，于是所有点都被判成"圆内"，洞腔涨成整个网格，成品面积直接错 5%。相对
    误差界跟着每次调用自身的量级走，才能同时管住"百米场地"和"纳米间距"。

    行列式拆成三项 t1 − t2 + t3，逐项取绝对值求和得到"永久项" perm。舍入误差
    不超过 `_INC_REL × perm`，所以符号只在 |det| > _INC_REL × perm 时才可信；
    落在界内的按共圆处理（共圆点会被重划，这正是规则方格网能得到 2×(n−1)²
    个三角形的原因）。
    """
    adx, ady = ax - dx, ay - dy
    bdx, bdy = bx - dx, by - dy
    cdx, cdy = cx - dx, cy - dy
    ad = adx * adx + ady * ady
    bd = bdx * bdx + bdy * bdy
    cd = cdx * cdx + cdy * cdy
    t1 = adx * (bdy * cd - bd * cdy)
    t2 = ady * (bdx * cd - bd * cdx)
    t3 = ad * (bdx * cdy - bdy * cdx)
    det = t1 - t2 + t3
    if det >= 0.0:
        return 1 if det > _INC_REL * (abs(t1) + abs(t2) + abs(t3)) else 0
    return -1 if det < -_INC_REL * (abs(t1) + abs(t2) + abs(t3)) else 0


def incircle_contains(ax: float, ay: float, bx: float, by: float,
                      cx: float, cy: float, dx: float, dy: float) -> bool:
    """d 是否落在 abc 外接圆内（含圆周）。`incircle_sign(...) >= 0` 的语义版。"""
    return incircle_sign(ax, ay, bx, by, cx, cy, dx, dy) >= 0





def _bowyer_watson(points: list[tuple[float, float, float]],
                   k: float) -> list[tuple[int, int, int]]:
    """Bowyer-Watson 增量三角剖分，超级三角形取 `k × 跨度`。

    邻接关系只存在 `nb` 里：每个三角形三条边各记一个邻居索引，-1 表示外侧。
    **不维护全局「边 → 三角形」哈希表**——新三角形的邻接可以完全从被删三角形
    的邻接推出来：洞的边界边 (u,v) 外侧那个三角形，正是被删的三角形在该边上
    的邻居。10 万点时这张表要 30 万条目（每条一个 tuple 键 + 一个 list 值），
    约 60MB，纯属冗余；顺带省掉每条边一次哈希查找。
    """
    n = len(points)
    # 先平移到原点附近再算。不用绝对坐标：测量坐标常带 1e6 量级的带号，
    # 3e6 附近两个 double 相减只剩 1e-10 有效位，方向判定的符号会在近共线
    # 三元组上翻面，边界漏掉一条细缝（实测相对面积误差 2.8e-9）。平移后
    # 坐标落在 [0, 跨度] 内，同样的 double 有 16 位有效数字可用。
    # Delaunay 剖分对平移不变，所以结果与直接算一致——只是更准。
    minx = min(p[0] for p in points)
    miny = min(p[1] for p in points)
    wx = [p[0] - minx for p in points]
    wy = [p[1] - miny for p in points]
    maxx, maxy = max(wx), max(wy)
    span = max(maxx, maxy, 1.0)
    cx, cy = maxx / 2, maxy / 2

    # 超级三角形要放得**足够远**，不是"刚好包住"。凸包边 AB 外侧那个三角形
    # (A, B, S) 的外接圆，在 AB 附近的拱高约为 L²/(8R)：只要有个点 P 落在 AB
    # 内侧 δ 处、而拱高大于 δ，P 就会被判进 (A,B,S) 的外接圆，AB 这条凸包边
    # 随之被拆掉，三角网在边界上留下一道凹口。反解出 K > 跨度/(4δ)：δ 取
    # 场地点距凸包边的常见下限（亚毫米到厘米），K 就要到 1e5 以上。旧的 20 倍
    # 跨度在 δ≈1cm 时就已经出洞，实测 400 个随机点漏掉 2.1 ㎡。
    #
    # 放大到 1e6 倍不会伤精度：空圆行列式是差分形式，真实点之间的差值仍是米级，
    # 只有含超级顶点的那几项变大，而这几项要判的是"拱高 vs δ"，裕度远大于浮点噪声。
    wx += [cx - k * span, cx + k * span, cx]
    wy += [cy - k * span, cy - k * span, cy + k * span]
    sa, sb, sc = n, n + 1, n + 2

    tris: list[tuple[int, int, int]] = [(sa, sb, sc)]
    nb: list = [[-1, -1, -1]]      # 墓碑位置置 None，不为死三角形留列表对象
    start = 0
    seen: set[tuple[float, float]] = set()

    # 按 (y, x) 蛇形顺序插入：Delaunay 结果与插入顺序无关，但定位代价关系极大。
    # 随机顺序下相邻两点相隔半个场地，每次定位都要横穿全网（3 万点实测 1560 万
    # 次方向判定）；排好序之后相邻两点只隔几米，定位基本一步到位。
    order = sorted(range(n), key=lambda idx: (wy[idx], wx[idx]))

    for i in order:
        px, py = wx[i], wy[i]
        if (px, py) in seen:       # 重合点：保留先到的那个，其余跳过
            continue
        seen.add((px, py))

        # ---- 点定位：沿"p 落在外侧"的边走到含 p 的三角形
        cur = start
        steps = 0
        walk_ok = True
        limit = 4 * len(tris) + 64
        while True:
            t = tris[cur]
            moved = False
            for kk in range(3):
                u, v = t[kk], t[(kk + 1) % 3]
                if orient2d(wx[u], wy[u], wx[v], wy[v], px, py) < 0.0:
                    nxt = nb[cur][kk]
                    if nxt >= 0:
                        cur = nxt
                        moved = True
                        break
            if not moved:
                break
            steps += 1
            if steps > limit:
                walk_ok = False
                break

        # ---- 从含 p 的三角形扩散，收集外接圆含 p 的三角形（洞腔）
        bad: list[int] = []
        if walk_ok:
            stack = [cur]
            mark = {cur}
            while stack:
                ti = stack.pop()
                t = tris[ti]
                if incircle_sign(wx[t[0]], wy[t[0]], wx[t[1]], wy[t[1]],
                                 wx[t[2]], wy[t[2]], px, py) >= 0:
                    bad.append(ti)
                    for j in nb[ti]:
                        if j >= 0 and j not in mark:
                            mark.add(j)
                            stack.append(j)
        if not bad:
            # 定位失灵（贴边、浮点边缘）时退回全扫，结果正确、只是慢这一次
            bad = [ti for ti, t in enumerate(tris)
                   if t[0] >= 0
                   and incircle_sign(wx[t[0]], wy[t[0]], wx[t[1]], wy[t[1]],
                                     wx[t[2]], wy[t[2]], px, py) >= 0]
        if not bad:
            continue

        # ---- 洞腔边界：在被删三角形里，邻居不在洞内的那几条边
        # 每条记 (u, v, 外侧邻居索引)，方向取被删三角形的原向（逆时针）
        badset = set(bad)
        cav: list[tuple[int, int, int]] = []
        for ti in bad:
            t = tris[ti]
            cb = nb[ti]
            for kk in range(3):
                j = cb[kk]
                if j >= 0 and j in badset:
                    continue
                cav.append((t[kk], t[(kk + 1) % 3], j))

        # ---- 摘除：三角形置墓碑、邻居格置 None（不留 [-1,-1,-1] 这样的新对象）
        for ti in bad:
            tris[ti] = _DEAD_TRI
            nb[ti] = None

        # ---- 用 p 与边界边重建；slot 0 恒为那条边界边
        fresh: list[tuple[int, int]] = []      # (新三角形索引, 外侧邻居)
        for u, v, j in cav:
            nt = (u, v, i) if orient2d(wx[u], wy[u], wx[v], wy[v], px, py) > 0 \
                else (v, u, i)
            m = len(tris)
            tris.append(nt)
            nb.append([-1, -1, -1])
            fresh.append((m, j))
            start = m

        # ---- 新三角形之间互相认邻居。只在这几个（洞腔度，通常 6~12）里配对，
        # 不建全局边表。每条边出现两次的是内部边，出现一次的是边界边。
        loc: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for m, _j in fresh:
            t = tris[m]
            for kk in range(3):
                u, v = t[kk], t[(kk + 1) % 3]
                key = (u, v) if u < v else (v, u)
                lst = loc.get(key)
                if lst is None:
                    loc[key] = [(m, kk)]
                else:
                    lst.append((m, kk))
        for key, lst in loc.items():
            if len(lst) == 2:
                (m1, k1), (m2, k2) = lst
                if m1 != m2:
                    nb[m1][k1] = m2
                    nb[m2][k2] = m1

        # ---- 边界边接回洞腔外侧，并把外侧三角形指过来的指针改到新三角形
        for m, j in fresh:
            if j < 0:
                continue
            nb[m][0] = j
            u, v = tris[m][0], tris[m][1]
            tj = tris[j]
            cj = nb[j]
            for jk in range(3):
                a, b = tj[jk], tj[(jk + 1) % 3]
                if (a == u and b == v) or (a == v and b == u):
                    cj[jk] = m
                    break

    return [t for t in tris if t[0] >= 0 and all(idx < n for idx in t)]


def _covers_hull(tris: list[tuple[int, int, int]],
                 points: list[tuple[float, float, float]]) -> bool:
    """三角网是否严丝合缝铺满点集凸包。

    两条同时成立才算过：面积等于凸包面积（用 fsum 压住累加误差），
    且只属于一个三角形的边数等于凸包顶点数。后者是拓扑上的硬指标——
    凹口会让边界边比凸包多出几条，重叠会让它少几条。

    这道校验不便宜（一次凸包 + 一次遍历），但三角网的缺口是静默的：
    缺的是边界上一条细长条，量级 0.03%，任何总量对账都看不出来，
    而它系统性地低估方量。
    """
    if not tris:
        return False
    hull = convex_hull([(p[0], p[1]) for p in points])
    if len(hull) < 3:
        return False
    want = polygon_area(hull)
    got = math.fsum(tri_area(points[t[0]], points[t[1]], points[t[2]])
                    for t in tris)
    if abs(got - want) > 1e-9 * max(want, 1.0):
        return False
    cnt: dict[tuple[int, int], int] = {}
    for t in tris:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            key = (a, b) if a < b else (b, a)
            cnt[key] = cnt.get(key, 0) + 1
    return sum(1 for v in cnt.values() if v == 1) == len(hull)


def delaunay(points: list[tuple[float, float, float]]) -> list[tuple[int, int, int]]:
    """Bowyer-Watson 增量三角剖分。纯标准库。

    与旧实现相比：

    1. **空圆判定改用行列式**（见 `incircle`）。旧版解圆心再比距离，圆心由
       两次除法得出，细长三角形的圆心误差被外推成半径误差，四点共圆附近
       判定随机翻面——该删的没删、不该删的删了。
    2. **三角形统一逆时针**，行列式符号才有确定含义。
    3. **超级三角形放到 1e6 × 跨度**（推导见 `_bowyer_watson` 内注释）。
    4. **点定位 + 邻接扩散**替代全量扫描。含 p 的三角形必然把 p 包在自己的
       外接圆里，而"外接圆含 p"的三角形集合在 Delaunay 剖分中连通，所以从
       含 p 的那个三角形沿共享边扩散就能取全。旧版每插一个点扫一遍全网，
       是 O(n²)；现在是随机期望 O(n log n)。
    5. **结果校验**：`_covers_hull` 不通过就换更大的超级三角形重算，而不是
       把一个带凹口的网静默交出去。
    """
    n = len(points)
    if n < 3:
        return []
    # 三角剖分过程中会创建上百万个短命 tuple/dict，触发式 GC 反复扫描这些
    # 活对象是纯损耗（10 万点实测占总耗时一半以上）。这里只切断自动触发，
    # 循环结束后恢复。
    gc_was = gc.isenabled()
    if gc_was:
        gc.disable()
    try:
        tris: list[tuple[int, int, int]] = []
        for k in (1e6, 1e8):
            tris = _bowyer_watson(points, k)
            if _covers_hull(tris, points):
                return tris
        return tris
    finally:
        if gc_was:
            gc.enable()


def barycentric(px, py, a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-12:
        return None
    w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den
    w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den
    w2 = 1 - w0 - w1
    return w0, w1, w2


class Surface:
    """由点集构建的 TIN 面，支持任意点取高程。"""

    def __init__(self, points: list[dict], name: str = "surface"):
        self.name = name
        self.pts = [(p["x"], p["y"], p["z"]) for p in points if p.get("z") is not None]
        self.tris = delaunay(self.pts)
        self.xy = [(p[0], p[1]) for p in self.pts]
        self._index()

    def _index(self) -> None:
        """按三角形包围盒建均匀桶索引。

        方格网法每个格点都要取一次高程，线性扫全部三角形是 O(格点×三角形)：
        1 万格点 × 2 万三角形就是两亿次重心坐标计算。桶索引把每次查找压到
        常数级（同桶三角形平均 4 个），结果不变，只是不再扫无关三角形。

        桶内三角形按剖分序号升序保存，因此命中顺序与全量扫描一致——
        落在三角形公共边上的点取到的是同一个三角形的高程。
        """
        self._buckets: dict[tuple[int, int], list[int]] = {}
        if not self.tris or not self.pts:
            return
        xs = [p[0] for p in self.pts]
        ys = [p[1] for p in self.pts]
        self._x0, self._y0 = min(xs), min(ys)
        w = max(xs) - self._x0
        h = max(ys) - self._y0
        side = max(1, int(math.sqrt(len(self.tris) / 4.0)) + 1)
        self._nx = side if w > 0 else 1
        self._ny = side if h > 0 else 1
        self._cw = w / self._nx if self._nx > 1 else max(w, 1.0)
        self._ch = h / self._ny if self._ny > 1 else max(h, 1.0)
        for ti, t in enumerate(self.tris):
            ax, ay = self.xy[t[0]]
            bx, by = self.xy[t[1]]
            cx, cy = self.xy[t[2]]
            i0, i1 = self._ix(min(ax, bx, cx)), self._ix(max(ax, bx, cx))
            j0, j1 = self._iy(min(ay, by, cy)), self._iy(max(ay, by, cy))
            for j in range(j0, j1 + 1):
                for i in range(i0, i1 + 1):
                    self._buckets.setdefault((i, j), []).append(ti)

    def _ix(self, x: float) -> int:
        if self._nx <= 1 or self._cw <= 0:
            return 0
        i = int((x - self._x0) / self._cw)
        return 0 if i < 0 else (self._nx - 1 if i >= self._nx else i)

    def _iy(self, y: float) -> int:
        if self._ny <= 1 or self._ch <= 0:
            return 0
        j = int((y - self._y0) / self._ch)
        return 0 if j < 0 else (self._ny - 1 if j >= self._ny else j)

    @property
    def ok(self) -> bool:
        return len(self.pts) >= MIN_TIN_POINTS and bool(self.tris)

    def z_at(self, x: float, y: float) -> float | None:
        cand = self._buckets.get((self._ix(x), self._iy(y))) if self._buckets else None
        if cand is None:
            if self._buckets:
                return None  # 落在点集覆盖范围外
            cand = range(len(self.tris))
        for ti in cand:
            t = self.tris[ti]
            a, b, c = self.xy[t[0]], self.xy[t[1]], self.xy[t[2]]
            w = barycentric(x, y, a, b, c)
            if w is None:
                continue
            if w[0] >= -1e-9 and w[1] >= -1e-9 and w[2] >= -1e-9:
                return (
                    w[0] * self.pts[t[0]][2]
                    + w[1] * self.pts[t[1]][2]
                    + w[2] * self.pts[t[2]][2]
                )
        return None  # 落在凸包外


class Plane:
    """水平面设计面。"""

    def __init__(self, z: float, name: str = "design-plane"):
        self.z = z
        self.name = name
        self.ok = True

    def z_at(self, x: float, y: float) -> float:
        return self.z


# ---------------------------------------------------------------- 体积累加


def tri_area(a, b, c) -> float:
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2.0


LEVEL_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3}


def resolve_level(orig: "Surface", area: float, declared: str | None,
                  loo_rmse: float | None = None) -> tuple[str, str]:
    """按测点密度与留孔 RMSE 自动判精度档，与契约声明取**较低**者。

    A 档要求 ≥1 点/100㎡；0.2~1 为 B；0.05~0.2 为 C；低于 0.05 为 D——
    D 档不是"更差的 C"，而是性质变了：点间距远大于地形起伏尺度，插值出来
    的面基本是趋势面，只能估总体方量，不能作为正式量。留孔 RMSE >0.15m
    时 A 退 B。契约声明的档位比自动判定更低时以契约为准（更保守）。

    返回 (档位, 理由)。
    """
    dens = len(orig.pts) / max(area, 1e-9) * 100
    if dens >= 1.0:
        auto, why = "A", f"测点密度 {dens:.2f} 点/100㎡ ≥ 1"
    elif dens >= 0.2:
        auto, why = "B", f"测点密度 {dens:.2f} 点/100㎡ 落在 0.2~1"
    elif dens >= 0.05:
        auto, why = "C", f"测点密度 {dens:.2f} 点/100㎡ 落在 0.05~0.2"
    else:
        auto, why = "D", (f"测点密度 {dens:.3f} 点/100㎡ < 0.05，点间距远大于地形起伏尺度，"
                          "只能按趋势面估算，不得作为正式量")
    if loo_rmse is not None and loo_rmse > 0.15 and LEVEL_ORDER[auto] < LEVEL_ORDER["B"]:
        auto, why = "B", why + f"；留孔 RMSE {loo_rmse:.2f}m > 0.15m"

    if declared in LEVEL_ORDER and LEVEL_ORDER[declared] > LEVEL_ORDER[auto]:
        return declared, f"契约声明 {declared} 档（低于自动判定 {auto} 档：{why}）"
    if declared in LEVEL_ORDER and LEVEL_ORDER[declared] < LEVEL_ORDER[auto]:
        return auto, f"自动判定降为 {auto} 档：{why}（契约原声明 {declared} 档）"
    return auto, why


def pt_z(p: dict) -> float | None:
    """取点位高程，兼容 `z` 与地勘孔口字段 `collar_z`。

    地勘孔本来就写 `collar_z`，趋势面只认 `z` 会让「直接用契约里的
    geotech.boreholes 拟合趋势面」这条最省事的路径静默失效。
    """
    for k in ("z", "collar_z", "elev", "elevation", "ground_z"):
        v = p.get(k)
        if isinstance(v, (int, float)):
            return float(v)
    return None


def fit_plane(points: list[dict]) -> dict | None:
    """最小二乘拟合原地面趋势面 z = a·x + b·y + c。

    地勘孔常常只有 3~8 个、间距几十米，做不出可信的 TIN，但它们对**总体
    坡向**是有代表性的。拟合倾斜平面比"取平均标高当水平面"多一个坡向信息，
    残差 RMSE 直接告诉你这个平面能不能代表地形：RMSE 接近 0 说明场地本来就
    平，RMSE 大于 0.5m 说明起伏是局部的、平面代表不了。

    共线点（如沿一条道路的钻孔）会让正规方程奇异，此时返回 None，不硬解。
    """
    ps = [(p["x"], p["y"], pt_z(p)) for p in points if pt_z(p) is not None]
    n = len(ps)
    if n < 3:
        return None
    sx = sum(p[0] for p in ps)
    sy = sum(p[1] for p in ps)
    sz = sum(p[2] for p in ps)
    sxx = sum(p[0] * p[0] for p in ps)
    syy = sum(p[1] * p[1] for p in ps)
    sxy = sum(p[0] * p[1] for p in ps)
    sxz = sum(p[0] * p[2] for p in ps)
    syz = sum(p[1] * p[2] for p in ps)

    M = [
        [sxx, sxy, sx, sxz],
        [sxy, syy, sy, syz],
        [sx, sy, float(n), sz],
    ]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            return None
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        for r in range(3):
            if r == col:
                continue
            f = M[r][col] / pv
            if f:
                for k in range(col, 4):
                    M[r][k] -= f * M[col][k]
    a, b, c = M[0][3] / M[0][0], M[1][3] / M[1][1], M[2][3] / M[2][2]

    res = [p[2] - (a * p[0] + b * p[1] + c) for p in ps]
    rmse = (sum(r * r for r in res) / n) ** 0.5
    return {
        "a": a, "b": b, "c": c, "samples": n,
        "rmse_m": rmse,
        "slope_pct": (a * a + b * b) ** 0.5 * 100,
        "max_residual_m": max((abs(r) for r in res), default=0.0),
    }


def make_trend_surface(plane: dict, boundary: list[tuple[float, float]],
                       n: int = 8) -> "Surface":
    """把拟合平面离散成规则点阵 TIN，供与水平面同一套面差法使用。

    平面在 TIN 上是精确表示的（三点定面），点阵加密只是为了让 `z_at` 的
    桶索引与覆盖率统计有正常的三角网结构，不引入插值误差。
    """
    xs = [p[0] for p in boundary]
    ys = [p[1] for p in boundary]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    m = max(3, int(n))
    pts = []
    for j in range(m):
        for i in range(m):
            x = x0 + (x1 - x0) * i / (m - 1)
            y = y0 + (y1 - y0) * j / (m - 1)
            pts.append({"x": x, "y": y,
                        "z": plane["a"] * x + plane["b"] * y + plane["c"]})
    return Surface(pts, "original-trend")


def cut_fill_triangle(area: float, dz: list[float]) -> tuple[float, float]:
    """三角形棱柱的挖填**精确**分解（沿零线切分，不做整体归类）。

    单元内高差是线性的，零线与两条边相交，把三角形切成一小块同号区与一块
    剩余区。设唯一异号顶点高差为 a、两同号顶点为 b、c，则零点在 a-b、a-c
    边上的比例 u = a/(a−b)、v = a/(a−c)，小三角形面积 = area·u·v，其三个
    顶点高差为 (a, 0, 0)，体积 = area·u·v·|a|/3。

    剩余部分的体积由恒等式反推：total = cut − fill，其中 total = area·mean(dz)。

    约定 a 为首个顶点、其余两点同号，逐一试三个顶点；三点不会同时异号，
    因此必有一个顶点满足「与另两点符号相反」。

    返回 (cut, fill)，两者均非负，且 cut − fill 恒等于 area × mean(dz)。
    """
    total = area * sum(dz) / len(dz)
    has_pos = any(v > 0 for v in dz)
    has_neg = any(v < 0 for v in dz)
    if not has_neg:
        return max(0.0, total), 0.0
    if not has_pos:
        return 0.0, max(0.0, -total)

    peak = None
    for i in range(3):
        a = dz[i]
        b, c = dz[(i + 1) % 3], dz[(i + 2) % 3]
        if (a > 0) != (b > 0) and (a > 0) != (c > 0):
            peak = (a, b, c)
            break
    if peak is None:            # 不会发生；退化时按均值归类
        return (total, 0.0) if total >= 0 else (0.0, -total)

    a, b, c = peak
    u = a / (a - b)
    v = a / (a - c)
    part = area * u * v * abs(a) / 3.0
    if a > 0:
        cut, fill = part, part - total
    else:
        cut, fill = total + part, part
    return max(0.0, cut), max(0.0, fill)


def vol_by_tin(
    orig: Surface, design, boundary: list[tuple[float, float]] | None = None
) -> dict:
    """原地面 TIN 上逐三角形积分：V = A × 三顶点高差均值。"""
    cut = fill = 0.0
    area = 0.0
    skipped = 0
    hist: list[dict] = []

    for t in orig.tris:
        a, b, c = orig.xy[t[0]], orig.xy[t[1]], orig.xy[t[2]]
        centroid = ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)
        if boundary and not point_in_polygon(centroid, boundary):
            continue
        dz = []
        outside = False
        for idx in t:
            x, y, zo = orig.pts[idx]
            zd = design.z_at(x, y)
            if zd is None:
                outside = True
                break
            dz.append(zo - zd)
        if outside:
            skipped += 1
            continue
        ar = tri_area(a, b, c)
        v_cut, v_fill = cut_fill_triangle(ar, dz)
        area += ar
        cut += v_cut
        fill += v_fill
        hist.append({"area": ar, "dh": sum(dz) / 3.0, "v": v_cut - v_fill})

    return {
        "method": "tin",
        "area_m2": round(area, 3),
        "cut_m3": round(cut, 3),
        "fill_m3": round(fill, 3),
        "net_m3": round(cut - fill, 3),
        "triangles": len(hist),
        "skipped_outside": skipped,
        "samples": hist,
    }


def vol_by_grid(
    orig: Surface, design, cell: float, boundary: list[tuple[float, float]] | None = None
) -> dict:
    """方格网法：格点四角高差取均值 × 格面积。"""
    xs = [p[0] for p in orig.pts]
    ys = [p[1] for p in orig.pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    nx = max(1, math.ceil((x1 - x0) / cell))
    ny = max(1, math.ceil((y1 - y0) / cell))
    dx = (x1 - x0) / nx
    dy = (y1 - y0) / ny

    cut = fill = 0.0
    area = 0.0
    cross_zero = 0
    grid_nodes = 0
    # 格点被相邻 4 格共享，必须按坐标去重后再算占比，否则会虚高 4 倍
    hit_nodes: set[tuple[float, float]] = set()
    miss_nodes: set[tuple[float, float]] = set()
    cells = 0

    def node(x, y):
        z = orig.z_at(x, y)
        key = (round(x, 6), round(y, 6))
        if z is None:
            miss_nodes.add(key)
            return None
        hit_nodes.add(key)
        return z

    for i in range(nx):
        for j in range(ny):
            xa, xb = x0 + i * dx, x0 + (i + 1) * dx
            ya, yb = y0 + j * dy, y0 + (j + 1) * dy
            if boundary and not point_in_polygon(((xa + xb) / 2, (ya + yb) / 2), boundary):
                continue
            zs = [node(xa, ya), node(xb, ya), node(xb, yb), node(xa, yb)]
            if any(z is None for z in zs):
                continue
            ds = [z - design.z_at(x, y) for z, (x, y) in
                  zip(zs, [(xa, ya), (xb, ya), (xb, yb), (xa, yb)])]
            a = dx * dy
            area += a
            cells += 1
            if min(ds) < 0 < max(ds):
                cross_zero += 1
            # 格内沿对角线拆两个三角形，按零点线精确切分（与 TIN 同口径）。
            # 四角均值整体归类会把「格内既挖又填」整格算成一方，跨零线的格越多偏差越大。
            half = a / 2.0
            c1, f1 = cut_fill_triangle(half, [ds[0], ds[1], ds[3]])
            c2, f2 = cut_fill_triangle(half, [ds[1], ds[2], ds[3]])
            cut += c1 + c2
            fill += f1 + f2
    grid_nodes = (nx + 1) * (ny + 1)
    interp_nodes = len(hit_nodes)
    outside = len(miss_nodes)
    return {
        "method": "grid",
        "cell_m": cell,
        "grid": [nx, ny],
        "area_m2": round(area, 3),
        "cut_m3": round(cut, 3),
        "fill_m3": round(fill, 3),
        "net_m3": round(cut - fill, 3),
        "cells": cells,
        "cross_zero_cells": cross_zero,
        "grid_nodes": grid_nodes,
        "interpolated_nodes": interp_nodes,
        "interpolated_ratio": round(interp_nodes / max(grid_nodes, 1), 3),
        "coverage_ratio": round(interp_nodes / max(grid_nodes, 1), 3),
        "point_density_per_100m2": round(len(orig.pts) / max(area, 1e-9) * 100, 3),
        "outside_nodes": outside,
    }


SUPPORTS = ("slope", "vertical", "benched")


def pit_volume(
    a: float,
    b: float,
    depth: float,
    k: float,
    support: str = "slope",
    levels: int = 1,
    berm_width: float = 0.0,
    base_a: float | None = None,
    base_b: float | None = None,
    k_given: bool = True,
) -> dict:
    """矩形基坑体积，清单量与施工量双轨。

    `a`/`b` 是**坑底开挖尺寸**（已含工作面）；`base_a`/`base_b` 是垫层底尺寸，
    只有清单量用它。两者不分时，工作面会被算进清单量。

    `support` 取三态，决定的是几何形态而不只是坡率：

    - `slope`：单级放坡，坑口 = 坑底 + 2k·H，棱台
    - `vertical`：直壁（排桩、土钉墙、钢板桩），坑口 = 坑底，k 不参与
    - `benched`：分级放坡，每级高 H/n、级间留马道，逐级棱台累加

    棱台体积用拟柱体公式 `V = H/6(A₁+A₂+4Am)`。它对上下口不相似的四坡面坑是
    精确解；`H/3(A₁+A₂+√A₁A₂)` 只对相似棱台精确，条形基础坑会偏低 1~1.5%。
    """
    if depth <= 0 or a <= 0 or b <= 0:
        return {"ok": False, "reason": "尺寸或深度不为正"}
    if support not in SUPPORTS:
        return {"ok": False, "reason": f"支护形式 {support} 不认识，应为 {'/'.join(SUPPORTS)}"}

    warns: list[str] = []

    # 清单量：垫层底面积 × 挖深，不含工作面、不含放坡（GB 50854/50857）
    ba = a if base_a is None else base_a
    bb = b if base_b is None else base_b
    v_bill = ba * bb * depth
    base_assumed = base_a is None or base_b is None
    if base_a is not None and base_a > a + 1e-9:
        warns.append("垫层底尺寸大于坑底尺寸，两者关系可能写反")

    if support == "vertical" or k <= 0:
        if k_given and k <= 0 and support == "slope":
            warns.append(f"K={k:g} 为 0，按直壁开挖计；放坡须由支护设计或定额给定")
        support = "vertical"
        v_cons = a * b * depth
        a_top, b_top = a, b
        detail = []
    elif support == "benched":
        n = max(1, int(levels))
        h = depth / n
        ca, cb = a, b
        v_cons = 0.0
        detail = []
        a_top, b_top = a, b
        for i in range(n):
            ta, tb = ca + 2 * k * h, cb + 2 * k * h
            a1, a2 = ca * cb, ta * tb
            am = ((ca + ta) / 2) * ((cb + tb) / 2)
            vi = h / 6.0 * (a1 + a2 + 4 * am)
            v_cons += vi
            detail.append({
                "level": i + 1, "height_m": round(h, 3),
                "bottom_m2": round(a1, 3), "top_m2": round(a2, 3),
                "volume_m3": round(vi, 3),
            })
            a_top, b_top = ta, tb
            ca, cb = ta + 2 * berm_width, tb + 2 * berm_width
        if n > 1 and berm_width <= 0:
            warns.append(f"分级放坡 {n} 级但马道宽为 0，级间无平台，建议给 berm_width")
    else:
        a_top = a + 2 * k * depth
        b_top = b + 2 * k * depth
        a1, a2 = a * b, a_top * b_top
        am = ((a + a_top) / 2) * ((b + b_top) / 2)
        v_cons = depth / 6.0 * (a1 + a2 + 4 * am)
        detail = []

    return {
        "ok": True,
        "support": support,
        "levels": int(levels) if support == "benched" else 1,
        "berm_width_m": berm_width if support == "benched" else 0.0,
        "bottom_area_m2": round(a * b, 3),
        "top_area_m2": round(a_top * b_top, 3),
        "top_dims_m": [round(a_top, 3), round(b_top, 3)],
        "depth_m": depth,
        "k": k,
        "bill_area_m2": round(ba * bb, 3),
        "bill_m3": round(v_bill, 3),
        "construct_m3": round(v_cons, 3),
        "slope_plus_working_m3": round(v_cons - v_bill, 3),
        "level_detail": detail,
        "base_assumed": base_assumed,
        "warnings": warns,
    }


def stratum_split(
    orig: Surface, design, boreholes: list[dict], boundary=None
) -> list[dict]:
    """按地勘分层做挖方分账。

    每层厚度取「层顶→层底」区间与「设计面→原地面」区间的重叠：
        hi = max(zd, 层底)，lo = min(zo, 层顶)，厚度 = hi − lo
    层顶取自上一层的层底（首层取孔口高程），保证各层不重叠、可累加。

    孔位标高按反距离加权（IDW，幂 2）插值到 TIN 顶点。孔少时误差大，
    故计算书须标注控制孔数与最终与挖方总量的闭合偏差。
    """
    usable = [
        h for h in boreholes
        if h.get("x") is not None and h.get("y") is not None and h.get("strata")
    ]
    if not usable:
        return []

    classes = sorted({
        (st.get("soil_class") or "未分类") for h in usable for st in h["strata"]
    })

    def layer_bounds(h: dict, key: str) -> tuple[float | None, float | None]:
        """返回该孔中指定土类的（层顶, 层底）。层顶=上一层层底，首层=孔口。"""
        prev = h.get("collar_z")
        for s in h["strata"]:
            k = s.get("soil_class") or "未分类"
            bot = s.get("bottom_z")
            if k == key:
                return prev, bot
            if bot is not None:
                prev = bot
        return None, None

    def idw(x: float, y: float, key: str, which: int) -> float | None:
        num = den = 0.0
        for h in usable:
            bounds = layer_bounds(h, key)
            v = bounds[which]
            if v is None:
                continue
            d2 = (h["x"] - x) ** 2 + (h["y"] - y) ** 2
            if d2 < 1e-9:
                return v
            w = 1.0 / d2
            num += w * v
            den += w
        return num / den if den else None

    vols = {k: 0.0 for k in classes}

    for t in orig.tris:
        a, b, c = orig.xy[t[0]], orig.xy[t[1]], orig.xy[t[2]]
        cen = ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)
        if boundary and not point_in_polygon(cen, boundary):
            continue
        ar = tri_area(a, b, c)
        for key in classes:
            thick = 0.0
            valid = 0
            for idx in t:
                x, y, zo = orig.pts[idx]
                zd = design.z_at(x, y)
                if zd is None or zo <= zd:
                    continue  # 填方区不摊土层
                top, bot = idw(x, y, key, 0), idw(x, y, key, 1)
                if bot is None:
                    continue
                hi = min(zo, top) if top is not None else zo
                lo = max(zd, bot)
                if hi > lo:
                    thick += hi - lo
                    valid += 1
            if valid:
                vols[key] += ar * (thick / 3.0)

    total = sum(vols.values())
    out = []
    for k, v in vols.items():
        if v <= 0:
            continue
        out.append(
            {
                "soil_class": k,
                "volume_m3": round(v, 3),
                "share": round(v / total, 4) if total else 0.0,
                "boreholes_hit": sum(
                    1 for h in usable
                    if any((s.get("soil_class") or "未分类") == k for s in h["strata"])
                ),
            }
        )
    out.sort(key=lambda r: -r["volume_m3"])
    return out


def sensitivity(orig: Surface, design, area: float, delta: float = 0.1) -> dict:
    """原地面整体升降 delta 米带来的方量变化，用于给概算量做风险敞口。"""
    return {
        "delta_m": delta,
        "volume_m3": round(area * delta, 1),
        "note": f"原地面整体偏差 {delta}m，全场方量约变动 {area * delta:.0f} m³",
    }


# ---------------------------------------------------------------- 断面法
#
# 断面法的关键不是公式，而是两件事：
#   1. 断面面积必须是解析值，不能靠加密采样——否则算出来的量会随采样步长漂移；
#   2. 沿桩号积分必须能扣掉井位段，否则井与沟槽重复计量（市政对量第一大争议）。


def _piecewise(pts: list[tuple[float, float]]):
    """折线插值函数，定义域外按端值恒定外推（断面测量宽度不足时的标准处理）。"""
    xs = [p[0] for p in pts]
    zs = [p[1] for p in pts]

    def f(x: float) -> float:
        if x <= xs[0]:
            return zs[0]
        if x >= xs[-1]:
            return zs[-1]
        lo, hi = 0, len(xs) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        x1, x2 = xs[lo], xs[hi]
        if abs(x2 - x1) < 1e-12:
            return zs[lo]
        return zs[lo] + (zs[hi] - zs[lo]) * (x - x1) / (x2 - x1)

    return f


def _split_integral(x1: float, x2: float, d1: float, d2: float) -> tuple[float, float]:
    """区间内高差为线性时，正区与负区的精确面积。

    d1、d2 为两端高差（原地−设计）。两端异号时解析求零点，两侧各按三角形算，
    因此结果与采样步长无关。
    """
    length = x2 - x1
    if length <= 0:
        return 0.0, 0.0
    if d1 >= 0 and d2 >= 0:
        return length * (d1 + d2) / 2.0, 0.0
    if d1 <= 0 and d2 <= 0:
        return 0.0, length * (abs(d1) + abs(d2)) / 2.0
    t = d1 / (d1 - d2)
    xc = x1 + length * t
    if d1 > 0:
        return (xc - x1) * d1 / 2.0, (x2 - xc) * abs(d2) / 2.0
    return (x2 - xc) * d2 / 2.0, (xc - x1) * abs(d1) / 2.0


def area_between(
    ground: list[tuple[float, float]], design: list[tuple[float, float]]
) -> dict:
    """两条断面线之间的挖填面积，只在两者共同覆盖的偏距范围内积分。"""
    if len(ground) < 2 or len(design) < 2:
        return {"ok": False, "reason": "断面线点数不足", "cut_m2": 0.0, "fill_m2": 0.0}

    g = _piecewise(ground)
    d = _piecewise(design)
    lo = max(ground[0][0], design[0][0])
    hi = min(ground[-1][0], design[-1][0])
    if hi - lo <= 0:
        return {"ok": False, "reason": "两条断面线偏距范围无重叠", "cut_m2": 0.0, "fill_m2": 0.0}

    bps = {lo, hi}
    for off, _ in ground + design:
        if lo <= off <= hi:
            bps.add(off)
    bps = sorted(bps)

    cut = fill = 0.0
    for i in range(len(bps) - 1):
        x1, x2 = bps[i], bps[i + 1]
        if x2 - x1 <= 1e-12:
            continue
        c, f = _split_integral(x1, x2, g(x1) - d(x1), g(x2) - d(x2))
        cut += c
        fill += f

    return {
        "ok": True,
        "cut_m2": cut,
        "fill_m2": fill,
        "width_m": hi - lo,
        "offset_range": [lo, hi],
    }


def _wall_profile(
    bottom_z: float,
    half: float,
    k: float,
    support: str,
    levels: int,
    berm_width: float,
    max_ground_z: float,
) -> list[tuple[float, float]]:
    """单侧槽壁轮廓折线，起点 (half, bottom_z)，x 单调递增。

    三种支护形态本质上是三种轮廓，而不是三个系数：

    - `slope`：一条斜线，斜率 1:k，一直升到断面最高地面
    - `vertical`：一条竖线（排桩、土钉墙、钢板桩、支撑），k 不参与
    - `benched`：n 级台阶，每级高 H/n、水平宽 k·h，级间留马道

    分级高度按**断面最大挖深**取（最不利深度），而不是中心挖深——地面倾斜
    时中心处可能根本没到第二级，但边坡是按最深处置级的，取中心会低估开口。
    """
    if support == "vertical" or k <= 0:
        return [(half, bottom_z)]
    if support == "benched":
        n = max(1, int(levels))
        h = max(0.0, max_ground_z - bottom_z) / n
        pts = [(half, bottom_z)]
        x, z = half, bottom_z
        for i in range(n):
            x += k * h
            z += h
            pts.append((x, z))
            if i < n - 1:
                x += max(0.0, berm_width)
                pts.append((x, z))
        return pts
    return [(half, bottom_z), (half + k * (max_ground_z - bottom_z), max_ground_z)]


def trench_area(
    ground: list[tuple[float, float]],
    bottom_z: float,
    bottom_width: float,
    k: float,
    support: str = "slope",
    levels: int = 1,
    berm_width: float = 0.0,
) -> dict:
    """沟槽断面开挖面积：槽底 + 双侧槽壁，壁面升至与地面线相交为止。

    只算挖方。槽壁形态由 `support` 决定（放坡 / 直壁 / 分级），与 `pit`
    用同一套三态口径——管沟两侧打钢板桩就是 `vertical`，不能按 K=0 的
    放坡去凑，否则开口宽度与支护净空对不上。

    K=0 且非 vertical 时按直壁计，并在结果里标注，避免"沉默地不放坡"。
    """
    if len(ground) < 2 or bottom_width <= 0:
        return {"ok": False, "reason": "断面或底宽无效", "area_m2": 0.0}
    if support not in SUPPORTS:
        return {"ok": False, "reason": f"支护形式 {support} 不认识，应为 {'/'.join(SUPPORTS)}",
                "area_m2": 0.0}
    if not ground[0][0] <= 0.0 <= ground[-1][0]:
        return {"ok": False, "reason": "断面未覆盖管道中心线（偏距 0）", "area_m2": 0.0}

    g = _piecewise(ground)
    half = bottom_width / 2.0
    kk = max(0.0, float(k))
    depth_center = g(0.0) - bottom_z
    note = ""

    if support != "vertical" and kk <= 0:
        support, note = "vertical", "K=0 且未指定直壁支护，按垂直开挖计"
    if support == "benched" and levels > 1 and berm_width <= 0:
        note = (note + "；" if note else "") + f"分级 {levels} 级但马道宽为 0，级间无平台"

    max_depth = max([p[1] - bottom_z for p in ground] + [0.0])
    if max_depth <= 0:
        return {
            "ok": True,
            "area_m2": 0.0,
            "cut_m2": 0.0,
            "fill_m2": 0.0,
            "depth_center_m": depth_center,
            "max_depth_m": 0.0,
            "top_width_m": bottom_width,
            "support": support,
            "levels": int(levels) if support == "benched" else 1,
            "note": "地面线全低于槽底，本断面无开挖",
        }

    prof = _wall_profile(bottom_z, half, kk, support, levels, berm_width,
                         max([p[1] for p in ground]))
    ext = prof[-1][0]

    bps = {0.0}
    for x, _ in prof:
        bps.add(x)
        bps.add(-x)
    lo, hi = -ext, ext
    for off, _ in ground:
        if lo < off < hi:
            bps.add(off)
    bps = sorted(bps)

    def exc(x: float) -> float | None:
        ax = abs(x)
        if ax <= half + 1e-12:
            return bottom_z
        if ax > ext + 1e-12:
            return None
        for i in range(1, len(prof)):
            x1, z1 = prof[i - 1]
            x2, z2 = prof[i]
            if ax <= x2 + 1e-12:
                if x2 - x1 <= 1e-12:
                    return z2
                return z1 + (z2 - z1) * (ax - x1) / (x2 - x1)
        return prof[-1][1]

    area = 0.0
    for i in range(len(bps) - 1):
        x1, x2 = bps[i], bps[i + 1]
        if x2 - x1 <= 1e-12:
            continue
        e1, e2 = exc(x1), exc(x2)
        if e1 is None and e2 is None:
            continue
        if e1 is None or e2 is None:
            continue
        c, _ = _split_integral(x1, x2, g(x1) - e1, g(x2) - e2)
        area += c

    return {
        "ok": True,
        "area_m2": area,
        "cut_m2": area,
        "fill_m2": 0.0,
        "depth_center_m": depth_center,
        "max_depth_m": max_depth,
        "top_width_m": 2.0 * ext,
        "support": support,
        "levels": int(levels) if support == "benched" else 1,
        "note": note,
    }


# ---------------------------------------------------------------- 水上水下分档
#
# 水利口径（SL 328 一类）与房建市政的根本差别：同一个开挖断面里，
# 水位以上、水位以下、淤泥层的单价与工艺不同，必须分账，且不得互相重复计量。
#
# 三项面积都是解析值，且满足恒等式：水上 + 水下 ≡ 总开挖。
# 这个恒等式就是分档的唯一自检依据——闭合差不为零说明切分逻辑错了，
# 而不是"四舍五入误差"，因此照实写进结果，不做平滑。


def _const_line(lo: float, hi: float, z: float) -> list[tuple[float, float]]:
    return [(lo, z), (hi, z)]


def combine_lines(
    a: list[tuple[float, float]], b: list[tuple[float, float]], op
) -> list[tuple[float, float]]:
    """按 min/max 合成两条折线。

    断点取三者的并集：两条线各自的顶点，以及**两条线的交点**。
    少了交点会出错——min 的折点正在交汇处，只取顶点会把该段压成斜坡，
    例如地面 50、水位 49 的岸坡段会被算成从 49 渐降到 48，水下面积就少了。
    """
    if len(a) < 2 or len(b) < 2:
        return []
    lo = max(a[0][0], b[0][0])
    hi = min(a[-1][0], b[-1][0])
    if hi - lo <= 1e-12:
        return []
    fa, fb = _piecewise(a), _piecewise(b)

    base = sorted({x for x, _ in a + b if lo < x < hi} | {lo, hi})
    xs = list(base)
    for x1, x2 in zip(base, base[1:]):
        d1, d2 = fa(x1) - fb(x1), fa(x2) - fb(x2)
        if d1 * d2 < 0:
            t = d1 / (d1 - d2)
            xs.append(x1 + (x2 - x1) * t)

    xs = sorted({round(x, 9) for x in xs})
    return [(x, op(fa(x), fb(x))) for x in xs]


def water_tier_area(
    ground: list[tuple[float, float]],
    design: list[tuple[float, float]],
    water_z: float | None = None,
    muck_depth: float | None = None,
) -> dict:
    """把开挖断面按水位与淤泥层切成 水上 / 水下 / 清淤 三块面积。

    水上 = ∫ max(0, 地面线 − max(设计线, 水位))
    水下 = ∫ max(0, min(地面线, 水位) − 设计线)
    清淤 = ∫ max(0, min(地面线, 水位) − max(设计线, 淤泥层底))   淤泥层底 = 地面线 − 厚度

    清淤限定在水位以下：淤泥是水下床面的沉积物，干滩上的表土属场地清表，
    不是清淤。若不给水位，则按全断面厚度计，并在结果中标注该假设。

    清淤是水下开挖的子集（清淤厚度同时受淤泥层厚与开挖深度双重约束），
    单独出量但不与水下叠加，故另给"水下非清淤"一项。
    """
    if len(ground) < 2 or len(design) < 2:
        return {"ok": False, "reason": "断面线点数不足"}

    total = area_between(ground, design)
    if not total.get("ok"):
        return {"ok": False, "reason": total.get("reason")}

    cut = total["cut_m2"]
    out = {
        "ok": True,
        "cut_m2": cut,
        "above_m2": None,
        "below_m2": None,
        "dredge_m2": None,
        "closure_pct": None,
        "muck_submerged_only": water_z is not None,
    }
    if water_z is None and muck_depth is None:
        return out

    lo = max(ground[0][0], design[0][0])
    hi = min(ground[-1][0], design[-1][0])

    if water_z is not None:
        wl = _const_line(lo, hi, float(water_z))
        above = area_between(ground, combine_lines(design, wl, max))
        below = area_between(combine_lines(ground, wl, min), design)
        out["above_m2"] = above.get("cut_m2", 0.0)
        out["below_m2"] = below.get("cut_m2", 0.0)
        s = out["above_m2"] + out["below_m2"]
        out["closure_pct"] = abs(s - cut) / cut * 100.0 if cut > 1e-9 else 0.0

    if muck_depth is not None and float(muck_depth) > 0:
        t = float(muck_depth)
        muck_bottom = [(x, z - t) for x, z in ground]
        lower = combine_lines(design, muck_bottom, max)
        if water_z is not None:
            wl = _const_line(lo, hi, float(water_z))
            upper = combine_lines(ground, wl, min)
            dredge = area_between(upper, lower)
        else:
            dredge = area_between(ground, lower)
        out["dredge_m2"] = dredge.get("cut_m2", 0.0)

    return out


def _norm_pairs(seq) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for it in seq or []:
        if isinstance(it, dict):
            off = it.get("offset", it.get("off"))
            z = it.get("z", it.get("elev"))
        elif isinstance(it, (list, tuple)) and len(it) >= 2:
            off, z = it[0], it[1]
        else:
            continue
        if off is None or z is None:
            continue
        out.append((float(off), float(z)))
    out.sort(key=lambda p: p[0])
    return out


def load_sections(path: str) -> tuple[list[dict], list[str]]:
    """读断面数据。支持 JSON 与 CSV/TXT。

    JSON：{"sections":[{"chainage":0,"ground":[[偏距,高程],...],
                        "design":[[偏距,高程],...],"bottom_z":47.2}]}
    CSV ：桩号,偏距,地面高程[,设计高程]
    """
    p = Path(path)
    txt = p.read_text(encoding="utf-8-sig")
    notes: list[str] = []

    if p.suffix.lower() in (".csv", ".txt", ".dat"):
        buckets: dict[float, dict] = {}
        for line in txt.splitlines():
            line = line.strip()
            if not line:
                continue
            parts = [x.strip() for x in line.replace("，", ",").replace("\t", ",").split(",")]
            if len(parts) < 3:
                parts = line.split()
            if len(parts) < 3:
                continue
            try:
                ch = float(parts[0])
                off = float(parts[1])
                zg = float(parts[2])
            except ValueError:
                continue  # 表头或说明行
            zd = None
            if len(parts) >= 4:
                try:
                    zd = float(parts[3])
                except ValueError:
                    zd = None
            s = buckets.setdefault(round(ch, 4), {"chainage": round(ch, 4), "ground": [], "design": []})
            s["ground"].append((off, zg))
            if zd is not None:
                s["design"].append((off, zd))
        secs = []
        for ch in sorted(buckets):
            s = buckets[ch]
            s["ground"] = _norm_pairs(s["ground"])
            s["design"] = _norm_pairs(sorted(set(s["design"])))
            secs.append(s)
        if not secs:
            notes.append("CSV 未解析出断面：需 桩号,偏距,地面高程[,设计高程] 三列以上数值")
        return secs, notes

    data = json.loads(txt)
    raw = data.get("sections") if isinstance(data, dict) else data
    secs = []
    for s in raw or []:
        ch = s.get("chainage", s.get("ch", s.get("桩号")))
        if ch is None:
            continue
        item = {
            "chainage": float(ch),
            "ground": _norm_pairs(s.get("ground") or s.get("地面线") or []),
            "design": _norm_pairs(s.get("design") or s.get("设计线") or []),
        }
        if s.get("bottom_z") is not None:
            item["bottom_z"] = float(s["bottom_z"])
        if s.get("water_z") is not None:
            item["water_z"] = float(s["water_z"])
        if s.get("muck_depth") is not None:
            item["muck_depth"] = float(s["muck_depth"])
        if s.get("id"):
            item["id"] = s["id"]
        secs.append(item)
    secs.sort(key=lambda x: x["chainage"])
    bad = [s for s in secs if len(s["ground"]) < 2]
    if bad:
        notes.append(f"{len(bad)} 个断面地面线点数不足 2，已剔除")
        secs = [s for s in secs if len(s["ground"]) >= 2]
    return secs, notes


def fmt_chainage(ch: float) -> str:
    km = int(ch // 1000)
    return f"K{km}+{ch - km * 1000:06.2f}"


def _interp(xs: list[float], ys: list[float], x: float) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    lo, hi = 0, len(xs) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if xs[mid] <= x:
            lo = mid
        else:
            hi = mid
    if abs(xs[hi] - xs[lo]) < 1e-12:
        return ys[lo]
    t = (x - xs[lo]) / (xs[hi] - xs[lo])
    return ys[lo] + (ys[hi] - ys[lo]) * t


def subtract_spans(spans: list[tuple[float, float]], cut: tuple[float, float]) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for a, b in spans:
        ca, cb = cut
        if cb <= a or ca >= b:
            out.append((a, b))
            continue
        if ca > a:
            out.append((a, ca))
        if cb < b:
            out.append((cb, b))
    return out


def integrate_along(
    secs: list[dict], key: str, spans: list[tuple[float, float]], method: str
) -> tuple[float, list[dict]]:
    """沿桩号积分面积列。面积在相邻断面间按线性变化，故梯形积分是精确值。"""
    xs = [s["chainage"] for s in secs]
    ys = [s.get(key, 0.0) for s in secs]
    bps = sorted(set(xs + [p for sp in spans for p in sp]))
    total = 0.0
    rows: list[dict] = []
    for i in range(len(bps) - 1):
        a, b = bps[i], bps[i + 1]
        if b - a <= 1e-9:
            continue
        mid = (a + b) / 2.0
        if not any(s0 < mid < s1 for s0, s1 in spans):
            continue
        a1, a2 = _interp(xs, ys, a), _interp(xs, ys, b)
        if method == "frustum":
            v = (b - a) / 3.0 * (a1 + a2 + math.sqrt(max(0.0, a1 * a2)))
        else:
            v = (a1 + a2) / 2.0 * (b - a)
        total += v
        rows.append(
            {
                "from": round(a, 2),
                "to": round(b, 2),
                "length_m": round(b - a, 2),
                "a1_m2": round(a1, 3),
                "a2_m2": round(a2, 3),
                "volume_m3": round(v, 3),
            }
        )
    return total, rows


def lookup_slope_coefficient(soil_class: str, depth: float | None = None
                             ) -> tuple[float, str] | None:
    """从 rules/换算.json 取放坡系数参考值。找不到返回 None，不猜。

    表按土类给「起坡点 + 坡率」，两者必须配套。给了 `depth` 就按起坡点判定：
    挖深不超起坡点返回 0（不放坡），超过返回坡率。不给 `depth` 直接返回坡率，
    调用方须自行提示「浅挖深仍按放坡计」的风险。
    """
    path = Path(__file__).resolve().parent.parent / "rules" / "换算.json"
    try:
        rule = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    sec = rule.get("放坡系数") or {}
    ref = sec.get("主流取值") or {}
    cfg = ref.get(soil_class)
    if isinstance(cfg, dict):
        k = float(cfg.get("k", 0) or 0)
        start = float(cfg.get("起坡点_m", 0) or 0)
        if depth is not None and depth <= start:
            return 0.0, f"{soil_class} 挖深 {depth:g}m ≤ 起坡点 {start:g}m，不放坡"
        return k, (f"{soil_class} 起坡点 {start:g}m，取 K={k:g}"
                   "（通用参考值，须按当地定额复核）")
    old = sec.get("参考值_挖深大于1.5m") or {}
    v = old.get(soil_class)
    if isinstance(v, (int, float)):
        return float(v), f"{soil_class} 取旧表参考 K={v}"
    return None


# ---------------------------------------------------------------- 主流程


def load_points(path: str | None) -> list[dict]:
    if not path:
        return []
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return d.get("points", []) if isinstance(d, dict) else d


def cmd_site(args) -> int:
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
    if contract.get("spec") != "earthwork-contract/v1":
        print("契约 spec 不符，需 earthwork-contract/v1")
        return EXIT_BAD_INPUT

    # 边界先取：单一现状标高假定要用它生成平面点集
    boundary = None
    if args.boundary:
        bd = json.loads(Path(args.boundary).read_text(encoding="utf-8"))
        boundary = [(p[0], p[1]) for p in bd["polygon"]]

    assumption = None
    trend = None
    if args.existing_elev is not None:
        if not boundary:
            print(
                "--existing-elev 是「全场单一标高」假定，必须同时给 --boundary 场地范围多边形；"
                "否则面积边界不明，出量无意义"
            )
            return EXIT_BAD_INPUT
        pts = [{"x": x, "y": y, "z": float(args.existing_elev)} for x, y in boundary]
        assumption = (
            f"原地面按单一标高 {args.existing_elev} m 假定（全场水平），不含地形起伏；"
            "与常用土方软件的「现状标高」常量口径一致，只能出概算"
        )
    else:
        survey = contract.get("survey") or {}
        pts = survey.get("points") or []
        if not pts and survey.get("points_file"):
            pts = load_points(survey["points_file"].get("path"))
        if not pts:
            pts = load_points(args.points)

    if args.existing_trend:
        if not boundary:
            print(
                "--existing-trend 由控制点拟合趋势面，必须同时给 --boundary 场地范围，"
                "否则趋势面外推范围不受控"
            )
            return EXIT_BAD_INPUT
        tpts = load_points(args.existing_trend)
        if not tpts:
            tpts = (contract.get("geotech") or {}).get("boreholes") or []
        if len([p for p in tpts if pt_z(p) is not None]) < 3:
            print(
                f"--existing-trend 只有 {len(tpts)} 个带标高控制点，拟合平面至少需 3 个；"
                "请给点文件（x,y,z）或在契约 geotech.boreholes 里写明孔口标高"
            )
            return EXIT_BAD_INPUT
        pl = fit_plane(tpts)
        if pl is None:
            print("趋势面拟合失败：控制点近共线（如沿一条路布置的钻孔），"
                  "平面方程奇异。请补横向控制点，或改用 --points 实测点建 TIN。")
            return EXIT_BAD_INPUT
        trend = pl
        assumption = (
            f"原地面按 {pl['samples']} 个控制点拟合倾斜平面："
            f"z = {pl['a']:.6f}·x + {pl['b']:.6f}·y + {pl['c']:.3f}，"
            f"平均坡降 {pl['slope_pct']:.2f}%，残差 RMSE {pl['rmse_m']:.3f} m"
            f"（最大 {pl['max_residual_m']:.3f} m）"
        )
        if pl["rmse_m"] > 0.5:
            print(f"警告：趋势面残差 RMSE {pl['rmse_m']:.2f} m 偏大，"
                  "场地起伏超出单一坡向能表达的范围，该量只能作方案估算")
        orig = make_trend_surface(pl, boundary)
    else:
        orig = Surface(pts, "original")

    if not orig.ok:
        print(f"原地面控制点不足：{len(orig.pts)} 点，至少需 {MIN_TIN_POINTS} 点且能成三角网")
        if not pts:
            print("契约里既无 survey.points 也未给 --points；"
                  "契约未经校验时先跑 earthwork_contract.py validate，"
                  "或直接给 --points 点文件。", file=sys.stderr)
        return EXIT_INSUFFICIENT

    if args.design_points:
        dpts = load_points(args.design_points)
        design = Surface(dpts, "design")
        if not design.ok:
            print("设计面点集不足以建面")
            return EXIT_BAD_INPUT
    elif args.design_flat is not None:
        design = Plane(args.design_flat)
    else:
        print("需给 --design-flat 或 --design-points")
        return EXIT_BAD_INPUT

    if boundary is None:
        boundary = convex_hull(orig.xy)

    if args.mode == "grid":
        res = vol_by_grid(orig, design, args.cell, boundary)
    else:
        res = vol_by_tin(orig, design, boundary)

    area = polygon_area(boundary)
    strata = []
    if contract.get("geotech") and args.with_strata:
        strata = stratum_split(orig, design, contract["geotech"].get("boreholes") or [], boundary)

    samples = res.pop("samples", [])
    _pl = contract.get("precision_level") or {}
    level = _pl.get("level", "unknown")
    final = bool(_pl.get("final_quantity"))
    level_reason = "契约直接给定，未做自动校验"
    if trend is not None:
        level = "D"
        final = False
        level_reason = (
            f"原地面由 {trend['samples']} 个控制点拟合倾斜平面（RMSE {trend['rmse_m']:.2f}m），"
            "强制 D 档：只反映总体坡向，局部起伏不可见，不能作为正式量"
        )
    elif args.existing_elev is not None:
        level = "D"
        final = False
        level_reason = "全场单一现状标高假定，强制 D 档：无任何地形信息，起伏被完全抹平"
    elif level != "unknown":
        level, level_reason = resolve_level(orig, area, level, _pl.get("loo_rmse_m"))
        final = bool(final and level == "A")
        if level != "A":
            final = False

    result = {
        "spec": "earthwork-quantity/v1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "contract": str(args.contract),
        "project": (contract.get("project_key") or {}).get("project", ""),
        "zone": (contract.get("project_key") or {}).get("zone", ""),
        "precision_level": level,
        "precision_band": {"A": "±2~3%", "B": "±5%", "C": "±10~15%",
                           "D": ">±20%（仅估算）"}.get(level, "未定"),
        "level_reason": level_reason,
        "final_quantity": final,
        "assumption": assumption,
        "boundary_area_m2": round(area, 3),
        "original_surface": {
            # 趋势面的 `points` 是离散化格点，不是实测孔数。两者混在一个字段里
            # 会让人误以为有几十个实测点，故拆开：控制点看 control_points。
            "points": (trend["samples"] if trend else len(orig.pts)),
            "grid_points": len(orig.pts) if trend else None,
            "triangles": len(orig.tris),
            "source": ("fit_plane_trend" if trend is not None
                       else "assumed_flat" if args.existing_elev is not None
                       else (contract.get("surfaces", {}).get("original") or {}).get("source")),
            "method": ("trend_plane" if trend is not None
                       else "flat_assumed" if args.existing_elev is not None
                       else (contract.get("surfaces", {}).get("original") or {}).get("method")),
            "trend": ({k: round(v, 6) if isinstance(v, float) else v
                       for k, v in trend.items()} if trend else None),
            "loo_rmse_m": None if (assumption or trend) else
            (contract.get("surfaces", {}).get("original") or {}).get("loo_rmse_m"),
        },
        "design_surface": {
            "type": "plane" if isinstance(design, Plane) else "tin",
            "value": design.z if isinstance(design, Plane) else len(design.pts),
        },
        "quantity": res,
        "strata": strata,
        "sensitivity": sensitivity(orig, design, area) if args.mode == "tin" else None,
        "sample_count": len(samples),
        "status": "ok" if final else "review_required",
        "note": (
            "全场面差法出的是净量（等价清单量），不含放坡与工作面；"
            "基坑类构件的清单量/施工量差异请走 pit 子命令。"
        ),
    }

    # 土类合计与挖方校核
    if strata:
        ssum = sum(s["volume_m3"] for s in strata)
        result["strata_total_m3"] = round(ssum, 3)
        result["strata_vs_cut_diff_pct"] = (
            round((ssum - res["cut_m3"]) / res["cut_m3"] * 100, 2) if res["cut_m3"] else None
        )

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"结果：{out}")
    print(f"方法：{res['method']}  边界面积 {area:.1f} ㎡  精度 {level} 档")
    if trend is not None:
        print(f"原地面：趋势面 z = {trend['a']:.5f}·x + {trend['b']:.5f}·y + {trend['c']:.3f}，"
              f"{trend['samples']} 点拟合，RMSE {trend['rmse_m']:.3f} m")
    print(f"挖方 {res['cut_m3']:,.1f} m³  填方 {res['fill_m3']:,.1f} m³  净 {res['net_m3']:,.1f} m³")
    if res["method"] == "grid":
        print(f"格网 {res['grid'][0]}×{res['grid'][1]}，"
              f"节点落面内 {res.get('coverage_ratio', 0):.1%}"
              f"（外推 {res.get('outside_nodes', 0)} 点），"
              f"测点密度 {res.get('point_density_per_100m2', 0):.2f} 点/100㎡，"
              f"跨零线格 {res.get('cross_zero_cells', 0)}/{res.get('cells', 0)}")
        if res.get("coverage_ratio", 1) < 0.9:
            print("警告：超过一成的格点在三角网外，边缘靠外推，该方格网结果应降档")
        if 0 < res.get("point_density_per_100m2", 0) < 1:
            print("警告：测点密度不足 1 点/100㎡，格点大量靠内插，结果应降为 B 档以下")
        if res.get("cells") and res.get("cross_zero_cells", 0) / res["cells"] > 0.2:
            print("提示：跨零线格超过 20%，格内虽按零点切分，仍受格距影响，"
                  "需要更细的挖填分列时改用 TIN 或加密测点")
    if strata:
        print("土类分账：")
        for s in strata:
            print(f"  {s['soil_class']}: {s['volume_m3']:,.1f} m³（{s['share']:.1%}）")
        if result["strata_vs_cut_diff_pct"] is not None:
            print(f"  与挖方总量偏差 {result['strata_vs_cut_diff_pct']}%（应接近 0，偏离说明分层插值失真）")
    if not final:
        if level == "D":
            print(f"提示：D 档——{level_reason}。本结果只能作方案估算与对量参考，"
                  "不得作为结算依据；要出正式量须补测原地面（建议 ≥1 点/100㎡）。")
        else:
            print("提示：契约非 A 档，本结果 final_quantity=false，不能作为正式量。")
    return EXIT_OK


def k_from_soil(soil: str, depth: float) -> tuple[float, str] | None:
    """按土类与挖深取通用放坡系数。返回 (K, 说明)；土类不在表中返回 None。

    表在 `rules/换算.json` 的「放坡系数.主流取值」，是多数省份定额的主流值，
    不是全国统一值。取到值必须同时提示复核当地定额，不得静默采用。
    """
    p = Path(__file__).resolve().parent.parent / "rules" / "换算.json"
    try:
        tab = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    ref = (tab.get("放坡系数") or {}).get("主流取值") or {}
    for name, cfg in ref.items():
        if soil in name or name in soil:
            start = float(cfg.get("起坡点_m", 0) or 0)
            if depth <= start:
                return 0.0, f"{name} 挖深 {depth:g}m ≤ 起坡点 {start:g}m，不放坡"
            return float(cfg["k"]), (f"{name} 挖深 {depth:g}m > 起坡点 {start:g}m，"
                                     f"取通用参考 K={cfg['k']}（须按当地定额复核）")
    return None


def cmd_pit(args) -> int:
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8")) if args.contract else {}
    pits = json.loads(Path(args.pits).read_text(encoding="utf-8"))
    items = pits.get("pits", [])
    if not items:
        print("pits 文件无 pits 数组")
        return EXIT_BAD_INPUT

    rows = []
    t_bill = t_cons = 0.0
    warns: list[str] = []
    base_ids: list[str] = []
    for p in items:
        depth = float(p["depth"])
        pid = p.get("id", "")
        if p.get("k") is not None:
            k_in = float(p["k"])
        elif p.get("soil"):
            got = k_from_soil(p["soil"], depth)
            if got is None:
                k_in = 0.0
                warns.append(f"{pid}：土类「{p['soil']}」不在参考表内，K 按 0 计，须给出坡率")
            else:
                k_in, why = got
                warns.append(f"{pid}：{why}")
        else:
            k_in = 0.0
            warns.append(f"{pid}：未给 K 也未给土类，按直壁计；放坡须由支护设计或定额给定")
        r = pit_volume(
            float(p["a"]), float(p["b"]), depth, k_in,
            support=p.get("support", "slope"),
            levels=int(p.get("levels", 1)),
            berm_width=float(p.get("berm_width", 0.0)),
            base_a=float(p["base_a"]) if p.get("base_a") is not None else None,
            base_b=float(p["base_b"]) if p.get("base_b") is not None else None,
            k_given=p.get("k") is not None,
        )
        if not r.get("ok"):
            print(f"基坑 {p.get('id')} 参数异常：{r.get('reason')}")
            warns.append(f"{p.get('id')}：{r.get('reason')}，已跳过")
            continue
        n = int(p.get("count", 1))
        t_bill += r["bill_m3"] * n
        t_cons += r["construct_m3"] * n
        if r.get("base_assumed"):
            base_ids.append(pid)
        for w in r.get("warnings", []):
            warns.append(f"{p.get('id')}：{w}")
        rows.append({"id": pid, "count": n, "k": k_in,
                     "soil": p.get("soil"), "memo": p.get("memo", ""), **r})

    result = {
        "spec": "earthwork-quantity/v1",
        "method": "pit-frustum",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "precision_level": (contract.get("precision_level") or {}).get("level", "unknown"),
        "pits": rows,
        "totals": {
            "bill_m3": round(t_bill, 3),
            "construct_m3": round(t_cons, 3),
            "diff_m3": round(t_cons - t_bill, 3),
        },
        "assumptions": {
            "清单量": "垫层底面积 × 挖深（GB 50854/50857），不含工作面与放坡",
            "施工量": "坑底开挖尺寸，按支护形式取直壁 / 单级棱台 / 分级棱台",
            "体积公式": "拟柱体 V = H/6(A₁+A₂+4Am)，上下口不相似时亦为精确解",
        },
        "warnings": warns,
        "note": "清单量不含工作面与放坡；施工量按 support 取直壁/单级/分级。",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"结果：{out}")
    for r in rows:
        sup = {"slope": "放坡", "vertical": "直壁", "benched": f"分级×{r['levels']}"}[r["support"]]
        print(
            f"  {r['id']}×{r['count']}  {sup}  K={r['k']}  深{r['depth_m']}m  "
            f"清单 {r['bill_m3']:,.1f}  施工 {r['construct_m3']:,.1f}"
        )
    if base_ids:
        warns.append(f"{'、'.join(base_ids)} 未给垫层底尺寸 base_a/base_b，"
                     "清单量按坑底尺寸计；若坑底已含工作面，清单量会多算")
    print(f"合计：清单 {t_bill:,.1f} m³  施工 {t_cons:,.1f} m³  差 {t_cons - t_bill:,.1f} m³")
    for w in warns:
        print(f"提示：{w}")
    return EXIT_OK


def cmd_section(args) -> int:
    """断面法：线性工程（管沟、河道、路基、渠道）逐断面算面积、沿桩号积分。"""
    contract = {}
    if args.contract:
        contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
        if contract.get("spec") != "earthwork-contract/v1":
            print("契约 spec 不符，需 earthwork-contract/v1")
            return EXIT_BAD_INPUT

    secs, notes = load_sections(args.sections)
    if len(secs) < 2:
        print(f"断面有效数 {len(secs)}，断面法至少需 2 个断面才能沿桩号积分")
        for n in notes:
            print(f"  {n}")
        return EXIT_INSUFFICIENT

    warnings: list[str] = []
    blockers: list[str] = []
    mode = "design-line" if all(len(s.get("design") or []) >= 2 for s in secs) else "trench"
    mixed = [s for s in secs if len(s.get("design") or []) >= 2]
    if mixed and mode == "trench":
        warnings.append(
            f"{len(mixed)} 个断面带设计线、其余不带，已按沟槽参数模式计算；"
            "设计线被忽略，请确认是否本意"
        )

    # ---- 参数解析（缺参数一律阻断，不取默认值）
    k = args.k
    bottom_width = args.bottom_width
    bill_width = args.bill_width
    bottom_flat = args.bottom_flat
    support = args.support
    levels = max(1, int(args.levels or 1))
    berm_width = float(args.berm_width or 0.0)

    if mode == "trench":
        if support == "vertical":
            # 直壁支护：轮廓由钢板桩/排桩/土钉墙自身决定，坡率不参与几何
            if k:
                warnings.append(
                    f"已按直壁支护计算，K={k:g} 不参与轮廓，已忽略；"
                    "支护内净空按 --bottom-width 取"
                )
            k = 0.0
            if args.soil_class:
                warnings.append(
                    "直壁支护下土类不改变开挖轮廓，--soil-class 未取坡率；"
                    "土类只影响支护选型与定额套用"
                )
        else:
            if k is None and args.soil_class:
                got = lookup_slope_coefficient(args.soil_class)
                if got is None:
                    print(
                        f"土类「{args.soil_class}」在 rules/换算.json 无放坡系数参考值；"
                        "可选：一、二类土 / 三类土 / 四类土，或直接给 --k"
                    )
                    return EXIT_BAD_INPUT
                k, why_k = got
                warnings.append(why_k)
                if k > 0:
                    warnings.append("断面挖深逐桩不同，起坡点未逐断面判定；"
                                    "浅挖深段可能被按放坡计，需复核")
            if k is None:
                print("缺放坡系数：给 --k，或用 --soil-class 取规范参考值；"
                      "若两侧为钢板桩/排桩/土钉墙直壁，给 --support vertical。不得默认取 0。")
                return EXIT_BAD_INPUT
            if k == 0:
                warnings.append("K=0：按不放坡计算，须确认设计断面或已做支护")
                blockers.append("放坡系数为 0，按垂直开挖计，须确认设计与支护方案")
        if support == "benched":
            if levels < 2:
                print(f"--support benched 需 --levels ≥ 2（当前 {levels}）；单级放坡用 --support slope")
                return EXIT_BAD_INPUT
            if berm_width <= 0:
                warnings.append(
                    f"分级 {levels} 级但未给 --berm-width：马道宽 0 时逐级轮廓与单级放坡完全等价，"
                    "分级形同虚设"
                )
                blockers.append("分级放坡缺马道宽度，级间平台未体现，开口宽度不可信")
        if bottom_width is None:
            print("缺 --bottom-width（施工槽底宽，含工作面）")
            return EXIT_BAD_INPUT
        if bill_width is None and args.working_space is not None:
            bill_width = bottom_width - 2.0 * args.working_space
        if bill_width is None:
            bill_width = bottom_width
            warnings.append("未给清单底宽，按施工槽底宽计清单量（工作面与放坡已混入清单，偏大）")
            blockers.append("清单底宽未给定，清单量口径不确定")
        if bill_width > bottom_width + 1e-9:
            print(f"清单底宽 {bill_width} 大于施工槽底宽 {bottom_width}，口径矛盾")
            return EXIT_BAD_INPUT
    else:
        k = 0.0
        if support != "slope":
            warnings.append(
                f"设计线模式按设计断面直接求面积，--support {support} 不参与计算；"
                "分级台阶、直壁支护都应由设计断面线本身体现"
            )
    # ---- 水上 / 水下 / 清淤（水利口径）
    # 房建市政不涉及此分档；一旦给水位，就必须分到底，不允许"只拆一部分"。
    water_level = args.water_level
    water_source = args.water_level_source
    muck_depth = args.muck_depth
    sec_has_water = any(s.get("water_z") is not None for s in secs)
    have_water = water_level is not None or sec_has_water
    water_split_on = water_level is not None or muck_depth is not None or sec_has_water

    if water_split_on and mode == "trench":
        warnings.append(
            "沟槽模式不做水上/水下分档：沟槽内的水位问题应按湿土与施工排水另计，"
            "已忽略 --water-level 与 --muck-depth"
        )
        water_split_on = False
        water_level = muck_depth = None
        have_water = False

    if water_split_on:
        if not have_water:
            blockers.append("未给水位：只有淤泥层厚时无法拆出水上/水下，分档不成立")
            warnings.append(
                "缺 --water-level（或断面 water_z）：本结果只出清淤量，未拆水上/水下，"
                "不得用于水利计价"
            )
        elif not water_source and water_level is not None:
            blockers.append(
                "水位无出处：须给 --water-level-source（常水位/施工期水位/汛期水位，"
                "含取得时间与依据），否则水上水下单价拆分不可追溯"
            )
            warnings.append("已给水位但未记出处；水位取值本身就是水利结算争议点，必须写明来源与时段")
        missing_wz = [
            fmt_chainage(s["chainage"])
            for s in secs
            if (s.get("water_z") if s.get("water_z") is not None else water_level) is None
        ]
        # 逐断面水位只给了部分断面：这种"拆一半"的分档比不拆更危险，直接降级
        if missing_wz and have_water:
            blockers.append(f"{len(missing_wz)} 个断面缺水位（{', '.join(missing_wz[:3])}…），分档不完整")
            have_water = False
        if have_water and muck_depth is None:
            warnings.append(
                "未给淤泥层厚：只拆水上/水下，未单独计清淤。"
                "河道与水库若存在淤泥层，清淤单价与水下开挖不同，须按测深或杆探补厚度"
            )

    # ---- 逐断面面积
    rows: list[dict] = []
    for s in secs:
        ch = s["chainage"]
        if mode == "design-line":
            ar = area_between(s["ground"], s["design"])
            if not ar.get("ok"):
                warnings.append(f"{fmt_chainage(ch)} 断面无法求面积：{ar.get('reason')}")
                continue
            row = {
                "chainage": round(ch, 2),
                "label": fmt_chainage(ch),
                "cut_m2": round(ar["cut_m2"], 6),
                "fill_m2": round(ar["fill_m2"], 6),
                "area_m2": round(ar["cut_m2"], 6),
                "bill_m2": round(ar["cut_m2"], 6),
                "width_m": round(ar.get("width_m", 0.0), 2),
            }
            if water_split_on:
                wz = s.get("water_z")
                wz = float(wz) if wz is not None else water_level
                md = s.get("muck_depth")
                md = float(md) if md is not None else muck_depth
                tier = water_tier_area(s["ground"], s["design"], wz, md)
                if not tier.get("ok"):
                    warnings.append(f"{fmt_chainage(ch)} 水上/水下分档失败：{tier.get('reason')}")
                else:
                    row["water_z"] = round(float(wz), 3) if wz is not None else None
                    row["above_water_m2"] = round(tier.get("above_m2") or 0.0, 6)
                    row["below_water_m2"] = round(tier.get("below_m2") or 0.0, 6)
                    row["dredging_m2"] = round(tier.get("dredge_m2") or 0.0, 6)
                    row["tier_closure_pct"] = round(tier.get("closure_pct") or 0.0, 6)
            rows.append(row)
            continue

        bz = s.get("bottom_z")
        if bz is None:
            bz = bottom_flat
        if bz is None and args.pipe_invert is not None and args.bedding_thickness is not None:
            bz = args.pipe_invert - args.bedding_thickness
        if bz is None:
            print(f"{fmt_chainage(ch)} 断面缺槽底标高：给 bottom_z、--bottom-flat 或 --pipe-invert+--bedding-thickness")
            return EXIT_BAD_INPUT

        ar = trench_area(s["ground"], float(bz), float(bottom_width), float(k),
                         support=support, levels=levels, berm_width=berm_width)
        if not ar.get("ok"):
            warnings.append(f"{fmt_chainage(ch)} 断面：{ar.get('reason')}")
            continue

        bc = max(0.0, ar["depth_center_m"])
        rows.append(
            {
                "chainage": round(ch, 2),
                "label": fmt_chainage(ch),
                "bottom_z": round(float(bz), 3),
                "depth_center_m": round(ar["depth_center_m"], 3),
                "max_depth_m": round(ar["max_depth_m"], 3),
                "top_width_m": round(ar["top_width_m"], 2),
                "cut_m2": round(ar["cut_m2"], 6),
                "fill_m2": 0.0,
                "area_m2": round(ar["area_m2"], 6),
                "bill_m2": round(float(bill_width) * bc, 6),
                "width_m": round(ar["top_width_m"], 2),
                "wall_support": ar.get("support"),
            }
        )

    if len(rows) < len(secs):
        blockers.append(f"{len(secs)-len(rows)} 个断面求算失败被剔除")

    if len(rows) < 2:
        print("可用断面不足 2 个（面积求算失败），无法积分")
        for w in warnings:
            print(f"  {w}")
        return EXIT_INSUFFICIENT

    # ---- 桩号间距检查：大空档必须显式暴露
    gaps = []
    for a, b in zip(rows, rows[1:]):
        d = b["chainage"] - a["chainage"]
        if d <= 0:
            warnings.append(f"{a['label']} 与 {b['label']} 桩号非递增，已按输入顺序处理")
            continue
        if d > args.max_gap:
            gaps.append({"from": a["label"], "to": b["label"], "gap_m": round(d, 2)})
    if gaps:
        blockers.append(f"{len(gaps)} 处断面空档超限，该段为线性插值")
        warnings.append(
            f"{len(gaps)} 处断面间距超过 {args.max_gap:.0f}m（最大 {max(g['gap_m'] for g in gaps):.0f}m），"
            "该段为线性插值，起伏地形会失真，须补测断面或分段计算"
        )

    # ---- 井位：单列计算，并从沟槽长度中扣除重叠段
    span_start = rows[0]["chainage"]
    span_end = rows[-1]["chainage"]
    spans = [(span_start, span_end)]
    well_rows = []
    if args.wells and mode == "trench":
        wdata = json.loads(Path(args.wells).read_text(encoding="utf-8"))
        for w in wdata.get("wells", []):
            ch = float(w["chainage"])
            length = float(w.get("length", 0.0))
            a, b = ch - length / 2.0, ch + length / 2.0
            r = pit_volume(
                float(w.get("a", w.get("width", 1.5))),
                float(w.get("b", w.get("width", 1.5))),
                float(w["depth"]),
                float(w.get("k", k)),
            )
            if not r.get("ok"):
                warnings.append(f"井 {w.get('id','')} 参数异常：{r.get('reason')}")
                continue
            cnt = int(w.get("count", 1))
            well_rows.append(
                {
                    "id": w.get("id", ""),
                    "chainage": round(ch, 2),
                    "label": fmt_chainage(ch),
                    "cover_length_m": round(length, 2),
                    "count": cnt,
                    "bill_m3": round(r["bill_m3"] * cnt, 3),
                    "construct_m3": round(r["construct_m3"] * cnt, 3),
                }
            )
            if a <= span_start and b >= span_end:
                spans = []
            else:
                spans = subtract_spans(spans, (max(a, span_start), min(b, span_end)))
        if well_rows:
            warnings.append(
                f"{len(well_rows)} 座井已从沟槽长度中扣除 {sum(w['cover_length_m'] for w in well_rows):.1f}m，"
                "井体与沟槽不重复计量；请核对井位是否落在沟槽范围内"
            )

    # ---- 沿桩号积分
    cut_v, seg_cut = integrate_along(rows, "area_m2", spans, args.method)
    fill_v, _ = integrate_along(rows, "fill_m2", spans, args.method)
    bill_v, seg_bill = integrate_along(rows, "bill_m2", spans, args.method)
    alt_v = 0.0
    if mode == "trench":
        alt_method = "frustum" if args.method == "avg" else "avg"
        alt_v, _ = integrate_along(rows, "area_m2", spans, alt_method)

    length = sum(min(b, span_end) - max(a, span_start) for a, b in spans if b > a)

    # ---- 管道与垫层扣除
    pipe_v = 0.0
    bedding_v = 0.0
    if mode == "trench":
        if args.pipe_od:
            pipe_v = math.pi * (float(args.pipe_od) / 2.0) ** 2 * length * int(args.pipe_count or 1)
        if args.bedding_thickness:
            bedding_v = float(bill_width) * float(args.bedding_thickness) * length
    backfill = max(0.0, cut_v - pipe_v - bedding_v)

    # ---- 水上 / 水下 / 清淤汇总
    # 自检恒等式：水上 + 水下 ≡ 总挖方。闭合差超 0.01% 即判分档不可用，
    # 因为这类偏差不是舍入，而是切分逻辑出错，不能"看起来差不多"就放过去。
    water_split = None
    muck_given = muck_depth is not None or any(s.get("muck_depth") is not None for s in secs)
    if water_split_on:
        above_v = below_v = 0.0
        if have_water:
            above_v, _ = integrate_along(rows, "above_water_m2", spans, args.method)
            below_v, _ = integrate_along(rows, "below_water_m2", spans, args.method)
        dredge_v = 0.0
        if muck_given:
            dredge_v, _ = integrate_along(rows, "dredging_m2", spans, args.method)
        closure = None
        if have_water and cut_v > 1e-9:
            closure = abs(above_v + below_v - cut_v) / cut_v * 100.0
            if closure > 0.01:
                blockers.append(f"水上/水下闭合差 {closure:.3f}%（水上+水下 ≠ 总挖方），分档不可用")
        if dredge_v > below_v + 1e-6 and have_water:
            warnings.append(
                f"清淤量 {dredge_v:,.1f} m³ 超水下开挖 {below_v:,.1f} m³："
                "部分淤泥层位于水位以上，须按图示分别计价，不得整体套用水下单价"
            )
        if have_water and below_v <= 1e-9 and cut_v > 1e-9:
            warnings.append("水下开挖为 0：水位低于设计开挖面，确认水位是否取错（常水位 vs 施工期水位）")
        water_split = {
            "enabled": True,
            "scope": "water+dredging" if have_water else "dredging-only",
            "water_level": (water_level if water_level is not None else "per-section") if have_water else None,
            "water_level_source": water_source if have_water else None,
            "muck_depth_m": muck_depth,
            "above_water_m3": round(above_v, 3) if have_water else None,
            "below_water_m3": round(below_v, 3) if have_water else None,
            "dredging_m3": round(dredge_v, 3) if muck_given else None,
            "below_water_excl_dredging_m3": (
                round(max(0.0, below_v - dredge_v), 3) if (muck_given and have_water) else None
            ),
            "closure_pct": round(closure, 4) if closure is not None else None,
            "principle": (
                "水上加水下等于总挖方；清淤为水下开挖的子集，只单列不叠加。"
                "水利口径按设计断面计量，超挖、超深、超宽不进清单量（在综合单价中考虑）。"
            ),
        }

    # 断面法精度由断面间距决定：20m 以内是施工图断面精度，50m 以外只能算概算
    spacing = [b["chainage"] - a["chainage"] for a, b in zip(rows, rows[1:]) if b["chainage"] > a["chainage"]]
    max_spacing = max(spacing) if spacing else 0.0
    if max_spacing <= 20:
        derived, band = "B", "±5%"
    elif max_spacing <= 50:
        derived, band = "C", "±10~15%"
    else:
        derived, band = "D", ">±20%"
        blockers.append(f"最大断面间距 {max_spacing:.0f}m 超 50m，只能作概算")

    rank = {"A": 0, "B": 1, "C": 2, "D": 3}
    c_level = (contract.get("precision_level") or {}).get("level")
    level, band = derived, band
    if c_level in rank and rank[c_level] > rank[derived]:
        level = c_level
        band = {"A": "±2~3%", "B": "±5%", "C": "±10~15%", "D": ">±20%"}[c_level]
        warnings.append(f"契约档位 {c_level} 低于断面间距对应档位 {derived}，按较低档取用")

    final = level in ("A", "B") and not blockers
    if not final:
        warnings.append("本结果 final_quantity=false：" + "；".join(blockers) if blockers
                        else "本结果 final_quantity=false：精度档位不足")

    result = {
        "spec": "earthwork-quantity/v1",
        "method": "section",
        "mode": mode,
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "contract": str(args.contract) if args.contract else None,
        "project": (contract.get("project_key") or {}).get("project", ""),
        "zone": (contract.get("project_key") or {}).get("zone", ""),
        "precision_level": level,
        "precision_band": band,
        "final_quantity": final,
        "max_section_spacing_m": round(max_spacing, 2),
        "integration": args.method,
        "parameters": {
            "k": k,
            "bottom_width_m": bottom_width,
            "bill_width_m": bill_width,
            "design_mode": mode,
            "wall_support": support if mode == "trench" else "per-design-line",
            "bench_levels": levels if (mode == "trench" and support == "benched") else 1,
            "berm_width_m": berm_width if (mode == "trench" and support == "benched") else 0.0,
            "max_gap_m": args.max_gap,
            "water_level": water_level,
            "water_level_source": water_source,
            "muck_depth_m": muck_depth,
        },
        "quantity": {
            "method": "section",
            "cut_m3": round(cut_v, 3),
            "fill_m3": round(fill_v, 3),
            "net_m3": round(cut_v - fill_v, 3),
            "area_m2": round(sum(r["area_m2"] for r in rows), 3),
        },
        "totals": {
            "construct_m3": round(cut_v, 3),
            "bill_m3": round(bill_v, 3),
            "diff_m3": round(cut_v - bill_v, 3),
            "cut_m3": round(cut_v, 3),
            "fill_m3": round(fill_v, 3),
            "length_m": round(length, 2),
        },
        "water_split": water_split,
        # 棱台法只对沟槽截面有意义（梯形随深度变化），设计线断面的形状由设计线决定，
        # 换积分法不产生新的信息，故不输出，避免计算书里出现 0.0 的假校核。
        "check_alternate_integration": (
            {
                "method": "frustum" if args.method == "avg" else "avg",
                "volume_m3": round(alt_v, 3),
                "diff_pct": round((alt_v - cut_v) / cut_v * 100, 2) if cut_v else None,
            }
            if mode == "trench"
            else None
        ),
        "sections": rows,
        "segments": seg_cut,
        "wells": well_rows,
        "excluded_length_m": round(sum(w["cover_length_m"] for w in well_rows), 2),
        "deductions": {"pipe_m3": round(pipe_v, 3), "bedding_m3": round(bedding_v, 3)},
        "backfill_m3": round(backfill, 3),
        "gaps": gaps,
        "warnings": warnings,
        "blockers": blockers,
        "notes": notes,
        "status": "ok" if final else "review_required",
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"结果：{out}")
    print(f"模式：{mode}  断面 {len(rows)} 个  计入长度 {length:.1f} m  积分 {args.method}")
    if mode == "trench":
        sup_txt = {"slope": f"放坡 1:{k:g}", "vertical": "直壁支护",
                   "benched": f"分级×{levels}（马道 {berm_width:g}m）"}[support]
        print(f"槽壁：{sup_txt}  槽底宽 {bottom_width:g} m  清单底宽 {bill_width:g} m")
    print(f"挖方 {cut_v:,.1f} m³  填方 {fill_v:,.1f} m³  清单 {bill_v:,.1f} m³  差 {cut_v - bill_v:,.1f} m³")
    if mode == "trench" and alt_v:
        print(f"校核：另一种积分法 {alt_v:,.1f} m³，差 {(alt_v-cut_v)/cut_v*100:+.2f}%")
    if well_rows:
        print(f"井位 {len(well_rows)} 座，单列 {sum(w['construct_m3'] for w in well_rows):,.1f} m³，"
              f"已扣沟槽长度 {result['excluded_length_m']:.1f} m")
    if pipe_v or bedding_v:
        print(f"回填扣除：管道 {pipe_v:,.1f} m³  垫层 {bedding_v:,.1f} m³  → 回填 {backfill:,.1f} m³")
    if water_split:
        ws = water_split
        if ws.get("scope") == "dredging-only":
            print(f"水利分档：未给水位，只出清淤 {ws.get('dredging_m3',0) or 0:,.1f} m³（未拆水上/水下）")
        else:
            wl_txt = ws["water_level"] if ws["water_level"] != "per-section" else "逐断面"
            print(f"水利分档（水位 {wl_txt}）：水上 {ws['above_water_m3']:,.1f}  "
                  f"水下 {ws['below_water_m3']:,.1f}", end="")
            if ws.get("dredging_m3") is not None:
                print(f"  其中清淤 {ws['dredging_m3']:,.1f}"
                      f"（水下非清淤 {ws['below_water_excl_dredging_m3']:,.1f}）", end="")
            print(f"  闭合差 {ws['closure_pct']}%")
    for w in warnings:
        print(f"  [提示] {w}")
    return EXIT_OK


# ---------------------------------------------------------------- 回填
#
# 四类回填的几何完全不同，但共享同一套「材料 → 状态 → 量」的口径：
#   夯实后体积（清单口径）→ 天然密实（自平衡/备土）→ 虚方（运输）
#   粒料类（级配砂石等）不走天然密实，直接实体体积 ×(1+损耗) 计采购。
# 所有系数读 rules/换算.json，不在此硬编码。


def _rules() -> dict:
    p = Path(__file__).resolve().parent.parent / "rules" / "换算.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _factor(rules: dict, src: str, dst: str, default: float) -> float:
    try:
        return float(rules["状态换算"][src][dst])
    except (KeyError, TypeError, ValueError):
        return default


def material_class(rules: dict, name: str | None) -> tuple[str, bool]:
    """返回 (材料类别, 是否已识别)。未识别按土方类处理但要求人工确认。"""
    name = (name or "素土").strip()
    table = (rules.get("回填材料") or {}).get("分类") or {}
    for cls, names in table.items():
        if name in names:
            return cls, True
    for cls, names in table.items():
        for n in names:
            if n and n in name:
                return cls, True
    return "土方类", False


def _num(it: dict, key: str, label: str, blocks: list[str], iid: str,
         required: bool = True) -> float | None:
    v = it.get(key)
    if v is None:
        if required:
            blocks.append(f"{iid}：缺{label}（{key}）")
        return None
    try:
        v = float(v)
    except (TypeError, ValueError):
        blocks.append(f"{iid}：{label}（{key}）不是数值")
        return None
    if v <= 0:
        blocks.append(f"{iid}：{label}（{key}）须为正数，当前 {v}")
        return None
    return v


def backfill_item(it: dict, rules: dict) -> dict:
    """单项回填量（夯实后 = 设计图示尺寸）。返回带明细、口径与警示的字典。"""
    iid = str(it.get("id") or "")
    typ = str(it.get("type") or "").strip()
    material = str(it.get("material") or "素土").strip()
    warns: list[str] = []
    blocks: list[str] = []
    detail: dict = {}
    volume = 0.0

    if typ == "肥槽":
        k = float(it.get("k") or 0)
        if k > 0:
            blocks.append(
                f"{iid}：肥槽给定了放坡系数 K={k}。肥槽是沿支护面垂直回填，"
                "按放坡计会把放坡三角体积当成肥槽，虚增可达 30% 以上"
            )
        mode = str(it.get("mode") or "profile").strip()
        if mode == "profile":
            L = _num(it, "length", "外墙周长或肥槽长度", blocks, iid)
            W = _num(it, "width", "肥槽净宽", blocks, iid)
            D = _num(it, "depth", "回填深度", blocks, iid)
            if L and W and D:
                volume = L * W * D
                detail = {"mode": "profile", "length_m": L,
                          "net_width_m": W, "depth_m": D}
                if W > 3.0:
                    warns.append(f"{iid}：肥槽净宽 {W} m 超常规（0.8~1.5m），"
                                 "确认是按支护净空而非放坡开挖后的宽度")
                if W < 0.5:
                    warns.append(f"{iid}：肥槽净宽 {W} m 小于 0.5m，"
                                 "无支模与夯实作业空间，核对设计或支护方案")
        elif mode == "difference":
            exc = _num(it, "excavation_net_m3", "开挖净空体积（支护内，不含放坡）", blocks, iid)
            struct = _num(it, "structure_m3", "地下室外轮廓体积（含防水保护层）", blocks, iid)
            cush = _num(it, "cushion_m3", "垫层及外扩体积", blocks, iid, required=False) or 0.0
            if exc and struct:
                volume = exc - struct - cush
                detail = {"mode": "difference", "excavation_net_m3": exc,
                          "structure_m3": struct, "cushion_m3": cush}
                if volume <= 0:
                    blocks.append(f"{iid}：开挖净空 {exc} − 结构 {struct} − 垫层 {cush} "
                                  f"= {volume:.1f}，回填量不可为正，参数有误"
                                  "（常见原因：把含放坡的施工量当净空，或结构体积含了垫层）")
        else:
            blocks.append(f"{iid}：肥槽 mode 只能是 profile 或 difference，当前 {mode}")

    elif typ in ("顶板覆土", "车库顶板"):
        A = _num(it, "area", "覆土面积", blocks, iid)
        top, gnd = it.get("top_z"), it.get("ground_z")
        if top is None or gnd is None:
            blocks.append(f"{iid}：顶板覆土须给 top_z（顶板顶标高）与 ground_z（设计室外地坪）")
        elif A:
            T = float(gnd) - float(top)
            if T <= 0:
                blocks.append(f"{iid}：设计地坪 {gnd} 不高于顶板顶 {top}，无覆土空间（覆土厚 {T:.2f} m）")
            else:
                base = A * T
                deduct = float(it.get("deduct_m3") or 0)
                volume = base - deduct
                detail = {"mode": "slab", "area_m2": A, "top_z": float(top),
                          "ground_z": float(gnd), "thickness_m": round(T, 3),
                          "gross_m3": round(base, 3), "deduct_m3": deduct}
                if volume <= 0:
                    blocks.append(f"{iid}：扣除 {deduct} 后覆土量为 {volume:.1f}，扣减项异常")
                if T > 1.5:
                    warns.append(f"{iid}：覆土总厚 {T:.2f} m 偏大，须按结构荷载、"
                                 "排水层与种植构造复核，不得只按建筑找坡取值")
                if deduct > 0 and deduct > base * 0.4:
                    warns.append(f"{iid}：扣减占毛量 {deduct/base:.0%}，"
                                 "确认采光井、通风井、上翻梁是否重复扣减")
                layers = it.get("layers") or []
                if layers:
                    s = sum(float(x.get("thickness") or 0) for x in layers)
                    if abs(s - T) > 0.05:
                        blocks.append(
                            f"{iid}：分层厚度合计 {s:.2f} m ≠ 覆土总厚 {T:.2f} m"
                            "（差值来自排水层/隔根层或标高取值不一致，须对齐）"
                        )
                    # 分层与总厚一致时按体积比例分摊扣减；不一致说明有构造层漏项，
                    # 此时按物理厚度（面积×厚）给值，让缺口在表里显现出来
                    consistent = abs(s - T) <= 0.05
                    rows = []
                    for x in layers:
                        th = float(x.get("thickness") or 0)
                        vol = volume * th / s if (consistent and s) else A * th
                        rows.append({
                            "name": x.get("name") or "未命名",
                            "thickness_m": round(th, 3),
                            "area_m2": A,
                            "volume_m3": round(vol, 3),
                        })
                    detail["layers"] = rows
                    detail["layers_consistent"] = consistent
                else:
                    warns.append(f"{iid}：未分层。种植土容重小可厚、普通回填土容重大，"
                                 "混成一个材料量会导致荷载校核与单价都失真")

    elif typ == "种植土":
        layers = it.get("layers") or []
        if not layers:
            blocks.append(f"{iid}：种植土须给分层（乔木/灌木/草坪/地被各自的 area 与 thickness）")
        else:
            tot_area = sum(float(x.get("area") or 0) for x in layers)
            raw = sum(float(x.get("area") or 0) * float(x.get("thickness") or 0) for x in layers)
            deduct_area = float(it.get("deduct_area") or 0)
            if tot_area <= 0:
                blocks.append(f"{iid}：分层面积合计为 0")
            elif deduct_area >= tot_area:
                blocks.append(f"{iid}：扣除面积 {deduct_area} ≥ 种植面积 {tot_area}，无种植土")
            else:
                f = (tot_area - deduct_area) / tot_area
                volume = raw * f
                detail = {"mode": "planting", "area_m2": round(tot_area, 2),
                          "deduct_area_m2": deduct_area, "deduct_ratio": round(1 - f, 4),
                          "layers": [{
                              "name": x.get("name") or "未命名",
                              "area_m2": float(x.get("area") or 0),
                              "thickness_m": float(x.get("thickness") or 0),
                              "volume_m3": round(float(x.get("area") or 0) *
                                                 float(x.get("thickness") or 0) * f, 3),
                          } for x in layers]}
                if len(layers) == 1:
                    nm = str(layers[0].get("name") or "")
                    if any(x in nm for x in ("综合", "统一", "平均", "全部", "不分")):
                        blocks.append(
                            f"{iid}：层名「{nm}」表明种植土按单一厚度合并计。"
                            "乔木、灌木、草坪、地被设计厚度不同，合并后无法按图示计量"
                        )
                    else:
                        warns.append(f"{iid}：只有一种种植类型与厚度，"
                                     "确认场地内确无乔木、灌木等不同厚度要求")
                ths = {round(float(x.get("thickness") or 0), 2) for x in layers}
                if len(ths) == 1 and len(layers) > 1:
                    warns.append(f"{iid}：多个种植类型用了同一厚度 {list(ths)[0]} m，核对设计")

    elif typ == "换填":
        A = _num(it, "area", "换填范围面积", blocks, iid)
        D = _num(it, "depth", "换填深度", blocks, iid)
        if A and D:
            volume = A * D
            detail = {"mode": "replacement", "area_m2": A, "depth_m": D}
            if D > 3.0:
                warns.append(f"{iid}：换填深度 {D} m 超 3m，须确认支护与分层碾压方案，"
                             "并按地勘软弱层底标高复核是否真需换到底")
            if not it.get("boundary_source"):
                warns.append(f"{iid}：换填范围未注明边界来源。软弱层分布不规则，"
                             "按矩形计会同时出现多算与少算，须与地勘分层平面图对齐")
    else:
        blocks.append(f"{iid}：未知回填类型「{typ}」，只支持 肥槽/顶板覆土/种植土/换填")

    # ---- 材料与状态口径 ----
    cls, known = material_class(rules, material)
    k_nat = _factor(rules, "夯实后", "天然密实", 1.15)
    k_loose = _factor(rules, "天然密实", "虚方", 1.30)
    loss_default = float((rules.get("回填材料") or {}).get("粒料损耗率", 0.025))
    loss = float(it.get("loss_rate")) if it.get("loss_rate") is not None else loss_default

    no_fill = set((rules.get("土类分级") or {}).get("不可回填") or [])
    non_substitutable = set((rules.get("回填材料") or {}).get("不可替代") or [])
    source = it.get("source")
    if source is None:
        source = "外购" if (cls == "粒料类" or material == "种植土") else "场内"
    if source == "场内" and material in no_fill:
        if material == "种植土" and typ in ("种植土", "顶板覆土", "车库顶板"):
            # 种植土用于种植本身是正当用途，但必须有表土剥离存放记录，否则应按外购计
            if not blocks:
                warns.append(
                    f"{iid}：种植土取自现场，须有表土剥离与存放记录；"
                    "无记录的按外购计，不得冲抵挖方"
                )
        else:
            blocks.append(
                f"{iid}：材料「{material}」属不可回填土，不得计入可利用回填方（须单列外弃）"
            )

    # 质量提示只在几何与口径都没问题时才给，避免阻断项被噪声淹没
    if not blocks:
        if not known:
            warns.append(f"{iid}：材料「{material}」不在换算表分类中，按土方类处理，请确认")
        if source == "场内" and material in non_substitutable and material != "种植土":
            warns.append(f"{iid}：材料「{material}」通常须外购或掺配，请确认场内确有合格料源")

    natural = purchase = transport = None
    if cls == "土方类":
        natural = volume * k_nat
        if source == "外购":
            purchase = natural
            transport = natural * k_loose
    else:
        purchase = volume * (1 + loss)
        transport = purchase * k_loose

    comp = it.get("compaction")
    if comp is not None:
        comp = float(comp)
        if not (0.8 <= comp <= 1.0):
            warns.append(f"{iid}：压实系数 {comp} 不在 0.80~1.00，单位或取值有误")
        elif comp < 0.90:
            warns.append(f"{iid}：压实系数 {comp} 低于 0.90，回填沉降风险高，须按设计要求复核")
    else:
        if not blocks and cls == "土方类":
            warns.append(f"{iid}：未给压实系数，备土量按通用系数 1.15 折算，"
                         "须按设计压实系数（通常 0.93~0.97）复核")

    return {
        "id": iid,
        "type": typ,
        "material": material,
        "material_class": cls,
        "source": source,
        "volume_compacted_m3": round(volume, 3),
        "natural_demand_m3": round(natural, 3) if natural is not None else None,
        "purchase_m3": round(purchase, 3) if purchase is not None else None,
        "transport_loose_m3": round(transport, 3) if transport is not None else None,
        "compaction": comp,
        "loss_rate": round(loss, 4) if cls == "粒料类" else None,
        "detail": detail,
        "warnings": warns,
        "blockers": blocks,
    }


def cmd_backfill(args) -> int:
    contract = {}
    if args.contract:
        contract = json.loads(Path(args.contract).read_text(encoding="utf-8"))
        if contract.get("spec") != "earthwork-contract/v1":
            print("契约 spec 不符，需 earthwork-contract/v1")
            return EXIT_BAD_INPUT

    rules = _rules()
    data = json.loads(Path(args.items).read_text(encoding="utf-8"))
    items = data.get("items") or data.get("backfill") or []
    if not items:
        print("回填清单无 items 数组")
        return EXIT_BAD_INPUT

    rows = [backfill_item(it, rules) for it in items]

    warnings: list[str] = []
    blockers: list[str] = []
    for r in rows:
        warnings.extend(r["warnings"])
        blockers.extend(r["blockers"])

    # 方量为 0 或负的分项不得进入合计，否则一个参数错就污染整个汇总
    valid = [r for r in rows if r["volume_compacted_m3"] > 0]
    excluded = [{"id": r["id"], "volume_compacted_m3": r["volume_compacted_m3"],
                 "reason": "；".join(r["blockers"]) or "方量不为正"}
                for r in rows if r["volume_compacted_m3"] <= 0]
    if excluded:
        blockers.append(f"{len(excluded)} 个分项方量不为正，已剔除出合计："
                        + "、".join(e["id"] for e in excluded))

    t_comp = sum(r["volume_compacted_m3"] for r in valid)
    t_nat = sum(r["natural_demand_m3"] or 0 for r in valid)
    t_buy = sum(r["purchase_m3"] or 0 for r in valid)
    t_trans = sum(r["transport_loose_m3"] or 0 for r in valid)

    by_type: dict[str, dict] = {}
    by_mat: dict[str, dict] = {}
    for r in valid:
        for bucket, key in ((by_type, r["type"]), (by_mat, r["material"])):
            b = bucket.setdefault(key, {"compacted_m3": 0.0, "natural_m3": 0.0,
                                        "purchase_m3": 0.0, "items": 0})
            b["compacted_m3"] += r["volume_compacted_m3"]
            b["natural_m3"] += r["natural_demand_m3"] or 0
            b["purchase_m3"] += r["purchase_m3"] or 0
            b["items"] += 1

    def _rounded(d: dict) -> dict:
        return {k: {kk: round(vv, 3) if isinstance(vv, float) else vv
                    for kk, vv in v.items()} for k, v in d.items()}

    level = (contract.get("precision_level") or {}).get("level") or "B"
    final = level in ("A", "B") and not blockers
    if not final and blockers:
        warnings.append("存在阻断项，结果不可用于报价或结算，须先消除")

    res = {
        "spec": "earthwork-backfill/v1",
        "method": "backfill",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "project": contract.get("project") or data.get("project") or "",
        "zone": contract.get("zone") or data.get("zone") or "",
        "precision_level": level,
        "precision_band": {"A": "±2~3%", "B": "±5%"}.get(level, "±10~20%"),
        "final_quantity": final,
        "items": rows,
        "totals": {
            "compacted_m3": round(t_comp, 3),
            "natural_m3": round(t_nat, 3),
            "purchase_m3": round(t_buy, 3),
            "transport_loose_m3": round(t_trans, 3),
        },
        "by_type": _rounded(by_type),
        "by_material": _rounded(by_mat),
        "excluded_items": excluded,
        "warnings": warnings,
        "blockers": blockers,
        "coefficients": {
            "夯实后→天然密实": _factor(rules, "夯实后", "天然密实", 1.15),
            "天然密实→虚方": _factor(rules, "天然密实", "虚方", 1.30),
            "粒料损耗率": float((rules.get("回填材料") or {}).get("粒料损耗率", 0.025)),
        },
        "note": ("回填量按设计图示尺寸（夯实后）计算，即清单口径；"
                 "超挖回填、放坡侵占部分未计入，须按施工方案与现场签证另计。"),
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"结果：{out}")
    for r in rows:
        if r["volume_compacted_m3"] <= 0:
            tag = "  [剔除，不计入合计] " + "；".join(r["blockers"])
        elif r["blockers"]:
            tag = "  [阻断] " + "；".join(r["blockers"])
        else:
            tag = ""
        print(f"  {r['id']} {r['type']}·{r['material']}  "
              f"夯实后 {r['volume_compacted_m3']:,.1f} m³"
              + (f"  天然密实 {r['natural_demand_m3']:,.1f}" if r["natural_demand_m3"] else "")
              + (f"  外购 {r['purchase_m3']:,.1f}" if r["purchase_m3"] else "")
              + tag)
    print(f"合计：夯实后 {t_comp:,.1f} m³　折天然密实 {t_nat:,.1f} m³")
    if t_buy:
        print(f"　　　外购材料 {t_buy:,.1f} m³　运输虚方 {t_trans:,.1f} m³")
    print(f"精度 {level} 档　可用于正式量：{'是' if final else '否'}")
    if warnings:
        for w in warnings[:8]:
            print(f"  ! {w}")
        if len(warnings) > 8:
            print(f"  ! 另有 {len(warnings)-8} 条，见结果 JSON 的 warnings")
    return EXIT_OK if not blockers else EXIT_BAD_INPUT


def render_backfill_report(res: dict, contract: dict) -> list[str]:
    """回填量计算书。四类回填几何不同，但口径必须同源，故单列一节讲换算。"""
    tot = res.get("totals") or {}
    items = res.get("items") or []
    coef = res.get("coefficients") or {}
    L: list[str] = []
    head = [p for p in (res.get("project", ""), res.get("zone", "")) if p]
    L.append("# 土方回填量计算书" + (" · " + " ".join(head) if head else ""))
    L.append("")
    L.append(f"生成时间：{res.get('generated_at','')}")
    L.append("")
    L.append("## 一、结论")
    L.append("")
    L.append("| 项 | 数值 | 说明 |")
    L.append("|---|---|---|")
    L.append(f"| 回填量（夯实后） | {tot.get('compacted_m3',0):,.1f} m³ | 清单口径，按设计图示尺寸 |")
    L.append(f"| 折天然密实 | {tot.get('natural_m3',0):,.1f} m³ | 备土总量，含场内土方与需外购的土方类 |")
    if tot.get("purchase_m3"):
        L.append(f"| 外购材料 | {tot.get('purchase_m3',0):,.1f} m³ | 粒料含损耗，不参与挖方抵扣 |")
    if tot.get("transport_loose_m3"):
        L.append(f"| 运输虚方 | {tot.get('transport_loose_m3',0):,.1f} m³ | 外购进场运输口径 |")
    L.append(f"| 分项数 | {len(items)} 项 | 见第二节明细 |")
    L.append("")
    band = f"（{res.get('precision_band')}）" if res.get("precision_band") else ""
    L.append(f"**精度档位：{res.get('precision_level','unknown')}{band}　"
             f"可用于正式量：{'是' if res.get('final_quantity') else '否'}**")
    L.append("")
    if not res.get("final_quantity"):
        L.append("> 本结果 `final_quantity=false`，只能用于方案比选与内部测算，不得作为报价或结算依据。")
        L.append("")
    L.append("> 本表为设计图示净量。超挖回填、放坡侵占、工作面超填均不在其中，"
             "须按施工方案与现场签证单列。")
    L.append("")

    L.append("## 二、分项明细")
    L.append("")
    L.append("| 编号 | 类型 | 材料 | 来源 | 夯实后 m³ | 天然密实 m³ | 外购 m³ | 几何依据 |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in items:
        d = r.get("detail") or {}
        m = d.get("mode")
        if m == "profile":
            basis = f"周长 {d.get('length_m')} × 净宽 {d.get('net_width_m')} × 深 {d.get('depth_m')}"
        elif m == "difference":
            basis = (f"净空 {d.get('excavation_net_m3')} − 结构 {d.get('structure_m3')} "
                     f"− 垫层 {d.get('cushion_m3')}")
        elif m == "slab":
            basis = (f"{d.get('area_m2')} ㎡ × 厚 {d.get('thickness_m')} m "
                     f"− 扣 {d.get('deduct_m3')}")
        elif m == "planting":
            basis = (f"{d.get('area_m2')} ㎡ 分层，扣面积比 "
                     f"{d.get('deduct_ratio',0)*100:.0f}%")
        elif m == "replacement":
            basis = f"{d.get('area_m2')} ㎡ × 深 {d.get('depth_m')} m"
        else:
            basis = "—"
        nat = f"{r['natural_demand_m3']:,.1f}" if r.get("natural_demand_m3") else "—"
        buy = f"{r['purchase_m3']:,.1f}" if r.get("purchase_m3") else "—"
        L.append(f"| {r.get('id')} | {r.get('type')} | {r.get('material')} | {r.get('source')} "
                 f"| {r.get('volume_compacted_m3',0):,.1f} | {nat} | {buy} | {basis} |")
    L.append("")

    excl = res.get("excluded_items") or []
    if excl:
        L.append("### 已剔除分项")
        L.append("")
        L.append("下列分项方量不为正或参数自相矛盾，**未计入合计**，须修正后重算：")
        L.append("")
        L.append("| 编号 | 计算方量 m³ | 原因 |")
        L.append("|---|---|---|")
        for e in excl:
            L.append(f"| {e['id']} | {e['volume_compacted_m3']:,.1f} | {e['reason']} |")
        L.append("")

    layered = [r for r in items if (r.get("detail") or {}).get("layers")]
    if layered:
        L.append("### 分层构造")
        L.append("")
        L.append("| 编号 | 层名 | 厚度 m | 面积 ㎡ | 体积 m³ |")
        L.append("|---|---|---|---|---|")
        for r in layered:
            for ly in r["detail"]["layers"]:
                area = f"{ly['area_m2']:,.1f}" if ly.get("area_m2") is not None else "—"
                L.append(f"| {r.get('id')} | {ly.get('name')} | {ly.get('thickness_m')} "
                         f"| {area} | {ly.get('volume_m3',0):,.1f} |")
        if any((r.get("detail") or {}).get("layers_consistent") is False for r in layered):
            L.append("")
            L.append("> 分层合计与覆土总厚不一致的分项，体积按物理厚度（面积×厚）列示；"
                     "与分项量的差额即为漏掉的构造层（排水层、隔根层、过滤层）。")
        L.append("")

    by_mat = res.get("by_material") or {}
    if by_mat:
        L.append("## 三、按材料汇总")
        L.append("")
        L.append("| 材料 | 分项数 | 夯实后 m³ | 天然密实 m³ | 外购 m³ |")
        L.append("|---|---|---|---|---|")
        for k, v in sorted(by_mat.items(), key=lambda kv: -kv[1]["compacted_m3"]):
            buy = f"{v['purchase_m3']:,.1f}" if v.get("purchase_m3") else "—"
            nat = f"{v['natural_m3']:,.1f}" if v.get("natural_m3") else "—"
            L.append(f"| {k} | {v['items']} | {v['compacted_m3']:,.1f} "
                     f"| {nat} | {buy} |")
        L.append("")

    by_type = res.get("by_type") or {}
    if by_type:
        L.append("## 四、按类型汇总")
        L.append("")
        L.append("| 类型 | 分项数 | 夯实后 m³ | 占比 |")
        L.append("|---|---|---|---|")
        t = tot.get("compacted_m3", 0) or 0
        for k, v in sorted(by_type.items(), key=lambda kv: -kv[1]["compacted_m3"]):
            share = v["compacted_m3"] / t * 100 if t else 0
            L.append(f"| {k} | {v['items']} | {v['compacted_m3']:,.1f} | {share:.1f}% |")
        L.append("")

    L.append("## 五、换算口径")
    L.append("")
    L.append("| 换算 | 系数 | 用途 |")
    L.append("|---|---|---|")
    L.append(f"| 夯实后 → 天然密实 | {coef.get('夯实后→天然密实')} | 备土量、与挖方同口径比较 |")
    L.append(f"| 天然密实 → 虚方 | {coef.get('天然密实→虚方')} | 运输与装车计量 |")
    L.append(f"| 粒料损耗率 | {coef.get('粒料损耗率')} | 级配砂石等外购材料采购量 |")
    L.append("")
    L.append("系数来自 `rules/换算.json`，可按项目所在地定额覆盖。")
    L.append("")

    ws = res.get("warnings") or []
    bs = res.get("blockers") or []
    L.append("## 六、风险与缺项")
    L.append("")
    if not ws and not bs:
        L.append("无。")
        L.append("")
    if bs:
        L.append("**阻断项（须先消除才能作为正式量）：**")
        L.append("")
        for b in bs:
            L.append(f"- {b}")
        L.append("")
    if ws:
        L.append("**提示项：**")
        L.append("")
        for w in ws:
            L.append(f"- {w}")
        L.append("")

    L.append("## 七、复算说明")
    L.append("")
    L.append("本计算书由回填清单确定性重算，同输入必得同结果。复算命令：")
    L.append("")
    L.append("```bash")
    L.append("python3 scripts/volume_calc.py backfill --items 回填清单.json \\")
    L.append("  --contract 土方契约.json --out 回填结果.json")
    L.append("python3 scripts/volume_calc.py report --result 回填结果.json --out 计算书.md")
    L.append("```")
    L.append("")
    L.append("对账要点：先核几何依据（净宽是否含工作面、覆土厚是否含构造层），"
             "再核材料来源（场内还是外购），最后核系数。三者任一变动，方量均须重算。")
    L.append("")
    return L


# ---------------- 部位台账（ledger） ----------------
#
# 为什么单独一层：site/pit/section/backfill 各自出量，而工程上对量的单位是「部位」。
# 商业土方软件最后也是按部位汇总成 挖方／填方／余方弃置 的台账。
# 这一层只做归集与校验，不重算任何几何——量的来源永远是上面四条链路的结果文件。

LEDGER_SPEC = "earthwork-ledger/v1"


def _ledger_kind(d: dict) -> str | None:
    """从结果文件反推它属于哪种形态。"""
    if d.get("spec") == "earthwork-backfill/v1":
        return "回填"
    if d.get("method") == "pit-frustum":
        return "点"
    if d.get("method") == "section":
        return "线"
    if "boundary_area_m2" in d:
        return "面"
    return None


def _ledger_take(kind: str, d: dict) -> dict:
    """取出台账需要的量。挖方一律 m³，回填换算到天然密实方（用来抵扣挖方）。"""
    if kind == "面":
        q = d.get("quantity") or {}
        cut = float(q.get("cut_m3") or 0.0)
        return {"bill": cut, "construct": cut,
                "fill": float(q.get("fill_m3") or 0.0),
                "backfill_natural": 0.0, "purchase": 0.0}
    if kind == "点":
        t = d.get("totals") or {}
        return {"bill": float(t.get("bill_m3") or 0.0),
                "construct": float(t.get("construct_m3") or 0.0),
                "fill": 0.0, "backfill_natural": 0.0, "purchase": 0.0}
    if kind == "线":
        t = d.get("totals") or {}
        return {"bill": float(t.get("bill_m3") or 0.0),
                "construct": float(t.get("construct_m3") or 0.0),
                "fill": float(t.get("fill_m3") or 0.0),
                "backfill_natural": float(d.get("backfill_m3") or 0.0),
                "purchase": 0.0}
    t = d.get("totals") or {}
    comp = float(t.get("compacted_m3") or 0.0)
    return {"bill": 0.0, "construct": 0.0, "fill": comp,
            "backfill_natural": float(t.get("natural_m3") or 0.0),
            "purchase": float(t.get("purchase_m3") or 0.0)}


def _ledger_row(it: dict, idx: int, cache: dict) -> tuple[dict, list[str], list[str]]:
    """单个部位：读结果、算余方、判状态。返回 (行, 警告, 阻断)。"""
    warns: list[str] = []
    blocks: list[str] = []
    code = it.get("code") or f"P-{idx:02d}"
    name = it.get("name") or ""
    if not name:
        blocks.append(f"{code}：缺部位名")

    row = {"code": code, "name": name, "form": it.get("form") or "",
           "bill": 0.0, "construct": 0.0, "fill": 0.0,
           "backfill_natural": 0.0, "purchase": 0.0, "spoil": 0.0,
           "assumed": bool(it.get("assumed")), "final": True,
           "source": "", "note": it.get("note") or ""}

    # 手工覆盖：没有结果文件、或结果要覆盖少量部位时用，必须自带说明
    for k, fld in (("bill_m3", "bill"), ("construct_m3", "construct"),
                   ("fill_m3", "fill"), ("backfill_m3", "backfill_natural")):
        if it.get(k) is not None:
            row[fld] = float(it[k])
            row["source"] = "手工"
            row["assumed"] = True

    for slot in ("result", "backfill"):
        rp = it.get(slot)
        if not rp:
            continue
        key = str(Path(rp).resolve())
        if key not in cache:
            d = json.loads(Path(rp).read_text(encoding="utf-8"))
            kind = _ledger_kind(d)
            if kind is None:
                blocks.append(f"{code}：{rp} 不是本技能的结果文件，无法判定形态")
                cache[key] = None
            else:
                cache[key] = (kind, _ledger_take(kind, d), d)
        ent = cache[key]
        if not ent:
            continue
        kind, vals, d = ent
        row["form"] = row["form"] or kind
        if slot == "backfill":
            row["backfill_natural"] += vals["backfill_natural"] or vals["fill"]
            row["purchase"] += vals["purchase"]
        else:
            row["bill"] += vals["bill"]
            row["construct"] += vals["construct"]
            row["fill"] += vals["fill"]
            row["backfill_natural"] += vals["backfill_natural"]
            row["purchase"] += vals["purchase"]
        if row["source"] != "手工" and slot == "result":
            row["source"] = Path(rp).name
        elif slot == "backfill":
            row["note"] = ((row["note"] + "；") if row["note"] else "") + f"回填来源 {Path(rp).name}"
        if d.get("assumption"):
            row["assumed"] = True
            row["note"] = (row["note"] + "；" if row["note"] else "") + d["assumption"]
        if not d.get("final_quantity", True):
            row["final"] = False

    if not row["form"]:
        blocks.append(f"{code}：未给形态，且无结果文件可推断")
    if row["construct"] <= 0 and row["bill"] > 0:
        row["construct"] = row["bill"]
        warns.append(f"{code}：只有清单量，施工量按同值计，未含放坡与工作面")
    if row["construct"] <= 0 and row["backfill_natural"] <= 0 and row["fill"] <= 0:
        blocks.append(f"{code}：挖方、填方、回填均为 0，检查是否挂错结果文件或该部位未计量")

    # 余方弃置：施工口径挖方 − 该部位可利用回填方（天然密实）。
    # 外购土不抵扣挖方，所以只减 backfill_natural 里的场内部分；
    # 分不清场内场外时把差额标出来，不当成没缺土。
    usable = max(0.0, row["backfill_natural"] - row["purchase"])
    if row["purchase"] > 0 and row["backfill_natural"] > 0:
        warns.append(f"{code}：回填含外购 {row['purchase']:.1f} m³，"
                     "余方按场内可利用方抵扣，未按外购量虚减")
    row["spoil"] = max(0.0, row["construct"] - usable)
    if usable > row["construct"] > 0:
        row["final"] = False
        warns.append(f"{code}：可利用回填 {usable:.1f} 大于挖方 {row['construct']:.1f}，缺土需外购")

    row["status"] = ("假定" if row["assumed"] else
                     ("需复核" if not row["final"] else "可结算"))
    return row, warns, blocks


def _ledger_md(rows: list[dict], by_form: dict, totals: dict, meta: dict,
               warns: list[str] | None = None) -> str:
    L = [f"# 土方部位台账 · {meta.get('project') or '未命名项目'}", ""]
    if meta.get("zone"):
        L.append(f"部位范围：{meta['zone']}")
    L.append(f"生成时间：{meta['generated_at']}")
    L.append("")
    L.append("计量口径：挖方清单量按设计图示尺寸，施工量含放坡与工作面；"
             "余方弃置＝施工挖方−该部位场内可利用回填（天然密实）。"
             "标「假定」的行不计入可结算合计。")
    L.append("")
    L.append("| 编号 | 部位 | 形态 | 清单量 m³ | 施工量 m³ | 填方 m³ | 回填 m³ | 余方弃置 m³ | 状态 | 依据 |")
    L.append("|---|---|---|---:|---:|---:|---:|---:|---|---|")
    for r in rows:
        L.append(
            f"| {r['code']} | {r['name']} | {r['form']} | {r['bill']:,.1f} | {r['construct']:,.1f} "
            f"| {r['fill']:,.1f} | {r['backfill_natural']:,.1f} | {r['spoil']:,.1f} "
            f"| {r['status']} | {r['source']} |")
    L.append(
        f"| **合计** | — | — | **{totals['bill']:,.1f}** | **{totals['construct']:,.1f}** "
        f"| **{totals['fill']:,.1f}** | **{totals['backfill_natural']:,.1f}** "
        f"| **{totals['spoil']:,.1f}** | — | — |")
    if totals["assumed_count"] > 0:
        L.append(
            f"| **其中可结算** | {totals['settle_count']} 个部位 | — | **{totals['settle_bill']:,.1f}** "
            f"| **{totals['settle_construct']:,.1f}** | **{totals['settle_fill']:,.1f}** "
            f"| **{totals['settle_backfill_natural']:,.1f}** | **{totals['settle_spoil']:,.1f}** | — | — |")
    L.append("")
    L.append("## 按形态小计")
    L.append("")
    L.append("| 形态 | 部位数 | 施工挖方 m³ | 回填 m³ | 余方弃置 m³ |")
    L.append("|---|---:|---:|---:|---:|")
    for k in ("面", "线", "点", "回填"):
        b = by_form.get(k)
        if not b:
            continue
        L.append(f"| {k} | {b['count']} | {b['construct']:,.1f} | "
                 f"{b['backfill_natural']:,.1f} | {b['spoil']:,.1f} |")
    L.append("")
    if totals["assumed_construct"] > 0:
        L.append(f"> 其中「假定」口径 {totals['assumed_construct']:,.1f} m³ 施工挖方"
                 f"（占 {totals['assumed_share']:.1f}%），不得计入结算，只能作概算。")
        L.append("")
    if warns:
        L.append("## 提示")
        L.append("")
        for w in warns:
            L.append(f"- {w}")
        L.append("")
    L.append("## 闭合校验")
    L.append("")
    L.append(f"- 施工挖方 − 回填 − 余方弃置 = "
             f"{totals['construct'] - totals['backfill_natural'] - totals['spoil']:,.3f} m³"
             "（应为 0；不为 0 说明有外购土或缺土，见下方提示）")
    L.append(f"- 清单量与施工量差 {totals['construct'] - totals['bill']:,.1f} m³，"
             "为放坡与工作面体积，不进清单")
    if totals["purchase"] > 0:
        L.append(f"- 外购材料 {totals['purchase']:,.1f} m³，不参与挖方抵扣")
    L.append("")
    return "\n".join(L)


def _ledger_xlsx(path: Path, rows: list[dict], by_form: dict,
                 totals: dict, meta: dict) -> bool:
    """写 xlsx；openpyxl 不可用时返回 False，由调用方降级为 CSV。"""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
    except ImportError:
        return False

    head_fill = PatternFill("solid", fgColor="E8E6DF")
    bold = Font(bold=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "部位台账"
    cols = ["编号", "部位", "形态", "清单量 m³", "施工量 m³", "填方 m³",
            "回填 m³", "余方弃置 m³", "状态", "依据", "备注"]
    ws.append(cols)
    for c in range(1, len(cols) + 1):
        ws.cell(row=1, column=c).font = bold
        ws.cell(row=1, column=c).fill = head_fill
        ws.cell(row=1, column=c).alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r["code"], r["name"], r["form"],
                   round(r["bill"], 1), round(r["construct"], 1), round(r["fill"], 1),
                   round(r["backfill_natural"], 1), round(r["spoil"], 1),
                   r["status"], r["source"], r["note"]])
    ws.append(["合计", "", "", round(totals["bill"], 1), round(totals["construct"], 1),
               round(totals["fill"], 1), round(totals["backfill_natural"], 1),
               round(totals["spoil"], 1), "", "", ""])
    last = ws.max_row
    for c in range(1, len(cols) + 1):
        ws.cell(row=last, column=c).font = bold
    if totals["assumed_count"] > 0:
        ws.append(["其中可结算", f"{totals['settle_count']} 个部位", "",
                   round(totals["settle_bill"], 1), round(totals["settle_construct"], 1),
                   round(totals["settle_fill"], 1), round(totals["settle_backfill_natural"], 1),
                   round(totals["settle_spoil"], 1), "", "", "剔除假定口径的行"])
        for c in range(1, len(cols) + 1):
            ws.cell(row=ws.max_row, column=c).font = bold
    widths = [8, 22, 6, 12, 12, 11, 11, 13, 8, 20, 34]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    ws2 = wb.create_sheet("汇总")
    ws2.append(["形态", "部位数", "清单量 m³", "施工量 m³", "回填 m³", "余方弃置 m³"])
    for c in range(1, 7):
        ws2.cell(row=1, column=c).font = bold
        ws2.cell(row=1, column=c).fill = head_fill
    for k in ("面", "线", "点", "回填"):
        b = by_form.get(k)
        if b:
            ws2.append([k, b["count"], round(b["bill"], 1), round(b["construct"], 1),
                        round(b["backfill_natural"], 1), round(b["spoil"], 1)])
    ws2.append(["合计", len(rows), round(totals["bill"], 1), round(totals["construct"], 1),
                round(totals["backfill_natural"], 1), round(totals["spoil"], 1)])
    for c in range(1, 7):
        ws2.cell(row=ws2.max_row, column=c).font = bold

    ws3 = wb.create_sheet("口径")
    for line in [
        ["项目", meta.get("project") or ""],
        ["部位范围", meta.get("zone") or ""],
        ["生成时间", meta["generated_at"]],
        ["清单量口径", "设计图示尺寸，不含放坡与工作面"],
        ["施工量口径", "含放坡与工作面"],
        ["余方弃置口径", "施工挖方 − 该部位场内可利用回填（天然密实）"],
        ["假定行", "标「假定」的部位不计入可结算合计"],
        ["外购材料", "不参与挖方抵扣，按采购量单列"],
    ]:
        ws3.append(line)
    ws3.column_dimensions["A"].width = 16
    ws3.column_dimensions["B"].width = 48

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(path))
    return True


def cmd_ledger(args) -> int:
    data = json.loads(Path(args.items).read_text(encoding="utf-8"))
    items = data.get("items") or data.get("ledger") or []
    if not items:
        print("台账无 items 数组")
        return EXIT_BAD_INPUT

    cache: dict = {}
    rows: list[dict] = []
    warns: list[str] = []
    blocks: list[str] = []
    seen: dict[str, int] = {}
    for i, it in enumerate(items, start=1):
        row, w, b = _ledger_row(it, i, cache)
        if row["code"] in seen:
            b.append(f"{row['code']}：编号重复（与第 {seen[row['code']]} 行）——"
                     "部位名不可作唯一键，编号必须唯一")
        seen[row["code"]] = i
        rows.append(row)
        warns.extend(w)
        blocks.extend(b)

    by_form: dict[str, dict] = {}
    for r in rows:
        b = by_form.setdefault(r["form"] or "未定", {"count": 0, "bill": 0.0, "construct": 0.0,
                                                     "backfill_natural": 0.0, "spoil": 0.0})
        b["count"] += 1
        for k in ("bill", "construct", "backfill_natural", "spoil"):
            b[k] += r[k]

    totals = {k: sum(r[k] for r in rows)
              for k in ("bill", "construct", "fill", "backfill_natural", "purchase", "spoil")}
    assessed = [r for r in rows if not r["assumed"]]
    for k in ("bill", "construct", "fill", "backfill_natural", "spoil"):
        totals["settle_" + k] = sum(r[k] for r in assessed)
    totals["settle_count"] = len(assessed)
    assumed_rows = [r for r in rows if r["assumed"]]
    totals["assumed_construct"] = sum(r["construct"] for r in assumed_rows)
    totals["assumed_count"] = len(assumed_rows)
    totals["assumed_share"] = (
        totals["assumed_construct"] / totals["construct"] * 100 if totals["construct"] else 0.0)

    meta = {"project": data.get("project", ""), "zone": data.get("zone", ""),
            "generated_at": datetime.now().astimezone().isoformat(timespec="seconds")}

    # 全场平衡：回填需求（天然密实）超过挖方时只能靠外购补，补不上就是缺土。
    # 这一条必须放在台账层——单个部位自己平衡不了，跨部位才看得出缺多少。
    gap = totals["backfill_natural"] - totals["construct"]
    balance_ok = True
    if gap > 0:
        if totals["purchase"] >= gap:
            warns.append(f"全场回填 {totals['backfill_natural']:,.1f} m³ 超过挖方 "
                         f"{totals['construct']:,.1f} m³，由外购 {totals['purchase']:,.1f} m³ 补充")
        else:
            balance_ok = False
            warns.append(f"全场缺土 {gap - totals['purchase']:,.1f} m³："
                         f"回填需求 {totals['backfill_natural']:,.1f} − 挖方 "
                         f"{totals['construct']:,.1f} − 外购 {totals['purchase']:,.1f}，"
                         "需补量或换材料，不得按现状报出")
    elif gap < 0:
        warns.append(f"全场余土 {-gap:,.1f} m³（挖方大于回填），需落实弃土场与运距")

    result = {
        "spec": LEDGER_SPEC,
        "generated_at": meta["generated_at"],
        "project": meta["project"],
        "zone": meta["zone"],
        "items_source": str(args.items),
        "rows": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}
                 for r in rows],
        "totals": {k: round(v, 3) for k, v in totals.items()},
        "by_form": {k: {kk: (round(vv, 3) if isinstance(vv, float) else vv)
                        for kk, vv in b.items()} for k, b in by_form.items()},
        "warnings": warns,
        "blockers": blocks,
        "final_quantity": not blocks and not assumed_rows and balance_ok,
        "status": "ok" if not blocks else "blocked",
        "note": "台账只归集各部位结果，不重算几何；余方弃置＝施工挖方−场内可利用回填（天然密实）。",
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"台账：{out}")

    if args.md:
        mp = Path(args.md)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(_ledger_md(rows, by_form, totals, meta, warns), encoding="utf-8")
        print(f"计算书：{mp}")

    if args.xlsx:
        xp = Path(args.xlsx)
        if _ledger_xlsx(xp, rows, by_form, totals, meta):
            print(f"表格：{xp}")
        else:
            cp = xp.with_suffix(".csv")
            import csv
            with cp.open("w", newline="", encoding="utf-8-sig") as fh:
                w = csv.writer(fh)
                w.writerow(["编号", "部位", "形态", "清单量", "施工量", "填方",
                            "回填", "余方弃置", "状态", "依据", "备注"])
                for r in rows:
                    w.writerow([r["code"], r["name"], r["form"], round(r["bill"], 1),
                                round(r["construct"], 1), round(r["fill"], 1),
                                round(r["backfill_natural"], 1), round(r["spoil"], 1),
                                r["status"], r["source"], r["note"]])
                w.writerow(["合计", "", "", round(totals["bill"], 1),
                            round(totals["construct"], 1), round(totals["fill"], 1),
                            round(totals["backfill_natural"], 1), round(totals["spoil"], 1)])
            print(f"未装 openpyxl，已降级为 CSV：{cp}")

    print(f"部位 {len(rows)} 个  施工挖方 {totals['construct']:,.1f} m³  "
          f"回填 {totals['backfill_natural']:,.1f} m³  余方 {totals['spoil']:,.1f} m³")
    if totals["assumed_count"] > 0:
        print(f"其中 {totals['assumed_count']} 个部位为假定口径，不进结算；"
              f"可结算施工挖方 {totals['settle_construct']:,.1f} m³")
    for w_ in warns:
        print(f"  [提示] {w_}")
    for b_ in blocks:
        print(f"  [阻断] {b_}")
    return EXIT_BAD_INPUT if blocks else 0


def _clause_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "rules" / "清单"


def _load_clauses() -> tuple[list[dict], list[str]]:
    d = _clause_dir()
    if not d.is_dir():
        return [], [f"清单规则目录不存在：{d}"]
    out, warns = [], []
    for f in sorted(d.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            warns.append(f"{f.name} 解析失败：第 {e.lineno} 行 {e.msg}")
            continue
        out.append({"file": f.name, **data})
    return out, warns


def cmd_rules(args) -> int:
    """清单规则库查询。

    编码与计量规则是算量的法源，必须可查、可溯、可指定版本。换版时新增文件、
    不改旧文件，历史项目仍能复算。
    """
    files, warns = _load_clauses()
    for w in warns:
        print(w, file=sys.stderr)
    if not files:
        print("rules/清单/ 下没有可用规则文件", file=sys.stderr)
        return EXIT_BAD_INPUT

    def match(q: str) -> list[dict]:
        q = q.lower()
        return [f for f in files
                if q in f.get("standard", "").lower()
                or q in f.get("scope", "").lower()
                or q in f.get("version", "").lower()
                or q in f["file"].lower()]

    if args.item:
        key = args.item.strip()
        hits = [(f, name, it) for f in files
                for name, it in (f.get("items") or {}).items()
                if key in name or key in (it.get("code") or "")]
        if not hits:
            print(f"没有项目名或编码含「{key}」的清单项")
            print("可用专业：" + "、".join(sorted({f.get("scope", "") for f in files})))
            return EXIT_BAD_INPUT
        print(f"「{key}」在 {len(hits)} 个清单项中出现：\n")
        for f, name, it in hits:
            unit = it.get("unit") or f.get("units", {}).get(it.get("unit_key", ""), "")
            print(f"  {f.get('standard',''):16s} {name}")
            print(f"    编码 {it.get('code') or '（无编码）'}  单位 {unit}")
            if it.get("rule"):
                print(f"    计量 {it['rule']}")
            if it.get("note"):
                print(f"    注意 {it['note']}")
        print("\n跨版本不可混用编码；按合同或招标文件所选版本取用。")
        return EXIT_OK

    sel = match(args.std) if args.std else files
    if not sel:
        print(f"没有匹配「{args.std}」的规则文件。现有：")
        sel = files
    if len(sel) > 1 and args.std:
        print(f"「{args.std}」匹配到 {len(sel)} 个文件，请加版本号或专业再查：\n")
        for f in sel:
            print(f"  {f.get('standard',''):16s} {f.get('scope','')}  "
                  f"{len(f.get('items') or {})} 项  {f.get('title','')}")
        return EXIT_OK

    if len(sel) == 1 and args.std:
        f = sel[0]
        print(f"{f.get('standard','')} {f.get('title','')}")
        print(f"专业 {f.get('scope','')}｜生效 {f.get('effective_from','')}｜"
              f"来源 {f.get('source','')}\n")
        print(f"{'名称':20s}{'编码':14s}{'单位':8s}计量规则")
        for name, it in (f.get("items") or {}).items():
            print(f"{name:20s}{it.get('code') or '—':14s}{it.get('unit',''):8s}"
                  f"{(it.get('rule') or '')[:52]}")
        cls = f.get("classification") or {}
        if cls:
            print("\n形态判定：" + "；".join(f"{k}={v}" for k, v in cls.items()
                                         if k != "说明"))
        extra = f.get("cross_rules") or f.get("well_rule") or f.get("tiering")
        if extra:
            print("\n交叉规则：")
            for k, v in extra.items():
                print(f"  {k}：{v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}")
        if f.get("forbidden"):
            print("\n禁止项：")
            for x in f["forbidden"]:
                print(f"  - {x}")
        return EXIT_OK

    print(f"清单规则库 {len(files)} 个文件：\n")
    print(f"{'文件':24s}{'专业':6s}{'项数':>6s}  名称")
    for f in sel:
        print(f"{f['file']:24s}{f.get('scope',''):6s}{len(f.get('items') or {}):>6d}  "
              f"{f.get('title','')}")
    print("\n查某一版：--std GB50858-2013　　跨版本查项目：--item 整理绿化用地")
    return EXIT_OK


def cmd_geotech(args) -> int:
    """地勘解析转发到 geotech_parse。

    单独一个文件而不是塞进 volume_calc：报告解析要处理五种文件格式和一整套
    表头同义词，混进算量主文件会让「几何内核」和「脏数据清洗」缠在一起，
    以后改任何一个都要全量回归。
    """
    import geotech_parse

    argv: list[str] = []
    for p in args.report:
        argv += ["--report", p]
    if args.sheet:
        argv += ["--sheet", args.sheet]
    if args.cols:
        argv += ["--cols", args.cols]
    argv += ["--out", args.out]
    if args.points:
        argv += ["--points", args.points]
    if args.contract:
        argv += ["--contract", args.contract]
    if args.text:
        argv += ["--text", args.text]
    argv += ["--ocr", args.ocr, "--dpi", str(args.dpi)]
    return geotech_parse.main(argv)


def cmd_report(args) -> int:
    """生成计算书：每个数都要能倒推回方法、控制点、系数与口径。"""
    res = json.loads(Path(args.result).read_text(encoding="utf-8"))
    contract = json.loads(Path(args.contract).read_text(encoding="utf-8")) if args.contract else {}

    if res.get("method") == "backfill":
        L = render_backfill_report(res, contract)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(L), encoding="utf-8")
        print(f"计算书：{out}")
        return EXIT_OK

    q = res.get("quantity") or {}
    prec = res.get("precision_level", "unknown")
    final = res.get("final_quantity", False)
    orig = res.get("original_surface") or {}
    des = res.get("design_surface") or {}
    datum = contract.get("datum") or {}
    height = datum.get("height") or {}
    crs = datum.get("crs") or {}
    review = contract.get("review") or {}
    strata = res.get("strata") or []
    sens = res.get("sensitivity") or {}
    tot = res.get("totals") or {}

    L: list[str] = []
    head_parts = [p for p in (res.get("project", ""), res.get("zone", "")) if p]
    L.append("# 土方量计算书" + (" · " + " ".join(head_parts) if head_parts else ""))
    L.append("")
    L.append(f"生成时间：{res.get('generated_at','')}")
    L.append("")
    L.append("## 一、结论")
    L.append("")
    L.append("| 项 | 数值 | 说明 |")
    L.append("|---|---|---|")
    if q.get("method") == "section":
        L.append(f"| 挖方 | {q.get('cut_m3',0):,.1f} m³ | 逐断面求面积后沿桩号积分 |")
        L.append(f"| 填方 | {q.get('fill_m3',0):,.1f} m³ | 设计线高于地面线部分，与挖方不抵消 |")
        L.append(f"| 净挖方 | {q.get('net_m3',0):,.1f} m³ | 挖 − 填 |")
        if res.get("mode") == "trench":
            L.append(f"| 清单量 | {tot.get('bill_m3',0):,.1f} m³ | 清单底宽 × 挖深 × 长度，不含放坡与工作面 |")
            L.append(f"| 施工量 | {tot.get('construct_m3',0):,.1f} m³ | 含放坡与工作面 |")
            L.append(f"| 差值 | {tot.get('diff_m3',0):,.1f} m³ | 放坡与工作面，应进综合单价而非清单量 |")
        else:
            L.append(f"| 清单量 | {tot.get('bill_m3',0):,.1f} m³ | 设计断面量，超挖超深不计入 |")
            L.append(f"| 施工量 | {tot.get('construct_m3',0):,.1f} m³ | 按实测地面线开挖，含不可避免的超挖 |")
        L.append(f"| 计入长度 | {tot.get('length_m',0):,.1f} m | 已扣除井位覆盖段 "
                 f"{res.get('excluded_length_m',0):.1f} m |")
    elif tot:
        L.append(f"| 清单量 | {tot.get('bill_m3',0):,.1f} m³ | 底面积×挖深，不含放坡与工作面 |")
        L.append(f"| 施工量 | {tot.get('construct_m3',0):,.1f} m³ | 含放坡棱台体积 |")
        L.append(f"| 差值 | {tot.get('diff_m3',0):,.1f} m³ | 放坡与工作面 |")
    else:
        L.append(f"| 挖方 | {q.get('cut_m3',0):,.1f} m³ | 原地面高于设计面的部分 |")
        L.append(f"| 填方 | {q.get('fill_m3',0):,.1f} m³ | 设计面高于原地面的部分 |")
        L.append(f"| 净挖方 | {q.get('net_m3',0):,.1f} m³ | 挖−填，未做土方调配 |")
        L.append(f"| 计算面积 | {res.get('boundary_area_m2',0):,.1f} ㎡ | 边界内（凸包或指定多边形） |")
        tri_area_sum = q.get("area_m2", 0)
        bnd = res.get("boundary_area_m2", 0) or 0
        if bnd and abs(tri_area_sum - bnd) / bnd > 0.005:
            L.append(f"| 三角网覆盖面积 | {tri_area_sum:,.1f} ㎡ | 与边界差 "
                     f"{abs(tri_area_sum-bnd)/bnd*100:.2f}%，边缘三角形在边界判断中被剔除 |")
    L.append("")
    band_txt = f"（{res.get('precision_band')}）" if res.get("precision_band") else ""
    L.append(f"**精度档位：{prec}{band_txt}　可用于正式量：{'是' if final else '否'}**")
    L.append("")
    if not final:
        L.append("> 本结果 `final_quantity=false`，只能用于方案比选与内部测算，不得作为报价或结算依据。")
        L.append("")

    L.append("## 二、数据来源")
    L.append("")
    L.append("| 输入 | 内容 |")
    L.append("|---|---|")
    if q.get("method") == "section":
        secs_n = len(res.get("sections") or [])
        L.append(f"| 原地面 | 逐桩号横断面测量，{secs_n} 个断面 |")
    else:
        src_label = {
            "measured": "测绘点实测", "borehole": "地勘孔口标高",
            "derived": "推定", "assumed": "假定", "drawing": "图纸",
            "fit_plane_trend": "地勘孔控制点拟合趋势面",
            "assumed_flat": "全场单一标高假定",
        }.get(orig.get("source", ""), orig.get("source", ""))
        tr = orig.get("trend") or {}
        if tr:
            # 趋势面的"点"是离散化用的点阵，不是实测控制点；写错会让人以为有几十个实测点
            L.append(f"| 原地面 | {src_label}：z = {tr.get('a',0):.6f}·x "
                     f"+ {tr.get('b',0):.6f}·y + {tr.get('c',0):.3f}，"
                     f"**实测控制点 {tr.get('samples',0)} 个** |")
            L.append(f"| 趋势面残差 | RMSE {tr.get('rmse_m',0):.3f} m，"
                     f"最大残差 {tr.get('max_residual_m',0):.3f} m，"
                     f"平均坡降 {tr.get('slope_pct',0):.2f}% |")
        else:
            method_txt = f"{orig['method']} 方法，" if orig.get("method") else ""
            L.append(f"| 原地面 | {src_label}，{method_txt}"
                     f"控制点 {orig.get('points',0)} 个，三角形 {orig.get('triangles',0)} 个 |")
    if orig.get("loo_rmse_m") is not None:
        L.append(f"| 原地面插值误差 | 留孔交叉验证 RMSE = {orig['loo_rmse_m']} m |")
    if q.get("method") == "section":
        par = res.get("parameters") or {}
        if res.get("mode") == "trench":
            sup = par.get("wall_support") or "slope"
            if sup == "vertical":
                wall_txt = "直壁支护（排桩/土钉墙/钢板桩，K 不参与几何）"
            elif sup == "benched":
                wall_txt = (f"分级放坡 {par.get('bench_levels')} 级，"
                            f"放坡 1:{par.get('k')}，马道 {par.get('berm_width_m')} m")
            elif par.get("k"):
                wall_txt = f"放坡 1:{par.get('k')}"
            else:
                wall_txt = "不放坡（K=0）"
            L.append(f"| 设计断面 | 槽底标高 + 施工槽底宽 {par.get('bottom_width_m')} m + {wall_txt} |")
        else:
            L.append("| 设计断面 | 逐桩号设计线（与地面线同偏距基准） |")
        wsd = res.get("water_split") or {}
        if wsd.get("enabled"):
            if wsd.get("scope") != "dredging-only":
                L.append(f"| 施工水位 | {wsd.get('water_level')}"
                         f"（{wsd.get('water_level_source') or '**未记出处**'}） |")
            if wsd.get("muck_depth_m") is not None:
                L.append(f"| 淤泥层厚 | {wsd.get('muck_depth_m')} m（原河床面以下，按测深或杆探） |")
    else:
        L.append(f"| 设计面 | {'水平面 高程 '+str(des.get('value')) if des.get('type')=='plane' else '设计点集 TIN，'+str(des.get('value'))+' 点'} |")
    if crs or height:
        L.append(f"| 坐标系 | {crs.get('name') or '未注明'}（{crs.get('type','')}"
                 f"{'，带号 '+str(crs.get('zone')) if crs.get('zone') else ''}） |")
        L.append(f"| 高程系统 | {height.get('system','')}"
                 + (f"，±0.000 = 绝对 {height.get('design_zero_abs')}（{height.get('zero_source') or '未记出处'}）"
                    if height.get("design_zero_abs") is not None else "") + " |")
    else:
        L.append("| 基准 | 未绑定契约，按断面自身高程计算；与其他数据源比对前须先核对高程基准 |")
    L.append("")

    L.append("")
    L.append("### 依据与版本")
    L.append("")
    std_arg = getattr(args, "standard", None)
    files, _ = _load_clauses()
    hit = []
    if std_arg:
        qs = std_arg.lower()
        hit = [f for f in files
               if qs in f.get("standard", "").lower() or qs in f["file"].lower()]
    if not std_arg:
        L.append("- 清单规范：**未指定**。清单编码须按合同或招标文件所选版本复核，"
                 "本结果只保证几何量。")
        L.append("- 规则库可用版本：" + "、".join(f.get("standard", "") for f in files))
    elif not hit:
        L.append(f"- 清单规范：{std_arg}（规则库未收录，须人工核对规范原文）")
    else:
        f = hit[0]
        L.append(f"- 清单规范：{f.get('standard')} {f.get('title','')}，"
                 f"生效 {f.get('effective_from','')}；来源 {f.get('source','')}")
        items = f.get("items") or {}
        if items:
            L.append("- 本版编码：" + "；".join(
                f"{n} {it.get('code') or '（无编码）'}" for n, it in items.items()))
    L.append("- 定额：取项目所在地区定额；未提供时不得对外报价。放坡系数与工作面按"
             "边坡支护设计或经审批的施工方案取值，两者都无时退定额参考值并须复核。")
    L.append("- 原始地貌：测绘实测点或地勘孔口标高；设计标高与算量范围取自图纸。")
    L.append("")
    asm = res.get("assumption")
    lvl_now = res.get("precision_level", "")
    if asm or lvl_now == "D":
        L.append("### 假定与限制")
        L.append("")
        if asm:
            L.append(f"- **本结果基于假定**：{asm}。")
        if lvl_now == "D":
            L.append(f"- 精度档位为 **D**：{res.get('level_reason','')}。"
                     "D 档只出方向，不作为结算依据；要出正式量须补测原地面（建议 ≥1 点/100㎡）。")
        L.append("")
    L.append("## 三、计算方法")
    L.append("")
    if q.get("method") == "tin":
        L.append("逐三角形积分（原地面 TIN 上）：")
        L.append("")
        L.append("```")
        L.append("V = Σ  Aᵢ × (Δz₁ + Δz₂ + Δz₃) / 3")
        L.append("Aᵢ 为三角形投影面积，Δz 为三顶点处 (原地面 − 设计面)")
        L.append("Δz 均值 > 0 计挖方，< 0 计填方，挖填不相互抵消")
        L.append("```")
    elif q.get("method") == "grid":
        L.append(f"方格网法（格边长 {q.get('cell_m')} m，格数 {q.get('grid',[0,0])[0]}×{q.get('grid',[0,0])[1]}）：")
        L.append("")
        L.append("```")
        L.append("V = Σ  (dx × dy) × (Δz₁ + Δz₂ + Δz₃ + Δz₄) / 4")
        L.append("")
        L.append(f"内插节点 {q.get('interpolated_nodes')} / {q.get('grid_nodes')} "
                 f"= {q.get('interpolated_ratio')}")
        L.append("```")
        if (q.get("interpolated_ratio") or 0) > 0.3:
            L.append("")
            L.append("> 内插节点占比超过 30%，结果应降档使用。")
    elif q.get("method") == "pit-frustum":
        L.append("矩形基坑体积（清单量按垫层底面积，施工量按支护形式）：")
        L.append("")
        L.append("```")
        L.append("清单量 V = a_垫 × b_垫 × H          （不含工作面、不含放坡）")
        L.append("直壁   V = a × b × H                （排桩/土钉墙/钢板桩，K 不参与）")
        L.append("放坡   V = H/6 × (A₁ + A₂ + 4Am)     A₂=(a+2KH)(b+2KH), Am 为中截面")
        L.append("分级   V = Σᵢ h/6 × (A₁ᵢ + A₂ᵢ + 4Amᵢ)，h=H/n，级间加马道宽")
        L.append("```")
        L.append("")
        L.append("用拟柱体 `H/6(A₁+A₂+4Am)` 而不用 `H/3(A₁+A₂+√A₁A₂)`：后者只对上下口"
                 "相似的棱台精确，土方坑四边同宽放坡后上下口不相似，条形基础坑会偏低 1~1.5%。")
    elif q.get("method") == "section":
        par = res.get("parameters") or {}
        if res.get("mode") == "trench":
            sup = par.get("wall_support") or "slope"
            if sup == "vertical":
                L.append(f"沟槽断面法（直壁支护，施工槽底宽 {par.get('bottom_width_m')} m，"
                         f"清单底宽 {par.get('bill_width_m')} m）：")
            elif sup == "benched":
                L.append(f"沟槽断面法（分级放坡 K={par.get('k')} × {par.get('bench_levels')} 级，"
                         f"马道 {par.get('berm_width_m')} m，施工槽底宽 {par.get('bottom_width_m')} m，"
                         f"清单底宽 {par.get('bill_width_m')} m）：")
            else:
                L.append(f"沟槽断面法（放坡系数 K={par.get('k')}，施工槽底宽 {par.get('bottom_width_m')} m，"
                         f"清单底宽 {par.get('bill_width_m')} m）：")
            L.append("")
            L.append("```")
            L.append("壁面轮廓  slope: z = 槽底 + (|偏距| − B/2)/K，升至地面线止")
            L.append("          vertical: z = 槽底（|偏距| ≤ B/2），之外无开挖")
            L.append("          benched: 逐级 z += H/n、偏距 += K·H/n，级间偏距 += 马道宽")
            L.append("单断面面积  A = ∫ max(0, 地面线 − 壁面轮廓) d(偏距)")
            L.append("              平地面放坡时退化为  A = B×H + K×H²")
            L.append("沿桩号      V = Σ (Aᵢ + Aᵢ₊₁)/2 × L    （棱台法：L/3×(Aᵢ+Aᵢ₊₁+√(AᵢAᵢ₊₁))）")
            L.append("面积在相邻断面间按线性变化，故梯形积分为精确值，不随采样步长漂移")
            L.append("```")
        else:
            L.append("断面法（地面线与设计线逐段求差）：")
            L.append("")
            L.append("```")
            L.append("单断面面积  A挖 = ∫ max(0, 地面线 − 设计线) d(偏距)")
            L.append("            A填 = ∫ max(0, 设计线 − 地面线) d(偏距)")
            L.append("零点解析求出，正负区分界不在采样点上，故面积为解析值")
            L.append("沿桩号      V = Σ (Aᵢ + Aᵢ₊₁)/2 × L")
            L.append("```")
            if (res.get("water_split") or {}).get("enabled"):
                L.append("")
                L.append("水上 / 水下 / 清淤按水位与淤泥层解析切分：")
                L.append("")
                L.append("```")
                L.append("A水上 = ∫ max(0, 地面线 − max(设计线, 水位)) d(偏距)")
                L.append("A水下 = ∫ max(0, min(地面线, 水位) − 设计线) d(偏距)")
                L.append("A清淤 = ∫ max(0, 地面线 − max(设计线, 淤泥层底)) d(偏距)")
                L.append("淤泥层底 = 地面线 − 淤泥层厚")
                L.append("")
                L.append("恒等式：A水上 + A水下 ≡ A挖，闭合差作自检；清淤为水下子集，不叠加")
                L.append("```")
        alt = res.get("check_alternate_integration") or {}
        if alt.get("volume_m3") is not None:
            L.append("")
            L.append(f"积分法校核：另一种方法（{alt.get('method')}）得 {alt.get('volume_m3'):,.1f} m³，"
                     f"差 {alt.get('diff_pct')}%。两法差异大说明断面面积变化剧烈，应加密断面。")

        secs_r = res.get("sections") or []
        if secs_r:
            L.append("")
            L.append("断面明细（最多列 25 个）：")
            L.append("")
            hdr = "| 桩号 | 中心挖深 m | 槽顶宽 m | 开挖面积 ㎡ | 清单面积 ㎡ |"
            if res.get("mode") != "trench":
                hdr = "| 桩号 | 挖方面积 ㎡ | 填方面积 ㎡ | 覆盖宽度 m |"
            ws_tbl = res.get("water_split") or {}
            water_tbl = bool(ws_tbl.get("enabled")) and res.get("mode") != "trench"
            water_cols = water_tbl and ws_tbl.get("scope") != "dredging-only"
            has_muck = water_tbl and ws_tbl.get("dredging_m3") is not None
            if water_cols:
                hdr = "| 桩号 | 挖方面积 ㎡ | 水上 ㎡ | 水下 ㎡ | 清淤 ㎡ | 水位 m |"
                if not has_muck:
                    hdr = "| 桩号 | 挖方面积 ㎡ | 水上 ㎡ | 水下 ㎡ | 水位 m |"
            elif water_tbl:
                hdr = "| 桩号 | 挖方面积 ㎡ | 清淤 ㎡ |"
            L.append(hdr)
            if res.get("mode") == "trench":
                L.append("|---|---|---|---|---|")
            elif water_cols:
                L.append("|---|---|---|---|---|---|" if has_muck else "|---|---|---|---|---|")
            elif water_tbl:
                L.append("|---|---|---|")
            else:
                L.append("|---|---|---|---|")
            for s in secs_r[:25]:
                if res.get("mode") == "trench":
                    L.append(
                        f"| {s.get('label')} | {s.get('depth_center_m',0):.2f} | "
                        f"{s.get('top_width_m',0):.1f} | {s.get('area_m2',0):,.2f} | "
                        f"{s.get('bill_m2',0):,.2f} |"
                    )
                elif water_tbl and not water_cols:
                    L.append(f"| {s.get('label')} | {s.get('cut_m2',0):,.2f} | "
                             f"{s.get('dredging_m2',0):,.2f} |")
                elif water_tbl:
                    cells = [
                        s.get("label"),
                        f"{s.get('cut_m2',0):,.2f}",
                        f"{s.get('above_water_m2',0):,.2f}",
                        f"{s.get('below_water_m2',0):,.2f}",
                    ]
                    if has_muck:
                        cells.append(f"{s.get('dredging_m2',0):,.2f}")
                    cells.append(f"{s.get('water_z') if s.get('water_z') is not None else ''}")
                    L.append("| " + " | ".join(str(c) for c in cells) + " |")
                else:
                    L.append(
                        f"| {s.get('label')} | {s.get('cut_m2',0):,.2f} | "
                        f"{s.get('fill_m2',0):,.2f} | {s.get('width_m',0):.1f} |"
                    )
            if len(secs_r) > 25:
                L.append(f"| … | 其余 {len(secs_r)-25} 个见结果 JSON | | | |")

        wells = res.get("wells") or []
        if wells:
            L.append("")
            L.append("井位单列（已从沟槽长度扣除，避免重复计量）：")
            L.append("")
            L.append("| 井号 | 桩号 | 覆盖长度 m | 数量 | 清单量 m³ | 施工量 m³ |")
            L.append("|---|---|---|---|---|---|")
            for w in wells:
                L.append(
                    f"| {w.get('id')} | {w.get('label')} | {w.get('cover_length_m'):.2f} | "
                    f"{w.get('count')} | {w.get('bill_m3'):,.1f} | {w.get('construct_m3'):,.1f} |"
                )
        ded = res.get("deductions") or {}
        if ded.get("pipe_m3") or ded.get("bedding_m3"):
            L.append("")
            L.append(f"回填量 = 施工量 − 管道 {ded.get('pipe_m3',0):,.1f} − 垫层 {ded.get('bedding_m3',0):,.1f}"
                     f" = **{res.get('backfill_m3',0):,.1f} m³**")
    L.append("")

    CN = ["一", "二", "三", "四", "五", "六", "七", "八"]
    idx = 3  # 前四章固定为 结论 / 数据来源 / 计算方法

    ws = res.get("water_split") or {}
    if ws.get("enabled"):
        L.append(f"## {CN[idx]}、水上 / 水下 / 清淤分档（水利口径）")
        L.append("")
        idx += 1
        wl = ws.get("water_level")
        wl_txt = f"{wl}" if wl not in (None, "per-section") else "逐断面取值"
        L.append("| 项目 | 体积 m³ | 口径 |")
        L.append("|---|---|---|")
        if ws.get("scope") == "dredging-only":
            L.append(f"| 清淤 | {ws.get('dredging_m3') or 0:,.1f} | "
                     f"淤泥层厚 {ws.get('muck_depth_m')} m，按全断面计 |")
            L.append("")
            L.append("> 未给水位，本结果**只出清淤量，未拆水上/水下**。水利计价须补水位后重算，"
                     "否则三档只剩一档，无法套用不同单价。")
        else:
            L.append(f"| 水上开挖 | {ws.get('above_water_m3') or 0:,.1f} | 水位 {wl_txt} 以上，干地或降排水后施工 |")
            L.append(f"| 水下开挖 | {ws.get('below_water_m3') or 0:,.1f} | 水位以下，按设计断面计量，超挖超深不进清单 |")
            if ws.get("dredging_m3") is not None:
                L.append(f"| 其中：清淤 | {ws['dredging_m3']:,.1f} | 原河床淤泥层（厚 {ws.get('muck_depth_m')} m），工艺与单价独立 |")
                L.append(f"| 水下非清淤 | {ws.get('below_water_excl_dredging_m3') or 0:,.1f} | 水下开挖 − 清淤，用于核对不重复计量 |")
            L.append("")
            L.append(f"关系校验：水上 + 水下 = 总挖方，闭合差 **{ws.get('closure_pct')}%**。"
                     "清淤是水下开挖的子集，只单列不叠加，三项相加即重复计量。")
            L.append("")
            L.append(f"水位出处：{ws.get('water_level_source') or '**未记出处**'}。"
                     "水位每变动 0.1 m，水上与水下之间的量即互相转移，两档单价不同，因此出处必须可追溯。")
        L.append("")

    if strata:
        L.append(f"## {CN[idx]}、土类分账（挖方区）")
        idx += 1
        L.append("")
        L.append("| 土类 | 体积 m³ | 占比 | 命中钻孔 |")
        L.append("|---|---|---|---|")
        for s in strata:
            L.append(f"| {s['soil_class']} | {s['volume_m3']:,.1f} | {s['share']:.1%} | {s['boreholes_hit']} |")
        L.append("")
        if res.get("strata_total_m3"):
            L.append(f"分层合计 {res['strata_total_m3']:,.1f} m³，与挖方总量偏差 "
                     f"{res.get('strata_vs_cut_diff_pct')}%。")
            L.append("")
            L.append("> 偏差来自钻孔 IDW 插值：孔少、孔位偏向建筑范围时偏差会放大。"
                     "偏差超 ±10% 应视为分层不可靠，土石比不得直接用于计价。")
            L.append("")
        L.append("不可回填土类（淤泥、淤泥质土、杂填土、种植土）须单列外弃，不计入可利用回填方。")
        L.append("")

    n_risk = CN[idx]
    n_rec = CN[idx + 1]

    L.append(f"## {n_risk}、风险与缺项")
    L.append("")
    sec_b = list(res.get("blockers") or [])
    sec_w = list(res.get("warnings") or [])
    if sec_b:
        L.append("**阻断项（须先消除才能作为正式量）：**")
        L.append("")
        for b in sec_b:
            L.append(f"- {b}")
        L.append("")
    if sens:
        L.append(f"- **敏感性**：{sens.get('note','')}。概算量应按此敞口做风险预留。")
    if review.get("warnings"):
        for w in review["warnings"]:
            L.append(f"- 警告：{w}")
    if sec_w:
        for w in sec_w:
            # 这条只是把 blockers 复述一遍，正文已在上面单列，不重复占篇幅
            if w.startswith("本结果 final_quantity=false"):
                continue
            L.append(f"- 提示：{w}")
    if review.get("blocking"):
        for b in review["blocking"]:
            L.append(f"- 阻断：{b}")
    if review.get("missing"):
        for m in review["missing"]:
            L.append(f"- 缺数据：{m.get('what')} —— {m.get('why_needed')}")
    if not (sec_b or sec_w or sens or review.get("warnings") or review.get("missing")):
        L.append("- 无。")
    L.append("")

    L.append(f"## {n_rec}、复算说明")
    L.append("")
    L.append("本计算书由契约与点位数据确定性重算，同输入必得同结果。复算命令：")
    L.append("")
    L.append("```bash")
    if q.get("method") == "section":
        par = res.get("parameters") or {}
        L.append(f"python3 scripts/volume_calc.py section --sections <断面文件> \\")
        if res.get("mode") == "trench":
            L.append(f"  --k {par.get('k')} --bottom-width {par.get('bottom_width_m')} \\")
            L.append(f"  --bill-width {par.get('bill_width_m')} --method {res.get('integration','avg')} \\")
        ws_cmd = res.get("water_split") or {}
        if ws_cmd.get("enabled"):
            if ws_cmd.get("water_level") not in (None, "per-section"):
                L.append(f"  --water-level {ws_cmd.get('water_level')} \\")
            if ws_cmd.get("muck_depth_m") is not None:
                L.append(f"  --muck-depth {ws_cmd.get('muck_depth_m')} \\")
        L.append(f"  --out 结果.json")
    else:
        L.append(f"python3 scripts/volume_calc.py site --contract {res.get('contract','<契约>')} \\")
        L.append(f"  --design-flat {des.get('value')} --mode {q.get('method','tin')} --out 结果.json")
    L.append("```")
    L.append("")
    if q.get("method") == "section":
        if res.get("mode") == "trench":
            L.append("对账要点：先核断面桩号与间距（空档段为线性插值），再核槽底标高与放坡系数，"
                     "最后核清单底宽是否含工作面。井位段是否已扣除，看第三节明细。")
        else:
            tail = "，再核水位出处与淤泥层厚度" if (res.get("water_split") or {}).get("enabled") else ""
            L.append("对账要点：先核断面桩号与间距（空档段为线性插值），核设计线与地面线是否同偏距基准"
                     + tail + "。三者任一变动，方量均须重算。")
    else:
        L.append("对账要点：先核原地面控制点与基准，再核设计面高程，最后核边界。三者任一变动，方量均须重算。")
    L.append("")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"计算书：{out}")
    return EXIT_OK


def main() -> int:
    ap = argparse.ArgumentParser(description="土方量计算内核")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("site", help="全场面差（TIN 或方格网）")
    s.add_argument("--contract", required=True)
    s.add_argument("--mode", default="tin", choices=["tin", "grid"])
    s.add_argument("--design-flat", type=float, default=None, help="设计面为水平面时的高程")
    s.add_argument("--design-points", default=None, help="设计面点集 JSON")
    s.add_argument("--points", default=None, help="契约里没有点位时，直接给点位 JSON")
    s.add_argument(
        "--existing-elev",
        type=float,
        default=None,
        help="全场单一现状标高(m)（部分土方软件的「现状标高」口径）；给此项须同时给 --boundary，"
        "强制 D 档概算，final_quantity=false",
    )
    s.add_argument(
        "--existing-trend",
        default=None,
        help="原地面趋势面控制点（地勘孔口标高 x,y,z 点文件）；拟合 z=a·x+b·y+c，"
        "强制 D 档。不给点文件时取契约 geotech.boreholes",
    )
    s.add_argument("--boundary", default=None, help='边界 JSON：{"polygon":[[x,y],...]}')
    s.add_argument("--cell", type=float, default=20.0, help="方格网边长(m)")
    s.add_argument("--with-strata", action="store_true", help="按地勘分层做挖方分账")
    s.add_argument("--out", required=True)
    s.set_defaults(func=cmd_site)

    p = sub.add_parser("pit", help="基坑棱台（清单量/施工量双轨）")
    p.add_argument("--contract", default=None)
    p.add_argument("--pits", required=True, help='{"pits":[{id,a,b,depth,k,count}]}')
    p.add_argument("--out", required=True)
    p.set_defaults(func=cmd_pit)

    sec = sub.add_parser("section", help="断面法（管沟、河道、路基、渠道）")
    sec.add_argument("--sections", required=True, help="断面数据 JSON 或 CSV（桩号,偏距,地面高程[,设计高程]）")
    sec.add_argument("--contract", default=None)
    sec.add_argument("--out", required=True)
    sec.add_argument("--method", default="avg", choices=["avg", "frustum"],
                     help="沿桩号积分：avg 平均断面法，frustum 棱台法")
    sec.add_argument("--k", type=float, default=None, help="放坡系数（单侧 1:K），不给且无土类则阻断")
    sec.add_argument("--support", default="slope", choices=["slope", "vertical", "benched"],
                     help="槽壁形态：slope 放坡 / vertical 直壁（钢板桩、排桩、土钉墙）/ benched 分级放坡")
    sec.add_argument("--levels", type=int, default=1, help="分级放坡级数（--support benched 需 ≥2）")
    sec.add_argument("--berm-width", type=float, default=None, help="分级放坡级间马道宽 m")
    sec.add_argument("--soil-class", default=None, help="土类，用于取 rules/换算.json 参考值")
    sec.add_argument("--bottom-width", type=float, default=None, help="施工槽底宽 m（含工作面）")
    sec.add_argument("--bill-width", type=float, default=None, help="清单底宽 m（垫层底宽）")
    sec.add_argument("--working-space", type=float, default=None, help="单侧工作面 m，用于反算清单底宽")
    sec.add_argument("--bottom-flat", type=float, default=None, help="统一槽底标高")
    sec.add_argument("--pipe-invert", type=float, default=None, help="管底标高")
    sec.add_argument("--bedding-thickness", type=float, default=None, help="垫层厚 m（槽底=管底−垫层厚）")
    sec.add_argument("--pipe-od", type=float, default=None, help="管道外径 m，用于扣减回填")
    sec.add_argument("--pipe-count", type=int, default=1, help="同沟管道根数")
    sec.add_argument("--wells", default=None,
                     help='井位 JSON：{"wells":[{id,chainage,length,a,b,depth,k,count}]}')
    sec.add_argument("--max-gap", type=float, default=50.0, help="允许的最大断面间距 m")
    sec.add_argument("--water-level", type=float, default=None,
                     help="施工期水位（绝对高程），给则按水利口径拆水上/水下")
    sec.add_argument("--water-level-source", default=None,
                     help="水位出处与时段（常水位/施工期/汛期 + 取得时间），缺则阻断正式量")
    sec.add_argument("--muck-depth", type=float, default=None,
                     help="淤泥层厚度 m（原河床面以下），用于单独计清淤")
    sec.set_defaults(func=cmd_section)

    bf = sub.add_parser("backfill", help="回填：肥槽、顶板覆土、种植土、换填")
    bf.add_argument("--items", required=True,
                    help='回填清单 JSON：{"items":[{id,type,material,...}]}')
    bf.add_argument("--contract", default=None)
    bf.add_argument("--out", required=True)
    bf.set_defaults(func=cmd_backfill)

    r = sub.add_parser("report", help="由结果 JSON 生成计算书")
    r.add_argument("--result", required=True)
    r.add_argument("--contract", default=None)
    r.add_argument("--standard", default=None,
                   help="所选清单规范版本，如 GB50854-2013；写入计算书作依据")
    r.add_argument("--out", required=True)
    r.set_defaults(func=cmd_report)

    ru = sub.add_parser("rules", help="清单规则库查询（按版本查编码与计量规则）")
    ru.add_argument("--list", action="store_true", help="列出全部规则文件")
    ru.add_argument("--std", default=None, help="版本或专业，如 GB50858-2013 / 园林")
    ru.add_argument("--item", default=None, help="跨版本查项目名或编码")
    ru.set_defaults(func=cmd_rules)

    ge = sub.add_parser("geotech", help="地勘报告表格 → 钻孔数据（孔口标高/分层/水位）")
    ge.add_argument("--report", action="append", required=True,
                    help="报告文件，可重复（xlsx/docx/pdf/csv/txt/doc）")
    ge.add_argument("--sheet", default=None, help="xlsx 工作表名")
    ge.add_argument("--cols", default=None,
                    help="无表头时按下标取列，如 id=0,collar_z=1,x=2,y=3")
    ge.add_argument("--out", required=True, help="输出钻孔 JSON")
    ge.add_argument("--points", default=None, help="另存点文件，供 site --points / --existing-trend")
    ge.add_argument("--contract", default=None, help="另存契约片段（geotech.boreholes）")
    ge.add_argument("--text", default=None, help="导出提取到的纯文本，供核对")
    ge.add_argument("--ocr", choices=["auto", "on", "off"], default="auto",
                    help="OCR 开关：auto=图片必走、PDF 文本层不足时走（默认）；on=强制；off=禁用")
    ge.add_argument("--dpi", type=int, default=300, help="扫描 PDF 渲染 DPI，默认 300")
    ge.set_defaults(func=cmd_geotech)

    lg = sub.add_parser("ledger", help="多部位台账：把各条链路的量归集成对量用的表")
    lg.add_argument("--items", required=True,
                    help='{"project":"","zone":"","items":[{code,name,form,result,backfill,note,assumed}]}')
    lg.add_argument("--out", required=True, help="台账 JSON（earthwork-ledger/v1）")
    lg.add_argument("--md", default=None, help="计算书 markdown")
    lg.add_argument("--xlsx", default=None, help="表格（openpyxl 不可用时降级 CSV）")
    lg.set_defaults(func=cmd_ledger)

    args = ap.parse_args()
    try:
        return args.func(args)
    except FileNotFoundError as e:
        print(f"输入文件不存在：{e.filename}", file=sys.stderr)
        print("检查路径；契约与点位文件都要绝对路径或相对本目录的真实路径。", file=sys.stderr)
        return EXIT_BAD_INPUT
    except json.JSONDecodeError as e:
        print(f"JSON 语法错：第 {e.lineno} 行第 {e.colno} 列，{e.msg}", file=sys.stderr)
        print("契约/点位/参数文件须为合法 JSON（UTF-8，无尾逗号，注释需删除）。", file=sys.stderr)
        return EXIT_BAD_INPUT
    except UnicodeDecodeError as e:
        print(f"文件编码无法解码：{e.reason}（位置 {e.start}）", file=sys.stderr)
        print("请转成 UTF-8；测绘原始 txt/csv 可用 survey_ingest.py 的编码探测。", file=sys.stderr)
        return EXIT_BAD_INPUT
    except PermissionError as e:
        print(f"无读取权限：{e.filename}", file=sys.stderr)
        return EXIT_BAD_INPUT
    except KeyError as e:
        print(f"文件缺字段：{e}", file=sys.stderr)
        print("契约请先跑 earthwork_contract.py validate；"
              "点位文件需含 points[{x,y,z}]。", file=sys.stderr)
        return EXIT_BAD_INPUT


if __name__ == "__main__":
    sys.exit(main())
