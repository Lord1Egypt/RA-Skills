#!/usr/bin/env python3
"""APEXER OpenAPI client for agent skills (Python standard library only).

Official docs: https://apexerai.com/help?kind=OPENAPI
Environment:
  APEXER_ACCESS_KEY, APEXER_SECRET_KEY   your own key pair (Personal Center -> API Keys)
  APEXER_OPENAPI_BASE_URL                optional, defaults to https://openapi.apexerai.com
Creating a job spends credits: `create-job` and `run` only submit when --confirm is given.
The secret key, full auth headers and signatures are never printed.
"""
import argparse, base64, hashlib, hmac, json, mimetypes, os, secrets, sys, time
import urllib.error, urllib.parse, urllib.request

DEFAULT_BASE = "https://openapi.apexerai.com"
PREFIX = "/openapi/v1"
TYPES = {".png": ("image/png", "image"), ".jpg": ("image/jpeg", "image"), ".jpeg": ("image/jpeg", "image"),
         ".webp": ("image/webp", "image"), ".mp4": ("video/mp4", "video"), ".mov": ("video/quicktime", "video"),
         ".webm": ("video/webm", "video")}
DONE = {"succeeded", "partially_succeeded", "failed", "timed_out"}


def rfc3986(value: str) -> str:
    return urllib.parse.quote(value, safe="-_.~")


def canonical_target(path: str, query=None) -> str:
    """Path keeps '/', each segment UTF-8 + RFC 3986; query pairs encoded, then sorted by name and value."""
    target = "/".join(rfc3986(seg) for seg in path.split("/"))
    if query:
        pairs = sorted((rfc3986(str(k)), rfc3986(str(v))) for k, v in query)
        target += "?" + "&".join(f"{k}={v}" for k, v in pairs)
    return target


def signature_for(secret_key: str, canonical_request: str) -> str:
    digest = hmac.digest(secret_key.encode("utf-8"), canonical_request.encode("utf-8"), "sha256")
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def new_key(prefix: str) -> str:
    return f"{prefix}:{secrets.token_urlsafe(24)}"  # 16-128 chars of [A-Za-z0-9._:-]


class ApexerError(Exception):
    pass


class Client:
    def __init__(self):
        self.base = (os.environ.get("APEXER_OPENAPI_BASE_URL") or DEFAULT_BASE).rstrip("/")
        self.ak = os.environ.get("APEXER_ACCESS_KEY", "")
        self.sk = os.environ.get("APEXER_SECRET_KEY", "")

    def call(self, method, path, query=None, body=None, idempotency_key=None, signed=True):
        method = method.upper()
        raw = b"" if body is None else json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        target = canonical_target(PREFIX + path, query)
        headers = {"Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        if signed:
            if not (self.ak and self.sk):
                raise ApexerError("缺少 APEXER_ACCESS_KEY / APEXER_SECRET_KEY 环境变量，请先按 apexer-onboarding 技能配置密钥")
            ts, nonce = str(int(time.time())), secrets.token_urlsafe(24)
            canonical = "\n".join([method, target, hashlib.sha256(raw).hexdigest(), ts, nonce])
            headers.update({"X-Apexer-Access-Key": self.ak, "X-Apexer-Timestamp": ts, "X-Apexer-Nonce": nonce,
                            "X-Apexer-Signature-Method": "HMAC-SHA256",
                            "X-Apexer-Signature": signature_for(self.sk, canonical)})
        data = raw if (body is not None or method in ("POST", "PUT")) else None
        req = urllib.request.Request(self.base + target, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8") or "{}")
                status = resp.status
        except urllib.error.HTTPError as err:
            try:
                payload = json.loads(err.read().decode("utf-8") or "{}")
            except ValueError:
                payload = {"success": False, "message": f"HTTP {err.code}"}
            status = err.code
        if not payload.get("success"):
            e = payload.get("error") or {}
            raise ApexerError(json.dumps({"http_status": status, "code": e.get("code"), "message": payload.get("message"),
                                          "retryable": e.get("retryable"), "request_id": payload.get("request_id")},
                                         ensure_ascii=False))
        return payload


def put_file(upload_url, method, required_headers, data):
    req = urllib.request.Request(upload_url, data=data, method=(method or "PUT").upper(), headers=dict(required_headers or {}))
    with urllib.request.urlopen(req, timeout=300) as resp:
        etag = resp.headers.get("ETag")
    if not etag:
        raise ApexerError("上传成功但未返回 ETag，无法确认上传，请按原 upload_id 稍后重试确认")
    return etag


def upload(client, path, idem=None):
    ext = os.path.splitext(path)[1].lower()
    if ext not in TYPES:
        raise ApexerError(f"不支持的文件类型 {ext}，支持：{', '.join(sorted(TYPES))}")
    content_type, media_kind = TYPES[ext]
    data = open(path, "rb").read()
    idem = idem or new_key("upload")
    intent = client.call("POST", "/assets/uploads", body={
        "purpose": "workflow_reference", "file_name": os.path.basename(path), "media_kind": media_kind,
        "content_type": content_type, "content_length": len(data)}, idempotency_key=idem)["data"]
    etag = put_file(intent["upload_url"], intent.get("method"), intent.get("required_headers"), data)
    done = client.call("POST", f"/assets/uploads/{intent['upload_id']}/complete", body={"etag": etag})
    return {"file": path, "upload_id": intent["upload_id"], "idempotency_key": idem, "result": done.get("data"),
            "request_id": done.get("request_id")}


def parse_pairs(items, sep="="):
    out = []
    for item in items or []:
        if sep not in item:
            raise ApexerError(f"参数格式应为 key{sep}value：{item}")
        k, v = item.split(sep, 1)
        out.append((k.strip(), v.strip()))
    return out


def quote(client, mode, assets, outputs, prompt, settings):
    body = {"mode": mode, "input_asset_ids": assets,
            "outputs": [{"ref": r, "count": int(c)} for r, c in parse_pairs(outputs)],
            "settings": dict(parse_pairs(settings))}
    if prompt is not None:
        body["prompt"] = prompt
    return client.call("POST", "/creation/quotes", body=body)


def wait_job(client, job_id, max_wait):
    delay, start = 5, time.time()
    while True:
        job = client.call("GET", f"/creation/jobs/{job_id}")["data"]
        if job.get("status") in DONE or time.time() - start > max_wait:
            return job
        time.sleep(delay)
        delay = min(delay * 1.5, 30)


def all_results(client, job_id, with_urls=True):
    items, after = [], 0
    while True:
        page = client.call("GET", f"/creation/jobs/{job_id}/results", query=[("after_seq", str(after))])["data"]
        items.extend(page.get("items") or [])
        after = page.get("next_after_seq", after)
        if not page.get("has_more"):
            break
    if with_urls:
        for item in items:
            for art in item.get("artifacts") or []:
                art["access"] = client.call("GET", f"/assets/{art['asset_id']}/access-url").get("data")
    return items


def selftest():
    """Offline check against the fixed vector published in the official signing guide."""
    target = canonical_target("/openapi/v1/jobs/作业", [("empty", ""), ("q", "a b"), ("q", "a+b"), ("tag", "图像"), ("tag", "视频")])
    want_target = "/openapi/v1/jobs/%E4%BD%9C%E4%B8%9A?empty=&q=a%20b&q=a%2Bb&tag=%E5%9B%BE%E5%83%8F&tag=%E8%A7%86%E9%A2%91"
    canonical = "\n".join(["POST", target, "4d7ccb7cc2b29e6cb2759b6af61d944303f5116a0e0b616adb52203576fb7ae2",
                           "1787738400", "01K3TESTNONCE_abc-~"])
    sig = signature_for("sk_test_0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdef", canonical)
    ok = target == want_target and sig == "1nrxQ1GnRgywhSnwEl_srWFk5-HhDBZjVVSqL8_BdSI"
    return {"canonical_target_ok": target == want_target, "signature_ok": sig == "1nrxQ1GnRgywhSnwEl_srWFk5-HhDBZjVVSqL8_BdSI", "ok": ok}


def main(argv=None):
    ap = argparse.ArgumentParser(description="APEXER OpenAPI client (credits are only spent with --confirm)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest", help="offline signature check against the official fixed vector")
    sub.add_parser("version", help="GET /version (no signature)")
    for name in ("balance", "catalog", "pricing"):
        sub.add_parser(name)
    p = sub.add_parser("upload"); p.add_argument("files", nargs="+"); p.add_argument("--idempotency-key")
    p = sub.add_parser("quote"); p.add_argument("--mode", required=True); p.add_argument("--asset", action="append", default=[])
    p.add_argument("--output", action="append", required=True, help="ref=count, from catalog outputs")
    p.add_argument("--prompt"); p.add_argument("--setting", action="append", default=[], help="key=value, from catalog settings")
    p = sub.add_parser("create-job"); p.add_argument("--quote-id", required=True); p.add_argument("--idempotency-key")
    p.add_argument("--confirm", action="store_true", help="required: the user has seen and accepted the quoted credits")
    p = sub.add_parser("job"); p.add_argument("job_id")
    p = sub.add_parser("wait"); p.add_argument("job_id"); p.add_argument("--max-wait", type=int, default=600)
    p = sub.add_parser("results"); p.add_argument("job_id"); p.add_argument("--no-urls", action="store_true")
    p = sub.add_parser("file-url"); p.add_argument("asset_id"); p.add_argument("--download", action="store_true")
    p = sub.add_parser("run", help="upload -> quote; with --confirm also create job, wait and fetch results")
    p.add_argument("files", nargs="+"); p.add_argument("--mode", required=True); p.add_argument("--output", action="append", required=True)
    p.add_argument("--prompt"); p.add_argument("--setting", action="append", default=[])
    p.add_argument("--confirm", action="store_true"); p.add_argument("--max-wait", type=int, default=600)
    a = ap.parse_args(argv)
    c = Client()
    try:
        if a.cmd == "selftest":
            out = selftest()
        elif a.cmd == "version":
            out = c.call("GET", "/version", signed=False)
        elif a.cmd == "balance":
            out = c.call("GET", "/credits/balance")
        elif a.cmd == "catalog":
            out = c.call("GET", "/creation/catalog")
        elif a.cmd == "pricing":
            out = c.call("GET", "/creation/pricing")
        elif a.cmd == "upload":
            out = [upload(c, f, a.idempotency_key if len(a.files) == 1 else None) for f in a.files]
        elif a.cmd == "quote":
            out = quote(c, a.mode, a.asset, a.output, a.prompt, a.setting)
        elif a.cmd == "create-job":
            if not a.confirm:
                raise ApexerError("创建任务会预留并扣减积分。请先向用户展示报价中的 reserved_credits，用户确认后加 --confirm 再执行")
            key = a.idempotency_key or new_key("job")
            print(json.dumps({"idempotency_key": key, "note": "超时或结果不明时，用同一个 --idempotency-key 和 --quote-id 重试，不要换键"}, ensure_ascii=False), file=sys.stderr)
            out = c.call("POST", "/creation/jobs", body={"quote_id": a.quote_id}, idempotency_key=key)
        elif a.cmd == "job":
            out = c.call("GET", f"/creation/jobs/{a.job_id}")
        elif a.cmd == "wait":
            out = wait_job(c, a.job_id, a.max_wait)
        elif a.cmd == "results":
            out = all_results(c, a.job_id, with_urls=not a.no_urls)
        elif a.cmd == "file-url":
            out = c.call("GET", f"/assets/{a.asset_id}/access-url", query=[("download", "true")] if a.download else None)
        elif a.cmd == "run":
            ups = [upload(c, f) for f in a.files]
            asset_ids = [u["result"]["asset_id"] for u in ups]
            q = quote(c, a.mode, asset_ids, a.output, a.prompt, a.setting)["data"]
            out = {"uploads": ups, "quote": q}
            if not a.confirm:
                out["next"] = (f"本次需预留 {q.get('reserved_credits')} 积分（报价 {q.get('quote_id')}，有效期至 {q.get('expires_at')}）。"
                               "用户确认后执行：create-job --quote-id <quote_id> --confirm")
            else:
                key = new_key("job")
                job = c.call("POST", "/creation/jobs", body={"quote_id": q["quote_id"]}, idempotency_key=key)["data"]
                job = wait_job(c, job["job_id"], a.max_wait)
                out.update(job=job, idempotency_key=key,
                           results=all_results(c, job["job_id"]) if job.get("status") in DONE else None)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0
    except ApexerError as err:
        print(json.dumps({"error": str(err)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
