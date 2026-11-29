#!/usr/bin/env python3
"""Static structural gate for one EvidenceDossier JSON. Reads only the explicitly
supplied dossier, never its target, paths, logs or commands. No execution mode.
Exit 0 means internally consistent selected fields, not test success, file
existence, freshness, provenance, or approval. Trusted test receipts are
reviewed separately. Usage: validate_report.py DOSSIER.json | --selftest
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import PurePosixPath, PureWindowsPath

REQUIRED_LAYERS = ["E-L0", "E-L1", "E-L2", "E-L3", "E-L4"]
STYLE_KEYWORDS = ["style", "verbosity", "length bias", "verbose"]


def is_blank(value) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value.strip() == ""
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def reference(value):
    """Allow only portable, relative labels; never resolve or open them."""
    return (isinstance(value, str) and value.strip() != "" and
            not PureWindowsPath(value).drive and not PurePosixPath(value).is_absolute() and
            all(part not in ("", ".", "..") for part in value.split("/")) and
            "\\" not in value and all(ord(c) >= 32 and ord(c) != 127 for c in value))


def validate(data: dict) -> list:
    if not isinstance(data, dict):
        return ["dossier must be a JSON object"]
    if any(not isinstance(data.get(k), dict) for k in ("red_light_history", "stop_conditions", "verification")):
        return ["red_light_history, stop_conditions and verification must be objects"]
    if any(not isinstance(data.get(k), list) for k in ("layers", "evaluator_calibration")):
        return ["layers and evaluator_calibration must be arrays"]
    v = []

    layers = data.get("layers") or []
    seen = {}
    for layer in layers:
        if not isinstance(layer, dict):
            continue
        if isinstance(layer.get("layer"), str):
            seen[layer["layer"]] = layer
    for required in REQUIRED_LAYERS:
        layer = seen.get(required)
        if layer is None:
            v.append(f"layers[] missing required layer {required}")
        elif is_blank(layer.get("verdict")):
            v.append(f"layers[] entry {required} has no verdict")

    calibrations = data.get("evaluator_calibration") or []
    if not calibrations:
        v.append("evaluator_calibration must be non-empty")
    for i, c in enumerate(calibrations):
        if not isinstance(c, dict):
            v.append(f"evaluator_calibration[{i}] is not an object")
            continue
        name = c.get("evaluator", "?")
        if not (isinstance(c.get("golden_sample_count"), int) and c.get("golden_sample_count") > 0):
            v.append(f"evaluator_calibration[{i}] ({name}) golden_sample_count must be > 0")

        # deterministic (skeleton) comparators are exempt from the
        # judge-bias checks below — the label is conductor-confirmed at the
        # stage-3 gate, not by this script; those fields are vacuous for them and
        # may honestly hold neutral values (false / "" / empty). Anything
        # else (llm_judge, or evaluator_kind absent/unknown) defaults to the
        # strict path for safety.
        if c.get("evaluator_kind") != "deterministic":
            if c.get("has_unknown_exit") is not True:
                v.append(f"evaluator_calibration[{i}] ({name}) has_unknown_exit must be true")
            if c.get("different_source_from_builder") is not True:
                v.append(f"evaluator_calibration[{i}] ({name}) different_source_from_builder must be true")
            if is_blank(c.get("model_baseline")):
                v.append(f"evaluator_calibration[{i}] ({name}) model_baseline must be non-empty")
            dims = " ".join(str(x) for x in (c.get("audit_dimensions") or [])).lower()
            if not any(k in dims for k in STYLE_KEYWORDS):
                v.append(f"evaluator_calibration[{i}] ({name}) audit_dimensions must include a style/verbosity entry")

    rlh = data.get("red_light_history") or {}
    if rlh.get("red_before_green") is not True:
        v.append("red_light_history.red_before_green must be true")
    red_path = rlh.get("red_artifact_path")
    if not reference(red_path):
        v.append("red_light_history.red_artifact_path must be a relative artifact label")

    stop_conditions = data.get("stop_conditions") or {}
    for f in ("hypothesis", "pass_when", "abandon_when", "budget", "marginal_threshold"):
        if is_blank(stop_conditions.get(f)):
            v.append(f"stop_conditions.{f} must be non-empty")

    verification = data.get("verification") or {}
    if not reference(verification.get("harness_path")):
        v.append("verification.harness_path must be a relative label (never opened)")
    ran, passed = verification.get("harness_ran"), verification.get("all_required_passed")
    code, output = verification.get("exit_code"), verification.get("command_output")
    if type(ran) is not bool or type(passed) is not bool or not isinstance(output, str):
        v.append("expected boolean harness_ran/all_required_passed and string command_output")
    elif ran:
        if type(code) is not int or not output.strip() or (passed and code != 0):
            v.append("reported run needs an integer exit_code, recorded output and consistent pass status")
    elif passed or code is not None or output:
        v.append("not run requires all_required_passed=false, exit_code=null and empty output")
    return v


def _green_fixture() -> dict:
    return {
        "schema_version": "1.0",
        "artifact_type": "evidence_dossier",
        "target": "example",
        "produced_by_role": "engineer",
        "layers": [
            {"layer": "E-L0", "eval_kind": "capability", "cases_total": 5, "cases_passed": 5, "verdict": "green", "notes": ""},
            {"layer": "E-L1", "eval_kind": "capability", "cases_total": 5, "cases_passed": 5, "verdict": "green", "notes": ""},
            {"layer": "E-L2", "eval_kind": "capability", "cases_total": 5, "cases_passed": 5, "verdict": "green", "notes": ""},
            {"layer": "E-L3", "eval_kind": "capability", "cases_total": 5, "cases_passed": 5, "verdict": "green", "notes": ""},
            {"layer": "E-L4", "eval_kind": "regression", "cases_total": 5, "cases_passed": 5, "verdict": "green", "notes": ""},
        ],
        "evaluator_calibration": [
            {
                "evaluator": "judge-A", "evaluator_kind": "llm_judge",
                "golden_sample_count": 20, "alignment_rate": 0.9,
                "model_baseline": "claude-opus-5-5 · effort=high · claude-code 2.x", "unknown_rate": 0.05,
                "has_unknown_exit": True, "different_source_from_builder": True,
                "audit_dimensions": ["position bias", "style/verbosity bias"],
            }
        ],
        "red_light_history": {"red_artifact_path": "evidence/red.log", "red_before_green": True, "kind": "failing_test_log"},
        "pressure_sentinels": [],
        "stop_conditions": {
            "hypothesis": "harness is sufficient", "pass_when": "3 clean rounds",
            "abandon_when": "budget exhausted", "budget": "5 rounds", "marginal_threshold": "2 rounds no new P1/P2",
        },
        "verification": {
            "harness_ran": True, "harness_path": "tests/suite.py", "all_required_passed": True,
            "command_output": "all green", "exit_code": 0,
        },
    }


def run_selftest() -> int:
    base = _green_fixture()
    errors = []
    def check(name, expected, mutate=None):
        data = copy.deepcopy(base)
        if mutate:
            mutate(data)
        if (not validate(data)) != expected:
            errors.append(name)

    check("static pass despite nonexistent references", True)
    check("not run accurately recorded", True, lambda d: d["verification"].update(harness_ran=False, all_required_passed=False, exit_code=None, command_output=""))
    check("deterministic exemption", True, lambda d: d["evaluator_calibration"][0].update(evaluator_kind="deterministic", has_unknown_exit=False, different_source_from_builder=False, audit_dimensions=[]))
    check("missing layer", False, lambda d: d["layers"].pop())
    check("blank verdict", False, lambda d: d["layers"][0].update(verdict=""))
    for key, val in (("golden_sample_count",0), ("has_unknown_exit",False), ("different_source_from_builder",False), ("model_baseline",""), ("audit_dimensions",[])):
        check(key, False, lambda d: d["evaluator_calibration"][0].update({key: val}))
    check("uncalibrated deterministic evaluator", False, lambda d: d["evaluator_calibration"][0].update(evaluator_kind="deterministic", golden_sample_count=0))
    check("red before green", False, lambda d: d["red_light_history"].update(red_before_green=False))
    check("missing stop", False, lambda d: d["stop_conditions"].update(budget=""))
    for key, val in (("harness_path","/tmp/file"), ("harness_path","../other"), ("exit_code",True), ("exit_code",1), ("command_output",""), ("harness_ran",False)):
        check(key, False, lambda d: d["verification"].update({key: val}))
    check("absolute red artifact", False, lambda d: d["red_light_history"].update(red_artifact_path="/red.log"))
    print("static selftest:", "FAIL: " + ", ".join(errors) if errors else "PASS (includes not-run and missing-file cases)")
    return int(bool(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument("--selftest", action="store_true")
    g.add_argument("dossier", nargs="?")
    args = parser.parse_args()
    if args.selftest:
        return run_selftest()
    try:
        with open(args.dossier, encoding="utf-8") as f:
            data = json.load(f)
        violations = validate(data)
    except (ValueError, OSError, TypeError, RecursionError) as e:
        print(f"Invalid dossier: {e}", file=sys.stderr)
        return 1
    if violations:
        print(*violations, sep="\n")
        return 1
    print("STATIC PASS: record only; runtime and evidence provenance not verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
