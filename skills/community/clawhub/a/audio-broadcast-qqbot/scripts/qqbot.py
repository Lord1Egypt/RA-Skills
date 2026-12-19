#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小播鼠触屏网络功放机 · 设备端 QQ 机器人辅助脚本.

默认只做三件事：
  1. 读取 /qqapi/status，做脱敏展示和接入检查；
  2. 启动 / 停止 / 重启设备端 QQ Agent，开关开机自启；
  3. 通过环境变量读取 Secret/API Key，必要时调用 /qqapi/config 保存配置。

配置页：http://<设备IP>/qq/
凭据不会从 --client-secret 或 --llm-api-key 这类命令行参数接收，避免进入 shell 历史。
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from urllib import error, request
from urllib.parse import urlsplit, urlunsplit

CONFIG_FILE = Path(__file__).resolve().parent.parent / "config.json"
TIMEOUT = 12


def load_config() -> dict:
    try:
        with CONFIG_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception:
        return {}


def normalize_base(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if "://" not in value:
        value = "http://" + value
    parts = urlsplit(value)
    path = parts.path.rstrip("/")
    if path.endswith("/qq"):
        path = path[:-3]
    return urlunsplit((parts.scheme, parts.netloc, path, "", ""))


def resolve_base(arg_base: str | None) -> str:
    cfg = load_config()
    base = arg_base or os.environ.get("QQBOT_DEVICE_URL") or cfg.get("device_url") or ""
    base = normalize_base(str(base))
    if not base:
        raise RuntimeError(
            "没有设备地址。传 --base http://<设备IP>，或设置 QQBOT_DEVICE_URL，"
            "或在 config.json 里填写 device_url。"
        )
    return base


def api(base: str, method: str, path: str, payload: dict | None = None) -> dict:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with request.urlopen(req, timeout=TIMEOUT) as resp:
            raw = resp.read()
    except error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        try:
            obj = json.loads(body)
            message = obj.get("error") or obj.get("message") or body
        except Exception:
            message = body or str(exc)
        raise RuntimeError(f"HTTP {exc.code}: {message}") from exc
    except error.URLError as exc:
        raise RuntimeError(f"无法连接设备 {base}: {exc.reason}") from exc
    if not raw:
        return {}
    try:
        obj = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("设备返回的不是 JSON") from exc
    if isinstance(obj, dict) and obj.get("ok") is False:
        raise RuntimeError(str(obj.get("error") or obj.get("message") or obj))
    return obj if isinstance(obj, dict) else {"data": obj}


def get_status(base: str) -> dict:
    return api(base, "GET", "/qqapi/status")


def sanitize_status(base: str, data: dict) -> dict:
    agent = data.get("agent") or {}
    pairing = data.get("pairing") or {}
    cfg = data.get("config") or {}
    return {
        "device": base,
        "agent_running": bool(agent.get("running")),
        "qq_connected": bool(agent.get("connected")),
        "autostart": bool(agent.get("autostart")),
        "app_id_configured": bool(str(cfg.get("app_id") or "").strip()),
        "client_secret_configured": bool(cfg.get("has_client_secret")),
        "llm_api_key_configured": bool(cfg.get("has_llm_api_key")),
        "llm_model": cfg.get("llm_model") or "",
        "memory_max_entries": cfg.get("memory_max_entries"),
        "allow_count": data.get("allow_count", 0),
        "pair_code_configured": bool(pairing.get("code")),
        "qq_page": base.rstrip("/") + "/qq/",
    }


def print_status(base: str, data: dict, as_json: bool = False) -> None:
    s = sanitize_status(base, data)
    if as_json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
        return
    print(f"设备: {s['device']}")
    print(f"Agent: {'运行中' if s['agent_running'] else '未运行'}")
    print(f"QQ 网关: {'已连接' if s['qq_connected'] else '未连接'}")
    print(f"开机自启: {'开' if s['autostart'] else '关'}")
    print(
        "配置: "
        f"AppID={'已配置' if s['app_id_configured'] else '未配置'}, "
        f"Client Secret={'已配置' if s['client_secret_configured'] else '未配置'}, "
        f"DeepSeek Key={'已配置' if s['llm_api_key_configured'] else '未配置'}, "
        f"模型={s['llm_model'] or '未配置'}, "
        f"记忆上限={s['memory_max_entries']}"
    )
    print(f"白名单: {s['allow_count']} 个 QQ 用户")
    print(f"配置页: {s['qq_page']}")
    print("（配对码、二维码分享链接和 QQ 用户标识不会在这里输出。）")


def wait_ready(base: str, seconds: int = 20) -> dict:
    deadline = time.time() + seconds
    last = {}
    while time.time() < deadline:
        try:
            last = get_status(base)
            a = last.get("agent") or {}
            if a.get("running") and a.get("connected"):
                return last
        except Exception:
            pass
        time.sleep(1)
    return last


def command_status(base: str, args: argparse.Namespace) -> int:
    data = get_status(base)
    print_status(base, data, args.json)
    return 0


def command_check(base: str, args: argparse.Namespace) -> int:
    data = get_status(base)
    s = sanitize_status(base, data)
    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print_status(base, data)
    problems = []
    if not s["app_id_configured"]:
        problems.append("还没有 AppID：在浏览器配置页点“显示扫码连接二维码”，或用 config 填写。")
    if not s["client_secret_configured"]:
        problems.append("还没有 Client Secret：先扫码连接 QQ 机器人。")
    if not s["llm_api_key_configured"]:
        problems.append("还没有 DeepSeek API Key：在浏览器配置页填写。")
    if not s["agent_running"]:
        problems.append("Agent 未运行：运行 qqbot.py start，或在页面点“启动 Agent”。")
    if s["agent_running"] and not s["qq_connected"]:
        problems.append("Agent 运行但 QQ 网关未连接：检查 QQ 机器人凭据、网络和 Agent 日志。")
    if s["allow_count"] <= 0:
        problems.append("白名单为空：在“绑定 QQ”页绑定你的 QQ 账号。")
    if problems:
        for p in problems:
            print("需要处理: " + p)
        return 1
    print("检查通过：Agent 已运行，QQ 网关已连接，凭据和白名单已配置。")
    return 0


def command_agent(base: str, action: str) -> int:
    try:
        result = api(base, "POST", f"/qqapi/agent/{action}", {})
        print(f"Agent {action}: {result.get('message') or 'ok'}")
    except RuntimeError as exc:
        # 设备端已运行时 start 会返回 409；这不算配置错误。
        if action == "start" and "HTTP 409" in str(exc):
            print("Agent 已经在运行。")
        else:
            raise
    if action in ("start", "restart"):
        data = wait_ready(base)
        s = sanitize_status(base, data)
        print(
            "当前状态: "
            f"Agent={'运行中' if s['agent_running'] else '未运行'}, "
            f"QQ 网关={'已连接' if s['qq_connected'] else '未连接'}"
        )
    return 0


def command_autostart(base: str, value: str) -> int:
    enabled = value.lower() in ("on", "1", "true", "yes", "enable")
    if value.lower() not in ("on", "off", "1", "0", "true", "false", "yes", "no", "enable", "disable"):
        raise RuntimeError("autostart 只能是 on 或 off")
    api(base, "POST", "/qqapi/autostart", {"enabled": enabled})
    print("开机自启已" + ("开启" if enabled else "关闭"))
    return 0


def read_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"环境变量 {name} 未设置，不能保存该凭据")
    return value


def command_config(base: str, args: argparse.Namespace) -> int:
    payload = {}
    if args.app_id:
        payload["app_id"] = args.app_id
    if args.client_secret_env:
        payload["client_secret"] = read_env(args.client_secret_env)
    if args.llm_api_key_env:
        payload["llm_api_key"] = read_env(args.llm_api_key_env)
    if args.llm_api_url:
        payload["llm_api_url"] = args.llm_api_url
    if args.llm_model:
        payload["llm_model"] = args.llm_model
    if args.memory_max is not None:
        if not (0 <= args.memory_max <= 100):
            raise RuntimeError("--memory-max 必须在 0–100 之间")
        payload["memory_max_entries"] = args.memory_max
    if not payload:
        raise RuntimeError("没有要保存的字段。至少指定一个 config 参数。")
    result = api(base, "POST", "/qqapi/config", payload)
    print("配置已保存。")
    if args.restart:
        print("正在重启 Agent...")
        command_agent(base, "restart")
    else:
        print("如果 Agent 正在运行，请运行 qqbot.py restart，或到页面点“重启 Agent”。")
    return 0


def command_open(base: str) -> int:
    print(base.rstrip("/") + "/qq/")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="小播鼠设备端 QQ 机器人辅助脚本（状态 / 启停 / 配置）"
    )
    p.add_argument("--base", help="设备地址，如 http://<设备IP>；也可用 QQBOT_DEVICE_URL 或 config.json")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("status", help="显示脱敏后的运行状态")
    sp.add_argument("--json", action="store_true", help="输出脱敏 JSON")
    sp.set_defaults(func=command_status)

    sp = sub.add_parser("check", help="检查 Agent、QQ 网关、凭据和白名单")
    sp.add_argument("--json", action="store_true", help="输出脱敏 JSON")
    sp.set_defaults(func=command_check)

    sp = sub.add_parser("start", help="启动设备端 QQ Agent")
    sp.set_defaults(func=lambda base, args: command_agent(base, "start"))

    sp = sub.add_parser("stop", help="停止设备端 QQ Agent")
    sp.set_defaults(func=lambda base, args: command_agent(base, "stop"))

    sp = sub.add_parser("restart", help="重启设备端 QQ Agent（会刷新配对码）")
    sp.set_defaults(func=lambda base, args: command_agent(base, "restart"))

    sp = sub.add_parser("autostart", help="开关设备端 Agent 的开机自启")
    sp.add_argument("value", choices=["on", "off"], help="on / off")
    sp.set_defaults(func=lambda base, args: command_autostart(base, args.value))

    sp = sub.add_parser("open", help="输出浏览器配置页地址")
    sp.set_defaults(func=lambda base, args: command_open(base))

    sp = sub.add_parser("config", help="保存配置；Secret/API Key 只从环境变量读取")
    sp.add_argument("--app-id", help="QQ AppID")
    sp.add_argument("--client-secret-env", metavar="ENV", help="环境变量名；值为 QQ Client Secret")
    sp.add_argument("--llm-api-key-env", metavar="ENV", help="环境变量名；值为 DeepSeek API Key")
    sp.add_argument("--llm-api-url", help="DeepSeek 等 OpenAI 兼容接口地址")
    sp.add_argument("--llm-model", help="模型，默认 deepseek-flash")
    sp.add_argument("--memory-max", type=int, help="记忆上限 0–100")
    sp.add_argument("--restart", action="store_true", help="保存后重启 Agent")
    sp.set_defaults(func=command_config)

    return p


def main() -> int:
    args = build_parser().parse_args()
    try:
        base = resolve_base(args.base)
        return int(args.func(base, args) or 0)
    except RuntimeError as exc:
        print("错误: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
