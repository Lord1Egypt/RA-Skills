#!/usr/bin/env python3
"""
Wait for a Vidau Router video task to finish.
Exit code: 0 = succeeded with a video URL, 1 = failed/cancelled/expired, missing URL, or API error, 2 = timeout, 3 = --until-change and the status changed while the task is still running.
Retries brief network errors and HTTP 429/500/502/503/504 until the time limit. The wait between tries is at least the poll interval, or Retry-After when that is longer. If the limit is reached before any status is read, stderr starts with outcome=retry_exhausted. On success prints [VIDAU_VIDEO_URL]..[/VIDAU_VIDEO_URL].
"""
import argparse
import json
import os
import sys
import time
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
from urllib.error import URLError

TERMINAL_OK = "succeeded"
TERMINAL_FAIL = ("failed", "cancelled", "expired")


def _since_submit(payload) -> str:
    if not isinstance(payload, dict):
        return ""
    created = payload.get("created_at")
    if isinstance(created, bool) or created is None or created == "":
        return ""
    if isinstance(created, str):
        text = created.strip()
        if not text.lstrip("-").isdigit():
            return ""
        created = int(text)
    if isinstance(created, float) and (created != created or created in (float("inf"), float("-inf"))):
        return ""
    if not isinstance(created, (int, float)) or created <= 0:
        return ""
    if created > 10_000_000_000:
        created = created / 1000.0
    seconds = max(0, int(time.time() - created))
    return f" since_submit={seconds}s"


def _progress(status: str, elapsed: int, task_id: str, extra: str = "", payload=None) -> None:
    print(
        f"status={status} elapsed={elapsed}s task_uuid={task_id}{_since_submit(payload)}{extra}",
        file=sys.stderr,
        flush=True,
    )


def _pause(delay: float, deadline: float) -> None:
    time.sleep(min(delay, max(0, deadline - time.monotonic())))


def _retry_pause(attempt: int, retry_after, interval: int, deadline: float) -> None:
    delay = max(float(interval), api_client.retry_delay(attempt, retry_after))
    _pause(delay, deadline)


def query_task(api_key: str, task_id: str, timeout: float) -> dict:
    url = f"{api_client.get_api_base()}/v1/video/generations/{quote(task_id, safe='')}"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    raw, _status = api_client.api_request("GET", url, headers=headers, timeout=timeout)
    out = json.loads(raw.decode("utf-8"))
    if not isinstance(out, dict):
        raise RuntimeError("Response is not a JSON object")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Wait for Vidau video task to finish. Reads VIDAU_API_KEY from the environment. If unset, also reads ~/.openclaw/openclaw.json."
    )
    parser.add_argument("--task-uuid", required=True, help="Task id from create task response")
    parser.add_argument(
        "--interval",
        type=int,
        default=10,
        help="Poll interval in seconds (default 10)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=600,
        help="Max wait time in seconds (default 600 = 10 min)",
    )
    parser.add_argument(
        "--until-change",
        action="store_true",
        help="Return when the status changes, the task ends, or the timeout is reached.",
    )
    args = parser.parse_args()
    if args.interval <= 0 or args.timeout <= 0:
        parser.error("--interval and --timeout must be positive")

    api_key = api_client.get_api_key()
    if not api_key:
        print(api_client.missing_key_message(), file=sys.stderr)
        sys.exit(1)

    started = time.monotonic()
    deadline = started + args.timeout
    last_out = None
    seen_status = None
    consecutive_transient = 0
    task_id = args.task_uuid

    while time.monotonic() < deadline:
        elapsed = int(time.monotonic() - started)
        try:
            out = query_task(api_key, task_id, min(30, max(0.001, deadline - time.monotonic())))
        except api_client.APIError as e:
            if e.code not in api_client.RETRYABLE_HTTP:
                print(
                    f"outcome=check_failed HTTP {e.code}: {api_client.error_text(e.body) or e} task_uuid={task_id}",
                    file=sys.stderr,
                )
                sys.exit(1)
            _retry_pause(consecutive_transient, e.retry_after, args.interval, deadline)
            consecutive_transient += 1
            print(
                f"status=retry elapsed={elapsed}s task_uuid={task_id}",
                file=sys.stderr,
                flush=True,
            )
            continue
        except URLError as e:
            _retry_pause(consecutive_transient, None, args.interval, deadline)
            consecutive_transient += 1
            print(
                f"status=retry elapsed={elapsed}s task_uuid={task_id}",
                file=sys.stderr,
                flush=True,
            )
            continue
        except (UnicodeError, json.JSONDecodeError, RecursionError, RuntimeError) as e:
            _retry_pause(consecutive_transient, None, args.interval, deadline)
            consecutive_transient += 1
            print(
                f"status=retry elapsed={elapsed}s task_uuid={task_id}",
                file=sys.stderr,
                flush=True,
            )
            continue

        consecutive_transient = 0
        status = str(out.get("status") or "").lower()
        shown = status or "unknown"
        if status == TERMINAL_OK:
            _progress(shown, elapsed, task_id, payload=out)
            print(api_client.task_json(out))
            video_url = api_client.video_url(out)
            if not video_url:
                print(f"outcome=no_video Task succeeded but no video URL. task_uuid={task_id}", file=sys.stderr)
                sys.exit(1)

            print("[VIDAU_VIDEO_URL]")
            print(video_url)
            print("[/VIDAU_VIDEO_URL]")
            sys.exit(0)
        if status in TERMINAL_FAIL:
            _progress(shown, elapsed, task_id, payload=out)
            print(api_client.task_json(out))
            print(
                f"Task ended with status {status}: {api_client.error_text(api_client.task_json(out))} task_uuid={task_id}",
                file=sys.stderr,
            )
            sys.exit(1)

        if args.until_change and seen_status and shown != seen_status:
            print(api_client.task_json(out))
            _progress(shown, elapsed, task_id, f" changed_from={seen_status}", out)
            sys.exit(3)

        if seen_status is None:
            seen_status = shown

        _progress(shown, elapsed, task_id, payload=out)
        last_out = out
        time.sleep(min(args.interval, max(0, deadline - time.monotonic())))

    if last_out is None:
        print(
            f"outcome=retry_exhausted Timeout after {args.timeout}s. No status was read. task_uuid={task_id}",
            file=sys.stderr,
        )
        sys.exit(1)

    last_status = str(last_out.get("status") or "unknown")
    print(
        f"Timeout after {args.timeout}s. Last status: {last_status}. task_uuid={task_id}",
        file=sys.stderr,
    )
    print(api_client.task_json(last_out))
    sys.exit(2)


if __name__ == "__main__":
    main()
