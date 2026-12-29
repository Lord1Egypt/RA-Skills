#!/usr/bin/env python3
"""An offline monthly job. No model, network, scheduler or installation required."""
import argparse
import contextlib
import copy
import datetime
import json
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile

sys.dont_write_bytecode = True
import flow as f
import concepts
import tickets
import business
import handoff
import timeline
import regressions
import briefing
import intake
import review_card
import field
import field_assets
import field_intent
import field_evidence
import field_survey
import field_review
import field_words
import field_trust
import field_memory
import field_finality
import field_recheck
import field_portal
import ingest_ddl
import csv

SUPPORT = (concepts,tickets,business,review_card,ingest_ddl,handoff,timeline,regressions,briefing,intake,
           field,field_assets,field_intent,field_evidence,field_survey,field_review,field_words,field_trust,field_memory,field_finality,field_recheck,field_portal)
from flow import require, read, write, ledger_hash, fingerprint, file_hash, encode

ROOT = Path(__file__).resolve().parent
FORMAT = "monthly-delivery/v1"


def sign(record):
    return dict(record, revision=fingerprint(record))


def pinned(path):
    result = read(path)
    rev = result.pop("revision")
    require(fingerprint(result) == rev, f"{path.name}: content changed, reopen reviewed copy")
    return dict(result, revision=rev)


def atomic_dir(dest, populate):
    require(not dest.exists(), f"{dest} exists, choose a new directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "delivery"
        stage.mkdir()
        result = populate(stage)
        require(not dest.exists(), "destination exists")
        stage.rename(dest)
    return result


def validate_views(views, spec):
    require(isinstance(views, dict) and views, "supply at least one consumer")
    seen = set()
    for name, binding in views.items():
        require(f.NAME.fullmatch(name) and name.lower() not in seen, "distinct consumer IDs required")
        seen.add(name.lower())
        fields = binding if isinstance(binding, list) else binding["fields"]
        require(f.names(fields) and fields and len(set(fields)) == len(fields)
                and set(fields) <= spec["outputs"].keys(), f"invalid projection for {name}")
        if isinstance(binding, dict):
            f.shape(binding, "fields exclude", "fields exclude", name)
            rule = binding["exclude"]
            require(isinstance(rule, list) and len(rule) == 3 and rule[0] in fields and f.text(rule[1])
                    and f.scalar(rule[2]), f"invalid exclusion for {name}")


def feeds(views, report):
    result = {}
    for name, binding in views.items():
        keys = binding if isinstance(binding, list) else binding["fields"]
        projected = {k: report[k] for k in keys}
        if isinstance(binding, dict):
            group, column, value = binding["exclude"]
            rows = projected[group]
            require(isinstance(rows, dict) and all(isinstance(r, dict) and column in r for r in rows.values()),
                    f"{name}: expected a keyed object with {column}")
            projected[group] = {k: r for k, r in rows.items() if encode(r[column]) != encode(value)}
        result[name] = projected
    return result


def compile_task(task, base, old):
    """Expand compact author input into the one canonical flow spec, before validation."""
    for tag, pair in task.get("evidence", {}).items():
        if isinstance(pair, list) and len(pair) == 2 and type(pair[1]) is int:
            name, line = pair
            lines = (base / name).read_text(encoding="utf-8-sig").splitlines()
            require(1 <= line <= len(lines) and lines[line-1].strip(), f"{tag}: need a nonempty line in {name}")
            pair[1] = lines[line-1]
    for section in ("nodes", "checks"):
        for k, item in task.get(section, {}).items():
            if isinstance(item, list):
                require(3 <= len(item) <= 4 and all(isinstance(v, str) for v in item),
                        f"{k}: use [definition, cite IDs, SELECT, optional key names]")
                obj = dict(definition=item[0], cite=item[1].split(), sql=item[2])
                if len(item) == 4:
                    obj["key"] = item[3].split()
                task[section][k] = obj
    for k, edit in task.pop("edits", {}).items():
        require(old and k in old["spec"]["nodes"] and k not in task.setdefault("nodes", {}),
                f"{k}: edit one existing node once")
        require(isinstance(edit, list) and len(edit) == 4 and all(f.text(x) for x in edit),
                f"{k}: use [definition, new cite IDs, exact old SQL fragment, replacement]")
        definition, ids, before, after = edit
        node = old["spec"]["nodes"][k]
        require(before != after and node["sql"].count(before) == 1, f"{k}: unique changed SQL fragment required")
        require(ids.split() and set(ids.split()) <= task["evidence"].keys(), f"{k}: cite new evidence")
        task["nodes"][k] = dict(definition=definition, cite=node["cite"] + ids.split(),
                                sql=node["sql"].replace(before, after, 1))


def card(model, ids):
    spec = model["spec"]
    rules = {k: v for section in ("roles", "nodes", "checks") for k, v in spec.get(section, {}).items()}
    require(set(ids) <= rules.keys(), f"choose IDs from {list(rules)}")
    summary = dict(base=model["revision"], params=spec.get("params", {}))
    if not ids:
        summary.update(rules={k: v["definition"] for k, v in rules.items()},
                       outputs={k: v["from"] for k, v in spec["outputs"].items() if isinstance(v, dict)})
    else:
        summary["rules"] = {k: model.get("objects", {}).get(k, rules[k]) for k in ids}
    return summary


def pack(args):
    state = previous(args.prior) if args.prior else None
    old = state["versions"][state["active"]] if state else None
    if args.file.suffix.lower() in (".csv",".tsv"):
        require(old and args.allow and args.base,"rule change needs --prior --base REV --allow OUTPUTS")
        task = dict(rule_file=args.file.name,base=args.base,allow=args.allow)
    else:
        require(not getattr(args,"base",None) and not getattr(args,"allow",None),"use base and allow in JSON")
        task = read(args.file)
    links = handoff.expand(task,old,args.file.parent,state)
    meta = business.bind(task,args.file.parent,old,args.start)
    decision = handoff.describe(task,links)
    semantic = "objects" in task or "set" in task or (old and "objects" in old)
    require(not meta or semantic, "sources require semantic objects")
    objects = concepts.compile_objects(task, old, meta) if semantic else None
    compile_task(task, args.file.parent, old)
    if old:
        require(not args.start, "--start is only for an initial release")
        start = min(state["periods"])
        views = state["views"]
        since = task.pop("since")
        allow = task.pop("allow")
        require(f.MONTH.fullmatch(since) and f.names(allow) and allow, "since YYYY-MM, allow output IDs")
        require(since >= state["effective"], "overlapping earlier policy, review later decisions before rebasing")
        require("tests" not in task, "supply independent assertions via control.expect")
        spec = f.amend(old, dict(task, tests={}))
        require(set(allow) <= spec["outputs"].keys(), "invalid allow list")
        parent = state["revision"]
    else:
        require(args.start and f.MONTH.fullmatch(args.start), "pin first period with --start YYYY-MM")
        start = args.start
        views = task.pop("views")
        spec = task
        since, allow, parent = None, [], None
    f.validate(spec)
    require(spec.get("reconcile"), "bind at least one independent control in reconcile")
    validate_views(views, spec)
    sources = f.evidence(spec, args.file.parent, old)
    extensions = {}
    attachments=intake.collect(args,state)
    extensions.update(attachments)
    project=timeline.project(attachments.get("project",getattr(args,"project",None)),state)
    if project:
        extensions['project']=project
    intake.merge((state or {}).get('facts',{}),extensions.get('facts',{}))
    if meta:
        for rule in meta["rules"].values():
            require(sources[rule["citation"]]["sha256"]==rule["source"],"rule source changed during build")
        extensions["business"]=meta
    if objects:
        compiler = fingerprint([file_hash(m.__file__) for m in (f,concepts,business,ingest_ddl,handoff)])
        extensions["compilation"]=handoff.build_record(compiler,old,objects,task,spec,decision)
        extensions["objects"] = objects
    job = sign(dict(format=FORMAT, spec=spec, views=views, sources=sources, parent=parent, start=start,
                    since=since, allow=allow, runner=file_hash(__file__), engine=file_hash(f.__file__),
                    support={m.__name__:file_hash(m.__file__) for m in SUPPORT}, **extensions))
    def publish(stage):
        write(stage / "job.json", job)
        shutil.copyfile(__file__, stage / "close.py")
        shutil.copyfile(f.__file__, stage / "flow.py")
        for module in SUPPORT:
            shutil.copyfile(module.__file__, stage / (module.__name__+".py"))
        return {"release": job["revision"], "since": since, "consumers": list(views)}
    return atomic_dir(args.dest, publish)


def previous(root, *, preview=False):
    state = pinned(root / "state.json")
    require(state["format"] == FORMAT and state["periods"], "wrong prior delivery")
    validate_views(state["views"], state["versions"][state["active"]]["spec"])
    current = f.load_model(root / "model.json")
    require(current["revision"] == state["active"] and current == state["versions"][state["active"]],
            "prior model and receipt mismatch")
    if "decisions" in state:
        memory=pinned(root/"handoff.json")
        require(memory==sign(handoff.index(state)), "handoff does not match receipt, retrieve current release")
    timeline.validate(root,state,preview)
    regressions.validate(root,state,preview)
    if preview:
        return state
    for m, entry in state["periods"].items():
        require(f.MONTH.fullmatch(m) and entry["version"] in state["versions"], "invalid period receipt")
        require(ledger_hash(read(root / (m + ".json"))) == entry["report"], f"{m}: prior report altered")
        require(set(entry["feeds"]) == set(state["views"]), f"{m}: consumer list changed")
        for k, h in entry["feeds"].items():
            require(ledger_hash(read(root / k / (m + ".json"))) == h, f"{m}: prior {k} altered")
    require(ledger_hash(read(root / "dispatch.json")) == state["dispatch"], "prior dispatch altered")
    return state


def unchanged(old, new_spec, data):
    """Only physical reads and exactly unchanged ancestors from this single snapshot can be reused."""
    clean = {":" + k for k, value in new_spec.get("params", {}).items()
             if k in old["spec"].get("params", {}) and encode(value) == encode(old["spec"]["params"][k])}
    clean.update((":start", ":end", ":month"))
    cache = {}
    for k, refs in old["dependencies"].items():
        if k.startswith("/"):
            continue
        section = "nodes" if k in data else "roles"
        obj = new_spec.get(section, {}).get(k)
        if obj and obj == old["spec"].get(section, {}).get(k) and all(
                r.startswith("@") or r in clean for r in refs):
            clean.add(k)
            if k in data:
                cache[k] = data[k], refs
    return cache


def run_sql(db, model, m, cache=None):
    hits = []
    db.execute("savepoint evaluation")
    try:
        report, graph, catalog, data = f.compute(db, model["spec"], m, reuse=cache, reused=hits)
        require(graph == model.setdefault("dependencies", graph), f"{m}: lineage changed, review bindings")
        require(catalog == model.setdefault("entities", catalog), f"{m}: table definitions changed")
        return report, data, hits
    finally:
        db.execute("rollback to evaluation")
        db.execute("release evaluation")


def current_month(last):
    return (datetime.date.fromisoformat(last + "-28") + datetime.timedelta(days=4)).isoformat()[:7]


def reconcile(spec, reports, evidence):
    for row in evidence:
        control = dict(row)
        cases = control.pop("expect")
        month = control["month"]
        f.reconcile(spec, reports[month], control, month)
        require(isinstance(cases, dict) and cases, "empty external checks")
        for m, tests in cases.items():
            require(m in reports and m <= month and isinstance(tests, list) and tests, "invalid check month")
            for path, value in tests:
                require(f.names(path) and path, "external check needs a path")
                require(ledger_hash(f.at(reports[m], path)) == ledger_hash(value),
                        f"{m}: independent check failed at {path}")


def paths(model, ref, outputs=None):
    """One shortest static route per output. This alone does not prove row-level impact."""
    routes, queue, seen = {}, [[ref]], {ref}
    for route in queue:
        for key, deps in model["dependencies"].items():
            if key in seen or route[-1] not in deps:
                continue
            seen.add(key)
            if key.startswith("/"):
                if outputs is None or key[1:] in outputs:
                    routes[key[1:]] = route + [key]
            else:
                queue.append(route + [key])
    return routes


def changed_feed_fields(views, before, after):
    # Apply the consumer's exclusion before comparing. Group-level effects can
    # require several rows to be restored together and never appear in a probe.
    previous_feeds = feeds(views, before)
    result = {}
    for name, payload in feeds(views, after).items():
        changed = sorted(k for k,v in payload.items()
                         if ledger_hash([v]) != ledger_hash([previous_feeds[name][k]]))
        if changed:
            result[name] = changed
    return result


def changed_feeds(views, before, after):
    return sorted(changed_feed_fields(views, before, after))


def examples(changes, n=2):
    return sorted(changes, key=lambda x: (-len(x["path"]), x["path"]))[:n]


def sample(x):
    if isinstance(x, bytes):
        return {"blob_bytes": len(x)}
    return x if not isinstance(x, str) or len(x) <= 120 else {"prefix": x[:120]}


def cells(conn, table, key, cols):
    columns = ", ".join(map(f.identifier, key + cols))
    data = {}
    for row in conn.execute(f"SELECT {columns} FROM main.{f.identifier(table)}"):
        pk = row[:len(key)]
        require(None not in pk and pk not in data, f"{table}: need a non-null unique key")
        data[pk] = row[len(key):]
    return data


def compare_cells(old, new, models, limit):
    actual, wanted = f.catalog(new), {}
    for model in models:
        wanted.update(model["entities"])
    drift, changes, gaps, skipped = [], [], {}, []
    count = 0
    for table, t in wanted.items():
        cur, key = actual.get(table, {}), t["key"]
        missing = sorted(t["fields"].keys() - cur.get("fields", {}).keys())
        extra = sorted(cur.get("fields", {}).keys() - t["fields"].keys())
        if cur != t:
            issue = dict(table=table, missing=missing, added=extra, compare=[])
            drift.append(issue)
            if key and key == cur.get("key") and missing and extra:
                a, b = cells(old, table, key, missing), cells(new, table, key, extra)
                overlap = a.keys() & b.keys()
                for j, col in enumerate(missing):
                    ref = f"@{table}.{col}"
                    routes = [paths(model, ref) for model in models]
                    info = dict(field=col, shared=len(overlap), absent=len(a)-len(overlap),
                                routes=next((r for r in routes if r), {}), equal={})
                    for i, name in enumerate(extra):
                        info["equal"][name] = sum(a[p][j] == b[p][i] for p in overlap)
                    if overlap:
                        p = min(overlap, key=lambda p: (len(set(map(str, b[p]))) == 1, str(p)))
                        info["example"] = dict(key=dict(zip(key, map(sample, p))), prior=sample(a[p][j]),
                                               now=dict(zip(extra, map(sample, b[p]))))
                    issue["compare"].append(info)
            continue
        if not key:
            skipped.append(table)
            continue
        cols = sorted(set(t["fields"]) - set(key))
        a, b = cells(old, table, key, cols), cells(new, table, key, cols)
        if a.keys() != b.keys():
            gaps[table] = dict(new=len(b.keys()-a.keys()), missing=len(a.keys()-b.keys()))
        for p in sorted(a.keys() & b.keys(), key=str):
            for i, column in enumerate(cols):
                if type(a[p][i]) != type(b[p][i]) or a[p][i] != b[p][i]:
                    count += 1
                    if count <= limit:
                        changes.append((table, key, p, column, a[p][i], b[p][i]))
    return changes, dict(schema=drift, changed_cells=count, truncated=count>limit,
                         unmatched_keys=gaps, without_key=skipped)


def probe(db, change, history):
    table, key, pk, column, before, now = change
    ref = f"@{table}.{column}"
    rec = dict(table=table, key=dict(zip(key, map(sample, pk))), field=column,
               prior=sample(before), observed=sample(now), effects=[])
    db.execute("savepoint one_field")
    try:
        where = " AND ".join(f.identifier(k) + " IS ?" for k in key)
        sql = f"UPDATE main.{f.identifier(table)} SET {f.identifier(column)}=? WHERE {where}"
        require(db.execute(sql, (before, *pk)).rowcount == 1, "cannot isolate one primary key")
        for m, model, expected, observed in history:
            result, _, _ = run_sql(db, model, m)
            pending = {d["path"] for d in f.delta(expected, result)}
            restored = [d for d in f.delta(expected, observed) if d["path"] not in pending]
            # Recheck exact leaf presence/value even if the candidate removed a parent.
            restored = [d for d in restored if same_leaf(expected, result, d["path"])]
            if restored:
                side = [d for d in f.delta(observed, result) if not same_leaf(expected, result, d["path"])]
                rec["effects"].append(dict(month=m, restored=len(restored), examples=examples(restored),
                    other_differences=len(side), routes=paths(model, ref, {d["path"][0] for d in restored})))
    except (sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        rec["unresolved"] = str(exc)[:200]
    finally:
        db.execute("rollback to one_field")
        db.execute("release one_field")
    return rec


def same_leaf(a, b, path):
    def get(root):
        try:
            for part in path:
                root = root[part]
            return encode(root)
        except (KeyError, TypeError, IndexError):
            return None
    return get(a) == get(b)


def diagnose(args):
    """Only inspect authorized frozen snapshots. Never issue a write to either file."""
    state = previous(args.prior)
    require(1 <= args.limit <= 100, "--limit must be 1..100")
    require(file_hash(args.against) == state["snapshot"], "against: supply the exact prior snapshot")
    digest = file_hash(args.db)
    with contextlib.ExitStack() as stack:
        def managed(db):
            stack.callback(db.close)
            return db
        for path in (args.db, args.against):
            require(not Path(str(path)+"-wal").exists(), "freeze standalone snapshots without WAL first")
        old, db = managed(f.connection(args.against)), managed(f.connection(args.db))
        models = list(state["versions"].values())
        edits, answer = compare_cells(old, db, models, args.limit)
        if answer["schema"]:
            answer["next"] = "Confirm mapping with owner. Similar values alone do not authorize a rebind."
        else:
            history, reports = [], {}
            for m, entry in state["periods"].items():
                model = state["versions"][entry["version"]]
                result, _, _ = run_sql(db, model, m)
                if ledger_hash(result) != entry["report"]:
                    expected = read(args.prior / (m + ".json"))
                    diff = list(f.delta(expected, result))
                    changed = changed_feed_fields(state["views"],expected,result)
                    reports[m] = dict(differences=len(diff), examples=examples(diff),
                                      consumers=sorted(changed), feed_fields=changed)
                    history.append((m, model, expected, result))
            answer.update(history=reports, probes=[], next="Review isolated effects. Reconcile all changes upstream and rerun the full close.")
            if history and edits:
                require(not db.execute("SELECT 1 FROM sqlite_schema WHERE type='trigger'").fetchone(),
                        "cannot probe databases containing triggers")
                isolated = managed(sqlite3.connect(":memory:", cached_statements=0))
                isolated.execute("pragma trusted_schema=off")
                db.backup(isolated)
                answer["probes"] = [probe(isolated, edit, history) for edit in edits]
    require(digest == file_hash(args.db) and file_hash(args.against) == state["snapshot"],
            "snapshot changed during diagnosis")
    return answer


def evaluate(args, job, prior, control, policy, db):
    month = args.month
    periods = prior["periods"] if prior else {}
    versions = prior["versions"] if prior else {}
    checks = prior["controls"] if prior else []
    require(f.MONTH.fullmatch(month) and control["month"] == month, "control period mismatch")
    change = bool(prior and job["revision"] != prior["release"])
    if prior:
        require(month == current_month(max(periods)), "only the next month can continue this delivery")
        require(prior["views"] == job["views"], "consumer contract changed")
        physical = f.catalog(db)
        for v in versions.values():
            for k, t in v["entities"].items():
                if t != physical.get(k):
                    now = physical.get(k, {}).get("fields", {})
                    missing = sorted(set(t["fields"]) - now.keys())
                    added = sorted(set(now) - t["fields"].keys())
                    raise ValueError(f"schema drift: {k}, missing {missing}, added {added}. "
                                     "Run close.py diagnose --prior LAST --db CURRENT.db --against LAST.db")
    else:
        require(job["parent"] is None and job["start"] == month, "missing prior delivery for this month")
    if "business" in job:
        business.check_schema(job["business"],db)
    if change:
        require(job["parent"] == prior["revision"], "stale patch, use latest state")
        require(job["since"] in [*periods, month], "effective month outside retained history")
        require(policy == {"effective_from":job["since"] + "-01"},
                "effective_from conflicts with reviewed correction, request corrected notice")
    else:
        require(policy is None, "unexpected policy, review and pack an amendment first")
    active = versions[prior["active"]] if prior else None
    candidate = (dict(engine=f.ENGINE, spec=job["spec"], sources=job["sources"], months=[*periods, month],
                      parent=prior["active"] if prior else None) if change or not prior else active)
    if (change or not prior) and "objects" in job:
        candidate["objects"] = job["objects"]
        candidate["compilation"] = job["compilation"]
        if "business" in job:
            candidate["business"]=job["business"]
    reports, work, changes, compare_old, predicates = {}, {}, {}, {}, []
    for m in [*periods, month]:
        old = versions[periods[m]["version"]] if m in periods else active
        changed = change and m >= job["since"]
        cache = {}
        if old:
            result, raw, _ = run_sql(db, old, m)
            if m in periods:
                if ledger_hash(result) != periods[m]["report"]:
                    expected = read(args.prior / (m + ".json"))
                    diff = examples(f.delta(expected, result), 1)
                    raise ValueError(f"{m}: history drift. Run close.py diagnose --prior LAST --db CURRENT.db "
                                     f"--against LAST.db. Changed feeds {changed_feeds(job['views'], expected, result)}, "
                                     f"example {encode(diff)}")
            if changed:
                compare_old[m] = result
                cache = unchanged(old, candidate["spec"], raw)
        if not old or changed:
            result, _, hits = run_sql(db, candidate, m, cache)
            work[m] = {"evaluated": sorted(candidate["spec"]["nodes"].keys()-set(hits)), "reused": sorted(hits)}
        elif m not in periods:
            work[m] = {"evaluated": sorted(old["spec"]["nodes"]), "reused": []}
        reports[m] = result
    if change or not prior:
        candidate = sign(candidate)
        versions[candidate["revision"]] = candidate
    checks.append(control)
    reconcile(candidate["spec"], reports, regressions.active_checks(checks,prior=prior,job=job))
    impact = f.impact(active, candidate) if change else {}
    if change:
        for m, result in reports.items():
            before = compare_old.get(m, result)
            edits, proved = f.regression(before, result, job["allow"] if m in compare_old else [],
                                          control["expect"].get(m, []), impact["affected_outputs"])
            if edits:
                changes[m] = edits
            predicates.extend(proved)
        require(True in predicates and False in predicates,
                "supply independent changed and stable checks for this correction")
    return reports, candidate, versions, checks, dict(work=work, changed=changes, impact=impact,
        history_checked=sorted(periods), checks_replayed=sum(len(v) for row in checks for v in row["expect"].values()),
        model_confirmed_by_business=False)


def check_runtime():
    job = pinned(ROOT / "job.json")
    require(job["format"] == FORMAT and job["runner"] == file_hash(__file__) and job["engine"] == file_hash(f.__file__),
            "runtime changed, reopen reviewed package")
    require(job["support"] == {m.__name__:file_hash(m.__file__) for m in SUPPORT},
            "support module changed, reopen reviewed package")
    return job


def close(args):
    job = check_runtime()
    prior = previous(args.prior) if args.prior else None
    control = read(args.control)
    policy = read(args.policy) if args.policy else None
    digest = file_hash(args.db)
    db = f.connection(args.db)
    try:
        reports, candidate, versions, checks, audit = evaluate(args, job, prior, control, policy, db)
    finally:
        db.close()
    require(file_hash(args.db) == digest, "snapshot changed while reading")
    def publish(stage):
        dispatch = {k: [] for k in job["views"]}
        for name in dispatch:
            (stage / name).mkdir()
        periods = {}
        for m, result in reports.items():
            old = prior["periods"].get(m) if prior else None
            version = candidate["revision"] if not old or m in audit["work"] else old["version"]
            row = {"report": ledger_hash(result), "version": version, "feeds": {}}
            periods[m] = row
            write(stage / (m + ".json"), result)
            for name, payload in feeds(job["views"], result).items():
                h = ledger_hash(payload)
                row["feeds"][name] = h
                if not old or old["feeds"][name] != h:
                    dispatch[name].append(m)
                write(stage / name / (m + ".json"), payload)
        state = sign(dict(format=FORMAT, parent=prior["revision"] if prior else None, periods=periods,
                          effective=job["since"] or job["start"],
                          active=candidate["revision"], versions=versions, views=job["views"],
                          release=job["revision"], controls=checks, dispatch=ledger_hash(dispatch), snapshot=digest))
        state.pop("revision")
        state=sign(dict(state,journal=timeline.append(args,job,prior,state,stage)))
        evidence=intake.collect(args,prior,job=job)
        if evidence:
            require(evidence["project"]==state["journal"]["project"],"supply intake with the bound project")
            job_for_checks={**job,**evidence}
        else:
            job_for_checks=job
        facts=intake.merge((prior or {}).get("facts",{}),job_for_checks.get("facts",{}))
        if facts:
            require(all(row["since"]<=args.month for row in facts.values()),"unissued business fact")
            state=sign({**{k:v for k,v in state.items() if k!="revision"},"facts":facts})
        state=regressions.publish(stage,state,prior,job_for_checks,audit,args)
        if "compilation" in job:
            entries=handoff.record(candidate,prior,job,args.month,audit["impact"],audit["changed"]) if (
                not prior or job["revision"]!=prior["release"]) else prior["decisions"]
            state.pop("revision")
            state=sign(dict(state,decisions=entries))
            write(stage / "handoff.json",sign(handoff.index(state)))
            audit["compile"]={k:job["compilation"][k] for k in ("compiled","reused","revalidated")} if (
                not prior or job["revision"]!=prior["release"]) else None
        write(stage / "model.json", candidate)
        write(stage / "state.json", state)
        write(stage / "dispatch.json", dispatch)
        write(stage / "verification.json", audit)
        previous(stage)
        return {"month":args.month, "history":len(audit["history_checked"]), "checks":audit["checks_replayed"],
                "delta":audit["work"], "dispatch":dispatch, "state":state["revision"]}
    return atomic_dir(args.dest, publish)


def main():
    argv = sys.argv[1:]
    if argv[:1]==["field"]:
        try:
            result=field.cli(sys.modules[__name__],argv[1:])
            print(encode(result))
            return 0
        except (ValueError,OSError,KeyError,TypeError,AttributeError,IndexError,sqlite3.Error,OverflowError) as e:
            print(encode({"status":"HOLD","error":str(e)[:340]}))
            return 2
    if argv[:1] in (["remember"],["recall"],["brief"],["regress"]):
        try:
            if (ROOT/"job.json").exists():
                check_runtime()
            runner=sys.modules[__name__]
            if argv[0]=="brief":
                answer=briefing.run(argv[1:],runner)
            elif argv[0]=="regress":
                answer=regressions.cli(argv,runner)
            else:
                answer=tickets.history_cli(argv)
            print(encode(answer))
            return 0
        except (ValueError,OSError,KeyError,TypeError,AttributeError,IndexError) as e:
            print(encode({"error":str(e)[:400]}),file=sys.stderr)
            return 2
    pack_mode = argv[:1] == ["pack"]
    focus = argv[:1] in (["focus"], ["card"], ["delta"], ["resume"])
    ticket = argv[:1] in (["ticket"], ["restore"])
    diagnosis = argv[:1] == ["diagnose"] or ticket
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--prior", type=Path, required=focus or diagnosis)
    if focus:
        p.add_argument("ids", nargs="*")
        if argv[0] in ("delta","resume"):
            p.add_argument("--file",type=Path)
        if argv[0]=="resume":
            p.add_argument("--period")
            p.add_argument("--question")
            p.add_argument("--as-of")
            p.add_argument("--project")
            p.add_argument("--path",nargs="+")
            p.add_argument("--proof",action="store_true")
    elif diagnosis:
        p.add_argument("--db", type=Path, required=True)
        p.add_argument("--against", type=Path, required=True)
        p.add_argument("--limit", type=int, default=24)
        if ticket:
            p.add_argument("--dest", type=Path, required=True)
            p.add_argument("--scope",type=Path)
            p.add_argument("--history",type=Path)
            if argv[0] == "ticket":
                p.add_argument("--html",type=Path)
            if argv[0] == "restore":
                p.add_argument("--ticket", type=Path, required=True)
                p.add_argument("--approval", type=Path, required=True)
    else:
        p.add_argument("--dest", type=Path, required=True)
        p.add_argument("--intake",type=Path)
        p.add_argument("--history",type=Path)
        if pack_mode:
            p.add_argument("--start")
            p.add_argument("--project")
            p.add_argument("--base")
            p.add_argument("--allow",nargs="+")
            p.add_argument("--file", type=Path, required=True)
        else:
            p.add_argument("--db", type=Path, required=True)
            p.add_argument("--month", required=True)
            p.add_argument("--issued")
            p.add_argument("--control", type=Path, required=True)
            p.add_argument("--policy", type=Path)
    args=p.parse_args(argv[1:] if pack_mode or focus or diagnosis else argv)
    try:
        if ticket:
            if (ROOT / "job.json").exists():
                check_runtime()
            answer = tickets.run(args, sys.modules[__name__])
        elif diagnosis:
            answer = diagnose(args)
        elif focus:
            if argv[0]=="resume":
                if (ROOT/"job.json").exists():
                    check_runtime()
                state,receipt=timeline.select(args,previous(args.prior,preview=True))
                answer=handoff.recall(state,args.ids,args.file,args.period,args.proof,question=args.question)
                if receipt:
                    answer["receipt"]=receipt
            elif argv[0]=="delta":
                # Preview from the pinned model alone. Pack still re-checks the complete receipt.
                answer=business.delta(f.load_model(args.prior/"model.json"),args.ids,args.file)
            else:
                state = previous(args.prior)
                model = state["versions"][state["active"]]
                if argv[0] == "card":
                    answer = card(model, args.ids)
                else:
                    answer = f.brief(model, args.ids)
                    answer["months"] = sorted(state["periods"])
        else:
            answer = pack(args) if pack_mode else close(args)
        print(encode(answer))
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, sqlite3.Error, OverflowError, IndexError, csv.Error) as e:
        print(encode({"error":str(e)[:400]}),file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
