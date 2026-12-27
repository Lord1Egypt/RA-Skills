"""cite-holmes v6.0.0 模块层：ch_verify（由手术脚本从单文件引擎分层，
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


def discover_refs(
    topic: str,
    limit: int = 10,
    timeout: float = 15.0,
    since: int = None,
    sort: str = "relevance",
    policy: dict = None,
) -> tuple:
    """v4.5.0 文献发现：主题 → PubMed + OpenAlex 双源检索 → 候选清单。

    把 skill 从「验已有的文献」扩展为「找文献且出生即核验」——检索结果天然
    带官方标识符（PMID/DOI），交回主管道后走全部既有核验栈（含撤稿检测），
    输出一份每条都验过的文献清单（GB/T/BibTeX 一键导出）。
    返回 (refs, notes)：单源失败静默跳过（绝不因单源失败崩批）；
    跨源按 doi/pmid/题名规一化去重；since 过滤出版年（近 N 年检索）。
    v4.6.0：跨源题名合并——同一论文一侧带 DOI 一侧仅题名时合并字段不再重复
    （原三级互斥键只认同键，跨源残余重复）。"""
    refs, notes = [], []
    seen = set()

    def _key(doi, pmid, title):
        return (
            f"doi:{doi.lower()}"
            if doi
            else (
                f"pmid:{pmid}"
                if pmid
                else "t:" + re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", (title or "").lower())[:60]
            )
        )

    def _add(doi, pmid, title, source, year, cited_by=None, src_type=None):
        doi = (doi or "").replace("https://doi.org/", "").strip()
        pmid = str(pmid or "").strip()
        title = re.sub(r"\s+", " ", str(title or "")).strip()
        if not title or len(title) < 15:
            return
        k = _key(doi, pmid, title)
        if k in seen or k == "t:":
            return
        seen.add(k)
        ref = {"title": title, "source": str(source or ""), "year": year}
        if doi and _ROOT.DOI_RE.match(doi):
            ref["doi"] = doi
        if pmid and _ROOT.PMID_RE.match(pmid):
            ref["pmid"] = pmid
        if isinstance(cited_by, int) and cited_by >= 0:
            ref["_cited_by"] = cited_by  # v4.9.0 综述工作台展示用（核验期 S2 优先）
        if src_type:
            ref["_src_type"] = str(src_type)  # v5.2.0 信源政策（journal_only 过滤依据）
        refs.append(ref)

    limit = max(1, min(int(limit or 10), 25))
    sort = sort if sort in ("relevance", "cited", "newest") else "relevance"
    # 源一：PubMed 主题检索（官方题录，PMID 天然在握）；newest→pub_date，
    # cited→relevance（PubMed 无被引序，回退并在 notes 声明）
    pm_sort = "pub_date" if sort == "newest" else "relevance"
    if sort == "cited":
        notes.append("PubMed 无被引排序——该源按相关性回退")
    try:
        u = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi" + _ROOT._ncbi_qs(
            f"?db=pubmed&retmode=json&retmax={limit}&sort={pm_sort}" f"&term={quote(topic)}"
        )
        if not _ROOT._cb_open(u):
            _ROOT._ncbi_rate_wait()
            req = urllib.request.Request(
                u, headers={"User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research"}
            )
            with _ROOT._urlopen_retry(req, timeout) as resp:
                j = json.loads(resp.read().decode("utf-8", "ignore"))
            _ROOT._cb_record(u, False)
            ids = [str(x) for x in ((j.get("esearchresult") or {}).get("idlist") or [])]
            if ids:
                u2 = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi" + _ROOT._ncbi_qs(
                    f"?db=pubmed&retmode=json&id={','.join(ids)}"
                )
                _ROOT._ncbi_rate_wait()
                req2 = urllib.request.Request(
                    u2,
                    headers={"User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research"},
                )
                try:
                    with _ROOT._urlopen_retry(req2, timeout) as resp2:
                        j2 = json.loads(resp2.read().decode("utf-8", "ignore"))
                    _ROOT._cb_record(u2, False)
                except Exception:
                    _ROOT._cb_record(u2, True)  # 审计 P2：题录拉取失败也要进断路器记账
                    j2 = {}
                res = j2.get("result") or {}
                for pid in ids:
                    doc = res.get(pid) or {}
                    my = re.search(r"(19|20)\d{2}", str(doc.get("pubdate") or ""))
                    _add(
                        _ROOT._pmid_reg_doi(doc),
                        pid,
                        doc.get("title"),
                        doc.get("source") or "",
                        int(my.group(0)) if my else None,
                    )
            else:
                notes.append("PubMed 该主题零命中")
        else:
            notes.append("PubMed 断路器跳过")
    except urllib.error.HTTPError as e:
        _ROOT._cb_record(u, False, degrade=False)  # 审计 P2：服务器应答不熔断，但必须记账
        notes.append(
            f"PubMed HTTP {e.code}——本源跳过"
            + ("（限流，建议 NCBI_API_KEY）" if e.code in (429, 403) else "")
        )
    except Exception:
        _ROOT._cb_record(u, True)  # 审计 P2：传输失败必须进断路器/全局降级
        notes.append("PubMed 检索失败——本源跳过")
    # 源二：OpenAlex 主题检索（覆盖面更广，DOI 候选交回核验）
    ou = None
    try:
        q = quote(topic, safe="")
        ou = (
            f"https://api.openalex.org/works?search={q}&per-page={limit}"
            "&select=display_name,publication_year,doi,primary_location,cited_by_count"
            + (
                "&sort=cited_by_count:desc"
                if sort == "cited"
                else "&sort=publication_date:desc" if sort == "newest" else ""
            )
        )
        okey = _ROOT._OPTS.get("openalex_key") or ""
        if okey:
            ou += f"&api_key={quote(okey, safe='')}"
        if not _ROOT._cb_open(ou):
            oreq = urllib.request.Request(
                ou, headers={"User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research"}
            )
            with _ROOT._urlopen_retry(oreq, timeout) as oresp:
                oj = json.loads(oresp.read().decode("utf-8", "ignore"))
            _ROOT._cb_record(ou, False)
            for w in oj.get("results") or []:
                _src_obj = (
                    (w.get("primary_location") or {}).get("source")
                    if isinstance(w.get("primary_location"), dict)
                    else {}
                ) or {}
                _add(
                    w.get("doi"),
                    None,
                    w.get("display_name"),
                    _src_obj.get("display_name"),
                    w.get("publication_year"),
                    cited_by=w.get("cited_by_count"),
                    src_type=_src_obj.get("type"),
                )
        else:
            notes.append("OpenAlex 断路器跳过")
    except urllib.error.HTTPError as e:
        if ou:
            _ROOT._cb_record(ou, False, degrade=False)  # 服务器应答不熔断（自家惯例）
        notes.append(
            f"OpenAlex HTTP {e.code}——本源跳过"
            + (
                "（2026 年起生产调用需 --openalex-key）"
                if e.code == 403
                else "（限流）" if e.code == 429 else ""
            )
        )
    except Exception:
        if ou:
            _ROOT._cb_record(ou, True)
        notes.append("OpenAlex 检索失败——本源跳过")
    # v4.6.0：since 出版年过滤（无年份条目保留——宁多勿错杀）
    if since and int(since) >= 1900:  # 审计 P3：0/负数静默无效→下限门
        refs = [r for r in refs if not r.get("year") or int(r["year"]) >= int(since)]
    # 跨源题名合并：同题不同键（一侧 DOI 一侧仅题名）字段互补
    by_title, merged = {}, []
    for r in refs:
        tk = "t:" + re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", r["title"].lower())[:60]
        hit = by_title.get(tk)
        if hit is None:
            by_title[tk] = r
            merged.append(r)
        else:
            # 审计 P3：60 字符前缀碰撞可能是不同论文（如 part one vs part one
            # extended）——年份不相容不融合，防 crosscheck 假 invalid
            yr_ok = (
                not hit.get("year")
                or not r.get("year")
                or abs(int(hit["year"]) - int(r["year"])) <= 1
            )
            if yr_ok:
                for k, v in r.items():
                    if v and not hit.get(k):
                        hit[k] = v
                # 审计 P2-2：_cited_by=0 是有效测量值，falsy 守卫不得吞掉
                if hit.get("_cited_by") is None and r.get("_cited_by") is not None:
                    hit["_cited_by"] = r["_cited_by"]
    if policy and policy.get("journal_only"):  # v5.2.0 信源策展（discover 期硬过滤）
        _n0 = len(merged)
        merged = [
            r
            for r in merged
            if r.get("pmid") or r.get("_src_type") == "journal"  # PubMed 题录天然期刊
        ]
        if len(merged) < _n0:
            notes.append(
                f"信源政策 journal_only：过滤 {_n0 - len(merged)} 条"
                "非期刊源（预印本/知识库/未知类型）"
            )
    return merged, notes


def _parse_source_policy(spec: str):
    """v5.2.0 F30 信源政策解析：journal_only / allow-domain=a.org|b /
    deny-domain=x.com；逗号分段、竖线分域。非法段返回 None（调用方友好报错）。"""
    pol = {"journal_only": False, "allow": [], "deny": []}
    for seg in (spec or "").split(","):
        seg = seg.strip()
        if not seg:
            continue
        if seg == "journal_only":
            pol["journal_only"] = True
            continue
        for kind in ("allow-domain", "deny-domain"):
            if seg.startswith(kind + "="):
                doms = [d.strip().lower() for d in seg[len(kind) + 1 :].split("|") if d.strip()]
                if not doms:
                    return None
                pol["allow" if kind.startswith("allow") else "deny"].extend(doms)
                break
        else:
            return None
    return pol if (pol["journal_only"] or pol["allow"] or pol["deny"]) else None


def apply_source_policy(results: list, policy: dict, medical: bool = False) -> int:
    """v5.2.0 F30 信源政策（核验期）：违规**只注记+转人工**，绝不改判定
    （ADR-0005 纪律：政策是策展偏好不是真伪证据）。deny 命中/allow 未命中/
    journal_only 下非期刊 web 源 → checks.source_policy + note + needs_human。
    返回注记条数。"""
    if not policy:
        return 0
    n = 0
    for r in results:
        host = _ROOT._host_of(r.get("url") or "")
        viol = ""
        for d in policy.get("deny") or []:
            if host == d or host.endswith("." + d):
                viol = f"deny-domain 命中 {d}（该域已被政策排除）"
                break
        if not viol and policy.get("allow"):
            if host and not any(host == d or host.endswith("." + d) for d in policy["allow"]):
                viol = "allow-domain 未命中（来源不在政策允许域内）"
        if not viol and policy.get("journal_only") and host and r.get("url"):
            try:
                if _ROOT.classify_tier(r.get("url") or "", medical) != "journal":
                    viol = "journal_only：非期刊 web 来源（层级见 tier 列）"
            except Exception:
                pass
        if viol:
            r.setdefault("checks", {})["source_policy"] = {"violation": viol}
            r["note"] = (
                (r.get("note") + "；") if r.get("note") else ""
            ) + f"信源政策：{viol}——引用前请人工确认"
            r["needs_human_check"] = True
            n += 1
    return n


def apply_research_profile(path: str, args):
    """v5.3.0 F33 持久研究档案：JSON 键作**默认值**注入（显式 CLI 优先——
    只填空缺旗标，绝不覆盖用户显式值），返回已应用项清单（空表=档案全被
    显式旗标覆盖/空档案）；硬失败返回 None。未知键注记忽略（不失败）。
    绝不改判定语义——档案是过程偏好，不是真伪证据。"""
    try:
        with open(os.path.expanduser(path), encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        print(f"❌ 研究档案读取失败：{e}（--research-profile 需要结构化 JSON）", file=sys.stderr)
        return None
    if not isinstance(doc, dict):
        print("❌ 研究档案须为 JSON 对象（preset/source_policy/export 三键）", file=sys.stderr)
        return None
    known = {"preset", "source_policy", "export"}
    unknown = [k for k in doc if k not in known]
    if unknown:
        print(
            f"[profile] 未知键忽略：{', '.join(unknown)}（支持：preset / "
            "source_policy / export）"
        )
    applied = []
    pv = str(doc.get("preset") or "").strip()
    if pv and not getattr(args, "preset", ""):
        if pv not in ("submission", "deep"):
            print(f"❌ 档案 preset 非法：{pv}（支持 submission/deep）", file=sys.stderr)
            return None
        args.preset = pv
        applied.append(f"preset={pv}")
    sv = str(doc.get("source_policy") or "").strip()
    if sv and not getattr(args, "source_policy", ""):
        if _parse_source_policy(sv) is None:
            print(f"❌ 档案 source_policy 非法：{sv}", file=sys.stderr)
            return None
        args.source_policy = sv
        applied.append("source_policy=" + sv)
    ev = str(doc.get("export") or "").strip()
    if ev and not getattr(args, "export", ""):
        ok_fmts = {"bibtex", "gbt7714", "gb", "ris", "csv", "auditjson"}
        bad = [x for x in (t.strip().lower() for t in ev.split(",")) if x and x not in ok_fmts]
        if bad:
            print(f"❌ 档案 export 含未知格式：{bad}", file=sys.stderr)
            return None
        args.export = ev
        applied.append(f"export={ev}")
    return applied


def build_next_round(report: dict, out_path: str):
    """v5.5.0 F41 下一轮种子：从核验 JSON 报告提取未决条目生成重验骨架。
    收录 partial/unreachable/unverified（invalid 是终局判定不回收——死路不再
    撞）；每条带 _retry_reason（原注记截断）与原标识符，判定字段绝不写入
    （骨架是输入不是结论）。返回 (out_path, n)。硬失败 raise ValueError。"""
    results = report.get("results") if isinstance(report, dict) else None
    if not isinstance(results, list):
        raise ValueError("报告缺 results 数组——请提供本工具生成的完整 JSON")
    keep = []
    for r in results:
        if not isinstance(r, dict) or r.get("verdict") not in (
            "partial",
            "unreachable",
            "unverified",
        ):
            continue
        ref = {
            k: r.get(k)
            for k in ("title", "url", "doi", "pmid", "arxiv", "source", "year")
            if r.get(k)
        }
        if not ref:
            continue
        ref["_retry_reason"] = re.sub(r"\s+", " ", str(r.get("note") or ""))[:120]
        keep.append(ref)
    skeleton = {
        "_comment": (
            "cite-holmes 下一轮重验骨架（v%s 生成）：按需修订"
            "字段后作为 --refs 输入重跑；_retry_reason 仅供人读，"
            "引擎忽略未知键" % _ROOT.VERSION
        ),
        "refs": keep,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(skeleton, f, ensure_ascii=False, indent=2)
    return out_path, len(keep)


def _trace_append(path: str, mode: str, fields: dict) -> None:
    """v5.2.0 F31 研究底稿（append-only 审计链）：discover/verify 各轮追加
    轮次记录。只追加绝不改写；写失败静默（底稿是增强产物，绝不阻断主流程）。"""
    try:
        with open(os.path.expanduser(path), "a", encoding="utf-8") as f:
            f.write(f"\n## {time.strftime('%Y-%m-%d %H:%M:%S')} · {mode}\n")
            for k, v in fields.items():
                f.write(f"- {k}: {v}\n")
    except (OSError, ValueError):
        pass


def verify_one(ref: dict, idx: int, offline: bool, timeout: float, medical: bool = False) -> dict:
    """verify_one 对外入口（v5.6.0 拆分：核心 _verify_one_impl + 统一后处理）。
    OA 富集在 wrapper 统一接线——四条提前 return 的 verified 路径
    （PMID 反查/卷期页锚定/OpenAlex 找锚/着陆页救回）与主路径一样被覆盖。"""
    out = _verify_one_impl(ref, idx, offline, timeout, medical)
    try:
        out["field_audit"] = _ROOT.build_field_audit(ref, out)  # v9.1.0 F101
    except Exception:
        out["field_audit"] = {}
    try:
        out["locator_audit"] = _ROOT.build_locator_audit(ref, out)  # v9.3.0 F103
    except Exception:
        out["locator_audit"] = {}
    try:
        out["format_audit"] = _ROOT.build_format_audit(ref, out)  # v9.4.0 F104
    except Exception:
        out["format_audit"] = {}
    if isinstance(ref, dict) and ref.get("isbn"):
        try:  # v9.6.0 F106 ISBN-10/13 校验位（始终挂 checks.isbn；无效注记）
            _ic = _ROOT.isbn_check(ref.get("isbn"))
            if not isinstance(out.get("checks"), dict):
                out["checks"] = {}
            out["checks"]["isbn"] = _ic
            if not _ic.get("valid"):
                out["note"] = (out["note"] + "；" if out["note"] else "") + (
                    "ISBN 校验位不通过（%s）——非有效 ISBN，建议核对（注记级）"
                    % str(ref.get("isbn"))[:32])
        except Exception:
            pass
    if not offline:
        try:  # v9.6.0 F106 DataCite DOI 核验（注记级绝不改判定）
            _ROOT.datacite_enrich(out, ref, timeout)
        except Exception:
            pass
        _ROOT._open_access_enrich(out, timeout)
    return out


def _verify_one_impl(
    ref: dict, idx: int, offline: bool, timeout: float, medical: bool = False
) -> dict:
    def _s(v):
        return str(v) if v is not None else ""

    title_in = _s(ref.get("title"))
    out = {
        "index": idx,
        "title": title_in or "(无标题)",
        "url": _s(ref.get("url")).strip(),
        "doi": _s(ref.get("doi")).strip(),
        "pmid": _s(ref.get("pmid")).strip(),
        "arxiv": _ROOT.extract_arxiv_id(ref),
        "source": _s(ref.get("source")).strip(),
        "year": ref.get("year"),
        "tier": ref.get("tier") or "",
        "semantic": ref.get("semantic", ""),
        "verdict": "unverified",
        "http_status": None,
        "note": "",
        "needs_human_check": False,
        "checks": {},  # v1.9 透明工作底稿：逐项检查的结构化明细（随 JSON 报告/auditjson 导出）
        "semantic_audit": _ROOT.build_semantic_audit(ref),
    }  # v1.11 语义层底稿（dict 输入才非空）

    pmid = out["pmid"]
    doi_adj, doi_matched = "", False
    arxiv_adj, arxiv_matched = "", False
    retracted = False
    url = _ROOT.ref_to_url(ref)
    if not url:
        raw_arxiv = str(ref.get("arxiv") or "").strip()
        if raw_arxiv and not out["arxiv"]:
            out.update(
                verdict="invalid",
                note="arxiv 字段格式无法识别（应为 YYMM.NNNNN 或 category/NNNNNNN）",
            )
        else:
            # v9.6.0 F106 图书通道：仅带有效 ISBN 的图书/章节引用不再被「缺标识符」
            # 误判 invalid（offline 封顶 partial；online 走 OpenLibrary 书目比对，
            # 题名一致/不符/跨文字族/无题名均为结论性 partial 转人工；OpenLibrary
            # 未命中且声称题名非空时继续下方既有标题检索通道）
            _f106_isbn_ok = False
            if (isinstance(ref, dict) and ref.get("isbn")
                    and not out["doi"] and not out["pmid"] and not out["arxiv"]):
                _ii = _ROOT.isbn_check(ref.get("isbn"))
                if _ii.get("valid"):
                    _f106_isbn_ok = True
                    out["checks"]["isbn"] = _ii
                    if offline:
                        out.update(
                            verdict="partial",
                            note=(out["note"] + "；" if out["note"] else "")
                            + "ISBN 校验位通过（%s）；offline 模式未做图书元数据核验"
                            % (_ii.get("isbn13") or _ii.get("isbn10")),
                        )
                        return out
                    try:
                        if _ROOT.isbn_book_enrich(out, ref, max(timeout, 15.0)):
                            return out
                    except Exception:
                        pass
            # v3.4 外部独测合并(#2):无标识符引用先走标题检索(与 SKILL.md「查无≠编造」
            # 声明对齐)——确认存在→partial 保留;查无→unverified 转人工(诚实未知),
            # 不得以「缺标识符」判编造。离线模式维持原 invalid。
            t_claim = _ROOT.clean_title(str(ref.get("title") or "")).strip()
            if not t_claim and _f106_isbn_ok:
                # 审计必修1：有效 ISBN 无题名（OpenLibrary 未命中/失败）→ 诚实 partial
                out.update(
                    verdict="partial", needs_human_check=True,
                    note=(out["note"] + "；" if out["note"] else "")
                    + "ISBN 校验通过但未提供题名/书目未命中，无法比对——转人工复核",
                )
                return out
            if offline or not t_claim:
                out["verdict"] = "invalid"
                out["note"] = (out["note"] + "；" if out["note"] else "") + (
                    "缺少 url 且无可解析的 doi/pmid/arxiv"
                    + ("（pmid 须为 6-9 位数字）" if pmid else ""))
                return out
            # v4.0.0 Vancouver 医学引用的官方核验通道（PubMed 题名反查）——
            # 置于 OpenAlex/S2 之前：它是唯一能给出「官方一致→verified」的无
            # 标识符通道；未命中静默，继续现有确认路径（只确认不降级不变）
            pm_adj, pm_note, pm_matched, rev_pmid, pm_net_err = _ROOT.pubmed_title_reverse_lookup(
                t_claim, str(ref.get("source") or ""), ref.get("year"), max(timeout, 20.0)
            )  # 反查=esearch+esummary 两跳，单跳超时给足
            _eutils_open = any(d.get("open") for hk, d in _ROOT._CB.items() if "eutils" in hk)
            out["checks"]["pubmed_reverse"] = {
                "ran": True,
                "matched": pm_matched,
                "pmid": rev_pmid or None,
                "skipped_by_circuit": (not pm_matched and not pm_note and _eutils_open),
                # v4.1.0：传输失败与查无必须可区分（报告层按此注明「核验未完成」）
                "network_error": pm_net_err,
            }
            if pm_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + pm_note
            if pm_matched and pm_adj == "":
                # 审计 P3 修复:PMID 锚结构化回填——bibtex/CSV 导出与批内去重可获取
                if not out.get("pmid"):
                    out["pmid"] = rev_pmid
                out.update(
                    verdict="verified",
                    needs_human_check=False,
                    note=(out["note"] + "；" if out["note"] else "")
                    + "无标识符引用经 PubMed 官方题名反查核验一致，已回填 PMID 锚",
                )
                return out
            if pm_adj == "partial":
                out.update(verdict="partial", needs_human_check=True)
                return out
            # v4.2.0 卷期页锚定（题名反查未命中后的第二无标识符通道）：
            # 期刊+年+卷(期):页 是 PubMed 官方引文定位器，语言无关——
            # 中文声称题名 vs 登记题名翻译差异不再阻断核验
            loc_adj, loc_note, loc_matched, loc_pmid, loc_err = _ROOT.pubmed_locator_lookup(
                out["source"],
                ref.get("year"),
                ref.get("volume"),
                ref.get("issue"),
                ref.get("pages"),
                max(timeout, 15.0),
                claimed_title=t_claim,
            )
            out["checks"]["pubmed_locator"] = {
                "ran": bool(out["source"] and ref.get("volume") and ref.get("year")),
                "matched": loc_matched,
                "pmid": loc_pmid or None,
                "network_error": loc_err,
            }
            if loc_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + loc_note
            if loc_matched and loc_adj == "":
                if not out.get("pmid"):
                    out["pmid"] = loc_pmid
                out.update(
                    verdict="verified",
                    needs_human_check=False,
                    note=(out["note"] + "；" if out["note"] else "")
                    + "无标识符引用经 PubMed 卷期页锚定核验一致，已回填 PMID 锚",
                )
                return out
            oa_note, oa_confirmed, oa_doi = _ROOT.openalex_works_lookup(
                t_claim, ref.get("year"), timeout
            )
            out["checks"]["openalex"] = {
                "ran": True,
                "confirmed": oa_confirmed,
                "doi_candidate": oa_doi or None,
            }
            s2_matched, s2_note = _ROOT.s2_title_confirm(t_claim, timeout)
            out["checks"]["s2_title"] = {"matched": s2_matched}
            if oa_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + oa_note
            if s2_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + s2_note
            # v4.3.0 找锚→验锚链：OpenAlex 确认且带候选 DOI → DOI.org 权威核验。
            # OpenAlex 只当索引（聚合库记录质量参差，v1.8 既有结论），判定证据
            # 全部来自注册库；标题不符按 DOI 通路语义判（错引不因「存在相似条目」
            # 放行）；撤稿检测照走，锚定通路不绕开安全检查。
            if oa_confirmed and oa_doi and not offline and _ROOT.DOI_RE.match(oa_doi):
                doi_adj2, note2, doi_m2, csl2 = _ROOT.doi_metadata_match(
                    oa_doi,
                    _ROOT.clean_title(str(ref.get("title") or "")),
                    ref.get("year"),
                    timeout,
                    str(ref.get("source") or ""),
                    str(ref.get("authors") or ""),
                )
                out["checks"]["doi_metadata"] = {
                    "matched": doi_m2,
                    "adjust": doi_adj2,
                    "via": "openalex-anchor",
                }
                if csl2:
                    out["checks"]["doi_metadata"]["csl"] = csl2
                if note2:
                    out["note"] = (out["note"] + "；" if out["note"] else "") + note2
                ret2 = _ROOT.crossref_retraction_check(oa_doi, timeout)
                retracted = bool(ret2.get("retracted"))
                out["checks"]["retraction"] = ret2
                if ret2.get("nature"):
                    out["note"] = (
                        out["note"] + "；" if out["note"] else ""
                    ) + _ROOT._retraction_nature_note(
                        ret2["nature"],
                        ret2["when"],
                        ret2["notice_doi"],
                        (
                            "本地 Retraction Watch 索引"
                            if ret2.get("source") == "local"
                            else "Crossref/Retraction Watch"
                        ),
                    )
                elif ret2.get("check_failed"):
                    out["note"] = (
                        out["note"] + "；" if out["note"] else ""
                    ) + "撤稿检查未完成（网络传输失败，重试后仍不通）——非「未撤稿」"
                if doi_adj2 == "invalid":
                    out.update(verdict="invalid", needs_human_check=True)
                    return out
                if doi_adj2 == "":
                    if not doi_m2:
                        # 审计 P0 修复：元数据获取失败/断路器跳过的 adjust="" 不等于
                        # 「核验一致」——CN 网络 doi.org 常态不通，此场景旧逻辑会把
                        # 失败当一致升 verified。诚实封顶 partial 转人工
                        out.update(verdict="partial", needs_human_check=True)
                        return out
                    if retracted or ret2.get("nature") == "expression_of_concern":
                        out.update(verdict="partial", needs_human_check=True)
                    else:
                        if not out.get("doi"):
                            out["doi"] = oa_doi
                        out.update(
                            verdict="verified",
                            needs_human_check=False,
                            note=(out["note"] + "；" if out["note"] else "")
                            + "无标识符引用经 OpenAlex 找锚、DOI.org 权威核验一致，已回填 DOI 锚",
                        )
                    return out
                # doi_adj2 == "partial"（跨语言桥接未命中/相似度居中）→ 封顶 partial
                out.update(verdict="partial", needs_human_check=True)
                return out
            if oa_confirmed:
                out.update(verdict="partial", needs_human_check=True)
                return out
            out.update(
                verdict="unverified",
                needs_human_check=True,
                note=(out["note"] + "；" if out["note"] else "")
                + "无标识符且两库标题检索未确认——未知状态转人工，不作编造判定",
            )
            return out
        return out
    if not re.match(r"^https?://", url, re.IGNORECASE):
        out.update(verdict="invalid", note=f"url 非 http(s) 格式: {url[:60]}")
        return out

    if not out["tier"]:
        out["tier"] = _ROOT.classify_tier(url, medical)
    out["url"] = url
    if medical and out["tier"] in ("community", "social", "blog"):
        out["note"] = "医学模式：社区/社交/博客层来源不得支撑医学结论（仅作线索）"
    elif medical and out["tier"] == "preprint":
        out["note"] = "医学模式：预印本未经同行评审，证据强度受限"

    if offline:
        out["note"] = (out["note"] + "；" if out["note"] else "") + "offline 模式未做可达性检查"
    else:
        # 带 DOI 的引用优先走元数据核验：能同时判定「存在性」与「内容匹配」，
        # 且假 DOI 的 404 在这里直接判 invalid（不会先被可达性检查误判为 unreachable）
        retracted = False
        s2_matched = False
        if out["doi"] and _ROOT.DOI_RE.match(out["doi"]):
            doi_adj, note, doi_matched, doi_csl = _ROOT.doi_metadata_match(
                out["doi"],
                _ROOT.clean_title(str(ref.get("title") or "")),
                ref.get("year"),
                timeout,
                str(ref.get("source") or ""),
                str(ref.get("authors") or ""),
            )
            out["checks"]["doi_metadata"] = {"matched": doi_matched, "adjust": doi_adj}
            # v3.6:注册库权威元数据(GB/T 7714 导出原料)——仅 matched 时可信
            if doi_matched and doi_csl:
                out["checks"]["doi_metadata"]["csl"] = doi_csl
            if note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + note
            if doi_adj == "invalid":
                out.update(verdict="invalid", needs_human_check=True)
                return out
            # v1.9 Semantic Scholar 第三源：DOI.org 元数据没拿到时（网络受限/瞬时故障）
            # 的第二路正面确认——只确认不降级（S2 记录质量参差，不一致静默）
            if not doi_matched:
                s2_matched, s2note = _ROOT.s2_doi_confirm(
                    out["doi"], _ROOT.clean_title(str(ref.get("title") or "")), timeout
                )
                out["checks"]["s2"] = {"matched": s2_matched}
                if s2note:
                    out["note"] = (out["note"] + "；" if out["note"] else "") + s2note
            # v1.8 撤稿检测：真实存在的论文也可能是撤稿状态，不得作为有效证据
            # v4.1.0 分档：撤稿族降级转人工；EoC 同闸转人工；更正仅提示；
            # check_failed=True 可观测（传输失败≠「未撤稿」，报告层注明）
            ret = _ROOT.crossref_retraction_check(out["doi"], timeout)
            retracted = bool(ret.get("retracted"))
            out["checks"]["retraction"] = ret
            if ret.get("nature"):
                retnote = _ROOT._retraction_nature_note(
                    ret["nature"],
                    ret["when"],
                    ret["notice_doi"],
                    (
                        "本地 Retraction Watch 索引"
                        if ret.get("source") == "local"
                        else "Crossref/Retraction Watch"
                    ),
                )
            elif ret.get("check_failed"):
                retnote = (
                    "撤稿检查未完成（网络传输失败，重试后仍不通）——"
                    "本条结果不含撤稿核验，非「未撤稿」"
                )
            else:
                retnote = ""
            if retnote:
                out["note"] = (out["note"] + "；" if out["note"] else "") + retnote
                if retracted:  # EoC 的转人工在统一降级闸处理；更正提示不强制转人工
                    out["needs_human_check"] = True
            # v8.2.0 F92 多源交叉投票：OpenAlex 第二通路复核（同源 RW 撤稿信号+
            # 三字段一致性）。撤稿信号任一通路为真即从严（查有从严）；分歧注记
            # 级绝不改判定（铁律锁）；offline 跳过（本地缓存撤稿已有覆盖）。
            if not offline and _ROOT.DOI_RE.match(out["doi"]):
                oa_x = _ROOT.openalex_doi_crosscheck(out["doi"], timeout)
                if oa_x.get("ok"):
                    divs = _ROOT.crosscheck_divergences(
                        str(ref.get("title") or ""),
                        ref.get("year"),
                        str(ref.get("source") or ""),
                        oa_x,
                    )
                    if oa_x["is_retracted"] and not retracted:
                        retracted = True
                        # 审计必修①：与 Crossref 撤稿路径同口径——旗在翻转点直挂
                        # （verified 封顶闸只覆盖 partial 化路径，本就 partial 的
                        # 文献（blog 层/缺字段）不补旗=复核漏斗漏计）
                        out["needs_human_check"] = True
                        out["note"] = (
                            out["note"] + "；" if out["note"] else ""
                        ) + "OpenAlex 交叉：Retraction Watch 撤稿信号（第二通路复核，转人工）"
                    elif oa_x["is_retracted"] and retracted:
                        out["note"] = (
                            out["note"] + "；" if out["note"] else ""
                        ) + "撤稿信号双通路一致（Crossref+OpenAlex）"
                    out["checks"]["openalex_cross"] = {
                        "ran": True,
                        "is_retracted": oa_x["is_retracted"],
                        "title": oa_x.get("title", ""),
                        "year": oa_x.get("year"),
                        "venue": oa_x.get("venue", ""),
                        "divergence": divs,
                    }
                    if divs:
                        out["note"] = (
                            (out["note"] + "；" if out["note"] else "")
                            + "OpenAlex 交叉分歧："
                            + "、".join(divs)
                            + "（注记级，建议人工复核）"
                        )
                        out["needs_human_check"] = True
                else:
                    out["checks"]["openalex_cross"] = {"ran": False, "note": oa_x.get("note", "")}
        # 带 arXiv ID 的引用同层核验（无 DOI 时）：官方 API 查无记录 → 直接 invalid，
        # 同样先于可达性检查，避免假 ID 被误判为 unreachable（v1.5）
        elif out["arxiv"]:
            _vmeta = {}  # v8.7.0 F97 审计必修1：sink 透出 latest_v（零二次外呼）
            arxiv_adj, note, arxiv_matched = _ROOT.arxiv_metadata_match(
                out["arxiv"],
                _ROOT.clean_title(str(ref.get("title") or "")),
                ref.get("year"),
                timeout,
                sink=_vmeta,
            )
            out["checks"]["arxiv_metadata"] = {"matched": arxiv_matched, "adjust": arxiv_adj}
            if note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + note
            if arxiv_adj == "invalid":
                out.update(verdict="invalid", needs_human_check=True)
                return out
            # v8.7.0 F97 版本滞后结构化键（零网络——数据来自 metadata 同响应，
            # sink 透出；滞后提示注记由 v2.0.0 ver_note 既有承载，零冗余双注记）
            if _vmeta.get("latest_v") and _vmeta.get("claimed_v") is not None                     and _vmeta["latest_v"] > _vmeta["claimed_v"]:
                out["checks"]["arxiv_versions"] = {
                    "claimed_v": _vmeta["claimed_v"],
                    "latest_v": _vmeta["latest_v"],
                    "stale": True,
                }
        # v1.6：双键引用（doi+pmid）做交叉一致性——两键各自真实也可能拼接造假，
        # 元数据层判定，先于可达性检查
        if (
            out["doi"]
            and _ROOT.DOI_RE.match(out["doi"])
            and out["pmid"]
            and _ROOT.PMID_RE.match(out["pmid"])
        ):
            xadj, xnote = _ROOT.pmid_doi_crosscheck(out["pmid"], out["doi"], timeout)
            # v8.4.0 F94 审计必修1a：记录结论（原 {"done": True} 让拼接造假
            # invalid 条目在证据链显示「hit 一致」——证据链与判定矛盾）
            out["checks"]["doi_pmid_crosscheck"] = {
                "done": True, "adjust": xadj, "note": xnote or "",
            }
            if xnote:
                out["note"] = (out["note"] + "；" if out["note"] else "") + xnote
            if xadj == "invalid":
                out.update(verdict="invalid", needs_human_check=True)
                return out
        reachable, status, note = _ROOT.check_url(url, timeout)
        out["http_status"] = status
        out["checks"]["url"] = {"reachable": reachable, "status": status}
        out["note"] = (out["note"] + "；" if out["note"] else "") + note
        if not reachable:
            # DOI/arXiv 注册元数据或 S2 交叉已确认存在 + 着陆页反爬（403/429）→
            # 引用存在性已被官方注册库证实，不能因反爬误判为 unreachable。评审修正：
            # 救回不再无条件盖 verified——层级/字段门控照走，防"真 ID + 403 博客链接"骗过权威层
            if (doi_matched or arxiv_matched or s2_matched) and status in (403, 429):
                label = "DOI" if doi_matched else "arXiv" if arxiv_matched else "Semantic Scholar"
                out["note"] = (
                    out["note"] + "；" if out["note"] else ""
                ) + f"着陆页反爬（HTTP {status}），但 {label} 注册元数据核验一致——存在性已确认"
                # v1.5 二轮评审 P1：元数据本身判 partial（相似度 0.50-0.82）时，
                # 救回同样不得给 verified——与 200 路径末尾的降级不变量保持一致，
                # 防"疑似错引"借反爬救回混进 verified（进而流入 bibtex/strict CI）
                if (
                    out["tier"] in _ROOT.TRUSTED_TIERS
                    and not _ROOT.missing_fields(ref)
                    and doi_adj != "partial"
                    and arxiv_adj != "partial"
                ):
                    out["verdict"] = "verified"
                else:
                    out["verdict"] = "partial"
                # v4.1.0：撤稿族与 EoC 同闸——反爬救回不得把带通告的文献盖成 verified
                if (
                    retracted
                    or (out["checks"].get("retraction") or {}).get("nature")
                    == "expression_of_concern"
                ) and out["verdict"] == "verified":
                    out["verdict"] = "partial"
                    out["needs_human_check"] = True
                return out
            # v1.5：arXiv ID 以 arxiv.org/abs 为官方解析器——官方站可达却对该 ID
            # 返回 404 → 官方库查无此 ID，判 invalid（官方 API 被墙时兜底）。
            # 评审修正（P0）：仅当元数据核验未能确认存在时才允许此判定——
            # 官方 API 刚确认过存在时，脏 URL 的 404 不得反转成 invalid；
            # 此逻辑仅适用于解析器域名，普通网页 404 仍是 unreachable
            elif (
                status == 404
                and not (doi_matched or arxiv_matched)
                and re.match(
                    r"^https?://(?:www\.|export\.)?arxiv\.org/(?:abs|pdf)/", url, re.IGNORECASE
                )
            ):
                out.update(
                    verdict="invalid",
                    needs_human_check=True,
                    note=(out["note"] + "；" if out["note"] else "")
                    + "arXiv 官方站对该 ID 返回 404（官方库查无）→ 疑似编造引用",
                )
                return out
            # v5.6.0 审计修复（T2 实战回归）：PubMed 落地页对不存在 PMID 开始返回
            # 真 404——unreachable 提前 return 不得屏蔽 E-utilities 权威存在性判定
            # （假 PMID 落地页 404 → 仍须判 invalid）。pubmed_pmid_exists 自身契约
            # fail-safe：传输失败按可达处理（True），只有注册库确凿查无才 False。
            m_pm = _ROOT.PUBMED_URL_RE.match(url)
            if m_pm:
                pmid_ok, pmid_note = _ROOT.pubmed_pmid_exists(m_pm.group(1), timeout)
                if not pmid_ok:
                    out.update(
                        verdict="invalid",
                        needs_human_check=True,
                        note=(out["note"] + "；" if out["note"] else "") + pmid_note,
                    )
                    return out
            out.update(
                verdict="unreachable",
                needs_human_check=True,
                note=(out["note"] + "；" if out["note"] else "")
                + "可能反爬/临时故障，不等于不存在",
            )
            # v1.5 存档兜底：不可达 ≠ 不存在，附 Wayback 存档链给人工复核做对照
            wb = _ROOT.wayback_available(url, timeout)
            out["checks"]["wayback"] = {"archive_found": bool(wb)}
            if wb:
                out["note"] = (out["note"] + "；" if out["note"] else "") + wb
            return out
        m = _ROOT.PUBMED_URL_RE.match(url)
        if m:
            pmid_ok, pmid_note = _ROOT.pubmed_pmid_exists(m.group(1), timeout)
            if not pmid_ok:
                out.update(
                    verdict="invalid",
                    needs_human_check=True,
                    note=(out["note"] + "；" if out["note"] else "") + pmid_note,
                )
                return out
            out["note"] = (out["note"] + "；" if out["note"] else "") + pmid_note
            # v3.4 池:PMID 元数据核验(标题+期刊一致性)——此前 PMID-only 引用
            # 仅查存在性,真 PMID+假标题/假期刊拼接可过 verified(评审缺口)
            if not offline and (
                str(ref.get("title") or "").strip() or str(ref.get("source") or "").strip()
            ):
                padj, pnote, pmatched = _ROOT.pmid_metadata_match(
                    m.group(1),
                    _ROOT.clean_title(str(ref.get("title") or "")),
                    str(ref.get("source") or ""),
                    ref.get("year"),
                    timeout,
                )
                out["checks"]["pmid_metadata"] = {"matched": pmatched, "adjust": padj}
                if pnote:
                    out["note"] = (out["note"] + "；" if out["note"] else "") + pnote
                if padj == "invalid":
                    out.update(verdict="invalid", needs_human_check=True)
                    return out
                if padj == "partial":
                    # v4.2.0 跨语言佐证升级：标题不可比（跨文字系统）partial 时，
                    # 卷期页锚定若唯一命中**同一 PMID**——注册库亲自确认了
                    # 「该组卷期页 ↔ 该 PMID」，声称引用恰好给出同组定位器，
                    # 标题差异纯属翻译——证据充分，解除终局 partial 封顶
                    if (
                        "跨语言标题无法机器比对" in pnote
                        and out["source"]
                        and ref.get("volume")
                        and ref.get("year")
                    ):
                        la, ln, lm_, lp, le = _ROOT.pubmed_locator_lookup(
                            out["source"],
                            ref.get("year"),
                            ref.get("volume"),
                            ref.get("issue"),
                            ref.get("pages"),
                            max(timeout, 15.0),
                            claimed_title=str(ref.get("title") or ""),
                        )
                        out["checks"]["pubmed_locator"] = {
                            "ran": True,
                            "matched": lm_,
                            "pmid": lp or None,
                            "network_error": le,
                        }
                        if ln:
                            out["note"] = (out["note"] + "；" if out["note"] else "") + ln
                        if lm_ and str(lp) == str(out["pmid"]):
                            out["checks"]["pmid_metadata"]["cross_lang_corroborated"] = True
                            out["note"] = (
                                out["note"] + "；" if out["note"] else ""
                            ) + "跨语言标题经卷期页锚定佐证（同一 PMID 唯一命中）——语言差异不作为编造依据"
                        else:
                            out.update(verdict="partial", needs_human_check=True)
                    else:
                        out.update(verdict="partial", needs_human_check=True)
        # v1.8 OpenAlex 书目级核查：无 DOI/PMID/arXiv 的引用多一路正面确认信号；
        # v1.10 S2 标题检索为并列第二路（两库收录面不同，互为备份；同样只确认不降级）
        if not out["doi"] and not out["pmid"] and not out["arxiv"]:
            oa_note = _ROOT.openalex_title_check(str(ref.get("title") or ""), timeout)
            out["checks"]["openalex"] = {"ran": True, "confirmed": "确认存在" in oa_note}
            if oa_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + oa_note
            s2t_matched, s2t_note = _ROOT.s2_title_confirm(
                _ROOT.clean_title(str(ref.get("title") or "")), timeout
            )
            out["checks"]["s2_title"] = {"matched": s2t_matched}
            if s2t_note:
                out["note"] = (out["note"] + "；" if out["note"] else "") + s2t_note

    # v3.0.0 L3 引文语境层：verified 的 DOI 引文追加学界评价（默认开,--no-contexts 关）
    if (
        not offline
        and _ROOT._OPTS.get("contexts", True)
        and out["doi"]
        and _ROOT.DOI_RE.match(out["doi"])
    ):
        ctx = _ROOT.s2_citation_contexts(out["doi"], timeout)
        if ctx.get("skipped") == "cn_mode":
            # v6.7.0 F67：--cn 短路诚实透出（S2 国内高频超时；语境是增强信号）；
            # 先判后赋——skip 分支不先写 ran:True（审计 P2：防条件化陷阱）
            out["checks"]["citation_contexts"] = {
                "ran": False,
                "skipped": "cn_mode",
                "note": "S2 语境在 --cn 模式下跳过（国内可达性差；显式 --s2-key 可放行）",
            }
        elif ctx:
            out["checks"]["citation_contexts"] = {"ran": True, "cited_by": ctx.get("cited_by", 0)}
            # v7.2.0 F82：逐条语句立场分类（scite 对标；advisory 绝不改判定）
            ctx["statement_classes"] = _ROOT.classify_contexts_batch(ctx.get("samples") or [])
            out["citation_contexts"] = ctx
            n = ctx["cited_by"]
            cov = ctx.get("coverage", 0)
            note_ctx = f"学界评价：被引 {'≥' if n >= 30 else ''}{n} 次" f"（语境覆盖率 {cov:.0%}）"
            if ctx["samples"]:
                note_ctx += "；后续文献如是以引用：《" + ctx["samples"][0]["citing_title"] + "》"
            out["note"] = (out["note"] + "；" if out["note"] else "") + note_ctx
        else:
            out["checks"]["citation_contexts"] = {"ran": True, "cited_by": 0}

    miss = _ROOT.missing_fields(ref)
    if out["tier"] in _ROOT.TRUSTED_TIERS and not miss:
        out["verdict"] = "verified"
    else:
        why = []
        if out["tier"] not in _ROOT.TRUSTED_TIERS:
            why.append(f"来源层级为 {out['tier']}（非权威层）")
        if miss:
            why.append(f"缺字段 {','.join(miss)}")
        # v4.8.0 落地页题名对照（EB/OL 靶型）：partial 因非权威层/缺字段而
        # URL 可达时，抽页面题名对照——一致=「这条 URL 讲的就是这篇」的存在性
        # 证据，注记补强不改判定（partial 仍转人工；误确认代价=多一次人工复核）
        if (
            out["url"]
            and not offline
            and not retracted
            and (out.get("checks", {}).get("url") or {}).get("reachable")
        ):
            lt_note, lt_confirmed = _ROOT.landing_title_check(out["url"], out["title"], timeout)
            out["checks"]["landing"] = {"ran": True, "confirmed": lt_confirmed}
            if lt_confirmed:
                why.append("落地页题名对照一致（存在性佐证）")
                out["needs_human_check"] = True
            elif lt_note:
                why.append(lt_note)
        out["verdict"] = "partial"
        out["note"] = (out["note"] + "；" if out["note"] else "") + "；".join(why)

    # v1.4：元数据核验判为 partial 时，verified 降级为 partial
    # v5.5.0 审计 P1-1：arXiv partial（含 0.50-0.82 近似与别名守卫道）一律挂
    # 转人工旗——verification-details 承诺「转人工」，旗必须真挂（v4.1.0 P3-1
    # 自立红线：注记说转人工的旗不得缺席），复核漏斗才不漏计
    if (doi_adj == "partial" or arxiv_adj == "partial") and out["verdict"] == "verified":
        out["verdict"] = "partial"
    if arxiv_adj == "partial" and out["verdict"] == "partial":
        out["needs_human_check"] = True

    # v3.4 外部独测合并:PMID 元数据 partial 与 DOI/arXiv 同闸——降级不得被终局覆盖
    if (
        (out.get("checks", {}).get("pmid_metadata", {}) or {}).get("adjust") == "partial"
        and not (out.get("checks", {}).get("pmid_metadata", {}) or {}).get(
            "cross_lang_corroborated"
        )
        and out["verdict"] == "verified"
    ):
        out["verdict"] = "partial"
    # v4.1.0：撤稿族与 EoC 同闸降级（EoC=编辑关注通告，证据效力存疑转人工；
    # 更正/勘误不降级——仅提示注记）
    _ret_chk = out.get("checks", {}).get("retraction") or {}
    if (retracted or _ret_chk.get("nature") == "expression_of_concern") and out[
        "verdict"
    ] == "verified":
        out["verdict"] = "partial"
        out["needs_human_check"] = True
    elif _ret_chk.get("nature") == "expression_of_concern":
        # EoC 落在其他 partial 路径（层级/缺字段）也要挂人工旗——复核计数口径
        # 与撤稿族一致，注记说「转人工」旗标必须真挂（审计 P3-1）
        out["needs_human_check"] = True
    # offline 模式只做结构核验（格式/字段/层级/去重），可达性未验证——
    # 诚实起见 verified 封顶为 partial（避免离线盖章"已验证"）
    if offline and out["verdict"] == "verified":
        out["verdict"] = "partial"
        out["note"] = (
            out["note"] + "；" if out["note"] else ""
        ) + "offline 模式最高判 partial（可达性未验证）"
    return out


# ---------------- 语义层工作底稿（v1.11，semantic_audit） ----------------
# 模型在研究流程中对每条引用做语义判定（该来源是否真的支撑所引论断），v1.11 起
# 支持把判定以结构化对象写进 research_refs.json 的 semantic 字段，机械层负责校验
# 结构、透传进 auditjson/报告，并对否定性判定封顶——落实 GESIS 立场论文
# （arXiv:2607.22693）「disclosing their own uncertainty」的行业呼吁：
# 检测系统的语义不确定性必须可披露、可审计，而不是藏在模型"感觉"里。
# support 取值：supported（支撑）/ partial（部分支撑）/ not_in_source（来源未
# 包含该论断）/ contradicted（来源与论断相矛盾）/ unclear（无法判定）。
def annotate_preprint_upgrades(results: list, timeout: float) -> int:
    """v3.11 预印本→正式版提示（注记级，只增线索不改判定）：arXiv 引用
    verified 且未带 DOI 时，经 Semantic Scholar 同记录 externalIds 查该
    预印本是否已登记正式发表（期刊版 DOI/venue）——投稿场景引用预印本
    常被审稿人挑，此提示帮作者在提交前完成版本升级。失败/限流一律静默
    （S2 共享池限速走 _s2_rate_wait，断路器生效）；引用已带 DOI 则跳过。"""
    n = 0
    for r in results:
        if r.get("verdict") != "verified":
            continue
        ax = str(r.get("arxiv") or "").strip()
        if not ax or (r.get("doi") or "").strip():
            continue
        try:
            url = (
                f"https://api.semanticscholar.org/graph/v1/paper/arXiv:{quote(ax)}"
                f"?fields=externalIds,venue,year"
            )
            if _ROOT._cb_open(url):
                continue
            _ROOT._s2_rate_wait()
            _hdrs = {"User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research"}
            if _ROOT._OPTS.get("s2_key"):
                _hdrs["x-api-key"] = _ROOT._OPTS["s2_key"]  # 与 _ROOT.s2_doi_confirm 同款头
            req = urllib.request.Request(url, headers=_hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                _ROOT._cb_record(url, False)
                d = json.loads(resp.read().decode("utf-8", "ignore"))
            ext = d.get("externalIds") or {}
            jdoi = str(ext.get("DOI") or "").strip()
            venue = str(d.get("venue") or "").strip()
            if jdoi:
                venue = venue[:60]  # 截断外部数据:防超长与下游子串扫描误触发
                r["note"] = ((r.get("note") + "；") if r.get("note") else "") + (
                    f"该预印本已登记正式发表（{venue or '期刊版'}"
                    f"{' ' + str(d.get('year')) if d.get('year') else ''}，"
                    f"DOI:{jdoi}）——建议引用正式版（preprint→published 升级提示）"
                )
                n += 1
        except urllib.error.HTTPError:
            # 审计修复:HTTP 层失败（404 未收录/429 限流）不触发熔断——否则连续
            # 2 条未收录 arXiv ID 会熔断 api.semanticscholar.org,殃及同主机的
            # s2_doi_confirm 第二源确认（断路器契约:仅传输层失败计数）
            _ROOT._cb_record(url, False)
        except Exception:
            _ROOT._cb_record(url, True)
    return n


def check_document(text: str, results: list, anchor_threshold: float = 0.34) -> dict:
    """文档级上下文核验:抽取→绑定→锚词匹配。语义层(句子是否真被支撑)仍归 agent。
    v4.4.0：正文提取截断到「参考文献」节之前——节内 [N] 是清单编号不是引用标记，
    不截断会把每条文献「自引」成已引用，孤儿审计与引用数全部失真（真网实战
    首跑实锤：69 处"引用"含 16 个清单标签、覆盖度假 100%）。"""
    _m = _ROOT._REF_SECTION_RE.search(text)
    if _m:
        text = text[: _m.start()]
    cits = _ROOT.extract_citations(text)
    out = []
    cited_all = set()  # 复合标记（[1-3]/[1,3]）的全部绑定条目——审计 P1：
    # 原实现每标记只记首绑，医学高频的 [2-5] 会让条目 2-4 被误报孤儿
    for c in cits:
        b = _ROOT.bind_citation(c, results)
        for r in b["bound"] or []:
            if r is not None and r.get("index") is not None:
                cited_all.add(r["index"])
        for r in (b["bound"] or [None])[:1]:
            ar = _ROOT.anchor_rate(c["sentence"], r) if r else 0.0
            entry = {
                "marker": c["marker"],
                "line": c.get("line"),
                "sentence": c["sentence"][:300],
                "ref_index": (r or {}).get("index"),
                "ref_verdict": (r or {}).get("verdict"),
                "anchor_rate": round(ar, 3),
                "anchor": "ok" if ar >= anchor_threshold else "low",
                "bound": bool(r),
            }
            if not r:
                entry["note"] = "未绑定:正文中引用了清单外的编号/条目"
                entry["anchor"] = "n/a"
            out.append(entry)
    unbound = [e for e in out if not e["bound"]]
    low = [e for e in out if e["bound"] and e["anchor"] == "low"]
    # v4.4.0 引用完整性审计：孤儿文献（清单里列了、正文从未引用）与覆盖率。
    # 实锤：毛细支气管炎报告 16 条中 5 条（31%）从未被正文引用——列了没引是学术
    # 写作规范问题（漏引或冗列），不是编造——advisory 级，绝不改判定。
    cited_idx = {e["ref_index"] for e in out if e.get("ref_index") is not None}
    cited_idx |= cited_all
    listed_idx = sorted({r.get("index") for r in results if r.get("index") is not None})
    uncited = sorted(i for i in listed_idx if i not in cited_idx)
    coverage = (
        round(len([i for i in listed_idx if i in cited_idx]) / len(listed_idx), 2)
        if listed_idx
        else 0.0
    )
    return {
        "citations": out,
        "n_citations": len(out),
        "n_unbound": len(unbound),
        "n_low_anchor": len(low),
        "anchor_threshold": anchor_threshold,
        "n_listed": len(listed_idx),
        "n_uncited": len(uncited),
        "uncited_refs": uncited,
        "coverage": coverage,
        "note": (
            "锚词率=引文句与被引标题的内容词重叠(阈值 %.2f);low≠错引,"
            "是语义层人工复核候选;未引用条目=写作规范建议(漏引或冗列),"
            "非真伪问题" % anchor_threshold
        ),
    }


# ═══ v3.9.0 结构化错误码(errorHandling):五态之上的机器可读细分 ═══


# ---------------- v9.3.0 F103 定位点/页级一致性（pinpoint 核验） ----------------
# 引用声称的卷/期/页 vs 注册库（Crossref CSL）登记值比对——「真 DOI 真论文但
# 卷期页写错/写旧」的注记级线索（绝不改判定）。页支持缩写尾页归一
# （e1474-502 ↔ e1474-1502）。

_F103_DASH_RE = re.compile(r"[\u2010-\u2015\u2212]")


def _f103_pages_same(a, b) -> bool:
    """页码归一比较：小写去空白、破折号统一、缩写尾页后缀匹配。

    缩写启发式边界：仅认「同起页 + 较短尾页为较长尾页后缀」（e1474-502 ↔
    e1474-1502、100-10 ↔ 100-110；GB/T 与 PubMed 省略重复前导位惯例）。
    副作用：100-5 会匹配 100-115（后缀巧合）——advisory 注记级可接受。"""
    def _norm(x):
        x = _F103_DASH_RE.sub("-", str(x or "").strip().lower())
        return re.sub(r"\s+", "", x)
    a, b = _norm(a), _norm(b)
    if not a or not b:
        return True  # 空侧不判不符
    if a == b:
        return True
    pa, pb = a.split("-"), b.split("-")
    if len(pa) == 2 and len(pb) == 2 and pa[0] == pb[0]:
        ea, eb = pa[1], pb[1]
        if ea == eb:
            return True
        if len(ea) < len(eb) and eb.endswith(ea):
            return True
        if len(eb) < len(ea) and ea.endswith(eb):
            return True
    return False


def build_locator_audit(ref: dict, out: dict) -> dict:
    """v9.3.0 F103 定位点一致性（纯函数零网络零判定改写）。

    声称面=ref[volume/issue/pages（别名 page/page_number/first_page）]；登记面=
    checks["doi_metadata"]["csl"]（缺失时兼容读取 pmid_metadata.csl——当前引擎
    PMID 路径不产出 csl，此回退供外部注入报告形态）。返回 {"checked": bool,
    "claimed": {...}, "registered": {...}, "divergences": [字段中文...]}。
    两侧缺一侧即跳过不误报。"""
    ref = ref if isinstance(ref, dict) else {}
    out = out if isinstance(out, dict) else {}
    checks = out.get("checks") if isinstance(out.get("checks"), dict) else {}
    csl = None
    for k in ("doi_metadata", "pmid_metadata"):
        ck = checks.get(k)
        c = ck.get("csl") if isinstance(ck, dict) else None
        if isinstance(c, dict) and c:
            csl = c
            break
    if not isinstance(csl, dict):
        return {"checked": False, "claimed": {}, "registered": {}, "divergences": []}
    claimed = {
        "volume": str(ref.get("volume") or "").strip(),
        "issue": str(ref.get("issue") or "").strip(),
        "pages": str(
            ref.get("pages") or ref.get("page") or ref.get("page_number")
            or ref.get("first_page") or ""
        ).strip(),
    }
    reg = {
        "volume": str(csl.get("volume") or "").strip(),
        "issue": str(csl.get("issue") or "").strip(),
        "pages": str(
            csl.get("page") or csl.get("pages") or csl.get("pagination") or ""
        ).strip(),
    }
    divs = []
    checked = False
    for fld, zh in (("volume", "卷"), ("issue", "期"), ("pages", "页")):
        a, b = claimed[fld], reg[fld]
        if not a or not b:
            continue
        checked = True
        ok = _f103_pages_same(a, b) if fld == "pages" else (a.lower() == b.lower())
        if not ok:
            divs.append(zh)
    return {"checked": checked, "claimed": claimed, "registered": reg,
            "divergences": divs}


# ---------------- v9.4.0 F104 格式合规审计（GB/T 7714-2025 结构） ----------------
# 逐条参考文献结构合规：文献类型标识（[J]/[M]/[D]/[C]/[EB/OL]…）+ 必备/建议
# 要素齐全度（作者/题名/来源/年/卷期页/DOI）→ 扣分制合规分。纯函数零网络零
# 判定改写（注记级）；事实层核验归 verify_one，本审计只看「著录结构」。

_F104_MARKER_RE = re.compile(r"\[([A-Z]{1,2}(?:/(?:OL|CD|DK|MT))?)\]")
_F104_VALID_BASE = {"M", "C", "G", "N", "J", "D", "R", "S", "P", "DB", "CP", "EB"}
_F104_CARRIERS = {"OL", "CD", "DK", "MT"}
_F104_DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
_F104_FIELD_ZH = {
    "authors": "作者", "title": "题名", "source": "刊名/来源", "year": "年",
    "volume": "卷", "issue": "期", "pages": "页码", "doi": "DOI", "url": "URL",
    "publisher": "出版者", "place": "出版地", "isbn": "ISBN", "school": "学位授予单位",
    "standard_no": "标准号", "patent_no": "专利号", "cited_date": "引用日期",
}
# 类型 → (必备字段, 建议字段)——必备缺一扣权重分（title 20/url 20/其余 15，
# year 10 特例见 _F104_W），建议缺一扣 5 分。类型码语义见 GB/T 7714-2025：
# J 期刊 / M 专著 / D 学位论文 / C 论文集析出 / EB 电子资源 / DB 数据集 /
# S 标准 / R 报告 / N 报纸 / P 专利 / G 汇编 / CP 计算机程序。
_F104_RULES = {
    "J": (["authors", "title", "source", "year"],
          ["volume", "issue", "pages", "doi"]),
    "M": (["authors", "title", "publisher", "year"],
          ["place", "isbn", "pages"]),
    "D": (["authors", "title", "school", "year"], ["place", "pages"]),
    "C": (["authors", "title", "source", "year"],
          ["pages", "publisher", "place"]),
    "EB": (["title", "year", "url"], ["authors", "cited_date", "doi"]),
    "DB": (["title", "year"], ["authors", "url", "doi", "publisher"]),
    "S": (["title", "standard_no", "year"], ["authors", "publisher"]),
    "R": (["title", "year"], ["authors", "publisher"]),
    "N": (["title", "source", "year"], ["authors", "pages"]),
    "P": (["title", "patent_no", "year"], ["authors"]),
    "G": (["title", "publisher", "year"], ["authors", "place"]),
    "CP": (["title", "year"], ["authors", "publisher", "url"]),
}
_F104_W = {"title": 20, "url": 20, "year": 10}  # 必备缺项扣分权重（其余必备 15）
_F104_KIND_MAP = {"journal": "J", "preprint": "EB", "book": "M", "dataset": "DB",
                  "guideline": "EB", "web": "EB", "unknown": "J"}
_F104_GRADE_ZH = {"compliant": "合规", "partial": "部分合规",
                  "non_compliant": "不合规"}


def _f104_norm_doi(v: str) -> str:
    d = str(v or "").strip().lower()
    d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", d)
    return d.strip()


def _f104_marker_parts(tok: str):
    """'EB/OL' → ('EB','OL', True/False)。"""
    parts = tok.split("/")
    base = parts[0] if parts else ""
    carrier = parts[1] if len(parts) == 2 else ""
    ok = (base in _F104_VALID_BASE
          and (not carrier or carrier in _F104_CARRIERS))
    return base, carrier, ok


def _f104_explicit_marker(v):
    """显式字段归一：去空白/方括号、大写；接受裸码 'D'/'EB/OL'/'j' 与 '[D]'。
    返回 (canonical, base, ok)；空返回 ('','',None)，非法 ok=False。"""
    raw = str(v or "").strip()
    if not raw:
        return "", "", None
    up = re.sub(r"\s+", "", raw).upper().strip("[]")
    base, carrier, ok = _f104_marker_parts(up)
    if ok:
        canon = "[%s]" % (base + ("/" + carrier if carrier else ""))
        return canon, base, True
    # 非法：尽量规范化展示（保留候选 token）
    if re.fullmatch(r"[A-Z]{1,2}(?:/[A-Z]{1,2})?", up):
        return "[%s]" % up, "", False
    return raw, "", False


def _f104_text_marker(text):
    """raw 文本候选：只认 GB/T 位置形态——后随著录边界（. / // / 空白+边界 /
    结束 / [）的合法码优先取**最后一个**（题名内 [C]/[US] 不抢占尾部真标识）；
    合法但无边界候选时取最后一个合法；无任何合法码时取最后一个候选记非法。"""
    cands = list(_F104_MARKER_RE.finditer(text))
    if not cands:
        return "", "", None
    valid, anyc = [], []
    for m in cands:
        tok = m.group(1)
        base, carrier, ok = _f104_marker_parts(tok)
        rec = ("[%s]" % tok, base, ok)
        anyc.append(rec)
        if ok:
            nxt = text[m.end():m.end() + 2]
            strong = (
                nxt == "" or nxt[0] in ".[/"
                or (nxt[0] == " " and (nxt[1:2] in (".", "/", "[") or nxt[1:2] == ""))
            )
            valid.append((strong, rec))
    if valid:
        strong = [rec for st, rec in valid if st]
        return (strong or [rec for _, rec in valid])[-1]
    return anyc[-1]


def build_format_audit(ref: dict, out: dict) -> dict:
    """v9.4.0 F104 格式合规审计（纯函数零网络零判定改写）。

    类型子号优先取 ref 显式标识（gbt_type/type_marker/format_type，接受裸码/
    小写/方括号）或 raw 文本内 GB/T 位置形态的类型码；未提供或非法则按
    field_audit 源类型推断（type_inferred=True，不扣分；非法标识 −10 分且
    不得判 compliant）。URL 要素可由有效 DOI 或 arXiv ID 充当获取路径。
    返回 {type, type_marker, type_marker_ok, type_inferred, missing_required,
    missing_recommended, deductions, score, grade, compliant}。
    分数=100−扣分（必备缺项按权重、建议缺项 −5、非法类型标识 −10），下限 0；
    compliant = 无必备缺失 且 score>=85 且 类型标识非非法。"""
    ref = ref if isinstance(ref, dict) else {}
    out = out if isinstance(out, dict) else {}
    marker, base, marker_ok = "", "", None
    for k in ("gbt_type", "type_marker", "format_type"):
        v = ref.get(k)
        if isinstance(v, str) and v.strip():
            marker, base, marker_ok = _f104_explicit_marker(v)
            break
    if marker_ok is None:
        raw_txt = ""
        for k in ("raw", "citation", "text"):
            v = ref.get(k)
            if isinstance(v, str) and v.strip():
                raw_txt = v
                break
        if raw_txt:
            marker, base, marker_ok = _f104_text_marker(raw_txt)
    if not base or marker_ok is False:
        try:
            kind = (_ROOT.build_field_audit(ref, out) or {}).get("kind", "unknown")
        except Exception:
            kind = "unknown"
        base = _F104_KIND_MAP.get(kind, "J")
    inferred = marker_ok is None or marker_ok is False

    def _s0(v):
        return "" if v is None else str(v).strip()

    def _txt(k):
        if k == "authors":
            a = ref.get("authors") or ref.get("author") or ""
            if isinstance(a, (list, tuple)):
                a = ", ".join(str(x) for x in a if x is not None and str(x).strip())
            return _s0(a)
        if k == "title":
            return _s0(ref.get("title"))
        if k == "source":
            return _s0(ref.get("source") or ref.get("journal") or
                       ref.get("container"))
        if k == "year":
            y = _s0(ref.get("year"))
            return y if re.fullmatch(r"\d{4}", y) else ""
        if k == "pages":
            for kk in ("pages", "page", "page_number", "first_page"):
                v = _s0(ref.get(kk))
                if v:
                    return v
            return ""
        if k == "doi":
            return _f104_norm_doi(ref.get("doi"))
        if k == "url":
            return _s0(ref.get("url"))
        if k == "school":
            for kk in ("school", "institution", "university"):
                v = _s0(ref.get(kk))
                if v:
                    return v
            return ""
        if k == "standard_no":
            return _s0(ref.get("standard_no") or ref.get("standard"))
        if k == "patent_no":
            return _s0(ref.get("patent_no") or ref.get("patent"))
        if k == "cited_date":
            for kk in ("cited_date", "access_date", "citation_date", "cited"):
                v = _s0(ref.get(kk))
                if v:
                    return v
            return ""
        if k == "place":
            return _s0(ref.get("place") or ref.get("location"))
        if k == "publisher":
            return _s0(ref.get("publisher"))
        if k == "isbn":
            return _s0(ref.get("isbn"))
        return _s0(ref.get(k))

    def _has(k):
        v = _txt(k)
        if k == "doi":
            return bool(_F104_DOI_RE.match(v))
        if k == "url":
            if re.match(r"^https?://\S+", v, re.I):
                return True
            # 审计可选：有效 DOI 或 arXiv ID 充当电子资源获取路径
            return bool(_F104_DOI_RE.match(_f104_norm_doi(ref.get("doi")))) or bool(
                _s0(ref.get("arxiv")))
        return bool(v)

    req, rec = _F104_RULES.get(base, _F104_RULES["J"])
    missing_req = [_F104_FIELD_ZH.get(k, k) for k in req if not _has(k)]
    missing_rec = [_F104_FIELD_ZH.get(k, k) for k in rec if not _has(k)]
    deductions = []
    for k in req:
        if not _has(k):
            deductions.append({"field": _F104_FIELD_ZH.get(k, k),
                               "points": _F104_W.get(k, 15), "level": "required"})
    for k in rec:
        if not _has(k):
            deductions.append({"field": _F104_FIELD_ZH.get(k, k),
                               "points": 5, "level": "recommended"})
    invalid_marker = bool(marker) and marker_ok is False
    if invalid_marker:
        deductions.append({"field": "类型标识%s" % marker, "points": 10,
                           "level": "marker"})
    score = max(0, 100 - sum(d["points"] for d in deductions))
    if score >= 85 and not missing_req and not invalid_marker:
        grade = "compliant"
    elif score >= 60:
        grade = "partial"
    else:
        grade = "non_compliant"
    return {"type": base, "type_marker": marker, "type_marker_ok": marker_ok,
            "type_inferred": inferred, "missing_required": missing_req,
            "missing_recommended": missing_rec, "deductions": deductions,
            "score": score, "grade": grade,
            "compliant": grade == "compliant"}


def build_format_summary(results: list) -> dict:
    """v9.4.0 F104 汇总（纯计算）：合规/部分/不合规计数+平均分+构建失败数。
    畸形 format_audit（非 dict/空/score 非数/grade 未知）按失败/不合规安全计。"""
    grades = {"compliant": 0, "partial": 0, "non_compliant": 0}
    total, n, fail = 0, 0, 0
    for r in results or []:
        fm = r.get("format_audit") if isinstance(r, dict) else None
        if not isinstance(fm, dict) or not fm:
            fail += 1
            continue
        n += 1
        g = fm.get("grade")
        if g not in grades:
            g = "non_compliant"
        grades[g] += 1
        try:
            total += int(float(fm.get("score") or 0))
        except (TypeError, ValueError):
            pass
    return {"n": n, **grades, "avg_score": round(total / n, 1) if n else 0.0,
            "n_failed": fail}


def render_format_md(results: list) -> str:
    """v9.4.0 F104 合规报告（markdown sidecar）：逐条类型/得分/等级/缺失减分要素。"""
    sm = build_format_summary(results)
    lines = [
        "# 格式合规审计（GB/T 7714-2025 结构，F104）",
        "",
        "- 条目 %d：合规 %d / 部分合规 %d / 不合规 %d；平均分 %s"
        % (sm["n"], sm["compliant"], sm["partial"], sm["non_compliant"],
           sm["avg_score"]),
        "- 说明：结构合规检查（文献类型标识+要素齐全度），非事实核验、绝不改判定；"
        "作者/日期/类型标识取自输入字段（markdown/bib 自动解析已保留 type_marker 与作者，"
        "缺字段即如实标注缺失）。",
        "",
        "| # | 题名 | 类型 | 得分 | 等级 | 缺失/扣分 |",
        "|---|---|---|---|---|---|",
    ]
    for r in results or []:
        rd = r if isinstance(r, dict) else {}
        fm = rd.get("format_audit")
        idx = rd.get("index", "")
        title = re.sub(r"\s+", " ", str(rd.get("title") or "")).replace("|", "\\|")
        if len(title) > 60:
            title = title[:57] + "..."
        if not isinstance(fm, dict) or not fm:
            lines.append("| %s | %s | - | - | - | 构建失败 |" % (idx, title))
            continue
        ded = ""
        raw_ded = fm.get("deductions")
        if isinstance(raw_ded, list):
            ded = "；".join(
                "%s −%s" % (d.get("field"), d.get("points"))
                for d in raw_ded if isinstance(d, dict))
        tshow = str(fm.get("type") or "?")
        if fm.get("type_marker"):
            tshow = "%s%s" % (fm.get("type_marker"),
                              "" if fm.get("type_marker_ok") else "（非法）")
        lines.append("| %s | %s | %s | %s | %s | %s |" % (
            idx, title, tshow, fm.get("score"), fm.get("grade"), ded or "-"))
    return "\n".join(lines) + "\n"


# ---------------- v9.5.0 F105 基线对比监测（--baseline） ----------------
# 以上一次 JSON 报告为基线做条目级 diff：新增/消失/判定变化/新现撤稿/注记变化
# → 变更报告 md+json。纯函数零网络零判定改写（只读当前 results 与基线文档）。

import unicodedata

_F105_CACHE_NOTE_RE = re.compile(r"[\s；;]*磁盘缓存命中（[^）]*）")


def _f105_norm_title(t) -> str:
    s = unicodedata.normalize("NFKC", str(t or "")).strip().lower()
    if s in ("(无标题)", "无标题"):
        return ""
    out = [ch if ch.isalnum() else " " for ch in s]
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _f105_norm_doi(doi) -> str:
    d = str(doi or "").strip().lower()
    d = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", d)
    d = d.strip("<>").strip()
    d = re.sub(r"[.,;]+$", "", d)
    while d.endswith(")") and d.count(")") > d.count("("):
        d = d[:-1]
    while d.startswith("(") and d.count("(") > d.count(")"):
        d = d[1:]
    return d


def _f105_key(r):
    """条目身份键：DOI（归一）→ PMID → arXiv → 标题归一 → URL 归一。
    占位题名「(无标题)」视为空；空条目不参与配对（计入 skipped）。"""
    if not isinstance(r, dict):
        return ""
    d = _f105_norm_doi(r.get("doi"))
    if d:
        return "doi:" + d
    pm = str(r.get("pmid") or "").strip()
    if pm:
        m = re.search(r"pubmed\.ncbi\.nlm\.nih\.gov/(\d+)", pm, re.I)
        if m:
            pm = m.group(1)
        else:
            pm = re.sub(r"(?i)^pmid\s*:?\s*", "", pm)
            pm = re.sub(r"\D", "", pm)
        if pm:
            return "pmid:" + pm
    ax = str(r.get("arxiv") or "").strip().lower()
    if ax:
        ax = re.sub(r"^(?:arxiv:\s*|https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/)", "", ax)
        ax = ax.rstrip("/")
        if ax.endswith(".pdf"):
            ax = ax[:-4]
        if ax:
            return "arxiv:" + ax
    tt = _f105_norm_title(r.get("title"))
    if tt:
        return "title:" + tt[:160]
    u = str(r.get("url") or "").strip().lower()
    if u:
        u = re.sub(r"^https?://", "", u).rstrip("/")
        if u:
            return "url:" + u[:200]
    return ""


def _f105_truthy(v) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.strip().lower() in ("true", "1", "yes")
    return False


def _f105_is_retracted(r) -> bool:
    if not isinstance(r, dict):
        return False
    checks = r.get("checks") if isinstance(r.get("checks"), dict) else {}
    ret = checks.get("retraction")
    if isinstance(ret, dict) and _f105_truthy(ret.get("retracted")):
        return True
    ox = checks.get("openalex_cross")
    if isinstance(ox, dict) and _f105_truthy(ox.get("is_retracted")):
        return True
    return _f105_truthy(r.get("retracted"))


def _f105_norm_note(note) -> str:
    """注记比较口径归一：剥离易变的缓存命中提示段（展示仍保留原文）。"""
    s = str(note or "").strip()
    s = _F105_CACHE_NOTE_RE.sub("", s)
    return s.strip("；; \t")


def _f105_verdict(r) -> str:
    v = r.get("verdict") if isinstance(r, dict) else None
    if isinstance(v, str):
        return v
    if v is None:
        return ""
    return str(v)


def _f105_dist(entries) -> dict:
    d = {}
    for r in entries:
        if not isinstance(r, dict):
            continue
        v = r.get("verdict")
        k = v if isinstance(v, str) and v else "?"
        d[k] = d.get(k, 0) + 1
    return d


def _f105_index(results):
    """返回 (groups: 身份键→条目列表, skipped: 畸形或空身份键条目数)。"""
    groups, skipped = {}, 0
    for r in results or []:
        if not isinstance(r, dict):
            skipped += 1
            continue
        k = _f105_key(r)
        if not k:
            skipped += 1
            continue
        groups.setdefault(k, []).append(r)
    return groups, skipped


def _f105_pair_group(prev_list, cur_list):
    """同身份键组内配对：唯一对直接配；多条先按归一题名匹配（顺序无关），
    余下按出现序配对；多出的一侧记 added/removed。返回 (pairs, un_p, un_c)。"""
    if len(prev_list) == 1 and len(cur_list) == 1:
        return [(prev_list[0], cur_list[0])], [], []
    p_used = [False] * len(prev_list)
    c_used = [False] * len(cur_list)
    pairs = []
    for i, p in enumerate(prev_list):
        pt = _f105_norm_title(p.get("title"))
        if not pt:
            continue
        for j, c in enumerate(cur_list):
            if c_used[j]:
                continue
            if _f105_norm_title(c.get("title")) == pt:
                pairs.append((p, c))
                p_used[i] = True
                c_used[j] = True
                break
    rem_p = [p for i, p in enumerate(prev_list) if not p_used[i]]
    rem_c = [c for j, c in enumerate(cur_list) if not c_used[j]]
    for p, c in zip(rem_p, rem_c):
        pairs.append((p, c))
    n = min(len(rem_p), len(rem_c))
    return pairs, rem_p[n:], rem_c[n:]


def _f105_validate_baseline(prev_doc):
    """基线形态预检：返回 (results_list, version_str)；非法抛 ValueError。"""
    if isinstance(prev_doc, dict):
        pr, pver = prev_doc.get("results"), prev_doc.get("version") or ""
    elif isinstance(prev_doc, list):
        pr, pver = prev_doc, ""
    else:
        raise ValueError("基线形态不支持（需报告对象含 results 或结果数组）")
    if not isinstance(pr, list):
        raise ValueError("基线缺 results 数组")
    return pr, str(pver)


def build_baseline_diff(current_results, prev_doc) -> dict:
    """v9.5.0 F105 基线对比（纯函数）：当前结果 vs 上次 JSON 报告。"""
    prev_results, pver = _f105_validate_baseline(prev_doc)
    cur_groups, skip_cur = _f105_index(current_results)
    prev_groups, skip_prev = _f105_index(prev_results)
    added, removed, verdict_changed = [], [], []
    retraction_new, notes_changed = [], []
    for base in sorted(set(cur_groups) | set(prev_groups)):
        pl = prev_groups.get(base, [])
        cl = cur_groups.get(base, [])
        pairs, un_p, un_c = _f105_pair_group(pl, cl)
        for p, c in pairs:
            title = str(c.get("title") or "") or str(p.get("title") or "")
            pv, cv = _f105_verdict(p), _f105_verdict(c)
            if cv != pv:
                verdict_changed.append({"key": base, "title": title,
                                        "from": pv, "to": cv})
            if _f105_is_retracted(c) and not _f105_is_retracted(p):
                retraction_new.append({"key": base, "title": title,
                                       "verdict": cv})
            pn, cn = str(p.get("note") or ""), str(c.get("note") or "")
            if _f105_norm_note(pn) != _f105_norm_note(cn):
                notes_changed.append({"key": base, "title": title,
                                      "prev_note": pn, "note": cn})
        for c in un_c:
            added.append({"key": base, "title": str(c.get("title") or ""),
                          "verdict": _f105_verdict(c)})
        for p in un_p:
            removed.append({"key": base, "title": str(p.get("title") or ""),
                            "verdict": _f105_verdict(p)})

    def _flat(groups):
        return [r for lst in groups.values() for r in lst]

    return {
        "baseline_version": pver,
        "n_baseline": sum(len(v) for v in prev_groups.values()),
        "n_current": sum(len(v) for v in cur_groups.values()),
        "counts": {"added": len(added), "removed": len(removed),
                   "verdict_changed": len(verdict_changed),
                   "retraction_new": len(retraction_new),
                   "notes_changed": len(notes_changed),
                   "skipped_baseline": skip_prev,
                   "skipped_current": skip_cur},
        "added": added, "removed": removed, "verdict_changed": verdict_changed,
        "retraction_new": retraction_new, "notes_changed": notes_changed,
        "dist_prev": _f105_dist(_flat(prev_groups)),
        "dist_cur": _f105_dist(_flat(cur_groups)),
    }


def render_baseline_md(diff: dict) -> str:
    """v9.5.0 F105 基线对比报告（markdown sidecar；畸形输入稳健不抛）。"""
    d = diff if isinstance(diff, dict) else {}
    c = d.get("counts") if isinstance(d.get("counts"), dict) else {}

    def _cnt(k):
        v = c.get(k, 0)
        return v if isinstance(v, int) and not isinstance(v, bool) else 0

    def _rows(x):
        return [r for r in x if isinstance(r, dict)] if isinstance(x, list) else []

    def _esc(s, n=60):
        s = str(s if s is not None else "").replace("\r", " ").replace("\n", " ")
        s = s.replace("\\", "\\\\").replace("|", "\\|")
        return (s[: n - 3] + "...") if len(s) > n else s

    def _dstr(x):
        try:
            return json.dumps(x if isinstance(x, dict) else {}, ensure_ascii=False,
                              sort_keys=True, default=str)
        except Exception:
            return "{}"

    nb, nc = d.get("n_baseline"), d.get("n_current")
    nb = nb if isinstance(nb, int) and not isinstance(nb, bool) else 0
    nc = nc if isinstance(nc, int) and not isinstance(nc, bool) else 0
    bver = d.get("baseline_version")
    bver = ("%s" % bver) if bver not in (None, "") else "-"
    lines = [
        "# 基线对比报告（F105）",
        "",
        "- 基线 %s 条（版本 %s）→ 当前 %s 条" % (nb, bver, nc),
        "- 新增 %s / 消失 %s / 判定变化 %s / 新现撤稿 %s / 注记变化 %s" % (
            _cnt("added"), _cnt("removed"), _cnt("verdict_changed"),
            _cnt("retraction_new"), _cnt("notes_changed")),
        "- 判定分布：基线 %s → 当前 %s" % (_dstr(d.get("dist_prev")),
                                            _dstr(d.get("dist_cur"))),
    ]
    sk_b, sk_c = _cnt("skipped_baseline"), _cnt("skipped_current")
    if sk_b or sk_c:
        lines.append("- 无身份键/畸形条目未参与配对：基线 %d / 当前 %d" % (sk_b, sk_c))
    lines.append("")

    def _table(title, rows, cols):
        rows = _rows(rows)
        lines.append("## %s（%d）" % (title, len(rows)))
        if not rows:
            lines.append("（无）")
            lines.append("")
            return
        lines.append("| " + " | ".join(k for k, _ in cols) + " |")
        lines.append("|" + "---|" * len(cols))
        for row in rows:
            lines.append("| " + " | ".join(
                _esc(fn(row), 80 if k in ("note", "prev_note") else 60)
                for k, fn in cols) + " |")
        lines.append("")

    _table("新增条目", d.get("added"), [
        ("title", lambda r: r.get("title", "")),
        ("verdict", lambda r: r.get("verdict", "")),
        ("key", lambda r: r.get("key", "")),
    ])
    _table("消失条目", d.get("removed"), [
        ("title", lambda r: r.get("title", "")),
        ("verdict", lambda r: r.get("verdict", "")),
        ("key", lambda r: r.get("key", "")),
    ])
    _table("判定变化", d.get("verdict_changed"), [
        ("title", lambda r: r.get("title", "")),
        ("from", lambda r: r.get("from", "")),
        ("to", lambda r: r.get("to", "")),
        ("key", lambda r: r.get("key", "")),
    ])
    _table("新现撤稿", d.get("retraction_new"), [
        ("title", lambda r: r.get("title", "")),
        ("verdict", lambda r: r.get("verdict", "")),
        ("key", lambda r: r.get("key", "")),
    ])
    _table("注记变化", d.get("notes_changed"), [
        ("title", lambda r: r.get("title", "")),
        ("prev_note", lambda r: r.get("prev_note", "") or "-"),
        ("note", lambda r: r.get("note", "") or "-"),
    ])
    return "\n".join(lines).rstrip("\n") + "\n"


# ---------------- v9.6.0 F106 扩展标识符（ISBN-10/13 / DataCite DOI） ----------------
# ISBN：校验位校验 + ISBN-10↔13 归一（纯函数，零网络）；图书/章节仅有 ISBN 时不再
# 被「缺标识符」误判 invalid（offline 封顶 partial；online 走 OpenLibrary 书目通道，
# 封顶 partial 转人工）。DataCite：常见数据集/软件 DOI 前缀识别 + api.datacite.org
# 核验通路（登记题名/年份/类型/状态/版本）——注记级，绝不改判定。

_F106_DATACITE_PREFIXES = ("10.5281/", "10.5061/", "10.6084/", "10.17632/",
                           "10.7910/", "10.17605/", "10.5064/")
_F106_MAX_BYTES = 2 * 1024 * 1024


def _f106_title_sim(claimed, registered):
    """标题相似度（NFKC+小写+跨文字系统族守卫）。

    返回 (sim, comparable)：可比 → (0..1, True)；任一侧空或跨文字系统族
    （均为已知族且不同族）→ (None, False/True)。跨族不做数值判定（对齐
    doi_metadata_match 跨语言语义：不误报「题名不符」）。"""
    a = unicodedata.normalize("NFKC", str(claimed or "")).strip().lower()
    b = unicodedata.normalize("NFKC", str(registered or "")).strip().lower()
    if not a or not b:
        return None, True
    fa = fb = "none"
    try:
        fa, fb = _ROOT._script_family(a), _ROOT._script_family(b)
    except Exception:
        pass
    if fa not in ("none", "") and fb not in ("none", "") and fa != fb:
        return None, False
    return difflib.SequenceMatcher(None, a, b).ratio(), True


def isbn_normalize(raw) -> str:
    """ISBN 归一（v9.5.0 审计必修6 收紧）：仅接受 str/int → NFKC → 剥
    ISBN[- ]?[10|13]?[:：] 前缀 → 余下只允许数字/连字符/空格/X；含任何其他
    字符（注解括号/字母/额外数字）返回 ""（绝不从杂串里拼数字）。"""
    if isinstance(raw, bool) or not isinstance(raw, (str, int)):
        return ""
    s = unicodedata.normalize("NFKC", str(raw)).strip().upper()
    s = re.sub(r"^ISBN[\s\-:：]*(?:1[03])?[\s\-:：]*", "", s).strip()
    if not s or not re.fullmatch(r"[0-9X][0-9X\-\s]*", s):
        return ""
    return re.sub(r"[^0-9X]", "", s)


def isbn_check(raw) -> dict:
    """v9.6.0 F106 ISBN-10/13 校验位校验（纯函数零网络）。

    返回 {"raw","normalized","kind":"isbn10"|"isbn13"|"","valid":bool,
    "isbn10","isbn13"}；校验通过时同时给出 10↔13 归一形态（979 前缀仅有 13）。"""
    norm = isbn_normalize(raw)
    out = {"raw": str(raw or ""), "normalized": norm, "kind": "", "valid": False,
           "isbn10": "", "isbn13": ""}
    if len(norm) == 10:
        out["kind"] = "isbn10"
        if not re.fullmatch(r"\d{9}[\dX]", norm):
            return out
        total = sum((10 - i) * (10 if ch == "X" else int(ch))
                    for i, ch in enumerate(norm))
        if total % 11 == 0:
            out["valid"] = True
            out["isbn10"] = norm
            body = "978" + norm[:9]
            s13 = sum((1 if i % 2 == 0 else 3) * int(ch)
                      for i, ch in enumerate(body))
            out["isbn13"] = body + str((10 - s13 % 10) % 10)
        return out
    if len(norm) == 13:
        out["kind"] = "isbn13"
        if not re.fullmatch(r"\d{13}", norm) or not norm.startswith(("978", "979")):
            return out
        s13 = sum((1 if i % 2 == 0 else 3) * int(ch)
                  for i, ch in enumerate(norm))
        if s13 % 10 == 0:
            out["valid"] = True
            out["isbn13"] = norm
            if norm.startswith("978"):
                body = norm[3:12]
                s10 = sum((10 - i) * int(ch) for i, ch in enumerate(body))
                r = (11 - (s10 % 11)) % 11
                out["isbn10"] = body + ("X" if r == 10 else str(r))
        return out
    return out


def is_datacite_doi(doi) -> bool:
    """常见 DataCite 注册的 DOI 前缀识别（数据集/软件：Zenodo/Dryad/Figshare/
    Mendeley Data/Harvard Dataverse/OSF；非穷举——其余 DataCite DOI 仍走 doi.org
    CSL 通路，不依赖本函数）。"""
    d = _f104_norm_doi(doi)
    return bool(d) and any(d.startswith(p) for p in _F106_DATACITE_PREFIXES)


def _f106_get_json(url, timeout, out):
    """共享 HTTP-JSON 取回（v9.6.0 审计必修5：断路器在解析 JSON 之前按
    「有 HTTP 响应」记账；畸形 JSON 不算传输失败；响应体设 2MB 上限）。
    成功返回 doc；失败返回 None 且 out["error"]/not_found 已填。"""
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "User-Agent": f"cite-holmes/{_ROOT.VERSION}; +verified-deep-research "
                      "(https://skillhub.cn/skills/cite-holmes)",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(_F106_MAX_BYTES)
        _ROOT._cb_record(url, False)
    except urllib.error.HTTPError as e:
        _ROOT._cb_record(url, False)
        if e.code == 404:
            out["not_found"] = True
        else:
            out["error"] = f"HTTP {e.code}"
        return None
    except Exception as e:
        _ROOT._cb_record(url, True)
        out["error"] = type(e).__name__
        return None
    try:
        return json.loads(raw.decode("utf-8", "ignore"))
    except Exception:
        out["error"] = "malformed json"
        return None


def datacite_doi_lookup(doi, timeout: float = 10.0) -> dict:
    """v9.6.0 F106 DataCite API 核验通路（api.datacite.org/dois/{doi}）。
    返回 {"ok","not_found","error","title","year","authors","publisher",
    "resource_type","state","url","version"}。形状守卫齐全，绝不抛异常；
    主机断路器生效（api.datacite.org 独立主机）。"""
    out = {"ok": False, "not_found": False, "error": "", "title": "",
           "year": None, "authors": [], "publisher": "", "resource_type": "",
           "state": "", "url": "", "version": ""}
    d = _f104_norm_doi(doi)
    if not d:
        out["error"] = "empty doi"
        return out
    url = "https://api.datacite.org/dois/" + quote(d, safe="/")
    try:
        if _ROOT._cb_open(url):
            out["error"] = "circuit_open"
            return out
    except Exception:
        pass
    doc = _f106_get_json(url, timeout, out)
    if doc is None:
        return out
    data = doc.get("data") if isinstance(doc, dict) else None
    attrs = data.get("attributes") if isinstance(data, dict) else None
    if not isinstance(attrs, dict):
        out["error"] = "malformed response"
        return out
    titles = attrs.get("titles")
    if isinstance(titles, list):
        for t in titles:
            if isinstance(t, dict) and str(t.get("title") or "").strip():
                out["title"] = str(t["title"]).strip()
                break
    try:
        y = int(str(attrs.get("publicationYear") or "")[:4])
        out["year"] = y if 1500 <= y <= 2100 else None
    except (TypeError, ValueError):
        out["year"] = None
    creators = attrs.get("creators")
    if isinstance(creators, list):
        names = []
        for c in creators:
            if isinstance(c, dict):
                nm = str(c.get("name") or "").strip()
                if not nm:
                    nm = (str(c.get("familyName") or "") + " "
                          + str(c.get("givenName") or "")).strip()
                if nm:
                    names.append(nm)
        out["authors"] = names
    pub = attrs.get("publisher")
    if isinstance(pub, str):
        out["publisher"] = pub.strip()
    elif isinstance(pub, dict):
        out["publisher"] = str(pub.get("name") or "").strip()
    types = attrs.get("types")
    if isinstance(types, dict):
        out["resource_type"] = str(types.get("resourceTypeGeneral") or
                                   types.get("resourceType") or "").strip()
    for k in ("state", "url", "version"):
        v = attrs.get(k)
        if isinstance(v, str):
            out[k] = v.strip()
        elif k == "version" and isinstance(v, (int, float)):
            out[k] = str(v)
    out["ok"] = True
    return out


def isbn_metadata_lookup(isbn, timeout: float = 10.0) -> dict:
    """v9.6.0 F106 OpenLibrary 书目通道（openlibrary.org/api/books）。
    返回 {"ok","not_found","error","title","year","authors","publishers"}；
    形状守卫齐全，绝不抛异常；主机断路器生效。"""
    out = {"ok": False, "not_found": False, "error": "", "title": "",
           "year": None, "authors": [], "publishers": []}
    info = isbn_check(isbn)
    key = info.get("isbn13") or info.get("isbn10") or info.get("normalized")
    if not info.get("valid") or not key:
        out["error"] = "invalid isbn"
        return out
    url = ("https://openlibrary.org/api/books?bibkeys=ISBN:%s"
           "&format=json&jscmd=data" % key)
    try:
        if _ROOT._cb_open(url):
            out["error"] = "circuit_open"
            return out
    except Exception:
        pass
    doc = _f106_get_json(url, timeout, out)
    if doc is None:
        return out
    rec = None
    if isinstance(doc, dict) and doc:
        rec = doc.get("ISBN:%s" % key)
        if rec is None:
            for v in doc.values():
                if isinstance(v, dict):
                    rec = v
                    break
    if not isinstance(rec, dict):
        out["not_found"] = True
        return out
    out["title"] = str(rec.get("title") or "").strip()
    ym = re.search(r"(?:19|20)\d{2}", str(rec.get("publish_date") or ""))
    out["year"] = int(ym.group(0)) if ym else None

    def _names(lst):
        names = []
        if isinstance(lst, list):
            for x in lst:
                nm = x.get("name") if isinstance(x, dict) else x
                nm = str(nm or "").strip()
                if nm:
                    names.append(nm)
        return names

    out["authors"] = _names(rec.get("authors"))
    out["publishers"] = _names(rec.get("publishers"))
    out["ok"] = bool(out["title"])
    if not out["ok"]:
        out["not_found"] = True
    return out


def datacite_enrich(out: dict, ref: dict, timeout: float) -> None:
    """v9.6.0 F106 DataCite 核验（注记级，绝不改判定）：识别常见 DataCite DOI
    并查 api.datacite.org，登记题名不符（同文字族可比时）追加注记并转人工；
    跨文字系统族不做数值判定（注记+转人工）；非 findable 状态注记。"""
    if not isinstance(out, dict):
        return
    ref = ref if isinstance(ref, dict) else {}
    doi = str(out.get("doi") or "").strip()
    if not doi or not is_datacite_doi(doi):
        return
    if not isinstance(out.get("checks"), dict):
        out["checks"] = {}
    try:
        dc = _ROOT.datacite_doi_lookup(doi, timeout)
    except Exception as e:
        dc = {"ok": False, "error": type(e).__name__}
    if not isinstance(dc, dict):
        dc = {"ok": False, "error": "bad shape"}
    out["checks"]["datacite"] = dc
    if not dc.get("ok"):
        return
    claimed = str(ref.get("title") or "")
    reg = str(dc.get("title") or "")
    sim, comparable = _f106_title_sim(claimed, reg)
    if not comparable:
        dc["title_sim"] = None
        dc["cross_lingual"] = True
        out["note"] = (out.get("note") + "；" if out.get("note") else "") + (
            "DataCite 登记题名与声称题名跨文字系统，无法机器比对——建议人工复核（注记级）")
        out["needs_human_check"] = True
    elif sim is not None:
        dc["title_sim"] = round(sim, 3)
        if sim < 0.6:
            out["note"] = (out.get("note") + "；" if out.get("note") else "") + (
                "DataCite 登记题名与声称不符（登记：%s）——注记级，建议复核"
                % str(reg)[:48])
            out["needs_human_check"] = True
    st = str(dc.get("state") or "")
    if st and st != "findable":
        out["note"] = (out.get("note") + "；" if out.get("note") else "") + (
            "DataCite 登记状态 %s（非 findable）" % st)


def isbn_book_enrich(out: dict, ref: dict, timeout: float) -> bool:
    """v9.6.0 F106 图书通道（online）：OpenLibrary 书目比对。返回 True 表示
    已给出结论（out.verdict=partial 转人工；题名不符/跨文字族同为结论性
    partial，不再回退标题检索通道以免冲突被覆写升级）；False 表示 OpenLibrary
    未命中/失败且声称题名非空 → 继续既有标题检索通道。"""
    if not isinstance(out, dict) or not isinstance(ref, dict):
        return False
    if not isinstance(out.get("checks"), dict):
        out["checks"] = {}
    info = isbn_check(ref.get("isbn"))
    out["checks"]["isbn"] = info
    if not info.get("valid"):
        return False
    try:
        ol = _ROOT.isbn_metadata_lookup(ref.get("isbn"), timeout)
    except Exception as e:
        ol = {"ok": False, "error": type(e).__name__}
    if not isinstance(ol, dict):
        ol = {"ok": False, "error": "bad shape"}
    out["checks"]["isbn_lookup"] = ol

    def _partial(msg):
        out["verdict"] = "partial"
        out["needs_human_check"] = True
        out["note"] = (out.get("note") + "；" if out.get("note") else "") + msg
        return True

    if not (ol.get("ok") and ol.get("title")):
        return False
    claimed = str(ref.get("title") or "")
    reg = str(ol.get("title") or "")
    if not claimed.strip():
        # 审计必修1：ISBN 有效且书目命中但声称未给题名——结论性 partial，绝不 invalid
        return _partial("ISBN 元数据（OpenLibrary 书目）命中：%s；声称未提供题名，"
                        "无法比对——图书通道封顶 partial 转人工" % reg[:48])
    sim, comparable = _f106_title_sim(claimed, reg)
    if not comparable:
        ol["title_sim"] = None
        ol["cross_lingual"] = True
        return _partial("ISBN 书目题名与声称跨文字系统，无法机器比对——"
                        "图书通道封顶 partial 转人工复核")
    ol["title_sim"] = round(sim, 3) if sim is not None else None
    if sim is not None and sim >= 0.6:
        return _partial("ISBN 元数据（OpenLibrary 书目）题名匹配一致——"
                        "图书通道封顶 partial 转人工")
    # 审计必修2：题名不符=结论性冲突 → 终止（不得回退标题检索升级为 verified）
    return _partial("ISBN 书目题名不一致（OpenLibrary：%s）——建议核对"
                    "（图书通道封顶 partial 转人工）" % reg[:48])


# ---------------- v9.7.0 F107 预印本跨源扩展（medRxiv/bioRxiv/SSRN） ----------------
# 识别 10.1101/（medRxiv/bioRxiv）与 10.2139/（SSRN）预印本 DOI 及站点 URL；
# ①预印本记录：Crossref relation（is-preprint-of）→ 已发表 DOI；未命中且属
#   medRxiv/bioRxiv 时回退 Europe PMC（PPR 收录 + commentCorrection 的
#   Published/Preprint of 指向正式版 DOI/PMID）→ 升级提示；
# ②同批正式版记录：按已发表 DOI/PMID 与①配对，Crossref relation has-preprint
#   命中时作为补充证据记录。一律注记级绝不改判定；失败静默。

_F107_HOST_MAP = (("medrxiv.org", "medrxiv"), ("biorxiv.org", "biorxiv"),
                  ("ssrn.com", "ssrn"))


def preprint_source_of(r) -> str:
    """预印本源识别（纯函数）：10.1101→medrxiv/biorxiv（按 URL host/source
    细分，判别不出归 medrxiv/biorxiv）；10.2139→ssrn；站点 URL 兜底（仅
    url/source 判据，不扫 note/title 防否定表述误判）。"""
    if not isinstance(r, dict):
        return ""
    doi = _f104_norm_doi(r.get("doi"))
    if doi.startswith("10.1101/"):
        host = ""
        try:
            host = (urlparse(str(r.get("url") or "").strip()).hostname or "").lower()
        except Exception:
            host = ""
        hay = host + " " + str(r.get("source") or "").lower()
        toks = re.findall(r"[a-z]+", hay)
        if "medrxiv" in toks or host == "medrxiv.org" or host.endswith(".medrxiv.org"):
            return "medrxiv"
        if "biorxiv" in toks or host == "biorxiv.org" or host.endswith(".biorxiv.org"):
            return "biorxiv"
        return "medrxiv/biorxiv"
    if doi.startswith("10.2139/"):
        return "ssrn"
    url = str(r.get("url") or "").strip()
    if url:
        try:
            host = (urlparse(url).hostname or "").lower().rstrip(".")
        except Exception:
            host = ""
        for h, name in _F107_HOST_MAP:
            if host == h or host.endswith("." + h):
                return name
    return ""


def _f107_parse_relations(message) -> dict:
    """Crossref works.message.relation → {"is_preprint_of":[{doi,type}],
    "has_preprint":[{doi,type}]}（形状守卫齐全；list 或单 dict 均接受；
    仅收 10. 前缀 DOI）。"""
    out = {"is_preprint_of": [], "has_preprint": []}
    rel = message.get("relation") if isinstance(message, dict) else None
    if not isinstance(rel, dict):
        return out
    for k_src, k_dst in (("is-preprint-of", "is_preprint_of"),
                         ("has-preprint", "has_preprint")):
        items = rel.get(k_src)
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            continue
        for it in items:
            if not isinstance(it, dict):
                continue
            doi = str(it.get("id") or "").strip()
            if doi.startswith("10."):
                out[k_dst].append({"doi": doi,
                                   "type": str(it.get("type") or "").strip()})
    return out


def crossref_relation_lookup(doi: str, timeout: float) -> dict:
    """v9.7.0 F107 Crossref relation 查询（api.crossref.org/works/{doi}）。
    返回 {"ok","not_found","error","is_preprint_of":[...],"has_preprint":[...]}；
    形状守卫齐全，绝不抛异常；主机断路器生效（复用 _f106_get_json：
    解析前按 HTTP 响应记账/2MB 上限/畸形 JSON 不记传输失败）。"""
    out = {"ok": False, "not_found": False, "error": "",
           "is_preprint_of": [], "has_preprint": []}
    d = _f104_norm_doi(doi)
    if not d:
        out["error"] = "empty doi"
        return out
    mailto = _ROOT._OPTS.get("mailto") or ""
    url = "https://api.crossref.org/works/" + quote(d, safe="()/")
    if mailto:
        url += "?mailto=" + quote(mailto, safe="@")
    try:
        if _ROOT._cb_open(url):
            out["error"] = "circuit_open"
            return out
    except Exception:
        pass
    doc = _f106_get_json(url, timeout, out)
    if doc is None:
        return out
    msg = doc.get("message") if isinstance(doc, dict) else None
    if not isinstance(msg, dict):
        out["error"] = "malformed response"
        return out
    out.update(_f107_parse_relations(msg))
    out["ok"] = True
    return out


def europepmc_preprint_lookup(doi: str, timeout: float) -> dict:
    """v9.7.0 F107 Europe PMC 预印本收录查询（search?query=DOI:"..."）。
    返回 {"ok","not_found","found","source","preprint_id","published_doi",
    "published_pmid","published_reference","pmid","title","error"}；形状守卫
    齐全，绝不抛异常；主机断路器生效（复用 _f106_get_json）。
    仅接受 DOI 与查询一致的 PPR 记录；正式版指向只取 PPR 的 commentCorrection
    （Published/Preprint of）条目（source=MED, id=PMID）。"""
    out = {"ok": False, "not_found": False, "found": False, "source": "",
           "preprint_id": "", "published_doi": "", "published_pmid": "",
           "published_reference": "", "pmid": "", "title": "", "error": ""}
    d = _f104_norm_doi(doi)
    if not d:
        out["error"] = "empty doi"
        return out
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
           + quote('DOI:"%s"' % d, safe="") + "&format=json&resultType=core&pageSize=5")
    try:
        if _ROOT._cb_open(url):
            out["error"] = "circuit_open"
            return out
    except Exception:
        pass
    doc = _f106_get_json(url, timeout, out)
    if doc is None:
        return out
    res = None
    if isinstance(doc, dict):
        rl = doc.get("resultList")
        if isinstance(rl, dict):
            res = rl.get("result")
    if isinstance(res, dict):
        res = [res]
    if not isinstance(res, list):
        out["error"] = "malformed response"
        return out
    out["ok"] = True
    for item in res:
        if not isinstance(item, dict):
            continue
        src = str(item.get("source") or "")
        it_doi = _f104_norm_doi(item.get("doi"))
        if src != "PPR" or it_doi != d:
            continue
        out["found"] = True
        if not out["source"]:
            out["source"] = src
        if item.get("id") and not out["preprint_id"]:
            out["preprint_id"] = str(item.get("id"))
        if item.get("pmid") and not out["pmid"]:
            out["pmid"] = str(item.get("pmid"))
        if item.get("title") and not out["title"]:
            out["title"] = str(item.get("title"))
        cc = item.get("commentCorrectionList")
        if isinstance(cc, dict):
            lst = cc.get("commentCorrection")
            if isinstance(lst, list):
                for c in lst:
                    if not isinstance(c, dict):
                        continue
                    typ = str(c.get("type") or "").lower()
                    if "preprint" not in typ and "published" not in typ:
                        continue
                    for kk in ("id", "doi"):
                        tgt = str(c.get(kk) or "").strip()
                        if tgt.startswith("10.") and not out["published_doi"]:
                            out["published_doi"] = tgt
                        if tgt.isdigit() and not out["published_pmid"]:
                            out["published_pmid"] = tgt
                    if c.get("pmid") and not out["published_pmid"]:
                        out["published_pmid"] = str(c.get("pmid"))
                    ref = str(c.get("reference") or "").strip()
                    if ref and not out["published_reference"]:
                        out["published_reference"] = ref[:160]
    return out


def _f107_note(r: dict, text: str) -> None:
    note = r.get("note")
    note = note if isinstance(note, str) else ""
    r["note"] = (note + "；" if note else "") + text


def _f107_checks(r: dict) -> dict:
    c = r.get("checks")
    if not isinstance(c, dict):
        c = {}
        r["checks"] = c
    return c


def annotate_preprint_cross(results: list, timeout: float) -> int:
    """v9.7.0 F107 预印本跨源升级/配对提示（注记级绝不改判定）。

    ①预印本记录（10.1101//10.2139/ 归一后判定或站点 URL）：Crossref relation
      is-preprint-of → 已发表 DOI → preprint→published 升级提示；
      medRx/v/bioRxiv 未命中时回退 Europe PMC（PPR 收录 + commentCorrection
      的 Published/Preprint of → 正式版 DOI/PMID）→ 升级提示；Europe PMC
      收录本身记入 checks.preprint_cross。
    ②同批正式版记录：DOI 或 PMID 命中①的已发表标识（且非自指、未被①写过
      checks）→ 配对注记；Crossref relation has-preprint 命中时作为补充证据
      记入 has_preprint（不命中不影响配对）。失败静默；返回追加注记条数。"""
    n = 0
    if not results:
        return 0
    found_pub, found_pub_pmid = {}, {}
    for r in results:
        if not isinstance(r, dict):
            continue
        src = preprint_source_of(r)
        if not src:
            continue
        doi = _f104_norm_doi(r.get("doi"))
        rec = {"source": src}
        if doi and (doi.startswith("10.1101/") or doi.startswith("10.2139/")):
            try:
                rel = _ROOT.crossref_relation_lookup(doi, timeout)
            except Exception:
                rel = {}
            if not isinstance(rel, dict):
                rel = {}
            rec["crossref_relation"] = {
                "ok": bool(rel.get("ok")),
                "is_preprint_of": rel.get("is_preprint_of") or [],
            }
            ip = rel.get("is_preprint_of") or []
            pub = ""
            if ip and isinstance(ip[0], dict):
                pub = _f104_norm_doi(ip[0].get("doi"))
            if pub and pub != doi:
                rec["published_doi"] = pub
                rec["via"] = "crossref_relation"
                _f107_note(r, "该预印本已登记正式发表（Crossref is-preprint-of："
                              "DOI %s）——建议引用正式版（preprint→published 升级提示）"
                           % pub[:80])
                found_pub.setdefault(pub, []).append({"preprint_doi": doi,
                                                      "source": src})
                _f107_checks(r)["preprint_cross"] = rec
                n += 1
                continue
            if src in ("medrxiv", "biorxiv", "medrxiv/biorxiv"):
                try:
                    ep = _ROOT.europepmc_preprint_lookup(doi, timeout)
                except Exception:
                    ep = {}
                if not isinstance(ep, dict):
                    ep = {}
                rec["europepmc"] = {
                    "ok": bool(ep.get("ok")), "found": bool(ep.get("found")),
                    "source": ep.get("source", ""),
                    "preprint_id": ep.get("preprint_id", ""),
                    "published_doi": ep.get("published_doi", ""),
                    "published_pmid": ep.get("published_pmid", ""),
                    "published_reference": ep.get("published_reference", ""),
                    "pmid": ep.get("pmid", ""),
                }
                edoi = _f104_norm_doi(ep.get("published_doi"))
                epid = str(ep.get("published_pmid") or "").strip()
                if edoi == doi:
                    edoi = ""
                if ep.get("ok") and ep.get("found") and (edoi or epid):
                    target = ("DOI %s" % edoi) if edoi else ("PMID %s" % epid)
                    rec["published_doi"] = edoi
                    rec["published_pmid"] = epid
                    rec["via"] = "europepmc"
                    _f107_note(r, "该预印本已登记正式发表（Europe PMC：%s）"
                                  "——建议引用正式版（preprint→published 升级提示）"
                               % target)
                    if edoi:
                        found_pub.setdefault(edoi, []).append(
                            {"preprint_doi": doi, "source": src})
                    if epid:
                        found_pub_pmid.setdefault(epid, []).append(
                            {"preprint_doi": doi, "source": src})
                    n += 1
        _f107_checks(r)["preprint_cross"] = rec
    if found_pub or found_pub_pmid:
        for r in results:
            if not isinstance(r, dict):
                continue
            d = _f104_norm_doi(r.get("doi"))
            rp = str(r.get("pmid") or "").strip()
            lst = found_pub.get(d) if d else None
            if not lst and rp:
                lst = found_pub_pmid.get(rp)
            if not lst:
                continue
            info = lst[0]
            if d and d == _f104_norm_doi(info["preprint_doi"]):
                continue  # 自指守卫
            chk = _f107_checks(r)
            if "preprint_cross" in chk:
                continue  # ①已写过该记录（如预印本自身也带 published 关系）
            rec2 = {"source": "published",
                    "paired_preprint_doi": info["preprint_doi"],
                    "via": info["source"]}
            if len(lst) > 1:
                rec2["paired_preprint_dois"] = [x["preprint_doi"] for x in lst]
            if d:
                try:
                    rel2 = _ROOT.crossref_relation_lookup(r.get("doi"), timeout)
                except Exception:
                    rel2 = {}
                if isinstance(rel2, dict) and rel2.get("ok"):
                    hp = rel2.get("has_preprint") or []
                    hd = [str(h.get("doi")) for h in hp
                          if isinstance(h, dict) and h.get("doi")]
                    if hd:
                        rec2["has_preprint"] = hd
                        rec2["via"] = "crossref_has-preprint"
            chk["preprint_cross"] = rec2
            _f107_note(r, "该正式版存在预印本前身（DOI %s）——引用正式版正确"
                          "（预印本配对提示）" % info["preprint_doi"][:80])
            n += 1
    return n
