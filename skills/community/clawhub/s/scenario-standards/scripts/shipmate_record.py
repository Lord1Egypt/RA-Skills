#!/usr/bin/env python3
"""shipmate_record.py - the script-only data recorder shared by every Shipmate skill.

Every Shipmate skill ships a byte-identical copy of this file in its ``scripts/``
directory, so each skill can record data even when it is installed alone.

Rules enforced here:
  * Scripts are the only writers. Agents never hand-write records.
  * Facts are collected by this script and never accepted from the caller:
    time, git state, changed files, command exit codes and durations, file
    hashes, commit metadata, document structure.
  * Judgments (scenario, method, decisions, ...) are accepted only as typed,
    validated fields; unknown fields are rejected.
  * Storage is append-only JSON Lines. Every record carries ``seq`` and
    ``prev`` (sha256 of the previous line), so hand edits are detectable.
  * If the data directory is not writable the command fails (exit 4); it never
    falls back to a temporary directory.

Storage root: ${XDG_DATA_HOME:-~/.local/share}/workflow-orchestrator
(or the legacy dev-workflow directory when only that one exists):
    <project>/<work-item>.events.jsonl      one log per workflow work item
    <project>/skill-records-YYYY-MM.jsonl   records made outside a work item
    <project>/logs/                         full command output and stored reports

Usage:
  shipmate_record.py run    [--wi ID] [--step S] [--expect pass|fail] [--tag T]
                            [--timeout SEC] (-- CMD [ARG...] | --shell "CMD LINE")
  shipmate_record.py attach [--wi ID] [--step S] [--label L] FILE [FILE...]
  shipmate_record.py note   KIND [--wi ID] --data JSON|@FILE|-
  shipmate_record.py derive scope|tdd [--wi ID]
  shipmate_record.py commits [--wi ID] (--since REV | --last N)
  shipmate_record.py doc    PATH [--wi ID]
  shipmate_record.py verify [--wi ID | --file PATH]
  shipmate_record.py kinds

Exit codes: ``run`` returns the command's own exit code (124 on timeout).
Other commands: 0 ok, 1 verification failed, 2 invalid input (a ``rejected``
record is written when possible), 4 data directory not writable.
"""

import argparse
import contextlib
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
import time

RECORD_VERSION = 1
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
WI_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,120}$")

try:  # POSIX
    import fcntl

    def _lock(handle):
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)

    def _unlock(handle):
        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
except ImportError:  # pragma: no cover - Windows
    try:
        import msvcrt

        def _lock(handle):
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)

        def _unlock(handle):
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    except ImportError:
        def _lock(handle):
            return None

        def _unlock(handle):
            return None


class RecorderError(Exception):
    """Invalid input; nothing (except a rejected record) is written."""

    exit_code = 2


class NotWritable(RecorderError):
    exit_code = 4


# --------------------------------------------------------------------------- identity

def skill_identity(script_path=None):
    """Name and version of the skill that owns this copy (read from its SKILL.md)."""
    skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(script_path or __file__)))
    name, version = os.path.basename(skill_dir), None
    try:
        with open(os.path.join(skill_dir, "SKILL.md"), "r", encoding="utf-8") as handle:
            text = handle.read()
        match = re.search(r"^name:\s*([\w.-]+)", text, re.M)
        if match:
            name = match.group(1)
        match = re.search(r"^\s+version:\s*\"?([0-9][\w.\-]*)\"?", text, re.M)
        if match:
            version = match.group(1)
    except OSError:
        pass
    return {"name": name, "version": version, "dir": skill_dir}


SKILL = skill_identity()


def data_root():
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    current = os.path.join(base, "workflow-orchestrator")
    legacy = os.path.join(base, "dev-workflow")
    if not os.path.exists(current) and os.path.exists(legacy):
        return legacy
    return current


def _git(args, cwd=None, binary=False):
    try:
        result = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout if binary else result.stdout.decode("utf-8", "replace")


def repo_root(cwd=None):
    out = _git(["rev-parse", "--show-toplevel"], cwd)
    return out.strip() if out and out.strip() else os.path.abspath(cwd or os.getcwd())


def is_git(root):
    return _git(["rev-parse", "--git-dir"], root) is not None


def project_name(root=None):
    return os.path.basename(os.path.normpath(root or repo_root())) or "workspace"


def project_dir(root=None):
    return os.path.join(data_root(), project_name(root))


def project_dirs():
    root = data_root()
    try:
        names = sorted(os.listdir(root))
    except OSError:
        return []
    return [os.path.join(root, n) for n in names if not n.startswith(".") and os.path.isdir(os.path.join(root, n))]


def repo_id(root):
    return hashlib.sha256(os.path.realpath(root).encode("utf-8")).hexdigest()[:12]


# --------------------------------------------------------------------------- git facts

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _count_lines(path):
    try:
        with open(path, "rb") as handle:
            data = handle.read()
    except OSError:
        return 0
    if b"\0" in data[:8000]:
        return 0
    return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)


def git_state(root, base=None):
    """Facts about the working tree relative to ``base`` (default HEAD).

    ``files`` maps every path that differs from base (tracked or untracked) to
    the sha256 of its current content, or "<deleted>". The hash is independent
    of whether changes are committed, staged or not.
    """
    if not is_git(root):
        return None
    head_out = _git(["rev-parse", "HEAD"], root)
    head = head_out.strip() if head_out else None
    branch_out = _git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    base = base or head or EMPTY_TREE
    files, stats = {}, {}
    numstat = _git(["diff", "--numstat", "-z", "--no-renames", base], root, binary=True) or b""
    for entry in numstat.split(b"\0"):
        if not entry:
            continue
        parts = entry.decode("utf-8", "replace").split("\t", 2)
        if len(parts) != 3:
            continue
        ins = int(parts[0]) if parts[0].isdigit() else 0
        dels = int(parts[1]) if parts[1].isdigit() else 0
        stats[parts[2]] = [ins, dels]
    untracked = _git(["ls-files", "--others", "--exclude-standard", "-z"], root, binary=True) or b""
    for raw in untracked.split(b"\0"):
        if raw:
            path = raw.decode("utf-8", "replace")
            stats[path] = [_count_lines(os.path.join(root, path)), 0]
    store = os.path.realpath(data_root())
    for path in stats:
        full = os.path.join(root, path)
        if os.path.realpath(full).startswith(store + os.sep):
            continue
        files[path] = sha256_file(full) if os.path.isfile(full) else "<deleted>"
    stats = {p: s for p, s in stats.items() if p in files}
    return {
        "head": head,
        "branch": branch_out.strip() if branch_out else None,
        "base": base,
        "files": files,
        "stats": stats,
        "diff_hash": tree_hash(files),
    }


def tree_hash(files):
    lines = "\n".join("%s\0%s" % (p, h) for p, h in sorted(files.items()))
    return hashlib.sha256(lines.encode("utf-8")).hexdigest()


def compact_git(state):
    if state is None:
        return None
    ins = sum(s[0] for s in state["stats"].values())
    dels = sum(s[1] for s in state["stats"].values())
    return {"head": state["head"], "branch": state["branch"], "base": state["base"],
            "files": len(state["files"]), "insertions": ins, "deletions": dels,
            "diff_hash": state["diff_hash"]}


# --------------------------------------------------------------------------- storage

def read_log(path):
    records = []
    with open(path, "rb") as handle:
        for number, line in enumerate(handle, 1):
            line = line.rstrip(b"\n")
            if not line:
                continue
            try:
                records.append(json.loads(line.decode("utf-8")))
            except ValueError:
                raise RecorderError("%s line %d is not valid JSON" % (path, number))
    return records


def verify_chain(path):
    """Return a list of integrity problems (empty when the chain is intact)."""
    problems, prev, expected = [], "", 1
    try:
        with open(path, "rb") as handle:
            lines = [line.rstrip(b"\n") for line in handle if line.strip()]
    except OSError as error:
        return ["cannot read %s: %s" % (path, error)]
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line.decode("utf-8"))
        except ValueError:
            problems.append("line %d is not JSON" % number)
            prev = hashlib.sha256(line).hexdigest()
            continue
        if record.get("seq") != expected:
            problems.append("line %d: seq %r, expected %d" % (number, record.get("seq"), expected))
        if record.get("prev") != prev:
            problems.append("line %d: hash chain broken (record edited, inserted or removed)" % number)
        if canonical(record) != line:
            problems.append("line %d: not in canonical script form" % number)
        prev = hashlib.sha256(line).hexdigest()
        expected += 1
    return problems


def canonical(record):
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


class Log(object):
    """An exclusively locked, append-only log opened inside ``open_log``."""

    def __init__(self, path, handle, records, last_line):
        self.path, self._handle, self.records, self._last = path, handle, records, last_line

    def append(self, record):
        record = dict(record)
        record["seq"] = (self.records[-1]["seq"] + 1) if self.records else 1
        record["prev"] = hashlib.sha256(self._last).hexdigest() if self._last else ""
        line = canonical(record)
        self._handle.write(line + b"\n")
        self._handle.flush()
        os.fsync(self._handle.fileno())
        self.records.append(record)
        self._last = line
        return record

    def next_seq(self):
        return (self.records[-1]["seq"] + 1) if self.records else 1


def ensure_dir(path):
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as error:
        raise NotWritable(not_writable_message(path, error))
    if not os.access(path, os.W_OK):
        raise NotWritable(not_writable_message(path, "permission denied"))


def not_writable_message(path, error):
    return ("data directory is not writable: %s (%s). Grant write access to this directory "
            "and retry; do not redirect XDG_DATA_HOME to a temporary directory." % (path, error))


@contextlib.contextmanager
def open_log(path, create=True):
    if not create and not os.path.exists(path):
        raise RecorderError("log does not exist: %s" % path)
    ensure_dir(os.path.dirname(path))
    try:
        handle = open(path, "a+b")
    except OSError as error:
        raise NotWritable(not_writable_message(os.path.dirname(path), error))
    with handle:
        _lock(handle)
        try:
            handle.seek(0)
            lines = [line.rstrip(b"\n") for line in handle.read().split(b"\n") if line.strip()]
            records = []
            for line in lines:
                try:
                    records.append(json.loads(line.decode("utf-8")))
                except ValueError:
                    raise RecorderError("corrupt log line in %s" % path)
            handle.seek(0, os.SEEK_END)
            yield Log(path, handle, records, lines[-1] if lines else b"")
        finally:
            _unlock(handle)


def envelope(rtype, data, work_item=None, git=None, producer=None):
    return {
        "v": RECORD_VERSION,
        "type": rtype,
        "ts": round(time.time(), 3),
        "skill": SKILL["name"],
        "skill_version": SKILL["version"],
        "producer": producer or "%s/scripts/%s" % (SKILL["name"], os.path.basename(__file__)),
        "work_item": work_item,
        "git": git,
        "data": data,
    }


def work_item_log(wi):
    if not isinstance(wi, str) or not WI_PATTERN.match(wi):
        raise RecorderError("invalid work item id: %r" % (wi,))
    name = wi + ".events.jsonl"
    candidates = [os.path.join(project_dir(), name)] + [os.path.join(d, name) for d in project_dirs()]
    for path in candidates:
        if os.path.exists(path):
            return path
    raise RecorderError("unknown work item %s (start it with workflow-orchestrator/scripts/wf.py start)" % wi)


def standalone_log():
    return os.path.join(project_dir(), "skill-records-%s.jsonl" % time.strftime("%Y-%m"))


def target_log(wi):
    wi = wi or os.environ.get("SHIPMATE_WORK_ITEM") or None
    return (work_item_log(wi) if wi else standalone_log()), wi


def work_item_base(records):
    start = records[0] if records and records[0].get("type") == "start" else None
    return (start or {}).get("data", {}).get("base")


def record_rejection(path, wi, command, errors):
    """Best effort: rejected input is data too (it measures recording friction)."""
    try:
        with open_log(path) as log:
            log.append(envelope("rejected", {"command": command, "errors": list(errors)}, wi))
    except (RecorderError, OSError):
        pass


# --------------------------------------------------------------------------- judgments

SCENARIOS = ["greenfield", "feature", "bug-fix", "refactor", "deploy"]
PHASES = ["requirement", "architecture", "backend", "frontend", "devops"]
METHODS = ["tdd", "bdd", "api-first", "security-first", "direct"]
TEST_TYPES = ["unit", "integration", "contract", "e2e", "performance", "visual",
              "snapshot", "accessibility", "security"]
PLATFORMS = ["backend", "frontend", "mobile", "desktop", "library", "cli"]

# field -> (type, constraint). Every field is required; unknown fields are rejected.
NOTE_KINDS = {
    "scope": ("scenario-standards", {
        "scenario": ("enum", SCENARIOS), "phase": ("enum", PHASES),
        "affected_files": ("strings", None), "scope_boundary": ("strings", None),
        "acceptance_criteria": ("strings+", None), "non_goals": ("strings", None)}),
    "hypothesis": ("scenario-standards", {
        "status": ("enum", ["open", "confirmed", "ruled_out"]),
        "location": ("string", None), "summary": ("string", None)}),
    "fix-result": ("scenario-standards", {
        "status": ("enum", ["resolved", "resolved_with_caveats", "blocked"]),
        "root_cause": ("string", None), "sibling_checked": ("count", None),
        "sibling_fixed": ("count", None), "regression_guard": ("string", None)}),
    "method": ("coding-tactics", {
        "method": ("enum", METHODS), "checkpoints": ("strings+", None),
        "selected_by": ("enum", ["user", "auto"])}),
    "qa-strategy": ("qa-suite", {
        "language": ("string", None), "platform": ("enum", PLATFORMS),
        "maturity": ("enum", ["none", "minimal", "partial", "mature"]),
        "test_types": ("enums+", TEST_TYPES), "frameworks": ("strings+", None),
        "verify_commands": ("strings+", None), "gaps": ("strings", None)}),
    "decision": ("architecture-principles", {
        "status": ("enum", ["complete", "blocked"]), "decision": ("string", None),
        "principles_applied": ("principles", None),
        "build_vs_buy": ("enum", ["self-developed", "open-source", "customized-open-source", "not-applicable"]),
        "tradeoffs": ("strings", None), "open_questions": ("strings", None)}),
}


def _is_str(value):
    return isinstance(value, str) and bool(value.strip())


def validate_fields(spec, data, label):
    errors = []
    if not isinstance(data, dict):
        return ["%s must be a JSON object" % label]
    for key in sorted(set(data) - set(spec)):
        errors.append("%s: unknown field %r (facts are collected by scripts, not supplied)" % (label, key))
    for key, (kind, constraint) in spec.items():
        if key not in data:
            errors.append("%s: missing field %r" % (label, key))
            continue
        value = data[key]
        ok = True
        if kind == "enum":
            ok = value in constraint
        elif kind == "string":
            ok = _is_str(value)
        elif kind in ("strings", "strings+"):
            ok = isinstance(value, list) and all(_is_str(v) for v in value) and (kind == "strings" or bool(value))
        elif kind == "enums+":
            ok = isinstance(value, list) and bool(value) and all(v in constraint for v in value)
        elif kind == "count":
            ok = type(value) is int and value >= 0
        elif kind == "principles":
            ok = (isinstance(value, list) and all(type(v) is int and 1 <= v <= 11 for v in value)
                  and len(value) == len(set(value)))
        elif kind == "bool":
            ok = type(value) is bool
        if not ok:
            hint = (" (one of: %s)" % ", ".join(constraint)) if kind in ("enum", "enums+") else ""
            errors.append("%s: invalid %s value for %r%s" % (label, kind, key, hint))
    return errors


def load_data_arg(raw):
    if raw is None:
        raise RecorderError("--data is required")
    try:
        if raw == "-":
            return json.load(sys.stdin)
        if raw.startswith("@"):
            with open(raw[1:], "r", encoding="utf-8") as handle:
                return json.load(handle)
        return json.loads(raw)
    except (OSError, ValueError) as error:
        raise RecorderError("cannot read --data: %s" % error)


# --------------------------------------------------------------------------- commands

def _relative(root, path):
    full = os.path.abspath(path)
    try:
        rel = os.path.relpath(full, root)
    except ValueError:
        return full
    return full if rel.startswith("..") else rel


def _tail(text, lines=30, width=300):
    return [line[:width] for line in text.splitlines()[-lines:]]


def run_command(wi, argv=None, shell=None, step=None, expect=None, tag=None, timeout=None,
                dispatch=None, producer=None):
    """Execute a command and record the facts. Returns (record, exit_code, output)."""
    if not argv and not shell:
        raise RecorderError("run needs a command after -- or --shell")
    path, wi = target_log(wi)
    ensure_dir(os.path.dirname(path))
    logs = os.path.join(os.path.dirname(path), "logs")
    ensure_dir(logs)
    root = repo_root()
    with open_log(path) as log:
        base = work_item_base(log.records) if wi else None
    before = git_state(root, base)
    display = shell if shell else " ".join(shlex.quote(a) for a in argv)
    started = time.time()
    timed_out = False
    try:
        proc = subprocess.Popen(shell if shell else argv, shell=bool(shell), stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT)
    except OSError as error:
        raise RecorderError("cannot execute %s: %s" % (display, error))
    try:
        output, _ = proc.communicate(timeout=timeout)
        code = proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        output, _ = proc.communicate()
        code, timed_out = None, True
    duration = time.time() - started
    stem = os.path.basename(path).split(".")[0]
    log_file = os.path.join(logs, "%s-%d-%d.log" % (stem, int(started * 1000), os.getpid()))
    with open(log_file, "wb") as handle:
        handle.write(output)
    after = git_state(root, base)
    text = output.decode("utf-8", "replace")
    met = None
    if expect == "pass":
        met = code == 0
    elif expect == "fail":
        met = code not in (0, None)
    data = {
        "command": display, "cwd": _relative(root, os.getcwd()), "step": step, "tag": tag,
        "expect": expect, "met": met, "exit_code": code, "timed_out": timed_out,
        "duration_s": round(duration, 3), "dispatch": dispatch,
        "log": log_file, "log_sha256": hashlib.sha256(output).hexdigest(), "log_bytes": len(output),
        "output_tail": _tail(text),
        "tree_changed": bool(before and after and before["diff_hash"] != after["diff_hash"]),
    }
    with open_log(path) as log:
        record = log.append(envelope("run", data, wi, compact_git(before), producer))
    return record, (124 if timed_out else code), text


def attach_files(wi, files, step=None, label=None, producer=None):
    root = repo_root()
    entries = []
    for name in files:
        if not os.path.isfile(name):
            raise RecorderError("attachment not found: %s" % name)
        entries.append({"path": _relative(root, name), "bytes": os.path.getsize(name),
                        "sha256": sha256_file(name), "mtime": round(os.path.getmtime(name), 3)})
    if not entries:
        raise RecorderError("attach needs at least one file")
    path, wi = target_log(wi)
    with open_log(path) as log:
        base = work_item_base(log.records) if wi else None
        state = git_state(root, base)
        return log.append(envelope("attach", {"files": entries, "step": step, "label": label},
                                   wi, compact_git(state), producer))


def add_note(kind, wi, data):
    if kind not in NOTE_KINDS:
        raise RecorderError("unknown note kind %r (see `kinds`)" % kind)
    owner, spec = NOTE_KINDS[kind]
    if owner != SKILL["name"]:
        raise RecorderError("%s notes are recorded with %s/scripts/shipmate_record.py, not %s's copy"
                            % (kind, owner, SKILL["name"]))
    errors = validate_fields(spec, data, kind)
    if errors:
        raise RecorderError("; ".join(errors))
    path, wi = target_log(wi)
    root = repo_root()
    with open_log(path) as log:
        state = git_state(root, work_item_base(log.records) if wi else None)
        return log.append(envelope("note", {"kind": kind, "fields": data}, wi, compact_git(state)))


def _latest(records, rtype, kind=None):
    for record in reversed(records):
        if record.get("type") == rtype and (kind is None or record["data"].get("kind") == kind):
            return record
    return None


def _matches_declared(path, declared):
    for item in declared:
        item = item.rstrip("/")
        if path == item or path.startswith(item + "/"):
            return True
    return False


def derive(kind, wi):
    path, wi = target_log(wi)
    root = repo_root()
    with open_log(path) as log:
        records = log.records
        if kind == "scope":
            note = _latest(records, "note", "scope")
            if note is None:
                raise RecorderError("no scope note recorded yet")
            base = work_item_base(records) if wi else (note.get("git") or {}).get("head")
            state = git_state(root, base)
            changed = sorted(state["files"]) if state else []
            declared = note["data"]["fields"]["affected_files"]
            outside = [p for p in changed if not _matches_declared(p, declared)]
            untouched = [d for d in declared if not any(_matches_declared(p, [d]) for p in changed)]
            data = {"kind": "scope", "source": note["seq"], "declared": len(declared),
                    "changed": len(changed), "outside": outside, "outside_count": len(outside),
                    "declared_untouched_count": len(untouched)}
        elif kind == "tdd":
            note = _latest(records, "note", "method")
            decided = _latest(records, "decision")
            method = (note["data"]["fields"]["method"] if note
                      else ((decided or {}).get("data", {}).get("routing") or {}).get("method"))
            after = note["seq"] if note else 0
            runs = [r for r in records if r.get("type") == "run" and r["seq"] > after]
            red = [r for r in runs if r["data"].get("expect") == "fail" and r["data"].get("met")]
            passing = [r for r in runs if (r["data"].get("met") if r["data"].get("expect") == "pass"
                                           else r["data"].get("expect") is None and r["data"].get("exit_code") == 0)]
            green = [r for r in passing if red and r["seq"] > red[0]["seq"]]
            data = {"kind": "tdd", "method": method, "method_source": "note" if note else ("decide" if method else None),
                    "red_runs": len(red), "green_after_red": len(green), "red_before_green": bool(green)}
        else:
            raise RecorderError("unknown derive kind %r (scope|tdd)" % kind)
        state = git_state(root, work_item_base(records) if wi else None)
        return log.append(envelope("derived", data, wi, compact_git(state)))


CONVENTIONAL = re.compile(r"^(?P<type>feat|fix|refactor|perf|docs|test|chore|ci|build|style|revert)"
                          r"(\((?P<scope>[^()]+)\))?(?P<bang>!)?: (?P<desc>\S.*)$")


def _cjk(text):
    return any("㐀" <= ch <= "鿿" or "豈" <= ch <= "﫿" for ch in text)


def commit_facts(root, sha):
    raw = _git(["show", "-s", "--format=%P%x1f%at%x1f%s%x1f%b", sha], root) or ""
    parents, when, subject, body = (raw.split("\x1f") + ["", "", "", ""])[:4]
    match = CONVENTIONAL.match(subject.strip())
    desc = match.group("desc") if match else subject.strip()
    limit = 25 if _cjk(desc) else 50
    body_lines = [l for l in body.strip("\n").splitlines()]
    numstat = _git(["show", "--numstat", "--format=", "--no-renames", sha], root) or ""
    files = ins = dels = 0
    for line in numstat.splitlines():
        parts = line.split("\t")
        if len(parts) == 3:
            files += 1
            ins += int(parts[0]) if parts[0].isdigit() else 0
            dels += int(parts[1]) if parts[1].isdigit() else 0
    return {
        "sha": sha, "parents": len(parents.split()), "time": int(when) if when.strip().isdigit() else None,
        "conventional": bool(match), "type": match.group("type") if match else None,
        "scope": match.group("scope") if match else None, "breaking": bool(match and match.group("bang")),
        "subject_len": len(desc), "subject_limit": limit, "subject_within_limit": len(desc) <= limit,
        "body_lines": len([l for l in body_lines if l.strip()]),
        "body_max_line": max([len(l) for l in body_lines] or [0]),
        "co_authored_by": len(re.findall(r"^Co-Authored-By:", body, re.M | re.I)),
        "files": files, "insertions": ins, "deletions": dels,
    }


def record_commits(wi, since=None, last=None):
    root = repo_root()
    if not is_git(root):
        raise RecorderError("commits requires a git repository")
    if since:
        spec = ["%s..HEAD" % since]
    elif last:
        spec = ["-n", str(int(last)), "HEAD"]
    else:
        raise RecorderError("commits needs --since REV or --last N")
    out = _git(["rev-list", "--reverse"] + spec, root)
    if out is None:
        raise RecorderError("cannot list commits for %s" % " ".join(spec))
    shas = [s for s in out.split() if s]
    if not shas:
        raise RecorderError("no commits in range")
    commits = [commit_facts(root, sha) for sha in shas]
    path, wi = target_log(wi)
    with open_log(path) as log:
        state = git_state(root, work_item_base(log.records) if wi else None)
        data = {"range": " ".join(spec), "count": len(commits), "commits": commits}
        return log.append(envelope("commits", data, wi, compact_git(state)))


META_PATTERNS = [r"\bStage\s*[0-6]\b", r"\bSKILL(\.md)?\b", r"inferred goal", r"target reader"]


def document_facts(path):
    with open(path, "r", encoding="utf-8") as handle:
        text = handle.read()
    sections = sorted({int(m.group(1)) for m in re.finditer(r"^##\s+(\d+)\s*[.、．]", text, re.M)})
    template = os.path.join(SKILL["dir"], "references", "document-template.md")
    expected = []
    if os.path.exists(template):
        with open(template, "r", encoding="utf-8") as handle:
            expected = sorted({int(m.group(1)) for m in re.finditer(r"^##\s+(\d+)\.", handle.read(), re.M)})
    rows, inside = 0, False
    for line in text.splitlines():
        if re.match(r"^##\s+5\s*[.、．]", line):
            inside = True
            continue
        if inside and line.startswith("## "):
            break
        if inside and line.strip().startswith("|") and not re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
            rows += 1
    return {
        "path": path, "sha256": sha256_file(path), "bytes": os.path.getsize(path),
        "lines": text.count("\n") + 1, "sections_present": sections, "sections_expected": expected,
        "missing_sections": [n for n in expected if n not in sections],
        "prediction_rows": max(rows - 1, 0),  # minus the header row
        "meta_leaks": sum(len(re.findall(p, text, re.I)) for p in META_PATTERNS),
    }


def record_doc(wi, doc_path):
    if SKILL["name"] != "first-principles":
        raise RecorderError("doc records are made with first-principles/scripts/shipmate_record.py")
    if not os.path.isfile(doc_path):
        raise RecorderError("document not found: %s" % doc_path)
    facts = document_facts(doc_path)
    facts["path"] = _relative(repo_root(), doc_path)
    path, wi = target_log(wi)
    with open_log(path) as log:
        return log.append(envelope("doc", facts, wi, None))


# --------------------------------------------------------------------------- CLI

def _print(record):
    print("[shipmate] recorded %s rec:%d -> %s" % (record["type"], record["seq"],
                                                     record.get("work_item") or "standalone"),
          file=sys.stderr)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    command_argv = []
    if "--" in argv:
        index = argv.index("--")
        argv, command_argv = argv[:index], argv[index + 1:]
    parser = argparse.ArgumentParser(prog="shipmate_record.py", description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command")
    p = sub.add_parser("run")
    p.add_argument("--wi"); p.add_argument("--step"); p.add_argument("--tag")
    p.add_argument("--expect", choices=["pass", "fail"]); p.add_argument("--timeout", type=float)
    p.add_argument("--dispatch", type=int); p.add_argument("--shell")
    p = sub.add_parser("attach")
    p.add_argument("files", nargs="+"); p.add_argument("--wi"); p.add_argument("--step"); p.add_argument("--label")
    p = sub.add_parser("note")
    p.add_argument("kind"); p.add_argument("--wi"); p.add_argument("--data")
    p = sub.add_parser("derive")
    p.add_argument("kind"); p.add_argument("--wi")
    p = sub.add_parser("commits")
    p.add_argument("--wi"); p.add_argument("--since"); p.add_argument("--last", type=int)
    p = sub.add_parser("doc")
    p.add_argument("path"); p.add_argument("--wi")
    p = sub.add_parser("verify")
    p.add_argument("--wi"); p.add_argument("--file")
    sub.add_parser("kinds")
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2
    try:
        if args.command == "kinds":
            print(json.dumps({k: {"skill": o, "fields": {f: t[0] for f, t in s.items()}}
                              for k, (o, s) in NOTE_KINDS.items()}, indent=2))
            return 0
        if args.command == "verify":
            path = args.file or work_item_log(args.wi)
            problems = verify_chain(path)
            for problem in problems:
                print("CHAIN ERROR %s" % problem, file=sys.stderr)
            if not problems:
                print("CHAIN OK %s" % path)
            return 1 if problems else 0
        if args.command == "run":
            record, code, text = run_command(args.wi, command_argv, args.shell, args.step, args.expect,
                                             args.tag, args.timeout, args.dispatch)
            sys.stdout.write(text)
            _print(record)
            print("[shipmate] exit=%s expect=%s met=%s" % (record["data"]["exit_code"], args.expect,
                                                            record["data"]["met"]), file=sys.stderr)
            return code if code is not None else 124
        if args.command == "attach":
            record = attach_files(args.wi, args.files, args.step, args.label)
        elif args.command == "note":
            record = add_note(args.kind, args.wi, load_data_arg(args.data))
        elif args.command == "derive":
            record = derive(args.kind, args.wi)
        elif args.command == "commits":
            record = record_commits(args.wi, args.since, args.last)
        else:
            record = record_doc(args.wi, args.path)
        print(json.dumps(record["data"], ensure_ascii=False, indent=2))
        _print(record)
        return 0
    except RecorderError as error:
        print("ERROR %s" % error, file=sys.stderr)
        if not isinstance(error, NotWritable) and args.command not in ("verify", "kinds"):
            try:
                path, wi = target_log(getattr(args, "wi", None))
                record_rejection(path, wi, args.command, [str(error)])
            except RecorderError:
                pass
        return error.exit_code


if __name__ == "__main__":
    sys.exit(main())
