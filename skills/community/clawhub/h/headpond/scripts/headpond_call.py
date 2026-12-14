"""Call one workflow on a locally running Headpond preview."""

import argparse
import http.client
import json
import os
import re
import sys

SAMPLE = {"workflow": "ticket.triage", "text": "The login page is unavailable after planned maintenance."}
MAX_RESPONSE_BYTES = 2_000_000


class GatewayError(Exception):
    """An actionable error with no request or upstream response text."""


def call(port, method, path, payload=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=25)
    try:
        headers = {"Content-Type": "application/json"} if payload is not None else {}
        connection.request(method, path, json.dumps(payload).encode() if payload is not None else None, headers)
        response = connection.getresponse()
        if response.status == 422:
            raise GatewayError("Headpond could not infer the workflow. Ask for an explicit workflow ID.")
        if response.status != 200:
            raise GatewayError(f"Headpond returned HTTP {response.status} for {path}")
        content = response.read(MAX_RESPONSE_BYTES + 1)
        if len(content) > MAX_RESPONSE_BYTES:
            raise ValueError("Headpond's response was too large")
        return json.loads(content), response.getheader("X-Headpond-Run-Id")
    finally:
        connection.close()


def workflows(port):
    health, _ = call(port, "GET", "/healthz")
    if health.get("status") != "ok":
        raise ValueError("The local gateway did not report a healthy state")
    catalog, _ = call(port, "GET", "/v1/models")
    return [model["id"] for model in catalog["data"]]


def run(request, port=8080):
    workflow, text = request["workflow"], request["text"]
    if not isinstance(workflow, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", workflow):
        raise ValueError("Provide a valid workflow ID")
    if not isinstance(text, str) or not text.strip() or len(text) > 32000:
        raise ValueError("Provide between 1 and 32,000 characters of text")
    if workflow not in workflows(port):
        raise GatewayError("Workflow unavailable. List the gateway workflows with --list-workflows.")
    result, run_id = call(port, "POST", "/v1/chat/completions", {
        "model": workflow, "messages": [{"role": "user", "content": text}],
    })
    if not run_id or not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise ValueError("Headpond did not return a valid run ID")
    output = {
        "workflow": workflow, "model": result["model"], "run_id": run_id,
        "content": result["choices"][0]["message"]["content"], "usage": result.get("usage"),
    }
    if workflow == "headpond.auto":
        output["resolved_workflow"] = result["headpond_workflow"]
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list-workflows", action="store_true", help="list IDs without running a model")
    mode.add_argument("--smoke", action="store_true", help="send one synthetic ticket")
    mode.add_argument("--stdin-json", action="store_true", help="read a workflow and text as JSON")
    args = parser.parse_args()
    value = os.environ.get("HEADPOND_PORT", "8080")
    if not re.fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= 65535:
        parser.error("Set HEADPOND_PORT to a local port from 1 to 65535.")
    port = int(value)
    try:
        if args.list_workflows:
            print(json.dumps({"workflows": workflows(port)}))
            return 0
        request = SAMPLE if args.smoke else json.loads(sys.stdin.buffer.read(262145))
        if not isinstance(request, dict) or set(request) != {"workflow", "text"}:
            raise ValueError("Expected a JSON object containing only workflow and text")
        print(json.dumps(run(request, port), ensure_ascii=True))
    except GatewayError as error:
        print(error, file=sys.stderr)
        return 1
    except (OSError, http.client.HTTPException):
        print(f"Could not reach Headpond at 127.0.0.1:{port}. Check the gateway and HEADPOND_PORT.", file=sys.stderr)
        return 1
    except (ValueError, TypeError, AttributeError, KeyError, IndexError, RecursionError):
        print("Check the workflow ID, gateway health, and input. Use --list-workflows for available IDs.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
