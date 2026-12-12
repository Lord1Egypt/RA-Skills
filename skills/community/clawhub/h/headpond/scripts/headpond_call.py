"""Call one workflow on a locally running Headpond preview."""

import argparse
import http.client
import json
import re
import sys

SAMPLE = {"workflow": "ticket.triage", "text": "The login page is unavailable after planned maintenance."}
MAX_RESPONSE_BYTES = 2_000_000


def call(method, path, payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", 8080, timeout=25)
    try:
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        connection.request(method, path, json.dumps(payload).encode() if payload is not None else None, headers)
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Headpond returned HTTP {response.status} for {path}")
        content = response.read(MAX_RESPONSE_BYTES + 1)
        if len(content) > MAX_RESPONSE_BYTES:
            raise ValueError("Headpond's response was too large")
        return json.loads(content), response.getheader("X-Headpond-Run-Id")
    finally:
        connection.close()


def run(request):
    workflow, text = request["workflow"], request["text"]
    if not isinstance(workflow, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", workflow):
        raise ValueError("Provide a valid workflow ID")
    if not isinstance(text, str) or not text.strip() or len(text) > 32000:
        raise ValueError("Provide between 1 and 32,000 characters of text")
    health, _ = call("GET", "/healthz")
    if health.get("status") != "ok":
        raise ValueError("The local gateway did not report a healthy state")
    catalog, _ = call("GET", "/v1/models")
    if workflow not in {model["id"] for model in catalog["data"]}:
        raise ValueError("The requested workflow is unavailable on this gateway")
    result, run_id = call("POST", "/v1/chat/completions", {
        "model": workflow, "messages": [{"role": "user", "content": text}],
    })
    if not run_id or not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise ValueError("Headpond did not return a valid run ID")
    return {
        "workflow": workflow, "model": result["model"], "run_id": run_id,
        "content": result["choices"][0]["message"]["content"], "usage": result.get("usage"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--smoke", action="store_true", help="send one synthetic ticket")
    mode.add_argument("--stdin-json", action="store_true", help="read a workflow and text as JSON")
    args = parser.parse_args()
    try:
        request = SAMPLE if args.smoke else json.loads(sys.stdin.buffer.read(262145))
        if not isinstance(request, dict) or set(request) != {"workflow", "text"}:
            raise ValueError("Expected a JSON object containing only workflow and text")
        print(json.dumps(run(request), ensure_ascii=True))
    except (OSError, http.client.HTTPException):
        print("Could not reach local Headpond at 127.0.0.1:8080. Start the gateway and try again.", file=sys.stderr)
        return 1
    except (ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError):
        print("The request or Headpond response was invalid. Check the workflow, gateway health, and input.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
