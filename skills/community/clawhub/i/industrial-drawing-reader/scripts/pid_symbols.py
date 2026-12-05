#!/usr/bin/env python3
"""规则符号检测：块名/图层/几何指纹/邻近文字。"""
import json, math, re, os

def load_rules(path):
    with open(path, encoding="utf-8") as f: return json.load(f)

def _match_first(patterns, text):
    if not text: return None
    for p in patterns:
        if re.search(p["regex"], text):
            return p
    return None

def detect_symbols(entities, rules, texts=None):
    """entities: base_entities dict. texts: list of text dicts for tag binding."""
    symbols = []
    used_handles = set()
    sym_id = 0
    inserts = entities.get("inserts", [])
    blk_defs = entities.get("block_definitions", {})
    circles = entities.get("circles", [])
    polylines = entities.get("polylines", [])
    lines = entities.get("lines", [])
    all_texts = texts or entities.get("texts", [])

    tag_patterns = rules.get("tag_patterns", [])
    blk_pats = rules.get("block_name_patterns", [])
    lay_pats = rules.get("layer_patterns", [])
    geo = rules.get("geometric_fingerprints", {})

    def next_id():
        nonlocal sym_id
        sym_id += 1
        return "sym_%03d" % sym_id

    def bind_text(bbox):
        """Find tag text nearest to symbol bbox center."""
        cx = (bbox[0]+bbox[2])/2; cy = (bbox[1]+bbox[3])/2
        half_diag = math.hypot(bbox[2]-bbox[0], bbox[3]-bbox[1])/2
        radius = half_diag * rules.get("tag_bind_radius_factor", 3.0)
        best = None; best_d = radius
        for t in all_texts:
            tag_p = _match_first(tag_patterns, t.get("text",""))
            if not tag_p or tag_p.get("role") != "tag": continue
            tx = t.get("x", t.get("x0",0)); ty = t.get("y", t.get("y0",0))
            d = math.hypot(tx-cx, ty-cy)
            if d < best_d:
                best = t; best_d = d
        return best

    # 1) Block-name match on INSERTs
    for ins in inserts:
        bn = ins.get("block","")
        p = _match_first(blk_pats, bn)
        if not p: continue
        blk_def = blk_defs.get(bn)
        bbox = None
        if blk_def:
            from pid_dxf_entities import block_bbox
            bbox = block_bbox(blk_def, ins, pad=1.0)
        if not bbox:
            sz = 500
            bbox = [ins["x"]-sz, ins["y"]-sz, ins["x"]+sz, ins["y"]+sz]
        conf = p["confidence"]
        tier = "confirmed_evidence" if conf >= 0.90 else "inferred_candidate"
        if not p.get("subtype"):
            tier = min(tier, "inferred_candidate")
        tag = bind_text(bbox)
        symbols.append({
            "id": next_id(), "type": p["type"], "subtype": p.get("subtype"),
            "bbox": bbox, "text": tag["text"] if tag else None,
            "confidence": conf, "confidence_tier": tier,
            "review_reasons": [] if tier=="confirmed_evidence" else ["low_confidence_inference"] if not p.get("subtype") else [],
            "evidence": {"layer": ins.get("layer"), "handle": ins.get("handle"),
                         "block_name": bn, "method": "block_name_match", "source": "dxf_entities"}
        })
        used_handles.add(ins.get("handle"))

    # 2) Circle → instrument (fallback, skip circles already in block inserts)
    ci = geo.get("circle_instrument", {})
    for c in circles:
        r = c.get("r",0)
        if ci.get("min_r",80) <= r <= ci.get("max_r",2000):
            bbox = [c["cx"]-r, c["cy"]-r, c["cx"]+r, c["cy"]+r]
            # skip if inside an existing symbol bbox
            if any(s["bbox"][0]<=c["cx"]<=s["bbox"][2] and s["bbox"][1]<=c["cy"]<=s["bbox"][3] for s in symbols):
                continue
            tag = bind_text(bbox)
            symbols.append({
                "id": next_id(), "type": ci["type"], "subtype": ci.get("subtype"),
                "bbox": bbox, "text": tag["text"] if tag else None,
                "confidence": ci["confidence"], "confidence_tier": "inferred_candidate",
                "review_reasons": ["low_confidence_inference"],
                "evidence": {"layer": c.get("layer"), "handle": c.get("handle"),
                             "block_name": None, "method": "geometric_fingerprint_circle",
                             "source": "dxf_entities"}
            })

    # 3) Diamond → instrument (closed polyline with 4 vertices, rhombus)
    di = geo.get("diamond_instrument", {})
    for pl in polylines:
        pts = pl.get("points",[])
        if not pl.get("closed") or len(pts) != 4: continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        w = max(xs)-min(xs); h = max(ys)-min(ys)
        sz = max(w,h)
        if not (di.get("min_size",60) <= sz <= di.get("max_size",2500)): continue
        cx = (min(xs)+max(xs))/2; cy = (min(ys)+max(ys))/2
        # check rhombus: all sides equal
        sides = []
        for i in range(4):
            j = (i+1)%4
            sides.append(math.hypot(pts[j][0]-pts[i][0], pts[j][1]-pts[i][1]))
        avg = sum(sides)/4
        if all(abs(s-avg) < avg*0.15 for s in sides):
            bbox = [min(xs), min(ys), max(xs), max(ys)]
            if any(s["bbox"][0]<=cx<=s["bbox"][2] and s["bbox"][1]<=cy<=s["bbox"][3] for s in symbols):
                continue
            tag = bind_text(bbox)
            symbols.append({
                "id": next_id(), "type": di["type"], "subtype": di.get("subtype"),
                "bbox": bbox, "text": tag["text"] if tag else None,
                "confidence": di["confidence"], "confidence_tier": "inferred_candidate",
                "review_reasons": ["low_confidence_inference"],
                "evidence": {"layer": pl.get("layer"), "handle": pl.get("handle"),
                             "block_name": None, "method": "geometric_fingerprint_diamond",
                             "source": "dxf_entities"}
            })

    # 4) Large rectangle → equipment
    re_ = geo.get("rect_equipment", {})
    for pl in polylines:
        pts = pl.get("points",[])
        if len(pts) < 4: continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        w = max(xs)-min(xs); h = max(ys)-min(ys)
        sz = max(w,h)
        if sz < re_.get("min_size",2000): continue
        cx = (min(xs)+max(xs))/2; cy = (min(ys)+max(ys))/2
        if any(s["bbox"][0]<=cx<=s["bbox"][2] and s["bbox"][1]<=cy<=s["bbox"][3] for s in symbols):
            continue
        bbox = [min(xs), min(ys), max(xs), max(ys)]
        tag = bind_text(bbox)
        symbols.append({
            "id": next_id(), "type": re_["type"], "subtype": re_.get("subtype"),
            "bbox": bbox, "text": tag["text"] if tag else None,
            "confidence": re_["confidence"], "confidence_tier": "inferred_candidate",
            "review_reasons": ["low_confidence_inference"],
            "evidence": {"layer": pl.get("layer"), "handle": pl.get("handle"),
                         "block_name": None, "method": "geometric_fingerprint_rect",
                         "source": "dxf_entities"}
        })

    # 4b) Layer-based polyline detection: closed polylines on equipment/vessels/instruments layers
    lay_pats_compiled = [(re.compile(lp["regex"]), lp) for lp in lay_pats]
    for pl in polylines:
        lay = pl.get("layer") or ""
        if not pl.get("closed"): continue
        pts = pl.get("points", [])
        if len(pts) < 3: continue
        xs = [pt[0] for pt in pts]; ys = [pt[1] for pt in pts]
        cx = (min(xs)+max(xs))/2; cy = (min(ys)+max(ys))/2
        if any(s["bbox"][0]<=cx<=s["bbox"][2] and s["bbox"][1]<=cy<=s["bbox"][3] for s in symbols):
            continue
        for pat_re, pat in lay_pats_compiled:
            if pat_re.search(lay):
                bbox = [min(xs), min(ys), max(xs), max(ys)]
                tag = bind_text(bbox)
                symbols.append({
                    "id": next_id(), "type": pat["type"], "subtype": pat.get("subtype"),
                    "bbox": bbox, "text": tag["text"] if tag else None,
                    "confidence": pat["confidence"], "confidence_tier": "inferred_candidate",
                    "review_reasons": ["low_confidence_inference"],
                    "evidence": {"layer": lay, "handle": pl.get("handle"),
                                 "block_name": None, "method": "layer_polyline_match",
                                 "source": "dxf_entities"}
                })
                break

    # 5) X-crossing lines on pipe layers → valve (bowtie fallback)
    bv = geo.get("bowtie_valve", {})
    pipe_pats = [re.compile(p) for p in rules.get("pipe_layer_patterns",[])]
    for i, l1 in enumerate(lines):
        lay1 = l1.get("layer","")
        if not any(pp.search(lay1) for pp in pipe_pats): continue
        sz1 = math.hypot(l1["x2"]-l1["x1"], l1["y2"]-l1["y1"])
        if not (bv.get("min_size",30) <= sz1 <= bv.get("max_size",3000)): continue
        for j in range(i+1, len(lines)):
            l2 = lines[j]
            if l2.get("layer") != lay1: continue
            sz2 = math.hypot(l2["x2"]-l2["x1"], l2["y2"]-l2["y1"])
            if not (bv.get("min_size",30) <= sz2 <= bv.get("max_size",3000)): continue
            cx1,cy1 = (l1["x1"]+l1["x2"])/2,(l1["y1"]+l1["y2"])/2
            cx2,cy2 = (l2["x1"]+l2["x2"])/2,(l2["y1"]+l2["y2"])/2
            d = math.hypot(cx1-cx2, cy1-cy2)
            if d > max(sz1,sz2)*0.3: continue
            cx = (cx1+cx2)/2; cy = (cy1+cy2)/2
            if any(s["bbox"][0]<=cx<=s["bbox"][2] and s["bbox"][1]<=cy<=s["bbox"][3] for s in symbols):
                continue
            half = max(sz1,sz2)/2
            bbox = [cx-half, cy-half, cx+half, cy+half]
            tag = bind_text(bbox)
            symbols.append({
                "id": next_id(), "type": bv["type"], "subtype": bv.get("subtype"),
                "bbox": bbox, "text": tag["text"] if tag else None,
                "confidence": bv["confidence"], "confidence_tier": "inferred_candidate",
                "review_reasons": ["low_confidence_inference"],
                "evidence": {"layer": lay1, "handle": l1.get("handle"),
                             "block_name": None, "method": "geometric_fingerprint_bowtie",
                             "source": "dxf_entities"}
            })
            break

    # dedupe by bbox overlap (keep higher confidence)
    symbols.sort(key=lambda s: -s["confidence"])
    final = []
    for s in symbols:
        b = s["bbox"]
        dup = False
        for f in final:
            fb = f["bbox"]
            if b[0] < fb[2] and b[2] > fb[0] and b[1] < fb[3] and b[3] > fb[1]:
                dup = True; break
        if not dup: final.append(s)
    # re-assign IDs sequentially
    for i, s in enumerate(final):
        s["id"] = "sym_%03d" % (i+1)
    return final
