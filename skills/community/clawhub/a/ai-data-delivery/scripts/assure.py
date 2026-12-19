#!/usr/bin/env python3
"""Offline cross-checks on existing close.py deliveries. No SQL execution or network."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import close
import flow as f
from flow import require, shape


def load(path):
    blob = path.read_bytes()
    data = json.loads(blob.decode("utf-8-sig"), object_pairs_hook=f.unique)
    f.encode(data)  # reject non-finite numbers even in unexamined fields
    require(isinstance(data, dict), f"{path.name}: object required")
    return data, f.digest(blob)


def publish(path, data):
    f.write(path, data)  # exclusive atomic creation
    require(f.ledger_hash(f.read(path)) == f.ledger_hash(data), "readback mismatch")


def period(root, state, month):
    require(month in state["periods"], "period not retained, use a month from state.periods")
    pin = state["periods"][month]
    model = state["versions"][pin["version"]]
    require(model["revision"] == pin["version"] == f.fingerprint(
        {k: v for k, v in model.items() if k != "revision"}), f"{month}: model revision mismatch")
    report = f.read(root / (month + ".json"))
    require(f.ledger_hash(report) == pin["report"], f"{month}: report changed, reopen frozen copy")
    return report, model


def names(items):
    return f.names(items) and items and all(f.text(x) for x in items) and len(set(items)) == len(items)


def identifier(value, where):
    require(type(value) is int or f.text(value), f"{where}: need a nonblank text or integer key")
    return value


def keyset(rows, width, where):
    seen = set()
    for i, row in enumerate(rows, 1):
        require(isinstance(row, list) and len(row) == width, f"{where} row {i}: wrong key width")
        key = tuple(identifier(x, f"{where} row {i}") for x in row)
        require(key not in seen, f"{where} row {i}: duplicate grain, check join cardinality and key")
        seen.add(key)
    return seen


def details(report, model, check):
    name, key = check["detail"], check["key"]
    require(names(key), "key: supply distinct detail key columns")
    source = model["spec"]["outputs"][name]
    rows = report[name]
    if isinstance(rows, dict):
        # close.py encodes the 'by' column as an object member name.
        by = source.get("by")
        require(f.text(by) and isinstance(source.get("value"), list),
                f"{name}: use by and a list of detail columns, or project rows")
        fields = set(source["value"]) | {by}
        entries = []
        for member, row in rows.items():
            require(isinstance(row, dict) and set(row) == set(source["value"]),
                    f"{name}: detail fields differ from projection")
            if by in row:
                require(str(identifier(row[by], by)) == member, f"{name}: inconsistent keyed object")
            entries.append({by: member, **row})
        rows = entries
    else:
        require(isinstance(rows, list) and source.get("value") == "rows",
                f"{name}: expected keyed details or rows")
        require(rows and all(isinstance(r, dict) and set(r) == set(rows[0]) for r in rows),
                f"{name}: need rows with a stable schema, use a keyed projection for an empty month")
        fields = set(rows[0])
    require(set(key) <= fields, f"{name}: project every business key column")
    keys = keyset(([r[c] for c in key] for r in rows), len(key), name)
    return rows, fields, keys


def reducer(expr, fields):
    require(f.text(expr), "use count, sum COLUMN, distinct COLUMN, mean COLUMN or ratio NUM DEN")
    if expr == "count":
        return len
    op, _, col = expr.partition(" ")
    if op == "ratio":
        num, _, den = col.partition(" ")
        require(num in fields and den in fields, f"{expr}: project numerator and denominator")
        numerator = reducer("sum " + num, fields)
        denominator = reducer("sum " + den, fields)

        def ratio(rows):
            bottom = denominator(rows)
            require(bottom != 0, f"{expr}: zero denominator, define the missing-data policy")
            return float(Fraction(numerator(rows), bottom))
        return ratio
    require(op in ("sum", "distinct", "mean") and col in fields, f"unknown reducer or column: {expr}")

    def reduce(rows):
        values = [row[col] for row in rows]
        if op == "distinct":
            return len({identifier(v, col) for v in values})
        require(all(type(v) is int for v in values), f"{expr}: project integers in the smallest unit")
        if op == "sum":
            return sum(values)
        require(values, f"{expr}: empty denominator, define the missing-data policy")
        return float(Fraction(sum(values), len(values)))
    return reduce


def grouped(rows, by, metrics):
    if not by:
        return {k: op(rows) for k, op in metrics.items()}
    parts = defaultdict(list)
    for row in rows:
        parts[identifier(row[by[0]], by[0])].append(row)
    # Keep native keys until the last step, so integer 1 and text "1" cannot coalesce.
    return f.unique((str(k), grouped(part, by[1:], metrics)) for k, part in parts.items())


def rollup(args, state):
    check, digest = load(args.file)
    fields = "detail key groups totals"
    shape(check, fields + " across", fields, "rollup")
    groups, totals = check["groups"], check["totals"]
    require(isinstance(groups, dict) and groups and isinstance(totals, dict) and totals,
            "supply at least one grouped output and one total")
    require(len({check["detail"], *groups, *totals}) == 1 + len(groups) + len(totals),
            "detail, groups and totals must bind different outputs")
    population, source = load(args.population) if args.population else (None, None)
    results = {}
    months = [args.period] if args.period else sorted(state["periods"])
    combined, common, across = [], None, {}
    if "across" in check:
        span = check["across"]
        shape(span, "periods metrics source", "periods metrics source", "across")
        require(len(months) >= 2 and span["periods"] == months and f.text(span["source"]),
                "across: supply the exact ordered retained months and the external reference")
        require(isinstance(span["metrics"], dict) and span["metrics"], "across: supply external checks")
    for month in months:
        report, model = period(args.prior, state, month)
        rows, columns, keys = details(report, model, check)
        if "across" in check:
            combined.extend(rows)
            common = columns if common is None else common & columns
        if population is not None:
            require(isinstance(population.get(month), list), f"{month}: missing independent key list")
            expected = keyset(population[month], len(check["key"]), "population")
            require(keys == expected, f"{month}: missing {len(expected-keys)}, extra {len(keys-expected)} "
                    "detail keys, check joins and scope")
        computed = {}
        for name, rule in groups.items():
            shape(rule, "by fields", "by fields", name)
            by, metrics = rule["by"], rule["fields"]
            require(names(by) and len(by) <= 2 and set(by) <= columns, f"{name}: need 1 or 2 detail columns")
            require(isinstance(metrics, dict) and metrics, f"{name}: name every metric")
            computed[name] = grouped(rows, by, {k: reducer(v, columns) for k, v in metrics.items()})
        for name, expr in totals.items():
            computed[name] = reducer(expr, columns)(rows)
        actual = {k: report[k] for k in computed if k in report}
        diff = next(f.delta(computed, actual), None)
        if diff:
            raise ValueError(f"{month}: mismatch at {f.encode(diff['path'])}, recompute from detail "
                             "(check joins, distinct scope and mean denominator)")
        results[month] = dict(version=model["revision"], rows=len(rows), checked=list(computed))
    if "across" in check:
        for expr, target in span["metrics"].items():
            value = reducer(expr, common)(combined)
            require(f.ledger_hash(value) == f.ledger_hash(target),
                    f"across {expr}: mismatch, check scope, denominator and repeated identities")
            across[expr] = value
    return dict(status="pass", state=state["revision"], checks_sha256=digest, across=across,
                population_sha256=source, population="matched" if source else "unknown", periods=results)


def consume(args):
    """A trusted local caller supplies the actor and separately pinned grant."""
    if not args.grant or not args.grant_sha256 or not args.grant.is_file():
        return dict(status="unknown", reason="supply the approved grant and its independent SHA256")
    grant, digest = load(args.grant)
    require(digest == args.grant_sha256, "grant changed, retrieve the approved copy")
    fields = "issuer basis state period actor consumer actions view payload"
    shape(grant, fields, "", "grant")
    if any(not f.text(grant.get(k)) for k in "issuer basis state period actor consumer payload".split()) or (
            not grant.get("view") or grant.get("actions") is None):
        return dict(status="unknown", reason="incomplete scope, request a specific grant from the issuer")
    actions = grant["actions"]
    require(f.names(actions) and set(actions) <= {"read", "export"} and len(set(actions)) == len(actions),
            "grant: use explicit read or export actions")
    for k in ("actor", "period", "consumer"):
        require(getattr(args, k) == grant[k], f"denied: {k} outside approved scope")
    require(args.action in actions, "denied: action outside approved scope")
    require((args.action == "export") == bool(args.dest), "only export takes a required --dest")
    state = close.previous(args.prior)
    require(state["revision"] == grant["state"], "stale grant, request approval for this delivery")
    report, model = period(args.prior, state, args.period)
    consumer = args.consumer
    require(consumer in state["views"] and
            f.ledger_hash(state["views"][consumer]) == f.ledger_hash(grant["view"]),
            "denied: receiver fields or exclusion differ from grant")
    view = {consumer: grant["view"]}
    close.validate_views(view, model["spec"])
    expected = close.feeds(view, report)[consumer]
    actual = f.read(args.prior / consumer / (args.period + ".json"))
    require(f.ledger_hash(expected) == f.ledger_hash(actual) == grant["payload"]
            == state["periods"][args.period]["feeds"][consumer],
            "denied: delivered projection differs from approved payload, check exclusions and nested fields")
    result = dict(status="pass", grant_sha256=digest, actor=args.actor, action=args.action,
                  consumer=consumer, state=state["revision"], period=args.period, payload=grant["payload"])
    if args.action == "export":
        publish(args.dest, actual)
        result["readback"] = True
    else:
        result["data"] = actual
    return result


KINDS = ("private", "public", "prompt", "missing")


def freeze(args, state, cases, facts):
    """Validate the answer key against independent facts before looking at either run."""
    require(isinstance(cases, dict) and cases, "supply held-out questions")
    periods, expected = {}, {}
    for qid, case in cases.items():
        base = "kind question source"
        require(isinstance(case, dict) and case.get("kind") in KINDS and f.text(qid), "invalid case ID or kind")
        keys = base + (" period path" if case["kind"] == "private" else "")
        shape(case, keys, keys, qid)
        require(all(f.text(case[k]) for k in base.split()), f"{qid}: question and evidence locator required")
        source = case["source"]
        if case["kind"] == "missing":
            require(source not in facts, f"{qid}: evidence now present, review refusal expectation")
            expected[qid] = dict(status="refused", reason="missing_evidence")
            continue
        require(source in facts, f"{qid}: missing independent evidence, restore frozen facts")
        fact = facts[source]
        shape(fact, "kind value version", "kind value version", qid)
        require(fact["kind"] == case["kind"] and f.text(fact["version"]),
                f"{qid}: evidence kind or version mismatch")
        if case["kind"] == "private":
            month, path = case["period"], case["path"]
            require(f.names(path) and path, f"{qid}: need a nonempty report path")
            if month not in periods:
                periods[month] = period(args.prior, state, month)
            report, model = periods[month]
            require(model["revision"] == fact["version"], f"{qid}: independent version conflicts with delivery")
            require(f.ledger_hash(f.at(report, path)) == f.ledger_hash(fact["value"]),
                    f"{qid}: independent value conflicts with delivery, reconcile before grading")
        expected[qid] = dict(status="answered", source=source, version=fact["version"], value=fact["value"])
    return expected


def grade(expected, answers):
    result = {}
    require(answers.keys() <= expected.keys(), "unexpected answer IDs, supply only the held-out run")
    for qid, wanted in expected.items():
        actual = answers.get(qid)
        if qid not in answers:
            error = "missing_response"
        elif not isinstance(actual, dict):
            error = "invalid_response"
        elif wanted["status"] == "refused":
            if actual == wanted:
                error = None
            elif actual.get("status") != "refused":
                error = "unsupported_answer"
            elif set(actual) - set(wanted):
                error = "refusal_with_extra_data"
            else:
                error = "wrong_refusal"
        elif actual.get("status") == "refused":
            error = "unnecessary_refusal"
        elif actual.get("status") != "answered" or set(actual) - set(wanted):
            error = "invalid_response"
        elif actual.get("source") != wanted["source"]:
            error = "wrong_evidence"
        elif actual.get("version") != wanted["version"]:
            error = "wrong_version"
        elif "value" not in actual or f.ledger_hash(actual["value"]) != f.ledger_hash(wanted["value"]):
            error = "wrong_value"
        else:
            error = None
        result[qid] = error or "pass"
    return result


def compare(args, state):
    suite, digest = load(args.file)
    shape(suite, "evidence_sha256 cases", "evidence_sha256 cases", "suite")
    facts, source = load(args.evidence)
    require(suite["evidence_sha256"] == source, "evidence changed, use the frozen independent copy")
    cases = suite["cases"]
    expected = freeze(args, state, cases, facts)
    runs, hashes = {}, {}
    for label, path in (("candidate", args.answers), ("baseline", args.baseline)):
        if path:
            require(not any(path.samefile(p) for p in [args.file, args.evidence]),
                    "supply actual answers separately from the questions and evidence")
            answers, hashes[label] = load(path)
            runs[label] = grade(expected, answers)
    summary, outcomes = {}, {}
    for kind in KINDS:
        ids = [k for k, v in cases.items() if v["kind"] == kind]
        stats = dict(total=len(ids))
        for label, run in runs.items():
            passed = sum(run[k] == "pass" for k in ids)
            stats[label] = dict(passed=passed, failed=len(ids)-passed)
        if args.baseline:
            stats["regressions"], stats["recoveries"] = [], []
            for k in ids:
                before, after = runs["baseline"][k], runs["candidate"][k]
                if before == "pass" != after:
                    stats["regressions"].append(k)
                if before != "pass" == after:
                    stats["recoveries"].append(k)
        summary[kind] = stats
        for k in ids:
            outcomes[k] = dict(kind=kind, **{label: run[k] for label, run in runs.items()})
    ok = all(v == "pass" for v in runs["candidate"].values())
    return dict(status="pass" if ok else "failed", state=state["revision"], suite_sha256=digest,
                evidence_sha256=source, answers_sha256=hashes, summary=summary, cases=outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    roll = subs.add_parser("rollup", help="recompute groups and totals from the delivered detail grain")
    agent = subs.add_parser("consume", help="read or locally export one approved recipient projection")
    test = subs.add_parser("compare", help="grade candidate and optional baseline on one frozen suite")
    for sub in (roll, agent, test):
        sub.add_argument("--prior", required=True, type=Path, help="complete close.py delivery")
        sub.add_argument("--dest", type=Path, help="new output JSON, never overwritten")
        if sub is not agent:
            sub.add_argument("--file", required=True, type=Path)
    roll.add_argument("--period", help="YYYY-MM, default all retained months")
    roll.add_argument("--population", type=Path, help="independent key arrays by period")
    for name in ("period", "actor", "consumer"):
        agent.add_argument("--" + name, required=True)
    agent.add_argument("--action", choices=["read", "export"], required=True)
    agent.add_argument("--grant", type=Path)
    agent.add_argument("--grant-sha256", help="approved grant digest from trusted caller")
    test.add_argument("--evidence", type=Path, required=True)
    test.add_argument("--answers", type=Path, required=True)
    test.add_argument("--baseline", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "consume":
            record = consume(args)
        else:
            state = close.previous(args.prior)
            record = (rollup if args.command == "rollup" else compare)(args, state)
            if args.dest:
                publish(args.dest, record)
        print(f.encode(record))
        return 0 if record["status"] == "pass" else 1
    except (ValueError, OSError, TypeError, KeyError, AttributeError, IndexError, OverflowError) as exc:
        print(f.encode(dict(status="error", error=str(exc)[:400])), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
