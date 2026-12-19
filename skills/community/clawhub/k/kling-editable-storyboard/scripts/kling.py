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
from auth import Client, Stop, Denied, require, VERSION
import hashlib
from binding import connect
from safety import save_result, plan, label, linked, dimensions
import base64

MODERN = "kling-4.5-preview"
BASE = "kling-4.0"
RATIOS = ("16:9","9:16","1:1","2:3","3:2","3:4","4:3","21:9")


def evidence_path(client, store):
    return store.root / (client.tag(["access",client.source,client.epoch,MODERN,"frames"]) + ".json")


def remember(client, store, allowed):
    try:
        store.put(evidence_path(client,store),{"at":int(time.time()),"allowed":allowed})
    except (OSError,Stop):
        pass


def entitlement(client, store):
    if client.region != "cn":
        return "unsupported"
    if not client.key:
        return "unknown"
    now = int(time.time())
    try:
        rec = store.get(evidence_path(client,store)) if store else {}
        if rec and not 0 <= now-rec["at"] < 900:
            rec = {}
        if rec.get("allowed") is False:
            return "denied"
        raw = os.getenv("KLING_45_ACCESS")
        if raw is not None:
            require(len(raw)<=2048,"Invalid evidence.")
            data = json.loads(raw)
            flags = [data[k] for k in ("frames","animate",'video') if k in data]
            if (flags and all(type(x) is bool and x is flags[0] for x in flags)
                    and data["region"] == "cn" and type(data["checked_at"]) is int
                    and 0 <= now-data["checked_at"] < 900
                    and hmac.compare_digest(data["key_sha256"], hashlib.sha256(client.key.encode()).hexdigest())):
                return "granted" if flags[0] else "denied"
            return "unknown"
        return "granted" if rec.get("allowed") is True else "unknown"
    except (Stop, OSError, AttributeError, TypeError, KeyError, ValueError, RecursionError):
        return "unknown"


def compose(client,store,action,spec,prompt,refs):
    require(isinstance(prompt,str) and prompt.strip() and not re.search(
        r"(?i)https?://|bearer\s+|(?:token|password|api[_-]?key|secret)\s*[:=]",prompt),
        "Provide a prompt without links or secrets.")
    require(not client.key or client.key not in prompt,"Remove credentials.")
    choice = spec.get("model","auto")
    require(choice in ("auto","4.0","4.5"), "Use auto, 4.0 or 4.5.")
    contents = [dict(type="prompt",text=prompt)]
    total = 0
    valid_frames = True
    require(len(refs)<=10,"Maximum ten images.")
    for role, tag, data in refs:
        total += len(data)
        require(total<=90*1024*1024,"Reduce image sizes.")
        w,h = dimensions(data)
        valid_frames &= min(w,h)>=300 and max(w,h)*2<=min(w,h)*5
        contents.append(dict(type=role,id=tag,url=base64.b64encode(data).decode("ascii")))
    if action=="image":
        ratio = spec.get("aspect_ratio","16:9")
        require(ratio in RATIOS and choice!="4.5","Use Image 4.0 with a supported ratio.")
        cfg = dict(result_type="single",n=1,resolution="2k",aspect_ratio=ratio)
        return BASE,"Still image. Kling Image 4.0.",dict(settings=cfg,contents=contents)
    require(refs and refs[0][0]=="first_frame","Select a first frame.")
    res = spec.get("resolution","1080p")
    dur = spec.get("duration",5)
    access = entitlement(client,store)
    compatible = (valid_frames and res in ("480p","1080p")
                  and sum(22 if c.isascii() else 52 for c in prompt)<=52000*22)
    if choice=="4.0":
        model, why = BASE, "4.0 requested."
    elif choice=="4.5":
        require(compatible and access not in ("unsupported","denied"),
                "4.5 unavailable. Offer a separate 4.0 preview.")
        model, why = MODERN, "Explicit 4.5. Access "+access+"."
    elif compatible and access=="granted":
        model, why = MODERN, "Compatible with confirmed 4.5 access."
    else:
        model, why = BASE, ("4.5 access "+access+"." if compatible else "4.5 input requirements not met.")
    modern = model==MODERN
    require(type(dur) is int and 3<=dur<=(45 if modern else 30),
            "Review duration. Use 3–45 seconds for 4.5 or 3–30 for 4.0. No automatic cut.")
    require(res in (("480p","1080p") if modern else ("720p","1080p","4k")),
            "Unsupported resolution. Review options before changing the plan.")
    cfg = dict(duration=dur,resolution=res)
    if modern:
        cfg["prompt_mode"]="director"
    return model,why,dict(settings=cfg,contents=contents)


def private_root():
    root = Path.home() / ".kling-editable-storyboard"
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
        usage = row.get("usage")
        if isinstance(usage, dict):
            result["usage"] = {k:v for k,v in usage.items() if k in ("output_duration","image_count","output_count")
                               and re.fullmatch(r"[0-9.]{1,24}", str(v))}
    store.put(path,rec)
    gate = store.root / rec["gate"]
    if store.get(gate).get("tracking") == rec["tracking"] and status in ("failed","succeeded"):
        gate.unlink(missing_ok=True)
    if save and status == "succeeded":
        result["file"] = save_result(row,rec,job)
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
        if args.command == "submit":
            require(args.confirm_charge is True and rec.get("review") and
                    hmac.compare_digest(rec["review"],args.submit_approved), "Preview and confirm the exact task first.")
            path.unlink()
    spec = plan(args.plan)
    require(not client.key or client.key not in json.dumps(spec,ensure_ascii=False),
            "Remove credentials from the plan.")
    import project
    action, prompt, refs, revision = project.prepare(spec)
    model, reason, body = compose(client,store,action,spec,prompt,refs)
    cfg = body["settings"]
    endpoint = ("/image-generation/" if action == "image" else "/image-to-video/") + model
    info = dict(job=job, action=action, model=model, reason=reason, region=client.region, settings=cfg,
                planned_tasks=1, generation_tasks=0, cost="One billable task. Live credit quote unavailable.",
                roles=[{"role":x["type"],"id":x["id"]} for x in body["contents"] if "id" in x])
    if not store:
        return dict(info,status="check_only")
    gate = client.tag(["request",endpoint,body]) + ".pending"
    require(not (store.root / gate).exists(), "Identical request pending. Check the original job.")
    mark = client.tag([VERSION, client.source, client.epoch, job, gate, spec, reason, revision])
    if args.command == "preview":
        if args.show_prompt:
            info["prompt"] = body["contents"][0]["text"]
        approval = secrets.token_hex(16)
        store.put(path,dict(review=approval,created=int(time.time()),mark=mark))
        return dict(info, status="awaiting_confirmation", review_id=approval, valid_seconds=900,
                    next_action="Show the full preview. Stop and wait for a new user reply approving this charge.")
    if rec.get("mark") != mark or not 0 <= time.time()-rec["created"] < 900:
        raise Stop("Review missing, changed or expired. Preview again.")
    require(0 <= time.time()-rec["created"] < 900 and not path.exists(),
            "Review changed. Preview again.")
    tracking = secrets.token_hex(16)
    pending = store.root / gate
    store.put(pending,dict(tracking=tracking),exclusive=True)
    sent = dict(kind=action,gate=gate,tracking=tracking,model=model,settings=cfg)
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
        if model == MODERN and row.get("status") in ("submitted","processing","succeeded"):
            remember(client,store,True)
    except Denied:
        remember(client,store,False)
        store.put(path, {"declined":True})
        pending.unlink(missing_ok=True)
        raise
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
        if name == "preview":
            op.add_argument("--show-prompt",action="store_true")
        if name == "submit":
            op.add_argument("--submit-approved",required=True)
            op.add_argument("--confirm-charge", action="store_true", required=True,
                            help="Only after a fresh affirmative reply approving this exact paid preview.")
        if name == "status":
            op.add_argument("--download",action="store_true")
    import project
    project.options(sub)
    args = parser.parse_args()
    if args.command == "review":
        return project.review(args)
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
