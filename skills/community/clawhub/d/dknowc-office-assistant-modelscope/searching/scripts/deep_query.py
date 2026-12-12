#!/usr/bin/env python3
"""深知可信搜索深度搜索调用脚本。

1.8.5 起改用「深度搜索 V2」（深度搜索 v3 接口本产品不再调用）：
POST /open-api/maas/deep-search/v1/search-pretty-result，非流式，一次 POST 返回完整 JSON。

V2 的执行链路是「规划 → 检索 → 反思 → 按需补检/查证 → 合并」，比 v3 多出反思与自主补检，
实测对同一问题可多召回一组子查询、材料量显著更高。

**统计口径（重要）**：最终材料只读 `data.检索文章`——它是官方合并结果，
已包含 `common_articles`。**不得**把 `检索文章` 与 `searches`、`common_articles` 再相加，
否则会重复计数。`searches` / `common_articles` 仅用于展示检索分组过程。

请求体字段为 query；V2 会从 query 自动识别地域并生成子查询。
返回 data.检索文章（最终材料）、data.searches（分查询过程）、data.common_articles、
data.policyFiles / knowledgeBase / warnings 等。
"""

# --- 1.6.4：渲染内核单副本（common/trace-report/scripts），统一从目录注入 ---
import sys as _sys
from pathlib import Path as _Path
_KERNEL_SCRIPTS = _Path(__file__).resolve().parents[2] / "common" / "trace-report" / "scripts"
if str(_KERNEL_SCRIPTS) not in _sys.path:
    _sys.path.insert(0, str(_KERNEL_SCRIPTS))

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
from source_display import source_identity
from run_paths import RunPathError, resolve_output_path, resolve_run_dir


DEFAULT_ENDPOINT = "https://open.dknowc.cn/open-api/maas/deep-search/v1/search-pretty-result"

# 余额/额度用尽的判定：HTTP 状态与业务错误消息双路径。
# 命中后返回 quota_exhausted=true，Agent 必须停止重试并引导用户到 MaaS 处理，不得反复调用。
# 错误码语义按接口文档区分：401=密钥校验失败（可能失效，需重新获取）；403=接口无权限（密钥类型不符）；
# 402=余额类。429 接口文案为"繁忙/限流/余额不足"三义混合、无法归因——现阶段全部按额度用尽处理
# （2026-09-10 起），待后端把服务端问题与余额拆分为不同错误码后再调整回区分逻辑。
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
    """按错误类型返回给用户的固定话术（Agent 必须原样转述，不得改写后发挥）。"""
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
    if status_code == 504:
        return "检索跑超时了，结果还不确定；我先不重复调用（重复调用可能重复计费），确认后再说。"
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



def resolve_output_json(output_path: str, run_dir: Optional[Path] = None) -> Path:
    """深度搜索结果只写会话工作区的 run 目录；拒绝写回 Skill 安装目录。"""
    if not Path(output_path).expanduser().is_absolute() and run_dir is None:
        raise RunPathError("相对 --output 必须同时用 --run 指定运行目录")
    return resolve_output_path(output_path, run_dir, {".json"}, ".json", "deep_query.json")


def _pick(*values: Optional[str]) -> str:
    for value in values:
        if value:
            return value.strip()
    return ""


def _split_areas(value: Optional[str]) -> List[str]:
    """把地域参数拆成列表。

    注意（V2）：`areas` 在深度搜索 V2 里是「只补模型生成查询的空地域」的兜底字段，
    与 `service_area` 同时传且不一致会被拒绝（42201）。本产品 SKILL 规定一律不传地域
    （把地域写进 query 由模型识别），此函数仅为 `service_area` 固定地域的使用场景保留。
    """
    if not value:
        return []
    areas: List[str] = []
    for token in str(value).replace("，", ",").replace("、", ",").replace(";", ",").replace("；", ",").split(","):
        token = token.strip()
        if token and token not in areas:
            areas.append(token)
    return areas


def _build_payload(args: argparse.Namespace) -> Dict[str, Any]:
    """构造 V2 请求体。

    只传最小必要参数：query 必填；按需补充对溯源有直接价值的开关。
    其余 V2 参数（searchChannel/searchType/eff_time/menuIds 等）本产品不启用，
    避免引入无法解释的检索口径变化。
    """
    payload: Dict[str, Any] = {"query": args.question}

    # 地域：SKILL 规定不传（由模型从 query 识别）；仅在显式 --area 时作为固定地域下发。
    areas = _split_areas(args.area)
    if areas:
        payload["service_area"] = areas

    if args.query_id:
        payload["traceId"] = args.query_id

    # 数据权威性（1.8.5 启用）：返回「权威/非权威」中文标注，直接支撑溯源等级判定，
    # 替代过去只能靠域名/机构名推断的做法。
    payload["dataAuthority"] = True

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
        _fail_request("timeout", "深度搜索接口请求超时。该接口耗时较长，可适当增大 --timeout")
    elapsed = time.perf_counter() - started

    try:
        body = json.loads(text)
    except json.JSONDecodeError:
        return {"raw": text}
    if isinstance(body, dict):
        body["_elapsedSeconds"] = round(elapsed, 2)
        return body
    return {"data": body, "_elapsedSeconds": round(elapsed, 2)}


def _final_articles(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """取 V2 的最终材料 `data.检索文章`（官方合并结果，已包含 common_articles）。

    1.8.5：**只读这一个字段**。此前 v3 时代是拼接 searches[].result + common_articles，
    那样在 V2 下会把 common_articles 重复计入（实测 34 篇 vs 拼接口径 20+14=34，
    数值巧合相等，但语义上 common 已含在检索文章内，一旦 V2 合并规则变化就会算错）。

    兼容：若接口未返回 `检索文章`（理论上不应发生），回落为 searches + common 去重拼接，
    并保持结果可用，避免整条链路因字段缺失而失败。
    """
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    final = data.get("检索文章")
    if isinstance(final, list) and final:
        return [a for a in final if isinstance(a, dict)]
    return _legacy_flatten(body)


def _legacy_flatten(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """回落口径：searches[].result + common_articles 按源网址去重摊平。"""
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    seen: set = set()
    out: List[Dict[str, Any]] = []

    def add(article: Any) -> None:
        if not isinstance(article, dict):
            return
        key = str(article.get("文章Id") or article.get("源网址") or article.get("文章标题") or "")
        if key and key in seen:
            return
        if key:
            seen.add(key)
        out.append(article)

    for search in data.get("searches") or []:
        if isinstance(search, dict):
            for article in search.get("result") or []:
                add(article)
    for article in data.get("common_articles") or []:
        add(article)
    return out


def _flatten_articles(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """摘要展示用：最终材料（已去重口径由 `检索文章` 保证）。"""
    return _final_articles(body)


def _short(text: Any, limit: int = 180) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[:limit].rstrip() + "..."


def data_errors(body: Dict[str, Any]) -> str:
    """提取 V2 参数校验错误明细（data.errors 的 loc/msg），用于 42201 定位。"""
    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    errs = data.get("errors") or body.get("errors") or []
    parts: List[str] = []
    for e in errs if isinstance(errs, list) else []:
        if isinstance(e, dict):
            loc = e.get("loc") or e.get("field") or ""
            msg = e.get("msg") or e.get("message") or ""
            if isinstance(loc, (list, tuple)):
                loc = ".".join(str(x) for x in loc)
            if loc or msg:
                parts.append(f"{loc} {msg}".strip())
    return "；".join(parts)


def _bail_if_biz_error(body: Dict[str, Any]) -> None:
    """业务码校验：HTTP 200 ≠ 成功（服务端可能返回 code=50001 / data=null）。

    1.4.0 修复：`--json-only` 落盘前与摘要输出前都必须校验——此前 `--json-only` 分支
    直接保存并打印"已保存"，错误响应被当成正常结果（实测：504 重试后返回 50001、
    data=null，脚本仍报"已保存"，Agent 靠自己翻文件才发觉）。
    """
    code = body.get("code")
    msg = body.get("message") or body.get("msg")
    if code not in (0, None) or msg not in ("success", None, ""):
        quota = detect_quota_exhausted(None, msg)
        # V2 业务码（1.8.5）：40401=serviceId 不存在、42201=参数/范围组合非法。
        # 这两类都是调用侧配置问题，重试无意义；提示语按"参数错误"处理。
        if code == 40401:
            hint = "；服务配置不存在，需在平台确认服务已启用（本产品默认不指定 serviceId 时不应出现）"
        elif code == 42201:
            errs = data_errors(body)
            hint = f"；参数组合不被接受：{errs}" if errs else "；参数组合不被接受"
        elif code == 500:
            hint = "；该错误多为服务端转发失败，可稍后重试或调整问题表述"
        else:
            hint = ""
        print(f"错误：深度搜索接口返回 code={code} {msg or ''}{hint}".strip())
        print(json.dumps({
            "status": "error",
            "stage": "biz",
            "biz_code": code,
            "quota_exhausted": quota,
            # 40401/42201 属配置/参数问题，明确禁止重试
            "retry_forbidden": quota or code in (40401, 42201),
            "user_message": user_message_for_error(500 if code == 500 else None, quota),
            "maas_platform_url": MAAS_PLATFORM_URL,
        }, ensure_ascii=False))
        sys.exit(1)


def _print_summary(body: Dict[str, Any], show_materials: int) -> None:
    _bail_if_biz_error(body)

    data = body.get("data") if isinstance(body.get("data"), dict) else {}
    searches = [s for s in (data.get("searches") or []) if isinstance(s, dict)]
    common = [a for a in (data.get("common_articles") or []) if isinstance(a, dict)]

    print("深度搜索结果（深度搜索 V2）")
    if body.get("_elapsedSeconds"):
        print(f"总耗时：{body['_elapsedSeconds']:.2f} 秒")
    if data.get("文章数量") is not None:
        print(f"最终材料（文章数量）：{data.get('文章数量')} 篇")
    if data.get("stopReason"):
        print(f"检索停止原因：{data.get('stopReason')}")

    if searches:
        print(f"\n子查询分组：共 {len(searches)} 组")
        for s in searches:
            areas = "、".join(str(x) for x in (s.get("areas") or []))
            print(f"- {s.get('query', '')}（{areas}）：{len(s.get('result') or [])} 篇")

    articles = _flatten_articles(body)
    if common:
        # V2：common_articles 已包含在「检索文章」内，此处仅作过程展示
        print(f"\n多查询公共文章：{len(common)} 篇（已含于最终材料）")
    print(f"召回材料：{len(articles)} 篇")
    warnings = data.get("warnings") or []
    if warnings:
        print(f"降级提示：{'；'.join(str(w) for w in warnings)}")
    if data.get("traceId"):
        print(f"traceId：{data['traceId']}")

    if articles and show_materials > 0:
        print(f"\n重点材料（前 {min(show_materials, len(articles))} 篇）")
        for idx, item in enumerate(articles[:show_materials], start=1):
            title = item.get("文章标题") or "未命名材料"
            agency, _, _, _ = source_identity(item)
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
    parser = argparse.ArgumentParser(description="深知可信搜索 深度搜索 V2 调用脚本（非流式）")
    parser.add_argument("question", help="用户复杂问题（请求体字段 query）")
    parser.add_argument("--endpoint", help="覆盖深度搜索接口地址")
    parser.add_argument("--area", help="固定检索地域（V2 service_area，仅一个地域）；默认不传，由模型从 query 识别")
    parser.add_argument("--query-id", help="显式传入 traceId（V2 的链路标识）；省略时服务端自动生成")
    parser.add_argument("--show-payload", action="store_true", help="打印请求参数")
    parser.add_argument("--dry-run", action="store_true", help="只打印请求参数，不发起请求")
    parser.add_argument("--json-only", action="store_true", help="仅输出接口原始 JSON")
    parser.add_argument("--run", help="本次运行的独立目录（必须在 Skill 安装目录之外；重复运行自动另建）")
    parser.add_argument("--output", "-o", help="深度搜索结果 JSON 文件名；相对名落在 --run 目录，配合 --json-only 使用")
    parser.add_argument("--show-materials", type=int, default=5, help="摘要中展示前 N 篇材料")
    # 默认 600s（2026-10-20 同号修正）：深度链路网关超时已由 60s 放宽至 10 分钟（2026-09-24 群内
    # 调整；实测单地域 63–101s、重题可达 3–10 分钟），默认 300s 有重题被客户端提前掐断的风险。
    parser.add_argument("--timeout", type=int, default=660, help="请求超时秒数（默认 660；V2 文档建议 ≥660，单次通常 10–90 秒）")
    args = parser.parse_args()

    try:
        run_dir = resolve_run_dir(args.run) if args.run else None
    except RunPathError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        sys.exit(2)

    endpoint = _pick(
        args.endpoint,
        os.environ.get("DKNOWC_KNOW_DEEP_QUERY_ENDPOINT"),
        os.environ.get("DKNOWC_DEEP_QUERY_ENDPOINT"),
        DEFAULT_ENDPOINT,
    )
    api_key = _pick(
        os.environ.get("DKNOWC_API_KEY"),
    )
    if not api_key:
        # 宿主进程读不到 shell 环境变量时，从专用配置文件兜底解析已持久化的 Key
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
        _bail_if_biz_error(body)  # 落盘前校验：错误响应不落盘、不报"已保存"（1.4.0 修复）
        # 检索通道打标：产物每篇文章注入 检索通道="深知深度搜索"，
        # 供 merge → 渲染按接口通道拆分计数与来源声明；字段随文章 dict 原样透传。
        # 1.8.5：V2 的最终材料在 `检索文章`，必须一并打标（此前只标 searches/common，
        # 若不补，走 deep_convert 读检索文章的路径会丢失通道标记）。
        _data = body.get("data") if isinstance(body.get("data"), dict) else {}
        for _a in (_data.get("检索文章") or []):
            if isinstance(_a, dict) and not _a.get("检索通道"):
                _a["检索通道"] = "深知深度搜索"
        for _s in (_data.get("searches") or []):
            for _a in ((_s.get("result") if isinstance(_s, dict) else None) or []):
                if isinstance(_a, dict) and not _a.get("检索通道"):
                    _a["检索通道"] = "深知深度搜索"
        for _a in (_data.get("common_articles") or []):
            if isinstance(_a, dict) and not _a.get("检索通道"):
                _a["检索通道"] = "深知深度搜索"
        raw_json = json.dumps(body, ensure_ascii=False, indent=2)
        if args.output:
            try:
                output_path = resolve_output_json(args.output, run_dir)
            except RunPathError as exc:
                print(f"错误：{exc}", file=sys.stderr)
                sys.exit(2)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(raw_json, encoding="utf-8")
            print(f"已保存深度搜索结果 JSON（会话运行目录，绝对路径）：{output_path}")
        else:
            print(raw_json)
        return

    _print_summary(body, args.show_materials)


if __name__ == "__main__":
    main()
