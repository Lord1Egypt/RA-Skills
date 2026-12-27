#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HappyWan Video Generator — tokenra.io API client

Usage:
  python scripts/happywan.py init                              # configure API key (required first)
  python scripts/happywan.py price [options]                   # live pricing and cost estimate (free)
  python scripts/happywan.py generate [options]                # text to video
  python scripts/happywan.py animate --image URL [options]     # image to video (opening frame)
  python scripts/happywan.py frames --last URL [--first URL]   # first and last frame video
  python scripts/happywan.py reference --images ... [options]  # reference to video (images / videos / audio)
  python scripts/happywan.py edit --video URL --prompt ...     # video editing
  python scripts/happywan.py extend --video URL --duration N   # video extension (continue past the end)
  python scripts/happywan.py status TASK_ID [--wait] [-o out]  # query a task / continue waiting and download

Environment variables:
  TOKENRA_API_KEY   overrides the key in ~/.tokenra/config.json

Dependencies: Python 3.8+ standard library only; no third-party packages needed.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional

# ─── Constants ────────────────────────────────────────────────────────────────

API_BASE         = "https://tokenra.io/v1"
PRICING_URL      = "https://tokenra.io/api/pricing"
STATUS_URL       = "https://tokenra.io/api/status"
MODELS_URL       = f"{API_BASE}/models"
CONSOLE_URL      = "https://tokenra.io/"
API_KEYS_URL     = "https://tokenra.io/keys"
MODEL_ID         = "happywan"

CONFIG_DIR       = Path.home() / ".tokenra"
CONFIG_FILE      = CONFIG_DIR / "config.json"

RESOLUTIONS      = ["480p", "720p", "1080p"]
RATIOS           = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive"]
OUTPUT_FORMATS   = ["mp4", "mov"]

MIN_DURATION     = 2
MAX_DURATION     = 45
DEFAULT_DURATION = 5

MAX_IMAGES       = 50
MAX_VIDEOS       = 10
MAX_EDIT_VIDEOS  = 9      # extra reference videos on the edit route (excluding the source video)
MAX_AUDIOS       = 10

POLL_DELAYS      = [2, 5, 10, 15]   # polling intervals in seconds, then a fixed 15 seconds
DEFAULT_TIMEOUT  = 1800             # maximum wait in seconds
HTTP_TIMEOUT     = 60               # timeout for regular API requests in seconds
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
    """Lookup order: CLI --api-key > TOKENRA_API_KEY env var > ~/.tokenra/config.json"""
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
            "Error: no tokenra.io API key is configured.\n\n"
            "Sign up or sign in at https://tokenra.io/, create a key on the API Keys page\n"
            f"({API_KEYS_URL}), then run this command to set it up:\n"
            "  python scripts/happywan.py init\n\n"
            "Alternatively, set the TOKENRA_API_KEY environment variable:\n"
            "  set TOKENRA_API_KEY=your_token        (Windows CMD)\n"
            "  $env:TOKENRA_API_KEY='your_token'     (PowerShell)\n"
            "  export TOKENRA_API_KEY=your_token     (macOS / Linux)",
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
        print(f"Network error: {err.message}\nCheck your internet connection and try again.", file=sys.stderr)
        return
    low = err.message.lower()
    code_low = err.code.lower()
    if err.code == "task_not_exist":
        tip = "Task not found: check that the task ID is correct and was submitted with a key from the same account."
    elif err.status == 400:
        tip = "Invalid request parameters, or the content was blocked by the upstream. Adjust the request per the error message and submit again."
    elif err.status == 401:
        tip = (
            "The API key is invalid or expired. Run `python scripts/happywan.py init` to configure a new key "
            f"(create one on the tokenra.io API Keys page: {API_KEYS_URL})."
        )
    elif err.status == 403:
        if "quota" in code_low or "quota" in low or "\u989d\u5ea6" in err.message or "\u4f59\u989d" in err.message or "balance" in low:
            tip = f"Insufficient account balance; this request was not charged. Top up in the tokenra.io console ({CONSOLE_URL}) and try again."
        else:
            tip = "Permission denied: check whether the key is disabled, whether the group has access to happywan, and whether the account status is normal."
    elif err.status == 404:
        tip = "Endpoint or task not found: check that the model ID is happywan and the task ID is correct."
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
    """Return -1 (auto / smart duration) or a whole number of seconds from 2 to 45."""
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
        f"Error: {flag} needs a publicly accessible http(s) URL, got: {v}\n"
        "The tokenra.io video API does not accept local files or base64; upload the media to a publicly accessible "
        "location first (object storage, image host, CDN, etc.) and pass the link.",
        file=sys.stderr,
    )
    sys.exit(1)


def _limit(count: int, limit: int, label: str) -> None:
    if count > limit:
        print(f"Error: at most {limit} {label} allowed, got {count}.", file=sys.stderr)
        sys.exit(1)


# ─── Submission and polling ───────────────────────────────────────────────────

def _status_use_hint(task_id: str, output: Optional[str]) -> str:
    out = f" --output {output}" if output else ""
    return f"  python scripts/happywan.py status {task_id} --wait{out}"


def _run_submit(args, body: Dict) -> None:
    api_key = require_api_key(getattr(args, "api_key", None))

    prompt = str(body.get("prompt", ""))
    if prompt:
        preview = prompt[:60] + ("…" if len(prompt) > 60 else "")
        print(f"Submitting: {preview}", file=sys.stderr)
    dur = body.get("duration")
    if getattr(args, "cmd", "") == "edit":
        dur_text = "duration follows the source video"
    elif dur == -1:
        dur_text = "auto duration (pre-charged as 45 s)"
    else:
        dur_text = f"{dur} seconds"
    ratio_text = f" · ratio {body['ratio']}" if body.get("ratio") else ""
    print(f"  Spec: {body.get('resolution')} · {dur_text}{ratio_text}", file=sys.stderr)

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
    """Poll the task until completion, failure, or timeout. Download on completion; exit 3 on timeout."""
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
    print(f"\nTimed out after {int(timeout)} seconds; the task is still processing.", file=sys.stderr)
    print(f"Task ID: {task_id}", file=sys.stderr)
    print(f"Current status: {status}" + (f" ({progress})" if progress else ""), file=sys.stderr)
    print(f"Continue later and download with:\n{_status_use_hint(task_id, getattr(args, 'output', None))}", file=sys.stderr)
    sys.exit(3)


def _num(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _report_failure(task_id: str, dto: Dict) -> None:
    reason = str(dto.get("fail_reason") or "").strip()
    raw = dto.get("data") if isinstance(dto.get("data"), dict) else {}
    if not reason:
        err = raw.get("error") if isinstance(raw.get("error"), dict) else {}
        reason = str(err.get("message") or "").strip()
    print(f"Task failed: {task_id}", file=sys.stderr)
    print(f"  Reason: {reason}" if reason else "  Reason: the upstream gave no reason", file=sys.stderr)
    print("Hint: failed tasks are not retried automatically. Explain the reason to the user in plain language, adjust, and then decide whether to submit again.", file=sys.stderr)


def _download(url: str, output: str) -> None:
    out = Path(output)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
    except Exception as exc:
        print(f"Error: could not create the output directory: {exc}", file=sys.stderr)
        sys.exit(1)
    tmp = out.with_name(out.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "happywan-video-generator/1.0"})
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
        print(f"Error: failed to download the video: {exc}\nYou can download it manually later: {url}", file=sys.stderr)
        sys.exit(1)


def _deliver(args, task_id: str, dto: Dict) -> None:
    raw = dto.get("data") if isinstance(dto.get("data"), dict) else {}
    items = raw.get("data") if isinstance(raw.get("data"), list) else []
    first = items[0] if items and isinstance(items[0], dict) else {}
    result_url = str(dto.get("result_url") or first.get("url") or "").strip()
    last_frame_url = str(first.get("last_frame_url") or "").strip()

    usage = raw.get("usage") if isinstance(raw.get("usage"), dict) else {}
    usage_out = _num(usage.get("output_video_duration")) or _num(usage.get("duration"))
    usage_in = _num(usage.get("input_video_duration"))

    print(f"✓ Task complete: {task_id}", file=sys.stderr)
    if usage_in or usage_out:
        parts = []
        if usage_in:
            parts.append(f"input {usage_in:g} s")
        if usage_out:
            parts.append(f"output {usage_out:g} s")
        print(f"  Actual usage: {' + '.join(parts)} (billed {usage_in + usage_out:g} s)", file=sys.stderr)
    if last_frame_url:
        print(f"  Last-frame image: {last_frame_url}", file=sys.stderr)

    if not result_url:
        print("Error: the task completed but the result has no video URL.", file=sys.stderr)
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
        print(f"✓ Saved last frame: {lf_out} ({size_kb:.0f} KB)", file=sys.stderr)
    elif lf_out and not last_frame_url:
        print("Hint: the result has no last-frame image (submit with --return-last-frame to get one).", file=sys.stderr)


# ─── Subcommand: init ─────────────────────────────────────────────────────────

def cmd_init(_args) -> None:
    print("╔═══════════════════════════════════════════════╗")
    print("║    HappyWan Video Generator · API Key Setup   ║")
    print("╚═══════════════════════════════════════════════╝")
    print()
    print("A tokenra.io API key is required before you can generate videos.")
    print()
    print(f"Open the console: {CONSOLE_URL}")
    print()
    print("Steps:")
    print("  1. Open the link above and sign up or sign in")
    print(f"  2. Open the API Keys page: {API_KEYS_URL}")
    print("  3. Click \"Create API Key\" and copy the key")
    print("  4. Paste it at the prompt below")
    print()

    try:
        api_key = input("Paste your API key > ").strip()
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled.")
        sys.exit(1)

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
            print(f"  However, this key's model list does not include {MODEL_ID}; check the key's group or visit {CONSOLE_URL}.")
    except ApiError as exc:
        if exc.status == 401:
            print("Error: invalid key (HTTP 401). Make sure you copied the whole key, or create a new key and try again.", file=sys.stderr)
            sys.exit(1)
        elif exc.status == 429:
            _save_config({"api_key": api_key})
            print(f"✓ Key saved to: {CONFIG_FILE} (the validation got HTTP 429 rate-limited, which is normal; it will work shortly)")
        elif exc.status == 0:
            _save_config({"api_key": api_key})
            print(f"⚠ Network unreachable ({exc.message}); the key was saved to: {CONFIG_FILE}")
            print(f"  Check your connection and try again; if the key is wrong, verify it at {CONSOLE_URL}.")
        else:
            _save_config({"api_key": api_key})
            print(f"⚠ Validation returned HTTP {exc.status} ({exc.message}); the key was saved to: {CONFIG_FILE}")
            print("  If you run into problems, check your account status or contact tokenra.io support.")

    print("\nSetup complete. You can start generating videos now.")


# ─── Subcommand: price ────────────────────────────────────────────────────────

def _fetch_public(url: str) -> Dict:
    try:
        return http_json("GET", url, timeout=30)
    except ApiError as exc:
        report_api_error(exc)
        sys.exit(1)


def _live_pricing() -> Dict:
    """Read tokenra.io live pricing and convert it to the per-second USD price of happywan.

    Conversion matches the gateway:
      USD per second = model_ratio / 2 × (tier list price / 720p list price)
      When model_ratio is missing, the GetModelRatio default is used: 720p list price ÷ 2.
    """
    pricing = _fetch_public(PRICING_URL)
    status = _fetch_public(STATUS_URL)

    models = pricing.get("data") if isinstance(pricing.get("data"), list) else []
    entry = next((m for m in models if isinstance(m, dict) and m.get("model_name") == MODEL_ID), None)
    if not entry:
        print(f"Error: model {MODEL_ID} was not found in the tokenra.io live price table.", file=sys.stderr)
        sys.exit(1)

    table = entry.get("video_resolution_prices") if isinstance(entry.get("video_resolution_prices"), dict) else {}
    base = _num(table.get("720p"))
    if base <= 0:
        print("Error: the live price table has no 720p tier for happywan, so the per-second price cannot be computed.", file=sys.stderr)
        sys.exit(1)

    ratio = _num(entry.get("model_ratio"))
    if ratio <= 0:
        ratio = base / 2.0

    per_sec_usd: Dict[str, float] = {}
    for res in RESOLUTIONS:
        price = _num(table.get(res))
        if price > 0:
            per_sec_usd[res] = (ratio / 2.0) * (price / base)

    st = status.get("data") if isinstance(status.get("data"), dict) else {}
    rate = _num(st.get("usd_exchange_rate")) or _num(st.get("price"))
    return {"per_sec_usd": per_sec_usd, "rate": rate}


def cmd_price(args) -> None:
    live = _live_pricing()
    per_sec = live["per_sec_usd"]
    rate = live["rate"]

    def cny(usd: float) -> str:
        return f" (about ¥{usd * rate:.2f})" if rate > 0 else ""

    print("HappyWan live pricing (tokenra.io)")
    print()
    print("Per-second unit price (billed by seconds; output and input video seconds are the same price):")
    for res in RESOLUTIONS:
        if res not in per_sec:
            continue
        usd = per_sec[res]
        line = f"  {res:<6} ${usd:.4f}/s"
        if rate > 0:
            line += f"   ¥{usd * rate:.2f}/s"
        print(line)
    print()

    res = args.resolution
    if res not in per_sec:
        print(f"Error: the live price table has no {res} tier.", file=sys.stderr)
        sys.exit(1)
    usd = per_sec[res]

    raw_seconds = str(args.seconds).strip().lower()
    if raw_seconds in ("auto", "smart", "-1"):
        out_seconds = MAX_DURATION
        out_label = f"auto (smart duration, estimated at the {MAX_DURATION}-second cap)"
    else:
        try:
            out_seconds = int(raw_seconds)
        except ValueError:
            print(f"Error: --seconds needs a whole number from {MIN_DURATION} to {MAX_DURATION}, or auto.", file=sys.stderr)
            sys.exit(1)
        if out_seconds < MIN_DURATION or out_seconds > MAX_DURATION:
            print(f"Error: --seconds must be between {MIN_DURATION} and {MAX_DURATION}, or auto.", file=sys.stderr)
            sys.exit(1)
        out_label = f"{out_seconds} s"

    input_seconds = float(args.input_seconds or 0)
    if input_seconds < 0:
        print("Error: --input-seconds cannot be negative.", file=sys.stderr)
        sys.exit(1)
    has_input_video = bool(args.input_video) or input_seconds > 0

    total_seconds = out_seconds + input_seconds
    est_usd = usd * total_seconds
    pre_seconds = out_seconds + (MAX_DURATION if has_input_video else 0)
    pre_usd = usd * pre_seconds

    print(f"This job: {res} · output {out_label}" + (f" + input video {input_seconds:g} s" if input_seconds > 0 else ""))
    print(f"  Estimated cost: ${est_usd:.2f}{cny(est_usd)} = {total_seconds:g} s × ${usd:.4f}/s")
    pre_desc = f"{out_seconds} s" + (f" + {MAX_DURATION} s reserved for input duration" if has_input_video else "")
    print(f"  Pre-charge at submission: ${pre_usd:.2f}{cny(pre_usd)} = {pre_desc}")
    if has_input_video and input_seconds <= 0:
        print("  Note: --input-seconds was not provided, so the input video duration is unknown and the estimate covers only the output.")
    print("  Settled on actual seconds after completion (output + input video); any excess is refunded and any shortfall charged.")


# ─── Subcommands: video routes ────────────────────────────────────────────────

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
    if not (args.prompt or "").strip():
        print("Error: text-to-video needs --prompt (the scene description).", file=sys.stderr)
        sys.exit(1)
    body = _base_body(args)
    body["ratio"] = args.ratio
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_animate(args) -> None:
    if not (args.image or "").strip():
        print("Error: image-to-video needs --image (the URL of the image used as the opening frame).", file=sys.stderr)
        sys.exit(1)
    image = _media_url(args.image, "--image")
    body = _base_body(args)
    body["images"] = [image]
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_frames(args) -> None:
    if not (args.last or "").strip():
        print("Error: first-and-last-frame video needs --last (the URL of the ending-frame image).", file=sys.stderr)
        sys.exit(1)
    last = _media_url(args.last, "--last")
    images = []
    if args.first:
        images.append({"url": _media_url(args.first, "--first"), "role": "first_frame"})
    images.append({"url": last, "role": "last_frame"})
    body = _base_body(args)
    body["images"] = images
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_reference(args) -> None:
    images = [_media_url(u, "--images") for u in (args.images or [])]
    videos = [_media_url(u, "--videos") for u in (args.videos or [])]
    audios = [_media_url(u, "--audios") for u in (args.audios or [])]
    if not (images or videos or audios):
        print("Error: reference-to-video needs at least one of --images, --videos, or --audios.", file=sys.stderr)
        sys.exit(1)
    _limit(len(images), MAX_IMAGES, "reference images")
    _limit(len(videos), MAX_VIDEOS, "reference videos")
    _limit(len(audios), MAX_AUDIOS, "reference audio clips")

    body = _base_body(args)
    body["reference_task_type"] = "reference"
    if images:
        body["images"] = [{"url": u, "role": "reference_image"} for u in images]
    if videos:
        body["videos"] = videos
    if audios:
        body["audios"] = audios
    body["ratio"] = args.ratio
    body["duration"] = _parse_duration(args.duration)
    _run_submit(args, body)


def cmd_edit(args) -> None:
    if not (args.video or "").strip():
        print("Error: video editing needs --video (the URL of the source video to edit).", file=sys.stderr)
        sys.exit(1)
    if not (args.prompt or "").strip():
        print("Error: video editing needs --prompt (the edit instruction: what to change and what to keep).", file=sys.stderr)
        sys.exit(1)
    source = _media_url(args.video, "--video")
    extra_videos = [_media_url(u, "--videos") for u in (args.videos or [])]
    images = [_media_url(u, "--images") for u in (args.images or [])]
    audios = [_media_url(u, "--audios") for u in (args.audios or [])]
    _limit(len(images), MAX_IMAGES, "reference images")
    _limit(len(extra_videos), MAX_EDIT_VIDEOS, "extra reference videos (excluding the source video)")
    _limit(len(audios), MAX_AUDIOS, "reference audio clips")

    body = _base_body(args)
    body["reference_task_type"] = "edit"
    body["videos"] = [source] + extra_videos
    if images:
        body["images"] = [{"url": u, "role": "reference_image"} for u in images]
    if audios:
        body["audios"] = audios
    body["ratio"] = "adaptive"
    body["duration"] = -1        # the upstream requires duration=-1 and ratio=adaptive for edits; output follows the source video
    _run_submit(args, body)


def cmd_extend(args) -> None:
    if not (args.video or "").strip():
        print("Error: video extension needs --video (the URL of the source video to extend).", file=sys.stderr)
        sys.exit(1)
    source = _media_url(args.video, "--video")
    src_seconds = args.source_seconds
    if src_seconds is not None and src_seconds <= 0:
        print("Error: --source-seconds must be greater than 0.", file=sys.stderr)
        sys.exit(1)

    if args.duration is None:
        if src_seconds is None:
            print(
                "Error: the extend route needs --duration (the total duration of the returned file, which must exceed the source video),\n"
                "or pass --source-seconds and let the script compute it (round the source seconds up + 5, max 45).",
                file=sys.stderr,
            )
            sys.exit(1)
        total = min(MAX_DURATION, int(math.ceil(src_seconds)) + 5)
        if total <= src_seconds:
            print(f"Error: the source video is already {src_seconds:g} s, at the {MAX_DURATION}-second cap; it cannot be extended further.", file=sys.stderr)
            sys.exit(1)
    else:
        text = str(args.duration).strip().lower()
        if text in ("auto", "smart", "-1"):
            print(
                "Error: on the extend route --duration is the total duration of the returned file and must be a whole number from 2 to 45 (greater than the source video); auto is not allowed.",
                file=sys.stderr,
            )
            sys.exit(1)
        total = _parse_duration(args.duration)
        if src_seconds is not None and total <= src_seconds:
            print(
                f"Error: --duration is the total duration of the returned file and must exceed the source video ({src_seconds:g} s); got {total} s.",
                file=sys.stderr,
            )
            sys.exit(1)

    body = _base_body(args)
    body["reference_task_type"] = "extend"
    body["videos"] = [source]
    body["ratio"] = "adaptive"
    body["duration"] = total
    _run_submit(args, body)


# ─── Subcommand: status ───────────────────────────────────────────────────────

def cmd_status(args) -> None:
    task_id = (args.task_id or "").strip()
    if not task_id:
        print("Error: provide a task ID (such as task_...).", file=sys.stderr)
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
    print("The task is still running. Add --wait to keep waiting and download.")
    sys.exit(3)


# ─── CLI entry point ──────────────────────────────────────────────────────────

def _add_common(
    parser: argparse.ArgumentParser,
    *,
    with_ratio: bool = False,
    with_duration: bool = True,
    prompt_help: str = "Prompt (scene description), optional",
) -> None:
    parser.add_argument("--prompt", "-p", default=None, help=prompt_help)
    parser.add_argument("--resolution", "-r", default="480p", choices=RESOLUTIONS,
                        help="Resolution: 480p / 720p / 1080p (default 480p)")
    if with_ratio:
        parser.add_argument("--ratio", default="16:9", choices=RATIOS,
                            help="Aspect ratio: 16:9 / 9:16 / 1:1 / 4:3 / 3:4 / 21:9 / adaptive (default 16:9)")
    if with_duration:
        parser.add_argument("--duration", "-d", default=str(DEFAULT_DURATION),
                            help="Output length in seconds: a whole number from 2 to 45, or auto (smart duration); default 5")
    parser.add_argument("--no-audio", action="store_true", help="Do not generate an audio track (audio is on by default)")
    parser.add_argument("--watermark", action="store_true", help="Add a watermark (off by default)")
    parser.add_argument("--format", default="mp4", choices=OUTPUT_FORMATS,
                        help="Output format: mp4 (default) or mov")
    parser.add_argument("--return-last-frame", action="store_true",
                        help="Also return the last-frame image (to continue into the next video)")
    parser.add_argument("--seed", type=int, default=None, help="Random seed (optional)")
    parser.add_argument("--output", "-o", default=None,
                        help="Where to save the video (default output.mp4 / output.mov)")
    parser.add_argument("--last-frame-output", default=None,
                        help="Save the returned last-frame image to this path (optional, needs --return-last-frame)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT,
                        help=f"Maximum wait in seconds (default {DEFAULT_TIMEOUT})")
    parser.add_argument("--no-wait", action="store_true", help="Submit the task only, without waiting for the result")
    parser.add_argument("--api-key", dest="api_key", default=None, help="Temporarily override the API key (not saved)")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="happywan",
        description="HappyWan Video Generator — tokenra.io command-line client",
    )
    sub = parser.add_subparsers(dest="cmd", required=True, metavar="command")

    # ── init ──
    sub.add_parser("init", help="Configure the API key (required before first use; get a key at https://tokenra.io/keys)")

    # ── price ──
    pr = sub.add_parser("price", help="Check live pricing and estimate cost (free, no key needed)")
    pr.add_argument("--resolution", "-r", default="480p", choices=RESOLUTIONS,
                    help="Resolution (default 480p)")
    pr.add_argument("--seconds", "-d", default=str(DEFAULT_DURATION),
                    help="Output length in seconds: a whole number from 2 to 45, or auto (smart duration); default 5")
    pr.add_argument("--input-seconds", type=float, default=0,
                    help="Total input video seconds (edit/extend include the source video; reference routes sum the reference video seconds)")
    pr.add_argument("--input-video", action="store_true",
                    help="Use when there is input video but its duration is unknown (submission reserves 45 extra seconds of input duration)")

    # ── generate ──
    gen = sub.add_parser("generate", aliases=["gen"], help="Text to video: generate from a text description only")
    _add_common(gen, with_ratio=True, prompt_help="Scene description (required)")

    # ── animate ──
    ani = sub.add_parser("animate", help="Image to video: one image as the opening frame")
    ani.add_argument("--image", "-i", default=None,
                     help="URL of the opening-frame image (publicly accessible http/https URL)")
    _add_common(ani, prompt_help="What moves in the scene (optional)")

    # ── frames ──
    frm = sub.add_parser("frames", help="First and last frame video: transition from the first frame to the last frame")
    frm.add_argument("--first", default=None, help="URL of the first-frame image (optional)")
    frm.add_argument("--last", default=None, help="URL of the last-frame image (required)")
    _add_common(frm, prompt_help="What happens between the two frames (optional)")

    # ── reference ──
    ref = sub.add_parser("reference", help="Reference to video: borrow the subject, style, motion, or rhythm of reference images / videos / audio")
    ref.add_argument("--images", "-i", nargs="*", metavar="URL", help="Reference image URLs (up to 50)")
    ref.add_argument("--videos", nargs="*", metavar="URL", help="Reference video URLs (up to 10)")
    ref.add_argument("--audios", nargs="*", metavar="URL", help="Reference audio URLs (up to 10)")
    _add_common(ref, with_ratio=True, prompt_help="Explain each item's role by number (e.g. image 1 is..., video 1 is...)")

    # ── edit ──
    ed = sub.add_parser("edit", help="Video editing: change a video's content with a prompt (duration follows the source video)")
    ed.add_argument("--video", "-v", default=None, help="URL of the source video to edit")
    ed.add_argument("--images", "-i", nargs="*", metavar="URL", help="Extra reference image URLs (up to 50)")
    ed.add_argument("--videos", nargs="*", metavar="URL", help="Extra reference video URLs (excluding the source video, up to 9)")
    ed.add_argument("--audios", nargs="*", metavar="URL", help="Reference audio URLs (up to 10)")
    _add_common(ed, with_duration=False, prompt_help="Edit instruction: what to change and what to keep (required)")

    # ── extend ──
    ex = sub.add_parser("extend", help="Video extension: continue past the end of the source video")
    ex.add_argument("--video", "-v", default=None, help="URL of the source video to extend")
    ex.add_argument("--source-seconds", type=float, default=None,
                    help="Duration of the source video in seconds (used for validation, and to compute --duration when omitted)")
    _add_common(ex, with_duration=False, prompt_help="What happens in the extended part (optional)")
    ex.add_argument("--duration", "-d", default=None,
                    help="Total duration of the returned file: a whole number from 2 to 45, greater than the source video")

    # ── status ──
    st = sub.add_parser("status", help="Query a task's status; add --wait to keep waiting and download the result")
    st.add_argument("task_id", help="Task ID (such as task_...)")
    st.add_argument("--wait", action="store_true", help="Keep waiting until the task completes or times out")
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
