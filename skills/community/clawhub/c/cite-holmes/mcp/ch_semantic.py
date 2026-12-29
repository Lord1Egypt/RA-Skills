"""cite-holmes v6.0.0 模块层：ch_semantic（由手术脚本从单文件引擎分层，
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


SEMANTIC_SUPPORTS = ("supported", "partial", "not_in_source", "contradicted", "unclear")
_SEMANTIC_CAP = ("not_in_source", "contradicted")


def build_semantic_audit(ref: dict):
    """解析 semantic 字段：dict（新）→ 结构化底稿对象；字符串/缺失（旧）→ None。
    非法 support 值按 unclear 处理并留注记——宁可降级也不让脏数据静默通过。"""
    s = ref.get("semantic")
    if not isinstance(s, dict):
        return None
    support = str(s.get("support") or "").strip().lower()
    note = ""
    if support not in SEMANTIC_SUPPORTS:
        if support:
            note = f"semantic.support 非法值「{support[:30]}」，按 unclear 处理"
        support = "unclear"
    own_note = str(s.get("note") or "").strip()
    if note and own_note:
        note = note + "；" + own_note
    else:
        note = note or own_note
    return {
        "claim": str(s.get("claim") or "").strip(),
        "support": support,
        "quote": str(s.get("quote") or "").strip(),
        "note": note,
    }


def apply_semantic_cap(results: list) -> None:
    """v1.11 语义封顶：语义判定 not_in_source / contradicted 时，机械层 verified
    不得覆盖——封顶 partial 并转人工复核（能力边界矩阵明示语义层不归机械层承诺，
    但模型已做出的否定性判定机械层必须尊重）。在 mark_duplicates 之后统一执行：
    所有判定已收齐，verify_one 的任何 early-return 路径都被覆盖，且串行/并行/
    缓存复用三条路径行为一致。invalid 条目不动（不得反向"提升"为 partial）。"""
    for r in results:
        sa = r.get("semantic_audit") or {}
        if sa.get("support") not in _SEMANTIC_CAP:
            continue
        if r.get("verdict") == "invalid":
            continue
        if r.get("verdict") == "verified":
            r["verdict"] = "partial"
        r["needs_human_check"] = True
        why = (
            "来源未包含所引论断"
            if sa.get("support") == "not_in_source"
            else "来源内容与该论断相矛盾"
        )
        r["note"] = (
            (r.get("note") + "；") if r.get("note") else ""
        ) + f"语义层判定 {sa.get('support')}（{why}）→ 封顶 partial，需人工复核"


def apply_l4_cascade(results: list, timeout: float) -> None:
    """v3.1 L4 证据升级级联（主流程接入）：语义层 not_in_source/unclear 且配置了
    --judge-url 的条目，升级取官方摘要（PMID→PubMed efetch）或全文（arXiv→ar5iv/abs）
    做段落检索（bge-m3，TF-IDF 保底）后交外置裁判。
    判定策略保守：裁判结论只追加注记/needs_human_check，绝不翻案（不把 partial 提回
    verified，不动 invalid）；未配置 --judge-url 时零网络调用零行为变化（审核安全）。"""
    if not _ROOT.judge_endpoint_available():
        return

    # v3.9.0 位 B(fastjudge_design 落地):--fast-judge-url 时先对学生模型预筛
    # (小型分类器延迟极低),按「高置信 REFUTES 优先」排序后再做贵的官方文本升级——
    # 排序路由不跳过任何条目(诚实:总核验量不变,变的是处理次序与可观测性)。
    def _fj_prefilter(r):
        if not (_ROOT._OPTS.get("fast_judge_url") or "").strip():
            return 0  # 无预筛:保持原顺序
        sa = r.get("semantic_audit") or {}
        claim = str(sa.get("claim") or "").strip()
        src = "\n".join(
            x for x in (str(r.get("title") or ""), str(r.get("journal") or "")) if x.strip()
        )
        if not claim or len(src.strip()) < 20:
            return 0
        fj = _ROOT.fast_judge_vote(claim, src, timeout=timeout)
        r.setdefault("checks", {})["fast_judge_prescreen"] = {
            "label": fj.get("label"),
            "prob": fj.get("prob"),
        }
        if fj.get("label") == "REFUTES" and float(fj.get("prob") or 0) >= 0.95:
            return 2  # 高置信反驳:疑似错引,升级复核优先级最高
        return 1

    cands = []
    for r in results:
        try:
            sa = r.get("semantic_audit") or {}
            if sa.get("support") not in ("not_in_source", "unclear"):
                continue
            claim = str(sa.get("claim") or "").strip()
            if not claim or r.get("verdict") == "invalid":
                continue
            pmid = str(r.get("pmid") or "").strip()
            m = re.search(r"(\d{4}\.\d{4,5})(?:v\d+)?", str(r.get("arxiv") or ""))
            if not ((pmid and _ROOT.PMID_RE.match(pmid)) or m):
                continue
            cands.append((_fj_prefilter(r), r))
        except Exception as e:
            try:
                r.setdefault("checks", {})["l4_evidence_cascade"] = {
                    "degraded": f"cascade-error:{type(e).__name__}"
                }
            except Exception:
                pass
    cands.sort(key=lambda t: -t[0])
    if any(p == 2 for p, _ in cands):
        n_hi = sum(1 for p, _ in cands if p == 2)
        print(f"[L4] fast-judge 预筛:{n_hi} 条疑似错引置前复核", file=sys.stderr)
    for _prio, r in cands:
        try:
            sa = r.get("semantic_audit") or {}
            if sa.get("support") not in ("not_in_source", "unclear"):
                continue
            claim = str(sa.get("claim") or "").strip()
            if not claim or r.get("verdict") == "invalid":
                continue
            pmid = str(r.get("pmid") or "").strip()
            m = re.search(r"(\d{4}\.\d{4,5})(?:v\d+)?", str(r.get("arxiv") or ""))
            if pmid and _ROOT.PMID_RE.match(pmid):
                src_name = "pubmed-abstract"
                text = _ROOT.fetch_pubmed_abstract(pmid, timeout)
            elif m:
                src_name = "arxiv-fulltext"
                text = _ROOT.fetch_fulltext(m.group(0), timeout)
            else:
                continue
            chk = r.setdefault("checks", {})
            if not text:
                chk["l4_evidence_cascade"] = {
                    "trigger": sa.get("support"),
                    "evidence_source": src_name,
                    "degraded": "no-text",
                }
                continue
            hits = _ROOT.retrieve_evidence(claim, text, k=2)
            if not hits:
                chk["l4_evidence_cascade"] = {
                    "trigger": sa.get("support"),
                    "evidence_source": src_name,
                    "degraded": "no-chunks",
                }
                continue
            jd = _ROOT.judge_claim_via_endpoint(claim, "\n\n".join(hits), timeout=timeout)
            rec = {
                "trigger": sa.get("support"),
                "evidence_source": src_name,
                "top_chunk_chars": len(hits[0]),
                "judge_verdict": jd.get("verdict"),
            }
            if _ROOT._OPTS.get("nli_url"):
                no = _ROOT.nli_vote("\n\n".join(hits), claim, timeout=timeout)
                agg = aggregate_l2(jd.get("verdict") or "NEI", no)
                rec["nli"] = agg["nli"]
                rec["l2_confidence"] = agg["confidence"]
            if jd.get("degraded"):
                rec["degraded"] = jd["degraded"]
            chk["l4_evidence_cascade"] = rec
            add = lambda s: r.update(
                {"note": ((r.get("note") + "；") if r.get("note") else "") + s}
            )
            if rec.get("l2_confidence") == "contested":
                r["needs_human_check"] = True
                add(
                    f"L2 分歧：裁判判 {jd.get('verdict')} 而 NLI 第三票判 {rec.get('nli')}"
                    "→ 标记人工复核（不自动翻案）"
                )
            if jd.get("verdict") == "SUPPORTS":
                add("L4 升级：官方文本段落级证据经外置裁判判定支持（语义封顶维持，供人工复核参考）")
            elif jd.get("verdict") == "CONTRADICTS":
                r["needs_human_check"] = True
                add("L4 升级：外置裁判在官方文本段落级判定反驳（与语义层否定一致）")
            else:
                add("L4 升级：段落检索后外置裁判仍判证据不足")
        except Exception as e:  # 单条失败不拖垮整跑
            try:
                r.setdefault("checks", {})["l4_evidence_cascade"] = {
                    "degraded": f"cascade-error:{type(e).__name__}"
                }
            except Exception:
                pass


def fast_judge_vote(claim: str, source: str, timeout: float = 30) -> dict:
    """v3.5.0 fast-judge 预筛(外挂小型分类器,OpenAI 兼容端点)。
    输入格式与训练一致(SENTENCE/SOURCE);失败/未配置返回 {"label": None}
    ——预筛层整体弃权,绝不影响主流程。"""
    url = _ROOT._OPTS.get("fast_judge_url") or ""
    if not url or not (claim or "").strip():
        return {"label": None}
    try:
        inp = f"SENTENCE: {claim[:800]}\n\nSOURCE:\n{(source or '')[:6000]}"
        body = json.dumps({"input": inp}).encode()
        req = urllib.request.Request(
            url.rstrip("/") + "/api/fastjudge",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:
        return {"label": None}


def apply_fast_judge(results: list, timeout: float) -> None:
    """v3.5.0 fast-judge 预筛(--fast-judge-url 时激活;零配置零变化):
    只服务「语义层待定(not_in_source/unclear)且 L4 级联没给出官方文本判定」的
    条目——外挂学生分类器对 claim×元数据底稿做预筛,高置信 SUPPORTS 仅追加供
    人工参考的 note。永不产生/修改 verdict、永不设 needs_human_check
    (设计红线 fastjudge_design.md;阈值校准 calibration_fastjudge.json:
    SCitance v2.2 claim 级分组 dev,泄漏 0)。"""
    if not (_ROOT._OPTS.get("fast_judge_url") or "").strip():
        return
    thr = float(_ROOT._OPTS.get("fast_judge_threshold") or 0.9)
    for r in results:
        try:
            sa = r.get("semantic_audit") or {}
            if sa.get("support") not in ("not_in_source", "unclear"):
                continue
            claim = str(sa.get("claim") or "").strip()
            if not claim or r.get("verdict") == "invalid":
                continue
            chk = (r.get("checks") or {}).get("l4_evidence_cascade") or {}
            if chk.get("judge_verdict"):
                continue  # L4 已有官方文本判定——预筛让位
            src = "\n".join(
                x for x in (str(r.get("title") or ""), str(r.get("journal") or "")) if x.strip()
            )
            if len(src.strip()) < 20:
                continue  # 无元数据底稿——预筛弃权
            fj = _ROOT.fast_judge_vote(claim, src, timeout=timeout)
            rec = {"label": fj.get("label"), "prob": fj.get("prob")}
            if fj.get("label") == "SUPPORTS" and float(fj.get("prob") or 0) >= thr:
                r["note"] = (
                    (r.get("note") + "；") if r.get("note") else ""
                ) + f"fast-judge 预筛倾向支持（p={float(fj['prob']):.2f}，供人工参考，非判定）"
                rec["action"] = "note-only"
            r.setdefault("checks", {})["fast_judge"] = rec
        except Exception:
            continue


def fetch_pubmed_abstract(pmid: str, timeout: float) -> str:
    """L4 Phase1 证据源：E-utilities efetch 取摘要（夜间雷达管线同源）。失败返回 ""。"""
    u = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi" + _ROOT._ncbi_qs(
        f"?db=pubmed&id={pmid}&rettype=abstract&retmode=text"
    )
    if _ROOT._cb_open(u):
        return ""
    try:
        req = urllib.request.Request(
            u, headers={"User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            _ROOT._cb_record(u, False)
            return r.read().decode("utf-8", "ignore")[:4000]
    except Exception:
        _ROOT._cb_record(u, True)
        return ""


def fetch_fulltext(arxiv_id: str, timeout: float) -> str:
    """L4 Phase2 全文源：arXiv HTML（ar5iv 镜像,优先）/abs 页兜底。失败返回 ""。"""
    aid = re.sub(r"v\d+$", "", arxiv_id)
    for url in (f"https://ar5iv.labs.arxiv.org/html/{aid}", f"https://arxiv.org/abs/{aid}"):
        if _ROOT._cb_open(url):
            continue
        for attempt in range(2):  # v3.1：传输错误单次重试（弱网出口 SSL 间歇断流实测）
            try:
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": f"Mozilla/5.0 (compatible; cite-holmes/{_ROOT.VERSION})"
                    },
                )
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    _ROOT._cb_record(url, False)
                    text = r.read().decode("utf-8", "ignore")
                # 粗剥 HTML 标签
                return re.sub(
                    r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", text, flags=re.S)
                )[:120000]
            except Exception:
                if attempt == 0:
                    time.sleep(2)
                    continue
                _ROOT._cb_record(url, True)
    return ""


def _embed_ollama(texts: list) -> list:
    """bge-m3 嵌入（本机 ollama,HTTP 零依赖）。不可用返回 [] → 调用方降级 TF-IDF。
    v3.1：ollama+bge-m3 对部分短文本产 NaN（500 unsupported value: NaN，实测约 9%
    的短科学声明）——单条 500 时对该条用「文本加倍」变体重试（语义嵌入仍有效），
    再失败才整批降级。"""

    def _call(inp):
        payload = json.dumps({"model": "bge-m3", "input": inp}).encode()
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/embed",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode()).get("embeddings") or []

    try:
        try:
            return _call(texts)
        except urllib.error.HTTPError as e:
            if e.code != 500 or not texts:
                raise
        # NaN 疑似：单条加倍逐条重建（仅查询路径,量小）
        out = []
        for t in texts:
            try:
                out.append(_call([t])[0])
            except urllib.error.HTTPError:
                out.append(_call([(t or " ") * 2])[0])  # 加倍变体绕 NaN
        return out
    except Exception:
        return []


def retrieve_evidence(query: str, fulltext: str, k: int = 2) -> list:
    """L4 Phase2 段落检索：bge-m3 余弦 top-k；ollama 不可用降级 TF-IDF（保底）。"""
    chunks = _ROOT.chunk_text(fulltext)
    if not chunks:
        return []
    embs = _ROOT._embed_ollama([query] + chunks)
    if len(embs) == len(chunks) + 1 and embs[0]:
        import math

        q = embs[0]
        norms = [math.sqrt(sum(x * x for x in e)) or 1.0 for e in embs]
        scores = [
            sum(a * b for a, b in zip(q, e)) / (norms[0] * n) for e, n in zip(embs[1:], norms[1:])
        ]
        top = sorted(range(len(chunks)), key=lambda i: -scores[i])[:k]
        return [chunks[i] for i in top]
    return [chunks[i] for i in _ROOT._tfidf_top(query, chunks, k)]


def nli_vote(premise: str, hypothesis: str, timeout: float = 30) -> dict:
    """v3.3.0 L2 NLI 第三票(独立 HTTP 服务,nli_service.py 形态)。失败/未配置返回
    {"label": None}——聚合层按弃权处理,绝不影响主流程。"""
    url = _ROOT._OPTS.get("nli_url") or ""
    if not url:
        return {"label": None}
    try:
        body = json.dumps(
            {"premise": (premise or "")[:6000], "hypothesis": (hypothesis or "")[:1000]}
        ).encode()
        req = urllib.request.Request(
            url.rstrip("/") + "/api/nli", data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8", "ignore"))
    except Exception:
        return {"label": None}


_NLI_MAP = {"entailment": "SUPPORTS", "contradiction": "CONTRADICTS", "neutral": "NEI"}


def aggregate_l2(gen_verdict: str, nli_out: dict) -> dict:
    """生成式裁判 + NLI 第三票 → 聚合(实验验证:REFUTES F1 0→0.63)。
    产品哲学:聚合结论只用于注记/复核标记——contested 必须 needs_human_check,
    绝不自动翻转机械层判定(与 L4 保守策略一致)。"""
    nv = _NLI_MAP.get((nli_out or {}).get("label") or "")
    if nv is None or (nli_out or {}).get("abstain"):
        return {"confidence": "single", "nli": "abstained"}
    if nv == gen_verdict:
        return {"confidence": "high", "nli": nv}
    return {"confidence": "contested", "nli": nv}


def judge_endpoint_available() -> bool:
    """L2 外置裁判端点是否配置(--judge-url,OpenAI 兼容:ollama/llama-server/GLM 网关)。"""
    return bool(_ROOT._OPTS.get("judge_url"))


def _scan_label(text: str, labels: tuple) -> str:
    """末位词边界标签提取（思考型模型的思维链里前面可能顺嘴提到其它标签）。"""
    best = None
    for m in re.finditer(r"\b(" + "|".join(labels) + r")\b", text or "", re.I):
        best = m.group(1).upper()
    return best or ""


def _norm_for_quote(x: str) -> str:
    """引文回验归一：NFKC（全角→半角，消全角数字误杀）+小写+去非字母数字
    CJK（对标 ch_registry._title_norm 口径）。"""
    import unicodedata
    x = unicodedata.normalize("NFKC", str(x or ""))
    return re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", x.lower())


def verify_quote_in_evidence(quote: str, evidence: str) -> bool:
    """F96 证据引用约束的确定性回验：裁判给的 quote 必须能在 EVIDENCE 里
    找到（归一后子串包含）——无锚引文=不可验证判定，一律降 NEI。
    纯函数零网络。"""
    q = _norm_for_quote(quote)
    e = _norm_for_quote(evidence)
    return bool(q) and bool(e) and q in e


_JUDGE_V2_INSTRUCTION = (
    "你必须同时输出 JSON：{\"label\": \"SUPPORTS|CONTRADICTS|NEI\", "
    "\"quote\": \"支撑该标签的 EVIDENCE 原文片段（逐字摘录，不得改写）\", "
    "\"confidence\": \"high|medium|low\", "
    "\"reason\": \"≤40字理由\"}。"
    "quote 必须逐字来自 EVIDENCE——无原文锚点的判定视为无效。"
)


def parse_judge_v2(payload_text: str, evidence: str, labels: tuple) -> dict:
    """F96 schema v2 解析+回验。返回 {label, quote, confidence, reason,
    quote_verified, degraded?}。判定优先级：
      ①JSON 形态（含 label+quote）→ 回验 quote：in evidence→可信判定；
        不在→NEI+degraded=quote-unverified（不可验证锚点=不可信）
      ②仅 label / JSON 无 quote（宽松端点形态）→ 接受 + degraded=v1-schema
      ③垃圾/label 非法→NEI+degraded=unparsed-reply
      （决策表补格——审计可选3：JSON label 非法走 ③ 非 v1-schema）
    纯函数零网络。"""
    text = str(payload_text or "").strip()
    label = _scan_label(text, labels)
    quote = ""
    confidence = ""
    reason = ""
    is_json = text.startswith("{")
    if is_json:
        try:
            obj = json.loads(text)
            if isinstance(obj, dict):
                label = _scan_label(str(obj.get("label") or ""), labels) or label
                quote = str(obj.get("quote") or "")
                confidence = str(obj.get("confidence") or "")
                reason = str(obj.get("reason") or "")
        except Exception:
            pass
    v2_nei_compliant = is_json and "quote" in text  # 合规 v2 NEI 不标降级
    out = {"label": label or "NEI", "quote": quote[:300],
           "confidence": confidence if confidence in ("high", "medium", "low") else "",
           "reason": reason[:200]}
    if label and label != "NEI":
        if quote:
            if verify_quote_in_evidence(quote, evidence):
                out["quote_verified"] = True
                return out
            # 不可验证锚点：判定降 NEI（诚实降级，绝不保留无锚结论）
            out["label"] = "NEI"
            out["quote_verified"] = False
            out["degraded"] = "quote-unverified"
            return out
        # JSON 缺 quote（宽松端点/旧形态）与 label-only 同类——v1 兼容接受
        # （电池实锤：ollama format v2 部分服从形态不得丢判定）
        out["degraded"] = "v1-schema"
        return out
    if label == "NEI":
        if not (v2_nei_compliant or out.get("degraded")):
            out["degraded"] = "v1-schema"
        return out
    out["label"] = "NEI"
    out["degraded"] = "unparsed-reply:" + text[:40]
    return out


def judge_claim_via_endpoint(claim: str, evidence: str, timeout: float = 60) -> dict:
    """L4 裁判调用：外部端点判 SUPPORTS/CONTRADICTS/NEI（v3.1 双端点加固）。
    - URL 以 /v1 结尾 → OpenAI 兼容（ollama /v1、llama-server、GLM 网关）；
      content 为空时回退 reasoning 字段（qwen3 等思考模型把结论留在 reasoning——
      实测 /no_think 软开关与 /v1 透传 think 均不可靠，故三者都做）。
    - 其他 URL → ollama 原生 /api/chat：think:false + format JSON schema 枚举强制直答
      （思考模型唯一可靠路径，harness 实测）。
    判不出 → NEI + degraded 注记；无端点 → NEI + no-judge-endpoint。零新依赖。"""
    if not _ROOT.judge_endpoint_available():
        return {"verdict": "NEI", "degraded": "no-judge-endpoint"}
    labels = ("SUPPORTS", "CONTRADICTS", "NEI")
    # v8.6.0 F96 schema v2：证据引用约束——判定必须逐字锚定 EVIDENCE 原文，
    # 引擎确定性回验锚点（quote-unverified → NEI 诚实降级）
    prompt = (
        "你是证据核查裁判。给定 CLAIM 与 EVIDENCE,判定标签三选一：\n"
        "SUPPORTS（证据支持声明）/ CONTRADICTS（证据反驳声明）/ NEI（证据不足）。\n"
        + _JUDGE_V2_INSTRUCTION + "\n\n"
        f"CLAIM: {claim[:800]}\n\nEVIDENCE: {evidence[:3000]}\n\n输出 JSON:"
    )
    api = _ROOT._OPTS["judge_url"].rstrip("/")
    model = _ROOT._OPTS.get("judge_model", "qwen3.8-27b")
    try:
        if api.endswith("/v1"):
            body = json.dumps(
                {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt + " /no_think"}],
                    "temperature": 0,
                    # v8.6.0 F96 审计必修2：v1 label-only 预算(96)截断 v2 载荷
                    # （label+quote+confidence+reason ≈40-80 token）——native
                    # 路径 quote 回验会系统性空转，按 v2 载荷重估
                    "max_tokens": 256,
                }
            ).encode()
            req = urllib.request.Request(
                api + "/chat/completions", data=body, headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as r:
                msg = (
                    json.loads(r.read().decode("utf-8", "ignore"))
                    .get("choices", [{}])[0]
                    .get("message", {})
                )
            reas = msg.get("reasoning") or ""
            v2 = parse_judge_v2(msg.get("content") or "", evidence, labels)
            # 审计可选3：锚点回验失败也试一次 reasoning 兜底（思考型模型常把
            # 合规 JSON 放 reasoning——content 通道 quote-unverified 不终结）
            if v2["label"] != "NEI" or "unparsed" not in str(
                    v2.get("degraded")) and str(
                    v2.get("degraded")) != "quote-unverified":
                return {"verdict": v2["label"], **{k: v for k, v in v2.items()
                                                   if k != "label"}}
            v2r = parse_judge_v2(reas, evidence, labels)
            if v2r["label"] != "NEI" or "unparsed" not in str(v2r.get("degraded")):
                out = {"verdict": v2r["label"], **{k: v for k, v in v2r.items()
                                                   if k != "label"}}
                # v3.1 契约优先：结论确实来自 reasoning——该标记比 v1-schema 更具体
                out["degraded"] = "parsed-from-reasoning"
                return out
            return {
                "verdict": "NEI",
                "degraded": "unparsed-reply:" + (msg.get("content") or reas)[:40],
            }
        schema = {
            "type": "object",
            "properties": {
                "label": {"type": "string", "enum": list(labels)},
                "quote": {"type": "string"},
                "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                "reason": {"type": "string"},
            },
            "required": ["label", "quote"],
        }
        body = json.dumps(
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "think": False,
                "stream": False,
                "format": schema,
                "options": {"temperature": 0, "num_predict": 160},
            }
        ).encode()
        req = urllib.request.Request(
            api + "/api/chat", data=body, headers={"Content-Type": "application/json"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            msg = json.loads(r.read().decode("utf-8", "ignore")).get("message", {})
        out = (msg.get("content") or msg.get("thinking") or "").strip()
        v2 = parse_judge_v2(out, evidence, labels)
        return {"verdict": v2["label"], **{k: v for k, v in v2.items() if k != "label"}}
    except Exception as e:
        return {"verdict": "NEI", "degraded": f"endpoint-error:{type(e).__name__}"}


# ═══ v7.5.0 F85 Claim 归一化（Beyond Hallucinated References 方向）═══
_CLAIM_NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
_CLAIM_NEG_RE = re.compile(
    r"(?:\bnot\b|\bno\b|\bnever\b|\bwithout\b|\bfail\w*\b|" r"不|未|无|非|没有|未能)", re.I
)
_CLAIM_HEDGE_RE = re.compile(
    r"(?:\bmay\b|\bmight\b|\bcould\b|\bperhaps\b|\bpossibly\b|"
    r"\bapproximately\b|\baround\b|\babout\b|"
    r"可能|也许|或许|大约|约|近似|若干)",
    re.I,
)


def normalize_claim(text: str) -> dict:
    """v7.5.0 F85 claim 归一化（语义层比对原料——规则零模型零网络）：
    ①数字序列抽取（量值漂移检测原料）②否定极性 ③模糊限定 ④小写去标点
    词干近似串。返回 {"tokens": str, "numbers": [float|str], "negated": bool,
    "hedged": bool}。"""
    s = str(text or "").strip()
    numbers = []
    for m in _CLAIM_NUM_RE.finditer(s):
        raw = m.group(0).replace(",", ".")
        try:
            numbers.append(float(raw))
        except ValueError:
            numbers.append(raw)
    negated = bool(_CLAIM_NEG_RE.search(s))
    hedged = bool(_CLAIM_HEDGE_RE.search(s))
    tokens = re.sub(r"[^a-z0-9\u4e00-\u9fff ]+", " ", s.lower())
    tokens = re.sub(r"\s+", " ", tokens).strip()
    return {"tokens": tokens, "numbers": numbers, "negated": negated, "hedged": hedged}


def claim_similarity(claim_a: str, claim_b: str) -> dict:
    """两条 claim 的归一化比对（语义层审查原料）：词串相似度+数字集一致性+
    极性一致性。返回 {"token_sim": f, "numbers_match": bool|None,
    "polarity_match": bool, "verdict_hint": "consistent|mismatch|unclear"}。
    verdict_hint 仅供语义层模型参考（机械层绝不消费——三值裁决分离）。"""
    a = normalize_claim(claim_a)
    b = normalize_claim(claim_b)
    import difflib

    token_sim = (
        round(difflib.SequenceMatcher(None, a["tokens"], b["tokens"]).ratio(), 3)
        if a["tokens"] and b["tokens"]
        else 0.0
    )
    numbers_match = None
    if a["numbers"] and b["numbers"]:
        numbers_match = sorted(map(float, a["numbers"])) == sorted(map(float, b["numbers"]))
    polarity_match = a["negated"] == b["negated"]
    if not a["tokens"] or not b["tokens"]:
        hint = "unclear"  # 空 claim 无可比面（v7.5.0 边界守卫）
    elif token_sim >= 0.82 and numbers_match is not False and polarity_match:
        hint = "consistent"
    elif token_sim < 0.34 or numbers_match is False or not polarity_match:
        hint = "mismatch"
    else:
        hint = "unclear"
    return {
        "token_sim": token_sim,
        "numbers_match": numbers_match,
        "polarity_match": polarity_match,
        "verdict_hint": hint,
    }

# ---------------- v10.2.0 F112 文本诚信筛查（--text-triage / --triage-lexicon） ----------------
# Tortured-phrase 样本词表扫描：把文档文本做 NFKC+casefold+空白归一后做词边界
# 短语匹配，输出命中/上下文/疑似原意；advisory 仅线索，绝不改判定。词表可内置
# 样本（references/data/tortured_phrases.json；wheel 无数据文件时回退内置最小表）
# 或用 --triage-lexicon 自定义。

_F112_DEFAULT_REL = os.path.join("..", "references", "data", "tortured_phrases.json")
_F112_MAX_LEX = 5000
_F112_MAX_PHRASE = 200
_F112_MAX_TEXT = 5 * 1024 * 1024
_F112_FALLBACK_PHRASES = [
    ("bosom peril", "breast cancer"),
    ("counterfeit consciousness", "artificial intelligence"),
    ("profound neural organization", "deep neural network"),
    ("convolutional neural organization", "convolutional neural network"),
    ("recurring neural organization", "recurrent neural network"),
    ("irregular timberland", "random forest"),
    ("choice tree", "decision tree"),
    ("gullible Bayes", "naive Bayes"),
    ("cellular breakdown in the lungs", "lung cancer"),
    ("insusceptible framework", "immune system"),
    ("fluffy rationale", "fuzzy logic"),
    ("fortification learning", "reinforcement learning"),
]


def _f112_norm_phrase(s) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKC", str(s or "")).casefold()
    return re.sub(r"\s+", " ", s).strip()


def _f112_fallback_lexicon() -> dict:
    """内置最小回退词表（wheel/独立安装无 references/data 时使用）。"""
    return {"phrases": [{"phrase": p, "phrase_norm": _f112_norm_phrase(p),
                         "intended": i, "note": "builtin fallback"}
                        for p, i in _F112_FALLBACK_PHRASES],
            "source": "builtin-fallback", "path_source": "fallback",
            "n": len(_F112_FALLBACK_PHRASES)}


def load_triage_lexicon(path: str = "") -> dict:
    """加载 tortured-phrase 词表（内置样本或 --triage-lexicon 自定义）。
    接受 {"phrases":[{"phrase","intended","note"}]} / 字符串列表 / {phrase: intended}
    （"phrases" 为保留 envelope 键）；UTF-8/BOM 兼容；短语须为字符串且 ≤200 字符。
    坏文件/空表抛 ValueError；自定义路径缺失抛 OSError。"""
    if path:
        src = os.path.expanduser(str(path))
        label = os.path.basename(src)
        ptype = "custom"
    else:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), _F112_DEFAULT_REL)
        label = "builtin"
        ptype = "builtin"
    try:
        with open(src, encoding="utf-8-sig") as f:
            doc = json.load(f)
    except FileNotFoundError:
        if ptype == "builtin":
            return _ROOT._f112_fallback_lexicon()
        raise
    if isinstance(doc, dict) and "phrases" in doc:
        raw = doc["phrases"]
        if not isinstance(raw, list):
            raise ValueError("phrases 字段须为列表")
    elif isinstance(doc, list):
        raw = doc
    elif isinstance(doc, dict):
        raw = [{"phrase": k, "intended": v} for k, v in doc.items()]
    else:
        raise ValueError("词表形态不支持（应为 phrases 列表/字符串列表/映射）")
    if not isinstance(raw, list) or not raw or len(raw) > _F112_MAX_LEX:
        raise ValueError("词表为空或过大（上限 %d 条）" % _F112_MAX_LEX)
    phrases, seen = [], set()
    for it in raw:
        if isinstance(it, str):
            p, intended, note = it, "", ""
        elif isinstance(it, dict):
            if not isinstance(it.get("phrase"), str):
                continue
            p = it.get("phrase")
            intended = str(it.get("intended") or "")
            note = str(it.get("note") or "")
        else:
            continue
        if len(p) > _F112_MAX_PHRASE:
            continue
        pn = _f112_norm_phrase(p)
        if len(pn) < 3 or pn in seen:
            continue
        seen.add(pn)
        phrases.append({"phrase": p.strip(), "phrase_norm": pn,
                        "intended": intended, "note": note})
    if not phrases:
        raise ValueError("词表无有效短语（每条至少 3 字符）")
    return {"phrases": phrases, "source": label, "path_source": ptype,
            "n": len(phrases)}


def _f112_boundary_char(ch: str) -> bool:
    """词边界阻断字符：Unicode 字母/数字/下划线（Han 汉字除外——中文文本中
    英文短语常无空格紧邻汉字，不应漏报；西里尔/希腊/假名/韩文等仍阻断以避误报）。"""
    if not ch:
        return False
    o = ord(ch)
    if 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF:
        return False
    return ch.isalnum() or ch == "_"


def _f112_hit_ok(norm: str, start: int, end: int, pn: str) -> bool:
    """边界只应用于短语首/尾为词字符的一侧（标点/连字符开头结尾短语不做边界）。"""
    if pn and (pn[0].isalnum() or pn[0] == "_") and start > 0:
        if _f112_boundary_char(norm[start - 1]):
            return False
    if pn and (pn[-1].isalnum() or pn[-1] == "_") and end < len(norm):
        if _f112_boundary_char(norm[end]):
            return False
    return True


def scan_text_triage(text: str, lexicon: dict) -> dict:
    """文本扫描（纯函数）：NFKC+casefold+空白归一，按词字符边界过滤的短语匹配；
    上下文为归一化文本 ±60 字符切片（每类最多 4 条）。返回 {"n_hits","n_distinct",
    "lexicon_size","contexts_normalized":True,"hits":[...]}（count 降序/短语序）。"""
    import unicodedata
    raw = str(text or "")
    if len(raw) > _F112_MAX_TEXT:
        raw = raw[:_F112_MAX_TEXT]  # 上限保护（调用方 CLI 已先行拒绝）
    norm = unicodedata.normalize("NFKC", raw).casefold()
    norm = re.sub(r"\s+", " ", norm)
    hits, total = [], 0
    ents = (lexicon or {}).get("phrases") if isinstance(lexicon, dict) else None
    if not isinstance(ents, list):
        ents = []
    for ent in ents:
        if isinstance(ent, str):
            ent = {"phrase": ent}
        if not isinstance(ent, dict):
            continue
        pn = _f112_norm_phrase(ent.get("phrase") or ent.get("phrase_norm"))
        if len(pn) < 3:
            continue
        pat = re.escape(pn)
        cnt, ctx = 0, []
        for m in re.finditer(pat, norm):
            if not _f112_hit_ok(norm, m.start(), m.end(), pn):
                continue
            cnt += 1
            if len(ctx) < 4:
                lo = max(0, m.start() - 60)
                hi = min(len(norm), m.end() + 60)
                ctx.append(norm[lo:hi].strip())
        if cnt:
            total += cnt
            hits.append({"phrase": str(ent.get("phrase") or pn),
                         "intended": str(ent.get("intended") or ""),
                         "note": str(ent.get("note") or ""), "count": cnt,
                         "contexts": ctx})
    hits.sort(key=lambda h: (-h["count"], str(h["phrase"])))
    return {"n_hits": total, "n_distinct": len(hits),
            "lexicon_size": len(ents), "contexts_normalized": True, "hits": hits}


def render_triage_md(triage: dict, meta: dict = None) -> str:
    """文本诚信筛查报告（markdown sidecar；畸形输入稳健、HTML 转义防注入）。"""
    triage = triage if isinstance(triage, dict) else {}
    meta = meta if isinstance(meta, dict) else {}

    def _esc(s, n=0):
        s = str(s if s is not None else "")
        s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        s = s.replace("\n", " ").replace("|", "\\|")
        return (s[: n - 3] + "...") if n and len(s) > n else s

    hits = [h for h in (triage.get("hits") if isinstance(triage.get("hits"), list)
                        else []) if isinstance(h, dict)]
    lines = [
        "# 文本诚信筛查报告（F112 tortured-phrase 样本词表）",
        "",
        f"- 源文件：{_esc(meta.get('file', '-'))}；词表：{_esc(meta.get('lexicon_source', '-'))}"
        f"（{triage.get('lexicon_size', 0)} 条）",
        f"- 命中 {triage.get('n_hits', 0)} 处 / {triage.get('n_distinct', 0)} 类短语",
        "- 边界：仅可疑措辞线索（advisory），样本词表非穷尽、可能误报——须人工在"
        "上下文中复核；绝不改判定。",
        "- 上下文为归一化文本（NFKC+小写+空白折叠）±60 字符切片；每短语最多保留 4 条、"
        "报告展示第 1 条。",
        "",
    ]
    if not hits:
        lines.append("（无命中）")
        return "\n".join(lines) + "\n"
    lines += ["| 短语 | 疑似原意 | 命中 | 上下文（±60 字符） |", "|---|---|---|---|"]
    for h in hits:
        cnt = h.get("count", 0)
        try:
            cnt = int(cnt)
        except (TypeError, ValueError):
            cnt = 0
        ctxs = h.get("contexts") if isinstance(h.get("contexts"), list) else [""]
        lines.append("| %s | %s | %s | %s |" % (
            _esc(h.get("phrase", "")), _esc(h.get("intended", "") or "-"),
            cnt, _esc(ctxs[0] if ctxs else "", 120)))
    return "\n".join(lines) + "\n"
