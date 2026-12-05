#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""feishu_export: export a Feishu docx (or wiki page) to Markdown via Open API.

Reads credentials from --env-file (KEY=VALUE lines) or environment:
  FEISHU_APP_ID / FEISHU_APP_SECRET  (the doc must be visible to this app)

Usage:
  feishu_export.py raw   <doc-or-wiki-token> [-o out.txt]   # plain text preview
  feishu_export.py markdown <doc-or-wiki-token> [-o out.md] # full blocks -> Markdown
  feishu_export.py title  <doc-or-wiki-token>

Tokens look like: docx document id, or a wiki node token (auto-resolved via
/open-apis/wiki/v2/spaces/get_node when the direct doc call returns not-exist).
Exit codes: 0 ok, 1 API/permission error, 2 usage error.
"""
import argparse
import json
import re
import os
import sys
import urllib.error
import urllib.request

BASE = "https://open.feishu.cn/open-apis"


def load_env(path):
    env = {}
    if path:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                if k.startswith("export "):
                    k = k[len("export "):].strip()
                env[k] = v.strip().strip('"').strip("'")
    return env


class Api:
    def __init__(self, app_id, secret):
        self.token = None
        self.app_id, self.secret = app_id, secret

    @staticmethod
    def _read(r):
        return json.load(r)

    def _post(self, path, payload):
        req = urllib.request.Request(
            BASE + path, data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                return json.load(e)
            except Exception:
                sys.stderr.write("HTTP %s on %s\n" % (e.code, path))
                sys.exit(1)

    def _get(self, path, token):
        req = urllib.request.Request(
            BASE + path, headers={"Authorization": "Bearer " + token})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                return json.load(e)
            except Exception:
                sys.stderr.write("HTTP %s on %s\n" % (e.code, path))
                sys.exit(1)

    def auth(self):
        d = self._post("/auth/v3/tenant_access_token/internal",
                       {"app_id": self.app_id, "app_secret": self.secret})
        if d.get("code") != 0:
            sys.stderr.write("auth failed: %s\n" % d)
            sys.exit(1)
        self.token = d["tenant_access_token"]

    def get(self, path):
        return self._get(path, self.token)


def normalize_token(raw):
    """Accept a bare token or a full feishu URL (…/docx/TOKEN or …/wiki/TOKEN)."""
    m = re.search(r"feishu\.cn/(?:wiki|docx)/([A-Za-z0-9]+)", raw)
    return m.group(1) if m else raw.strip()


def resolve_doc(api, token):
    """Return (doc_id, title). Tries docx first, falls back to wiki node."""
    d = api.get("/docx/v1/documents/%s" % token)
    if d.get("code") == 0:
        title = (d.get("data", {}).get("document") or {}).get("title", "")
        return token, title
    w = api.get("/wiki/v2/spaces/get_node?token=%s" % token)
    if w.get("code") != 0:
        sys.stderr.write("resolve failed: docx=%s wiki=%s\n" % (d.get("msg"), w.get("msg")))
        sys.exit(1)
    node = w["data"]["node"]
    if node.get("obj_type") != "docx":
        sys.stderr.write("wiki node obj_type=%s not supported here\n" % node.get("obj_type"))
        sys.exit(1)
    return node["obj_token"], node.get("title", "")


INLINE_CODES = {"inline_code", "bold", "italic", "strike", "underline"}


TEXT_KEYS = ["text", "heading1", "heading2", "heading3", "heading4", "heading5",
             "heading6", "heading7", "heading8", "heading9",
             "bullet", "ordered", "code", "quote", "todo"]


def render_text(block):
    """Best-effort inline render of a text-ish block."""
    t = None
    for key in TEXT_KEYS:
        v = block.get(key)
        if isinstance(v, dict) and v.get("elements"):
            t = v
            break
    if t is None:
        t = block.get("text") or {}
    out = []
    for el in t.get("elements", []):
        run = el.get("text_run")
        if not run:
            continue
        s = run.get("content", "")
        style = run.get("text_element_style") or {}
        if style.get("inline_code"):
            s = "`%s`" % s
        elif style.get("bold"):
            s = "**%s**" % s if s.strip() else s
        elif style.get("italic"):
            s = "*%s*" % s if s.strip() else s
        if style.get("link") and s.strip():
            s = "[%s](%s)" % (s, style["link"].get("url", ""))
        out.append(s)
    return "".join(out)


def children_of(block):
    for key in ("children",):
        ids = block.get(key)
        if ids:
            return ids
    return []


def text_children_blocks(index, block):
    """Collect text blocks nested directly under a cell/callout block."""
    parts = []
    for cid in children_of(block):
        child = index.get(cid)
        if child:
            parts.append(render_text(child))
    return " ".join(p for p in parts if p)


LANG_MAP = {1: "Plain", 2: "ABAP", 5: "Bash", 8: "C", 9: "C++", 13: "CSS",
            15: "Dart", 19: "Go", 20: "GraphQL", 21: "Java", 22: "JavaScript",
            25: "JSON", 28: "JSON", 29: "Kotlin", 33: "Lua", 35: "Makefile",
            39: "Objective-C", 45: "PHP", 46: "Perl", 48: "PowerShell",
            50: "Proto", 51: "Python", 52: "R", 54: "Ruby", 55: "Rust",
            58: "Scala", 60: "Shell", 61: "SQL", 66: "Swift", 68: "TypeScript",
            72: "XML", 75: "YAML"}


def to_markdown(index, order, root_ids):
    """Walk the block tree producing Markdown lines."""
    lines = []
    list_counters = {}

    visited = set()

    def visit(bid, depth):
        if bid in visited:
            return
        visited.add(bid)
        b = index.get(bid)
        if not b:
            return
        bt = b.get("block_type")
        text = render_text(b)
        if not text and children_of(b) and bt not in (1, 31):
            text = text_children_blocks(index, b)
        if bt == 1:  # page container
            for cid in children_of(b):
                visit(cid, depth)
            return
        if 3 <= bt <= 11:
            lines.append("")
            lines.append("#" * (bt - 2) + " " + text)
            return
        if bt == 12:
            lines.append("  " * depth + "- " + text)
        elif bt == 13:
            n = list_counters.get("ol", 0) + 1
            list_counters["ol"] = n
            lines.append("  " * depth + "%d. " % n + text)
        elif bt == 14:
            lang = LANG_MAP.get((b.get("code") or {}).get("style", {}).get("language"), "")
            body = render_text(b)
            lines.append("")
            lines.append("```%s" % lang.lower())
            lines.append(body)
            lines.append("```")
            return
        elif bt in (15, 19):
            lines.append("> " + text)
            return
        elif bt == 17:
            lines.append("  " * depth + "- [ ] " + text)
        elif bt == 22 or bt == 33:
            tok = (b.get("image") or {}).get("token", "")
            lines.append("")
            lines.append("![image](feishu-image:%s)" % tok)
        elif bt == 31:
            table = b.get("table") or {}
            cells = table.get("cells", [])
            cols = table.get("property", {}).get("column_size", 0)
            if cols and cells:
                rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
                rendered = []
                for ri, row in enumerate(rows):
                    vals = [text_children_blocks(index, index.get(cid, {})) or " "
                            for cid in row]
                    rendered.append("| " + " | ".join(vals) + " |")
                    if ri == 0:
                        rendered.append("|" + "|".join([" --- "] * cols) + "|")
                lines.append("")
                lines.extend(rendered)
                lines.append("")
                return
        else:
            if text.strip():
                lines.append(text)
        list_counters["ol"] = 0
        for cid in children_of(b):
            visit(cid, depth + (1 if bt in (12, 13, 17) else 0))

    for rid in root_ids:
        visit(rid, 0)
    out = []
    blank = 0
    for l in lines:
        blank = blank + 1 if not l.strip() else 0
        if blank > 1:
            continue
        out.append(l)
    return "\n".join(out).strip() + "\n"


def fetch_blocks(api, doc_id):
    index, root_ids = {}, []
    token = None
    while True:
        path = "/docx/v1/documents/%s/blocks?page_size=500" % doc_id
        if token:
            path += "&page_token=" + token
        d = api.get(path)
        if d.get("code") != 0:
            sys.stderr.write("blocks failed: %s\n" % d.get("msg"))
            sys.exit(1)
        data = d["data"]
        for b in data["items"]:
            index[b["block_id"]] = b
        for b in data["items"]:
            if b.get("block_type") == 1:
                root_ids = children_of(b)
        token = data.get("page_token")
        if not data.get("has_more") or not token:
            break
    return index, root_ids


def main():
    ap = argparse.ArgumentParser(description="export Feishu docx to text/markdown")
    ap.add_argument("mode", choices=["raw", "markdown", "title"])
    ap.add_argument("token")
    ap.add_argument("-o", "--out")
    ap.add_argument("--env-file", default=os.environ.get("FEISHU_ENV_FILE"))
    a = ap.parse_args()

    env = load_env(a.env_file)
    app_id = env.get("FEISHU_APP_ID") or os.environ.get("FEISHU_APP_ID")
    secret = env.get("FEISHU_APP_SECRET") or os.environ.get("FEISHU_APP_SECRET")
    if not app_id or not secret:
        sys.stderr.write("missing FEISHU_APP_ID/FEISHU_APP_SECRET (env or --env-file)\n")
        sys.exit(2)

    api = Api(app_id, secret)
    api.auth()
    doc_id, title = resolve_doc(api, normalize_token(a.token))

    if a.mode == "title":
        out = title + "\n"
    elif a.mode == "raw":
        d = api.get("/docx/v1/documents/%s/raw_content" % doc_id)
        if d.get("code") != 0:
            sys.stderr.write("raw_content failed: %s\n" % d.get("msg"))
            sys.exit(1)
        out = d["data"]["content"]
    else:
        index, roots = fetch_blocks(api, doc_id)
        body = to_markdown(index, None, roots)
        out = "# %s\n\n%s" % (title, body) if title else body

    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(out)
        print("written: %s (%d chars)" % (a.out, len(out)))
    else:
        sys.stdout.write(out)
    sys.exit(0)


if __name__ == "__main__":
    main()
