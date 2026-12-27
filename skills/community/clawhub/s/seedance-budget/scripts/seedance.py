#!/usr/bin/env python3
"""Seedance video generation with a spending limit. Python 3.9+, standard library only."""
import argparse
import datetime
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = os.environ.get("PXROUTER_BASE_URL", "https://pxrouter.com").rstrip("/")
PRICES_CHECKED = "2026-12-22"
PRICES_URL = "https://pxrouter.com/en/docs/yh/"

# USD per second of video, from the public price table.
PRICES = {
    "seedance-2.6-yh": {"720p": 0.0589, "1080p": 0.1514, "4k": 0.2341},
    "seedance-2.6-flash-yh": {"720p": 0.0112, "1080p": 0.0435},
    "seedance-2.5-stable-yh": {"480p": 0.0550, "720p": 0.0620, "1080p": 0.1290, "4k": 0.2243},
    "seedance-2.5-yh": {"480p": 0.0322, "720p": 0.0435, "1080p": 0.1107, "4k": 0.1963},
    "seedance-2.5-flash-yh": {"480p": 0.0210, "720p": 0.0294},
    "seedance-2.0-yh": {"480p": 0.0196, "720p": 0.0322, "1080p": 0.0673, "4k": 0.1822},
    "seedance-2.0-fast-yh": {"480p": 0.0140, "720p": 0.0210},
    "seedance-2.0-mini-yh": {"480p": 0.0126, "720p": 0.0196},
}
RATIOS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]
DONE = {"succeeded", "failed", "cancelled", "expired"}
UNCHARGED = {"failed", "cancelled", "expired", "rejected"}


class Stop(Exception):
    pass


def ledger_path():
    return Path(os.environ.get("SEEDANCE_LEDGER", "seedance-ledger.json"))


def load_ledger():
    path = ledger_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise Stop(f"{path} is not valid JSON. Fix or move it before generating, so spending stays accurate.")
    if not isinstance(data, list):
        raise Stop(f"{path} is not a ledger file.")
    return data


def save_ledger(rows):
    path = ledger_path()
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def set_status(task_id, **fields):
    rows = load_ledger()
    for row in rows:
        if row["id"] == task_id:
            row.update(fields)
            save_ledger(rows)
            return True
    return False


def spent(rows):
    return sum(r["usd"] for r in rows if r["status"] not in UNCHARGED)


def cost(model, resolution, seconds, ref_seconds=0.0):
    if model not in PRICES:
        raise Stop(f"Unknown model {model}. Choose from: {', '.join(PRICES)}")
    if resolution not in PRICES[model]:
        raise Stop(f"{model} has no {resolution}. Available: {', '.join(PRICES[model])}")
    longest = 15 if model.startswith("seedance-2.0") else 30
    if not 4 <= seconds <= longest:
        raise Stop(f"{model} takes 4 to {longest} seconds.")
    if ref_seconds < 0:
        raise Stop("--ref-seconds cannot be negative.")
    return PRICES[model][resolution] * (seconds + ref_seconds)


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward the API key to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
            if (a.scheme, a.netloc) != (b.scheme, b.netloc):
                new.headers.pop("Authorization", None)
                new.unredirected_hdrs.pop("Authorization", None)
        return new


OPENER = urllib.request.build_opener(SafeRedirect)


def open_url(method, path, body=None, timeout=60):
    key = os.environ.get("PXROUTER_API_KEY")
    if not key:
        raise Stop("Set PXROUTER_API_KEY first. Create a key in the Value line group at https://cn.pxrouter.com/")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("User-Agent", "seedance-budget/0.1")
    if data:
        req.add_header("Content-Type", "application/json")
    return OPENER.open(req, timeout=timeout)


def reason(err):
    try:
        detail = json.loads(err.read().decode("utf-8", "replace"))
        message = detail["error"]["message"]
    except Exception:
        message = err.reason
    return f"HTTP {err.code}: {message}"


def get(path, timeout=60, attempts=4):
    """GET is safe to retry."""
    for i in range(attempts):
        try:
            return open_url("GET", path, timeout=timeout)
        except urllib.error.HTTPError as err:
            if (err.code == 429 or err.code >= 500) and i < attempts - 1:
                time.sleep(2 ** i * float(os.environ.get("SEEDANCE_BACKOFF", "2")))
                continue
            raise Stop(reason(err))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as err:
            if i == attempts - 1:
                raise Stop(f"Could not reach {BASE}: {err}")
            time.sleep(2 ** i * float(os.environ.get("SEEDANCE_BACKOFF", "2")))


def submit(body):
    """POST is never retried: a lost response may still be a paid task."""
    try:
        with open_url("POST", "/v1/videos", body) as res:
            data = json.load(res)
    except urllib.error.HTTPError as err:
        if err.code >= 500:
            raise Stop(f"{reason(err)}. The task may still have been created. Check your usage log before trying again.")
        raise Stop(reason(err))
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError) as err:
        raise Stop(f"No clear reply to the submit request ({err}). The task may still have been created. "
                   "Check your usage log before trying again.")
    if not data.get("id"):
        raise Stop("The reply had no task ID. Check your usage log before trying again.")
    return data["id"]


def wait(task_id, minutes):
    every = float(os.environ.get("SEEDANCE_POLL", "10"))
    end = time.monotonic() + minutes * 60
    last = None
    while True:
        with get("/v1/videos/" + urllib.parse.quote(task_id, safe="")) as res:
            data = json.load(res)
        status = data.get("status", "unknown")
        if status != last:
            print(f"{task_id}: {status}", file=sys.stderr)
            last = status
        set_status(task_id, status=status)
        if status in DONE:
            return status, (data.get("error") or {}).get("message", "")
        if time.monotonic() >= end:
            raise Stop(f"Still {status} after {minutes:g} minutes. Resume with: seedance.py resume {task_id}. "
                       "Do not submit it again.")
        time.sleep(every)


def download(task_id, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".part")
    path = "/v1/videos/" + urllib.parse.quote(task_id, safe="") + "/content"
    try:
        with get(path, timeout=300) as res, open(tmp, "wb") as f:
            while chunk := res.read(1 << 20):
                f.write(chunk)
        if tmp.stat().st_size == 0:
            raise Stop("The downloaded file was empty. Try resume again within 24 hours.")
        os.replace(tmp, out)
    finally:
        tmp.unlink(missing_ok=True)
    set_status(task_id, file=str(out))
    return out


def finish(task_id, out, minutes):
    status, message = wait(task_id, minutes)
    if status != "succeeded":
        raise Stop(f"Task {status}. {message}".strip())
    path = download(task_id, out)
    print(json.dumps({"id": task_id, "status": status, "file": str(path)}, ensure_ascii=False))


def cmd_estimate(a):
    one = cost(a.model, a.resolution, a.seconds, a.ref_seconds)
    if a.takes < 1:
        raise Stop("--takes must be at least 1.")
    print(json.dumps({"model": a.model, "resolution": a.resolution, "seconds": a.seconds,
                      "usd_per_take": round(one, 4), "takes": a.takes, "usd_total": round(one * a.takes, 4),
                      "prices_checked": PRICES_CHECKED, "prices_url": PRICES_URL}))


def cmd_plan(a):
    if a.takes < 1 or a.shots < 1:
        raise Stop("--shots and --takes must be at least 1.")
    draft = cost(a.model, a.draft, a.seconds) * a.shots * a.takes
    final = cost(a.model, a.final, a.seconds) * a.shots
    direct = cost(a.model, a.final, a.seconds) * a.shots * a.takes
    print(json.dumps({"shots": a.shots, "takes_per_shot": a.takes, "seconds": a.seconds,
                      "draft_then_final_usd": round(draft + final, 4), "all_at_final_usd": round(direct, 4),
                      "cheaper": "draft_then_final" if draft + final < direct else "all_at_final",
                      "prices_checked": PRICES_CHECKED}))


def cmd_generate(a):
    refs = {"reference_image_urls": a.ref_image, "reference_video_urls": a.ref_video,
            "reference_audio_urls": a.ref_audio}
    refs = {k: v for k, v in refs.items() if v}
    if a.last_frame and not a.first_frame:
        raise Stop("--last-frame needs --first-frame.")
    if refs and a.first_frame:
        raise Stop("Reference media cannot be combined with first or last frames.")
    if a.ref_video and not a.ref_seconds:
        raise Stop("Reference video is billed too. Add --ref-seconds with its total length.")
    for url in [a.first_frame, a.last_frame, *a.ref_image, *a.ref_video, *a.ref_audio]:
        if url and not url.startswith("https://"):
            raise Stop(f"Media must be a public https link: {url}")
    if Path(a.out).exists() and not a.overwrite:
        raise Stop(f"{a.out} already exists. Use another --out or add --overwrite.")

    usd = cost(a.model, a.resolution, a.seconds, a.ref_seconds)
    rows = load_ledger()
    used = spent(rows)
    if usd > a.max_usd:
        raise Stop(f"Estimated ${usd:.4f} is over this take's limit of ${a.max_usd:.2f}. Nothing was submitted.")
    if used + usd > a.budget:
        raise Stop(f"Estimated ${usd:.4f} plus ${used:.4f} already used is over the project budget of "
                   f"${a.budget:.2f}. Nothing was submitted.")

    body = {"model": a.model, "prompt": a.prompt, "seconds": a.seconds, "resolution": a.resolution,
            "aspect_ratio": a.ratio, "generate_audio": a.audio, **refs}
    if a.first_frame:
        body["input_reference"] = a.first_frame
    if a.last_frame:
        body["last_frame"] = a.last_frame
    if a.seed is not None:
        body["seed"] = a.seed
    if a.dry_run:
        print(json.dumps({"estimate_usd": round(usd, 4), "request": body}, indent=2, ensure_ascii=False))
        return
    if not os.environ.get("PXROUTER_API_KEY"):
        raise Stop("Set PXROUTER_API_KEY first. Create a key in the Value line group at https://cn.pxrouter.com/")

    task_id = submit(body)
    rows.append({"id": task_id, "time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                 "model": a.model, "resolution": a.resolution, "seconds": a.seconds, "usd": round(usd, 4),
                 "prompt": a.prompt, "status": "queued", "kept": False})
    save_ledger(rows)
    print(f"Submitted {task_id}, estimated ${usd:.4f}", file=sys.stderr)
    finish(task_id, a.out, a.timeout)


def cmd_keep(a):
    if not set_status(a.id, kept=True):
        raise Stop(f"{a.id} is not in {ledger_path()}.")
    cmd_report(a)


def cmd_report(_):
    rows = load_ledger()
    used, kept = spent(rows), sum(bool(r.get("kept")) for r in rows)
    print(json.dumps({"takes": len(rows), "kept": kept, "estimated_usd": round(used, 4),
                      "usd_per_kept_clip": round(used / kept, 4) if kept else None}))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def spec(s, resolution="480p"):
        s.add_argument("--model", default="seedance-2.5-yh")
        s.add_argument("--resolution", default=resolution, choices=["480p", "720p", "1080p", "4k"])
        s.add_argument("--seconds", type=int, default=5)
        s.add_argument("--ref-seconds", type=float, default=0.0, help="total length of reference video")

    s = sub.add_parser("estimate", help="price a clip without calling the API")
    spec(s)
    s.add_argument("--takes", type=int, default=1)
    s.set_defaults(run=cmd_estimate)

    s = sub.add_parser("plan", help="compare drafting low then finishing high")
    s.add_argument("--model", default="seedance-2.5-yh")
    s.add_argument("--shots", type=int, required=True)
    s.add_argument("--takes", type=int, default=3)
    s.add_argument("--seconds", type=int, default=5)
    s.add_argument("--draft", default="480p")
    s.add_argument("--final", default="720p")
    s.set_defaults(run=cmd_plan)

    s = sub.add_parser("generate", help="submit, wait and download, within budget")
    spec(s)
    s.add_argument("--prompt", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--ratio", default="16:9", choices=RATIOS)
    s.add_argument("--audio", action="store_true")
    s.add_argument("--seed", type=int)
    s.add_argument("--first-frame")
    s.add_argument("--last-frame")
    s.add_argument("--ref-image", action="append", default=[])
    s.add_argument("--ref-video", action="append", default=[])
    s.add_argument("--ref-audio", action="append", default=[])
    s.add_argument("--max-usd", type=float, default=0.50, help="limit for this take")
    s.add_argument("--budget", type=float, default=float(os.environ.get("SEEDANCE_BUDGET_USD", "3")),
                   help="limit for everything in the ledger")
    s.add_argument("--timeout", type=float, default=20, help="minutes to wait")
    s.add_argument("--overwrite", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(run=cmd_generate)

    s = sub.add_parser("resume", help="wait for and download an existing task")
    s.add_argument("id")
    s.add_argument("--out", required=True)
    s.add_argument("--timeout", type=float, default=20)
    s.set_defaults(run=lambda a: finish(a.id, a.out, a.timeout))

    s = sub.add_parser("keep", help="mark a take as usable")
    s.add_argument("id")
    s.set_defaults(run=cmd_keep)

    s = sub.add_parser("report", help="spending and cost per kept clip")
    s.set_defaults(run=cmd_report)

    a = p.parse_args(argv)
    try:
        a.run(a)
    except Stop as err:
        print(f"Stopped: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
