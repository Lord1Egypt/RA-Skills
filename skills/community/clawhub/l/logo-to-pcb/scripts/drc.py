"""Design-rule check that runs on the *generated layers* (rasterized back from the
Gerber/Excellon files by gerber_io), not on the generator's internal state.

Rules target a standard 2-layer, 1 oz JLCPCB/PCBWay process with margin:
  copper trace width >= 0.15, copper space >= 0.15, silk stroke >= 0.15,
  drill >= 0.30, annular ring >= 0.10, copper to board edge >= 0.30,
  hole edge to hole edge >= 0.25, hole to board edge >= 0.30.
Advisory (reported, not blocking): mask bridge between openings >= 0.10.

Raster tolerance: the layers are rasterized at 25 px/mm (0.04 mm per pixel), so every
width/space test is applied at (rule - 0.02 mm), half a pixel. A 0.15 rule therefore
flags anything under ~0.13 mm, which is just above the fab's own 0.127 mm minimum."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage as ndi

PXMM = 25
RASTER_TOL = 0.02

RULES = dict(
    min_trace=0.15, min_space=0.15, min_silk=0.15, min_drill=0.30, min_ring=0.10,
    edge_copper=0.30, hole_to_hole=0.25, hole_to_edge=0.30, mask_bridge=0.10,
)


def narrow(fg: np.ndarray, min_mm: float, ppm: int = PXMM) -> np.ndarray:
    """Pixels of `fg` that sit in a feature narrower than min_mm.
    Ray test: from each pixel closer than t to the background, step straight away from its
    nearest background pixel by (t - d); if that lands on background again, the local
    width is < t."""
    t = min_mm * ppm
    bgp = ~fg
    d, (iy, ix) = ndi.distance_transform_edt(fg, return_indices=True)
    ys, xs = np.nonzero(fg & (d > 0) & (d < t))
    out = np.zeros(fg.shape, bool)
    if len(ys) == 0:
        return out
    vy, vx = ys - iy[ys, xs], xs - ix[ys, xs]
    n = np.hypot(vy, vx)
    n[n == 0] = 1
    reach = t - d[ys, xs]
    sy = np.clip(np.round(ys + vy / n * reach).astype(int), 0, fg.shape[0] - 1)
    sx = np.clip(np.round(xs + vx / n * reach).astype(int), 0, fg.shape[1] - 1)
    hit = bgp[sy, sx]
    out[ys[hit], xs[hit]] = True
    return out


def _clusters(m: np.ndarray, min_px: int = 6):
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    if not n:
        return lab, []
    sizes = ndi.sum(m, lab, range(1, n + 1))
    keep = [i + 1 for i in np.where(sizes >= min_px)[0]]
    return lab, keep


@dataclass
class DRCResult:
    violations: list = field(default_factory=list)   # blocking
    advisories: list = field(default_factory=list)   # non-blocking
    marks: np.ndarray = None                          # bool, where blocking violations are
    rules: dict = field(default_factory=lambda: dict(RULES))

    @property
    def ok(self) -> bool:
        return not self.violations

    def summary(self) -> dict:
        return dict(ok=self.ok, rules=self.rules, raster_tolerance_mm=RASTER_TOL,
                    violations=self.violations, advisories=self.advisories)


def _where(m, lab, keep, H, ppm, limit=3):
    out = []
    for i in keep[:limit]:
        ys, xs = np.nonzero(lab == i)
        out.append([round(float(xs.mean()) / ppm, 2), round(float(H - ys.mean()) / ppm, 2)])
    return out


def _check_layer(res, name, fg, min_mm, rule, kind, marks, blocking=True, ppm=PXMM):
    m = narrow(fg, max(min_mm - RASTER_TOL, 0.01), ppm)
    lab, keep = _clusters(m)
    if keep:
        item = dict(rule=rule, layer=name, kind=kind, required_mm=min_mm, count=len(keep),
                    at_mm=_where(res, lab, keep, fg.shape[0], ppm))
        (res.violations if blocking else res.advisories).append(item)
        if blocking:
            marks |= np.isin(lab, keep)


def run_drc(layers: dict, drills_mm, outline, ppm: int = PXMM, rules: dict | None = None) -> DRCResult:
    """layers: F_Cu, B_Cu, F_Mask, B_Mask, F_Silk, B_Silk (bool arrays, y down, same shape).
    drills_mm: [(x_mm, y_mm, diameter_mm)] with y up (Gerber convention).
    outline: (w_mm, h_mm, corner_radius_mm)."""
    R = dict(RULES)
    if rules:
        R.update(rules)
    res = DRCResult(rules=R)
    any_layer = next(iter(layers.values()))
    H, W = any_layer.shape
    marks = np.zeros((H, W), bool)

    # copper width / space on both layers
    for key, nm in (("F_Cu", "top copper"), ("B_Cu", "bottom copper")):
        if key not in layers:
            continue
        L = layers[key]
        _check_layer(res, nm, L, R["min_trace"], "copper trace width", "width", marks, True, ppm)
        _check_layer(res, nm, ~L, R["min_space"], "copper space", "space", marks, True, ppm)
    # silk stroke width
    for key, nm in (("F_Silk", "top silk"), ("B_Silk", "bottom silk")):
        if key in layers and layers[key].any():
            _check_layer(res, nm, layers[key], R["min_silk"], "silk stroke width", "width", marks, True, ppm)
    # mask bridge (advisory)
    for key, nm in (("F_Mask", "top mask"), ("B_Mask", "bottom mask")):
        if key in layers and layers[key].any():
            _check_layer(res, nm, ~layers[key], R["mask_bridge"], "mask bridge", "space", marks, False, ppm)

    # board outline raster
    w, h, r = outline
    inside = np.zeros((H, W), np.uint8)
    import cv2
    rp = int(round(r * ppm))
    x1, y1 = int(round(w * ppm)), int(round(h * ppm))
    y0 = H - y1
    cv2.rectangle(inside, (rp, y0), (x1 - rp, H), 1, -1)
    cv2.rectangle(inside, (0, y0 + rp), (x1, H - rp), 1, -1)
    for cx, cy in ((rp, y0 + rp), (x1 - rp, y0 + rp), (rp, H - rp), (x1 - rp, H - rp)):
        cv2.circle(inside, (cx, cy), rp, 1, -1)
    inside = inside > 0
    # pad with background so the array border counts as "outside" (the outline can sit on it)
    d_edge = ndi.distance_transform_edt(np.pad(inside, 2))[2:-2, 2:-2] / ppm   # mm from outline, inside only
    near_edge = inside & (d_edge < R["edge_copper"] - RASTER_TOL)
    for key, nm in (("F_Cu", "top copper"), ("B_Cu", "bottom copper")):
        if key in layers:
            bad = layers[key] & near_edge
            lab, keep = _clusters(bad)
            if keep:
                res.violations.append(dict(rule="copper to board edge", layer=nm, kind="edge",
                                           required_mm=R["edge_copper"], count=len(keep),
                                           at_mm=_where(res, lab, keep, H, ppm)))
                marks |= np.isin(lab, keep)
    # copper outside the outline at all
    for key, nm in (("F_Cu", "top copper"), ("B_Cu", "bottom copper")):
        if key in layers and (layers[key] & ~inside).any():
            res.violations.append(dict(rule="copper outside board outline", layer=nm, kind="edge",
                                       required_mm=0, count=int((layers[key] & ~inside).sum()), at_mm=[]))

    # drills
    d_cu = {k: ndi.distance_transform_edt(layers[k]) / ppm for k in ("F_Cu", "B_Cu") if k in layers}
    bad_small, bad_ring, bad_edge = [], [], []
    for x, y, d in drills_mm:
        px, py = int(round(x * ppm)), int(round(H - y * ppm))
        if d < R["min_drill"] - 1e-6:
            bad_small.append([round(x, 2), round(y, 2)])
        if not (0 <= px < W and 0 <= py < H):
            bad_edge.append([round(x, 2), round(y, 2)]); continue
        if d < 1.0:       # vias and small PTH need a ring; big mounting holes get one too
            pass
        need = d / 2 + R["min_ring"] - RASTER_TOL
        for k, dm in d_cu.items():
            if dm[py, px] < need:
                bad_ring.append([round(x, 2), round(y, 2)]); break
        if d_edge[py, px] < d / 2 + R["hole_to_edge"] - RASTER_TOL:
            bad_edge.append([round(x, 2), round(y, 2)])
    if bad_small:
        res.violations.append(dict(rule="drill diameter", layer="drill", kind="drill", required_mm=R["min_drill"],
                                   count=len(bad_small), at_mm=bad_small[:3]))
    if bad_ring:
        res.violations.append(dict(rule="annular ring", layer="copper", kind="drill", required_mm=R["min_ring"],
                                   count=len(bad_ring), at_mm=bad_ring[:3]))
    if bad_edge:
        res.violations.append(dict(rule="hole to board edge", layer="drill", kind="drill", required_mm=R["hole_to_edge"],
                                   count=len(bad_edge), at_mm=bad_edge[:3]))
    if len(drills_mm) > 1:
        from scipy.spatial import cKDTree
        pts = np.array([(x, y) for x, y, _ in drills_mm]); dia = np.array([d for *_, d in drills_mm])
        tree = cKDTree(pts)
        pairs = tree.query_pairs(r=float(dia.max()) + R["hole_to_hole"] + 1e-6)
        tight = [(i, j) for i, j in pairs
                 if np.hypot(*(pts[i] - pts[j])) - (dia[i] + dia[j]) / 2 < R["hole_to_hole"] - RASTER_TOL]
        if tight:
            res.violations.append(dict(rule="hole to hole", layer="drill", kind="drill", required_mm=R["hole_to_hole"],
                                       count=len(tight), at_mm=[[round(float(pts[i][0]), 2), round(float(pts[i][1]), 2)] for i, _ in tight[:3]]))
    # silk over drill holes
    if "F_Silk" in layers or "B_Silk" in layers:
        hole = np.zeros((H, W), np.uint8)
        for x, y, d in drills_mm:
            cv2.circle(hole, (int(round(x * ppm)), int(round(H - y * ppm))), max(1, int(round(d * ppm / 2))), 1, -1)
        for key, nm in (("F_Silk", "top silk"), ("B_Silk", "bottom silk")):
            if key in layers:
                over = layers[key] & (hole > 0)
                if over.sum() > 4:
                    res.violations.append(dict(rule="silk over drill hole", layer=nm, kind="silk",
                                               required_mm=0, count=1, at_mm=[]))
    res.marks = marks
    return res


def format_report(res: DRCResult) -> str:
    if res.ok:
        s = "DRC: PASS, 0 violations."
    else:
        s = f"DRC: FAIL, {sum(v['count'] for v in res.violations)} violation(s) in {len(res.violations)} rule(s):"
        for v in res.violations:
            s += f"\n  - {v['rule']} on {v['layer']}: {v['count']} place(s), need >= {v['required_mm']} mm, e.g. at (mm) {v['at_mm']}"
    if res.advisories:
        s += "\n  advisories (not blocking): " + "; ".join(
            f"{a['rule']} on {a['layer']} x{a['count']}" for a in res.advisories)
    return s
