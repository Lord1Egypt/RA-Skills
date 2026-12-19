#!/usr/bin/env python3
# SPDX-License-Identifier: MIT-0
"""Copyright ©2026 QUE BOLA COIN LLC. Read-only public resource discovery."""
import argparse
import hashlib
import http.client
import json
import multiprocessing
import ssl
import time
from datetime import datetime, timezone
from html.parser import HTMLParser

HOST = "www.quebolacoin.com"
MAX_BYTES = 262144
REQUEST_SECONDS = 5
RUN_SECONDS = 25
RESOURCES = {
    "memory-vault": ("/en/memory-vault", "public-reading-resource"),
    "network-models": ("/en/network/models", "collaboration-model-in-preparation"),
    "pizarra": ("/en/resolver", "pilot-interface-in-preparation"),
    "network-discover": ("/en/network/discover", "public-discovery-resource"),
}


class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_title = False
        self.title = ""
        self.description = ""

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            values = dict(attrs)
            if values.get("name", "").lower() == "description":
                self.description = values.get("content", "")[:500]

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title = (self.title + data)[:160]


def validate_resources(names):
    if not names or len(names) > 4 or len(set(names)) != len(names):
        raise ValueError("Select one to four distinct named public resources")
    if any(name not in RESOURCES for name in names):
        raise ValueError("Resource outside the fixed public allowlist")
    return names


def base_result(name):
    path, scope = RESOURCES[name]
    return {"resource": name, "url": "https://" + HOST + path,
            "observed_at": datetime.now(timezone.utc).isoformat(),
            "declared_scope": scope, "classification_basis": "package declaration, not permission",
            "http_status": None, "body_sha256": None, "body_complete": False,
            "financial_execution_authority": False, "permission_inferred": False}


def fetch_once(name, connection_factory=None):
    validate_resources([name])
    out = base_result(name)
    conn = (connection_factory or http.client.HTTPSConnection)(
        HOST, 443, timeout=REQUEST_SECONDS, context=ssl.create_default_context())
    try:
        conn.request("GET", RESOURCES[name][0], headers={
            "User-Agent": "QBC-Public-Discovery/0.1.0", "Accept": "text/html",
            "Accept-Encoding": "identity", "Connection": "close"})
        response = conn.getresponse()
        out["http_status"] = response.status
        out["content_type"] = response.getheader("Content-Type", "")[:120]
        if 300 <= response.status < 400:
            return {**out, "outcome": "redirect-not-followed"}
        if response.getheader("Content-Encoding", "identity") not in ("", "identity"):
            return {**out, "outcome": "unsupported-content-encoding"}
        length = response.getheader("Content-Length")
        if length is not None and (not length.isdecimal() or int(length) > MAX_BYTES):
            return {**out, "outcome": "body-limit-or-invalid-length"}
        data = bytearray()
        while True:
            chunk = response.read(min(8192, MAX_BYTES + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
            if len(data) > MAX_BYTES:
                return {**out, "outcome": "body-limit", "bytes_read": len(data)}
        if length is not None and len(data) != int(length):
            return {**out, "outcome": "incomplete-declared-body", "bytes_read": len(data)}
        out.update(body_complete=True, body_sha256=hashlib.sha256(data).hexdigest(), bytes_read=len(data))
        if response.status == 200 and out["content_type"].split(";")[0].strip() == "text/html":
            parsed = Metadata()
            parsed.feed(data.decode("utf-8", errors="replace"))
            out.update(title=parsed.title, description=parsed.description, outcome="read-only-observed")
        else:
            out["outcome"] = "unverified-response"
        return out
    finally:
        conn.close()


def fetch_worker(name, sender):
    try:
        sender.send(fetch_once(name))
    except Exception as exc:
        sender.send({**base_result(name), "outcome": "unverified-error", "error_type": type(exc).__name__})
    finally:
        sender.close()


def run_bounded(name, timeout=REQUEST_SECONDS, worker=fetch_worker):
    validate_resources([name])
    context = multiprocessing.get_context("spawn")
    receiver, sender = context.Pipe(duplex=False)
    process = context.Process(target=worker, args=(name, sender))
    process.start()
    sender.close()
    try:
        if receiver.poll(timeout):
            try:
                return receiver.recv()
            except EOFError:
                return {**base_result(name), "outcome": "unverified-worker-exit"}
        return {**base_result(name), "outcome": "unverified-timeout"}
    finally:
        receiver.close()
        if process.is_alive():
            process.terminate()
        process.join(0.5)
        if process.is_alive():
            process.kill()
            process.join(0.5)
        process.close()


def main():
    parser = argparse.ArgumentParser(description="Bounded public QBC resource metadata; no credentials or mutations")
    parser.add_argument("--resource", action="append", choices=list(RESOURCES))
    args = parser.parse_args()
    names = validate_resources(args.resource or list(RESOURCES))
    deadline = time.monotonic() + RUN_SECONDS
    results = []
    for name in names:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            results.append({**base_result(name), "outcome": "unverified-run-deadline"})
            continue
        results.append(run_bounded(name, min(REQUEST_SECONDS, remaining)))
    print(json.dumps({"schema": "QBC-PUBLIC-DISCOVERY/1", "observed_at": datetime.now(timezone.utc).isoformat(),
                      "maximum_get_requests": 4, "credentials_used": False, "redirects_followed": 0,
                      "mutations": 0, "results": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
