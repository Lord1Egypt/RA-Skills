#!/usr/bin/env python3
"""文本提取/去重/绑定 + 标题栏元数据。"""
import math, re, hashlib

EQUIPMENT_TAG_SUBTYPES = {
    "HP": "hopper",
    "BN": "bin",
    "AG": "auger",
    "DR": "dryer",
    "FN": "fan",
    "BR": "burner",
    "T": "storage_tank",
    "E": "heat_exchanger",
    "V": "vessel",
    "C": "column",
    "R": "reactor",
    "D": "drum",
}

def _equipment_subtype_from_tag(text):
    m = re.match(r"^([A-Z]{1,3})-?\d{2,4}$", (text or "").strip().upper())
    if not m:
        return None
    return EQUIPMENT_TAG_SUBTYPES.get(m.group(1))

def _match_first(patterns, text):
    for p in patterns:
        if re.search(p["regex"], text or ""): return p
    return None

def build_texts(entities, rules, ocr_texts=None):
    """Merge DXF texts + OCR texts, dedupe, assign IDs and roles."""
    all_texts = list(entities.get("texts",[]))
    if ocr_texts:
        # dedupe against existing by proximity+text
        existing_keys = set()
        for t in all_texts:
            key = (t.get("text","").strip(), round(t.get("x", t.get("x0",0))/100), round(t.get("y", t.get("y0",0))/100))
            existing_keys.add(key)
        for ot in ocr_texts:
            key = (ot.get("text","").strip(), round(ot.get("x0",0)/100), round(ot.get("y0",0)/100))
            if key not in existing_keys:
                all_texts.append(ot)
    tag_patterns = rules.get("tag_patterns",[])
    out = []
    txt_id = 0
    # dedupe by rounded position + text
    seen = set()
    for t in all_texts:
        txt = (t.get("text") or "").strip()
        if not txt: continue
        x = t.get("x", t.get("x0",0)); y = t.get("y", t.get("y0",0))
        key = (txt, round(x/50), round(y/50))
        if key in seen: continue
        seen.add(key)
        # bbox
        if "bbox" in t and t["bbox"]:
            bbox = t["bbox"]
        elif "x0" in t:
            bbox = [t["x0"], t["y0"], t.get("x1",t["x0"]+100), t.get("y1",t["y0"]+20)]
        else:
            h = t.get("height",200)
            w = max(len(txt)*h*0.6, h)
            bbox = [x, y, x+w, y+h]
        role_p = _match_first(tag_patterns, txt)
        role = role_p.get("role") if role_p else None
        conf = t.get("confidence", 1.0)
        if isinstance(conf, (int,float)) and conf > 1.0: conf = conf / 100.0
        txt_id += 1
        out.append({
            "id": "txt_%03d" % txt_id,
            "text": txt,
            "bbox": bbox,
            "confidence": round(conf,2),
            "linked_symbol_id": None,
            "role": role,
            "layer": t.get("layer"),
            "source": t.get("source", "dxf")
        })
    return out

def bind_tags(texts, symbols, rules):
    """Bind tag texts to nearest symbol."""
    factor = rules.get("tag_bind_radius_factor", 3.0)
    tag_patterns = rules.get("tag_patterns",[])
    for t in texts:
        if t.get("role") != "tag": continue
        role_type = None
        rp = _match_first(tag_patterns, t["text"])
        if rp: role_type = rp.get("type")
        cx = (t["bbox"][0]+t["bbox"][2])/2
        cy = (t["bbox"][1]+t["bbox"][3])/2
        best = None; best_d = float('inf')
        for s in symbols:
            if role_type and s["type"] != role_type: continue
            sb = s["bbox"]
            scx = (sb[0]+sb[2])/2; scy = (sb[1]+sb[3])/2
            half_diag = math.hypot(sb[2]-sb[0], sb[3]-sb[1])/2
            radius = half_diag * factor
            d = math.hypot(cx-scx, cy-scy)
            if d < radius and d < best_d:
                best = s; best_d = d
        if best:
            t["linked_symbol_id"] = best["id"]
            if not best.get("text"):
                best["text"] = t["text"]
            # ISA-5.1 subtype resolution for instruments
            if best["type"] == "instrument" and rp and rp.get("isa_function"):
                var_letter = t["text"][0].upper()
                var_map = rp.get("isa_variable_map", {})
                var_name = var_map.get(var_letter, var_letter.lower())
                func = rp["isa_function"]
                subtype = f"{var_name}_{func}"
                if not best.get("subtype"):
                    best["subtype"] = subtype
                    # raise confidence slightly for ISA-5.1 resolved subtype
                    best["confidence"] = min(1.0, best["confidence"] + 0.05)

    # Resolve equipment subtypes from bound tags first, then nearby unbound tags.
    for s in symbols:
        if s.get("type") != "equipment" or s.get("subtype") not in (None, "", "vessel"):
            continue
        sb = s.get("bbox") or [0, 0, 0, 0]
        scx = (sb[0] + sb[2]) / 2
        scy = (sb[1] + sb[3]) / 2
        half_diag = math.hypot(sb[2] - sb[0], sb[3] - sb[1]) / 2
        radius = half_diag * factor
        candidates = []
        for t in texts:
            subtype = _equipment_subtype_from_tag(t.get("text"))
            if not subtype:
                continue
            b = t.get("bbox") or [0, 0, 0, 0]
            tx = (b[0] + b[2]) / 2
            ty = (b[1] + b[3]) / 2
            d = math.hypot(tx - scx, ty - scy)
            linked = t.get("linked_symbol_id")
            if linked == s["id"]:
                candidates.append((0, d, t, subtype))
            elif not linked and d <= radius:
                candidates.append((1, d, t, subtype))
        if not candidates:
            continue
        candidates.sort(key=lambda item: (item[0], item[1]))
        _, _, tag_text, subtype = candidates[0]
        if not tag_text.get("linked_symbol_id"):
            tag_text["linked_symbol_id"] = s["id"]
        if not s.get("text"):
            s["text"] = tag_text["text"]
        s["subtype"] = subtype
        s["confidence"] = round(min(1.0, float(s.get("confidence", 0.0)) + 0.05), 2)
        evidence = s.setdefault("evidence", {})
        method = evidence.get("method") or ""
        if "+tag_subtype" not in method:
            evidence["method"] = method + "+tag_subtype" if method else "tag_subtype"
    return texts

def extract_metadata(texts, entities, rules):
    """Extract title block metadata from texts."""
    tag_patterns = rules.get("tag_patterns",[])
    md = {"title_block":{},"revision":"","scale":""}
    for t in texts:
        rp = _match_first(tag_patterns, t["text"])
        if not rp: continue
        role = rp.get("role","")
        val = re.sub(r'^[^:：]*[:：]?\s*', '', t["text"]).strip()
        if role == "title_drawing_no" and val:
            md["title_block"]["drawing_no"] = val
        elif role == "title_revision" and val:
            md["revision"] = val
        elif role == "title_scale" and val:
            md["scale"] = val
        elif role == "title_designer" and val:
            md["title_block"]["designer"] = val
    return md
