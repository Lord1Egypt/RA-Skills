#!/usr/bin/env python3
"""Minimal Ark pay-as-you-go Seedream/Seedance client (stdlib only)."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import mimetypes
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

BASE = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_IMAGE_MODEL = "doubao-seedream-5-5-261028"
DEFAULT_VIDEO_MODEL = "doubao-seedance-2-5-flash-261115"
DEFAULT_OUT = (
    pathlib.Path(os.environ["ARK_MEDIA_OUT"]).expanduser()
    if os.environ.get("ARK_MEDIA_OUT")
    else pathlib.Path(os.environ.get("TMPDIR", str(pathlib.Path.home() / "tmp"))) / "ark-media"
)


def load_key() -> str:
    key = os.environ.get("ARK_MODEL_API_KEY", "").strip()
    if key:
        return key
    env_path = pathlib.Path.home() / ".openclaw" / ".env"
    if env_path.exists():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "ARK_MODEL_API_KEY":
                return value.strip().strip("\"'")
    raise SystemExit("ARK_MODEL_API_KEY not found in environment or ~/.openclaw/.env")


def request(method: str, path: str, payload: dict | None = None) -> dict:
    body = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {load_key()}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:2000]
        raise SystemExit(f"Ark API HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"Ark API network error: {exc}") from exc


def image_ref(value: str) -> str:
    if value.startswith(("https://", "http://", "data:")):
        return value
    path = pathlib.Path(value).expanduser()
    if not path.is_file():
        raise SystemExit(f"reference image not found: {value}")
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode()
    return f"data:{mime};base64,{encoded}"


def safe_media_url(url: str) -> None:
    if not url.startswith("https://"):
        raise SystemExit(f"refusing non-HTTPS media URL: {url[:120]}")
    host = urllib.parse.urlparse(url).hostname or ""
    if not (host.endswith("volces.com") or host.endswith("volcengine.com")):
        raise SystemExit(f"refusing unexpected media host: {host}")


def download(url: str, out_dir: pathlib.Path, suffix: str) -> str:
    safe_media_url(url)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = out_dir / f"{stamp}-{uuid.uuid4().hex[:8]}{suffix}"
    with urllib.request.urlopen(url, timeout=180) as resp:
        target.write_bytes(resp.read())
    return str(target)


def emit(summary: dict) -> None:
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def cmd_image(args: argparse.Namespace) -> None:
    payload: dict = {
        "model": args.model,
        "prompt": args.prompt,
        "response_format": "url",
    }
    if args.size:
        payload["size"] = args.size
    if args.format:
        payload["output_format"] = args.format
    if args.watermark is not None:
        payload["watermark"] = args.watermark
    if args.image:
        refs = args.image if isinstance(args.image, list) else [args.image]
        images = [image_ref(v) for v in refs]
        payload["image"] = images[0] if len(images) == 1 else images

    data = request("POST", "/images/generations", payload)
    items = data.get("data") or []
    urls = [item.get("url") for item in items if item.get("url")]
    if not urls:
        raise SystemExit(f"image response has no URL: {json.dumps(data)[:1000]}")

    summary = {"kind": "image", "model": data.get("model", args.model), "files": [], "urls": urls}
    if not args.no_download:
        ext = ".jpg" if args.format in ("jpeg", "jpg") else ".png"
        summary["files"] = [download(url, pathlib.Path(args.out), ext) for url in urls]
    emit(summary)


def extract_video_url(task: dict) -> str | None:
    content = task.get("content") or {}
    if isinstance(content, dict):
        return content.get("video_url")
    return None


def cmd_status(args: argparse.Namespace) -> None:
    task = request("GET", f"/contents/generations/tasks/{args.task_id}")
    summary = {
        "kind": "video",
        "task_id": args.task_id,
        "status": task.get("status"),
        "video_url": extract_video_url(task),
        "error": task.get("error"),
    }
    if task.get("status") == "succeeded" and summary["video_url"] and not args.no_download:
        summary["files"] = [download(summary["video_url"], pathlib.Path(args.out), ".mp4")]
    emit(summary)


def cmd_video(args: argparse.Namespace) -> None:
    text = args.prompt.strip()
    flags = []
    if args.duration:
        flags.append(f"--duration {args.duration}")
    if args.ratio:
        flags.append(f"--ratio {args.ratio}")
    if args.resolution:
        flags.append(f"--resolution {args.resolution}")
    if flags:
        text = f"{text} {' '.join(flags)}"

    content: list[dict] = [{"type": "text", "text": text}]
    if args.image:
        content.append({"type": "image_url", "image_url": {"url": image_ref(args.image)}})
    payload = {"model": args.model, "content": content}

    created = request("POST", "/contents/generations/tasks", payload)
    task_id = created.get("id")
    if not task_id:
        raise SystemExit(f"video task creation failed: {json.dumps(created)[:1000]}")

    deadline = time.monotonic() + args.timeout
    while True:
        task = request("GET", f"/contents/generations/tasks/{task_id}")
        status = task.get("status")
        if status in ("succeeded", "failed", "cancelled"):
            break
        if time.monotonic() >= deadline:
            emit({"kind": "video", "task_id": task_id, "status": status,
                  "note": "still running; poll with: status " + task_id})
            return
        time.sleep(5)

    summary = {
        "kind": "video",
        "task_id": task_id,
        "status": status,
        "video_url": extract_video_url(task),
        "error": task.get("error"),
        "files": [],
    }
    if status == "succeeded" and summary["video_url"] and not args.no_download:
        summary["files"] = [download(summary["video_url"], pathlib.Path(args.out), ".mp4")]
    emit(summary)
    if status != "succeeded":
        raise SystemExit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    image = sub.add_parser("image", help="generate or edit an image")
    image.add_argument("prompt")
    image.add_argument("--model", default=DEFAULT_IMAGE_MODEL)
    image.add_argument("--image", action="append", help="reference image path/URL; repeatable")
    image.add_argument("--size")
    image.add_argument("--format", choices=["png", "jpeg"])
    image.add_argument("--watermark", action=argparse.BooleanOptionalAction, default=None)
    image.add_argument("--out", default=str(DEFAULT_OUT))
    image.add_argument("--no-download", action="store_true")
    image.set_defaults(func=cmd_image)

    video = sub.add_parser("video", help="submit a video task and wait for it")
    video.add_argument("prompt")
    video.add_argument("--model", default=DEFAULT_VIDEO_MODEL)
    video.add_argument("--image", help="optional first-frame/reference image path or URL")
    video.add_argument("--duration", type=int)
    video.add_argument("--ratio")
    video.add_argument("--resolution")
    video.add_argument("--timeout", type=int, default=600)
    video.add_argument("--out", default=str(DEFAULT_OUT))
    video.add_argument("--no-download", action="store_true")
    video.set_defaults(func=cmd_video)

    status = sub.add_parser("status", help="query an existing video task")
    status.add_argument("task_id")
    status.add_argument("--out", default=str(DEFAULT_OUT))
    status.add_argument("--no-download", action="store_true")
    status.set_defaults(func=cmd_status)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
