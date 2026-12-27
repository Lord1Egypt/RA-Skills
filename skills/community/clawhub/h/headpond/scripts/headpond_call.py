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
        content = response.read(MAX_RESPONSE_BYTES + 1)
        if len(content) > MAX_RESPONSE_BYTES:
            raise ValueError("Headpond's response was too large")
        run_id = response.getheader("X-Headpond-Run-Id")
        if response.status != 200:
            errors = {
                "policy_changed": "Routing policy changed. Preview again before sending.",
                "over_limit": "Estimate over limit. No call made. Stop and ask the user.",
                "unpriced": "Incomplete prices. No call made. Ask the operator to check rates.",
                "invalid_estimate_limit": "Use a USD limit with up to nine decimal places.",
                "abstained": "Headpond could not infer the workflow. Ask for an explicit workflow ID.",
                "explicit_required": "A classifier call would be needed. Ask for an explicit workflow ID.",
                "unknown_run": "No receipt found for that run ID.",
            }
            code = json.loads(content).get("error", {}).get("code")
            if code == "approval_required" and run_id and re.fullmatch(r"[0-9a-f]{32}", run_id):
                raise GatewayError(f"Spending decision pending for {run_id}. Do not retry. "
                                   f"Review at http://127.0.0.1:{port}/spend#{run_id}")
            message = errors.get(code, f"Headpond returned HTTP {response.status}.")
            if run_id and re.fullmatch(r"[0-9a-f]{32}", run_id):
                message += f" Check --receipt {run_id} before retrying."
            raise GatewayError(message)
        return json.loads(content), run_id
    finally:
        connection.close()


def workflows(port):
    health, _ = call(port, "GET", "/healthz")
    if health.get("status") != "ok":
        raise ValueError("The local gateway did not report a healthy state")
    catalog, _ = call(port, "GET", "/v1/models")
    return [model["id"] for model in catalog["data"]]


def run(request, port=8080, *, preview=False, limit=None, revision=None):
    workflow, text = request["workflow"], request["text"]
    if not isinstance(workflow, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", workflow):
        raise ValueError("Provide a valid workflow ID")
    if not isinstance(text, str) or not text.strip() or len(text) > 32000:
        raise ValueError("Provide between 1 and 32,000 characters of text")
    if workflow not in workflows(port):
        raise GatewayError("Workflow unavailable. List the gateway workflows with --list-workflows.")
    body = {"model": workflow, "messages": [{"role": "user", "content": text}]}
    if limit is not None:
        body["headpond_max_estimate_usd"] = limit
    if revision is not None:
        body["headpond_policy_revision"] = revision
    if preview:
        return call(port, "POST", "/api/preview", body)[0]
    result, run_id = call(port, "POST", "/v1/chat/completions", body)
    if not run_id or not re.fullmatch(r"[0-9a-f]{32}", run_id):
        raise ValueError("Headpond did not return a valid run ID")
    output = {
        "workflow": workflow, "model": result["model"], "run_id": run_id,
        "content": result["choices"][0]["message"]["content"], "usage": result.get("usage"),
    }
    if "headpond_receipt" in result:
        output["receipt"] = result["headpond_receipt"]
    if workflow == "headpond.auto":
        output["resolved_workflow"] = result["headpond_workflow"]
    return output


def adaptive(port, access=None):
    """Read the routing state or submit one built-in fictional packet. No decision endpoint."""
    state, _ = call(port, "GET", "/api/adaptive")
    if state.get("simulated") is not True:
        raise GatewayError("Use the Headpond routing simulator for this command.")
    summary = {k: state[k] for k in ("mode", "source", "threshold", "preview", "simulated")}
    if access is None:
        summary["review_url"] = f"http://127.0.0.1:{port}/adaptive"
        return summary
    row, _ = call(port, "POST", "/api/spend/request", {"fixture": "complex", "access": access})
    key = row["run_id"]
    if not re.fullmatch(r"[0-9a-f]{32}", key) or row.get("simulated") is not True:
        raise GatewayError("Could not confirm the simulator response. Do not repeat the request.")
    result = {k: row[k] for k in ("run_id", "state", "model", "workflow", "estimated_usd",
                                  "threshold_usd", "expires_at", "question", "simulated") if k in row}
    path = f"spend#{key}" if row["state"] == "pending" else "private-intake"
    result["review_url"] = f"http://127.0.0.1:{port}/{path}"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list-workflows", action="store_true", help="list IDs without running a model")
    mode.add_argument("--smoke", action="store_true", help="send one synthetic ticket")
    mode.add_argument("--stdin-json", action="store_true", help="read a workflow and text as JSON")
    mode.add_argument("--preview", action="store_true", help="preview workflow and text from stdin without inference")
    mode.add_argument("--receipt", metavar="RUN_ID", help="read all attempts for one run")
    mode.add_argument("--routing-status", action="store_true", help="read the simulator's active cutoff")
    mode.add_argument("--routing-demo", choices=("public", "restricted"), help="run one simulated packet")
    parser.add_argument("--max-estimate-usd", help="stop if the route estimate is unknown or above this USD amount")
    parser.add_argument("--revision", help="require the policy revision from a preview")
    args = parser.parse_args()
    if (args.list_workflows or args.receipt is not None or args.routing_status or args.routing_demo) and (
            args.max_estimate_usd is not None or args.revision is not None):
        parser.error("Limits and revisions apply only to requests and previews.")
    value = os.environ.get("HEADPOND_PORT", "8080")
    if not re.fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= 65535:
        parser.error("Set HEADPOND_PORT to a local port from 1 to 65535.")
    port = int(value)
    try:
        if args.routing_status or args.routing_demo:
            print(json.dumps(adaptive(port, args.routing_demo)))
            return 0
        if args.receipt is not None:
            if not re.fullmatch(r"[0-9a-f]{32}", args.receipt):
                parser.error("Expected a 32-character lowercase hexadecimal run ID.")
            print(json.dumps(call(port, "GET", "/api/runs/" + args.receipt + "/receipt")[0]))
            return 0
        if args.list_workflows:
            print(json.dumps({"workflows": workflows(port)}))
            return 0
        request = SAMPLE if args.smoke else json.loads(sys.stdin.buffer.read(262145))
        if not isinstance(request, dict) or set(request) != {"workflow", "text"}:
            raise ValueError("Expected a JSON object containing only workflow and text")
        print(json.dumps(run(request, port, preview=args.preview,
                             limit=args.max_estimate_usd, revision=args.revision), ensure_ascii=True))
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
