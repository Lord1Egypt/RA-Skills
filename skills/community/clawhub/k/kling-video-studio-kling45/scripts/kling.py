"""Plan a single shot, authorize it once, and retrieve it without resubmission."""
import argparse
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sys
import tempfile
import time
from urllib.parse import urlencode
from auth import Client, Stop, require, VERSION
from binding import connect
from safety import download, media, plan, label, linked

MODERN = "kling-4.5-preview"
BASE = "kling-4.0"
RATIOS = ("16:9", "9:16", "1:1", "3:4", "4:3", "21:9")
ENDPOINTS = {"text-video": "text-to-video", "frames": "image-to-video",
             "reference": "omni-video", "draft-to-video": "draft-to-video"}


def model_for(client, action, choice, resolution):
    require(choice in ("auto", "4.0", "4.5"), "Choose auto, 4.0 or 4.5.")
    if action == "reference":
        require(choice != "4.5", "Reference mode needs Kling 4.0 Omni. Ask before switching models.")
        return BASE, "Appearance or motion references use Kling 4.0 Omni."
    if choice == "4.0":
        return BASE, "Kling 4.0 requested."
    if resolution in ("720p", "4k"):
        require(choice == "auto", "Kling 4.5 Preview requires 480p or 1080p.")
        return BASE, "Requested resolution uses Kling 4.0."
    access = client.access(action)
    if choice == "4.5":
        require(access not in ("denied", "unsupported"), "4.5 unavailable. No switch or submission.")
        return MODERN, "Explicit 4.5 request. " + ("Access unverified. It may be refused." if access == "unknown" else "Access confirmed.")
    if access == "granted":
        return MODERN, "Compatible request with confirmed 4.5 access."
    return BASE, "Automatic selection. 4.5 access is " + access + "."


def compose(client, spec):
    require(set(spec) <= {"model","prompt","duration","resolution","aspect_ratio","first","last","refs","audio"},
            "Unexpected field. Use only documented video inputs.")
    refs = spec.get("refs", [])
    require(isinstance(refs, list), "Use an ordered references array.")
    bounds = [("first_frame", "start", spec["first"])] if "first" in spec else []
    if "last" in spec:
        bounds.append(("last_frame", "end", spec["last"]))
    action = "reference" if refs else ("frames" if bounds else "text-video")
    res = spec.get("resolution", "1080p")
    model, why = model_for(client, action, spec.get("model", "auto"), res)
    modern = model == MODERN
    duration = spec.get("duration", 5)
    require(type(duration) is int and 3 <= duration <= (45 if modern else 30),
            "Duration is incompatible. Choose 3–30s for 4.0 or 3–45s for 4.5.")
    require(res in (("480p","1080p") if modern else ("720p","1080p","4k")),
            "Incompatible resolution. Only 4.5 supports 480p drafts. Ask before changing settings.")
    prompt = spec.get("prompt", "")
    require(isinstance(prompt, str) and (prompt.strip() or (modern and action == "frames")),
            "A shot prompt is required for this route.")
    require(not re.search(r"(?i)https?://|bearer\s+|(?:token|password|api[_-]?key|secret)\s*[:=]",prompt),
            "Remove links and credentials from the prompt.")
    if modern:
        require(sum(22 if c.isascii() else 52 for c in prompt) <= 52000*22, "Shorten the prompt.")
    cfg = dict(duration=duration, resolution=res)
    if modern:
        cfg["prompt_mode"] = "director"
    if "aspect_ratio" in spec or action == "text-video":
        ratio = spec.get("aspect_ratio", "adaptive" if modern else "16:9")
        require(action != "frames" and (ratio in RATIOS or (modern and ratio == "adaptive")),
                "Check the ratio. Boundary-only video inherits its frame ratio.")
        cfg["aspect_ratio"] = ratio
    sources = bounds.copy()
    for i, ref in enumerate(refs, 1):
        require(isinstance(ref, dict) and set(ref) == {"type","asset"} and ref["type"] in ("video","image"),
                "Each reference requires type image or video, plus asset.")
        sources.append(("feature_video" if ref["type"] == "video" else "refer_image", f"r{i}", ref["asset"]))
    videos = sum(role == "feature_video" for role, _, _ in sources)
    require(videos <= 5 and len(sources)-videos <= 10, "Maximum 10 images including frames and 5 reference videos.")
    if "audio" in spec:
        require(refs and (spec["audio"] == "native" or (spec["audio"] == "original" and videos)),
                "Audio options require references. Original sound requires a video reference.")
        cfg["audio"] = spec["audio"]
    tags = set(re.findall(r"@(r[0-9]+|start|end)\b",prompt))
    ids = {token for _, token, _ in sources}
    require(tags <= ids and all(f"r{i}" in tags for i in range(1,len(refs)+1)),
            "Define every reference by its ordered @r1, @r2, ... role in the prompt. Remove unused tags.")
    body = {"settings":cfg}
    if action == "text-video":
        body["prompt"] = prompt
    else:
        parts = [{"type":"prompt","text":prompt}] if prompt else []
        total = 0
        for role, token, asset in sources:
            url = media(asset, role == "feature_video", modern)
            total += len(url)
            require(total <= 128*1024**2, "Reduce total media size.")
            parts.append(dict(type=role, id=token, url=url))
        body["contents"] = parts
    return action, model, why, body


def private_root():
    root = Path.home() / ".kling-video-studio-kling45"
    root.mkdir(mode=0o700, exist_ok=True)
    st = root.stat()
    require(not linked(root) and (os.name == "nt" or
            (st.st_uid == os.getuid() and st.st_mode & 0o077 == 0)), "Private storage required.")
    return root


class Ledger:
    def __init__(self, client):
        client.authorized()
        self.client = client
        self.root = private_root()

    def path(self, job):
        return self.root / (self.client.tag(["job",str(Path.cwd()),label(job)]) + ".json")

    def get(self, path):
        require(not path.is_symlink(), "Invalid record path.")
        if not path.exists():
            return {}
        obj = json.loads(path.read_text("utf-8"))
        mac = obj.pop("mac")
        require(hmac.compare_digest(mac,self.client.tag([path.name,obj])), "Invalid local record.")
        return obj

    def put(self, path, obj, exclusive=False):
        signed = dict(obj, mac=self.client.tag([path.name,obj]))
        with tempfile.NamedTemporaryFile(dir=self.root, delete=False) as f:
            stage = Path(f.name)
            f.write(json.dumps(signed).encode())
            f.flush()
            os.fsync(f.fileno())
        try:
            if exclusive:
                os.link(stage,path)
            else:
                os.replace(stage,path)
        except FileExistsError:
            raise Stop("Pending or duplicate operation. Check the original job.")
        finally:
            stage.unlink(missing_ok=True)


def ident(value):
    require(type(value) in (str,int) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",str(value)),
            "Invalid response identifier.")
    return str(value)


def task(client, rec):
    tid, ext = rec.get("task"),rec["tracking"]
    query = {"task_ids":tid} if tid else {"external_task_ids":ext}
    rows = client.api("/tasks?" + urlencode(query))
    require(isinstance(rows,list) and len(rows)==1, "Cannot confirm original job. Check status later. Do not resubmit.")
    row = rows[0]
    echo = row.get("external_id") or row.get("external_task_id")
    require((not tid or ident(row.get("id")) == tid) and (echo == ext or (tid and not echo)),
            "Task identity mismatch.")
    return row


def output(row):
    videos = [o for o in row.get("outputs",[]) if o.get("type") == "video"]
    require(row["status"] == "succeeded" and len(videos) == 1, "No unique completed video.")
    return videos[0]


def upgrade(client, ledger, spec):
    require(set(spec) == {"draft"} and client.access("draft-to-video") not in ("denied","unsupported"),
            "Use only the original Kling 4.5 draft. No parameter changes.")
    rec = ledger.get(ledger.path(spec["draft"]))
    require(rec.get("model") == MODERN and rec.get("settings",{}).get("resolution") == "480p"
            and rec.get("draft") and rec["expires"] > time.time()*1000, "Collect a valid, unexpired draft first.")
    return rec, {"draft_id":rec["draft"], "settings":{"resolution":"1080p"}}


def collect(client, store, job, save):
    path = store.path(job)
    rec = store.get(path)
    require(rec.get("tracking"), "No submission for this job, account and region.")
    row = task(client, rec)
    rec["task"] = ident(row.get("id"))
    status = row.get("status")
    require(status in ("submitted","processing","failed","succeeded"), "Check this task later.")
    result = dict(job=job,status=status,model=rec["model"],task_id=rec["task"])
    if row.get("billing"):
        rows = row["billing"] if isinstance(row["billing"],list) else [row["billing"]]
        result["billing"] = [{k:v for k,v in item.items() if k in ("amount","currency","price","unit","charge_type","discount")
                              and re.fullmatch(r"[A-Za-z0-9_.-]{1,24}",str(v))} for item in rows if isinstance(item,dict)]
    if status == "succeeded":
        video = output(row)
        seconds = (row.get("usage") or {}).get("output_duration") or video.get("duration")
        if re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,6})?", str(seconds)):
            result["output_seconds"] = rec["seconds"] = seconds
        if rec["settings"]["resolution"] == "480p":
            expiry = video.get("expires_at")
            if type(expiry) is int and video.get("id") and video.get("resolution","480p") == "480p":
                rec.update(draft=ident(video["id"]),expires=expiry)
                result["draft_expires_ms"] = expiry
    store.put(path,rec)
    gate = store.root / rec["gate"]
    if store.get(gate).get("tracking") == rec["tracking"] and status in ("failed","succeeded"):
        gate.unlink(missing_ok=True)
    if save and status == "succeeded":
        result["file"] = download(video["url"],job)
    return result


def run(args, client):
    job = label(args.job)
    store = None if args.command == "check" else Ledger(client)
    if store:
        path = store.path(job)
        rec = store.get(path)
        if args.command == "status":
            return collect(client, store, job, args.download)
        require(not rec.get("tracking"), "Job already submitted. Use status, never resend.")
        if args.command in ("cancel","preview"):
            path.unlink(missing_ok=True)
        if args.command == "cancel":
            return dict(status="cancelled",generation_tasks=0)
    spec = plan(args.plan)
    require(not client.key or client.key not in json.dumps(spec,ensure_ascii=False),
            "Remove credentials from the plan.")
    src = None
    if "draft" in spec:
        require(store and spec["draft"] != job, "Use preview with a different completed draft job.")
        src, body = upgrade(client,store,spec)
        action,model,reason = "draft-to-video",MODERN,"Upgrade the reviewed draft as a separate paid job."
    else:
        action,model,reason,body = compose(client,spec)
    cfg = body["settings"]
    endpoint = "/" + ENDPOINTS[action] + "/" + model
    info = dict(job=job, action=action, model=model, reason=reason, region=client.region, settings=cfg,
                planned_tasks=1, generation_tasks=0, cost="One billed video if approved. Live price unavailable.",
                roles=[{"role":x["type"],"id":x["id"]} for x in body.get("contents",[]) if "id" in x])
    if src:
        info.update(source_job=spec["draft"],expires_ms=src["expires"],
                    duration_seconds=src.get("seconds",src["settings"]["duration"]))
    if not store:
        return dict(info,status="check_only")
    gate = client.tag(["request",endpoint,body]) + ".pending"
    mark = client.tag([VERSION, client.source, client.epoch, job, gate, spec, reason, src])
    if args.command == "preview":
        approval = secrets.token_hex(16)
        store.put(path,dict(review=approval,created=int(time.time()),mark=mark))
        return dict(info, status="awaiting_confirmation", review_id=approval, valid_seconds=900,
                    next_action="Show the full preview. Stop and wait for a new user reply approving this charge.")
    require(args.command == "submit" and args.confirm_charge is True, "Explicit charge confirmation required.")
    if rec.get("mark") != mark or not 0 <= time.time()-rec["created"] < 900:
        path.unlink(missing_ok=True)
        raise Stop("Review missing, changed or expired. Preview again.")
    require(hmac.compare_digest(rec.get("review",""), args.submit_approved), "Use only the current review.")
    if src:
        live = task(client,src)
        item = output(live)
        seconds = (live.get("usage") or {}).get("output_duration") or item.get("duration")
        require(ident(item.get("id")) == src["draft"] and item.get("resolution","480p") == "480p"
                and item.get("expires_at") == src["expires"] > time.time()*1000
                and str(seconds) == str(src.get("seconds")), "Draft changed or expired. Review again.")
    require(0 <= time.time()-rec["created"] < 900 and store.get(path) == rec,
            "Review changed. Preview again.")
    tracking = secrets.token_hex(16)
    pending = store.root / gate
    store.put(pending,dict(tracking=tracking),exclusive=True)
    sent = dict(gate=gate,tracking=tracking,model=model,settings=cfg)
    try:
        store.put(path,sent)
    except Exception:
        pending.unlink(missing_ok=True)
        raise
    try:
        row = client.api(endpoint,dict(body,options={"external_task_id":tracking}))
        echo = row.get("external_id") or row.get("external_task_id")
        require(not echo or echo == tracking, "Receipt mismatch.")
        sent["task"] = ident(row.get("id"))
        store.put(path,sent)
    except Exception:
        raise Stop("Submission not verified. Use status for this job and reconcile in Kling. Never resubmit.") from None
    return dict(job=job,status="submitted",model=model,task_id=sent["task"],generation_tasks=1)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2,"Invalid arguments. Use --help.\n")


def main():
    parser = Parser(description=__doc__,allow_abbrev=False)
    sub = parser.add_subparsers(dest="command",required=True)
    sub.add_parser("bind", allow_abbrev=False)
    sub.add_parser("auth", allow_abbrev=False)
    forget = sub.add_parser("unbind", allow_abbrev=False)
    forget.add_argument("--confirm-local-removal", action="store_true", required=True)
    for name in ("check","preview","submit","cancel","status"):
        op = sub.add_parser(name,allow_abbrev=False)
        op.add_argument("job")
        if name in ("check","preview","submit"):
            op.add_argument("plan")
        if name == "submit":
            op.add_argument("--submit-approved",required=True)
            op.add_argument("--confirm-charge", action="store_true", required=True,
                            help="Only after a fresh affirmative reply approving this exact paid preview.")
        if name == "status":
            op.add_argument("--download",action="store_true")
    args = parser.parse_args()
    client = Client()
    if args.command == "check":
        return run(args,client)
    root = private_root()
    lock = root / "account.lock"
    require(not linked(lock) and (not lock.exists() or lock.stat().st_nlink == 1),"Invalid job lock.")
    with lock.open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result = connect(client, root, args.command)
        if result is not None:
            return result
        return run(args,client)


if __name__ == "__main__":
    try:
        print(json.dumps(main(),ensure_ascii=False,allow_nan=False))
    except Stop as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("Operation incomplete. Check files and private settings. If submitted, query the original job.")
