#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-113 省Token调研 · 老件四段＋新法补齐（本地只读、零联网、零重依赖）。

四段：转换（统一「主题段落块」）→ 压缩（主题抽句去重与限量）→ 领域过滤（样板文字/过短/零命中/跨文件重复）→ 可验收报告
新法：四层计量（tiktoken 真计数主指标）、保真闸与保守直通、
      多轮重复发送去重缓存、一次投入蒸馏本地复用。
"""
from __future__ import annotations
import hashlib
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
NUM_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:%|元|万元|亿|kg|吨|mm|cm|m|km|小时|天|年|条|次|人|家|份|percent|tokens?|字符)|(?<![\w.])\d{2,}(?![\w.])")
URL_RE = re.compile(r"https?://[^\s|>）)，。]+")
SENT_SPLIT = re.compile(r"(?<=[。！？.!?；;])\s*|[\n]+")

BOILERPLATE = (
    "版权所有", "免责声明", "登录注册", "扫码关注", "订阅", "cookie", "广告",
    "all rights reserved", "cookie policy", "subscribe", "sign up", "terms of use",
    "privacy policy", "copyright", "disclaimer", "©",
)


def text_tokens(s: str) -> int:
    return len(ENC.encode(str(s or "")))


def norm(s) -> str:
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def terms(topic: str) -> list[str]:
    q = norm(topic)
    parts = [t for t in re.split(r"[\s,，、/|]+", q) if t]
    out: list[str] = []
    for p in parts:
        if len(p) > 6 and re.search(r"[\u4e00-\u9fff]", p):
            out.extend(p[i:i + 2] for i in range(len(p) - 1))
        else:
            out.append(p)
    return list(dict.fromkeys(out))


def overlap(text: str, qs: list[str]) -> int:
    t = norm(text).lower()
    return sum(1 for q in qs if q.lower() in t)


def is_boilerplate(s: str) -> bool:
    low = norm(s).lower()
    return any(k in low for k in BOILERPLATE)


def sentences(s: str) -> list[str]:
    return [x.strip() for x in SENT_SPLIT.split(norm(s)) if x.strip()]


def clip_body(s: str, qs: list[str], cap: int) -> str:
    """句子级主题抽句＋限量；保留命中主题或关键数字的句子，不裁断数字/URL。"""
    ss = sentences(s)
    if not ss:
        return ""
    scored = [(overlap(x, qs) + (3 if NUM_RE.search(x) or URL_RE.search(x) else 0), i, x)
              for i, x in enumerate(ss)]
    picked = []
    used = 0
    for score, i, x in sorted(scored, key=lambda z: (-z[0], z[1])):
        if used + len(x) > cap and picked:
            continue
        picked.append((i, x))
        used += len(x)
        if used >= cap:
            break
    return "".join(x for _, x in sorted(picked, key=lambda z: z[0]))


class DocParser(HTMLParser):
    """标准库剥标签：只取 h1-h6 小节与正文文本，忽略 script/style 与外联。"""

    def __init__(self):
        super().__init__()
        self.blocks: list[dict] = []
        self.section = ""
        self.buf: list[str] = []
        self.skip = 0
        self.in_head = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.in_head = True
            self.buf = []
        elif tag in ("p", "li", "div", "br"):
            self._flush()

    def handle_data(self, data):
        if not self.skip:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            t = "".join(self.buf).strip()
            if t:
                self.section = t
            self.in_head = False
            self.buf = []
        elif tag in ("p", "li", "div"):
            self._flush()

    def _flush(self):
        t = "".join(self.buf).strip()
        self.buf = []
        if t:
            self.blocks.append({"source": "html", "section": self.section, "body": t})

    def close(self):
        self._flush()
        super().close()


def convert(path: Path) -> list[dict]:
    """第 ① 段：本地 md/txt/html/json → 统一「主题段落块」（来源文件、小节标题、正文）。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    ext = path.suffix.lower()
    raw: list[dict] = []
    if ext in {".html", ".htm"}:
        p = DocParser()
        p.feed(text)
        p.close()
        raw = p.blocks
    elif ext == ".json":
        data = json.loads(text)
        items = data.get("sections") or data.get("blocks") or data.get("results") or data if isinstance(data, dict) else data
        if isinstance(items, dict):
            items = [items]
        for it in items or []:
            if isinstance(it, str):
                raw.append({"source": "json", "section": "", "body": it})
            elif isinstance(it, dict):
                raw.append({"source": norm(it.get("source") or "json"),
                            "section": norm(it.get("section") or it.get("title") or ""),
                            "body": norm(it.get("body") or it.get("text") or it.get("snippet") or "")})
    else:
        section = ""
        buf: list[str] = []
        for line in text.splitlines() + [""]:
            s = line.strip()
            if ext == ".md" and s.startswith("#"):
                if buf:
                    raw.append({"source": "md", "section": section, "body": " ".join(buf)})
                    buf = []
                section = s.lstrip("#").strip()
            elif not s:
                if buf:
                    raw.append({"source": ext.lstrip("."), "section": section, "body": " ".join(buf)})
                    buf = []
            else:
                buf.append(s)
    out = []
    for i, r in enumerate(raw, 1):
        body = norm(r.get("body"))
        if body:
            out.append({"index": i, "source": norm(r.get("source") or ext.lstrip(".")),
                        "section": norm(r.get("section")), "body": body})
    return out


def render(blocks: list[dict]) -> str:
    """送模型的统一主题段落块文本（转换本身不省 token，只统一格式）。"""
    return "\n".join(
        f"[{b.get('index', i)}] 来源：{b['source']}｜小节：{b.get('section', '')}｜正文：{b['body']}"
        for i, b in enumerate(blocks, 1)
    )


def filter_rows(blocks: list[dict], topic: str, top: int, max_chars: int, min_chars: int,
                enable_domain: bool = True) -> dict:
    """第 ②③ 段：样板文字/过短/零命中/跨文件重复剔除＋主题抽句压缩与限量，逐条写原因。"""
    qs = terms(topic)
    kept, dropped, seen = [], [], {}
    for b in blocks:
        body = b["body"]
        rec = {"index": b["index"], "source": b["source"], "section": b.get("section", "")}
        if enable_domain:
            if is_boilerplate(body):
                rec.update(dropped=True, reason="boilerplate"); dropped.append(rec); continue
            h = hashlib.sha256(norm(body).lower().encode("utf-8")).hexdigest()
            if h in seen:
                rec.update(dropped=True, reason="duplicate_section:first=" + str(seen[h]))
                dropped.append(rec); continue
            seen[h] = b["index"]
            if len(body) < min_chars:
                rec.update(dropped=True, reason="short_section"); dropped.append(rec); continue
        hits = overlap(body + " " + b.get("section", ""), qs) if qs else None
        if enable_domain and qs and hits < 1:
            rec.update(dropped=True, reason="off_topic"); dropped.append(rec); continue
        short = clip_body(body, qs, max_chars)
        if not short:
            rec.update(dropped=True, reason="empty_result"); dropped.append(rec); continue
        kept.append({
            "index": b["index"], "source": b["source"], "section": b.get("section", ""),
            "body_before": len(body), "body_after": len(short), "topic_hits": hits or 0,
            "output": {"source": b["source"], "section": b.get("section", ""), "body": short},
        })
    kept.sort(key=lambda x: (-x["topic_hits"], x["index"]))
    final = kept[:top]
    for b in kept[top:]:
        b["dropped"] = True; b["reason"] = "beyond_top"; dropped.append(b)
    report = {
        "tool": "token-slim-research", "version": "1.0.0", "mode": "local-only",
        "stages": ["转换:md/txt/html/json→主题段落块", "压缩:主题抽句+归一化去重+限量",
                   "领域过滤:样板文字/过短/零命中/跨文件重复", "可验收报告:逐段记录裁剪与剔除"],
        "topic": topic, "input_count": len(blocks), "kept_count": len(final),
        "dropped_count": len(dropped), "chars_before": sum(len(b["body"]) for b in blocks),
        "chars_after": sum(b["body_after"] for b in final),
        "text_tokens_before": text_tokens(render(blocks)),
        "text_tokens_after": text_tokens(render([r["output"] for r in final])),
        "dropped": dropped, "files": final,
    }
    return {"kept": final, "dropped": dropped, "report": report,
            "output_rows": [r["output"] for r in final]}


def quality_metrics(baseline_rows: list[dict], kept_rows: list[dict], topic: str) -> dict:
    """保真校验：关键数字、关键原句、出处不得丢；结构错=0；适用性分离。"""
    qs = terms(topic)
    rel = [r for r in baseline_rows
           if (not qs or overlap(r["body"] + " " + r.get("section", ""), qs) >= 1)
           and not is_boilerplate(r["body"]) and len(r["body"]) >= 20]
    kept_blob = "\n".join(r["body"] + " " + r.get("section", "") + " " + r["source"] for r in kept_rows)
    kept_src = {(r["source"], r.get("section", "")) for r in kept_rows}
    base_nums = sorted({m.group(0) for r in rel for m in NUM_RE.finditer(r["body"])})
    missing_numbers = [n for n in base_nums if n not in kept_blob]
    key_sents = [x for r in rel for x in sentences(r["body"])
                 if overlap(x, qs) >= 1 and (NUM_RE.search(x) or URL_RE.search(x))]
    missing_sents = [x[:80] for x in key_sents if x not in kept_blob]
    missing_sources = [str((r["source"], r.get("section", ""))) for r in rel
                       if (r["source"], r.get("section", "")) not in kept_src
                       and overlap(r["body"], qs) >= 2]
    struct_errors = 0
    for r in kept_rows:
        if not isinstance(r, dict) or not all(k in r for k in ("source", "section", "body")):
            struct_errors += 1
    applicable = bool(rel and (base_nums or key_sents))
    total_items = max(1, len(base_nums) + len(key_sents))
    retention = 0.0 if not applicable else round(
        100.0 * (1.0 - (len(missing_numbers) + len(missing_sents)) / total_items), 2)
    empty_result = not kept_rows and bool(baseline_rows)
    reasons = []
    if missing_numbers or missing_sents or missing_sources:
        reasons.append("关键数字/原句/出处丢失")
    if empty_result:
        reasons.append("主题零命中致过滤后零结果（禁把全剔冒充100%省幅）")
    if struct_errors:
        reasons.append("结构错")
    return {
        "applicable": applicable, "relevant_baseline": len(rel),
        "key_numbers_total": len(base_nums), "key_sentences_total": len(key_sents),
        "missing_numbers": missing_numbers, "missing_sentences": missing_sents,
        "missing_sources": missing_sources, "retention_pct": retention,
        "struct_errors": struct_errors,
        "fallback_reason": ("→".join(reasons) + "→保守直通原件") if reasons else "",
    }


def multi_turn_cache(rows: list[dict], seen_keys: set[str]) -> dict:
    """多轮重复发送去重缓存：同批段落多轮追问时只发增量块。"""
    new_rows, duplicated = [], 0
    for r in rows:
        key = hashlib.sha256((r["source"] + "|" + r.get("section", "") + "|" + r["body"]).encode("utf-8")).hexdigest()
        if key in seen_keys:
            duplicated += 1
        else:
            seen_keys.add(key)
            new_rows.append(r)
    return {"new_rows": new_rows, "duplicated": duplicated, "seen_total": len(seen_keys)}


def distill_rules(topic: str, top: int, max_chars: int, min_chars: int) -> dict:
    """一次投入蒸馏：把主题词表、样板黑名单与验收口径沉淀成本地可复用规则。"""
    return {"version": "1.0.0", "topic": topic, "top": top, "max_chars": max_chars,
            "min_chars": min_chars, "boilerplate": list(BOILERPLATE),
            "rule_sha256": hashlib.sha256(json.dumps(
                [topic, top, max_chars, min_chars, list(BOILERPLATE)],
                ensure_ascii=False).encode("utf-8")).hexdigest()}


def replay_distilled(rows: list[dict], rules: dict) -> dict:
    """本地蒸馏复用：同样规则直接本地复跑，零联网零 token 调用。"""
    return filter_rows(rows, rules["topic"], rules["top"], rules["max_chars"], rules["min_chars"])
