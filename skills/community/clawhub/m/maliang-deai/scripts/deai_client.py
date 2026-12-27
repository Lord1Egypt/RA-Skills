#!/usr/bin/env python3
"""Zero-dependency CLI client for Maliang Writer External De-AI API v1.

Endpoints (Base URL: https://maliangwriter.com/api/v1/external/v1):
  GET  /account
  POST /de-ai/quote
  POST /de-ai/jobs           (supports Idempotency-Key)
  GET  /de-ai/jobs/{jobId}   (?full=true|false)
  GET  /de-ai/jobs           (?limit=20)

Authentication:
  Set MALIANG_API_KEY="ml_sk_..." in your local environment (never hardcode keys).
  Create a key at https://maliangwriter.com/developer/api-keys
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from .fact_diff import audit_fact_diff
    from .scan_ai_tics import non_ws_len
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from fact_diff import audit_fact_diff  # type: ignore
    from scan_ai_tics import non_ws_len  # type: ignore

DEFAULT_BASE_URL = "https://maliangwriter.com/api/v1/external/v1"
IDEM_RE = re.compile(r"^[A-Za-z0-9_.:-]{4,128}$")
TERMINAL_STATUSES = {"succeeded", "partial", "failed"}


class MaliangApiError(RuntimeError):
    def __init__(self, status: int, code: str, message: str, payload: Any = None):
        super().__init__(f"HTTP {status} [{code}]: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.payload = payload


def mask_key(key: str) -> str:
    if len(key) <= 10:
        return "***"
    return key[:8] + "..." + key[-4:]


class MaliangDeAiClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: int = 30,
    ):
        self.api_key = (api_key or os.environ.get("MALIANG_API_KEY") or "").strip()
        self.base_url = (base_url or os.environ.get("MALIANG_API_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout

    def _require_key(self) -> str:
        if not self.api_key:
            raise MaliangApiError(
                401,
                "MISSING_API_KEY",
                "MALIANG_API_KEY is not set. Create a key at https://maliangwriter.com/developer/api-keys "
                "(free accounts include 1,000 credits/month) and export MALIANG_API_KEY='ml_sk_...'.",
            )
        return self.api_key

    def _request(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> Tuple[int, Dict[str, Any]]:
        key = self._require_key()
        url = f"{self.base_url}{path}"
        headers = {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": "maliang-deai-cli/0.1.0",
        }
        data: Optional[bytes] = None
        if body is not None:
            headers["Content-Type"] = "application/json; charset=utf-8"
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        if extra_headers:
            headers.update(extra_headers)

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                parsed = json.loads(raw) if raw.strip() else {}
                return resp.status, parsed
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = {"message": raw[:300]}
            code = str(parsed.get("code") or parsed.get("errorCode") or f"HTTP_{e.code}")
            msg = str(parsed.get("message") or parsed.get("error") or f"Request failed with HTTP {e.code}")
            raise MaliangApiError(e.code, code, msg, parsed) from None
        except urllib.error.URLError as e:
            raise MaliangApiError(0, "NETWORK_ERROR", f"Network error calling {url}: {e.reason}") from None

    @staticmethod
    def _unwrap(status: int, payload: Dict[str, Any]) -> Any:
        if isinstance(payload, dict) and payload.get("success") is False:
            raise MaliangApiError(
                status,
                str(payload.get("code") or "API_ERROR"),
                str(payload.get("message") or "Unknown API error"),
                payload,
            )
        return payload.get("data", payload) if isinstance(payload, dict) else payload

    def account(self) -> Dict[str, Any]:
        st, body = self._request("GET", "/account")
        return self._unwrap(st, body)

    def quote(self, text: Optional[str] = None, chars: Optional[int] = None) -> Dict[str, Any]:
        payload: Dict[str, Any] = {}
        if text is not None:
            payload["text"] = text
        elif chars is not None:
            payload["chars"] = int(chars)
        else:
            raise ValueError("Either text or chars must be provided.")
        st, body = self._request("POST", "/de-ai/quote", body=payload)
        return self._unwrap(st, body)

    def submit_job(self, text: str, idempotency_key: Optional[str] = None) -> Tuple[int, Dict[str, Any]]:
        headers: Dict[str, str] = {}
        if idempotency_key:
            clean = idempotency_key.strip()
            if not IDEM_RE.match(clean):
                raise ValueError("Idempotency-Key must match ^[A-Za-z0-9_.:-]{4,128}$")
            headers["Idempotency-Key"] = clean
        st, body = self._request("POST", "/de-ai/jobs", body={"text": text}, extra_headers=headers)
        return st, self._unwrap(st, body)

    def get_job(self, job_id: str, full: bool = True) -> Dict[str, Any]:
        qs = urllib.parse.urlencode({"full": "true" if full else "false"})
        st, body = self._request("GET", f"/de-ai/jobs/{urllib.parse.quote(job_id, safe='')}?{qs}")
        return self._unwrap(st, body)

    def list_jobs(self, limit: int = 20) -> List[Dict[str, Any]]:
        qs = urllib.parse.urlencode({"limit": max(1, min(50, int(limit)))})
        st, body = self._request("GET", f"/de-ai/jobs?{qs}")
        return self._unwrap(st, body)

    def rewrite_and_wait(
        self,
        text: str,
        idempotency_key: Optional[str] = None,
        poll_interval: float = 2.0,
        max_wait_sec: float = 300.0,
        max_credits_guard: Optional[float] = 250.0,
        auto_confirm: bool = False,
        verify_facts: bool = True,
    ) -> Dict[str, Any]:
        """Quote first (with optional spend guard), submit async job, poll until terminal,
        and optionally run local Fact-Lock Diff audit."""
        quote_res = self.quote(text=text)
        quoted = float(quote_res.get("quotedCredits", 0))
        if not quote_res.get("affordable", True):
            raise MaliangApiError(
                402,
                "insufficient_credits",
                f"Estimated {quoted} credits, but account has {quote_res.get('availableCredits')} available. "
                "Top up credits at https://maliangwriter.com/pricing/",
                quote_res,
            )
        if max_credits_guard is not None and quoted > max_credits_guard and not auto_confirm:
            raise MaliangApiError(
                412,
                "CONFIRMATION_REQUIRED",
                f"Estimated cost ({quoted} credits for {quote_res.get('chars')} billable chars) exceeds "
                f"safety guard ({max_credits_guard} credits). Re-run with --yes or raise --max-credits after confirming with user.",
                quote_res,
            )

        idem = idempotency_key or ("ml-" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:20])
        http_status, created = self.submit_job(text, idempotency_key=idem)
        job_id = str(created.get("id") or "")
        if not job_id:
            raise MaliangApiError(http_status, "INVALID_RESPONSE", "Server did not return a job id.", created)

        # If idempotent replay already returned terminal output, skip polling
        if created.get("status") in TERMINAL_STATUSES and created.get("output") is not None:
            final_job = created
        else:
            deadline = time.monotonic() + max_wait_sec
            while True:
                status_view = self.get_job(job_id, full=False)
                st_name = status_view.get("status")
                if st_name in TERMINAL_STATUSES:
                    final_job = self.get_job(job_id, full=True)
                    break
                if time.monotonic() >= deadline:
                    raise MaliangApiError(
                        504,
                        "POLL_TIMEOUT",
                        f"Job {job_id} did not complete within {max_wait_sec}s (last status: {st_name}). "
                        f"Query later with: deai_client.py job {job_id}",
                        status_view,
                    )
                time.sleep(max(0.5, poll_interval))

        result: Dict[str, Any] = {
            "quote": quote_res,
            "idempotency_key": idem,
            "replayed": bool(created.get("replayed", False)),
            "job": final_job,
        }
        output_text = final_job.get("output")
        if verify_facts and isinstance(output_text, str) and output_text.strip():
            result["fact_audit"] = audit_fact_diff(text, output_text)
        return result


def _read_text(file_path: Optional[str], inline_text: Optional[str]) -> str:
    if inline_text is not None:
        return inline_text
    if file_path:
        return Path(file_path).read_text(encoding="utf-8")
    return sys.stdin.read()


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Maliang Writer External De-AI API v1 CLI")
    parser.add_argument("--base-url", default=None, help="Override API base URL (default: MALIANG_API_BASE_URL)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("account", help="Check available credits, scopes, and rate table")

    p_quote = sub.add_parser("quote", help="Estimate credits for text or character count")
    p_quote.add_argument("file", nargs="?", help="Input text file (or stdin)")
    p_quote.add_argument("--text", help="Inline text")
    p_quote.add_argument("--chars", type=int, help="Estimate directly by non-whitespace character count")

    p_rew = sub.add_parser("rewrite", help="Quote, submit, poll, and optionally verify a Chinese de-AI job")
    p_rew.add_argument("file", nargs="?", help="Input Chinese text file (or stdin)")
    p_rew.add_argument("--text", help="Inline Chinese text")
    p_rew.add_argument("--output", "-o", help="Write rewritten text to this file path")
    p_rew.add_argument("--idempotency-key", help="Custom Idempotency-Key (4-128 chars)")
    p_rew.add_argument("--max-credits", type=float, default=250.0, help="Safety credit guard (default: 250)")
    p_rew.add_argument("--yes", action="store_true", help="Proceed even if quoted credits exceed --max-credits")
    p_rew.add_argument("--poll-interval", type=float, default=2.0, help="Polling interval in seconds")
    p_rew.add_argument("--max-wait", type=float, default=300.0, help="Max wait timeout in seconds")
    p_rew.add_argument("--no-verify", action="store_true", help="Skip local Fact-Lock Diff verification")
    p_rew.add_argument("--text-only", action="store_true", help="Print only rewritten output text to stdout")

    p_job = sub.add_parser("job", help="Fetch an existing job by ID")
    p_job.add_argument("job_id", help="Job ID")
    p_job.add_argument("--light", action="store_true", help="Fetch metadata only (full=false)")

    p_jobs = sub.add_parser("jobs", help="List recent API jobs (last 30 days)")
    p_jobs.add_argument("--limit", type=int, default=20, help="Number of jobs (1-50)")

    args = parser.parse_args(argv)
    cli = MaliangDeAiClient(base_url=args.base_url)

    try:
        if args.cmd == "account":
            print(json.dumps(cli.account(), ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "quote":
            if args.chars is not None:
                res = cli.quote(chars=args.chars)
            else:
                res = cli.quote(text=_read_text(args.file, args.text))
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "job":
            print(json.dumps(cli.get_job(args.job_id, full=not args.light), ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "jobs":
            print(json.dumps(cli.list_jobs(limit=args.limit), ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "rewrite":
            raw_text = _read_text(args.file, args.text)
            n_chars = non_ws_len(raw_text)
            if n_chars < 30:
                raise MaliangApiError(400, "too_short", "Input must contain at least 30 non-whitespace characters.")
            if n_chars > 100_000:
                raise MaliangApiError(400, "too_long", "Input exceeds the 100,000 non-whitespace character limit per job.")
            res = cli.rewrite_and_wait(
                raw_text,
                idempotency_key=args.idempotency_key,
                poll_interval=args.poll_interval,
                max_wait_sec=args.max_wait,
                max_credits_guard=args.max_credits,
                auto_confirm=args.yes,
                verify_facts=not args.no_verify,
            )
            out_text = res["job"].get("output") or ""
            if args.output and out_text:
                Path(args.output).write_text(out_text, encoding="utf-8")
            if args.text_only:
                print(out_text)
            else:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0 if res["job"].get("status") in ("succeeded", "partial") else 1
    except MaliangApiError as e:
        print(json.dumps({"error": e.code, "status": e.status, "message": e.message}, ensure_ascii=False, indent=2), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
