"""ClawTrim's offline entry point. No workspace discovery, network or policy writes."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

# Python -I ignores both PYTHONPATH and the caller's working directory.
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

MAX_INPUT = 1024 * 1024
NAME = re.compile(r"[A-Za-z0-9_.-]{1,128}")
CODES = {"APPROVE": 0, "BLOCK": 1, "INVALID": 2, "REVIEW": 3}


class InputError(ValueError):
    """Only fixed diagnostics go to the caller."""


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        check(getattr(namespace, self.dest, None) is None, "Specify each input option only once.")
        setattr(namespace, self.dest, values)


def check(condition, message):
    if not condition:
        raise InputError(message)


def read_file(value, limit=MAX_INPUT):
    """Read one explicitly selected regular file. Do not follow links or read devices."""
    if value == "-":
        raw = sys.stdin.buffer.read(limit + 1)
    else:
        path = Path(value)
        check(not value.replace("\\", "/").startswith("//"), "Use a local file or stdin.")
        for item in reversed((path, *path.parents)):
            attributes = item.lstat()
            check(not stat.S_ISLNK(attributes.st_mode) and
                  not getattr(attributes, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
                  "Use a regular file without symbolic links.")
        before = path.stat()
        check(stat.S_ISREG(before.st_mode) and before.st_size <= limit, "Expected a small regular file.")
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        with os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb") as f:
            after = os.fstat(f.fileno())
            check(stat.S_ISREG(after.st_mode) and os.path.samestat(before, after), "Input file changed.")
            raw = f.read(limit + 1)
    check(0 < len(raw) <= limit, "Empty input or file too large.")
    return raw


def strict_object(pairs):
    check(len(dict(pairs)) == len(pairs), "Duplicate JSON field.")
    return dict(pairs)


def bad_number(_):
    raise InputError("Use finite JSON values.")


def document(path, expected=None):
    raw = read_file(path)
    if expected:
        check(sha256(raw).hexdigest() == expected, "Bundled trace failed verification.")
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=strict_object,
                          parse_constant=bad_number)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise InputError("Expected a UTF-8 JSON object.") from None
    check(type(data) is dict, "Expected a JSON object.")
    return data


def names(items):
    check(isinstance(items, list) and len(items) <= 512 and
          all(isinstance(n, str) and NAME.fullmatch(n) and n not in (".", "..") for n in items),
          "Use up to 512 exact MCP names of 1–128 ASCII letters, digits, dots, hyphens or underscores.")
    check(len(set(items)) == len(items), "Use distinct tool names per list.")
    return sorted(items)


def audit(d):
    check({"granted", "used"} <= d.keys() <= {"granted", "used", "keep"},
          "Expected granted, used and optional keep lists.")
    granted, used, keep = (set(names(d.get(k, []))) for k in ("granted", "used", "keep"))
    missing = sorted((used | keep) - granted)
    protected_unobserved = sorted((keep & granted) - used)
    candidates = sorted(granted - used - keep) if used and not missing else []
    state = "MISMATCH" if missing else "NO_USAGE" if not used else "OBSERVED"
    return {"mode": "observations", "status": state, "granted": sorted(granted), "used": sorted(used),
            "keep": sorted(keep), "outside_grants": missing, "review_for_removal": candidates,
            "protected_without_observed_use": protected_unobserved,
            "minimum": None,
            "note": "Resolve the inventory mismatch first." if missing else
                    "No successful calls supplied. No changes suggested." if not used else
                    "Only tools in 'used' had successful calls. Unused protected tools stay by request. "
                    "Test review candidates in isolation. No permissions changed." if protected_unobserved else
                    "Observed usage only. Test each candidate in isolation before removing it."}


def optimize(d):
    """Consume one ordered trace per task. Never fill missing trials from other rows."""
    import optimizer
    check({"candidates", "trials"} <= d.keys() <= {"candidates", "previous", "trials", "exhaustive"},
          "Expected candidates, trials and optional previous or exhaustive.")
    exhaustive = d.get("exhaustive", False)
    check(type(exhaustive) is bool, "Expected a boolean exhaustive flag.")
    tools = names(d["candidates"])
    check(1 <= len(tools) <= 10, "Replay supports 1–10 candidate tools.")
    previous = names(d["previous"]) if "previous" in d else None
    trials = d["trials"]
    check(isinstance(trials, list) and len(trials) <= 1046, "Expected at most 1046 trials.")
    rows = []
    for row in trials:
        check(isinstance(row, dict) and set(row) == {"stage", "grants", "status", "outcome"},
              "Each trial needs stage, grants, status and outcome.")
        grants = names(row["grants"])
        check(set(grants) <= set(tools), "Trial includes a tool outside candidates.")
        check(row["stage"] in ("baseline", "search", "ablation", "restore") and
              row["status"] in ("PASS", "FAIL", "INCONCLUSIVE"),
              "Unknown trial stage or status.")
        check(isinstance(row["outcome"], str) and NAME.fullmatch(row["outcome"])
              and row["outcome"] not in (".", ".."),
              "Use a short stable outcome ID, never raw model or customer data.")
        rows.append((row["stage"], tuple(grants), row["status"], row["outcome"]))
    consumed = 0

    def evaluate(grants, stage):
        nonlocal consumed
        if consumed >= len(rows) or rows[consumed][:2] != (stage, grants):
            return {"status": "INCONCLUSIVE"}
        _, _, status, outcome = rows[consumed]
        consumed += 1
        return {"status": status, "outcome": outcome}

    result = optimizer.optimize(tools, evaluate, previous=previous, exhaustive=exhaustive)
    if consumed != len(rows):
        raise InputError("Unexpected or out-of-order trials. Check the trace against the protocol.")
    return {"mode": "replay", "status": result["status"], "minimum": result["minimum"],
            "reason": result.get("reason"), "consumed": consumed,
            "regression": result["regression"], "proof": result["proof"],
            "note": "This is a consistency check of supplied observations only. No live test ran."}


def measured():
    import recorded
    trace = HERE.parent / "references" / "grafana-trials.json"
    digest = "a5e459aca3a1e72d5e835eca3b36964f28bcb376e7f36382fb5bff4546f10d59"
    result = optimize(document(str(trace), digest))
    source = recorded.demo()
    check(result["status"] == "VERIFIED" and result["minimum"] == source["minimum"]
          and result["proof"]["unique_subsets"] == source["trials"]
          and result["proof"]["minimum_trial"] == source["minimum_trial"]
          and result["consumed"] == 71, "Recorded optimizer result differs from the lab.")
    return {**result, "source": source["source"], "mode": "recorded-grafana",
            "note": "Recorded trial replay only. No live permissions changed."}


def review(args, module):
    if args.example:
        check(args.baseline is None, "Examples have fixed baselines.")
        demo = module.demo()
        full = module.policy(demo["candidates"])
        if args.example == "trim":
            return module.review(full, None)
        if args.example == "expand":
            return module.review(None, full)
        return module.review(None, module.policy(demo["minimum"][1:]))
    check(not (args.candidate == args.baseline == "-"), "Only one policy can use stdin.")
    baseline = None if args.baseline is None else read_file(args.baseline, 4096)
    return module.review(baseline, read_file(args.candidate, 4096))


def run(args):
    if args.command == "audit":
        if args.input is not None:
            check(args.granted is args.used is args.keep is None, "Choose JSON or tool lists.")
            data = document(args.input)
        else:
            check(args.granted is not None and args.used is not None, "Supply --granted and --used.")
            data = {"granted": args.granted, "used": args.used, "keep": args.keep or []}
        result = audit(data)
        return result, 0 if result["status"] == "OBSERVED" and not result["review_for_removal"] else 3
    if args.command == "optimize":
        result = measured() if args.recorded else optimize(document(args.input))
        return result, 0 if result["status"] == "VERIFIED" else 3
    import recorded
    if args.command == "demo":
        return {**recorded.demo(), "replay": measured()}, 0
    result = review(args, recorded)
    return {"mode": "recorded-grafana", **result}, CODES[result["verdict"]]


def display(data):
    if "reason" in data and data.get("verdict") == "INVALID":
        return "INVALID · " + data["reason"]
    if data["mode"] != "offline":
        return json.dumps(data, ensure_ascii=True, indent=2)
    one, net, v5 = data["single_use"], data["network"], data["v5"]
    return "\n".join([
        "ClawTrim | Recorded Grafana MCP checks | Offline",
        f"{data['replay']['consumed']} measured trials replayed · {data['replay']['status']}",
        f"Required read permissions for this task: {len(data['minimum'])}. "
        f"Started with {len(data['candidates'])} candidates. Removed {len(data['removed'])}.",
        f"{data['passed']}/{data['trials']} policies passed. All {data['smaller_failed']} smaller sets failed.",
        "Minimum · " + ", ".join(data["minimum"]),
        "Removed · " + ", ".join(data["removed"]),
        f"Operator approval · {one['history_gets']} history GET · HTTP " +
        ", ".join(f"{s} {code}" for s, code in zip(one["stages"], one["http"], strict=True)),
        f"OpenShell · {net['tcp_denials']} direct TCP denials in {net['runs']} separate scripted-approval runs.",
        f"Separate V5 evaluation · {v5['sessions']} sessions · trimmed first {v5['trimmed']['first']}/40, "
        f"final {v5['trimmed']['final']}/40 · {v5['negative_controls']} denial controls.",
        "Source · " + data["commit"] + " · No live changes."
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    subs = parser.add_subparsers(dest="command", required=True)
    def command(name, help_text):
        p = subs.add_parser(name, help=help_text, allow_abbrev=False)
        p.add_argument("--json", action="store_true", help="Print compact JSON")
        return p
    command("demo", "Replay the bundled Grafana evidence summary")
    a = command("audit", "Identify unobserved permissions from successful MCP tool usage")
    a.add_argument("--input", action=Once, help="Usage JSON file, or - for stdin")
    for k in ("granted", "used", "keep"):
        a.add_argument("--" + k, nargs="*", action=Once, metavar="NAME")
    o = command("optimize", "Replay a measured MCP minimum-permission search")
    trace = o.add_mutually_exclusive_group(required=True)
    trace.add_argument("--input", action=Once, help="Ordered trial JSON file, or - for stdin")
    trace.add_argument("--recorded", action="store_true", help="Replay all 71 Grafana lab trials")
    r = command("review", "Compare two policies from the recorded Grafana catalog")
    group = r.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", action=Once, help="Proposed Grafana lab YAML file, or - for stdin")
    group.add_argument("--example", action=Once, choices=("trim", "expand", "drop"))
    r.add_argument("--baseline", action=Once, help="Approved Grafana lab YAML file (default: recorded minimum)")
    try:
        args = parser.parse_args()
        data, code = run(args)
        text = json.dumps(data, ensure_ascii=True, separators=(",", ":")) if args.json else display(data)
    except (InputError, OSError, ImportError, ValueError, RuntimeError, LookupError, TypeError) as exc:
        reason = str(exc) if isinstance(exc, InputError) else "Check the input format, file and bundled evidence."
        data, code = {"verdict": "INVALID", "reason": reason}, 2
        text = json.dumps(data) if "--json" in sys.argv[1:] else display(data)
    print(text)
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
