#!/usr/bin/env python3
"""industrial-drawing-reader 可选图导出（GraphML / SQLite）。

不改主 JSON 输出：本脚本只读取 v0 JSON，并产出独立导出文件。
主字段 `metadata["export_files"]` 记录导出路径（由调用方写入 JSON 时可回溯）。

输出格式：
- GraphML：networkx 兼容的 `<graphml>` 文档，节点=symbols、边=connections。
- SQLite：三张表 graph_meta / nodes / edges，便于 SQL 检索。
"""
from __future__ import annotations
import argparse
import json
import os
import sqlite3
import xml.etree.ElementTree as ET

NS = "http://graphml.graphdrawing.org/xmlns"
ET.register_namespace("", NS)


def _node_attrs(sym):
    return {
        "type": sym.get("type"),
        "subtype": sym.get("subtype"),
        "text": sym.get("text"),
        "confidence": sym.get("confidence"),
        "bbox": json.dumps(sym.get("bbox"), ensure_ascii=False),
        "layer": ((sym.get("evidence") or {}).get("layer")),
    }


def _edge_attrs(conn):
    return {
        "line_type": conn.get("line_type"),
        "medium": conn.get("medium"),
        "confidence": conn.get("confidence"),
        "evidence": json.dumps(conn.get("evidence_points"), ensure_ascii=False),
    }


def write_graphml(result, path):
    root = ET.Element("{%s}graphml" % NS)
    g = ET.SubElement(root, "{%s}graph" % NS, {"id": "G0", "edgedefault": "undirected"})

    key_defs = [
        ("node", "d_type", "type", "string"),
        ("node", "d_subtype", "subtype", "string"),
        ("node", "d_text", "text", "string"),
        ("node", "d_confidence", "confidence", "double"),
        ("node", "d_bbox", "bbox", "string"),
        ("node", "d_node_layer", "layer", "string"),
        ("edge", "d_line_type", "line_type", "string"),
        ("edge", "d_medium", "medium", "string"),
        ("edge", "d_conf", "confidence", "double"),
        ("edge", "d_evidence", "evidence", "string"),
    ]
    for i, (scope, kid, name, typ) in enumerate(key_defs):
        attrs = {"id": kid, "for": scope, "attr.name": name, "attr.type": typ}
        ET.SubElement(root, "{%s}key" % NS, attrs)

    for sym in result.get("symbols", []):
        n = ET.SubElement(g, "{%s}node" % NS, {"id": sym.get("id")})
        for (kid, key, val) in (
                ("d_type", "type", sym.get("type")),
                ("d_subtype", "subtype", sym.get("subtype")),
                ("d_text", "text", sym.get("text")),
                ("d_confidence", "confidence", sym.get("confidence")),
                ("d_bbox", "bbox", json.dumps(sym.get("bbox"), ensure_ascii=False)),
                ("d_node_layer", "layer", (sym.get("evidence") or {}).get("layer"))):
            if val is not None:
                d = ET.SubElement(n, "{%s}data" % NS, {"key": kid})
                d.text = str(val)

    for conn in result.get("connections", []):
        e = ET.SubElement(g, "{%s}edge" % NS, {
            "id": conn.get("id"),
            "source": conn.get("from", "") or "",
            "target": conn.get("to", "") or "",
        })
        for (kid, key, val) in (
                ("d_line_type", "line_type", conn.get("line_type")),
                ("d_medium", "medium", conn.get("medium")),
                ("d_conf", "confidence", conn.get("confidence")),
                ("d_evidence", "evidence", json.dumps(conn.get("evidence_points"), ensure_ascii=False))):
            if val is not None:
                d = ET.SubElement(e, "{%s}data" % NS, {"key": kid})
                d.text = str(val)

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(path, encoding="utf-8", xml_declaration=True)
    return path


def write_sqlite(result, path):
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS graph_meta(key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS nodes("
                "id TEXT PRIMARY KEY, type TEXT, subtype TEXT, text TEXT,"
                "confidence REAL, bbox TEXT, layer TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS edges("
                "id TEXT PRIMARY KEY, source TEXT, target TEXT, line_type TEXT,"
                "medium TEXT, confidence REAL, evidence TEXT)")
    meta = {
        "source": json.dumps(result.get("source"), ensure_ascii=False),
        "drawing_type": result.get("drawing_type"),
        "summary": json.dumps(result.get("summary"), ensure_ascii=False),
    }
    cur.executemany("INSERT OR REPLACE INTO graph_meta(key,value) VALUES(?,?)",
                    [(k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
                     for k, v in meta.items()])
    rows = []
    for sym in result.get("symbols", []):
        rows.append((sym.get("id"), sym.get("type"), sym.get("subtype"), sym.get("text"),
                     sym.get("confidence"), json.dumps(sym.get("bbox"), ensure_ascii=False),
                     (sym.get("evidence") or {}).get("layer")))
    cur.executemany("INSERT OR REPLACE INTO nodes(id,type,subtype,text,confidence,bbox,layer) "
                    "VALUES(?,?,?,?,?,?,?)", rows)
    erows = []
    for c in result.get("connections", []):
        erows.append((c.get("id"), c.get("from"), c.get("to"), c.get("line_type"),
                      c.get("medium"), c.get("confidence"),
                      json.dumps(c.get("evidence_points"), ensure_ascii=False)))
    cur.executemany("INSERT OR REPLACE INTO edges(id,source,target,line_type,medium,confidence,evidence) "
                    "VALUES(?,?,?,?,?,?,?)", erows)
    conn.commit()
    conn.close()
    return path


def export(result, formats, out_dir, base_name="pid-graph", write_json=True, meta_ref=None):
    """执行导出，返回 {format: absolute_path}。write_json=False 时不写回 result。"""
    os.makedirs(out_dir, exist_ok=True)
    formats = formats or ["graphml", "sqlite"]
    paths = {}
    for fmt in formats:
        fmt = fmt.lower()
        if fmt == "graphml":
            path = os.path.join(out_dir, base_name + ".graphml")
            write_graphml(result, path)
            paths[fmt] = path
        elif fmt == "sqlite":
            path = os.path.join(out_dir, base_name + ".sqlite")
            write_sqlite(result, path)
            paths[fmt] = path
        else:
            raise ValueError("不支持的导出格式: %s" % fmt)
    return paths


def _read_result(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="v0 JSON 路径")
    ap.add_argument("-o", "--out-dir", default=".")
    ap.add_argument("--prefix", default="pid-graph")
    ap.add_argument("--format", action="append", choices=["graphml", "sqlite"],
                    default=None, help="可多次指定；缺省同时导出两种")
    ap.add_argument("--write-back", action="store_true",
                    help="把 metadata.export_files 写回输入 JSON")
    a = ap.parse_args(argv)
    result = _read_result(a.input)
    paths = export(result, a.format, a.out_dir, base_name=a.prefix)
    if a.write_back:
        result.setdefault("metadata", {})["export_files"] = list(paths.values())
        with open(a.input, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps(paths, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
