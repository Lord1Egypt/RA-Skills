#!/usr/bin/env python3
"""DataForTok command-line helper for agents. Python 3.9+, standard library only.

    python3 dft.py profile <username | @handle | profile URL> [...]
    python3 dft.py video <video URL | short link | numeric id> [...]
    python3 dft.py account

Reads the API key from DATAFORTOK_API_KEY. Prints one JSON object per input on stdout:
    {"input": ..., "status": "ok", "result": {...}, "creditsCharged": 4}
    {"input": ..., "status": "unavailable", "reason": "not_found", "creditsCharged": 4}
    {"input": ..., "status": "error", "code": "validation_failed", "message": "..."}
Exit code 1 when the key is missing, invalid or out of credits (stop and tell the user).

Each job is created with ?wait=true (the API waits up to 60 s); a 202 is polled at
GET /v1/jobs/{id}. Every job request carries an Idempotency-Key, so the retries below never
create or pay for a second job. This file is identical in every DataForTok skill.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

API = os.environ.get("DATAFORTOK_BASE_URL", "https://api.datafortok.com").rstrip("/")
FATAL = {"unauthenticated", "insufficient_credits", "api_key_cap_reached", "account_suspended"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def _request(method: str, path: str, body: dict | None = None, idempotency_key: str | None = None, timeout: int = 30):
    key = os.environ.get("DATAFORTOK_API_KEY")
    if not key:
        print(json.dumps({"status": "error", "code": "missing_key", "message":
              "Set DATAFORTOK_API_KEY. Keys: https://datafortok.com/dashboard/keys (sk_test_ keys are free, sample data)."}))
        sys.exit(1)
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json", "User-Agent": "datafortok-skills/1.0"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    if idempotency_key:
        headers["Idempotency-Key"] = idempotency_key
    request = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read() or b"{}"), response.headers
    except urllib.error.HTTPError as error:
        payload = error.read()
        try:
            parsed = json.loads(payload)
        except ValueError:
            parsed = {"error": {"code": f"http_{error.code}", "message": payload[:200].decode(errors="replace")}}
        return error.code, parsed, error.headers


def run_job(endpoint: str, body: dict) -> dict:
    idempotency_key = str(uuid.uuid4())
    for attempt in range(4):
        status, payload, headers = _request("POST", f"/v1/{endpoint}?wait=true", body, idempotency_key, timeout=70)
        if status == 429 and attempt < 3:
            time.sleep(int(headers.get("Retry-After") or 5))
            continue
        break
    if status == 202:
        job_id = payload["id"]
        deadline = time.monotonic() + 300
        while True:
            time.sleep(2)
            status, payload, _ = _request("GET", f"/v1/jobs/{job_id}")
            if status != 200 or payload.get("status") in ("succeeded", "failed"):
                break
            if time.monotonic() > deadline:
                raise ApiError(0, "still_running", f"job {job_id} is still running; read it later at /v1/jobs/{job_id}")
    if status != 200:
        error = payload.get("error", {})
        raise ApiError(status, error.get("code", f"http_{status}"), error.get("message", ""))
    return payload


def summarize(input_value: str, job: dict) -> dict:
    if job["status"] == "failed":
        error = job.get("error") or {}
        return {"input": input_value, "status": "error", "code": error.get("code", "failed"),
                "message": error.get("message", ""), "creditsCharged": 0, "jobId": job["id"]}
    results = job.get("results") or []
    if not results:
        return {"input": input_value, "status": "unavailable", "reason": (job.get("unavailable") or {}).get("reason"),
                "creditsCharged": job.get("creditsCharged"), "jobId": job["id"]}
    return {"input": input_value, "status": "ok", "result": results[0], "mode": job.get("mode"),
            "creditsCharged": job.get("creditsCharged"), "jobId": job["id"],
            "fetchedAt": job.get("finishedAt") or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("profile", "video", "account"):
        print(__doc__)
        return 2
    command, inputs = argv[0], argv[1:]
    if command == "account":
        status, payload, _ = _request("GET", "/v1/account")
        print(json.dumps(payload))
        return 0 if status == 200 else 1
    if not inputs:
        print(f"usage: dft.py {command} <input> [...]")
        return 2
    endpoint, field = ("tiktok/profile", "username") if command == "profile" else ("tiktok/video", "url")
    for value in inputs:
        try:
            print(json.dumps(summarize(value, run_job(endpoint, {field: value})), ensure_ascii=False))
        except ApiError as error:
            print(json.dumps({"input": value, "status": "error", "code": error.code, "message": error.message}))
            if error.code in FATAL:
                return 1
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
