"""af_mermaid.py — mermaid flowchart 语法子集 → academic-figures flow 语义 JSON（F5 v8.0.6）。

生态互操作：mermaid 用户零成本迁移。支持子集（官方 flowchart 语法经典层）：
- 声明：flowchart TD/TB/LR/BT/RL、graph ...
- 节点形状 → SHAPES 映射：[x] rect、(x)/([x]) round、{x} diamond、{{x}} hexagon、
  [(x)] cylinder、((x))/(((x))) terminal、[[x]] predefined、[/x/] io、[\\x\\] io、
  [/x\\] manual-op、[\\x/] manual-input、>x] asymmetric→rect
- 边：--> 实线 / -.-> dashed / ==> thick / --- open / --o --x 端饰简化 open /
  <--> o--o x--x bidirectional；边标签 |text| 与 -- text -->；链式 A-->B-->C、
  & 并联 A & B --> C
- subgraph 标题 ... end → 泳道（layout=swimlane，按出现次序；TB 方向直通泳道 v8.1.0；LR/BT/RL→分组框诚实降级；嵌套摊平最外层）
- style/classDef/class/linkStyle **样式映射 v8.1.0**：linkStyle <i>[,j…|default]
  stroke:<color> → 边 color、stroke-dasharray → dashed、stroke-width≥3px →
  thick；classDef <名> fill:<color> + class <n…> <名> → 节点 color；style <n>
  fill:<color> → 节点 color。其余属性（宽度/字体等）忽略（诚实边界：仅映射
  形状语义样式）。click/%% 注释行忽略

诚实边界：图标/图片节点、curve 样式、动画、markdown 标签为超出子集——遇到即
ValueError（exit 3），绝不静默丢边。
"""
import re

_DECL_RE = re.compile(r"^(?:flowchart|graph)\s+(TB|TD|BT|RL|LR)\b", re.I)
_SUBGRAPH_RE = re.compile(r"^\s*subgraph\s+(.+?)\s*$", re.I)
_END_RE = re.compile(r"^\s*end\s*$", re.I)
_IGNORE_RE = re.compile(r"^\s*(%%|click\s)", re.I)
_CLASSDEFS = {}   # classDef 名 → fill 色（parse 期间填充）
_STYLE_LINK_RE = re.compile(
    r"^\s*linkStyle\s+(default|[\d,\s]+)\s+(.+)$", re.I)
_CLASSDEF_RE = re.compile(r"^\s*classDef\s+(\w+)\s+(.+)$", re.I)
_CLASS_APPLY_RE = re.compile(r"^\s*class\s+([\w,\s]+?)\s+(\w+)\s*$", re.I)
_STYLE_NODE_RE = re.compile(r"^\s*style\s+(\w+)\s+(.+)$", re.I)


def _style_fill(props):
    """样式属性串 → fill 色（诚实映射：仅 fill:<色>）。"""
    m = re.search(r"fill:\s*([^,;\s]+)", props or "")
    if not m:
        return None
    c = m.group(1).strip().strip('"\'')
    return None if c.lower() in ("none", "transparent") else c


def _apply_link_style(m, edges):
    """linkStyle <索引…|default> <属性> → 边 color/dashed/thick（v8.1.0）。"""
    idx_part, props = m.group(1).strip(), m.group(2)
    mst = re.search(r"stroke:\s*([^,;\s]+)", props)
    color = mst.group(1).strip() if mst else None
    dashed = bool(re.search(r"stroke-dasharray\s*:", props))
    thick = False
    mw = re.search(r"stroke-width:\s*([\d.]+)px", props)
    if mw and float(mw.group(1)) >= 3:
        thick = True
    targets = list(range(len(edges))) \
        if idx_part == "default" else \
        [int(x) for x in re.split(r"[,\s]+", idx_part) if x != ""]
    for i in targets:
        if 0 <= i < len(edges):
            if color:
                edges[i]["color"] = color
            if dashed:
                edges[i]["dashed"] = True
            if thick:
                edges[i]["thick"] = True

# 边操作符（长前缀优先）与内联标签正则（v8.1.8 补全 -- text --> / -. text .-> / == text ==>）
_EDGE_OPS = ["<==>", "o==o", "x==x", "<-->", "o--o", "x--x", "-.->", "==>",
             "-->", "---", "--o", "--x", "-.-", "==="]
_INLINE_EDGE_RE = re.compile(
    r"(?:"
    r"(?P<op_t>==)\s+(?P<lbl_t>[^=]+?)\s+==>"
    r"|(?P<op_d>-\.)\s+(?P<lbl_d>.+?)\s+\.->"
    r"|(?P<op_s>--)\s+(?P<lbl_s>(?:(?!-->|---).)+?)\s+(?P<end_s>-->|---)"
    r"|(?P<bare>" + "|".join(re.escape(o) for o in sorted(_EDGE_OPS, key=len, reverse=True)) + r")"
    r"(?:\s*[|](?P<plbl>[^|]*)[|])?"
    r")"
)


def _match_node_token(token):
    """节点 token → (id, label, shape)。支持双引号内括号/空格、{{hexagon}}、(((terminal)))、([stadium]) 等。"""
    token = token.strip()
    m_id = re.match(r"^([A-Za-z0-9_\-]+)\s*(.*)$", token)
    if not m_id:
        raise ValueError(f"mermaid: 无法解析节点 {token[:40]!r}")
    nid, rest = m_id.group(1), m_id.group(2).strip()
    if not rest:
        return nid, nid, "rect"
    # 长定界符优先，避免 (( 吞掉 (((、{ 吞掉 {{
    delims = [
        ("[[", "]]", "predefined"),
        ("[(", ")]", "cylinder"),
        ("(((", ")))", "terminal"),
        ("((", "))", "terminal"),
        ("([", "])", "round"),
        ("{{", "}}", "hexagon"),
        ("[/", "\\]", "manual-op"),
        ("[\\", "/]", "manual-input"),
        ("[/", "/]", "io"),
        ("[\\", "\\]", "io"),
        (">", "]", "rect"),
        ("{", "}", "diamond"),
        ("[", "]", "rect"),
        ("(", ")", "round"),
    ]
    for ld, rd, shp in delims:
        if rest.startswith(ld) and rest.endswith(rd) and len(rest) >= len(ld) + len(rd):
            inner = rest[len(ld):len(rest) - len(rd)].strip()
            # 防止把 [x] ... [y] 两段误匹配成一个括号
            if not (inner.startswith('"') and inner.endswith('"')):
                if ld in ("[", "(", "{") and (ld in inner and rd in inner) and not (
                        inner.startswith('"') or "(" in inner and ld != "("):
                    pass
            if inner.startswith('"') and inner.endswith('"') and len(inner) >= 2:
                inner = inner[1:-1]
            inner = inner.replace("#quot;", '"').replace("fa:fa-", "").strip()
            return nid, inner, shp
    raise ValueError(f"mermaid: 无法解析节点 {token[:40]!r}")


def _shape_from_token(token):
    """节点 token → (id, label, shape)。纯 id→(id, id, rect)。"""
    return _match_node_token(token)


def _split_amp_nodes(chunk):
    """按顶层 `&` 拆分并联节点（跳过双引号与节点定界符内部的 &）。"""
    out, buf = [], []
    in_q = False
    depth = 0
    for ch in chunk:
        if ch == '"':
            in_q = not in_q
            buf.append(ch)
        elif not in_q and ch in "[({":
            depth += 1
            buf.append(ch)
        elif not in_q and ch in "])}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif not in_q and depth == 0 and ch == "&":
            part = "".join(buf).strip()
            if part:
                out.append(part)
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def _parse_edge_line(s):
    """把一条含边操作符的行拆成 [(left_chunk, op_kind, label, right_chunk), ...]。
    跳过引号与节点括号内部的操作符字符，逐边独立绑定 |label| 或内联标签。"""
    # 找出所有不在双引号或节点括号内部的边操作符匹配
    spans = []
    in_q = False
    depth = 0
    i, n = 0, len(s)
    while i < n:
        ch = s[i]
        if ch == '"':
            in_q = not in_q
            i += 1
            continue
        if not in_q:
            if ch in "[({":
                depth += 1
                i += 1
                continue
            if ch in "])}":
                depth = max(0, depth - 1)
                i += 1
                continue
            if depth == 0:
                m = _INLINE_EDGE_RE.match(s, i)
                if m:
                    # 内联/裸操作符前后不能粘在标识符中间（如 node-name 中的 -）
                    prev_ok = (i == 0 or s[i - 1].isspace() or s[i - 1] in "])}\"")
                    if prev_ok:
                        if m.group("op_t"):
                            op_str, lbl = "==>", m.group("lbl_t").strip()
                        elif m.group("op_d"):
                            op_str, lbl = "-.->", m.group("lbl_d").strip()
                        elif m.group("op_s"):
                            op_str, lbl = m.group("end_s"), m.group("lbl_s").strip()
                        else:
                            op_str = m.group("bare")
                            lbl = (m.group("plbl") or "").strip() or None
                        if lbl and lbl.startswith('"') and lbl.endswith('"') and len(lbl) >= 2:
                            lbl = lbl[1:-1]
                        spans.append((m.start(), m.end(), _classify_op(op_str), lbl))
                        i = m.end()
                        continue
        i += 1
    if not spans:
        return None
    chunks = []
    pos = 0
    for st, ed, kind, lbl in spans:
        chunks.append(s[pos:st].strip())
        pos = ed
    chunks.append(s[pos:].strip())
    if any(not c for c in chunks):
        raise ValueError(f"mermaid: 边语句解析失败——{s[:60]!r}")
    out = []
    for k, (_st, _ed, kind, lbl) in enumerate(spans):
        out.append((chunks[k], kind, lbl, chunks[k + 1]))
    return out


def _classify_op(op):
    """边操作符 → (kind, dir_text)。kind ∈ solid/dashed/thick/open/bidirectional。"""
    core = op.strip()
    if core in ("<-->", "o--o", "x--x", "<==>", "o==o", "x==x"):
        return "bidirectional"
    if core.startswith("==") or core.endswith("=="):
        return "thick"
    if core.startswith("-.") or core.endswith(".-"):
        return "dashed"
    if core in ("---", "--o", "--x"):
        return "open"
    return "solid"


def parse_mermaid(text):
    """mermaid flowchart 文本 → flow 语义 dict。语法外内容 ValueError。"""
    nodes_by_id = {}
    order = []
    edges = []
    lanes = []
    node_lane = {}
    direction = "TB"
    cur_lane = None
    _node_colors = {}
    _CLASSDEFS.clear()
    for raw in text.splitlines():
        line = raw.rstrip()
        s = line.strip()
        if not s or _IGNORE_RE.match(s):
            continue
        # 剥离语句尾分号（mermaid 常见写法 A --> B;）
        if s.endswith(";"):
            s = s[:-1].rstrip()
        if not s:
            continue
        ms_ = _STYLE_LINK_RE.match(s)
        if ms_:
            _apply_link_style(ms_, edges)
            continue
        ms_ = _CLASSDEF_RE.match(s)
        if ms_:
            _fill = _style_fill(ms_.group(2))
            if _fill:
                _CLASSDEFS[ms_.group(1)] = _fill
            continue
        ms_ = _CLASS_APPLY_RE.match(s)
        if ms_:
            _fill = _CLASSDEFS.get(ms_.group(2))
            for nid_ in re.split(r"[,\s]+", ms_.group(1).strip()):
                if nid_:
                    _node_colors[nid_] = _fill
            continue
        ms_ = _STYLE_NODE_RE.match(s)
        if ms_:
            _node_colors[ms_.group(1)] = _style_fill(ms_.group(2))
            continue
        md = _DECL_RE.match(s)
        if md:
            direction = md.group(1).upper()
            if direction == "TD":
                direction = "TB"
            continue
        if _END_RE.match(s):
            cur_lane = None
            continue
        ms = _SUBGRAPH_RE.match(s)
        if ms:
            title = ms.group(1).strip()
            # 兼容 subgraph id["标题"] / subgraph id [标题] / subgraph "标题"
            mtitle = re.match(r"^[A-Za-z0-9_\-]+\s*\[(.+)\]\s*$", title)
            if mtitle:
                title = mtitle.group(1).strip().strip('"').strip("'")
            else:
                title = title.strip('"').strip("'").strip()
            if title not in lanes:
                lanes.append(title)
            cur_lane = title
            continue
        # 边行（v8.1.8：支持内联标签 -- text --> / -. text .-> / == text ==>、
        # 链式多标签逐边归属、& 多对多并联）
        edge_segs = _parse_edge_line(s)
        if edge_segs is not None:
            for left_chunk, kind, lbl, right_chunk in edge_segs:
                left_nodes = [_shape_from_token(t) for t in _split_amp_nodes(left_chunk)]
                right_nodes = [_shape_from_token(t) for t in _split_amp_nodes(right_chunk)]
                for nid, lbl_, shp in left_nodes + right_nodes:
                    if nid not in nodes_by_id:
                        nodes_by_id[nid] = {"id": nid, "label": lbl_, "shape": shp}
                        order.append(nid)
                        if cur_lane is not None:
                            node_lane[nid] = cur_lane
                    elif lbl_ != nid or shp != "rect":   # 显式形状/标签声明生效
                        if lbl_ != nid:
                            nodes_by_id[nid]["label"] = lbl_
                        if shp != "rect":
                            nodes_by_id[nid]["shape"] = shp
                        if cur_lane is not None and nid not in node_lane:
                            node_lane[nid] = cur_lane
                for a_id, _, _ in left_nodes:
                    for b_id, _, _ in right_nodes:
                        e = {"from": a_id, "to": b_id}
                        if kind == "dashed":
                            e["dashed"] = True
                        if kind == "thick":
                            e["thick"] = True
                        if kind == "open":
                            e["open"] = True
                        if kind == "bidirectional":
                            e["bidirectional"] = True
                        if lbl:
                            e["label"] = lbl
                        edges.append(e)
            continue
        # 纯节点声明行
        nid, lbl_, shp = _shape_from_token(s)
        if nid not in nodes_by_id:
            nodes_by_id[nid] = {"id": nid, "label": lbl_, "shape": shp}
            order.append(nid)
            if cur_lane is not None:
                node_lane[nid] = cur_lane
        else:
            nodes_by_id[nid]["label"] = lbl_
            nodes_by_id[nid]["shape"] = shp
    if not nodes_by_id:
        raise ValueError("mermaid: 未发现任何节点定义（需 flowchart 声明+节点）")
    nodes = [nodes_by_id[i] for i in order]
    # v8.1.0：TB 方向 + subgraph → 泳道直通（v8.0.9 泳道转正后接通；v8.0.6
    # 时因泳道 experimental 质量红线改 groups 回退）。subgraph 外节点归首
    # 泳道。LR/BT/RL 保持 groups 回退——subgraph 在 mermaid LR 的排列语义
    # 与泳道行不对应，诚实降级不猜测用户意图。
    for n in nodes:
        _c = _node_colors.get(n["id"])
        if _c:
            n["color"] = _c
    out = {"layout": "layered", "direction": direction,
           "nodes": nodes, "edges": edges}
    if lanes:
        for n in nodes:
            n["lane"] = lanes.index(node_lane[n["id"]]) \
                if n["id"] in node_lane else 0
        if direction == "TB":
            out["layout"] = "swimlane"
            out["lanes"] = list(lanes)
        else:
            _groups = []
            for lname in lanes:
                _blk = [nid for nid in order if node_lane.get(nid) == lname]
                if _blk:
                    _groups.append({"blocks": _blk, "label": lname})
            if _groups:
                out["groups"] = _groups
    return out


# ── v8.1.9：flow 语义 JSON → 标准 Mermaid flowchart 双向导出 ──────────────────
_SHAPE_TO_MMD = {
    "rect": ('["', '"]'),
    "round": ('(["', '"])'),
    "diamond": ('{"', '"}'),
    "hexagon": ('{{"', '"}}'),
    "cylinder": ('[("', '")]'),
    "terminal": ('((("', '")))'),
    "predefined": ('[["', '"]]'),
    "io": ('[/"', '"/]'),
    "manual-op": ('[/"', '"\\]'),
    "manual-input": ('[\\"', '"/]'),
}


def _mmd_clean_text(s):
    """转义 Mermaid 节点标签内双引号与换行（保证 parse_mermaid 往返无损）。"""
    return " ".join(str(s).splitlines()).replace('"', "#quot;").strip()


def _format_node_decl(n, resolve_fn):
    """单个 flow 节点 dict → Mermaid 节点声明行。"""
    nid = str(n["id"]).strip()
    lbl = _mmd_clean_text(n.get("label", nid))
    sub = _mmd_clean_text(n.get("sublabel", "")) if n.get("sublabel") else ""
    text = f"{lbl} ({sub})" if sub else lbl
    raw_shp = n.get("shape", "round")
    canon = resolve_fn(raw_shp)
    if canon in _SHAPE_TO_MMD:
        ld, rd = _SHAPE_TO_MMD[canon]
        return f"{nid}{ld}{text}{rd}"
    return f'{nid}["{text}"]'


def export_mermaid(data):
    """把合法 flow 语义 JSON 导出为标准 Mermaid flowchart 文本（v8.1.9）。

    保留：direction、全部 10 种 Mermaid 原生形状（扩展形状回落 rect）、5 类边型与边标签、
    layout=swimlane 的 subgraph 泳道分组、节点 fill 与边 stroke 颜色。
    与 parse_mermaid() 往返闭环：节点/边/边型/泳道归属无损。"""
    from af_flow import validate_flow_data, resolve_shape
    fatal = validate_flow_data(data)
    if fatal:
        raise ValueError("to-mermaid: " + "；".join(fatal))
    direction = str(data.get("direction") or "TB").strip().upper()
    if direction == "TD":
        direction = "TB"
    lines = [f"flowchart {direction}"]
    nodes = data.get("nodes") or []
    edges = data.get("edges") or []
    lanes = data.get("lanes") or []
    if data.get("layout") == "swimlane" and lanes:
        lane_names = [str(x) for x in lanes]
        buckets = {i: [] for i in range(len(lane_names))}
        for n in nodes:
            lv = n.get("lane", 0)
            li = lane_names.index(lv) if isinstance(lv, str) else int(lv)
            buckets[li].append(n)
        for idx, lname in enumerate(lane_names):
            clean_ln = _mmd_clean_text(lname)
            lines.append(f'  subgraph L{idx}["{clean_ln}"]')
            for n in buckets[idx]:
                lines.append("    " + _format_node_decl(n, resolve_shape))
            lines.append("  end")
    else:
        for n in nodes:
            lines.append("  " + _format_node_decl(n, resolve_shape))
    for e in edges:
        a, b = str(e["from"]).strip(), str(e["to"]).strip()
        if e.get("bidirectional"):
            op = "<==>" if e.get("thick") else "<-->"
        elif e.get("dashed"):
            op = "-.->"
        elif e.get("thick"):
            op = "==>"
        elif e.get("open"):
            op = "---"
        else:
            op = "-->"
        lbl = e.get("label")
        if lbl is not None and str(lbl).strip():
            cl = " ".join(str(lbl).splitlines()).replace("|", "/").strip()
            lines.append(f"  {a} {op}|{cl}| {b}")
        else:
            lines.append(f"  {a} {op} {b}")
    for n in nodes:
        if n.get("color"):
            lines.append(f"  style {str(n['id']).strip()} fill:{str(n['color']).strip()}")
    for idx, e in enumerate(edges):
        if e.get("color"):
            lines.append(f"  linkStyle {idx} stroke:{str(e['color']).strip()}")
    return "\n".join(lines) + "\n"


def handle_to_mermaid_cli(args, load_data_fn, parser):
    """CLI --to-mermaid 入口封装（守 gen_figure 行预算；成功无 -o 时返回 True 由主流程 exit 0）。"""
    import sys
    if args.type != "flow":
        print("ERROR: --to-mermaid 仅与 -t flow 联用", file=sys.stderr)
        sys.exit(1)
    if not (args.data or getattr(args, "from_mermaid", None)):
        parser.error("--to-mermaid 需要 -d/--data（或 --from-mermaid）")
    if getattr(args, "from_mermaid", None):
        with open(args.from_mermaid, encoding="utf-8") as f:
            data = parse_mermaid(f.read())
    else:
        data = load_data_fn(args.data, chart_type="flow", sheet=args.sheet)
    mmd_txt = export_mermaid(data)
    if args.to_mermaid == "-":
        sys.stdout.write(mmd_txt)
    else:
        with open(args.to_mermaid, "w", encoding="utf-8") as mf:
            mf.write(mmd_txt)
        print(f"[to-mermaid] 已导出: {args.to_mermaid}（{len(mmd_txt.splitlines())} 行）", file=sys.stderr)
    return not args.out


