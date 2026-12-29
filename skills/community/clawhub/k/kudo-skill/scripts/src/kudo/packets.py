"""What the agents get to read: the issues, the claims with their evidence, and the rules of the checks.

Every line that a scanner or a server wrote starts with "| ", so it can never look like a heading or a task.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from pathlib import Path

from kudo.evidence import Evidence, hosts_of
from kudo.logparts import BOTTOM
from kudo.summary import GAPS

LONGEST_PACKET = 45_000  # characters
LONGEST_PROOF = 2_500  # characters of one piece of evidence. The complete one is in proofs.jsonl
BASELINES = {"TLS": "tls-baseline.json", "SSH": "ssh-baseline.txt"}


def line(value: object, length: int = 300) -> str:
    text = " ".join(str(value).split())
    return text if len(text) <= length else f"{text[:length]} ..."


def some(values: list[str], most: int = 5) -> str:
    return ", ".join(values[:most]) + (f" and {len(values) - most} more" if len(values) > most else "")


def quoted(text: str, length: int = LONGEST_PROOF) -> str:
    more = f"\n[{len(text) - length:,} characters more in proofs.jsonl]" if len(text) > length else ""
    return "\n".join(f"| {part}" for part in text[:length].split("\n")) + more


def with_code(name: str, text: str) -> str:
    code = hashlib.sha256(f"{name}{text}".encode()).hexdigest()[:6].upper()
    return f"{text.rstrip()}\n{BOTTOM}{code}\n"


def packed(entries: Iterable[tuple[str, str]], most: int) -> list[list[tuple[str, str]]]:
    """entries: an ID and its text. Fills packets that can be read in one go, and never tears an entry apart."""
    packets: list[list[tuple[str, str]]] = []
    size = 0
    for name, text in entries:
        if not packets or len(packets[-1]) >= most or size + len(text) > LONGEST_PACKET:
            packets.append([])
            size = 0
        packets[-1].append((name, text))
        size += len(text)
    return packets


# --- for all


def policy(evidence: Evidence, folder: Path) -> str:
    """How every check decides. folder: where the rules for TLS and SSH are."""
    parts = ["# The checks of kudo and their rules"]
    for check in evidence.catalogue.checks.values():
        parts.append(f"{check.id}: {check.question}\n  Good: {check.passes}.\n  Issue: {check.fails}.")
    for name, file in BASELINES.items():
        path = folder / file
        if path.is_file():
            parts.append(f"## Allowed for {name}\n\n{quoted(path.read_text(encoding='utf-8'), 20_000)}")
    ports = evidence.run.settings.approved_ports
    parts.append(
        f"## Ports that the client approved\n\n{quoted(ports, 20_000) if ports else 'The client gave no list.'}"
    )
    return "\n\n".join(parts) + "\n"


def issues(evidence: Evidence) -> str:
    rows = [
        f"{issue['issue_id']} | {issue['check_id']} | {issue['endpoint']} | {line(issue['title'])}"
        f" | {line(issue['observed'])} | {', '.join([*issue['evidence'][:3], *issue['cves']])}"
        for issue in evidence.issues.values()
    ]
    return (
        f"# {len(rows)} issues in File A\n\nID | check | place | title | observed | evidence and CVE\n\n"
        + "\n".join(rows)
        + "\n"
    )


def complete(evidence: Evidence) -> str:
    """Every result that a log can still weaken, one line for each, so that an agent can search for a place."""
    rows = [
        f"{check['check_id']} | {check['endpoint']} | {check['state']} | {line(check['detail'], 160)}"
        for check in evidence.checks.values()
        if check["state"].startswith("assessed")
    ]
    return (
        f"# {len(rows)} checks that File A calls complete\n\ncheck | place | state | detail\n\n"
        + "\n".join(rows)
        + "\n"
    )


def results(evidence: Evidence) -> str:
    """What has no clear answer, and what was seen without a judgement."""
    gaps: dict[tuple[str, str, str], list[str]] = {}
    for check in evidence.checks.values():
        if check["state"] in GAPS:
            gaps.setdefault((check["check_id"], check["state"], line(check["detail"])), []).append(check["endpoint"])
    lines = ["# Results without a clear answer", "", "Check | state | places | reason", ""]
    lines += [f"{check_id} | {state} | {some(places)} | {why}" for (check_id, state, why), places in gaps.items()]
    lines += ["", "# Seen, without a judgement", "", "Place | kind | what | evidence", ""]
    lines += [
        f"{seen['endpoint']} | {seen['kind']} | {line(seen['value'])} | {', '.join(seen['evidence'][:2])}"
        for seen in evidence.of("observation")
    ]
    return "\n".join(lines) + "\n"


def proofs(evidence: Evidence) -> str:
    return "".join(json.dumps(proof, ensure_ascii=False) + "\n" for proof in evidence.proofs.values())


def leads(found: dict[str, dict], evidence: Evidence) -> str:
    parts = [f"# {len(found)} leads from the logs"]
    for name, lead in found.items():
        text = "\n".join(evidence.events[event]["message"] for event in lead["events"][:8])
        shown = evidence.run.redactor.mask(text)  # again, because a secret can stand on the line after its name
        place, check = lead["endpoint"] or "none", lead["check_id"] or "none"
        parts.append(
            f"## {name}\n\n{line(lead['title'])}\nPlace: {place}. Check: {check}. Lines: {some(lead['events'], 20)}\n"
            f"Why it could matter: {line(lead['why'], 1_500)}\n\n{quoted(shown)}"
        )
    return "\n\n".join(parts) + "\n"


# --- for the validation


def claim(issue: dict, evidence: Evidence, rechecks: list[dict]) -> str:
    """One claim with everything that can help to disprove it. Nobody's severity and nobody's reasons are in it."""
    check = evidence.catalogue.checks[issue["check_id"]]
    parts = [
        f"## {issue['issue_id']}",
        f"Claim: {line(issue['title'])}\nPlace: {issue['endpoint']}, seen from: {evidence.about['viewpoint']}\n"
        f"Observed: {line(issue['observed'], 1_000)}\nExpected: {line(issue['expected'], 500)}\n"
        + (f"CVE: {', '.join(issue['cves'])}\n" if issue.get("cves") else "")
        + f"Check {check.id}: {check.question} An issue is: {check.fails}.",
    ]
    parts += [proof(name, evidence) for name in issue["evidence"][:6]]
    if len(issue["evidence"]) > 6:
        parts.append(f"More evidence: {', '.join(issue['evidence'][6:20])}")
    if issue.get("not_seen_by"):
        parts.append(f"These tools completed the same check and did not report it: {', '.join(issue['not_seen_by'])}.")
    for again in rechecks:
        head = f"The check was repeated on {again['time']}, {again['recheck_id']}: {again['outcome']}."
        parts.append(f"{head} {line(again['detail'], 600)}\n{quoted(again['poc']['output'], 1_200)}")
    parts.append(near(issue, evidence))
    return "\n\n".join(filter(None, parts))


def proof(name: str, evidence: Evidence) -> str:
    if name in evidence.events:
        event = evidence.events[name]
        file, _, number = str(event.get("raw", "")).rpartition(":")
        head, text, row = (
            f"{name}, line of the log of {event.get('tool', 'kudo')}, {event['time']}",
            event["message"],
            number,
        )
    else:
        record = evidence.proofs[name]
        file, row, text = record["file"], record["line"], record["output"]
        head = f"{name}, {record['source']}, {record['time']}\nCommand: {line(record['command'], 500)}"
    command = evidence.command_of(file) if file else None
    if file and not command and not evidence.was_complete(file, int(row or 0), text):
        head += "\nkudo was stopped while this was written, so it may be cut off."
    elif command and command.outcome != "finished":
        whole = evidence.was_complete(file, int(row or 0), text)
        head += f"\nThis command was stopped ({command.outcome}). " + (
            "This part was complete before that." if whole else "This part may be cut off."
        )
    return f"Evidence {head}\n{quoted(text)}"


def near(issue: dict, evidence: Evidence) -> str:
    """Other results for the same place, because they can contradict the claim."""
    address, hosts = issue["endpoint"].rpartition("@")[2], hosts_of(issue["endpoint"])
    lines = [
        f"{check['check_id']} at {check['endpoint']}: {check['state']}. {line(check['detail'], 200)}"
        for check in evidence.checks.values()
        if check["check_id"] == issue["check_id"] and hosts & hosts_of(check["endpoint"])
    ][:6]
    lines += [
        f"also reported there: {other['issue_id']}, {line(other['title'], 120)}"
        for other in evidence.issues.values()
        if other["endpoint"].rpartition("@")[2] == address and other["issue_id"] != issue["issue_id"]
    ][:8]
    lines += [
        f"seen there: {seen['kind']}, {line(seen['value'], 160)}"
        for seen in evidence.of("observation")
        if seen["endpoint"].rpartition("@")[2] == address
    ][:8]
    return "Other results for this place:\n" + "\n".join(f"| {text}" for text in lines) if lines else ""


# --- for the texts


def finding(
    group: dict, issues: dict[str, dict], decisions: dict[str, dict], paths: list[dict], evidence: Evidence
) -> str:
    """One finding with its confirmed issues, the reviewer's opinion and the attack paths that use it."""
    good = [name for name in group["issues"] if decisions[name]["decision"] == "confirmed"]
    parts = [
        f"## {group['group']}",
        f"Working title: {line(group['title'])}"
        + (f"\nCause: {line(group['cause'], 1_000)}" if group["cause"] else ""),
    ]
    for name in good:
        issue, decision = issues[name], decisions[name]
        shown = "\n".join(poc["output"] for poc in evidence.pocs_of(issue))
        parts.append(
            f"{name}, check {issue['check_id']} at {issue['endpoint']}: {line(issue['title'])}\n"
            f"Observed: {line(issue['observed'], 800)}\nExpected: {line(issue['expected'], 400)}\n"
            + (f"CVE: {', '.join(issue['cves'])}\n" if issue.get("cves") else "")
            + f"Reviewer: {line(decision['reason'], 800)}\n"
            + f"Vector of the reviewer: {decision['vector']}. {line(decision['vector_reason'], 500)}\n"
            + quoted(shown, 700 if len(good) > 3 else 1_500)
        )
    open_ones = [name for name in group["issues"] if decisions[name]["decision"] != "confirmed"]
    if open_ones:
        parts.append(f"Not confirmed, so leave them out: {', '.join(issues[name]['endpoint'] for name in open_ones)}")
    for path in paths:
        if any(step["issue"] in good for step in path["steps"]):
            steps = "\n".join(
                f"- {step['state']}: {line(step['text'], 400)}"
                + (f" Needs: {line(step['needs'], 300)}" if step.get("needs") else "")
                for step in path["steps"]
            )
            head = f"Attack path that uses it: {line(path['title'])}."
            parts.append(f"{head} Start: {line(path['start'])}. Goal: {line(path['goal'])}\n{steps}")
    return "\n\n".join(parts)
