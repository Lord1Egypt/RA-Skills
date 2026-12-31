"""Deterministic local checkpoint and artifact gates; no API/model calls."""
from __future__ import annotations

import argparse
import hashlib
import html
from html.parser import HTMLParser
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import urlsplit
from wordcount_check import valid_chars
from scan_html import scan

STATE = Path("other/run_state.json")
POOL = Path("research_result/source_pool.json")
SUMMARY = Path("research_result/search_result.md")
MAX_ATTEMPTS = 2


def fail(message):
    raise ValueError(message)


def now():
    return datetime.now(timezone.utc).isoformat()


def atomic(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent,
                                     delete=False, newline="\n") as f:
        tmp = Path(f.name)
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def dump(path, obj):
    atomic(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def safe(path, require_file=False):
    p = Path(path)
    if p.is_absolute() or ".." in p.parts:
        fail("只允许工作区相对路径")
    resolved = p.resolve()
    if not resolved.is_relative_to(Path.cwd().resolve()):
        fail("路径越出工作区")
    if require_file and (not resolved.is_file() or not resolved.stat().st_size):
        fail(f"文件缺失或为空: {p}")
    return resolved


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def size_for(percent, strict_search_min=0):
    if not math.isfinite(percent) or percent <= 0:
        fail("percent 必须为有限正数")
    if type(strict_search_min) is not int or strict_search_min < 0:
        fail("strict_search_min must be nonnegative")
    count = max(3, min(30, math.floor(10 * percent / 100)))
    total = max(1, math.floor(100000 * percent / 100))
    each = max(100, math.floor(11000 * percent / 100))
    return dict(percent=percent, answers=count, total_chars=total,
                answer_chars=each, search_budget=max(5, math.floor(500 * percent / 100), strict_search_min), strict_search_min=strict_search_min)


@contextmanager
def lock():
    # Controller only. An interrupted process may leave a lock; confirm no writer
    # is running before a human removes it. Never silently steal it.
    p = safe(STATE.with_suffix(".lock"))
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        fail("账本已锁定：等待原控制器结束；不要抢锁")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()) + "\n")
        yield
    finally:
        p.unlink()


def load(path=STATE):
    data = json.loads(safe(path, True).read_text(encoding="utf-8"))
    if data.get("schema") != 1:
        fail("不支持的账本 schema")
    return data


def valid_web(url):
    u = urlsplit(url)
    return u.scheme in ("http", "https") and bool(u.hostname) and not u.username and not u.password


def report_check(t):
    p = safe(t["artifact"], True)
    text = p.read_text(encoding="utf-8")
    if len(text.strip()) < 30 or re.search(r"(?im)^#{1,6}\s*(?:状态[:：]\s*)?(?:未完成|占位|placeholder|blocked)", text):
        fail("报告非实质内容或标注未完成")
    q = safe(Path(t["artifact"]).with_suffix(".json"), True)
    doc = json.loads(q.read_text(encoding="utf-8"))
    if doc.get("status") != "complete" or not doc.get("coverage"):
        fail("报告未完成或没有覆盖记录")
    if not isinstance(doc["coverage"], list) or not all(isinstance(x, str) and x.strip() for x in doc["coverage"]):
        fail("coverage 必须列出已回答的问题")
    if not isinstance(doc.get("gaps"), list):
        fail("缺少 gaps 列表")
    s = doc.get("search", {})
    keys = ("attempts", "successful", "failed", "duplicate", "fetch", "local")
    if not all(type(s.get(k)) is int and s[k] >= 0 for k in keys):
        fail("搜索计数必须为非负整数")
    if s["successful"] + s["failed"] + s["duplicate"] != s["attempts"]:
        fail("搜索计数不守恒")
    if s.get("provenance") not in ("self_reported", "tool_audit"):
        fail("必须区分自报与工具核验")
    evidence = doc.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        fail("缺少证据")
    ids = set()
    for e in evidence:
        if not isinstance(e, dict):
            fail("证据格式错误")
        eid = e.get("id")
        if not isinstance(eid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", eid) or eid in ids:
            fail("证据 ID 不合法或重复")
        ids.add(eid)
        if not isinstance(e.get("claim"), str) or not e["claim"].strip():
            fail("缺少事实主张")
        if e.get("status") not in ("supported", "disputed", "unconfirmed"):
            fail("缺少证据确认状态")
        source = e.get("source")
        if not isinstance(source, str) or not source.strip():
            fail("缺少来源")
        if e.get("kind") == "web":
            if not valid_web(source):
                fail("无效网页来源")
        elif e.get("kind") == "local":
            safe(source, True)
        else:
            fail("未知来源种类")
    if not any(e["status"] == "supported" for e in evidence):
        fail("报告无已支持的事实")
    return {"sha256": sha(p), "receipt_sha256": sha(q),
            "coverage": doc["coverage"], "gaps": doc["gaps"],
            "search": s, "evidence": evidence}


def rebuild_pool(data, write=False):
    evidence = {}
    lines = ["# 搜索结果汇总（索引，不复制原始报告）", "",
             "> 仅记录独立验收的研究任务；搜索计数不是证据质量证明。", ""]
    for tid, t in data["tasks"].items():
        if t["kind"] != "research" or t["status"] != "accepted":
            continue
        # Check hashes, reuse previously parsed compact evidence; no reread of report
        # text into a model. Local script reads bytes solely to establish freshness.
        if sha(safe(t["artifact"], True)) != t["result"]["sha256"] or sha(safe(Path(t["artifact"]).with_suffix(".json"), True)) != t["result"]["receipt_sha256"]:
            fail(f"研究产物已变更，请复验: {tid}")
        r = t["result"]
        lines += [f"## {tid} {t['title']}", f"- 报告: {t['artifact']}",
                  f"- 已覆盖: {'；'.join(r['coverage'])}", f"- 搜索记录: {json.dumps(r['search'], ensure_ascii=False)}",
                  f"- 证据 ID: {', '.join(e['id'] for e in r['evidence'])}", ""]
        for e in r["evidence"]:
            if e["id"] in evidence:
                fail(f"跨报告证据 ID 重复: {e['id']}")
            evidence[e["id"]] = e
    if write:
        summary = safe(SUMMARY)
        if summary.exists() and not summary.read_text(encoding="utf-8").startswith("# 搜索结果汇总（索引，不复制原始报告）"):
            fail("旧版 search_result.md 存在：请先保留原文并显式迁移，禁止覆盖")
        # Older source_pool.json formats are not automatically replaced.
        pool_path = safe(POOL)
        if pool_path.exists():
            old = json.loads(pool_path.read_text(encoding="utf-8"))
            if not isinstance(old,dict) or any(not isinstance(v,dict) or v.get("id")!=k for k,v in old.items()):
                fail("旧版 source_pool.json 存在：请先保留原文并显式迁移")
        dump(pool_path, evidence)
        atomic(summary, "\n".join(lines))
    return evidence


class Fragment(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.articles = 0
        self.article_close = 0
        self.classes = set()
        self.hrefs = set()
        self.images = []
        self.bad = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article":
            self.articles += 1
        self.classes.update((a.get("class") or "").split())
        if tag in ("html","head","body","style","script","iframe","object","embed"):
            self.bad.add(tag)
        # Reject active content/external resource embedding in drafts.
        if any(k.startswith("on") for k in a):
            self.bad.add("event-handler")
        if tag == "a" and a.get("href"):
            ref = a["href"].strip()
            if valid_web(ref):
                self.hrefs.add(ref)
            elif not ref.startswith("#"):
                self.bad.add("unsupported-href")
        if tag == "img":
            self.images.append(a.get("src", ""))
            if a.get("srcset"):
                self.bad.add("img-srcset")
        if tag == "source" or re.search(r"url\s*\(", a.get("style") or "", re.I):
            self.bad.add("embedded-resource")

    def handle_endtag(self, tag):
        if tag == "article":
            self.article_close += 1


def writer_check(t, data, pool=None):
    p = safe(t["artifact"], True)
    text = p.read_text(encoding="utf-8")
    words = valid_chars(text)
    if words < t["min_chars"]:
        fail(f"有效字数 {words} < {t['min_chars']}")
    issues, stats = scan([str(p)], verbose=False)
    if issues or stats["scanned"] != 1:
        fail(f"code 标签检查失败: {len(issues)} 项")
    parser = Fragment()
    parser.feed(text)
    if parser.articles != 1 or parser.article_close != 1 or parser.bad:
        fail(f"必须为单 article，禁止资源/标签: {sorted(parser.bad)}")
    if not {"zh-card", "zh-answer", "zh-answer__body", "zh-answer__author-avatar"} <= parser.classes:
        fail("缺少统一回答/作者结构")
    if not parser.images:
        fail("缺少本地作者头像")
    for ref in parser.images:
        if not ref.startswith(("./images/", "images/")):
            fail("图片必须在 images/ 下")
        safe(ref, True)
    if pool is None:
        pool = rebuild_pool(data)
    if not pool:
        fail("未接受任何研究证据")
    known = {e["source"] for e in pool.values() if e["kind"] == "web"}
    if parser.hrefs - known:
        fail(f"{len(parser.hrefs - known)} 条 URL 不在已接受证据池")
    if len(parser.hrefs) < t["min_links"]:
        fail(f"独立外链 {len(parser.hrefs)} < {t['min_links']}")
    return {"sha256": sha(p), "words": words, "links": len(parser.hrefs)}


def ready(data, write=False):
    research = [t for t in data["tasks"].values() if t["kind"] == "research"]
    writers = [(i,t) for i,t in data["tasks"].items() if t["kind"] == "writer"]
    expected = [f"ch-{i:02d}" for i in range(1, data["budget"]["answers"]+1)]
    if not research or any(t["status"] != "accepted" for t in research):
        fail("存在未验收的研究任务")
    if set(i for i,t in writers) != set(expected):
        fail("回答计划数量或 ID 不完整")
    pool = rebuild_pool(data, write)
    if not pool:
        fail("证据池为空")
    total = 0
    for i,t in writers:
        if t["status"] != "accepted":
            fail(f"回答未验收: {i}")
        if sha(safe(t["artifact"],True)) != t["result"]["sha256"]:
            fail(f"回答文件变更: {i}，需复验")
        checked = writer_check(t, data, pool)
        if checked != t["result"]:
            fail(f"回答验收结果变更: {i}")
        total += checked["words"]
    if total < data["budget"]["total_chars"]:
        fail(f"全页有效字数 {total} 未达目标")
    actual = sum(t["result"]["search"]["attempts"] for t in research)
    audited = sum(t["result"]["search"]["attempts"] for t in research if t["result"]["search"]["provenance"]=="tool_audit")
    if audited < data["budget"].get("strict_search_min",0):
        fail(f"明确要求的搜索下限未通过工具审计: {audited}")
    return {"answers": len(writers), "total_chars": total, "evidence": len(pool),
            "search_reported_attempts": actual, "search_tool_audited_attempts": audited,
            "search_target": data["budget"]["search_budget"]}


def task(data, tid):
    if tid not in data["tasks"]:
        fail("未知任务 ID")
    return data["tasks"][tid]


def cli():
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("init"); a.add_argument("--percent", type=float, default=100); a.add_argument("--topic", required=True); a.add_argument("--strict-search-min",type=int,default=0)
    a = sp.add_parser("claim"); a.add_argument("id"); a.add_argument("--kind",choices=("research","writer"),required=True); a.add_argument("--artifact",required=True); a.add_argument("--title",required=True); a.add_argument("--min-chars",type=int); a.add_argument("--min-links",type=int,default=1)
    a = sp.add_parser("bind"); a.add_argument("id"); a.add_argument("--handle",required=True)
    a = sp.add_parser("accept"); a.add_argument("id"); a.add_argument("--reviewed",action="store_true")
    for cmd in ("block","reopen"):
        a = sp.add_parser(cmd); a.add_argument("id"); a.add_argument("--reason",required=True); a.add_argument("--stopped",action="store_true")
    sp.add_parser("status"); sp.add_parser("ready")
    a = sp.add_parser("skeleton"); a.add_argument("--template",required=True); a.add_argument("--css",required=True); a.add_argument("--title",required=True)
    args = p.parse_args()
    try:
        if args.cmd == "skeleton":
            # Explicit read-only input templates may be outside the workspace.
            raw = Path(args.template).read_text(encoding="utf-8")
            css = Path(args.css).read_text(encoding="utf-8")
            if raw.count("<!-- ASSEMBLE -->")!=1 or raw.count("{{CSS}}")!=1 or "{{TITLE}}" not in raw:
                fail("骨架模板不合法")
            result = raw.replace("{{TITLE}}",html.escape(args.title,quote=True)).replace("{{CSS}}",css)
            dest = safe("other/index_skeleton.html")
            if dest.exists() and dest.read_text(encoding="utf-8") != result:
                fail("已有不同骨架，拒绝覆盖")
            if not dest.exists(): atomic(dest,result)
            if not safe("index.html").exists(): atomic(safe("index.html"),result)
            print("skeleton ready"); return 0
        if args.cmd == "status":
            d=load()
            print(json.dumps({"budget":d["budget"],"tasks":{i:{"kind":t["kind"],"status":t["status"],"attempts":t["attempts"],"reason":t.get("reason"),"handle":t.get("handle")} for i,t in d["tasks"].items()}},ensure_ascii=False))
            return 0
        if args.cmd == "ready":
            print(json.dumps(ready(load()),ensure_ascii=False)); return 0
        with lock():
            if args.cmd == "init":
                if STATE.exists():
                    d=load()
                    if d["topic"]!=args.topic or d["budget"]!=size_for(args.percent,args.strict_search_min):
                        fail("已有不同任务，请使用新版本目录")
                    print("existing state retained"); return 0
                dump(safe(STATE), {"schema":1,"topic":args.topic,"budget":size_for(args.percent,args.strict_search_min),"tasks":{}})
                print("initialized"); return 0
            d=load()
            if args.cmd=="claim":
                if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",args.id):
                    fail("任务 ID 无效")
                path=Path(args.artifact)
                safe(path)
                if args.kind=="research":
                    if path.parent!=Path("research_result") or path.suffix!=".md" or not path.name.startswith("report_"):
                        fail("研究报告必须为 research_result/report_*.md")
                else:
                    if args.id not in [f"ch-{i:02d}" for i in range(1,d["budget"]["answers"]+1)]:
                        fail("回答 ID 超出计划")
                    expected=Path("other")/f"_draft_ch_{args.id[3:]}.html"
                    if path!=expected:
                        fail("回答必须使用唯一计划文件")
                minimum=args.min_chars if args.min_chars is not None else max(d["budget"]["answer_chars"],math.ceil(d["budget"]["total_chars"]/d["budget"]["answers"]))
                if args.kind=="writer" and (minimum<d["budget"]["answer_chars"] or args.min_links<0):
                    fail("目标不能低于规模合同")
                info={"kind":args.kind,"artifact":path.as_posix(),"title":args.title,"min_chars":minimum,"min_links":args.min_links}
                if any(k!=args.id and t["artifact"]==info["artifact"] for k,t in d["tasks"].items()):
                    fail("产物已由其他任务占用")
                old=d["tasks"].get(args.id)
                if old:
                    if any(old.get(k)!=v for k,v in info.items()):
                        fail("不能在重试时更改任务合同")
                    if old["status"]!="blocked" or old["attempts"]>=MAX_ATTEMPTS:
                        fail("任务已运行/验收或重试次数用尽")
                d["tasks"][args.id]={**info,"status":"running","attempts":(old["attempts"] if old else 0)+1,"started":now()}
            elif args.cmd=="bind":
                t=task(d,args.id)
                if t["status"]!="running" or (t.get("handle") and t["handle"]!=args.handle):
                    fail("不能替换活跃任务句柄")
                t["handle"]=args.handle
            elif args.cmd in ("block","reopen"):
                t=task(d,args.id)
                expected="running" if args.cmd=="block" else "accepted"
                if not args.stopped or t["status"]!=expected or not args.reason.strip():
                    fail("需确认旧写入者已停止及状态匹配")
                t.update(status="blocked",reason=args.reason,updated=now())
                t.pop("result",None)
            elif args.cmd=="accept":
                t=task(d,args.id)
                if not args.reviewed or t["status"]!="running":
                    fail("仅运行中且已完成语义复核的任务可验收")
                result=report_check(t) if t["kind"]=="research" else writer_check(t,d)
                t.update(status="accepted",result=result,updated=now())
            # Rebuild compact indexes from accepted research, with duplicate ID check.
            if (args.cmd=="accept" and d["tasks"][args.id]["kind"]=="research") or (args.cmd=="reopen" and d["tasks"][args.id]["kind"]=="research"): rebuild_pool(d,write=True)
            dump(safe(STATE),d)
            print(f"{args.id}: {d['tasks'][args.id]['status']}")
        return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(f"[FAIL] {e}",file=sys.stderr);return 1


if __name__=="__main__":
    sys.exit(cli())
