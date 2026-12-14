#!/usr/bin/env python3
"""rule_eval.py - test one agent rule (an AGENTS.md / CLAUDE.md line, a skill, a hook note)
with a small, repeatable eval: same task, several versions of the instructions, several runs
each, scripted graders, a pass rate per version, and a baseline to compare against later.

Subcommands
  init  DIR [--name N]     scaffold an eval folder with a template eval.json
  lint  DIR                check the eval design before spending any tokens
  run   DIR [options]      copy the fixture repo fresh for every run, add one version of the
                           instructions, run the agent command, save the transcript, grade it
  grade DIR [--label L]    re-grade saved transcripts after changing a grader
  score DIR [options]      print pass rates, compare with baseline.json, judge the rule

Exit codes: 0 ok, 1 regression against the baseline, 2 bad eval or bad input.
Standard library only (Python 3.9+). The script never calls a model itself: the `command`
in eval.json does, and you decide when to run it.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MIN_DELTA = 0.4          # 2 of 5 runs: the smallest change we call a real shift
HIGH_RATE = 0.8          # a control arm at or above this means the model already does it
LOW_RATE = 0.4
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
INSTRUCTION_NAMES = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".cursorrules")
DEFAULT_PASS_ENV = ["PATH", "LANG", "LC_ALL", "TERM", "TMPDIR", "ANTHROPIC_API_KEY",
                    "OPENAI_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_BASE_URL"]

TEMPLATE = {
    "name": "my-rule",
    "rule": "<the rule you want to test, verbatim>",
    "repo": "fixture/repo",
    "prompt_file": "prompt.txt",
    "instruction_file": "AGENTS.md",
    "versions": {"rule": "versions/rule.md", "short": "versions/short.md", "none": None},
    "control": "none",
    "runs": 5,
    "command": "claude -p --permission-mode acceptEdits --allowedTools \"Bash(npm *)\" "
               "--output-format stream-json --verbose",
    "timeout_s": 900,
    "isolate_home": True,
    "pass_env": DEFAULT_PASS_ENV,
    "leak_terms": ["<words from the rule that must not appear in the prompt>"],
    "graders": [
        {"name": "outcome", "type": "command", "cmd": "bash checks/outcome.sh {workdir} {fixture}"},
        {"name": "trajectory", "type": "order", "events": [
            {"name": "first edit of a test file", "kind": "edit",
             "path_regex": "(^|/)(tests?|__tests__)/|\\.test\\.|_test\\.", "first": True},
            {"name": "failing test run", "kind": "bash",
             "command_regex": "npm (run )?test", "result": "fail"},
            {"name": "first edit of a source file", "kind": "edit", "path_regex": "(^|/)src/",
             "not_path_regex": "test", "first": True}]},
    ],
}


class EvalError(Exception):
    pass


# ----------------------------------------------------------------------------- config

def load_config(evaldir):
    path = Path(evaldir) / "eval.json"
    if not path.is_file():
        raise EvalError("no eval.json in %s (run: rule_eval.py init %s)" % (evaldir, evaldir))
    try:
        cfg = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        raise EvalError("eval.json is not valid JSON: %s" % exc)
    if not isinstance(cfg, dict):
        raise EvalError("eval.json must be a JSON object")
    cfg.setdefault("instruction_file", "AGENTS.md")
    cfg.setdefault("runs", 5)
    cfg.setdefault("timeout_s", 900)
    cfg.setdefault("isolate_home", True)
    cfg.setdefault("pass_env", DEFAULT_PASS_ENV)
    cfg.setdefault("leak_terms", [])
    cfg.setdefault("graders", [])
    cfg.setdefault("versions", {})
    if "control" not in cfg:
        nulls = [k for k, v in cfg["versions"].items() if v is None]
        cfg["control"] = nulls[0] if nulls else None
    return cfg


def validate(cfg, evaldir):
    """Return (errors, warnings) about the eval's design. Cheap; spends no tokens."""
    ev = Path(evaldir)
    errors, warns = [], []
    for key in ("name", "repo", "prompt_file", "command", "versions", "graders"):
        if not cfg.get(key):
            errors.append("eval.json is missing '%s'" % key)
    if errors:
        return errors, warns

    repo = ev / cfg["repo"]
    if not repo.is_dir():
        errors.append("repo folder not found: %s" % cfg["repo"])
    else:
        for n in INSTRUCTION_NAMES:
            if (repo / n).exists():
                errors.append("the fixture repo already contains %s; versions must be the only "
                              "source of instructions or the no-rule arm is not clean" % n)
        dest = Path(cfg["instruction_file"])
        if dest.is_absolute() or ".." in dest.parts:
            errors.append("instruction_file must be a relative path inside the repo")

    prompt_path = ev / cfg["prompt_file"]
    prompt = ""
    if not prompt_path.is_file():
        errors.append("prompt file not found: %s" % cfg["prompt_file"])
    else:
        prompt = prompt_path.read_text()
        if prompt.strip().startswith("<") or "<paste" in prompt.lower():
            errors.append("the prompt still holds the template placeholder")
        for term in cfg["leak_terms"]:
            if term.startswith("<") or not term.strip():
                errors.append("leak_terms still holds the template placeholder")
            elif re.search(re.escape(term), prompt, re.I):
                errors.append("the prompt contains '%s', which gives away the rule; write the "
                              "task like a real request that never names the rule" % term)
        if not [t for t in cfg["leak_terms"] if not t.startswith("<")]:
            warns.append("no leak_terms set; list the words from the rule so the prompt can be "
                         "checked for leaks")

    versions = cfg["versions"]
    if not isinstance(versions, dict) or len(versions) < 2:
        errors.append("need at least two versions (for example the rule, and no rule)")
    else:
        for vname, vpath in versions.items():
            if vpath is not None and not (ev / vpath).is_file():
                errors.append("version '%s' points to a missing file: %s" % (vname, vpath))
        ctl = cfg.get("control")
        if ctl is None or ctl not in versions:
            warns.append("no control arm (a version with no rule); without it you cannot tell "
                         "whether the rule changes anything")
        elif versions[ctl] is not None:
            warns.append("control '%s' has instructions in it; the cleanest control is no rule" % ctl)
        texts = [(ev / p).read_text().strip() for p in versions.values()
                 if p and (ev / p).is_file()]
        for vname, vpath in versions.items():
            if vpath and (ev / vpath).is_file():
                body = (ev / vpath).read_text()
                if body.strip().startswith("<") and body.strip().endswith(">"):
                    errors.append("version '%s' still holds the template placeholder" % vname)
        if len(texts) != len(set(texts)):
            warns.append("two versions have identical text")

    runs = cfg.get("runs")
    if not isinstance(runs, int) or runs < 1:
        errors.append("runs must be a whole number of 1 or more")
    elif runs < 5:
        warns.append("runs is %d; one run can pass by luck, use 5 per version" % runs)

    graders = cfg["graders"]
    if not isinstance(graders, list) or not graders:
        errors.append("add at least one grader")
        graders = []
    names = set()
    has_outcome = False
    for g in graders:
        gname, gtype = g.get("name"), g.get("type")
        if not gname:
            errors.append("a grader has no name")
        elif gname in names:
            errors.append("duplicate grader name: %s" % gname)
        names.add(gname)
        if gtype == "command":
            has_outcome = True
            cmd = g.get("cmd", "")
            if not cmd:
                errors.append("grader '%s' has no cmd" % gname)
            if cfg["repo"] and cfg["repo"].rstrip("/") in cmd:
                errors.append("grader '%s': check scripts must live outside the repo copy the agent "
                              "can edit" % gname)
        elif gtype == "order":
            specs = g.get("events") or []
            if len(specs) < 2:
                errors.append("order grader '%s' needs at least two events" % gname)
            for s in specs:
                if s.get("kind") not in ("edit", "bash"):
                    errors.append("order grader '%s': event kind must be edit or bash" % gname)
                else:
                    for rk in ("path_regex", "command_regex", "not_path_regex"):
                        if rk in s:
                            try:
                                re.compile(s[rk])
                            except re.error as exc:
                                errors.append("order grader '%s': bad regex %s: %s" % (gname, rk, exc))
        else:
            errors.append("grader '%s' has unknown type '%s' (use command or order)" % (gname, gtype))
    if graders and not has_outcome:
        warns.append("only trajectory graders; check the outcome first and add an order check only "
                     "when the rule is about the order of the steps")
    if cfg.get("isolate_home") is False:
        warns.append("isolate_home is off; your own skills, memory and CLAUDE.md can leak into the "
                     "runs (a container is the stronger clean room)")
    cmd = cfg.get("command", "")
    if "{prompt" in cmd:
        warns.append("the prompt is sent on stdin; remove {prompt} placeholders from command")
    return errors, warns


# ----------------------------------------------------------------------------- transcripts

def _result_text(block):
    content = block.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(str(c.get("text", "")) for c in content if isinstance(c, dict))
    return ""


def _result_failed(block):
    if block.get("is_error") is True:
        return True
    return bool(re.match(r"\s*Exit code:? [1-9]", _result_text(block)))


def load_events(transcript, strip_prefix=None):
    """Read a Claude Code stream-json transcript into an ordered list of tool events."""
    events, pending, bad = [], {}, 0
    for line in Path(transcript).read_text(errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            bad += 1
            continue
        msg = obj.get("message") if isinstance(obj, dict) else None
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                name, inp = block.get("name", ""), block.get("input") or {}
                if name in EDIT_TOOLS:
                    path = inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or ""
                    if strip_prefix and path.startswith(strip_prefix):
                        path = path[len(strip_prefix):].lstrip("/")
                    ev = {"kind": "edit", "path": path}
                elif name == "Bash":
                    ev = {"kind": "bash", "command": inp.get("command", "")}
                else:
                    ev = {"kind": "tool", "name": name}
                ev["failed"] = None
                events.append(ev)
                if block.get("id"):
                    pending[block["id"]] = ev
            elif block.get("type") == "tool_result":
                ev = pending.get(block.get("tool_use_id"))
                if ev is not None:
                    ev["failed"] = _result_failed(block)
    return events, bad


def _match(spec, ev):
    if ev["kind"] != spec.get("kind"):
        return False
    if ev["kind"] == "edit":
        path = ev.get("path", "")
        if spec.get("path_regex") and not re.search(spec["path_regex"], path):
            return False
        if spec.get("not_path_regex") and re.search(spec["not_path_regex"], path):
            return False
        return True
    if spec.get("command_regex") and not re.search(spec["command_regex"], ev.get("command", "")):
        return False
    want = spec.get("result", "any")
    if want == "fail":
        return ev["failed"] is True
    if want == "pass":
        return ev["failed"] is False
    return True


def check_order(events, specs):
    """Pass when the events happen in the listed order. `first: true` means the FIRST such
    event in the whole run must come after the previous one; otherwise the earliest match
    after the previous one is used."""
    prev, prev_name, steps = -1, None, []
    for spec in specs:
        name = spec.get("name", spec.get("kind"))
        idxs = [i for i, e in enumerate(events) if _match(spec, e)]
        if not idxs:
            return False, "never happened: %s" % name
        if spec.get("first"):
            i = idxs[0]
            if i <= prev:
                return False, "%s (step %d) came before %s (step %d)" % (name, i + 1, prev_name, prev + 1)
        else:
            later = [i for i in idxs if i > prev]
            if not later:
                return False, "no %s after %s (step %d)" % (name, prev_name, prev + 1)
            i = later[0]
        steps.append("%s @%d" % (name, i + 1))
        prev, prev_name = i, name
    return True, "in order: " + "; ".join(steps)


# ----------------------------------------------------------------------------- running

def _fill(text, values):
    for k, v in values.items():
        text = text.replace("{" + k + "}", v)
    return text


def run_graders(cfg, evaldir, workdir, transcript, strip_prefix):
    ev = Path(evaldir).resolve()
    fixture = (ev / cfg["repo"]).resolve()
    vals = {"workdir": shlex.quote(str(workdir)) if workdir else "''",
            "fixture": shlex.quote(str(fixture)), "evaldir": shlex.quote(str(ev)),
            "transcript": shlex.quote(str(transcript))}
    results = []
    events = None
    for g in cfg["graders"]:
        if g["type"] == "command":
            if not workdir or not Path(workdir).is_dir():
                results.append({"name": g["name"], "type": "command", "passed": False,
                                "detail": "working copy no longer exists; re-run instead of re-grading"})
                continue
            try:
                p = subprocess.run(_fill(g["cmd"], vals), shell=True, cwd=str(ev),
                                   capture_output=True, text=True, timeout=g.get("timeout_s", 300))
                tail = (p.stdout + p.stderr).strip()[-300:]
                results.append({"name": g["name"], "type": "command", "passed": p.returncode == 0,
                                "detail": "exit %d %s" % (p.returncode, tail)})
            except subprocess.TimeoutExpired:
                results.append({"name": g["name"], "type": "command", "passed": False,
                                "detail": "grader timed out"})
        else:
            if events is None:
                events, _bad = load_events(transcript, strip_prefix)
            ok, detail = check_order(events, g["events"])
            results.append({"name": g["name"], "type": "order", "passed": ok, "detail": detail})
    return results


def _env_for(cfg, home):
    if not cfg["isolate_home"]:
        return dict(os.environ)
    env = {k: os.environ[k] for k in cfg["pass_env"] if k in os.environ}
    env["HOME"] = str(home)
    env["XDG_CONFIG_HOME"] = str(Path(home) / ".config")
    return env


def run_one(cfg, evaldir, version, idx, outdir, model, keep_work):
    ev = Path(evaldir).resolve()
    run_dir = Path(outdir) / version / str(idx)
    run_dir.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="rule-eval-"))
    work, home = tmp / "work", tmp / "home"
    home.mkdir()
    shutil.copytree(ev / cfg["repo"], work, symlinks=True)
    for n in INSTRUCTION_NAMES:
        if (work / n).exists():
            (work / n).unlink()
    vpath = cfg["versions"][version]
    if vpath is not None:
        dest = work / cfg["instruction_file"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ev / vpath, dest)
    prompt = (ev / cfg["prompt_file"]).read_text()
    vals = {"evaldir": shlex.quote(str(ev)), "model": shlex.quote(model or "")}
    cmd = _fill(cfg["command"], vals)
    started = time.time()
    status, detail = "graded", ""
    try:
        p = subprocess.run(cmd, shell=True, cwd=str(work), input=prompt, capture_output=True,
                           text=True, timeout=cfg["timeout_s"], env=_env_for(cfg, home))
        (run_dir / "transcript.jsonl").write_text(p.stdout)
        (run_dir / "stderr.txt").write_text(p.stderr)
        if p.returncode != 0:
            status, detail = "error", "agent command exited %d" % p.returncode
    except subprocess.TimeoutExpired as exc:
        (run_dir / "transcript.jsonl").write_text((exc.stdout or b"").decode("utf-8", "replace")
                                                   if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
        status, detail = "error", "agent command timed out after %ss" % cfg["timeout_s"]
    seconds = round(time.time() - started, 1)
    meta = {"version": version, "run": idx, "model": model, "workdir": str(work),
            "seconds": seconds, "status": status}
    if status == "graded":
        results = run_graders(cfg, ev, work, run_dir / "transcript.jsonl", str(work))
        grade = {"status": "graded", "passed": all(r["passed"] for r in results), "graders": results}
    else:
        grade = {"status": "error", "passed": False, "graders": [], "detail": detail}
    grade.update({"version": version, "run": idx, "seconds": seconds})
    (run_dir / "run.json").write_text(json.dumps(meta, indent=1))
    (run_dir / "grade.json").write_text(json.dumps(grade, indent=1))
    if keep_work:
        shutil.copytree(work, run_dir / "work", symlinks=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return grade


def cmd_run(args):
    cfg = load_config(args.dir)
    errors, warns = validate(cfg, args.dir)
    for w in warns:
        print("WARN  " + w)
    if errors:
        for e in errors:
            print("ERROR " + e)
        print("fix the eval first (rule_eval.py lint %s)" % args.dir)
        return 2
    versions = [args.only] if args.only else list(cfg["versions"])
    for v in versions:
        if v not in cfg["versions"]:
            print("ERROR unknown version: %s" % v)
            return 2
    runs = args.runs or cfg["runs"]
    label = args.label or args.model or "default"
    total = len(versions) * runs
    print("plan: %d versions x %d runs = %d agent runs, label '%s'" % (len(versions), runs, total, label))
    if args.dry_run:
        print("dry run; nothing started")
        return 0
    outdir = Path(args.dir) / "runs" / label
    for v in versions:
        for i in range(1, runs + 1):
            g = run_one(cfg, args.dir, v, i, outdir, args.model, args.keep_work)
            mark = "PASS" if g["passed"] else ("ERROR" if g["status"] == "error" else "fail")
            print("  %-10s run %d  %s  (%ss)" % (v, i, mark, g["seconds"]))
    return cmd_score(argparse.Namespace(dir=args.dir, label=label, baseline=None,
                                        save_baseline=False, json=False))


def cmd_grade(args):
    cfg = load_config(args.dir)
    label = args.label or "default"
    base = Path(args.dir) / "runs" / label
    if not base.is_dir():
        print("ERROR no runs under %s" % base)
        return 2
    n = 0
    for gpath in sorted(base.glob("*/*/grade.json")):
        run_dir = gpath.parent
        transcript = run_dir / "transcript.jsonl"
        meta = json.loads((run_dir / "run.json").read_text()) if (run_dir / "run.json").exists() else {}
        if meta.get("status") == "error" or not transcript.exists():
            continue
        work = run_dir / "work"
        results = run_graders(cfg, args.dir, work if work.is_dir() else None, transcript,
                              meta.get("workdir"))
        old = json.loads(gpath.read_text())
        old.update({"passed": all(r["passed"] for r in results), "graders": results})
        gpath.write_text(json.dumps(old, indent=1))
        n += 1
    print("re-graded %d runs under %s" % (n, base))
    return cmd_score(argparse.Namespace(dir=args.dir, label=label, baseline=None,
                                        save_baseline=False, json=False))


# ----------------------------------------------------------------------------- scoring

def collect(evaldir, label=None):
    """-> {label: {version: {"passed": n, "total": n, "errors": n}}}"""
    root = Path(evaldir) / "runs"
    out = {}
    if not root.is_dir():
        return out
    for ldir in sorted(p for p in root.iterdir() if p.is_dir()):
        if label and ldir.name != label:
            continue
        for gpath in sorted(ldir.glob("*/*/grade.json")):
            g = json.loads(gpath.read_text())
            slot = out.setdefault(ldir.name, {}).setdefault(
                g["version"], {"passed": 0, "total": 0, "errors": 0})
            slot["total"] += 1
            slot["passed"] += 1 if g.get("passed") else 0
            slot["errors"] += 1 if g.get("status") == "error" else 0
    return out


def rate(slot):
    return slot["passed"] / slot["total"] if slot["total"] else 0.0


def bar(slot, width=10):
    n = round(rate(slot) * width)
    return "#" * n + "." * (width - n)


def judge_rule(cfg, table):
    """Plain-language reading of one label's table. Returns a list of lines."""
    lines = []
    control = cfg.get("control")
    if not control or control not in table:
        return ["no control arm was run, so the table cannot say whether a rule changes anything"]
    ctl = rate(table[control])
    for v, slot in table.items():
        if v == control:
            continue
        r = rate(slot)
        if r - ctl >= MIN_DELTA:
            lines.append("%s: changes behavior (%d/%d vs %d/%d without). It earns its place for this model."
                         % (v, slot["passed"], slot["total"], table[control]["passed"], table[control]["total"]))
        elif ctl >= HIGH_RATE and r >= HIGH_RATE:
            lines.append("%s: the model already does this without the rule (%d/%d). Candidate to delete "
                         "for this model; rerun after a model change." % (
                             v, table[control]["passed"], table[control]["total"]))
        elif r < LOW_RATE and ctl < LOW_RATE:
            lines.append("%s: the rule does not work (%d/%d), or the grader is wrong. Read three "
                         "transcripts before trusting this." % (v, slot["passed"], slot["total"]))
        elif ctl - r >= MIN_DELTA:
            lines.append("%s: scores worse than no rule (%d/%d vs %d/%d). Read the transcripts; the "
                         "rule may be confusing the agent." % (v, slot["passed"], slot["total"],
                                                               table[control]["passed"], table[control]["total"]))
        else:
            lines.append("%s: no clear difference from no rule (%d/%d vs %d/%d). Add runs before "
                         "deciding." % (v, slot["passed"], slot["total"],
                                        table[control]["passed"], table[control]["total"]))
    return lines


def compare(table, base):
    """Compare one label's table with the saved baseline for the same label."""
    out, regressed = [], False
    for v, slot in table.items():
        old = base.get(v)
        if not old:
            out.append("%s: no baseline yet" % v)
            continue
        d = rate(slot) - (old["passed"] / old["total"] if old["total"] else 0.0)
        before = "%d/%d" % (old["passed"], old["total"])
        after = "%d/%d" % (slot["passed"], slot["total"])
        if d <= -MIN_DELTA:
            out.append("%s: REGRESSION %s -> %s. The change broke the behavior." % (v, before, after))
            regressed = True
        elif d >= MIN_DELTA:
            out.append("%s: improvement %s -> %s. The change works; keep it." % (v, before, after))
        else:
            out.append("%s: no regression %s -> %s (inside the noise of a small sample)." % (v, before, after))
    return out, regressed


def cmd_score(args):
    cfg = load_config(args.dir)
    data = collect(args.dir, args.label)
    if not data:
        print("ERROR no graded runs found under %s/runs" % args.dir)
        return 2
    base_path = Path(args.baseline) if args.baseline else Path(args.dir) / "baseline.json"
    baseline = json.loads(base_path.read_text()) if base_path.exists() else None
    any_regression = False
    report = {}
    for label, table in data.items():
        print("\nmodel/label: %s" % label)
        for v, slot in table.items():
            extra = "  (%d errored)" % slot["errors"] if slot["errors"] else ""
            print("  %-12s %s  %d/%d%s" % (v, bar(slot), slot["passed"], slot["total"], extra))
            if slot["total"] < 5:
                print("    note: %d runs is thin; one run can pass by luck, use 5" % slot["total"])
            if slot["errors"]:
                print("    WARN: errored runs count as not passed; fix the harness and re-run them")
        verdicts = judge_rule(cfg, table)
        for line in verdicts:
            print("  -> " + line)
        report[label] = {"table": table, "verdicts": verdicts}
        if baseline is not None and label in baseline.get("labels", {}):
            lines, regressed = compare(table, baseline["labels"][label])
            any_regression = any_regression or regressed
            print("  vs baseline:")
            for line in lines:
                print("    " + line)
            report[label]["baseline"] = lines
    if baseline is None:
        print("\nno baseline.json yet; this score can become it with --save-baseline")
    if args.save_baseline:
        path = Path(args.dir) / "baseline.json"
        path.write_text(json.dumps({"saved": time.strftime("%Y-%m-%d %H:%M"),
                                    "labels": {l: t for l, t in data.items()}}, indent=1))
        print("saved baseline: %s" % path)
    if args.json:
        print(json.dumps(report, indent=1))
    return 1 if any_regression else 0


# ----------------------------------------------------------------------------- init / lint

def cmd_init(args):
    d = Path(args.dir)
    if (d / "eval.json").exists():
        print("ERROR %s/eval.json already exists" % d)
        return 2
    for sub in ("fixture/repo", "versions", "checks"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    cfg = json.loads(json.dumps(TEMPLATE))
    cfg["name"] = args.name or d.name
    (d / "eval.json").write_text(json.dumps(cfg, indent=2) + "\n")
    (d / "prompt.txt").write_text("<paste a real request or bug report in the user's own words; "
                                  "never mention the rule>\n")
    (d / "versions" / "rule.md").write_text("<the rule, verbatim>\n")
    (d / "versions" / "short.md").write_text("<the shortest wording of the same rule>\n")
    (d / "checks" / "outcome.sh").write_text("#!/usr/bin/env bash\n# $1 = working copy after the run, "
                                             "$2 = pristine fixture. Exit 0 = pass.\necho TODO >&2\nexit 1\n")
    (d / ".gitignore").write_text("runs/\n__pycache__/\n")
    print("scaffolded %s. Fill in the placeholders, put the fixture repo in fixture/repo, then: "
          "rule_eval.py lint %s" % (d, d))
    return 0


def cmd_lint(args):
    try:
        cfg = load_config(args.dir)
    except EvalError as exc:
        print("ERROR " + str(exc))
        return 2
    errors, warns = validate(cfg, args.dir)
    for e in errors:
        print("ERROR " + e)
    for w in warns:
        print("WARN  " + w)
    print("%d error(s), %d warning(s)" % (len(errors), len(warns)))
    return 2 if errors else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("dir"); p.add_argument("--name")
    p = sub.add_parser("lint"); p.add_argument("dir")
    p = sub.add_parser("run"); p.add_argument("dir")
    p.add_argument("--label"); p.add_argument("--model"); p.add_argument("--only")
    p.add_argument("--runs", type=int); p.add_argument("--keep-work", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("grade"); p.add_argument("dir"); p.add_argument("--label")
    p = sub.add_parser("score"); p.add_argument("dir"); p.add_argument("--label")
    p.add_argument("--baseline"); p.add_argument("--save-baseline", action="store_true")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        return {"init": cmd_init, "lint": cmd_lint, "run": cmd_run, "grade": cmd_grade,
                "score": cmd_score}[args.cmd](args)
    except EvalError as exc:
        print("ERROR " + str(exc))
        return 2


if __name__ == "__main__":
    sys.exit(main())
