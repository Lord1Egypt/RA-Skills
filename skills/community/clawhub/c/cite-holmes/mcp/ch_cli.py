"""cite-holmes v6.0.0 模块层：ch_cli（由手术脚本从单文件引擎分层，
判定语义与 API 见壳 verify_refs.py 与 ADR-0010）。一切跨层符号与被
测试 patch 的函数一律经 _ROOT（由壳注入主壳命名空间）——patch 语义
与 trunk/mcp 双壳隔离（目录前缀加载）共同由该机制保证。"""

import argparse
import csv
import difflib
import hashlib
import ipaddress
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import escape as html_escape
from urllib.parse import urlparse, urlunparse, quote

_ROOT = None  # 由 verify_refs 壳注入


def _bind(root):
    global _ROOT
    _ROOT = root


def main_with_check_document(args, results, text_path):
    # v9.0.0 F100：文档直读（.docx/.html/.txt/.md——见 ch_text.read_document_text）
    text = _ROOT.read_document_text(text_path)
    cd = _ROOT.check_document(text, results, float(getattr(args, "anchor_threshold", 0.34) or 0.34))
    return cd


# ---------------- v8.5.0 F95 语料库审计模式（文件隔离+聚合+指纹增量） ----------------
# 定位：--refs-dir=全目录引用合并进同一核验批（单批语义）；
# --corpus=逐文件隔离核验+聚合报告+指纹增量缓存（千文献库增量复跑：
# 未变更文件零重验）。逐文件经 _ROOT.main_with_args 重入复用完整管线
# （去重/封顶/政策/multiplicity 全同口径），杜绝旁路管线漂移。

_CORPUS_CAP = 200  # 单次语料库文件上限（诚实截断并披露）
# v8 曾移除 .ris（当时无 RIS 导入器）；v10.1.0 F111 补齐 RIS 导入后纳入 .ris
_CORPUS_EXTS = (".json", ".bib", ".ris", ".md")


_CORPUS_VERDICT_FLAGS = (
    # 会改判定/改核验行为的旗标（审计必修2）：进 inner argv+进指纹成分
    ("timeout", "--timeout"),
    ("strict", "--strict"),
    ("cn", "--cn"),
    ("proxy", "--proxy"),
    ("require_version", "--require-version"),
    ("retraction_cache", "--retraction-cache"),
    ("mailto", "--mailto"),
    ("openalex_key", "--openalex-key"),
    ("ncbi_key", "--ncbi-key"),
    ("no_contexts", "--no-contexts"),
    ("no_cache", "--no-cache"),
    ("cache_ttl", "--cache-ttl"),
    ("refresh_cache", "--refresh-cache"),
)
_CORPUS_PERF_FLAGS = (
    # 性能旗标（不改判定→不进指纹；审计 v8.5 备注 --workers 转发可选——v8.8.0 F98 落地）
    ("workers", "--workers"),
)


def _corpus_inner_args(args, fp: str, out_p: str, json_p: str) -> list:
    """内层 argv：继承判定相关旗标（审计必修2——原实现静默丢弃 --strict 等，
    连带盘缓存旁路失效=CI 诚实洞）。"""
    inner = ["--refs", fp, "--out", out_p, "--json-out", json_p,
             "--profile", args.profile]
    if args.offline:
        inner.append("--offline")
    for attr, flag in _CORPUS_VERDICT_FLAGS:
        v = getattr(args, attr, None)
        if v in (None, "", False):
            continue
        if flag in ("--strict", "--cn", "--require-version", "--no-contexts",
                    "--no-cache", "--refresh-cache"):
            inner.append(flag)
        else:
            inner += [flag, str(v)]
    for attr, flag in _CORPUS_PERF_FLAGS:
        v = getattr(args, attr, None)
        if v not in (None, "", False):
            inner += [flag, str(v)]
    return inner


def _corpus_opts_sig(args) -> str:
    """指纹成分：判定相关旗标的规范化串（任一变更即重验）。"""
    parts = []
    for attr, _flag in _CORPUS_VERDICT_FLAGS:
        v = getattr(args, attr, None)
        parts.append(f"{attr}={v}")
    return ";".join(parts)


def _corpus_fingerprint(path: str, args) -> str:
    """文件指纹=内容字节+引擎版本+档位+offline+判定旗标串（任一变更即重验）。"""
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    h.update(
        f"|{_ROOT.VERSION}|{args.profile}|{int(bool(args.offline))}"
        f"|{_corpus_opts_sig(args)}".encode("utf-8")
    )
    return h.hexdigest()


def _corpus_state_path(args) -> str:
    base = args.json_out or args.out or "corpus_report.md"
    return base.rsplit(".", 1)[0] + ".corpus-state.json"


def _corpus_state_load(path: str) -> dict:
    try:
        st = json.load(open(path, encoding="utf-8"))
        if not isinstance(st, dict) or "files" not in st:
            return {}
        return st
    except Exception:
        return {}  # 状态损坏=全量重验（fail-safe，不静默半采）


def _corpus_file_summary(results: list, rc: int) -> dict:
    counts = {}
    for r in results:
        if isinstance(r, dict):
            v = r.get("verdict") or "unverified"
            counts[v] = counts.get(v, 0) + 1
    codes = {}
    for r in results:
        if isinstance(r, dict):
            for c in r.get("error_codes") or []:
                codes[c] = codes.get(c, 0) + 1
    top = sorted(codes.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    return {"n_refs": len(results), "verdict_counts": counts,
            "top_error_codes": [f"{k}×{v}" for k, v in top], "rc": rc}


def _corpus_state_write_atomic(path: str, state: dict) -> None:
    """审计可选2：tmp+os.replace 原子写（写半截不再产生损坏态）。"""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, path)


def _corpus_run(args) -> int:
    import time
    import tempfile
    d = os.path.expanduser(args.corpus)
    if not os.path.isdir(d):
        print(f"FAIL: --corpus 目录不存在：{d}", file=sys.stderr)
        return 2
    out_abs = os.path.abspath(os.path.expanduser(args.out or "corpus_report.md"))
    json_abs = os.path.abspath(os.path.expanduser(
        args.json_out or out_abs.rsplit(".", 1)[0] + ".json"))
    state_p = _corpus_state_path(args)
    state_abs = os.path.abspath(os.path.expanduser(state_p))
    # 审计必修4 自吞噬排除：本次三产物绝不作输入（否则伪解析失败+增量永不收敛）
    own = {out_abs, json_abs, state_abs}
    files = [p for p in _ROOT.scan_ref_dir(d) if os.path.abspath(p) not in own]
    truncated = False
    if len(files) > _CORPUS_CAP:
        files = files[:_CORPUS_CAP]
        truncated = True
    if not files:
        # 审计可选1：空目录对齐 --refs-dir rc=2 语义（空语料不给 CI 绿灯）
        print("FAIL: --corpus 目录无可核验文件（.json/.bib/.ris/.md）", file=sys.stderr)
        return 2
    if getattr(args, "recover", False):
        print("[corpus] --recover 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --recover", file=sys.stderr)
    if getattr(args, "locator_audit", False):
        print("[corpus] --locator-audit 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --locator-audit", file=sys.stderr)
    if getattr(args, "format_audit", False):
        print("[corpus] --format-audit 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --format-audit", file=sys.stderr)
    if getattr(args, "baseline", None) is not None:
        print("[corpus] --baseline 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --baseline", file=sys.stderr)
    if getattr(args, "dedupe_list", False):
        print("[corpus] --dedupe-list 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --dedupe-list", file=sys.stderr)
    if getattr(args, "bibliography_audit", False):
        print("[corpus] --bibliography-audit 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --bibliography-audit", file=sys.stderr)
    if getattr(args, "archive_db", ""):
        print("[corpus] --archive-db 在语料库模式不转发（单批次件）——"
              "请对单批/单文件使用 --archive-db", file=sys.stderr)
    state = _corpus_state_load(state_p)
    entries = []
    cached = 0
    n_hard_fail = 0
    t0 = time.time()
    state_dir = os.path.dirname(state_abs) or "."
    os.makedirs(state_dir, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ch_corpus_") as work:
        for i, fp in enumerate(files, 1):
            rel = os.path.relpath(fp, d)
            try:
                finger = _corpus_fingerprint(fp, args)
            except OSError as exc:
                entries.append({"file": rel, "n_refs": 0, "rc": 2,
                                "error": f"文件不可读（{exc.strerror}）",
                                "cached": False})
                n_hard_fail += 1
                continue
            prev = (state.get("files") or {}).get(rel) or {}
            if prev.get("fingerprint") == finger and prev.get("summary"):
                entries.append(dict(prev["summary"], file=rel, cached=True))
                cached += 1
                continue
            out_p = os.path.join(work, f"f{i}.md")
            json_p = os.path.join(work, f"f{i}.json")
            try:
                inner = _corpus_inner_args(args, fp, out_p, json_p)
                rc = _ROOT.main_with_args(inner)
                j = json.load(open(json_p, encoding="utf-8"))
                results = j.get("results") or []
            except SystemExit as exc:
                entries.append({"file": rel, "n_refs": 0, "rc": int(exc.code or 2),
                                "error": "文件级装载失败（格式不可解析）",
                                "fingerprint": finger,
                                "ran_at": time.strftime("%F %T"),
                                "cached": False})
                n_hard_fail += 1
                continue
            except Exception as exc:
                # 审计必修3：逐文件异常隔离（单文件被删/无权限不炸全程）
                entries.append({"file": rel, "n_refs": 0, "rc": 2,
                                "error": f"文件处理失败（{type(exc).__name__}）",
                                "cached": False})
                n_hard_fail += 1
                continue
            summary = _corpus_file_summary(results, rc)
            summary["fingerprint"] = finger
            summary["ran_at"] = time.strftime("%F %T")
            entries.append(dict(summary, file=rel, cached=False))
            # 审计可选2：每 25 文件原子落盘检查点（崩洞保留部分增量价值）
            if i % 25 == 0:
                _corpus_state_write_atomic(state_p, {
                    "version": _ROOT.VERSION, "profile": args.profile,
                    "offline": bool(args.offline),
                    "files": {e["file"]: {"fingerprint": e["fingerprint"],
                                          "summary": {k: v for k, v in e.items()
                                                      if k not in ("file", "cached")}}
                              for e in entries if e.get("fingerprint")}})
    n_refs = sum(e.get("n_refs", 0) for e in entries)
    counts = {}
    for e in entries:
        for k, v in (e.get("verdict_counts") or {}).items():
            counts[k] = counts.get(k, 0) + v
    file_err = sum(1 for e in entries if e.get("n_refs", 0) == 0)
    new_state = {"version": _ROOT.VERSION, "profile": args.profile,
                 "offline": bool(args.offline),
                 "files": {e["file"]: {"fingerprint": e["fingerprint"],
                                       "summary": {k: v for k, v in e.items()
                                                   if k not in ("file", "cached")}}
                           for e in entries if e.get("fingerprint")}}
    _corpus_state_write_atomic(state_p, new_state)
    # 聚合 md 报告（确定性：entries 已按文件名序）
    lines = ["# 语料库审计报告（F95）", ""]
    lines.append(
        f"- 文件 {len(entries)}（缓存复用 {cached} / 实跑 {len(entries) - cached}，"
        f"耗时 {time.time() - t0:.1f}s）｜引用 {n_refs} 条"
        + ("｜⚠️ 超上限截断至 %d 文件" % _CORPUS_CAP if truncated else "")
    )
    if counts:
        lines.append("- 判定分布：" + " ".join(
            f"{k} {v}" for k, v in sorted(counts.items())))
    lines.append(f"- 解析失败文件 {file_err} 个" + ("——逐个核对文件格式" if file_err else ""))
    lines.append("")
    lines.append("| 文件 | 引用 | 判定分布 | 错误码 top | 来源 |")
    lines.append("|---|---|---|---|---|")
    for e in entries:
        vc = " ".join(f"{k} {v}" for k, v in sorted((e.get("verdict_counts") or {}).items()))
        fname = str(e["file"]).replace("|", "\\|").replace("\n", " ")
        lines.append("| %s | %d | %s | %s | %s |" % (
            fname, e.get("n_refs", 0), vc or "-",
            "、".join(e.get("top_error_codes") or []) or "-",
            "缓存" if e.get("cached") else "实跑"))
    lines += ["", "> 指纹增量：内容/引擎版本/档位任一变更即重验；状态文件损坏自动全量重验。", ""]
    with open(args.out or "corpus_report.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    _el = max(1e-6, time.time() - t0)
    ran_refs = sum(e.get("n_refs", 0) for e in entries if not e.get("cached"))
    corpus_json = {
        "schema": "corpus-audit/1", "version": _ROOT.VERSION,
        "corpus_dir": d, "n_files": len(entries), "n_refs": n_refs,
        "verdict_counts": counts, "n_parse_failed": file_err,
        "n_cached": cached, "truncated": truncated, "files": entries,
        # v8.8.0 F98 审计必修3：吞吐=实跑口径（缓存命中零耗时计入分母会
        # 随命中率无界虚高——90% 命中的千文件库实测虚高约一个量级）
        "elapsed_sec": round(_el, 2),
        "refs_per_sec": round(ran_refs / _el, 2),
        "refs_per_sec_basis": "ran-only（缓存命中不计入分母）",
    }
    json_path = args.json_out or ((args.out or "corpus_report.md").rsplit(".", 1)[0] + ".json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(corpus_json, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(
        f"[corpus] 文件 {len(entries)}（缓存 {cached}）｜引用 {n_refs} 条｜"
        f"报告 {args.out or 'corpus_report.md'}｜状态 {state_p}"
    )
    # 审计可选1：聚合 rc 语义——全失败/有硬失败不给 CI 绿灯
    if n_hard_fail and n_refs == 0:
        return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="deep-research 引用机械验证器（五态判定）")
    ap.add_argument(
        "--refs", help="引用清单路径：JSON 数组（research_refs.json）或 BibTeX（refs.bib，v1.9）"
    )
    ap.add_argument(
        "--discover",
        help="v4.5.0 文献发现：主题检索双源（PubMed+OpenAlex）找文献，"
        '结果带官方标识符交全栈核验——出生即核验（如 --discover "bronchiolitis diagnosis"）',
    )
    ap.add_argument(
        "--discover-limit", type=int, default=10, help="文献发现每源条数上限（默认 10，封顶 25）"
    )
    ap.add_argument(
        "--discover-since",
        type=int,
        default=None,
        help="文献发现出版年下限（如 --discover-since 2020 只收 2020 及以后）",
    )
    ap.add_argument(
        "--discover-sort",
        choices=("relevance", "cited", "newest"),
        default="relevance",
        help="文献发现排序：relevance 相关性（默认）/ cited 被引优先"
        "（OpenAlex 直通，PubMed 无此序回退 relevance）/ newest 最新优先",
    )
    ap.add_argument(
        "--review-kit",
        action="store_true",
        help="v4.9.0 综述工作台：报告之外另出「综述就绪」三件套文件"
        "（综述表格+标注书目+即贴 GB/T 参考文献表，每条带官方核验"
        "判定与被引数；配合 --discover 主题检索即查即验即用）",
    )
    ap.add_argument(
        "--plan",
        default="",
        help="v5.2.0 研究计划工件：PLAN 阶段的结构化计划 JSON 路径"
        "（subquestions/budget_searches 必填，CALIBRATE 四要素缺失"
        "给 WARN）——引擎做完整性校验并渲染人读工件，绝不替用户改计划",
    )
    ap.add_argument(
        "--plan-out", default="", help="研究计划渲染输出路径（默认 research_plan.md；配合 --plan）"
    )
    ap.add_argument(
        "--source-policy",
        default="",
        help="v5.2.0 信源政策：journal_only（discover 期只留期刊源）/"
        "allow-domain=a.org|b.org/deny-domain=x.com（核验期注记+"
        "转人工，绝不改判定）；逗号分段、竖线分域",
    )
    ap.add_argument(
        "--trace",
        default="",
        help="v5.2.0 研究底稿：append-only 审计链——discover/verify 各轮"
        "追加轮次记录（主题/命中/政策过滤/判定分布），只追加绝不改写",
    )
    ap.add_argument(
        "--research-profile",
        default="",
        help="v5.3.0 持久研究档案：JSON 路径（preset/source_policy/"
        "export 三键作默认值注入，显式 CLI 旗标优先；未知键注记"
        "忽略）——跨会话研究偏好，绝不改判定语义",
    )
    ap.add_argument(
        "--reviewer",
        action="store_true",
        help="v5.4.0 审稿人预演嵌入：核验报告尾部自动追加对抗审查"
        "问题单（--grill 的同款生成器就地嵌入，免二跳；判定不变）",
    )
    ap.add_argument(
        "--check-paper",
        metavar="DOC",
        help="v6.1.0 投稿前审计包：完整论文稿件一条命令产出审计包——"
        "引用核验报告+稿件审计分级（P0/P1/P2）+GB/T/BibTeX 导出+"
        "INDEX 总览（机械层投稿就绪结论 READY/NOT READY+人工"
        "边界声明）。= --check-document + --audit-mode + "
        "--preset submission 的组合（含 csv 台账），另加 INDEX 装配；"
        "与 --check-document 同给时以本旗标为准",
    )
    ap.add_argument(
        "--audit-mode",
        action="store_true",
        help="v5.4.0 稿件审计：面向编辑/审稿人/教师输出审计风格报告"
        "（<out>.audit.md——疑点按 P0 编造嫌疑/P1 高风险线索/P2 "
        "复核项分级+行动清单；机械层口径，非语义判断）",
    )
    ap.add_argument(
        "--refs-dir",
        default="",
        help="v5.6.0 本地文献库批量：目录下全部 .json/.bib/.ris/.md 引用文件"
        "一次装载进同一核验批（按文件名排序；坏文件跳过并警告，"
        "全零才失败）——Zotero/JabRef 导出目录即扫即验",
    )
    ap.add_argument(
        "--next-round",
        dest="next_round",
        metavar="REPORT_JSON",
        default="",
        help="v5.5.0 下一轮种子：从 JSON 报告提取未决条目"
        "（partial/unreachable/unverified——invalid 不回收）生成"
        "可编辑的重验骨架 <stem>_next_round.json（零网络，判定"
        "原样透出）——把研究缺口变成下一轮输入",
    )
    ap.add_argument(
        "--demo",
        action="store_true",
        help="v4.5.0 零门槛体验：用内置样例清单（8 条含 3 处预埋伪造）跑完整判定流程",
    )
    ap.add_argument("--claims", help="内联 JSON 引用数组（同 --refs 的 schema）")
    ap.add_argument(
        "--out",
        default=None,
        help="Markdown 报告输出路径（缺省：有输入文件时落输入同目录；否则 CWD）",
    )
    ap.add_argument("--json-out", help="JSON 报告输出路径（默认 <out>.json）")
    ap.add_argument("--offline", action="store_true", help="不联网，仅结构/字段检查")
    ap.add_argument("--strict", action="store_true", help="unreachable/invalid 计为失败（exit 1）")
    ap.add_argument(
        "--inline-view",
        action="store_true",
        help="Inline 审稿人批注导出（--check-document 时附 <out>.inline.md："
        "按正文行号的逐条引用批注——自主性=只标注）",
    )
    ap.add_argument(
        "--graph",
        action="store_true",
        help="证据图谱（F90：claim—cites→source—evidence→check 有向图；"
        "JSON 报告附 evidence_graph，md 报告附图谱节+mermaid）",
    )
    ap.add_argument(
        "--graph-out",
        default="",
        help="图谱独立导出路径（.json=确定性图数据 / 其他后缀=mermaid 文本）",
    )
    ap.add_argument(
        "--compliance",
        action="store_true",
        help="提交合规包（F93：十项 checklist+READY/CONDITIONAL/NOT READY 三态"
        "结论；附 <out>.COMPLIANCE.md 与 JSON submission_compliance 键）",
    )
    ap.add_argument(
        "--progress",
        action="store_true",
        help="v8.8.0 F98 大批次可观测性：stderr 进度行（每 25 条：已完成/"
        "总数/耗时/预计剩余）+收尾吞吐行（条/分钟，<10 条不打）——不影响报告"
        "内容；单批次作用域（--corpus 逐文件重入形态不转发）",
    )
    ap.add_argument(
        "--field-audit",
        action="store_true",
        help="v9.1.0 F101 源类型感知字段核验：按 source 类型（journal/preprint/"
        "book/dataset/guideline/web）输出 field_audit（缺必备/缺建议/完备分）"
        "+缺必备字段条目注记与控制台类型分布——注记级绝不改判定；"
        "单批次作用域（--corpus 逐文件重入形态不转发）",
    )
    ap.add_argument(
        "--locator-audit",
        action="store_true",
        help="v9.3.0 F103 定位点一致性：声称卷/期/页 vs 登记元数据比对（缩写"
        "尾页归一）——分歧条目追加注记+控制台统计；注记级绝不改判定；"
        "单批次作用域（--corpus 逐文件重入形态不转发）",
    )
    ap.add_argument(
        "--format-audit",
        action="store_true",
        help="v9.4.0 F104 格式合规审计：GB/T 7714-2025 结构合规（文献类型标识+"
        "作者/题名/来源/年/卷期页/DOI 齐全度，扣分制 0-100 分+compliant/"
        "partial/non_compliant）→ <out>.FORMAT.md 合规报告+format_summary JSON"
        "键+不合规/部分合规条目注记——注记级绝不改判定；单批次作用域（--corpus 不转发）",
    )
    ap.add_argument(
        "--describe",
        action="store_true",
        help="v10.5.0 F115 机器可读能力清单（JSON：schema/version/五态判定/退出码/"
        "输入格式/全部旗标）；输出到 stdout 或 --out PATH；与 --describe-md 互斥",
    )
    ap.add_argument(
        "--describe-md",
        action="store_true",
        help="v10.5.0 F115 输出能力清单的 markdown 表格版（stdout 或 --out PATH）",
    )
    ap.add_argument(
        "--archive-db",
        default="",
        help="v10.4.0 F114 本地证据归档：把本次核验逐条追加写入本地 SQLite 证据库"
        "（runs/results 历史；身份键=归一 DOI/PMID/arXiv/标题）；离线可用；与 "
        "--archive-stats 互斥；不得与输入/输出路径相同",
    )
    ap.add_argument(
        "--archive-stats",
        default="",
        help="v10.4.0 F114 读取本地证据库并出统计报告（运行数/唯一文献/最新判定分布/"
        "判定翻转/撤稿信号/错误码 top）→ --out 报告（默认 archive_stats.md）+ 可选 "
        "--json-out {version,archive_stats}；只读，不写库",
    )
    ap.add_argument(
        "--bibliography-audit",
        action="store_true",
        help="v10.6.0 F116 引文清单风险画像（纯离线 advisory）：按条目元数据（结果+原始 refs "
        "合并）计算 0-100 风险分（高≥50/中≥20）与风险旗标（缺失/畸形标识符/占位符/异常年份/"
        "撤稿/判定权重）→ <out>.BIB_AUDIT.md + bibliography_audit JSON + 控制台摘要；"
        "单批次作用域，--corpus 不转发；绝不改判定",
    )
    ap.add_argument(
        "--dedupe-list",
        action="store_true",
        help="v10.3.0 F113 近重复参考文献合并建议：清单内聚类（同 DOI/PMID/arXiv、"
        "归一题名完全相同、或模糊题名≥0.92 且作者/年份守卫通过）→ <out>.DEDUPE.md + "
        "dedupe_suggestions JSON；advisory 建议不改判定/不改输入；单批次作用域"
        "（--corpus 不转发）",
    )
    ap.add_argument(
        "--baseline",
        default=None,
        help="v9.5.0 F105 基线对比监测：以上次 JSON 报告为基线做条目级 diff"
        "（新增/消失/判定变化/新现撤稿/注记变化）→ <out>.BASELINE.md 变更报告"
        "+baseline_diff JSON 键；离线可用；单批次作用域（--corpus 不转发）",
    )
    ap.add_argument(
        "--text-triage",
        default=None,
        help="v10.2.0 F112 文本诚信筛查：对文档（.md/.txt/.html/.docx 直读）扫描 "
        "tortured-phrase 样本词表（references/data/tortured_phrases.json，或 "
        "--triage-lexicon 自定义）→ 默认报告 <输入 stem>_triage.md（--out PATH 指定）；"
        "--json-out PATH 写 {version,text_triage} JSON；控制台统计；advisory 仅线索"
        "不改判定；--strict 有命中返回 1",
    )
    ap.add_argument(
        "--triage-lexicon",
        default="",
        help="v10.2.0 F112 自定义词表 JSON（{phrases:[{phrase,intended,note}]} / "
        "字符串列表 / {phrase:intended}）",
    )
    ap.add_argument(
        "--bundle",
        action="store_true",
        help="v10.0.0 F110 可验证审计包：运行结束把本次产物（报告/JSON/sidecars/导出）"
        "+ manifest.json（逐文件 sha256/字节数/引擎版本/输入指纹）打成 zip；"
        "配 --bundle-key 则追加 HMAC-SHA256 签名",
    )
    ap.add_argument(
        "--bundle-out",
        default="",
        help="v10.0.0 F110 审计包输出路径（默认 <out stem>.bundle.zip）",
    )
    ap.add_argument(
        "--bundle-key",
        default="",
        help="v10.0.0 F110 HMAC 签名密钥文件（--bundle 签名 / --verify-bundle 验签）",
    )
    ap.add_argument(
        "--verify-bundle",
        default=None,
        help="v10.0.0 F110 离线验证审计包（逐文件哈希/缺失/多余/重复/签名；PASS rc=0 / FAIL rc=2）",
    )
    ap.add_argument(
        "--stream",
        default="",
        help="v9.8.0 F108 流式 JSONL：逐行一条引用 JSON → 逐条核验 → 逐行结果"
        " JSONL+尾行 stream_summary（默认 stdout 可管道，人话走 stderr；"
        "--stream-out/--json-out 落文件）+ <out>.cursor 游标续跑（输入 md5 绑定，"
        "输入变更重置）；坏行 unverified/非对象 invalid 行级隔离；"
        "批次级注记（multiplicity/clone/graph）不适用",
    )
    ap.add_argument(
        "--stream-out",
        default="",
        help="v9.8.0 F108 流式结果 JSONL 输出路径（默认 '-'=stdout；落文件时"
        "生成 <out>.cursor 与 <out>.summary.json）",
    )
    ap.add_argument(
        "--corpus",
        default="",
        help="v8.5.0 F95 语料库审计模式：目录级逐文件隔离核验（.json/.bib/.ris/.md"
        "，按文件名排序，上限 200 文件）+聚合报告（判定分布/错误码 top/逐文件表）"
        "+指纹增量缓存（未变更文件零重验，状态落 <out>.corpus-state.json）；"
        "继承 --profile/--offline 及判定相关旗标（timeout/strict/cn/proxy 等）",
    )
    ap.add_argument(
        "--recover",
        action="store_true",
        help="v9.2.0 F102 可恢复性候选：对 invalid/unverified 条目用题名在 "
        "Crossref+OpenAlex 双源检索候选文献（DOI+相似度）→ 附 <out>.recover.md "
        "与 recovery_candidates JSON 键——注记级绝不改判定，需联网（offline 跳过）；单批次作用域（--corpus 逐文件重入形态不转发）",
    )
    ap.add_argument(
        "--repair",
        action="store_true",
        help="对 partial/invalid 条目生成字段级修复建议（sidecar 三件："
        ".repair.md/.repaired.json/.repaired.bib；不改原始文献文件）",
    )
    ap.add_argument("--timeout", type=float, default=10.0, help="单 URL 超时秒数（默认 10）")
    ap.add_argument("--interval", type=float, default=1.0, help="请求间隔秒数（默认 1.0）")
    ap.add_argument(
        "--check-document",
        default="",
        help="v4.4.0 单文件模式:仅给文档路径(含参考文献节)即一体化核验;"
        "或配合 --refs 做文档级上下文核验:解析 in-text "
        "引用标记([12]/[1-4]/(Author, Year)/doi.org 链接),绑定 --refs "
        "核验结果并做锚词匹配(需与 --refs 同用)。"
        "v9.0.0 文档直读：.docx/.html/.txt/.md 均可直喂（.docx 用 stdlib 解压解析）",
    )
    ap.add_argument(
        "--anchor-threshold",
        type=float,
        default=0.34,
        help="上下文核验锚词率阈值(默认 0.34;低于=疑似错配引文,人工复核)",
    )
    ap.add_argument(
        "--preflight",
        action="store_true",
        help="v3.7.0 注册库预检面板:核验前探测各官方源可达性(3s 超时)," "弱网环境先看状态再跑批",
    )
    ap.add_argument(
        "--preset",
        choices=["submission", "deep"],
        default="",
        help="v3.12 场景预设：submission=投稿前参考文献终检"
        "（--strict 严格退出码 + --export gbt7714,bibtex,csv 组合，"
        "判定语义不变，只打包常用旗标）；deep=v5.2 深度研究档"
        "（discover 上限抬至 25、超时下限 20s；搜索预算 ≤40 轮由"
        " agent 侧遵守，建议配 --workers 8）",
    )
    ap.add_argument(
        "--grill",
        metavar="REPORT_JSON",
        default="",
        help="v3.14 对抗审查：对已生成的 JSON 报告出「审稿人预演」问题单"
        "（逐条最强挑战+清单级追问，纯模板零网络，不改变任何判定）",
    )
    ap.add_argument(
        "--explain",
        type=int,
        metavar="N",
        default=None,
        help="v3.12 跑批后对第 N 条输出判定链人话解释"
        "（判定语义/依据步骤/错误码/注记/完整度/建议动作）",
    )
    ap.add_argument(
        "--doctor",
        action="store_true",
        help="v3.10 环境自检：零外呼体检（版本/缓存/配置/文件形态），"
        "配合 --net 加测各学术注册库连通性与延迟；FAIL 存在时退出码 1",
    )
    ap.add_argument(
        "--net", action="store_true", help="--doctor 配套：加测注册库连通性探针（单独使用无效果）"
    )
    ap.add_argument(
        "--cn",
        action="store_true",
        help="CN 韧性预设(v3.6)：超时下限 25s；DOI.org 三试全败时回源 "
        "api.crossref.org 同构 CSL(独立主机)；其余逻辑不变",
    )
    ap.add_argument(
        "--profile",
        choices=["general", "medical"],
        default="general",
        help="信源预设：medical=医学期刊层域名扩展(Cochrane/CTS/NMPA/CDC/万方等)+社区层降级警示",
    )
    ap.add_argument(
        "--export",
        help="附加导出，逗号分隔：bibtex（仅verified，可直接进论文）/ "
        "gbt7714（v3.6 GB/T 7714-2025 参考文献表,注册库元数据为准）/ "
        "ris（v3.7 RIS,Zotero/EndNote 通用）/ "
        "csv（全量审计台账）/ auditjson（v1.9 透明工作底稿：逐项检查明细）",
    )
    ap.add_argument(
        "--format",
        choices=["md", "html"],
        default="md",
        help="报告格式：md（默认）或 html（自包含单文件，零外链，可直接分享/存档）",
    )
    ap.add_argument(
        "--easy",
        action="store_true",
        help="傻瓜模式：自动识别医学引用启用医学预设，验证后自动导出 bibtex+csv，无需其他参数",
    )
    ap.add_argument(
        "--openalex-key",
        default="",
        help="OpenAlex API key（2026-02 起生产调用需要；也可用环境变量 OPENALEX_API_KEY）",
    )
    ap.add_argument(
        "--require-version",
        action="store_true",
        help="v6.4.0 M3 严格档：多修订版本 arXiv 引用未指定版本号时"
        "降 partial 人工确认版本（默认 off——仅注记不降级；"
        "未指定版本绝不判 invalid）",
    )
    ap.add_argument(
        "--judge-url",
        default="",
        help="L4 外置裁判端点（OpenAI 兼容 /chat/completions,如 ollama/llama-server;"
        "自备模型,cite-holmes 只出框架——零依赖不破）",
    )
    ap.add_argument(
        "--judge-model",
        default="qwen3.8-27b",
        help="L4 裁判模型名（配合 --judge-url；URL 带 /v1=OpenAI 兼容,否则=ollama 原生 think:false+结构化输出）",
    )
    ap.add_argument(
        "--no-contexts",
        action="store_true",
        help="关闭 L3 引文语境层（v3.0.0 默认开：verified 引文拉取 S2 引用语境/学界评价）",
    )
    ap.add_argument(
        "--ncbi-key",
        default="",
        help="NCBI E-utilities API key（3→10 req/s 提速并行批验证；"
        "也可用环境变量 NCBI_API_KEY）",
    )
    ap.add_argument(
        "--s2-key",
        default="",
        help="Semantic Scholar API key（免钥为共享限速池；也可用环境变量 S2_API_KEY）",
    )
    ap.add_argument(
        "--nli-url",
        default="",
        help="L2 NLI 第三票服务(nli_service.py;弃权式,分歧标人工复核不翻案)",
    )
    ap.add_argument(
        "--fast-judge-url",
        default="",
        help="fast-judge 预筛服务(任何 OpenAI 兼容端点;小型分类器即可——仅对语义"
        "待定且无官方文本可升级的条目做预筛,高置信 SUPPORTS 只加参考"
        "note 永不判定;默认关闭)",
    )
    ap.add_argument(
        "--fast-judge-threshold",
        type=float,
        default=0.95,
        help="fast-judge 预筛 note 触发阈值(默认 0.95=校准曲线选定:"
        "SUPPORTS 精度 0.82/覆盖 0.32;模型过度自信,top 桶 0.97 置信"
        "实际 acc 0.77——故产品姿态=note-only 永不判定;精度优先可调 0.99)",
    )
    ap.add_argument(
        "--retraction-cache",
        default="",
        help="撤稿本地缓存 JSON 索引（Crossref GitLab dump 构建,63k+ DOI;"
        "命中零网络,离线可用;未配置走 Crossref 在线查询）",
    )
    ap.add_argument(
        "--mailto",
        default="",
        help="联系邮箱：进入 Crossref polite pool（限速更宽松），机构/CI 用户建议配置",
    )
    ap.add_argument(
        "--workers",
        type=int,
        default=4,
        help="引用并行验证线程数（默认 4；1=串行；offline 模式自动串行）。"
        "条与条独立，整批耗时约 ÷N；v1.10 新增",
    )
    ap.add_argument(
        "--no-cache",
        action="store_true",
        help="关闭持久磁盘缓存（v1.12 默认开：TTL 内复跑直接复用稳定判定，零外呼）",
    )
    ap.add_argument(
        "--cache-ttl",
        type=float,
        default=168.0,
        help="磁盘缓存有效期小时数（默认 168=7 天；撤稿状态等可变信息以 TTL 为界）",
    )
    ap.add_argument(
        "--cache-path",
        default="~/.cache/cite-holmes/cache.sqlite3",
        help="磁盘缓存文件路径（默认 ~/.cache/cite-holmes/cache.sqlite3）",
    )
    ap.add_argument(
        "--refresh-cache", action="store_true", help="绕过缓存读取强制重验（结果仍回写缓存）"
    )
    ap.add_argument(
        "--proxy",
        default="",
        help="显式 HTTP(S) 代理地址（如 http://127.0.0.1:7890）；"
        "不指定时自动遵循 HTTP_PROXY/HTTPS_PROXY 环境变量",
    )
    args = ap.parse_args()
    _bundle_files = []
    if getattr(args, "describe", False) or getattr(args, "describe_md", False):
        _dmode = "--describe-md" if getattr(args, "describe_md", False) else "--describe"
        if getattr(args, "describe", False) and getattr(args, "describe_md", False):
            print("❌ --describe 与 --describe-md 互斥", file=sys.stderr)
            return 2
        _conf = [lbl for lbl, on in (
            ("--verify-bundle", getattr(args, "verify_bundle", None) is not None),
            ("--text-triage", getattr(args, "text_triage", None) is not None),
            ("--stream", bool(getattr(args, "stream", ""))),
            ("--corpus", bool(getattr(args, "corpus", ""))),
            ("--plan", bool(getattr(args, "plan", ""))),
            ("--grill", bool(getattr(args, "grill", ""))),
            ("--next-round", bool(getattr(args, "next_round", ""))),
            ("--doctor", bool(getattr(args, "doctor", False))),
        ) if on]
        if _conf:
            print(f"❌ {_dmode} 与早期模式互斥：{', '.join(_conf)}（请单独运行）",
                  file=sys.stderr)
            return 2
        _archive_warn_ignored(args, _dmode)
        _ROOT._bundle_warn_ignored(args, _dmode)
        if getattr(args, "json_out", ""):
            print(f"[describe] --json-out 已忽略（用 --out 写文件）", file=sys.stderr)
        if getattr(args, "out", None):
            _dcol = _describe_out_guard(args, args.out)
            if _dcol:
                print(f"❌ 输出路径不得覆盖 {_dcol} 路径（--out）", file=sys.stderr)
                return 2
        return _ROOT._describe_cmd(args, ap)
    if getattr(args, "verify_bundle", None) is not None:
        _archive_warn_ignored(args, "--verify-bundle")
        return _ROOT._verify_bundle_cmd(args)
    if getattr(args, "archive_stats", ""):
        if getattr(args, "archive_db", ""):
            print("❌ --archive-db 与 --archive-stats 互斥（写入与统计分开跑）",
                  file=sys.stderr)
            return 2
        _ROOT._bundle_warn_ignored(args, "--archive-stats")
        return _ROOT._archive_stats_cmd(args)
    if getattr(args, "text_triage", None) is not None:
        _archive_warn_ignored(args, "--text-triage")
        _ROOT._bundle_warn_ignored(args, "--text-triage")
        return _ROOT._text_triage_cmd(args)
    if getattr(args, "triage_lexicon", ""):
        print("[text-triage] --triage-lexicon 未配 --text-triage（已忽略）",
              file=sys.stderr)
    if getattr(args, "bundle", False):
        _bprc = _ROOT._bundle_preflight(args)
        if _bprc:
            return _bprc
    elif getattr(args, "bundle_out", "") or getattr(args, "bundle_key", ""):
        print("[bundle] --bundle-out/--bundle-key 未配 --bundle（已忽略）", file=sys.stderr)
    if getattr(args, "stream", "") and getattr(args, "corpus", ""):
        print("[stream] --stream 与 --corpus 互斥——已按 --stream 执行",
              file=sys.stderr)
    if getattr(args, "corpus", "") and not getattr(args, "stream", ""):
        # v8.5.0 F95 语料库审计：文件隔离+聚合+增量（早期分支——逐文件重入
        # main_with_args 复用全管线，与合并批 --refs-dir 语义互补不重叠）
        _ROOT._bundle_warn_ignored(args, "--corpus")
        return _corpus_run(args)
    # v7.0.0（深评事故建议）：默认报告不再落 CWD——有输入文件时落到输入同目录。
    # 显式性由 argparse None-default 判定（v7.0.0 自审计修正：sys.argv 哨兵在
    # main_with_args([...]) 程序化调用形态下失真——读不到调用方参数列表）
    _out_given = args.out is not None
    if not _out_given:
        args.out = "verify_report.md"
        _inp = args.refs or getattr(args, "check_document", "") or ""
        if _inp and os.path.isfile(_inp):
            args.out = os.path.join(os.path.dirname(os.path.abspath(_inp)), "verify_report.md")
    if getattr(args, "research_profile", ""):  # v5.3.0 F33 档案默认值（显式旗标优先）
        _profile_applied = _ROOT.apply_research_profile(args.research_profile, args)
        if _profile_applied is None:
            return 2  # 硬错误已打印
        if _profile_applied:
            print(
                f"[profile] 研究档案已应用（{os.path.basename(args.research_profile)}）："
                + "；".join(_profile_applied)
                + "——显式旗标优先，判定语义不变"
            )
    if getattr(args, "check_paper", ""):  # v6.1.0 F51 投稿前审计包：组合旗标不改判定语义
        args.check_document = args.check_paper  # 同一条稿件解析通路（复用不重造）
        args.audit_mode = True
        args.strict = True
        _user_exp = [x for x in (args.export or "").split(",") if x]
        for _e in ("gbt7714", "bibtex", "csv"):
            if _e not in _user_exp:
                _user_exp.append(_e)
        args.export = ",".join(_user_exp)
        print(
            "[check-paper] 投稿前审计包：--check-document + --audit-mode + "
            "--strict + GB/T/BibTeX 导出已组合，另出 INDEX 就绪总览"
            "（判定语义与逐项模式完全一致）"
        )
    if getattr(args, "preset", "") == "submission":  # v3.12 投稿终检预设:组合旗标不改判定语义
        args.strict = True
        args.export = args.export or "gbt7714,bibtex,csv"
        print(
            f"[preset] submission：--strict + --export {args.export} 已组合"
            "（投稿前一键终检；判定语义与默认模式完全一致。"
            "注意 --strict 语义含绕过磁盘缓存读——复跑为全量外呼）"
        )
    if getattr(args, "preset", "") == "deep":  # v5.2.0 深度研究档（Google DR 分档借鉴）
        args.discover_limit = max(int(args.discover_limit or 10), 25)
        args.timeout = max(float(args.timeout or 10.0), 20.0)
        print(
            "[preset] deep：discover 上限 25 · 超时 ≥20s（搜索预算 ≤40 轮由 agent 侧"
            "遵守，建议配 --workers 8；判定语义与默认模式完全一致）"
        )
    _policy = None
    if getattr(args, "source_policy", ""):
        _policy = _ROOT._parse_source_policy(args.source_policy)
        if _policy is None:
            print(
                "❌ --source-policy 格式不合法（支持 journal_only / "
                "allow-domain=a.org|b.org / deny-domain=x.com；逗号分段、竖线分域）",
                file=sys.stderr,
            )
            return 2
        _pol_desc = [
            k
            for k, v in (
                ("journal_only", _policy["journal_only"]),
                ("allow-domain", _policy["allow"]),
                ("deny-domain", _policy["deny"]),
            )
            if v
        ]
        print(
            f"[policy] 信源政策已装载：{' + '.join(_pol_desc)}"
            "（discover 期策展过滤；核验期注记不改判定）"
        )
    _arc_inactive = bool(
        getattr(args, "stream", "") or getattr(args, "grill", "")
        or getattr(args, "next_round", "") or getattr(args, "doctor", False)
        or (getattr(args, "plan", "")
            and not (args.refs or args.claims or args.discover
                     or args.check_document or args.demo)))
    if not _arc_inactive:
        _arc_rc = _archive_db_preflight(args)
        if _arc_rc:
            return _arc_rc
    if getattr(args, "plan", ""):  # v5.2.0 F28 计划工件：校验+渲染（可独立子命令式退出）
        try:
            with open(os.path.expanduser(args.plan), encoding="utf-8") as f:
                _plan_doc = json.load(f)
        except (OSError, ValueError) as e:
            print(f"❌ 研究计划读取失败：{e}（--plan 需要结构化 JSON 计划）", file=sys.stderr)
            return 2
        _plan_warns = _ROOT.render_plan_artifact(_plan_doc, args.plan_out or "research_plan.md")
        if _plan_warns is None:
            return 2  # 硬错误已在函数内打印
        if _plan_warns:
            print(
                f"[plan] 计划工件已渲染，{len(_plan_warns)} 项 WARN（CALIBRATE "
                "要素缺失——agent 侧补齐默认值后可重跑校验）"
            )
        if not (args.refs or args.claims or args.discover or args.check_document or args.demo):
            _archive_warn_ignored(args, "--plan")
            _ROOT._bundle_warn_ignored(args, "--plan")
            return 0  # 仅计划模式：渲染完即退（协作定稿后用户可编辑再执行）
    if getattr(args, "grill", ""):
        _ROOT._bundle_warn_ignored(args, "--grill")
        _archive_warn_ignored(args, "--grill")
        gpath = os.path.expanduser(args.grill)
        if not os.path.isfile(gpath):
            print(f"❌ 报告文件不存在：{gpath}（--grill 需要一次真实核验产出的 JSON 报告）")
            return 2
        try:
            with open(gpath, encoding="utf-8") as f:
                doc = json.load(f)
        except (ValueError, UnicodeDecodeError) as e:
            print(
                f"❌ 不是有效的 JSON 报告：{gpath}（{type(e).__name__}）——"
                "请先跑一次 --refs 核验生成报告"
            )
            return 2
        if not (doc.get("results") or []):
            print(f"❌ {gpath} 内无 results 字段——请提供本工具生成的完整 JSON 报告")
            return 2
        items = _ROOT.grill_report(doc.get("results") or [])
        sc = doc.get("scorecard") or {}
        out = args.out if _out_given else gpath.rsplit(".", 1)[0] + "_grill.md"
        with open(out, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_grill_md(items, sc))
        n_q = sum(len(x["questions"]) for x in items)
        print(f"[grill] 对抗审查问题单：{len(items)} 条引用 · {n_q} 个挑战问题 → {out}")
        print("[grill] 判定不变（自查工具）；逐条作答后再投稿。")
        return 0
    if getattr(args, "next_round", ""):  # v5.5.0 F41 下一轮种子（零网络，独立退出）
        _ROOT._bundle_warn_ignored(args, "--next-round")
        _archive_warn_ignored(args, "--next-round")
        _nr_path = os.path.expanduser(args.next_round)
        if not os.path.isfile(_nr_path):
            print(
                f"❌ 报告文件不存在：{_nr_path}（--next-round 需要一次核验的 JSON 报告）",
                file=sys.stderr,
            )
            return 2
        try:
            with open(_nr_path, encoding="utf-8") as f:
                _nr_doc = json.load(f)
            _nr_out = (
                _nr_path.rsplit(".", 1)[0] if "." in _nr_path else _nr_path
            ) + "_next_round.json"
            _nr_out, _nr_n = _ROOT.build_next_round(_nr_doc, _nr_out)
        except (ValueError, OSError) as e:
            print(f"❌ 下一轮种子生成失败：{e}", file=sys.stderr)
            return 2
        print(
            f"[next-round] 重验骨架：{_nr_out}（{_nr_n} 条未决："
            "partial/unreachable/unverified；invalid 不回收）——修订后作 --refs 输入"
        )
        return 0
    if getattr(args, "doctor", False):
        _ROOT._bundle_warn_ignored(args, "--doctor")
        _archive_warn_ignored(args, "--doctor")
        return _ROOT.run_doctor(
            net=getattr(args, "net", False),
            timeout=min(args.timeout, 8.0),
            cache_path=args.cache_path,
        )
    # v9.5.0 F105 审计必修5：基线早期校验——非法基线零产物 rc=2（先于核验/网络/
    # --recover/--trace），形态预检与 build_baseline_diff 同口径
    _baseline_prev = None
    if getattr(args, "baseline", None) is not None:
        _bp_path = os.path.expanduser(str(args.baseline).strip())
        if not _bp_path:
            print("❌ 基线读取/解析失败：--baseline 路径为空", file=sys.stderr)
            return 2
        try:
            with open(_bp_path, encoding="utf-8") as _bf:
                _baseline_prev = json.load(_bf)
            _ROOT._f105_validate_baseline(_baseline_prev)
        except (OSError, ValueError, TypeError, json.JSONDecodeError) as _be:
            print(f"❌ 基线读取/解析失败：{_be}", file=sys.stderr)
            return 2
    medical = args.profile == "medical"
    _ROOT._net_reset()  # 断路器+全局网络降级状态按批次重置（v1.6/v1.10）
    if args.proxy.strip():
        proxy = args.proxy.strip()
        if "://" not in proxy:
            proxy = "http://" + proxy
        urllib.request.install_opener(
            urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            )
        )
        print(f"[proxy] 显式代理已启用：{proxy}")
    if getattr(args, "cn", False) and args.timeout < 25:
        args.timeout = 25.0  # --cn 超时下限(v3.6):跨国 RTT 抖动下不误判 unreachable
    if getattr(args, "preflight", False):
        # v3.7.0 注册库预检面板:3s 探测,弱网先看状态再跑批(CN 韧性可观测化)
        import socket as _sk

        print("== 注册库预检(3s 超时) ==")
        for name, host, port in (
            ("DOI.org", "doi.org", 443),
            ("PubMed E-utilities", "eutils.ncbi.nlm.nih.gov", 443),
            ("arXiv", "export.arxiv.org", 443),
            ("Crossref", "api.crossref.org", 443),
            ("Semantic Scholar", "api.semanticscholar.org", 443),
            ("Wayback", "web.archive.org", 443),
        ):
            t0 = time.time()
            try:
                _sk.create_connection((host, port), timeout=3)
                st = f"✓ 可达 ({(time.time()-t0)*1000:.0f}ms)"
            except Exception as e:
                st = f"✗ 不可达({type(e).__name__})"
            print(f"  {name:20s} {st}")
    args.cache = not args.no_cache
    args.cache_path = os.path.expanduser(args.cache_path)
    _ROOT._OPTS.update(
        {
            "openalex_key": args.openalex_key or os.environ.get("OPENALEX_API_KEY", ""),
            "require_version": bool(args.require_version),
            "s2_key": args.s2_key or os.environ.get("S2_API_KEY", ""),
            "ncbi_key": args.ncbi_key or os.environ.get("NCBI_API_KEY", ""),
            "retraction_cache": args.retraction_cache.strip(),
            "nli_url": args.nli_url.strip(),
            "fast_judge_url": args.fast_judge_url.strip(),
            "fast_judge_threshold": args.fast_judge_threshold,
            "mailto": args.mailto.strip(),
            "contexts": not args.no_contexts,
            "cn_mode": bool(getattr(args, "cn", False)),
            "judge_url": args.judge_url.strip(),
            "judge_model": args.judge_model.strip(),
        }
    )
    if getattr(args, "stream", ""):
        # v9.8.0 F108 流式 JSONL（公共初始化之后：proxy/--cn/_OPTS/cache 均生效）
        _archive_warn_ignored(args, "--stream")
        _ROOT._bundle_warn_ignored(args, "--stream")
        return _stream_run(args)

    refs = None
    if getattr(args, "demo", False) and not args.refs and not args.claims:
        _demo = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "examples", "demo_refs.json"
        )
        try:
            with open(_demo, encoding="utf-8") as f:
                refs = json.load(f)
        except OSError:
            # v6.2.0 安装态（uvx/pip wheel）不随带 examples/——给可操作指引而非堆栈
            print(
                "❌ --demo 样例文件不在当前安装形态中（wheel 分发仅含引擎与 MCP 层）。"
                "替代：用 --refs 指向自己的引用清单（JSON/BibTeX 均可），或从 "
                "GitHub 仓库 docsor1212/cite-holmes 获取完整目录后跑 --demo。"
            )
            return 2
        print(f"[demo] 内置样例清单 {len(refs)} 条（含 3 处预埋伪造）——体验五态判定全流程")
    if getattr(args, "discover", "") and not args.refs and not args.claims and not refs:
        if args.offline:
            print("❌ 文献发现需要联网检索——--offline 模式不适用", file=sys.stderr)
            return 2
        _drefs, _dnotes = _ROOT.discover_refs(
            args.discover,
            args.discover_limit,
            args.timeout,
            since=getattr(args, "discover_since", None),
            sort=getattr(args, "discover_sort", "relevance"),
            policy=_policy,
        )
        for _n in _dnotes:
            print(f"[discover] {_n}")
        if getattr(args, "trace", ""):
            _ROOT._trace_append(
                args.trace,
                "discover",
                {
                    "topic": args.discover,
                    "limit": args.discover_limit,
                    "命中": f"{len(_drefs)} 条（去重+政策过滤后）",
                    "notes": "；".join(_dnotes) or "（无）",
                },
            )
        if _drefs:
            refs = _drefs
            print(f"[discover] 双源命中 {len(refs)} 条（去重后）——进入核验栈，出生即核验")
        else:
            print("❌ 文献发现双源零命中——请换检索词或检查网络", file=sys.stderr)
            return 2
    if getattr(args, "check_document", "") and not refs and not args.refs and not args.claims:
        # v4.4.0 单文件一体化：--check-document 独用=从文档自身「参考文献」
        # 节提取清单再全量核验——dogfood 实录同一文件传两遍是最大使用摩擦
        # （审计 P2：not refs 守卫——否则无条件覆盖 demo/discover 已装载清单）
        try:
            _doctext = _ROOT.read_document_text(args.check_document)
        except (OSError, ValueError) as e:
            print(f"❌ 读取文档失败：{e}", file=sys.stderr)
            return 2
        refs = _ROOT.parse_markdown_refs(_doctext)
        if refs:
            print(f"[one-file] 自文档参考文献节提取 {len(refs)} 条（GB/T/Vancouver）")
    if (
        getattr(args, "refs_dir", "") and not refs and not args.refs and not args.claims
    ):  # v5.5.0 审计 P2-3：互斥序对齐 discover/_ROOT.check_document
        _rd = os.path.expanduser(args.refs_dir)
        if os.path.isfile(_rd):
            _files = [_rd]
        elif os.path.isdir(_rd):
            _files = _ROOT.scan_ref_dir(_rd)
        else:
            print(f"❌ --refs-dir 路径不存在：{_rd}", file=sys.stderr)
            return 2
        if not _files:
            print(f"❌ {_rd} 下没有 .json/.bib/.ris/.md 引用文件", file=sys.stderr)
            return 2
        refs = []
        for _fp in _files:
            try:
                _part = _ROOT.load_refs_file(_fp)
            except (OSError, ValueError) as e:
                print(f"[refs-dir] 跳过 {_fp}（{type(e).__name__}）", file=sys.stderr)
                continue
            if _part:
                refs.extend(_part)
                print(f"[refs-dir] {_fp}: {len(_part)} 条")
        if not refs:
            print("❌ 文献库批量装载为 0 条（全部文件空或无法解析）", file=sys.stderr)
            return 2
        print(f"[refs-dir] 批量装载 {len(refs)} 条（来自 {len(_files)} 个文件）——进入核验栈")
    if not args.refs and not args.claims and not refs:
        print(
            "❌ 需要 --refs 或 --claims 之一；--check-document 指向含「参考文献」节"
            "的文档（v4.4.0 单文件模式）；--discover 主题检索（v4.5.0 文献发现）；"
            "或 --demo 零门槛体验",
            file=sys.stderr,
        )
        return 2
    try:
        if args.claims:
            refs = json.loads(args.claims)
        elif args.refs:
            refs = _ROOT.load_refs_file(args.refs)  # v1.9：JSON 或 BibTeX 自动识别
    except (OSError, json.JSONDecodeError, ValueError) as e:
        print(f"❌ 读取引用清单失败：{e}", file=sys.stderr)
        print(
            "   支持 JSON 数组（research_refs.json）、BibTeX（--refs refs.bib）或 RIS（--refs refs.ris）",
            file=sys.stderr,
        )
        return 2
    if not isinstance(refs, list) or not refs:
        print("❌ 引用清单须为非空数组（JSON、BibTeX 或 RIS）", file=sys.stderr)
        return 2

    if args.easy:
        # 傻瓜模式：有 PMID/PubMed 信号 → 直接启用医学预设；仅医学期刊域命中
        # （如万方）需 ≥2 条才触发——v1.8 修复：单条万方来源的技术类清单被误判成医学清单
        hints = False
        med_hits = 0
        for r in refs:
            if not isinstance(r, dict):
                continue
            u = str(r.get("url") or "")
            if str(r.get("pmid") or "").strip() or "pubmed" in u.lower():
                hints = True
                break
            # v4.2.0：中文医学注册库升为无条件 journal 层后，「medical 才升层」
            # 信号对它们失效——改用显式注册库清单计数
            if re.search(r"(wanfangdata|cnki|yiigle|cqvip)\.", u.lower()):
                med_hits += 1
                continue
            try:
                if (
                    _ROOT.classify_tier(u, True) == "journal"
                    and _ROOT.classify_tier(u, False) == "blog"
                ):
                    med_hits += 1
            except Exception:
                pass
        if not hints and med_hits >= 2:
            hints = True
        if hints:
            args.profile = "medical"
        if not args.export:
            args.export = "bibtex,csv"
        medical = args.profile == "medical"
        print(f"[easy] 傻瓜模式：医学预设={'开' if medical else '关'}；自动导出 {args.export}")

    def _safe_verify_one(i, ref):
        # 单条坏数据（非对象/标量）确凿 invalid；处理异常降 unverified+转人工
        # （v5.8.0 语义保真：程序故障≠确凿判死），两类都绝不拖垮整批
        if not isinstance(ref, dict):
            return {
                "index": i,
                "title": str(ref)[:48],
                "url": "",
                "doi": "",
                "pmid": "",
                "arxiv": "",
                "source": "",
                "year": None,
                "tier": "-",
                "semantic": "",
                "verdict": "invalid",
                "http_status": None,
                "note": "条目不是对象",
                "needs_human_check": False,
                "checks": {},
            }
        # v1.12 持久磁盘缓存：TTL 内复用稳定判定（复跑零外呼）；--strict 绕过读保 CI
        # 诚实；--refresh-cache 绕过读但仍写；offline 不读不写（offline 判定不可入库）。
        # 仅带标识符(doi/url/pmid/arxiv)的引用入缓存——与批内缓存同口径；
        # 纯标题引用不走磁盘缓存（其判定多为结构性 invalid，无外呼可省）
        dc_key = (
            _ROOT._dc_key(ref, args.profile)
            if (args.cache and not args.offline and _ROOT._cache_key(ref))
            else ""
        )
        if dc_key and not args.strict and not args.refresh_cache:
            hit = _ROOT._dc_get(_ROOT._dc_path(args), dc_key, args.cache_ttl)
            if hit is not None:
                r, age_h = hit
                r = dict(r)
                r["index"] = i
                try:  # v9.3.0 F103 审计必修2：缓存键不含卷/期/页，命中后按当前引用重建
                    r["locator_audit"] = _ROOT.build_locator_audit(ref, r)
                except Exception:
                    r["locator_audit"] = {}
                try:  # v9.4.0 F104 审计必修5：字段/格式审计独立 try（互不拖累，失败置空）
                    r["field_audit"] = _ROOT.build_field_audit(ref, r)
                except Exception:
                    r["field_audit"] = {}
                try:
                    r["format_audit"] = _ROOT.build_format_audit(ref, r)
                except Exception:
                    r["format_audit"] = {}
                r["note"] = (
                    (r.get("note") + "；") if r.get("note") else ""
                ) + f"磁盘缓存命中（{age_h:.0f}h 前验证；--refresh-cache 强制重验）"
                return r
        try:
            r = _ROOT.verify_one(ref, i, args.offline, args.timeout, medical)
        except Exception as e:
            # v5.8.0 语义保真：程序故障≠机械层确凿判死——invalid 的语义保留给
            # 真实伪造（评测 errorHandling 点名），故障条目降 unverified+转人工；
            # 审计 P2：回填原始标识符，--next-round 骨架不退化为纯标题重试
            return {
                "index": i,
                "title": str(ref.get("title") or "")[:48] or "(无标题)",
                "url": str(ref.get("url") or ""),
                "doi": str(ref.get("doi") or ""),
                "pmid": str(ref.get("pmid") or ""),
                "arxiv": str(ref.get("arxiv") or ""),
                "source": str(ref.get("source") or ""),
                "year": ref.get("year"),
                "tier": "-",
                "semantic": "",
                "verdict": "unverified",
                "http_status": None,
                "note": f"条目处理异常（{type(e).__name__}）——非判定结果，"
                f"建议 --refresh-cache 重跑；持续复现请反馈",
                "needs_human_check": True,
                "checks": {},
            }
        if dc_key and r.get("verdict") in _ROOT._DC_CACHEABLE:
            _ROOT._dc_put(_ROOT._dc_path(args), dc_key, r)
        return r

    results = [None] * len(refs)
    workers = max(1, int(args.workers or 1))
    _batch_t0 = time.time()
    _batch_done = [0]

    def _maybe_progress():
        # v8.8.0 F98 大批次可观测性：stderr 进度行（不影响报告/stdout 结构）
        if not getattr(args, "progress", False):
            return
        _batch_done[0] += 1
        if _batch_done[0] % 25 == 0 or _batch_done[0] == len(refs):
            el = time.time() - _batch_t0
            eta = (el / _batch_done[0]) * (len(refs) - _batch_done[0])
            print(
                f"[progress] {_batch_done[0]}/{len(refs)} 条 "
                f"（耗时 {el:.1f}s，预计剩余 {eta:.1f}s）",
                file=sys.stderr,
            )

    def _throughput_line():
        if not getattr(args, "progress", False) or len(refs) < 10:
            return
        el = max(1e-6, time.time() - _batch_t0)
        print(
            f"[progress] 吞吐 {len(refs) / el * 60:.0f} 条/分钟（{len(refs)} 条 / {el:.1f}s）",
            file=sys.stderr,
        )

    if args.offline or workers <= 1 or len(refs) <= 1:
        # 串行路径（offline 模式 / --workers 1 / 单条）：保留逐条 interval 控频
        for i, ref in enumerate(refs, 1):
            r = _safe_verify_one(i, ref)
            results[i - 1] = r
            print(f"[{i}/{len(refs)}] {_ROOT.VERDICT_ZH[r['verdict']]} {r['title'][:40]}")
            _maybe_progress()
            if not args.offline and i < len(refs) and args.interval > 0:
                time.sleep(args.interval)
        _throughput_line()
    else:
        # v1.10 引用级并行验证：条与条相互独立（共享状态仅断路器/限速器，均已加锁），
        # 整批耗时约 ÷workers——跨国数据库验证慢的机制层缓解。进度行按完成顺序
        # 打印（带真实序号），最终结果按 index 有序回填，报告/JSON 顺序与串行一致。
        # 并行下不做逐条 interval（并发本身就是节流；单主机礼貌由断路器+限速锁保证）。

        def _task(i, ref):
            # 双保险：任何意外异常都降 unverified+转人工（v5.8.0 语义保真），
            # 绝不拖垮整批
            try:
                return _safe_verify_one(i, ref)
            except Exception as e:
                return {
                    "index": i,
                    "title": (
                        str(ref.get("title") if isinstance(ref, dict) else ref)[:48] or "(无标题)"
                    ),
                    "url": "",
                    "doi": "",
                    "pmid": "",
                    "arxiv": "",
                    "source": "",
                    "year": None,
                    "tier": "-",
                    "semantic": "",
                    "verdict": "unverified",
                    "http_status": None,
                    "note": f"条目处理异常（{type(e).__name__}）——非判定结果，"
                    f"建议 --refresh-cache 重跑；持续复现请反馈",
                    "needs_human_check": True,
                    "checks": {},
                }

        with ThreadPoolExecutor(max_workers=min(workers, len(refs))) as ex:
            # v1.10 批内缓存（领导者-跟随者）：同 DOI/URL/PMID/arXiv 只验证一次。
            # 并行下两条同键引用会同时起飞，「先查缓存后存储」永远轮空——④c 真网
            # 验收抓到，改为派发前去重：首个入键者为领导者，其余为跟随者，待领导者
            # 完成后复制判定（跟随者零网络调用）。
            futs = {}
            leader_of, followers = {}, {}
            for i, ref in enumerate(refs, 1):
                key = _ROOT._cache_key(ref) if isinstance(ref, dict) else ()
                if key and key in leader_of:
                    followers.setdefault(leader_of[key], []).append(i)
                    continue
                if key:
                    leader_of[key] = i
                futs[i] = ex.submit(_task, i, ref)
            for fut in as_completed(futs.values()):
                r = fut.result()
                results[r["index"] - 1] = r
                print(
                    f"[{r['index']}/{len(refs)}] {_ROOT.VERDICT_ZH[r['verdict']]} {r['title'][:40]}"
                )
                _maybe_progress()
            for lead_idx in sorted(followers):
                lead = results[lead_idx - 1]
                for j in followers[lead_idx]:
                    r = dict(lead)
                    r["checks"] = dict(lead.get("checks") or {})
                    r["index"] = j
                    # v1.11 语义底稿按各自引用重建（缓存只复用机械判定——同
                    # DOI/URL 的两条引用可以引向不同论断，语义判定不得共享）
                    r["semantic_audit"] = _ROOT.build_semantic_audit(refs[j - 1])
                    try:  # v9.1.0 F101 审计必修2：字段核验按各自引用重建
                        r["field_audit"] = _ROOT.build_field_audit(refs[j - 1], r)
                    except Exception:
                        r["field_audit"] = {}
                    try:  # v9.3.0 F103 审计必修1：定位点审计按各自引用重建
                        r["locator_audit"] = _ROOT.build_locator_audit(refs[j - 1], r)
                    except Exception:
                        r["locator_audit"] = {}
                    try:  # v9.4.0 F104：格式合规审计按各自引用重建
                        r["format_audit"] = _ROOT.build_format_audit(refs[j - 1], r)
                    except Exception:
                        r["format_audit"] = {}
                    r["note"] = (
                        (lead.get("note") + "；") if lead.get("note") else ""
                    ) + "同 DOI/URL 本批已验证，复用缓存判定"
                    results[j - 1] = r
                    print(f"[{j}/{len(refs)}] {_ROOT.VERDICT_ZH[r['verdict']]} {r['title'][:40]}")
                    _maybe_progress()  # 审计必修2：跟随者也计进度（重复键大批次收尾行不静默）
            _throughput_line()
        if _ROOT._NET_STATE["degraded"]:
            print(
                "⚠️ 全局网络降级：本批次多个外部主机连续传输失败（出海受限特征），"
                "部分外呼已快速跳过——建议配置代理/更换网络后重跑以获得更完整结果"
            )

    _ROOT.mark_duplicates(results)
    _n_clone = _ROOT.detect_clone_pairs(results)  # v3.10 克隆引用搭档检测（只注记不改判定）
    _n_pair = _ROOT.pair_preprint_doi(results)  # v8.7.0 F97 同工作双形态配对（注记级）
    if _n_pair:
        print(f"[pair] {_n_pair} 组同工作双形态引用（预印本+正式版）——建议合并（详见各条注记）")
    if _n_clone:
        print(
            f"[clone] 克隆引用对 {_n_clone} 组（同题不同 DOI / 同 DOI 不同题）——详见报告克隆引用对区块"
        )
    # v3.11 预印本→正式版提示（注记级;offline 显式零网络,不依赖跨函数不变量）
    _n_preprint = 0 if args.offline else _ROOT.annotate_preprint_upgrades(results, args.timeout)
    if _n_preprint:
        print(f"[preprint] {_n_preprint} 条预印本已登记正式发表——建议引用正式版（详见各条注记）")
    # v9.7.0 F107 预印本跨源扩展（medRxiv/bioRxiv/SSRN + Crossref relation + Europe PMC；注记级）
    _n_preprint_cross = 0 if args.offline else _ROOT.annotate_preprint_cross(results, args.timeout)
    if _n_preprint_cross:
        print(f"[preprint-cross] {_n_preprint_cross} 条预印本跨源升级/配对提示"
              "（Crossref relation / Europe PMC——详见各条注记）")
    _ROOT.annotate_completeness(results)  # v3.11 逐条完整度（JSON 字段）
    _ROOT.apply_semantic_cap(results)  # v1.11：语义否定判定封顶（在去重后统一执行）
    globals()["_n_trail_fail"] = 0  # v8.4.0 F94 注记失败计数（审计可选3：消静默）
    _n_multi = _ROOT.annotate_evidence_multiplicity(results)  # v8.2.0 F92 证据强度注记
    for _r in results:  # v3.9.0 结构化错误码(errorHandling):五态之上的机器可读细分
        try:
            _r["error_codes"] = _ROOT.derive_error_codes(_r)
        except Exception:
            _r["error_codes"] = []
        try:
            _r["evidence_trail"] = _ROOT.build_evidence_trail(_r)  # v8.4.0 F94 证据链
        except Exception:
            _r["evidence_trail"] = []
            _n_trail_fail = globals().get("_n_trail_fail", 0) + 1
    if _n_multi:
        _dist = _ROOT.evidence_multiplicity_summary(results)
        print(
            f"[multi] 多源确认分布：≥2 源 {_dist['2+']} / 单源 {_dist['1']}"
            f" / 零正面 {_dist['0']}（JSON evidence_multiplicity 字段）"
        )
    if getattr(args, "field_audit", False):
        # v9.1.0 F101 源类型感知字段核验（注记级绝不改判定）
        _fa_kinds = {}
        _fa_missing = 0
        _fa_fail = 0
        for _r in results:
            _fa = _r.get("field_audit") or {}
            if not _fa:
                _fa_fail += 1
            _k = _fa.get("kind") or "unknown"
            _fa_kinds[_k] = _fa_kinds.get(_k, 0) + 1
            if _fa.get("missing_required"):
                _fa_missing += 1
                _r["note"] = (
                    (_r.get("note") + "；") if _r.get("note") else ""
                ) + "字段审计（%s）：缺必备 %s——建议补全（注记级，不改判定）" % (
                    _k, "、".join(_fa["missing_required"]))
        print(
            "[field-audit] 类型分布 "
            + " / ".join(f"{k} {v}" for k, v in sorted(_fa_kinds.items()))
            + f"；缺必备字段 {_fa_missing} 条（注记级）"
        )
        if _fa_fail:
            print(
                f"[field-audit] {_fa_fail} 条 field_audit 构建失败（异常隔离置空）——"
                "分布统计可能偏少", file=sys.stderr)
    if getattr(args, "locator_audit", False):
        # v9.3.0 F103 定位点一致性（注记级绝不改判定）
        _lo_checked = 0
        _lo_div = 0
        _lo_fail = 0
        for _r in results:
            _lo = _r.get("locator_audit") or {}
            if not _lo:
                _lo_fail += 1  # v9.3.0 审计必修3：构建失败计数（正常纯函数恒四键）
            if _lo.get("checked"):
                _lo_checked += 1
            _dv = _lo.get("divergences") or []
            if _dv:
                _lo_div += 1
                _cl = _lo.get("claimed") or {}
                _rg = _lo.get("registered") or {}
                _det = []
                for _zh, _k in (("卷", "volume"), ("期", "issue"), ("页", "pages")):
                    if _zh in _dv:
                        _det.append("%s 声称%s/登记%s" % (
                            _zh, _cl.get(_k) or "-", _rg.get(_k) or "-"))
                _r["note"] = (
                    (_r.get("note") + "；") if _r.get("note") else ""
                ) + "定位点审计：" + "、".join(_det) + "（注记级，建议核对原文，不改判定）"
        print(
            f"[locator-audit] 比对 {_lo_checked} 条；分歧 {_lo_div} 条（注记级）"
        )
        if _lo_fail:
            print(
                f"[locator-audit] {_lo_fail} 条 locator_audit 缺失（构建异常隔离置空）——"
                "比对统计可能偏少", file=sys.stderr)
    _fmt_summary = None
    if getattr(args, "format_audit", False):
        # v9.4.0 F104 格式合规审计（GB/T 7714 结构；注记级绝不改判定）
        for _r in results:
            _fm = _r.get("format_audit")
            if not isinstance(_fm, dict) or not _fm or _fm.get("grade") == "compliant":
                continue
            _raw_ded = _fm.get("deductions")
            _ded = "；".join("%s −%s" % (_d.get("field"), _d.get("points"))
                             for _d in (_raw_ded if isinstance(_raw_ded, list) else [])[:6]
                             if isinstance(_d, dict))
            _r["note"] = (
                (_r.get("note") + "；") if _r.get("note") else ""
            ) + "格式审计：GB/T 7714 结构%s（%s 分；%s）——建议补全（注记级，不改判定）" % (
                _ROOT._F104_GRADE_ZH.get(_fm.get("grade"), _fm.get("grade")),
                _fm.get("score"), _ded or "-")
        _fmt_summary = _ROOT.build_format_summary(results)
        print(
            "[format-audit] 合规 %d / 部分合规 %d / 不合规 %d；平均分 %s（注记级）"
            % (_fmt_summary["compliant"], _fmt_summary["partial"],
               _fmt_summary["non_compliant"], _fmt_summary["avg_score"])
        )
        if _fmt_summary["n_failed"]:
            print(
                f"[format-audit] {_fmt_summary['n_failed']} 条 format_audit 缺失"
                "（构建异常隔离置空）——统计可能偏少", file=sys.stderr)
    _ROOT.apply_l4_cascade(
        results, args.timeout
    )  # v3.1：L4 证据升级级联（--judge-url 时激活；零配置零变化）
    _ROOT.apply_fast_judge(
        results, args.timeout
    )  # v3.5.0：fast-judge 预筛（--fast-judge-url 时激活；零配置零变化）
    _n_pol = _ROOT.apply_source_policy(results, _policy, medical)  # v5.2.0 注记级，绝不改判定
    if _n_pol:
        print(f"[policy] {_n_pol} 条命中信源政策（注记+转人工，判定不变——详见各条注记）")
    if globals().get("_n_trail_fail"):
        print(f"[trail] {_n_trail_fail} 条证据链注记失败（已诚实回落空链）", file=sys.stderr)
    scorecard = _ROOT.compute_scorecard(results)
    if getattr(args, "trace", ""):
        c2 = scorecard["counts"]
        _ROOT._trace_append(
            args.trace,
            "verify",
            {
                "条数": len(results),
                "判定": " ".join(
                    f"{k} {c2.get(k, 0)}"
                    for k in ("verified", "partial", "unreachable", "invalid", "unverified")
                ),
                "CiteScore": f"{scorecard['score']}/100 {scorecard['grade']}",
                "政策注记": _n_pol,
            },
        )
    cd = None
    if getattr(args, "check_document", ""):
        try:
            _cd_text = _ROOT.read_document_text(args.check_document)
        except (OSError, ValueError) as e:
            print(f"❌ 读取文档失败：{e}", file=sys.stderr)
            return 2
        cd = _ROOT.check_document(
            _cd_text,
            results,
            float(args.anchor_threshold),
        )
    _graph = None  # v8.0.0 F90 证据图谱（纯结构视图：零网络零判定改写）
    if getattr(args, "graph", False) or getattr(args, "graph_out", ""):
        _graph = _ROOT.build_evidence_graph(results, cd)
    _comp = None  # v8.3.0 F93 提交合规包（纯计算：十项 checklist+三态结论）
    if getattr(args, "compliance", False):
        _comp = _ROOT.build_submission_compliance(results, cd)
    # v9.2.0 F102 可恢复性候选（注记级绝不改判定；必须在报告/JSON 组装前——
    # 审计必修1：原位置在 json.dump 之后导致 recovery_candidates 进不了 JSON）
    if getattr(args, "recover", False):
        if args.offline:
            print("[recover] 离线模式跳过（可恢复性候选需联网检索）")
        else:
            _rc_stats = _ROOT.annotate_recover(results, float(args.timeout))
            _rc_md = _ROOT.render_recover_md(results)
            _rc_path = args.out.rsplit(".", 1)[0] + ".recover.md"
            with open(_rc_path, "w", encoding="utf-8") as f:
                f.write(_rc_md)
            _bundle_files.append(_rc_path)
            print(
                f"[recover] 检索 {_rc_stats['n_searched']} 条 invalid/unverified"
                f" → 有候选 {_rc_stats['n_with_candidates']} 条 → {_rc_path}"
            )
    _bl_diff = None  # v9.5.0 F105 基线对比（纯计算：零网络零判定改写）
    if _baseline_prev is not None:
        try:
            _bl_diff = _ROOT.build_baseline_diff(results, _baseline_prev)
        except (ValueError, TypeError) as _be:
            print(f"❌ 基线读取/解析失败：{_be}", file=sys.stderr)
            return 2
        _bc = _bl_diff["counts"]
        _sk = (_bc.get("skipped_baseline", 0), _bc.get("skipped_current", 0))
        print(
            "[baseline] 新增 %d / 消失 %d / 判定变化 %d / 新现撤稿 %d / 注记变化 %d"
            "（基线 %d 条%s）"
            % (_bc["added"], _bc["removed"], _bc["verdict_changed"],
               _bc["retraction_new"], _bc["notes_changed"],
               _bl_diff["n_baseline"],
               ("；无身份键跳过 基线 %d/当前 %d" % _sk) if any(_sk) else "")
        )
    if getattr(args, "archive_db", ""):
        _arc_col = _archive_out_collision(args, args.archive_db)
        if _arc_col:
            print(f"❌ 证据库路径不得与 {_arc_col} 输出路径相同（--archive-db）",
                  file=sys.stderr)
            return 2
        try:
            _ar = _ROOT.archive_commit(args.archive_db, results, scorecard,
                                       version=_ROOT.VERSION, profile=args.profile,
                                       offline=bool(args.offline))
        except (OSError, ValueError, TypeError) as e:
            print(f"❌ 证据库写入失败：{e}", file=sys.stderr)
            return 2
        _skip_msg = (f"，跳过 {_ar['n_skipped']} 条无身份键"
                     if _ar.get("n_skipped") else "")
        print(f"[archive] 已入库 run #{_ar['run_id']}（{_ar['n_results']} 条{_skip_msg}）→ {args.archive_db}")
    _ba = None  # v10.6.0 F116 引文清单风险画像（纯离线 advisory）
    if getattr(args, "bibliography_audit", False):
        _ba = _ROOT.bibliography_audit(results, refs=refs)
    _dd = None  # v10.3.0 F113 近重复参考文献合并建议（纯离线聚类）
    if getattr(args, "dedupe_list", False):
        _dd = _ROOT.cluster_duplicate_refs(results, refs=refs)
    content = (
        _ROOT.render_html(results, args.offline, args.profile, context_check=cd)
        if args.format == "html"
        else _ROOT.render_md(results, args.offline, args.profile, context_check=cd)
    )
    if _graph is not None and getattr(args, "graph", False) and args.format == "md":
        content = content.rstrip("\n") + "\n\n---\n\n" + _ROOT.evidence_graph_md(_graph)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(content)
    json_path = args.json_out or (args.out.rsplit(".", 1)[0] + ".json")
    _json_doc = {
        "version": _ROOT.VERSION,
        "profile": args.profile,
        "offline": args.offline,
        "bluf": _ROOT.render_bluf_dict(results, scorecard),  # v3.2.0 规范 L1:对象
        "bluf_yaml": _ROOT.render_bluf(results, scorecard),  # 兼容:YAML 文本
        "scorecard": scorecard,
        "results": results,
        "bibliography_profile": _ROOT.profile_bibliography(results),
    }  # v3.11 清单画像
    if cd is not None:
        _json_doc["context_check"] = cd
    if _graph is not None and getattr(args, "graph", False):
        _json_doc["evidence_graph"] = _graph
    if _comp is not None:
        _json_doc["submission_compliance"] = _comp
    if _fmt_summary is not None:
        _json_doc["format_summary"] = _fmt_summary
    if _bl_diff is not None:
        _json_doc["baseline_diff"] = _bl_diff
    if _dd is not None:
        _json_doc["dedupe_suggestions"] = _dd
    if _ba is not None:
        _json_doc["bibliography_audit"] = _ba
    if getattr(args, "graph_out", "") and _graph is not None:
        with open(args.graph_out, "w", encoding="utf-8") as f:
            if args.graph_out.lower().endswith(".json"):
                f.write(_ROOT.graph_json(_graph))
            else:
                f.write(_ROOT.render_mermaid(_graph))
        _bundle_files.append(args.graph_out)
        _gs = _graph["stats"]
        print(
            f"证据图谱：{args.graph_out}（节点 {_gs['n_nodes']}，边 {_gs['n_edges']}，"
            f"未绑定 claim {_gs['n_unbound_claims']}）"
        )
    if _comp is not None:
        _cp = args.out.rsplit(".", 1)[0] + ".COMPLIANCE.md"
        with open(_cp, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_compliance_md(_comp))
        _bundle_files.append(_cp)
        print(
            f"提交合规包：{_cp}（结论：{_comp['verdict']}，"
            f"fail {_comp['n_fail']} / warn {_comp['n_warn']} / pass {_comp['n_pass']}）"
        )
    if _fmt_summary is not None:
        _fp = args.out.rsplit(".", 1)[0] + ".FORMAT.md"
        with open(_fp, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_format_md(results))
        _bundle_files.append(_fp)
        print(f"[format-audit] 合规报告 → {_fp}")
    if _bl_diff is not None:
        _bp = args.out.rsplit(".", 1)[0] + ".BASELINE.md"
        with open(_bp, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_baseline_md(_bl_diff))
        _bundle_files.append(_bp)
        print(f"[baseline] 变更报告 → {_bp}")
    if _ba is not None:
        _bap = args.out.rsplit(".", 1)[0] + ".BIB_AUDIT.md"
        with open(_bap, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_biblio_audit_md(_ba))
        _bundle_files.append(_bap)
        print(f"[biblio] 风险画像 {_ba['n_entries']} 条：高 {_ba['high']} / 中 "
              f"{_ba['medium']} / 低 {_ba['low']} → {_bap}")
    if _dd is not None:
        _dp = args.out.rsplit(".", 1)[0] + ".DEDUPE.md"
        with open(_dp, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_dedupe_md(_dd))
        _bundle_files.append(_dp)
        _fm = _dd.get("fuzzy_mode")
        print(f"[dedupe] 重复/近重复组 {_dd['n_groups']}（冗余条目 {_dd['n_redundant']}）"
              + (f"（模糊模式 {_fm}）" if _fm and _fm != "full" else "")
              + f" → {_dp}")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(_json_doc, f, ensure_ascii=False, indent=2)
    if cd is not None:
        print(f"\n== 上下文核验({args.check_document}) ==")
        print(
            f"  in-text 引用 {cd['n_citations']} 处:未绑定 {cd['n_unbound']},"
            f"锚词不足 {cd['n_low_anchor']}(阈值 {cd['anchor_threshold']})"
        )
        if cd.get("n_listed"):
            print(
                f"  引用覆盖 {cd['coverage']:.0%}:清单 {cd['n_listed']} 条中 "
                f"{cd['n_uncited']} 条未在正文引用"
                f"{(':' + '、'.join(str(i) for i in (cd.get('uncited_refs') or [])[:10]) + ('…' if len(cd.get('uncited_refs') or []) > 10 else '')) if cd.get('uncited_refs') else ''}"
                "（漏引或冗列建议，非真伪判定）"
            )
        for c in cd["citations"][:12]:
            flag = (
                "未绑定"
                if not c["bound"]
                else f"锚词率 {c['anchor_rate']}{'⚠' if c['anchor'] == 'low' else ''}"
            )
            print(f"  {c['marker']:22s} → 条目{c['ref_index'] or '-'} {flag}")
        if cd["n_citations"] > 12:
            print(f"  …其余 {cd['n_citations'] - 12} 处见 JSON")
    print(f"CiteScore: {scorecard['score']}/100 ({scorecard['grade']} 级，{scorecard['total']} 条)")

    if getattr(args, "explain", None) is not None:  # v3.12 单条判定链人话解释
        target = next((r for r in results if r.get("index") == args.explain), None)
        print()
        print(
            _ROOT.explain_ref(target)
            if target
            else f"第 {args.explain} 条不存在——有效范围 1-{len(results)}"
        )

    if getattr(args, "review_kit", False) and not args.export:
        args.export = "gbt7714,bibtex"  # 综述工作台：即贴书目+BibTeX 默认齐活
    if args.export:
        base = args.out.rsplit(".", 1)[0] if "." in args.out else args.out
        for fmt in [x.strip().lower() for x in args.export.split(",") if x.strip()]:
            if fmt == "bibtex":
                p = base + ".bib"
                n = _ROOT.export_bibtex(results, p)
                _bundle_files.append(p)
                print(f"导出：{p}（{n} 条 verified，可直接进论文）")
            elif fmt == "ris":
                p = base + ".ris"
                n = _ROOT.export_ris(results, p)
                _bundle_files.append(p)
                print(f"导出：{p}（{n} 条，RIS/Zotero/EndNote 通用）")
            elif fmt in ("gbt7714", "gb"):
                p = base + "_GB-T7714.txt"
                n = _ROOT.export_gbt7714(results, p)
                _bundle_files.append(p)
                print(
                    f"导出：{p}（{n} 条 verified/元数据一致，GB/T 7714-2025 参考文献表，"
                    "元数据以注册库登记为准）"
                )
            elif fmt == "csv":
                p = base + ".csv"
                _ROOT.export_csv(results, p)
                _bundle_files.append(p)
                print(f"导出：{p}（{len(results)} 条全量审计台账）")
            elif fmt == "auditjson":
                p = base + ".audit.json"
                _ROOT.export_audit(results, p, args.offline, args.profile)
                _bundle_files.append(p)
                print(f"导出：{p}（透明工作底稿：逐项检查明细）")
            else:
                print(
                    f"⚠️ 未知导出格式 {fmt}（支持 bibtex,gbt7714,ris,csv,auditjson）",
                    file=sys.stderr,
                )

    if getattr(args, "review_kit", False):
        base = args.out.rsplit(".", 1)[0] if "." in args.out else args.out
        _kit_path = base + ".review_kit.md"
        _kit = _ROOT.build_review_kit(
            results,
            refs,
            topic=str(getattr(args, "discover", "") or ""),
            cite_date=time.strftime("%Y-%m-%d"),
        )
        with open(_kit_path, "w", encoding="utf-8") as f:
            f.write(_kit)
        _bundle_files.append(_kit_path)
        _n_kit = sum(1 for _ln in _kit.splitlines() if re.match(r"\[\d+\] ", _ln))
        print(f"综述工作台：{_kit_path}（综述表格/标注书目/即贴 GB/T 参考文献表 " f"{_n_kit} 条）")

    if getattr(args, "reviewer", False):  # v5.4.0 F34：审稿人预演就地嵌入（免二跳）
        _items = _ROOT.grill_report(results)
        with open(args.out, "a", encoding="utf-8") as f:
            f.write("\n\n---\n\n" + _ROOT.render_grill_md(_items, scorecard))
        print(
            f"[reviewer] 审稿人预演问题单已嵌入报告尾部"
            f"（{sum(len(x['questions']) for x in _items)} 个挑战；判定不变）"
        )
    if getattr(args, "audit_mode", False):  # v5.4.0 F35：稿件审计报告
        _audit_path = (args.out.rsplit(".", 1)[0] if "." in args.out else args.out) + ".audit.md"
        with open(_audit_path, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_audit_report(results, cd, scorecard))
        _bundle_files.append(_audit_path)
        print(f"稿件审计：{_audit_path}（P0 编造嫌疑/P1 高风险/P2 复核 分级+行动清单）")
    if getattr(args, "check_paper", ""):  # v6.1.0 F51：INDEX 就绪总览（审计包最后一件）
        _arts = [os.path.basename(args.out), os.path.basename(json_path)]
        if getattr(args, "audit_mode", False):
            _arts.append(os.path.basename(_audit_path))
        _caliber_note = []
        # v7.7.0 F87 导出工件口径披露（评测 P2-新④：.bib 空文件不披露=
        # 「收录口径分裂」病根——每个工件注收录口径+空文件显式披露）
        _CALIBER = {
            "_GB-T7714.txt": "verified + 元数据一致的 partial（宁缺毋错）",
            ".bib": "仅 verified",
            ".csv": "全量审计台账（含 invalid）",
        }
        for _sfx, _cal in _CALIBER.items():
            _p = args.out.rsplit(".", 1)[0] + _sfx
            if os.path.exists(_p):
                _arts.append(os.path.basename(_p))
                _sz = os.path.getsize(_p)
                _caliber_note.append(
                    f"{os.path.basename(_p)}：{_cal}"
                    + ("——⚠️ 空文件（该口径下无收录条目）" if _sz == 0 else "")
                )
            else:
                _caliber_note.append(f"{os.path.basename(_p)}：未生成（无该口径收录条目）")
        _idx_path = args.out.rsplit(".", 1)[0] + ".INDEX.md"
        with open(_idx_path, "w", encoding="utf-8") as f:
            f.write(_ROOT.build_submission_index(results, cd, scorecard, _arts))
            if _caliber_note:
                f.write("\n\n## 导出工件口径（v7.7.0 披露）\n\n")
                f.write("\n".join(f"- {_n}" for _n in _caliber_note) + "\n")
        _bundle_files.append(_idx_path)
        _rd = _ROOT.submission_readiness(results, cd)
        print(
            f"投稿审计包 INDEX：{_idx_path}（就绪结论："
            f"{'READY——机械层零阻断项' if _rd['ready'] else 'NOT READY——见阻断清单'}）"
        )

    _n_crash = sum(1 for r in results if str(r.get("note") or "").startswith("条目处理异常"))
    if _n_crash:
        # 审计 P2：整体性引擎故障=全 unverified+exit 0，CI 机器信号会全哑——
        # strict 下对「处理异常」条目显式 stderr 警示，防故障被当干净批吞掉
        print(
            f"⚠️ {_n_crash} 条处理异常（unverified，不计 strict 失败）——"
            "若整批大面积出现，多为引擎/环境故障而非引用问题，请排查后重跑",
            file=sys.stderr,
        )
    bad = [r for r in results if r["verdict"] in ("unreachable", "invalid")]
    # v7.0.0（深评 P2-新⑤）：撤稿跨模式契约对齐——check-paper 口径「必须处理后再投」；
    # refs 系默认模式显式告警（不再静默带保留），--strict 一并阻断（rc=1）
    retr = [r for r in results if (r.get("checks") or {}).get("retraction", {}).get("retracted")]
    print(f"\n报告：{args.out}\nJSON：{json_path}")
    if bad:
        print(
            f"⚠️ {len(bad)} 条 unreachable/invalid"
            + ("（strict 模式 → exit 1）" if args.strict else "")
        )
    if retr:
        print(
            f"⚠️ {len(retr)} 条撤稿条目（check-paper 口径=必须处理后再投）"
            + ("（strict 模式 → exit 1）" if args.strict else "；加 --strict 可阻断")
        )
    # v7.6.0 F86 Inline 审稿人批注导出（判定语义零改动——纯附加工件）
    if getattr(args, "inline_view", False) and getattr(args, "check_document", ""):
        try:
            _iv_text = _ROOT.read_document_text(args.check_document)
        except (OSError, ValueError) as e:
            print(f"❌ 读取文档失败：{e}", file=sys.stderr)
            return 2
        cd_doc = _ROOT.check_document(
            _iv_text,
            results,
            float(getattr(args, "anchor_threshold", 0.34) or 0.34),
        )
        iv_path = args.out.rsplit(".", 1)[0] + ".inline.md"
        with open(iv_path, "w", encoding="utf-8") as f:
            f.write(_ROOT.render_inline_md(cd_doc, results, {"version": _ROOT.VERSION}))
        _bundle_files.append(iv_path)
        print(
            f"\n[inline] 审稿人批注 {len(cd_doc.get('citations') or [])} 条"
            f"（按行号）→ {iv_path}"
        )
    # v7.1.0 F81 修复建议引擎（判定语义零改动——纯附加工件）
    if getattr(args, "repair", False):
        sugg = _ROOT.build_repair_suggestions(results, float(args.timeout))
        arts = _ROOT.write_repair_artifacts(
            sugg,
            args.out.rsplit(".", 1)[0],
            {"version": _ROOT.VERSION, "out_base": args.out},
        )
        for _k in ("md", "json", "bib"):
            if isinstance(arts.get(_k), str):
                _bundle_files.append(arts[_k])
        n_exact = sum(1 for s in sugg if s["confidence"] == "registry-exact")
        print(
            f"\n[repair] 修复建议 {len(sugg)} 条"
            f"（registry-exact {n_exact} / anchor-candidate {len(sugg) - n_exact}）"
            f" → {arts['md']} | {arts['json']} | {arts['bib']}"
            f"（{arts['bib_entries']} 条修正 BibTeX）"
        )
    if getattr(args, "bundle", False):
        _bf = [args.out, json_path] + list(_bundle_files)
        _po = (getattr(args, "plan_out", "") or
               ("research_plan.md" if getattr(args, "plan", "") else ""))
        if _po and os.path.isfile(_po):
            _bf.append(_po)
        if getattr(args, "trace", "") and os.path.isfile(args.trace):
            _bf.append(args.trace)
        _ok, _bmsg = _ROOT._write_audit_bundle(args, _bf,
                                               getattr(args, "bundle_out", "") or "")
        if not _ok:
            print(f"❌ 审计包生成失败：{_bmsg}", file=sys.stderr)
            return 2
        print(f"[bundle] 审计包 → {_bmsg}")
    return 1 if (args.strict and (bad or retr)) else 0

# ---------------- v9.8.0 F108 流式 JSONL（--stream） ----------------
# 逐行一条引用 JSON → 逐条核验 → 逐行结果 JSONL + 尾行 stream_summary；
# 游标 <out>.cursor 绑定输入 sha256/版本/档位/离线/超时，续跑累计统计与判定
# 分布、done 幂等（须输出完整校验通过）、输入或参数变更自动重置。

def _stream_sig(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _stream_cursor_load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _stream_cursor_save(path: str, doc: dict) -> bool:
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False)
        os.replace(tmp, path)
        return True
    except OSError:
        return False


def _stream_count_results(out_path: str):
    """数已有输出中的 result 行数与最后一对象；坏行/不可读返回 (None, None)。"""
    n, last = 0, None
    try:
        with open(out_path, encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s:
                    continue
                try:
                    o = json.loads(s)
                except Exception:
                    return None, None
                if isinstance(o, dict) and o.get("type") == "result":
                    n += 1
                last = o
    except OSError:
        return None, None
    return n, last


def _stream_run(args) -> int:
    """v9.8.0 F108 流式 JSONL：--stream IN.jsonl 逐行核验 → 逐行 JSONL 输出
    （默认 stdout；--stream-out 或 --json-out 落文件）+ 尾行 stream_summary +
    <out>.cursor 游标续跑（输入 sha256/版本/档位/离线/超时绑定；续跑累计口径；
    done 幂等须输出完整校验通过；输入或参数变更重置）。行级隔离：坏行/坏编码
    降 unverified、非对象行降 invalid，绝不拖垮整批。逐条应用语义封顶与完整度
    字段（与常规批同口径）；批次级注记（multiplicity/clone/evidence_graph）不适用。"""
    in_path = os.path.expanduser(str(args.stream))
    if not os.path.isfile(in_path):
        print(f"❌ --stream 输入不存在：{in_path}", file=sys.stderr)
        return 2
    ignored = []
    if getattr(args, "stream_out", "") and getattr(args, "json_out", ""):
        ignored.append("--json-out（--stream-out 优先）")
    for attr, nm in (("refs", "--refs"), ("refs_dir", "--refs-dir"),
                     ("claims", "--claims"), ("check_document", "--check-document"),
                     ("recover", "--recover"), ("compliance", "--compliance"),
                     ("graph", "--graph"), ("baseline", "--baseline"),
                     ("export", "--export"), ("audit_mode", "--audit-mode"),
                     ("discover", "--discover"), ("repair", "--repair"),
                     ("dedupe_list", "--dedupe-list"),
                     ("bibliography_audit", "--bibliography-audit"),
                     ("archive_db", "--archive-db")):
        v = getattr(args, attr, None)
        if v not in (None, "", False):
            ignored.append(nm)
    if ignored:
        print("[stream] 流式模式不适用的旗标（已忽略）：" + "、".join(ignored),
              file=sys.stderr)
    out_arg = str(getattr(args, "stream_out", "") or getattr(args, "json_out", "") or "")
    to_stdout = (not out_arg) or out_arg == "-"
    out_path = "" if to_stdout else os.path.expanduser(out_arg)
    cur_path = (out_path + ".cursor") if out_path else ""
    try:
        sig = _stream_sig(in_path)
    except OSError as e:
        print(f"❌ --stream 读取失败：{e}", file=sys.stderr)
        return 2
    from collections import Counter

    medical = args.profile == "medical"
    vcount = Counter()
    n_processed = n_parse_err = n_retracted = n_results = 0
    n_lines = n_this_run = 0
    start_after = 0
    mode = "w"
    if out_path:
        cur = _stream_cursor_load(cur_path)
        if cur:
            same_in = (cur.get("input_sha256") or cur.get("input_md5")) == sig
            same_ctx = all(cur.get(k) == v for k, v in (
                ("version", _ROOT.VERSION), ("profile", args.profile),
                ("offline", bool(args.offline)), ("timeout", float(args.timeout))))
            if not same_in:
                print("[stream] 输入已变更（sha256 不符）——重置游标与输出，从头开始",
                      file=sys.stderr)
            elif not same_ctx:
                print("[stream] 运行参数/引擎已变更（版本/档位/离线/超时）——重置游标与输出，从头开始",
                      file=sys.stderr)
            else:
                want_n = cur.get("n_results")
                got_n, last_obj = (_stream_count_results(out_path)
                                   if os.path.exists(out_path) else (None, None))
                intact = isinstance(want_n, int) and got_n == want_n and (
                    not cur.get("done")
                    or (isinstance(last_obj, dict)
                        and last_obj.get("type") == "stream_summary"))
                if cur.get("done") and intact:
                    print(f"[stream] 游标显示已完成（{cur.get('n_results', 0)} 条）——幂等跳过",
                          file=sys.stderr)
                    return 0
                if (intact and isinstance(cur.get("last_line"), int)
                        and cur.get("last_line", 0) > 0):
                    start_after = int(cur["last_line"])
                    mode = "a"
                    try:
                        vcount = Counter({str(k): int(v) for k, v in
                                          (cur.get("verdicts") or {}).items()})
                    except Exception:
                        vcount = Counter()
                    try:
                        n_processed = int(cur.get("n_processed") or 0)
                        n_parse_err = int(cur.get("n_parse_errors") or 0)
                        n_retracted = int(cur.get("n_retracted") or 0)
                        n_results = int(got_n)
                    except (TypeError, ValueError):
                        pass
                    print(f"[stream] 续跑：跳过前 {start_after} 行，追加输出 → {out_path}"
                          f"（已累计 {n_processed} 条）", file=sys.stderr)
                else:
                    print("[stream] 游标 done/输出不完整或缺失——重置从头重跑",
                          file=sys.stderr)
    _ROOT._net_reset()
    fout = sys.stdout
    if not to_stdout:
        try:
            fout = open(out_path, mode, encoding="utf-8")
        except OSError as e:
            print(f"❌ 流式输出无法打开：{out_path}（{e}）", file=sys.stderr)
            return 2
    _cur_warned = [False]

    def _emit(obj):
        fout.write(json.dumps(obj, ensure_ascii=False) + "\n")
        fout.flush()

    def _save_cur(done):
        if not out_path:
            return
        ok = _stream_cursor_save(cur_path, {
            "input": os.path.abspath(in_path), "input_sha256": sig,
            "version": _ROOT.VERSION, "profile": args.profile,
            "offline": bool(args.offline), "timeout": float(args.timeout),
            "last_line": n_lines, "done": bool(done), "n_results": n_results,
            "n_processed": n_processed, "n_parse_errors": n_parse_err,
            "n_retracted": n_retracted, "verdicts": dict(sorted(vcount.items())),
        })
        if not ok and not _cur_warned[0]:
            _cur_warned[0] = True
            print(f"⚠️ 游标写入失败：{cur_path}（续跑能力不可用）", file=sys.stderr)

    try:
        with open(in_path, encoding="utf-8-sig", errors="replace") as fin:
            for lineno, raw in enumerate(fin, 1):
                n_lines = lineno
                if lineno <= start_after:
                    continue
                line = raw.strip()
                if not line:
                    continue
                try:
                    ref = json.loads(line)
                except Exception as e:
                    res = {"index": lineno, "title": line[:48], "url": "", "doi": "",
                           "pmid": "", "arxiv": "", "source": "", "year": None,
                           "tier": "-", "semantic": "", "verdict": "unverified",
                           "http_status": None, "semantic_audit": None,
                           "note": f"JSON 解析失败（{type(e).__name__}）——该行跳过（流式行级隔离）",
                           "needs_human_check": True, "checks": {}}
                    n_parse_err += 1
                else:
                    if not isinstance(ref, dict):
                        res = {"index": lineno, "title": str(ref)[:48], "url": "",
                               "doi": "", "pmid": "", "arxiv": "", "source": "",
                               "year": None, "tier": "-", "semantic": "",
                               "verdict": "invalid", "http_status": None,
                               "semantic_audit": None, "note": "条目不是对象",
                               "needs_human_check": False, "checks": {}}
                    else:
                        try:
                            res = _ROOT.verify_one(ref, lineno, args.offline,
                                                   args.timeout, medical)
                        except Exception as e:
                            res = {"index": lineno,
                                   "title": str(ref.get("title") or "")[:48] or "(无标题)",
                                   "url": str(ref.get("url") or ""),
                                   "doi": str(ref.get("doi") or ""),
                                   "pmid": str(ref.get("pmid") or ""),
                                   "arxiv": str(ref.get("arxiv") or ""),
                                   "source": str(ref.get("source") or ""),
                                   "year": ref.get("year"), "tier": "-",
                                   "semantic": "", "verdict": "unverified",
                                   "http_status": None, "semantic_audit": None,
                                   "note": f"条目处理异常（{type(e).__name__}）——非判定结果",
                                   "needs_human_check": True, "checks": {}}
                        try:  # v9.8.0 审计必修2：语义否定封顶与完整性字段（同常规批）
                            _ROOT.apply_semantic_cap([res])
                        except Exception:
                            pass
                        try:
                            _ROOT.annotate_completeness([res])
                        except Exception:
                            pass
                try:  # v9.8.0 审计必修7：所有结果统一 schema（含畸形/非对象行）
                    res["error_codes"] = _ROOT.derive_error_codes(res)
                except Exception:
                    res["error_codes"] = []
                try:
                    res["evidence_trail"] = _ROOT.build_evidence_trail(res)
                except Exception:
                    res["evidence_trail"] = []
                if "semantic_audit" not in res:
                    res["semantic_audit"] = None
                vcount[res.get("verdict") or "unverified"] += 1
                n_processed += 1
                n_results += 1
                n_this_run += 1
                try:
                    _chk = res.get("checks") if isinstance(res.get("checks"), dict) else {}
                    _rt = _chk.get("retraction")
                    if isinstance(_rt, dict) and _rt.get("retracted") is True:
                        n_retracted += 1
                except Exception:
                    pass
                _emit({**res, "type": "result"})
                _save_cur(False)
                if not args.offline and float(getattr(args, "interval", 0) or 0) > 0:
                    time.sleep(min(5.0, float(args.interval)))
        summary = {
            "type": "stream_summary",
            "n_lines": n_lines,
            "n_processed": n_processed,
            "this_run_processed": n_this_run,
            "resumed_from": start_after,
            "verdicts": dict(sorted(vcount.items())),
            "n_parse_errors": n_parse_err,
            "n_retracted": n_retracted,
        }
        _emit(summary)
        if out_path:
            sp = (out_path.rsplit(".", 1)[0] + ".summary.json"
                  if "." in os.path.basename(out_path) else out_path + ".summary.json")
            try:
                with open(sp, "w", encoding="utf-8") as sf:
                    json.dump(summary, sf, ensure_ascii=False, indent=2)
            except OSError as e:
                print(f"⚠️ 汇总文件写入失败：{sp}（{e}）", file=sys.stderr)
            _save_cur(True)
    finally:
        if not to_stdout:
            fout.close()
    vtxt = " ".join(f"{k} {v}" for k, v in sorted(vcount.items()))
    print(f"[stream] 完成 {n_processed} 条（本次新增 {n_this_run}，行 {n_lines}）：{vtxt}"
          + (f"；解析失败 {n_parse_err} 行" if n_parse_err else "")
          + ("；汇总 → stdout" if to_stdout else f"；汇总 → {out_path}"),
          file=sys.stderr)
    if args.strict and (vcount.get("invalid", 0) or vcount.get("unreachable", 0)
                        or n_retracted):
        return 1
    return 0


# ---------------- v10.2.0 F112 文本诚信筛查（--text-triage） ----------------

def _text_triage_cmd(args) -> int:
    """独立文本诚信筛查模式：读文档（md/txt/html/docx）→词表扫描→报告+可选 JSON。
    输出路径不得与输入文档/自定义词表/彼此重合（防覆盖原文）。"""
    raw_path = str(args.text_triage).strip()
    if not raw_path:
        print("❌ 文本读取失败：--text-triage 路径为空", file=sys.stderr)
        return 2
    path = os.path.expanduser(raw_path)
    lex_arg = str(getattr(args, "triage_lexicon", "") or "")
    out = (os.path.expanduser(args.out) if args.out
           else (os.path.splitext(path)[0] + "_triage.md"))
    json_out = (os.path.expanduser(args.json_out)
                if getattr(args, "json_out", "") else "")
    in_rp, out_rp = os.path.realpath(path), os.path.realpath(out)
    lex_rp = os.path.realpath(os.path.expanduser(lex_arg)) if lex_arg else ""
    json_rp = os.path.realpath(json_out) if json_out else ""
    if out_rp == in_rp:
        print("❌ 输出路径不得覆盖输入文档（--out 与 --text-triage 相同）", file=sys.stderr)
        return 2
    if lex_rp and out_rp == lex_rp:
        print("❌ 输出路径不得覆盖词表文件（--out 与 --triage-lexicon 相同）", file=sys.stderr)
        return 2
    if json_rp and json_rp == in_rp:
        print("❌ JSON 路径不得覆盖输入文档（--json-out 与 --text-triage 相同）", file=sys.stderr)
        return 2
    if json_rp and lex_rp and json_rp == lex_rp:
        print("❌ JSON 路径不得覆盖词表文件（--json-out 与 --triage-lexicon 相同）", file=sys.stderr)
        return 2
    if json_rp and json_rp == out_rp:
        print("❌ JSON 路径不得与报告路径相同（--json-out 与 --out 相同）", file=sys.stderr)
        return 2
    try:
        text = _ROOT.read_document_text(path)
    except (OSError, ValueError) as e:
        print(f"❌ 文本读取失败：{e}", file=sys.stderr)
        return 2
    max_text = getattr(_ROOT, "_F112_MAX_TEXT", 5 * 1024 * 1024)
    if len(text) > max_text:
        print(f"❌ 文本过大（{len(text)} 字符，上限 {max_text}）——请分段筛查",
              file=sys.stderr)
        return 2
    try:
        lex = _ROOT.load_triage_lexicon(lex_arg)
    except (OSError, ValueError) as e:
        print(f"❌ 词表加载失败：{e}", file=sys.stderr)
        return 2
    tri = _ROOT.scan_text_triage(text, lex)
    tri_doc = dict(tri, lexicon_source=lex.get("source", ""),
                   source_file=os.path.basename(path))
    try:
        md = _ROOT.render_triage_md(tri_doc, {
            "file": os.path.basename(path),
            "lexicon_source": lex.get("source", "")})
        with open(out, "w", encoding="utf-8") as f:
            f.write(md)
    except OSError as e:
        print(f"❌ 报告写入失败：{e}", file=sys.stderr)
        return 2
    if json_out:
        try:
            with open(json_out, "w", encoding="utf-8") as f:
                json.dump({"version": _ROOT.VERSION, "text_triage": tri_doc},
                          f, ensure_ascii=False, indent=2)
        except OSError as e:
            print(f"❌ JSON 写入失败：{e}", file=sys.stderr)
            return 2
    print(f"[text-triage] 命中 {tri['n_hits']} 处（{tri['n_distinct']} 类短语；"
          f"词表 {tri['lexicon_size']} 条，{lex.get('source')}）→ {out}")
    return 1 if (getattr(args, "strict", False) and tri["n_hits"]) else 0

# ---------------- v10.5.0 F115 能力清单输出守卫 ----------------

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


def _archive_warn_ignored(args, mode: str) -> None:
    if getattr(args, "archive_db", "") or getattr(args, "archive_stats", ""):
        print(f"[archive] {mode} 模式不读/不写证据库（--archive-db/--archive-stats 已忽略）",
              file=sys.stderr)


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
