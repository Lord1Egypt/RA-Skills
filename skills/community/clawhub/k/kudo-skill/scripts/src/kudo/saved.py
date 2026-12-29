"""A run on the disk: so that it can go on, be judged again, and be compared with another one."""

from __future__ import annotations

import fcntl
import json
import os
import re
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path

from kudo.approval import Approval, ApprovalError, check_network
from kudo.folders import Engagement, make_private, refuse_links, write_private
from kudo.intake import InputError
from kudo.results import Endpoint, tools_of
from kudo.run import Run, Settings, lines_of
from kudo.runner import Stop
from kudo.summary import table
from kudo.targets import EntryError, Row, Scope, check_entry

FILE_A = ("file-a-results.jsonl", "file-a-results.md")
INCOMPLETE = (
    "This copy of the job is not complete. Use the file that kudo pack makes, or work on the machine that has scanned."
)


def save_run(run: Run, started: str) -> None:
    """Everything that is needed to go on: the scope with the approved addresses, and what the engineer chose."""
    data = {"started": started, "scope_revision": run.approval.scope_revision, "scope": run.scope.to_dict()}
    write_private(run.results / "run.json", json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    # The files of the client, such as a complete zone. The AI may read the results, but nothing in a restricted folder
    text = json.dumps(asdict(run.settings), indent=1, ensure_ascii=False)
    write_private(run.results / "restricted" / "settings.json", text + "\n")


def open_run(name: str, folder: str, stop: Stop, say: Callable[[str], None], today: date | None) -> tuple[Run, str]:
    """A saved run and its start. today: the day on which it wants to scan, or None if it only reads."""
    engagement_name, _, run_id = name.partition("/")
    if not re.fullmatch(r"R-\d{8}-\d{2,}", run_id):
        raise InputError("Name the run with its engagement, such as LAB-01/R-20261228-01.")
    engagement = Engagement(Path(folder), engagement_name)
    path = engagement.inside("results", run_id) / "run.json"
    if not path.is_file():
        raise InputError(f"There is no run {name} in the folder {folder}.")
    refuse_links(engagement.folder)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        chosen = json.loads((path.parent / "restricted" / "settings.json").read_text(encoding="utf-8"))
        scope, settings, started = Scope.from_dict(data["scope"]), Settings(**chosen), str(data["started"])
        approval = Approval.from_json(
            (engagement.scope(data["scope_revision"]) / "approval.json").read_text(encoding="utf-8")
        )
    except FileNotFoundError as error:
        raise InputError(f"{error.filename} is missing. {INCOMPLETE}") from None
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise InputError(f"The files of the run {name} are damaged: {error!r}") from None
    if today:
        check(approval, scope, engagement, today)
        check_network(settings.network)
    return Run(engagement, run_id, scope, approval, settings, stop, say, reading=today is None), started


def check(approval: Approval, scope: Scope, engagement: Engagement, today: date) -> None:
    """The saved scope must be exactly what was approved, and nothing may be lost from the exclusions."""
    before = [(row.outcome, row.addresses) for row in scope.rows]
    approval.check(scope, engagement.name, today)
    excluded = [address for addresses in approval.excluded_names.values() for address in addresses]
    excluded += [row.value for row in scope.rows if row.rule == "exclude" and row.value and not row.is_name]
    lost = [value for value in excluded if not scope.is_excluded(value)]
    lost += [row.value for row in scope.rows if row.outcome in SHOWN and not is_honest(row, scope)]
    if lost or scope.blockers or before != [(row.outcome, row.addresses) for row in scope.rows]:
        raise ApprovalError("The saved scope of this run is not the one that was approved.")


SHOWN = ("assigned", "exclusion", "excluded")  # what the list says about a target or about something that is left out


def is_honest(row: Row, scope: Scope) -> bool:
    """Whether a saved row is about what it shows. The user sees the text of an entry, and the tools use its addresses
    and the exclusions. A job that somebody else has prepared could have one text and other addresses, or show something
    as left out that is not."""
    try:
        entry = check_entry(row.text, row.rule)
    except EntryError:
        return False
    if entry.kind == "name":
        right, places = row.is_name, row.addresses
    else:
        right, places = row.kind == entry.kind, [entry.value]
        right = right and row.addresses == ([entry.value] if entry.kind == "address" else [])
    right = right and entry.value == row.value and row.rule == ("exclude" if row.outcome == "exclusion" else "include")
    if row.outcome == "exclusion":
        return right and all(map(scope.is_excluded, places))
    if row.outcome == "excluded":
        by_name = row.is_name and any(one.value == row.value for one in scope.rows if one.rule == "exclude")
        return right and (by_name or any(map(scope.is_excluded, places)))
    return right


@contextmanager
def only_one(results: Path) -> Iterator[None]:
    """Two processes that work on one run would mix their files."""
    make_private(results)
    handle = os.open(results / ".lock", os.O_WRONLY | os.O_CREAT, 0o600)
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(handle)
        raise InputError(f"The run {results.name} is still in progress.") from None
    try:
        yield
    finally:
        os.close(handle)


def records_of(results: Path) -> list[dict]:
    path = results / FILE_A[0]
    if not path.is_file():
        raise InputError(f"The run {results.name} has no File A yet.")
    return [json.loads(line) for line in lines_of(path)]


def next_judgement(results: Path) -> str:
    """The ID for the next File A."""
    return f"J{int(present(results)[1:]) + 1}" if (results / FILE_A[0]).is_file() else "J1"


def present(results: Path) -> str:
    return str(records_of(results)[0].get("assessment_id") or "J1")


def keep_earlier(results: Path) -> None:
    """Moves the present File A away, so that nothing is ever overwritten."""
    if not (results / FILE_A[0]).is_file():
        return
    folder = results / "earlier" / present(results)
    make_private(folder)
    for name in FILE_A:
        if (results / name).is_file():
            (results / name).replace(folder / name)


# --- two sets of results


def compare(
    old: list[dict], new: list[dict], state_of: Callable[[str, str, int], str] = lambda *_: "open"
) -> list[dict[str, str]]:
    """What became of every issue. Only a check that was completed again can say that an issue is fixed.
    state_of: what the later port scan said about a port."""
    issues = [{r["issue_id"]: r for r in records if r["record"] == "issue"} for records in (old, new)]
    states = {(r["endpoint"], r["check_id"]): r for r in new if r["record"] == "check"}
    finished = {
        r["tool"] for r in {r["tool"]: r for r in new if r["record"] == "tool"}.values() if r["outcome"] == "completed"
    }
    checked = {name: r for r in old if r["record"] == "check" for name in r["issues"]}
    found = []
    for issue_id in dict.fromkeys([*issues[0], *issues[1]]):
        issue = issues[1].get(issue_id) or issues[0][issue_id]
        if issue_id in issues[1]:
            now, why = ("still there" if issue_id in issues[0] else "new"), ""
        else:
            pair, place = (
                (checked.get(issue_id, issue)["endpoint"], issue["check_id"]),
                Endpoint.parse(issue["endpoint"]),
            )
            check, tools = states.get(pair, {}), dict.fromkeys(tools_of(issue["sources"]))
            again = [tool for tool in tools if tool in finished]
            silent = place.port and state_of(place.address, place.transport, place.port) not in ("open", "closed")
            done = check.get("done") or check.get("state", "").startswith("assessed")
            now = "fixed" if done and again and not silent else "not assessed this time"
            why = check.get("state") or "The port or name has no such check any more. Compare the open ports"
            why = why if again else f"{', '.join(tools)} did not complete, and it found the issue"
            why = "The port gave no answer. A firewall may block only this scanner" if silent else why
        found.append(
            {
                "issue_id": issue_id,
                "now": now,
                "check_id": issue["check_id"],
                "endpoint": issue["endpoint"],
                "title": issue["title"],
                "severity": issue["suggested_severity"],
                "why": why,
            }
        )
    return found


def counts(rows: list[dict[str, str]]) -> str:
    kinds = ("fixed", "still there", "not assessed this time", "new")
    return ", ".join(f"{sum(row['now'] == kind for row in rows)} {kind}" for kind in kinds)


def comparison(old: str, new: str, rows: list[dict[str, str]]) -> str:
    """For reading."""
    order = ["still there", "new", "not assessed this time", "fixed"]
    names = ("now", "issue_id", "severity", "check_id", "endpoint", "title", "why")
    cells = [
        [row[name] for name in names] for row in sorted(rows, key=lambda r: (order.index(r["now"]), r["issue_id"]))
    ]
    parts = [
        f"# {new} compared with {old}",
        f"{len(rows)} issues: {counts(rows)}.",
        "An issue counts as fixed only if the same check was completed again, by a tool that had found it.",
        table(["Now", "Issue", "Severity", "Check", "Where", "What", "Note"], cells),
    ]
    return "\n\n".join(parts) + "\n"
