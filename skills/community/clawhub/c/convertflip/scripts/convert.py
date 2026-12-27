"""ConvertFlip public client. Python 3.9+ and the standard library only."""
import hashlib
import hmac
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import secrets
import stat
import sys
import tempfile
import time
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


HOST = "https://fileconvert.page"
CONNECT = HOST + "/skill/connect"
MANAGE = HOST + "/app#/integrations"
BILLING = HOST + "/app#/billing"
CLIENTS = ("codex", "claude-code", "openclaw", "other")
IMAGES = {"png", "jpg", "jpeg", "webp"}
INPUTS = {
    "word-pdf": {"docx"}, "excel-pdf": {"xlsx"}, "powerpoint-pdf": {"pptx"},
    "images-pdf": IMAGES, "image-convert": IMAGES, "ocr-text": {"pdf", "png", "jpg", "jpeg"},
    **{"pdf-" + target: {"pdf"} for target in ("docx", "pptx", "xlsx", "jpg", "png", "markdown")},
}
MIB = 1024 * 1024
SECRET = r"[A-Za-z0-9_-]{43}"
FLOW = "browser-v1"
REVIEW_KEYS = {"connect": "pair", "verify": "verify", "remove": "remove"}
WINDOWS_PREFIX = "ConvertFlip/Public/"


class Failure(Exception):
    """Only fixed, non-sensitive error identifiers belong here."""


def checked(value, pattern, code="INVALID_RESPONSE"):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise Failure(code)
    return value


def identifier(value):
    return checked(value, r"[a-f0-9]{32}", "INVALID_ID")


def _windows(name, value=...):
    import ctypes as ct
    from ctypes import wintypes as w

    class Credential(ct.Structure):
        _fields_ = [
            ("Flags", w.DWORD), ("Type", w.DWORD), ("TargetName", w.LPWSTR),
            ("Comment", w.LPWSTR), ("LastWritten", w.FILETIME),
            ("CredentialBlobSize", w.DWORD), ("CredentialBlob", ct.c_void_p),
            ("Persist", w.DWORD), ("AttributeCount", w.DWORD),
            ("Attributes", ct.c_void_p), ("TargetAlias", w.LPWSTR), ("UserName", w.LPWSTR),
        ]

    api = ct.WinDLL("Advapi32.dll", use_last_error=True)
    target = WINDOWS_PREFIX + name
    if value is None:
        if not api.CredDeleteW(ct.c_wchar_p(target), 1, 0) and ct.get_last_error() != 1168:
            raise Failure("CREDENTIAL_STORE_UNAVAILABLE")
    elif value is not ...:
        blob = ct.create_string_buffer(value.encode("ascii"))
        cred = Credential(Type=1, TargetName=target, UserName="ConvertFlip", Persist=2,
                          CredentialBlobSize=len(value), CredentialBlob=ct.addressof(blob))
        if not api.CredWriteW(ct.byref(cred), 0):
            raise Failure("CREDENTIAL_STORE_UNAVAILABLE")
    else:
        ptr = ct.POINTER(Credential)()
        if not api.CredReadW(ct.c_wchar_p(target), 1, 0, ct.byref(ptr)):
            if ct.get_last_error() == 1168:
                return None
            raise Failure("CREDENTIAL_STORE_UNAVAILABLE")
        try:
            return ct.string_at(ptr.contents.CredentialBlob, ptr.contents.CredentialBlobSize).decode("ascii")
        finally:
            api.CredFree(ptr)


def _private_dir():
    folder = Path.home() / ".convertflip"
    folder.mkdir(mode=0o700, exist_ok=True)
    info = folder.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Failure("UNSAFE_CREDENTIAL_STORE")
    return folder


class Credentials:
    def get(self, name):
        if os.name == "nt":
            return _windows(name)
        path = _private_dir() / ("public-" + name)
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            return None
        with os.fdopen(fd, encoding="ascii") as stream:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                    or info.st_mode & 0o077 or info.st_nlink != 1 or info.st_size > 2400):
                raise Failure("UNSAFE_CREDENTIAL_STORE")
            return stream.read(2400)

    def __setitem__(self, name, value):
        if os.name == "nt":
            return _windows(name, value)
        path = _private_dir() / ("public-" + name)
        if value is None:
            path.unlink(missing_ok=True)
            return
        fd, temp = tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="ascii") as stream:
                stream.write(value)
            os.replace(temp, path)
        finally:
            Path(temp).unlink(missing_ok=True)

    def guest(self):
        # Serialize the first launch across installed copies on this system.
        if os.name == "nt":
            import ctypes as ct
            from ctypes import wintypes as w
            kernel = ct.WinDLL("kernel32.dll")
            kernel.CreateMutexW.restype = w.HANDLE
            handle = kernel.CreateMutexW(None, False, ct.c_wchar_p("Local\\ConvertFlipPublicGuest"))
            if not handle:
                raise Failure("CREDENTIAL_STORE_UNAVAILABLE")
            try:
                if kernel.WaitForSingleObject(w.HANDLE(handle), 5000) not in (0, 128):
                    raise Failure("CREDENTIAL_STORE_UNAVAILABLE")
                try:
                    return guest_token(self)
                finally:
                    kernel.ReleaseMutex(w.HANDLE(handle))
            finally:
                kernel.CloseHandle(w.HANDLE(handle))
        import fcntl
        fd = os.open(_private_dir() / "public.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "r+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return guest_token(self)


def guest_token(store):
    token = store.get("guest")
    if token is None:
        store["guest"] = token = "cfg_" + secrets.token_urlsafe(32)
    return checked(token, "cfg_" + SECRET, "INVALID_GUEST_CREDENTIAL")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(opener, context, method, body, token=None):
    headers = {"Content-Type": "application/json", **context, "X-ConvertFlip-Flow": FLOW}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = Request(HOST + "/v1/skill/public/" + method, json.dumps(body).encode(), headers)
    with opener.open(request, timeout=120) as response:
        return json.loads(response.read(MIB))


def http_error(exc):
    code = {401: "REAUTHORIZE", 402: "QUOTA_EXCEEDED", 403: "PERMISSION_DENIED",
            404: "UNAVAILABLE", 413: "FILE_TOO_LARGE", 415: "UNSUPPORTED_FORMAT",
            426: "UPDATE_CLIENT", 429: "RATE_LIMITED"}.get(exc.code, "REQUEST_FAILED")
    try:
        detail = json.loads(exc.read(8192))["error"]["code"]
        if detail in {"MALFORMED_FILE", "FILE_TOO_LARGE", "UNSUPPORTED_FORMAT", "ZIP_BOMB_DETECTED",
                      "MALWARE_DETECTED", "MACRO_BLOCKED", "PASSWORD_PROTECTED", "TOO_MANY_PAGES",
                      "FILES_PENDING", "IDEMPOTENCY_CONFLICT", "SKILL_PAUSED", "SLOW_DOWN"}:
            code = detail
    except Exception:
        pass  # Proxies can return HTML. Do not echo arbitrary response data.
    return {"error": code, "http_status": exc.code}


def transfer_error(exc, ref, identity):
    result = {**ref, "identity": identity, "status": "check_status", "error": "TRANSFER_INTERRUPTED"}
    if isinstance(exc, HTTPError):
        result.update(http_error(exc))
    return result


def open_browser(url):
    checked(url, re.escape(HOST + "/skill/") + r"(?:connect#[A-Z0-9]{8}|(?:verify|remove)#" + SECRET + ")")
    if os.name != "nt":
        return False  # Use --review in a private terminal on other hosts.
    try:
        os.startfile(url)
        return True
    except (OSError, NotImplementedError):
        return False


def _record(store, kind):
    key = REVIEW_KEYS[kind]
    data = json.loads(store.get(key) or "null")
    if data and (data.get("flow") != FLOW or data.get("purpose") != kind):
        # Never resume a pairing started before private browser confirmation.
        store[key] = None
        return None
    return data


def _binding(record, token):
    # Bind the ticket, purpose, expiry, owner and exact request or batch.
    scope = {k: v for k, v in record.items() if k != "binding"}
    return hmac.new(token.encode(), json.dumps(scope, sort_keys=True).encode(), "sha256").hexdigest()


def _review_url(kind, record, store):
    if not record or record["expires"] <= time.time():
        raise Failure("REVIEW_EXPIRED")
    if kind == "connect":
        if store.get("account"):
            raise Failure("REVIEW_CHANGED")
        return CONNECT + "#" + checked(record["user"], r"[A-Z0-9]{8}")
    owner = record["identity"]
    if owner not in ("guest", "account"):
        raise Failure("REVIEW_CHANGED")
    token = store.get(owner)
    if not token or not hmac.compare_digest(record["binding"], _binding(record, token)):
        raise Failure("REVIEW_CHANGED")
    return HOST + "/skill/" + kind + "#" + checked(record["ticket"], SECRET)


def _launch(data, kind, record, store):
    url = _review_url(kind, record, store)
    return data.get("environment") == "local" and data.get("open_browser") is True and open_browser(url)


def _request_review(kind, data, info, ref, identity, token, store):
    status, field = (("verification_required", "verification_url") if kind == "verify"
                     else ("review_required", "review_url"))
    if info.get("status") != status:
        raise Failure("REVIEW_UNAVAILABLE")
    prefix = HOST + "/skill/" + kind + "#"
    url = checked(info.get(field), re.escape(prefix) + SECRET)
    ttl = min(300, int(info["expires_in"]))
    record = dict(flow=FLOW, purpose=kind, identity=identity, ticket=url[len(prefix):],
                  expires=int(time.time()) + ttl, **ref)
    record["binding"] = _binding(record, token)
    store[kind] = json.dumps(record)
    return dict(status=status, browser_opened=_launch(data, kind, record, store), expires_in=ttl,
                identity=identity, **ref)


def _terminal():
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise Failure("PRIVATE_TERMINAL_REQUIRED")


def review(kind, store):
    _terminal()
    if kind not in REVIEW_KEYS:
        raise Failure("INVALID_REVIEW")
    record = _record(store, kind)
    _review_url(kind, record, store)
    if kind == "connect":
        client = record["context"]["X-ConvertFlip-Client"]
        env = record["environment"]
        if client not in CLIENTS or env not in ("local", "remote", "sandbox"):
            raise Failure("REVIEW_CHANGED")
        target = f"connect {client} ({env})"
    elif kind == "verify":
        target = "verify request " + identifier(record["request_id"])
    else:
        target = "review cloud deletion for batch " + identifier(record["batch_id"])
    if input(f"Private terminal only. Type YES to show the link to {target}: ") != "YES":
        raise Failure("REVIEW_CANCELLED")
    _terminal()
    if _record(store, kind) != record:
        raise Failure("REVIEW_CHANGED")
    print(_review_url(kind, record, store))


def _clear_account(store):
    store["pair"] = store["account"] = store["last_account"] = None
    for key in ("verify", "remove"):
        record = _record(store, key)
        if record and record["identity"] == "account":
            store[key] = None


def disconnect(store):
    _terminal()
    account = store.get("account")
    if input("Type YES to clear local account access and pending pairing on this host: ") != "YES":
        raise Failure("DISCONNECT_CANCELLED")
    _terminal()
    if store.get("account") != account:
        raise Failure("REVIEW_CHANGED")
    _clear_account(store)
    print("Signed out locally. Revoke device access at " + MANAGE)


def pairing(data, opener, context, store):
    def connection(status):
        token = checked(store.get("account"), "cfsk_" + SECRET, "REAUTHORIZE")
        try:
            detail = quota(lambda method, args: post(opener, context, method, args, token), "account")
        except HTTPError as exc:
            if exc.code != 401:
                raise
            return {"status": "reauthorize", "next_action": "confirm_logout_then_login", "revoke_url": MANAGE}
        return {"status": status, **detail}

    if data["action"] == "logout":
        if data.get("confirmed") is not True:
            raise Failure("CONFIRM_LOGOUT")
        account = store.get("account")
        if account and connection("connected")["status"] == "reauthorize" and store.get("account") == account:
            _clear_account(store)
            return {"status": "signed_out_locally", "revoke_url": MANAGE}
        return {"status": "disconnect_required", "revoke_url": MANAGE}
    if store.get("account"):
        return connection("already_connected")
    pending = _record(store, "connect")
    now = int(time.time())
    if data["action"] == "login":
        env = data.get("environment")
        if env not in ("local", "remote", "sandbox"):
            raise Failure("SPECIFY_ENVIRONMENT")
        client = context["X-ConvertFlip-Client"]
        if (not pending or pending["expires"] <= now or pending["environment"] != env
                or pending["context"] != context):
            guest = store.get("guest") if "X-ConvertFlip-Analytics" not in context else None
            info = post(opener, context, "connect", {"client": client, "environment": env},
                        checked(guest, "cfg_" + SECRET) if guest else None)
            if info["verification_uri"] != CONNECT:
                raise Failure("INVALID_PAIRING_RESPONSE")
            pending = dict(flow=FLOW, purpose="connect", device=checked(info["device_code"], SECRET),
                           environment=env, context=context,
                           user=checked(info["user_code"], r"[A-Z0-9]{8}"), interval=max(5, int(info["interval"])),
                           expires=now + min(600, int(info["expires_in"])))
            store["pair"] = json.dumps(pending)
        return dict(status="pending", browser_opened=_launch(data, "connect", pending, store),
                    expires_in=pending["expires"] - now, interval=pending["interval"], environment=env, client=client)
    if not pending:
        raise Failure("START_LOGIN_FIRST")
    if now >= pending["expires"]:
        store["pair"] = None
        return {"status": "expired"}
    original = pending["context"]["X-ConvertFlip-Client"]
    if original not in CLIENTS or data.get("client", original) != original:
        raise Failure("USE_ORIGINAL_PAIRING_CLIENT")
    context["X-ConvertFlip-Client"] = original
    if "X-ConvertFlip-Analytics" in pending["context"]:
        context["X-ConvertFlip-Analytics"] = "off"
    info = post(opener, context, "poll", {"device_code": checked(pending["device"], SECRET)})
    status = checked(info["status"], "pending|approved|denied|expired")
    if status == "pending":
        return dict(status=status, browser_opened=False, interval=pending["interval"],
                    expires_in=pending["expires"] - now, environment=pending["environment"], client=original)
    if status == "approved":
        store["account"] = checked(info["token"], "cfsk_" + SECRET)
    store["pair"] = None
    return connection(status) if status == "approved" else {"status": status}


def snapshot(path, limit):
    if not path.is_absolute() or path.is_symlink() or not path.is_file():
        raise Failure("INVALID_INPUT")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or not info.st_size:
            raise Failure("INVALID_INPUT")
        if info.st_size > limit:
            raise Failure("FILE_TOO_LARGE")
        content = stream.read(info.st_size + 1)
        if len(content) != info.st_size:
            raise Failure("INPUT_CHANGED")
        return content


def inspect_items(items, limit):
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        raise Failure("INVALID_ITEMS")
    operations, files, sources = [], [], []
    for item in items:
        tool, names = item["tool"], item["files"]
        if (tool not in INPUTS or not isinstance(names, list)
                or not 1 <= len(names) <= (16 if tool == "images-pdf" else 1)
                or len(files) + len(names) > 100):
            raise Failure("INVALID_ITEMS")
        op = {"tool": tool, "count": len(names)}
        if tool == "image-convert":
            if item.get("target") not in ("jpeg", "png", "webp"):
                raise Failure("INVALID_TARGET")
            op["target"] = item["target"]
        if tool in ("ocr-text", "pdf-markdown") and "language" in item:
            if item["language"] not in ("eng", "chi_sim", "eng+chi_sim", "chi_sim+eng"):
                raise Failure("INVALID_LANGUAGE")
            op["language"] = item["language"]
        if set(item) != (set(op) - {"count"}) | {"files"}:
            raise Failure("INVALID_OPTIONS")
        total = 0
        for name in names:
            path = Path(name)
            if path.suffix[1:].lower() not in INPUTS[tool]:
                raise Failure("UNSUPPORTED_FORMAT")
            content = snapshot(path, min(limit, 32 * MIB - total))
            total += len(content)
            files.append((path, hashlib.sha256(content).hexdigest()))
        operations.append(op)
        sources.append(Path(names[0]))
    return operations, files, sources


def ticket(url, action):
    prefix = re.escape(HOST + "/v1/ai/" + action + "?token=")
    return checked(url, prefix + r"[A-Za-z0-9_=-]{1,1024}", "INVALID_TICKET")


def upload(opener, path, digest, slot, limit):
    content = snapshot(path, limit)
    if hashlib.sha256(content).hexdigest() != digest:
        raise Failure("INPUT_CHANGED")
    name = "input-" + str(slot["index"]) + path.suffix.lower()
    request = Request(ticket(slot["url"], "upload"), data=content, method="PUT", headers={
        "Content-Type": "application/octet-stream", "Content-Length": str(len(content)), "X-File-Name": name})
    with opener.open(request, timeout=120) as response:
        if response.status != 204:
            raise Failure("UPLOAD_REJECTED")


def download(opener, job, directory, stem, context):
    if not job.get("download_url"):
        raise Failure("OUTPUT_UNAVAILABLE")
    suffix = Path(job["filename"]).suffix.lower()
    if suffix not in {".pdf", ".docx", ".xlsx", ".pptx", ".zip", ".jpg", ".jpeg", ".png",
                      ".webp", ".md", ".txt"}:
        raise Failure("UNEXPECTED_OUTPUT_TYPE")
    headers = {"X-ConvertFlip-Analytics": "off"} if "X-ConvertFlip-Analytics" in context else {}
    request = Request(ticket(job["download_url"], "download"), headers=headers)
    with opener.open(request, timeout=120) as response:
        if response.status != 200:
            raise Failure("DOWNLOAD_REJECTED")
        content = response.read(48 * MIB + 1)
        if (not 0 < len(content) <= 48 * MIB
                or len(content) != int(response.headers.get("Content-Length", len(content)))
                or hashlib.sha256(content).hexdigest() != response.headers.get("ETag", "").strip('"')):
            raise Failure("INCOMPLETE_OUTPUT")
    for number in range(1000):
        output = directory / (stem + (f" ({number})" if number else "") + suffix)
        try:
            fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        except FileExistsError:
            continue
        try:
            with os.fdopen(fd, "wb") as dest:
                dest.write(content)
                dest.flush()
                os.fsync(dest.fileno())
        except BaseException:
            output.unlink(missing_ok=True)
            raise
        return str(output)
    raise Failure("OUTPUT_NAME_CONFLICT")


def quota(call, identity):
    q = call("quota", {})
    if q["identity"] != identity:
        raise Failure("IDENTITY_MISMATCH")
    result = dict(identity=identity, remaining_conversions=q["remaining_conversions"],
                  max_file_bytes=min(32 * MIB, int(q["max_file_bytes"])),
                  retention_seconds=int(q["retention_seconds"]))
    if identity == "account":
        result.update(device_suffix=identifier(q["device_id"])[-8:], cycle_end=q.get("cycle_end"),
                      subscription_active=q.get("subscription_active"), offer_key=q.get("offer_key"))
        if result["subscription_active"] is False:
            result["membership_url"] = BILLING
    return result


def run(data, opener, store=None):
    if store is None:
        store = Credentials()
    action, client = data.get("action", "plan"), data.get("client", "other")
    if client not in CLIENTS:
        raise Failure("INVALID_CLIENT")
    source = data.get("source", "unknown")
    if source not in ("github", "skills.sh", "clawhub", "unknown"):
        raise Failure("INVALID_SOURCE")
    context = {"X-ConvertFlip-Client": client, "X-ConvertFlip-Source": source}
    if not isinstance(data.get("analytics", True), bool):
        raise Failure("INVALID_ANALYTICS")
    if data.get("analytics") is False:
        context["X-ConvertFlip-Analytics"] = "off"
    if action in ("login", "poll", "logout"):
        return pairing(data, opener, context, store)
    if action not in ("quota", "plan", "convert", "status", "download", "cancel", "delete", "last"):
        raise Failure("INVALID_ACTION")
    if action == "plan" and "request_id" in data:
        raise Failure("PLAN_GENERATES_REQUEST_ID")
    if action in ("convert", "delete") and data.get("confirmed") is not True:
        raise Failure("CONFIRM_" + action.upper())
    wait = data.get("wait_seconds", 120 if action == "convert" else 0)
    if type(wait) is not int or not 0 <= wait <= 120:
        raise Failure("INVALID_WAIT")
    account = store.get("account")
    identity = data.get("identity", "account" if account else "guest")
    if identity == "account":
        token = checked(account, "cfsk_" + SECRET, "REAUTHORIZE")
    elif identity == "guest" and not (account and action in ("plan", "convert")):
        token = store.guest() if isinstance(store, Credentials) else guest_token(store)
    else:
        raise Failure("CHECK_IDENTITY")

    def call(method, args):
        return post(opener, context, method, args, token)

    if action == "last":
        return {"identity": identity, "batch_id": store.get("last_" + identity)}
    if action == "quota":
        return quota(call, identity)
    directory = None
    if "output_dir" in data or action == "download":
        directory = Path(data.get("output_dir", ""))
        if not directory.is_absolute() or directory.is_symlink() or not directory.is_dir():
            raise Failure("INVALID_OUTPUT_DIRECTORY")
    sources = []
    if action in ("plan", "convert"):
        q = quota(call, identity)
        limit = q["max_file_bytes"]
        operations, files, sources = inspect_items(data["items"], limit)
        if action == "plan":
            left = q["remaining_conversions"]
            q.update(tasks=len(operations), files=len(files), destination=HOST)
            if left is not None and len(operations) > left:
                return {**q, "status": "insufficient_quota"}
            request_id = secrets.token_hex(16)
        else:
            request_id = identifier(data["request_id"])
        # The confirmation is local. Never send original paths or their hashes.
        scope = [context, request_id, q["retention_seconds"], data.get("output_dir"),
                 operations, [(str(path), digest) for path, digest in files]]
        approval = hmac.new(token.encode(), json.dumps(scope).encode(), "sha256").hexdigest()
        if action == "plan":
            return {**q, "status": "confirmation_required", "request_id": request_id, "approval": approval}
        if not hmac.compare_digest(approval, data.get("approval", "")):
            raise Failure("CHECK_FILES_AND_ACCOUNT")
        state = call("prepare_conversions", {"request_id": request_id, "items": operations})
        if state["status"] == "verification_required":
            return _request_review("verify", data, state, {"request_id": request_id}, identity, token, store)
        ref = {"batch_id": identifier(state["batch_id"])}
        store["last_" + identity] = ref["batch_id"]
        challenge = _record(store, "verify")
        if challenge and challenge["request_id"] == request_id and challenge["identity"] == identity:
            store["verify"] = None
        if state["status"] == "awaiting_upload":
            slots = state["uploads"]
            if [s["index"] for s in slots] != list(range(len(files))):
                raise Failure("INVALID_SLOTS")
            try:
                for (path, digest), slot in zip(files, slots):
                    if not slot["uploaded"]:
                        upload(opener, path, digest, slot, limit)
            except (OSError, HTTPException) as exc:
                error = transfer_error(exc, ref, identity)
                if isinstance(exc, HTTPError) and exc.code in (400, 413, 415, 422):
                    # Another retry may have submitted it. Only release an unsubmitted hold.
                    try:
                        closed = call("cancel_conversions", {**ref, "if_awaiting_upload": True})
                        error.update(status=closed["status"], remaining_conversions=closed["remaining_conversions"])
                    except (OSError, HTTPException, ValueError, KeyError):
                        pass  # Preserve the batch reference if the release could not be confirmed.
                return error
            try:
                state = call("submit_conversions", ref)
            except (OSError, HTTPException, ValueError) as exc:
                return transfer_error(exc, ref, identity)
    else:
        ref = {"batch_id": identifier(data["batch_id"])}
        if action == "delete":
            return _request_review("remove", data, call("request_deletion", ref), ref, identity, token, store)
        state = call("cancel_conversions" if action == "cancel" else "conversion_status", ref)
    end, delay = time.monotonic() + wait, 2
    while state["status"] in ("queued", "running") and time.monotonic() + delay <= end:
        time.sleep(delay)
        delay = min(15, delay * 2)
        try:
            state = call("conversion_status", ref)
        except (OSError, HTTPException, ValueError) as exc:
            return transfer_error(exc, ref, identity)
    if state["batch_id"] != ref["batch_id"] or (sources and len(sources) != len(state["jobs"])):
        raise Failure("INVALID_BATCH")
    results = []
    for index, job in enumerate(state["jobs"]):
        result = {"status": job["status"], "error_code": job.get("error_code")}
        if job.get("expires_at"):
            result["expires_at"] = int(job["expires_at"])
        if action in ("convert", "download") and job["status"] == "succeeded":
            job_id = identifier(job["id"])
            stem = sources[index].stem if sources else "ConvertFlip-" + job_id[:10]
            try:
                result["saved"] = download(opener, job, directory or sources[index].parent, stem, context)
            except Failure as exc:
                result["error_code"] = str(exc)
            except (OSError, HTTPException, ValueError):
                result["error_code"] = "RETRY_DOWNLOAD"
            else:
                try:
                    call("delivered", {**ref, "job_id": job_id})
                except Exception:
                    pass  # A missing receipt does not invalidate a verified local file.
        results.append(result)
    return {**ref, "status": state["status"], "identity": identity,
            "remaining_conversions": state["remaining_conversions"], "jobs": results}


def main():
    try:
        if sys.argv[1:] == ["--id"]:
            print(secrets.token_hex(16))
            return 0
        root = Path(__file__).resolve().parents[1]
        if any((root / name).exists() for name in ("activation.txt", "device.txt")):
            raise Failure("PERSONAL_INSTALL_CONFLICT")
        if len(sys.argv) == 3 and sys.argv[1] == "--review":
            review(sys.argv[2], Credentials())
            return 0
        if sys.argv[1:] == ["--disconnect"]:
            disconnect(Credentials())
            return 0
        if sys.argv[1:]:
            raise Failure("USE_JSON_STDIN")
        raw = sys.stdin.buffer.read(262145)
        if len(raw) > 262144:
            raise Failure("REQUEST_TOO_LARGE")
        data = json.loads(raw.decode("utf-8-sig"))
        result = run(data, build_opener(NoRedirect()))
        print(json.dumps(result))
        return int("error" in result)
    except Failure as exc:
        error = {"error": str(exc)}
    except HTTPError as exc:
        error = http_error(exc)
    except Exception:
        # Transport exceptions can include private URLs. Never echo raw messages.
        error = {"error": "CHECK_INPUT_CONNECTION_OR_STORAGE"}
    print(json.dumps(error))
    return 1


if __name__ == "__main__":
    sys.exit(main())
