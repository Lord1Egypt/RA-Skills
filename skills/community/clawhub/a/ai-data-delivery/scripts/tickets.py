"""Draft a bounded repair and verify it against every published month before review."""
import argparse
import contextlib
import os
from pathlib import Path
import sqlite3
import tempfile
import review_card

from flow import require, NAME, MONTH, identifier, file_hash, ledger_hash, read, write, text, encode, fingerprint


def _scope(scope):
    keys = {"project", "entity", "rule", "evidence", "period"}
    require(isinstance(scope, dict) and set(scope) == keys
            and all(text(v) and v.strip() == v for v in scope.values()) and MONTH.fullmatch(scope["period"]),
            "scope: project, entity, rule, evidence and period (YYYY-MM) required")


def _actions(plan):
    """Key by actual target, preserve types and both sides of each change."""
    actions = {}

    def put(target, change):
        key = encode(target)
        require(key not in actions, "conflicting or repeated repair target, split the proposal")
        actions[key] = encode(change)

    if isinstance(plan, dict) and set(plan) == {"updates"}:
        require(isinstance(plan["updates"], list), "updates: expected list")
        for row in plan["updates"]:
            require(isinstance(row, list) and len(row) == 6, "expected table, key, id, field, observed, proposed")
            table, key, pk, field, observed, proposed = row
            require(all(text(v) for v in (table, key, field)) and pk is not None and
                    all(v is None or type(v) in (str, int, float) for v in (pk, observed, proposed)),
                    "repair target needs names, non-null id and scalar values")
            put(row[:4], row[4:])
    else:
        require(isinstance(plan, dict) and set(plan) <= {"rename", "drop"} and plan.get("rename"),
                "supply a repair plan with updates or rename and optional drop")
        for table, mapping in plan["rename"].items():
            require(text(table) and isinstance(mapping, dict) and mapping, "invalid rename table")
            for old, new in mapping.items():
                require(text(old) and text(new), "rename: column names required")
                put([table, old], ["rename", new])
        for table, cols in plan.get("drop", {}).items():
            require(text(table) and isinstance(cols, list) and cols and all(map(text, cols)), "invalid drop")
            for name in cols:
                put([table, name], ["drop"])
    require(actions, "empty repair proposal")
    return actions


def _proposal(scope, proposal):
    _scope(scope)
    if "format" in proposal:
        require(review_card._valid(proposal), "invalid or changed ticket, retrieve the pending original")
        require(proposal.get("project", scope["project"]) == scope["project"],
                "scope project differs from the reviewed ticket")
        if "refusal_history" in proposal:
            require(proposal["refusal_history"]["scope"] == scope, "scope differs from the reviewed ticket")
        plan, revision = proposal["plan"], proposal["revision"]
    else:
        plan, revision = proposal, fingerprint(proposal)
    return plan, revision, _actions(plan)


def _check_record(record):
    require(record["format"] == "refusal/v1", "unknown refusal format")
    _scope(record["scope"])
    require(text(record["until"]) and MONTH.fullmatch(record["until"])
            and record["until"] >= record["scope"]["period"], "until: use YYYY-MM at or after scope.period")
    decision = record["decision"]
    require(decision.get("ticket") == record["ticket"] and decision.get("approve") is False
            and text(decision.get("reviewer")) and text(decision.get("basis")),
            "need an explicit refusal bound to this ticket, reviewer and basis")
    return _actions(record["plan"])


def remember(history, scope, proposal, decision, until):
    """Keep a dated whole-proposal precedent. No write access to a ticket or database."""
    plan, revision, _ = _proposal(scope, proposal)
    record = dict(format="refusal/v1", scope=scope, until=until, ticket=revision, plan=plan, decision=decision)
    _check_record(record)
    root = Path(history)
    root.mkdir(parents=True, exist_ok=True)
    ref = ledger_hash(record)
    path = root / f"refusal-{ref}.json"
    try:
        write(path, record)
    except FileExistsError:
        require(ledger_hash(read(path)) == ref, f"{path.name}: changed precedent, retrieve original")
    return dict(status="recorded", ticket=revision, record=ref, until=until)


def records(history):
    if isinstance(history,dict):
        for ref,record in sorted(history.items()):
            require(ref==ledger_hash(record),"changed refusal record")
            _check_record(record)
            yield ref,record
        return
    for path in sorted(Path(history).iterdir()):
        if not (path.name.startswith("refusal-") and path.name.endswith(".json")):
            continue
        record = read(path)
        ref = ledger_hash(record)
        require(path.name == f"refusal-{ref}.json", f"{path.name}: changed precedent, retrieve original")
        _check_record(record)
        yield ref,record


def recall(history, scope, proposal):
    """Only exact, unexpired whole decisions recur. Overlap is a review cue."""
    _, revision, actions = _proposal(scope, proposal)
    matches = []
    for ref,record in records(history):
        past = _check_record(record)
        old, decision = record["scope"], record["decision"]
        if any(scope[k] != old[k] for k in ("project", "entity", "rule")) or scope["period"] < old["period"]:
            continue
        shared = past.keys() & actions.keys()
        if not shared:
            continue
        differences = []
        if scope["period"] > record["until"]:
            differences.append("expired")
        if scope["evidence"] != old["evidence"]:
            differences.append("evidence")
        if past.keys() != actions.keys():
            differences.append("targets")
        if any(actions[k] != past[k] for k in shared):
            differences.append("change")
        matches.append(dict(record=ref, ticket=record["ticket"], period=old["period"], until=record["until"],
                            evidence=old["evidence"], reviewer=decision["reviewer"], basis=decision["basis"],
                            differences=differences, shared=len(shared)))
    status = "no_match"
    if matches:
        status = "reassess" if any(m["differences"] for m in matches) else "prior_refusal"
    return dict(ticket=revision, scope=scope, status=status, matches=matches, requires_review=True)


def history_cli(argv):
    parser = argparse.ArgumentParser(prog=f"close.py {argv[0]}", allow_abbrev=False)
    parser.add_argument("--scope", type=Path, required=True, help="JSON: project, entity, rule, evidence, period")
    parser.add_argument("--history", type=Path, required=True, help="Local directory for refusal records")
    proposals = parser.add_mutually_exclusive_group(required=True)
    proposals.add_argument("--ticket", type=Path)
    proposals.add_argument("--plan", type=Path)
    if argv[0] == "remember":
        parser.add_argument("--decision", type=Path, required=True)
        parser.add_argument("--until", required=True, help="Last applicable month YYYY-MM")
    args = parser.parse_args(argv[1:])
    proposal = read(args.ticket or args.plan)
    require(isinstance(proposal, dict) and ("format" in proposal) == bool(args.ticket),
            "use --ticket for repair/v1 or --plan for a standalone repair plan")
    scope = read(args.scope)
    if argv[0] == "remember":
        import regressions
        return regressions.capture(args.history, scope, proposal, read(args.decision), args.until)
    return recall(args.history, scope, proposal)


def propose(report):
    require(not report["truncated"] and not report["without_key"],
            "incomplete comparison: review tables or raise --limit before proposing repairs")
    require(not any(item["missing"] for item in report["unmatched_keys"].values()),
            "historical primary keys disappeared, review source records")
    if report["schema"]:
        require(len(report["schema"])==1 and not report["changed_cells"], "split mixed incidents for review")
        issue=report["schema"][0]
        require(len(issue["missing"])==1 and len(issue["compare"])==1 and 1<=len(issue["added"])<=2,
                "review multi-field schema change")
        rec=issue["compare"][0]
        matches=[name for name,n in rec["equal"].items() if n==rec["shared"]]
        require(len(matches)==1 and rec["shared"] and not rec["absent"],
                "ambiguous mapping: obtain a reviewed column contract")
        table=issue["table"]
        extra=[c for c in issue["added"] if c!=matches[0]]
        result={"rename":{table:{matches[0]:rec["field"]}}}
        if extra:
            result["drop"]={table:extra}
        return result
    updates=[]
    for item in report["probes"]:
        require(not item.get("unresolved"), "unresolved single-field test")
        if item["effects"]:
            require(len(item["key"])==1, "composite key needs manual review")
            key,pk=next(iter(item["key"].items()))
            row=[item["table"],key,pk,item["field"],item["observed"],item["prior"]]
            require(all(x is None or type(x) in (int,str,float) for x in row),
                    "truncated or binary value: review manually")
            updates.append(row)
    require(updates, "no isolated cause: review inserts, deletions or joint changes")
    return {"updates":updates}


def apply(db,plan):
    q=identifier
    require(not db.execute("SELECT 1 FROM sqlite_schema WHERE type='trigger'").fetchone(),
            "cannot simulate triggers")
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("BEGIN IMMEDIATE")
    for table,names in plan.get("rename",{}).items():
        for col,orig in names.items():
            require(NAME.fullmatch(orig), "mapping requires ordinary column names")
            db.execute(f"ALTER TABLE {q(table)} RENAME COLUMN {q(col)} TO {orig}")
    for table,cols in plan.get("drop",{}).items():
        for col in cols:
            db.execute(f"ALTER TABLE {q(table)} DROP COLUMN {q(col)}")
    for table,key,pk,col,bad,prior in plan.get("updates",[]):
        ident=f"{q(key)} COLLATE BINARY IS ?"
        def cell():
            vals=db.execute(f"SELECT {q(col)} FROM {q(table)} WHERE {ident}",(pk,)).fetchall()
            require(len(vals)==1, f"{table}: expected one record")
            return vals[0][0]
        require(encode(cell())==encode(bad), f"{table}.{col}: observed value changed")
        stmt=f"UPDATE {q(table)} SET {q(col)}=? WHERE {ident} AND {q(col)} COLLATE BINARY IS ?"
        require(db.execute(stmt,(prior,pk,bad)).rowcount==1 and encode(cell())==encode(prior),
                f"{table}.{col}: failed to restore")
    require(db.execute("PRAGMA quick_check").fetchall()==[("ok",)] and
            not db.execute("PRAGMA foreign_key_check").fetchone(),"integrity check failed")
    db.commit()


def run(args, runner):
    require(not os.path.lexists(args.dest), "choose a new destination")
    history, scope = getattr(args, "history", None), getattr(args, "scope", None)
    require(not history or scope, "provide both --history and --scope")
    state=runner.previous(args.prior)
    embedded = state.get("regressions",{}).get("refusals",{})
    def current_history():
        if history:
            return {**embedded,**dict(records(history))}
        return embedded
    require(not scope or history or embedded, "provide both --history and --scope")
    journal = state.get("journal", {})
    project = journal.get("project")
    # A generated local receipt ID is not a user-declared business project.
    if project and any(project == "local-" + r.get("release", "") for r in journal["history"].values()):
        project = None
    if scope:
        context = read(scope)
        _scope(context)
        require(not project or context["project"] == project, "scope project differs from the delivery")
    digest=file_hash(args.db)
    report=runner.diagnose(args)
    plan=propose(report)
    restoring=hasattr(args,"ticket")
    args.dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.dest.parent) as temp:
        scratch=Path(temp)/"review.db"
        with contextlib.closing(runner.f.connection(args.db)) as source:
            with contextlib.closing(sqlite3.connect(scratch)) as work:
                source.backup(work)
                apply(work,plan)
        checked=[]
        with contextlib.closing(runner.f.connection(scratch)) as frozen:
            for m,entry in state["periods"].items():
                model=state["versions"][entry["version"]]
                result,_,_=runner.run_sql(frozen,model,m)
                require(ledger_hash(result)==entry["report"],f"{m}: unresolved history, review jointly")
                for name,payload in runner.feeds(state["views"],result).items():
                    require(ledger_hash(payload)==entry["feeds"][name],f"{m}: consumer {name} differs")
                checked.append(m)
        body=dict(format="repair/v1",status="pending_review",source=digest,
            baseline=state["snapshot"],receipt=state["revision"],plan=plan,diagnosis=report,
            verified_history=checked,requires_mapping_confirmation="rename" in plan)
        if project:
            body["project"] = project
        if scope:
            body["refusal_history"] = recall(current_history(), context, plan)
        ticket=runner.sign(dict(body,review=review_card.build(state,report,plan)))
        require(file_hash(args.db)==digest and file_hash(args.against)==state["snapshot"]
                and runner.previous(args.prior)["revision"]==state["revision"], "inputs changed while preparing")
        if not restoring:
            staged=Path(temp)/"review.json"
            write(staged,ticket)
            page=getattr(args,"html",None)
            if page:
                page.parent.mkdir(exist_ok=True,parents=True)
                with page.open("x",encoding="utf-8") as output:
                    try:
                        output.write(review_card.render(ticket))
                        output.flush()
                        os.link(staged,args.dest)
                    except Exception:
                        output.close()
                        page.unlink()
                        raise
            else:
                os.link(staged,args.dest)
            return dict(ticket=ticket["revision"],status=ticket["status"],plan=plan,
                        verified_history=checked,requires_mapping_confirmation="rename" in plan,
                        **({"refusal_history": body["refusal_history"]} if scope else {}))
        supplied=runner.pinned(args.ticket)
        if "refusal_history" in supplied:
            require(scope, "reviewed ticket needs --history and --scope for verification")
            require(ledger_hash(supplied["refusal_history"]) == ledger_hash(body["refusal_history"]),
                    "refusal history or scope changed, regenerate the ticket for review")
        if "feeds_kind" not in supplied.get("review",{}):
            # Check the original approved representation, including every old diagnostic.
            for period in report.get("history",{}).values():
                period.pop("feed_fields",None)
            if "review" in supplied:
                body["review"]=review_card.build(state,report,plan,legacy=True)
            ticket=runner.sign(body)
        require(supplied["revision"]==ticket["revision"],"ticket stale or changed, regenerate")
        approval=read(args.approval)
        require(approval.get("ticket")==ticket["revision"] and approval.get("approve") is True
                and text(approval.get("reviewer")) and text(approval.get("basis")),
                "need explicit review bound to this ticket, reviewer and basis")
        if "rename" in plan:
            require(approval.get("confirm_mapping_and_exclusions") is True,
                    "owner must confirm mapping and excluded fields")
        if scope:
            require(ledger_hash(recall(current_history(), read(scope), plan)) == ledger_hash(body["refusal_history"]),
                    "refusal history or scope changed, regenerate the ticket for review")
        # Fresh path, same volume, never overwrite the incoming snapshot or previous deliveries.
        os.link(scratch,args.dest)
    return dict(status="restored_copy",reviewer=approval["reviewer"],ticket=ticket["revision"],
                next="run the original close on the new copy, including current controls")
