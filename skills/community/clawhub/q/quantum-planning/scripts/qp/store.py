"""Store a project's canonical plans and their generated Markdown views."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from errno import EACCES, EDQUOT, ENOSPC, EPERM, EROFS
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from qp import osfs

KEY = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
PROJECT = re.compile(r"[a-z0-9][a-z0-9-]{0,63}-[0-9a-f]{8}\Z")
WRITE_DENIED = {EACCES, EDQUOT, ENOSPC, EPERM, EROFS}
# Render order for findings.md: invariants first because workers must preserve them.
FINDING_KINDS = {"invariant": "Invariants", "gotcha": "Gotchas", "decision": "Decisions", "fact": "Facts"}
STORAGE_HELP = "Allow writes to ~/.local/state/plans or resume in a session with access to the existing plan."


class PlanError(Exception):
    def __init__(self, code, message, **details):
        super().__init__(message)
        self.code = code
        self.details = details


def require(condition, message, code="invalid_request", **details):
    if not condition:
        raise PlanError(code, message, **details)


def now():
    return datetime.now(UTC)


def project_key():
    cwd = Path.cwd()
    root = cwd.resolve()
    if shutil.which("git"):
        worktrees = subprocess.run(
            ["git", "worktree", "list", "--porcelain", "-z"], cwd=cwd, capture_output=True,
        )
        main = worktrees.stdout.split(b"\0", 1)[0]
        if worktrees.returncode == 0 and main.startswith(b"worktree "):
            root = Path(os.fsdecode(main.removeprefix(b"worktree "))).resolve()
    label = re.sub(r"[^a-z0-9]+", "-", root.name.lower()).strip("-")[:64] or "project"
    return f"{label}-{hashlib.sha256(os.fsencode(root)).hexdigest()[:8]}"


def directory(path, *, create=False, private=False):
    if create:
        path.mkdir(mode=0o700, exist_ok=True)
    if osfs.is_link(path) or not path.is_dir():
        raise OSError(f"Expected a real directory at {path}")
    if private and not osfs.owner_only(path):
        raise OSError(f"Expected an owner-only directory at {path}")


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as file:
        pending = Path(file.name)
        try:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
            # Windows cannot rename or delete an open file.
            file.close()
            osfs.replace(pending, path)
            osfs.sync_directory(path.parent)
        finally:
            file.close()
            pending.unlink(missing_ok=True)


@contextmanager
def file_lock(path, *, write, wait=True):
    fd = osfs.open_nofollow(path, os.O_RDWR | os.O_CREAT if write else os.O_RDONLY)
    try:
        osfs.lock(fd, write=write, wait=wait)
        try:
            yield
        finally:
            osfs.unlock(fd)
    finally:
        os.close(fd)


def read_model_deferrals(path, until):
    try:
        fd = osfs.open_read(path)
        with os.fdopen(fd, encoding="utf-8") as file:
            entries = json.load(file)
        result = {}
        for provider, model, retry_at in entries:
            if not isinstance(provider, str) or not isinstance(model, str) or type(retry_at) is not int:
                raise ValueError("Invalid model availability entry")
            if retry_at > until:
                route = (provider, model)
                result[route] = max(result.get(route, 0), retry_at)
        return result
    except FileNotFoundError:
        return {}
    except (ValueError, TypeError, RecursionError) as exc:
        raise PlanError("invalid_model_availability", f"Cannot read model availability at {path}: {exc}") from exc


def canonical(path, key):
    fd = osfs.open_read(path / "plan.json")
    with os.fdopen(fd, encoding="utf-8") as file:
        try:
            plan = json.load(file)
            when = datetime.fromisoformat(plan["updated_at"])
            if when.utcoffset() is None:
                raise ValueError("updated_at needs an explicit UTC offset")
            if plan["version"] != 1 or plan["key"] != key:
                raise ValueError("Unsupported version or inconsistent key")
            structure = {"title": str, "strategy": str, "phase": str, "revision": int, "signals": dict,
                         "spec": dict, "tasks": dict, "waves": list, "log": list, "drifts": dict,
                         "delegation_records": dict, "ultra_slots": dict}
            for field, kind in structure.items():
                if not isinstance(plan[field], kind):
                    raise ValueError(f"Invalid state field {field}")
        except (ValueError, KeyError, TypeError, RecursionError) as exc:
            raise PlanError("invalid_state", f"Cannot read {path / 'plan.json'}: {exc}") from exc
    return plan


def render(path, plan):
    spec = plan["spec"]
    lines = [f"# {plan['title']}", "", f"{plan['strategy']} · revision {plan['revision']} · {plan['phase']}"]
    if coordinator := plan.get("orchestration"):
        lines.extend(["", f"Execution coordinator: {coordinator['id']} ({coordinator['mode']})"])
    for field, label in (
        ("current_behavior", "Current behavior"), ("outcome", "Outcome"), ("scope", "Scope"),
        ("non_goals", "Non-goals"), ("components", "Components"), ("assumptions", "Assumptions"),
        ("risks", "Risks"), ("requirements", "Requirements"), ("design", "Design"),
        ("acceptance", "Acceptance scenarios"), ("verification", "Verification"), ("rollback", "Rollback"),
    ):
        value = spec.get(field)
        if value:
            lines.extend(["", f"## {label}", ""])
            if isinstance(value, list):
                lines.extend(f"- {item}" for item in value)
            else:
                lines.append(value)
    lines.extend(["", "## Task progress", "", "<!-- progress:start -->"])
    tasks_dir = path / "tasks"
    directory(tasks_dir, create=True, private=True)
    for task in plan["tasks"].values():
        task_id = task["id"]
        mark = "x" if task["status"] == "done" else " "
        lines.append(f"- [{mark}] {task_id} [{task['title']}](tasks/{task_id}.md) ({task['status']})")
        body = [f"# {task_id} {task['title']}", "", f"{task['status']} · {task['discipline']}"]
        if task["depends"]:
            body.extend(["", "Dependencies: " + ", ".join(task["depends"])])
        if task["files"]:
            body.extend(["", "Paths: " + ", ".join(task["files"])])
        if task.get("reason"):
            body.extend(["", "Status reason: " + task["reason"]])
        body.extend(["", "## Requirements", "", *(f"- {req}" for req in task["requirements"])])
        body.extend(["", "## Checklist", ""])
        for item in task["checklist"]:
            check = "x" if item["checked"] else " "
            body.append(f"- [{check}] {item['id']} {item['text']}")
        for field in ("delegation", "evidence"):
            if task.get(field):
                body.extend(["", f"## {field.title()}", "", "```json",
                             json.dumps(task[field], indent=2, ensure_ascii=False), "```"])
        atomic_write(tasks_dir / f"{task_id}.md", "\n".join(body) + "\n")
    lines.append("<!-- progress:end -->")
    if plan["waves"]:
        lines.extend(["", "## Exploration", ""])
        for wave in plan["waves"]:
            lines.append(f"- Wave {wave['number']}: {wave['hypothesis']} ({wave.get('decision', 'open')})")
            lines.append(f"  - Criterion: {wave['criterion']}")
            lines.extend(f"  - {probe['probe']}: {probe.get('evidence', 'pending')}" for probe in wave["probes"])
            if wave.get("evidence"):
                lines.append(f"  - Evidence: {wave['evidence']}")
    findings = plan.get("findings", [])
    lines.extend(["", "## Findings", "", f"[Findings ledger](findings.md): {len(findings)} recorded."])
    view = [f"# Findings: {plan['title']}", "", "Generated from plan.json. Back to [spec](spec.md)."]
    for kind, label in FINDING_KINDS.items():
        if entries := [finding for finding in findings if finding["kind"] == kind]:
            view.extend(["", f"## {label}", ""])
            view.extend(f"- {entry['id']} ({entry['task_id']}, {entry['worker']}) "
                        + ", ".join(f"`{item}`" for item in entry["paths"]) + f": {entry['text']}" for entry in entries)
    if not findings:
        view.extend(["", "No findings recorded."])
    atomic_write(path / "findings.md", "\n".join(view) + "\n")
    lines.extend(["", "## Revisions", ""])
    lines.extend(f"- {entry['at']} · {entry['action']} · {entry['reason']}" for entry in plan["log"])
    atomic_write(path / "spec.md", "\n".join(lines) + "\n")


PLAN_LIFETIME = timedelta(days=30)


def expired(plan):
    return datetime.fromisoformat(plan["updated_at"]) < now() - PLAN_LIFETIME


class Store:
    def __init__(self):
        self.key = project_key()
        self.home = Path.home().resolve()
        self.roots = {
            "persistent": (self.home / ".local", self.home / ".local/state", self.home / ".local/state/plans"),
            "tmp-fallback": (osfs.temp_root(),),
        }

    def ensure_root(self, storage, *, create):
        parts = self.roots[storage]
        for index, path in enumerate(parts):
            directory(path, create=create, private=index == len(parts) - 1)
        return parts[-1]

    @contextmanager
    def project(self, storage, *, write=False, create=False, key=None, wait=True):
        root = self.ensure_root(storage, create=create)
        path = root / (key or self.key)
        directory(path, create=create, private=True)
        with file_lock(path / ".lock", write=write, wait=wait):
            yield path

    def deferred_models(self):
        timestamp = int(now().timestamp())
        models = {}
        for storage in self.roots:
            try:
                root = self.ensure_root(storage, create=False)
                entries = read_model_deferrals(root / ".model-deferrals.json", timestamp)
            except OSError:
                continue
            for route, retry_at in entries.items():
                models[route] = max(models.get(route, 0), retry_at)
        return models

    def defer_model(self, route, seconds):
        timestamp = int(now().timestamp())
        for storage in self.roots:
            try:
                root = self.ensure_root(storage, create=True)
                path = root / ".model-deferrals.json"
                with file_lock(root / ".model-deferrals.lock", write=True):
                    entries = read_model_deferrals(path, timestamp)
                    retry_at = max(entries.get(route, 0), timestamp + seconds)
                    entries[route] = retry_at
                    atomic_write(path, json.dumps([[*model, deadline] for model, deadline in entries.items()]) + "\n")
                return retry_at
            except OSError:
                continue
        raise PlanError("storage_unavailable", "Cannot persist model availability.", help=STORAGE_HELP)

    def scan(self, path, storage, *, key=None):
        entries, issues = [], []
        children = [path / key] if key else sorted(path.iterdir())
        for child in children:
            if not KEY.fullmatch(child.name) or osfs.is_link(child) or not child.is_dir():
                continue
            try:
                entries.append((child, canonical(child, child.name), storage))
            except FileNotFoundError:
                continue
            except (OSError, PlanError) as exc:
                issues.append({"key": child.name, "storage": storage, "message": str(exc)})
        return entries, issues

    def entries(self, *, key=None, backend=None):
        """Every readable plan of this project. An expired plan is gone for every request; gc deletes it later."""
        entries, issues = [], []
        for storage in ([backend] if backend else self.roots):
            project_path = self.roots[storage][-1] / self.key
            try:
                project_path.stat()
                with self.project(storage) as path:
                    found, corrupt = self.scan(path, storage, key=key)
                    entries.extend(entry for entry in found if not expired(entry[1]))
                    issues.extend(corrupt)
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError as exc:
                issues.append({"storage": storage, "message": str(exc)})
        return entries, issues

    @contextmanager
    def selected(self, key, *, write=False, backend=None):
        entries, issues = self.entries(key=key, backend=backend)
        matches = entries if key else [entry for entry in entries if entry[1]["phase"] != "complete"] or entries
        if not matches:
            if issues:
                raise PlanError("plan_unavailable", "Inspect the store or select a healthy plan key.", issues=issues)
            raise PlanError("not_found", "No matching plan for this project.", key=key)
        if len(matches) != 1:
            raise PlanError("ambiguous", "Select a unique plan key and, if needed, its storage.",
                            plans=[{"key": entry[1]["key"], "storage": entry[2]} for entry in matches])
        path, _, storage = matches[0]
        with self.project(storage, write=write):
            directory(path, private=True)
            yield path, canonical(path, path.name), storage

    def init(self, plan):
        errors = {}
        with ExitStack() as locks:
            projects = {}
            # Acquire both locks in the same order so init cannot race across stores.
            for storage in self.roots:
                try:
                    projects[storage] = locks.enter_context(self.project(storage, write=True, create=True))
                except OSError as exc:
                    errors[storage] = str(exc)
            candidates = {storage: path / plan["key"] for storage, path in projects.items()}
            for storage, root_parts in self.roots.items():
                path = root_parts[-1] / self.key / plan["key"]
                try:
                    (path / "plan.json").lstat()
                except (FileNotFoundError, NotADirectoryError):
                    if not osfs.is_link(path):
                        continue
                except PermissionError as exc:
                    raise PlanError("storage_unavailable", STORAGE_HELP, storage=storage) from exc
                try:
                    stale = expired(canonical(path, plan["key"]))
                except (OSError, PlanError):
                    stale = False
                if stale:
                    # resume hides an expired plan; gc deletes it, which frees the key.
                    raise PlanError("exists", "This key belongs to an expired plan. Run gc, then init again.",
                                    storage=storage, next_request={"command": "gc", "request": {}})
                raise PlanError("exists", "Use resume or choose a different key.", storage=storage)
            for storage, path in candidates.items():
                try:
                    directory(path, create=True, private=True)
                    self.save(path, plan)
                except OSError as exc:
                    if (path / "plan.json").exists():
                        raise PlanError("views_pending", STORAGE_HELP, storage=storage, key=plan["key"]) from exc
                    if exc.errno not in WRITE_DENIED:
                        raise
                    errors[storage] = str(exc)
                    continue
                return path, storage
        raise PlanError("storage_unavailable", STORAGE_HELP, stores=errors)

    def save(self, path, plan):
        atomic_write(path / "plan.json", json.dumps(plan, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        osfs.sync_directory(path.parent)
        render(path, plan)

    def gc(self, *, wait=False):
        removed, skipped = [], []
        for storage, parts in self.roots.items():
            if not parts[-1].is_dir():
                continue
            try:
                root = self.ensure_root(storage, create=False)
                keys = sorted(p.name for p in root.iterdir() if PROJECT.fullmatch(p.name))
                for project in keys:
                    try:
                        with self.project(storage, write=True, key=project, wait=wait) as path:
                            entries, issues = self.scan(path, storage)
                            if wait or project == self.key:
                                skipped.extend(issue["message"] for issue in issues)
                            stale = [(child, plan["key"]) for child, plan, _ in entries if expired(plan)]
                            if stale and not osfs.safe_rmtree_available():
                                raise OSError("Safe recursive deletion is unavailable.")
                            for child, key in stale:
                                shutil.rmtree(child)
                                removed.append(key)
                            if stale:
                                osfs.sync_directory(path)
                    except (FileNotFoundError, BlockingIOError):
                        continue
                    except OSError as exc:
                        if wait:
                            skipped.append(str(exc))
            except OSError as exc:
                if wait:
                    skipped.append(str(exc))
        return removed, skipped
