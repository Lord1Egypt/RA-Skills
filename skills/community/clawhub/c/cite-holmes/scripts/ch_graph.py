"""cite-holmes v6.0.0 模块层：ch_graph（v8.0.0 F90 证据图谱层）。

把一次核验的机械事实组织成有向图，三种节点两类边：
  claim（正文引用语句，来自 --check-document 绑定明细）
    --cites--> source（清单条目，带五态判定）
                 --evidence--> check（结构化检查底稿，来自 checks{}）
纯结构视图：零网络、零判定改写——图由既有结果与底稿确定性构建，同一输入
两次构建输出逐字节一致（测试锁）。孤立节点语义：未绑定 claim=正文引用了
清单外编号/条目（幻引候选——unbound 口径的图视图）；未被引用 source=
列了没引（写作规范建议，非真伪判定）。无 --check-document 时
has_document=False，claim 维度诚实缺席（不虚构）。
对外四件：build_evidence_graph / render_mermaid（GitHub/IDE 可渲染的确定性
文本）/ graph_json（--graph-out .json）/ evidence_graph_md（md 报告图谱节）。
"""

import json

_ROOT = None  # 由 verify_refs 壳注入


def _bind(root):
    global _ROOT
    _ROOT = root


_g_kind_order = {"claim": 0, "source": 1, "check": 2}
_g_verdict_colors = {
    "verified": "#e8f5e9",
    "partial": "#fff3e0",
    "unreachable": "#ffebee",
    "invalid": "#ffebee",
    "unverified": "#eceff1",
}
_g_outcome_keys = ("matched", "reachable", "confirmed", "open", "found", "ok", "adjust")


def _g_node(kind, nid, label, **props):
    n = {"id": nid, "kind": kind, "label": str(label)}
    n.update(props)
    return n


def _g_check_outcome(val):
    """check 节点的紧凑结果提示：取该检查的代表性字段（键序确定性）。"""
    if not isinstance(val, dict):
        return {"ran": False}
    out = {"ran": bool(val.get("ran", True))}
    for k in _g_outcome_keys:
        if val.get(k) not in (None, ""):
            out[k] = val[k]
            break
    return out


def build_evidence_graph(results, doc_audit=None, sent_max=90):
    """确定性构建证据图谱。results=核验结果数组；doc_audit=check_document
    返回值（None=无文档级绑定，claim 维度缺席）。"""
    results = [r for r in (results or []) if isinstance(r, dict)]
    nodes, edges = [], []
    src_ids = {}
    _seen_sid = set()
    _seq = 0
    for r in results:
        idx = r.get("index")
        sid = "s%s" % (idx if idx is not None else "x%s" % _seq)
        _seq += 1
        if sid in _seen_sid:  # 引擎输出 index 恒唯一；防御非引擎输入的重复 id
            sid = "%sd%s" % (sid, len(_seen_sid))
        _seen_sid.add(sid)
        src_ids[sid] = True
        props = {"verdict": r.get("verdict") or "unverified"}
        for k in ("doi", "pmid", "arxiv", "url", "tier", "year"):
            if r.get(k):
                props[k] = r[k]
        if r.get("needs_human_check"):
            props["needs_human_check"] = True
        if r.get("retracted"):
            props["retracted"] = True
        nodes.append(_g_node("source", sid, str(r.get("title") or "")[:60] or "(无标题)", **props))
        _checks = r.get("checks") or {}
        for key in sorted(_checks):
            # id 用下划线不用冒号——mermaid 节点 id 对 `:` 敏感（渲染解析坏）
            xid = "%s_%s" % (sid, key)
            nodes.append(_g_node("check", xid, key, **_g_check_outcome(_checks[key])))
            edges.append({"src": sid, "dst": xid, "kind": "evidence"})
    unbound, dangling = [], []
    has_doc = isinstance(doc_audit, dict)
    if has_doc:
        for i, c in enumerate(doc_audit.get("citations") or []):
            if not isinstance(c, dict):
                continue
            cid = "c%s" % (i + 1)
            sent = " ".join(str(c.get("sentence") or "").split())
            props = {
                "marker": str(c.get("marker")),
                "bound": bool(c.get("bound")),
                "anchor": c.get("anchor") or "n/a",
            }
            if c.get("line") is not None:
                props["line"] = c["line"]
            if c.get("anchor_rate") is not None:
                props["anchor_rate"] = c["anchor_rate"]
            nodes.append(
                _g_node("claim", cid, "[%s] %s" % (c.get("marker"), sent[:sent_max]), **props)
            )
            rid = c.get("ref_index")
            tsid = ("s%s" % rid) if rid is not None and ("s%s" % rid) in src_ids else None
            if props["bound"] and tsid:
                edges.append({"src": cid, "dst": tsid, "kind": "cites"})
            elif props["bound"]:
                # bound=True 但 ref_index 指向不存在的 source（审计①：隐形孤立
                # 节点）——独立第三桶，不混入 unbound 语义（那=check_document 口径）
                dangling.append(cid)
            else:
                unbound.append(cid)
    node_ids = {n["id"] for n in nodes}
    edges = [e for e in edges if e["src"] in node_ids and e["dst"] in node_ids]
    nodes.sort(key=lambda n: (_g_kind_order.get(n["kind"], 9), n["id"]))
    edges.sort(key=lambda e: (e["src"], e["dst"], e["kind"]))
    verdict_counts = {}
    for r in results:
        v = r.get("verdict") or "unverified"
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
    uncited_ids = []
    if has_doc and doc_audit.get("uncited_refs") is not None:
        for i in doc_audit["uncited_refs"]:
            sid = "s%s" % i
            if sid in src_ids:
                uncited_ids.append(sid)
    n_nodes, n_edges = len(nodes), len(edges)
    density = round(n_edges / (n_nodes * (n_nodes - 1)), 4) if n_nodes > 1 else 0.0
    stats = {
        "has_document": has_doc,
        "n_source": sum(1 for n in nodes if n["kind"] == "source"),
        "n_claim": sum(1 for n in nodes if n["kind"] == "claim"),
        "n_check": sum(1 for n in nodes if n["kind"] == "check"),
        "n_nodes": n_nodes,
        "n_edges": n_edges,
        "n_cites": sum(1 for e in edges if e["kind"] == "cites"),
        "n_evidence": sum(1 for e in edges if e["kind"] == "evidence"),
        "n_unbound_claims": len(unbound),
        "n_dangling_claims": len(dangling),
        "n_uncited_sources": len(uncited_ids),
        "verdict_counts": verdict_counts,
        "density": density,
    }
    return {
        "schema": "evidence-graph/1",
        "nodes": nodes,
        "edges": edges,
        "isolated": {
            "unbound_claims": unbound,
            "dangling_claims": dangling,
            "uncited_sources": uncited_ids,
        },
        "stats": stats,
        "note": (
            "纯结构视图:零网络零判定改写;未绑定claim=引用清单外编号(幻引候选);"
            "未引用source=列了没引(写作规范建议,非真伪判定)"
        ),
    }


def render_mermaid(graph, node_cap=60):
    """确定性 mermaid 文本（graph LR）。节点超 node_cap 时按 id 序截断并注明
    全量位置——图是快速人读视图，机器消费走 graph_json。"""
    nodes = sorted(graph.get("nodes") or [], key=lambda n: n["id"])
    shown = nodes[: max(1, int(node_cap))]
    ids = {n["id"] for n in shown}
    lines = ["graph LR"]
    for n in shown:
        label = (
            str(n.get("label") or n["id"])
            .replace('"', "'")
            .replace("[", "(")
            .replace("]", ")")
            .replace("{", "(")
            .replace("}", ")")
        )
        label = " ".join(label.split())
        if n["kind"] == "source":
            lines.append('    %s["%s"]:::%s' % (n["id"], label, n.get("verdict") or "unverified"))
        elif n["kind"] == "claim":
            lines.append('    %s("%s"):::claim' % (n["id"], label))
        else:
            lines.append('    %s["%s"]:::check' % (n["id"], label))
    for e in sorted(graph.get("edges") or [], key=lambda x: (x["src"], x["dst"])):
        if e["src"] in ids and e["dst"] in ids:
            lines.append("    %s -->|%s| %s" % (e["src"], e["kind"], e["dst"]))
    lines.append("    classDef claim fill:#e3f2fd,stroke:#1565c0,color:#0d47a1;")
    lines.append("    classDef check fill:#eceff1,stroke:#607d8b,color:#263238;")
    for v in sorted(_g_verdict_colors):
        lines.append(
            "    classDef %s fill:%s,stroke:#455a64,color:#000000;" % (v, _g_verdict_colors[v])
        )
    if len(nodes) > len(shown):
        # 注意：%-format 会把 %% 折叠成单 %（审计实锤）——mermaid 注释必须
        # 双百分号起头，故此行必须用 f-string，禁止回退 % 格式化
        lines.append(
            f"    %% truncated: showing {len(shown)}/{len(nodes)} nodes"
            " - full graph in JSON (--graph-out)"
        )
    return "\n".join(lines) + "\n"


def graph_json(graph):
    """机器消费形态：sort_keys 确定性 JSON 文本。"""
    return json.dumps(graph, ensure_ascii=False, sort_keys=True, indent=1)


def evidence_graph_md(graph, mermaid_cap=60):
    """md 报告图谱节：统计要点+孤立节点清单+mermaid 图块。"""
    st = graph.get("stats") or {}
    iso = graph.get("isolated") or {}
    lines = ["## 证据图谱（F90）", ""]
    lines.append(
        "- 节点 source %d / claim %d / check %d；边 cites %d + evidence %d（密度 %.4f）"
        % (
            st.get("n_source", 0),
            st.get("n_claim", 0),
            st.get("n_check", 0),
            st.get("n_cites", 0),
            st.get("n_evidence", 0),
            st.get("density", 0.0),
        )
    )
    vc = st.get("verdict_counts") or {}
    lines.append(
        "- 判定分布：" + " ".join("%s %d" % (k, vc[k]) for k in sorted(vc))
        if vc
        else "- 判定分布：（空批）"
    )
    if not st.get("has_document"):
        lines.append("- 文档级绑定缺席（未带 --check-document）：claim 维度不构建，不虚构。")
    else:
        ub = iso.get("unbound_claims") or []
        dg = iso.get("dangling_claims") or []
        uc = iso.get("uncited_sources") or []
        _dg_txt = ("；悬垂绑定 claim %d 个（ref_index 不在清单）" % len(dg)) if dg else ""
        lines.append(
            "- 未绑定 claim %d 个%s；未引用 source %d 条%s%s"
            % (
                len(ub),
                ("（%s）" % "、".join(ub[:8])) if ub else "",
                len(uc),
                ("（%s）" % "、".join(uc[:8])) if uc else "",
                _dg_txt,
            )
        )
    lines += ["", "```mermaid", render_mermaid(graph, mermaid_cap).rstrip("\n"), "```", ""]
    return "\n".join(lines)


def build_evidence_trail(result: dict) -> list:
    """v8.4.0 F94 判定证据链：checks{} → 确定性有序证据步骤。

    每步 {step, source, probe, outcome, detail}；outcome 四值：
      hit=命中/一致；miss=查无（≠判死）；degraded=传输失败/降级（诚实可观测）；
      ran=已执行无结构化结论。未知键诚实回落（source=键名, outcome="ran"）。
      纯函数：不改 result，同输入两次输出逐字节一致（锁）。
      语义对齐既有口径：「传输失败≠未撤稿」「查无永不判死」「offline 未执行」。"""
    checks = result.get("checks") or {}
    if result.get("verdict") == "unverified" and not checks:
        return [{"step": 1, "source": "engine", "probe": "核验执行",
                 "outcome": "ran",
                 "detail": "未执行检查（offline/跳过）——本链无证据步骤"}]
    # 空链回落：invalid 等结构判定可无任何网络证据步骤（offline/格式形态）——
    # 诚实透出判定来源而非空列表
    if not checks:
        return [{"step": 1, "source": "engine", "probe": "结构/格式检查",
                 "outcome": "ran",
                 "detail": f"无网络证据步骤（verdict={result.get('verdict')}，"
                           "判定来自结构/格式检查或离线形态）"}]
    steps = []

    def add(source, probe, outcome, detail):
        steps.append({"step": len(steps) + 1, "source": source, "probe": probe,
                      "outcome": outcome, "detail": detail})

    dm = checks.get("doi_metadata") or {}
    if dm:
        if dm.get("matched"):
            add("doi.org", "DOI 注册元数据比对", "hit",
                "题名/年份与登记元数据一致")
        elif not dm.get("adjust") and not dm.get("matched"):
            # 审计必修3：matched=False+adjust=""（元数据获取失败/断路器）=
            # 未执行形态——v8.3 判定层刚修过的混淆不在证据链层复活
            add("doi.org", "DOI 注册元数据比对", "degraded",
                "元数据未获取（网络失败/断路器）——非「不一致」")
        else:
            add("doi.org", "DOI 注册元数据比对", "miss", "元数据不一致或未命中")
    pm = checks.get("pmid_metadata") or {}
    if pm:
        add("pubmed", "PMID 元数据比对",
            "hit" if pm.get("matched") else "miss",
            "交叉语种佐证" if pm.get("cross_lang_corroborated") else "")
    am = checks.get("arxiv_metadata") or {}
    if am:
        add("arxiv", "arXiv 官方 API 元数据比对",
            "hit" if am.get("matched") else "miss", "")
    ret = checks.get("retraction") or {}
    if ret:
        if ret.get("check_failed"):
            add("retraction-watch", "撤稿核查", "degraded",
                "传输失败——本链不含撤稿核验，非「未撤稿」")
        elif ret.get("retracted"):
            add("retraction-watch", "撤稿核查", "hit",
                f"命中撤稿记录（{ret.get('nature') or 'retraction'}）")
        elif ret.get("nature"):
            add("retraction-watch", "撤稿核查", "hit",
                f"通告档：{ret.get('nature')}")
        else:
            add("retraction-watch", "撤稿核查", "miss", "撤稿库未见记录")
    ox = checks.get("openalex_cross") or {}
    if ox:
        if ox.get("ran"):
            add("openalex", "撤稿第二通路+元数据交叉（F92）",
                "hit" if ox.get("is_retracted") else "miss",
                "载体/题名分歧：" + "、".join(ox.get("divergence") or [])
                if ox.get("divergence") else "撤稿信号未见，元数据交叉一致")
        else:
            add("openalex", "撤稿第二通路+元数据交叉（F92）", "degraded",
                str(ox.get("note") or "通路不可达"))
    oa = checks.get("openalex") or {}
    if oa:
        add("openalex", "书目存在性确认",
            "hit" if oa.get("confirmed") else "miss",
            "聚合库只确认不降级")
    s2 = checks.get("s2") or {}
    if s2:
        add("semantic-scholar", "第三源交叉确认", "hit" if s2.get("matched") else "miss", "")
    s2t = checks.get("s2_title") or {}
    if s2t:
        add("semantic-scholar", "题名检索确认（无标识符通路）",
            "hit" if s2t.get("matched") else "miss", "")
    pr = checks.get("pubmed_reverse") or {}
    if pr:
        if pr.get("network_error"):
            add("pubmed", "题名反查", "degraded", "传输失败")
        elif pr.get("skipped_by_circuit"):
            # 审计必修3：断路器跳过=未执行，不得读成查无
            add("pubmed", "题名反查", "degraded", "断路器跳过——未执行，非查无")
        else:
            add("pubmed", "题名反查", "hit" if pr.get("matched") else "miss",
                "无标识符引用的官方核验通道")
    dp = checks.get("doi_pmid_crosscheck") or {}
    if dp:
        adj = dp.get("adjust")
        if adj == "invalid":
            add("crossref+pubmed", "DOI↔PMID 拼接交叉", "hit",
                "双键不一致——拼接嫌疑成立（判定 invalid）")
        elif dp.get("note"):
            add("crossref+pubmed", "DOI↔PMID 拼接交叉", "degraded",
                str(dp["note"])[:80] or "交叉未完成")
        else:
            add("crossref+pubmed", "DOI↔PMID 拼接交叉", "hit", "双键互证一致")
    u = checks.get("url") or {}
    if u:
        st = u.get("status")
        add("landing", "可达性", "hit" if u.get("reachable") else "degraded",
            f"HTTP {st}" if st else "")
    wb = checks.get("wayback") or {}
    if wb:
        add("wayback", "存档对照",
            "hit" if wb.get("archive_found") else "miss", "不可达时的人工抓手")
    lt = checks.get("landing") or {}
    if isinstance(lt, dict) and lt.get("ran") and "confirmed" in lt:
        add("landing-title", "落地页题名对照（EB/OL）",
            "hit" if lt.get("confirmed") else "miss", "存在性佐证注记")
    px = checks.get("pubmed_locator") or {}
    if px:
        add("pubmed", "引文定位器", "ran", "")
    sp = checks.get("source_policy") or {}
    if sp.get("violation"):
        add("source-policy", "信源政策核查", "hit",
            "政策违规注记已挂（转人工）")
    known = {"doi_metadata", "pmid_metadata", "arxiv_metadata", "retraction",
             "openalex_cross", "openalex", "s2", "s2_title", "pubmed_reverse",
             "doi_pmid_crosscheck", "url", "wayback", "landing",
             "pubmed_locator", "source_policy"}
    for k in sorted(checks):
        if k not in known:
            add(k, "结构化检查", "ran", "未映射键——诚实透出")
    return steps


