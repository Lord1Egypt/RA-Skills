#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
study_context.py -- 研究上下文准备：Protocol / SAP 语义分块 + 检索 + 派生参数抽取
                    （K5，源自 PharmaSUG 2026 AI-278 §Spec Creator Step 1
                      "Study Context Preparation"；对应 ct-adam §22.23 RAG 方案结构化提取的
                      确定性落地）

定位（ct-update 升级项 P1-3 / §22.23）：
  AI-278 的 Spec Creator 第一步把 Protocol / SAP 做**语义分块与索引**，用「标题层级语义匹配
  + 内容级检索」定位研究设计、治疗组、分析参数、TEAE 时间窗、基线规则，再据此生成 Spec 候选。
  ct-adam 此前 §22.23 仅停留在「规划」（RAG 优先于独立 LLM，准确率 89.0% vs 62.6%），
  无本地实现。本模块以**确定性检索**补齐这一步：

    文档 → 语义分块（标题层级树）→ 双层检索（标题级 + 内容级）→ 参数抽取（正则 + 关键词）
         → 带证据链接的候选（evidence: 文档 / 标题路径 / 原文片段）

  ⚠️ 与论文的关键差异（形态适配，非能力缺失）：
     - 论文用嵌入向量做稠密检索（云端/服务端）；本模块为 **B 档涉密技能（network: none）**，
       改为**纯本地确定性词项检索**（关键词 + 正则 + 标题层级加权），不联网、不调外部模型。
     - 论文输出「Spec 候选 + 置信度分数」（Figure 3 的 0.74 **无计算方法、无校准**，是论文
       自身的口径缺陷）。本模块输出的 `match_score` 严格定义为**检索匹配度**并随结果携带
       `score_formula` 与免责声明——**分数 ≠ 准确率**，不得作为验收阈值使用（ct-base §17
       反幻觉护栏；见本文件 §SCORE DISCIPLINE）。

  🔴 人机边界（ct-base §22.5 / §6.9）：本模块**只产候选**（decision 强制 PENDING），
     是否采纳由统计师/编程人员在 `ai_suggestion_adjudicate.py` 中裁决。本模块不代判。

用法示例：
  # 分块并导出索引（人读 Markdown / 机读 JSON）
  python scripts/study_context.py --docs protocol.md sap.md --emit-index --out out/study_index.json
  python scripts/study_context.py --docs protocol.md --emit-index --out out/study_index.md

  # 关键词检索（标题级 + 内容级双层打分）
  python scripts/study_context.py --docs protocol.md sap.md --search "TEAE window"

  # 抽取全部派生参数候选（带证据链接）
  python scripts/study_context.py --docs protocol.md sap.md --extract --out out/study_context.json
  python scripts/study_context.py --docs protocol.md sap.md --extract --out out/study_context.md

  # 只抽指定参数
  python scripts/study_context.py --docs sap.md --extract --params teae_window,baseline_rule

  # 产出可被 spec_drive --derive 消费的候选规格参数（人工裁决后并入 spec）
  python scripts/study_context.py --docs protocol.md sap.md --emit-spec-params --out out/spec_candidates.json

纯标准库、不联网、零外部依赖（与 ct-adam B 档红线一致）。
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SCHEMA = "ct-adam-study-context-k5/1.0"

# 路径白名单（与 spec_yaml / spec_drive 同源，避免注入）
# 额外放行 `~`：Windows 8.3 短名目录（如 C:\Users\WINTON~1\AppData\Local\Temp）实测会被
# 旧正则误拒，导致合法临时目录无法读取；`;` `&` `|` 空格等注入字符仍一律拒绝。
_SAFE_PATH_RE = re.compile(r'^[A-Za-z0-9_./:\\$\-~]+$')

# ── SCORE DISCIPLINE ────────────────────────────────────────────────────────
# match_score 是「检索匹配度」不是「正确率」。三项加权、可解释、可复算：
#   score = 0.5 * heading_hit + 0.3 * content_hit + 0.2 * pattern_hit
#     heading_hit : 命中关键词数 / 该参数关键词总数（仅在块标题中匹配）
#     content_hit : 命中关键词数 / 该参数关键词总数（在块正文中匹配）
#     pattern_hit : 正则模式是否命中（1 / 0）
# 未做留出集校准，不得解释为「抽取准确率」（AI-278 Figure 3 的 0.74 正因缺此而不可引用）。
SCORE_FORMULA = "0.5*heading_hit + 0.3*content_hit + 0.2*pattern_hit"
SCORE_DISCLAIMER = (
    "match_score 为检索匹配度（非准确率、非校准概率），仅用于候选排序与人工审阅优先级；"
    "不得作为验收阈值或质量结论。"
)

# ── 标题识别 ────────────────────────────────────────────────────────────────
_MD_HEAD_RE = re.compile(r'^(#{1,6})\s+(.*\S)\s*$')
_NUM_HEAD_RE = re.compile(r'^\s*(\d+(?:\.\d+)*)[\.、]?\s+(\S.*\S)\s*$')
_SEC_HEAD_RE = re.compile(r'^\s*(?:Section|SECTION|§)\s*(\d+(?:\.\d+)*)[:\.]?\s*(\S.*\S)?\s*$')
_ALLCAPS_HEAD_RE = re.compile(r'^([A-Z][A-Z0-9 ,\-/&\'()]{5,80})\s*$')

_TEAE_DAYS_RE = re.compile(
    r'(\d{1,3})\s*(?:day|days|d)\b[^.]{0,60}?(?:after|following|post)\s+(?:the\s+)?'
    r'(?:last|final)\s+(?:dose|administration|treatment)',
    re.I)
_TEAE_DAYS_REV_RE = re.compile(
    r'(?:after|following|post)\s+(?:the\s+)?(?:last|final)\s+(?:dose|administration|treatment)'
    r'[^.]{0,60}?(\d{1,3})\s*(?:day|days|d)\b',
    re.I)
_WINDOW_RE = re.compile(r'[±+/-]\s*(\d{1,3})\s*(?:day|days|d)\b', re.I)
_VISIT_WIN_RE = re.compile(
    r'(?:visit\s+window|window\s+of|time\s*window)[^.]{0,60}?(\d{1,3})\s*(?:day|days|d)\b', re.I)


# ── 参数抽取器定义 ──────────────────────────────────────────────────────────
# 每项：key / 中文名 / 关键词（中英）/ 正则（可选）/ 说明
PARAM_SPECS = [
    {
        "key": "population_definitions",
        "label": "分析人群定义（ITT/FAS/PPS/安全集）",
        "keywords": ["intent-to-treat", "ITT", "full analysis set", "FAS", "per-protocol",
                     "PPS", "safety population", "safety set", "all treated",
                     "意向性治疗", "全分析集", "符合方案集", "安全性人群", "安全集"],
        "patterns": [
            re.compile(r'(?:ITT|intent[- ]to[- ]treat)[^.]{0,200}', re.I),
            re.compile(r'(?:FAS|full analysis set)[^.]{0,200}', re.I),
            re.compile(r'(?:PPS|per[- ]protocol set)[^.]{0,200}', re.I),
        ],
        "note": "对应 ADSL 分析集标志 ITTFL/FASFL/PPSFL/SAFFL 的口径来源",
    },
    {
        "key": "teae_window",
        "label": "TEAE 时间窗（治疗期发生不良事件窗口）",
        "keywords": ["treatment-emergent", "treatment emergent", "TEAE", "emergent period",
                     "last dose", "末次用药", "治疗期发生", "治疗中出现"],
        "patterns": [_TEAE_DAYS_RE, _TEAE_DAYS_REV_RE],
        "note": "典型口径：末次用药后 30 天；用于 TRTEMFL / EVLVSFL 等可评价期标志",
    },
    {
        "key": "baseline_rule",
        "label": "基线定义与基线记录选择规则",
        "keywords": ["baseline", "baseline definition", "last non-missing", "last observation",
                     "prior to", "before first dose", "基线", "基线定义", "首次给药前"],
        "patterns": [
            re.compile(r'baseline[^.]{0,200}', re.I),
            re.compile(r'last\s+non[- ]missing[^.]{0,120}', re.I),
        ],
        "note": "对应 ABLFL 唯一性 / BASE 取值口径",
    },
    {
        "key": "visit_window",
        "label": "访视时间窗（±N 天）",
        "keywords": ["visit window", "time window", "scheduled visit", "window",
                     "访视窗", "时间窗", "访视"],
        "patterns": [_VISIT_WIN_RE, _WINDOW_RE],
        "note": "对应 AVISIT / AVISITN 归窗与 ANL01FL 记录选择",
    },
    {
        "key": "missing_date_imputation",
        "label": "缺失/部分日期插补规则",
        "keywords": ["imputation", "impute", "missing date", "partial date", "worst case",
                     "插补", "缺失日期", "部分日期"],
        "patterns": [
            re.compile(r'imput\w*[^.]{0,160}', re.I),
            re.compile(r'missing\s+(?:or\s+partial\s+)?date[^.]{0,160}', re.I),
        ],
        "note": "AI-278 明确列为需要专用 AI Skill 的场景（date imputation）",
    },
    {
        "key": "treatment_arms",
        "label": "治疗组/给药方案配置",
        "keywords": ["treatment arm", "treatment group", "arm", "dose level", "randomiz",
                     "治疗组", "给药", "剂量组", "随机化"],
        "patterns": [
            re.compile(r'(?:treatment\s+arm|treatment\s+group)[^.]{0,200}', re.I),
            re.compile(r'randomi[sz]\w*[^.]{0,160}', re.I),
        ],
        "note": "对应 TRT01P/TRT01A/TRT01PN 与 TRTxxAN 配对",
    },
    {
        "key": "endpoint_definitions",
        "label": "终点定义（主要/次要疗效终点）",
        "keywords": ["primary endpoint", "secondary endpoint", "efficacy endpoint",
                     "overall survival", "progression-free", "ORR", "objective response",
                     "主要终点", "次要终点", "总生存", "无进展生存", "客观缓解"],
        "patterns": [
            re.compile(r'primary\s+endpoint[^.]{0,200}', re.I),
            re.compile(r'secondary\s+endpoint[^.]{0,200}', re.I),
        ],
        "note": "对应 ADTTE PARAMCD / ADRS 应答标准选择",
    },
]


# ── 语义分块 ────────────────────────────────────────────────────────────────
def _read_text(path):
    if not _SAFE_PATH_RE.match(path):
        raise ValueError("unsafe path: %s" % path)
    with open(path, 'r', encoding='utf-8', errors='replace') as fh:
        return fh.read()


def _detect_heading(line):
    """返回 (level, title) 或 None。level 越小层级越高。"""
    m = _MD_HEAD_RE.match(line)
    if m:
        return (len(m.group(1)), m.group(2).strip())
    m = _NUM_HEAD_RE.match(line)
    if m:
        num = m.group(1)
        return (num.count('.') + 2, ("%s %s" % (num, m.group(2))).strip())
    m = _SEC_HEAD_RE.match(line)
    if m:
        num = m.group(1)
        title = (m.group(2) or '').strip()
        return (num.count('.') + 2, ("Section %s %s" % (num, title)).strip())
    stripped = line.strip()
    if stripped and _ALLCAPS_HEAD_RE.match(stripped):
        return (2, stripped)
    return None


def chunk_document(path, text=None):
    """按标题层级把文档切成块。返回 blocks 列表。"""
    if text is None:
        text = _read_text(path)
    blocks = []
    stack = []          # [(level, title)]
    cur = None
    for raw in text.splitlines():
        line = raw.rstrip()
        hit = _detect_heading(line)
        if hit:
            level, title = hit
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, title))
            cur = {
                "doc": os.path.basename(path),
                "heading": title,
                "level": level,
                "path": " > ".join(t for _, t in stack),
                "lines": [],
            }
            blocks.append(cur)
            continue
        if cur is None:
            cur = {
                "doc": os.path.basename(path),
                "heading": "(preamble)",
                "level": 9,
                "path": "(preamble)",
                "lines": [],
            }
            blocks.append(cur)
        if line.strip():
            cur["lines"].append(line.strip())
    for i, b in enumerate(blocks):
        b["idx"] = i
        b["text"] = " ".join(b["lines"])
        b["char_len"] = len(b["text"])
    # 丢弃空块（无正文且非标题块）保留标题块以便命中标题级检索
    return blocks


# ── 检索 ────────────────────────────────────────────────────────────────────
def _terms(query):
    return [t for t in re.split(r'[\s,;]+', query.strip()) if len(t) >= 2]


def search(blocks, query, top=10):
    """标题级 + 内容级双层检索。返回命中的块（带 score）。"""
    terms = _terms(query)
    if not terms:
        return []
    out = []
    for b in blocks:
        head = (b.get("path", "") + " " + b.get("heading", "")).lower()
        body = b.get("text", "").lower()
        head_hit = sum(1 for t in terms if t.lower() in head)
        cont_hit = sum(1 for t in terms if t.lower() in body)
        if head_hit == 0 and cont_hit == 0:
            continue
        score = 0.5 * (head_hit / len(terms)) + 0.3 * (cont_hit / len(terms))
        out.append({
            "doc": b["doc"], "idx": b["idx"], "heading": b["heading"], "path": b["path"],
            "match_score": round(score, 4),
            "score_formula": SCORE_FORMULA,
            "snippet": _snippet(b.get("text", ""), terms),
        })
    out.sort(key=lambda x: -x["match_score"])
    return out[:top]


def _snippet(text, terms, width=220):
    low = text.lower()
    pos = -1
    for t in terms:
        p = low.find(t.lower())
        if p >= 0:
            pos = p
            break
    if pos < 0:
        return text[:width]
    start = max(0, pos - width // 3)
    return text[start:start + width]


# ── 参数抽取 ────────────────────────────────────────────────────────────────
def _score_block(spec, block):
    kws = spec["keywords"]
    head = (block.get("path", "") + " " + block.get("heading", "")).lower()
    body = block.get("text", "").lower()
    head_hits = [k for k in kws if k.lower() in head]
    cont_hits = [k for k in kws if k.lower() in body]
    pat_hits = []
    for pat in spec.get("patterns", []):
        m = pat.search(block.get("text", ""))
        if m:
            pat_hits.append(m.group(0)[:200])
    if not head_hits and not cont_hits and not pat_hits:
        return None
    score = (0.5 * (len(head_hits) / len(kws))
             + 0.3 * (len(cont_hits) / len(kws))
             + 0.2 * (1.0 if pat_hits else 0.0))
    return {
        "match_score": round(score, 4),
        "score_formula": SCORE_FORMULA,
        "score_disclaimer": SCORE_DISCLAIMER,
        "keywords_heading": head_hits,
        "keywords_content": cont_hits,
        "pattern_matches": pat_hits,
        "evidence": {
            "doc": block["doc"],
            "block_idx": block["idx"],
            "heading": block["heading"],
            "heading_path": block["path"],
            "snippet": _snippet(block.get("text", ""), kws[:3]),
        },
    }


def extract_params(blocks, only=None, max_evi=3):
    results = []
    for spec in PARAM_SPECS:
        if only and spec["key"] not in only:
            continue
        cands = []
        for b in blocks:
            c = _score_block(spec, b)
            if c:
                cands.append(c)
        cands.sort(key=lambda x: (-x["match_score"], x["evidence"]["block_idx"]))
        derived = _derive_value(spec["key"], cands)
        results.append({
            "param": spec["key"],
            "label": spec["label"],
            "note": spec["note"],
            "status": "PENDING",           # 🔴 只产候选，禁止自判
            "derived": derived,
            "candidate_count": len(cands),
            "evidence": [c["evidence"] for c in cands[:max_evi]],
            "top_match_score": cands[0]["match_score"] if cands else 0.0,
            "score_formula": SCORE_FORMULA,
            "score_disclaimer": SCORE_DISCLAIMER,
        })
    return results


def _derive_value(key, cands):
    """从候选文本里抽结构化取值（确定性正则，不臆造）。"""
    if not cands:
        return None
    texts = []
    for c in cands[:5]:
        texts.extend(c.get("pattern_matches", []))
    if key == "teae_window" and texts:
        for t in texts:
            m = re.search(r'(\d{1,3})\s*(?:day|days|d)\b', t, re.I)
            if m:
                return {"kind": "duration_days", "value": int(m.group(1)),
                        "raw": t, "basis": "regex teae days"}
        return {"kind": "text", "value": texts[0][:200], "basis": "snippet only"}
    if key == "visit_window" and texts:
        m = re.search(r'(\d{1,3})\s*(?:day|days|d)\b', texts[0], re.I)
        if m:
            return {"kind": "window_days", "value": int(m.group(1)),
                    "raw": texts[0][:200], "basis": "regex window"}
    first = texts[0] if texts else None
    if first:
        return {"kind": "text", "value": first[:200], "basis": "snippet only"}
    # 退化：取证据片段首句（不臆造数值）
    snip = cands[0]["evidence"]["snippet"]
    return {"kind": "text", "value": snip[:200], "basis": "snippet only (no pattern hit)"}


# ── 输出渲染 ────────────────────────────────────────────────────────────────
def render_index_md(blocks):
    lines = ["# Study Context Index — 语义分块索引", "",
             "- 生成时间: %s" % datetime.now().isoformat(timespec='seconds'),
             "- 块数: %d" % len(blocks), ""]
    lines.append("| # | 文档 | 层级 | 标题路径 | 字数 |")
    lines.append("|---|---|---|---|---|")
    for b in blocks:
        lines.append("| %d | %s | L%d | %s | %d |" % (
            b["idx"], b["doc"], b["level"], b["path"].replace('|', '/'), b["char_len"]))
    return "\n".join(lines)


def render_context_md(payload):
    lines = ["# Study Context — 派生参数候选（PENDING · 须人工裁决）", "",
             "- 生成时间: %s" % payload["_meta"]["generated_at"],
             "- 输入文档: %s" % ", ".join(payload["_meta"]["docs"]),
             "- ⚠️ %s" % SCORE_DISCLAIMER, ""]
    lines.append("| 参数 | 派生取值 | 匹配度 | 证据（文档 / 标题路径） |")
    lines.append("|---|---|---|---|")
    for r in payload["params"]:
        val = r["derived"]["value"] if r["derived"] else "—"
        evi = r["evidence"][0] if r["evidence"] else None
        evi_s = ("%s / %s" % (evi["doc"], evi["heading_path"])) if evi else "—"
        lines.append("| %s | %s | %s | %s |" % (
            r["param"], str(val)[:60].replace('|', '/'), r["top_match_score"],
            evi_s.replace('|', '/')))
    lines += ["", "## 证据明细", ""]
    for r in payload["params"]:
        if not r["evidence"]:
            continue
        lines.append("### %s（%s）" % (r["param"], r["label"]))
        for e in r["evidence"]:
            lines.append("- **%s** › %s" % (e["doc"], e["heading_path"]))
            lines.append("  > %s" % e["snippet"].replace('\n', ' ')[:300])
    return "\n".join(lines)


def emit_spec_params(payload):
    """产出可被 spec_drive 消费的候选规格参数（人工裁决后才可并入 spec）。"""
    out = {
        "_meta": {
            "schema": SCHEMA,
            "generated_at": payload["_meta"]["generated_at"],
            "source_docs": payload["_meta"]["docs"],
            "status": "PENDING",
            "note": "候选参数，未经人工裁决不得直接用于 --derive",
        },
        "candidates": [],
    }
    for r in payload["params"]:
        if not r["derived"]:
            continue
        out["candidates"].append({
            "param": r["param"],
            "value": r["derived"]["value"],
            "kind": r["derived"]["kind"],
            "match_score": r["top_match_score"],
            "evidence_ref": r["evidence"][0]["heading_path"] if r["evidence"] else None,
        })
    return out


# ── CLI ─────────────────────────────────────────────────────────────────────
def main(argv=None):
    ap = argparse.ArgumentParser(
        description="研究上下文准备：Protocol/SAP 语义分块 + 检索 + 派生参数抽取（K5 · AI-278）")
    ap.add_argument("--docs", nargs='+', required=True,
                    help="Protocol / SAP 文本文件（.md / .txt）")
    ap.add_argument("--emit-index", action="store_true", help="导出语义分块索引")
    ap.add_argument("--search", help="关键词检索（标题级 + 内容级）")
    ap.add_argument("--extract", action="store_true", help="抽取派生参数候选（带证据）")
    ap.add_argument("--params", help="只抽指定参数（逗号分隔，key 见 PARAM_SPECS）")
    ap.add_argument("--emit-spec-params", action="store_true",
                    help="产出 spec_drive 可消费的候选规格参数（PENDING）")
    ap.add_argument("--out", help="输出路径；.md 结尾输出人读 Markdown")
    ap.add_argument("--top", type=int, default=10, help="检索返回条数（默认 10）")
    args = ap.parse_args(argv)

    blocks = []
    for d in args.docs:
        blocks.extend(chunk_document(d))
    payload = {
        "_meta": {
            "schema": SCHEMA,
            "generated_at": datetime.now().isoformat(timespec='seconds'),
            "docs": [os.path.basename(d) for d in args.docs],
            "blocks": len(blocks),
            "network": "none",
            "score_formula": SCORE_FORMULA,
            "score_disclaimer": SCORE_DISCLAIMER,
        }
    }

    if args.emit_index:
        payload["index"] = [{k: b[k] for k in
                             ("idx", "doc", "level", "heading", "path", "char_len")}
                            for b in blocks]
    if args.search:
        payload["search"] = {"query": args.search, "hits": search(blocks, args.search, args.top)}
    if args.extract or args.emit_spec_params:
        only = set(x.strip() for x in args.params.split(',')) if args.params else None
        payload["params"] = extract_params(blocks, only=only)
    if args.emit_spec_params:
        payload["spec_candidates"] = emit_spec_params(payload)

    if args.out:
        if args.out.lower().endswith(".md"):
            if args.extract:
                body = render_context_md(payload)
            else:
                body = render_index_md(blocks)
        else:
            body = json.dumps(payload, ensure_ascii=False, indent=2)
        out_dir = os.path.dirname(os.path.abspath(args.out))
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, 'w', encoding='utf-8') as fh:
            fh.write(body)
        print("WROTE: %s" % args.out)
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
