#!/usr/bin/env python3
"""stepgraph: validate and run a plan-once step graph with deterministic checks.

A step graph is a JSON file of steps. Each step has an exact command and one or
more guards (checks a script can decide: exit code, file exists, output text).
The runner executes steps in order, evaluates each guard on what the step really
produced, and stops with a HANDOFF report at the first step that needs a model
(a failed guard, or a step marked "decision"). Standard library only, Python 3.9+.

Exit codes: 0 DONE, 1 invalid graph or usage error, 2 HANDOFF (model needed).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

GUARD_TYPES = {
    "exit_code": ("equals",),
    "file_exists": ("path",),
    "file_missing": ("path",),
    "file_nonempty": ("path",),
    "file_contains": ("path", "text"),
    "file_regex": ("path", "pattern"),
    "stdout_contains": ("text",),
    "stdout_regex": ("pattern",),
    "stderr_empty": (),
}
STEP_KEYS = {"id", "type", "run", "needs", "guards", "timeout", "volatile", "confirmed", "ask", "note"}
RISKY = [
    (r"\bsudo\b", "sudo"),
    (r"\brm\s+-[a-zA-Z]*(rf|fr)\b", "rm -rf"),
    (r"\bgit\s+push\b", "git push"),
    (r"\bgit\s+reset\s+--hard\b", "git reset --hard"),
    (r"\bgit\s+clean\s+-[a-zA-Z]*f", "git clean -f"),
    (r"(curl|wget)[^|\n]*\|\s*(sh|bash)\b", "pipe to shell"),
    (r"\b(npm|pnpm|yarn)\s+publish\b", "npm publish"),
    (r"\btwine\s+upload\b", "twine upload"),
    (r"\bdocker\s+push\b", "docker push"),
    (r"\bgh\s+(release|repo\s+delete|pr\s+merge)\b", "gh release/delete/merge"),
    (r"\bkubectl\s+(apply|delete)\b", "kubectl apply/delete"),
    (r"\bterraform\s+(apply|destroy)\b", "terraform apply/destroy"),
    (r"(?i)\bdrop\s+(table|database)\b", "DROP TABLE/DATABASE"),
    (r"\bchmod\s+-R\s+777\b", "chmod -R 777"),
]
PLACEHOLDER = re.compile(r"<[A-Za-z_][A-Za-z_ -]*>|\bTODO\b|\bFIXME\b|\bTBD\b|\.\.\.|\{\{|\}\}")
TAIL_LINES = 30
TAIL_CHARS = 2500


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cmd_text(step) -> str:
    run = step.get("run")
    if isinstance(run, list):
        return " ".join(str(x) for x in run)
    return run if isinstance(run, str) else ""


def effective_needs(steps):
    """Map step id -> list of predecessor ids. Default is the previous step."""
    out = {}
    prev = None
    for s in steps:
        sid = s.get("id") if isinstance(s, dict) else None
        if isinstance(s, dict) and "needs" in s and isinstance(s["needs"], list):
            out[sid] = list(s["needs"])
        else:
            out[sid] = [prev] if prev is not None else []
        if sid is not None:
            prev = sid
    return out


def validate_graph(graph, previous=None, allow_weaker=False):
    """Return (errors, warnings). Errors make the graph unrunnable."""
    errors, warnings = [], []
    if not isinstance(graph, dict):
        return ["graph must be a JSON object"], warnings
    steps = graph.get("steps")
    if not isinstance(steps, list) or not steps:
        return ["graph needs a non-empty 'steps' list"], warnings
    if not isinstance(graph.get("name", ""), str):
        errors.append("'name' must be a string")
    ids = []
    for i, s in enumerate(steps):
        where = "step %d" % (i + 1)
        if not isinstance(s, dict):
            errors.append("%s: must be an object" % where)
            continue
        sid = s.get("id")
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", sid or ""):
            errors.append("%s: 'id' must be lowercase letters, digits, - or _" % where)
            continue
        where = "step '%s'" % sid
        if sid in ids:
            errors.append("%s: duplicate id" % where)
        ids.append(sid)
        for k in s:
            if k not in STEP_KEYS:
                errors.append("%s: unknown key '%s'" % (where, k))
        kind = s.get("type", "run")
        if kind not in ("run", "decision"):
            errors.append("%s: type must be 'run' or 'decision'" % where)
            continue
        if kind == "decision":
            if not (isinstance(s.get("ask"), str) and s["ask"].strip()):
                errors.append("%s: a decision step needs a non-empty 'ask'" % where)
            if s.get("run") or s.get("guards"):
                errors.append("%s: a decision step has no 'run' or 'guards'" % where)
            continue
        run = s.get("run")
        ok_run = (isinstance(run, str) and run.strip()) or (
            isinstance(run, list) and run and all(isinstance(x, str) for x in run) and run[0].strip()
        )
        if not ok_run:
            errors.append("%s: 'run' must be a command string or a list of strings" % where)
            continue
        text = cmd_text(s)
        if PLACEHOLDER.search(text):
            errors.append("%s: command holds a placeholder (%r); a stored step must have every argument literal, otherwise make it a decision step" % (where, PLACEHOLDER.search(text).group(0)))
        for pat, label in RISKY:
            if re.search(pat, text):
                if not (isinstance(s.get("confirmed"), str) and s["confirmed"].strip()):
                    errors.append("%s: risky command (%s); add 'confirmed' naming who said yes, or take it out of the graph" % (where, label))
                break
        guards = s.get("guards")
        if not isinstance(guards, list) or not guards:
            errors.append("%s: needs at least one guard; a step nothing checks cannot be trusted to run unattended" % where)
            continue
        for j, g in enumerate(guards):
            gw = "%s guard %d" % (where, j + 1)
            if not isinstance(g, dict) or g.get("type") not in GUARD_TYPES:
                errors.append("%s: type must be one of %s" % (gw, ", ".join(sorted(GUARD_TYPES))))
                continue
            for need in GUARD_TYPES[g["type"]]:
                if need not in g:
                    errors.append("%s (%s): missing '%s'" % (gw, g["type"], need))
            for k in g:
                if k != "type" and k not in GUARD_TYPES[g["type"]]:
                    errors.append("%s (%s): unknown key '%s'" % (gw, g["type"], k))
            if g["type"] == "exit_code" and not isinstance(g.get("equals"), int):
                errors.append("%s: exit_code 'equals' must be an integer" % gw)
            for key in ("path", "text", "pattern"):
                if key in g and not isinstance(g[key], str):
                    errors.append("%s: '%s' must be a string" % (gw, key))
            if isinstance(g.get("pattern"), str):
                try:
                    re.compile(g["pattern"])
                except re.error as e:
                    errors.append("%s: bad regex (%s)" % (gw, e))
            if isinstance(g.get("path"), str) and (os.path.isabs(g["path"]) or ".." in Path(g["path"]).parts):
                errors.append("%s: path must be relative and stay inside the working folder" % gw)
        if isinstance(guards, list) and guards and all(isinstance(g, dict) and g.get("type") == "exit_code" for g in guards):
            warnings.append("%s: only an exit-code guard; a command can exit 0 without doing the job. Add a file or output check." % where)
        if not any(isinstance(g, dict) and g.get("type") == "exit_code" for g in (guards or [])):
            warnings.append("%s: no exit_code guard, so a non-zero exit alone will not stop it" % where)
        if "timeout" in s and not (isinstance(s["timeout"], (int, float)) and s["timeout"] > 0):
            errors.append("%s: timeout must be a positive number of seconds" % where)
    needs = effective_needs(steps)
    for sid, ns in needs.items():
        for n in ns:
            if n not in ids:
                errors.append("step '%s': needs unknown step '%s'" % (sid, n))
            elif n == sid:
                errors.append("step '%s': needs itself" % sid)
    if not errors:
        order = ids.index
        for sid, ns in needs.items():
            for n in ns:
                if order(n) > order(sid):
                    errors.append("step '%s': needs '%s', which is listed after it; list steps in run order" % (sid, n))
    if previous is not None and isinstance(previous, dict) and not errors:
        old = {s.get("id"): s for s in previous.get("steps", []) if isinstance(s, dict)}
        new = {s.get("id"): s for s in steps}
        for sid, os_ in old.items():
            if sid not in new:
                if not allow_weaker:
                    errors.append("weaker graph: step '%s' was removed (use --allow-weaker only with the user's yes)" % sid)
                continue
            old_g = {canon(g) for g in os_.get("guards", []) if isinstance(g, dict)}
            new_g = {canon(g) for g in new[sid].get("guards", []) if isinstance(g, dict)}
            lost = old_g - new_g
            if lost and not allow_weaker:
                errors.append("weaker graph: step '%s' lost %d guard(s); changing a guard to make a failure pass needs the user's yes (--allow-weaker)" % (sid, len(lost)))
    return errors, warnings


def load_graph(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError as e:
        raise SystemExit("cannot read %s: %s" % (path, e))
    try:
        return json.loads(text)
    except json.JSONDecodeError as e:
        raise SystemExit("%s is not valid JSON: %s" % (path, e))


def fingerprints(steps):
    """Per-step hash that also covers every upstream step, so a change flows downstream."""
    needs = effective_needs(steps)
    fp = {}
    for s in steps:
        sid = s["id"]
        up = "".join(fp[n] for n in needs[sid] if n in fp)
        fp[sid] = sha(canon(s) + up)
    return fp


def evaluate_guard(g, receipt, cwd):
    t = g["type"]
    if t == "exit_code":
        ok = receipt["exit_code"] == g["equals"]
        return ok, "exit_code=%s (wanted %s)" % (receipt["exit_code"], g["equals"])
    if t == "stdout_contains":
        ok = g["text"] in receipt["stdout"]
        return ok, "stdout %s %r" % ("contains" if ok else "does not contain", g["text"])
    if t == "stdout_regex":
        ok = re.search(g["pattern"], receipt["stdout"], re.M) is not None
        return ok, "stdout %s /%s/" % ("matches" if ok else "does not match", g["pattern"])
    if t == "stderr_empty":
        ok = receipt["stderr"].strip() == ""
        return ok, "stderr is %s" % ("empty" if ok else "not empty")
    p = Path(cwd) / g["path"]
    if t == "file_exists":
        return p.exists(), "%s %s" % (g["path"], "exists" if p.exists() else "is missing")
    if t == "file_missing":
        return not p.exists(), "%s %s" % (g["path"], "is absent" if not p.exists() else "still exists")
    if t == "file_nonempty":
        ok = p.is_file() and p.stat().st_size > 0
        return ok, "%s is %s" % (g["path"], "non-empty" if ok else "missing or empty")
    try:
        body = p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False, "%s cannot be read" % g["path"]
    if t == "file_contains":
        ok = g["text"] in body
        return ok, "%s %s %r" % (g["path"], "contains" if ok else "does not contain", g["text"])
    ok = re.search(g["pattern"], body, re.M) is not None
    return ok, "%s %s /%s/" % (g["path"], "matches" if ok else "does not match", g["pattern"])


def tail(text):
    lines = text.strip().splitlines()[-TAIL_LINES:]
    out = "\n".join(lines)
    return out[-TAIL_CHARS:]


def run_command(step, cwd, default_timeout):
    run = step["run"]
    shell = isinstance(run, str)
    start = time.time()
    try:
        cp = subprocess.run(run, shell=shell, cwd=cwd, capture_output=True, text=True,
                            timeout=step.get("timeout", default_timeout), errors="replace")
        return {"exit_code": cp.returncode, "stdout": cp.stdout, "stderr": cp.stderr,
                "seconds": round(time.time() - start, 2), "timed_out": False}
    except subprocess.TimeoutExpired as e:
        so = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
        se = e.stderr.decode("utf-8", "replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
        return {"exit_code": -1, "stdout": so, "stderr": se + "\n[timed out]",
                "seconds": round(time.time() - start, 2), "timed_out": True}
    except OSError as e:
        return {"exit_code": 127, "stdout": "", "stderr": "cannot start command: %s" % e,
                "seconds": 0.0, "timed_out": False}


def run_graph(graph, cwd, state_path, ledger_path, resume=False, decided=(), dry_run=False, timeout=600, out=print):
    steps = graph["steps"]
    fps = fingerprints(steps)
    ghash = sha(canon(graph))
    state = {"graph": ghash, "passed": {}}
    if resume and state_path.exists():
        try:
            old = json.loads(state_path.read_text(encoding="utf-8"))
            state["passed"] = dict(old.get("passed", {}))
        except (OSError, json.JSONDecodeError):
            pass
    result = {"result": "DONE", "ran": 0, "skipped": 0, "total": len(steps), "handoff": None,
              "blocked": [], "steps": []}
    out("step-graph: %s (%d steps)%s" % (graph.get("name", "unnamed"), len(steps), "  [dry run]" if dry_run else ""))
    for idx, s in enumerate(steps):
        sid = s["id"]
        tag = "[%d/%d] %-14s" % (idx + 1, len(steps), sid)
        if result["handoff"]:
            result["blocked"].append(sid)
            continue
        if s.get("type") == "decision":
            if sid in decided or (resume and state["passed"].get(sid) == fps[sid]):
                state["passed"][sid] = fps[sid]
                out("%s DECIDED  answered by the person or model" % tag)
                result["steps"].append({"id": sid, "status": "decided"})
                continue
            if dry_run:
                out("%s WOULD ASK  %s" % (tag, s["ask"]))
                result["steps"].append({"id": sid, "status": "planned"})
                continue
            result["result"] = "HANDOFF"
            result["handoff"] = {"step": sid, "reason": "decision step: " + s["ask"], "tail": ""}
            out("%s HANDOFF  decision needed" % tag)
            result["steps"].append({"id": sid, "status": "handoff"})
            continue
        if resume and not s.get("volatile") and state["passed"].get(sid) == fps[sid]:
            result["skipped"] += 1
            out("%s SKIP     passed earlier, step and upstream unchanged" % tag)
            result["steps"].append({"id": sid, "status": "skipped"})
            continue
        if dry_run:
            out("%s WOULD RUN  %s" % (tag, cmd_text(s)))
            result["steps"].append({"id": sid, "status": "planned"})
            continue
        receipt = run_command(s, cwd, timeout)
        checks = [evaluate_guard(g, receipt, cwd) for g in s["guards"]]
        passed = all(ok for ok, _ in checks)
        result["steps"].append({"id": sid, "status": "pass" if passed else "fail", "exit_code": receipt["exit_code"],
                                "seconds": receipt["seconds"], "guards": [m for _, m in checks]})
        if passed:
            result["ran"] += 1
            state["passed"][sid] = fps[sid]
            out("%s PASS     %.1fs  %s" % (tag, receipt["seconds"], "; ".join(m for _, m in checks)))
        else:
            state["passed"].pop(sid, None)
            failed = [m for ok, m in checks if not ok]
            result["result"] = "HANDOFF"
            result["handoff"] = {"step": sid, "reason": "guard failed: " + "; ".join(failed),
                                 "tail": tail(receipt["stdout"] + ("\n" if receipt["stdout"] else "") + receipt["stderr"])}
            out("%s FAIL     %.1fs  %s" % (tag, receipt["seconds"], "; ".join(failed)))
    runnable = [s for s in steps if s.get("type") != "decision"]
    result["model_steps"] = ([result["handoff"]["step"]] if result["handoff"] else [])
    if not dry_run:
        try:
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(json.dumps(state, indent=1), encoding="utf-8")
            with ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "graph": ghash[:12],
                                     "result": result["result"], "ran": result["ran"], "skipped": result["skipped"],
                                     "total": len(steps), "handoff": result["handoff"]["step"] if result["handoff"] else None}) + "\n")
        except OSError as e:
            out("warning: could not write state or ledger: %s" % e)
    out("")
    if dry_run:
        out("RESULT: DRY RUN  nothing was executed")
    elif result["result"] == "DONE":
        out("RESULT: DONE  %d of %d steps ran with no model turn (%d skipped as already passed)" % (result["ran"], len(runnable), result["skipped"]))
    else:
        h = result["handoff"]
        out("RESULT: HANDOFF  the model is needed at step '%s'" % h["step"])
        out("  reason: %s" % h["reason"])
        if h["tail"]:
            out("  last output (hand the model this, not the full log):")
            for line in h["tail"].splitlines():
                out("    | " + line)
        if result["blocked"]:
            out("  not run (blocked behind it): %s" % ", ".join(result["blocked"]))
        out("  ran with no model turn: %d of %d steps" % (result["ran"], len(runnable)))
        out("  after the fix: run again with --resume (add --decide %s for a decision step)" % h["step"])
    return result


def read_ledger(path):
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def stats_text(rows):
    if not rows:
        return "no runs recorded yet"
    done = [r for r in rows if r["result"] == "DONE"]
    hand = [r for r in rows if r["result"] == "HANDOFF"]
    ran = sum(r["ran"] for r in rows)
    by_step = {}
    for r in hand:
        by_step[r["handoff"]] = by_step.get(r["handoff"], 0) + 1
    lines = ["runs: %d  (DONE %d, HANDOFF %d)" % (len(rows), len(done), len(hand)),
             "steps executed with no model turn: %d" % ran]
    if by_step:
        top = sorted(by_step.items(), key=lambda kv: -kv[1])
        lines.append("steps that most often needed the model: " + ", ".join("%s x%d" % kv for kv in top[:5]))
        lines.append("a step that hands off every time may need a better guard, or may not belong in the graph")
    lines.append("this counts steps, not tokens: compare the agent's usage meter before and after to price the saving")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="stepgraph", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate", help="check a step graph before running it")
    v.add_argument("graph")
    v.add_argument("--previous", help="earlier version of the graph; fails if guards or steps were removed")
    v.add_argument("--allow-weaker", action="store_true", help="accept removed guards or steps (only with the user's yes)")
    r = sub.add_parser("run", help="run the graph; stop at the first step that needs the model")
    r.add_argument("graph")
    r.add_argument("--cwd", help="working folder for commands and file guards (default: the graph's folder)")
    r.add_argument("--resume", action="store_true", help="skip steps that already passed and are unchanged")
    r.add_argument("--decide", action="append", default=[], metavar="STEP", help="mark a decision step as answered")
    r.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    r.add_argument("--timeout", type=float, default=600, help="default seconds per step")
    r.add_argument("--json", action="store_true", help="print the result as JSON")
    st = sub.add_parser("stats", help="summarise past runs from the ledger")
    st.add_argument("graph")
    a = ap.parse_args(argv)
    graph = load_graph(a.graph)
    gdir = Path(a.graph).resolve().parent
    if a.cmd == "validate":
        prev = load_graph(a.previous) if a.previous else None
        errors, warnings = validate_graph(graph, prev, a.allow_weaker)
        for w in warnings:
            print("WARN  " + w)
        for e in errors:
            print("ERROR " + e)
        if errors:
            print("INVALID: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
            return 1
        n = len(graph["steps"])
        checks = sum(len(s.get("guards", [])) for s in graph["steps"])
        print("VALID: %d steps, %d guards, %d warning(s)" % (n, checks, len(warnings)))
        if n < 3:
            print("note: under 3 steps, writing a graph rarely pays back; run the steps directly unless this will repeat")
        return 0
    if a.cmd == "stats":
        print(stats_text(read_ledger(gdir / ".stepgraph" / "ledger.jsonl")))
        return 0
    errors, warnings = validate_graph(graph)
    if errors:
        for e in errors:
            print("ERROR " + e)
        print("INVALID: not running a graph that fails validation")
        return 1
    cwd = Path(a.cwd).resolve() if a.cwd else gdir
    sdir = gdir / ".stepgraph"
    lines = []
    emit = (lambda s: lines.append(s)) if a.json else print
    res = run_graph(graph, cwd, sdir / "state.json", sdir / "ledger.jsonl", a.resume, set(a.decide), a.dry_run, a.timeout, emit)
    if a.json:
        print(json.dumps(res, indent=1))
    return 0 if res["result"] == "DONE" or a.dry_run else 2


if __name__ == "__main__":
    sys.exit(main())
