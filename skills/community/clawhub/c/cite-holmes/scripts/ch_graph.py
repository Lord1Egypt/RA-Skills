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

import hashlib
import json
import os
import re
import sys
import time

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

# ---------------- v10.3.0 F113 近重复参考文献合并建议（--dedupe-list） ----------------
# 纯离线清单内聚类：同 DOI/PMID/arXiv、归一题名完全相同（带作者/年份守卫）、或
# 题名模糊相似且守卫通过（同年 或 同作者；年份冲突时必须同作者）。规范条目
# 推荐按判定/标识符/字段完整度/index 排序。advisory 仅建议，不改判定/不改输入。

_F113_FUZZY_FULL = 400
_F113_FUZZY_LIMIT = 3000
_F113_PROTECTED_RE = re.compile(
    r"^(?:correction|erratum|retraction|retracted|reply|editorial|comment|"
    r"response|letter|introduction|preface|foreword|withdrawn|expression of concern)\b")


def _f113_norm_title(t) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKC", str(t or "")).casefold()
    out = []
    for ch in s:
        if ch.isalnum():
            out.append(ch)
        else:
            out.append(" ")
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _f113_title_protected(norm_title: str) -> bool:
    return bool(_F113_PROTECTED_RE.match((norm_title or "").strip()))


def _f113_min_len_ok(norm_title: str, base: int) -> bool:
    """长度口径：拉丁等按 base；含大量汉字（CJK 信息密度高）按一半。"""
    if not norm_title:
        return False
    n = len(norm_title)
    han = sum(1 for c in norm_title if "\u4e00" <= c <= "\u9fff" or
              "\u3400" <= c <= "\u4dbf")
    if han * 2 >= n:
        return n >= max(3, base // 2)
    return n >= base


def _f113_doi(r) -> str:
    d = str((r if isinstance(r, dict) else {}).get("doi") or "").strip().lower()
    d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", d)
    prev = None
    while d != prev:
        prev = d
        d = d.strip().strip("<>()[]{}\"'“”‘’").strip().rstrip(".,;").strip()
    return d


def _f113_pmid(r) -> str:
    pm = str((r if isinstance(r, dict) else {}).get("pmid") or "").strip()
    m = re.search(r"(\d+)", pm)
    return m.group(1) if m else ""


def _f113_arxiv(r) -> str:
    ax = str((r if isinstance(r, dict) else {}).get("arxiv") or "").strip().lower()
    ax = re.sub(r"^(?:arxiv:\s*|https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/)", "", ax)
    ax = ax.rstrip("/")
    if ax.endswith(".pdf"):
        ax = ax[:-4]
    ax = re.sub(r"v\d+$", "", ax)
    return ax.strip()


def _f113_is_initial(tok: str) -> bool:
    return len(tok) == 1 or bool(re.fullmatch(r"(?:[A-Za-z]\.)+[A-Za-z]?\.?", tok or ""))


def _f113_author_entries(au: str):
    """作者串→[(surname, initial)] 粗解析（兼容 Family, Given / Family I / Given Family，
    多条以 ; ； 、 ' and ' 或成对逗号分隔）。用于守卫与完整度，不做展示。"""
    s = str(au or "").strip()
    if not s:
        return []
    out = []
    if ";" in s or "；" in s or "、" in s:
        entries = [x for x in re.split(r"[;；、]", s) if x.strip()]
    elif re.search(r"\band\b", s):
        entries = [x for x in re.split(r"\s+and\s+", s, flags=re.I) if x.strip()]
    else:
        parts = [p.strip() for p in s.split(",") if p.strip()]
        if len(parts) >= 2 and all(" " not in p for p in parts) and len(parts) % 2 == 0:
            for i in range(0, len(parts), 2):
                given = parts[i + 1]
                ini = given[0].lower() if given and given[0].isalpha() else ""
                out.append((parts[i].lower(), ini))
            return out
        entries = parts if len(parts) > 1 else [s]
    for ent in entries:
        words = [w for w in re.split(r"[^A-Za-z\u00c0-\u024f\u4e00-\u9fff'\-]+", ent)
                 if w]
        if not words:
            continue
        if len(words) == 1:
            out.append((words[0].lower(), ""))
            continue
        if _f113_is_initial(words[-1]):
            surname, initial = words[0], words[-1]
        else:
            surname, initial = words[-1], words[0]
        ini = initial[0].lower() if initial and initial[0].isalpha() else ""
        out.append((surname.lower(), ini))
    return out


def _f113_author_match(a1, a2) -> bool:
    if not a1 or not a2:
        return False
    for s1, i1 in a1:
        for s2, i2 in a2:
            if s1 == s2 and (not i1 or not i2 or i1 == i2):
                return True
    return False


def _f113_guard_ok(v1: dict, v2: dict) -> bool:
    """模糊/同名标题守卫：两侧年份都已知且不同 → 必须作者匹配；否则需同年或
    作者匹配（缺失信息不放行）。"""
    y1, y2 = v1.get("year", ""), v2.get("year", "")
    same_year = bool(y1 and y2 and y1 == y2)
    conflict = bool(y1 and y2 and y1 != y2)
    am = _f113_author_match(v1.get("authors") or [], v2.get("authors") or [])
    if conflict:
        return am
    return same_year or am


def _f113_view(r, raw) -> dict:
    """合并结果条目与原始 ref 字段（结果不含 authors/volume/issue/pages 等）。"""
    r = r if isinstance(r, dict) else {}
    raw = raw if isinstance(raw, dict) else {}

    def pick(*keys):
        for src in (raw, r):
            for k in keys:
                v = src.get(k)
                if v not in (None, "") and str(v).strip() != "":
                    return v
        return ""

    au = pick("authors", "author")
    return {
        "index": r.get("index") if isinstance(r.get("index"), int) else raw.get("index"),
        "title": str(pick("title") or ""),
        "title_norm": _f113_norm_title(pick("title")),
        "doi": _f113_doi({"doi": pick("doi")}),
        "pmid": _f113_pmid({"pmid": pick("pmid")}),
        "arxiv": _f113_arxiv({"arxiv": pick("arxiv")}),
        "year": str(pick("year") or "").strip(),
        "authors_str": str(au or ""),
        "authors": _f113_author_entries(str(au or "")),
        "verdict": str(r.get("verdict") or ""),
        "source": str(pick("source") or ""),
        "volume": str(pick("volume") or "").strip(),
        "issue": str(pick("issue") or "").strip(),
        "pages": str(pick("pages", "page") or "").strip(),
        "url": str(pick("url") or "").strip(),
        "isbn": str(pick("isbn") or "").strip(),
        "publisher": str(pick("publisher") or "").strip(),
    }


def _f113_completeness(v: dict) -> int:
    n = 0
    for k in ("title", "authors_str", "source", "year", "volume", "issue",
              "pages", "doi", "pmid", "arxiv", "url", "isbn", "publisher"):
        if str(v.get(k) or "").strip():
            n += 1
    return n


def _f113_canon_rank(v: dict):
    vrank = {"verified": 4, "partial": 3, "unverified": 2,
             "unreachable": 1, "invalid": 0}.get(v.get("verdict") or "", 1)
    ident = 1 if (v.get("doi") or v.get("pmid") or v.get("arxiv")) else 0
    idx = v.get("index") if isinstance(v.get("index"), int) and not isinstance(
        v.get("index"), bool) else 10 ** 9
    return (-vrank, -ident, -_f113_completeness(v), idx)


def cluster_duplicate_refs(results: list, sim_threshold: float = 0.92,
                           refs: list = None) -> dict:
    """v10.3.0 F113 近重复参考文献聚类（纯函数离线；不修改入参）。

    refs 为可选原始引用数组（与 results 等位），用于补足结果中缺失的 authors/
    volume/issue/pages/isbn/publisher（守卫与完整度取值）。合并依据：同归一
    DOI/PMID/arXiv；归一题名完全相同（长度≥8；汉字为主≥4）经作者/年份守卫；
    题名模糊相似≥sim_threshold（长度≥25；汉字为主≥12）经守卫（同年或同作者；
    年份冲突必须同作者；守卫失败不合并）。Correction/Erratum/Retraction/Editorial
    等前缀题名不自动按题名合并。n>_F113_FUZZY_LIMIT 时跳过模糊阶段并在
    fuzzy_mode="skipped" 披露；400<n≤3000 按首词分桶（blocked）。
    返回 {"n_groups","n_redundant","sim_threshold","fuzzy_mode","fuzzy_limit",
    "groups":[{"canonical_index","canonical_title","members":[...],"reasons",
    "max_title_sim"}]}。"""
    import difflib
    rs = [r for r in (results or []) if isinstance(r, dict)]
    raw_list = refs if isinstance(refs, list) else []
    views = []
    for i, r in enumerate(rs):
        raw = raw_list[i] if i < len(raw_list) else {}
        views.append(_f113_view(r, raw))
    n = len(views)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    pair_evidence = []

    # 1) 标识符桶（无守卫：同 DOI/PMID/arXiv 视为同工作，大小写/前缀已归一）
    for keyfn, label in (
        (lambda v: "doi:" + v["doi"] if v["doi"] else "", "同 DOI"),
        (lambda v: "pmid:" + v["pmid"] if v["pmid"] else "", "同 PMID"),
        (lambda v: "arxiv:" + v["arxiv"] if v["arxiv"] else "", "同 arXiv"),
    ):
        buckets = {}
        for i, v in enumerate(views):
            k = keyfn(v)
            if k:
                buckets.setdefault(k, []).append(i)
        for inds in buckets.values():
            if len(inds) > 1:
                for j in inds[1:]:
                    union(inds[0], j)
                pair_evidence.append((inds, label))

    # 2) 精确归一题名桶（带守卫；保护前缀题名不自动合并）
    tbuckets = {}
    for i, v in enumerate(views):
        tn = v["title_norm"]
        if (not _f113_title_protected(tn) and _f113_min_len_ok(tn, 8)):
            tbuckets.setdefault(tn, []).append(i)
    for tn, inds in tbuckets.items():
        if len(inds) < 2:
            continue
        for x in range(len(inds)):
            for y in range(x + 1, len(inds)):
                a, b = inds[x], inds[y]
                if find(a) == find(b):
                    continue
                if _f113_guard_ok(views[a], views[b]):
                    union(a, b)
                    pair_evidence.append(([a, b], "题名完全相同"))
                else:
                    pair_evidence.append(([a, b], "同名待核（守卫未过，未合并）"))

    # 3) 模糊题名
    if n <= _F113_FUZZY_FULL:
        fuzzy_mode = "full"
    elif n <= _F113_FUZZY_LIMIT:
        fuzzy_mode = "blocked"
    else:
        fuzzy_mode = "skipped"
    if fuzzy_mode != "skipped":
        cands = []
        if fuzzy_mode == "full":
            cands = [(i, j) for i in range(n) for j in range(i + 1, n)]
        else:
            blocks = {}
            for i, v in enumerate(views):
                tn = v["title_norm"]
                if not _f113_min_len_ok(tn, 25):
                    continue
                blocks.setdefault(tn.split(" ")[0] if tn else "", []).append(i)
            for inds in blocks.values():
                if len(inds) > 1:
                    cands.extend((inds[x], inds[y])
                                 for x in range(len(inds))
                                 for y in range(x + 1, len(inds)))
        for i, j in cands:
            vi, vj = views[i], views[j]
            ti, tj = vi["title_norm"], vj["title_norm"]
            if (not _f113_min_len_ok(ti, 25) or not _f113_min_len_ok(tj, 25)
                    or ti == tj or _f113_title_protected(ti)
                    or _f113_title_protected(tj)):
                continue
            if find(i) == find(j):
                continue
            if abs(len(ti) - len(tj)) > max(6, int(0.25 * max(len(ti), len(tj)))):
                continue
            if not _f113_guard_ok(vi, vj):
                continue
            sm = difflib.SequenceMatcher(None, ti, tj)
            if sm.quick_ratio() < sim_threshold:
                continue
            ratio = sm.ratio()
            if ratio >= sim_threshold:
                union(i, j)
                pair_evidence.append(([i, j], "近似题名(%.2f)" % ratio))

    # 汇总
    comps = {}
    for i in range(n):
        comps.setdefault(find(i), []).append(i)
    groups = []
    for inds in comps.values():
        if len(inds) < 2:
            continue
        inds_sorted = sorted(inds, key=lambda k: (
            views[k]["index"] if isinstance(views[k]["index"], int) else 10 ** 9, k))
        canon_i = min(inds, key=lambda k: _f113_canon_rank(views[k]))
        rset = set(inds)
        ev = []
        max_sim = None
        for pair, label in pair_evidence:
            if not any(p in rset for p in pair):
                continue
            if label.startswith("近似题名("):
                ev.append(label)
                try:
                    v = float(label[len("近似题名("):-1])
                    max_sim = max(max_sim or 0.0, v)
                except ValueError:
                    pass
            elif label == "同名待核（守卫未过，未合并）":
                continue  # 未合并证据不进入组理由
            elif label not in ev:
                ev.append(label)
        seen_r = []
        for x in ev:
            if x not in seen_r:
                seen_r.append(x)
        groups.append({
            "canonical_index": views[canon_i]["index"],
            "canonical_title": views[canon_i]["title"],
            "members": [{"index": views[k]["index"],
                         "title": views[k]["title"],
                         "doi": views[k]["doi"],
                         "verdict": views[k]["verdict"]}
                        for k in inds_sorted],
            "reasons": seen_r,
            "max_title_sim": round(max_sim, 3) if max_sim is not None else None,
        })
    groups.sort(key=lambda g: (g["canonical_index"] if isinstance(
        g["canonical_index"], int) and not isinstance(g["canonical_index"], bool)
        else 10 ** 9))
    return {"n_groups": len(groups),
            "n_redundant": sum(len(g["members"]) - 1 for g in groups),
            "sim_threshold": sim_threshold, "fuzzy_mode": fuzzy_mode,
            "fuzzy_limit": _F113_FUZZY_LIMIT, "groups": groups}


def render_dedupe_md(dedupe: dict) -> str:
    """v10.3.0 F113 合并建议报告（markdown sidecar；HTML 转义/畸形输入稳健）。"""
    d = dedupe if isinstance(dedupe, dict) else {}
    groups = d.get("groups") if isinstance(d.get("groups"), list) else []

    def _esc(s, n=0):
        s = str(s if s is not None else "")
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        s = s.replace("\r", " ").replace("\n", " ").replace("|", "\\|")
        return (s[: n - 3] + "...") if n and len(s) > n else s

    fm = d.get("fuzzy_mode", "full")
    lines = [
        "# 近重复参考文献合并建议（F113）",
        "",
        "- 组数 %s；冗余条目 %s（相似度阈值 %s；模糊模式 %s）" % (
            d.get("n_groups", 0), d.get("n_redundant", 0),
            d.get("sim_threshold", 0.92), _esc(fm)),
        "- 说明：纯离线清单内聚类，建议仅作人工合并参考——不改原始引用/不改判定，"
        "仅新增本 sidecar 与 JSON 键。",
        "",
    ]
    if fm == "skipped":
        lines += ["> ⚠️ 条目数超过模糊聚类上限 %s——本次未做模糊题名比对（仅标识符/精确题名）。"
                  % d.get("fuzzy_limit", _F113_FUZZY_LIMIT), ""]
    elif fm == "blocked":
        lines += ["> 注：条目数较多，模糊比对按题名首词分桶（可能漏掉首词不同的近似题名）。", ""]
    if not groups:
        lines.append("（未发现重复/近重复条目）")
        return "\n".join(lines) + "\n"
    gi = 0
    for g in groups:
        if not isinstance(g, dict):
            continue
        gi += 1
        ci = g.get("canonical_index")
        ci_s = str(ci) if ci is not None else "?"
        extra = ""
        if g.get("max_title_sim") is not None:
            extra = "，最高题名相似度 %s" % g.get("max_title_sim")
        lines.append("## 组 %d：建议保留 #%s（%s%s）" % (
            gi, _esc(ci_s), _esc(g.get("canonical_title"), 90), extra))
        reasons = g.get("reasons") if isinstance(g.get("reasons"), list) else []
        if reasons:
            lines.append("命中依据：" + "、".join(_esc(x, 40) for x in reasons))
        lines.append("")
        lines.append("| 角色 | # | 题名 | DOI | 判定 |")
        lines.append("|---|---|---|---|---|")
        members = g.get("members") if isinstance(g.get("members"), list) else []
        for m in members[:200]:
            if not isinstance(m, dict):
                continue
            role = "保留" if m.get("index") == ci else "并入"
            mi = m.get("index")
            lines.append("| %s | %s | %s | %s | %s |" % (
                role, _esc(str(mi) if mi is not None else "?"),
                _esc(m.get("title"), 80), _esc(m.get("doi") or "-", 50),
                _esc(m.get("verdict") or "-")))
        if len(members) > 200:
            lines.append("| … | | 其余 %d 条省略 | | |" % (len(members) - 200))
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"

# ---------------- v10.4.0 F114 本地证据归档（--archive-db / --archive-stats） ----------------
# 每次核验追加写入本地 SQLite 证据库（runs + results 历史表），--archive-stats
# 只读纵向统计（运行数/唯一文献/最新判定分布/判定翻转/撤稿信号/错误码 top）。
# 纯本地离线；不改判定；非本工具库/坏库/schema 不符一律 ValueError，且写入失败零副作用。

_ARCHIVE_SCHEMA_VERSION = "1"
_ARCHIVE_TABLES = ("meta", "runs", "results")
_ARCHIVE_RUN_COLS = ("run_id", "created", "version", "profile", "offline", "n",
                     "n_skipped", "score", "grade", "input_sig", "results_digest")
_ARCHIVE_RES_COLS = ("run_id", "seq", "ref_key", "idx", "title", "doi",
                     "verdict", "retracted", "error_codes", "note_digest")


def _f114_key(r) -> str:
    """身份键：归一 DOI → 纯数字 PMID → 归一 arXiv（剥版本号）→ 完整归一题名
    （全 Unicode isalnum + 短哈希防超长截断碰撞）。无任何身份信息返回 ""。"""
    if not isinstance(r, dict):
        return ""
    d = _f113_doi(r)
    if d:
        return "doi:" + d
    pm = str(r.get("pmid") or "").strip()
    pm = re.sub(r"(?i)^pmid\s*:?\s*", "", pm).strip()
    if pm.isdigit():
        return "pmid:" + pm
    ax = _f113_arxiv(r)
    if ax:
        return "arxiv:" + ax
    tt = _f113_norm_title(r.get("title"))
    if tt:
        h = hashlib.sha256(tt.encode("utf-8")).hexdigest()[:16]
        return "title:%s#%s" % (tt[:120], h)
    return ""


def _f114_retracted(r) -> bool:
    try:
        return bool(_ROOT._f105_is_retracted(r))
    except Exception:
        return False


def _f114_int(v, default=0) -> int:
    if isinstance(v, bool):
        return int(v)
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _archive_connect(db_path: str):
    import sqlite3
    p = os.path.expanduser(str(db_path or "").strip())
    if not p:
        raise ValueError("证据库路径为空")
    if os.path.isdir(p):
        raise ValueError("证据库路径是目录")
    parent = os.path.dirname(os.path.abspath(p))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    con = sqlite3.connect(p, isolation_level=None, timeout=30.0)
    con.row_factory = sqlite3.Row
    return p, con


def _archive_tables(con) -> set:
    return {r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")
        if not str(r[0]).startswith("sqlite_")}


def _archive_cols(con, table: str) -> set:
    return {r[1] for r in con.execute("PRAGMA table_info(%s)" % table)}


def _archive_check_existing(con) -> None:
    """校验既有库确为本工具 schema v1（缺表/缺列/缺 meta/版本不符/外来表都抛
    ValueError）；不做任何 DDL/DML。"""
    tabs = _archive_tables(con)
    ours = set(_ARCHIVE_TABLES)
    if not (ours <= tabs):
        raise ValueError("不是有效的 cite-holmes 证据库（缺表：%s）"
                         % ",".join(sorted(ours - tabs)))
    extra = tabs - ours
    if extra:
        raise ValueError("不是有效的 cite-holmes 证据库（存在非本工具表：%s）"
                         % ",".join(sorted(extra)))
    miss_run = set(_ARCHIVE_RUN_COLS) - _archive_cols(con, "runs")
    miss_res = set(_ARCHIVE_RES_COLS) - _archive_cols(con, "results")
    if miss_run or miss_res:
        raise ValueError("证据库结构不完整（缺列：%s）"
                         % ",".join(sorted(miss_run | miss_res)))
    if "k" not in _archive_cols(con, "meta") or "v" not in _archive_cols(con, "meta"):
        raise ValueError("证据库 meta 表结构损坏")
    row = con.execute(
        "SELECT v FROM meta WHERE k='schema_version'").fetchone()
    if row is None:
        raise ValueError("证据库缺少 schema_version（非本工具库）")
    if str(row[0]) != _ARCHIVE_SCHEMA_VERSION:
        raise ValueError("证据库 schema 版本不兼容：%s" % row[0])


def _archive_init(con) -> None:
    """在已开启事务内初始化或校验 schema：全新库建表；既有库严格校验零修改。"""
    tabs = _archive_tables(con)
    ours = set(_ARCHIVE_TABLES)
    if not (tabs & ours):
        if tabs:
            raise ValueError("不是有效的 cite-holmes 证据库（存在非本工具表：%s）"
                             % ",".join(sorted(tabs)))
        con.execute("CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT)")
        con.execute(
            "CREATE TABLE runs("
            "run_id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT, version TEXT, "
            "profile TEXT, offline INTEGER, n INTEGER, n_skipped INTEGER DEFAULT 0, "
            "score INTEGER, grade TEXT, input_sig TEXT, results_digest TEXT)")
        con.execute(
            "CREATE TABLE results("
            "run_id INTEGER NOT NULL, seq INTEGER NOT NULL, ref_key TEXT NOT NULL, "
            "idx INTEGER, title TEXT, doi TEXT, verdict TEXT, retracted INTEGER, "
            "error_codes TEXT, note_digest TEXT, PRIMARY KEY(run_id, seq))")
        con.execute("CREATE INDEX idx_results_key ON results(ref_key)")
        con.execute("INSERT INTO meta(k,v) VALUES('schema_version',?)",
                    (_ARCHIVE_SCHEMA_VERSION,))
    else:
        _archive_check_existing(con)


def archive_commit(db_path, results, scorecard=None, version="", profile="general",
                   offline=False, input_sig="") -> dict:
    """v10.4.0 F114 追加一次核验到本地 SQLite 证据库（全程单事务，失败零副作用）。
    无身份键（无 DOI/纯数字 PMID/arXiv/题名）的条目跳过并计数（不跨轮以序号伪配对）。
    返回 {"ok":True,"run_id":int,"n_results":int,"n_skipped":int,"db":basename}；
    路径/IO/SQL/schema 错误抛 ValueError/OSError。"""
    import sqlite3
    rs = [r for r in (results or []) if isinstance(r, dict)]
    try:
        p, con = _archive_connect(db_path)
    except sqlite3.Error as e:
        raise ValueError(f"证据库无法打开：{e}")
    try:
        con.execute("BEGIN IMMEDIATE")
        try:
            _archive_init(con)
            stored = []
            skipped = 0
            for r in rs:
                key = _f114_key(r)
                if not key:
                    skipped += 1
                    continue
                verdict = str(r.get("verdict") or "")
                note = str(r.get("note") or "")
                errs = r.get("error_codes")
                if not isinstance(errs, list):
                    errs = []
                errs = [str(x) for x in errs[:20]]
                stored.append({
                    "key": key, "idx": r.get("index") if isinstance(r.get("index"), int) else None,
                    "title": str(r.get("title") or "")[:300],
                    "doi": str(r.get("doi") or "")[:200],
                    "verdict": verdict,
                    "retracted": 1 if _f114_retracted(r) else 0,
                    "error_codes": json.dumps(errs, ensure_ascii=False),
                    "note_digest": hashlib.sha256(note.encode("utf-8")).hexdigest(),
                })
            compact = [[x["key"], x["verdict"], x["retracted"], x["note_digest"]]
                       for x in stored]
            digest = hashlib.sha256(json.dumps(
                compact, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            sc = scorecard if isinstance(scorecard, dict) else {}
            cur = con.execute(
                "INSERT INTO runs(created,version,profile,offline,n,n_skipped,score,"
                "grade,input_sig,results_digest) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 str(version or ""), str(profile or ""), 1 if offline else 0,
                 len(stored), skipped, _f114_int(sc.get("score")),
                 str(sc.get("grade") or ""), str(input_sig or ""), digest))
            run_id = cur.lastrowid
            for seq, x in enumerate(stored, 1):
                con.execute(
                    "INSERT INTO results(run_id,seq,ref_key,idx,title,doi,verdict,"
                    "retracted,error_codes,note_digest) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (run_id, seq, x["key"], x["idx"], x["title"], x["doi"],
                     x["verdict"], x["retracted"], x["error_codes"],
                     x["note_digest"]))
            con.execute("COMMIT")
        except BaseException:
            try:
                con.execute("ROLLBACK")
            except Exception:
                pass
            raise
    except sqlite3.Error as e:
        raise ValueError(f"数据库错误：{e}")
    finally:
        try:
            con.close()
        except Exception:
            pass
    return {"ok": True, "run_id": run_id, "n_results": len(stored),
            "n_skipped": skipped, "db": os.path.basename(p)}


def archive_stats(db_path) -> dict:
    """v10.4.0 F114 读取本地证据库统计（只读 URI，不写库）。缺库/坏库/非本工具
    库/schema 不符均抛 ValueError。verdict_latest 取每个身份键最新一条记录，
    n_flips 为发生过判定变化的文献键数（判定翻转链只列变化轮次），错误码 Top
    取各文献最新一条记录。"""
    import sqlite3
    from collections import Counter
    import urllib.parse
    p = os.path.expanduser(str(db_path or "").strip())
    if not p or not os.path.isfile(p):
        raise ValueError(f"证据库不存在：{p}")
    uri = "file:%s?mode=ro" % urllib.parse.quote(os.path.abspath(p), safe="/")
    try:
        con = sqlite3.connect(uri, uri=True, timeout=30.0)
        con.row_factory = sqlite3.Row
    except sqlite3.Error as e:
        raise ValueError(f"证据库无法打开：{e}")
    try:
        try:
            _archive_check_existing(con)
            runs = []
            for r in con.execute(
                    "SELECT run_id,created,version,profile,offline,n,n_skipped,"
                    "score,grade FROM runs ORDER BY run_id"):
                runs.append({
                    "run_id": _f114_int(r["run_id"]),
                    "created": str(r["created"] or ""),
                    "version": str(r["version"] or ""),
                    "profile": str(r["profile"] or ""),
                    "offline": _f114_int(r["offline"]),
                    "n": _f114_int(r["n"]),
                    "n_skipped": _f114_int(r["n_skipped"]),
                    "score": _f114_int(r["score"]),
                    "grade": str(r["grade"] or ""),
                })
            rows = []
            for r in con.execute(
                    "SELECT run_id,seq,ref_key,title,doi,verdict,retracted,"
                    "error_codes FROM results ORDER BY run_id,seq"):
                rows.append({
                    "run_id": _f114_int(r["run_id"]),
                    "seq": _f114_int(r["seq"]),
                    "ref_key": str(r["ref_key"] or ""),
                    "title": str(r["title"] or ""),
                    "doi": str(r["doi"] or ""),
                    "verdict": str(r["verdict"] or ""),
                    "retracted": _f114_int(r["retracted"]),
                    "error_codes": str(r["error_codes"] or "[]"),
                })
        except sqlite3.Error as e:
            raise ValueError(f"证据库损坏：{e}")
    finally:
        try:
            con.close()
        except Exception:
            pass
    hist = {}
    for row in rows:
        hist.setdefault(row["ref_key"], []).append(row)
    vlatest = Counter()
    flips, retracted, err_counter = [], [], Counter()
    for k in sorted(hist):
        lst = hist[k]
        lst.sort(key=lambda x: (x["run_id"], x["seq"]))
        last = lst[-1]
        vlatest[last.get("verdict") or "?"] += 1
        vseq = []
        for x in lst:
            v = x.get("verdict") or "?"
            if not vseq or vseq[-1]["verdict"] != v:
                vseq.append({"run_id": x["run_id"], "verdict": v})
        if len(vseq) > 1:
            flips.append({"key": k, "title": last.get("title") or "",
                          "history": vseq})
        if any(int(x.get("retracted") or 0) == 1 for x in lst):
            retracted.append({"key": k, "title": last.get("title") or ""})
        try:
            ec = json.loads(last.get("error_codes") or "[]")
            if isinstance(ec, list):
                for e in ec[:20]:
                    if isinstance(e, str) and e:
                        err_counter[e] += 1
        except Exception:
            pass
    return {
        "schema_version": _ARCHIVE_SCHEMA_VERSION,
        "db": os.path.basename(p),
        "n_runs": len(runs),
        "n_results": len(rows),
        "n_skipped_total": sum(x.get("n_skipped", 0) for x in runs),
        "distinct_refs": len(hist),
        "verdict_latest": dict(sorted(vlatest.items())),
        "n_flips": len(flips),
        "verdict_flips": flips[:50],
        "n_retracted_refs": len(retracted),
        "retracted_refs": retracted[:50],
        "error_codes_top": [{"code": k, "count": v}
                            for k, v in err_counter.most_common(10)],
        "recent_runs": runs[-5:],
        "latest_run": runs[-1] if runs else {},
    }


def render_archive_md(st: dict) -> str:
    """v10.4.0 F114 证据库统计报告（markdown sidecar；畸形输入稳健、全字段转义）。"""
    s = st if isinstance(st, dict) else {}

    def _esc(x, n=0):
        x = str(x if x is not None else "")
        x = x.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        x = x.replace("\n", " ").replace("|", "\\|")
        return (x[: n - 3] + "...") if n and len(x) > n else x

    lines = [
        "# 本地证据归档统计（F114）",
        "",
        f"- 证据库：{_esc(s.get('db', '-'))}；运行 {_esc(s.get('n_runs', 0))} 次；"
        f"结果记录 {_esc(s.get('n_results', 0))} 条；唯一文献 "
        f"{_esc(s.get('distinct_refs', 0))} 篇",
        f"- 判定翻转 {_esc(s.get('n_flips', 0))} 条（按文献键计）；曾出现撤稿信号 "
        f"{_esc(s.get('n_retracted_refs', 0))} 条；无身份键跳过共计 "
        f"{_esc(s.get('n_skipped_total', 0))} 条",
        "",
    ]
    lr = s.get("latest_run") if isinstance(s.get("latest_run"), dict) else {}
    if lr:
        lines.append("- 最近运行：#%s 于 %s（版本 %s；score %s/%s 级）" % (
            _esc(lr.get("run_id")), _esc(lr.get("created", "-")),
            _esc(lr.get("version", "-")), _esc(lr.get("score", "-")),
            _esc(lr.get("grade", "-"))))
        lines.append("")
    vl = s.get("verdict_latest") if isinstance(s.get("verdict_latest"), dict) else {}
    lines.append("## 最新判定分布")
    lines.append("")
    if vl:
        lines.append("| 判定 | 文献数 |")
        lines.append("|---|---|")
        for k, v in sorted(vl.items(), key=lambda kv: str(kv[0])):
            lines.append("| %s | %s |" % (_esc(k), _esc(v)))
    else:
        lines.append("（无数据）")
    lines.append("")
    flips = s.get("verdict_flips") if isinstance(s.get("verdict_flips"), list) else []
    lines.append("## 判定翻转历史")
    lines.append("")
    if flips:
        lines += ["| 文献 | 历史判定链 |", "|---|---|"]
        for f in flips:
            if not isinstance(f, dict):
                continue
            hist = f.get("history") if isinstance(f.get("history"), list) else []
            chain = " → ".join("%s(r%s)" % (_esc(h.get("verdict", "?")),
                                            _esc(h.get("run_id", "?")))
                               for h in hist if isinstance(h, dict))
            lines.append("| %s | %s |" % (_esc(f.get("title", "") or f.get("key", ""), 70),
                                          chain))
    else:
        lines.append("（无）")
    lines.append("")
    rets = s.get("retracted_refs") if isinstance(s.get("retracted_refs"), list) else []
    lines.append("## 曾出现撤稿信号的文献")
    lines.append("")
    if rets:
        lines += ["| 题名 | 身份键 |", "|---|---|"]
        for r in rets:
            if isinstance(r, dict):
                lines.append("| %s | %s |" % (_esc(r.get("title", ""), 70),
                                              _esc(r.get("key", ""), 60)))
    else:
        lines.append("（无）")
    lines.append("")
    ec = s.get("error_codes_top") if isinstance(s.get("error_codes_top"), list) else []
    lines.append("## 错误码 Top（各文献最新一条记录）")
    lines.append("")
    if ec:
        lines += ["| 错误码 | 文献数 |", "|---|---|"]
        for e in ec:
            if isinstance(e, dict):
                lines.append("| %s | %s |" % (_esc(e.get("code", "")),
                                              _esc(e.get("count", 0))))
    else:
        lines.append("（无）")
    return "\n".join(lines).rstrip("\n") + "\n"


# ---------------- v10.5.0 F115 机器可读能力清单（--describe / --describe-md） ----------------
# 清单由 argparse 实际 action 表实时派生（零手抄漂移）：版本、五态判定语义、退出码
# 契约、输入/报告格式与全部旗标（长/短选项、类型、默认值、choices、nargs、help）。
# JSON 默认输出到 stdout，或 --out PATH 写文件；--describe-md 输出 markdown 表格。
# 纯本地、零网络；绝不参与判定。

_F115_VERDICTS = {
    "verified": "source exists, authoritative layer, registered metadata matches the claim",
    "partial": "reachable but with a degraded factor (community tier, missing fields, "
               "metadata doubt, retracted, or semantic negation)",
    "unreachable": "fetch failed this run (404/timeout/anti-bot); not equal to "
                   "non-existence — human review",
    "invalid": "identifier does not exist, points to the wrong paper, is fabricated, "
               "or the entry is structurally invalid (no URL/DOI, malformed format, "
               "non-object stream line) — mechanically rejected",
    "unverified": "not checked (offline mode or skipped); rerun online for a real verdict",
}

_F115_EXIT_CODES = {
    "0": "run completed (default lenient batch mode; check verdict columns/report)",
    "1": "--strict hit (invalid/unreachable/retracted), --text-triage --strict hit, "
         "--check-document/--check-paper NOT READY, --doctor FAIL, or --corpus with "
         "zero usable references",
    "2": "hard error: bad arguments/input/IO, bundle or archive verification failure",
}

_F115_INPUT_FORMATS = ["json", "bibtex", "ris", "md", "txt", "html", "docx"]


def _f115_manifest(actions) -> dict:
    """由 argparse action 表派生能力清单（确定性排序；畸形 action 跳过）。"""
    flags = []
    for a in actions if isinstance(actions, (list, tuple)) else []:
        try:
            tn = type(a).__name__
            if tn == "_HelpAction":
                continue
            opts = [str(x) for x in (getattr(a, "option_strings", None) or [])]
            if not any(o.startswith("--") for o in opts):
                continue
            if tn in ("_StoreTrueAction", "_StoreFalseAction"):
                kind = "flag"
            elif getattr(a, "choices", None) is not None:
                kind = "choice"
            elif isinstance(getattr(a, "nargs", None), str) and a.nargs in ("*", "+"):
                kind = "list"
            else:
                kind = "value"
            dest = str(getattr(a, "dest", "") or "")
            if not dest:
                continue
            ent = {"flag": next(o for o in opts if o.startswith("--")),
                   "options": opts, "dest": dest, "kind": kind}
            if kind != "flag":
                tp = getattr(a, "type", None)
                if tp is None:
                    tname = "str"
                else:
                    tname = getattr(tp, "__name__", None) or str(tp)
                ent["type"] = tname
            ch = getattr(a, "choices", None)
            if ch is not None:
                try:
                    ent["choices"] = [str(c) for c in ch]
                except TypeError:
                    pass
            dv = getattr(a, "default", None)
            if isinstance(dv, (str, int, float, bool)) and dv not in (None, ""):
                ent["default"] = dv
            na = getattr(a, "nargs", None)
            if kind != "flag" and isinstance(na, (int, str)) and na not in ("?", 0, 1):
                ent["nargs"] = na
            h = str(getattr(a, "help", "") or "").strip()
            if h:
                ent["help"] = h
            flags.append(ent)
        except Exception:
            continue
    flags.sort(key=lambda x: tuple(x.get("options") or (x.get("flag", ""),)))
    return {
        "schema": "cite-holmes-capabilities/1",
        "name": "cite-holmes",
        "version": _ROOT.VERSION,
        "verdicts": dict(_F115_VERDICTS),
        "exit_codes": dict(_F115_EXIT_CODES),
        "input_formats": list(_F115_INPUT_FORMATS),
        "flags": flags,
    }


def _f115_render_md(caps: dict) -> str:
    """能力清单 markdown 渲染（畸形输入稳健、先截断再转义防切坏实体、\r 归一）。"""
    d = caps if isinstance(caps, dict) else {}

    def _esc(s, n=0):
        s = str(s if s is not None else "").replace("\r", " ").replace("\n", " ")
        if n and len(s) > n:
            s = s[: n - 3] + "..."
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return s.replace("|", "\\|")

    iv = d.get("input_formats")
    if isinstance(iv, (list, tuple)):
        iv_txt = ", ".join(str(x) for x in iv)
    elif isinstance(iv, str):
        iv_txt = iv
    else:
        iv_txt = "-"
    lines = [
        "# cite-holmes 功能清单（machine-readable capabilities manifest）",
        "",
        f"- schema：{_esc(d.get('schema', '-'))} × {_esc(d.get('name', '-'))}"
        f" × v{_esc(d.get('version', '-'))}",
        f"- 输入格式：{_esc(iv_txt or '-')}",
        "",
        "## 五态判定",
        "",
        "| 判定 | 语义 |",
        "|---|---|",
    ]
    v = d.get("verdicts") if isinstance(d.get("verdicts"), dict) else {}
    for k in ("verified", "partial", "unreachable", "invalid", "unverified"):
        lines.append("| %s | %s |" % (k, _esc(v.get(k, ""))))
    lines += ["", "## 退出码契约", "", "| 退出码 | 含义 |", "|---|---|"]
    ec = d.get("exit_codes") if isinstance(d.get("exit_codes"), dict) else {}
    for k in ("0", "1", "2"):
        lines.append("| %s | %s |" % (k, _esc(ec.get(k, ""))))
    raw_flags = d.get("flags") if isinstance(d.get("flags"), list) else []
    flags = [f for f in raw_flags if isinstance(f, dict)]
    lines += ["", f"## 旗标（{len(flags)} 项）", "",
              "| 旗标 | 类型 | 默认 | choices | 说明 |", "|---|---|---|---|---|"]
    for f in flags:
        ch = f.get("choices")
        try:
            chs = ", ".join(str(x) for x in ch) if isinstance(ch, list) else "-"
        except Exception:
            chs = "-"
        dv = f.get("default")
        lines.append("| `%s` | %s | %s | %s | %s |" % (
            _esc(f.get("flag", "")), _esc(f.get("kind", "")),
            _esc(dv if dv not in (None, "") else "-"), _esc(chs or "-"),
            _esc(f.get("help", ""), 120)))
    return "\n".join(lines).rstrip("\n") + "\n"


def _describe_cmd(args, ap) -> int:
    import sys
    md = bool(getattr(args, "describe_md", False))
    caps = _f115_manifest(getattr(ap, "_actions", []))
    text = _f115_render_md(caps) if md else json.dumps(
        caps, ensure_ascii=False, indent=2) + "\n"
    out = os.path.expanduser(args.out) if getattr(args, "out", None) else ""
    if not out or out == "-":
        sys.stdout.write(text if text.endswith("\n") else text + "\n")
        return 0
    if os.path.isdir(out):
        print(f"❌ 输出路径是目录：{out}", file=sys.stderr)
        return 2
    tmp = out + ".tmp.%d" % os.getpid()
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, out)
    except OSError as e:
        try:
            if os.path.exists(tmp):
                os.unlink(tmp)
        except OSError:
            pass
        print(f"❌ 能力清单写入失败：{e}", file=sys.stderr)
        return 2
    print(f"[describe] 能力清单（{len(caps['flags'])} 个旗标，"
          f"{'md' if md else 'json'}）→ {out}")
    return 0

# ---------------- v10.6.0 F116 引文清单风险画像（--bibliography-audit） ----------------
# 纯离线、advisory：按条目元数据（结果 + 原始 refs 合并）打结构/可信度风险分
# （0-100，高切≥50/中切≥20），列出风险旗标、分布、Top 高风险条目；绝不改判定、
# 不改文件。风险分只是复核优先级建议，不是真伪结论。

_F116_PLACEHOLDER_TITLE_RE = re.compile(
    r"(?i)\b(untitled|title here|sample title|example title|lorem ipsum|"
    r"tbd|to be determined|insert title)\b")
_F116_PLACEHOLDER_AUTHOR_RE = re.compile(
    r"(?i)^\s*(unknown|anonymous|n/?a|tbd|todo|none|author)\s*$")
_F116_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_F116_ARXIV_RE = re.compile(
    r"^(?:\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Za-z]{2})?/\d{7}(?:v\d+)?)$",
    re.I)
_F116_URL_RE = re.compile(r"^https?://\S+$", re.I)
_F116_RISK_WEIGHTS = {
    "invalid_verdict": 50, "retracted": 50, "unreachable_verdict": 15,
    "unverified_verdict": 10, "partial_verdict": 5,
    "missing_title": 25, "placeholder_title": 20, "short_title": 5,
    "missing_authors": 10, "placeholder_author": 8,
    "missing_year": 10, "missing_venue": 5, "missing_identifier": 8,
    "malformed_year": 8, "malformed_doi": 15, "malformed_pmid": 10,
    "malformed_arxiv": 10, "malformed_url": 5, "future_year": 15,
    "implausible_year": 10,
}
_F116_FLAG_ORDER = list(_F116_RISK_WEIGHTS)


def _f116_view(r, raw) -> dict:
    """合并结果条目与原始 ref 字段（取值不修改输入）。"""
    r = r if isinstance(r, dict) else {}
    raw = raw if isinstance(raw, dict) else {}

    def pick(*keys):
        for src in (raw, r):
            for k in keys:
                v = src.get(k)
                if v not in (None, "") and str(v).strip() != "":
                    return v
        return ""

    au = pick("authors", "author")
    if isinstance(au, (list, tuple)):
        au = ", ".join(str(x) for x in au)
    title = str(pick("title") or "").strip()
    if title in ("(无标题)", "无标题"):
        title = ""
    return {
        "index": r.get("index") if isinstance(r.get("index"), int)
        and not isinstance(r.get("index"), bool) else raw.get("index"),
        "title": title,
        "authors": str(au or "").strip(),
        "year": str(pick("year") or "").strip(),
        "source": str(pick("source", "container", "journal", "venue") or "").strip(),
        "doi": str(pick("doi") or "").strip(),
        "pmid": str(pick("pmid") or "").strip(),
        "arxiv": str(pick("arxiv") or "").strip(),
        "url": str(pick("url") or "").strip(),
        "isbn": str(pick("isbn") or "").strip(),
        "verdict": str(r.get("verdict") or "").strip(),
        "checks": r.get("checks") if isinstance(r.get("checks"), dict) else {},
        "retracted": r.get("retracted"),
    }


def _f116_year(v) -> int:
    """年解析：仅接受 4 位数字（可带单个字母后缀，如 2023a）；其余判无效。"""
    m = re.match(r"^\s*(\d{4})[A-Za-z]?\s*$", str(v or ""))
    return int(m.group(1)) if m else 0


def _f116_retracted(view: dict) -> bool:
    """与 F105 同口径（_f105_is_retracted：接受 bool 与 "true"/"1"/"yes"）。"""
    try:
        return bool(_ROOT._f105_is_retracted(view))
    except Exception:
        def _t(v):
            if isinstance(v, bool):
                return v
            return isinstance(v, str) and v.strip().lower() in ("true", "1", "yes")
        ch = view.get("checks") if isinstance(view.get("checks"), dict) else {}
        ret = ch.get("retraction")
        if isinstance(ret, dict) and _t(ret.get("retracted")):
            return True
        ox = ch.get("openalex_cross")
        if isinstance(ox, dict) and _t(ox.get("is_retracted")):
            return True
        return _t(view.get("retracted"))


def _f116_entry_flags(v: dict, year_now: int) -> list:
    flags = []
    title = v["title"]
    if not title:
        flags.append("missing_title")
    else:
        if _F116_PLACEHOLDER_TITLE_RE.search(title):
            flags.append("placeholder_title")
        _han = sum(1 for c in title if "\u4e00" <= c <= "\u9fff"
                   or "\u3400" <= c <= "\u4dbf")
        if len(title) < (6 if _han * 2 >= len(title) else 10):
            flags.append("short_title")
    if not v["authors"]:
        flags.append("missing_authors")
    elif _F116_PLACEHOLDER_AUTHOR_RE.match(v["authors"]):
        flags.append("placeholder_author")
    y = _f116_year(v["year"])
    if not v["year"]:
        flags.append("missing_year")
    elif not y:
        flags.append("malformed_year")
    elif y > year_now + 1:
        flags.append("future_year")
    elif y < 1800:
        flags.append("implausible_year")
    if not v["source"]:
        flags.append("missing_venue")
    doi = _f113_doi({"doi": v["doi"]})
    if not (doi or v["pmid"] or v["arxiv"] or v["url"] or v["isbn"]):
        flags.append("missing_identifier")
    if v["doi"]:
        _dok = False
        try:
            _dok = bool(_ROOT.DOI_RE.match(doi))
        except Exception:
            _dok = bool(_F116_DOI_RE.match(doi))
        if not _dok:
            flags.append("malformed_doi")
    if v["pmid"]:
        pm = re.sub(r"(?i)^pmid\s*:?\s*", "", v["pmid"]).strip()
        _pok = False
        try:
            _pok = bool(_ROOT.PMID_RE.match(pm))
        except Exception:
            _pok = bool(re.fullmatch(r"\d{6,9}", pm))
        if not _pok:
            flags.append("malformed_pmid")
    if v["arxiv"]:
        ax = re.sub(
            r"^(?:arxiv:\s*|https?://(?:export\.)?arxiv\.org/(?:abs|pdf)/)",
            "", v["arxiv"], flags=re.I).strip().rstrip("/")
        if ax.lower().endswith(".pdf"):
            ax = ax[:-4]
        try:
            _axok = bool(_ROOT.ARXIV_NEW_RE.match(ax)) or bool(
                re.fullmatch(r"[a-z\-]+(?:\.[A-Za-z]{2})?/\d{7}(?:v\d+)?", ax))
        except Exception:
            _axok = bool(_F116_ARXIV_RE.match(ax))
        if not _axok:
            flags.append("malformed_arxiv")
    if v["url"] and not _F116_URL_RE.match(v["url"]):
        flags.append("malformed_url")
    if _f116_retracted(v):
        flags.append("retracted")
    vd = v["verdict"]
    if vd == "invalid":
        flags.append("invalid_verdict")
    elif vd == "unreachable":
        flags.append("unreachable_verdict")
    elif vd == "unverified":
        flags.append("unverified_verdict")
    elif vd == "partial":
        flags.append("partial_verdict")
    return flags


def bibliography_audit(results: list, refs: list = None, year_now: int = None) -> dict:
    """v10.6.0 F116 引文清单风险画像（纯离线/advisory；绝不改判定）。

    每条 0-100 风险分（权重见 _F116_RISK_WEIGHTS，封顶 100）；level：high≥50、
    medium≥20、否则 low。refs 按清单位置与 results 顺序对齐（同核验输入顺序；
    raw 字段优先覆盖 result，缺省只读 results）；top_risky 最多 20 条按风险分
    降序、index 升序。
    返回 {"n_entries","year_now","high","medium","low","flag_counts",
    "entries":[{"index","title","doi","verdict","risk","level","flags"}],
    "top_risky":[...最多 20 条按 risk 降序 index 升序]}。
    """
    yr = (int(year_now) if isinstance(year_now, int)
          and not isinstance(year_now, bool) and year_now > 0
          else int(time.strftime("%Y")))
    rl = list(refs) if isinstance(refs, (list, tuple)) else []
    rlist = list(results) if isinstance(results, (list, tuple)) else []
    entries, flag_counts = [], {k: 0 for k in _F116_FLAG_ORDER}
    for i, r in enumerate(rlist):
        if not isinstance(r, dict):
            continue
        idx = r.get("index") if isinstance(r.get("index"), int) \
            and not isinstance(r.get("index"), bool) else (i + 1)
        raw = rl[i] if i < len(rl) and isinstance(rl[i], dict) else None
        v = _f116_view(r, raw)
        flags = _f116_entry_flags(v, yr)
        risk = min(100, sum(_F116_RISK_WEIGHTS.get(f, 0) for f in flags))
        for f in flags:
            flag_counts[f] = flag_counts.get(f, 0) + 1
        level = "high" if risk >= 50 else ("medium" if risk >= 20 else "low")
        entries.append({"index": idx, "title": v["title"][:200],
                        "doi": v["doi"][:200], "verdict": v["verdict"],
                        "risk": risk, "level": level, "flags": flags})
    top = sorted(entries, key=lambda e: (-e["risk"], e["index"]))[:20]
    return {
        "n_entries": len(entries), "year_now": yr,
        "high": sum(1 for e in entries if e["level"] == "high"),
        "medium": sum(1 for e in entries if e["level"] == "medium"),
        "low": sum(1 for e in entries if e["level"] == "low"),
        "flag_counts": {k: v for k, v in flag_counts.items() if v},
        "entries": entries, "top_risky": top,
        "advisory": "offline heuristic risk prioritization only; never a truth verdict",
    }


def render_biblio_audit_md(audit: dict) -> str:
    """v10.6.0 F116 风险画像报告（markdown sidecar；畸形输入稳健/转义）。"""
    a = audit if isinstance(audit, dict) else {}

    def _esc(s, n=0):
        s = str(s if s is not None else "").replace("\r", " ").replace("\n", " ")
        if n and len(s) > n:
            s = s[: n - 3] + "..."
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return s.replace("|", "\\|")

    lines = [
        "# 引文清单风险画像（F116）",
        "",
        f"- 条目 {a.get('n_entries', 0)} 条（基准年 {a.get('year_now', '-')}）："
        f"高 {a.get('high', 0)} / 中 {a.get('medium', 0)} / 低 {a.get('low', 0)}",
        "- 说明：纯离线启发式风险分（0-100，封顶 100；高≥50 中≥20），仅用于"
        "复核优先级，绝不改判定、不是真伪结论。",
        "",
    ]
    fc = a.get("flag_counts") if isinstance(a.get("flag_counts"), dict) else {}
    lines.append("## 风险旗标分布")
    lines.append("")
    if fc:
        lines += ["| 旗标 | 条目数 |", "|---|---|"]
        for k in [x for x in _F116_FLAG_ORDER if x in fc] + \
                [x for x in fc if x not in _F116_RISK_WEIGHTS]:
            lines.append("| %s | %s |" % (_esc(k), _esc(fc.get(k, 0))))
    else:
        lines.append("（无风险旗标）")
    lines.append("")
    top = a.get("top_risky") if isinstance(a.get("top_risky"), list) else []
    lines.append("## 高风险 Top %d（按风险分降序；共 %d 条）" % (
        len(top), a.get("n_entries", 0)))
    lines.append("")
    if top:
        lines += ["| # | 风险 | 等级 | 判定 | 题名 | 旗标 |", "|---|---|---|---|---|---|"]
        for e in top:
            if not isinstance(e, dict):
                continue
            fl = e.get("flags") if isinstance(e.get("flags"), list) else []
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                _esc(e.get("index", "-")), _esc(e.get("risk", 0)),
                _esc(e.get("level", "-")), _esc(e.get("verdict") or "-"),
                _esc(e.get("title") or "-", 80),
                _esc(", ".join(str(x) for x in fl), 100)))
    else:
        lines.append("（无条目）")
    return "\n".join(lines).rstrip("\n") + "\n"


def _archive_stats_cmd(args) -> int:
    import sys
    raw = str(getattr(args, "archive_stats", "")).strip()
    if not raw:
        print("❌ 证据库读取失败：路径为空", file=sys.stderr)
        return 2
    dbp = os.path.expanduser(raw)
    dbr = os.path.realpath(dbp)
    out = os.path.expanduser(args.out) if args.out else "archive_stats.md"
    orr = os.path.realpath(out)
    jr = ""
    if getattr(args, "json_out", ""):
        jr = os.path.realpath(os.path.expanduser(args.json_out))
    if orr == dbr:
        print("❌ 报告路径不得覆盖证据库（--out 与 --archive-stats 相同）", file=sys.stderr)
        return 2
    if jr and jr == dbr:
        print("❌ JSON 路径不得覆盖证据库（--json-out 与 --archive-stats 相同）", file=sys.stderr)
        return 2
    if jr and jr == orr:
        print("❌ JSON 路径不得与报告路径相同（--json-out 与 --out 相同）", file=sys.stderr)
        return 2
    try:
        st = _ROOT.archive_stats(dbp)
    except (OSError, ValueError) as e:
        print(f"❌ 证据库读取失败：{e}", file=sys.stderr)
        return 2
    md = _ROOT.render_archive_md(st)
    try:
        with open(out, "w", encoding="utf-8") as f:
            f.write(md)
    except OSError as e:
        print(f"❌ 报告写入失败：{e}", file=sys.stderr)
        return 2
    if jr:
        try:
            with open(os.path.expanduser(args.json_out), "w", encoding="utf-8") as f:
                json.dump({"version": _ROOT.VERSION, "archive_stats": st}, f,
                          ensure_ascii=False, indent=2)
        except OSError as e:
            print(f"❌ JSON 写入失败：{e}", file=sys.stderr)
            return 2
    print(f"[archive] 运行 {st['n_runs']} 次 / 记录 {st['n_results']} 条 / 唯一文献 "
          f"{st['distinct_refs']} 篇；判定翻转 {st['n_flips']}；撤稿信号 "
          f"{st['n_retracted_refs']} → {out}")
    return 0


# ---------------- v10.4.0 F114 路径守卫/输出冲突（由 ch_cli 迁入，F117 前腾预算） ----------------

def _describe_out_guard(args, out_raw: str) -> str:
    """--describe --out 不得覆盖任何输入或归档/日志路径；返回命中 label 或空串。"""
    out = os.path.expanduser(str(out_raw or "").strip())
    if not out or out == "-":
        return ""
    cands = []
    for attr in ("refs", "refs_dir"):
        v = getattr(args, attr, "") or ""
        for x in str(v).split(","):
            if x.strip():
                cands.append((attr.replace("_", "-"), os.path.expanduser(x.strip())))
    for label, attr in (("document", "check_document"), ("document", "check_paper"),
                        ("stream", "stream"), ("text-triage", "text_triage"),
                        ("triage-lexicon", "triage_lexicon"),
                        ("baseline", "baseline"), ("plan", "plan"),
                        ("research-profile", "research_profile"),
                        ("bundle-key", "bundle_key"),
                        ("verify-bundle", "verify_bundle"),
                        ("archive-db", "archive_db"),
                        ("archive-stats", "archive_stats"),
                        ("audit-log", "audit_log"),
                        ("audit-log-check", "audit_log_check")):
        v = getattr(args, attr, "") or ""
        if v:
            cands.append((label, os.path.expanduser(str(v).strip())))
    for label, p in cands:
        if _f114_same_path(out, p):
            return label
    return ""


def _f114_same_path(a: str, b: str) -> bool:
    ra, rb = os.path.realpath(a), os.path.realpath(b)
    if ra == rb:
        return True
    try:
        if os.path.exists(ra) and os.path.exists(rb) and os.path.samefile(ra, rb):
            return True
    except OSError:
        pass
    return False


def _archive_protected_paths(args) -> list:
    """本次主流程会读取的输入 + 会写入的全部产物路径（含默认 JSON 与各 sidecar/
    导出/审计包/计划/修复件）。返回 [(label, path)]。"""
    cands = []

    def add(label, val, split=False):
        if val is None or val == "" or val is False:
            return
        vals = str(val).split(",") if split else [str(val)]
        for v in vals:
            v = v.strip()
            if v:
                cands.append((label, os.path.expanduser(v)))

    # 输入
    add("refs", getattr(args, "refs", ""), split=True)
    add("refs-dir", getattr(args, "refs_dir", ""), split=True)
    add("document", getattr(args, "check_document", "") or getattr(args, "check_paper", ""))
    add("stream", getattr(args, "stream", ""))
    add("text-triage", getattr(args, "text_triage", ""))
    add("triage-lexicon", getattr(args, "triage_lexicon", ""))
    add("baseline", getattr(args, "baseline", ""))
    add("plan", getattr(args, "plan", ""))
    add("research-profile", getattr(args, "research_profile", ""))
    add("bundle-key", getattr(args, "bundle_key", ""))
    add("verify-bundle", getattr(args, "verify_bundle", ""))
    # 输出：报告 + JSON（含默认 <out stem>.json）
    out = str(getattr(args, "out", "") or "")
    add("out", out)
    base = out.rsplit(".", 1)[0] if out else ""
    jp = getattr(args, "json_out", "") or (base + ".json" if base else "")
    add("json-out", jp)
    if base:
        if getattr(args, "format_audit", False):
            add("format-audit", base + ".FORMAT.md")
        if getattr(args, "dedupe_list", False):
            add("dedupe-list", base + ".DEDUPE.md")
        if getattr(args, "bibliography_audit", False):
            add("bibliography-audit", base + ".BIB_AUDIT.md")
        if getattr(args, "baseline", ""):
            add("baseline-report", base + ".BASELINE.md")
        if getattr(args, "recover", False):
            add("recover-report", base + ".recover.md")
        if getattr(args, "compliance", False):
            add("compliance-report", base + ".COMPLIANCE.md")
        if getattr(args, "review_kit", False):
            add("review-kit", base + ".review_kit.md")
        if getattr(args, "audit_mode", False):
            add("audit-mode", base + ".audit.md")
        if getattr(args, "check_paper", ""):
            add("check-paper-index", base + ".INDEX.md")
        if getattr(args, "inline_view", False):
            add("inline-view", base + ".inline.md")
        if getattr(args, "repair", False):
            add("repair-md", base + ".repair.md")
            add("repair-json", base + ".repaired.json")
            add("repair-bib", base + ".repaired.bib")
        exp = str(getattr(args, "export", "") or "")
        if getattr(args, "review_kit", False) and not exp:
            exp = "gbt7714,bibtex"
        exp_map = {"bibtex": ".bib", "ris": ".ris", "gbt7714": "_GB-T7714.txt",
                   "gb": "_GB-T7714.txt", "csv": ".csv",
                   "auditjson": ".audit.json"}
        for fmt in [x.strip().lower() for x in exp.split(",") if x.strip()]:
            sfx = exp_map.get(fmt)
            if sfx:
                add("export-" + fmt, base + sfx)
        if getattr(args, "bundle", False) and not getattr(args, "bundle_out", ""):
            add("bundle", base + ".bundle.zip")
    add("graph-out", getattr(args, "graph_out", ""))
    add("trace", getattr(args, "trace", ""))
    add("plan-out", getattr(args, "plan_out", ""))
    if getattr(args, "plan", ""):
        add("plan-out", getattr(args, "plan_out", "") or "research_plan.md")
    add("bundle-out", getattr(args, "bundle_out", ""))
    return cands


def _archive_db_preflight(args):
    """--archive-db 运行前守卫：不得是目录、不得与任何输入/产物路径重合。"""
    raw = str(getattr(args, "archive_db", "") or "").strip()
    if not raw:
        return None
    dbp = os.path.expanduser(raw)
    if os.path.isdir(dbp):
        print(f"❌ 证据库路径是目录：{raw}", file=sys.stderr)
        return 2
    for label, p in _archive_protected_paths(args):
        if _f114_same_path(dbp, p):
            print(f"❌ 证据库路径不得与 {label} 路径相同（--archive-db）",
                  file=sys.stderr)
            return 2
    return None


def _archive_out_collision(args, db_raw: str) -> str:
    """归档提交前兜底检查（args 默认路径定型后）：返回命中的 label 或空串。"""
    dbp = os.path.expanduser(str(db_raw or "").strip())
    if not dbp:
        return ""
    for label, p in _archive_protected_paths(args):
        if _f114_same_path(dbp, p):
            return label
    return ""
