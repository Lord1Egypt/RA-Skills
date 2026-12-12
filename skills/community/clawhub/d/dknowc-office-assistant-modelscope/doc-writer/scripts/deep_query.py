#!/usr/bin/env python3
"""深知可信搜索深度搜索调用脚本。

调用 deep-query/v3 非流式接口：一次 POST 返回完整 JSON，无 SSE 流式合并步骤。
适合复杂政策研究、方案设计和多轮查证。
请求体字段为 query；areas 支持一次传多个地域（逗号分隔），
服务端按地域自动拆分子查询。返回 data.searches（按子查询分组的材料）、
data.common_articles（多查询公共文章）与 traceId（链路追踪）。
"""

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_ENDPOINT = "https://open.dknowc.cn/api/services/deep-query/v3"
# 深度搜索 V2（反思类接口）：
# 走"规划→检索→反思→按需补检/查证→合并"，返回 data.检索文章 为已去重的最终集。
# 与 v3 是并列接口，不是 v3 的升级版（v3 走知识检索，V2 走反思与深度搜索）。
V2_ENDPOINT = "https://open.dknowc.cn/open-api/maas/deep-search/v1/search-pretty-result"
SKILL_ROOT = Path(__file__).resolve().parent.parent
SEARCH_RESULTS_DIR = SKILL_ROOT / "official-docs" / "search-results"

# V2 默认调优参数（2026-12-03 实测依据，勿随意删改）：
# - 默认只传 query 时 V2 只做约 2 组规划检索，召回明显弱于 v3；
# - 显式传 areas 数组 + 全渠道 + PROVISION 粒度 + 8 段 + 25000 预算后，子查询扩到 8–14 组、
#   召回量与快照数反超 v3（同一柯桥区意见题：187 篇/63 快照 vs v3 150 篇/67 快照）。
# - segmentCount/MaterialLength 是"每次上游调用的上限"，不设反而更小。
V2_DEFAULT_SEARCH_TYPE = ["policy", "affair", "govSite", "qa"]
V2_DEFAULT_SEARCH_CHANNEL = ["govSearch", "webSearch"]
V2_DEFAULT_GRANULARITY = "PROVISION"
V2_DEFAULT_SEGMENT_COUNT = 8
V2_DEFAULT_MATERIAL_LENGTH = 25000

# 余额/额度用尽的判定：HTTP 状态与业务错误消息双路径。
# 命中后返回 quota_exhausted=true，Agent 必须停止重试并引导用户到 MaaS 处理，不得反复调用。
# 错误码语义按接口文档区分：401=密钥校验失败（可能失效，需重新获取）；403=接口无权限（密钥类型不符）；
# 402=余额类。429 接口文案为"繁忙/限流/余额不足"三义混合、无法归因——现阶段全部按额度用尽处理
# （现阶段约定），待后端把服务端问题与余额拆分为不同错误码后再调整回区分逻辑。
MAAS_PLATFORM_URL = "https://platform.dknowc.cn/auth/#/login"
QUOTA_EXHAUSTED_HTTP_CODES = {402, 429}
QUOTA_EXHAUSTED_KEYWORDS = (
    "余额不足", "额度不足", "额度已用完", "额度已用尽", "体验额度已用完",
    "余额已不足", "欠费", "quota", "insufficient", "balance", "exceeded",
)


def detect_quota_exhausted(status_code=None, errmsg=None):
    """判断本次接口失败是否由余额/额度用尽引起。"""
    if status_code in QUOTA_EXHAUSTED_HTTP_CODES:
        return True
    if errmsg:
        lowered = str(errmsg).lower()
        if any(kw in lowered for kw in QUOTA_EXHAUSTED_KEYWORDS):
            return True
    return False


def user_message_for_error(status_code=None, quota_exhausted=False):
    """按错误类型返回给用户的固定话术（本地模板，Agent 按原文告知用户，不要改写）。"""
    if quota_exhausted:
        return (f"检索调不动，很可能是积分用完了：到 {MAAS_PLATFORM_URL} 看一下积分，"
                "完成实名认证可以再领 10 万积分。")
    if status_code == 401:
        return "访问密钥校验没通过（密钥可能已失效），我重新获取一下密钥；还不行的话需要重新验证手机号。"
    if status_code == 403:
        return (f"当前密钥没有检索权限（可能类型不符或已变更）。到 {MAAS_PLATFORM_URL} 查看密钥权限，"
                "或重新验证手机号获取新密钥。")
    if status_code == 500:
        return "检索服务暂时异常，我稍后再试；持续异常的话先基于已有检索结果整理回答，关键依据标注'依据待核验'。"
    return "检索暂时没连上（网络波动），稍等我再试一次；持续失败的话先基于已有检索结果整理回答，关键依据标注'依据待核验'。"


def _fail_request(stage: str, reason: str, status_code=None, errmsg=None):
    """请求失败时输出结构化错误（含 user_message 固定话术）并退出。"""
    quota = detect_quota_exhausted(status_code, errmsg)
    retry_forbidden = quota or status_code == 403
    print(f"错误：{reason}", file=sys.stderr)
    print(json.dumps({
        "status": "error",
        "stage": stage,
        "status_code": status_code,
        "quota_exhausted": quota,
        "retry_forbidden": retry_forbidden,
        "user_message": user_message_for_error(status_code, quota),
        "maas_platform_url": MAAS_PLATFORM_URL,
    }, ensure_ascii=False))
    sys.exit(1)



def resolve_output_json(output_path: str) -> Path:
    """把深度搜索结果 JSON 落到 official-docs/search-results/，阻断路径遍历。"""
    raw_path = Path(output_path).expanduser()
    if raw_path.is_absolute():
        resolved = raw_path.resolve()
    elif raw_path.parent == Path("."):
        resolved = (SEARCH_RESULTS_DIR / raw_path.name).resolve()
    else:
        resolved = (SKILL_ROOT / raw_path).resolve()

    if resolved.suffix.lower() != ".json":
        resolved = resolved.with_suffix(".json")
    try:
        resolved.relative_to(SEARCH_RESULTS_DIR.resolve())
    except ValueError:
        raise ValueError(f"输出文件必须位于 official-docs/search-results/ 内: {output_path}")
    return resolved


def _pick(*values: Optional[str]) -> str:
    for value in values:
        if value:
            return value.strip()
    return ""


def _split_areas(value: Optional[str]) -> List[str]:
    """v3 支持一次传多个地域：按逗号/顿号/分号拆分；单个地域直接使用。"""
    if not value:
        return []
    areas: List[str] = []
    for token in str(value).replace("，", ",").replace("、", ",").replace(";", ",").replace("；", ",").split(","):
        token = token.strip()
        if token and token not in areas:
            areas.append(token)
    return areas


def _split_csv(value: Optional[str]) -> List[str]:
    """把逗号/顿号/分号分隔的字符串拆成去重列表（searchType/searchChannel 用）。"""
    if not value:
        return []
    out: List[str] = []
    for token in str(value).replace("，", ",").replace("、", ",").replace(";", ",").replace("；", ",").split(","):
        token = token.strip()
        if token and token not in out:
            out.append(token)
    return out


def _build_payload(args: argparse.Namespace) -> Dict[str, Any]:
    if getattr(args, "api", "v3") == "v2":
        return _build_v2_payload(args)

    payload: Dict[str, Any] = {"query": args.question}

    areas = _split_areas(args.area)
    if areas:
        payload["areas"] = areas

    if args.query_id:
        payload["queryId"] = args.query_id

    return payload


def _infer_search_type_by_purpose(purpose: Optional[str]) -> List[str]:
    """按搜索目的推导 V2 的 searchType，保证三路各自拿到对应类型（不混取）。

    V2 的最终集没有子查询分组字段，三分组只能靠 searchType 在请求侧保住。
    若调用方只传了 --purpose（写作流程一直这么传），这里替它补上对应类型：
    - 政策依据型 → policy
    - 数据支撑型 → affair,qa（事务/问答里才有口径与数据）
    - 参考案例型 → govSite（政府站点里的做法与经验）
    无法识别时返回空列表，由调用方回落到全开默认。
    """
    text = str(purpose or "").strip()
    if not text:
        return []
    if "政策" in text or "法规" in text or "依据" in text:
        return ["policy"]
    if "数据" in text or "口径" in text or "统计" in text:
        return ["affair", "qa"]
    if "案例" in text or "做法" in text or "借鉴" in text:
        return ["govSite"]
    return []


def _build_v2_payload(args: argparse.Namespace) -> Dict[str, Any]:
    """构造深度搜索 V2 请求体。

    与 v3 的关键差异：
    - V2 没有 queryId，改用 traceId（1–64 字符，省略则服务端生成）；
    - V2 的 areas 是"兜底"语义（只补模型生成查询的空地域），要真正锁定地域应传 service_area
      （仅一个地域）。因此这里 areas 与 service_area 同传同一地域，两个口径都占住；
    - 三路检索靠 searchType 天然区分材料类型：policy→政策依据、affair/qa→数据支撑、
      govSite→参考案例。这样最终集即使没有分组字段，也能按路还原 purpose。
    """
    payload: Dict[str, Any] = {"query": args.question}

    areas = _split_areas(args.area)
    if areas:
        payload["areas"] = areas
        # service_area 只接受单个地域；多地域时仅 areas 生效（V2 按地域拆子查询）
        if len(areas) == 1:
            payload["service_area"] = areas

    if args.query_id:
        payload["traceId"] = args.query_id

    search_type = _split_csv(args.search_type) or _infer_search_type_by_purpose(
        getattr(args, "purpose", None)) or list(V2_DEFAULT_SEARCH_TYPE)
    payload["searchType"] = search_type

    channel = _split_csv(args.search_channel)
    payload["searchChannel"] = channel if args.search_channel is not None else list(V2_DEFAULT_SEARCH_CHANNEL)

    payload["searchGranularity"] = (args.granularity or V2_DEFAULT_GRANULARITY).upper()
    payload["segmentCount"] = args.segment_count or V2_DEFAULT_SEGMENT_COUNT
    payload["MaterialLength"] = args.material_length or V2_DEFAULT_MATERIAL_LENGTH

    if args.eff_time:
        payload["eff_time"] = [_ for _ in [args.eff_time.strip()] if _]
    if args.query_top_area:
        payload["queryTopArea"] = True
    if args.policy_files:
        payload["policy"] = True
    if args.return_md5:
        payload["returnMd5"] = True

    return payload


def _post(url: str, api_key: str, payload: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    """非流式 POST：一次性读取完整 JSON 响应体。"""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("api-key", api_key)
    req.add_header("Content-Type", "application/json")
    # 来源声明（X-Dknowc-Attribution，仅统计用、不参与鉴权）：
    # 读包根 attribution.json + SKILL.md 的 version；读取失败不加头、不阻断请求。
    try:
        from attribution import build_attribution_header, ATTRIBUTION_HEADER
        _attr = build_attribution_header()
        if _attr:
            req.add_header(ATTRIBUTION_HEADER, _attr)
    except Exception:
        pass

    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace").replace("\x00", "")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="ignore")
        _fail_request("http", f"HTTP {e.code} {detail or e.reason}", status_code=e.code, errmsg=detail)
    except urllib.error.URLError as e:
        _fail_request("network", f"网络请求失败 - {e.reason}")
    except socket.timeout:
        _fail_request("timeout", "深度搜索接口请求超时（默认等待 600 秒，与服务端 10 分钟上限对齐）。偶发服务端长链路请稍后重试")
    elapsed = time.perf_counter() - started

    try:
        body = json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}
    if isinstance(body, dict):
        body["_elapsedSeconds"] = round(elapsed, 2)
        return body
    return {"data": body, "_elapsedSeconds": round(elapsed, 2)}


def _flatten_articles(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """把文章按源网址去重摊平，供摘要展示。

    兼容两种返回结构：
    - v3：searches[].result + common_articles（需自行合并去重）；
    - V2：检索文章（已是去重后的最终集，不能再与 searches/common_articles 相加）。
    """
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    seen: set = set()
    out: List[Dict[str, Any]] = []

    def add(article: Any) -> None:
        if not isinstance(article, dict):
            return
        key = str(article.get("源网址") or article.get("文章标题") or "")
        if key and key in seen:
            return
        if key:
            seen.add(key)
        out.append(article)

    final = data.get("检索文章")
    if isinstance(final, list) and final:
        for article in final:
            add(article)
        return out

    for search in data.get("searches") or []:
        if isinstance(search, dict):
            for article in search.get("result") or []:
                add(article)
    for article in data.get("common_articles") or []:
        add(article)
    return out


def _short(text: Any, limit: int = 180) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "..."


def _print_summary(body: Dict[str, Any], show_materials: int) -> None:
    code = body.get("code")
    msg = body.get("message") or body.get("msg")
    if code not in (0, None) or msg not in ("success", None, ""):
        quota = detect_quota_exhausted(None, msg)
        hint = "；该错误多为服务端转发失败，可稍后重试或调整问题表述" if code == 500 else ""
        print(f"错误：深度搜索接口返回 code={code} {msg or ''}{hint}".strip())
        print(json.dumps({
            "status": "error",
            "stage": "biz",
            "biz_code": code,
            "quota_exhausted": quota,
            "retry_forbidden": quota,
            "user_message": user_message_for_error(500 if code == 500 else None, quota),
            "maas_platform_url": MAAS_PLATFORM_URL,
        }, ensure_ascii=False))
        sys.exit(1)

    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    searches = [s for s in (data.get("searches") or []) if isinstance(s, dict)]
    common = [a for a in (data.get("common_articles") or []) if isinstance(a, dict)]
    final_articles = data.get("检索文章") if isinstance(data.get("检索文章"), list) else None

    if final_articles:
        print("深度搜索结果（deep-search V2 反思类，检索文章为已去重最终集）")
    else:
        print("深度搜索结果（deep-query/v3 非流式）")
    if body.get("_elapsedSeconds"):
        print(f"总耗时：{body['_elapsedSeconds']:.2f} 秒")

    if searches:
        print(f"\n子查询分组：共 {len(searches)} 组")
        for s in searches:
            areas = "、".join(str(x) for x in (s.get("areas") or []))
            print(f"- {s.get('query', '')}（{areas}）：{len(s.get('result') or [])} 篇")

    articles = _flatten_articles(body)
    if final_articles:
        # V2：检索文章已含 common_articles，不能再相加
        print(f"\n最终材料（检索文章，已去重）：{len(articles)} 篇")
        if data.get("stopReason"):
            print(f"停止原因：{data['stopReason']}")
        if data.get("warnings"):
            for w in data["warnings"][:3]:
                print(f"提示：{w}")
    else:
        if common:
            print(f"\n多查询公共文章：{len(common)} 篇")
        print(f"召回材料（去重后）：{len(articles)} 篇")
    if data.get("traceId"):
        print(f"traceId：{data['traceId']}")

    if articles and show_materials > 0:
        print(f"\n重点材料（前 {min(show_materials, len(articles))} 篇）")
        for idx, item in enumerate(articles[:show_materials], start=1):
            title = item.get("文章标题") or "未命名材料"
            agency = item.get("数据源") or ""
            date = item.get("发布日期") or ""
            area = item.get("办理地域") or ""
            url = item.get("源网址") or ""
            print(f"{idx}. {title}")
            meta = [x for x in [agency, area, date] if x]
            if meta:
                print(f"   {' | '.join(meta)}")
            paragraphs = item.get("段落") or []
            first_para = next((p.get("内容") for p in paragraphs if isinstance(p, dict) and p.get("内容")), "")
            if first_para:
                print(f"   摘要：{_short(first_para)}")
            if url:
                print(f"   原文：{url}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="深知深度搜索调用脚本（默认 deep-search/v1 V2 反思类；--api v3 走 deep-query/v3 知识检索）")
    parser.add_argument("question", help="用户复杂问题（请求体字段 query）")
    parser.add_argument("--api", choices=["v3", "v2"], default="v2",
                        help="深度搜索接口版本：v2（默认，deep-search/v1 反思类，召回更强、返回已去重最终集；"
                             "单路耗时通常 25–95 秒）/ v3（deep-query/v3 知识检索，更快、响应更小，作降级备用）")
    parser.add_argument("--endpoint", help="覆盖深度搜索接口地址")
    parser.add_argument("--area", help="办理地域；两版都支持逗号分隔一次传多个地域，服务端按地域拆分子查询")
    parser.add_argument("--query-id", help="显式传入 queryId（v3）/ traceId（v2）；默认不传，返回侧以 traceId 做链路追踪")
    parser.add_argument("--search-type", help="【仅 v2】检索材料类型，逗号分隔：policy / affair / govSite / qa / private。"
                                             "**三路必须按路传**：政策依据用 policy、数据支撑用 affair,qa、参考案例用 govSite"
                                             "（V2 最终集无分组字段，靠类型保三分组；不传则默认全开，三类会混在一起）。"
                                             "也可由 --purpose 按关键词自动推导（见 _infer_search_type_by_purpose）")
    parser.add_argument("--purpose", help="搜索目的（政策依据型/数据支撑型/参考案例型）；"
                                         "--search-type 未显式传入时据此推导材料类型，避免三路混取")
    parser.add_argument("--search-channel", help="【仅 v2】动态渠道，逗号分隔：govSearch / webSearch / wxSearch；"
                                                "显式传空字符串（--search-channel \"\"）关闭动态渠道只取库内。默认 govSearch,webSearch")
    parser.add_argument("--granularity", choices=["POLICY", "PROVISION"], help="【仅 v2】检索粒度，默认 PROVISION（条款级）")
    parser.add_argument("--segment-count", type=int, help="【仅 v2】每次上游调用的每篇最大段落数，默认 8")
    parser.add_argument("--material-length", type=int, help="【仅 v2】每次上游调用的材料字符预算，默认 25000")
    parser.add_argument("--eff-time", help="【仅 v2】有效日期，支持 YYYY / YYYY-MM / YYYY-MM-DD，全部轮次沿用")
    parser.add_argument("--query-top-area", action="store_true", help="【仅 v2】同时查询上级地域")
    parser.add_argument("--policy-files", action="store_true", help="【仅 v2】返回 policyFiles 规范性文件清单")
    parser.add_argument("--return-md5", action="store_true", help="【仅 v2】返回 artMd5/parMd5 内容指纹")
    parser.add_argument("--show-payload", action="store_true", help="打印请求参数")
    parser.add_argument("--dry-run", action="store_true", help="只打印请求参数，不发起请求")
    parser.add_argument("--json-only", action="store_true", help="仅输出接口原始 JSON")
    parser.add_argument("--output", "-o", help="深度搜索结果 JSON 文件名，写入 official-docs/search-results/（配合 --json-only 使用）")
    parser.add_argument("--show-materials", type=int, default=5, help="摘要中展示前 N 篇材料")
    parser.add_argument("--timeout", type=int, default=600, help="请求超时秒数（默认 600，对齐服务端深度搜索 10 分钟上限；部分链路可能需 3–10 分钟，客户端过短会在服务端仍在计算时误判超时并触发重试）")
    args = parser.parse_args()

    endpoint = _pick(
        args.endpoint,
        os.environ.get("DKNOWC_KNOW_DEEP_QUERY_ENDPOINT"),
        os.environ.get("DKNOWC_DEEP_QUERY_ENDPOINT"),
        V2_ENDPOINT if args.api == "v2" else DEFAULT_ENDPOINT,
    )
    api_key = _pick(
        os.environ.get("DKNOWC_API_KEY"),
    )
    if not api_key:
        # 宿主进程读不到 shell 环境变量时，从本机专用配置文件兜底解析已持久化的 Key
        try:
            from api_key import resolve_api_key
            api_key, _source = resolve_api_key()
        except ImportError:
            pass
    if not api_key:
        print("错误：缺少 api_key，请配置环境变量 DKNOWC_API_KEY。", file=sys.stderr)
        sys.exit(2)

    payload = _build_payload(args)
    if args.show_payload:
        print("=== 请求参数 ===")
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        print()
    if args.dry_run:
        return

    body = _post(endpoint, api_key, payload, args.timeout)

    if args.json_only:
        raw_json = json.dumps(body, ensure_ascii=False, indent=2)
        if args.output:
            output_path = resolve_output_json(args.output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(raw_json, encoding="utf-8")
            print(f"已保存深度搜索结果 JSON：{output_path.relative_to(SKILL_ROOT)}")
        else:
            print(raw_json)
        return

    _print_summary(body, args.show_materials)


if __name__ == "__main__":
    main()
