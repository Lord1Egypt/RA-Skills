#!/usr/bin/env python3
"""ForgeOne Check: runs a project's checks in a clean copy and writes what it saw.

Run from the project folder: python clean_check.py <command> [gate ids]

  check      validate .forgeone/plan.json
  run [ids]  run checks in the project folder (quick pass)
  prove      install and run every check in a clean copy, then write CLEAN_CHECK.md
  report     rewrite CLEAN_CHECK.md from recorded evidence

Exit codes: 0 good, 1 failed, 2 works with gaps, 3 bad plan.
Opens no network connection itself and never edits your source files.
"""
import argparse, contextlib, datetime, hashlib, json, os, re, shlex, shutil
import signal, subprocess, sys, tempfile, time
from pathlib import Path

WINDOWS = os.name == "nt"
STATE = ".forgeone"
REPORT = "CLEAN_CHECK.md"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", "target",
             ".next", ".nuxt", ".output", "coverage", ".pytest_cache", ".mypy_cache",
             ".ruff_cache", ".turbo", ".gradle", "vendor", STATE}
CODE = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".go", ".rs", ".java", ".kt",
        ".rb", ".php", ".cs", ".swift"}
MARKUP = {".html", ".vue", ".svelte"}
ADDED = r"(^|/)\.(claude|agents|cursor|codex)/skills/"  # installed skills are not the project's own code
# Gates see only these variables, so a check cannot pass because of a key or
# database address that exists on this machine but not on the next one.
KEEP_ENV = set("""PATH PATHEXT SYSTEMROOT SYSTEMDRIVE WINDIR COMSPEC TEMP TMP TMPDIR HOME USERPROFILE
HOMEDRIVE HOMEPATH APPDATA LOCALAPPDATA PROGRAMDATA PROGRAMFILES PROGRAMFILES(X86) PROGRAMW6432 LANG
LC_ALL USER USERNAME LOGNAME SHELL JAVA_HOME GOPATH GOROOT GOCACHE CARGO_HOME RUSTUP_HOME ANDROID_HOME
DOTNET_ROOT NVM_DIR VOLTA_HOME PYENV_ROOT SSL_CERT_FILE NODE_EXTRA_CA_CERTS HTTP_PROXY HTTPS_PROXY
NO_PROXY PLAYWRIGHT_BROWSERS_PATH XDG_CACHE_HOME DISPLAY PROCESSOR_ARCHITECTURE""".split())
# (pattern for passed tests, how to combine several matches)
COUNTS = [(r"^\s*Tests:?\s+.*?(\d+) passed", sum),
          (r"^(?:#|\u2139) pass (\d+)", sum), (r"\b(\d+) passing\b", sum),
          (r"\b(\d+) passed\b", sum), (r"^Ran (\d+) tests?", sum),
          (r"Tests run: (\d+), Failures: 0, Errors: 0, Skipped: 0", max), (r"\bPassed:\s+(\d+)", sum), (r"^OK \((\d+) tests?", sum),
          (r"^(\d+) examples?, 0 failures", sum)]
FAILURES = r"\b(\d+) failed\b|^(?:#|\u2139) fail (\d+)|\b(\d+) failing\b"
SMELLS = [("Skipped or focused test", r"\b(?:it|test|describe)\.(?:only|skip|todo)\(|\bx(?:it|describe)\(|@pytest\.mark\.(?:skip|xfail)|@unittest\.(?:skip|expectedFailure)"),
          ("Unfinished code", r"\b(?:TODO|FIXME)\b|NotImplementedError|(?i:not implemented yet|coming soon|lorem ipsum)"),
          ("Possible secret", r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|sk_live_[A-Za-z0-9]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY")]


class PlanError(Exception):
    pass


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def is_test_path(path):
    return bool(re.search(r"(^|/)(tests?|__tests__|spec|e2e|acceptance)/|[._-](test|spec)\.|(^|/)(test_|conftest)", path))


def command_problems(cmd):
    if not isinstance(cmd, str) or not cmd.strip():
        return ["needs a command string."]
    try:
        words = shlex.split(cmd)
    except ValueError as err:
        return ["cannot parse %r: %s" % (cmd, err)]
    if any(w in ("&&", "||", "|", ";", ">", ">>", "<") for w in words):
        return ["%r uses shell operators. Use one command per gate or a package script." % cmd]
    if words[0] in ("echo", "true", ":", "exit", "printf", "sleep"):
        return ["%r cannot fail, so it proves nothing." % cmd]
    return []


def stop(proc):
    """End a process and everything it started."""
    if WINDOWS:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    else:
        with contextlib.suppress(OSError):
            os.killpg(proc.pid, signal.SIGKILL)
    with contextlib.suppress(subprocess.TimeoutExpired):
        proc.wait(10)


def excerpt(text):
    """The first error with its context, then the last lines. Full output stays in the log."""
    lines = [l.rstrip()[:200] for l in text.splitlines() if l.strip()]
    first = next((i for i, l in enumerate(lines) if re.search(r"(?i)\berror\b|\w+Error|\bfail(ed|ure)?\b|not ok|\u2716|\u2717|\u00d7|panicked", l)
                  and not re.search(r"\b0 fail|fail 0\b", l)), max(0, len(lines) - 14))
    head = lines[first:first + 14]
    rest = lines[max(first + 14, len(lines) - 5):]
    return "\n".join(head + (["..."] + rest if rest else []))


def count(text, custom=None):
    for pattern, combine in ([(custom, sum)] if custom else COUNTS):
        hits = re.findall(pattern, text, re.M)
        if hits:  # unittest prints how many ran, so take off those that did not pass
            other = re.findall(r"\b(?:failures|errors|skipped|successes)=(\d+)", text) if pattern.startswith("^Ran") else []
            return combine(int(h) for h in hits) - sum(map(int, other))
    return len(re.findall(r"^--- PASS|^ok\s+\S+\s+(?:[\d.]+s|\(cached\))", text, re.M)) or None  # Go


class Project:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.state = self.root / STATE
        self.logs = self.state / "logs"
        path = self.state / "plan.json"
        if not path.exists():
            raise PlanError("No %s/plan.json in %s. Write the plan first." % (STATE, self.root))
        try:
            self.plan = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as err:
            raise PlanError("plan.json is not valid JSON: %s" % err)
        self.gates = {g.get("id"): g for g in self.plan.get("gates", [])}
        store = self.state / "evidence.json"
        self.evidence = json.loads(store.read_text(encoding="utf-8")) if store.exists() else {}

    def save(self):
        self.logs.mkdir(parents=True, exist_ok=True)
        (self.state / ".gitignore").write_text("logs/\n", encoding="utf-8")
        (self.state / "evidence.json").write_text(json.dumps(self.evidence, indent=1), encoding="utf-8")

    # ---- plan ---------------------------------------------------------------
    def problems(self):
        found, plan, criteria = [], self.plan, self.plan.get("criteria", [])
        if not self.gates:
            found.append("No gates. Add at least one command that can fail.")
        elif not any(g.get("kind") == "test" for g in self.gates.values()):
            found.append("No gate has kind 'test'. A build that compiles is not proof that it works.")
        if not criteria:
            found.append("No criteria. List what the user asked for, one entry per requirement.")
        for gid, gate in self.gates.items():
            if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", str(gid)):
                found.append("Gate id %r must be lowercase letters, digits, - or _." % gid)
            if not gate.get("blocked"):
                commands = [gate.get("run")] + ([gate["serve"]] if gate.get("serve") else [])
                found += ["Gate %s: %s" % (gid, p) for cmd in commands for p in command_problems(cmd)]
                if gate.get("serve") and not gate.get("ready"):
                    found.append("Gate %s: 'serve' needs 'ready', text the server prints once it is up." % gid)
        found += ["Setup: %s" % p for cmd in plan.get("setup", []) for p in command_problems(cmd)]
        for c in criteria:
            if not c.get("id") or not c.get("text"):
                found.append("Every criterion needs an id and text: %r" % c)
            if not c.get("gates") and not c.get("manual"):
                found.append("%s has no gate. Name one, or set 'manual' to why it cannot be checked." % c.get("id"))
            found += ["%s points at unknown gate %r." % (c.get("id"), g) for g in c.get("gates", []) if g not in self.gates]
        return found

    # ---- files --------------------------------------------------------------
    def files(self):
        """Source files a new user would receive: what git would include, else a filtered walk."""
        names = []
        if shutil.which("git"):
            out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=str(self.root),
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if out.returncode == 0:
                names = [n for n in out.stdout.decode("utf-8", "replace").split("\0") if n]
        if not names:
            for base, dirs, found in os.walk(str(self.root)):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.endswith(".egg-info")]
                rel = Path(base).relative_to(self.root)
                names += [(rel / f).as_posix() for f in found if f != ".env" and not f.endswith(".pyc")]
        return sorted(n for n in set(names) if n != REPORT and not n.startswith(STATE + "/")
                      and "node_modules/" not in n and (self.root / n).is_file())

    def fingerprint(self):
        total = hashlib.sha256()
        for name in self.files():
            total.update(name.encode() + b"\0" + hashlib.sha256((self.root / name).read_bytes()).digest())
        return total.hexdigest()[:12]

    # ---- running ------------------------------------------------------------
    def env(self):
        allowed = KEEP_ENV | {n.upper() for n in self.plan.get("pass_env", [])}
        env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
        env.update({k: str(v) for k, v in self.plan.get("env", {}).items()})
        env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
        return env

    def argv(self, cmd, cwd):
        words = shlex.split(cmd)
        if "{python}" in cmd:
            local = cwd / ".venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
            words = [w.replace("{python}", str(local if local.exists() else sys.executable)) for w in words]
        found = shutil.which(words[0]) or shutil.which(str(cwd / words[0]))
        if not found:
            raise FileNotFoundError("%s is not installed or not on PATH" % words[0])
        return [found] + words[1:]

    def spawn(self, cmd, cwd, log):
        extra = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if WINDOWS else {"start_new_session": True}
        return subprocess.Popen(self.argv(cmd, cwd), cwd=str(cwd), env=self.env(), stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, **extra)

    def answers(self, gate, cwd):
        """Does the check pass with our server not running? Then another program is answering."""
        probe = self.spawn(gate["run"], cwd, subprocess.DEVNULL)
        try:
            return probe.wait(10) == 0
        except subprocess.TimeoutExpired:
            stop(probe)
            return False

    def execute(self, gate, cwd, tag=""):
        """Run one gate. Returns its evidence record."""
        gid = gate["id"]
        record = {"command": str(gate.get("run")).replace("{python}", "python"), "at": now(), "status": "failed", "tests": None}
        if gate.get("blocked"):
            return dict(record, status="blocked", why=gate["blocked"])
        self.logs.mkdir(parents=True, exist_ok=True)
        path = self.logs / ("%s%s.log" % (gid, tag))
        limit, server, start = float(gate.get("timeout", 300)), None, time.time()
        try:
            if gate.get("serve"):
                if gate.get("kind") != "test" and self.answers(gate, cwd):
                    return dict(record, why="This check already passes before the server starts. Is the port in use?", seconds=0)
                server_log = self.logs / ("%s%s.server.log" % (gid, tag))
                with open(str(server_log), "wb") as out:
                    server = self.spawn(gate["serve"], cwd, out)
                while gate["ready"] not in read(server_log):
                    if server.poll() is not None or time.time() - start > min(limit, 90):
                        state = "exited" if server.poll() is not None else "never became ready"
                        return dict(record, why="Server %s before printing %r." % (state, gate["ready"]),
                                    tail=excerpt(read(server_log)),
                                    seconds=round(time.time() - start, 1))
                    time.sleep(0.2)
            with open(str(path), "wb") as out:
                proc = self.spawn(gate["run"], cwd, out)
            try:
                record["exit"] = proc.wait(limit)
            except subprocess.TimeoutExpired:
                stop(proc)
                record["why"] = "Timed out after %ds." % limit
        except OSError as err:
            return dict(record, why=str(err), seconds=0)
        finally:
            if server:
                stop(server)
        text = re.sub(r"\x1b\[[0-9;]*m", "", read(path))
        record["seconds"] = round(time.time() - start, 1)
        if gate.get("kind") == "test":
            record["tests"] = count(text, gate.get("count"))
            skipped = re.findall(r"\b(\d+) (?:skipped|todo|pending)\b|^(?:#|\u2139) skipped (\d+)|\bskipped=(\d+)", text, re.M)
            record["skipped"] = sum(int("".join(hit)) for hit in skipped)
            bad = [int("".join(hit)) for hit in re.findall(FAILURES, text, re.M)]
            own = [int(n) for n in re.findall(r"(?<!expected )(?:failures|errors)=(\d+)", text)]  # Python unittest
            record["failing"] = sum(own) if own else bad[-1] if bad else 0
        if record.get("exit") == 0:
            if gate.get("kind") == "test" and not record["tests"]:
                record["why"] = "Exited 0 but no passing test was reported, so nothing was tested."
            else:
                record["status"] = "passed"
        if record["status"] == "failed":
            record.setdefault("why", "Exit code %s." % record.get("exit"))
            record["tail"] = excerpt(text)
        return record

    def note(self, record, gid, where):
        tally = self.evidence.setdefault("tally", {}).setdefault(gid, {"runs": 0, "failures": 0})
        tally["runs"] += 1
        tally["failures"] += record["status"] == "failed"
        shown = "" if record["tests"] is None and not record.get("failing") else \
            " (%d passed%s)" % (record["tests"] or 0, ", %d failed" % record["failing"] if record.get("failing") else "")
        print("%-8s %-14s %ss%s %s" % (record["status"].upper(), gid, record.get("seconds", 0), shown, record.get("why", "")))
        if record["status"] == "failed" and record.get("tail"):
            print("  | " + "\n  | ".join(record["tail"].splitlines()[:20]))

    # ---- commands -----------------------------------------------------------
    def run_gates(self, ids, slot):
        results = {}
        for gid in ids or list(self.gates):
            if gid not in self.gates:
                raise PlanError("Unknown gate %r. Known: %s" % (gid, ", ".join(self.gates)))
            results[gid] = self.execute(self.gates[gid], self.root)
            self.note(results[gid], gid, slot)
        self.evidence.setdefault(slot, {}).update(results)
        self.save()
        return results

    def prove(self):
        started, mark, names = time.time(), self.fingerprint(), self.files()
        work = Path(tempfile.mkdtemp(prefix="forgeone-"))
        proof = {"at": now(), "fingerprint": mark, "files": len(names), "gates": {}, "setup": []}
        try:
            for name in names:
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(str(self.root / name), str(work / name))
            print("Clean copy: %d files, no installed packages, minimal environment." % len(names))
            commands = self.plan.get("setup", [])
            if "{python}" in json.dumps(self.plan):
                commands = ["{python} -m venv .venv"] + commands
            ready = True
            for i, cmd in enumerate(commands, 1):
                record = self.execute({"id": "setup-%d" % i, "run": cmd, "timeout": 900}, work, ".clean")
                self.note(record, "setup-%d" % i, "prove")
                proof["setup"].append(record)
                ready = record["status"] == "passed"
                if not ready:
                    break
            for gid, gate in self.gates.items():
                record = self.execute(gate, work, ".clean") if ready or gate.get("blocked") else \
                    {"command": gate["run"], "status": "not run", "tests": None, "why": "Setup failed."}
                self.note(record, gid, "prove")
                proof["gates"][gid] = record
        finally:
            shutil.rmtree(str(work), ignore_errors=True)
        proof["smells"] = self.smells(names)
        proof["seconds"] = round(time.time() - started, 1)
        self.evidence["proof"] = proof
        self.save()
        return self.report()

    def smells(self, names):
        found = {"Environment file in source": [n for n in names if Path(n).name == ".env"]}
        for name in names:
            if Path(name).suffix in CODE | MARKUP | {".json", ".yml", ".yaml", ".toml"} and not re.search(ADDED, name):
                for number, line in enumerate(read(self.root / name).splitlines(), 1):
                    for label, pattern in SMELLS:
                        if len(line) < 500 and re.search(pattern, line):
                            found.setdefault(label, []).append("%s:%d" % (name, number))
        return {label: spots for label, spots in found.items() if spots}

    def judge(self):
        """Verdict, per-criterion status and gaps, computed only from recorded evidence."""
        proof, gaps, broken, rows = self.evidence.get("proof"), [], [], []
        if not proof:
            return "FAILS CLEAN", [], ["`prove` has not been run."], []
        if proof["fingerprint"] != self.fingerprint():
            broken.append("The source changed after these checks ran. Run `prove` again.")
        results = proof["gates"]
        broken += ["Setup failed: `%s`" % s["command"] for s in proof["setup"] if s["status"] != "passed"]
        soft = {g for g, r in results.items() if r["status"] == "passed"}  # gates that do not block the verdict
        for gid, gate in self.gates.items():
            r = results.get(gid, {"status": "not run", "why": "Added to the plan after `prove`."})
            if gid not in soft:
                if r["status"] == "blocked" or gate.get("required") is False:
                    soft.add(gid)
                (gaps if gid in soft else broken).append("Check `%s` %s: %s" % (gid, r["status"], r.get("why", "")))
            if r.get("skipped"):
                gaps.append("Check `%s` skipped %d test(s)." % (gid, r["skipped"]))
        for c in self.plan.get("criteria", []):
            refs = c.get("gates", [])
            states = [results.get(g, {}).get("status", "not run") for g in refs]
            status = "unproven"
            if c.get("manual"):
                gaps.append("%s was not proven by a check: %s" % (c["id"], c["manual"]))
            elif not states or set(states) != {"passed"}:
                (gaps if set(refs) <= soft else broken).append("%s is unproven: %s" % (c["id"], c["text"]))
            else:
                status = "check passed"
            rows.append((c["id"], c["text"], status, refs))
        for label, spots in proof.get("smells", {}).items():
            gaps.append("%s: %s" % (label, ", ".join(spots[:6]) + (" and more" if len(spots) > 6 else "")))
        return "FAILS CLEAN" if broken else "WORKS WITH GAPS" if gaps else "WORKS CLEAN", rows, broken, gaps

    def report(self):
        verdict, rows, broken, gaps = self.judge()
        proof = self.evidence.get("proof", {"gates": {}})
        cell = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
        out = ["# Clean-copy check: %s" % self.plan.get("project", self.root.name), "", "**%s**" % verdict, ""]
        if proof.get("at"):
            out += ["Checked %s on a clean copy of %d source files (fingerprint `%s`), with nothing pre-installed and no "
                    "personal environment variables. Took %ss." % (proof["at"], proof["files"], proof["fingerprint"], proof["seconds"]), ""]
        if broken:
            out += ["## What fails for a new user", ""] + ["- " + b for b in broken] + [""]
        if rows:
            out += ["## Claims", "", "| | Claim | Result | Checked by |", "|---|---|---|---|"]
            out += ["| %s | %s | %s | %s |" % (i, cell(t), s, ", ".join(g) or "-") for i, t, s, g in rows] + [""]
        if proof["gates"]:
            out += ["## Checks", "", "| Check | Command | Result | Tests passed | Time | Runs / failures along the way |", "|---|---|---|---|---|---|"]
            for gid, r in proof["gates"].items():
                tally = self.evidence["tally"][gid]
                out.append("| %s | `%s` | %s | %s | %ss | %d / %d |" % (gid, cell(r["command"]), r["status"], "-" if r["tests"] is None else r["tests"],
                                                                      r.get("seconds", 0), tally["runs"], tally["failures"]))
            out.append("")
        out += ["## Known gaps", ""] + (["- " + g for g in gaps] or ["None found by these checks."]) + [""]
        steps = self.plan.get("setup", []) + [g["run"] for g in self.gates.values() if not g.get("blocked") and not g.get("serve")]
        out += ["## Check it yourself", "", "```"] + [c.replace("{python}", "python") for c in steps] + ["```", ""]
        used = list(self.plan.get("env", {})) + self.plan.get("pass_env", [])
        out += ["Environment variables used: `%s`." % "`, `".join(used), ""] if used else []
        (self.root / REPORT).write_text("\n".join(out), encoding="utf-8")
        print("\n%s  ->  %s" % (verdict, REPORT))
        for line in broken + gaps:
            print("- " + line)
        return {"WORKS CLEAN": 0, "WORKS WITH GAPS": 2}.get(verdict, 1)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["check", "run", "prove", "report"])
    parser.add_argument("gates", nargs="*")
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    try:
        project = Project(args.root)
        problems = project.problems()
        if problems:
            print("The plan needs fixing:\n- " + "\n- ".join(problems))
            return 3
        if args.command == "check":
            print("Plan is sound: %d criteria, %d gates." % (len(project.plan["criteria"]), len(project.gates)))
            return 0
        if args.command == "run":
            results = project.run_gates(args.gates, "run")
            return 0 if all(r["status"] != "failed" for r in results.values()) else 1
        return getattr(project, args.command)()
    except PlanError as err:
        print(err)
        return 3


if __name__ == "__main__":
    sys.exit(main())
