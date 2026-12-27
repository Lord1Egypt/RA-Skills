#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""省Token对话 · 离线对话上下文瘦身内核（第 8–11 步共用）。

纪律：
- 原文件只读；所有输出另存 results/。
- 真分词 tiktoken cl100k_base；白名单逐字定位自真解析产物，不凭记忆写。
- 只省给模型看的输入；人的意图原文不动；落笔或续写现取完整原件。
- 沙箱安全建目录：if not p.exists(): p.mkdir(parents=True)
"""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import re
from dataclasses import dataclass, asdict

import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")

PURPOSE_BOUNDARY = (
    "用途边界｜只省给模型看的对话历史输入；人的意图原文不动；"
    "落笔或续写现取完整原件并照样校验；上下文不足按指针补读。"
)
AGENT_CONTRACT = (
    "机器约定｜定位读本件与行号指针；缺原文按指针回原件补读；"
    "改完跑等价校验；禁用场景直通全量。"
)

DECIDE = re.compile(r"(就这么定|拍板|决定了|最终选|定序|口径以此为准|定稿|采纳|已定|确定＝|定为|统一为)")
TODO = re.compile(r"(待办|未决|下一步|等老板|回头聊|稍后|下次|还没做|待拍板|待核|另行单列|等.*再)")
REJECT = re.compile(r"(收回|否了|推翻|不采纳|改回|作废|纠偏|不再|上一版.*作废)")

# 闸5 禁用场景：仅真密钥字面值（长串赋值/Bearer）直通全量原件；提及变量名不误拦
CREDENTIAL = re.compile(
    r"(?:(?:api[_-]?key|secret[_-]?key|private[_-]?key|access[_-]?token|password)\s*[:=]\s*['\"]?"
    r"(?:sk-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|[A-Za-z0-9._+/=-]{24,})"
    r"|Bearer\s+[A-Za-z0-9._-]{24,})",
    re.I,
)

TABLE_LINE = re.compile(r"^\s*\|.*\|\s*$")
CODE_FENCE = re.compile(r"^\s*(```|~~~)")
LIST_LINE = re.compile(r"^\s*(?:[-*+]|\d+[.、)])\s+")
HEADING = re.compile(r"^\s*#{1,6}\s+")


def ensure_dir(p: pathlib.Path):
    if not p.exists():
        p.mkdir(parents=True)


def ntok(s: str) -> int:
    return len(ENC.encode(s, disallowed_special=()))


def md5_of(path: pathlib.Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


@dataclass
class Block:
    idx: int
    start: int  # 1-based line number
    end: int
    kind: str  # heading / para / list / table / code / quote
    text: str
    score: float = 0.0
    kept: bool = False
    reason: str = ""


def parse_blocks(lines: list[str]) -> list[Block]:
    """按 Markdown/转录语义块解析，逐块记录 1-based 行号，保证块级闭包。"""
    blocks: list[Block] = []
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        start = i
        if CODE_FENCE.match(ln):
            fence = ln.strip()[:3]
            j = i + 1
            while j < n and not lines[j].strip().startswith(fence):
                j += 1
            j = min(j + 1, n)
            kind = "code"
        elif TABLE_LINE.match(ln):
            j = i + 1
            while j < n and TABLE_LINE.match(lines[j]):
                j += 1
            kind = "table"
        elif HEADING.match(ln):
            j = i + 1
            kind = "heading"
        elif ln.lstrip().startswith(">"):
            j = i + 1
            while j < n and lines[j].lstrip().startswith(">"):
                j += 1
            kind = "quote"
        elif LIST_LINE.match(ln):
            j = i + 1
            while j < n and (LIST_LINE.match(lines[j]) or (lines[j].startswith("  ") and lines[j].strip())):
                j += 1
            kind = "list"
        else:
            j = i + 1
            while j < n and lines[j].strip() and not (
                HEADING.match(lines[j]) or CODE_FENCE.match(lines[j]) or TABLE_LINE.match(lines[j])
                or LIST_LINE.match(lines[j]) or lines[j].lstrip().startswith(">")
            ):
                j += 1
            kind = "para"
            # 真 bug 修复⑧：超长无结构块（JSON 回包/工具日志）按 8 行分组切片，避免整块全保或全裁
            if kind == "para" and j - start > 12:
                for s0 in range(start, j, 8):
                    e0 = min(s0 + 8, j)
                    blocks.append(Block(len(blocks) + 1, s0 + 1, e0, "para_seg", "\n".join(lines[s0:e0])))
                i = j
                continue
        text = "\n".join(lines[start:j])
        blocks.append(Block(len(blocks) + 1, start + 1, j, kind, text))
        i = j
    return blocks


def extract_anchors(blocks: list[Block]) -> dict[str, list[dict]]:
    """从真解析产物抽三栏锚点，逐条带行号（继承底包差异化并补指针）。"""
    out: dict[str, list[dict]] = {"决策": [], "待办": [], "曾否": []}
    for b in blocks:
        for k, ln in enumerate(b.text.splitlines()):
            s = ln.strip()
            if not s or (s.startswith("|") and s.endswith("|") and set(s) <= set("|- :")):
                continue
            line_no = b.start + k
            if DECIDE.search(s):
                out["决策"].append({"line": line_no, "text": s[:180], "block": b.idx})
            elif TODO.search(s):
                out["待办"].append({"line": line_no, "text": s[:180], "block": b.idx})
            elif REJECT.search(s):
                out["曾否"].append({"line": line_no, "text": s[:180], "block": b.idx})
    return out


def extract_whitelist(blocks: list[Block], keywords: list[str], max_items: int = 24) -> list[dict]:
    """白名单一律从真解析产物摘，逐字可定位：命中问题关键词的决策/待办/曾否/专名行。"""
    kws = [k.lower() for k in keywords if len(k) >= 2]
    cands: list[dict] = []
    for b in blocks:
        for k, ln in enumerate(b.text.splitlines()):
            s = ln.strip()
            if not s or len(s) < 8:
                continue
            low = s.lower()
            hit = sum(1 for kw in kws if kw in low)
            anchored = bool(DECIDE.search(s) or TODO.search(s) or REJECT.search(s))
            if hit >= 1 or anchored:
                cands.append({
                    "line": b.start + k,
                    "block": b.idx,
                    "hits": hit,
                    "anchored": anchored,
                    "literal": s[:48],  # 逐字子串，核对时用
                })
    # 真 bug 修复③：问题命中优先于纯锚点，避免把无关锚点塞进白名单拖高保留量
    cands.sort(key=lambda c: (-(c["hits"] * 3 + int(c["anchored"])), c["line"]))
    picked = sorted(cands[:max_items], key=lambda c: c["line"])
    return picked


def stable_prefix(question: str, doc_label: str) -> str:
    """稳定前缀：不含动态会话内容，逐字节可复用，保证缓存命中区间可核。"""
    return (
        "# 对话上下文瘦身件\n"
        f"稳定前缀｜材料：{doc_label}\n"
        f"{PURPOSE_BOUNDARY}\n"
        f"{AGENT_CONTRACT}\n"
    )


def slim_chat(
    source_text: str,
    question: str,
    keywords: list[str],
    doc_label: str = "对话记录",
    whitelist: list[dict] | None = None,
    keep_recent: int = 3,
    threshold: float = 3.0,
) -> dict:
    """主引擎：稳定前缀＋按意图块级取段＋三栏锚点＋交接简报＋保真补读＋差异清单。"""
    lines = source_text.splitlines()
    blocks = parse_blocks(lines)
    anchors = extract_anchors(blocks)
    if whitelist is None:
        # 真 bug 修复⑨：白名单按块规模动态定量，小件不因 24 条白名单被迫全保
        whitelist = extract_whitelist(blocks, keywords, max_items=min(24, max(4, len(blocks) // 4)))

    def _passthrough(reason: str, kind: str) -> dict:
        prefix = stable_prefix(question, doc_label)
        text = prefix + "\n## 会话正文（全量直通）\n" + source_text + "\n"
        ft, st = ntok(source_text), ntok(text)
        return {
            "bypass": True, "bypass_kind": kind, "bypass_reason": reason,
            "question": question, "doc_label": doc_label, "slim_text": text,
            "stable_prefix": prefix, "cache_prefix_tokens": ntok(prefix),
            "cache_prefix_share": 100.0 * ntok(prefix) / st if st else 0.0,
            "full_tokens": ft, "slim_tokens": st,
            "saving_pct": 100.0 * (ft - st) / ft if ft else 0.0,
            "whitelist_total": len(whitelist), "whitelist_hits": len(whitelist),
            "retention_pct": 100.0, "misses": [],
            "struct_errors": 0, "ptr_errors": 0, "anchor_errors": 0, "order_errors": 0,
            "blocks_total": len(blocks), "blocks_kept": len(blocks), "blocks_dropped": 0,
            "kept_lines": list(range(1, len(lines) + 1)),
            "anchors": anchors, "kept_anchors": anchors,
            "whitelist": whitelist, "blocks": [asdict(b) for b in blocks],
        }

    # 闸5：禁用场景直通全量原件
    if CREDENTIAL.search(source_text):
        return _passthrough("闸5：含真凭据字面值，直通全量原件", "credential")
    # 小件全文皆相关：合法零省幅，不叠三栏与简报造成负省幅
    if ntok(source_text) < 1500:
        return _passthrough("小件全文皆相关，直通全量原件（合法零省幅）", "small_all_relevant")

    kws = [k.lower() for k in keywords if len(k) >= 2]
    wl_lines = {w["line"] for w in whitelist}
    anchor_lines = {a["line"] for lst in anchors.values() for a in lst}
    tail_start = max(0, len(blocks) - keep_recent)

    # 真 bug 修复①：按块的文档频率自动降权超泛词（DF>55% 的词几乎无区分力）
    nblocks = max(1, len(blocks))
    kw_weight = {kw: (0.2 if sum(1 for b in blocks if kw in b.text.lower()) / nblocks > 0.55 else 1.0) for kw in kws}

    for b in blocks:
        kw_idf = 0.0
        for k, ln in enumerate(b.text.splitlines()):
            low = ln.lower()
            kw_idf += sum(kw_weight[kw] for kw in kws if kw in low)
        wl_hits = sum(1 for ln in range(b.start, b.end + 1) if ln in wl_lines)
        an_hits = sum(1 for ln in range(b.start, b.end + 1) if ln in anchor_lines and ln not in wl_lines)
        recency = 1.5 if b.idx - 1 >= tail_start else 0.0
        b.score = 3.0 * wl_hits + 1.2 * kw_idf + 0.6 * an_hits + recency
        if b.kind == "heading":
            b.score += 0.5
        if wl_hits or b.score >= threshold or b.idx - 1 >= tail_start:
            b.kept = True
            b.reason = "白名单命中" if wl_hits else ("最近轮次" if recency else "问题命中")
        else:
            b.kept = False
            b.reason = "低相关裁剪"

    # 保真补读闭环 C：白名单逐字核对，缺项自动回原件补入所在块，复测至 100%
    for _ in range(3):
        kept_lines = {ln for b in blocks if b.kept for ln in range(b.start, b.end + 1)}
        missing = [w for w in whitelist if w["line"] not in kept_lines]
        if not missing:
            break
        for w in missing:
            for b in blocks:
                if b.start <= w["line"] <= b.end:
                    b.kept = True
                    b.reason = "保真补读"
                    break

    kept_blocks = [b for b in blocks if b.kept]
    dropped_blocks = [b for b in blocks if not b.kept]

    # 真 bug 修复④：三栏锚点保留全量决策/待办/曾否（各条带原件行号指针），一条不丢
    kept_lines = {ln for b in kept_blocks for ln in range(b.start, b.end + 1)}
    kept_anchors = anchors

    def fmt_anchor(items: list[dict]) -> str:
        return "\n".join(f"- [L{a['line']}] {a['text']}" for a in items) if items else "- （无）"

    # 行动交接简报（只写行动必需状态，不写完整纪要）
    brief = (
        "## 行动交接简报\n"
        f"当前问题｜{question}\n"
        f"已定结论 {len(kept_anchors['决策'])} 条｜待办与未决 {len(kept_anchors['待办'])} 条｜曾否痕迹 {len(kept_anchors['曾否'])} 条\n"
        "恢复提示｜下列正文按原文行序排列，附 [L行号] 指针；需要完整上下文时按指针现取完整原件。\n"
    )

    # 真 bug 修复②：整块行都已进三栏锚点时，正文只留指针，避免同一句付两次 token
    anchor_kept_lines = {a["line"] for lst in kept_anchors.values() for a in lst}
    body_parts = []
    full_text_blocks: list[Block] = []
    for b in kept_blocks:
        if all(ln in anchor_kept_lines for ln in range(b.start, b.end + 1)):
            body_parts.append(f"[L{b.start}-L{b.end}|{b.kind}] 本块全部行已列于三栏锚点，按行号回原件逐字取回。")
        else:
            body_parts.append(f"[L{b.start}-L{b.end}|{b.kind}]")
            body_parts.append(b.text)
            full_text_blocks.append(b)
    body = "\n".join(body_parts).strip() + "\n"

    # 差异清单：省略行段与还原方法
    if dropped_blocks:
        ranges = "; ".join(f"L{b.start}-L{b.end}({b.kind})" for b in dropped_blocks)
        diff = (
            "## 差异清单\n"
            f"已省略块 {len(dropped_blocks)} 个：{ranges}\n"
            "未覆盖依赖｜本件按当前问题取段；涉及省略段的事实、数值与约束须按指针回原件补读。\n"
            "还原方法｜按行号直接读取原文件对应行段，逐字还原。\n"
        )
    else:
        diff = "## 差异清单\n无省略块（全文皆相关，直通）。\n"

    prefix = stable_prefix(question, doc_label)
    slim_text = prefix + "\n" + brief + "\n## 三栏锚点\n" + (
        "### 已定结论\n" + fmt_anchor(kept_anchors["决策"]) + "\n"
        "### 待办与未决\n" + fmt_anchor(kept_anchors["待办"]) + "\n"
        "### 曾否痕迹\n" + fmt_anchor(kept_anchors["曾否"]) + "\n"
    ) + "\n## 保留会话正文（原文行序＋指针）\n" + body + "\n" + diff

    # 四样量法
    full_tokens = ntok(source_text)
    slim_tokens = ntok(slim_text)
    # 关键信息保留率：白名单字面是否在瘦身件逐字出现（含三栏/正文）
    hits = [w for w in whitelist if w["literal"] in slim_text]
    misses = [w["literal"] for w in whitelist if w["literal"] not in slim_text]
    retention = 100.0 * len(hits) / len(whitelist) if whitelist else 100.0

    # 结构等价错增量：行序单调、三栏锚点逐条可在原件逐字定位、指针逐字回溯
    ptr_errors = 0
    for b in full_text_blocks:
        seg = "\n".join(lines[b.start - 1 : b.end])
        if seg not in slim_text:
            ptr_errors += 1
    anchor_errors = sum(
        1 for k, v in kept_anchors.items() for a in v
        if lines[a["line"] - 1].strip()[:180] != a["text"]
    )
    order_errors = sum(1 for i in range(1, len(kept_blocks)) if kept_blocks[i].start <= kept_blocks[i - 1].end)
    struct_errors = ptr_errors + anchor_errors + order_errors

    cache_prefix_tokens = ntok(prefix)
    # 闸4 超错/低效保守回退：省幅不足 5%，叠三栏反而多花 token，保守直通全量
    if full_tokens and 100.0 * (full_tokens - slim_tokens) / full_tokens < 5.0:
        return _passthrough("全文皆相关（省幅<5%），保守回退全量原件（合法零省幅）", "small_all_relevant")
    return {
        "bypass": False,
        "question": question,
        "doc_label": doc_label,
        "slim_text": slim_text,
        "stable_prefix": prefix,
        "cache_prefix_tokens": cache_prefix_tokens,
        "cache_prefix_share": 100.0 * cache_prefix_tokens / slim_tokens if slim_tokens else 0.0,
        "full_tokens": full_tokens,
        "slim_tokens": slim_tokens,
        "saving_pct": 100.0 * (full_tokens - slim_tokens) / full_tokens if full_tokens else 0.0,
        "whitelist_total": len(whitelist),
        "whitelist_hits": len(hits),
        "retention_pct": retention,
        "misses": misses,
        "struct_errors": struct_errors,
        "ptr_errors": ptr_errors,
        "anchor_errors": anchor_errors,
        "order_errors": order_errors,
        "blocks_total": len(blocks),
        "blocks_kept": len(kept_blocks),
        "blocks_dropped": len(dropped_blocks),
        "kept_lines": sorted(kept_lines),
        "anchors": anchors,
        "kept_anchors": kept_anchors,
        "whitelist": whitelist,
        "blocks": [asdict(b) for b in blocks],
    }


# ============================================================================
# 四项可加能力（竞品四查第七段回填，2026-12-27）
# 纪律：全部为独立新增接口，不改 slim_chat() 既有输出与真值源；原件只读。
# ============================================================================

REF_WINDOW_TOKENS = 128000  # 仅作占用诊断分母的参考窗口，非硬上限
ROLE_LINE = re.compile(
    r"^\s*(?:\[?(?:用户|老板|助手|AI|系统|User|Human|Assistant|System)[\]】]?\s*[:：]|role\s*[:=])",
    re.I,
)


def scan_chat(
    source_text: str,
    question: str = "",
    doc_label: str = "对话记录",
    window_tokens: int = REF_WINDOW_TOKENS,
) -> dict:
    """可加项 1｜占用诊断与压缩时机建议：只读、不常驻、只出建议不改会话。"""
    lines = source_text.splitlines()
    blocks = parse_blocks(lines)
    anchors = extract_anchors(blocks)
    total_tokens = ntok(source_text)
    share = round(100.0 * total_tokens / window_tokens, 3) if window_tokens else 0.0

    roles: dict[str, int] = {}
    for ln in lines:
        m = ROLE_LINE.match(ln)
        if m:
            role = re.split(r"[:：=]", m.group(0))[0].strip(" []【】")
            roles[role] = roles.get(role, 0) + 1
    labeled = sum(roles.values())
    role_share = ({k: round(100.0 * v / labeled, 2) for k, v in roles.items()}
                  if labeled else {"未标注": 100.0})

    stripped = [s.strip() for s in lines if len(s.strip()) >= 8]
    repeats = len(stripped) - len(set(stripped))
    repeat_ratio = round(100.0 * repeats / len(stripped), 2) if stripped else 0.0
    anchor_total = sum(len(v) for v in anchors.values())
    anchor_density = round(100.0 * anchor_total / max(1, len(blocks)), 2)

    risk_items = []
    if CREDENTIAL.search(source_text):
        risk_items.append("闸5：含真凭据字面值，须直通全量原件、禁止压缩")
    if total_tokens < 1500:
        risk_items.append("小件全文皆相关，压缩只会叠开销（合法零省幅）")
    if not labeled:
        risk_items.append("原文无角色标注，角色占比按「未标注」计，不臆测轮次")

    if CREDENTIAL.search(source_text):
        recommendation, reason = "禁用直通", "含真凭据字面值，按闸5直通全量原件"
    elif total_tokens < 1500 or (share < 20.0 and repeat_ratio < 10.0 and len(blocks) < 60):
        recommendation, reason = "暂不压缩", "窗口占比与重复度均低，或全文皆相关，压缩收益不足"
    else:
        triggers = []
        if share >= 20.0:
            triggers.append("历史输入占参考窗口 %.2f%%（≥20%%）" % share)
        if repeat_ratio >= 10.0:
            triggers.append("重复行长句占比 %.2f%%（≥10%%）" % repeat_ratio)
        if len(blocks) >= 60:
            triggers.append("语义块 %d 个（≥60）" % len(blocks))
        recommendation = "建议压缩"
        reason = "命中占用信号：" + "；".join(triggers) + "；建议先 dry_run_preview 只读预览再确认"

    return {
        "capability": "scan_chat",
        "readonly": True,
        "doc_label": doc_label,
        "question": question,
        "window_tokens_ref": window_tokens,
        "input_tokens": total_tokens,
        "window_share_pct": share,
        "lines": len(lines),
        "blocks": len(blocks),
        "role_lines": labeled,
        "role_share_pct": role_share,
        "repeat_line_ratio_pct": repeat_ratio,
        "anchor_counts": {k: len(v) for k, v in anchors.items()},
        "anchor_density_per_100_blocks": anchor_density,
        "recommendation": recommendation,
        "reason": reason,
        "risk_items": risk_items,
    }


def dry_run_preview(
    source_text: str,
    question: str,
    keywords: list[str],
    doc_label: str = "对话记录",
    **slim_kwargs,
) -> dict:
    """可加项 2｜scan＋slim 两段干跑预览：只读估算＋确认块，原件 MD5 前后一致。"""
    before = hashlib.md5(source_text.encode("utf-8")).hexdigest()
    scan = scan_chat(source_text, question, doc_label)
    est = slim_chat(source_text, question, keywords, doc_label, **slim_kwargs)
    after = hashlib.md5(source_text.encode("utf-8")).hexdigest()
    dropped_ranges = [f"L{b['start']}-L{b['end']}({b['kind']})"
                      for b in est["blocks"] if not b["kept"]]
    anchors = est["kept_anchors"]
    confirm_block = (
        "## 干跑确认块（只读预览，未写回原件）\n"
        f"原件 MD5：{before}（预览前后一致：{before == after}）\n"
        f"扫描建议：{scan['recommendation']}｜{scan['reason']}\n"
        f"预计省幅：{est['saving_pct']:.2f}%（{est['full_tokens']} → {est['slim_tokens']} token）\n"
        f"拟保留 {est['blocks_kept']}/{est['blocks_total']} 块，拟省略 {est['blocks_dropped']} 块："
        + ("; ".join(dropped_ranges[:20]) + ("…" if len(dropped_ranges) > 20 else "")
           if dropped_ranges else "无") + "\n"
        f"三栏锚点零丢｜决策 {len(anchors['决策'])} 条、待办 {len(anchors['待办'])} 条、曾否 {len(anchors['曾否'])} 条\n"
        "确认后方可执行 slim_chat 产出瘦身件；原件只读，落笔或续写前现取完整原件。\n"
    )
    return {
        "capability": "dry_run_preview",
        "readonly": True,
        "source_md5": before,
        "after_md5": after,
        "source_unchanged": before == after,
        "scan": scan,
        "estimated_saving_pct": est["saving_pct"],
        "estimated_retention_pct": est["retention_pct"],
        "estimated_struct_errors": est["struct_errors"],
        "dropped_ranges": dropped_ranges,
        "preview_head": est["slim_text"][:1200],
        "confirm_block": confirm_block,
    }


def make_handoff_card(result: dict) -> str:
    """可加项 3｜续接卡三字段：停在哪／下一步读哪个行号／未覆盖依赖；不覆写历史事实。"""
    kept = result.get("kept_lines", [])
    anchors = result.get("kept_anchors", {})
    dropped = [b for b in result.get("blocks", []) if not b.get("kept")]
    dropped_ranges = "; ".join(f"L{b['start']}-L{b['end']}({b['kind']})" for b in dropped[:20]) or "无"
    anchor_lines = sorted({a["line"] for lst in anchors.values() for a in lst})
    anchor_ptr = ", ".join(f"L{n}" for n in anchor_lines[:20]) + ("…" if len(anchor_lines) > 20 else "")
    return (
        "## 续接卡（只读补读，不覆写历史事实）\n"
        f"- 停在哪｜当前问题：{result.get('question', '')}；已产出瘦身件（{result.get('blocks_kept', 0)}"
        f"/{result.get('blocks_total', 0)} 块保留、{result.get('saving_pct', 0):.2f}% 省幅），"
        "尚未落笔或续写；人的意图描述原文不动。\n"
        f"- 下一步读哪个行号｜先按三栏锚点指针 [{anchor_ptr or '无'}] 核对已定结论/待办/曾否；"
        "正文保留行按 [L行号] 逐字回溯；省略段按差异清单行号现取完整原件，落笔前现取完整原件并照样校验。\n"
        f"- 未覆盖依赖｜省略块 {dropped_ranges} 中的事实、数值与约束未进入瘦身件，须按行号补读；"
        "涉及凭据或禁用场景时直通全量原件。\n"
    )


def snapshot_manifest(
    source_path: pathlib.Path,
    result: dict,
    out_dir: pathlib.Path,
    slim_path: pathlib.Path | None = None,
) -> dict:
    """可加项 4｜压缩前存档快照清单：原件 MD5＋行号映射＋瘦身件 MD5，原件只读。"""
    src = pathlib.Path(source_path)
    out = pathlib.Path(out_dir)
    ensure_dir(out)
    raw = src.read_bytes()
    src_md5 = hashlib.md5(raw).hexdigest()
    slim_text = result["slim_text"]
    slim_md5 = hashlib.md5(slim_text.encode("utf-8")).hexdigest()
    if slim_path is not None and pathlib.Path(slim_path).exists():
        file_md5 = hashlib.md5(pathlib.Path(slim_path).read_bytes()).hexdigest()
        assert file_md5 == slim_md5, "瘦身件与结果文本 MD5 不一致：%s != %s" % (file_md5, slim_md5)
    dropped_ranges = [{"start": b["start"], "end": b["end"], "kind": b["kind"]}
                      for b in result.get("blocks", []) if not b.get("kept")]
    anchors = {k: [a["line"] for a in v] for k, v in result.get("kept_anchors", {}).items()}
    manifest = {
        "capability": "snapshot_manifest",
        "source_path": str(src),
        "source_md5": src_md5,
        "source_lines": len(raw.decode("utf-8").splitlines()),
        "source_readonly": True,
        "slim_md5": slim_md5,
        "slim_path": str(slim_path) if slim_path is not None else "",
        "slim_tokens": result.get("slim_tokens"),
        "full_tokens": result.get("full_tokens"),
        "saving_pct": result.get("saving_pct"),
        "line_map": {
            "kept_lines": result.get("kept_lines", []),
            "dropped_ranges": dropped_ranges,
            "anchors": anchors,
        },
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    target = out / "snapshot_manifest.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(target)
    return manifest
