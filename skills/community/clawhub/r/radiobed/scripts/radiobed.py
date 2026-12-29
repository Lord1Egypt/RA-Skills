#!/usr/bin/env python3
"""Zero-dependency CLI for the Radiobed mobile relay."""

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
DEFAULT_SERVER = "https://radiobed.thoughtdom.com"
CONFIG_ENV = "RADIOBED_CONFIG"
SERVER_ENV = "RADIOBED_SERVER"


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
    if override:
        return Path(override).expanduser()
    return Path.home() / ".radiobed" / "config.json"


def load_config() -> dict[str, Any]:
    path = config_path()
    if not path.exists():
        return {"host_id": None, "default_device": None, "devices": {}, "sessions": {}}
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("host_id", None)
    data.setdefault("default_device", None)
    data.setdefault("devices", {})
    data.setdefault("sessions", {})
    return data


def ensure_host_id(cfg: dict[str, Any]) -> str:
    host_id = cfg.get("host_id")
    if isinstance(host_id, str) and host_id.strip():
        return host_id.strip()
    host_id = f"hst_{secrets.token_hex(12)}"
    cfg["host_id"] = host_id
    return host_id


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
    def __init__(self, status: int, message: str, error_code: str | None = None):
        super().__init__(message)
        self.status = status
        self.error_code = error_code


def request_json(
    method: str,
    url: str,
    *,
    token: str | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> tuple[int, Any]:
    headers = {"Accept": "application/json", "User-Agent": "radiobed-cli/1"}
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
            if resp.status == 204 or not raw:
                return resp.status, None
            return resp.status, json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read()
        detail = raw.decode("utf-8", errors="replace").strip()
        error_code: str | None = None
        try:
            parsed = json.loads(detail)
            err = parsed.get("error")
            if isinstance(err, str) and err:
                error_code = err
                detail = err
        except (ValueError, AttributeError):
            pass
        raise ApiError(e.code, detail or f"HTTP {e.code}", error_code=error_code) from None


def resolve_device(
    cfg: dict[str, Any],
    device_id: str | None = None,
    session_id: str | None = None,
) -> tuple[str, dict[str, Any]]:
    devices = cfg.get("devices") or {}
    if not device_id and session_id:
        sess = (cfg.get("sessions") or {}).get(session_id)
        if isinstance(sess, dict):
            device_id = sess.get("device_id")
    if not device_id:
        device_id = cfg.get("default_device")
    if not device_id or device_id not in devices:
        raise SystemExit(
            "Not paired with any Radiobed phone yet. Ask the user to copy a pairing prompt from the app."
        )
    return device_id, devices[device_id]


def read_message_arg(positional: str | None, use_stdin: bool) -> str:
    if use_stdin:
        content = sys.stdin.read()
    elif positional is not None:
        content = positional
    else:
        raise SystemExit("Provide a message argument or pass --stdin.")
    if not content.strip():
        raise SystemExit("Message content cannot be empty.")
    return content


def cmd_pair(args: argparse.Namespace) -> int:
    server = (args.server or os.environ.get(SERVER_ENV) or DEFAULT_SERVER).rstrip("/")
    label = (args.label or socket.gethostname() or "Agent").strip()[:80]
    cfg = load_config()
    host_id = ensure_host_id(cfg)
    _, res = request_json(
        "POST",
        f"{server}/v1/pair",
        body={"code": args.code.strip(), "label": label, "host_id": host_id},
        timeout=15.0,
    )
    device_id = res["device_id"]
    device_name = res.get("device_name", "My Phone")
    client_id = res["client_id"]
    client_key = res["client_key"]

    cfg["devices"][device_id] = {
        "name": device_name,
        "server": server,
        "client_id": client_id,
        "client_key": client_key,
    }
    cfg["default_device"] = device_id
    save_config(cfg)

    print(
        json.dumps(
            {
                "ok": True,
                "device_id": device_id,
                "device_name": device_name,
                "client_id": client_id,
                "server": server,
                "label": label,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    cfg = load_config()
    devices = cfg.get("devices") or {}
    out = {
        "paired": bool(devices),
        "default_device": cfg.get("default_device"),
        "devices": [
            {
                "device_id": dev_id,
                "name": info.get("name"),
                "server": info.get("server"),
                "client_id": info.get("client_id"),
            }
            for dev_id, info in devices.items()
        ],
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


def _send_message(
    cfg: dict[str, Any],
    session_id: str,
    content: str,
    *,
    device_id: str | None = None,
    title: str | None = None,
    agent: str | None = None,
    persist_meta: bool = True,
) -> dict[str, Any]:
    resolved_dev_id, dev = resolve_device(cfg, device_id=device_id, session_id=session_id)
    sess_meta = (cfg.get("sessions") or {}).get(session_id) or {}
    final_title = title or sess_meta.get("title")
    final_agent = agent or sess_meta.get("agent")

    if persist_meta and (final_title or final_agent or session_id not in cfg["sessions"]):
        cfg["sessions"][session_id] = {
            "device_id": resolved_dev_id,
            "title": final_title,
            "agent": final_agent,
        }
        save_config(cfg)

    payload: dict[str, Any] = {
        "session_id": session_id,
        "kind": "text",
        "content": content,
    }
    if final_agent:
        payload["agent_name"] = final_agent
    if final_title:
        payload["session_title"] = final_title

    _, res = request_json(
        "POST",
        f"{dev['server']}/v1/agent/send",
        token=dev["client_key"],
        body=payload,
        timeout=15.0,
    )
    return res


def cmd_open(args: argparse.Namespace) -> int:
    cfg = load_config()
    dev_id, _ = resolve_device(cfg, device_id=args.device)
    session_id = f"ses_{secrets.token_hex(6)}"
    cfg["sessions"][session_id] = {
        "device_id": dev_id,
        "title": args.title,
        "agent": args.agent,
    }
    save_config(cfg)

    result: dict[str, Any] = {
        "ok": True,
        "session_id": session_id,
        "device_id": dev_id,
    }
    if args.message:
        send_res = _send_message(
            cfg,
            session_id,
            args.message,
            device_id=dev_id,
            title=args.title,
            agent=args.agent,
            persist_meta=False,
        )
        result["message_id"] = send_res.get("id")
        result["phone_online"] = send_res.get("phone_online")

    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_send(args: argparse.Namespace) -> int:
    content = read_message_arg(args.message, args.stdin)
    cfg = load_config()
    res = _send_message(
        cfg,
        args.session_id,
        content,
        device_id=args.device,
        title=args.title,
        agent=args.agent,
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0


def _report_api_error(e: ApiError, *, session_id: str | None = None) -> int:
    if e.status in (401, 403):
        print(
            "Authorization revoked or invalid. Ask the user to copy a fresh pairing prompt "
            "from the Radiobed app and run pair.",
            file=sys.stderr,
        )
        return 2
    if e.status == 410:
        if e.error_code == "pair_code_invalid_or_expired":
            print(
                "Pairing code is invalid or expired. Ask the user to copy a fresh pairing prompt "
                "from the Radiobed app.",
                file=sys.stderr,
            )
            return 1
        target = f" {session_id}" if session_id else ""
        print(
            f"Session{target} is already closed; stop listening on it and open a new session if needed.",
            file=sys.stderr,
        )
        return 3
    print(f"API error ({e.status}): {e}", file=sys.stderr)
    return 1


def _listen_loop(
    cfg: dict[str, Any],
    session_id: str,
    *,
    device_id: str | None = None,
    timeout_sec: float = 0.0,
) -> int:
    _, dev = resolve_device(cfg, device_id=device_id, session_id=session_id)
    server = dev["server"]
    token = dev["client_key"]

    deadline = time.monotonic() + timeout_sec if timeout_sec > 0 else None
    backoff = 2.0

    while True:
        slice_sec = float(DEFAULT_PULL_SLICE_SEC)
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                print(
                    f"Timed out waiting for a reply on {session_id}. Re-run listen if you still expect a reply.",
                    file=sys.stderr,
                )
                return 124
            slice_sec = min(slice_sec, remaining)

        query = urllib.parse.urlencode(
            {"session_id": session_id, "timeout": f"{slice_sec:.2f}"}
        )
        url = f"{server}/v1/agent/pull?{query}"

        try:
            status, data = request_json(
                "GET",
                url,
                token=token,
                timeout=slice_sec + 15.0,
            )
            backoff = 2.0
        except ApiError as e:
            if e.status in (401, 403, 410):
                return _report_api_error(e, session_id=session_id)
            time.sleep(backoff)
            backoff = min(backoff * 2.0, 15.0)
            continue
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(backoff)
            backoff = min(backoff * 2.0, 15.0)
            continue

        if status == 204 or not data:
            continue

        messages = data.get("messages") or []
        if not messages:
            continue

        # 先交付给 stdout 并刷盘，再 ACK 删除服务端暂存，避免崩溃丢消息。
        if len(messages) == 1:
            print(messages[0]["content"], flush=True)
        else:
            print("\n\n".join(m["content"] for m in messages), flush=True)

        ids = [m["id"] for m in messages if m.get("id")]
        if ids:
            try:
                request_json(
                    "POST",
                    f"{server}/v1/agent/ack",
                    token=token,
                    body={"ids": ids},
                    timeout=10.0,
                )
            except Exception as e:
                print(f"Warning: ack failed ({e})", file=sys.stderr)
        return 0


def cmd_listen(args: argparse.Namespace) -> int:
    cfg = load_config()
    return _listen_loop(cfg, args.session_id, device_id=args.device, timeout_sec=args.timeout)


def cmd_ask(args: argparse.Namespace) -> int:
    content = read_message_arg(args.message, args.stdin)
    cfg = load_config()
    _send_message(
        cfg,
        args.session_id,
        content,
        device_id=args.device,
        title=args.title,
        agent=args.agent,
    )
    return _listen_loop(cfg, args.session_id, device_id=args.device, timeout_sec=args.timeout)


def cmd_close(args: argparse.Namespace) -> int:
    message = ""
    if args.stdin:
        message = sys.stdin.read().strip()
    elif args.message:
        message = args.message.strip()

    cfg = load_config()
    _, dev = resolve_device(cfg, device_id=args.device, session_id=args.session_id)
    sess_meta = (cfg.get("sessions") or {}).get(args.session_id) or {}

    payload: dict[str, Any] = {"session_id": args.session_id}
    if message:
        payload["message"] = message
    if sess_meta.get("agent"):
        payload["agent_name"] = sess_meta["agent"]
    if sess_meta.get("title"):
        payload["session_title"] = sess_meta["title"]

    _, res = request_json(
        "POST",
        f"{dev['server']}/v1/agent/close",
        token=dev["client_key"],
        body=payload,
        timeout=15.0,
    )

    if args.session_id in cfg.get("sessions", {}):
        del cfg["sessions"][args.session_id]
        save_config(cfg)

    print(json.dumps(res, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="radiobed", description="Radiobed CLI for coding agents")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("pair", help="Pair this machine with a Radiobed phone")
    sp.add_argument(
        "--server",
        help=f"Relay server base URL (default: ${SERVER_ENV} or {DEFAULT_SERVER})",
    )
    sp.add_argument("--code", required=True, help="One-time pair code from the phone")
    sp.add_argument("--label", help="Friendly label for this machine")
    sp.set_defaults(func=cmd_pair)

    ss = sub.add_parser("status", help="Show pairing status (no secrets printed)")
    ss.set_defaults(func=cmd_status)

    so = sub.add_parser("open", help="Create a new session_id for this conversation")
    so.add_argument("--title", help="Conversation title shown on phone")
    so.add_argument("--agent", help="Agent platform name (e.g. Claude Code, Cursor)")
    so.add_argument("--device", help="Target device_id (defaults to default_device)")
    so.add_argument("--message", help="Optional greeting to send immediately")
    so.set_defaults(func=cmd_open)

    snd = sub.add_parser("send", help="Send a message to the phone")
    snd.add_argument("session_id")
    snd.add_argument("message", nargs="?")
    snd.add_argument("--stdin", action="store_true", help="Read message body from stdin")
    snd.add_argument("--title")
    snd.add_argument("--agent")
    snd.add_argument("--device")
    snd.set_defaults(func=cmd_send)

    sl = sub.add_parser("listen", help="Wait for user reply on a session")
    sl.add_argument("session_id")
    sl.add_argument("--timeout", type=float, default=0.0, help="Seconds to wait (0 = forever)")
    sl.add_argument("--device")
    sl.set_defaults(func=cmd_listen)

    sa = sub.add_parser("ask", help="Send a message and wait for user reply")
    sa.add_argument("session_id")
    sa.add_argument("message", nargs="?")
    sa.add_argument("--stdin", action="store_true")
    sa.add_argument("--title")
    sa.add_argument("--agent")
    sa.add_argument("--timeout", type=float, default=0.0)
    sa.add_argument("--device")
    sa.set_defaults(func=cmd_ask)

    sc = sub.add_parser("close", help="End a session and lock replies on the phone")
    sc.add_argument("session_id")
    sc.add_argument("message", nargs="?", help="Optional closing message")
    sc.add_argument("--stdin", action="store_true")
    sc.add_argument("--device")
    sc.set_defaults(func=cmd_close)

    return p


def main() -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args()
    try:
        return args.func(args)
    except ApiError as e:
        return _report_api_error(e, session_id=getattr(args, "session_id", None))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
