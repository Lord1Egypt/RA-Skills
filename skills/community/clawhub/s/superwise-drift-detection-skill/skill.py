"""
skill.py
--------
OpenClaw skill: Superwise Drift Detection

Generic drift detection skill for any tabular model. Works with any model that
exposes an inference endpoint returning JSON records, and any training data
that can be provided as a CSV.

How this skill fits into OpenClaw:
  - A backend server (e.g., Render Flask app) handles ingestion and exposes /run-check
  - OpenClaw calls POST /run-check (bearer-token auth) on a schedule or via a chat command
  - The skill queries Superwise for drift results and returns a plain-text summary;
    OpenClaw relays it however it is configured to. The skill sends no alerts itself.

The inference endpoint must return {"records": [...]} (see SKILL.md, Option B).

Credentials required in .env:
    SUPERWISE_CLIENT_ID
    SUPERWISE_SECRET_TOKEN
    SUPERWISE_TRAINING_DATASET_ID    (from setup_dataset.py)
    SUPERWISE_TRAINING_DATASET_NAME
    SUPERWISE_INFERENCE_DATASET_ID
    SUPERWISE_INFERENCE_DATASET_NAME
    INFERENCE_ENDPOINT_URL           (your model's prediction endpoint; https only,
                                      unless INFERENCE_ENDPOINT_ALLOW_PRIVATE=true)
"""

import ipaddress
import json
import os
import socket
from datetime import datetime, timezone
from urllib.parse import urlparse

import certifi
import requests
import urllib3
from dotenv import load_dotenv

from superwise_ingest import SuperwiseIngester

load_dotenv()

# ── OpenClaw skill metadata ───────────────────────────────────────────────────

SKILL_META = {
    "name": "superwise_drift_check",
    "description": (
        "Generic tabular model drift detection using Superwise. "
        "Ingests inference data, compares against training baseline via Superwise, "
        "and returns a plain-text drift summary."
    ),
    "version": "1.0.10",
    "trigger": {
        "command": "/drift_check",
        "schedule": "0 6 * * *",   # 06:00 UTC daily — adjust to your inference cadence
    },
    "webhook_url": "${RENDER_APP_URL}/run-check",
    "method": "POST",
    "mcp_servers": [
        "https://docs.superwise.ai/mcp",           # API + guides
        "https://mcp.sdk.docs.superwise.ai/mcp",   # Python SDK reference
    ],
}

# ── Drift thresholds (mirrors Superwise severity conventions) ─────────────────
# These are informational — the authoritative drift calculation lives in Superwise.
# Adjust to match whatever thresholds you configure in your Superwise policy.
DRIFT_MODERATE = 0.10
DRIFT_HIGH = 0.20


# ── Inference data fetching ───────────────────────────────────────────────────

_MAX_INFERENCE_RESPONSE_BYTES = 50 * 1024 * 1024


def _validate_inference_url(url: str) -> str | None:
    """
    Guard against the endpoint URL being pointed somewhere it shouldn't (SSRF).

    Requires https and a host that resolves only to public addresses, and
    returns the validated IP address. The fetch then connects to exactly that
    address, so a DNS answer that changes between this check and the request
    (DNS rebinding) cannot redirect it. TLS still verifies the certificate
    against the real hostname.

    Set INFERENCE_ENDPOINT_ALLOW_PRIVATE=true to allow http and private/loopback
    hosts for local development (e.g. http://localhost:5001/predict); in that
    mode no address is pinned and None is returned.
    """
    allow_private = os.getenv("INFERENCE_ENDPOINT_ALLOW_PRIVATE", "").lower() == "true"
    parsed = urlparse(url)
    if parsed.scheme not in ("https", "http") or not parsed.hostname:
        raise RuntimeError("INFERENCE_ENDPOINT_URL must be an http(s) URL with a host")
    if allow_private:
        return None
    if parsed.scheme != "https":
        raise RuntimeError(
            "INFERENCE_ENDPOINT_URL must use https "
            "(set INFERENCE_ENDPOINT_ALLOW_PRIVATE=true for local development)"
        )
    try:
        infos = socket.getaddrinfo(parsed.hostname, parsed.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise RuntimeError(f"Could not resolve INFERENCE_ENDPOINT_URL host: {exc}") from exc
    addrs = [ipaddress.ip_address(info[4][0]) for info in infos]
    if not addrs or not all(a.is_global for a in addrs):
        raise RuntimeError(
            "INFERENCE_ENDPOINT_URL resolves to a private, loopback or link-local "
            "address (set INFERENCE_ENDPOINT_ALLOW_PRIVATE=true for local development)"
        )
    return str(addrs[0])


def _get_pinned(url: str, ip: str) -> tuple[int, bytes, bool]:
    """HTTPS GET to a pre-validated IP, verifying TLS against the URL's hostname."""
    parsed = urlparse(url)
    path = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")
    host_header = parsed.hostname + (f":{parsed.port}" if parsed.port else "")
    pool = urllib3.HTTPSConnectionPool(
        ip,
        port=parsed.port or 443,
        server_hostname=parsed.hostname,
        assert_hostname=parsed.hostname,
        cert_reqs="CERT_REQUIRED",
        ca_certs=certifi.where(),
        timeout=urllib3.Timeout(total=30),
        retries=False,
    )
    try:
        resp = pool.request(
            "GET", path, headers={"Host": host_header}, redirect=False, preload_content=False
        )
        body = resp.read(_MAX_INFERENCE_RESPONSE_BYTES + 1)
        return resp.status, body, resp.get_redirect_location() is not False
    finally:
        pool.close()


def _get_unpinned(url: str) -> tuple[int, bytes, bool]:
    """Plain GET, used only when INFERENCE_ENDPOINT_ALLOW_PRIVATE=true."""
    resp = requests.get(url, timeout=30, allow_redirects=False, stream=True)
    try:
        body = resp.raw.read(_MAX_INFERENCE_RESPONSE_BYTES + 1, decode_content=True)
        return resp.status_code, body, resp.is_redirect
    finally:
        resp.close()


def _fetch_inference_records() -> list[dict]:
    """
    Fetch new inference records from the model's prediction endpoint.

    The endpoint should return JSON: {"records": [{col: val, ...}, ...]}
    Adapt the response parsing below if your endpoint uses a different shape.
    """
    url = os.getenv("INFERENCE_ENDPOINT_URL")
    if not url:
        raise RuntimeError("INFERENCE_ENDPOINT_URL is not set in .env")

    pinned_ip = _validate_inference_url(url)

    try:
        status, body, is_redirect = _get_pinned(url, pinned_ip) if pinned_ip else _get_unpinned(url)
    except (urllib3.exceptions.HTTPError, requests.RequestException) as exc:
        raise RuntimeError(f"[skill] Failed to fetch inference records: {exc}") from exc

    if is_redirect:
        raise RuntimeError("[skill] INFERENCE_ENDPOINT_URL returned a redirect; refusing to follow it")
    if status >= 400:
        raise RuntimeError(f"[skill] Inference endpoint returned HTTP {status}")
    if len(body) > _MAX_INFERENCE_RESPONSE_BYTES:
        raise RuntimeError("[skill] Inference endpoint response exceeds 50 MB limit")
    try:
        data = json.loads(body)
    except ValueError as exc:
        raise RuntimeError("[skill] Inference endpoint did not return JSON") from exc
    records = data.get("records", []) if isinstance(data, dict) else None
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise RuntimeError('[skill] Inference endpoint must return {"records": [{...}, ...]}')
    print(f"[skill] Fetched {len(records)} inference records from {url}")
    return records


# ── Inference ingestion ───────────────────────────────────────────────────────

def _ingest_inference_records(records: list[dict]) -> dict:
    """Push new inference records into the Superwise inference dataset."""
    import time, uuid

    client_id = os.getenv("SUPERWISE_CLIENT_ID")
    client_secret = os.getenv("SUPERWISE_SECRET_TOKEN")
    dataset_id = os.getenv("SUPERWISE_INFERENCE_DATASET_ID")
    dataset_name = os.getenv("SUPERWISE_INFERENCE_DATASET_NAME")

    if not all([client_id, client_secret, dataset_id, dataset_name]):
        raise RuntimeError(
            "Missing one or more Superwise env vars: "
            "SUPERWISE_CLIENT_ID, SUPERWISE_SECRET_TOKEN, "
            "SUPERWISE_INFERENCE_DATASET_ID, SUPERWISE_INFERENCE_DATASET_NAME"
        )

    ingester = SuperwiseIngester(client_id=client_id, client_secret=client_secret)

    posted = 0
    for record in records:
        record["row_id"] = str(uuid.uuid4())
        if ingester._post_record(dataset_id, record):
            posted += 1
        time.sleep(0.05)

    print(f"[skill] Ingested {posted}/{len(records)} inference records")
    return {"ingested": posted, "total": len(records)}


# ── Drift check via Superwise ─────────────────────────────────────────────────

_POLICIES_BASE = "https://api.superwise.ai/v1/policies"
_POLL_INTERVAL = 15   # seconds between status polls
_POLL_MAX = 12        # max polls before giving up (~3 minutes)


def _policy_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


def _parse_policy_results(policy: dict) -> list[dict]:
    """
    Extract per-feature drift scores from a Superwise policy response.

    The exact field name for per-feature scores is not confirmed from docs alone —
    Superwise's schema panels are JS-rendered. We try the most likely candidates
    in order. On first run with real credentials, check superwise_policy_debug.json
    to see the raw response and confirm which field is correct, then update this
    function if needed.

    Known confirmed fields:
        policy["status"]           — top-level: "healthy" | "unhealthy" | "pending" | "error"
        policy["last_evaluation"]  — timestamp of last run

    Candidate per-feature fields (order of likelihood):
        policy["groups"]       — most common pattern in monitoring APIs
        policy["results"]
        policy["evaluations"]
        policy["metrics"]
    """
    import json
    import logging

    # Always dump the raw response at DEBUG level for schema discovery
    logging.debug(f"[skill] Raw policy response:\n{json.dumps(policy, indent=2, default=str)}")

    status = policy.get("status", "unknown")
    results = []

    # Try known candidate field names for per-feature breakdown
    for field in ("groups", "results", "evaluations", "metrics", "dimensions"):
        groups = policy.get(field)
        if groups and isinstance(groups, list) and len(groups) > 0:
            print(f"[skill] Per-feature scores found in policy['{field}']")
            for g in groups:
                feature = (
                    g.get("name") or g.get("feature") or
                    g.get("dimension") or g.get("column") or "unknown"
                )
                score = (
                    g.get("drift_score") or g.get("score") or
                    g.get("value") or g.get("distance") or
                    g.get("distance_score") or 0.0
                )
                group_status = g.get("status", status)
                results.append({
                    "feature": str(feature),
                    "drift_score": float(score),
                    "status": group_status,
                })
            return results

    # Fallback: no per-feature breakdown — report top-level status
    # status_reason may contain the actual score when present
    score_val = None
    status_reason = policy.get("status_reason")
    if isinstance(status_reason, dict):
        score_val = (
            status_reason.get("score") or status_reason.get("distance") or
            status_reason.get("drift_score") or status_reason.get("value")
        )
    if score_val is None:
        score_val = 1.0 if status == "unhealthy" else 0.0

    print(f"[skill] Policy status={status} (distribution_compare returns top-level status only)")
    results.append({
        "feature": "overall",
        "drift_score": float(score_val),
        "status": status,
    })
    return results


def _collect_policy_ids() -> list[tuple[str, str]]:
    """
    Collect all policy IDs from env vars.
    Returns list of (label, policy_id) tuples.

    Reads:
      SUPERWISE_DRIFT_POLICY_ID        — primary policy (required)
      SUPERWISE_DRIFT_POLICY_ID_*      — additional per-column policies (optional)
                                         e.g. SUPERWISE_DRIFT_POLICY_ID_hour_bucket=...
    """
    policies = []
    primary = os.getenv("SUPERWISE_DRIFT_POLICY_ID")
    if primary:
        policies.append(("primary", primary))

    for key, val in sorted(os.environ.items()):
        if key.startswith("SUPERWISE_DRIFT_POLICY_ID_") and val:
            label = key[len("SUPERWISE_DRIFT_POLICY_ID_"):].lower()
            policies.append((label, val))

    return policies


def _check_drift() -> list[dict]:
    """
    Trigger all configured Superwise drift policy evaluations and return results.

    Reads SUPERWISE_DRIFT_POLICY_ID (primary) plus any
    SUPERWISE_DRIFT_POLICY_ID_<column> env vars set by setup_drift_policy.py.
    Triggers and polls each policy, returning a combined result list.

    Returns:
        List of dicts: [{"feature": str, "drift_score": float, "status": str}, ...]
        Returns [] if no policy IDs are configured.
    """
    import json
    import time

    policies = _collect_policy_ids()
    if not policies:
        print(
            "[skill] No SUPERWISE_DRIFT_POLICY_ID vars set. "
            "Run setup_drift_policy.py first, then add the IDs to .env."
        )
        return []

    client_id = os.getenv("SUPERWISE_CLIENT_ID")
    client_secret = os.getenv("SUPERWISE_SECRET_TOKEN")
    if not client_id or not client_secret:
        print("[skill] SUPERWISE_CLIENT_ID or SUPERWISE_SECRET_TOKEN not set.")
        return []

    from superwise_api.superwise_client import SuperwiseClient
    sw = SuperwiseClient(client_id=client_id, client_secret=client_secret)
    token = sw.configuration.access_token
    headers = _policy_headers(token)
    auto_trigger = os.getenv("SUPERWISE_AUTO_TRIGGER", "true").lower() == "true"

    print(f"[skill] Checking {len(policies)} policy/policies: {[label for label, _ in policies]}")

    all_results = []
    for label, policy_id in policies:
        print(f"[skill] ── Policy: {label} ({policy_id}) ──")

        if auto_trigger:
            try:
                resp = requests.post(
                    f"{_POLICIES_BASE}/{policy_id}/trigger", headers=headers, timeout=15
                )
                if resp.status_code in (200, 202, 204):
                    print(f"[skill] Triggered successfully.")
                else:
                    print(f"[skill] Trigger returned HTTP {resp.status_code}: {resp.text}")
            except requests.RequestException as exc:
                print(f"[skill] WARNING: Could not trigger policy: {exc}")

        time.sleep(5)
        policy: dict = {}
        for attempt in range(1, _POLL_MAX + 1):
            try:
                resp = requests.get(
                    f"{_POLICIES_BASE}/{policy_id}", headers=headers, timeout=15
                )
                resp.raise_for_status()
                policy = resp.json()
            except requests.RequestException as exc:
                print(f"[skill] Poll {attempt}/{_POLL_MAX} failed: {exc}")
                time.sleep(_POLL_INTERVAL)
                continue

            status = policy.get("status", "unknown")
            is_running = policy.get("is_running", False)
            is_triggered = policy.get("is_triggered", False)
            print(f"[skill] Poll {attempt}/{_POLL_MAX} — status={status} running={is_running} triggered={is_triggered}")

            if not is_running and not is_triggered and status != "pending":
                break
            time.sleep(_POLL_INTERVAL)
        else:
            print(f"[skill] Policy still running after {_POLL_MAX} polls — using last known state.")

        if not policy:
            print(f"[skill] No data retrieved for policy {label}.")
            continue

        results = _parse_policy_results(policy)
        # Tag each result with the column label if it came back as "overall"
        for r in results:
            if r["feature"] == "overall" and label != "primary":
                r["feature"] = label
        all_results.extend(results)

    # Save last policy response for debugging
    debug_path = "superwise_policy_debug.json"
    try:
        with open(debug_path, "w") as f:
            json.dump(policy, f, indent=2, default=str)
        print(f"[skill] Raw policy response saved to {debug_path}")
    except Exception:
        pass

    return all_results


# ── Message formatting ────────────────────────────────────────────────────────

def _format_drift_message(drift_results: list[dict], model_name: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    high = [r for r in drift_results if r.get("drift_score", 0) > DRIFT_HIGH]
    moderate = [r for r in drift_results if DRIFT_MODERATE < r.get("drift_score", 0) <= DRIFT_HIGH]

    if high:
        lines = [
            f"⚠️ Drift Detected — {model_name}",
            "",
            "Features with high drift from training baseline:",
            "",
        ]
        for r in high:
            lines.append(f"• {r['feature']} — score: {r['drift_score']:.4f} (High)")
        if moderate:
            lines.append("")
            lines.append("Also worth monitoring (moderate drift):")
            for r in moderate:
                lines.append(f"  • {r['feature']} — score: {r['drift_score']:.4f}")
        lines += ["", "Model predictions may no longer be reliable.", f"\nLast checked: {now}"]
    elif drift_results:
        lines = [
            f"✅ Drift Check — {model_name} — No significant drift detected.",
            "",
            "Feature drift scores (all below alert threshold):",
        ]
        for r in drift_results:
            lines.append(f"  {r['feature']}  {r['drift_score']:.4f}")
        lines.append(f"\nLast checked: {now}")
    else:
        lines = [
            f"ℹ️ Drift Check — {model_name}",
            "",
            "No drift results available yet.",
            "Ensure your Superwise drift policy is configured (see SKILL.md).",
            f"\nLast checked: {now}",
        ]

    return "\n".join(lines)


# ── Public entrypoint ─────────────────────────────────────────────────────────

def run(inference_records: list[dict] | None = None) -> dict:
    """
    OpenClaw skill entrypoint. Also callable standalone via `python skill.py`.

    Flow:
      1. Fetch inference records (from endpoint or passed in directly)
      2. Ingest records into the Superwise inference dataset
      3. Query Superwise for drift results
      4. Print and return a plain-text summary

    Args:
        inference_records: Pre-fetched records to ingest. If None, fetches from
                           INFERENCE_ENDPOINT_URL.

    Returns:
        {
            "message":      str,
            "alert_fired":  bool,
            "high_drift_features": list[str],
            "ingest_result": dict,
        }
    """
    model_name = os.getenv("MODEL_NAME", "tabular_model")

    if inference_records is None:
        inference_records = _fetch_inference_records()

    ingest_result = _ingest_inference_records(inference_records)

    drift_results = _check_drift()

    high_drift = [r for r in drift_results if r.get("drift_score", 0) > DRIFT_HIGH]
    message = _format_drift_message(drift_results, model_name)

    print(f"[skill] Drift summary:\n{'─' * 40}\n{message}\n{'─' * 40}")

    return {
        "message": message,
        "alert_fired": len(high_drift) > 0,
        "high_drift_features": [r["feature"] for r in high_drift],
        "ingest_result": ingest_result,
    }


if __name__ == "__main__":
    result = run()
    print(f"\n[skill] Done: {result}")
