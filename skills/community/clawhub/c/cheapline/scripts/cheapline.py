#!/usr/bin/env python3
"""Zero-dependency CLI for the Cheapline relay."""

from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_PULL_SLICE_SEC = 25
DEFAULT_SERVER = "https://cheapline.thoughtdom.com"
CONFIG_ENV = "CHEAPLINE_CONFIG"
SERVER_ENV = "CHEAPLINE_SERVER"


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def config_path() -> Path:
    override = os.environ.get(CONFIG_ENV)
    return Path(override).expanduser() if override else Path.home() / ".cheapline" / "config.json"


def load_config() -> dict[str, Any]:
    path = config_path()
    data = json.loads(path.read_text("utf-8")) if path.exists() else {}
    data.setdefault("host_id", None)
    data.setdefault("default_device", None)
    data.setdefault("devices", {})
    data.setdefault("sessions", {})
    return data


def save_config(cfg: dict[str, Any]) -> None:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".config.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
        if os.name != "nt":
            os.chmod(tmp_name, 0o600)
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


class ApiError(Exception):
    def __init__(self, status: int, message: str, error_code: str | None = None, payload: Any = None):
        super().__init__(message)
        self.status = status
        self.error_code = error_code
        self.payload = payload


def request_json(
    method: str,
    url: str,
    *,
    token: str | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any]:
    headers = {"Accept": "application/json", "User-Agent": "cheapline-cli/2"}
    data: bytes | None = None
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return (resp.status, None) if resp.status == 204 or not raw else (resp.status, json.loads(raw.decode("utf-8")))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace").strip()
        payload = None
        error_code = None
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                payload = parsed
                if isinstance(parsed.get("error"), str):
                    error_code = parsed["error"]
        except ValueError:
            pass
        raise ApiError(e.code, error_code or raw or f"HTTP {e.code}", error_code, payload) from None


def resolve_device(cfg: dict[str, Any], target: str | None = None, session_id: str | None = None) -> tuple[str, dict[str, Any]]:
    devices: dict[str, dict[str, Any]] = cfg["devices"]
    if not devices:
        raise SystemExit("Not paired yet. Ask the user for a pairing code and run `open --code <code>`.")

    if session_id and not target:
        mapped = cfg["sessions"].get(session_id)
        dev_id = mapped["device_id"] if isinstance(mapped, dict) else mapped
        if dev_id in devices:
            return dev_id, devices[dev_id]

    if not target:
        dev_id = cfg.get("default_device")
        if dev_id in devices:
            return dev_id, devices[dev_id]
        raise SystemExit("No default device configured. Pass --to <device_id>.")

    needle = target.strip()
    if needle in devices:
        return needle, devices[needle]
    matches = [(k, v) for k, v in devices.items() if str(v.get("name", "")).strip().lower() == needle.lower()]
    if len(matches) == 1:
        return matches[0]
    choices = ", ".join(f"{k} ({v.get('name') or 'unnamed'})" for k, v in devices.items())
    raise SystemExit(f"Ambiguous or unknown device '{needle}'. Choose --to <device_id> from: {choices}")


def ack_messages(server: str, token: str, ids: list[str]) -> None:
    if not ids:
        return
    try:
        request_json("POST", f"{server}/v1/agent/ack", token=token, body={"ids": ids}, timeout=10.0)
    except Exception as e:
        print(f"Warning: ack failed ({e})", file=sys.stderr)


def cmd_status(_args: argparse.Namespace) -> int:
    cfg = load_config()
    devices: dict[str, dict[str, Any]] = cfg["devices"]
    default_id = cfg.get("default_device")
    sessions: list[dict[str, Any]] = []
    seen_servers: set[str] = set()
    errors: list[dict[str, str]] = []

    for dev_id, info in devices.items():
        server = str(info.get("server", "")).rstrip("/")
        if not server or server in seen_servers:
            continue
        seen_servers.add(server)
        try:
            _, res = request_json("GET", f"{server}/v1/agent/sessions", token=info["client_key"], timeout=8.0)
            sessions.extend(res.get("sessions") or [])
        except Exception as e:
            errors.append({"device_id": dev_id, "error": str(e)})

    out: dict[str, Any] = {
        "paired": bool(devices),
        "default_device": default_id,
        "devices": [
            {"device_id": k, "name": v.get("name"), "default": k == default_id, "server": v.get("server")}
            for k, v in devices.items()
        ],
        "sessions": sessions,
    }
    if errors:
        out["sync_errors"] = errors
    print(json.dumps(out, ensure_ascii=False))
    return 0


def cmd_open(args: argparse.Namespace) -> int:
    cfg = load_config()
    paired_now = False
    if args.code:
        server = (args.server or os.environ.get(SERVER_ENV) or DEFAULT_SERVER).rstrip("/")
        host_id = cfg.get("host_id") or f"hst_{secrets.token_hex(12)}"
        cfg["host_id"] = host_id
        _, pair = request_json(
            "POST",
            f"{server}/v1/pair",
            body={"code": args.code.strip(), "label": (socket.gethostname() or "Agent")[:80], "host_id": host_id},
        )
        dev_id = pair["device_id"]
        dev = {
            "name": pair.get("device_name", "My Phone"),
            "server": server,
            "client_id": pair["client_id"],
            "client_key": pair["client_key"],
        }
        cfg["devices"][dev_id] = dev
        # 防串台：仅首次配对或显式 --default 覆盖默认设备。
        if args.set_default or cfg.get("default_device") not in cfg["devices"]:
            cfg["default_device"] = dev_id
        paired_now = True
    else:
        dev_id, dev = resolve_device(cfg, target=args.to)
        if args.set_default:
            cfg["default_device"] = dev_id

    message = sys.stdin.read() if args.stdin else (args.message or "")
    body: dict[str, Any] = {
        "agent_name": args.agent or "Agent",
        "session_title": args.title or "",
        "progress": bool(args.progress),
        "reuse_agent": bool(args.reuse_agent),
    }
    if message.strip():
        body["message"] = message

    _, res = request_json("POST", f"{dev['server']}/v1/agent/open", token=dev["client_key"], body=body)
    cfg["sessions"][res["session_id"]] = dev_id
    save_config(cfg)

    out: dict[str, Any] = {
        "ok": True,
        "session_id": res["session_id"],
        "device_id": dev_id,
        "device_name": dev.get("name"),
        "agent_name": res["agent_name"],
        "host_label": res.get("host_label"),
        "phone_online": res.get("phone_online"),
    }
    if paired_now:
        out["paired"] = True
        out["is_default_device"] = cfg.get("default_device") == dev_id
    if res.get("message_id"):
        out["message_id"] = res["message_id"]
    if res.get("renamed_from"):
        out["renamed_from"] = res["renamed_from"]
        out["note"] = (
            f"Name '{res['renamed_from']}' is active on this host; assigned '{res['agent_name']}'. "
            f"Reuse '{res['agent_name']}' for this conversation."
        )
    print(json.dumps(out, ensure_ascii=False))
    return 0


def _listen_loop(cfg: dict[str, Any], session_id: str, timeout_sec: float, rearm_hint: bool) -> int:
    _, dev = resolve_device(cfg, session_id=session_id)
    server, token = dev["server"], dev["client_key"]
    deadline = time.monotonic() + timeout_sec if timeout_sec > 0 else None
    backoff = 2.0

    while True:
        slice_sec = float(DEFAULT_PULL_SLICE_SEC)
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                print(f"Timed out waiting on {session_id}.", file=sys.stderr)
                return 124
            slice_sec = min(slice_sec, remaining)

        query = urllib.parse.urlencode({"session_id": session_id, "timeout": f"{slice_sec:.2f}"})
        try:
            status, data = request_json("GET", f"{server}/v1/agent/pull?{query}", token=token, timeout=slice_sec + 15.0)
            backoff = 2.0
        except ApiError as e:
            if e.status in (401, 403, 404, 410):
                raise
            time.sleep(backoff)
            backoff = min(backoff * 2.0, 15.0)
            continue
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(backoff)
            backoff = min(backoff * 2.0, 15.0)
            continue

        messages = (data or {}).get("messages") or [] if status != 204 else []
        if not messages:
            continue

        # 先刷盘交付 stdout，再 ACK 删除服务端暂存，避免崩溃丢消息。
        print("\n\n".join(m["content"] for m in messages), flush=True)
        if rearm_hint:
            print(
                f"\n[cheapline session={session_id}] Start background `listen {session_id}` first before working if your runtime supports background notifications.",
                flush=True,
            )
        ack_messages(server, token, [m["id"] for m in messages if m.get("id")])
        return 0


def cmd_send(args: argparse.Namespace) -> int:
    if args.progress and args.wait:
        raise SystemExit("--progress and --wait cannot be used together.")
    content = sys.stdin.read() if args.stdin else (args.message or "")
    if not content.strip():
        raise SystemExit("Provide a message argument or pass --stdin.")

    cfg = load_config()
    _, dev = resolve_device(cfg, session_id=args.session_id)
    _, res = request_json(
        "POST",
        f"{dev['server']}/v1/agent/send",
        token=dev["client_key"],
        body={
            "session_id": args.session_id,
            "content": content,
            "progress": bool(args.progress),
            "expect_listen": bool(args.wait),
        },
    )
    if args.wait:
        return _listen_loop(cfg, args.session_id, args.timeout, rearm_hint=False)

    print(json.dumps(res, ensure_ascii=False), flush=True)
    unread = res.get("unread_messages") or []
    if unread:
        ack_messages(dev["server"], dev["client_key"], [m["id"] for m in unread if m.get("id")])
    return 0


def cmd_listen(args: argparse.Namespace) -> int:
    return _listen_loop(load_config(), args.session_id, args.timeout, rearm_hint=True)


def cmd_close(args: argparse.Namespace) -> int:
    message = (sys.stdin.read() if args.stdin else (args.message or "")).strip()
    cfg = load_config()
    _, dev = resolve_device(cfg, session_id=args.session_id)
    body: dict[str, Any] = {"session_id": args.session_id, "force": bool(args.force)}
    if message:
        body["message"] = message

    try:
        _, res = request_json("POST", f"{dev['server']}/v1/agent/close", token=dev["client_key"], body=body)
    except ApiError as e:
        if e.status == 409 and e.error_code == "unread_messages":
            print(json.dumps(e.payload, ensure_ascii=False), flush=True)
            print(
                "Unread user messages arrived before closing; handle them or re-run with --force.",
                file=sys.stderr,
            )
            return 4
        raise

    if cfg["sessions"].pop(args.session_id, None) is not None:
        save_config(cfg)
    print(json.dumps(res, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cheapline", description="Cheapline CLI for coding agents")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show paired devices and active sessions").set_defaults(func=cmd_status)

    so = sub.add_parser("open", help="Open a session (pass --code to pair in the same step)")
    so.add_argument("message", nargs="?")
    so.add_argument("--code", help="One-time pair code from the app")
    so.add_argument("--server", help=f"Relay URL when pairing (default: ${SERVER_ENV} or {DEFAULT_SERVER})")
    so.add_argument("--to", help="Target paired device name or device_id")
    so.add_argument("--default", dest="set_default", action="store_true", help="Set as default device")
    so.add_argument("--agent", help="Agent platform name")
    so.add_argument("--reuse-agent", action="store_true", help="Reuse assigned agent name without incrementing")
    so.add_argument("--title", help="Short conversation title")
    so.add_argument("--progress", action="store_true", help="Mark initial message as in-progress work")
    so.add_argument("--stdin", action="store_true")
    so.set_defaults(func=cmd_open)

    snd = sub.add_parser("send", help="Send a message on an open session")
    snd.add_argument("session_id")
    snd.add_argument("message", nargs="?")
    snd.add_argument("--stdin", action="store_true")
    snd.add_argument("--progress", action="store_true", help="Report progress (keeps working state)")
    snd.add_argument("--wait", action="store_true", help="Block after sending until user replies")
    snd.add_argument("--timeout", type=float, default=0.0)
    snd.set_defaults(func=cmd_send)

    sl = sub.add_parser("listen", help="Wait for user reply on an open session")
    sl.add_argument("session_id")
    sl.add_argument("--timeout", type=float, default=0.0)
    sl.set_defaults(func=cmd_listen)

    sc = sub.add_parser("close", help="End a session and release its agent name")
    sc.add_argument("session_id")
    sc.add_argument("message", nargs="?")
    sc.add_argument("--stdin", action="store_true")
    sc.add_argument("--force", action="store_true", help="Close even if unread user messages exist")
    sc.set_defaults(func=cmd_close)

    return p


def main() -> int:
    _configure_stdio()
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except ApiError as e:
        sid = getattr(args, "session_id", None)
        if e.status in (401, 403):
            print("Authorization invalid or revoked. Re-pair via `open --code <code>`.", file=sys.stderr)
            return 2
        if e.status == 410 and e.error_code != "pair_code_invalid_or_expired":
            if sid:
                cfg = load_config()
                if cfg["sessions"].pop(sid, None) is not None:
                    save_config(cfg)
            print(f"Session {sid or ''} is closed. Stop listening on it.".strip(), file=sys.stderr)
            return 3
        print(f"API error ({e.status}): {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
