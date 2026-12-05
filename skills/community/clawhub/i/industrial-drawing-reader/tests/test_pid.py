#!/usr/bin/env python3
"""industrial-drawing-reader 自测：合成样例 → 全流程 → Schema 校验 → 断言。"""
import json, os, subprocess, sys, tempfile

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def main():
    rt = os.path.expanduser("~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3")
    py = rt if os.path.isfile(rt) else sys.executable
    # 1) generate sample
    sample = os.path.join(SKILL, "examples", "sample_pid.dxf")
    if not os.path.isfile(sample):
        r = subprocess.run([sys.executable,
            os.path.join(SKILL,"scripts","make_sample_pid.py"), sample],
            capture_output=True, text=True)
        assert r.returncode == 0, "样例生成失败: %s" % r.stderr
    # 2) run pipeline
    out_dir = tempfile.mkdtemp(prefix="pid_test_")
    r = subprocess.run([py,
        os.path.join(SKILL,"scripts","pid_pipeline.py"), sample, "-o", out_dir],
        capture_output=True, text=True)
    assert r.returncode == 0, "pipeline 失败: %s\n%s" % (r.stdout, r.stderr)
    out_json = os.path.join(out_dir, "industrial-drawing-reader-v0.json")
    assert os.path.isfile(out_json), "输出不存在"
    result = json.load(open(out_json, encoding="utf-8"))

    # 3) schema validation
    r2 = subprocess.run([py,
        os.path.join(SKILL,"scripts","pid_validate.py"),
        os.path.join(SKILL,"schemas","pid-v0.schema.json"), out_json],
        capture_output=True, text=True)
    assert r2.returncode == 0, "Schema 校验失败:\n%s" % r2.stdout

    # 4) assertions
    s = result["summary"]
    types = {sym["type"] for sym in result["symbols"]}
    texts_set = {t["text"] for t in result["texts"]}
    errs = []
    if s["symbol_count"] < 4: errs.append("symbol_count=%d < 4" % s["symbol_count"])
    if "valve" not in types: errs.append("缺少 valve 符号")
    if "pump" not in types: errs.append("缺少 pump 符号")
    if "instrument" not in types: errs.append("缺少 instrument 符号")
    if "equipment" not in types: errs.append("缺少 equipment 符号")
    if "V-101" not in texts_set: errs.append("缺少文本 V-101")
    if "P-201" not in texts_set: errs.append("缺少文本 P-201")
    if s["connection_count"] < 1: errs.append("connection_count=%d < 1" % s["connection_count"])
    equipment = [sym for sym in result["symbols"] if sym["type"] == "equipment"]
    tank = next((sym for sym in equipment if sym.get("text") == "T-401"), None)
    if not tank or tank.get("subtype") in (None, "", "vessel"):
        errs.append("设备 T-401 subtype 未从 tag 推断")
    medium_hits = sum(1 for conn in result["connections"] if conn.get("medium"))
    if medium_hits < 1:
        errs.append("connection.medium 全部为 null")
    review_reasons = {r.get("reason") for r in result.get("review_required", [])}
    allowed_reasons = {"ambiguous_text_binding", "low_confidence_inference", "incomplete_geometry"}
    if not review_reasons <= allowed_reasons:
        errs.append("review reason 非标准英文: %s" % sorted(review_reasons - allowed_reasons))
    if any(not r.get("review_notes") for r in result.get("review_required", [])):
        errs.append("review_notes 缺失")
    if not result["metadata"].get("title_block",{}).get("drawing_no"):
        errs.append("缺少标题栏 drawing_no")
    if not isinstance(result["review_required"], list): errs.append("review_required 不是列表")


    # --- 阶段 6 元数据与导出 ---
    md = result.get("metadata", {})
    if not isinstance(md.get("tags"), list): errs.append("metadata.tags 不是列表")
    if not isinstance(md.get("tag_conflicts"), list): errs.append("metadata.tag_conflicts 不是列表")
    if not isinstance(md.get("pipe_segments"), list): errs.append("metadata.pipe_segments 不是列表")
    if not isinstance(md.get("bom"), list): errs.append("metadata.bom 不是列表")
    if not isinstance(md.get("title_block"), dict): errs.append("metadata.title_block 不是 dict")
    if not isinstance(result.get("summary",{}).get("tag_conflict_count"), int): errs.append("summary.tag_conflict_count 缺失")
    if not isinstance(result.get("summary",{}).get("pipe_segment_count"), int): errs.append("summary.pipe_segment_count 缺失")
    export_dir = tempfile.mkdtemp(prefix="pid_export_")
    rex = subprocess.run([py,
        os.path.join(SKILL,"scripts","export_graph.py"), out_json,
        "-o", export_dir, "--prefix", "pid-graph",
        "--format", "graphml", "--format", "sqlite"],
        capture_output=True, text=True)
    if rex.returncode != 0: errs.append("export_graph 失败: %s" % rex.stdout)
    gml = os.path.join(export_dir, "pid-graph.graphml")
    sql = os.path.join(export_dir, "pid-graph.sqlite")
    if not os.path.isfile(gml): errs.append("缺 GraphML 导出")
    if not os.path.isfile(sql): errs.append("缺 SQLite 导出")
    try:
        import xml.etree.ElementTree as ET
        ET.ElementTree().parse(gml)
    except Exception as e:
        errs.append("GraphML 不可读: %s" % e)
    try:
        import sqlite3
        con = sqlite3.connect(sql)
        tables = sorted(r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'"))
        con.close()
        if not {"nodes","edges","graph_meta"} <= set(tables): errs.append("SQLite 表缺失: %s" % tables)
    except Exception as e:
        errs.append("SQLite 不可读: %s" % e)
    if md.get("tag_conflicts"):
        for c in md["tag_conflicts"]:
            if not c.get("instances"): errs.append("tag_conflict 缺 instances")

    if errs:
        print("❌ 自测失败:")
        for e in errs: print("  " + e)
        sys.exit(1)
    else:
        print("✅ 自测通过: symbols=%d texts=%d connections=%d review=%d confirmed=%d inferred=%d equipment_subtype=%s medium_hits=%d" % (
            s["symbol_count"], s["text_count"], s["connection_count"],
            s["review_count"], s["confirmed_symbols"], s["inferred_symbols"],
            tank.get("subtype"), medium_hits))

if __name__ == "__main__":
    main()
