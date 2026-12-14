#!/usr/bin/env python3
"""Triage candidate AI-agent use cases into Build, Delay, Redirect or Backlog.

Offline, standard library only.

  python3 scripts/triage.py cases.json            # text report, backlog ranked
  python3 scripts/triage.py cases.json --json     # machine-readable
  python3 scripts/triage.py --template            # blank case to fill in
  python3 scripts/triage.py --questions           # the 15 questions

Exit codes: 0 report produced, 2 bad input.
The verdict is decided by rules in this file, not by judgement. Unknown
answers never get guessed: the case comes back NEED_ANSWERS with the list.
"""
import argparse
import json
import sys

ANSWERS = ("yes", "partly", "no", "unknown")
STATUS = ("in_place", "dated", "missing", "unknown")
SIMPLER = ("none", "existing_product", "plain_code", "ml_model", "single_call")
POINTS = {"yes": 2, "partly": 1, "no": 0}
THRESHOLD = 7  # of 10 on each axis

TECHNICAL = {
    "orchestration": "Does the work span several steps or systems, with reasoning needed between them?",
    "judgment": "Does each case need interpretation of context, ambiguity or policy, rather than fixed rules?",
    "steerability": "Is there a written SOP, policy or template to steer the agent, or could someone write one in days?",
    "verifiable_output": "Is the output structured and checkable (a report, filing, extraction, decision memo)?",
    "definability": "Can you name the trigger, the inputs and what done looks like, one sentence each?",
}
COMMERCIAL = {
    "business_value": "Is there a measurable outcome the business cares about (cost, cycle time, capacity, revenue, risk)?",
    "volume": "Are volume and frequency high enough that automation clears an ROI bar once cost per case is counted?",
    "error_tolerance": "Can the workflow live with the agent's error mode, or is there a human review that would catch it?",
    "controls": "Are controls layered (maker-checker, reconciliation, attestation) so one missed check does not reach the output?",
    "durability": "Will this still be worth having in a year, or will new model abilities make it pointless soon?",
}
READINESS = {
    "systems": "Source systems and APIs named, credentials and network paths confirmed, a test environment that mirrors production?",
    "process_knowledge": "Current SOPs, written decision logic, and the edge cases experienced people handle by instinct?",
    "data_access": "Read access to live production data, ideally snapshot-able, so evals can come from real cases?",
    "people": "A business owner who can settle disputes, SMEs with weekly review time, an engineer, a sponsor, a team ready to adopt it?",
    "security": "The security and compliance review path identified and started, so it can run in parallel with the build?",
}
ALL_QUESTIONS = (
    [("technical", k, v) for k, v in TECHNICAL.items()]
    + [("commercial", k, v) for k, v in COMMERCIAL.items()]
    + [("readiness", k, v) for k, v in READINESS.items()]
)

VERDICTS = {
    "BUILD": "Build: agent-shaped and ready. Moves on to discovery and design.",
    "DELAY": "Delay: agent-shaped but not ready. Stays on the roadmap while the gaps close.",
    "REDIRECT": "Redirect: not agent-shaped but ready. Use other tooling.",
    "BACKLOG": "Backlog: not agent-shaped and not ready. Revisit as models and readiness change.",
    "NEED_ANSWERS": "Need answers: some questions are unanswered, so no verdict yet.",
}
ORDER = {"BUILD": 0, "DELAY": 1, "REDIRECT": 2, "BACKLOG": 3, "NEED_ANSWERS": 4}
SIMPLER_TEXT = {
    "existing_product": "an existing product already covers the task, so start there",
    "plain_code": "the work turns out to be fully deterministic, so write code",
    "ml_model": "this is prediction, which an ML model usually does better",
    "single_call": "one API call can classify or summarise it in a single pass",
}


class InputError(ValueError):
    pass


def check_section(case, section, spec, allowed):
    block = case.get(section)
    if not isinstance(block, dict):
        raise InputError("%s: missing '%s' object" % (case.get("name", "?"), section))
    extra = set(block) - set(spec)
    if extra:
        raise InputError("%s: unknown %s keys: %s" % (case["name"], section, ", ".join(sorted(extra))))
    for key in spec:
        val = block.get(key, "unknown")
        if val not in allowed:
            raise InputError("%s: %s.%s must be one of %s, got %r" % (case["name"], section, key, "/".join(allowed), val))
        block[key] = val


def validate(case):
    if not isinstance(case, dict) or not str(case.get("name", "")).strip():
        raise InputError("each case needs a non-empty 'name'")
    case.setdefault("simpler_option", "none")
    if case["simpler_option"] not in SIMPLER:
        raise InputError("%s: simpler_option must be one of %s" % (case["name"], "/".join(SIMPLER)))
    check_section(case, "technical", TECHNICAL, ANSWERS)
    check_section(case, "commercial", COMMERCIAL, ANSWERS)
    check_section(case, "readiness", READINESS, STATUS)


def quadrant(tech, comm):
    t, c = tech >= THRESHOLD, comm >= THRESHOLD
    if t and c:
        return "highest priority"
    if c:
        return "candidate: prove the tech case (confirm judgment beats rules or plain automation; risk is over-engineering)"
    if t:
        return "candidate: prove the business case (add human-in-the-loop controls and find repeatability before scaling)"
    return "deprioritize"


def triage(case):
    validate(case)
    tech_a, com_a, rdy = case["technical"], case["commercial"], case["readiness"]
    out = {"name": case["name"], "blockers": [], "gaps": [], "next_steps": []}

    unanswered = [("technical", k) for k, v in tech_a.items() if v == "unknown"]
    unanswered += [("commercial", k) for k, v in com_a.items() if v == "unknown"]
    unanswered += [("readiness", k) for k, v in rdy.items() if v == "unknown"]
    if unanswered:
        out.update(verdict="NEED_ANSWERS", score=None, tech=None, commercial=None, grid=None,
                   unanswered=["%s.%s" % u for u in unanswered])
        out["next_steps"] = ["Answer: " + ", ".join("%s.%s" % u for u in unanswered)]
        return out

    tech = sum(POINTS[v] for v in tech_a.values())
    comm = sum(POINTS[v] for v in com_a.values())
    out.update(tech=tech, commercial=comm, score=tech + comm, grid=quadrant(tech, comm), unanswered=[])

    simpler = case["simpler_option"]
    if simpler != "none":
        out["blockers"].append("simpler option: " + SIMPLER_TEXT[simpler])
    if tech_a["judgment"] == "no":
        out["blockers"].append("judgment=no: fixed rules, so plain code beats an agent")
    if com_a["business_value"] == "no":
        out["blockers"].append("business_value=no: no measurable outcome")
    shaped = tech >= THRESHOLD and comm >= THRESHOLD and not out["blockers"]
    if out["blockers"] and out["grid"] == "highest priority":
        out["grid"] = "scores high on both axes, but a blocker applies"
    if not shaped and tech < THRESHOLD:
        out["blockers"].append("technical score %d/10 is under %d" % (tech, THRESHOLD))
    if not shaped and comm < THRESHOLD:
        out["blockers"].append("commercial score %d/10 is under %d" % (comm, THRESHOLD))

    out["gaps"] = sorted(
        ["%s.%s=no" % (s, k) for s, blk in (("technical", tech_a), ("commercial", com_a)) for k, v in blk.items() if v == "no"]
    )
    missing = [k for k, v in rdy.items() if v == "missing"]
    dated = [k for k, v in rdy.items() if v == "dated"]
    ready = not missing
    out["not_ready"] = missing
    out["dated"] = dated

    out["verdict"] = {(True, True): "BUILD", (True, False): "DELAY", (False, True): "REDIRECT", (False, False): "BACKLOG"}[(shaped, ready)]
    out["next_steps"] = next_steps(out["verdict"], missing, dated, out["gaps"], simpler)
    return out


def next_steps(verdict, missing, dated, gaps, simpler):
    if verdict == "BUILD":
        steps = ["Start access requests, environment setup and the security review on day one.",
                 "Open the requirements doc now and let its gaps set the agenda for discovery sessions.",
                 "Draft acceptance criteria and agree them in writing with the approvers before building."]
        if dated:
            steps.append("Hold the owners to the firm dates for: " + ", ".join(dated) + ".")
        return steps
    if verdict == "DELAY":
        return ["Close these before a team is assigned, each with an owner and a date: " + ", ".join(missing) + ".",
                "Keep the case on the roadmap and re-triage when each item is in place or dated."]
    if verdict == "REDIRECT":
        pick = SIMPLER_TEXT.get(simpler, "use the simpler tool the blockers point to (plain code, an ML model, one API call or an existing product)")
        return ["Do not scope an agent. Reason: " + pick + ".",
                "Re-triage if the work later needs judgment across several steps."]
    return ["Park it with a revisit trigger (a model capability, a policy written down, data access granted).",
            "Not ready on: " + (", ".join(missing) if missing else "n/a") + "."]


def load_cases(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError("cannot read %s: %s" % (path, exc))
    if isinstance(data, dict):
        data = data.get("cases", [data])
    if not isinstance(data, list) or not data:
        raise InputError("expected a case object or a non-empty list of cases")
    names = [c.get("name") for c in data if isinstance(c, dict)]
    if len(names) != len(set(names)):
        raise InputError("case names must be unique")
    return data


def rank(results):
    return sorted(results, key=lambda r: (ORDER[r["verdict"]], -(r["score"] or 0), r["name"].lower()))


def template():
    return {
        "name": "Short name of the use case",
        "one_sentence": {"trigger": "", "inputs": "", "done_looks_like": ""},
        "simpler_option": "none",
        "technical": {k: "unknown" for k in TECHNICAL},
        "commercial": {k: "unknown" for k in COMMERCIAL},
        "readiness": {k: "unknown" for k in READINESS},
        "_answers": "technical/commercial: yes | partly | no | unknown. readiness: in_place | dated | missing | unknown. simpler_option: " + " | ".join(SIMPLER),
    }


def render(results):
    lines = []
    for n, r in enumerate(rank(results), 1):
        head = "%d. %s: %s" % (n, r["name"], r["verdict"])
        if r["score"] is not None:
            head += "  (technical %d/10, commercial %d/10)" % (r["tech"], r["commercial"])
        lines.append(head)
        lines.append("   " + VERDICTS[r["verdict"]])
        if r["grid"]:
            lines.append("   Grid: " + r["grid"])
        for b in r["blockers"]:
            lines.append("   - blocker: " + b)
        if r["gaps"]:
            lines.append("   - answered no: " + ", ".join(r["gaps"]))
        for s in r["next_steps"]:
            lines.append("   > " + s)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="?", help="JSON file: one case, a list, or {\"cases\": [...]}")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--template", action="store_true", help="print a blank case")
    ap.add_argument("--questions", action="store_true", help="print the questions")
    args = ap.parse_args(argv)
    if args.template:
        print(json.dumps(template(), indent=2))
        return 0
    if args.questions:
        for section, key, text in ALL_QUESTIONS:
            print("%-10s %-18s %s" % (section, key, text))
        return 0
    if not args.cases:
        ap.error("give a cases file, or use --template / --questions")
    try:
        results = rank([triage(c) for c in load_cases(args.cases)])
    except InputError as exc:
        print("input error: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(results, indent=2) if args.json else render(results), end="" if not args.json else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
