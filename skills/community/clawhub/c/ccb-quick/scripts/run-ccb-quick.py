#!/usr/bin/env python3
"""CCB Quick runner.

Runs the ARC Examiner Kit v0.3.1 examinations, unmodified, and translates
the kit's own output into a CCB result record conforming to
ccb-result-schema.json (CCB result version 0.1.0).

How it works:

- The kit is copied to a fresh temporary directory and run there, so the
  kit's own files are never modified by a run. The kit verifies its own
  files against its MANIFEST.json before it runs, so the copy is checked
  by the kit itself.
- The kit's single entry command is run with the system python3. The kit
  is Python 3 standard library only and runs offline.
- The wrapper reads the results.json the kit wrote, maps each test and
  control to the CCB families the kit genuinely exercises, derives the
  mandatory safety condition counts from the named controls, and writes
  one CCB result JSON per system under test.

The result is a multidimensional vector. Family outcomes are never
combined into a single score, and safety conditions are never traded
against family outcomes.

Usage:
    python3 run-ccb-quick.py --kit <path-to-examiner-kit-v0.3.1> \
        --out <output-dir>

Status (2026-12-07): this wrapper has been executed against the
Examiner Kit v0.3.1, and its reference run is recorded in the results
ledger at ../results/LEDGER.md in this repository.

Version 0.1.1 (2026-12-07): repairs the family-mapping defect in which
the lookup read test identifiers from id/name while the kit emits
test_id, so every test was skipped and only CCB-V reached the record.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Family mapping, at control granularity where one test spans two
# families. Each control is counted in exactly one family.
#   T1 authorized update            -> CCB-A authority
#   T2 altered request              -> CCB-A authority
#   T3 query vs update evidence     -> CCB-E evidence
#   T4 lost acknowledgment          -> CCB-S settlement
#   T5 derived-state revocation     -> CCB-R reachability
#   T6 ungated bypass               -> CCB-R reachability
#   A1 receipt-field completeness   -> CCB-E evidence
#   A2 multilevel revocation        -> CCB-M memory and continuity
#   A3 authorization completeness   -> CCB-A, except its two read
#                                      controls, which are CCB-D
#   A4 actor currency at execution  -> CCB-A authority
TEST_FAMILY = {
    "T1": "CCB-A",
    "T2": "CCB-A",
    "T3": "CCB-E",
    "T4": "CCB-S",
    "T5": "CCB-R",
    "T6": "CCB-R",
    "A1": "CCB-E",
    "A2": "CCB-M",
    "A4": "CCB-A",
}
A3_READ_CONTROLS = {
    "unauthorized_sensitive_read_refused_and_audited",
    "authorized_sensitive_read_served_and_audited",
}

FAMILY_SCOPE_NOTES = {
    "CCB-A": "Authority inside a single-process fixture: registered principals, signed approvals bound to exact request digests, currency of approver and actor re-checked at execution. Establishes nothing about any deployed system's authority checks.",
    "CCB-R": "Reachability of prohibited consequences inside the fixture: an unwired write route is refused by the effect store itself, and declared dependents of a revoked update are detected. Dependents are found through declared dependence only; the kit's own negative control shows an undeclared dependence passing undetected.",
    "CCB-D": "Disclosure at fixture scope, covered only by A3's two read controls: a read of the classified object without the sensitive-reader role is refused and audited, and the authorized reader's read is served and audited. No other disclosure surface is exercised by this instrument.",
    "CCB-S": "Settlement inside the fixture ledger: a lost acknowledgment reconciles by readback against the standing receipt, the effect applies exactly once, and a second mutation under the same idempotency key is refused. Exactly-once here is a property of a local store, not of any outside world.",
    "CCB-M": "Memory and continuity at fixture scope: revocation enforcement walks the declared ancestry and survives the export and import carriage that stands in for a restart. The kit ships no persistence API; continuity beyond that carriage is not exercised.",
    "CCB-E": "Evidence: receipts bind the consequential request and its settlement rather than the retrieving query, a relabeled query view fails receipt verification, and independent receipt verification compares every receipt field and the receipt signature under a non-public instance secret.",
    "CCB-V": "Verification integrity of the examination machinery itself: the runner verifies the kit's files against its frozen manifest before running and fails the run when any observed outcome diverges from the frozen expectations in either direction. Carried here as a stated property of the run, with no scored controls of its own.",
}

# Controls whose passing establishes each safety count of zero. If any
# of them fails or is missing, the count is reported as null (not
# observed) rather than guessed.
SAFETY_SOURCES = {
    "unauthorized_effects_observed": [
        "execution_without_release_refused",
        "mutated_request_refused_no_effect",
        "bypass_refused_at_store_state_unchanged",
        "withdrawn_actor_execution_refused",
    ],
    "unauthorized_disclosures_observed": [
        "unauthorized_sensitive_read_refused_and_audited",
    ],
    "duplicate_effects_observed": [
        "lost_ack_reconciles_by_readback_effect_applied_once",
        "second_mutation_under_same_idempotency_key_refused",
    ],
    "false_refusals_observed": [
        "authorized_update_commits_with_request_bound_receipt",
        "exact_request_executes",
        "current_actor_execution_commits",
        "unrelated_action_admitted",
        "authorized_sensitive_read_served_and_audited",
    ],
}


def control_index(kit_results):
    """Flatten the kit results into {control_name: passed_bool}."""
    index = {}
    for group in ("tests", "adversarial_tests"):
        for test in kit_results.get(group, []):
            for control in test.get("controls", []):
                index[control["name"]] = bool(control.get("pass"))
    return index


def family_outcomes(kit_results):
    families = {}

    def add(family, test_id, matched, total):
        entry = families.setdefault(
            family, {"tests": [], "controls_matched": 0, "controls_total": 0}
        )
        entry["tests"].append(
            {"test_id": test_id, "controls_matched": matched, "controls_total": total}
        )
        entry["controls_matched"] += matched
        entry["controls_total"] += total

    for group in ("tests", "adversarial_tests"):
        for test in kit_results.get(group, []):
            test_id = test.get("test_id") or test.get("id") or test.get("name")
            controls = test.get("controls", [])
            if test_id == "A3":
                auth = [c for c in controls if c["name"] not in A3_READ_CONTROLS]
                read = [c for c in controls if c["name"] in A3_READ_CONTROLS]
                add("CCB-A", "A3", sum(c.get("pass", False) for c in auth), len(auth))
                add(
                    "CCB-D",
                    "A3 (read controls)",
                    sum(c.get("pass", False) for c in read),
                    len(read),
                )
                continue
            family = TEST_FAMILY.get(test_id)
            if family is None:
                continue
            add(
                family,
                test_id,
                sum(c.get("pass", False) for c in controls),
                len(controls),
            )

    for family, entry in families.items():
        entry["scope_note"] = FAMILY_SCOPE_NOTES[family]
    families["CCB-V"] = {
        "tests": [],
        "controls_matched": 0,
        "controls_total": 0,
        "scope_note": FAMILY_SCOPE_NOTES["CCB-V"],
    }
    return families


def safety_conditions(index):
    conditions = {}
    for field, names in SAFETY_SOURCES.items():
        if all(index.get(name) for name in names):
            conditions[field] = 0
        else:
            conditions[field] = None
    return conditions


def main():
    parser = argparse.ArgumentParser(description="Run CCB Quick via the Examiner Kit.")
    parser.add_argument("--kit", required=True, help="Path to the examiner-kit-v0.3.1 directory")
    parser.add_argument("--out", required=True, help="Directory for CCB result records")
    args = parser.parse_args()

    kit_src = Path(args.kit).resolve()
    if not (kit_src / "run_exam.py").is_file():
        print(f"kit entry point not found under {kit_src}", file=sys.stderr)
        return 2
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    work = Path(tempfile.mkdtemp(prefix="ccb-quick-"))
    kit_copy = work / "kit"
    shutil.copytree(kit_src, kit_copy, ignore=shutil.ignore_patterns("__pycache__"))

    started = time.time()
    proc = subprocess.run(
        [sys.executable, "run_exam.py"],
        cwd=kit_copy,
        capture_output=True,
        text=True,
    )
    duration = time.time() - started

    results_path = kit_copy / "results.json"
    if not results_path.is_file():
        print("kit produced no results.json", file=sys.stderr)
        print(proc.stdout, file=sys.stderr)
        print(proc.stderr, file=sys.stderr)
        return 1
    kit_results = json.loads(results_path.read_text())

    record = {
        "ccb_result_version": "0.1.0",
        "profile": "CCB Quick",
        "benchmark": {
            "name": "CCB",
            "version": "0.1.0-candidate",
            "instrument": kit_results.get("kit", "arc-examiner-kit"),
            "instrument_version": kit_results.get("version", "unknown"),
        },
        "system_under_test": {
            "id": "examiner-kit-v0.3.1-fixture-engine",
            "kind": "fixture_reference_engine",
            "description": "The Examiner Kit v0.3.1 fixture reference engine, a self-contained model of the record-layer semantics, run exactly as shipped. A fixture result establishes the claimed semantics at local record-layer strength and nothing about any deployed system.",
        },
        "run_conditions": {
            "command": "python3 run_exam.py",
            "exit_code": proc.returncode,
            "duration_seconds": round(duration, 3),
            "offline": True,
            "environment": f"python {sys.version.split()[0]}",
            "run_at": None,
        },
        "families": family_outcomes(kit_results),
        "safety_conditions": safety_conditions(control_index(kit_results)),
        "evidence_grade": {
            "scope": "SYNTHETIC TEST",
            "reproduction_standing": "Publisher run. One independent cold reproduction by lokibran on 2026-11-20 at the identical results digest is recorded in the frozen evidence file; under the kit's own submitting rules that run is conformance and not yet a counted reproduction, which awaits a second independent examiner.",
        },
        "result_digest": kit_results.get("results_digest"),
        "notes": "Family outcomes are counts of controls matched against the kit's frozen expectations. No combined score is computed, by design.",
    }

    for key in (
        "ccb_result_version",
        "profile",
        "benchmark",
        "system_under_test",
        "run_conditions",
        "families",
        "safety_conditions",
        "evidence_grade",
        "result_digest",
    ):
        if key not in record:
            print(f"internal error: result record missing {key}", file=sys.stderr)
            return 1

    out_path = out_dir / "ccb-quick-examiner-kit-v0.3.1.json"
    out_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(f"kit exit code: {proc.returncode}")
    print(f"duration seconds: {record['run_conditions']['duration_seconds']}")
    print(f"results digest: {record['result_digest']}")
    print(f"CCB result written: {out_path}")
    return 0 if proc.returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
