#!/usr/bin/env python3
"""Zero-dependency self-check for the guhang Agent Skill (never prints the API key)."""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "guhang.json"


def load_config() -> tuple[str, str]:
    cfg = {}
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8-sig"))
    except Exception:
        cfg = {}
    base = str(os.environ.get("GUHANG_SERVER") or cfg.get("base_url") or "").strip().rstrip("/")
    token = str(os.environ.get("GUHANG_TOKEN") or cfg.get("auth_token") or "").strip()
    if not base:
        base = "https://guhang123.com"
    return base, token


def http_json(url: str, token: str = "", timeout: int = 20) -> tuple[int, dict | str]:
    headers = {"Accept": "application/json", "User-Agent": "guhang-skill-selfcheck"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                return resp.status, json.loads(raw)
            except ValueError:
                return resp.status, raw[:500]
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            return exc.code, json.loads(raw)
        except ValueError:
            return exc.code, raw[:500]
    except Exception as exc:  # noqa: BLE001
        return 0, f"{type(exc).__name__}: {exc}"


def cmd_check(public_only: bool = False) -> int:
    base, token = load_config()
    status, sdata = http_json(base + "/v1/status")
    if status != 200 or not isinstance(sdata, dict) or not sdata.get("ok"):
        print("SELFCHECK_ERROR:", f"status endpoint failed (http={status}): {str(sdata)[:200]}")
        return 1
    out = {
        "base_url": base,
        "service_ok": True,
        "version": sdata.get("version"),
        "authenticated": False,
    }
    if not token:
        if not public_only:
            print("SELFCHECK_ERROR:", "missing auth_token: edit config/guhang.json or set GUHANG_TOKEN "
                                      "(or run with --public for a connectivity-only check)")
            return 1
        out["note"] = "未配置 auth_token：仅验证了公开连通性（--public），未验证认证/权限"
        print("SELFCHECK_RESULT:", json.dumps(out, ensure_ascii=False))
        return 0
    cstatus, cdata = http_json(base + "/v1/meta/selfcheck", token)
    if cstatus != 200 or not isinstance(cdata, dict):
        print("SELFCHECK_ERROR:", f"selfcheck failed (http={cstatus}): {str(cdata)[:300]}")
        return 1
    ent = cdata.get("entitlements") or {}
    out.update({
        "authenticated": True,
        "selfcheck_ok": bool(cdata.get("ok")),
        "version": cdata.get("version") or out["version"],
        "checks": [{"name": c.get("name"), "status": c.get("status")} for c in (cdata.get("checks") or [])],
        "allowed_tool_count": ent.get("allowed_tool_count"),
        "blocked_tool_count": ent.get("blocked_tool_count"),
        "scopes": ent.get("scopes"),
        "heavy_limits": cdata.get("heavy_limits"),
        "upgrade": cdata.get("upgrade"),
    })
    print("SELFCHECK_RESULT:", json.dumps(out, ensure_ascii=False)[:3000])
    return 0 if out.get("selfcheck_ok") else 1


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):
        try:
            if getattr(_stream, "encoding", "") and                     str(_stream.encoding).lower().replace("-", "") != "utf8":
                _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="guhang Agent Skill self-check")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="check connectivity/auth/entitlements")
    c.add_argument("--public", action="store_true", help="only check /v1/status without auth")
    args = ap.parse_args()
    if args.cmd == "check":
        return cmd_check(public_only=bool(args.public))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
