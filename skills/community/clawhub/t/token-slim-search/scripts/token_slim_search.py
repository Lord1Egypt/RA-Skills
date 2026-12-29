#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-112 省Token搜索 · 老件四段＋新法补齐（本地只读、零联网、零重依赖）。

四段：转换 → 压缩 → 领域过滤 → 可验收报告
新法：四层计量（tiktoken 真计数主指标）、保真校验与保守直通、
      多轮重复发送去重缓存、一次投入蒸馏本地复用。
"""
from __future__ import annotations
import hashlib
import json
import re
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import tiktoken

ENC = tiktoken.get_encoding("cl100k_base")
NUM_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:%|元|万元|亿|kg|吨|mm|cm|m|km|小时|天|年|条|次)?")
URL_RE = re.compile(r"https?://[^\s|>）)]+")


def text_tokens(s: str) -> int:
    return len(ENC.encode(str(s or "")))


def norm(s) -> str:
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def terms(query: str) -> list[str]:
    q = norm(query)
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


def domain(url: str) -> str:
    try:
        return (urlsplit(url).netloc or "").lower().lstrip("www.")
    except Exception:
        return ""


def canonical(url: str) -> tuple[str, str]:
    try:
        u = urlsplit(norm(url))
        return (u.netloc.lower().lstrip("www."), u.path.rstrip("/"))
    except Exception:
        return ("", "")


def clip_snippet(s: str, qs: list[str], cap: int) -> str:
    s = norm(s)
    if len(s) <= cap:
        return s
    pos = min((s.lower().find(q.lower()) for q in qs if q.lower() in s), default=0)
    start = max(0, pos - cap // 3)
    end = min(len(s), start + cap)
    return ("…" if start else "") + s[start:end] + ("…" if end < len(s) else "")


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items, self.buf, self.href, self.depth = [], [], None, 0

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.buf, self.href = [], dict(attrs).get("href")

    def handle_data(self, data):
        if self.href is not None:
            self.buf.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href is not None:
            title = "".join(self.buf).strip()
            if title:
                self.items.append({"title": title, "url": self.href,
                                   "snippet": title, "source": "html"})
            self.buf, self.href = [], None


def convert(path: Path) -> list[dict]:
    """第 ① 段：本地 json/jsonl/html/txt → 统一结果卡；只读、不外联、不执行脚本。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    ext = path.suffix.lower()
    rows: list[dict] = []
    if ext == ".json":
        data = json.loads(text)
        raw = data.get("results", data) if isinstance(data, dict) else data
        rows = [r for r in raw if isinstance(r, dict)]
    elif ext == ".jsonl":
        rows = [json.loads(l) for l in text.splitlines() if l.strip()]
    elif ext in {".html", ".htm"}:
        p = LinkParser()
        p.feed(text)
        rows = p.items
    else:
        for l in text.splitlines():
            if not l.strip():
                continue
            parts = l.split(" | ", 2)
            if len(parts) == 3:
                rows.append({"title": parts[0].strip(), "url": parts[1].strip(),
                             "snippet": parts[2].strip(), "source": "txt"})
            else:
                rows.append({"title": l.strip(), "url": "", "snippet": l.strip(), "source": "txt"})
    out = []
    for i, r in enumerate(rows, 1):
        out.append({
            "index": i,
            "title": norm(r.get("title")),
            "url": norm(r.get("url")),
            "snippet": norm(r.get("snippet") or r.get("title")),
            "source": norm(r.get("source") or ext.lstrip(".")),
        })
    return out


def render(rows: list[dict]) -> str:
    """送模型的统一结果卡文本（转换本身不省 token，只统一格式）。"""
    return "\n".join(
        f"{r.get('index', i)}. {r['title']} | {r['url']} | {r['snippet']}"
        for i, r in enumerate(rows, 1)
    )


def filter_rows(rows: list[dict], query: str, top: int, snippet_chars: int,
                min_overlap: int, allow: set[str], block: set[str]) -> dict:
    """第 ②③ 段：领域过滤＋按查询词窗口裁剪＋相关度排序限量，逐条写原因。"""
    qs = terms(query)
    kept, dropped, seen = [], [], set()
    for r in rows:
        title, url, snippet = r["title"], r["url"], r["snippet"]
        d = domain(url)
        rec = {"index": r["index"], "title": title, "url": url}
        if not url.startswith(("http://", "https://")):
            rec.update(dropped=True, reason="no_url"); dropped.append(rec); continue
        key = canonical(url)
        if key in seen:
            rec.update(dropped=True, reason="duplicate_url"); dropped.append(rec); continue
        seen.add(key)
        if d in block:
            rec.update(dropped=True, reason="blocked_domain:" + d); dropped.append(rec); continue
        if allow and d not in allow:
            rec.update(dropped=True, reason="not_in_allow_domains:" + d); dropped.append(rec); continue
        if not snippet and not title:
            rec.update(dropped=True, reason="empty_result"); dropped.append(rec); continue
        hits = overlap(title + " " + snippet, qs) if qs else None
        if qs and hits < min_overlap:
            rec.update(dropped=True, reason="low_relevance"); dropped.append(rec); continue
        short = clip_snippet(snippet or title, qs, snippet_chars)
        kept.append({
            "index": r["index"], "title": title, "url": url, "source": r["source"],
            "snippet_before": len(snippet), "snippet_after": len(short),
            "relevance_hits": hits,
            "output": {"title": title, "url": url, "snippet": short},
        })
    kept.sort(key=lambda x: (-(x["relevance_hits"] or 0), x["index"]))
    final = kept[:top]
    for r in kept[top:]:
        r["dropped"] = True; r["reason"] = "beyond_top"; dropped.append(r)
    report = {
        "tool": "token-slim-search", "version": "1.0.0", "mode": "local-only",
        "stages": ["转换:json/jsonl/html/txt→结果卡", "压缩:查询词窗口裁剪+按相关度限量",
                   "领域过滤:URL/域名/相关度/空摘要", "可验收报告:逐件记录裁剪与剔除"],
        "query": query, "input_count": len(rows), "kept_count": len(final),
        "dropped_count": len(dropped), "chars_before": sum(len(r["snippet"]) for r in rows),
        "chars_after": sum(r["snippet_after"] for r in final),
        "text_tokens_before": text_tokens(render(rows)),
        "text_tokens_after": text_tokens(render([r["output"] for r in final])),
        "dropped": dropped, "files": final,
    }
    return {"kept": final, "dropped": dropped, "report": report,
            "output_rows": [r["output"] for r in final]}


def quality_metrics(baseline_rows: list[dict], kept_rows: list[dict], query: str) -> dict:
    """保真校验：查询词相关条目的 URL 与关键数字不得被裁断；结构错=0；不适用分离。"""
    qs = terms(query)
    rel = [r for r in baseline_rows if (not qs or overlap(r["title"] + " " + r["snippet"], qs) >= 1)]
    kept_urls = {r["url"] for r in kept_rows}
    kept_blob = "\n".join(r["snippet"] + " " + r["title"] + " " + r["url"] for r in kept_rows)
    missing_urls = [r["url"] for r in rel if r["url"].startswith(("http://", "https://"))
                    and r["url"] not in kept_urls]
    base_nums = sorted({m.group(0) for r in rel for m in NUM_RE.finditer(r["snippet"])})
    missing_numbers = [n for n in base_nums if n not in kept_blob]
    struct_errors = 0
    for r in kept_rows:
        if not isinstance(r, dict) or not all(k in r for k in ("title", "url", "snippet")):
            struct_errors += 1
    applicable = bool(rel and (base_nums or any(r["url"].startswith("http") for r in rel)))
    retention = 0.0 if not applicable else round(
        100.0 * (1.0 - len(missing_numbers) / max(1, len(base_nums))) if base_nums
        else 100.0 * (1.0 - len(missing_urls) / max(1, len(rel))), 2)
    empty_result = not kept_rows and bool(baseline_rows)
    reasons = []
    if missing_numbers or missing_urls:
        reasons.append("关键数字或 URL 丢失")
    if empty_result:
        reasons.append("过滤后零结果（禁把全剔冒充100%省幅）")
    if struct_errors:
        reasons.append("结构错")
    return {
        "applicable": applicable, "relevant_baseline": len(rel),
        "key_numbers_total": len(base_nums), "missing_numbers": missing_numbers,
        "missing_urls": missing_urls, "retention_pct": retention,
        "struct_errors": struct_errors,
        "fallback_reason": ("→".join(reasons) + "→保守直通原件") if reasons else "",
    }


def multi_turn_cache(rows: list[dict], seen_keys: set[str]) -> dict:
    """多轮重复发送去重缓存：同批结果重复贴给 AI 时只发增量条目。"""
    new_rows, duplicated = [], 0
    for r in rows:
        key = hashlib.sha256((r["title"] + "|" + r["url"] + "|" + r["snippet"]).encode("utf-8")).hexdigest()
        if key in seen_keys:
            duplicated += 1
        else:
            seen_keys.add(key)
            new_rows.append(r)
    return {"new_rows": new_rows, "duplicated": duplicated, "seen_total": len(seen_keys)}


def distill_rules(query: str, top: int, snippet_chars: int, min_overlap: int,
                  allow: list[str], block: list[str]) -> dict:
    """一次投入蒸馏：把本次跑通的查询裁剪与过滤规则沉淀为本地可复用规则。"""
    return {"version": "1.0.0", "query": query, "top": top, "snippet_chars": snippet_chars,
            "min_overlap": min_overlap, "allow": sorted(allow), "block": sorted(block),
            "rule_sha256": hashlib.sha256(json.dumps(
                [query, top, snippet_chars, min_overlap, sorted(allow), sorted(block)],
                ensure_ascii=False).encode("utf-8")).hexdigest()}


def replay_distilled(rows: list[dict], rules: dict) -> dict:
    """本地蒸馏复用：同样的规则直接本地复跑，零联网零 token 调用。"""
    return filter_rows(rows, rules["query"], rules["top"], rules["snippet_chars"],
                       rules["min_overlap"], set(rules["allow"]), set(rules["block"]))
