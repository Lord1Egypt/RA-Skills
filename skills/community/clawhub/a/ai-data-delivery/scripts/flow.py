#!/usr/bin/env python3
"""Local, explicit execution of reviewed relational ontologies. Standard library only.

The same runner travels with every model. No database calls in ZIP readers.
"""
import argparse
import collections
import copy
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import sys
import tempfile
import time

ENGINE = "relational-ontology/v1"
ROOT = Path(__file__).resolve().parent
NAME = re.compile(r"[A-Za-z][A-Za-z_0-9]*\Z")
MONTH = re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])\Z")
FUNCTIONS = set("""
abs avg ceil ceiling char coalesce concat count cume_dist date datetime dense_rank
first_value floor format glob group_concat hex ifnull iif instr json json_array
json_array_length json_extract json_group_array json_group_object json_object
json_quote json_type json_valid julianday lag last_value lead length like likelihood
likely lower ltrim max min nth_value ntile nullif percent_rank printf quote rank
replace round row_number rtrim sign strftime substr substring sum time total trim
typeof unicode unixepoch unlikely upper zeroblob -> ->>
""".split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = {}
    for k, v in items:
        require(k not in result, f"duplicate key {k}")
        result[k] = v
    return result


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def read(path):
    return json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=unique)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def ledger_hash(output):
    # Object order can change with a new query plan. Array order and scalar types remain material.
    return digest(json.dumps(output, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf8"))


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fingerprint(value):
    # Node order is execution order. Include it in the revision.
    return digest(encode(value).encode("utf8"))


def write(path, value):
    """Never replace previous results. Publish only a complete JSON document."""
    path = Path(path)
    content = (encode(value) + "\n").encode("utf8")
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        tmp = Path(folder) / "result"
        tmp.write_bytes(content)
        os.link(tmp, path)


def names(seq):
    return isinstance(seq, list) and all(isinstance(x, str) and x for x in seq)


def shape(obj, keys, required, where):
    require(isinstance(obj, dict), f"{where}: expected object")
    unknown, missing = set(obj) - set(keys.split()), set(required.split()) - set(obj)
    require(not unknown and not missing, f"{where}: unknown {sorted(unknown)}, missing {sorted(missing)}")


def text(s):
    return isinstance(s, str) and bool(s.strip())


def validate(spec):
    shape(spec, "scope domain evidence roles nodes outputs params limits checks metrics reconcile",
          "scope evidence nodes outputs", "model")
    require(text(spec["scope"]), "missing scope")
    for k in ("nodes", "outputs", "params", "evidence", "roles", "checks", "metrics"):
        require(isinstance(spec.get(k, {}), dict), f"{k}: object required")
    require(spec["nodes"] and spec["outputs"] and spec["evidence"], "empty model")
    require(names(spec.get("limits", [])), "limits must be a text list")
    ids = set()
    for section in ("roles", "nodes", "params", "checks"):
        for key, v in spec.get(section, {}).items():
            require(NAME.fullmatch(key) and key.lower() not in ids | {"start", "end", "month"}
                    and not key.lower().startswith("sqlite_"), f"{section}: invalid or reused ID {key}")
            ids.add(key.lower())
            if section == "params":
                require(type(v) in (str, int, float), f"{key}: non-null scalar required")
                continue
            if section == "roles":
                shape(v, "from to definition cite", "from to definition cite", key)
                require(text(v["from"]) and text(v["to"]), key + ": missing endpoint")
            else:
                shape(v, "sql definition cite key refs", "sql definition cite", key)
                require(re.match(r"(?i)^\s*(select|with)\b", v["sql"]), key + ": use one SELECT")
                require(names(v.get("refs", [])) and names(v.get("key", [])), key + ": refs/key must be arrays")
                if section == "checks":
                    require("key" not in v, key + ": checks must return no rows")
            require(text(v["definition"]) and names(v["cite"]) and v["cite"]
                    and set(v["cite"]) <= set(spec["evidence"]), f"{key}: definition and valid citations required")
    for k, info in spec.get("metrics", {}).items():
        require(k in spec["outputs"] and spec["outputs"][k] != "$month", f"unknown metric {k}")
        fields = "unit grain inclusions exclusions time_scope"
        shape(info, fields, fields, k)
        require(all(text(x) for x in info.values()), f"{k}: empty metric property")
    for k, v in spec["outputs"].items():
        require(text(k), "empty output key")
        if v == "$month":
            continue
        require(isinstance(v, dict) and v.get("from") in spec["nodes"], f"{k}: unknown output source")
    require(any(v != "$month" for v in spec["outputs"].values()), "no computed output")
    rules = spec.get("reconcile", {})
    require(isinstance(rules, dict), "reconcile: object required")
    for key, rule in rules.items():
        require(text(key) and key != "month" and names(rule) and len(rule) >= 2
                and rule[0] in ("sum", "count", "distinct", "one")
                and rule[1] in spec["outputs"] and spec["outputs"][rule[1]] != "$month",
                f"reconcile {key}: use [operation, output, ...path]")
    for k, v in spec["evidence"].items():
        require(text(k) and names(v) and len(v) == 2 and text(v[1]), f"{k}: use [file, exact quote]")


def identifier(name):
    return '"' + name.replace('"', '""') + '"'


def connection(path):
    uri = Path(path).resolve(strict=True).as_uri() + "?mode=ro"
    db = sqlite3.connect(uri, uri=True, cached_statements=0)
    db.execute("pragma trusted_schema=off")
    db.execute("pragma temp_store=memory")
    db.execute("begin")
    return db


def catalog(db):
    tables = {}
    for name, kind, sql in db.execute("select name,type,sql from main.sqlite_schema where type='table' order by name"):
        if name.lower().startswith("sqlite_") or re.match(r"(?i)CREATE\s+VIRTUAL", sql):
            continue
        cols = list(db.execute(f"pragma main.table_xinfo({identifier(name)})"))
        fk = list(db.execute(f"pragma main.foreign_key_list({identifier(name)})"))
        tables[name] = {"fields": {r[1]: r[2] for r in cols}, "key": [r[1] for r in sorted(cols, key=lambda x: x[5]) if r[5]],
                        "foreign_keys": [[r[0], r[1], r[3], r[2], r[4]] for r in fk],
                        "ddl_sha256": digest(sql.encode())}
    return tables


class Bindings(dict):
    def __init__(self, parameters):
        super().__init__(parameters)
        self.used = set()

    def __getitem__(self, key):
        self.used.add(key)
        return super().__getitem__(key)


def select(db, sql, catalog_, earlier, params):
    """Only the runner creates temp tables. Discover lineage at SQL compilation, not via regex."""
    physical, upstream = set(), set()
    bind = Bindings(params)

    def guard(code, table, column, schema, via):
        if code in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
            return sqlite3.SQLITE_OK
        if code == sqlite3.SQLITE_FUNCTION and column.lower() in FUNCTIONS:
            return sqlite3.SQLITE_OK
        if code == sqlite3.SQLITE_READ:
            if table in catalog_ and schema in ("main", None):
                physical.add("@" + table + ("." + column if column else ""))
                return sqlite3.SQLITE_OK
            if table in earlier and schema in ("temp", None):
                upstream.add(table)
                return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    stop = time.monotonic() + 45
    db.set_progress_handler(lambda: int(time.monotonic() > stop), 10000)
    db.set_authorizer(guard)
    try:
        cur = db.execute(sql, bind)
        columns = [x[0] for x in cur.description]
        require(all(text(c) for c in columns) and len({c.lower() for c in columns}) == len(columns),
                "give every result column a distinct name")
        rows = cur.fetchall()
        return columns, rows, sorted(physical | upstream | {":" + k for k in bind.used})
    finally:
        # Clearing the callback with None requires Python 3.11.
        db.set_authorizer(None if sys.version_info >= (3,11) else lambda *_: sqlite3.SQLITE_OK)
        db.set_progress_handler(None, 0)


def scalar(v):
    return v is None or type(v) in (int, float, str)


def validate_projection(s, cols, top=False):
    """Validate the entire projection even when a parent has no rows."""
    if isinstance(s, str):
        if s not in ("count", "rows"):
            op, _, col = s.partition(" ")
            if not col:
                op, col = "one", op
            require(col in cols and op in {"sum", "one", "set", "distinct", "min", "max", "list", "json"},
                    f"unknown reducer or column {s}")
    elif isinstance(s, list):
        require(names(s) and len(s) == len(set(s)) and set(s) <= set(cols), f"unknown or duplicate columns {s}")
    else:
        shape(s, ("from " if top else "") + "by fields value", "", "output")
        require(("fields" in s) != ("value" in s), "choose fields or value")
        require("by" not in s or s["by"] in cols, "unknown grouping column")
        if "fields" in s:
            require(isinstance(s["fields"], dict) and s["fields"], "missing fields")
            for child in s["fields"].values():
                validate_projection(child, cols)
        else:
            validate_projection(s["value"], cols)


def reduce_rows(rows, spec, cols, top=False):
    """Build objects at the declared grain. Reject ambiguous keys and sums with missing values."""
    if isinstance(spec, str):
        if spec == "count":
            return len(rows)
        if spec == "rows":
            return rows
        pair = spec.split(" ", 1)
        op, col = pair if len(pair) == 2 else ("one", pair[0])
        require(col in cols and op in {"sum", "one", "set", "distinct", "min", "max", "list", "json"},
                f"unknown reducer or column {spec}")
        values = [r[col] for r in rows]
        require(all(scalar(x) for x in values), f"{spec}: unsupported value")
        if op in ("one", "json"):
            require(len(values) == 1, f"{spec}: expected one row, got {len(values)}")
            return values[0] if op == "one" else json.loads(values[0], object_pairs_hook=unique)
        if op == "list":
            return values
        require(None not in values, f"{spec}: NULL in aggregate, resolve missing values explicitly")
        if op == "sum":
            require(all(type(x) in (int, float) for x in values), f"{spec}: non-numeric")
            return sum(values)
        return {"set": lambda: sorted(set(values)), "distinct": lambda: len(set(values)),
                "min": lambda: min(values), "max": lambda: max(values)}[op]()
    if isinstance(spec, list):
        require(names(spec) and len(set(spec)) == len(spec), "expected distinct columns")
        require(len(rows) == 1 and set(spec) <= set(cols), f"{spec}: unknown columns or non-unique row")
        return {key: rows[0][key] for key in spec}
    shape(spec, ("from " if top else "") + "by fields value", "", "output")
    require(("fields" in spec) != ("value" in spec), "choose fields or value")
    def group(part):
        if "value" in spec:
            return reduce_rows(part, spec["value"], cols)
        require(isinstance(spec["fields"], dict) and spec["fields"], "fields must be populated")
        return {k: reduce_rows(part, sub, cols) for k, sub in spec["fields"].items()}
    if "by" not in spec:
        return group(rows)
    key = spec["by"]
    require(key in cols, f"unknown grouping column {key}")
    parts = collections.defaultdict(list)
    for row in rows:
        require(type(row[key]) in (int, str) and str(row[key]) != "", f"{key}: missing ID")
        parts[row[key]].append(row)
    return unique((str(k), group(v)) for k, v in parts.items())


def compute(db, spec, month, *, reuse=None, reused=None):
    require(MONTH.fullmatch(month), "month: YYYY-MM required")
    start = datetime.date.fromisoformat(month + "-01")
    end = (start.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    params = dict(spec.get("params", {}), month=month, start=start.isoformat(), end=end.isoformat())
    tables = catalog(db)
    graph, outputs, data, touched = {}, {}, {}, set()
    for k, item in spec.get("roles", {}).items():
        for endpoint in (item["from"], item["to"]):
            table, _, col = endpoint.partition(".")
            require(table in tables and (not col or col in tables[table]["fields"]), f"{k}: invalid endpoint {endpoint}")
            touched.add(table)
        graph[k] = ["@" + item[x] for x in ("from", "to")]
    for section in ("nodes", "checks"):
        pending = collections.deque(spec.get(section, {}).items())
        failures = 0
        while pending:
            k, obj = pending.popleft()
            try:
                require(k.lower() not in {s.lower() for s in tables}, f"table name collision {k}")
                extra = obj.get("refs", [])
                try:
                    if set(extra) - set(graph):
                        raise sqlite3.OperationalError("missing role or stage: " + str(sorted(set(extra) - set(graph))))
                    cached = reuse.get(k) if reuse and section == "nodes" else None
                    if cached:
                        # Reuse is local to one read transaction, same period and unchanged ancestors.
                        (cols, records), refs = cached
                        if not {r for r in refs if not r.startswith(("@", ":"))} <= graph.keys():
                            raise sqlite3.OperationalError("missing role or stage: cached upstream")
                        rows = [tuple(row[c] for c in cols) for row in records]
                        reused.append(k)
                    else:
                        cols, rows, refs = select(db, obj["sql"], tables, data, params)
                except sqlite3.OperationalError as exc:
                    if str(exc).startswith(("no such table:", "missing role or stage:")) and failures < len(pending):
                        pending.append((k, obj))
                        failures += 1
                        continue
                    raise
                failures = 0
                require(set(extra) <= set(graph), "refs must point to earlier nodes or roles")
                graph[k] = sorted(set(refs + extra))
                touched.update(x[1:].split(".", 1)[0] for x in refs if x.startswith("@"))
                if section == "checks":
                    require(not rows, f"regression failed, {len(rows)} row(s), first: {str(rows[:1])[:200]}")
                    continue
                key = obj.get("key", [])
                if key:
                    require(set(key) <= set(cols), f"unknown key {key}")
                    positions = [cols.index(c) for c in key]
                    seen = {tuple(row[i] for i in positions) for row in rows}
                    require(len(seen) == len(rows) and all(None not in r for r in seen), f"duplicate or NULL key {key}")
                data[k] = (cols, [dict(zip(cols, row)) for row in rows])
                db.execute(f"CREATE TEMP TABLE {identifier(k)} ({','.join(map(identifier, cols))})")
                db.executemany(f"INSERT INTO temp.{identifier(k)} VALUES ({','.join('?' for _ in cols)})", rows)
            except (TypeError, ValueError, sqlite3.Error) as e:
                raise ValueError(f"{month} / {k}: {e}") from e
    for k, rule in spec["outputs"].items():
        if rule == "$month":
            outputs[k] = month
            graph["/" + k] = [":month"]
        else:
            cols, rows = data[rule["from"]]
            graph["/" + k] = [rule["from"]]
            try:
                validate_projection(rule, cols, True)
                outputs[k] = reduce_rows(rows, rule, cols, True)
            except (TypeError, ValueError, KeyError) as e:
                raise ValueError(f"{month} / output {k}: {e}") from e
    unused = {":" + k for k in spec.get("params", {})} - {r for refs in graph.values() for r in refs}
    require(not unused, f"unbound parameters: {sorted(unused)}")
    return outputs, graph, {t: tables[t] for t in sorted(touched)}, data


def execute(path, spec, month, baseline=None):
    db = connection(path)
    try:
        result = compute(db, spec, month)
        if baseline:
            require(result[1] == baseline["dependencies"], f"{month}: dependency drift. Review the bindings")
            require(result[2] == baseline["entities"], f"{month}: schema changed. Review affected tables")
        encode(result[0])
        return result
    finally:
        db.close()


def evidence(spec, base, old=None):
    """Pin exact local source bytes. Only explicit inputs to build/correct are opened."""
    pinned = {}
    for tag, (name, quote) in spec["evidence"].items():
        if old and tag in old["spec"]["evidence"]:
            require([name, quote] == old["spec"]["evidence"][tag], f"{tag}: retain old citations and add a new ID")
            pinned[tag] = old["sources"][tag]
            continue
        path = (base / name).resolve(strict=True)
        blob = path.read_bytes()
        body = blob.decode("utf-8-sig")
        require(body.count(quote) == 1, f"{tag}: quote must occur once in {path.name}")
        pinned[tag] = {"file": path.name, "sha256": digest(blob), "line": 1 + body[:body.index(quote)].count("\n")}
        spec["evidence"][tag][0] = path.name
    same = {}
    for v in pinned.values():
        require(same.setdefault(v["file"], v["sha256"]) == v["sha256"], "use distinct source filenames")
    return pinned


def load_model(path):
    model = read(path)
    revision = model.pop("revision")
    require(model["engine"] == ENGINE and revision == fingerprint(model), "model revision mismatch, reopen original")
    model["revision"] = revision
    validate(model["spec"])
    return model


def expand(graph, roots):
    result, stack = {}, list(roots)
    while stack:
        key = stack.pop()
        if key not in result:
            result[key] = graph.get(key, [])
            stack.extend(result[key])
    return result


def impact(before, after):
    def index(bundle):
        spec = bundle["spec"]
        entries = {}
        for k in ("roles", "nodes", "checks"):
            entries.update(spec.get(k, {}))
        entries.update({"/" + k: [v, spec.get("metrics", {}).get(k)] for k, v in spec["outputs"].items()})
        entries.update({":" + k: v for k, v in spec.get("params", {}).items()})
        return entries
    a, b = index(before), index(after)
    direct = sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))
    reverse = collections.defaultdict(set)
    for model in (before, after):
        for aid, inputs in model["dependencies"].items():
            for source in inputs:
                reverse[source].add(aid)
    paths = {k: [k] for k in direct}
    queue = collections.deque(direct)
    while queue:
        k = queue.popleft()
        for target in sorted(reverse[k] - paths.keys()):
            paths[target] = paths[k] + [target]
            queue.append(target)
    # Keep reviewed scope separate from changes to individual expressions.
    context = {k: {"before": before["spec"].get(k), "after": after["spec"].get(k)}
               for k in ("scope", "limits") if before["spec"].get(k) != after["spec"].get(k)}
    return {"direct": direct, "paths": paths, "affected_outputs": sorted(k[1:] for k in paths if k.startswith("/")),
            "context_changes": context}


def delta(a, b, path=()):
    if type(a) is type(b) is dict:
        for k in sorted(a.keys() | b.keys()):
            if k not in a or k not in b:
                yield {"path": path + (k,), **({"before": a[k]} if k in a else {"after": b[k]})}
            else:
                yield from delta(a[k], b[k], path + (k,))
    elif type(a) is not type(b) or encode(a) != encode(b):
        yield {"path": path, "before": a, "after": b}


def at(record, path):
    for k in path:
        require(isinstance(record, dict) and k in record, f"missing assertion path {path}")
        record = record[k]
    return record


def regression(old, current, allow, expect, affected):
    require(isinstance(allow, list) and names(allow) and set(allow) <= set(affected),
            f"allow must be a subset of impacted outputs {affected}")
    changes = list(delta(old, current))
    unexpected = sorted({x["path"][0] for x in changes} - set(allow))
    require(not unexpected, f"protected output changed: {unexpected}")
    require(isinstance(expect, list), "expect must be an array")
    proved = []
    for test in expect:
        require(isinstance(test, list) and len(test) == 2 and names(test[0]) and test[0], f"expected [path,value]: {test}")
        path, target = test
        value = at(current, path)
        require(not list(delta(value, target)), f"unexpected result at {path}, got {str(value)[:120]}")
        try:
            previous = at(old, path)
            distinguishes = bool(list(delta(previous, target)))
        except ValueError:
            distinguishes = True
        proved.append(distinguishes)
    return changes, proved


def trace(model, ids):
    spec = model["spec"]
    graph = model["dependencies"]
    require(set(ids) <= set(graph), f"unknown ID, choose from {list(graph)}")
    deps = expand(graph, ids)
    rules = {k: v for group in ("nodes", "roles", "checks") for k, v in spec.get(group, {}).items() if k in deps}
    tags = sorted({t for r in rules.values() for t in r["cite"]})
    return {"revision": model["revision"], "scope": spec["scope"], "limits": spec.get("limits", []),
            "dependencies": {k: v for k, v in deps.items() if v}, "rules": rules,
            "params": {k: v for k, v in spec.get("params", {}).items() if ":" + k in deps},
            "outputs": {k: v for k, v in spec["outputs"].items() if "/" + k in deps},
            "metrics": {k: v for k, v in spec.get("metrics", {}).items() if "/" + k in deps},
            "evidence": {t: dict(model["sources"][t], quote=spec["evidence"][t][1]) for t in tags}}


def notes(model):
    """Project the exact reviewed graph into existing capture notes for a DDL-seeded project."""
    spec = model["spec"]
    graph = model["dependencies"]
    assets = {}
    physical = {"@" + table for table in model["entities"]}
    for k, refs in graph.items():
        physical.update(r for r in refs if r.startswith("@"))
        if k.startswith("/"):
            continue
        if k in spec.get("roles", {}):
            v = spec["roles"][k]
            assets[k] = {"kind": "relation", "name": k, "definition": v["definition"], "cite": v["cite"],
                         "from": "@" + v["from"], "to": "@" + v["to"]}
            continue
        v = spec["nodes"][k] if k in spec["nodes"] else spec["checks"][k]
        assets[k] = {"kind": "rule", "name": k, "definition": v["definition"], "cite": v["cite"],
                     "refs": [r for r in refs if not r.startswith(":")],
                     "properties": {"condition": spec["scope"], "requirement": v["definition"],
                                    "execution": {"engine": ENGINE, "sql": v["sql"], "key": v.get("key", []),
                                                  "params": {p: val for p, val in spec.get("params", {}).items()
                                                             if ":" + p in refs}, "check": k in spec.get("checks", {})}}}
    for name, cfg in spec["outputs"].items():
        if cfg == "$month":
            continue
        rid = cfg["from"]
        mid = "output_" + name
        require(mid not in assets, f"reserved output ID {mid}")
        info = spec.get("metrics", {}).get(name)
        wording = assets[rid]["definition"]
        properties = info or {"condition": spec["scope"], "requirement": wording}
        assets[mid] = {"kind": "metric" if info else "rule", "name": name, "definition": wording,
                       "refs": [rid], "cite": assets[rid]["cite"], "properties": {
                           "execution": {"engine": ENGINE, "projection": cfg, "revision": model["revision"]},
                           **properties, **({"scope_limits": spec["limits"]} if spec.get("limits") else {})}}
    return {"scope": spec["scope"], "domain": spec.get("domain", spec["scope"]), "physical": sorted(physical),
            "assets": assets, "evidence": {k: {"source": f, "quote": q} for k, (f, q) in spec["evidence"].items()}}


def bind(spec, path, months, old, checks):
    validate(spec)
    sources = evidence(spec, path.parent, old)
    model = {"engine": ENGINE, "spec": spec, "sources": sources, "months": months,
             "parent": old["revision"] if old else None}
    result, audit, passed, evidence_changed = {}, {}, [], {}
    history = getattr(checks, "history", {})
    correcting = old and checks.tests is not None
    db = connection(checks.db)
    try:
        for month in months:
            # Separate temp schemas, shared SQLite read transaction for old and new.
            def run(s, expected):
                db.execute("savepoint snapshot")
                try:
                    output, graph, tables, _ = compute(db, s, month)
                    require(graph == expected.setdefault("dependencies", graph), "rule lineage changed")
                    require(tables == expected.setdefault("entities", tables), "schema drift")
                    return output
                finally:
                    db.execute("rollback to snapshot")
                    db.execute("release snapshot")
            output = run(spec, model)
            result[month] = output
            if old and not correcting:
                require(model["dependencies"] == old["dependencies"] and model["entities"] == old["entities"],
                        f"{month}: schema or dependency drift, review bindings")
            old_output = run(old["spec"], old) if correcting else output
            if month in history:
                require(ledger_hash(old_output) == history[month],
                        f"{month}: history drift under previous rules, reconcile source snapshot before continuing")
            if correcting:
                info = impact(old, model)
                test = checks.tests[month]
                shape(test, "allow expect", "allow", month)
                changes, proofs = regression(old_output, output, test["allow"], test.get("expect", []),
                                             info["affected_outputs"])
                passed.extend(proofs)
                evidence_changed[month] = changes
                audit[month] = {"differences": len(changes), "changed": sorted({x["path"][0] for x in changes}),
                                "discriminating": sum(proofs), "stable": len(proofs) - sum(proofs),
                                "before": fingerprint(old_output), "after": fingerprint(output)}
        if correcting:
            require(True in passed and False in passed, "supply one discriminating expected value and one stable control")
        if spec.get("reconcile"):
            controls = copy.deepcopy(old.get("controls", {}) if old else {})
            if getattr(checks, "control", None):
                control = read(checks.control)
                month = getattr(checks, "month", None) or max(months)
                require(isinstance(control, dict) and control.get("month") == month and month not in controls,
                        f"expected a new independent control for {month}")
                controls[month] = control
            require(set(controls) == set(months), "missing external control. Build one month with --control, then cycle")
            model["controls"] = controls
            for month, control in controls.items():
                reconcile(spec, result[month], control, month)
        else:
            require(not getattr(checks, "control", None), "--control requires model.reconcile bindings")
        model["revision"] = fingerprint(model)
        record = {"revision": model["revision"], "parent": model["parent"], "checks": sorted(spec.get("checks", {})),
                  "months": months, "changed": audit, "impact": impact(old, model) if old else {},
                  "verified_business_truth": False}
        return model, result, record, evidence_changed
    finally:
        db.close()


def amend(old, patch):
    shape(patch, "base evidence nodes roles checks outputs params limits tests metrics scope", "base tests evidence", "correction")
    require(patch["base"] == old["revision"], "stale correction, check current revision")
    spec = copy.deepcopy(old["spec"])
    added = patch["evidence"]
    require(isinstance(added, dict) and added and not set(added) & spec["evidence"].keys(), "use new evidence IDs")
    spec["evidence"].update(added)
    for group in ("roles", "nodes", "checks", "outputs", "params", "metrics"):
        changes = patch.get(group, {})
        require(isinstance(changes, dict), f"{group}: supply a mapping")
        collection = spec.setdefault(group, {})
        for name, value in changes.items():
            if value is None:
                require(name in collection, f"{group}: unknown ID {name}")
                del collection[name]
            elif group in ("nodes", "roles", "checks") and name in collection:
                require(isinstance(value, dict), name)
                collection[name].update(value)
            else:
                collection[name] = value
    # One parameter correction carries its provenance to the rules that actually used it.
    touched = {":" + k for k in patch.get("params", {})}
    for k, refs in old["dependencies"].items():
        if touched.intersection(refs):
            for group in ("nodes", "checks"):
                if k in spec[group]:
                    item = spec[group][k]
                    item["cite"] = list(dict.fromkeys([*item["cite"], *added]))
    for field in ("limits", "scope"):
        if field in patch:
            spec[field] = patch[field]
    require(set(added) <= {k for key in ("nodes", "roles", "checks") for v in spec[key].values() for k in v["cite"]},
            "cite correction evidence from an amended rule or role")
    return spec


def reconcile(spec, output, control, month):
    """Compare declared output paths to an independent close, never to a previous calculation."""
    rules = spec["reconcile"]
    require(control.get("month") == month and set(control) == {"month", *rules},
            f"{month}: supplied controls must match {sorted(rules)}")
    for name, (op, *path) in rules.items():
        values = [output]
        for key in path:
            level = []
            for obj in values:
                require(isinstance(obj, dict) and (key == "*" or key in obj),
                        f"{month}: missing reconciliation path {name} at {key}")
                if key == "*":
                    level.extend(obj.values())
                else:
                    level.append(obj[key])
            values = level
        if op == "count":
            actual = len(values)
        elif op == "distinct":
            require(all(type(v) in (str, int) for v in values), f"{name}: non-ID or missing value")
            actual = len(set(values))
        elif op == "sum":
            require(all(type(v) is int for v in values), f"{name}: sum requires integers")
            actual = sum(values)
        else:
            require(len(values) == 1 and type(values[0]) in (int, str), f"{name}: expected one integer or string")
            actual = values[0]
        require(type(actual) is type(control[name]) and actual == control[name],
                f"{month}: independent control mismatch for {name}, calculated {actual!r}, inspect source and grain")


def receipt_data(path, model):
    root = path.parent
    receipt = read(root / "verification.json")
    checks = receipt["results"]
    require(receipt["revision"] == model["revision"] and receipt["months"] == model["months"]
            and set(checks) == set(model["months"]) and receipt["runner_sha256"] == file_hash(root / "run.py"),
            "prior receipt, model, months or runner mismatch, reopen original")
    receipt["ledger"] = {}
    for m, expected in checks.items():
        require(MONTH.fullmatch(m), "invalid month in prior receipt")
        actual = read(root / (m + ".json"))
        require(fingerprint(actual) == expected, m + ": previous result mismatch")
        receipt["ledger"][m] = ledger_hash(actual)
    return receipt


def brief(model, ids):
    spec = model["spec"]
    result = {"revision": model["revision"], "months": model["months"],
              "scope": spec["scope"], "limits": spec.get("limits", []),
              "reconcile": spec.get("reconcile", {}), "params": spec.get("params", {})}
    rules = {k: v for s in ("roles", "nodes", "checks") for k, v in spec.get(s, {}).items()}
    if ids:
        require(set(ids) <= set(rules), f"choose rule IDs from {list(rules)}")
        result["rules"] = {i: rules[i] for i in ids}
        result["quotes"] = {k: spec["evidence"][k] for i in ids for k in rules[i]["cite"]}
    else:
        result.update(rules={k: v["definition"] for k, v in rules.items()},
                      outputs={k: v if isinstance(v, str) else v["from"] for k, v in spec["outputs"].items()})
    return result


def handoff(model, staged):
    doc = brief(model, [])
    cmd = "python run.py cycle --db SNAPSHOT.db --month YYYY-MM --dest NEXT"
    if doc["reconcile"]:
        cmd += " --control CONTROL.json"
    lines = ["# 继续月结", "", doc["scope"], "覆盖月份 " + ", ".join(doc["months"]),
             "当前修订 " + doc["revision"], *doc["limits"], "",
             "检查可信来源、授权和新快照范围。从本目录运行，替换大写参数。", "",
             "    " + cmd + " --confirm", "",
             "快照须覆盖旧月。省略 --confirm 预演。原目录保留，不清空旧版。",
             "更正时同一命令加 --file PATCH.json，未放行的历史月全部保护。",
             "用 python run.py brief 规则ID 查指定定义和引文，trace /输出名 查上游。",
             "核验记录见 verification.json。勾稽与历史复算不能替代业务确认。", "",
             "## 规则索引", ""]
    lines += ["- " + k + "　" + v.replace("\n", " ") for k, v in doc["rules"].items()]
    lines += ["", "## 勾稽项", "", encode(doc["reconcile"])]
    (staged / "接手.md").write_text("\n".join(lines) + "\n", encoding="utf8")


def publish(args):
    root = args.dest.resolve()
    require(not root.exists(), f"{root} exists. Choose a fresh output directory")
    path = args.file.resolve(strict=True) if args.file else args.model
    task = read(path) if args.file else None
    old = None
    if args.command == "build":
        spec, months = task, args.months
    else:
        old = load_model(args.model)
        spec = amend(old, task) if args.file else copy.deepcopy(old["spec"])
        args.tests = task["tests"] if args.file else None
        if args.file:
            require(isinstance(args.tests, dict) and args.tests, "tests keyed by month required")
        if args.command == "cycle":
            last = datetime.date.fromisoformat(max(old["months"]) + "-01")
            following = (last.replace(day=28) + datetime.timedelta(days=4)).isoformat()[:7]
            require(args.month == following, "next expected month: " + following)
            months = sorted(old["months"] + [args.month])
            require(set(args.tests or {}) <= set(months), "correction outside cycle months")
            args.history = receipt_data(args.model, old)["ledger"]
        else:
            months = sorted(set(old["months"]) | set(args.tests))
        if args.file:
            for m in months:
                args.tests.setdefault(m, {"allow": []})
    require(months and all(MONTH.fullmatch(x) for x in months) and len(set(months)) == len(months), "invalid months")
    db_hash = file_hash(args.db)
    model, outputs, record, changes = bind(spec, path, months, old, args)
    require(file_hash(args.db) == db_hash, "input changed during evaluation, use a frozen copy")
    if args.command == "cycle":
        record["history_matched"] = sorted(args.history)
    if model.get("controls"):
        record["reconciled"] = model["controls"]
    if args.confirm:
        root.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
            staged = Path(tmp) / "delivery"
            staged.mkdir()
            write(staged / "model.json", model)
            write(staged / "verification.json", dict(record, db_sha256=db_hash,
                                                       results={m: fingerprint(v) for m, v in outputs.items()},
                                                       runner_sha256=digest(Path(__file__).read_bytes())))
            handoff(model, staged)
            if old and args.file:
                write(staged / "changes.json", changes)
                write(staged / "regression.json", task["tests"])
            shutil.copyfile(__file__, staged / "run.py")
            for m, output in outputs.items():
                write(staged / (m + ".json"), output)
            require(not root.exists(), "destination exists")
            staged.rename(root)
    if args.command == "cycle":
        return dict(revision=model["revision"], published=bool(args.confirm), months=months,
                    history_matched=record["history_matched"], checks=record["checks"],
                    control=model.get("controls", {}).get(args.month),
                    affected=record["impact"]["affected_outputs"],
                    changes={m: x["differences"] for m, x in record["changed"].items()},
                    verified_business_truth=False)
    return dict(record, published=bool(args.confirm))


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0].startswith("--") and args[0] != "--help":
        args.insert(0, "run")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(required=True, dest="command")
    for key in ("build", "correct", "cycle", "run", "brief", "trace", "info", "notes", "verify"):
        sub = commands.add_parser(key, allow_abbrev=False)
        if key != "build":
            sub.add_argument("--model", type=Path, default=ROOT / "model.json")
        if key in ("build", "correct", "cycle", "run", "verify"):
            sub.add_argument("--db", type=Path, required=True)
        if key in ("build", "correct", "cycle"):
            sub.add_argument("--file", type=Path, required=key != "cycle")
            sub.add_argument("--control", type=Path)
            sub.add_argument("--dest", type=Path, required=True)
            sub.add_argument("--confirm", action="store_true", help="publish only with explicit authorization")
        if key == "build":
            sub.add_argument("--months", nargs="+", required=True)
        if key in ("notes", "run"):
            sub.add_argument("--out", type=Path, required=True)
        if key in ("run", "cycle"):
            sub.add_argument("--month", required=True)
        if key == "brief":
            sub.add_argument("ids", nargs="*")
        if key == "trace":
            sub.add_argument("ids", nargs="+")
    cmd = parser.parse_args(args)
    try:
        if cmd.command in ("build", "correct", "cycle"):
            result = publish(cmd)
        else:
            model = load_model(cmd.model)
            spec = model["spec"]
            result = {"revision": model["revision"]}
            if cmd.command == "brief":
                result = brief(model, cmd.ids)
            elif cmd.command == "trace":
                result = trace(model, cmd.ids)
            elif cmd.command == "info":
                result.update(scope=spec["scope"], limits=spec.get("limits", []), roles=list(spec.get("roles", {})),
                              nodes=list(spec["nodes"]), outputs=list(spec["outputs"]), checks=list(spec.get("checks", {})))
            elif cmd.command == "verify":
                directory = cmd.model.parent
                receipt = receipt_data(cmd.model, model)
                require(model["revision"] == receipt["revision"] and file_hash(cmd.db) == receipt["db_sha256"]
                        and receipt["runner_sha256"] == file_hash(__file__), "runner/model/data mismatch, use original snapshot")
                for m in receipt["months"]:
                    actual = execute(cmd.db, spec, m, model)[0]
                    if spec.get("reconcile"):
                        reconcile(spec, actual, model["controls"][m], m)
                    expected = read(directory / (m + ".json"))
                    require(fingerprint(actual) == fingerprint(expected) == receipt["results"][m], m + ": result mismatch")
                result["reproduced"] = receipt["months"]
                result["verified_business_truth"] = False
            elif cmd.command == "notes":
                write(cmd.out, notes(model))
            else:
                out = execute(cmd.db, spec, cmd.month, model)[0]
                if spec.get("reconcile"):
                    control = model.get("controls", {}).get(cmd.month)
                    require(control is not None, "missing independent control, use cycle --control for a new month")
                    reconcile(spec, out, control, cmd.month)
                write(cmd.out, out)
                result.update(month=cmd.month, checks=list(spec.get("checks", {})), output_sha256=digest(cmd.out.read_bytes()))
        print(encode(result))
        return 0
    except (ValueError, OSError, KeyError, TypeError, AttributeError, sqlite3.Error, OverflowError, IndexError) as exc:
        print(encode({"ok": False, "error": str(exc)[:500]}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    raise SystemExit(main())
