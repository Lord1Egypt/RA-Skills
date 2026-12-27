#!/usr/bin/env python3
"""POSIX metadata inventory, not a cleanup authorization or removal plan.

Only directory descriptors are opened. Names and metadata are untrusted and
observed live, not atomically; dependency/holder/reconstruction checks are absent.
"""
import argparse
import collections
import json
import os
import stat
import sys

SCHEMA_VERSION = "1.0"
MAX_ENTRIES = 10000
MAX_DEPTH = 32
_GENERATED = {".pytest_cache", "__pycache__", ".mypy_cache", ".ruff_cache",
              ".coverage", "htmlcov", "coverage", "test-results", "test_results",
              "build", "dist", ".next", ".cache", "cache"}
_ACTIVE = {"user", "users", "identity", "identities", "memory", "memories",
           "agent", "agents", ".agents", "state", "sessions", "transcripts",
           "config", "configs", ".config", "settings", "preferences", "secrets",
           "credentials", ".credentials", "auth", "token", "tokens", "skills", ".skills",
           ".ssh", ".gnupg", ".aws", ".azure", ".kube", ".docker",
           "skill-history", ".skill-history", "skill_history", "skillhistory"}
_SOURCE_DIRS = {"src", "source", "sources", "lib", "scripts", "docs", "doc",
                ".git", ".github"}
_RECOVERY = {"archive", "archives", "backup", "backups", "recovery", "data"}
_SOURCE_EXT = {".py", ".pyi", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
               ".c", ".h", ".cpp", ".hpp", ".cc", ".rs", ".go", ".java",
               ".rb", ".php", ".sh", ".bash", ".zsh", ".swift", ".kt",
               ".scala", ".sql", ".r", ".lua", ".vue", ".svelte", ".html",
               ".css", ".scss", ".md", ".rst", ".txt", ".pdf", ".doc",
               ".docx", ".odt", ".ipynb", ".xls", ".xlsx", ".xlsm", ".xlsb",
               ".ods", ".ppt", ".pptx", ".pptm", ".odp", ".rtf", ".tex",
               ".zig", ".cs", ".fs", ".fsx", ".ex", ".exs", ".erl", ".hrl",
               ".clj", ".cljs", ".dart", ".jl", ".nim", ".pl", ".pm",
               ".f90", ".f95", ".m", ".mm", ".asm", ".s"}
_CONFIG_EXT = {".json", ".toml", ".yaml", ".yml", ".ini", ".cfg", ".conf",
               ".xml", ".properties", ".plist", ".lock"}
_DATA_EXT = {".csv", ".tsv", ".jsonl", ".ndjson", ".parquet", ".arrow", ".dat",
             ".bin", ".pkl", ".pickle", ".npy", ".npz", ".h5", ".hdf5",
             ".png", ".jpg", ".jpeg", ".gif", ".svg", ".mp4", ".mp3",
             ".zip", ".tar", ".gz", ".bz2", ".xz", ".7z", ".rar", ".zst",
             ".bak", ".backup", ".db", ".db3", ".sqlite", ".sqlite3"}


def _protection(path):
    """Protection precedes generated-name hints, including in ancestor names."""
    parts = path.lower().split("/")
    for name in parts:
        _, ext = os.path.splitext(name)
        tokens = set(name.replace("-", "_").replace(".", "_").split("_"))
        if (name in _ACTIVE or tokens & _ACTIVE or name.startswith(".env")
                or name.startswith(("id_rsa", "id_ed25519", "id_ecdsa"))
                or any(word in name for word in ("credential", "secret", "password"))
                or ext in {".pem", ".key", ".p12", ".pfx", ".crt", ".cer"}
                or name in {"authorized_keys", "known_hosts", ".netrc", ".npmrc",
                            ".pypirc", "user.md", "agents.md", "memory.md", "soul.md",
                            "identity.md", "heartbeat.md", "boot.md", "bootstrap.md",
                            "tools.md"}):
            return "ACTIVE", "protected_identity_credentials_memory_or_state"
        if (name == ".coverage" or name.startswith(".coverage.")
                or name.endswith(("-wal", "-shm", "-journal"))
                or name in {"wal", "shm", "journal"}
                or any(marker in name for marker in (".db.", ".db3.", ".sqlite.", ".sqlite3."))
                or ext in {".db", ".db3", ".sqlite", ".sqlite3"}):
            return "REQUIRED-RECOVERY", "protected_database_or_recovery_sidecar"
        if name in _RECOVERY or ext in _DATA_EXT:
            return "REQUIRED-RECOVERY", "protected_data_archive_or_recovery"
        if ext in _CONFIG_EXT or name in {"makefile", "dockerfile", "cmakelists.txt"}:
            return "ACTIVE", "protected_configuration"
        if (name in _SOURCE_DIRS or ext in _SOURCE_EXT
                or name in {".gitignore", ".gitattributes", ".gitmodules"}):
            return "SOURCE", "protected_source_documentation_or_git"
    return None


def _classification(kind, protected, generated):
    if protected:
        return protected[0], protected[1], False
    if kind in {"regular", "directory"} and generated:
        return "REVIEW_GENERATED", "generated_name_hint_requires_manual_checks", True
    return "UNKNOWN", "no_retention_or_safety_evidence", False


def _child_context(name, protected, generated):
    # The first protected component wins, not the most restrictive-looking leaf.
    # scandir names are single components; never cache metadata or authority.
    return (protected or _protection(name),
            generated or name.lower() in _GENERATED)


def _kind(mode):
    for check, name in ((stat.S_ISREG, "regular"), (stat.S_ISDIR, "directory"),
                        (stat.S_ISLNK, "symlink"), (stat.S_ISFIFO, "fifo"),
                        (stat.S_ISSOCK, "socket"), (stat.S_ISCHR, "character_device"),
                        (stat.S_ISBLK, "block_device")):
        if check(mode):
            return name
    return "unknown"


def _primitives_available():
    return (os.name == "posix" and sys.platform in {"darwin", "linux"}
            and all(hasattr(os, name) for name in
                    ("O_DIRECTORY", "O_NOFOLLOW", "O_CLOEXEC", "fstat"))
            and os.open in os.supports_dir_fd
            and os.stat in os.supports_dir_fd
            and os.stat in os.supports_follow_symlinks
            and os.scandir in os.supports_fd)


def _directory_flags():
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


def _open_root(root):
    # Do not resolve or normalize '..': every lexical ancestor must be checked.
    path = os.fsdecode(os.fspath(root))
    if not path or "\x00" in path:
        raise ValueError("root must be a nonempty path without NUL")
    if not os.path.isabs(path):
        path = os.getcwd() + "/" + path
    fd = os.open("/", _directory_flags())
    try:
        filesystem_root = os.fstat(fd)
        for component in path.split("/"):
            if component in {"", "."}:
                continue
            child = os.open(component, _directory_flags(), dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if (info.st_dev, info.st_ino) == (filesystem_root.st_dev, filesystem_root.st_ino):
            raise ValueError("filesystem root is not an allowed inventory root")
        return fd, info
    except BaseException:
        os.close(fd)
        raise


def audit(root, max_entries=10000, max_depth=32):
    """Return a metadata-only report; complete means enumeration, never safety.

    max_depth counts edges below root (0 does not enumerate root). Reaching
    max_entries is conservatively partial, even when the last name was final.
    Byte totals cover observed regular files only, not reclaimable storage.
    """
    if type(max_entries) is not int or not 1 <= max_entries <= MAX_ENTRIES:
        raise ValueError("max_entries must be an integer from 1 to " + str(MAX_ENTRIES))
    if type(max_depth) is not int or not 0 <= max_depth <= MAX_DEPTH:
        raise ValueError("max_depth must be an integer from 0 to " + str(MAX_DEPTH))
    report = {
        "schema_version": SCHEMA_VERSION, "mode": "read_only", "complete": True,
        "completeness": "complete", "inventory_consistency": "live_non_atomic",
        "safety_approval": False,
        "evidence": {"dependency_checks": "not_performed", "holder_checks": "not_performed",
                     "reconstruction_checks": "not_performed"},
        "trust": {"sources": "untrusted", "metadata": "untrusted"},
        "limits": {"max_entries": max_entries, "max_depth": max_depth},
        "entries": [], "issues": [],
        "summary": {"entries_seen": 0, "logical_bytes_by_path": 0,
                    "unique_allocated_bytes": 0, "byte_accounting_scope": "regular_files_only",
                    "allocated_byte_source": "st_blocks_times_512_not_reclaimable",
                    "entries_by_type": {}, "entries_by_classification": {}}}

    def issue(code, path, message, error=None):
        item = {"code": code, "path": path, "message": message}
        if error is not None:
            item["errno"] = error.errno
        report["issues"].append(item)
        report["complete"] = False
        report["completeness"] = "partial"

    if not _primitives_available():
        issue("unsupported_platform", ".", "Required POSIX no-follow descriptor primitives unavailable")
        return report
    try:
        root_fd, root_info = _open_root(root)
    except (OSError, ValueError, TypeError) as error:
        issue("root_rejected", ".", "Root must be a non-root directory with no symlink ancestors",
              error if isinstance(error, OSError) else None)
        return report

    # Root context is used internally, never emitted. Ignore generic home
    # containers in ancestors, but not a root actually named user/users.
    lexical_root = os.fsdecode(os.fspath(root))
    if not os.path.isabs(lexical_root):
        lexical_root = os.getcwd() + "/" + lexical_root
    root_parts = [part for part in lexical_root.split("/") if part not in {"", "."}]
    context_parts = [part for part in root_parts[:-1] if part.lower() not in {"user", "users"}]
    context_parts += root_parts[-1:]
    root_protection = _protection("/".join(context_parts))
    root_generated = any(part.lower() in _GENERATED for part in root_parts)
    stack = []
    inode_bytes = {}
    inode_observations = {}
    directory_inodes = {(root_info.st_dev, root_info.st_ino)}

    def push(fd, path, depth, entry=None, protected=None, generated=False):
        if depth >= max_depth:
            issue("depth_limit", path, "Directory not enumerated at depth bound")
            if fd != root_fd:
                os.close(fd)
            return
        try:
            iterator = os.scandir(fd)
        except OSError as error:
            issue("scan_error", path, "Cannot enumerate directory", error)
            if fd != root_fd:
                os.close(fd)
            return
        stack.append({"fd": fd, "iterator": iterator, "path": path,
                      "depth": depth, "count": 0, "entry": entry,
                      "protected": protected, "generated": generated})

    def pop():
        frame = stack.pop()
        frame["iterator"].close()
        if frame["fd"] != root_fd:
            os.close(frame["fd"])
        return frame

    try:
        push(root_fd, ".", 0, protected=root_protection, generated=root_generated)
        while stack:
            if report["summary"]["entries_seen"] >= max_entries:
                issue("entry_limit", ".", "Entry bound reached; remaining names not inspected")
                break
            frame = stack[-1]
            try:
                name = next(frame["iterator"]).name
            except StopIteration:
                finished = pop()
                entry = finished["entry"]
                if entry is not None and finished["count"] == 0:
                    entry["observed_empty"] = True
                    if entry["classification"] == "REVIEW_GENERATED":
                        entry["classification"] = "EMPTY-EXPECTED"
                        entry["reason"] = "empty_generated_name_hint_not_safety_evidence"
                        entry["generated_hint"] = False
                        entry["proposedAction"] = "retain"
                continue
            except OSError as error:
                issue("scan_error", frame["path"], "Directory enumeration failed", error)
                pop()
                continue
            frame["count"] += 1
            report["summary"]["entries_seen"] += 1
            path = name if frame["path"] == "." else frame["path"] + "/" + name
            entry = {"path": path, "type": "unavailable", "logical_size": None,
                     "mtime_ns": None, "device": None, "inode": None, "nlink": None,
                     "allocated_bytes": None, "classification": "UNKNOWN",
                     "reason": "metadata_unavailable", "generated_hint": False,
                     "proposedAction": "retain"}
            report["entries"].append(entry)
            try:
                info = os.stat(name, dir_fd=frame["fd"], follow_symlinks=False)
            except OSError as error:
                issue("stat_error", path, "Cannot inspect entry metadata", error)
                continue
            kind = _kind(info.st_mode)
            protected, generated_context = _child_context(
                name, frame["protected"], frame["generated"])
            classification, reason, generated = _classification(
                kind, protected, generated_context)
            entry.update(type=kind, logical_size=info.st_size, mtime_ns=info.st_mtime_ns,
                         device=info.st_dev, inode=info.st_ino, nlink=info.st_nlink,
                         classification=classification, reason=reason, generated_hint=generated,
                         proposedAction="review_only" if generated else "retain")
            if info.st_dev != root_info.st_dev:
                entry["proposedAction"] = "retain"
                issue("filesystem_boundary", path, "Different filesystem; not traversed or counted")
                continue
            if kind == "regular":
                report["summary"]["logical_bytes_by_path"] += info.st_size
                key = (info.st_dev, info.st_ino)
                blocks = getattr(info, "st_blocks", None)
                if blocks is None:
                    issue("allocation_unavailable", path, "Allocated byte metadata unavailable")
                    report["summary"]["unique_allocated_bytes"] = None
                else:
                    allocated = blocks * 512
                    entry["allocated_bytes"] = allocated
                    inode_bytes[key] = max(inode_bytes.get(key, 0), allocated)
                    observation = (info.st_size, info.st_mtime_ns, allocated, info.st_nlink)
                    if key in inode_observations and inode_observations[key] != observation:
                        issue("inode_changed", path, "Inconsistent live metadata for repeated inode")
                    inode_observations[key] = observation
            elif kind == "directory":
                try:
                    child_fd = os.open(name, _directory_flags(), dir_fd=frame["fd"])
                except OSError as error:
                    issue("directory_open_error", path, "Directory not safely openable", error)
                    continue
                try:
                    opened = os.fstat(child_fd)
                except OSError as error:
                    os.close(child_fd)
                    issue("directory_stat_error", path, "Opened directory metadata unavailable", error)
                    continue
                key = (opened.st_dev, opened.st_ino)
                if key != (info.st_dev, info.st_ino):
                    os.close(child_fd)
                    issue("directory_changed", path, "Directory identity changed before open")
                elif opened.st_dev != root_info.st_dev:
                    os.close(child_fd)
                    issue("filesystem_boundary", path, "Different filesystem not traversed")
                elif key in directory_inodes:
                    os.close(child_fd)
                    issue("directory_repeated", path, "Repeated directory identity not traversed")
                else:
                    directory_inodes.add(key)
                    push(child_fd, path, frame["depth"] + 1, entry,
                         protected, generated_context)
            elif kind == "symlink":
                entry["inspection"] = "link_metadata_only_target_not_read"
            else:
                issue("special_file_skipped", path, "Special file contents never opened")
    finally:
        while stack:
            pop()
        os.close(root_fd)
    if report["summary"]["unique_allocated_bytes"] is not None:
        report["summary"]["unique_allocated_bytes"] = sum(inode_bytes.values())
    report["summary"]["entries_by_type"] = dict(collections.Counter(
        item["type"] for item in report["entries"]))
    report["summary"]["entries_by_classification"] = dict(collections.Counter(
        item["classification"] for item in report["entries"]))
    return report


def _positive(value):
    number = int(value)
    if not 1 <= number <= MAX_ENTRIES:
        raise argparse.ArgumentTypeError("must be from 1 to " + str(MAX_ENTRIES))
    return number


def _nonnegative(value):
    number = int(value)
    if not 0 <= number <= MAX_DEPTH:
        raise argparse.ArgumentTypeError("must be from 0 to " + str(MAX_DEPTH))
    return number


class _ArgumentParser(argparse.ArgumentParser):
    def print_help(self, file=None):
        # Even help leaves stdout available exclusively for JSON reports.
        super().print_help(file=sys.stderr if file is None else file)


def main(argv=None):
    parser = _ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True)
    parser.add_argument("--max-entries", type=_positive, default=10000)
    parser.add_argument("--max-depth", type=_nonnegative, default=32)
    args = parser.parse_args(argv)
    try:
        report = audit(args.root, args.max_entries, args.max_depth)
    except (OSError, ValueError) as error:
        print("Inventory failed: " + type(error).__name__, file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    if not report["complete"]:
        print("Inventory partial or rejected; no safety approval.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
