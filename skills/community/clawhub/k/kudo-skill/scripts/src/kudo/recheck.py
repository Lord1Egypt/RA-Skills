"""Checks one issue again: the documented command of the same tool, but only for the place of the issue.

File A stays as it is. The answer is added to rechecks.jsonl, with its own evidence.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime

from kudo.controls import Catalogue, load
from kudo.facts import Facts
from kudo.intake import InputError, operator
from kudo.pipeline import FINISHED, STEP_FAILED, STOPPED
from kudo.results import Endpoint, Results
from kudo.run import Run, clock, lines_of, rows
from kudo.runner import Stop
from kudo.saved import only_one, open_run, records_of
from kudo.services import ApprovedPorts
from kudo.services import judge as judge_services
from kudo.targets import Sites
from kudo.tools import baddns, bbot, dnsrecon, nerva, nmap, nuclei, sshaudit, testssl, versions

FILE = "rechecks.jsonl"
AGAIN, NOT_SEEN, UNCLEAR = "seen again", "not seen", "no clear answer"
NO_RESULT = "The check has no result."
WHOLE = {tool.NAME: tool for tool in (testssl, sshaudit, baddns, dnsrecon, bbot)}  # they can test one place as they are


def recheck(name: str, issue_ids: list[str], folder: str, stop: Stop, say: Callable[[str], None]) -> int:
    run, _ = open_run(name, folder, stop, say, datetime.now(UTC).date())
    with only_one(run.results):
        records = records_of(run.results)
        issues = {record["issue_id"]: record for record in records if record["record"] == "issue"}
        proofs = {record["evidence_id"]: record for record in records if record["record"] == "evidence"}
        if unknown := [issue_id for issue_id in issue_ids if issue_id not in issues]:
            raise InputError(f"The run {run.run_id} has no issue {', '.join(unknown)}.")
        if not run.pin_names() and any(row.is_name for row in run.scope.rows):
            raise InputError("The names cannot be pinned to their approved addresses.")
        unclear = False
        for issue_id in dict.fromkeys(issue_ids):
            if stop.is_set():
                break
            issue = issues[issue_id]
            say(f"{issue_id}  {issue['endpoint']}  {issue['title']}")
            answer = check_again(run, issue, proofs[issue["evidence"][0]])
            save(run, answer)
            say(f"  {answer['outcome']}: {answer['detail']}")
            say(f"  {answer['poc']['command'] or 'No command was started.'}")
            unclear = unclear or answer["outcome"] == UNCLEAR
        say(f"Answers  {run.results / FILE}")
    return STOPPED if stop.is_set() else STEP_FAILED if unclear else FINISHED


def check_again(run: Run, issue: dict, proof: dict) -> dict:
    """The answer for one issue of File A. proof: its first evidence, which names the tool."""
    tool, place = proof["source"].partition("/")[0], Endpoint.parse(issue["endpoint"])
    checker = Checker(run, issue, place)
    if not checker.results.targets(place):
        raise InputError(f"{issue['endpoint']} is not a target of this run.")
    run.only = place
    try:
        checker.ask(tool, proof)
    finally:
        run.only = None
    return checker.answer(tool)


class Checker:
    def __init__(self, run: Run, issue: dict, place: Endpoint):
        self.run, self.issue, self.place = run, issue, place
        self.results = Results(run.scope, run.engagement.name, unlimited(load()), run.redactor, run.engagement.folder)
        self.facts = Facts(self.results)
        self.outcome, self.detail, self.folder = UNCLEAR, "The tool did not run.", None

    def ask(self, tool: str, proof: dict) -> None:
        self.facts.hosts = nmap.read(self.trusted("nmap"), self.run.scope.addresses())
        if tool in (nmap.NAME, versions.NAME):
            self.port(tool)
            return
        if tool == nuclei.NAME:
            nuclei.check_again(self.run, self.original(proof))
            step = nuclei
        elif tool == nerva.NAME:
            nerva.collect(self.run)
            step = nerva
        elif tool in WHOLE:
            step = WHOLE[tool]
            step.collect(self.run)
        else:
            self.detail = f"An issue of {tool} cannot be checked again by itself."
            return
        attempts = self.run.attempts(tool, "C")
        if not attempts:
            self.detail = "The tool found nothing to test at this place."
            return
        self.folder = attempts[-1]
        self.run.trusted = [self.folder]
        step.judge(self.run, self.facts)
        if tool == nerva.NAME:
            self.services(self.facts.hosts[self.place.address])
            known = (self.place.address, self.place.port) in self.facts.labels
            self.decide(known, "Nerva named the service." if known else "Nerva got no answer from the port.")
        elif tool == bbot.NAME:
            seen = any(self.is_here(row) for _, _, row in rows(self.folder / "restricted" / "scan" / "output.json"))
            done = seen and bbot.finished(self.folder)
            self.decide(done, "BBOT finished and saw the website." if done else "BBOT did not see the website.")
        elif (
            tool == nuclei.NAME and self.state()[1] == NO_RESULT
        ):  # a check whose result comes from Nmap in a whole scan
            done = nuclei.got_answer(self.folder, self.place)
            self.decide(done, "Nuclei got an answer." if done else "Nuclei got no answer.")
        else:
            self.decide(*self.state())

    def port(self, tool: str) -> None:
        host = nmap.check_again(self.run)
        self.folder = host.folder
        port = host.ports.get((self.place.transport, self.place.port))
        if port is None or port.state != "open":
            closed = port is None and host.status[self.place.transport] == "assessed" or port and port.state == "closed"
            self.decide(bool(closed), "The port is closed now." if closed else "The port gave no answer.")
            return
        if tool == versions.NAME:
            product = versions.product_of(port)
            same = product is not None and self.issue["title"].startswith(f"{product.text} ")
            self.outcome = AGAIN if same else UNCLEAR
            self.detail = f"The service calls itself {product.text}." if product else "The service told no version."
            self.detail += "" if same or not product else " Only a new scan looks this version up."
            nmap.Proofs(self.results, self.folder).port(port)
            return
        if self.issue["check_id"] == "SVC.CLEARTEXT":
            self.encryption()
        # Only this port counts, so for everything else the answer is known
        other = "udp" if self.place.transport == "tcp" else "tcp"
        host.status[other], host.asked["tcp"] = "assessed", nmap.ALL_PORTS
        host.rest += [(kind, "closed", [(1, nmap.ALL_PORTS)]) for kind in ("tcp", "udp")]
        self.services(host)
        complete, detail = self.state()
        self.decide(complete, detail if not complete else f"Port {port.text} is open.")

    def encryption(self) -> None:
        """Whether a service switches to TLS now is a question for testssl.sh."""
        self.run.only = replace(self.place, name=Sites(self.run.scope).of(self.place.address)[0])
        testssl.collect(self.run)
        self.run.only = self.place

    def services(self, host: nmap.Host) -> None:
        """The checks for ports and services. They need what testssl.sh and Nerva had found out."""
        scratch = Facts(Results(self.run.scope, "x", load(), self.run.redactor, self.run.engagement.folder))
        self.run.trusted = self.run.attempts(testssl.NAME, "C")[-1:] or self.trusted(testssl.NAME)
        testssl.judge(self.run, scratch)
        if not self.facts.labels:
            self.run.trusted = self.trusted(nerva.NAME)
            self.facts.labels = nerva.labels(self.run, self.facts)
        text = self.run.settings.approved_ports
        approved = ApprovedPorts.read(text) if text is not None else None
        judge_services(self.results, {host.address: host}, approved, scratch.tls, self.facts.labels)

    def trusted(self, tool: str) -> list:
        return [folder for folder in self.run.attempts(tool) if self.run.is_trusted(folder)]

    def original(self, proof: dict) -> dict:
        """The line that Nuclei wrote, if its file is still the same."""
        path = self.run.engagement.folder / proof["file"]
        content = path.read_bytes() if path.is_file() else b""
        if hashlib.sha256(content).hexdigest() != proof["sha256"]:
            raise InputError(f"The file {proof['file']} is not the one that was judged.")
        return json.loads(content.decode("utf-8", "replace").split("\n")[proof["line"] - 1])

    def is_here(self, row: dict) -> bool:
        names = {self.place.name, self.place.address, f"[{self.place.address}]"} - {""}
        return row.get("type") == "URL" and str(row.get("netloc")) in {f"{name}:{self.place.port}" for name in names}

    def state(self) -> tuple[bool, str]:
        """Whether the same check was completed. Some checks are about a whole address, and their issue names a port."""
        found = {
            record["endpoint"]: record
            for record in self.results.records()
            if record["record"] == "check"
            and record["check_id"] == self.issue["check_id"]
            and record["state"] != "missing"
        }
        record = found.get(self.issue["endpoint"]) or found.get(self.place.address)
        return (record["state"].startswith("assessed"), record["detail"]) if record else (False, NO_RESULT)

    def decide(self, complete: bool, detail: str) -> None:
        issues = {record["issue_id"] for record in self.results.records() if record["record"] == "issue"}
        self.outcome = AGAIN if self.issue["issue_id"] in issues else NOT_SEEN if complete else UNCLEAR
        self.detail = detail

    def answer(self, tool: str) -> dict:
        records = list(self.results.records())
        same = next((r for r in records if r["record"] == "issue" and r["issue_id"] == self.issue["issue_id"]), None)
        proofs = [r for r in records if r["record"] == "evidence"]
        mine = [r for r in proofs if self.folder and f"/{self.folder.name}/" in r["file"]]
        poc = {name: mine[0][name] for name in ("command", "time", "output")} if mine else {}
        about = {
            "issue_id": self.issue["issue_id"],
            "check_id": self.issue["check_id"],
            "endpoint": self.issue["endpoint"],
            "time": clock(datetime.now(UTC)),
            "by": operator(),
            "source": f"{tool}/{self.folder.name}" if self.folder else tool,
            "outcome": self.outcome,
            "detail": self.detail,
            "poc": same["poc"] if same else {"command": "", "time": "", "output": "", **poc},
            "evidence": mine[:5],
        }
        about["poc"]["viewpoint"] = self.run.scope.viewpoint
        return self.results.clean(about)


def unlimited(catalogue: Catalogue) -> Catalogue:
    """A single check that got its answer is complete, also where a whole category never can be."""
    return replace(catalogue, checks={name: replace(check, at_most="") for name, check in catalogue.checks.items()})


def save(run: Run, answer: dict) -> None:
    path = run.results / FILE
    record = {"record": "recheck", "recheck_id": f"K-{len(lines_of(path)) + 1:04}", **answer}
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")
    path.chmod(0o600)
