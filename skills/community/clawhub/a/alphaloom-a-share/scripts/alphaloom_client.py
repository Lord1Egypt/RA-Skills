#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AlphaLoom 远程 Streamable HTTP MCP 零依赖直连客户端。

仅使用 Python 3 标准库（urllib.request），无需安装第三方依赖，
也无需配置 Cursor / Claude Desktop 等 MCP 客户端即可直接调用取数。

环境变量：
  ALPHALOOM_API_KEY   必填（manifest 子命令除外），格式如 al_xxx
  ALPHALOOM_MCP_URL   可选，默认 https://www.alphaloomlab.com/api/mcp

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
import sys
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_MCP_URL = "https://www.alphaloomlab.com/api/mcp"
DEFAULT_MANIFEST_URL = "https://www.alphaloomlab.com/api/mcp/manifest"
USER_AGENT = "alphaloom-skill-client/0.1.0 (Python-urllib)"
EXCLUDED_WORKFLOW_TOOLS = {"trade_journal_summary", "trade_journal_add"}


def _get_api_key() -> str:
    key = os.environ.get("ALPHALOOM_API_KEY", "").strip()
    if not key:
        print(
            "错误：未检测到环境变量 ALPHALOOM_API_KEY。\n"
            "请先登录 https://www.alphaloomlab.com/ 前往 /mcp 页面生成 API Key（al_ 开头），"
            "并在终端执行：\n"
            '  export ALPHALOOM_API_KEY="al_xxx"',
            file=sys.stderr,
        )
        sys.exit(2)
    return key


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
            "或前往 https://www.alphaloomlab.com/mcp 重新生成。"
        )
    if code == 429:
        return (
            f"HTTP 429 触发限流或早盘暂停：{detail or '请求过于频繁或当前处于额度限制窗口'}。\n"
            "提示：Free 体验版为 50 次/天、30 RPM，且在交易日 09:15–10:30 暂停服务；"
            "如需早盘及更高额度，可前往 https://www.alphaloomlab.com/mcp 查看 Pro/Max 方案。"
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
    key = api_key or _get_api_key()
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
            "Authorization": f"Bearer {key}",
            "User-Agent": USER_AGENT,
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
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
        manifest_url,
        method="GET",
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        raise RuntimeError(_format_http_error(exc.code, err_body)) from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"无法获取 Manifest：{exc.reason}") from exc
    return json.loads(raw)


def _cmd_manifest(args: argparse.Namespace) -> int:
    data = fetch_manifest(args.manifest_url, timeout=args.timeout)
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
    resp = mcp_rpc("tools/list", {}, mcp_url=args.url, timeout=args.timeout)
    result = resp.get("result", {})
    tools: List[Dict[str, Any]] = result.get("tools", []) if isinstance(result, dict) else []
    if not args.include_all:
        tools = [t for t in tools if t.get("name") not in EXCLUDED_WORKFLOW_TOOLS]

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
    if args.tool in EXCLUDED_WORKFLOW_TOOLS and not args.allow_excluded:
        print(
            f"提示：工具 {args.tool} 默认不纳入本 Skill 客观复盘工作流。\n"
            "如确需单独调试，请显式添加 --allow-excluded 参数。",
            file=sys.stderr,
        )
        return 2

    try:
        parsed_args = json.loads(args.arguments)
    except json.JSONDecodeError as exc:
        print(f"错误：工具参数不是合法的 JSON 字符串：{exc}", file=sys.stderr)
        return 2

    if not isinstance(parsed_args, dict):
        print("错误：工具参数必须是 JSON 对象（例如 '{}'）。", file=sys.stderr)
        return 2

    resp = mcp_rpc(
        "tools/call",
        {"name": args.tool, "arguments": parsed_args},
        mcp_url=args.url,
        timeout=args.timeout,
    )
    if args.raw:
        print(json.dumps(resp, ensure_ascii=False, indent=2))
        return 0

    result = resp.get("result", {})
    print(json.dumps(result, ensure_ascii=False, indent=2))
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

    sub = parser.add_subparsers(dest="command", required=True)

    p_manifest = sub.add_parser("manifest", help="读取公开 Manifest（无需 API Key）")
    p_manifest.add_argument("--manifest-url", default=DEFAULT_MANIFEST_URL)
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
    p_call.add_argument(
        "--allow-excluded",
        action="store_true",
        help="允许调用默认排除的辅助工具",
    )
    p_call.set_defaults(func=_cmd_call)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except RuntimeError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
