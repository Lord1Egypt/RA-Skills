#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seedance 2.6 Video Generator — tokenra.io API client

Usage:
  python scripts/seedance26.py init [--api-key KEY]               # Configure the API key (required on first use; sign up and top up at https://tokenra.io/zh/ first)
  python scripts/seedance26.py price [options]                   # Live pricing and cost estimate (free)
  python scripts/seedance26.py generate [options]                # Text to video
  python scripts/seedance26.py animate --image URL [options]     # Image to video (first frame)
  python scripts/seedance26.py frames --first URL --last URL     # First and last frame video
  python scripts/seedance26.py reference --images ... [options]  # Reference to video (images / videos / audio)
  python scripts/seedance26.py edit --video URL --prompt ...     # Video editing
  python scripts/seedance26.py extend --video URL --prompt ...   # Video extension (continue past the end)
  python scripts/seedance26.py status TASK_ID [--wait] [-o out]  # Query a task / keep waiting and download

Environment variable:
  TOKENRA_API_KEY   overrides the key in ~/.tokenra/config.json

Dependencies: Python 3.8+ standard library only; no third-party packages needed.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

# ─── Constants ────────────────────────────────────────────────────────────────

SITE_URL         = "https://tokenra.io/zh/"
CONSOLE_URL      = "https://tokenra.io/dashboard/overview"
WALLET_URL       = "https://tokenra.io/wallet"
KEYS_URL         = "https://tokenra.io/keys"
API_BASE         = "https://tokenra.io/v1"
PRICING_URL      = "https://tokenra.io/api/pricing"
STATUS_URL       = "https://tokenra.io/api/status"
MODELS_URL       = f"{API_BASE}/models"
MODEL_ID         = "doubao-seedance-2-6-261215"

CONFIG_DIR       = Path.home() / ".tokenra"
CONFIG_FILE      = CONFIG_DIR / "config.json"

RESOLUTIONS      = ["720p", "1080p", "4k"]
RATIOS           = ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16", "adaptive"]
OUTPUT_FORMATS   = ["mp4", "mov"]

MIN_DURATION     = 4
MAX_DURATION     = 30
DEFAULT_DURATION = 5
DEFAULT_RATIO    = "16:9"
DEFAULT_RESOLUTION = "720p"

MAX_IMAGES       = 30
MAX_VIDEOS       = 10
MAX_AUDIOS       = 10

POLL_DELAYS      = [2, 5, 10, 15]   # poll interval (seconds), then a fixed 15 seconds
DEFAULT_TIMEOUT  = 1800             # maximum wait (seconds)
HTTP_TIMEOUT     = 60               # normal API request timeout (seconds)
SUBMIT_TIMEOUT   = 120
DOWNLOAD_TIMEOUT = 600

TERMINAL_OK      = {"SUCCESS"}
TERMINAL_FAIL    = {"FAILURE", "FAILED", "CANCELED", "CANCELLED"}

# ─── Credentials ──────────────────────────────────────────────────────────────

def _read_config() -> Dict:
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_config(data: Dict) -> None:
    CONFIG_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    CONFIG_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    try:
        CONFIG_FILE.chmod(0o600)   # POSIX only; Windows uses ACL
    except Exception:
        pass


def get_api_key(cli_key: Optional[str] = None) -> Optional[str]:
    """Priority: CLI --api-key argument > TOKENRA_API_KEY environment variable > ~/.tokenra/config.json"""
    if cli_key and cli_key.strip():
        return cli_key.strip()
    env = os.environ.get("TOKENRA_API_KEY", "").strip()
    if env:
        return env
    key = _read_config().get("api_key")
    if isinstance(key, str) and key.strip():
        return key.strip()
    return None


def require_api_key(cli_key: Optional[str] = None) -> str:
    key = get_api_key(cli_key)
    if not key:
        print(
            "Error: tokenra.io API key is not configured.\n\n"
            "This skill uses the paid tokenra.io video API. You must top up first: videos can only be generated once the account has a balance.\n"
            "Follow these steps:\n"
            f"  1. Sign up / sign in: open {SITE_URL} and click Sign up (or Sign in if you already have an account)\n"
            f"  2. Top up: open the console {CONSOLE_URL} and use the \"Wallet\" page in the left menu (minimum $10) - you can only use the API after topping up\n"
            f"  3. Get an API key: open \"API Keys\" in the console's left menu ({KEYS_URL}), click \"Create API Key\", and copy the key that starts with sk-\n"
            "  4. Paste it into your own agent: paste the key into your agent chat (e.g. WorkBuddy, Claude Code, Codex) and let the agent run:\n"
            "       python scripts/seedance26.py init --api-key sk-...\n"
            "     Or run python scripts/seedance26.py init yourself and paste the key at the prompt.\n\n"
            "You can also set the TOKENRA_API_KEY environment variable:\n"
            "  set TOKENRA_API_KEY=sk-...        (Windows CMD)\n"
            "  $env:TOKENRA_API_KEY='sk-...'     (PowerShell)\n"
            "  export TOKENRA_API_KEY=sk-...     (macOS / Linux)",
            file=sys.stderr,
        )
        sys.exit(2)
    return key


# ─── HTTP and error handling ──────────────────────────────────────────────────

class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message


def _extract_error(status: int, raw: str) -> ApiError:
    code, message = "", (raw or "").strip()[:500]
    try:
        obj = json.loads(raw)
    except Exception:
        obj = None
    if isinstance(obj, dict):
        err = obj.get("error")
        if isinstance(err, dict) and err.get("message"):
            code = str(err.get("code") or "")
            message = str(err["message"])
        elif obj.get("message"):
            code = str(obj.get("code") or "")
            message = str(obj["message"])
    return ApiError(status, code, message or f"HTTP {status}")


def http_json(
    method: str,
    url: str,
    api_key: Optional[str] = None,
    body: Optional[Dict] = None,
    timeout: int = HTTP_TIMEOUT,
) -> Dict:
    data = None
    headers = {"Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        raise _extract_error(exc.code, raw) from None
    except urllib.error.URLError as exc:
        raise ApiError(0, "network_error", str(exc.reason)) from None
    except Exception as exc:
        raise ApiError(0, "network_error", str(exc)) from None


def report_api_error(err: ApiError) -> None:
    if err.status == 0:
        print(f"Network error: {err.message}\nCheck your connection and try again.", file=sys.stderr)
        return
    low = err.message.lower()
    code_low = err.code.lower()
    if err.code == "task_not_exist" or "task_not_exist" in low:
        tip = "Task not found: check that the task ID is correct and was submitted with a key from the same account."
    elif err.status == 400:
        tip = (
            "Invalid request parameters, or the content was blocked by the upstream. Common causes: "
            "resolution only supports 720p / 1080p / 4k; duration must be 4-30 seconds or auto; "
            "media count, duration, or format requirements not met. "
            "Adjust per the error message above and submit again."
        )
    elif err.status == 401:
        tip = (
            "The API key is invalid or expired. Create a new key on the console's API Keys page (https://tokenra.io/keys), "
            "then run `python scripts/seedance26.py init --api-key sk-...` to configure it again."
        )
    elif err.status == 403:
        if "quota" in code_low or "quota" in low or "\u989d\u5ea6" in err.message or "\u4f59\u989d" in err.message or "balance" in low:
            tip = (
                "Insufficient account balance; this request was not charged. tokenra.io requires a top-up before use: "
                "sign in at https://tokenra.io/zh/, open the console at https://tokenra.io/dashboard/overview, "
                "top up on the \"Wallet\" page, and try again."
            )
        else:
            tip = "Permission denied: check whether the key is disabled, whether the group has access to this model, and whether the account status is normal."
    elif err.status == 404:
        tip = f"Endpoint or task not found: check that the model ID is {MODEL_ID} and the task ID is correct."
    elif err.status == 429:
        tip = "Too many requests, or the group's upstream load is saturated. Please retry later."
    elif err.status >= 500:
        tip = "Service temporarily unavailable. Please retry later."
    else:
        tip = f"HTTP {err.status}"
    code_part = f", {err.code}" if err.code else ""
    print(f"API error (HTTP {err.status}{code_part}): {err.message}\nHint: {tip}", file=sys.stderr)


# ─── Argument validation ──────────────────────────────────────────────────────

def _parse_duration(value: Any, flag: str = "--duration") -> int:
    """Return -1 (auto, the model decides the duration) or an integer number of seconds from 4 to 30."""
    text = str(value).strip().lower()
    if text in ("auto", "smart", "-1"):
        return -1
    try:
        n = int(text)
    except ValueError:
        print(f"Error: {flag} needs a whole number of seconds from {MIN_DURATION} to {MAX_DURATION}, or auto. Got: {value}", file=sys.stderr)
        sys.exit(1)
    if n < MIN_DURATION or n > MAX_DURATION:
        print(f"Error: {flag} must be between {MIN_DURATION} and {MAX_DURATION} seconds, or auto. Got: {value}", file=sys.stderr)
        sys.exit(1)
    return n


def _media_url(value: str, flag: str) -> str:
    v = (value or "").strip()
    if v.lower().startswith(("http://", "https://")):
        return v
    print(
        f"Error: {flag} needs a publicly accessible http(s) URL. Got: {v}\n"
        "tokenra.io's video API does not accept local files or base64; upload the media to a publicly accessible address "
        "(object storage, image host, CDN, etc.) first, then pass the link.",
        file=sys.stderr,
    )
    sys.exit(1)


def _limit(count: int, limit: int, label: str) -> None:
    if count > limit:
        print(f"Error: too many {label}: at most {limit} allowed, got {count}.", file=sys.stderr)
        sys.exit(1)


def _require_prompt(args, what: str) -> str:
    prompt = (getattr(args, "prompt", None) or "").strip()
    if not prompt:
        print(
            f"Error: {what} needs a scene description via --prompt. The tokenra.io Seedance 2.6 API requires a prompt on every request.",
            file=sys.stderr,
        )
        sys.exit(1)
    return prompt


# ─── Submission and polling ───────────────────────────────────────────────────

def _status_use_hint(task_id: str, output: Optional[str]) -> str:
    out = f" --output {output}" if output else ""
    return f"  python scripts/seedance26.py status {task_id} --wait{out}"


def _duration_text(duration: Optional[int]) -> str:
    if duration == -1:
        return "auto duration (decided by the model)"
    if duration is None:
        return "duration follows the source video"
    return f"{duration}s"


def _run_submit(args, body: Dict) -> None:
    if getattr(args, "dry_run", False):
        print(json.dumps(body, ensure_ascii=False, indent=2))
        print("\n(--dry-run: shows the request that would be submitted; nothing was called and nothing was charged.)", file=sys.stderr)
        return

    api_key = require_api_key(getattr(args, "api_key", None))

    prompt = str(body.get("prompt", ""))
    if prompt:
        preview = prompt[:60] + ("…" if len(prompt) > 60 else "")
        print(f"Submitting: {preview}", file=sys.stderr)
    spec = [str(body.get("resolution")), _duration_text(body.get("duration"))]
    if body.get("ratio"):
        spec.append(f"ratio {body['ratio']}")
    print("  Spec: " + " · ".join(spec), file=sys.stderr)

    try:
        resp = http_json("POST", f"{API_BASE}/video/generations", api_key=api_key, body=body, timeout=SUBMIT_TIMEOUT)
    except ApiError as exc:
        report_api_error(exc)
        sys.exit(1)

    task_id = str(resp.get("task_id") or resp.get("id") or "").strip()
    if not task_id:
        print(f"Error: the submit response has no task ID: {json.dumps(resp, ensure_ascii=False)[:300]}", file=sys.stderr)
        sys.exit(1)

    print(f"Task submitted: {task_id}", file=sys.stderr)

    if getattr(args, "no_wait", False):
        print(f"Task submitted: {task_id}")
        print(f"Continue later and download with:\n{_status_use_hint(task_id, getattr(args, 'output', None))}", file=sys.stderr)
        return

    _follow(args, api_key, task_id, initial_delay=POLL_DELAYS[0])


def _fetch_task(api_key: str, task_id: str) -> Dict:
    try:
        resp = http_json("GET", f"{API_BASE}/video/generations/{task_id}", api_key=api_key, timeout=HTTP_TIMEOUT)
    except ApiError as exc:
        report_api_error(exc)
        sys.exit(1)
    dto = resp.get("data") if isinstance(resp, dict) else None
    if not isinstance(dto, dict):
        print(f"Error: unexpected task query response: {json.dumps(resp, ensure_ascii=False)[:300]}", file=sys.stderr)
        sys.exit(1)
    return dto


def _follow(args, api_key: str, task_id: str, initial_delay: float) -> None:
    """Poll the task until it completes, fails, or times out. Download and print the result on completion; exit with status code 3 on timeout."""
    timeout = float(getattr(args, "timeout", DEFAULT_TIMEOUT) or 0)
    deadline = time.monotonic() + timeout
    delay_index = 0
    last_line = ""
    dto: Optional[Dict] = None

    if initial_delay > 0:
        time.sleep(min(initial_delay, max(0.0, deadline - time.monotonic())))

    try:
        while True:
            dto = _fetch_task(api_key, task_id)
            status = str(dto.get("status") or "").upper()
            progress = str(dto.get("progress") or "")
            line = f"  Status: {status}" + (f" ({progress})" if progress else "")
            if line != last_line:
                print(line, file=sys.stderr)
                last_line = line

            if status in TERMINAL_OK:
                _deliver(args, task_id, dto)
                return
            if status in TERMINAL_FAIL:
                _report_failure(task_id, dto)
                sys.exit(1)

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            wait = POLL_DELAYS[min(delay_index, len(POLL_DELAYS) - 1)]
            delay_index += 1
            time.sleep(min(wait, remaining))
    except KeyboardInterrupt:
        print(f"\nStopped waiting; the task is still running: {task_id}", file=sys.stderr)
        print(f"Continue later with:\n{_status_use_hint(task_id, getattr(args, 'output', None))}", file=sys.stderr)
        sys.exit(3)

    status = str((dto or {}).get("status") or "UNKNOWN")
    progress = str((dto or {}).get("progress") or "")
    print(f"\nTimed out after {int(timeout)} seconds; the task is still being processed.", file=sys.stderr)
    print(f"Task ID: {task_id}", file=sys.stderr)
    print(f"Current status: {status}" + (f" ({progress})" if progress else ""), file=sys.stderr)
    print(f"Continue later and download with:\n{_status_use_hint(task_id, getattr(args, 'output', None))}", file=sys.stderr)
    sys.exit(3)


def _num(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _upstream_task_data(dto: Dict) -> Dict:
    """The data.data field of the query response is the raw upstream task response: {"code": 200, "data": {...}}."""
    raw = dto.get("data")
    if isinstance(raw, list):
        raw = raw[0] if raw and isinstance(raw[0], dict) else {}
    if not isinstance(raw, dict):
        return {}
    inner = raw.get("data")
    if isinstance(inner, list):
        inner = inner[0] if inner and isinstance(inner[0], dict) else {}
    return inner if isinstance(inner, dict) else {}


def _video_url_from_item(item: Any) -> str:
    if not isinstance(item, dict):
        return ""
    url = item.get("url")
    if isinstance(url, list):
        url = url[0] if url else ""
    return str(url or "").strip()


def _result_urls(dto: Dict) -> Tuple[str, str]:
    """Return (video URL, last-frame image URL) from the query result."""
    inner = _upstream_task_data(dto)
    result = inner.get("result") if isinstance(inner.get("result"), dict) else {}
    videos = result.get("videos") if isinstance(result.get("videos"), list) else []
    images = result.get("images") if isinstance(result.get("images"), list) else []
    url = str(dto.get("result_url") or "").strip()
    if not url:
        for item in list(videos) + list(images):
            url = _video_url_from_item(item)
            if url:
                break
    last_frame = str(result.get("last_frame_url") or "").strip()
    return url, last_frame


def _usage_tokens(dto: Dict) -> int:
    """Take the upstream settlement completion_tokens (fall back to total_tokens when absent)."""
    inner = _upstream_task_data(dto)
    usage = inner.get("usage") if isinstance(inner.get("usage"), dict) else {}
    completion = int(_num(usage.get("completion_tokens")))
    total = int(_num(usage.get("total_tokens")))
    return completion or total


def _report_failure(task_id: str, dto: Dict) -> None:
    reason = str(dto.get("fail_reason") or "").strip()
    if not reason:
        inner = _upstream_task_data(dto)
        err = inner.get("error") if isinstance(inner.get("error"), dict) else {}
        reason = str(err.get("message") or "").strip()
    print(f"Task failed: {task_id}", file=sys.stderr)
    print(f"  Reason: {reason}" if reason else "  Reason: the upstream gave no reason", file=sys.stderr)
    print("Hint: failed tasks are not retried automatically, and the quota pre-charged at submission is refunded. Explain the reason to the user in plain language, fix the problem, then decide whether to resubmit.", file=sys.stderr)


def _download(url: str, output: str) -> None:
    out = Path(output)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        print(f"Error: cannot create the output directory: {exc}", file=sys.stderr)
        sys.exit(1)
    tmp = out.with_name(out.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "seedance26-skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT) as resp, open(tmp, "wb") as fh:
            shutil.copyfileobj(resp, fh, length=64 * 1024)
        os.replace(tmp, out)
    except Exception as exc:
        try:
            if tmp.exists():
                tmp.unlink()
        except Exception:
            pass
        print(f"Error: failed to download the video: {exc}\nThe result link is temporary; download it manually soon: {url}", file=sys.stderr)
        sys.exit(1)


def _deliver(args, task_id: str, dto: Dict) -> None:
    result_url, last_frame_url = _result_urls(dto)
    tokens = _usage_tokens(dto)

    print(f"✓ Task complete: {task_id}", file=sys.stderr)
    if tokens:
        print(f"  Actual usage: {tokens:,} tokens", file=sys.stderr)
    if last_frame_url:
        print(f"  Last-frame image: {last_frame_url}", file=sys.stderr)

    if not result_url:
        print("Error: the task completed, but the result has no video URL.", file=sys.stderr)
        sys.exit(1)

    out = getattr(args, "output", None)
    if out:
        _download(result_url, out)
        size_kb = Path(out).stat().st_size / 1024
        print(f"✓ Saved: {out} ({size_kb:.0f} KB)")
    else:
        print(f"✓ Done: {result_url}")

    lf_out = getattr(args, "last_frame_output", None)
    if lf_out and last_frame_url:
        _download(last_frame_url, lf_out)
        size_kb = Path(lf_out).stat().st_size / 1024
        print(f"✓ Last frame saved: {lf_out} ({size_kb:.0f} KB)", file=sys.stderr)
    elif lf_out and not last_frame_url:
        print("Hint: the task result has no last-frame image (pass --return-last-frame at submission).", file=sys.stderr)


# ─── Subcommand: init ─────────────────────────────────────────────────────────

def cmd_init(args) -> None:
    print("╔═══════════════════════════════════════════════╗")
    print("║  Seedance 2.6 Video Generator · API Key Setup ║")
    print("╚═══════════════════════════════════════════════╝")
    print()
    print("This skill uses the paid tokenra.io video API. You must top up first: videos can only be generated once the account has a balance.")
    print()
    print(f"Open {SITE_URL} to sign up or sign in, then follow these steps:")
    print()
    print("Steps:")
    print(f"  1. Sign up / sign in: open {SITE_URL} and click Sign up; if you already have an account, click Sign in")
    print(f"  2. Top up: open the console {CONSOLE_URL} and use the \"Wallet\" page in the left menu ({WALLET_URL}, minimum $10)")
    print("     You can only use the API after topping up; with no top-up or a low balance the request is rejected (HTTP 403)")
    print(f"  3. Get an API key: open \"API Keys\" in the console's left menu ({KEYS_URL}), click \"Create API Key\", and copy the key that starts with sk-")
    print("  4. Paste it into your own agent: paste the key into your agent chat (e.g. WorkBuddy, Claude Code, Codex),")
    print("     and let the agent run python scripts/seedance26.py init --api-key <your key>;")
    print("     or paste it at the prompt below when running init in a terminal")
    print()

    cli_key = getattr(args, "api_key", None)
    if cli_key is None:
        try:
            cli_key = input("Paste your API key > ")
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
            sys.exit(1)
    api_key = cli_key.strip()
    if not api_key:
        print("Error: the API key cannot be empty.", file=sys.stderr)
        sys.exit(1)

    print("\nValidating the key...", flush=True)

    try:
        resp = http_json("GET", MODELS_URL, api_key=api_key, timeout=30)
        _save_config({"api_key": api_key})
        models = resp.get("data") if isinstance(resp.get("data"), list) else []
        ids = [str(m.get("id", "")) for m in models if isinstance(m, dict)]
        if MODEL_ID in ids:
            print(f"✓ Key verified and saved to: {CONFIG_FILE}")
        else:
            print(f"⚠ The key is valid and was saved to: {CONFIG_FILE}")
            print(f"  However, the model list for this key does not include {MODEL_ID}; check the key's group, or visit {CONSOLE_URL}.")
    except ApiError as exc:
        if exc.status == 401:
            print("Error: invalid key (HTTP 401). Make sure you copied the whole key, or create a new key and try again.", file=sys.stderr)
            sys.exit(1)
        elif exc.status == 429:
            _save_config({"api_key": api_key})
            print(f"✓ Key saved to: {CONFIG_FILE} (validation returned HTTP 429 rate-limited, which is normal; the key will work shortly)")
        elif exc.status == 0:
            _save_config({"api_key": api_key})
            print(f"⚠ Network unreachable ({exc.message}); the key was saved to: {CONFIG_FILE}")
            print(f"  Check your connection and try again; if the key is wrong, verify it at {CONSOLE_URL}.")
        else:
            _save_config({"api_key": api_key})
            print(f"⚠ The validation request returned HTTP {exc.status} ({exc.message}); the key was saved to: {CONFIG_FILE}")
            print("  If you run into problems, check your account status or contact tokenra.io support.")

    print("\nSetup complete. Videos are billed to your tokenra.io balance: if you have not topped up yet, add funds on the \"Wallet\" page in the console first.")


# ─── Subcommand: price ────────────────────────────────────────────────────────

def _fetch_public(url: str) -> Dict:
    try:
        return http_json("GET", url, timeout=30)
    except ApiError as exc:
        report_api_error(exc)
        sys.exit(1)


def _live_pricing() -> Dict:
    """Read tokenra.io live pricing and convert the per-resolution unit prices and pre-charge for Seedance 2.6.

    Settlement formula (same as the gateway):
      USD per million tokens = model_ratio × group ratio × (tier list price / 720p list price) × (1,000,000 / quota_per_unit)
    Pre-charge at submission (does not vary with duration):
      USD = model_ratio / 2 × group ratio × (tier list price / 720p list price)
    """
    pricing = _fetch_public(PRICING_URL)
    status = _fetch_public(STATUS_URL)

    models = pricing.get("data") if isinstance(pricing.get("data"), list) else []
    entry = next((m for m in models if isinstance(m, dict) and m.get("model_name") == MODEL_ID), None)
    if not entry:
        print(f"Error: model {MODEL_ID} was not found in the tokenra.io live pricing table.", file=sys.stderr)
        sys.exit(1)

    table = entry.get("video_resolution_prices") if isinstance(entry.get("video_resolution_prices"), dict) else {}
    base = _num(table.get("720p"))
    if base <= 0:
        print("Error: the live pricing table has no 720p tier for this model; cannot convert the per-resolution prices.", file=sys.stderr)
        sys.exit(1)

    ratio = _num(entry.get("model_ratio"))
    if ratio <= 0:
        ratio = base / 2.0

    group_ratios = pricing.get("group_ratio") if isinstance(pricing.get("group_ratio"), dict) else {}
    groups = entry.get("enable_groups") if isinstance(entry.get("enable_groups"), list) else []
    group_name = "default" if ("default" in groups or not groups) else str(groups[0])
    group_ratio = _num(group_ratios.get(group_name)) or 1.0

    st = status.get("data") if isinstance(status.get("data"), dict) else {}
    rate = _num(st.get("usd_exchange_rate")) or _num(st.get("price"))
    quota_per_unit = _num(st.get("quota_per_unit")) or 500000.0

    usd_per_million: Dict[str, float] = {}
    pre_usd: Dict[str, float] = {}
    for res in RESOLUTIONS:
        price = _num(table.get(res))
        if price <= 0:
            continue
        multiplier = price / base
        usd_per_million[res] = ratio * group_ratio * multiplier * (1_000_000.0 / quota_per_unit)
        pre_usd[res] = ratio / 2.0 * group_ratio * multiplier

    return {
        "usd_per_million": usd_per_million,
        "pre_usd": pre_usd,
        "rate": rate,
        "group_name": group_name,
        "group_ratio": group_ratio,
    }


def _estimate_tokens(resolution: str, ratio: str, seconds: int) -> Optional[int]:
    """Estimate tokens with the measured formula: round(width×height/1024 × (24×seconds + 1)).

    The three 16:9 resolutions have been checked against real tasks (720p 4 seconds 87,300; 1080p 4 seconds 196,425;
    4k 4 seconds 785,700). Other aspect ratios scale the pixel area by the short side and are estimates only.
    """
    short = {"720p": 720, "1080p": 1080, "4k": 2160}.get(resolution)
    if not short or ratio == "adaptive":
        return None
    try:
        a, b = (int(x) for x in ratio.split(":"))
    except Exception:
        return None
    if a <= 0 or b <= 0:
        return None
    if a >= b:
        width, height = short * a / b, float(short)
    else:
        width, height = float(short), short * b / a
    units = width * height / 1024.0
    return int(round(units * (24 * seconds + 1)))


def cmd_price(args) -> None:
    live = _live_pricing()
    per_million = live["usd_per_million"]
    pre_usd = live["pre_usd"]
    rate = live["rate"]

    def cny(usd: float) -> str:
        return f" (≈ ¥{usd * rate:.2f})" if rate > 0 else ""

    print("Seedance 2.6 live pricing (tokenra.io)")
    print(f"Model: {MODEL_ID} (group {live['group_name']}, group ratio {live['group_ratio']:g})")
    print()
    print("Billed by tokens (per 1M tokens, settlement price after completion):")
    for res in RESOLUTIONS:
        if res not in per_million:
            continue
        usd = per_million[res]
        line = f"  {res:<6} ${usd:.2f}/1M tokens"
        if rate > 0:
            line += f"   ¥{usd * rate:.2f}/1M tokens"
        print(line)
    print()

    res = args.resolution
    if res not in per_million:
        print(f"Error: the live pricing table has no {res} tier.", file=sys.stderr)
        sys.exit(1)

    raw = str(args.duration).strip().lower()
    auto = raw in ("auto", "smart", "-1")
    if auto:
        seconds = MAX_DURATION
        seconds_label = f"auto (the model decides the duration; estimated at the {MAX_DURATION}-second cap)"
    else:
        try:
            seconds = int(raw)
        except ValueError:
            print(f"Error: --duration needs a whole number from {MIN_DURATION} to {MAX_DURATION}, or auto.", file=sys.stderr)
            sys.exit(1)
        if seconds < MIN_DURATION or seconds > MAX_DURATION:
            print(f"Error: --duration must be between {MIN_DURATION} and {MAX_DURATION} seconds, or auto.", file=sys.stderr)
            sys.exit(1)
        seconds_label = f"{seconds} seconds"

    ratio = args.ratio
    print(f"Estimate for: {res} · {ratio} · {seconds_label}")
    tokens = _estimate_tokens(res, ratio, seconds)
    if tokens:
        est = tokens / 1_000_000.0 * per_million[res]
        print(f"  Estimated usage: about {tokens:,} tokens")
        print(f"  Estimated cost: ${est:.2f}{cny(est)}")
    elif ratio == "adaptive":
        print("  Estimated usage: with an adaptive aspect ratio the pixel count depends on the media, so it cannot be estimated in advance")
    print(f"  Pre-charge at submission: ${pre_usd[res]:.2f}{cny(pre_usd[res])} (charged by resolution; does not vary with duration)")
    print("  Settled on the tokens returned by the upstream after completion; any excess is refunded and any shortfall charged.")
    print("  Note: the estimated usage uses the formula measured for 16:9; other aspect ratios are estimates. Actual usage varies with resolution, aspect ratio, and content; the bill is authoritative.")


# ─── Subcommand: video routes ─────────────────────────────────────────────────

def _base_body(args) -> Dict:
    body: Dict[str, Any] = {"model": MODEL_ID}
    prompt = (getattr(args, "prompt", None) or "").strip()
    if prompt:
        body["prompt"] = prompt
    body["resolution"] = args.resolution
    body["generate_audio"] = not getattr(args, "no_audio", False)
    body["watermark"] = bool(getattr(args, "watermark", False))
    body["output_format"] = args.format
    if getattr(args, "return_last_frame", False):
        body["return_last_frame"] = True
    if getattr(args, "seed", None) is not None:
        body["seed"] = args.seed
    return body


def cmd_generate(args) -> None:
    _require_prompt(args, "Text to video")
    body = _base_body(args)
    body["ratio"] = args.ratio
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_animate(args) -> None:
    if not (args.image or "").strip():
        print("Error: Image to video needs --image (the URL of the image used as the opening frame).", file=sys.stderr)
        sys.exit(1)
    _require_prompt(args, "Image to video")
    image = _media_url(args.image, "--image")
    body = _base_body(args)
    body["image_with_roles"] = [{"url": image, "role": "first_frame"}]
    body["ratio"] = "adaptive"      # first-frame tasks can only use adaptive
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_frames(args) -> None:
    if not (args.first or "").strip() or not (args.last or "").strip():
        print("Error: First and last frame video needs both --first (first frame) and --last (last frame) image URLs.", file=sys.stderr)
        sys.exit(1)
    _require_prompt(args, "First and last frame video")
    first = _media_url(args.first, "--first")
    last = _media_url(args.last, "--last")
    body = _base_body(args)
    body["image_with_roles"] = [
        {"url": first, "role": "first_frame"},
        {"url": last, "role": "last_frame"},
    ]
    body["ratio"] = "adaptive"      # first-and-last-frame tasks can only use adaptive
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_reference(args) -> None:
    _require_prompt(args, "Reference to video")
    images = [_media_url(u, "--images") for u in (args.images or [])]
    videos = [_media_url(u, "--videos") for u in (args.videos or [])]
    audios = [_media_url(u, "--audios") for u in (args.audios or [])]
    if not (images or videos or audios):
        print("Error: Reference to video needs at least one of --images, --videos, or --audios.", file=sys.stderr)
        sys.exit(1)
    _limit(len(images), MAX_IMAGES, "reference images")
    _limit(len(videos), MAX_VIDEOS, "reference videos")
    _limit(len(audios), MAX_AUDIOS, "reference audio clips")

    body = _base_body(args)
    body["omni_reference_task_type"] = "reference"
    if images:
        body["image_urls"] = images
    if videos:
        body["video_urls"] = videos
    if audios:
        body["audio_urls"] = audios
    body["ratio"] = args.ratio
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_edit(args) -> None:
    if not (args.video or "").strip():
        print("Error: Video editing needs --video (the URL of the source video to edit).", file=sys.stderr)
        sys.exit(1)
    _require_prompt(args, "Video editing")
    source = _media_url(args.video, "--video")
    extra_videos = [_media_url(u, "--videos") for u in (args.videos or [])]
    images = [_media_url(u, "--images") for u in (args.images or [])]
    audios = [_media_url(u, "--audios") for u in (args.audios or [])]
    _limit(len(images), MAX_IMAGES, "reference images")
    _limit(len([source] + extra_videos), MAX_VIDEOS, "reference videos")
    _limit(len(audios), MAX_AUDIOS, "reference audio clips")

    body = _base_body(args)
    body["omni_reference_task_type"] = "edit"
    body["video_urls"] = [source] + extra_videos
    if images:
        body["image_urls"] = images
    if audios:
        body["audio_urls"] = audios
    body["ratio"] = "adaptive"      # edit tasks can only use adaptive
    body["duration"] = -1           # upstream requires duration=-1 (or omitted) for edit; the output duration follows the source video
    _run_submit(args, body)


def cmd_extend(args) -> None:
    if not (args.video or "").strip():
        print("Error: Video extension needs --video (the URL of the source video to extend).", file=sys.stderr)
        sys.exit(1)
    _require_prompt(args, "Video extension")
    source = _media_url(args.video, "--video")

    body = _base_body(args)
    body["omni_reference_task_type"] = "extend"
    body["video_urls"] = [source]
    body["ratio"] = "adaptive"      # extension tasks can only use adaptive
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


# ─── Subcommand: status ───────────────────────────────────────────────────────

def cmd_status(args) -> None:
    task_id = (args.task_id or "").strip()
    if not task_id:
        print("Error: provide a task ID (like task_...).", file=sys.stderr)
        sys.exit(1)
    api_key = require_api_key(args.api_key)

    if args.wait:
        _follow(args, api_key, task_id, initial_delay=0)
        return

    dto = _fetch_task(api_key, task_id)
    status = str(dto.get("status") or "").upper()
    progress = str(dto.get("progress") or "")
    if status in TERMINAL_OK:
        _deliver(args, task_id, dto)
        return
    if status in TERMINAL_FAIL:
        _report_failure(task_id, dto)
        sys.exit(1)

    print(f"Task ID: {task_id}")
    print(f"Status: {status}" + (f" ({progress})" if progress else ""))
    print("The task is still in progress. Add --wait to keep waiting and download.")
    sys.exit(3)


# ─── CLI entry point ──────────────────────────────────────────────────────────

def _add_common(
    parser: argparse.ArgumentParser,
    *,
    with_ratio: bool = False,
    with_duration: bool = True,
    prompt_help: str = "Prompt (scene description), required",
) -> None:
    parser.add_argument("--prompt", "-p", default=None, help=prompt_help)
    parser.add_argument("--resolution", "-r", default=DEFAULT_RESOLUTION, choices=RESOLUTIONS,
                        help="Resolution: 720p / 1080p / 4k (default 720p)")
    if with_ratio:
        parser.add_argument("--ratio", default=DEFAULT_RATIO, choices=RATIOS,
                            help="Aspect ratio: 16:9 / 9:16 / 1:1 / 4:3 / 3:4 / 21:9 / adaptive (default 16:9)")
    if with_duration:
        parser.add_argument("--duration", "-d", default=str(DEFAULT_DURATION),
                            help="Output length in seconds: a whole number from 4 to 30, or auto (the model decides); default 5")
    parser.add_argument("--no-audio", action="store_true", help="Do not generate an audio track (audio is on by default)")
    parser.add_argument("--watermark", action="store_true", help="Add an \"AI generated\" watermark (off by default)")
    parser.add_argument("--format", default="mp4", choices=OUTPUT_FORMATS,
                        help="Output container format: mp4 (default) or mov (recommended for edit/extend)")
    parser.add_argument("--return-last-frame", action="store_true",
                        help="Also return the last-frame image (to chain into the next video)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed (optional)")
    parser.add_argument("--output", "-o", default=None,
                        help="Where to save the video (default output.mp4 / output.mov)")
    parser.add_argument("--last-frame-output", default=None,
                        help="Save the returned last-frame image to this path (optional; requires --return-last-frame)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help=f"Maximum wait in seconds (default {DEFAULT_TIMEOUT})")
    parser.add_argument("--no-wait", action="store_true", help="Submit the task without waiting for the result")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate and print the request body without calling the API, charging, or needing a key")
    parser.add_argument("--api-key", dest="api_key", default=None, help="Temporarily override the API key (not saved)")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")   # never crash on symbols the console code page cannot encode
        except Exception:
            pass
    parser = argparse.ArgumentParser(
        prog="seedance26",
        description="Seedance 2.6 video generator — tokenra.io command-line client",
    )
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="command")

    # ── init ──
    ip = sub.add_parser("init", help="Configure the API key (required on first use; sign up and top up at https://tokenra.io/zh/ first, then get a key)")
    ip.add_argument("--api-key", dest="api_key", default=None,
                    help="Pass the API key to save directly (non-interactive; if omitted, the key is read from the terminal prompt)")

    # ── price ──
    pr = sub.add_parser("price", help="Look up live prices and estimate the cost (free, no key needed)")
    pr.add_argument("--resolution", "-r", default=DEFAULT_RESOLUTION, choices=RESOLUTIONS,
                    help="Resolution: 720p / 1080p / 4k (default 720p)")
    pr.add_argument("--ratio", default=DEFAULT_RATIO, choices=RATIOS,
                    help="Aspect ratio (default 16:9; adaptive cannot be estimated)")
    pr.add_argument("--duration", "-d", default=str(DEFAULT_DURATION),
                    help="Output length in seconds: a whole number from 4 to 30, or auto; default 5")

    # ── generate ──
    gen = sub.add_parser("generate", aliases=["gen"], help="Text to video: generate from a text description alone")
    _add_common(gen, with_ratio=True, prompt_help="Scene description (required)")

    # ── animate ──
    ani = sub.add_parser("animate", help="Image to video: one image as the opening frame (first frame)")
    ani.add_argument("--image", "-i", default=None,
                     help="URL of the image used as the opening frame (publicly accessible http/https URL)")
    _add_common(ani, prompt_help="What moves in the scene and how the camera moves (required)")

    # ── frames ──
    frm = sub.add_parser("frames", help="First and last frame video: transition from the first frame to the last frame")
    frm.add_argument("--first", default=None, help="First-frame image URL (required)")
    frm.add_argument("--last", default=None, help="Last-frame image URL (required)")
    _add_common(frm, prompt_help="What happens between the two frames (required)")

    # ── reference ──
    ref = sub.add_parser("reference", help="Reference to video: borrow subject, style, motion, or rhythm from reference images / videos / audio")
    ref.add_argument("--images", "-i", nargs="*", metavar="URL", help="Reference image URLs (up to 30)")
    ref.add_argument("--videos", nargs="*", metavar="URL", help="Reference video URLs (up to 10)")
    ref.add_argument("--audios", nargs="*", metavar="URL", help="Reference audio URLs (up to 10)")
    _add_common(ref, with_ratio=True, prompt_help="Explain each item's role by number (e.g. @Image1 is…, the camera of @Video1…)")

    # ── edit ──
    ed = sub.add_parser("edit", help="Video editing: change a video's content per the prompt (duration follows the source video)")
    ed.add_argument("--video", "-v", default=None, help="URL of the source video to edit")
    ed.add_argument("--images", "-i", nargs="*", metavar="URL", help="Extra reference image URLs (up to 30)")
    ed.add_argument("--videos", nargs="*", metavar="URL", help="Extra reference video URLs (not counting the source video; up to 10 with the source video)")
    ed.add_argument("--audios", nargs="*", metavar="URL", help="Reference audio URLs (up to 10)")
    _add_common(ed, with_duration=False, prompt_help="Editing instruction: what to change and what to keep (required)")

    # ── extend ──
    ex = sub.add_parser("extend", help="Video extension: continue past the end of the source video")
    ex.add_argument("--video", "-v", default=None, help="URL of the source video to extend")
    _add_common(ex, prompt_help="What happens in the extension, e.g. \"Extend @Video1 forward: …\" (required)")

    # ── status ──
    st = sub.add_parser("status", help="Query a task's status; add --wait to keep waiting and download the result")
    st.add_argument("task_id", help="Task ID (like task_...)")
    st.add_argument("--wait", action="store_true", help="Keep waiting until the task finishes or times out")
    st.add_argument("--output", "-o", default=None, help="Download the video to this path when the task completes")
    st.add_argument("--last-frame-output", default=None,
                    help="Save the returned last-frame image to this path (optional)")
    st.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                    help=f"Maximum wait in seconds (default {DEFAULT_TIMEOUT})")
    st.add_argument("--api-key", dest="api_key", default=None, help="Temporarily override the API key (not saved)")

    args = parser.parse_args()

    if args.cmd == "init":
        cmd_init(args)
        return
    if args.cmd == "price":
        cmd_price(args)
        return
    if args.cmd == "status":
        cmd_status(args)
        return

    if getattr(args, "output", None) is None:
        args.output = f"output.{args.format}"

    dispatch = {
        "generate": cmd_generate,
        "gen": cmd_generate,
        "animate": cmd_animate,
        "frames": cmd_frames,
        "reference": cmd_reference,
        "edit": cmd_edit,
        "extend": cmd_extend,
    }
    dispatch[args.cmd](args)


if __name__ == "__main__":
    main()
