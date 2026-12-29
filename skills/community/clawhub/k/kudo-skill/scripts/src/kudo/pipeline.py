"""The order of the tools, and what happens when one of them fails or the engineer stops the run."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from kudo.attempts import changed_files, next_run, order_of
from kudo.controls import load
from kudo.facts import Facts
from kudo.folders import write_private
from kudo.intake import InputError, Intake
from kudo.names import is_website
from kudo.results import Endpoint, Results
from kudo.run import Run, Settings, clock, manifest_of, outcome_of
from kudo.runner import Stop
from kudo.saved import FILE_A, compare, comparison, counts, keep_earlier, next_judgement, only_one, open_run, save_run
from kudo.saved import records_of as saved_records
from kudo.services import ApprovedPorts
from kudo.services import judge as judge_services
from kudo.targets import Sites
from kudo.tools import baddns, bbot, dnsrecon, naabu, nerva, nmap, nuclei, sshaudit, testssl, versions

FINISHED, WRONG_INPUT, STEP_FAILED, STOPPED = 0, 1, 3, 4  # exit codes
REST = 60  # seconds before a failed step is repeated


class Tool(Protocol):
    NAME: str

    def collect(self, run: Run) -> None:
        """Runs the tool and saves its output."""

    def judge(self, run: Run, facts: Facts) -> None:
        """Reads the saved output and reports it."""


TOOLS: tuple[Tool, ...] = (nmap, nerva, bbot, testssl, nuclei, sshaudit, baddns, dnsrecon, naabu, versions)


def scan(intake: Intake, settings: Settings, stop: Stop, say: Callable[[str], None]) -> int:
    started = clock(datetime.now(UTC))
    run_id = next_run(intake.engagement, started[:10].replace("-", ""))
    run = Run(intake.engagement, run_id, intake.scope, intake.approval, settings, stop, say)
    with only_one(run.results):
        save_run(run, started)
        return go_on(run, started)


def resume(name: str, folder: str, stop: Stop, say: Callable[[str], None]) -> int:
    run, started = open_run(name, folder, stop, say, datetime.now(UTC).date())
    with only_one(run.results):
        run.log.add("note", "The run goes on.", level="info")
        return go_on(run, started)


def go_on(run: Run, started: str) -> int:
    """Everything that has no complete result yet, and then File A."""
    if not run.pin_names() and any(row.is_name for row in run.scope.rows):
        run.stop.request("the names cannot be pinned to their approved addresses")
    collect(run)
    broken = [tool.NAME for tool in TOOLS if is_broken(run, tool.NAME)]
    if broken and not run.stop.is_set():
        run.say(f"These steps failed and are repeated once: {', '.join(broken)}")
        run.pause(REST, "some steps failed and are repeated once")
        run.repeating = True
        collect(run, broken)
    results = judge(run)
    open_steps = any(record["outcome"] in ("incomplete", "stopped") for record in latest(results.tools))
    outcome = "stopped" if run.stop.is_set() else "incomplete" if open_steps else "finished"
    wrong = write(run, results, started, clock(datetime.now(UTC)), outcome, run.stop.reason)
    show(results, run)
    return STOPPED if run.stop.is_set() else STEP_FAILED if open_steps or wrong else FINISHED


def collect(run: Run, only: list[str] | None = None) -> None:
    """only: in the second round, the steps that failed. Steps that build on them follow if something is new."""
    for number, tool in enumerate(TOOLS, start=1):
        if run.stop.is_set():
            return
        run.input = inputs_of(run, tool)
        follows = only is not None and tool.NAME not in only
        if run.is_done(tool.NAME) or (follows and (not getattr(tool, "NEEDS", ()) or run.knows(tool.NAME))):
            continue
        run.say(f"[{number}/{len(TOOLS)}] {tool.NAME}")
        run.forget(tool.NAME)
        try:
            tool.collect(run)
        except Exception as error:  # a fault in one step must not cost the results of the others
            run.log.add("note", f"kudo failed in this step: {error!r}", level="error", tool=tool.NAME)
            run.skip(tool.NAME, f"kudo failed in this step: {error!r}", "incomplete")


def inputs_of(run: Run, tool: Tool) -> str:
    """What a step learns from the ones before it. If that is something else than last time, the step is done again."""
    needs, facts = getattr(tool, "NEEDS", ()), []
    if "nmap" in needs:
        folders = [folder for folder in run.attempts("nmap") if run.is_trusted(folder)]
        for host in nmap.read(folders, run.scope.addresses()).values():
            facts += [(host.status["tcp"], replace(port, report="", scripts={})) for port in host.open("tcp")]
    if "nerva" in needs:
        facts += [(key, label.name, label.tls) for key, label in sorted(nerva.labels(run).items())]
    return hashlib.sha256(repr(facts).encode()).hexdigest()[:16] if needs else ""


def is_broken(run: Run, tool: str) -> bool:
    """Whether the last attempt of a step failed for a reason that a second try can change."""
    last = next(reversed(run.attempts(tool)), None)
    return last is not None and outcome_of(last) == "incomplete" and bool(manifest_of(last).get("try_again"))


def latest(tools: list[dict[str, object]]) -> list[dict[str, object]]:
    """The last record of each step. An earlier attempt that failed does not make a repaired step a failure."""
    return list({record["tool"]: record for record in tools}.values())


def judge_again(name: str, folder: str, say: Callable[[str], None]) -> int:
    """The saved files, with the rules of today. Nothing is scanned."""
    run, started = open_run(name, folder, Stop(), say, None)
    with only_one(run.results):
        before = saved_records(run.results)
        old = before[0]
        if old["outcome"] == "stopped":
            run.stop.request(str(old.get("reason", "")))
        results = judge(run)
        wrong = write(run, results, started, str(old["ended"]), str(old["outcome"]), str(old.get("reason", "")))
        rows = compare(before, saved_records(run.results))
        gone, new, same = (
            sum(row["now"] in kinds for row in rows)
            for kinds in (("fixed", "not assessed this time"), ("new",), ("still there",))
        )
        changes = [f"{gone} issues are gone" if gone else "", f"{new} issues are new" if new else ""]
        text = "; ".join(filter(None, changes)) or f"the same {same} issues as before"
        say(f"{results.run['assessment_id']}: {text}.")
        say(f"File A  {run.results / FILE_A[1]}")
    return STEP_FAILED if wrong else FINISHED


def compare_runs(old: str, new: str, folder: str, say: Callable[[str], None]) -> int:
    """After a retest: what became of the issues of an earlier run."""
    earlier, later = (open_run(name, folder, Stop(), say, None)[0] for name in (old, new))
    if earlier.engagement != later.engagement or order_of(earlier.run_id) >= order_of(later.run_id):
        raise InputError("Give two different runs of one engagement, the earlier one first.")
    records = [saved_records(run.results) for run in (earlier, later)]
    if records[0][0]["viewpoint"] != records[1][0]["viewpoint"]:
        raise InputError("The runs have different viewpoints. What is closed from outside can still be open inside.")
    scans = later.attempts(nmap.NAME)
    trusted = [one for one in scans if later.is_trusted(one)]
    if scans and not trusted:
        raise InputError(
            f"The original output of the port scan in {new} is missing or was changed, so nobody can say what is closed"
            " now. Compare the runs on the machine that has scanned."
        )
    hosts = nmap.read(trusted, later.scope.addresses())

    def state_of(address: str, transport: str, number: int) -> str:
        """Without a port scan, only the checks count."""
        host = hosts.get(address)
        return "open" if host is None or host.status[transport] == "missing" else host.state(transport, number)

    rows = compare(*records, state_of)
    path = later.results / f"compared-with-{earlier.run_id}.md"
    write_private(path, comparison(earlier.run_id, later.run_id, rows))
    write_private(path.with_suffix(".json"), json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
    say(f"{len(rows)} issues: {counts(rows)}.")
    say(f"Details  {path}")
    return FINISHED


def write(run: Run, results: Results, started: str, ended: str, outcome: str, reason: str) -> bool:
    """File A. An earlier one is kept. Returns whether something is wrong with the format."""
    results.run = {
        "assessment_id": next_judgement(run.results),
        "judged": clock(datetime.now(UTC)),
        "run_id": run.run_id,
        "engagement": run.engagement.name,
        "scope_revision": run.approval.scope_revision,
        "approved_by": run.approval.confirmed_by,
        "approved_until": run.approval.valid_until,
        "viewpoint": run.scope.viewpoint,
        "started": started,
        "ended": ended,
        "outcome": outcome,
        "reason": reason,
    }
    problems = results.save(run.results, before=lambda: keep_earlier(run.results))
    for problem in problems:
        run.log.add("note", problem, level="error")
    return bool(problems)


def judge(run: Run) -> Results:
    """From the saved files only, so that a result can be judged again without a new scan."""
    results = Results(run.scope, run.engagement.name, load(), run.redactor, run.engagement.folder)
    facts = Facts(results)
    trusted = {tool.NAME: records_of(run, tool.NAME, results) for tool in TOOLS}
    facts.hosts = nmap.read(trusted.get("nmap", []), run.scope.addresses())
    for tool in TOOLS:
        run.trusted = trusted[tool.NAME]
        try:
            tool.judge(run, facts)
        except Exception as error:  # as above: say so, and keep the rest
            run.log.add("note", f"kudo could not judge this step: {error!r}", level="error", tool=tool.NAME)
            results.tool(tool.NAME, "", "incomplete", f"kudo could not judge this step: {error!r}")
    approved = ApprovedPorts.read(run.settings.approved_ports) if run.settings.approved_ports is not None else None
    judge_services(results, facts.hosts, approved, facts.tls, facts.labels)
    expect(run, facts)
    for address, host in facts.hosts.items():
        if host.status["tcp"] != "missing":
            question = host.open_question()
            results.services(address, facts.endpoints.get(address, {}), question, [f"nmap/{host.folder.name}"], [])
    return results


def expect(run: Run, facts: Facts) -> None:
    """Every place where Nmap or Nerva saw such a service gets its checks, also if no tool has tested it. Without this,
    a step that did not run would look like a check that does not apply."""
    for endpoint in sshaudit.endpoints(facts.hosts):
        facts.found("ssh", endpoint)
    for endpoint, _ in testssl.endpoints(run.scope, facts.hosts, facts.labels):
        if facts.tls.get((endpoint.address, endpoint.port)) != "none":
            facts.found("tls", endpoint)
    sites = Sites(run.scope)
    for host in facts.hosts.values():
        for port in host.open("tcp"):
            if port.named and is_website(port.name):
                for name in sites.of(host.address):
                    for kind in ("web", "service"):
                        facts.found(kind, Endpoint(host.address, port.number, name=name))
        tested = {one.port for one in facts.endpoints.get(host.address, {}).get("service", [])}
        for port in host.open("tcp"):
            if port.number not in tested:
                facts.found("service", Endpoint(host.address, port.number))


def records_of(run: Run, tool: str, results: Results) -> list[Path]:
    """Writes one record for each attempt. Returns the attempts whose files are as they were saved."""
    folders, trusted = run.attempts(tool), []
    for folder in folders:
        changed = changed_files(folder)
        if changed == ["manifest.json"]:
            results.tool(tool, folder.name, "incomplete", "This attempt was cut off.")
            trusted.append(folder)
            continue
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        reason = manifest["reason"] if not changed else f"Files are missing or changed: {', '.join(changed[:5])}"
        results.tool(
            tool,
            folder.name,
            "incomplete" if changed else manifest["outcome"],
            reason,
            manifest["tool_version"],
            manifest["started"],
            manifest["seconds"],
        )
        if not changed:
            trusted.append(folder)
    step = run.steps().get(tool)
    if step and (not folders or step["outcome"] == "incomplete"):
        results.tool(tool, "", step["outcome"], step["reason"])
    elif not folders and not step:
        results.tool(
            tool,
            "",
            "stopped" if run.stop.is_set() else "incomplete",
            "The run was stopped before this step." if run.stop.is_set() else "This step has no result.",
        )
    return trusted


def show(results: Results, run: Run) -> None:
    """The end of a run on the terminal."""
    say = run.say
    records = list(results.records())
    checks = [record for record in records if record["record"] == "check" and record["state"] != "not applicable"]
    issues = [record for record in records if record["record"] == "issue"]
    done = sum(record["state"].startswith("assessed") for record in checks)
    levels = {
        level: sum(issue["suggested_severity"] == level for issue in issues)
        for level in ("Critical", "High", "Medium", "Low", "Info")
    }
    counted = ", ".join(f"{number} {level}" for level, number in levels.items() if number)
    say(
        f"{done:,} of {len(checks):,} checks are complete. {len(issues):,} issues were reported"
        + (f", suggested severity: {counted}." if counted else ".")
    )
    for record in latest(results.tools):
        if record["outcome"] in ("incomplete", "stopped"):
            say(f"  {record['tool']}: {record['outcome']}. {record['reason']}"[:300])
    moved = [record for record in records if record["record"] == "observation" and record["kind"] == "address changed"]
    for record in moved[:10]:
        say(f"  {record['endpoint']} has other addresses than at the start. {record['value']}")
    if done < len(checks):
        say(f"{len(checks) - done:,} checks have no clear answer. File A lists them under \"Not assessed\".")
    say(f"File A  {run.results / 'file-a-results.md'}")
    say(f"File B  {run.results / 'file-b-logs.jsonl'}")
