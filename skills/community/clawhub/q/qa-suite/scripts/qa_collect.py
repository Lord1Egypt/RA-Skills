#!/usr/bin/env python3
"""qa_collect.py - build the QA report from real runner output (never hand-written).

Inputs:
  --plan PLAN.json   the agent's test plan (judgment): planned tests, their type,
                     category and failure severity, the coverage matrix, recommendations
  --junit FILE       JUnit XML from any runner (pytest --junitxml, jest-junit,
                     playwright junit reporter, go-junit-report, ...); repeatable
  --go-json FILE     `go test -json` output; repeatable

Every count (planned/executed/passed/failed/skipped), failure message and
screenshot comes from parsing those files. Screenshots are taken from
``[[ATTACHMENT|path]]`` markers in a test case's system-out/system-err.
The report carries ``generated_by``; validate_qa_gate.py rejects reports
without it. The gate verdict is computed here and a ``qa-report`` record is
appended to the Shipmate data log (the work item log when --wi or
$SHIPMATE_WORK_ITEM is set).

Plan format:
  {"task": "...", "scope": "...",
   "tests": [{"id": "test_login", "match": "optional substring of classname::name",
              "type": "e2e", "category": "Happy Path", "severity": "P1"}],
   "coverage_matrix": [{"category": "...", "element": "...", "status": "covered|na|skipped", "reason": "..."}],
   "recommendations": ["..."]}

Usage:
  python3 scripts/qa_collect.py --plan plan.json --junit results.xml --out qa_report.json [--markdown qa_report.md]

Exit codes follow validate_qa_gate.py: 0 PASSED, 1 BLOCKED, 2 CONDITIONAL_PASS, 3 MALFORMED
(also used for unreadable inputs), 4 data directory not writable.
"""

import argparse
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shipmate_record as rec  # noqa: E402
from validate_qa_gate import validate_qa_payload  # noqa: E402

PRODUCER = "qa-suite/scripts/qa_collect.py"
SEVERITIES = ("P0", "P1", "P2", "P3")
ATTACHMENT = re.compile(r"\[\[ATTACHMENT\|([^\]]+)\]\]")
EXIT = {"PASSED": 0, "BLOCKED": 1, "CONDITIONAL_PASS": 2, "MALFORMED": 3}


class InputError(Exception):
    pass


def load_plan(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            plan = json.load(handle)
    except (OSError, ValueError) as error:
        raise InputError("cannot read plan %s: %s" % (path, error))
    errors = []
    tests = plan.get("tests") if isinstance(plan, dict) else None
    if not isinstance(tests, list) or not tests:
        errors.append("plan.tests must be a non-empty list")
        tests = []
    seen = set()
    for index, test in enumerate(tests):
        label = "plan.tests[%d]" % index
        if not isinstance(test, dict):
            errors.append("%s must be an object" % label)
            continue
        if not isinstance(test.get("id"), str) or not test["id"].strip():
            errors.append("%s.id must be a non-empty string" % label)
        elif test["id"] in seen:
            errors.append("%s.id %r is duplicated" % (label, test["id"]))
        seen.add(test.get("id"))
        if test.get("severity") not in SEVERITIES:
            errors.append("%s.severity must be one of P0..P3 (severity if this test fails)" % label)
        for key in ("type", "category"):
            if not isinstance(test.get(key), str) or not test[key].strip():
                errors.append("%s.%s must be a non-empty string" % (label, key))
    matrix = plan.get("coverage_matrix", []) if isinstance(plan, dict) else []
    if not isinstance(matrix, list) or any(not isinstance(row, dict) for row in matrix):
        errors.append("plan.coverage_matrix must be a list of objects")
    if errors:
        raise InputError("; ".join(errors))
    return plan


def _text(node):
    return "\n".join(t for t in (node.text or "", node.get("message") or "") if t).strip()


def parse_junit(path):
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as error:
        raise InputError("cannot parse JUnit XML %s: %s" % (path, error))
    results = []
    for case in root.iter("testcase"):
        status, message = "passed", ""
        for tag in ("failure", "error"):
            node = case.find(tag)
            if node is not None:
                status, message = "failed", (node.get("message") or "") + "\n" + (node.text or "")
                break
        if status == "passed" and case.find("skipped") is not None:
            status = "skipped"
        output = " ".join((n.text or "") for n in case.iter() if n.tag in ("system-out", "system-err"))
        results.append({"name": case.get("name") or "", "classname": case.get("classname") or "",
                        "file": case.get("file"), "time": float(case.get("time") or 0),
                        "status": status, "message": message.strip()[:2000],
                        "attachments": ATTACHMENT.findall(output + " " + message)})
    return results


def parse_go_json(path):
    tests, output = {}, {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if not event.get("Test"):
                    continue
                key = (event.get("Package", ""), event["Test"])
                if event.get("Action") == "output":
                    output.setdefault(key, []).append(event.get("Output", ""))
                elif event.get("Action") in ("pass", "fail", "skip"):
                    tests[key] = (event["Action"], event.get("Elapsed") or 0)
    except OSError as error:
        raise InputError("cannot read go test -json output %s: %s" % (path, error))
    results = []
    for (package, name), (action, elapsed) in sorted(tests.items()):
        text = "".join(output.get((package, name), []))
        results.append({"name": name, "classname": package, "file": None, "time": float(elapsed),
                        "status": {"pass": "passed", "fail": "failed", "skip": "skipped"}[action],
                        "message": "\n".join(text.splitlines()[-20:]) if action == "fail" else "",
                        "attachments": ATTACHMENT.findall(text)})
    return results


def _matches(test, result):
    needle = test.get("match") or test["id"]
    return needle == result["name"] or needle in "%s::%s" % (result["classname"], result["name"])


def _evidence(path, base):
    full = path if os.path.isabs(path) else os.path.join(base, path)
    entry = {"path": path, "exists": os.path.isfile(full)}
    if entry["exists"]:
        entry["sha256"] = rec.sha256_file(full)
    return entry


def collect(plan, results, inputs, base):
    rows, failures, used = [], [], set()
    for test in plan["tests"]:
        matched = [i for i, r in enumerate(results) if _matches(test, results[i])]
        used.update(matched)
        statuses = [results[i]["status"] for i in matched]
        if not matched:
            status = "not_found"
        elif "failed" in statuses:
            status = "failed"
        elif "passed" in statuses:
            status = "passed"
        else:
            status = "skipped"
        rows.append({"id": test["id"], "type": test["type"], "category": test["category"],
                     "status": status, "results": len(matched)})
        if status == "failed":
            bad = [results[i] for i in matched if results[i]["status"] == "failed"]
            shots = sorted({a for r in bad for a in r["attachments"]})
            failures.append({"name": test["id"], "type": test["type"], "category": test["category"],
                             "severity": test["severity"], "error": bad[0]["message"] or "(no message)",
                             "screenshots": [_evidence(p, base) for p in shots]})
    count = lambda s: sum(1 for r in rows if r["status"] == s)  # noqa: E731
    summary = {"planned": len(rows), "executed": count("passed") + count("failed"),
               "passed": count("passed"), "failed": count("failed"), "skipped": count("skipped"),
               "not_found": count("not_found"), "unplanned": len(results) - len(used),
               "runner_results": len(results)}
    by_type = {}
    for row in rows:
        bucket = by_type.setdefault(row["type"], {"planned": 0, "executed": 0, "passed": 0, "failed": 0,
                                                   "skipped": 0, "not_found": 0})
        bucket["planned"] += 1
        bucket[row["status"]] += 1
        bucket["executed"] += row["status"] in ("passed", "failed")
    unplanned = ["%s::%s" % (r["classname"], r["name"]) for i, r in enumerate(results) if i not in used]
    return {
        "generated_by": {"producer": PRODUCER, "skill_version": rec.SKILL["version"],
                         "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "inputs": inputs},
        "task": plan.get("task"), "scope": plan.get("scope"),
        "summary": summary, "by_type": by_type, "tests": rows,
        "coverage_matrix": plan.get("coverage_matrix", []), "failures": failures,
        "unplanned": unplanned[:100], "not_found": [r["id"] for r in rows if r["status"] == "not_found"],
        "screenshots": sorted({a for r in results for a in r["attachments"]}),
        "recommendations": plan.get("recommendations", []),
    }


def _cell(value):
    return str(value).replace("|", "\\|").replace("\n", " ")[:200]


def markdown(report):
    s, gate = report["summary"], report["gate"]
    lines = ["## QA Report", "", "**Task**: %s" % (report.get("task") or "-"),
             "**Test scope**: %s" % (report.get("scope") or "-"),
             "**Produced at**: %s (by %s)" % (report["generated_by"]["generated_at"], PRODUCER), "", "---", "",
             "### 0. Internal Quality Gate Verdict", "", "**Verdict**: `%s`" % report["gate_verdict"], ""]
    lines += ["- [!] %s" % v for v in gate.get("violations", [])]
    lines += ["- [?] %s" % w for w in gate.get("warnings", [])]
    if not gate.get("violations") and not gate.get("warnings"):
        lines.append("- All gate criteria satisfied")
    lines += ["", "---", "", "### 1. Summary", "",
              "| Type | Planned | Executed | Passed | Failed | Skipped | Not found |",
              "|------|---------|----------|--------|--------|---------|-----------|"]
    for kind, b in sorted(report["by_type"].items()):
        lines.append("| %s | %d | %d | %d | %d | %d | %d |" % (_cell(kind), b["planned"], b["executed"],
                                                               b["passed"], b["failed"], b["skipped"], b["not_found"]))
    lines.append("| **Total** | **%d** | **%d** | **%d** | **%d** | **%d** | **%d** |" % (
        s["planned"], s["executed"], s["passed"], s["failed"], s["skipped"], s["not_found"]))
    lines += ["", "Runner results: %d (%d not in the plan)" % (s["runner_results"], s["unplanned"]),
              "", "---", "", "### 2. Coverage Matrix", "", "| Category | Element | Status | Reason |",
              "|----------|---------|--------|--------|"]
    for row in report["coverage_matrix"]:
        lines.append("| %s | %s | %s | %s |" % tuple(_cell(row.get(k, "")) for k in ("category", "element", "status", "reason")))
    lines += ["", "---", "", "### 3. Failures", "", "| # | Test | Category | Severity | Error | Screenshot |",
              "|---|------|----------|----------|-------|------------|"]
    for i, f in enumerate(report["failures"], 1):
        shots = ", ".join(e["path"] + ("" if e["exists"] else " (missing)") for e in f["screenshots"]) or "-"
        lines.append("| %d | %s | %s | %s | %s | %s |" % (i, _cell(f["name"]), _cell(f["category"]), f["severity"],
                                                          _cell(f["error"].splitlines()[0] if f["error"] else ""), _cell(shots)))
    lines += ["", "---", "", "### 4. Regression Baseline", "", "- Screenshots: %d captured" % len(report["screenshots"]),
              "", "---", "", "### 5. Recommendations", ""]
    lines += ["%d. %s" % (i, r) for i, r in enumerate(report["recommendations"], 1)] or ["- none"]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--plan", required=True)
    parser.add_argument("--junit", action="append", default=[])
    parser.add_argument("--go-json", action="append", default=[])
    parser.add_argument("--out", required=True)
    parser.add_argument("--markdown")
    parser.add_argument("--wi")
    args = parser.parse_args(argv)
    if not args.junit and not args.go_json:
        print("ERROR give at least one --junit or --go-json runner output", file=sys.stderr)
        return 3
    try:
        plan = load_plan(args.plan)
        results, inputs = [], [{"kind": "plan", "path": os.path.abspath(args.plan),
                                "sha256": rec.sha256_file(args.plan)}]
        for kind, paths, parse in (("junit", args.junit, parse_junit), ("go-json", args.go_json, parse_go_json)):
            for path in paths:
                parsed = parse(path)
                results.extend(parsed)
                inputs.append({"kind": kind, "path": os.path.abspath(path), "sha256": rec.sha256_file(path),
                               "results": len(parsed)})
    except InputError as error:
        print("ERROR %s" % error, file=sys.stderr)
        return 3
    report = collect(plan, results, inputs, os.path.dirname(os.path.abspath(args.junit[0] if args.junit else args.go_json[0])))
    verdict, _, details = validate_qa_payload(report)
    report["gate_verdict"] = verdict
    report["gate"] = {k: details.get(k) for k in ("violations", "warnings", "severity_breakdown")}
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8") as handle:
            handle.write(markdown(report))
    data = {"report": os.path.abspath(args.out), "report_sha256": rec.sha256_file(args.out),
            "markdown": os.path.abspath(args.markdown) if args.markdown else None,
            "gate_verdict": verdict, "results": report["summary"], "by_type": report["by_type"],
            "severity": details.get("severity_breakdown"), "violations": len(details.get("violations") or []),
            "inputs": len(inputs) - 1}
    try:
        path, wi = rec.target_log(args.wi)
        root = rec.repo_root()
        with rec.open_log(path) as log:
            state = rec.git_state(root, rec.work_item_base(log.records) if wi else None)
            log.append(rec.envelope("qa-report", data, wi, rec.compact_git(state), PRODUCER))
    except rec.RecorderError as error:
        print("ERROR %s" % error, file=sys.stderr)
        return error.exit_code
    s = report["summary"]
    print("QA GATE %s: planned=%d executed=%d passed=%d failed=%d skipped=%d not_found=%d unplanned=%d -> %s"
          % (verdict, s["planned"], s["executed"], s["passed"], s["failed"], s["skipped"], s["not_found"],
             s["unplanned"], args.out))
    for violation in details.get("violations") or []:
        print("  [!] %s" % violation)
    return EXIT[verdict]


if __name__ == "__main__":
    sys.exit(main())
