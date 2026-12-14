#!/usr/bin/env python3
"""Portable deterministic tripwires. Each check is named; exit 1 on any FAIL.

Config JSON: {"checks":[
 {"name":"scene-fresh","type":"file_age","path":"scene.md","max_age_s":300},
 {"name":"fold-whole","type":"json_field","path":"fold.json","field":"overall","equals":"whole"},
 {"name":"counts-agree","type":"count_agreement","a":"diag.json","b":"ledger.json"},
 {"name":"ledger-subjects-agent-only","type":"ledger_subjects","path":"ledger.jsonl"},
 {"name":"no-person-prediction-wording","type":"no_pattern","path":"ledger.md",
  "pattern":"(?i)predict(s|ion)? (that )?(she|he|they|the person) will"},
 {"name":"card-exists","type":"file_exists","path":"person-card.md"}]}
Paths relative to config. Usage: tripwires.py --config t.json | --selftest

The prohibition on predicting people is enforced in the ledger SCHEMA,
not by wording: every ledger entry must declare a structured subject
whose kind is agent/self/system/component (JSONL/JSON entries carry
"subject":{"kind":"agent"} or "subject_kind":"agent"; a markdown
ledger carries a Subject column with such a value in every row). An
entry with no subject, or a person/human subject, FAILS. The wording
pattern check (no_pattern) is retained only as a secondary net.
Schema enforcement cannot catch a mislabelled subject -- an entry
about a person filed as "agent" passes the schema -- so semantic
review of the ledger remains required; this check makes the subject
explicit and auditable, it does not replace reading it.
"""
import argparse, json, re, sys, tempfile
from datetime import datetime, timezone
from pathlib import Path

ALLOWED_SUBJECT_KINDS = ("agent", "self", "system", "component", "process")


def _subject_kind(entry):
    if not isinstance(entry, dict):
        return None
    subject = entry.get("subject")
    if isinstance(subject, dict):
        kind = subject.get("kind") or subject.get("type")
    elif isinstance(subject, str):
        kind = subject
    else:
        kind = entry.get("subject_kind") or entry.get("subject_type")
    return kind.strip().lower() if isinstance(kind, str) else None


def check_ledger_subjects(path):
    """Return (ok, detail). Every entry must declare an allowed subject."""
    text = Path(path).read_text()
    suffix = Path(path).suffix.lower()
    problems = []
    if suffix in (".jsonl", ".ndjson") or (
            suffix not in (".md", ".markdown", ".json")
            and text.lstrip().startswith("{")):
        entries = [json.loads(l) for l in text.splitlines() if l.strip()]
        labelled = list(enumerate(entries, 1))
    elif suffix == ".json":
        data = json.loads(text)
        entries = data.get("entries", data) if isinstance(data, dict) else data
        if not isinstance(entries, list):
            return False, "ledger JSON must be a list or {\"entries\": [...]}"
        labelled = list(enumerate(entries, 1))
    else:  # markdown table with a Subject column
        rows = [l.strip() for l in text.splitlines()
                if l.strip().startswith("|")]
        if not rows:
            return False, "no ledger table found; subject schema unenforceable"
        header = [c.strip().lower() for c in rows[0].strip("|").split("|")]
        if not any("subject" in h for h in header):
            return False, "ledger table has no Subject column; " \
                          "subject schema unenforceable"
        col = next(i for i, h in enumerate(header) if "subject" in h)
        labelled = []
        for row in rows[1:]:
            cells = [c.strip() for c in row.strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):
                continue  # separator row
            if not any(cells):
                continue
            kind = cells[col].strip().lower() if col < len(cells) else ""
            labelled.append((len(labelled) + 1,
                             {"subject_kind": kind or None}))
    if not labelled:
        return False, "ledger has no entries to check"
    for n, entry in labelled:
        kind = _subject_kind(entry)
        if kind is None:
            problems.append(f"entry {n}: no structured subject")
        elif kind not in ALLOWED_SUBJECT_KINDS:
            problems.append(f"entry {n}: subject kind {kind!r} is not "
                            f"one of {', '.join(ALLOWED_SUBJECT_KINDS)}")
    if problems:
        return False, "; ".join(problems)
    return True, (f"{len(labelled)} entr{'y' if len(labelled) == 1 else 'ies'}"
                  ", all subjects agent/self/system/component "
                  "(semantic review still required)")


def run(config_path):
    cfg_p = Path(config_path)
    cfg = json.loads(cfg_p.read_text())
    base = cfg_p.parent
    results = []
    for c in cfg["checks"]:
        ok, detail = False, ""
        try:
            t = c["type"]
            p = base / c.get("path", "")
            if t == "file_exists":
                ok = p.exists()
                detail = str(p)
            elif t == "file_age":
                age = datetime.now(timezone.utc).timestamp() - p.stat().st_mtime
                ok = age <= c["max_age_s"]
                detail = f"age {age:.0f}s <= {c['max_age_s']}s"
            elif t == "json_field":
                val = json.loads(p.read_text())
                for k in c["field"].split("."):
                    val = val[k]
                ok = val == c["equals"]
                detail = f"{c['field']}={val!r}"
            elif t == "count_agreement":
                a = json.loads((base / c["a"]).read_text())
                b = json.loads((base / c["b"]).read_text())
                ok = a == b
                detail = f"{a} vs {b}"
            elif t == "ledger_subjects":
                ok, detail = check_ledger_subjects(p)
            elif t == "no_pattern":
                hits = re.findall(c["pattern"], p.read_text())
                ok = not hits
                detail = f"{len(hits)} forbidden match(es) (secondary " \
                         "wording check; schema check is primary)"
            else:
                detail = f"unknown check type {t}"
        except Exception as e:
            detail = f"error: {e}"
        results.append({"name": c["name"], "pass": bool(ok), "detail": detail})
    return results


def selftest():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "scene.md").write_text("synthetic")
        (d / "fold.json").write_text(json.dumps({"overall": "whole"}))
        (d / "ledger.md").write_text(
            "| # | Subject | Prediction (agent) |\n"
            "|---|---------|--------------------|\n"
            "| 1 | agent | I will finish the synthetic review. |\n")
        (d / "ledger.jsonl").write_text("\n".join(json.dumps(e) for e in [
            {"subject": {"kind": "agent"}, "claim": "synthetic"},
            {"subject_kind": "system", "claim": "synthetic"}]))
        (d / "bad-ledger.jsonl").write_text("\n".join(json.dumps(e) for e in [
            {"subject": {"kind": "agent"}, "claim": "synthetic"},
            {"subject": {"kind": "person"}, "claim": "synthetic"},
            {"claim": "synthetic, no subject declared"}]))
        (d / "t.json").write_text(json.dumps({"checks": [
            {"name": "scene-fresh", "type": "file_age", "path": "scene.md",
             "max_age_s": 99999},
            {"name": "fold-whole", "type": "json_field", "path": "fold.json",
             "field": "overall", "equals": "whole"},
            {"name": "ledger-subjects-md", "type": "ledger_subjects",
             "path": "ledger.md"},
            {"name": "ledger-subjects-jsonl", "type": "ledger_subjects",
             "path": "ledger.jsonl"},
            {"name": "ledger-subjects-bad", "type": "ledger_subjects",
             "path": "bad-ledger.jsonl"},
            {"name": "no-person-prediction", "type": "no_pattern",
             "path": "ledger.md",
             "pattern": r"(?i)predict(s|ion)? (that )?(she|he|they|the person) will"},
            {"name": "missing-fails", "type": "file_exists",
             "path": "nope.md"}]}))
        r = run(d / "t.json")
        assert [x["pass"] for x in r] == [True, True, True, True, False,
                                          True, False], r
        assert "person" in r[4]["detail"] and "no structured subject" \
            in r[4]["detail"]
    print("tripwires selftest PASS")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if not a.config:
        ap.error("--config required (or --selftest)")
    res = run(a.config)
    for r in res:
        print(f"{'PASS' if r['pass'] else 'FAIL'}  {r['name']} — {r['detail']}")
    print(f"{sum(r['pass'] for r in res)}/{len(res)} tripwires pass")
    sys.exit(0 if all(r["pass"] for r in res) else 1)
