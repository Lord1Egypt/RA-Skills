#!/usr/bin/env python3
"""
Query a Vidau Router video task once.
Prints API JSON to stdout. On success also prints [VIDAU_VIDEO_URL]..[/VIDAU_VIDEO_URL].
Terminal states and HTTP 404 print [OPENCLAW] DELETE_SCHEDULED_TASK on stderr.
A failed request prints outcome=check_failed. That is not a failed video.
"""
import argparse
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api_client
from urllib.error import URLError

TERMINAL_OK = "succeeded"
TERMINAL_FAIL = ("failed", "cancelled", "expired")


def _delete_scheduled(task_id: str) -> None:
    print(f"[OPENCLAW] DELETE_SCHEDULED_TASK task_uuid={task_id}", file=sys.stderr)


def _check_failed(task_id: str, detail: str) -> None:
    print(f"outcome=check_failed {detail} task_uuid={task_id}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Query Vidau video task status and result. Reads VIDAU_API_KEY from the environment. If unset, also reads ~/.openclaw/openclaw.json."
    )
    parser.add_argument("--task-uuid", required=True, help="Task id from create task response")
    args = parser.parse_args()

    api_key = api_client.get_api_key()
    if not api_key:
        print(api_client.missing_key_message(), file=sys.stderr)
        sys.exit(1)

    task_id = args.task_uuid
    url = f"{api_client.get_api_base()}/v1/video/generations/{quote(task_id, safe='')}"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    try:
        raw, _status = api_client.read_request("GET", url, headers=headers, timeout=30)
        raw_str = raw.decode("utf-8")
        out = json.loads(raw_str)
        if not isinstance(out, dict):
            _check_failed(task_id, "Response is not a JSON object")
        print(api_client.task_json(out))
        status = str(out.get("status") or "").lower()
        if status == TERMINAL_OK or status in TERMINAL_FAIL:
            _delete_scheduled(task_id)
        if status == TERMINAL_OK:
            video_url = api_client.video_url(out)
            if not video_url:
                print(f"outcome=no_video Task succeeded but no video URL. task_uuid={task_id}", file=sys.stderr)
                sys.exit(1)

            print("[VIDAU_VIDEO_URL]")
            print(video_url)
            print("[/VIDAU_VIDEO_URL]")
            return
        if status in TERMINAL_FAIL:
            print(
                f"Task ended with status {status}: {api_client.error_text(raw_str)} task_uuid={task_id}",
                file=sys.stderr,
            )
            sys.exit(1)
    except api_client.APIError as e:
        if e.code == 404:
            _delete_scheduled(task_id)
            print(f"HTTP {e.code}: {api_client.error_text(e.body) or e}", file=sys.stderr)
            sys.exit(1)
        _check_failed(task_id, f"HTTP {e.code}: {api_client.error_text(e.body) or e}")
    except URLError as e:
        _check_failed(task_id, f"Request failed: {e.reason}")
    except (UnicodeError, json.JSONDecodeError, RecursionError) as e:
        _check_failed(task_id, f"Response is not valid JSON: {e}")


if __name__ == "__main__":
    main()
