#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_model.py — 单张图纸的结构化模型转储（cad-model/v1）。

把一张 DWG/DXF 解析成**与下游无关**的 JSON 模型，供需要"按块/按实体坐标"消费的
技能一次拿全（不必各自引入 ezdxf）。本脚本是识图底座的一部分：
只输出图上事实（文字/块引用与 ATTRIB/标注几何/线几何/块定义），不做语义判定、
不做算量、不猜楼栋。

口径（cad-model/v1）：
  - modelspace: 模型空间实体（TEXT/MTEXT/INSERT/DIMENSION/LINE/LWPOLYLINE）
  - blocks:     全部块定义（非 * 匿名块 + 从模型空间可达的 * 匿名块/动态块），
                每个块给出基点与同类实体；INSERT 带局部仿射矩阵 [a,b,c,d,e,f]
                与 ATTRIB（tag/text/layer/x/y）
  - DIMENSION:  p2/p3（defpoint2/defpoint3）+ measurement（ezdxf 实测）
  - 文字统一走 cad_scan.normalize（\\\\M+5XXXX GBK MBCS / \\\\U+XXXX 解码）；
    MTEXT 取 plain_text
  - 输入 .dwg 时先用 read_cad.convert_dwg_to_dxf（优先 ODA）转 DXF 再转储

用法：
  python3 scripts/run_cad.py cad_model <图.dwg|图.dxf> --out model.json
  python3 scripts/cad_model.py <图.dwg|图.dxf> --out model.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import sys
import time
from collections import Counter
from pathlib import Path

VERSION = "1.0.0"
SCHEMA = "cad-model/v1"
HERE = Path(__file__).resolve().parent


def _resolve_vendor() -> Path:
    env = os.environ.get("CAD_SKILL_VENDOR")
    if env and Path(env).is_dir():
        return Path(env)
    own = HERE.parent / "vendor"
    if own.is_dir():
        return own
    for cand in sorted(Path.home().glob(".workbuddy/skills/*/cad-file-reader/vendor")):
        if cand.is_dir():
            return cand
    for cand in (Path.home() / ".codex/skills/cad-file-reader/vendor",):
        if cand.is_dir():
            return cand
    return own


VENDOR = _resolve_vendor()
if VENDOR.is_dir() and str(VENDOR) not in sys.path:
    sys.path.insert(0, str(VENDOR))

try:  # 复用 cad_scan 的文字解码口径（\\M+5XXXX / \\U+XXXX）
    from cad_scan import normalize as _normalize  # type: ignore
except Exception:  # pragma: no cover - 独立运行时的最小兜底
    def _normalize(s: str) -> str:
        s = s or ""
        s = re.sub(r"\\U\+([0-9A-Fa-f]{4})", lambda m: chr(int(m.group(1), 16)), s)
        s = re.sub(r"\\M\+5([0-9A-Fa-f]{4})",
                   lambda m: bytes.fromhex(m.group(1)).decode("gbk", "replace"), s)
        return s


def normalize(s) -> str:
    try:
        return _normalize(str(s or ""))
    except Exception:
        return str(s or "")


def _r(v, nd=3):
    try:
        f = float(v)
    except Exception:
        return None
    if not math.isfinite(f):
        return None
    return round(f, nd)


def _pt(p):
    return [_r(p[0]), _r(p[1])]


def _affine(mm):
    """ezdxf Matrix44 → 2D 仿射 (a,b,c,d,e,f)：x'=a*x+b*y+e, y'=c*x+d*y+f。"""
    try:
        return (_r(mm[0, 0], 6), _r(mm[1, 0], 6), _r(mm[0, 1], 6),
                _r(mm[1, 1], 6), _r(mm[3, 0], 3), _r(mm[3, 1], 3))
    except Exception:
        r0, r1, r3 = mm.get_row(0), mm.get_row(1), mm.get_row(3)
        return (_r(r0[0], 6), _r(r1[0], 6), _r(r0[1], 6),
                _r(r1[1], 6), _r(r3[0], 3), _r(r3[1], 3))


IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


def _entities_of(container, counters, max_entities=0):
    out = []
    for e in container:
        try:
            typ = e.dxftype()
            layer = str(getattr(e.dxf, "layer", "") or "")
            if typ == "TEXT":
                p = e.dxf.insert
                out.append({"type": "TEXT", "text": normalize(e.dxf.text), "x": _r(p.x), "y": _r(p.y),
                            "rot": _r(getattr(e.dxf, "rotation", 0.0) or 0.0, 2), "layer": layer})
            elif typ == "MTEXT":
                p = e.dxf.insert
                try:
                    tx = e.plain_text()
                except Exception:
                    tx = getattr(e.dxf, "text", "") or ""
                out.append({"type": "MTEXT", "text": normalize(tx), "x": _r(p.x), "y": _r(p.y),
                            "rot": _r(getattr(e.dxf, "rotation", 0.0) or 0.0, 2), "layer": layer})
            elif typ in ("INSERT", "MINSERT"):
                name = str(getattr(e.dxf, "name", "") or "")
                p = e.dxf.insert
                try:
                    m = _affine(e.matrix44())
                except Exception:
                    m = list(IDENT)
                atts = []
                try:
                    for a in getattr(e, "attribs", []) or []:
                        ap = a.dxf.insert
                        atts.append({"tag": str(getattr(a.dxf, "tag", "") or ""),
                                     "text": normalize(getattr(a.dxf, "text", "") or ""),
                                     "layer": str(getattr(a.dxf, "layer", "") or ""),
                                     "x": _r(ap.x), "y": _r(ap.y)})
                except Exception:
                    atts = []
                rec = {"type": "INSERT", "name": name, "x": _r(p.x), "y": _r(p.y),
                       "rot": _r(getattr(e.dxf, "rotation", 0.0) or 0.0, 3),
                       "sx": _r(getattr(e.dxf, "xscale", 1.0) or 1.0, 4),
                       "sy": _r(getattr(e.dxf, "yscale", 1.0) or 1.0, 4),
                       "layer": layer, "matrix": list(m)}
                if atts:
                    rec["attribs"] = atts
                out.append(rec)
            elif typ == "DIMENSION":
                p2, p3 = e.dxf.defpoint2, e.dxf.defpoint3
                rec = {"type": "DIMENSION", "p2": _pt(p2), "p3": _pt(p3), "layer": layer}
                try:
                    rec["measurement"] = _r(e.get_measurement(), 3)
                except Exception:
                    rec["measurement"] = None
                raw = str(getattr(e.dxf, "text", "") or "").strip()
                if raw and raw != "<>":
                    rec["text"] = normalize(raw)
                out.append(rec)
            elif typ == "LINE":
                s, t = e.dxf.start, e.dxf.end
                out.append({"type": "LINE", "x1": _r(s.x), "y1": _r(s.y),
                            "x2": _r(t.x), "y2": _r(t.y), "layer": layer})
            elif typ == "LWPOLYLINE":
                try:
                    pts = [[_r(p[0]), _r(p[1])] for p in e.get_points("xy")]
                except Exception:
                    continue
                out.append({"type": "LWPOLYLINE", "pts": pts,
                            "closed": bool(getattr(e, "closed", False) or getattr(e, "is_closed", False)),
                            "layer": layer})
            else:
                continue
            counters[typ] += 1
            if max_entities and len(out) >= max_entities:
                break
        except Exception:
            continue
    return out


def _load_doc(dxf_path: Path, note_holder: dict):
    import ezdxf
    try:
        return ezdxf.readfile(str(dxf_path))
    except Exception as exc:
        note_holder["read_warning"] = "readfile 失败，尝试 recover：%s" % exc
        from ezdxf import recover
        doc, auditor = recover.readfile(str(dxf_path))
        note_holder["recover_errors"] = int(getattr(auditor, "has_errors", 0) or 0)
        return doc


def build_model(path: Path):
    """解析单张图纸 → cad-model/v1 dict（不含落盘）。"""
    t0 = time.time()
    src = Path(path).expanduser().resolve()
    notes = []
    dxf_path = src
    tmp_dir = None
    if src.suffix.lower() == ".dwg":
        from read_cad import convert_dwg_to_dxf
        dxf, cnote = convert_dwg_to_dxf(src, prefer_oda=True)
        if not dxf or not Path(dxf).is_file():
            raise RuntimeError("DWG→DXF 转换失败：%s（%s）" % (src, cnote))
        dxf_path = Path(dxf)
        tmp_dir = dxf_path.parent if dxf_path.parent.name.startswith("cad-dwg-dxf-") else None
        notes.append("DWG→DXF：%s" % cnote)

    holder = {}
    try:
        doc = _load_doc(dxf_path, holder)
        if holder:
            notes.append(json.dumps(holder, ensure_ascii=False))

        counters = Counter()
        modelspace = _entities_of(doc.modelspace(), counters)

        # 块引用可达集合（含 *U 动态块），并集所有非匿名块定义
        def iter_blocks():
            for b in doc.blocks:
                nm = str(getattr(b, "name", "") or "").strip()
                if not nm or nm.lower().startswith(("*model_space", "*paper_space")):
                    continue
                yield nm, b

        block_objs = list(iter_blocks())
        referenced = set()
        pending = [r["name"] for r in modelspace if r.get("type") == "INSERT"]
        name_set = {nm for nm, _ in block_objs}
        while pending:
            nm = pending.pop()
            if nm in referenced or nm not in name_set:
                continue
            referenced.add(nm)
            b = dict(block_objs)[nm]
            try:
                for e in b:
                    if e.dxftype() in ("INSERT", "MINSERT"):
                        ch = str(getattr(e.dxf, "name", "") or "")
                        if ch and ch not in referenced:
                            pending.append(ch)
            except Exception:
                continue

        blocks = {}
        for nm, b in block_objs:
            if nm.startswith("*") and nm not in referenced:
                continue
            try:
                ents = _entities_of(b, counters)
            except Exception:
                ents = []
            if not ents and nm not in referenced:
                continue
            bp = None
            try:
                bdxf = getattr(getattr(b, "block", None), "dxf", None)
                if bdxf is not None and getattr(bdxf, "base_point", None) is not None:
                    bp = _pt(bdxf.base_point)
            except Exception:
                bp = None
            blocks[nm] = {"base_point": bp, "entities": ents}

        stats = {
            "blocks": len(blocks), "block_entities": sum(len(v["entities"]) for v in blocks.values()),
            "modelspace_entities": len(modelspace),
            "by_type": {k: int(v) for k, v in counters.items()},
            "inserts_with_attribs": sum(1 for r in modelspace if r.get("type") == "INSERT" and r.get("attribs")),
            "dimensions": int(counters.get("DIMENSION", 0)),
        }
        header = {}
        try:
            header["insunits"] = doc.header.get("$INSUNITS")
        except Exception:
            pass
        return {
            "schema": SCHEMA,
            "generator": "cad-file-reader %s cad_model %s" % (_cr_version(), VERSION),
            "source": str(src),
            "source_format": src.suffix.lower().lstrip("."),
            "dxf": str(src) if dxf_path == src else "transient(dwg→dxf)",
            "header": header,
            "stats": stats,
            "notes": notes,
            "modelspace": modelspace,
            "blocks": blocks,
            "elapsed_s": round(time.time() - t0, 1),
        }
    finally:
        if tmp_dir is not None:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _cr_version() -> str:
    try:
        man = json.loads((HERE.parent / "manifest.json").read_text(encoding="utf-8"))
        return str(man.get("version") or "?")
    except Exception:
        return "?"


def main():
    ap = argparse.ArgumentParser(description="cad-model/v1：单图结构化模型转储（文本/块引用+ATTRIB/标注/线/块定义）")
    ap.add_argument("path", help="DWG 或 DXF")
    ap.add_argument("--out", required=True, help="输出 JSON 路径")
    ap.add_argument("--indent", action="store_true", help="缩进输出（体积大，仅调试）")
    a = ap.parse_args()
    model = build_model(Path(a.path))
    out = Path(a.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(model, ensure_ascii=False, indent=1 if a.indent else None), encoding="utf-8")
    st = model["stats"]
    print(json.dumps({"status": "ok", "out": str(out), "blocks": st["blocks"],
                      "modelspace_entities": st["modelspace_entities"],
                      "inserts_with_attribs": st["inserts_with_attribs"],
                      "dimensions": st["dimensions"], "elapsed_s": model["elapsed_s"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
