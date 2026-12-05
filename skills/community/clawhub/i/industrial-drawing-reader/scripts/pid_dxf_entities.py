#!/usr/bin/env python3
"""DXF → base_entities JSON（复用 cad-file-reader vendor 的 ezdxf，不改其源码）。"""
import json, math, os, sys

SKILLS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def _ensure_vendor(vendor_path=None):
    if vendor_path is None:
        cad_skill = os.environ.get("CAD_SKILL_DIR", os.path.join(SKILLS_DIR, "cad-file-reader"))
        vendor_path = os.path.join(cad_skill, "vendor")
    if vendor_path and os.path.isdir(vendor_path) and vendor_path not in sys.path:
        # Keep runtime site-packages first for Python-version-matched numpy;
        # vendor still supplies ezdxf when the runtime does not have it.
        if vendor_path not in sys.path:
            sys.path.append(vendor_path)

def extract(dxf_path, vendor_path=None):
    _ensure_vendor(vendor_path)
    import ezdxf
    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()
    out = {"format":"DXF","path":dxf_path,"dxf_path":dxf_path,
           "layers":[],"block_definitions":{},"inserts":[],
           "lines":[],"arcs":[],"circles":[],"polylines":[],"texts":[]}
    for lay in doc.layers:
        out["layers"].append(lay.dxf.name)
    # block definitions (internal geometry for fingerprinting)
    for blk in doc.blocks:
        if blk.name.startswith("*"): continue
        ents = []
        for e in blk:
            t = e.dxftype()
            if t == "LINE":
                ents.append({"type":"LINE","coords":[list(e.dxf.start)[:2],list(e.dxf.end)[:2]]})
            elif t == "CIRCLE":
                ents.append({"type":"CIRCLE","center":list(e.dxf.center)[:2],"radius":e.dxf.radius})
            elif t == "ARC":
                ents.append({"type":"ARC","center":list(e.dxf.center)[:2],"radius":e.dxf.radius,
                             "start_angle":e.dxf.start_angle,"end_angle":e.dxf.end_angle})
            elif t == "LWPOLYLINE":
                pts = [list(p)[:2] for p in e.get_points("xy")]
                ents.append({"type":"LWPOLYLINE","points":pts,"closed":e.closed})
            elif t == "TEXT":
                ents.append({"type":"TEXT","text":e.dxf.text,"pos":list(e.dxf.insert)[:2]})
        out["block_definitions"][blk.name] = {"entities":ents}
    # model space entities
    for e in msp:
        t = e.dxftype()
        h = e.dxf.get("handle", None) if hasattr(e.dxf,'get') else None
        if h is None:
            h = str(e.dxf.handle) if hasattr(e.dxf,'handle') else None
        lay = e.dxf.layer if hasattr(e.dxf,'layer') else None
        if t == "INSERT":
            ins = {"block":e.dxf.name,"x":e.dxf.insert.x,"y":e.dxf.insert.y,
                   "rotation":e.dxf.rotation,"xscale":e.dxf.xscale,"yscale":e.dxf.yscale,
                   "layer":lay,"handle":h}
            out["inserts"].append(ins)
        elif t == "LINE":
            out["lines"].append({"x1":e.dxf.start.x,"y1":e.dxf.start.y,
                                 "x2":e.dxf.end.x,"y2":e.dxf.end.y,"layer":lay,"handle":h})
        elif t == "CIRCLE":
            out["circles"].append({"cx":e.dxf.center.x,"cy":e.dxf.center.y,
                                   "r":e.dxf.radius,"layer":lay,"handle":h})
        elif t == "ARC":
            out["arcs"].append({"cx":e.dxf.center.x,"cy":e.dxf.center.y,"r":e.dxf.radius,
                                "start":e.dxf.start_angle,"end":e.dxf.end_angle,
                                "layer":lay,"handle":h})
        elif t == "LWPOLYLINE":
            pts = [list(p)[:2] for p in e.get_points("xy")]
            out["polylines"].append({"points":pts,"closed":bool(e.closed),"layer":lay,"handle":h})
        elif t == "TEXT":
            out["texts"].append({"text":e.dxf.text,"x":e.dxf.insert.x,"y":e.dxf.insert.y,
                                 "height":e.dxf.height,"rotation":e.dxf.rotation,
                                 "layer":lay,"handle":h,"etype":"TEXT"})
        elif t == "MTEXT":
            txt = e.plain_text() if hasattr(e,'plain_text') else e.text
            out["texts"].append({"text":txt,"x":e.dxf.insert.x,"y":e.dxf.insert.y,
                                 "height":e.dxf.char_height,"rotation":0.0,
                                 "layer":lay,"handle":h,"etype":"MTEXT"})
    return out

def block_bbox(blk_def, ins, pad=0.0):
    """Compute approximate bbox of an INSERT using block definition geometry (ignore rotation)."""
    if not blk_def or not blk_def.get("entities"):
        return None
    xs, ys = [], []
    bx = ins.get("x",0); by = ins.get("y",0)
    sx = ins.get("xscale",1) or 1; sy = ins.get("yscale",1) or 1
    for ent in blk_def["entities"]:
        t = ent["type"]
        if t == "LINE":
            for p in ent["coords"]: xs.append(p[0]); ys.append(p[1])
        elif t == "CIRCLE":
            xs += [ent["center"][0]-ent["radius"], ent["center"][0]+ent["radius"]]
            ys += [ent["center"][1]-ent["radius"], ent["center"][1]+ent["radius"]]
        elif t == "ARC":
            xs += [ent["center"][0]-ent["radius"], ent["center"][0]+ent["radius"]]
            ys += [ent["center"][1]-ent["radius"], ent["center"][1]+ent["radius"]]
        elif t == "LWPOLYLINE":
            for p in ent["points"]: xs.append(p[0]); ys.append(p[1])
        elif t == "TEXT":
            xs.append(ent["pos"][0]); ys.append(ent["pos"][1])
    if not xs: return None
    x1,x2 = min(xs)*sx+bx, max(xs)*sx+bx
    y1,y2 = min(ys)*sy+by, max(ys)*sy+by
    if x1 > x2: x1,x2 = x2,x1
    if y1 > y2: y1,y2 = y2,y1
    return [x1-pad, y1-pad, x2+pad, y2+pad]

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("dxf")
    ap.add_argument("-o","--out",default=None)
    ap.add_argument("--vendor",default=None)
    a = ap.parse_args()
    d = extract(a.dxf, a.vendor)
    if a.out:
        json.dump(d, open(a.out,"w",encoding="utf-8"), ensure_ascii=False, indent=2)
    else:
        json.dump(d, sys.stdout, ensure_ascii=False, indent=2)
