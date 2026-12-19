#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mcp_server.py — aesthete-agent MCP stdio server(pure stdlib).

协议:MCP 2025-11-25,JSON-RPC 2.0 over stdio(newline-delimited)。
暴露能力:
  tools: audit_page / lint_html / tokens / tokencheck / platform_tiers
  resources: aesthetic://rubric / aesthetic://platform-2026 / aesthetic://tokens-2026
设计:工具全部 shell 到同一引擎(palette_forge/lint_page),不复制色彩数学;零联网。
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PF = os.path.join(HERE, "palette_forge.py")
LP = os.path.join(HERE, "lint_page.py")
OS = os.path.join(HERE, "aesthetic_os.py")
PROTO = "2025-11-25"


def _version():
    try:
        for line in open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8"):
            if line.startswith("version:"):
                return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return "0.0.0"


VERSION = _version()


def _run(cmd, timeout=90):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "engine timeout"
    text = (r.stdout or "") + (("\n" + r.stderr) if r.stderr else "")
    return r.returncode == 0, text.strip()


def tool_audit_page(args):
    path = args.get("path", "")
    if not os.path.exists(path):
        return False, "file not found: %s" % path
    cmd = [sys.executable, PF, "audit", path]
    if args.get("palette"):
        cmd += ["--palette", args["palette"]]
    return _run(cmd)


def tool_lint_html(args):
    html = args.get("html", "")
    if not html:
        return False, "html is empty"
    fd, p = tempfile.mkstemp(suffix=".html")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(html)
    try:
        cmd = [sys.executable, LP, p]
        if args.get("palette"):
            cmd += ["--palette", args["palette"]]
        if args.get("floor"):
            cmd += ["--floor", str(args["floor"])]
        return _run(cmd)
    finally:
        try:
            os.unlink(p)
        except OSError:
            pass


def tool_tokens(args):
    pal = args.get("palette", "")
    if not pal:
        return False, "palette is required (comma-separated hex)"
    out = os.path.join(tempfile.mkdtemp(prefix="aesthete_mcp_"), "tokens")
    ok, text = _run([sys.executable, PF, "tokens", "--palette", pal,
                     "--name", args.get("name", "palette"), "--out", out])
    if not ok:
        return ok, text
    try:
        css = open(out + ".css", encoding="utf-8").read()
        dtcg = open(out + ".dtcg.json", encoding="utf-8").read()
    except OSError as e:
        return False, "tokens output missing: %s" % e
    return True, json.dumps({"summary": text, "css": css, "dtcg": json.loads(dtcg)},
                            ensure_ascii=False)


def tool_tokencheck(args):
    p = args.get("file", "")
    if not os.path.exists(p):
        return False, "file not found: %s" % p
    return _run([sys.executable, PF, "tokencheck", p])


TIERS = {
    "anchor-positioning": {"status": "limited", "note": "Firefox blocked 2026-11; @supports + fallback"},
    "typed-attr": {"status": "limited", "note": "Safari blocked 2026-09; content only"},
    "calc-size": {"status": "unsupported", "note": "Firefox/Safari; use explicit values or grid 0fr→1fr"},
    "grid-lanes": {"status": "newly", "note": "masonry renamed; fit-tolerance"},
    "scroll-driven": {"status": "interop-focus", "note": "requires @supports + reduced-motion"},
    "text-autospace": {"status": "newly-2025-11", "note": "enhancement; text-spacing-trim progressive"},
    "hanging-punctuation": {"status": "newly-2026-05", "note": "enhancement only"},
    "align-content-block": {"status": "widely-2026-10-16", "note": "safe default for block centering"},
    "light-dark": {"status": "newly-2026-04", "note": "requires color-scheme"},
    "contrast-color": {"status": "tbd", "note": "enhancement only; WCAG 2.2 remains hard"},
    "base-select": {"status": "safari-27", "note": "keep native select fallback"},
}


def tool_platform_tiers(args):
    return True, json.dumps(TIERS, ensure_ascii=False, indent=1)


def tool_aesthetic_verdict(args):
    path = args.get("path", "")
    if not os.path.exists(path):
        return False, "file not found: %s" % path
    cmd = [sys.executable, OS, path, "--json"]
    if args.get("palette"):
        cmd += ["--palette", args["palette"]]
    return _run(cmd)


TOOL_FN = {
    "audit_page": tool_audit_page,
    "lint_html": tool_lint_html,
    "tokens": tool_tokens,
    "tokencheck": tool_tokencheck,
    "platform_tiers": tool_platform_tiers,
    "aesthetic_verdict": tool_aesthetic_verdict,
}

TOOLS = [
    {"name": "audit_page",
     "description": "Audit an HTML file with the full mechanical gate chain (palette drift, gradients, contrast, a11y, platform, motion, layout, performance).",
     "inputSchema": {"type": "object", "properties": {
         "path": {"type": "string", "description": "HTML file path"},
         "palette": {"type": "string", "description": "declared palette, comma-separated hex"}},
         "required": ["path"]}},
    {"name": "lint_html",
     "description": "Lint an HTML string without touching disk (temp file), returning the gate report.",
     "inputSchema": {"type": "object", "properties": {
         "html": {"type": "string"}, "palette": {"type": "string"},
         "floor": {"type": "number", "description": "minimum font size px"}},
         "required": ["html"]}},
    {"name": "tokens",
     "description": "Generate semantic tokens (CSS + DTCG 2025.10 JSON) from a palette.",
     "inputSchema": {"type": "object", "properties": {
         "palette": {"type": "string"}, "name": {"type": "string"}},
         "required": ["palette"]}},
    {"name": "tokencheck",
     "description": "Validate a DTCG 2025.10 token file (structure/type/aliases/cycles).",
     "inputSchema": {"type": "object", "properties": {
         "file": {"type": "string"}}, "required": ["file"]}},
    {"name": "platform_tiers",
     "description": "Return the 2026 Baseline tiers used by the platform gate.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "aesthetic_verdict",
     "description": "One-shot verdict (Aesthetic OS): full gate chain -> weighted 0-100 score, dimension breakdown, PASS/WARN/FAIL and a fix plan.",
     "inputSchema": {"type": "object", "properties": {
         "path": {"type": "string"}, "palette": {"type": "string"}},
         "required": ["path"]}},
]

RUBRIC = """Aesthete golden defaults (defaults are the product):
- Type scale: fluid clamp, rem endpoints, max <= 2.5x min (WCAG 1.4.4).
- Line height: display 1.15 / heading 1.3 / body 1.7 (CJK band) / caption 1.5.
- CJK-Latin: text-autospace + progressive text-spacing-trim; <= 1/4 em, never hand-typed.
- Tracking: display -0.011em; zero body tracking.
- Color scale: Radix 12 roles; text steps APCA Lc >= 60/90 (high: 75/90+).
- Tokens: all CSS vars; color-mix(in oklab) alpha; OKLCH companions; DTCG 2025.10 export.
- Motion: 150/300/600ms; entry stagger 60-120ms; reduced-motion exit mandatory.
- A11y: WCAG 2.2 AA hard; APCA advisory only.
"""

RESOURCES = [
    {"uri": "aesthetic://rubric", "name": "Golden defaults rubric", "mimeType": "text/markdown"},
    {"uri": "aesthetic://platform-2026", "name": "Baseline 2026 tiers", "mimeType": "text/markdown"},
    {"uri": "aesthetic://tokens-2026", "name": "DTCG 2025.10 token contract", "mimeType": "text/markdown"},
]


def _resource_text(uri):
    if uri == "aesthetic://rubric":
        return RUBRIC
    fn = {"aesthetic://platform-2026": "platform-2026.md",
          "aesthetic://tokens-2026": "tokens-2026.md"}.get(uri)
    if not fn:
        return None
    p = os.path.join(ROOT, "references", fn)
    try:
        return open(p, encoding="utf-8").read()
    except OSError:
        return None


class RpcError(Exception):
    def __init__(self, code, msg):
        self.code, self.msg = code, msg
        super().__init__(msg)


def handle(req):
    method = req.get("method", "")
    if method == "initialize":
        return {"protocolVersion": PROTO,
                "capabilities": {"tools": {"listChanged": False}, "resources": {}},
                "serverInfo": {"name": "aesthete-agent", "version": VERSION}}
    if method == "ping":
        return {}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        fn = TOOL_FN.get(name)
        if not fn:
            raise RpcError(-32602, "unknown tool: %s" % name)
        ok, text = fn(params.get("arguments") or {})
        return {"content": [{"type": "text", "text": text}], "isError": not ok}
    if method == "resources/list":
        return {"resources": RESOURCES}
    if method == "resources/read":
        uri = (req.get("params") or {}).get("uri", "")
        text = _resource_text(uri)
        if text is None:
            raise RpcError(-32602, "unknown resource: %s" % uri)
        return {"contents": [{"uri": uri, "mimeType": "text/markdown", "text": text}]}
    raise RpcError(-32601, "method not found: %s" % method)


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        rid = req.get("id")
        try:
            result = handle(req)
            if rid is None or result is None:
                continue
            out = {"jsonrpc": "2.0", "id": rid, "result": result}
        except RpcError as e:
            if rid is None:
                continue
            out = {"jsonrpc": "2.0", "id": rid,
                   "error": {"code": e.code, "message": e.msg}}
        print(json.dumps(out, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
