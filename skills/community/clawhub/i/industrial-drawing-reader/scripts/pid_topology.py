#!/usr/bin/env python3
"""拓扑重建：统一端点/线分量拓扑（P1-D）。

连接候选证据统一：
1. 矢量线邻接 / 端点容差（PDF/DXF）：线段端点在 tolerance 内并查集成簇，
   BFS 在符号簇之间找连通路径（阶段 P0 原逻辑原样保留）。
2. 栅格墨线连通分量（扫描）：二值墨线 -> 擦除符号/OCR 文本 box -> 4-连通分量，
   符号贴在同一个墨线连通域即相连（参考 pid-parser connect.py，本机用纯 numpy RLE 标签，无 scipy）。
两种证据合并后输出同一 v0 JSON 契约；每条连接写可审计 evidence：
method/sources/component；栅格专属连接置信度压到 <=0.45（review 区间，不伪造高置信）。
"""
import math, re, json, os
from collections import defaultdict

REVIEW_REASON_MAP = {
    "标注文字未绑定到符号": "ambiguous_text_binding",
    "低置信度符号推断": "low_confidence_inference",
    "低置信度连接或端点不明确": "low_confidence_inference",
    "OCR/文字识别置信度低": "low_confidence_inference",
    "符号未连接到任何管线": "incomplete_geometry",
    "设备类型未识别": "low_confidence_inference",
}

_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}
RASTER_CONF_CAP = 0.45

def _review_entry(item, reason, confidence):
    return {
        "item": item,
        "reason": REVIEW_REASON_MAP.get(reason, reason),
        "review_notes": reason,
        "confidence": confidence,
    }

def _text_xy(t):
    if "x" in t: return t["x"], t.get("y",0)
    if "x0" in t: return t["x0"], t.get("y0",0)
    b = t.get("bbox")
    if b: return (b[0]+b[2])/2, (b[1]+b[3])/2
    return 0, 0

class UF:
    def __init__(self,n): self.p=list(range(n))
    def find(self,a):
        while self.p[a]!=a: self.p[a]=self.p[self.p[a]]; a=self.p[a]
        return a
    def union(self,a,b):
        ra,rb=self.find(a),self.find(b)
        if ra!=rb: self.p[ra]=rb

def _match_any(patterns, text):
    for p in patterns:
        if re.search(p, text or ""): return True
    return False


# ---------------------------------------------------------------- 统一候选层
def _nearest_role_text(center, texts, tag_patterns, roles=("medium", "pipe_size")):
    best = None
    best_role = None
    best_d = float("inf")
    for t in texts:
        role_p = None
        for tp in tag_patterns:
            if re.search(tp["regex"], t.get("text", "") or ""):
                role_p = tp
                break
        if not role_p or role_p.get("role") not in roles:
            continue
        tx, ty = _text_xy(t)
        d = math.hypot(tx - center[0], ty - center[1])
        if d < best_d:
            best_d = d
            best = t
            best_role = role_p
    return best, best_role


def _nearest_medium(center, texts, tag_patterns):
    """P0 规则：每连通分量/网络只取最近 medium|pipe_size 文本一次，共享给内部连接。"""
    best, role = _nearest_role_text(center, texts, tag_patterns)
    if best is None:
        return None
    if role["role"] == "medium":
        mm = role.get("medium_map", {})
        raw = best["text"].strip()
        full = re.sub(r"\s+", " ", raw).strip().upper()
        if full in mm:
            return mm[full]
        prefix = raw.split("-")[0].split("_")[0].strip().upper()
        return mm.get(prefix, raw.lower())
    return best["text"].strip().lower()


def _rle_label(mask):
    """纯 numpy 4-连通分量标签（RLE 逐行并查集）。返回 (labels, ncomp)。"""
    import numpy as np
    h, w = mask.shape
    parent = []

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    labels = np.zeros(mask.shape, dtype=np.int32)
    ncomp = 0
    prev = []  # 上一行 (label, x0, x1)
    for y in range(h):
        row = mask[y]
        cur = []
        x = 0
        while x < w:
            if row[x]:
                s = x
                while x < w and row[x]:
                    x += 1
                ncomp += 1
                lab = ncomp - 1
                parent.append(lab)
                for pl, ps, pe in prev:
                    if s <= pe and ps <= x - 1:
                        union(lab, pl)
                cur.append((lab, s, x - 1))
                labels[y, s:x] = lab + 1  # 暂存 1-based
            else:
                x += 1
        prev = cur
    if ncomp == 0:
        return labels, 0
    # 并查集压缩 + 紧凑重编号（向量化 remap）
    root_of = {}
    for i in range(ncomp):
        root = find(i)
        root_of.setdefault(root, len(root_of))
    remap = np.zeros(ncomp + 1, dtype=np.int32)
    # 修复：标签存的是原始 run 的 lab+1，而不是 root；合并后的 run 必须按
    # 原 lab 找到最终 root 再映射到紧凑编号，否则会错误映射成 0（墨线丢失）。
    for lab in range(ncomp):
        root = find(lab)
        remap[lab + 1] = root_of[root] + 1
    labels_flat = remap[labels.reshape(-1)]
    return labels_flat.reshape(h, w), len(root_of)


def _raster_networks(raster_path, symbols, texts, ring=8, min_pixels=30):
    """墨线连通域：返回 [{component,symbols,size,bbox}]。"""
    import numpy as np
    from PIL import Image
    im = Image.open(raster_path).convert("L")
    arr = np.asarray(im, dtype=np.uint8)
    lines = arr < 128
    h, w = lines.shape
    erase = []
    for s in symbols:
        b = s.get("bbox")
        if b and len(b) == 4:
            erase.append([int(round(v)) for v in b])
    for t in texts or []:
        b = t.get("bbox")
        if b and len(b) == 4:
            erase.append([int(round(v)) for v in b])
    for x1, y1, x2, y2 in erase:
        lines[max(y1, 0):y2 + 1, max(x1, 0):x2 + 1] = False
    label, ncomp = _rle_label(lines)
    if ncomp == 0:
        return []
    sizes = np.bincount(label.reshape(-1), minlength=ncomp + 1)
    comp_symbols = defaultdict(set)
    for s in symbols:
        b = s.get("bbox")
        if not b or len(b) != 4:
            continue
        x1, y1, x2, y2 = [int(round(v)) for v in b]
        ys0 = max(y1 - ring, 0); ys1 = min(y2 + ring + 1, h)
        xs0 = max(x1 - ring, 0); xs1 = min(x2 + ring + 1, w)
        if ys0 >= ys1 or xs0 >= xs1:
            continue
        win = label[ys0:ys1, xs0:xs1]
        for c in np.unique(win):
            if c == 0:
                continue
            if sizes[c] < min_pixels:
                continue
            comp_symbols[c].add(s["id"])
    networks = []
    for c, ids in comp_symbols.items():
        if len(ids) < 2:
            continue
        ys, xs = np.nonzero(label == c)
        networks.append({
            "component": int(c),
            "symbols": sorted(ids),
            "size": int(sizes[c]),
            "bbox": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        })
    return networks


def _raster_connections(raster_path, symbols, texts, tag_patterns, start_id,
                        ring=8, min_pixels=30):
    conns = []
    for net in _raster_networks(raster_path, symbols, texts, ring, min_pixels):
        b = net["bbox"]
        center = ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)
        medium = _nearest_medium(center, texts, tag_patterns)
        ids = net["symbols"]
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                start_id += 1
                conns.append({
                    "id": "conn_%03d" % start_id,
                    "from": ids[i], "to": ids[j],
                    "line_type": "pipe",
                    "medium": medium,
                    "confidence": RASTER_CONF_CAP,
                    "evidence_points": [[round(center[0], 3), round(center[1], 3)]],
                    "evidence": {
                        "method": "raster_connected_component",
                        "sources": ["raster_connected_component"],
                        "component": str(net["component"]),
                    },
                })
    return conns, start_id


def _raster_line_points(lines):
    """栅格游程管线的端点 + 线分量中心（用于文本-管线软证据）。"""
    pts = []
    for l in lines:
        x1, y1, x2, y2 = l["x1"], l["y1"], l["x2"], l["y2"]
        pts.append((x1, y1))
        pts.append((x2, y2))
        pts.append(((x1 + x2) / 2.0, (y1 + y2) / 2.0))
    return pts


def _text_center(t):
    b = t.get("bbox")
    if b and len(b) == 4:
        return ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)
    return _text_xy(t)


def _sym_center(symbols, sid):
    for s in symbols:
        if s.get("id")==sid and s.get("bbox") and len(s.get("bbox"))==4:
            b=s["bbox"]; return ((b[0]+b[2])/2.0,(b[1]+b[3])/2.0)
    return (1e9,1e9)


def _raster_soft_connections(lines, symbols, texts, tag_patterns, start_id,
                            line_radius=80.0, symbol_radius=120.0, max_partners=8):
    """管线文本-墨线软证据：文本 bbox 与最近管线端点/线分量中心在阈值内时，
    把文本锚定到该线分量，并召回文本附近符号间的连接候选。

    只作用于栅格/扫描分支，置信度沿用 RASTER_CONF_CAP，保留低置信复核。
    """
    conns = []
    line_pts = _raster_line_points(lines)
    if not line_pts:
        return conns, start_id
    for t in texts:
        rp = None
        for tp in tag_patterns:
            if re.search(tp.get("regex", ""), t.get("text", "") or ""):
                rp = tp
                break
        if not rp or rp.get("role") not in ("medium", "pipe_size"):
            continue
        tc = _text_center(t)
        best = None
        bd = float("inf")
        for px, py in line_pts:
            d2 = (px - tc[0]) ** 2 + (py - tc[1]) ** 2
            if d2 < bd:
                bd = d2
                best = (px, py)
        if best is None or math.sqrt(bd) > line_radius:
            continue
        members = []
        for s in symbols:
            sb = s.get("bbox")
            if not sb or len(sb) != 4:
                continue
            sc = ((sb[0] + sb[2]) / 2.0, (sb[1] + sb[3]) / 2.0)
            if math.hypot(sc[0] - best[0], sc[1] - best[1]) <= symbol_radius:
                members.append(s["id"])
        members = sorted(set(members))
        if len(members) < 2:
            continue
        # 防扇出：文本附近符号超过 max_partners 时仅保留离最近线点最近的 K 个
        if len(members) > max_partners:
            def _key(sid):
                cx,cy=_sym_center(symbols,sid)
                return math.hypot(cx-best[0], cy-best[1])
            members = sorted(members, key=_key)[:max_partners]
        medium = None
        if rp.get("role") == "medium":
            medium = _nearest_medium(tc, [t], tag_patterns)
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                start_id += 1
                conns.append({
                    "id": "conn_%03d" % start_id,
                    "from": members[i], "to": members[j],
                    "line_type": "pipe",
                    "medium": medium,
                    "confidence": RASTER_CONF_CAP,
                    "evidence_points": [[round(best[0], 3), round(best[1], 3)]],
                    "evidence": {
                        "method": "raster_text_line_proximity",
                        "sources": ["raster_text_line_proximity"],
                        "component": "text_" + str(t.get("id", "")),
                    },
                })
    return conns, start_id


def _merge_connections(vector_conns, raster_conns):

    out = [dict(c) for c in vector_conns]
    by = {}
    for c in out:
        by[(c.get("from"), c.get("to"))] = c
    for rc in raster_conns:
        key = (rc.get("from"), rc.get("to"))
        ex = by.get(key)
        if ex is None:
            out.append(rc)
            by[key] = rc
            continue
        ev = ex.setdefault("evidence", {})
        srcs = list(ev.get("sources") or ["vector_line_adjacency"])
        rc_srcs = rc.get("evidence", {}).get("sources") or []
        for extra in list(rc_srcs) + ["raster_connected_component", "vector_line_adjacency"]:
            if extra and extra not in srcs:
                srcs.append(extra)
        ev["sources"] = srcs
        ev["method"] = "+".join(sorted(srcs))
        if not ex.get("medium") and rc.get("medium"):
            ex["medium"] = rc["medium"]
    return out


def build_topology(entities, symbols, rules, all_texts=None, raster_path=None,
                   raster_ring=8, raster_min_pixels=30,
                   soft_line_radius=80.0, soft_symbol_radius=120.0,
                   soft_max_partners=8):
    lines = entities.get("lines",[])
    polylines = entities.get("polylines",[])
    all_texts = all_texts or entities.get("texts",[])

    pipe_pats = rules.get("pipe_layer_patterns",[])
    signal_pats = rules.get("signal_layer_patterns",[])
    tol_factor = rules.get("tolerance_factor",0.02)
    tag_patterns = rules.get("tag_patterns",[])

    # collect segments
    segments = []
    for l in lines:
        segments.append({"x1":l["x1"],"y1":l["y1"],"x2":l["x2"],"y2":l["y2"],
                         "layer":l.get("layer"),"handle":l.get("handle")})
    for pl in polylines:
        pts = pl.get("points",[])
        for i in range(len(pts)-1):
            segments.append({"x1":pts[i][0],"y1":pts[i][1],
                             "x2":pts[i+1][0],"y2":pts[i+1][1],
                             "layer":pl.get("layer"),"handle":pl.get("handle")})
        if pl.get("closed") and len(pts)>2:
            segments.append({"x1":pts[-1][0],"y1":pts[-1][1],
                             "x2":pts[0][0],"y2":pts[0][1],
                             "layer":pl.get("layer"),"handle":pl.get("handle")})

    # classify by line_type
    for s in segments:
        lay = s.get("layer") or ""
        if _match_any(signal_pats, lay):
            s["line_type"] = "signal"
        elif _match_any(pipe_pats, lay):
            s["line_type"] = "pipe"
        else:
            s["line_type"] = "pipe"  # default fallback

    # tolerance from median segment length
    lens = sorted(math.hypot(s["x2"]-s["x1"], s["y2"]-s["y1"]) for s in segments)
    median_len = lens[len(lens)//2] if lens else 1000
    tolerance = max(1.0, median_len * tol_factor)
    tol2 = tolerance * tolerance

    # build graph per line_type
    connections = []
    conn_id = 0
    for line_type in ["pipe","signal"]:
        segs = [s for s in segments if s["line_type"]==line_type]
        if not segs: continue
        n = len(segs)
        uf = UF(2*n)
        pts = []
        for i,s in enumerate(segs):
            pts.append((s["x1"],s["y1"]))
            pts.append((s["x2"],s["y2"]))
        # sort by x and union nearby endpoints
        order = sorted(range(len(pts)), key=lambda i: pts[i][0])
        for ai in range(len(order)):
            i = order[ai]
            xi,yi = pts[i]
            for bi in range(ai+1, len(order)):
                j = order[bi]
                xj,yj = pts[j]
                if xj - xi > tolerance: break
                if (xi-xj)**2 + (yi-yj)**2 <= tol2:
                    uf.union(i,j)
        # cluster roots and adjacency
        root_pts = {}
        root_points = defaultdict(list)
        adj = defaultdict(set)
        seg_layer = defaultdict(set)
        for i,s in enumerate(segs):
            r1,r2 = uf.find(2*i), uf.find(2*i+1)
            adj[r1].add(r2); adj[r2].add(r1)
            seg_layer[(min(r1,r2),max(r1,r2))].add(s.get("layer"))
        for idx,p in enumerate(pts):
            r = uf.find(idx)
            root_points[r].append(p)
            if r not in root_pts: root_pts[r] = p

        # Resolve medium once per connected component, from the nearest medium/pipe-size text
        # to the component bounding-box center.
        component_medium = {}
        for r, component_points in root_points.items():
            xs = [pt[0] for pt in component_points]
            ys = [pt[1] for pt in component_points]
            center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            component_medium[r] = _nearest_medium(center, all_texts, tag_patterns)

        # attach symbols to clusters (bbox inflated by tolerance)
        sym_clusters = defaultdict(set)  # sym_id -> set of cluster roots
        for sym in symbols:
            b = sym["bbox"]; pad = tolerance * 3
            for r,(px,py) in root_pts.items():
                if b[0]-pad <= px <= b[2]+pad and b[1]-pad <= py <= b[3]+pad:
                    sym_clusters[sym["id"]].add(r)

        # BFS between symbol clusters to find connections
        sym_ids = list(sym_clusters.keys())
        for si in range(len(sym_ids)):
            for sj in range(si+1, len(sym_ids)):
                a, b_sym = sym_ids[si], sym_ids[sj]
                roots_a = sym_clusters[a]
                roots_b = sym_clusters[b_sym]
                if not roots_a or not roots_b: continue
                # BFS from roots_a
                visited = set()
                parent = {}
                queue = list(roots_a)
                for r in queue: visited.add(r); parent[r] = None
                found = None
                while queue:
                    cur = queue.pop(0)
                    if cur in roots_b:
                        found = cur; break
                    for nb in adj.get(cur,()):
                        if nb not in visited:
                            visited.add(nb); parent[nb] = cur
                            queue.append(nb)
                if found is None: continue
                # reconstruct path
                path = []
                cur = found
                while cur is not None:
                    path.append(cur)
                    cur = parent[cur]
                path.reverse()
                # evidence points
                ev_pts = [list(root_pts[r]) for r in path]
                # layers on path
                layers_on_path = set()
                for i in range(len(path)-1):
                    key = (min(path[i],path[i+1]),max(path[i],path[i+1]))
                    layers_on_path |= seg_layer.get(key,set())
                # confidence: direct (path len 2) high, decay with hops
                hops = len(path)-1
                conf = max(0.35, 0.95 - 0.08 * max(0, hops-1))
                tier = "confirmed_evidence" if conf >= 0.90 else "inferred_candidate" if conf >= 0.50 else "review_required"
                conn_id += 1
                cid = "conn_%03d" % conn_id
                # All connections in the same connected component share its medium.
                medium = component_medium.get(path[0])
                conn = {
                    "id": cid, "from": a, "to": b_sym,
                    "line_type": line_type, "medium": medium,
                    "confidence": round(conf,2),
                    "evidence_points": ev_pts,
                    "evidence": {
                        "method": "vector_line_adjacency",
                        "sources": ["vector_line_adjacency"],
                        "component": "_".join(str(r) for r in path),
                    }
                }
                connections.append(conn)

    # 统一候选：栅格墨线连通分量证据（扫描/图片路径自动探测，不影响 DXF/矢量 PDF）
    if raster_path is None:
        p = entities.get("path")
        if p and os.path.splitext(str(p))[1].lower() in _IMAGE_EXTS:
            raster_path = p
    if raster_path:
        raster_conns, conn_id = _raster_connections(
            raster_path, symbols, all_texts, tag_patterns, conn_id,
            ring=raster_ring, min_pixels=raster_min_pixels)
        connections = _merge_connections(connections, raster_conns)
        # 软证据：管线文本串靠近墨线端点/线分量中心时，参与连接召回
        soft_conns, conn_id = _raster_soft_connections(
            segments, symbols, all_texts, tag_patterns, conn_id,
            line_radius=soft_line_radius, symbol_radius=soft_symbol_radius,
            max_partners=soft_max_partners)
        if soft_conns:
            connections = _merge_connections(connections, soft_conns)
    return connections

def build_review(symbols, connections, texts=None, threshold=0.60):
    review = []
    for s in symbols:
        if s["confidence"] < threshold:
            review.append(_review_entry(s["id"], "低置信度符号推断", s["confidence"]))
    for c in connections:
        if c["confidence"] < threshold:
            review.append(_review_entry(c["id"], "低置信度连接或端点不明确", c["confidence"]))
    # symbols with no connections
    conn_syms = set()
    for c in connections:
        if c.get("from"): conn_syms.add(c["from"])
        if c.get("to"): conn_syms.add(c["to"])
    for s in symbols:
        if s["id"] not in conn_syms:
            review.append(_review_entry(s["id"], "符号未连接到任何管线", s["confidence"]))
    if texts:
        for t in texts:
            if t.get("role") == "tag" and not t.get("linked_symbol_id"):
                review.append(_review_entry(t["id"], "标注文字未绑定到符号", t["confidence"]))
            elif t["confidence"] < 0.60:
                review.append(_review_entry(t["id"], "OCR/文字识别置信度低", t["confidence"]))
    return review
