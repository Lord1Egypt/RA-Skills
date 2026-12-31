#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AlphaLoom 远程 Streamable HTTP MCP 零依赖直连客户端。

仅使用 Python 3 标准库（urllib.request），无需安装第三方依赖，
也无需配置 Cursor / Claude Desktop 等 MCP 客户端即可直接调用取数。

环境变量：
  ALPHALOOM_API_KEY   可选；未设置时使用已上线的 Guest 只读能力，格式如 al_xxx
  ALPHALOOM_MCP_URL   可选，默认 https://alphaloom.yhspark.cn/api/mcp

示例：
  export ALPHALOOM_API_KEY="al_xxx"
  python3 scripts/alphaloom_client.py manifest
  python3 scripts/alphaloom_client.py list
  python3 scripts/alphaloom_client.py call market_overview '{}'
  python3 scripts/alphaloom_client.py call auction_expectation_diff '{}'
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_MCP_URL = "https://alphaloom.yhspark.cn/api/mcp"
DEFAULT_MANIFEST_URL = "https://alphaloom.yhspark.cn/api/mcp/manifest"
USER_AGENT = "alphaloom-skill-client/2.1.0 (Python-urllib)"
PROFILES = ("all", "intraday", "review", "lite")
PRIVATE_TOOLS = {"watchlist_list", "next_day_plan_list", "auction_expectation_diff"}
CONTRACT_FILE = Path(__file__).resolve().parent.parent / "configs" / "mcp-contract-v2.json"
PRESET_FILE = CONTRACT_FILE.with_name("preset-permissions-v2.json")
EXCLUDED_WORKFLOW_TOOLS = {"trade_journal_summary", "trade_journal_add"}
GUEST_TOOLS = frozenset({
    "market_overview", "sentiment_radar", "limit_up_ladder", "limit_pool",
    "stock_search", "stock_quote", "sector_capital_flow", "dragon_tiger_list",
    "auction_monitor", "limit_up_calendar", "theme_cycle_matrix",
    "list_tools_catalog", "describe_tool",
})
GUEST_REGISTER = "https://alphaloom.yhspark.cn/register"



class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Do not forward credentials or silently change host/profiles on redirects.
        return None


_OPENER = urllib.request.build_opener(_RejectRedirects())


def _endpoint_url(value: str, profile: Optional[str] = None, *, manifest: bool = False) -> str:
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
        raise ValueError("MCP 地址必须为无内嵌密钥、无片段的 HTTPS URL。")
    path = parsed.path.rstrip("/")
    if manifest and not path.endswith("/manifest"):
        path += "/manifest"
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    existing = [v for k, v in query if k == "profile"]
    if len(existing) > 1 or any(v not in PROFILES for v in existing):
        raise ValueError("无效或重复的 profile 参数。")
    if profile is not None:
        if profile not in PROFILES:
            raise ValueError("无效的 profile 参数。")
        query = [(k, v) for k, v in query if k != "profile"] + [("profile", profile)]
    return urllib.parse.urlunsplit(parsed._replace(path=path, query=urllib.parse.urlencode(query)))


def _workflow_catalog() -> Dict[str, Dict[str, Any]]:
    with CONTRACT_FILE.open(encoding="utf-8") as fh:
        contract = json.load(fh)
    return {item["name"]: item for item in contract["tools"]}


def _preset_policy(slug: str) -> Dict[str, Any]:
    with PRESET_FILE.open(encoding="utf-8") as fh:
        presets = json.load(fh)["presets"]
    if slug not in presets:
        raise ValueError("未知的公开复盘预设：" + slug)
    return presets[slug]


def _enforce_preset(slug: str, tool: str, arguments: Dict[str, Any]) -> None:
    policy = _preset_policy(slug)
    if tool not in policy["tools"]:
        raise ValueError("当前公开角色无此工具授权。")
    rule = policy["modes"].get(tool)
    if not rule:
        return
    name = rule["parameter"]
    val = arguments.get(name)
    if name == "days":
        val = arguments.get(name, 1)
        mode = ("single" if val == 1 else "multiple") if type(val) is int and 1 <= val <= 15 else None
    elif name == "klineLimit":
        mode = "absent" if name not in arguments else ("present" if type(val) is int and 5 <= val <= 240 else None)
    elif name == "sectorCode":
        mode = "absent" if name not in arguments else ("present" if isinstance(val, str) and re.fullmatch(r"BK\d{3,6}", val, re.IGNORECASE) else None)
        if mode == "absent" and "sectorName" in arguments:
            raise ValueError("板块榜模式禁止传 sectorName。")
    else:
        defaults = {"section": "all", "type": "zt", "view": "board" if tool == "dragon_tiger_list" else "heatmap"}
        mode = arguments.get(name, defaults[name])
    if mode not in rule["allowed"]:
        raise ValueError("当前公开角色无该合并工具模式授权。")


def _get_api_key() -> str:
    return os.environ.get("ALPHALOOM_API_KEY", "").strip()


def _guest_policy(endpoint: str, timeout: int) -> Dict[str, Any]:
    """Guest 能力由本地白名单与同一 HTTPS 服务的实时声明交集决定，绝不扩权。"""
    data = fetch_manifest(_endpoint_url(endpoint, manifest=True), timeout=timeout)
    guest = data.get("guest") if isinstance(data, dict) else None
    if not isinstance(guest, dict) or guest.get("enabled") is not True:
        raise ValueError("此服务尚未启用 Guest 无 Key 业务调用；请注册并配置 API Key：" + GUEST_REGISTER)
    names = guest.get("toolNames")
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValueError("服务 Guest 契约缺失或无效，请核对版本；注册入口：" + GUEST_REGISTER)
    return guest


def _guest_tools(policy: Dict[str, Any]):
    return GUEST_TOOLS.intersection(policy["toolNames"])


def _enforce_guest(tool: str, arguments: Dict[str, Any], policy: Dict[str, Any]) -> None:
    if tool not in _guest_tools(policy):
        raise ValueError("Guest 无此工具权限；注册后按会员权益使用：" + GUEST_REGISTER)
    # 日期、归档就绪和限额必须由服务端验证；本地只提前拒绝明确的模式或参数越界。
    bounded = {"stock_quote": {"klineLimit": 20},
               "limit_up_ladder": {"days": 5},
               "sector_capital_flow": {"limit": 10},
               "theme_cycle_matrix": {"days": 5, "topThemes": 5}}
    for key, maximum in bounded.get(tool, {}).items():
        if key in arguments and (type(arguments[key]) is not int or not 1 <= arguments[key] <= maximum):
            raise ValueError(f"Guest 参数 {key} 上限 {maximum}；注册后按权益使用：" + GUEST_REGISTER)
    if tool == "sector_capital_flow":
        if ("sectorCode" in arguments or "sectorName" in arguments
                or arguments.get("category", "industry") not in ("industry", "concept")):
            raise ValueError("Guest 仅支持行业/概念板块前10，不支持动态题材资金或成分股下钻；注册入口：" + GUEST_REGISTER)
    if tool == "dragon_tiger_list" and (arguments.get("view", "board") != "board"
                                       or arguments.get("rangeDays", 1) != 1):
        raise ValueError("Guest 仅支持龙虎榜单日个股榜；注册入口：" + GUEST_REGISTER)
    if tool == "describe_tool" and arguments.get("tool_name") not in _guest_tools(policy):
        raise ValueError("Guest 仅查询游客工具说明；注册入口：" + GUEST_REGISTER)


def _parse_sse_or_json(raw_body: str, content_type: str) -> Dict[str, Any]:
    """兼容 Streamable HTTP 返回的 application/json 与 text/event-stream (SSE)。"""
    text = raw_body.strip()
    if not text:
        return {}

    if "text/event-stream" in content_type.lower() or text.startswith("data:") or "\ndata:" in text:
        last_payload: Optional[Dict[str, Any]] = None
        for line in text.splitlines():
            line = line.strip()
            if not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if not data_str or data_str == "[DONE]":
                continue
            try:
                parsed = json.loads(data_str)
                if isinstance(parsed, dict):
                    last_payload = parsed
            except json.JSONDecodeError:
                continue
        if last_payload is not None:
            return last_payload
        raise ValueError(f"无法解析 SSE 响应内容：{text[:300]}")

    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError(f"预期 JSON 对象响应，实际收到：{type(parsed).__name__}")
    return parsed


def _format_http_error(code: int, body: str) -> str:
    detail = body.strip()
    try:
        err_json = json.loads(detail)
        if isinstance(err_json, dict):
            msg = err_json.get("message") or err_json.get("error") or detail
            if isinstance(msg, dict):
                msg = msg.get("message") or json.dumps(msg, ensure_ascii=False)
            detail = str(msg)
    except (json.JSONDecodeError, ValueError):
        pass

    if code == 401:
        return (
            f"HTTP 401 鉴权失败：{detail or 'API Key 缺失、无效或已过期'}。\n"
            "处理建议：请检查环境变量 ALPHALOOM_API_KEY 是否为完整的 al_xxx 密钥，"
            "或前往 https://alphaloom.yhspark.cn/mcp 重新生成。"
        )
    if code == 429:
        return (
            f"HTTP 429 触发限流或早盘暂停：{detail or '请求过于频繁或当前处于额度限制窗口'}。\n"
            "提示：Guest 默认 20 次/天/IP、6 RPM（另有全局额度）；已注册 Free 为 50 次/天、30 RPM，两档在交易日 09:15–10:30 暂停服务；"
            "如需早盘及更高额度，可前往 https://alphaloom.yhspark.cn/mcp 查看 Pro/Max 方案。"
        )
    if code == 403:
        return (
            f"HTTP 403 访问被拒绝：{detail or '当前版本权限不足或处于受限时段'}。\n"
            "提示：请确认账号额度与交易日 09:15–10:30 限制规则（Free 版早盘暂停）。"
        )
    return f"HTTP {code} 请求失败：{detail[:500]}"


def mcp_rpc(
    method: str,
    params: Optional[Dict[str, Any]] = None,
    *,
    mcp_url: str = DEFAULT_MCP_URL,
    api_key: Optional[str] = None,
    timeout: int = 30,
    request_id: int = 1,
) -> Dict[str, Any]:
    """向远程 Streamable HTTP MCP 端点发送单次 JSON-RPC POST 请求。"""
    mcp_url = _endpoint_url(mcp_url)
    key = api_key if api_key is not None else _get_api_key()
    payload: Dict[str, Any] = {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
        "params": params if params is not None else {},
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        mcp_url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            **({"Authorization": f"Bearer {key}"} if key else {}),
            "User-Agent": USER_AGENT,
        },
    )

    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(_format_http_error(exc.code, err_body)) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"网络连接失败：{exc.reason}。请检查本机网络与 {mcp_url} 可达性。") from exc
    except TimeoutError as exc:
        raise RuntimeError(f"请求超时（>{timeout}s），请稍后重试或适当增大 --timeout。") from exc

    parsed = _parse_sse_or_json(raw, content_type)
    if "error" in parsed and parsed["error"] is not None:
        err = parsed["error"]
        if isinstance(err, dict):
            err_msg = err.get("message", json.dumps(err, ensure_ascii=False))
            err_code = err.get("code", "")
            raise RuntimeError(f"MCP JSON-RPC 错误 ({err_code})：{err_msg}")
        raise RuntimeError(f"MCP JSON-RPC 错误：{err}")
    return parsed


def fetch_manifest(manifest_url: str = DEFAULT_MANIFEST_URL, timeout: int = 20) -> Dict[str, Any]:
    req = urllib.request.Request(
        _endpoint_url(manifest_url),
        method="GET",
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(_format_http_error(exc.code, err_body)) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法获取 Manifest：{exc.reason}") from exc
    return json.loads(raw)


def _cmd_manifest(args: argparse.Namespace) -> int:
    endpoint = args.manifest_url or args.url
    # Explicit --manifest-url remains an override; otherwise use the MCP endpoint
    # (including any profile) rather than silently contacting another host.
    data = fetch_manifest(_endpoint_url(endpoint, args.profile, manifest=args.manifest_url is None), timeout=args.timeout)
    tools: List[Dict[str, Any]] = data.get("tools", [])
    if not args.include_all:
        tools = [t for t in tools if t.get("name") not in EXCLUDED_WORKFLOW_TOOLS]

    if args.json:
        output = dict(data)
        output["tools"] = tools
        print(json.dumps(output, ensure_ascii=False, indent=2))
        return 0

    print(f"服务名称：{data.get('displayName', data.get('name', 'alphaloom-mcp'))}")
    print(f"版本：{data.get('version', 'unknown')}")
    print(f"端点：{data.get('endpoint', DEFAULT_MCP_URL)}")
    print(f"线上工具总数：{data.get('toolCount', len(data.get('tools', [])))}（当前显示：{len(tools)}）")
    guest = data.get("guest", {})
    if (isinstance(guest, dict) and guest.get("enabled") is True
            and isinstance(guest.get("toolNames"), list)
            and all(isinstance(n, str) for n in guest["toolNames"])):
        print(f"Guest 无 Key：{len(GUEST_TOOLS.intersection(guest.get('toolNames', [])))} 个工具；"
              f"{guest.get('dailyLimit', '?')} 次/天/IP、{guest.get('rpmLimit', '?')} RPM；"
              f"最近 {guest.get('historyTradingDays', '?')} 个已收盘交易日")
    else:
        print("Guest 尚未启用；业务调用需注册 Key。")
    tiers = data.get("tiers", [])
    if tiers:
        print("\n额度分层：")
        for tier in tiers:
            label = tier.get("publicTierLabel") or tier.get("displayName") or tier.get("label")
            price = tier.get("priceLabel", "")
            daily = tier.get("dailyLimit", "?")
            rpm = tier.get("rpmLimit", "?")
            morning = "交易日 09:15–10:30 暂停" if tier.get("morningBlocked") else "全时段可用"
            print(f"  - {label}：{price}｜{daily} 次/天｜{rpm} RPM｜{morning}")

    print("\n工具清单：")
    for t in tools:
        print(f"  - {t.get('name')} [{t.get('category', '')}]：{t.get('title', '')}")
    return 0


def _cmd_list(args: argparse.Namespace) -> int:
    endpoint = _endpoint_url(args.url, args.profile)
    key = _get_api_key()
    guest = _guest_policy(endpoint, args.timeout) if not key else None
    resp = mcp_rpc("tools/list", {}, mcp_url=endpoint, timeout=args.timeout, api_key=key)
    result = resp.get("result", {})
    tools: List[Dict[str, Any]] = result.get("tools", []) if isinstance(result, dict) else []
    if not args.include_all:
        tools = [t for t in tools if t.get("name") not in EXCLUDED_WORKFLOW_TOOLS]

    if guest is not None:
        tools = [t for t in tools if t.get("name") in _guest_tools(guest)]
    if args.preset:
        allowed = set(_preset_policy(args.preset)["tools"])
        tools = [t for t in tools if t.get("name") in allowed]
    if args.json:
        print(json.dumps(tools, ensure_ascii=False, indent=2))
        return 0

    print(f"共获取 {len(tools)} 个工具：")
    for t in tools:
        name = t.get("name", "")
        desc = (t.get("description") or "").replace("\n", " ").strip()
        print(f"  - {name}: {desc}")
        if args.with_schema and "inputSchema" in t:
            schema_str = json.dumps(t["inputSchema"], ensure_ascii=False)
            print(f"    schema: {schema_str}")
    return 0


def _cmd_call(args: argparse.Namespace) -> int:
    if args.tool in EXCLUDED_WORKFLOW_TOOLS:
        print(
            f"提示：工具 {args.tool} 默认不纳入本 Skill 客观复盘工作流。\n"
            "本客户端不调用交割单工具。",
            file=sys.stderr,
        )
        return 2

    entry = _workflow_catalog().get(args.tool)
    if entry is None:
        print("错误：工具不在当前 v2 契约快照中；请检查实时 tools/list 与客户端版本。", file=sys.stderr)
        return 2
    if args.tool in PRIVATE_TOOLS and not args.allow_private:
        print("错误：此工具涉及个人账户数据；仅在用户授权的私人会话使用 --allow-private。", file=sys.stderr)
        return 2
    if entry["annotations"]["readOnlyHint"] is not True and not args.allow_write:
        print("错误：此工具存在写入/副作用；须用户明确批准后使用 --allow-write。", file=sys.stderr)
        return 2

    try:
        parsed_args = json.loads(args.arguments)
    except json.JSONDecodeError as exc:
        print(f"错误：工具参数不是合法的 JSON 字符串：{exc}", file=sys.stderr)
        return 2

    if not isinstance(parsed_args, dict):
        print("错误：工具参数必须是 JSON 对象（例如 '{}'）。", file=sys.stderr)
        return 2

    if args.preset:
        _enforce_preset(args.preset, args.tool, parsed_args)

    endpoint = _endpoint_url(args.url, args.profile)
    key = _get_api_key()
    if not key:
        if args.tool not in GUEST_TOOLS:
            raise ValueError("Guest 无此工具权限；注册后按会员权益使用：" + GUEST_REGISTER)
        _enforce_guest(args.tool, parsed_args, _guest_policy(endpoint, args.timeout))
    resp = mcp_rpc(
        "tools/call",
        {"name": args.tool, "arguments": parsed_args},
        mcp_url=endpoint,
        timeout=args.timeout,
        api_key=key,
    )
    result = resp.get("result", {})
    if not isinstance(result, dict) or result.get("isError"):
        print(json.dumps(resp if args.raw else result, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    print(json.dumps(resp if args.raw else result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AlphaLoom 远程 Streamable HTTP MCP 零依赖直连客户端（Python 3 标准库）"
    )
    parser.add_argument(
        "--url",
        default=os.environ.get("ALPHALOOM_MCP_URL", DEFAULT_MCP_URL),
        help=f"MCP 端点地址（默认：{DEFAULT_MCP_URL}）",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="请求超时秒数（默认：30）",
    )

    parser.add_argument("--profile", choices=PROFILES, help="压缩工具发现列表；不是权限控制")
    parser.add_argument("--preset", help="可选公开角色 slug；本地执行工具/模式白名单（宿主应固定此值）")
    sub = parser.add_subparsers(dest="command", required=True)

    p_manifest = sub.add_parser("manifest", help="读取公开 Manifest（无需 API Key）")
    p_manifest.add_argument("--manifest-url", help="显式覆盖公开 manifest URL；默认从 --url 派生")
    p_manifest.add_argument("--json", action="store_true", help="输出完整 JSON")
    p_manifest.add_argument(
        "--include-all",
        action="store_true",
        help="显示全部工具（默认排除交割单工具以保持客观复盘定位）",
    )
    p_manifest.set_defaults(func=_cmd_manifest)

    p_list = sub.add_parser("list", help="调用 JSON-RPC tools/list 列出可用工具与参数")
    p_list.add_argument("--json", action="store_true", help="输出原始工具数组 JSON")
    p_list.add_argument("--with-schema", action="store_true", help="同时打印 inputSchema")
    p_list.add_argument(
        "--include-all",
        action="store_true",
        help="显示全部工具（默认排除交割单工具）",
    )
    p_list.set_defaults(func=_cmd_list)

    p_call = sub.add_parser("call", help="调用 JSON-RPC tools/call 执行指定工具")
    p_call.add_argument("tool", help="工具名称，例如 market_overview")
    p_call.add_argument("arguments", nargs="?", default="{}", help="JSON 对象参数字符串（默认 '{}'）")
    p_call.add_argument("--raw", action="store_true", help="输出完整 JSON-RPC 响应包")
    p_call.add_argument("--allow-private", action="store_true", help="已获用户授权的私人会话")
    p_call.add_argument("--allow-write", action="store_true", help="该次副作用已获用户明确批准")

    p_call.set_defaults(func=_cmd_call)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (RuntimeError, ValueError, OSError) as exc:
        msg = str(exc)
        key = os.environ.get("ALPHALOOM_API_KEY", "").strip()
        if key:
            msg = msg.replace(key, "[redacted]")
        print(f"错误：{msg}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
