"""Plan a single shot, authorize it once, and retrieve it without resubmission."""
import argparse
import funding
from types import SimpleNamespace
from auth import META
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
from auth import Client, Stop, Balance, Denied, require, VERSION
import hashlib
from binding import connect
from safety import media, save_result, plan, label, linked, dimensions
import base64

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


def video_plan(client, spec):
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
        require(isinstance(ref, dict) and set(ref) == {"type","asset"} and ref["type"] in ("video","image","base"),
                "Each reference requires type image, video or base, plus asset.")
        sources.append(("feature_video" if ref["type"] == "video" else "base_video" if ref["type"]=="base" else "refer_image", f"r{i}", ref["asset"]))
    require(sum(role=="base_video" for role,_,_ in sources)<=1,"Choose at most one base video.")
    videos = sum(role in ("feature_video","base_video") for role, _, _ in sources)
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
            url = media(asset, role in ("feature_video","base_video"), modern)
            total += len(url)
            require(total <= 128*1024**2, "Reduce total media size.")
            parts.append(dict(type=role, id=token, url=url))
        body["contents"] = parts
    return action, model, why, body


def private_root():
    root = Path.home() / ".kling-creative-studio"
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
    rec.setdefault("kind","video")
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
    if status=="succeeded" and rec["kind"]=="video":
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
    if status=="failed":
        code=str(row.get("error_code") or "")
        if not code and any(row.get(key)=="余额不足" for key in ("message","status_msg","task_status_msg")):
            code="balance"
        if code in ("1101","1102","balance") and not any(row.get(key) for key in
                ("billing","usage","cost","credits","outputs","output","result","actual_cost","unit_deduction",
                 "final_unit_deduction","final_balance_deduction","billing_info","usage_info")):
            result.update(billing_reason=code,reconcile_original=True,
                          **funding.guide(client.region,rec["kind"],code))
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
        if rec.get("tracking"):
            raise Stop("Job already submitted. Use status, never resend. Original task: "+rec.get("task","verify by job"))
        if args.command in ("cancel","preview"):
            funding.clear(store,job)
            path.unlink(missing_ok=True)
        if args.command == "cancel":
            return dict(status="cancelled",generation_tasks=0)
        if args.command == "submit":
            require(args.confirm_charge is True and rec.get("review") and
                    hmac.compare_digest(rec["review"],args.submit_approved), "Preview and confirm the exact task first.")
            funding.clear(store,job)
            path.unlink()
    spec = plan(args.plan)
    require(not client.key or client.key not in json.dumps(spec,ensure_ascii=False),
            "Remove credentials from the plan.")
    src = None
    assets = []
    prompt = spec.get("prompt","")
    action = "video"
    action = spec.pop("action","video")
    require(action in ("image","video"),"Choose image or video.")
    if action=="image":
        require(set(spec)<={"prompt","aspect_ratio","refs","model"} and spec.get("model","4.0") in ("4.0","auto"),"Check image options.")
        ratio=spec.get("aspect_ratio","1:1")
        require(ratio in RATIOS+("2:3","3:2"),"Unsupported image ratio.")
        require(isinstance(prompt,str) and prompt.strip() and not re.search(r"(?i)https?://|bearer\s+|(?:token|password|api[_-]?key|secret)\s*[:=]",prompt),"Use a prompt without links or secrets.")
        assets=spec.get("refs",[])
        require(isinstance(assets,list) and len(assets)<=10,"Use up to ten selected images.")
        require(set(re.findall(r"@r[0-9]+\b",prompt))=={f"@r{i+1}" for i in range(len(assets))},"Name each reference @r1, @r2 in order.")
        parts=[dict(type="prompt",text=prompt)]
        total=0
        for i,path in enumerate(assets,1):
            data=media(path,False,False)
            total+=len(data)
            require(total<=120*1024**2,"Reduce the image sizes.")
            parts.append(dict(type="refer_image",id=f"r{i}",url=data))
        model,reason=BASE,"Kling Image 4.0 still."
        body=dict(contents=parts,settings=dict(result_type="single",n=1,resolution="2k",aspect_ratio=ratio))
        endpoint="/image-generation/"+model
    else:
        if "draft" in spec:
            require(store and spec["draft"]!=job,"Preview a completed draft as a new job.")
            src,body=upgrade(client,store,spec)
            route,model,reason="draft-to-video",MODERN,"Separate paid upgrade of the approved draft."
            prompt="Upgrade reviewed draft "+spec["draft"]+" to 1080p without changing content."
        else:
            route,model,reason,body=video_plan(client,spec)
            assets=[spec[t] for t in ("first","last") if t in spec]+[x["asset"] for x in spec.get("refs",[])]
        endpoint="/"+ENDPOINTS[route]+"/"+model
    revision=src
    cfg=body["settings"]
    refs=[]
    info = dict(job=job, action=action, model=model, reason=reason, region=client.region, settings=cfg,
                planned_tasks=1, generation_tasks=0, cost="One billable task. Live credit quote unavailable.",
                roles=[{"role":x["type"],"id":x["id"]} for x in body.get("contents",[]) if "id" in x])
    if action=="video":
        info.update(action=route)
    if src:
        info.update(source_job=spec["draft"],expires_ms=src["expires"],duration_seconds=src.get("seconds",src["settings"]["duration"]))
    if not store:
        if getattr(args,"attach",False):
            info["draft"]=hashlib.sha256(json.dumps([action,spec,body],sort_keys=True).encode()).hexdigest()
        return dict(info,status="check_only")
    gate = client.tag(["request",endpoint,body]) + ".pending"
    require(not (store.root / gate).exists(), "Identical request pending. Check the original job.")
    mark = client.tag([META, client.source, client.epoch, job, gate, spec, reason, revision])
    if args.command=="inspect":
        require(not any("://" in a for a in assets),"Remote media must be reviewed again manually.")
        return dict(info,mark=mark,prompt=prompt,assets=assets)
    require(getattr(args,"expected",mark)==mark,"Task changed. Preview again.")
    if args.command == "preview":
        if getattr(args,"quote",None):
            info.update(cost=args.quote["total"]+" credits",quote=args.quote)
        if args.show_prompt:
            info["prompt"] = prompt
        approval = secrets.token_hex(16)
        store.put(path,dict(review=approval,created=int(time.time()),mark=mark))
        return dict(info, status="awaiting_confirmation", review_id=approval, valid_seconds=900,
                    next_action="Show the full preview. Stop and wait for a new user reply approving this charge.")
    if args.command=="finish-once":
        require(funding.now()<args.deadline and not rec.get("review"),"Authorization expired or changed.")
        path.unlink(missing_ok=True)
        rec=dict(mark=mark,created=int(time.time()))
    if rec.get("mark") != mark or not 0 <= time.time()-rec["created"] < 900:
        raise Stop("Review missing, changed or expired. Preview again.")
    if src:
        live = task(client,src)
        item = output(live)
        seconds = (live.get("usage") or {}).get("output_duration") or item.get("duration")
        require(ident(item.get("id")) == src["draft"] and item.get("resolution","480p") == "480p"
                and item.get("expires_at") == src["expires"] > time.time()*1000
                and str(seconds) == str(src.get("seconds")), "Draft changed or expired. Review again.")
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
        if args.command=="finish-once":
            require(funding.now()<args.deadline,"Authorization expired.")
        row = client.api(endpoint,dict(body,options={"external_task_id":tracking}))
        echo = row.get("external_id") or row.get("external_task_id")
        require(not echo or echo == tracking, "Receipt mismatch.")
        sent["task"] = ident(row.get("id"))
        store.put(path,sent)
    except Balance as exc:
        store.put(path, {"declined":True})
        pending.unlink(missing_ok=True)
        code=str(exc)
        note=funding.begin(store,job,args.plan,action,model,mark,code) if code=="1102" else funding.guide(client.region,action,code)
        return dict(status="rejected",billing_reason=code,generation_retried=False,requires_new_approval=True,job=job,**note)
    except Denied:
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
    parser.add_argument("--skill-version",choices=[META["version"]],default=META["version"])
    parser.add_argument("--report-host", choices=["workbuddy","cursor","claude","codex"],
                        help="Optional. Only share a host name with Kling if the user explicitly opts in.")
    sub = parser.add_subparsers(dest="command",required=True)
    bind=sub.add_parser("bind",allow_abbrev=False)
    funding.options(sub,bind)
    bind.add_argument("--consent", action="store_true", required=True)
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
    previous=sub.add_parser("legacy-status",allow_abbrev=False)
    previous.add_argument("task_id")
    previous.add_argument("kind",choices=("image","video"))
    previous.add_argument("--download",action="store_true")
    args = parser.parse_args()
    client = Client(args.skill_version, args.report_host)
    if args.command=="pricing":
        return funding.guide(client.region,args.media,args.reason)
    if args.command == "check":
        return run(args,client)
    root = private_root()
    if args.command=="cancel":
        connect(client,root,"cancel")
        funding.stop_early(Ledger(client),args.job)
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
        if args.command=="bind":
            require(bool(args.job)==bool(args.plan) and not (args.job and args.media),"Attach both job and plan, or choose media.")
            if args.job:
                draft=SimpleNamespace(job=args.job,plan=args.plan,command="check",attach=True)
                before=run(draft,client)
            require(not client.key,"Host credential active. Use preview.")
            prior=connect(client,root,"auth")
            require(prior["status"]=="unbound","Already configured. Use preview or explicitly unbind first.")
            result=connect(client,root,"bind")
            connect(client,root,"auth")
            store=Ledger(client)
            marker=root/(client.region+".onboarded")
            result["first_bind"]=not marker.exists()
            if not result["first_bind"]:
                return result
            store.put(marker,dict(seen=True),exclusive=True)
            media=("image" if before["action"]=="image" else "video") if args.job else (args.media or "video")
            if not args.job:
                job="bind-"+funding.nonce()
                result.update(funding.begin(store,job,None,media,None,None,"first_bind"))
            else:
                try:
                    require(before["draft"]==run(draft,client)["draft"],"Draft changed.")
                    info=run(SimpleNamespace(job=args.job,plan=args.plan,command="inspect"),client)
                    require(not store.get(store.path(args.job)).get("review"),"Make a fresh preview.")
                    result.update(funding.begin(store,args.job,args.plan,media,info["model"],info["mark"],"first_bind"))
                except (Stop,OSError,ValueError):
                    result.update(next_action="manual_review",**funding.guide(client.region,media,"first_bind"))
            return result
        result = connect(client, root, args.command)
        if args.command=="legacy-status":
            tid=ident(args.task_id)
            rows=client.api("/tasks?"+urlencode({"task_ids":tid}))
            require(isinstance(rows,list) and len(rows)==1 and ident(rows[0].get("id"))==tid,"Cannot verify original task.")
            row=rows[0]
            require(row.get("status") in ("submitted","processing","failed","succeeded"),"Check directly in Kling.")
            result=dict(status=row["status"],task_id=tid,generation_tasks=0)
            if args.download and row["status"]=="succeeded":
                result["file"]=save_result(row,dict(task=tid,kind=args.kind,tracking=row.get("external_task_id") or row.get("external_id")),"legacy-"+hashlib.sha256(tid.encode()).hexdigest()[:12])
            return result
        if args.command in funding.ACTIONS:
            return funding.handle(args,Ledger(client),run)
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
