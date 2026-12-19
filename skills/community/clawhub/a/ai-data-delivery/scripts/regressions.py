"""Portable regression evidence from adopted amendments and explicit business refusals."""
import argparse
from copy import deepcopy
from pathlib import Path

import flow as f
from flow import ledger_hash, require
import tickets
import timeline

FORMAT = "monthly-regressions/v1"


def _probe(ref, record):
    """Each precedent is tested alone. A batch may contain older contradictory rulings."""
    require(ledger_hash(record) == ref, "changed precedent, retrieve original")
    tickets._check_record(record)
    scope = record["scope"]
    probes = [
        (scope, "prior_refusal"),
        (dict(scope, evidence=scope["evidence"] + "/changed"), "reassess"),
        (dict(scope, entity=scope["entity"] + "/other"), "no_match"),
    ]
    for test, expected in probes:
        actual = tickets.recall({ref: record}, test, record["plan"])
        require(actual["status"] == expected and actual["requires_review"] is True,
                f"refusal@{ref}: expected {expected} with fresh review")
        if expected == "no_match":
            require(not actual["matches"], f"refusal@{ref}: foreign evidence exposed")
        else:
            row, = actual["matches"]
            require(row["record"] == ref and row["basis"] == record["decision"]["basis"]
                    and row["differences"] == ([] if expected == "prior_refusal" else ["evidence"]),
                    f"refusal@{ref}: inconsistent review evidence")
    return len(probes)


def capture(history, scope, proposal, decision, until):
    """Exercise the materialized record before publishing even a standalone refusal."""
    plan, revision, _ = tickets._proposal(scope, proposal)
    record = dict(format="refusal/v1", scope=scope, until=until, ticket=revision,
                  plan=plan, decision=decision)
    ref = ledger_hash(record)
    probes = _probe(ref, record)
    answer = tickets.remember(history, scope, proposal, decision, until)
    require(answer["record"] == ref, "refusal differs from checked decision")
    return dict(answer, case="refusal@" + ref, probes=probes)


def load_refusals(history, project):
    result = {}
    for ref, record in tickets.records(history):
        require(record["scope"]["project"] == project, "refusal belongs to another project")
        _probe(ref, record)
        result[ref] = record
    return result


def _rules(rows, published):
    for row in rows:
        require(row["month"] <= published, "control not yet issued")
        for month, tests in row["expect"].items():
            require(month <= row["month"] and isinstance(tests, list) and tests, "invalid check month")
            for path, value in tests:
                require(f.names(path) and path, "external check needs a path")
                yield row["month"], month, tuple(path), value


def active_checks(checks, *, prior, job):
    """Supersede only a complete assertion for exactly the same business period and path.

    This creates a projection for reconciliation only. The immutable control list is
    retained in the receipt and checked against its own publication at replay.
    """
    cases = dict((prior or {}).get("regressions", {}).get("cases", {}))
    latest = checks[-1]["month"]
    if prior and job["revision"] != prior["release"]:
        cases["change@" + latest] = dict(since=job["since"], allow=job["allow"])
    expected = {}
    for issued, month, path, value in _rules(checks, latest):
        key = (month, path)
        if key in expected:
            old_issue, old_value = expected[key]
            if ledger_hash(value) != ledger_hash(old_value):
                case = cases.get("change@" + issued)
                require(issued > old_issue and case and month >= case["since"] and path[0] in case["allow"],
                        f"{month}: independent check failed at {list(path)}, no authorized replacement")
        expected[key] = (issued, value)
    # Keep monthly control totals pinned even when the last example in an old row was superseded.
    return [dict(row, expect={month: [[path, expected[month, tuple(path)][1]] for path, _ in tests]
                              for month, tests in row["expect"].items()}) for row in checks]


def _rollback(report, edits):
    original = deepcopy(report)
    for path, old in edits:
        parent = f.at(original, path[:-1])
        if old:
            parent[path[-1]] = old[0]
        else:
            del parent[path[-1]]
    return original


def _reader(root, state):
    cache = {}
    history = state["journal"]["history"]

    def get(month, observed):
        when = max((m for m, row in history.items() if m <= observed and month in row["deltas"]), default=None)
        require(when, f"{month}: no retained receipt as of {observed}")
        pin = history[when]["deltas"][month]
        key = (month, pin["report"])
        if key not in cache:
            path = (root / (month + ".json") if state["periods"][month]["report"] == pin["report"]
                    else timeline.locate(root, pin["report"]))
            cache[key] = timeline.check_report(path, pin["report"])
        return cache[key], pin
    return get


def _projections(state, report, pin):
    # Local import keeps the job module importable both as a CLI and as a library.
    import close
    hashes = {name: ledger_hash(data) for name, data in close.feeds(state["views"], report).items()}
    require(pin is None or hashes == pin["feeds"], "historical projection differs from published evidence")
    return hashes


def _case(state, get, issued, since, allow, undo):
    history = state["journal"]["history"]
    publication = history[issued]
    before_date = max(t for t in history if t < issued)
    revision = publication["deltas"][issued]["version"]
    control, = [r for r in state["controls"] if r["month"] == issued]
    case = dict(adopted=issued, since=since, release=publication["release"], model=revision,
                control=ledger_hash(control), allow=allow, undo=undo, observed={}, independent=[])
    require(since <= issued and since in state["periods"] and f.names(allow) and allow,
            f"{issued}: invalid regression scope")
    # The earlier projection exists on disk for historical periods. For the new
    # month the old model was run but never published. Only its reverse delta is kept.
    for m in sorted(k for k in state["periods"] if k <= issued):
        updated, pin = get(m, issued)
        if m == issued:
            before, oldpin = _rollback(updated, undo), None
        else:
            before, oldpin = get(m, before_date)
        if m >= since:
            require(pin["version"] == revision, f"{m}: wrong amendment version")
        else:
            require(pin == oldpin, f"{m}: outside amendment period")
        tests = control["expect"].get(m, [])
        if m < since and not tests:
            continue
        edits = list(f.delta(before, updated))
        outputs = sorted({x["path"][0] for x in edits})
        require(set(outputs) <= set(allow), f"{m}: protected output changed")
        old = _projections(state, before, oldpin)
        new = _projections(state, updated, pin)
        changed = sorted(k for k in old if old[k] != new[k])
        case["observed"][m] = dict(paths=len(edits), digest=ledger_hash(edits), outputs=outputs,
                                   changed=changed, stable=sorted(set(new) - set(changed)),
                                   before=ledger_hash(before), after=pin["report"])
        for path, value in tests:
            require(ledger_hash(f.at(updated, path)) == ledger_hash(value),
                    f"change@{issued}: {m} independent check failed at {path}")
            try:
                was = f.at(before, path)
            except ValueError:
                previous = []
            else:
                previous = [was]
            case["independent"].append(dict(period=m, path=path, expected=value, previous=previous,
                                            changed=ledger_hash(previous) != ledger_hash([value])))
    require({v["changed"] for v in case["independent"]} == {True, False},
            f"change@{issued}: independent changed and stable checks required")
    return case


def _stats(book):
    cases = list(book["cases"].values())
    refusals = len(book["refusals"])
    return dict(corrections=len(cases), refusals=refusals, refusal_probes=3 * refusals,
                independent=sum(len(c["independent"]) for c in cases),
                observed_paths=sum(o["paths"] for c in cases for o in c["observed"].values()))


def publish(stage, state, prior, job, audit, args):
    """Called on the unpublished stage. close.previous(stage) replays before atomic rename."""
    project = state["journal"]["project"]
    previous = (prior or {}).get("regressions", {})
    cases = dict(previous.get("cases", {}))
    refusals = dict(previous.get("refusals", {}))
    refusals.update(job.get("refusals", {}))
    if getattr(args, "history", None) is not None:
        refusals.update(load_refusals(args.history, project))
    if prior and prior["release"] != job["revision"]:
        edits = audit["changed"].get(args.month, [])
        undo = [[list(e["path"]), [e["before"]] if "before" in e else []] for e in edits]
        case = _case(state, _reader(stage, state), args.month, job["since"], job["allow"], undo)
        require(all(ledger_hash(audit["changed"].get(m, [])) == result["digest"]
                    for m, result in case["observed"].items()), "recomputed deltas disagree with execution")
        cases["change@" + args.month] = case
    book = dict(format=FORMAT, project=project, start=previous.get("start", args.month),
                cases=cases, refusals=refusals)
    audit["regressions"] = _stats(book)
    unsigned = dict(state, regressions=book)
    unsigned.pop("revision", None)
    return dict(unsigned, revision=f.fingerprint(unsigned))


def validate(root, state, preview=False):
    if "regressions" not in state:
        return
    book = state["regressions"]
    project = state["journal"]["project"]
    require(book["format"] == FORMAT and book["project"] == project, "wrong regression project or format")
    history = state["journal"]["history"]
    require(book["start"] in history, "unknown regression origin")
    expected = set()
    prev = None
    for month, pub in sorted(history.items()):
        if month >= book["start"] and prev is not None and pub["release"] != prev.get("release"):
            expected.add("change@" + month)
        prev = pub
    require(expected == set(book["cases"]), "incomplete correction regression ledger")
    if preview:
        return
    for ref, record in book["refusals"].items():
        require(record["scope"]["project"] == project, "refusal belongs to another project")
        require(record["scope"]["period"] <= max(history), "refusal not yet issued")
        _probe(ref, record)
    get = _reader(root, state)
    # Only imported receipts actually retained by a legacy job can be replayed.
    for issue, period, path, value in _rules(state["controls"], max(history)):
        if issue >= min(history):
            report, _ = get(period, issue)
            require(ledger_hash(f.at(report, path)) == ledger_hash(value),
                    f"{issue}: original independent check failed for {period} at {path}")
    for name, saved in book["cases"].items():
        restored = _case(state, get, name.split("@", 1)[1], saved["since"], saved["allow"], saved["undo"])
        require(ledger_hash(saved) == ledger_hash(restored), f"{name}: regression evidence changed")


def cli(argv, runner):
    p = argparse.ArgumentParser(prog="close.py regress", allow_abbrev=False)
    p.add_argument("--prior", type=Path, required=True)
    p.add_argument("--project")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true")
    mode.add_argument("--case")
    args = p.parse_args(argv[1:])
    state = runner.previous(args.prior)
    book = state.get("regressions")
    require(book is not None, "no regression ledger in this delivery")
    require(args.project is None or args.project == book["project"], "project mismatch")
    rows = book["cases"]
    refusal_ids = {"refusal@" + ref: r for ref, r in book["refusals"].items()}
    result = dict(project=book["project"], on=state["revision"], **_stats(book))
    result["status"] = "passed" if rows or refusal_ids else "no_cases"
    if args.list:
        result["cases"] = sorted([*rows, *refusal_ids])
    if args.case:
        require(args.case in rows or args.case in refusal_ids, "unknown case, use --list")
        result["case"] = args.case
        if args.case in rows:
            result["detail"] = {k: v for k, v in rows[args.case].items() if k != "undo"}
        else:
            result["detail"] = refusal_ids[args.case]
            result["expected"] = ["prior_refusal", "reassess", "no_match"]
    return result
