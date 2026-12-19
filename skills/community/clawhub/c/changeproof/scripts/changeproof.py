#!/usr/bin/env python3
"""ChangeProof: deterministic, stateful release-impact evidence for OpenClaw.

Stdlib only. It never upgrades dependencies or calls a package registry. The
OpenClaw agent coordinates scan -> check -> render -> record; this program is
the evidence and persistence boundary.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any

VERSION = "1.0.2"
DECISIONS = {"triaged", "deferred", "accepted"}


class ChangeProofError(Exception):
    """An actionable input or state error."""


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def load_json(path: str | Path) -> Any:
    p = Path(path)
    try:
        with p.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise ChangeProofError(f"File not found: {p}") from exc
    except json.JSONDecodeError as exc:
        raise ChangeProofError(f"Invalid JSON in {p}: line {exc.lineno}: {exc.msg}") from exc


def write_json(path: str | Path, value: Any) -> None:
    atomic_write(Path(path), json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def emit(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def artifact_key(release_id: str) -> str:
    readable = re.sub(r"[^A-Za-z0-9._-]+", "-", release_id).strip("-.")[:70] or "release"
    digest = hashlib.sha256(release_id.encode("utf-8")).hexdigest()[:12]
    return f"{readable}-{digest}"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ChangeProofError(message)


def validate_release(raw: Any, index: int) -> dict[str, Any]:
    require(isinstance(raw, dict), f"releases[{index}] must be an object")
    release = copy.deepcopy(raw)
    for field in ("id", "package", "version", "source_url", "before", "after"):
        require(isinstance(release.get(field), str) and release[field].strip(),
                f"releases[{index}].{field} must be a non-empty string")
    require(release["source_url"].startswith(("https://", "http://")),
            f"releases[{index}].source_url must be an HTTP(S) URL")
    usage = release.get("usage")
    require(isinstance(usage, dict), f"releases[{index}].usage must be an object")
    for field in ("operations", "response_properties", "request_properties"):
        require(isinstance(usage.get(field), list), f"releases[{index}].usage.{field} must be an array")
        require(all(isinstance(item, str) and item for item in usage[field]),
                f"releases[{index}].usage.{field} entries must be non-empty strings")
    return release


def load_state(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        return {"schema_version": 1, "processed": {}, "history": []}
    state = load_json(p)
    require(isinstance(state, dict), "State must be a JSON object")
    require(state.get("schema_version") == 1, "Unsupported state schema_version")
    require(isinstance(state.get("processed"), dict), "State.processed must be an object")
    require(isinstance(state.get("history"), list), "State.history must be an array")
    return state


def command_scan(args: argparse.Namespace) -> dict[str, Any]:
    payload = load_json(args.releases)
    raw_releases = payload.get("releases") if isinstance(payload, dict) else None
    if not isinstance(raw_releases, list) or not raw_releases:
        raise ChangeProofError("Input must contain a non-empty releases array")
    releases = [validate_release(item, i) for i, item in enumerate(raw_releases)]
    ids = [item["id"] for item in releases]
    require(len(ids) == len(set(ids)), "Release IDs must be unique within the input")
    state = load_state(args.state)
    fresh = [item for item in releases if item["id"] not in state["processed"]]
    duplicates = [item["id"] for item in releases if item["id"] in state["processed"]]
    result = {
        "schema_version": 1,
        "tool": "changeproof",
        "tool_version": VERSION,
        "scanned_at": utc_now(),
        "input": str(Path(args.releases).resolve()),
        "new_releases": fresh,
        "duplicates": duplicates,
        "next": "Run check once for every new release, then render; do not infer compatibility from semver."
    }
    write_json(args.out, result)
    return {"ok": True, "scan": str(Path(args.out)), "new": len(fresh), "duplicates": len(duplicates),
            "release_ids": [item["id"] for item in fresh]}


def resolve_spec(reference: str, release_input_path: str | Path) -> tuple[Path, dict[str, Any]]:
    # References stay beside the release input (or in its descendants). This
    # prevents a release feed from making the agent read arbitrary host files.
    base = Path(release_input_path).resolve().parent
    candidate = (base / reference).resolve()
    require(candidate == base or base in candidate.parents,
            f"Spec reference escapes the demo/input directory: {reference}")
    spec = load_json(candidate)
    require(isinstance(spec, dict) and isinstance(spec.get("paths"), dict),
            f"OpenAPI document must contain a paths object: {candidate}")
    return candidate, spec


def operation(spec: dict[str, Any], path: str, method: str) -> dict[str, Any] | None:
    item = spec["paths"].get(path)
    if not isinstance(item, dict):
        return None
    value = item.get(method.lower())
    return value if isinstance(value, dict) else None


def schema_at(document: dict[str, Any], pointer: str) -> dict[str, Any] | None:
    if pointer == "":
        return document if isinstance(document, dict) else None
    if not pointer.startswith("/"):
        return None
    current: Any = document
    for encoded in pointer[1:].split("/"):
        token = encoded.replace("~1", "/").replace("~0", "~")
        if not isinstance(current, dict) or token not in current:
            return None
        current = current[token]
    return current if isinstance(current, dict) else None


def resolve_schema(schema: dict[str, Any] | None, spec: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(schema, dict):
        return None
    ref = schema.get("$ref")
    if isinstance(ref, str) and ref.startswith("#/"):
        return resolve_schema(schema_at(spec, ref[1:]), spec)
    return schema


def response_schema(op: dict[str, Any] | None, spec: dict[str, Any]) -> dict[str, Any] | None:
    if not op:
        return None
    responses = op.get("responses")
    if not isinstance(responses, dict):
        return None
    response = responses.get("200") or responses.get("default")
    if not isinstance(response, dict):
        return None
    content = response.get("content")
    if not isinstance(content, dict):
        return None
    media = content.get("application/json")
    if not isinstance(media, dict):
        return None
    return resolve_schema(media.get("schema"), spec)


def request_schema(op: dict[str, Any] | None, spec: dict[str, Any]) -> dict[str, Any] | None:
    if not op:
        return None
    body = op.get("requestBody")
    if not isinstance(body, dict):
        return None
    content = body.get("content")
    if not isinstance(content, dict):
        return None
    media = content.get("application/json")
    if not isinstance(media, dict):
        return None
    return resolve_schema(media.get("schema"), spec)


def finding(rule: str, severity: str, summary: str, evidence: dict[str, Any], recommendation: str) -> dict[str, Any]:
    return {"rule": rule, "severity": severity, "summary": summary,
            "evidence": evidence, "recommendation": recommendation}


def compare_release(release: dict[str, Any], before_path: Path, before: dict[str, Any],
                    after_path: Path, after: dict[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    usage = release["usage"]
    for used in usage["operations"]:
        require(" " in used, f"Invalid operation usage '{used}'; expected 'METHOD /path'")
        method, path = used.split(" ", 1)
        old_op = operation(before, path, method)
        new_op = operation(after, path, method)
        if old_op and not new_op:
            findings.append(finding("CP001_USED_OPERATION_REMOVED", "critical",
                f"Used operation {method.upper()} {path} was removed.",
                {"before": str(before_path), "after": str(after_path), "operation": used},
                "Keep the old operation available or migrate the caller before upgrading."))
            continue
        if not old_op or not new_op:
            continue
        old_required = set((old_op.get("requestBody") or {}).get("required") and
                           (request_schema(old_op, before) or {}).get("required", []) or [])
        new_required = set((new_op.get("requestBody") or {}).get("required") and
                           (request_schema(new_op, after) or {}).get("required", []) or [])
        for name in sorted(new_required - old_required):
            if name in usage["request_properties"]:
                findings.append(finding("CP003_USED_REQUEST_NOW_REQUIRED", "high",
                    f"Request property '{name}' is newly required by {method.upper()} {path}.",
                    {"operation": used, "property": name, "before_required": sorted(old_required),
                     "after_required": sorted(new_required)},
                    "Send a valid value or pin the previous version until the caller is updated."))
    for pointer in usage["response_properties"]:
        # Usage pointers include the operation pointer followed by the response schema pointer.
        marker = "/responses/200/content/application/json/schema"
        require(marker in pointer,
                f"Invalid response property usage '{pointer}'; expected an OpenAPI JSON pointer")
        op_pointer, property_pointer = pointer.split(marker, 1)
        path_token = op_pointer[len("/paths/"):].rsplit("/", 1)[0]
        path = path_token.replace("~1", "/").replace("~0", "~")
        method = op_pointer.rsplit("/", 1)[-1]
        old_op = operation(before, path, method)
        new_op = operation(after, path, method)
        old_response_schema = response_schema(old_op, before)
        new_response_schema = response_schema(new_op, after)
        if old_response_schema is None or new_response_schema is None:
            # CP001 already reports the removed operation. Avoid duplicate, less precise findings.
            continue
        old_prop = resolve_schema(schema_at(old_response_schema, property_pointer), old_response_schema)
        new_prop = resolve_schema(schema_at(new_response_schema, property_pointer), new_response_schema)
        evidence = {"operation": f"{method.upper()} {path}", "json_pointer": pointer,
                    "before": old_prop, "after": new_prop}
        if old_prop is not None and new_prop is None:
            findings.append(finding("CP002_USED_RESPONSE_PROPERTY_REMOVED", "high",
                f"Used response property at {property_pointer or '/'} no longer exists.", evidence,
                "Map the replacement explicitly and add a consumer contract test before upgrading."))
        elif old_prop is not None and new_prop is not None and old_prop.get("type") != new_prop.get("type"):
            findings.append(finding("CP004_USED_RESPONSE_TYPE_CHANGED", "high",
                f"Used response property type changed from {old_prop.get('type')} to {new_prop.get('type')}.",
                evidence, "Update deserialization and numeric/string handling before upgrading."))
    return findings


def command_check(args: argparse.Namespace) -> dict[str, Any]:
    scan = load_json(args.scan)
    releases = scan.get("new_releases") if isinstance(scan, dict) else None
    if not isinstance(releases, list):
        raise ChangeProofError("Scan has no new_releases array")
    selected = [item for item in releases if item.get("id") == args.release_id]
    require(len(selected) == 1, f"Release ID is not present as a new release in this scan: {args.release_id}")
    release = validate_release(selected[0], 0)
    before_path, before = resolve_spec(release["before"], scan["input"])
    after_path, after = resolve_spec(release["after"], scan["input"])
    findings = compare_release(release, before_path, before, after_path, after)
    evidence = {
        "schema_version": 1,
        "release_id": release["id"],
        "package": release["package"],
        "version": release["version"],
        "source_url": release["source_url"],
        "checked_at": utc_now(),
        "status": "action_required" if findings else "no_used_contract_impact",
        "findings": findings,
        "scope": "Only declared consumer usage is assessed; this is not a proof of runtime compatibility.",
        "specs": {"before": str(before_path), "after": str(after_path)},
        "digests": {
            "before_sha256": hashlib.sha256(before_path.read_bytes()).hexdigest(),
            "after_sha256": hashlib.sha256(after_path.read_bytes()).hexdigest(),
        },
    }
    out_dir = Path(args.out_dir)
    target = out_dir / f"{artifact_key(release['id'])}.json"
    write_json(target, evidence)
    return {"ok": True, "release_id": release["id"], "status": evidence["status"],
            "findings": len(findings), "evidence": str(target)}


def render_report(scan: dict[str, Any], evidence_items: list[dict[str, Any]]) -> str:
    lines = ["# ChangeProof release-impact report", "",
             f"Generated: {utc_now()}", "",
             "> Scope: deterministic checks against declared consumer usage. "
             "`no_used_contract_impact` is not a guarantee of runtime compatibility.", "",
             "| Release | Used-contract verdict | Findings | Source |", "|---|---|---:|---|"]
    for item in evidence_items:
        lines.append(f"| {item['package']} {item['version']} | {item['status']} | "
                     f"{len(item['findings'])} | [release]({item['source_url']}) |")
    for item in evidence_items:
        lines.extend(["", f"## {item['package']} {item['version']}", "",
                      f"Release source: {item['source_url']}", "",
                      f"Evidence SHA-256 (before): `{item['digests']['before_sha256']}`  ",
                      f"Evidence SHA-256 (after): `{item['digests']['after_sha256']}`"])
        if not item["findings"]:
            lines.extend(["", "No removed operation, removed response property, newly required request "
                              "property, or response type change was found in the declared usage."])
        for number, issue in enumerate(item["findings"], 1):
            lines.extend(["", f"### {number}. {issue['rule']} — {issue['severity']}", "",
                          issue["summary"], "", f"**Recommendation:** {issue['recommendation']}", "",
                          "```json", json.dumps(issue["evidence"], indent=2, ensure_ascii=False), "```"])
    lines.extend(["", "## Required next step", "",
                  "Review each `action_required` release. ChangeProof does not upgrade dependencies, "
                  "modify application code, or publish anything. Record a triage decision only after "
                  "reading this report.", ""])
    return "\n".join(lines)


def command_render(args: argparse.Namespace) -> dict[str, Any]:
    scan = load_json(args.scan)
    releases = scan.get("new_releases") if isinstance(scan, dict) else None
    if not isinstance(releases, list):
        raise ChangeProofError("Scan has no new_releases array")
    evidence_items = []
    for release in releases:
        path = Path(args.evidence_dir) / f"{artifact_key(release['id'])}.json"
        item = load_json(path)
        require(item.get("release_id") == release["id"], f"Evidence release mismatch: {path}")
        evidence_items.append(item)
    content = render_report(scan, evidence_items)
    atomic_write(Path(args.out), content)
    return {"ok": True, "report": str(Path(args.out)), "releases": len(evidence_items),
            "action_required": sum(item["status"] == "action_required" for item in evidence_items)}


def command_record(args: argparse.Namespace) -> dict[str, Any]:
    state = load_state(args.state)
    scan = load_json(args.scan)
    require(any(item.get("id") == args.release_id for item in scan.get("new_releases", [])),
            f"Release is not in this scan: {args.release_id}")
    require(args.release_id not in state["processed"], f"Release already processed: {args.release_id}")
    evidence = load_json(args.evidence)
    require(evidence.get("release_id") == args.release_id, "Evidence does not match release ID")
    require(evidence.get("status") in {"action_required", "no_used_contract_impact"}, "Invalid evidence status")
    record = {"release_id": args.release_id, "decision": args.decision, "note": args.note,
              "evidence": str(Path(args.evidence).resolve()), "evidence_sha256": hashlib.sha256(
                  Path(args.evidence).read_bytes()).hexdigest(), "recorded_at": utc_now()}
    state["processed"][args.release_id] = record
    state["history"].append(record)
    write_json(args.state, state)
    return {"ok": True, "state": str(Path(args.state)), "release_id": args.release_id,
            "decision": args.decision, "processed": len(state["processed"])}


def command_status(args: argparse.Namespace) -> dict[str, Any]:
    state = load_state(args.state)
    counts = {decision: 0 for decision in sorted(DECISIONS)}
    for record in state["processed"].values():
        decision = record.get("decision")
        if decision in counts:
            counts[decision] += 1
    return {"ok": True, "processed": len(state["processed"]), "decisions": counts,
            "history_entries": len(state["history"])}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="changeproof", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="Find unprocessed releases without mutating state")
    scan.add_argument("--releases", required=True)
    scan.add_argument("--state", required=True)
    scan.add_argument("--out", required=True)
    scan.set_defaults(func=command_scan)
    check = sub.add_parser("check", help="Compare one release against declared consumer usage")
    check.add_argument("--scan", required=True)
    check.add_argument("--release-id", required=True)
    check.add_argument("--out-dir", required=True)
    check.set_defaults(func=command_check)
    render = sub.add_parser("render", help="Render a report only when every evidence artifact exists")
    render.add_argument("--scan", required=True)
    render.add_argument("--evidence-dir", required=True)
    render.add_argument("--out", required=True)
    render.set_defaults(func=command_render)
    record = sub.add_parser("record", help="Atomically persist a triage decision and evidence digest")
    record.add_argument("--state", required=True)
    record.add_argument("--scan", required=True)
    record.add_argument("--release-id", required=True)
    record.add_argument("--evidence", required=True)
    record.add_argument("--decision", choices=sorted(DECISIONS), required=True)
    record.add_argument("--note", required=True)
    record.set_defaults(func=command_record)
    status = sub.add_parser("status", help="Summarize persistent state")
    status.add_argument("--state", required=True)
    status.set_defaults(func=command_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
        emit(result)
        return 0
    except ChangeProofError as exc:
        emit({"ok": False, "error": str(exc)})
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
