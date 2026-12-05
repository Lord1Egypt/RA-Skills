#!/usr/bin/env python3
"""industrial-drawing-reader P&ID MVP 主流程。"""
import argparse, hashlib, json, math, os, subprocess, sys, shutil, tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS_DIR = os.environ.get("CAD_SKILLS_DIR", os.path.dirname(SKILL_DIR))
CODEX_DIR = os.environ.get("CODEX_HOME", os.path.dirname(SKILLS_DIR))
SCRIPTS = os.path.join(SKILL_DIR, "scripts")
CAD_SKILL = os.environ.get("CAD_SKILL_DIR", os.path.join(SKILLS_DIR, "cad-file-reader"))
VENDOR = os.path.join(CAD_SKILL, "vendor")
OCR_BIN = os.environ.get("OCR_BIN", shutil.which("ocr_image") or os.path.join(CODEX_DIR, "bin", "ocr_image"))

def _py():
    rt = os.path.expanduser("~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3")
    return rt if os.path.isfile(rt) else "python3"


# 契约枚举里允许的 drawing_type 与实际实现的差别：
# schemas/pid-v0.schema.json 保留 "machining" 以兼容下游枚举校验，
# 但本技能没有机加工图规则，入口显式拒绝（退出码 6），不产出空结果。
IMPLEMENTED_DRAWING_TYPE = "P&ID"
UNSUPPORTED_DRAWING_TYPES = ("machining",)


def _normalize_drawing_type(value):
    return "".join(ch for ch in (value or "").lower() if ch.isalnum())


def _dep_error(message):
    """依赖缺失时给可读提示并退出，退出码 5（3=bus 未命中，4=契约来源不一致，6=不支持的类型）。"""
    sys.stderr.write("[industrial-drawing-reader] 依赖缺失: %s\n" % message)
    raise SystemExit(5)

def _run(cmd, cwd=None, env=None, timeout=120):
    e = dict(os.environ)
    e.setdefault("PYTHONPYCACHEPREFIX", "/tmp/cad-pycache")
    if env: e.update(env)
    return subprocess.run(cmd, cwd=cwd, env=e, timeout=timeout,
                          capture_output=True, text=True)

def detect_format(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".dwg",".dxf",".dwt"): return "CAD"
    if ext == ".pdf": return "PDF"
    if ext in (".png",".jpg",".jpeg",".bmp",".tif",".tiff",".webp"): return "IMAGE"
    return None

def _num(value):
    try:
        f = float(value)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError):
        return None


def _base_entities(src_fmt, source_path, dxf_path=None):
    return {
        "format": src_fmt, "path": source_path, "dxf_path": dxf_path,
        "layers": [], "block_definitions": {}, "inserts": [], "lines": [],
        "arcs": [], "circles": [], "polylines": [], "texts": [],
    }


def _flatten_rows(rows):
    """Flatten cad_scan per-file segment/layer row-sets without dropping rows."""
    if rows and all(isinstance(row, (list, tuple)) for row in rows):
        if any(isinstance(value, (list, tuple)) for row in rows for value in row):
            return [value for row in rows for value in row]
        if len(rows) == 1:
            return rows[0]
    return rows


def entities_from_cad_detail(detail, source_path, src_fmt):
    """Build industrial entities from cad_scan detail JSON.

    No DXF/DWG is reopened here; this consumer uses the one cad-file-reader scan.
    """
    if not isinstance(detail, dict):
        raise ValueError("cad_scan detail 必须是 JSON 对象")
    if not isinstance(detail.get("text_records"), list):
        raise ValueError("契约缺少 text_records，不能作为 cad-file-reader 详情消费")
    entities = _base_entities(src_fmt, source_path)
    for row in detail.get("layers") or []:
        if isinstance(row, dict):
            name = row.get("name") or row.get("layer")
        else:
            name = row
        if name:
            entities["layers"].append(str(name))

    for row in detail.get("text_records") or []:
        if not isinstance(row, dict):
            continue
        kind = str(row.get("kind") or row.get("etype") or "TEXT").upper()
        layer = row.get("layer")
        if kind == "INSERT":
            x, y = _num(row.get("x")) or 0.0, _num(row.get("y")) or 0.0
            sx = _num(row.get("xscale")) or 1.0
            sy = _num(row.get("yscale")) or 1.0
            entities["inserts"].append({
                "block": str(row.get("block_name") or row.get("text") or ""),
                "x": x, "y": y,
                "rotation": _num(row.get("rotation")) or 0.0,
                "xscale": sx, "yscale": sy, "layer": layer,
                "handle": row.get("handle"), "source": "cad-file-reader/detail",
            })
        else:
            text = row.get("text")
            if text in (None, ""):
                continue
            entities["texts"].append({
                "text": str(text), "x": _num(row.get("x")) or 0.0,
                "y": _num(row.get("y")) or 0.0,
                "height": _num(row.get("height")) or 200.0,
                "rotation": _num(row.get("rotation")) or 0.0,
                "layer": layer, "handle": row.get("handle"),
                "etype": "MTEXT" if kind == "MTEXT" else "TEXT",
                "source": "cad-file-reader/detail",
            })

    seg_sets = _flatten_rows(detail.get("geometry_segments") or [])
    layer_sets = _flatten_rows(detail.get("geometry_layers") or [])
    for i, seg in enumerate(seg_sets):
        if not isinstance(seg, (list, tuple)) or len(seg) < 4:
            continue
        coords = [_num(v) for v in seg[:4]]
        if any(v is None for v in coords) or coords[0] == coords[2] and coords[1] == coords[3]:
            continue
        layer = None
        if isinstance(layer_sets, list) and i < len(layer_sets):
            layer = layer_sets[i] if not isinstance(layer_sets[i], (dict, list, tuple)) else None
        entities["lines"].append({
            "x1": coords[0], "y1": coords[1], "x2": coords[2], "y2": coords[3],
            "layer": layer, "handle": None, "source": "cad-file-reader/detail",
        })

    for row in detail.get("geometry_entities") or []:
        if isinstance(row, (list, tuple)) and len(row) >= 3:
            cx, cy, radius = _num(row[0]), _num(row[1]), _num(row[2])
            layer = row[3] if len(row) >= 4 and not isinstance(row[3], (dict, list, tuple)) else None
        elif isinstance(row, dict):
            cx, cy, radius = _num(row.get("x", row.get("cx"))), _num(row.get("y", row.get("cy"))), _num(row.get("r", row.get("radius")))
            layer = row.get("layer")
        else:
            continue
        if cx is None or cy is None or radius is None:
            continue
        entities["circles"].append({
            "cx": cx, "cy": cy, "r": radius, "layer": layer, "handle": None,
            "source": "cad-file-reader/detail",
        })

    for entry in detail.get("block_geometry") or []:
        if not isinstance(entry, dict):
            continue
        for row in entry.get("segments") or []:
            if isinstance(row, dict):
                geom = row.get("geometry")
                layer = row.get("layer")
            elif isinstance(row, (list, tuple)) and len(row) >= 4:
                geom, layer = row[:4], None
            else:
                continue
            if not isinstance(geom, (list, tuple)) or len(geom) < 4:
                continue
            coords = [_num(v) for v in geom[:4]]
            if any(v is None for v in coords):
                continue
            entities["lines"].append({
                "x1": coords[0], "y1": coords[1], "x2": coords[2], "y2": coords[3],
                "layer": layer, "handle": row.get("handle") if isinstance(row, dict) else None,
                "source": "cad-file-reader/block_geometry",
            })
    return entities


def run_pipeline(input_path, out_dir, rules_path=None, schema_path=None, tolerance=None,
                       export_formats=None, export_dir=None, bus_entry_path=None,
                       cad_detail_path=None):
    os.makedirs(out_dir, exist_ok=True)
    rules_path = rules_path or os.path.join(SKILL_DIR, "rules", "pid_symbols.json")
    schema_path = schema_path or os.path.join(SKILL_DIR, "schemas", "pid-v0.schema.json")
    with open(rules_path, encoding="utf-8") as f:
        rules = json.load(f)
    detail = None
    if bus_entry_path or cad_detail_path:
        with open(bus_entry_path or cad_detail_path, encoding="utf-8") as f:
            payload = json.load(f)
        if bus_entry_path:
            if not isinstance(payload, dict) or payload.get("schema") != "cad-contract/v1":
                raise ValueError("--bus-entry 需要 schema=cad-contract/v1")
            detail = payload.get("contract")
            if not isinstance(detail, dict):
                raise ValueError("bus 契约缺少 contract 详情")
            entry_source = str((payload.get("source") or {}).get("file") or "")
            if entry_source and input_path and os.path.realpath(entry_source) != os.path.realpath(input_path):
                raise ValueError("bus 契约来源与输入路径不一致: %s / %s" % (entry_source, input_path))
        else:
            detail = payload
        if not isinstance(detail.get("text_records"), list):
            raise ValueError("契约缺少 text_records 详情，不能消费")
        source_path = input_path or ((payload.get("source") or {}).get("file") or
                                     ((detail.get("source_paths") or [None])[0]))
        if not source_path:
            raise ValueError("契约缺少 source.file/source_paths，无法判定图纸来源")
        input_path = str(source_path)
        fmt_kind = detect_format(input_path)
        if not fmt_kind:
            raise ValueError("契约来源不是工业图纸支持格式: %s" % input_path)
    else:
        fmt_kind = detect_format(input_path)
        if not fmt_kind:
            raise ValueError("不支持的文件格式: %s" % input_path)
    src_fmt = os.path.splitext(input_path)[1].upper().lstrip(".")
    bus_sha = None
    if bus_entry_path:
        bus_sha = str((payload.get("source") or {}).get("sha256") or "") or None
    if os.path.isfile(input_path):
        sha = hashlib.sha256(open(input_path, "rb").read()).hexdigest()[:16]
    else:
        if not bus_sha:
            raise ValueError("契约来源文件不存在且未提供 source.sha256: %s" % input_path)
        sha = bus_sha[:16]
    dxf_path = None
    base_texts = []
    base_layers = []
    block_refs = {}
    entities = {}

    if bus_entry_path or cad_detail_path:
        entities = entities_from_cad_detail(detail, input_path, src_fmt)
        detail_for_output = detail
        base_texts = []
        base_layers = []
        block_refs = {}
    elif fmt_kind == "CAD":
        # 前置依赖检查：cad-file-reader 是唯一识图底座，缺失时给可读提示而不是 FileNotFoundError
        cad_scan = os.path.join(CAD_SKILL, "scripts", "cad_scan.sh")
        if not os.path.isfile(cad_scan):
            _dep_error("未找到 cad-file-reader 的 cad_scan.sh（%s）。请把 cad-file-reader 与本技能\n"
                       "    装在同级目录，或设置环境变量 CAD_SKILL_DIR 指向 cad-file-reader 目录。" % cad_scan)
        if src_fmt in ("DWG", "DWT"):
            convert_dwg = os.path.join(CAD_SKILL, "scripts", "convert_dwg.sh")
            if not os.path.isfile(convert_dwg):
                _dep_error("DWG/DWT 需要 cad-file-reader 的 convert_dwg.sh（%s）。\n"
                           "    请检查 cad-file-reader 安装是否完整。" % convert_dwg)
        # Step 1: cad_scan.sh for text/layers/block_refs (low-memory)
        scan_out = os.path.join(out_dir, "base")
        os.makedirs(scan_out, exist_ok=True)
        scan_prefix = os.path.join(scan_out, "scan")
        detail_json = os.path.join(scan_out, "detail.json")
        scan_cmd = [os.path.join(CAD_SKILL, "scripts", "cad_scan.sh"), input_path,
                    "--with-geom", "--with-geom-layer", "--with-insert",
                    "--format", "json", "-o", scan_prefix,
                    "--detail-json", detail_json]
        r = _run(scan_cmd, timeout=180)
        detail = {}
        if os.path.isfile(detail_json):
            with open(detail_json, encoding="utf-8") as f:
                detail = json.load(f)
        detail_for_output = detail
        base_texts = detail.get("text_records", [])
        base_layers = detail.get("layers", [])
        block_refs = detail.get("meta",{}).get("block_refs",{})

        # Step 2: get DXF for enrichment
        if src_fmt == "DXF":
            dxf_path = input_path
        else:
            conv_out = os.path.join(out_dir, "converted.dxf")
            conv_cmd = [os.path.join(CAD_SKILL, "scripts", "convert_dwg.sh"), input_path,
                        "--out", conv_out]
            r2 = _run(conv_cmd, timeout=300)
            if os.path.isfile(conv_out):
                dxf_path = conv_out

        # Step 3: ezdxf enrichment
        if dxf_path:
            sys.path.insert(0, SCRIPTS)
            from pid_dxf_entities import extract
            entities = extract(dxf_path, VENDOR)
            # merge cad_scan texts into entities (dedupe later)
            for t in base_texts:
                exists = any(
                    abs((e.get("x",0)) - t.get("x",0)) < 1 and
                    abs((e.get("y",0)) - t.get("y",0)) < 1 and
                    e.get("text","") == t.get("text","")
                    for e in entities.get("texts",[]))
                if not exists:
                    entities["texts"].append({
                        "text": t.get("text",""), "x": t.get("x",0), "y": t.get("y",0),
                        "height": t.get("height",200) if "height" in t else 200,
                        "rotation": t.get("rotation",0),
                        "layer": t.get("layer"), "handle": None,
                        "etype": t.get("kind","TEXT"), "source": "cad_scan"
                    })
        else:
            # no DXF enrichment: build minimal entities from cad_scan only
            entities = {"format":src_fmt,"path":input_path,"dxf_path":None,
                        "layers":base_layers,"block_definitions":{},"inserts":[],
                        "lines":[],"arcs":[],"circles":[],"polylines":[],
                        "texts":[{"text":t.get("text",""),"x":t.get("x",0),"y":t.get("y",0),
                                  "height":200,"rotation":0,"layer":t.get("layer"),
                                  "handle":None,"etype":"TEXT","source":"cad_scan"}
                                 for t in base_texts]}
            for lay in base_layers:
                entities["layers"].append(lay if isinstance(lay,str) else lay.get("name",""))

    elif fmt_kind in ("PDF","IMAGE"):
        # Step 1: OCR via image-ocr
        if not os.path.isfile(OCR_BIN):
            _dep_error("PDF/扫描图需要本机 OCR（image-ocr），未找到可执行文件 %s。\n"
                       "    请先安装 image-ocr，或设置 OCR_BIN 指向 ocr_image 可执行文件；\n"
                       "    已有 cad-file-reader 契约时可直接用 --from-cad-detail 消费，不必走 OCR。"
                       % OCR_BIN)
        ocr_json = os.path.join(out_dir, "ocr.json")
        if os.path.isfile(OCR_BIN):
            ocr_cmd = [OCR_BIN, input_path, "--json", "--quiet", "--out", ocr_json]
            r = _run(ocr_cmd, timeout=300)
            ocr_texts = []
            if os.path.isfile(ocr_json):
                with open(ocr_json, encoding="utf-8") as f:
                    ocr_texts = json.load(f)
            for t in ocr_texts:
                t["source"] = "image_ocr"
                t["confidence"] = t.get("conf", 50) / 100.0
            entities = {"format":src_fmt,"path":input_path,"dxf_path":None,
                        "layers":[],"block_definitions":{},"inserts":[],
                        "lines":[],"arcs":[],"circles":[],"polylines":[],
                        "texts":ocr_texts}
        else:
            entities = {"format":src_fmt,"path":input_path,"dxf_path":None,
                        "layers":[],"block_definitions":{},"inserts":[],
                        "lines":[],"arcs":[],"circles":[],"polylines":[],"texts":[]}

    # Step 4: symbol detection
    sys.path.insert(0, SCRIPTS)
    from pid_symbols import detect_symbols
    symbols = detect_symbols(entities, rules)

    # Step 5: text building + tag binding
    from pid_text import build_texts, bind_tags, extract_metadata
    ocr_texts = entities.get("texts",[]) if fmt_kind in ("PDF","IMAGE") else None
    texts = build_texts(entities, rules, ocr_texts)
    texts = bind_tags(texts, symbols, rules)
    metadata = extract_metadata(texts, entities, rules)

    # Stage 6: 标题栏/位号/管道三段式元数据（pid_meta，不改主干 schema 既有字段）
    from pid_meta import extract_pid_meta
    pid_meta = extract_pid_meta(texts, entities, rules)
    title_block = pid_meta.pop("title_block", {})
    # 保留 extract_metadata 已识别的 revision/scale；pid_meta 扩充并可覆盖
    if not metadata.get("revision") and "revision" in title_block:
        metadata["revision"] = title_block["revision"]
    elif title_block.get("revision"):
        metadata["revision"] = title_block["revision"]
    if not metadata.get("scale") and "scale" in title_block:
        metadata["scale"] = title_block["scale"]
    elif title_block.get("scale"):
        metadata["scale"] = title_block["scale"]
    metadata["title_block"] = {**title_block, **metadata.get("title_block", {})}
    metadata.update(pid_meta)

    # Record whether symbol/connection detection has geometric evidence.
    # OCR-only PDF/image inputs are deliberately marked, so an empty result
    # cannot be mistaken for a confirmed "no symbols" finding.
    geometry_available = bool(
        entities.get("inserts") or entities.get("circles") or
        entities.get("lines") or entities.get("polylines")
    )
    metadata["extraction_mode"] = "cad_vector" if geometry_available else "ocr_text_only"
    metadata["geometry_available"] = geometry_available
    if not geometry_available:
        metadata["limitations"] = [
            "symbol and topology detection require vector geometry or image symbol detection"
        ]

    # Step 6: topology
    from pid_topology import build_topology, build_review
    connections = build_topology(entities, symbols, rules, texts)
    review = build_review(symbols, connections, texts)
    if not geometry_available:
        review.insert(0, {
            "item": "drawing",
            "reason": "incomplete_geometry",
            "review_notes": "仅 OCR 文本，未提取符号/管线几何",
            "confidence": 0.0,
        })

    # Step 7: confidence tiers
    for s in symbols:
        if s["confidence"] >= 0.90:
            s["confidence_tier"] = "confirmed_evidence"
        elif s["confidence"] >= 0.50:
            s["confidence_tier"] = "inferred_candidate"
        else:
            s["confidence_tier"] = "review_required"
            if "low_confidence_inference" not in s.get("review_reasons",[]):
                s["review_reasons"].append("low_confidence_inference")

    # Step 8: assemble output
    result = {
        "drawing_type": IMPLEMENTED_DRAWING_TYPE,
        "source": {
            "format": src_fmt,
            "path": input_path,
            "base_skill": "cad-file-reader",
            "dxf_path": dxf_path,
            "sha256": sha
        },
        "symbols": symbols,
        "texts": texts,
        "connections": connections,
        "metadata": metadata,
        "bus": {
            "mode": "lis-skill-bus" if bus_entry_path else ("cad-detail" if cad_detail_path else "direct"),
            "entry_path": os.path.abspath(bus_entry_path) if bus_entry_path else None,
            "detail_path": os.path.abspath(cad_detail_path) if cad_detail_path else None,
            "contract_schema": "cad-contract/v1" if bus_entry_path else None,
            "detail_geometry": {
                "text_records": len(detail_for_output.get("text_records") or []),
                "geometry_segments": sum(len(x) for x in _flatten_rows(detail_for_output.get("geometry_segments") or []) if isinstance(x, list)),
                "geometry_entities": len(detail_for_output.get("geometry_entities") or []),
                "block_geometry_entries": len(detail_for_output.get("block_geometry") or []),
            },
        } if "detail_for_output" in locals() else {"mode": "direct"},
        "review_required": review,
        "summary": {
            "symbol_count": len(symbols),
            "connection_count": len(connections),
            "review_count": len(review),
            "text_count": len(texts),
            "confirmed_symbols": sum(1 for s in symbols if s["confidence_tier"]=="confirmed_evidence"),
            "inferred_symbols": sum(1 for s in symbols if s["confidence_tier"]=="inferred_candidate"),
            "review_symbols": sum(1 for s in symbols if s["confidence_tier"]=="review_required"),
            "tag_conflict_count": len(metadata.get("tag_conflicts", [])),
            "pipe_segment_count": len(metadata.get("pipe_segments", []))
        }
    }
    # Stage 6: 可选 GraphML / SQLite 导出（不改主 JSON 结构）
    if export_formats:
        from export_graph import export
        export_out = export(result, export_formats, export_dir or out_dir,
                            base_name="pid-graph", write_json=False)
        result.setdefault("metadata", {})["export_files"] = export_out
        result["summary"]["export_format_count"] = len(export_out)

    # write output
    out_json = os.path.join(out_dir, "industrial-drawing-reader-v0.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return result

def main():
    ap = argparse.ArgumentParser(description="industrial-drawing-reader P&ID MVP")
    ap.add_argument("input", nargs="?", default=None, help="契约来源路径，或直接输入 DWG/DXF/PDF/图片")
    ap.add_argument("--bus-entry", default=None, help="lis-skill-bus cad-contract/v1 entry JSON")
    ap.add_argument("--from-cad-detail", dest="cad_detail", default=None, help="cad_scan --detail-json（调试）")
    ap.add_argument("-o","--out-dir", default=None)
    ap.add_argument("--rules", default=None)
    ap.add_argument("--schema", default=None)
    ap.add_argument("--tolerance", type=float, default=None)
    ap.add_argument("--export-graphml", action="store_true", help="额外导出 GraphML")
    ap.add_argument("--export-sqlite", action="store_true", help="额外导出 SQLite")
    ap.add_argument("--export-dir", default=None, help="导出目录（缺省用 out-dir）")
    ap.add_argument("--drawing-type", default=IMPLEMENTED_DRAWING_TYPE,
                    help="图纸类型，当前仅实现 P&ID；machining 是契约枚举占位，会显式拒绝（退出码 6）")
    a = ap.parse_args()
    dt_norm = _normalize_drawing_type(a.drawing_type)
    if dt_norm in UNSUPPORTED_DRAWING_TYPES:
        sys.stderr.write(
            "[industrial-drawing-reader] 不支持 drawing_type=%s：该值仅是 schemas/pid-v0.schema.json "
            "的契约枚举占位，本技能没有机加工图识别规则。\n"
            "[industrial-drawing-reader] 已显式拒绝，不产出空结果（空 symbols 会被误读成「确认无符号」）。退出码 6。\n"
            "[industrial-drawing-reader] 可用类型：%s。\n" % (a.drawing_type, IMPLEMENTED_DRAWING_TYPE))
        raise SystemExit(6)
    if dt_norm != _normalize_drawing_type(IMPLEMENTED_DRAWING_TYPE):
        ap.error("不支持的 --drawing-type: %s（当前仅实现 %s）" % (a.drawing_type, IMPLEMENTED_DRAWING_TYPE))
    if bool(a.bus_entry) + bool(a.cad_detail) > 1:
        ap.error("--bus-entry 与 --from-cad-detail 只能选一个")
    if (a.bus_entry or a.cad_detail) and not a.input:
        ap.error("仍需提供契约来源路径（用于格式判定与溯源）")
    if not (a.bus_entry or a.cad_detail or a.input):
        ap.error("必须提供图纸路径或契约来源路径")
    out_dir = a.out_dir or (os.path.join(os.path.dirname(a.input), "pid_output") if a.input else os.path.join(os.getcwd(), "pid_output"))
    export_formats = []
    if a.export_graphml: export_formats.append("graphml")
    if a.export_sqlite: export_formats.append("sqlite")
    result = run_pipeline(a.input, out_dir, a.rules, a.schema, a.tolerance,
                          export_formats=export_formats or None,
                          export_dir=a.export_dir, bus_entry_path=a.bus_entry,
                          cad_detail_path=a.cad_detail)
    s = result["summary"]
    print(json.dumps(s, ensure_ascii=False))
    print("输出: %s" % os.path.join(out_dir, "industrial-drawing-reader-v0.json"))

if __name__ == "__main__":
    main()
