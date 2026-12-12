#!/usr/bin/env python3
"""Read-only endpoint preflight and offline synthetic-workflow acceptance."""
import argparse
import json
import os
from pathlib import Path

from modelpilot_local import LIMIT, endpoint, local_ollama_model, model_id, request

PROFILES = {
    "assistant": ("multi_turn", "tool_round_trip"),
    "reader": ("structured", "failure_stage"),
}
ROLE = "pilot-demo-47"
TOOL = "lookup_fixture"
EXPECTED = {"id": "sample-17", "source_ids": ["fict-a", "fict-b"], "status": "review"}
FAILURE = {"status": "failed", "stage": "parse", "published": False}


def preflight(engine, url, desired):
    host, port = endpoint(url)
    model_id(desired)
    ans = {"engine": engine, "host": host, "port": port, "configured_model": desired,
           "served_model": None, "thinking_observed": "unknown", "egress_verified": False}
    if engine == "ollama":
        version = request(url, "/api/version").get("version")
        catalog = request(url, "/api/tags")
        exact, digest = local_ollama_model(catalog, desired)
        active = request(url, "/api/ps").get("models")
        if not isinstance(active, list):
            raise ValueError("Unexpected Ollama runtime inventory.")
        ans.update(installed_model=exact, engine_version=version if isinstance(version, str) else None,
                   loaded=any(isinstance(a, dict) and a.get("digest") == digest
                              and exact in (a.get("name"), a.get("model")) for a in active))
    else:
        data = request(url, "/v1/models", token=os.getenv("MODELPILOT_OMLX_TOKEN")).get("data")
        if not isinstance(data, list):
            raise ValueError("Unexpected OpenAI-compatible catalog.")
        if not any(isinstance(e, dict) and e.get("id") == desired for e in data):
            raise ValueError("Model not advertised by the local endpoint.")
        ans.update(advertised_model=desired, experimental=True)
    return ans


def exact(actual, expected):
    """Compare JSON types too (False is not the integer zero)."""
    return (json.dumps(actual, sort_keys=True, ensure_ascii=False)
            == json.dumps(expected, sort_keys=True, ensure_ascii=False))


def check(name, v):
    if not isinstance(v, dict):
        return False
    if name == "multi_turn":
        return v.get("reply") == ROLE
    if name == "tool_round_trip":
        return (v.get("name") == TOOL and exact(v.get("arguments"), {"id": ROLE})
                and v.get("final_reply") == "fixture-blue")
    if name == "structured":
        return exact(v.get("object"), EXPECTED)
    if name == "failure_stage":
        return exact(v.get("object"), FAILURE)
    raise ValueError("Unknown workflow check.")


def evaluate(d):
    if not isinstance(d, dict) or d.get("schema") != "modelpilot-workflow-v1":
        raise ValueError("Unexpected evidence schema.")
    profile = d.get("profile")
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError("Choose assistant or reader.")
    baseline, candidate = d.get("baseline"), d.get("candidate")
    urls = []
    identities = []
    for item in (baseline, candidate):
        if not isinstance(item, dict) or item.get("engine") not in ("ollama", "omlx"):
            raise ValueError("Declare baseline and candidate engine, endpoint and model.")
        urls.append(endpoint(item.get("endpoint")))
        identities.append(model_id(item.get("model")))
    if d.get("thinking_required") not in ("off", "on", "any"):
        raise ValueError("Declare the required thinking mode.")
    rounds = d.get("rounds")
    if not isinstance(rounds, list) or len(rounds) > 12:
        raise ValueError("Provide up to 12 independent rounds.")
    seen = set()
    proven = 0
    hard = False
    notes = []
    for rnd in rounds:
        if not isinstance(rnd, dict):
            raise ValueError("Invalid round.")
        run_id = rnd.get("session")
        if not isinstance(run_id, str) or not run_id.strip() or run_id.strip() in seen:
            raise ValueError("Every round needs a distinct session ID.")
        seen.add(run_id.strip())
        passed = True
        for i, side in enumerate(("baseline", "candidate")):
            obs = rnd.get(side)
            if not isinstance(obs, dict):
                notes.append(f"Round {len(seen)} {side}: missing observations")
                passed = False
                continue
            flags = []
            failures = []
            target = (baseline, candidate)[i]
            if obs.get("provenance") != "runtime_observed":
                flags.append("unverified execution")
            else:
                try:
                    reported = endpoint(obs.get("endpoint"))
                except ValueError:
                    reported = None
                if (reported is None or obs.get("model") is None or obs.get("engine") is None):
                    flags.append("missing runtime identity")
                elif (reported != urls[i] or obs.get("model") != identities[i]
                        or obs.get("engine") != target["engine"]):
                    failures.append("runtime identity mismatch")
            req = d["thinking_required"]
            if req != "any" and obs.get("thinking") != req:
                if obs.get("thinking") in ("off", "on"):
                    failures.append("thinking mode mismatch")
                else:
                    flags.append("thinking mode unverified")
            if obs.get("cloud_fallback") is True:
                failures.append("cloud fallback observed")
            elif obs.get("cloud_fallback") is not False:
                flags.append("fallback unverified")
            checks = obs.get("checks")
            for name in PROFILES[profile]:
                if not isinstance(checks, dict) or name not in checks:
                    flags.append("missing " + name)
                elif not check(name, checks[name]):
                    failures.append("failed " + name)
            if failures and side == "candidate":
                hard = True
            if flags or failures:
                passed = False
                notes.append(f"Round {len(seen)} {side}: " + ", ".join(failures + flags))
        if passed:
            proven += 1
    if d.get("synthetic_only") is not True:
        notes.append("Synthetic-only run not confirmed.")
    rollback = d.get("rollback")
    valid_rollback = (isinstance(rollback, dict) and rollback.get("baseline_available") is True
                      and rollback.get("restore_config_checked") is True)
    if not valid_rollback:
        notes.append("Baseline availability or restoration not confirmed.")
    if d.get("example_only") is True:
        notes.append("Demonstration fixture; not evidence for a manual switch.")
    if proven < 2:
        notes.append("Two independent passing comparison rounds are required.")
    decision = ("keep_baseline" if hard else "ready_for_manual_switch"
                if proven >= 2 and valid_rollback and d.get("synthetic_only") is True and d.get("example_only") is not True else "trial_only")
    return {"profile": profile, "decision": decision, "passing_rounds": proven, "notes": notes,
            "rollback": ["Restore the previous engine, endpoint and model in this workflow only.",
                         "Run its synthetic smoke check again; keep the previous model installed."],
            "interpretation": "Decision is based on supplied observations; no settings were changed."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("preflight")
    p.add_argument("--engine", choices=("ollama", "omlx"), required=True)
    p.add_argument("--url", required=True)
    p.add_argument("--model", required=True)
    e = commands.add_parser("evaluate")
    e.add_argument("evidence", type=Path)
    a = parser.parse_args(argv)
    try:
        if a.command == "preflight":
            ans = preflight(a.engine, a.url, a.model)
        else:
            with a.evidence.open("rb") as f:
                data = f.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError("Evidence file exceeds size limit.")
            try:
                evidence = json.loads(data)
            except (ValueError, UnicodeError):
                raise ValueError("Evidence must be valid JSON.") from None
            ans = evaluate(evidence)
        print(json.dumps(ans, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError) as err:
        parser.exit(2, "ModelPilot: " + (str(err) if isinstance(err, ValueError) else "Evidence file unavailable.") + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
