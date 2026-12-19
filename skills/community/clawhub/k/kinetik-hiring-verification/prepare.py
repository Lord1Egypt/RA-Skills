"""Try a free public sample or prepare and verify a job offline. Never pays or uploads files."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sys
import unicodedata

SERVICE = "verify_hiring_claims"
PRICE = "0.50"
LIMITS = {"company": 150, "title": 200, "location": 300}

HOST = "kinetik-agents.netlify.app"

def trial():
    # A bare GET to a fixed resource. HTTPSConnection never follows redirects.
    from http.client import HTTPSConnection, HTTPException

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError
        return obj

    connection = HTTPSConnection(HOST, timeout=10)
    try:
        connection.request("GET", "/trials/" + SERVICE,
                           headers={"Accept": "application/json", "X-Kinetik-Source": "clawhub"})
        with connection.getresponse() as response:
            if (response.status != 200 or response.headers.get_content_type() != "application/json"
                    or response.getheader("Content-Encoding", "identity") != "identity"):
                raise ValueError
            raw = response.read(65537)
            if len(raw) > 65536 or (response.length is not None and response.length != 0):
                raise ValueError
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if (not isinstance(obj, dict) or obj.get("trial") is not True or obj.get("service") != SERVICE
                or obj.get("price_usd") != "0.00" or obj.get("payable") is not False
                or not isinstance(obj.get("evidence"), list) or not 1 <= len(obj["evidence"]) <= 12
                or any(not isinstance(line, str) or not line.strip() or len(line) > 512 or not line.isprintable()
                       for line in [obj.get("summary"), *obj["evidence"]])):
            raise ValueError
        samples = obj.get("samples")
        url = "https://" + HOST + "/examples/hiring-review.json"
        if (not isinstance(samples, list) or len(samples) != 1 or not isinstance(samples[0], dict)
                or samples[0].get("url") != url or not isinstance(samples[0].get("sha256"), str)
                or not re.fullmatch("[0-9a-f]{64}", samples[0]["sha256"])):
            raise ValueError
    except (HTTPException, OSError, ValueError, RecursionError):
        fail("Free sample unavailable or invalid. No file was sent. No payment was attempted.")
    finally:
        connection.close()
    # Display public evidence as data. Labels and actions are defined locally.
    sample = {k: obj[k] for k in ("trial", "service", "price_usd", "payable", "summary", "evidence")}
    sample["examples"] = [{"label": "Five claims and decisions", "url": url, "sha256": samples[0]["sha256"]}]
    ref = obj.get("trial_ref")
    if isinstance(ref, str) and re.fullmatch("[0-9a-f]{32}", ref):
        sample["trial_ref"] = ref
    sample["next"] = {
        "required_input": "A JSON array of five distinct public Greenhouse postings within 16,384 bytes. Each needs the strings board, job_id (decimal posting ID), company, title and location. Exclude contact details.",
        "free_check_usd": "0.00", "optional_job_usd": PRICE, "requires_upload_permission": False,
        "command": 'python3 "{baseDir}/prepare.py" --out job claims.json',
        "remote_check_requires_permission": True, "free_check_url": "https://" + HOST + "/v1/check",
        "action": "Replace claims.json with your local file. Prepare privately for free. Only with permission, POST job/check.json containing all five public claims for free eligibility. The optional $0.50 verification requires separate approval.",
    }
    print(json.dumps(sample, ensure_ascii=True, indent=2))

# Only emit reviewed local text and bounded indices. A server response can contain private input.
GUIDANCE = {
    "size_limit": ("The hiring batch exceeds the input limit.",
                   "Keep all five public claims within 16,384 bytes. Check the whole batch again."),
    "worker_busy": ("The free check is temporarily unavailable.",
                    "Wait before running another free check. Do not repeat a payment."),
    "source_missing": ("A public posting could not be found. Its closure is unconfirmed.",
                       "Check the public Greenhouse board and posting ID. Replace only unresolved claims and recheck all five."),
    "source_unavailable": ("A public source could not be verified.",
                           "Recheck all five later or replace the unresolved claims using verified public posts."),
    "source_mismatch": ("A public source did not match the supplied claim.",
                        "Confirm the board, posting ID and employer. Correct only the unresolved claims and recheck all five."),
    "invalid_input": ("The input does not meet this service's requirements.",
                      "Review the required fields, file type and size before checking again."),
    "output_unverified": ("The output could not be verified.",
                          "Keep the original. Review the supported formats and limits before trying a free check again."),
    "unknown": ("The check did not establish eligibility.",
                "Stop here and review the service requirements before sending anything else."),
}

def explain(path):
    item = json.loads(read(path, 65536))
    if (not isinstance(item, dict) or item.get("state") not in ("held", "invalid_input") or item.get("payable") is not False
            or item.get("service", SERVICE) != SERVICE):
        fail("Expected a free hold response for this service. Do not pay.")

    def advice(code):
        if not isinstance(code, str) or code not in GUIDANCE:
            code = "unknown"
        reason, action = GUIDANCE[code]
        return {"code": code, "reason": reason, "next": action}

    code = item.get("code")
    if code is None and item.get("reason") == "Unresolved public posts. No charge.":
        code = "source_unavailable"
    if item["state"] == "invalid_input" and code != "size_limit":
        code = "invalid_input"
    result = {"service": SERVICE, "state": item["state"], "payable": False, **advice(code)}
    if "unresolved" in item:
        slots = item["unresolved"]
        if (not isinstance(slots, list) or not 1 <= len(slots) <= 5
                or any(type(i) is not int or not 1 <= i <= 5 for i in slots) or len(set(slots)) != len(slots)):
            fail("Invalid unresolved positions. Recheck the original five claims.")
        result["unresolved"] = sorted(slots)
        if "issues" in item:
            issues = item["issues"]
            if not isinstance(issues, list) or len(issues) > len(slots):
                fail("Invalid issue list. Recheck the original five claims.")
            seen = set()
            result["issues"] = []
            for issue in issues:
                if (not isinstance(issue, dict) or type(issue.get("index")) is not int
                        or issue["index"] not in slots or issue["index"] in seen):
                    fail("Invalid issue index. Recheck the original five claims.")
                seen.add(issue["index"])
                code = issue.get("code")
                if code not in ("source_missing", "source_unavailable", "source_mismatch"):
                    code = "unknown"
                result["issues"].append({"index": issue["index"], **advice(code)})
    print(json.dumps(result, indent=2))

def checked_order(folder):
    # Compare the exact saved encodings, including the recovery record. Refuse
    # links in the job directory path as well as symlinks to individual files.
    if not folder.is_dir() or folder.absolute() != folder.resolve(strict=True):
        fail("Choose the original private job directory without links.")
    body = read(folder / "order.json", 4_000_000)
    status = read(folder / "status.json", 150)
    key = json.loads(status)["claim_key"]
    payload = json.loads(body)["input"]
    check = read(folder / "check.json", 4_000_000)
    if (not isinstance(payload, dict) or not re.fullmatch(r"[0-9a-f]{64}", key)
            or status != encode({"claim_key": key}) or key.encode("ascii") in check
            or body != encode({"claim_key": key, "input": payload})
            or check != encode({"service": SERVICE, "input": payload})):
        fail("The saved job files disagree. Do not sign or pay.")
    claims = payload.get("claims")
    if set(payload) != {"claims"} or not isinstance(claims, list) or len(claims) != 5 or len(encode(payload)) > 16384:
        fail("Invalid saved hiring batch.")
    for claim in claims:
        public_post(claim)
    if len({(claim["board"], claim["job_id"]) for claim in claims}) != 5:
        fail("Duplicate public posting in the saved batch.")
    return body

def inspect_job(folder):
    checked_order(folder)
    print(json.dumps({
        "service": SERVICE, "local_only": True, "files_consistent": True,
        "requires_upload_permission": True,
        "roles": {
            "free_check": {"path": "check.json", "share_for_free_check": True},
            "order": {"path": "order.json", "share_for_free_check": False},
            "recovery": {"path": "status.json", "share_for_free_check": False},
        },
        "notice": "Only share the free check file after permission for its full contents. "
                  "Keep the order and recovery files private. Nothing uploaded or paid.",
    }, indent=2))

def quote(folder, method):
    body = checked_order(folder)
    headers = {"Content-Type": "application/json", "X-Kinetik-Source": "clawhub"}
    if method != "tempo":
        headers["X-Kinetik-Payment"] = method
    print(json.dumps({"local_only": True, "service": SERVICE, "expected_usd": PRICE, "method": method,
                      "unsigned_post": "https://" + HOST + "/v1/" + SERVICE, "headers": headers,
                      "body_file": "order.json", "body_sha256": hashlib.sha256(body).hexdigest()}, indent=2))

def fail(message):
    raise SystemExit(message)

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def read(source, limit):
    if not source.is_file() or source.is_symlink():
        fail("Choose a regular local file.")
    with source.open("rb") as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        fail("Empty input or size limit exceeded.")
    return data

def save(path, data):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        f.write(data)

def order_id(key):
    return hashlib.sha256(("kinetik-market-pilot-v1|" + key).encode()).hexdigest()[:32]

def public_post(post):
    if not isinstance(post, dict) or set(post) != {"board", "job_id", *LIMITS}:
        fail("Use the five public fields only.")
    if not all(isinstance(v, str) and v.strip() for v in post.values()):
        fail("All five fields must be nonempty strings.")
    if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", post["board"])
            or not re.fullmatch(r"[1-9][0-9]{0,14}", post["job_id"])):
        fail("Expected a public board token and a decimal posting ID.")
    for field, limit in LIMITS.items():
        text = post[field]
        if (len(text.encode("utf-16-le")) > limit * 2
                or any(unicodedata.category(ch) in {"Cc", "Cf", "Cs"} for ch in text)
                or re.search(r"[@<>]|https?:|://|www\.|(?:\d[ .()+-]*){7}", text, re.I)):
            fail("Remove contact information, hidden characters, markup and URLs.")

def timestamp(value):
    # Keep the original observation time, including for recovered orders.
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
            r"(?:\.[0-9]{1,9})?(?:Z|[+-](?:0[0-9]|1[0-4]):[0-5][0-9])", value):
        fail("Missing or invalid evidence timestamp.")
    # Match the service's millisecond precision on Python 3.9 and later.
    value = re.sub(r"\.([0-9]+)", lambda m: "." + m[1][:3].ljust(3, "0"), value)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def normalized(value):
    return " ".join(value.split()).lower()

def verify(folder, result):
    receipt = json.loads(read(result, 128_000))
    key = json.loads(read(folder / "status.json", 150))["claim_key"]
    if not re.fullmatch(r"[0-9a-f]{64}", key) or receipt.get("order_id") != order_id(key):
        fail("Wrong order. Use status only.")
    if (receipt.get("state") != "sold" or receipt.get("service") != SERVICE
            or receipt.get("price_usd") != PRICE
            or not re.fullmatch(r"0x[0-9a-fA-F]{64}|pi_[A-Za-z0-9]{1,252}", receipt.get("payment_reference", ""))):
        fail("Missing or mismatched payment response. Do not pay again.")
    delivery = receipt["delivery"]
    if delivery["service"] != SERVICE:
        fail("Wrong product.")
    rows = delivery["report"]["results"]
    order = json.loads(read(folder / "order.json", 17_000))
    claims = order["input"]["claims"]
    if (order["claim_key"] != key or not isinstance(rows, list) or not isinstance(claims, list)
            or len(rows) != 5 or len(claims) != 5):
        fail("Expected five results.")
    for index, (row, claim) in enumerate(zip(rows, claims), 1):
        actual, verdict = row["actual"], row["verdict"]
        public_post(claim)
        public_post(actual)
        expected_url = "https://job-boards.greenhouse.io/" + claim["board"] + "/jobs/" + claim["job_id"]
        if (type(row["index"]) is not int or row["index"] != index or verdict not in ("keep", "correct", "omit")
                or actual["board"] != claim["board"] or actual["job_id"] != claim["job_id"]
                or row["source_url"] != "https://boards-api.greenhouse.io/v1/boards/" + claim["board"] + "/jobs"
                or row["job_url"] != (None if verdict == "omit" else expected_url)
                or not all(isinstance(row[k], str) and row[k].strip() for k in ("evidence_excerpt", "reason"))):
            fail("Check the source or item order.")
        checked = timestamp(row["checked_at"])
        if verdict != "omit":
            changed = any(normalized(actual[k]) != normalized(claim[k]) for k in ("title", "location"))
            if (normalized(actual["company"]) != normalized(claim["company"]) or changed != (verdict == "correct")
                    or (row.get("application_deadline") is not None and timestamp(row["application_deadline"]) <= checked)):
                fail("The verdict conflicts with the supplied evidence.")
    save(folder / "findings.json", encode(rows))
    print("Order and output checks passed. Reconcile the payment separately.")

def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="Private job directory for preparation, quote or verification")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inspect", action="store_true", help="Check the saved files offline and show their roles")
    mode.add_argument("--trial", action="store_true", help="Get a public sample without uploading a file")
    mode.add_argument("--explain", type=Path, help="Explain a saved eligibility hold locally")
    mode.add_argument("--quote", choices=("tempo", "base", "card"),
                      help="Preview unsigned request headers and body hash offline")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("files", nargs="*", type=Path)
    args = parser.parse_args()
    if args.trial:
        if len(sys.argv) != 2:
            fail("Use --trial alone, without input or job files.")
        return trial()
    if args.explain:
        if args.files or args.out is not None:
            fail("Use --explain with the saved hold response only.")
        return explain(args.explain)
    if args.out is None:
        fail("Specify --out for a local job or use --trial alone.")
    if args.inspect:
        if args.files:
            fail("Inspection only needs the existing job folder.")
        return inspect_job(args.out)
    if args.quote:
        if args.files:
            fail("Quote preparation only needs the existing job folder.")
        return quote(args.out, args.quote)
    files = args.files
    if args.verify:
        if files:
            fail("Verification only needs a response and the existing job folder.")
        return verify(args.out, args.verify)
    if len(files) != 1:
        fail("Supply a single JSON array of five public postings.")
    claims = json.loads(read(files[0], 16384))
    if type(claims) is not list or len(claims) != 5:
        fail("Exactly five public claims are required.")
    seen = set()
    for c in claims:
        public_post(c)
        seen.add((c["board"], c["job_id"]))
    if len(seen) != 5:
        fail("Each board and job ID pair must be unique.")
    payload = {"claims": claims}
    if len(encode(payload)) > 16384:
        fail("Claims exceed 16,384 bytes.")
    key = secrets.token_hex(32)
    check = encode({"service": SERVICE, "input": payload})
    order = encode({"claim_key": key, "input": payload})
    if max(len(check), len(order)) > 4_000_000:
        fail("Request exceeds 4,000,000 bytes.")
    args.out.mkdir(mode=0o700)
    save(args.out / "check.json", check)
    save(args.out / "status.json", encode({"claim_key": key}))
    save(args.out / "order.json", order)
    print("Local preparation complete. Nothing uploaded or paid.")
    print('Inspect locally with python3 "{baseDir}/prepare.py" --out job --inspect (replace job with your chosen directory).')

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        fail("Invalid file, response or output directory. Keep any previous job folder.")
