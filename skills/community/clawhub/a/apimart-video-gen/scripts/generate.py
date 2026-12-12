#!/usr/bin/env python3
"""Generate a video with an APIMart video model and save it locally.

APIMart video generation is asynchronous: the submit call returns a task_id,
the task is polled until it completes, and the result URL expires, so the
video is downloaded right away. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# The key is only ever sent to this host.
API_BASE = "https://api.apimart.ai"
TERMINAL = {"completed", "failed", "cancelled"}
TASK_ID = re.compile(r"[A-Za-z0-9_-]{1,128}")
MEDIA_SUFFIXES = {".mp4", ".mov", ".webm"}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect on an authenticated call, so the key cannot leave api.apimart.ai."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"refusing redirect to {newurl}", headers, fp)


_API_OPENER = urllib.request.build_opener(_NoRedirect)


def _request(method: str, url: str, key: str, body: dict | None = None) -> dict:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("Content-Type", "application/json")
    try:
        with _API_OPENER.open(req, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        detail = err.read().decode(errors="replace")[:500]
        sys.exit(f"HTTP {err.code} from {url}: {detail}")


def submit(key: str, payload: dict) -> str:
    reply = _request("POST", f"{API_BASE}/v1/videos/generations", key, payload)
    data = reply.get("data")
    task = data[0] if isinstance(data, list) and data else data
    task_id = isinstance(task, dict) and task.get("task_id")
    if not isinstance(task_id, str) or not TASK_ID.fullmatch(task_id):
        sys.exit(f"Unexpected task_id in response: {json.dumps(reply)[:500]}")
    return task_id


def wait(key: str, task_id: str, timeout: int, interval: float) -> dict:
    deadline = time.monotonic() + timeout
    while True:
        task = _request("GET", f"{API_BASE}/v1/tasks/{task_id}?language=en", key).get("data") or {}
        status = task.get("status")
        print(f"[{task_id}] {status} {task.get('progress', '')}%", file=sys.stderr)
        if status in TERMINAL:
            return task
        if time.monotonic() > deadline:
            sys.exit(f"Timed out after {timeout}s; check later with GET /v1/tasks/{task_id}")
        time.sleep(interval)


def video_urls(task: dict) -> list[str]:
    urls: list[str] = []
    for video in (task.get("result") or {}).get("videos") or []:
        value = video.get("url")
        urls.extend(value if isinstance(value, list) else [value] if value else [])
    return urls


def download(url: str, out_dir: Path, stem: str, index: int) -> Path:
    if not url.startswith("https://"):
        sys.exit(f"Refusing non-HTTPS result URL: {url[:200]}")
    suffix = Path(url.split("?", 1)[0]).suffix.lower()
    if suffix not in MEDIA_SUFFIXES:
        suffix = ".mp4"
    # stem is a validated task id, so the file always lands inside out_dir
    path = (out_dir / f"{stem}-{index}{suffix}").resolve()
    if path.parent != out_dir.resolve():
        sys.exit(f"Refusing to write outside {out_dir}: {path}")
    with urllib.request.urlopen(url, timeout=300) as resp, open(path, "wb") as fh:
        fh.write(resp.read())
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", help="what should happen in the video")
    parser.add_argument("--model", default="seedance-2-5-flash", help="APIMart video model id")
    parser.add_argument("--size", default="16:9", help="aspect ratio, e.g. 16:9, 9:16, 1:1, or adaptive")
    parser.add_argument("--resolution", default="480p", help="480p or 720p for seedance-2-5-flash")
    parser.add_argument("--duration", type=int, default=5, help="seconds (4-30 for seedance-2-5-flash)")
    parser.add_argument("--no-audio", action="store_true", help="generate a silent video")
    parser.add_argument("--image-url", action="append", default=[], metavar="URL",
                        help="public reference image URL (repeatable)")
    parser.add_argument("--param", action="append", default=[], metavar="KEY=JSON",
                        help="extra model-specific field, value parsed as JSON when possible (repeatable)")
    parser.add_argument("--out", default="apimart-videos", help="output directory")
    parser.add_argument("--timeout", type=int, default=900, help="seconds to wait for the task")
    parser.add_argument("--interval", type=float, default=10.0, help="seconds between status checks")
    args = parser.parse_args()

    key = os.environ.get("APIMART_API_KEY", "").strip()
    if not key:
        sys.exit("Set APIMART_API_KEY first (create one at https://apimart.ai/keys).")

    payload: dict = {
        "model": args.model,
        "prompt": args.prompt,
        "size": args.size,
        "resolution": args.resolution,
        "duration": args.duration,
        "generate_audio": not args.no_audio,
    }
    if args.image_url:
        payload["image_urls"] = args.image_url
    for item in args.param:
        name, _, raw = item.partition("=")
        try:
            payload[name] = json.loads(raw)
        except json.JSONDecodeError:
            payload[name] = raw

    started = time.monotonic()
    task_id = submit(key, payload)
    task = wait(key, task_id, args.timeout, args.interval)
    if task.get("status") != "completed":
        error = task.get("error") or {}
        sys.exit(f"Task {task_id} {task.get('status')}: {error.get('message', 'no error message')}")

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    saved = [download(url, out_dir, task_id, i) for i, url in enumerate(video_urls(task), 1)]
    if not saved:
        sys.exit(f"Task {task_id} completed but returned no video URL")

    print(json.dumps({
        "task_id": task_id,
        "model": args.model,
        "files": [str(p) for p in saved],
        "cost_usd": task.get("cost"),
        "seconds": round(time.monotonic() - started, 1),
    }, indent=2))


if __name__ == "__main__":
    main()
