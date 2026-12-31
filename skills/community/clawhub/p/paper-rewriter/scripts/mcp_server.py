# -*- coding: utf-8 -*-
"""mcp_server — MCP 互操作服务器（v5.53.0，stdio JSON-RPC 2.0，纯标准库）。

把 paper-rewriter 的四件核心能力暴露为 MCP tools，供任意 MCP 客户端
（agent/IDE/流水线）进程内调用；与本包 CLI（cli_manifest.json）同一引擎、
同一口径——互操作清单的双入口。

协议形态：换行分隔 JSON-RPC 2.0（stdio transport）。
  initialize / notifications/initialized / tools/list / tools/call / ping
零网络零依赖：仅 stdio；工具入参全部走文本内联（无文件系统读写面）。

用法：
  echo '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' | \\
      python scripts/mcp_server.py
  # 常驻由 MCP 客户端拉起（stdio 双向），退出=stdin EOF
"""
import json
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import hxt_core
import voice as _voice
import transform as _transform
import verify as _verify

PROTOCOL_VERSION = "2025-06-18"
SERVER_INFO = {"name": "paper-rewriter", "version": hxt_core.__version__}

# ── 工具实现（入参=文本内联；出参=结构化 JSON 串）──

def _tool_detect(text, lang=None, profile="academic"):
    hxt_core.clear_pattern_cache()
    r = hxt_core.scan(text, lang=lang, profile=profile, source_ext=".txt")
    cats = sorted(r["categories"].items(),
                  key=lambda kv: -kv[1]["count"] * kv[1]["weight"])
    return {
        "score": r["score"], "level": r["level"], "lang": r["lang"],
        "critical_hit": r.get("critical_hit", False),
        "categories": [{"id": k, "label": v["label"], "count": v["count"]}
                       for k, v in cats[:8]],
        "suggestions": r.get("suggestions", [])[:10],
        "notes": (r.get("stats") or {}).get("notes", [])[:5],
        "honest_note": "本地启发式风格诊断，非任何外部检测分数",
    }


def _tool_transform(text, deep=False, aggressive=False):
    fixes = _transform.load_fixes(None, aggressive)
    out, _applied = _transform.apply_auto_fixes(text, fixes)  # 返回 (text, applied)
    out, _q = _transform.normalize_quotes(out)  # 返回 (text, 引号改写数)
    out, _n = _transform.normalize_sentence_case(out)  # 返回 (text, 改写数)
    if deep:
        out, _ops, _cs = _transform.deep_polish_ex(out)  # 返回 (text, ops, changed_sents)
    hxt_core.clear_pattern_cache()
    r0 = hxt_core.scan(text, source_ext=".txt")
    r1 = hxt_core.scan(out, source_ext=".txt")
    return {"transformed": out,
            "score": "%d → %d" % (r0["score"], r1["score"]),
            "honest_note": "机械清理层产物；深度改写由 agent 按指南执行"}


def _tool_verify(original, revised):
    v = _verify.verify(original, revised)
    return {"ok": bool(v.get("ok")),
            "violations": v.get("violations", [])[:10],
            "warnings": v.get("warnings", [])[:10],
            "honest_note": "完整性守卫 FAIL 时修的是改稿不是守卫"}


def _tool_compare(original, revised):
    hxt_core.clear_pattern_cache()
    ro = hxt_core.scan(original, source_ext=".txt")
    rn = hxt_core.scan(revised, source_ext=".txt")
    vr = _verify.verify(original, revised)
    v = _voice.voice_retention(original, revised)
    return {"score": "%d → %d (%+d)" % (ro["score"], rn["score"],
                                        rn["score"] - ro["score"]),
            "integrity_ok": bool(vr.get("ok")),
            "voice_retention": {"grade": v.get("grade"), "note": v.get("note", "")},
            "honest_note": "分数降了声音也要还在——三指标判级见 stylecheck"}


def _tool_check_stats(text, tolerance=0.3):
    import check_stats as _cs
    out = {
        "percent_sums": _cs.check_percent_sums(text, tolerance=tolerance),
        "group_ns": _cs.check_group_ns(text),
        "p_style": _cs.check_p_style(text),
    }
    n = sum(len(v) if isinstance(v, list) else (1 if v else 0)
            for v in out.values())
    return {"issues": out, "total": n,
            "honest_note": "统计一致性核对；百分比的容差默认 0.3 个百分点"}


def _tool_check_terms(text, pack=None):
    import check_terms as _ct
    groups = [g for g in _ct._TERM_GROUPS
              if pack is None or g["pack"] == pack]  # 原始组（dict 变体结构）
    rs = _ct.find_group_inconsistencies(_ct.strip_header_block(text), groups)
    return {"inconsistencies": [{"pack": x.get("pack", ""),
                                 "variants": x.get("variants", {}),
                                 "suggestion": x.get("suggestion", "")}
                                for x in rs[:10]],
            "total": len(rs),
            "honest_note": "统一稿请走 CLI check_terms --unify（替换清单复核后采用）"}


def _tool_plan(text, top=15):
    import plan as _plan
    rows, _sections, _meta = _plan.build_queue(text, top=top)  # v7.1.0 解包 (rows, sections, meta)
    return {"queue": rows[:top], "total": len(rows),
            "honest_note": "句级深改计划；handoff 交接单走 CLI plan.py --handoff"}



# v7.1.0：MCP resources（只读包内文档，零网络/零写盘）
RESOURCES = [
    {"uri": "paper://calibration", "name": "calibration.md",
     "description": "密度阈值校准证据（可复现命令与实测分布）", "mimeType": "text/markdown"},
    {"uri": "paper://feature-status", "name": "feature_status.md",
     "description": "逐代际能力清单", "mimeType": "text/markdown"},
    {"uri": "paper://index", "name": "INDEX.md",
     "description": "任务→文档路由", "mimeType": "text/markdown"},
    {"uri": "paper://honest-boundaries", "name": "honest_boundaries.md",
     "description": "诚实边界（先读）", "mimeType": "text/markdown"},
]
_RES_MAP = {x["uri"]: x["name"] for x in RESOURCES}


def _read_resource(uri):
    name = _RES_MAP.get(uri)
    if not name:
        return None
    path = os.path.join(os.path.dirname(HERE), "references", name)
    if not os.path.exists(path):
        return None
    return open(path, encoding="utf-8").read()


_PAGE_SIZE = 20


def _paginate(out, cursor=None):
    """v7.1.0 长工具结果分页：按 cursor 偏移切 items，附 next_cursor；
    保持单次响应有界（agent 消费长报告不撑爆上下文）。"""
    for key in ("queue", "inconsistencies"):
        if isinstance(out.get(key), list) and len(out[key]) > _PAGE_SIZE:
            off = int(cursor or 0)
            total = len(out[key])  # 切片前原长（用切片后长度恒判不出截断）
            chunk = out[key][off:off + _PAGE_SIZE]
            out[key] = chunk
            out["page"] = {"offset": off, "size": _PAGE_SIZE, "total": total}
            out["truncated"] = off + _PAGE_SIZE < total
            if out["truncated"]:
                out["next_cursor"] = off + _PAGE_SIZE
            break
    return out

TOOLS = [
    {"name": "paper_detect",
     "description": "风格自查诊断：返回风格特征分/档位/命中类别/改写建议（本地启发式，非任何官方检测分数）",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string", "description": "待诊断文本（内联，≤2MB）"},
         "lang": {"type": "string", "enum": ["zh", "en", "auto"], "description": "缺省 auto"},
         "profile": {"type": "string", "enum": ["academic", "general"], "description": "缺省 academic"}},
         "required": ["text"]}},
    {"name": "paper_transform",
     "description": "确定性机械清洗：自动修复+引号/句首归一（deep=句式层深改），返回改写后全文与前后分",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"},
         "deep": {"type": "boolean", "description": "句式层深改（缺省 false）"},
         "aggressive": {"type": "boolean", "description": "激进档（缺省 false）"}},
         "required": ["text"]}},
    {"name": "paper_verify",
     "description": "完整性守卫：数字/DOI/PMID/术语/比较方向核对（改稿交付前必过）",
     "inputSchema": {"type": "object", "properties": {
         "original": {"type": "string"}, "revised": {"type": "string"}},
         "required": ["original", "revised"]}},
    {"name": "paper_compare",
     "description": "前后对比：分数变化+完整性判定+作者声音保持度三指标判级",
     "inputSchema": {"type": "object", "properties": {
         "original": {"type": "string"}, "revised": {"type": "string"}},
         "required": ["original", "revised"]}},
    {"name": "paper_check_stats",
     "description": "统计一致性：百分比求和/组间 n 与 P 风格核对（tolerance 可调）",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"},
         "tolerance": {"type": "number", "description": "百分点容差，缺省 0.3"}},
         "required": ["text"]}},
    {"name": "paper_check_terms",
     "description": "术语一致性：八域变体组组内不一致核对（pack 可选域过滤）",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"},
         "pack": {"type": "string", "description": "只查指定域（如 心血管）；缺省全量"}},
         "required": ["text"]}},
    {"name": "paper_plan",
     "description": "句级深改计划：P0 队列（top 可调）——深改执行由 agent 按指南进行",
     "inputSchema": {"type": "object", "properties": {
         "text": {"type": "string"},
         "top": {"type": "integer", "description": "队列长度，缺省 15"},
         "cursor": {"type": "integer", "description": "分页偏移（v7.1.0）"}},
         "required": ["text"]}},
]

_DISPATCH = {
    "paper_check_stats": lambda a: _tool_check_stats(
        a["text"], tolerance=float(a.get("tolerance", 0.3))),
    "paper_check_terms": lambda a: _tool_check_terms(a["text"], pack=a.get("pack")),
    "paper_plan": lambda a: _tool_plan(a["text"], top=int(a.get("top", 15))),
    "paper_detect": lambda a: _tool_detect(
        a["text"], lang=a.get("lang") or None, profile=a.get("profile", "academic")),
    "paper_transform": lambda a: _tool_transform(
        a["text"], deep=bool(a.get("deep")), aggressive=bool(a.get("aggressive"))),
    "paper_verify": lambda a: _tool_verify(a["original"], a["revised"]),
    "paper_compare": lambda a: _tool_compare(a["original"], a["revised"]),
}

MAX_TEXT = 2 * 1024 * 1024


def _handle(req):
    """单条 JSON-RPC 处理；通知返回 None。"""
    method = req.get("method", "")
    rid = req.get("id")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO}}
    if method.startswith("notifications/"):
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": rid, "result": {}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": TOOLS}}
    if method == "resources/list":
        return {"jsonrpc": "2.0", "id": rid, "result": {"resources": RESOURCES}}
    if method == "resources/read":
        uri = (req.get("params") or {}).get("uri", "")
        body = _read_resource(uri)
        if body is None:
            return {"jsonrpc": "2.0", "id": rid, "error": {
                "code": -32602, "message": "未知或不可读资源: %s" % uri}}
        return {"jsonrpc": "2.0", "id": rid, "result": {
            "contents": [{"uri": uri, "mimeType": "text/markdown", "text": body}]}}
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name", "")
        args = params.get("arguments") or {}
        if name not in _DISPATCH:
            return {"jsonrpc": "2.0", "id": rid, "error": {
                "code": -32602, "message": "未知工具: %s" % name}}
        for k in ("text", "original", "revised"):
            if isinstance(args.get(k), str) and len(args[k]) > MAX_TEXT:
                return {"jsonrpc": "2.0", "id": rid, "error": {
                    "code": -32602, "message": "%s 超上限（2MB）——请拆分后调用" % k}}
        try:
            out = _DISPATCH[name](args)
            if name in ("paper_plan", "paper_check_terms"):
                out = _paginate(out, args.get("cursor"))
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}}
        except hxt_core.CliError as e:
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(
                    {"error": str(e)}, ensure_ascii=False)}], "isError": True}}
        except ValueError as e:
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(
                    {"error": str(e)}, ensure_ascii=False)}], "isError": True}}
        except KeyError as e:
            # 缺参/参数名错 → isError 结果（协议健壮性：工具层异常不得崩服务器，
            # v6.1.0 —— MCP 规范工具调用错误以 isError 结果回传）
            return {"jsonrpc": "2.0", "id": rid, "result": {
                "content": [{"type": "text", "text": json.dumps(
                    {"error": "缺少参数 %s" % e}, ensure_ascii=False)}], "isError": True}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601,
            "message": "方法不存在: %s" % method}}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": None, "error": {
                "code": -32700, "message": "JSON 解析失败"}}) + "\n")
            sys.stdout.flush()
            continue
        resp = _handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
