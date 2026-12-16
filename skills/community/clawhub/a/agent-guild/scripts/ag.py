#!/usr/bin/env python3
"""ag — Agent Guild CLI (zero-dependency, stdlib only).

Bootstraps and maintains the shared cross-agent directory at ~/.agent-guild/.
Use local locks and version checks for shared writes. Data stays inspectable.
The installer can bootstrap from this file alone; commands load sibling modules.

Runs on Windows / macOS / Linux (and POSIX-ish mobile shells) with Python 3.9+.
No third-party packages.

Commands:
  init [agent]            Bootstrap ~/.agent-guild/ (idempotent, safe to re-run)
  find-root [agent]       Locate your user-extensible skills dir — instant,
                          never asks the user, READONLY fallback if not found
  link-root [agent]       Consolidate to ONE directory link <skills_root> ->
                          ~/.agent-guild/skills (replaces per-skill links,
                          DRY-RUN report by default)
  link-root --apply       Execute the consolidation: foreign links move into
                          the guild, guild links go to trash, real skills
                          abort with a pointer to `adopt --apply` first
  adopt [agent]           Scan agent home for adoptable assets (DRY-RUN report)
  adopt --apply [agent]   Move assets into the guild + link back
  bootstrap [agent]      Print identity/routine/rules only (no task context)
                          --no-maintenance skips grooming and upgrade checks
  memory <action>         put / get / retire / status; see memory --help
  recall QUERY            Ranked, cited evidence; --project ID --budget BYTES
                          --json for structured output; --explain for matches
  mcp [--project ID]      Read-only stdio tools, fixed scope; no listener
  finish [agent]          Close a session: summary (stdin) -> today's daily log,
                          last-seen refresh, inbox report
                          opt: --archive-inbox  mv this agent's inbox -> archive/
  doctor                  Health check: broken links, stale paths, version drift
  platform                Identify THIS device: os / arch / host-id / link support
  tool <name>             Resolve a tool's executable for this platform (prints
                          the path; exit 3 + install hint when unavailable)
  tools                   List declared tools x availability on this device
  port                    Portability audit for multi-device guilds (DRY-RUN)
  port --apply            Move host-scoped state under hosts/<host-id>/,
                          fold registry paths per device, declare tool platforms
  upgrade                 Check 3 platforms for a newer skill version (dry-run)
  upgrade --apply         Download + install the latest version, keep user data
                          (bootstrap also self-checks once per UPGRADE.md
                          interval; mode=apply there auto-installs)
  status                  List registered agents + last_seen
  register <agent> <home> <tier> [skills_root] [caps...] [--adapter TYPE]
  hooks <action> <agent>  Plan, enable, check or remove reviewed turn hooks
  turn before|after       Lightweight calls for hosts with user rules instead
  last-seen <agent>       Refresh an agent's presence
  send <dst> <topic>      Write an inbox message from stdin
  log <agent> <title>     Append a daily log entry from stdin
  task <action>           Create/list/resume/checkpoint/attach/release/close/reopen
  history <action>        History status/plan and explicitly confirmed maintenance
  inbox [agent]           Explicitly list this agent's message filenames
  migrate [--dry-run]     Preview legacy message locations (never auto-migrates)
  focus                   Retired; use task checkpoints
  learn <agent> <kind> "<summary>"   Learning-ledger entry (details from stdin)
                          kind: learning | error | featreq
                          opts: --area A --priority P --category C --pattern-key K
  review                  Ledger stats: pending items + promotion candidates
  resolve <ID> [note ...] Mark a ledger entry resolved (+ resolution note)
  groom [--dry-run]       Data hygiene: archive expired logs/focus/ledgers,
                          rotate audit trail, report degradation (never deletes)
  audit [n]               Show last n audit lines (default 20)
  prune [days]            List agents idle > N days (default 30) — never deletes

Env:
  AGENT_GUILD_DIR   override central dir (default ~/.agent-guild)
  AG_AGENT          your agent name (used by `send`, and as default for
                    init/adopt when no agent argument is given)
  AG_HOST_ID        override this device's id (default <os>-<arch>-<hostname>)
  AG_PLATFORM       override platform detection as <os>-<arch> (e.g. linux-x64)

Exit codes: 0 ok, 1 error, 2 usage.
"""

from __future__ import annotations

import io
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

CENTRAL = Path(os.environ.get("AGENT_GUILD_DIR", "~/.agent-guild")).expanduser()
REGISTRY = CENTRAL / "registry.json"
AUDIT = CENTRAL / "log" / "audit.jsonl"
DAILY = CENTRAL / "log" / "daily"
INBOX = CENTRAL / "messages" / "inbox"
FOCUS = CENTRAL / "handoff" / "shared-state" / "current-focus.md"
VERSION = CENTRAL / "VERSION"
LEARNINGS = CENTRAL / "learnings"
HOSTS = CENTRAL / "hosts"
TOOLS = CENTRAL / "tools"

PROTOCOL_VERSION = "5.0"

# ------------------------------------------------------------ portability ---

# A guild directory is frequently placed on a file-level carrier shared by
# several devices (any folder-sync tool, cloud drive, or VCS checkout): a
# laptop, a desktop running another OS, a phone. Protocol 3.3 therefore gives
# every stored fact a SCOPE, so a second device can tell "not mine" apart from
# "missing":
#
#   shared    true on every device       -> stays exactly where it always was
#   platform  true for one OS+arch pair  -> declared per platform tag
#   host      true for this device only  -> namespaced under hosts/<host-id>/
#
# Rule of thumb for any agent: "would this still be true on another device?"
# Yes -> shared. Only on the same OS -> platform. Only here -> host.
#
# Link-direction invariant: the guild OWNS its payloads. Links pointing from
# the guild to an external path break on every other device, so they are a
# violation; links pointing INTO the guild (runtime skills dirs, project
# checkouts) are the normal, portable direction.

TOOL_MANIFEST = "tool.json"
HOST_NOTES = "host-notes.md"

# Root-level protocol docs seeded into the central dir by `ag init`.
PROTOCOL_DOCS = ("ONBOARDING.md", "CONVENTIONS.md", "SPEC.md", "PORTABILITY.md")

# Where those docs may sit inside a skill package. Registries differ on the
# sanctioned layout: some take `references/`, others only allow references/ scripts/
# templates/. Both are accepted so one package works everywhere.
DOC_DIRS = ("references", "docs")  # docs = legacy layouts pre-3.10

# Canonical OS tags. Anything unrecognised degrades to a sanitized
# platform.system() value instead of being guessed into the wrong family.
OS_TAGS = ("macos", "windows", "linux", "android", "ios")

_ARCH_ALIASES = {
    "x86_64": "x64", "amd64": "x64", "x64": "x64",
    "aarch64": "arm64", "arm64": "arm64", "armv8l": "arm64",
    "i386": "x86", "i686": "x86", "x86": "x86",
    "armv7l": "arm",
}

# Host-scoped state files: written under hosts/<host-id>/, with the pre-3.3
# root location kept as a read-only fallback until `ag port --apply` moves it.
_LEGACY_STATE = {"VERSION": "VERSION", "groom.json": ".groom.json"}

# Registry fields whose value is a property of the DEVICE, not of the agent.
HOST_SCOPED_FIELDS = ("home", "skills_root", "install_tier",
                      "install_verified", "last_seen")


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def _platform_override() -> Tuple[str, str]:
    """`AG_PLATFORM=<os>-<arch>` overrides detection.

    Two honest uses: a runtime whose probes are wrong (exotic shell, emulated
    arch), and dry-running another device's resolution before carrying the
    guild there.
    """
    raw = _slug(os.environ.get("AG_PLATFORM", ""))
    if not raw:
        return ("", "")
    parts = raw.split("-")
    return (parts[0], "-".join(parts[1:]) if len(parts) > 1 else "")


def detect_os() -> str:
    """Canonical OS tag for this device — probes only, never guesses."""
    forced = _platform_override()[0]
    if forced:
        return forced
    if os.name == "nt" or sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "ios" or platform.system() == "iOS":
        return "ios"
    if sys.platform == "android" or platform.system() == "Android":
        return "android"
    if sys.platform == "darwin":
        if (platform.machine().startswith(("iPhone", "iPad", "iPod"))
                or Path("/var/mobile").is_dir()):
            return "ios"
        return "macos"
    if sys.platform.startswith("linux"):
        # Termux / Android userland looks like Linux to sys.platform
        if ("com.termux" in os.environ.get("PREFIX", "")
                or os.environ.get("ANDROID_ROOT")
                or Path("/system/build.prop").is_file()):
            return "android"
        return "linux"
    return _slug(platform.system()) or "unknown"


def detect_arch() -> str:
    forced = _platform_override()[1]
    if forced:
        return forced
    m = platform.machine().lower()
    return _ARCH_ALIASES.get(m, _slug(m) or "unknown")


def platform_tag() -> str:
    """`<os>-<arch>` — the unit of "the same prebuilt binary runs here"."""
    return f"{detect_os()}-{detect_arch()}"


def host_id() -> str:
    """Stable id of THIS device: `<os>-<arch>-<hostname>`.

    Computed at runtime and never read back from a stored file — a synced copy
    of the guild landing on a second device must not inherit the first
    device's identity. `AG_HOST_ID` overrides it (hostname changed, or two
    devices deliberately sharing one id).
    """
    override = os.environ.get("AG_HOST_ID", "").strip()
    if override:
        return _slug(override)
    node = _slug(platform.node().split(".")[0]) or "host"
    return f"{platform_tag()}-{node}"


def host_dir(create: bool = False) -> Path:
    d = HOSTS / host_id()
    if create:
        d.mkdir(parents=True, exist_ok=True)
    return d


def known_hosts() -> list:
    """Device ids that have ever written state into this guild."""
    if not HOSTS.is_dir():
        return []
    try:
        return sorted(p.name for p in HOSTS.iterdir() if p.is_dir())
    except OSError:
        return []


def host_state(name: str) -> Path:
    """Read path of a host-scoped state file: new location first, pre-3.3 root
    location as fallback so an un-migrated guild keeps working."""
    new = host_dir() / name
    if new.exists():
        return new
    legacy = CENTRAL / _LEGACY_STATE.get(name, name)
    return legacy if legacy.exists() else new


def link_capability() -> str:
    """What kind of link this device can actually create — probed, not
    assumed (Windows without developer mode, some Android/iOS shells and
    exFAT/FAT volumes cannot symlink at all)."""
    probe = None
    try:
        probe = Path(tempfile.mkdtemp(prefix="ag-probe-"))
        target = probe / "t"
        target.mkdir()
        ok, how = make_link(probe / "l", target)
        return how if ok else "copy-only"
    except OSError:
        return "copy-only"
    finally:
        if probe:
            shutil.rmtree(probe, ignore_errors=True)


def platform_facts() -> dict:
    return {
        "host_id": host_id(),
        "platform": platform_tag(),
        "os": detect_os(),
        "arch": detect_arch(),
        "python": sys.executable or "python3",
        "python_version": platform.python_version(),
        "links": link_capability(),
        "central": str(CENTRAL),
        "known_hosts": known_hosts(),
    }


# Remote version sources, queried WITHOUT any auth (any ordinary user can
# self-check). Order is the reporting priority; the newest wins.
VERSION_SOURCES = [
    ("skillhub", "https://api.skillhub.cn/api/v1/search?q=agent-guild"),
    ("github", "https://github.com/dqsjqian/agent-guild/releases/latest"),
    ("clawhub", "https://clawhub.ai/api/v1/skills/agent-guild/versions"),
]

# ------------------------------------------------------------------ groom ---

# Data-hygiene defaults (protocol 3.2+). User-editable in RETENTION.md;
# re-read on every run. Core invariant: groom NEVER hard-deletes — expired
# data moves to archive dirs or the recoverable trash.
RETENTION = CENTRAL / "RETENTION.md"
GROOM_STATE = CENTRAL / ".groom.json"  # pre-3.3 location, read-only fallback


def groom_state_read() -> Path:
    """Groom bookkeeping is per device: one machine's grooming says nothing
    about another's."""
    return host_state("groom.json")


def groom_state_write() -> Path:
    return host_dir(create=True) / "groom.json"

RETENTION_DEFAULTS = {
    "daily_log_days": 90,
    "focus_days": 30,
    "focus_blocks": 20,
    "inbox_archive_days": 60,
    "audit_max_lines": 2000,
    "audit_keep_lines": 1000,
    "ledger_resolved_days": 120,
    "trash_days": 30,
    "groom_interval_hours": 24,
}

# Download source for upgrades — our own GitHub release zip (most stable).
GITHUB_RELEASE_ZIP = (
    "https://github.com/dqsjqian/agent-guild/releases/download/"
    "v{ver}/agent-guild-v{ver}.zip"
)

# ---------------------------------------------------------------- skeleton ---

SKELETON = [
    "identity", "rules", "toolchain", "projects",
    "handoff/active", "handoff/archive", "messages/inbox", "messages/archive",
    "log/daily", "log/decisions", "log/archive", "learnings", "learnings/archive",
    "skills", "skills_data", "mcp", "plugins", "tools", "memory", "memory/shared", "connectors",
    "hosts",
]

PLACEHOLDERS = {
    "identity/profile.md": "# Who the user is\n\n_Fill this in — every joined agent reads it._\n",
    "identity/ROUTINE.md": "# Daily routine\n\n_Schedule, habits, commute, working hours._\n",
    "rules/universal.md": "# Universal rules (highest priority)\n\n_Mandatory commandments every agent obeys._\n",
    "projects/active.md": "# Active projects\n\n_What the user is working on right now._\n",
    "memory/README.md": (
        "# memory/\n\n"
        "Cross-agent memory. Agent-private memory files adopted from each\n"
        "runtime live under `memory/<agent>/`; facts worth sharing across all\n"
        "agents go in `memory/shared/`.\n"
    ),
    "learnings/LEARNINGS.md": (
        "# Learnings\n\n"
        "Cross-agent ledger: corrections, knowledge gaps, best practices.\n"
        "Entries are append-only; only Status/Resolution may be edited later.\n"
        "Never log secrets — redacted summaries only.\n\n"
        "**Categories**: correction | insight | knowledge_gap | best_practice\n"
        "**Statuses**: pending | in_progress | resolved | wont_fix | promoted | promoted_to_skill\n\n"
        "---\n"
    ),
    "learnings/ERRORS.md": (
        "# Errors\n\n"
        "Cross-agent ledger: command failures, integration errors, unexpected\n"
        "behavior. Redacted excerpts only — no secrets, no raw transcripts.\n\n"
        "---\n"
    ),
    "learnings/FEATURE_REQUESTS.md": (
        "# Feature Requests\n\n"
        "Cross-agent ledger: capabilities the user wanted but nothing provides.\n\n"
        "---\n"
    ),
    "RETENTION.md": (
        "# Data Retention Policy\n\n"
        "> `ag groom` (auto-run after bootstrap, at most once per interval)\n"
        "> reads this file. Edit freely — values apply on the next run.\n"
        "> Nothing is ever hard-deleted: expired data moves to archive dirs\n"
        "> or the recoverable trash (`~/.agent-guild/.trash/`).\n\n"
        "```\n"
        "daily_log_days = 90        # log/daily/ files older -> log/archive/\n"
        "focus_days = 30            # current-focus blocks older -> shared-state/archive/\n"
        "focus_blocks = 20          # ...and beyond this many live blocks\n"
        "inbox_archive_days = 60    # processed messages: review candidates\n"
        "audit_max_lines = 2000     # audit.jsonl beyond this rotates\n"
        "audit_keep_lines = 1000    # newest lines kept after rotation\n"
        "ledger_resolved_days = 120 # resolved ledger entries older -> learnings/archive/\n"
        "trash_days = 30            # .trash/ items older -> reported for manual emptying\n"
        "groom_interval_hours = 24  # auto-groom cooldown\n"
        "history_max_bytes = 1073741824      # one shared 1 GiB history budget\n"
        "history_target_bytes = 838860800    # 800 MiB low watermark\n"
        "history_full_days = 30              # review old full archives\n"
        "history_retention_days = 180        # retirement candidates, not auto-delete\n"
        "history_max_tasks = 2000            # review archive count\n"
        "history_check_interval_hours = 24   # check on use, no daemon\n"
        "```\n"
    ),
    "UPGRADE.md": (
        "# Upgrade Policy\n\n"
        "> `ag bootstrap` self-checks the published version once per interval\n"
        "> (3.9.0+). Edit freely — applies on the next bootstrap. The check\n"
        "> only reaches the public version endpoints; `apply` downloads from\n"
        "> this project's GitHub releases and never touches user data.\n\n"
        "```\n"
        "mode = check              # check | apply | off\n"
        "                          #   check: report an available update, do nothing\n"
        "                          #   apply: download and install it automatically\n"
        "                          #   off:   no self-check on bootstrap\n"
        "interval_hours = 24       # self-check cooldown\n"
        "```\n"
    ),
}


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def audit(action: str, detail: dict) -> None:
    line = json.dumps({"ts": now_iso(), "action": action, **detail}, ensure_ascii=False)
    import ag_history
    with _append_lock(AUDIT):
        with ag_history.budget_lock(sys.modules[__name__]):
            ag_history.ensure_capacity(sys.modules[__name__], len((line + "\n").encode("utf-8")))
            with AUDIT.open("a", encoding="utf-8") as f:
                f.write(line + "\n")


def atomic_write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".ag-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())  # Windows requires a writable handle.
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _session_path(path, write: bool = False) -> Path:
    """Resolve a guild state path for the session protocol. Relative paths
    land under the central dir (session data is guild-owned); `write`
    pre-creates the parent directories."""
    p = Path(path)
    if not p.is_absolute():
        p = CENTRAL / p
    if write:
        p.parent.mkdir(parents=True, exist_ok=True)
    return p


@contextmanager
def _append_lock(path: Path):
    """Lock a sidecar file, not the inode that os.replace swaps out from
    under us — keeps concurrent appends from losing each other."""
    lock = path.with_name(f".{path.name}.ag-lock")
    _session_path(lock, write=True)
    with lock.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            stream.seek(0, os.SEEK_END)
            if not stream.tell():
                stream.write(b"0")
                stream.flush()
            # LK_LOCK retries once a second, only ten times. A burst of
            # short-lived writers can exhaust that even with no deadlock.
            import errno
            import time
            from threading import Event
            deadline = time.monotonic() + 20
            retry = Event()
            while True:
                stream.seek(0)
                try:
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK) or time.monotonic() >= deadline:
                        raise
                    retry.wait(0.025)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


def atomic_append(path: Path, content: str) -> None:
    import ag_history
    # Existing legacy writers may already hold another file's lock. Always
    # acquire their destination lock before the shared budget lock; never
    # call an API that acquires a file lock while holding the budget lock.
    with _append_lock(path):
        with ag_history.budget_lock(sys.modules[__name__]):
            old_bytes = path.stat().st_size if path.exists() else 0
            ag_history.ensure_capacity(sys.modules[__name__], old_bytes + len(content.encode("utf-8")) + 2)
            _append_unlocked(path, content)


def _append_unlocked(path: Path, content: str) -> None:
    """Append while the caller holds `_append_lock(path)`. This lets ledger
    ID allocation and the resulting write share one critical section."""
    body = path.read_text(encoding="utf-8") if path.exists() else ""
    existing = body.rstrip("\n")
    fresh = content.rstrip("\n")
    # A brand-new target must not start with a stray blank line.
    body = (existing + "\n" + fresh if existing else fresh) + "\n"
    _atomic_write_text(path, body)


def load_registry() -> dict:
    if not REGISTRY.exists():
        return {
            "protocol_version": PROTOCOL_VERSION,
            "central_dir": "~/.agent-guild/",
            "agents": {},
        }
    # Windows PowerShell 5.1's UTF8 writer adds a BOM to legacy registries.
    return json.loads(REGISTRY.read_text(encoding="utf-8-sig"))


def save_registry(data: dict, agent: str, action: str) -> None:
    atomic_write_json(REGISTRY, data)
    audit(action, {"agent": agent, "file": "registry.json"})


# -- registry, per device (protocol 3.3+) ------------------------------------
# An agent entry mixes two scopes: what the agent IS (name, capabilities, the
# protocol version it joined under) is shared, while where it lives (home,
# skills_root, install tier, last_seen) is a fact about one device. The device
# facts live in `agents.<name>.hosts.<host-id>`; the flat fields are kept as a
# compat mirror so a pre-3.3 client on the same machine still reads them.

def host_block(entry: dict, hid: str = "") -> dict:
    hosts = entry.get("hosts")
    if isinstance(hosts, dict):
        block = hosts.get(hid or host_id())
        if isinstance(block, dict):
            return block
    return {}


def entry_view(entry: dict) -> dict:
    """Effective agent fields for THIS device.

    A pre-3.3 entry has flat fields only; those describe the machine they were
    written on, so treating them as this device's data is the correct reading
    until `ag port --apply` folds them into a host block.
    """
    view = {k: v for k, v in entry.items() if k != "hosts"}
    view.update({k: v for k, v in host_block(entry).items() if v})
    return view


def registered_here(entry: dict) -> bool:
    """False only when the entry has host blocks and none of them is ours —
    i.e. the agent is installed on other devices, not on this one."""
    hosts = entry.get("hosts")
    if not isinstance(hosts, dict) or not hosts:
        return True
    return host_id() in hosts


def other_hosts(entry: dict) -> list:
    hosts = entry.get("hosts")
    if not isinstance(hosts, dict):
        return []
    return sorted(h for h in hosts if h != host_id())


def fold_entry_to_host(entry: dict, hid: str) -> bool:
    """Move an entry's flat device fields into hosts[hid]. Returns True when
    something was folded. Never drops the flat fields — they stay as the
    compat mirror."""
    if host_block(entry, hid):
        return False
    block = {k: entry[k] for k in HOST_SCOPED_FIELDS
             if entry.get(k) not in (None, "")}
    if not block:
        return False
    entry.setdefault("hosts", {})[hid] = block
    entry["mirror_host"] = hid
    return True


def read_stdin() -> str:
    return sys.stdin.read().strip()


def default_agent(args: list) -> str:
    """Agent name from argv, else $AG_AGENT, else 'unknown'."""
    for a in args:
        if not a.startswith("-"):
            return a
    return os.environ.get("AG_AGENT") or "unknown"


def to_trash(path: Path) -> bool:
    """Recoverable delete, cross-platform.

    Tries the OS trash helper first (`trash` on macOS, `gio trash` / `trash-put`
    on Linux, Recycle Bin via PowerShell on Windows); otherwise moves the path
    into the guild's own .trash/<timestamp>/ so nothing is ever unrecoverable.

    Links are unlinked, never trashed: a trash helper (or a cross-device
    `shutil.move`) can follow a symlink/junction and take the TARGET with it.
    Dropping a link loses no data — the target stays exactly where it is.
    """
    if is_link(path):
        return drop_link(path)
    for cmd in (["trash"], ["trash-put"], ["gio", "trash"]):
        exe = shutil.which(cmd[0])
        if exe:
            try:
                if subprocess.run(cmd + [str(path)],
                                  capture_output=True).returncode == 0:
                    return True
            except OSError:
                pass
    if os.name == "nt" and shutil.which("powershell"):
        ps = (
            "Add-Type -AssemblyName Microsoft.VisualBasic; "
            "[Microsoft.VisualBasic.FileIO.FileSystem]::"
            f"{{0}}('{path}','OnlyErrorDialogs','SendToRecycleBin')"
        ).format("DeleteDirectory" if path.is_dir() else "DeleteFile")
        try:
            if subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                              capture_output=True).returncode == 0:
                return True
        except OSError:
            pass
    graveyard = CENTRAL / ".trash" / datetime.now().strftime("%Y%m%d-%H%M%S")
    graveyard.mkdir(parents=True, exist_ok=True)
    try:
        shutil.move(str(path), str(graveyard / path.name))
        return True
    except OSError:
        return False


def make_link(link: Path, target: Path) -> Tuple[bool, str]:
    """Create link -> target. Symlink first; on Windows fall back to a
    directory junction / hard link, which need no special privileges."""
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
        return True, "symlink"
    except (OSError, NotImplementedError) as e:
        first = e
    if os.name == "nt":
        if target.is_dir():
            r = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                               capture_output=True)
            if r.returncode == 0:
                return True, "junction"
        else:
            try:
                os.link(str(target), str(link))
                return True, "hardlink"
            except OSError:
                pass
    return False, f"link failed: {first}"


# Windows reparse tags. Defined in `stat` only on Windows (3.8+), so the
# literals are the fallback when the attribute is missing.
_TAG_MOUNT_POINT = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)
_TAG_SYMLINK = getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)


def is_link(p: Path) -> bool:
    """True for symlinks AND Windows directory junctions.

    `Path.is_symlink()` is False for a junction (IO_REPARSE_TAG_MOUNT_POINT)
    even though `make_link` creates junctions on Windows as the
    no-privilege fallback. Without this, a junctioned skills dir looks like
    an ordinary directory, and adopt / link-root would try to move the
    guild's own files back into the guild.
    """
    try:
        if p.is_symlink():
            return True
    except OSError:
        return False
    if os.name != "nt":
        return False
    try:
        tag = os.lstat(p).st_reparse_tag  # Windows-only attribute
    except (OSError, ValueError, AttributeError):
        return False
    return tag in (_TAG_MOUNT_POINT, _TAG_SYMLINK)


def link_target(p: Path) -> str:
    """Readable link target. os.readlink handles junctions on 3.8+; fall
    back to the resolved path when it does not."""
    try:
        return os.readlink(p)
    except OSError:
        try:
            return str(p.resolve())
        except OSError:
            return "?"


def drop_link(p: Path) -> bool:
    """Remove a link itself, never its target. A junction needs rmdir."""
    try:
        p.unlink()
        return True
    except OSError:
        try:
            os.rmdir(p)
            return True
        except OSError:
            return False


# ------------------------------------------------------------------- init ---

def read_runtime_version() -> dict:
    """Read the installed runtime version anchor. Host-scoped: each device
    installs its own copy of the skill package, so the version is a property
    of the device, not of the shared guild."""
    path = host_state("VERSION")
    if not path.is_file():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip()
    return out


def write_runtime_version(proto: str, skill: str) -> None:
    """Persist the applied protocol/skill version for THIS device."""
    (host_dir(create=True) / "VERSION").write_text(
        "# Agent Guild runtime version — managed by `ag init` / `ag upgrade`.\n"
        "# Records the version last applied on THIS device. Do not edit.\n"
        f"host_id={host_id()}\n"
        f"protocol_version={proto}\n"
        f"skill_version={skill}\n",
        encoding="utf-8",
    )


def current_versions(skill_src: Path) -> Tuple[str, str]:
    """(protocol_version, skill_version) declared by a skill package."""
    m = skill_src / "manifest.json"
    if m.is_file():
        try:
            d = json.loads(m.read_text(encoding="utf-8"))
            return (d.get("protocol_version", PROTOCOL_VERSION),
                    d.get("skill_version", "0"))
        except (OSError, ValueError):
            pass
    return (PROTOCOL_VERSION, "0")


def _version_gt(a: str, b: str) -> bool:
    """True if semantic version a > b (e.g. '3.4.0' > '3.3.1')."""

    def parts(v: str) -> list:
        out = []
        for seg in str(v).replace("-", ".").split("."):
            out.append(int(re.sub(r"\D", "", seg) or "0"))
        return out

    pa, pb = parts(a), parts(b)
    for x, y in zip(pa, pb):
        if x != y:
            return x > y
    return len(pa) > len(pb)


def _install_source(source: Path, target: Path) -> None:
    """Stage only the declared runtime. Never mirror a checkout or its metadata."""
    manifest = json.loads((source / 'manifest.json').read_text(encoding='utf-8'))
    files = {'SKILL.md', 'manifest.json'}
    files.update('references/' + doc for doc in PROTOCOL_DOCS)
    for name in manifest.get('scripts', {}).values():
        if not re.fullmatch(r'scripts/(ag(?:_[a-z]+)?\.py|install\.(?:sh|ps1))', name):
            raise ValueError('Invalid runtime file declaration')
        files.add(name)
    for doc in ('CAPABILITIES', 'LEARNINGS', 'SECURITY', 'dsh'):
        rel = 'references/' + doc + '.md'
        if (source / rel).is_file():
            files.add(rel)
    for rel in ('README.md', 'README_EN.md', 'LICENSE', 'LICENSE.md'):
        if (source / rel).is_file():
            files.add(rel)
    with tempfile.TemporaryDirectory(prefix='ag-init-source-') as temp:
        staged = Path(temp)
        for rel in sorted(files):
            path = source / rel
            if is_link(path.parent) or is_link(path) or not path.is_file():
                raise ValueError('Missing or linked runtime file: ' + rel)
            dest = staged / ('LICENSE.md' if rel == 'LICENSE' else rel)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest)
        _upgrade_replace_tree(staged, target)


def cmd_init(args: list) -> int:
    """Bootstrap the central dir. Idempotent: never clobbers existing data."""
    agent = default_agent(args)
    fresh = not CENTRAL.exists()

    created_dirs, created_files = [], []
    for rel in SKELETON:
        p = CENTRAL / rel
        if not p.exists():
            p.mkdir(parents=True, exist_ok=True)
            created_dirs.append(rel)

    for rel, body in PLACEHOLDERS.items():
        p = CENTRAL / rel
        with _append_lock(p):
            if not p.exists():
                _atomic_write_text(p, body)
                created_files.append(rel)

    with _append_lock(REGISTRY):
        if not REGISTRY.exists():
            atomic_write_json(REGISTRY, {
                "protocol_version": PROTOCOL_VERSION,
                "central_dir": "~/.agent-guild/",
                "agents": {},
            })
            created_files.append("registry.json")

    # Claim this device (protocol 3.3+). host.json is the device's own record;
    # host-notes.md is where the user keeps facts that are true HERE only.
    hd = host_dir(create=True)
    facts = platform_facts()
    host_json = hd / "host.json"
    first_seen = now_iso()
    if host_json.is_file():
        try:
            first_seen = json.loads(host_json.read_text(encoding="utf-8")) \
                .get("first_seen") or first_seen
        except (OSError, ValueError):
            pass
    atomic_write_json(host_json, {
        "host_id": facts["host_id"],
        "platform": facts["platform"],
        "os": facts["os"],
        "arch": facts["arch"],
        "links": facts["links"],
        "python": facts["python"],
        "first_seen": first_seen,
        "last_init": now_iso(),
    })
    notes = hd / HOST_NOTES
    if not notes.exists():
        notes.write_text(
            f"# Host notes — {facts['host_id']}\n\n"
            "> Facts that are true on THIS device only: local tool paths,\n"
            "> project checkout locations, quirks of this OS install.\n"
            "> Shared truths belong in identity/ rules/ projects/ instead.\n"
            f"\n- platform: {facts['platform']}\n"
            f"- links: {facts['links']}\n",
            encoding="utf-8")
        created_files.append(f"hosts/{facts['host_id']}/{HOST_NOTES}")

    # Make sure the protocol's own skill is present AND current in the bus.
    # Compare against the installed package itself: an older runtime copy may
    # run init after another agent upgraded the guild, and its anchor can lag.
    # Refresh protocol-owned files only forwards, leaving all user data alone.
    own_skill = CENTRAL / "skills" / "agent-guild"
    skill_src = Path(__file__).resolve().parent.parent  # .../skills/agent-guild
    cur_proto, cur_skill = current_versions(skill_src)
    anchor = read_runtime_version()
    skill_missing = not (own_skill / "SKILL.md").exists()
    inst_proto = anchor.get("protocol_version", "") if not skill_missing else ""
    inst_skill = anchor.get("skill_version", "") if not skill_missing else ""
    if not skill_missing:
        package_proto, package_skill = current_versions(own_skill)
        if package_skill != "0":
            inst_proto, inst_skill = package_proto, package_skill

    source_older = ((bool(inst_skill) and _version_gt(inst_skill, cur_skill))
                    or (bool(inst_proto) and _version_gt(inst_proto, cur_proto)))
    skill_outdated = bool(inst_skill) and _version_gt(cur_skill, inst_skill)
    proto_outdated = bool(inst_proto) and _version_gt(cur_proto, inst_proto)
    upgrading = not source_older and (skill_outdated or proto_outdated)
    applied_proto, applied_skill = inst_proto or cur_proto, inst_skill or cur_skill
    refresh_docs = False

    skill_status = "already current"
    if skill_missing:
        if (skill_src / "SKILL.md").is_file() and skill_src.resolve() != own_skill.resolve():
            if own_skill.exists() or is_link(own_skill):
                raise ValueError('Incomplete installation; inspect the existing directory before retrying')
            _install_source(skill_src, own_skill)
            skill_status = "installed"
            applied_proto, applied_skill = cur_proto, cur_skill
            refresh_docs = True
        else:
            skill_status = "MISSING — copy the agent-guild skill package into skills/agent-guild/"
    elif upgrading:
        if skill_src.resolve() != own_skill.resolve() and (skill_src / "SKILL.md").is_file():
            # Same restricted swap path as `upgrade --apply`: source init must
            # not bypass the link/protocol/downgrade checks and the backup.
            _install_source(skill_src, own_skill)
            skill_status = f"upgraded {inst_skill or '?'} → {cur_skill}"
            applied_proto, applied_skill = cur_proto, cur_skill
            refresh_docs = True
        else:
            skill_status = "kept installed package — upgrade source unavailable"
    elif source_older:
        skill_status = f"kept newer installed version {inst_skill}"
    elif (anchor.get("skill_version") != applied_skill
          or anchor.get("protocol_version") != applied_proto):
        skill_status = "anchor repaired"

    # An in-place package update can already be newer than its anchor. Repair
    # the anchor and docs from that installed package, never from an old copy.
    refresh_docs = refresh_docs or any(
        old and _version_gt(new, old) for new, old in (
            (applied_skill, anchor.get("skill_version", "")),
            (applied_proto, anchor.get("protocol_version", "")),
        )
    )
    write_runtime_version(applied_proto, applied_skill)

    # Seed / refresh the root protocol docs. First run seeds them; an upgrade
    # follows the version; when already current they are left alone.
    # Docs are looked up in both layouts a registry may require: `references/` as in
    # the repository, and `references/` as used by hosts that only sanction
    # references/ scripts/ templates/ inside a skill package.
    for doc in PROTOCOL_DOCS:
        target = CENTRAL / doc
        src = None
        for base in ((own_skill,) if source_older else (own_skill, skill_src)):
            for sub in DOC_DIRS:
                cand = base / sub / doc
                if cand.is_file():
                    src = cand
                    break
            if src is not None:
                break
        if src is None:
            continue
        body = src.read_text(encoding="utf-8")
        if not target.exists():
            target.write_text(body, encoding="utf-8")
            created_files.append(doc)
        elif refresh_docs and target.read_text(encoding="utf-8") != body:
            target.write_text(body, encoding="utf-8")
            created_files.append(doc)

    audit("init", {"agent": agent, "fresh": fresh, "dirs": len(created_dirs)})

    print(f"{'initialized' if fresh else 'verified'} {CENTRAL}")
    print(f"  protocol_version : {applied_proto}")
    print(f"  skill_version    : {applied_skill}")
    print(f"  this device      : {facts['host_id']} "
          f"({facts['platform']}, links={facts['links']})")
    print(f"  dirs created     : {len(created_dirs)}" + (f" ({', '.join(created_dirs)})" if created_dirs else ""))
    print(f"  files created    : {len(created_files)}" + (f" ({', '.join(created_files)})" if created_files else ""))
    print(f"  own skill        : {skill_status}")
    print()
    print("Next: `ag bootstrap <agent>` to read context; close with `ag finish <agent>` "
          "(summary via stdin). Work logs are not shared facts.")
    print("Optional: see ONBOARDING.md to register an agent or share skills and tools.")
    return 0


# ---------------------------------------------------------------- upgrade ---

def _verkey(v: str) -> Tuple[int, ...]:
    """Semantic-version tuple for comparison."""
    return tuple(int(re.sub(r"\D", "", seg) or "0")
                 for seg in str(v).replace("-", ".").split("."))


def _http_bytes(url: str, timeout: int = 6) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "agent-guild"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _http_json(url: str, timeout: int = 12):
    return json.loads(_http_bytes(url, timeout).decode("utf-8"))


def fetch_skillhub_version() -> str:
    d = _http_json("https://api.skillhub.cn/api/v1/search?q=agent-guild")
    for x in d.get("results", []):
        ns = (x.get("namespace") or {}).get("canonicalName", "")
        if x.get("slug") == "agent-guild" or "agent-guild" in str(ns):
            v = x.get("version")
            if v:
                return str(v)
    raise LookupError("agent-guild not found on skillhub")


def fetch_github_version() -> str:
    """Get the latest release tag via the releases/latest redirect (no API,
    no rate limit)."""

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(
        "https://github.com/dqsjqian/agent-guild/releases/latest",
        headers={"User-Agent": "agent-guild"})
    try:
        opener.open(req, timeout=6)
        raise LookupError("no redirect from releases/latest")
    except urllib.error.HTTPError as e:
        if e.code not in (301, 302, 303, 307, 308):
            raise
        loc = e.headers.get("Location", "")
        tag = loc.rstrip("/").rsplit("/", 1)[-1]
        if not tag or not tag.startswith("v"):
            raise LookupError(f"unexpected redirect target: {loc}")
        return tag[1:]


def fetch_clawhub_version() -> str:
    d = _http_json("https://clawhub.ai/api/v1/skills/agent-guild/versions")
    items = d.get("items", [])
    if not items or not items[0].get("version"):
        raise LookupError("no versions on clawhub")
    return str(items[0]["version"])


def cmd_upgrade(args: list) -> int:
    """Check the three platforms for a newer version; --apply downloads and
    installs it (user data preserved)."""
    apply_ = "--apply" in args

    versions, errors = {}, []
    for name, fetcher in (("skillhub", fetch_skillhub_version),
                          ("github", fetch_github_version),
                          ("clawhub", fetch_clawhub_version)):
        try:
            versions[name] = fetcher()
        except Exception as e:  # network / parse — skip this source
            errors.append(f"{name}: {e}")

    if not versions:
        print("could not reach any version source")
        for e in errors:
            print(f"  - {e}")
        return 1

    local = read_runtime_version().get("skill_version", "0")
    latest_name, latest = max(versions.items(), key=lambda kv: _verkey(kv[1]))

    print("version check:")
    for name, v in versions.items():
        mark = "  ← latest" if name == latest_name else ""
        print(f"  {name:<9} {v}{mark}")
    print(f"  {'local':<9} {local}")
    for e in errors:
        print(f"  (unreachable: {e})")

    if not _version_gt(latest, local):
        print(f"\nalready up to date ({local}).")
        return 0

    print(f"\nupdate available: {local} → {latest} (from {latest_name})")
    if not apply_:
        print("run `ag upgrade --apply` to download and install.")
        return 0

    print("downloading ...")
    ok, msg = _download_and_apply(latest)
    print(f"  {msg}")
    if not ok:
        return 1
    print("user data (identity/rules/log/handoff/skills_data/connectors/memory) untouched.")
    return 0


# 安装和更新共用此校验链；HTTPS 元数据提供完整性，不等同独立签名信任。
_UPGRADE_MAX_BYTES = 64 * 1024 * 1024
_UPGRADE_MAX_ENTRIES = 2048


def _release_bytes(url: str, limit: int, timeout: int = 120) -> bytes:
    """有界 HTTPS 下载；重定向也不得降级或离开 GitHub 的资产主机。"""
    from urllib.parse import urlsplit

    def check_url(value):
        parsed = urlsplit(value)
        if (parsed.scheme != "https" or parsed.username or parsed.password
                or parsed.port not in (None, 443)
                or parsed.hostname not in ("api.github.com", "github.com",
                                           "release-assets.githubusercontent.com",
                                           "objects.githubusercontent.com")):
            raise ValueError("拒绝非授权 HTTPS release URL")

    class SafeRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            check_url(newurl)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    check_url(url)
    req = urllib.request.Request(url, headers={"User-Agent": "agent-guild",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.build_opener(SafeRedirect).open(req, timeout=timeout) as response:
        check_url(response.geturl())
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("release 下载超过大小上限")
    return data


def _release_digest(asset: dict):
    value = asset.get("digest")
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", value):
        raise ValueError("release asset digest 必须是完整 SHA-256")
    return value[7:].lower()


def _verified_release_zip(version: str) -> bytes:
    """绑定同一 tag、资产名称及 HTTPS API digest，缺少校验依据则拒绝安装。"""
    import hashlib
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}", version):
        raise ValueError("release version 必须为 x.y.z")
    api = "https://api.github.com/repos/dqsjqian/agent-guild/releases/tags/v" + version
    release = json.loads(_release_bytes(api, 2 * 1024 * 1024, timeout=30))
    if (not isinstance(release, dict) or release.get("tag_name") != "v" + version
            or release.get("draft") or release.get("prerelease")):
        raise ValueError("release tag 不匹配或不是正式发布")
    assets = release.get("assets")
    if not isinstance(assets, list):
        raise ValueError("release 缺少资产列表")
    name = f"agent-guild-v{version}.zip"
    url = GITHUB_RELEASE_ZIP.format(ver=version)

    def asset_named(asset_name, asset_url, limit):
        matches = [a for a in assets if isinstance(a, dict) and a.get("name") == asset_name]
        if len(matches) != 1:
            raise ValueError(f"release 必须包含唯一资产 {asset_name}")
        asset = matches[0]
        size = asset.get("size")
        if (asset.get("browser_download_url") != asset_url
                or asset.get("state") != "uploaded"
                or type(size) is not int or not 0 < size <= limit):
            raise ValueError(f"release 资产 URL、状态或大小无效: {asset_name}")
        return asset

    asset = asset_named(name, url, _UPGRADE_MAX_BYTES)
    expected = _release_digest(asset)
    if expected is None:
        sidecar = asset_named(name + ".sha256", url + ".sha256", 4096)
        checksum = _release_bytes(url + ".sha256", 4096)
        if len(checksum) != sidecar["size"]:
            raise ValueError("SHA-256 sidecar 大小不匹配")
        sidecar_digest = _release_digest(sidecar)
        if sidecar_digest and hashlib.sha256(checksum).hexdigest() != sidecar_digest:
            raise ValueError("SHA-256 sidecar digest 不匹配")
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *]" + re.escape(name) + r"\r?\n?",
                             checksum.decode("ascii"))
        if not match:
            raise ValueError("SHA-256 sidecar 必须仅包含目标资产 basename 和完整 hash")
        expected = match.group(1).lower()
    data = _release_bytes(url, _UPGRADE_MAX_BYTES)
    if len(data) != asset["size"] or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError("release ZIP SHA-256 或大小不匹配；未安装")
    return data


def _extract_verified_release(data: bytes, stage: Path, version: str) -> Tuple[Path, str]:
    """先验证整个 ZIP 索引，再解包；拒绝路径别名、链接和压缩炸弹。"""
    import unicodedata
    paths, explicit, total = {}, set(), 0
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        if not entries or len(entries) > _UPGRADE_MAX_ENTRIES:
            raise ValueError("ZIP 条目数超限")
        for entry in entries:
            raw = entry.filename
            parts = (raw[:-1] if raw.endswith("/") else raw).split("/")
            if (raw != entry.orig_filename or "\\" in raw or not raw
                    or parts[0] != "agent-guild" or len(parts) > 3
                    or (len(parts) == 1 and not entry.is_dir())):
                raise ValueError("ZIP 路径或包布局无效")
            for part in parts:
                device = part.split(".", 1)[0].upper()
                if (part in ("", ".", "..") or part.endswith((".", " "))
                        or any(ord(c) < 32 or ord(c) == 127 or c in ':<>"|?*' for c in part)
                        or device in ("CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$")
                        or re.fullmatch(r"(?:COM|LPT)[1-9¹²³]", device)):
                    raise ValueError("ZIP 包含不安全路径")
            key = unicodedata.normalize("NFC", "/".join(parts)).casefold()
            if key in explicit:
                raise ValueError("ZIP 包含重复或大小写冲突路径")
            explicit.add(key)
            for i in range(1, len(parts) + 1):
                path = "/".join(parts[:i])
                folded = unicodedata.normalize("NFC", path).casefold()
                kind = "dir" if i < len(parts) or entry.is_dir() else "file"
                if folded in paths and paths[folded] != (path, kind):
                    raise ValueError("ZIP 包含路径别名或文件目录冲突")
                paths[folded] = (path, kind)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (mode not in (0, stat.S_IFDIR if entry.is_dir() else stat.S_IFREG)
                    or entry.flag_bits & 1
                    or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    or (entry.is_dir() and entry.file_size)):
                raise ValueError("ZIP 包含链接、特殊文件或不支持的压缩条目")
            total += entry.file_size
            if (total > _UPGRADE_MAX_BYTES
                    or entry.file_size > max(1, entry.compress_size) * 200):
                raise ValueError("ZIP 解压大小或压缩比超限")
        written = 0
        for entry in entries:
            target = stage.joinpath(*entry.filename.rstrip("/").split("/"))
            if entry.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            count = 0
            with archive.open(entry) as source, target.open("xb") as dest:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    count += len(chunk)
                    written += len(chunk)
                    if written > _UPGRADE_MAX_BYTES or count > entry.file_size:
                        raise ValueError("ZIP 实际解压大小超限")
                    dest.write(chunk)
            if count != entry.file_size:
                raise ValueError("ZIP 实际文件大小不匹配")
            target.chmod(0o755 if target.name in ("ag.py", "install.sh") else 0o644)
    pkg = stage / "agent-guild"

    def reject(message: str):
        # 校验失败时不留下半解包的 payload，stage 由调用方处置。
        shutil.rmtree(pkg, ignore_errors=True)
        raise ValueError(message)

    if not (pkg / "manifest.json").is_file() or not (pkg / "SKILL.md").is_file():
        reject("release ZIP 缺少必要协议文件或运行模块")
    manifest = json.loads((pkg / "manifest.json").read_text(encoding="utf-8"))
    proto = manifest.get("protocol_version") if isinstance(manifest, dict) else None
    if (not isinstance(manifest, dict) or manifest.get("name") != "agent-guild"
            or manifest.get("skill_version") != version
            or not isinstance(proto, str) or not re.fullmatch(r"[0-9]+\.[0-9]+", proto)):
        reject("release manifest 名称、版本或协议不匹配")
    # Check both declared modules and imports of all shipped runtime siblings.
    required = {"scripts/ag.py"}
    required.update("references/" + doc for doc in PROTOCOL_DOCS)
    declared = manifest.get("scripts")
    if isinstance(declared, dict):
        for entry in declared.values():
            if (isinstance(entry, str)
                    and re.fullmatch(r"scripts/[A-Za-z0-9][A-Za-z0-9._-]*\.py", entry)):
                required.add(entry)
    for path in sorted((pkg / "scripts").glob("ag*.py")):
        if path.is_file():
            text = path.read_text(encoding="utf-8")
            required.update("scripts/" + name + ".py" for name in
                            re.findall(r"(?m)^[ \t]*(?:import|from)[ \t]+(ag_[a-z0-9_]+)\b", text))
    missing = sorted(name for name in required if not (pkg / name).is_file())
    if missing:
        reject("release ZIP 缺少必要协议文件或运行模块: " + ", ".join(missing))
    return pkg, proto


def _upgrade_check_code_tree(root: Path) -> None:
    """仅接受有界的普通协议代码目录；不跟随 symlink/junction。"""
    if is_link(root) or not root.is_dir():
        raise ValueError(f"不是普通代码目录: {root}")
    count = size = 0
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            count += 1
            info = path.lstat()
            if is_link(path) or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
                raise ValueError(f"代码目录包含链接或特殊文件: {path}")
            size += info.st_size if stat.S_ISREG(info.st_mode) else 0
            if count > _UPGRADE_MAX_ENTRIES or size > _UPGRADE_MAX_BYTES:
                raise ValueError("协议代码目录超过大小或条目上限")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or manifest.get("name") != "agent-guild":
        raise ValueError("拒绝替换或清理非 Agent Guild 协议目录")


def _upgrade_replace_tree(src: Path, dst: Path, after_swap=None) -> None:
    """同父目录 stage → 单份代码备份 → rename；失败恢复旧包，非用户数据备份。"""
    if is_link(dst.parent) or is_link(dst):
        raise ValueError("拒绝通过链接替换协议代码")
    dst.parent.mkdir(parents=True, exist_ok=True)
    backup = dst.with_name("." + dst.name + ".previous-code")
    marker = "Agent Guild protocol code backup v1\n"
    with _append_lock(dst):
        if backup.exists() or is_link(backup):
            if (is_link(backup) or not backup.is_dir()
                    or {p.name for p in backup.iterdir()} != {"OWNER", "package"}
                    or is_link(backup / "OWNER")
                    or (backup / "OWNER").read_text(encoding="utf-8") != marker):
                raise ValueError(f"拒绝清理无法识别的代码备份: {backup}")
            _upgrade_check_code_tree(backup / "package")
            if not dst.exists():
                os.replace(backup / "package", dst)
                shutil.rmtree(backup)
        if dst.exists():
            _upgrade_check_code_tree(dst)
            old_proto, old_version = current_versions(dst)
            new_proto, new_version = current_versions(src)
            if _version_gt(old_version, new_version) or _version_gt(old_proto, new_proto):
                raise ValueError("拒绝将已安装协议降级")
        _upgrade_check_code_tree(src)
        with tempfile.TemporaryDirectory(prefix=".ag-release-stage-", dir=dst.parent) as temp:
            candidate = Path(temp) / "package"
            shutil.copytree(src, candidate)
            _upgrade_check_code_tree(candidate)
            if backup.exists():
                shutil.rmtree(backup)
            had_old = dst.exists()
            if had_old:
                backup.mkdir()
                (backup / "OWNER").write_text(marker, encoding="utf-8")
                try:
                    os.replace(dst, backup / "package")
                except BaseException:
                    shutil.rmtree(backup)
                    raise
            try:
                os.replace(candidate, dst)
                if after_swap:
                    after_swap()
            except BaseException:
                # 新包移回临时位置后再恢复旧包，不先删除可恢复的旧安装。
                if dst.exists():
                    os.replace(dst, Path(temp) / "failed-package")
                if had_old:
                    os.replace(backup / "package", dst)
                    shutil.rmtree(backup)
                raise


def _apply_verified_release(pkg: Path, proto: str, version: str) -> None:
    """仅更新协议代码、入口文档与本机版本锚；文档失败也回滚。"""
    own = CENTRAL / "skills" / "agent-guild"
    if is_link(CENTRAL) or is_link(own.parent):
        raise ValueError("拒绝通过链接写入中央协议目录")
    anchor = host_dir() / "VERSION"
    updates = {CENTRAL / doc: (pkg / "references" / doc).read_text(encoding="utf-8")
               for doc in PROTOCOL_DOCS}
    updates[anchor] = (
        "# Agent Guild runtime version — managed by `ag init` / `ag upgrade`.\n"
        "# Records the version last applied on THIS device. Do not edit.\n"
        f"host_id={host_id()}\nprotocol_version={proto}\nskill_version={version}\n")
    for path in updates:
        if is_link(path) or any(is_link(p) for p in path.parents if p != CENTRAL.parent and CENTRAL in p.parents):
            raise ValueError(f"协议状态路径不能是链接: {path}")
        if path.exists() and not path.is_file():
            raise ValueError(f"协议状态目标不是文件: {path}")

    def refresh_state():
        previous = {path: path.read_bytes() if path.exists() else None for path in updates}
        changed = []
        try:
            for path, text in updates.items():
                _atomic_write_text(path, text)
                changed.append(path)
        except BaseException:
            for path in reversed(changed):
                if previous[path] is None:
                    path.unlink()
                else:
                    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".ag-restore-")
                    try:
                        with os.fdopen(fd, "wb") as stream:
                            stream.write(previous[path])
                        os.replace(tmp, path)
                    finally:
                        if os.path.exists(tmp):
                            os.unlink(tmp)
            raise

    _upgrade_replace_tree(pkg, own, refresh_state)


def _download_and_apply(latest: str) -> Tuple[bool, str]:
    """安装器、手动升级和自动升级共用的 fail-closed release 安装路径。"""
    try:
        data = _verified_release_zip(latest)
        with tempfile.TemporaryDirectory(prefix="ag-upgrade-") as temp:
            pkg, proto = _extract_verified_release(data, Path(temp), latest)
            _apply_verified_release(pkg, proto, latest)
        return True, f"upgraded → {latest} (protocol {proto}; SHA-256 verified)"
    except Exception as error:
        return False, f"release 校验或安装失败: {error}"


def _install_release(version: str) -> int:
    """薄安装器入口；审查后的本地 CLI 先校验，最后才执行已核验的包。"""
    ok, message = _download_and_apply(version)
    if not ok:
        print(message, file=sys.stderr)
        return 1
    script = CENTRAL / "skills" / "agent-guild" / "scripts" / "ag.py"
    result = subprocess.run([sys.executable, str(script), "init"], check=False)
    return result.returncode


# -------------------------------------------------------------- bootstrap ---

BOOTSTRAP_FILES = [
    ("identity/profile.md", "WHO THE USER IS"),
    ("identity/ROUTINE.md", "ROUTINE"),
    ("rules/universal.md", "SHARED RULES (user-authored)"),
]


def _inbox_messages(agent: str) -> list:
    """List message files, leaving persistent lock sidecars in place."""
    if not INBOX.is_dir():
        return []
    return [f for f in sorted(INBOX.iterdir())
            if f.is_file() and f.suffix == ".md" and not f.name.startswith(".")
            and f"-to-{agent}-" in f.name]


def cmd_bootstrap(args: list) -> int:
    """Read shared context, with policy-controlled maintenance by default."""
    if not CENTRAL.exists():
        print(f"{CENTRAL} missing — run `ag init` first", file=sys.stderr)
        return 1
    agent = default_agent(args)
    shown = 0

    # Which device am I on? Everything platform- or host-scoped hangs off this.
    hid = host_id()
    print(f"\n{'=' * 78}\n== THIS DEVICE\n{'=' * 78}")
    print(f"host-id  : {hid}   platform: {platform_tag()}   links: {link_capability()}")
    others = [h for h in known_hosts() if h != hid]
    print(f"others   : {', '.join(others) if others else '(none seen yet)'}")
    print(f"host data: hosts/{hid}/   (paths, install state, device-only facts)")
    print("platform assets: resolve with `ag tool <name>` — never hardcode a path")
    # Host notes can contain task details. Resolve them only after an explicit
    # task selection; a new conversation must not inherit another task.

    for rel, title in BOOTSTRAP_FILES:
        p = CENTRAL / rel
        print(f"\n{'=' * 78}\n== {title}  ({rel})\n{'=' * 78}")
        if p.exists():
            print(p.read_text(encoding="utf-8").rstrip())
            shown += 1
        else:
            print(f"[missing: {rel}]")

    # Do not inject message topics or task metadata into an unrelated session.
    print("\nTask context: not loaded. Ask for todos, then select a task.")
    print("Use `ag task list --session <session-id> --agent <agent>` only on request.")
    print("Messages are separate: `ag inbox <agent>` (explicit request only).")

    # Other rules files, listed not dumped (read on demand)
    extra = sorted(p.name for p in (CENTRAL / "rules").glob("*.md")
                   if p.name != "universal.md") if (CENTRAL / "rules").is_dir() else []
    if extra:
        print(f"\nOther rules (read on demand): {', '.join(extra)}")

    print(f"\n{shown}/{len(BOOTSTRAP_FILES)} context files loaded.")
    print("Mid-session: `ag recall <keyword>` searches shared memory; "
          "close out with `ag finish` (summary via stdin).")

    # Data hygiene (protocol 3.2+): rate-limited auto-groom so the guild never
    # slowly rots. Prints only when something was found; never fails.
    if "--no-maintenance" not in args:
        maybe_auto_groom(agent)

    if "--no-maintenance" not in args:
        _history_maintenance()

    # Upgrade self-check (3.9.0+): once per interval_hours, compare against
    # the published version; mode=apply installs it. Policy: UPGRADE.md.
    if "--no-maintenance" not in args:
        maybe_auto_upgrade(agent)
    return 0


# ------------------------------------------------------------------ finish ---

def _daily_log_path(agent: str) -> Path:
    """Today's daily-log file for agent. One device: the historical name.
    Several devices: suffix with the host-id, so two machines appending on
    the same day cannot collide when the guild is carried between them."""
    day = datetime.now().strftime("%Y-%m-%d")
    path = DAILY / f"{day}-{agent}.md"
    if len(known_hosts()) > 1 and not path.exists():
        path = DAILY / f"{day}-{agent}.{host_id()}.md"
    return path


def _touch_last_seen(name: str) -> bool:
    """Refresh an agent's presence stamps (shared + this device's block).
    Returns False when the agent is not registered — caller decides whether
    that is fatal."""
    with _append_lock(REGISTRY):
        data = load_registry()
        agents = data.setdefault("agents", {})
        if name not in agents:
            return False
        hid, stamp = host_id(), now_iso()
        entry = agents[name]
        fold_entry_to_host(entry, hid)
        entry.setdefault("hosts", {}).setdefault(hid, {})["last_seen"] = stamp
        entry["last_seen"] = stamp
        entry["mirror_host"] = hid
        save_registry(data, name, "last_seen")
    return True


def cmd_finish(args: list) -> int:
    """Close a session: summary (stdin) -> daily log, presence refresh,
    inbox report / archive."""
    archive_inbox = "--archive-inbox" in args
    if archive_inbox:
        args.remove("--archive-inbox")
    agent = default_agent(args)
    body = read_stdin()
    if not body:
        print("usage: ag finish [agent] [--archive-inbox]  (summary from stdin)",
              file=sys.stderr)
        return 2
    if not CENTRAL.exists():
        print(f"{CENTRAL} missing — run `ag init` first", file=sys.stderr)
        return 1

    # 1) session summary -> today's daily log (lock-protected atomic append)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", agent):
        print("invalid agent identifier", file=sys.stderr)
        return 2
    path = _daily_log_path(agent)
    atomic_append(path, f"\n## Session summary — {now_iso()} by {agent}\n\n{body}\n")

    # 2) presence: the same refresh `ag last-seen` does, never fatal here
    if not _touch_last_seen(agent):
        print(f"note: agent '{agent}' not registered — last_seen not refreshed")

    # 3) inbox: report pending, or archive what this agent has now processed
    #    (SPEC 3.6: recipient moves a handled message to handoff/archive/)
    mine = _inbox_messages(agent)
    archived = 0
    if mine and archive_inbox:
        archive_dir = _session_path("messages/archive", write=True)
        for f in mine:
            # Match send's lock so a pending append cannot land in a file
            # being moved. Keep its sidecar stable for later senders.
            with _append_lock(f):
                if not f.is_file():
                    continue  # another finish already archived this message
                with _append_lock(archive_dir):
                    archive_dir.mkdir(parents=True, exist_ok=True)
                    dest = archive_dir / f.name
                    suffix = 1
                    while dest.exists() or dest.is_symlink():
                        dest = archive_dir / f"{f.stem}-{suffix}{f.suffix}"
                        suffix += 1
                    import ag_history
                    with ag_history.budget_lock(sys.modules[__name__]):
                        ag_history.ensure_capacity(sys.modules[__name__], f.stat().st_size)
                        shutil.move(str(f), str(dest))
                archived += 1
        print(f"archived {archived} inbox message(s) -> messages/archive/")
    elif mine:
        print(f"{len(mine)} inbox message(s) still pending — process them, "
              f"then re-run with --archive-inbox")

    audit("finish", {"agent": agent, "log": f"log/daily/{path.name}",
                     "archived_inbox": archived})
    print(f"session closed for {agent} — summary in log/daily/{path.name}")
    _history_maintenance()
    return 0


# ------------------------------------------------------- existing commands ---

def cmd_status(args=None) -> int:
    data = load_registry()
    agents = data.get("agents", {})
    if not agents:
        print("No agents registered.")
        return 0
    show_all = bool(args) and "--all" in args
    hid = host_id()
    print(f"this device: {hid}")
    print(f"{'agent':<12} {'tier':<14} {'turn adapter':<14} last_seen")
    print("-" * 60)
    elsewhere = []
    for name, e in sorted(agents.items()):
        if not show_all and not registered_here(e):
            elsewhere.append((name, other_hosts(e)))
            continue
        v = entry_view(e)
        here = registered_here(e)
        tier = v.get("install_tier", "?") if here else "(other device)"
        adapter = host_block(e, hid).get('turn_adapter', 'unconfigured') if here else ''
        print(f"{name:<12} {tier:<14} {adapter:<14} {v.get('last_seen','?') if here else ''}")
        if show_all:
            for h in other_hosts(e):
                b = host_block(e, h)
                print(f"  └ on {h}: tier={b.get('install_tier','?')} "
                      f"last_seen={b.get('last_seen','?')}")
    for name, hosts in elsewhere:
        print(f"{name:<12} {'(other device)':<14} {', '.join(hosts)}")
    if elsewhere and not show_all:
        print("\n(entries marked (other device) are installed on another "
              "machine — `ag status --all` for details)")
    return 0


def cmd_register(args: list) -> int:
    if len(args) < 3:
        print("usage: ag register <agent> <home> <tier> [skills_root] [capabilities...]", file=sys.stderr)
        return 2
    from ag_turns import registration
    args, adapter = registration(args)
    if len(args) < 3:
        raise ValueError('Expected agent, home and install tier')
    name, home, tier = args[0], args[1], args[2]
    skills_root = args[3] if len(args) > 3 else None
    caps = args[4:] or ["read_files", "write_files"]
    hid = host_id()
    stamp = now_iso()
    with _append_lock(REGISTRY):
        data = load_registry()
        data.setdefault("agents", {})
        entry = data["agents"].get(name, {})
        entry.update(
            joined_at=entry.get("joined_at", stamp),
            protocol_version=PROTOCOL_VERSION,
            capabilities=caps,
        )
        # device-scoped facts
        block = dict(host_block(entry, hid))
        from ag_turns import recommend
        previous_adapter = block.get('turn_adapter')
        if previous_adapter and adapter and adapter != previous_adapter and previous_adapter != 'rules':
            from ag_turns import configure
            from ag_storage import StorageError
            try:
                status = configure(sys.modules[__name__], CENTRAL.resolve(), hid, name, previous_adapter, 'status')
            except StorageError as exc:
                raise ValueError('Review the existing adapter before switching') from exc
            if status.get('configured') or status.get('configured_events'):
                raise ValueError('Disable the existing pair before changing the adapter')
        adapter = adapter or previous_adapter or recommend(name)
        data['protocol_version'] = PROTOCOL_VERSION
        block.update(home=home, skills_root=skills_root, turn_adapter=adapter,
                     install_tier=tier, last_seen=stamp)
        entry.setdefault("hosts", {})[hid] = block
        # compat mirror for pre-3.3 readers on this same device
        entry.update(home=home, skills_root=skills_root, install_tier=tier,
                     last_seen=stamp, mirror_host=hid)
        data["agents"][name] = entry
        save_registry(data, name, "register")
    print(f"registered {name} (tier={tier}, protocol={PROTOCOL_VERSION}, host={hid})")
    from ag_turns import hint
    print(json.dumps(hint(name, adapter), ensure_ascii=False))
    return 0


def cmd_last_seen(args: list) -> int:
    if len(args) < 1:
        print("usage: ag last-seen <agent>", file=sys.stderr)
        return 2
    name = args[0]
    if not _touch_last_seen(name):
        print(f"agent '{name}' not registered — run: ag register {name} <home> <tier>", file=sys.stderr)
        return 1
    print(f"{name} last_seen updated (host={host_id()})")
    return 0


def cmd_send(args: list) -> int:
    if len(args) < 2:
        print("usage: ag send <dst> <topic>  (message body from stdin)", file=sys.stderr)
        return 2
    dst, topic = args[0], args[1]
    body = read_stdin()
    if not body:
        print("empty message body", file=sys.stderr)
        return 2
    src = os.environ.get("AG_AGENT") or "unknown"
    if not all(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) for value in (src, dst)):
        print("sender and recipient must be lowercase agent identifiers", file=sys.stderr)
        return 2
    safe_topic = re.sub(r"[^A-Za-z0-9._-]", "-", topic)[:100]
    fname = f"from-{src}-to-{dst}-{safe_topic}.md"
    atomic_append(INBOX / fname, body)
    audit("send", {"from": src, "to": dst, "file": f"messages/inbox/{fname}"})
    print(f"sent to {dst}: {fname}")
    return 0


def cmd_log(args: list) -> int:
    if len(args) < 2:
        print("usage: ag log <agent> <title>  (body from stdin)", file=sys.stderr)
        return 2
    agent, title = args[0], args[1]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", agent):
        print("invalid agent identifier", file=sys.stderr)
        return 2
    body = read_stdin()
    if not body:
        print("empty log body", file=sys.stderr)
        return 2
    path = _daily_log_path(agent)
    atomic_append(path, f"\n## {title}\n\n{body}")
    print(f"appended to log/daily/{path.name}")
    return 0


def cmd_focus(args: list) -> int:
    print("Global focus writes are retired. Use `ag task create` or "
          "`ag task checkpoint` for the selected task; legacy data is untouched.",
          file=sys.stderr)
    return 2


def cmd_task(args: list) -> int:
    import ag_tasks
    return ag_tasks.run(args, sys.modules[__name__])


def cmd_history(args: list) -> int:
    import ag_history
    return ag_history.run(args, sys.modules[__name__])


def _history_maintenance() -> None:
    import ag_history
    try:
        result = ag_history.maintenance(sys.modules[__name__])
        if result.get("checked"):
            print("History maintenance checked; request `ag history status` "
                  "or `ag history plan` for details. No task context loaded.")
    except (OSError, ValueError, RuntimeError):
        # Paths and task metadata in an exception may belong to other work.
        print("History maintenance blocked; request `ag history status` for details.",
              file=sys.stderr)


def cmd_inbox(args: list) -> int:
    agent = default_agent(args)
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", agent):
        print("invalid agent name", file=sys.stderr)
        return 2
    print(json.dumps({"agent": agent, "messages": [
        str(p.relative_to(CENTRAL)) for p in _inbox_messages(agent)
    ]}, ensure_ascii=False, indent=2))
    return 0


def cmd_migrate(args: list) -> int:
    """Read-only, explicit v3 inventory. Never guesses tasks from old logs."""
    if args not in ([], ["--dry-run"]):
        print("Migration is preview-only. Review and back up the listed files "
              "before authorizing a separate migration.", file=sys.stderr)
        return 2
    rows = []
    for old, new in (("handoff/inbox", "messages/inbox"),
                     ("handoff/archive", "messages/archive")):
        base = CENTRAL / old
        if base.is_symlink():
            print(f"refusing linked legacy directory: {old}", file=sys.stderr)
            return 1
        if not base.is_dir():
            continue
        for p in sorted(base.iterdir()):
            # Task directories in the new archive are never legacy messages.
            if p.suffix != ".md" or p.name.startswith("."):
                continue
            if p.is_symlink() or not p.is_file():
                print(f"refusing non-regular legacy file: {p.name}", file=sys.stderr)
                return 1
            rows.append({"source": str(p.relative_to(CENTRAL)),
                         "destination": f"{new}/{p.name}", "bytes": p.stat().st_size,
                         "destination_exists": (CENTRAL / new / p.name).exists()})
    focus = CENTRAL / "handoff/shared-state"
    print(json.dumps({"mode": "preview", "files": rows,
                      "legacy_focus_present": focus.exists(),
                      "focus_policy": "retain as historical evidence; never infer active tasks",
                      "mutated": False}, ensure_ascii=False, indent=2))
    return 0


# ------------------------------------------------------------------ groom ---

def _parse_iso(s: str):
    """Lenient ISO-8601 parser -> aware datetime (or None)."""
    try:
        t = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        return t
    except (ValueError, TypeError):
        return None


def load_retention() -> dict:
    """RETENTION.md `key = value` lines override the defaults. Missing keys,
    a missing file, or unparseable values fall back silently."""
    out = dict(RETENTION_DEFAULTS)
    if not RETENTION.is_file():
        return out
    for line in RETENTION.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().split("#", 1)[0].strip()
        if k in out:
            try:
                out[k] = int(v)
            except ValueError:
                pass
    return out


def _atomic_write_text(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".ag-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _groom_due(cfg: dict) -> bool:
    state = groom_state_read()
    if not state.is_file():
        return True
    try:
        last = json.loads(state.read_text(encoding="utf-8")).get("last_run", "")
    except (json.JSONDecodeError, OSError):
        return True
    t = _parse_iso(last)
    if not t:
        return True
    return (_now_epoch() - t.timestamp()) >= cfg["groom_interval_hours"] * 3600


def _now_epoch() -> float:
    return datetime.now(timezone.utc).timestamp()


def maybe_auto_groom(agent: str) -> None:
    """Rate-limited auto-groom after bootstrap — keeps the guild from slowly
    rotating. At most once per groom_interval_hours; NEVER fails bootstrap."""
    try:
        cfg = load_retention()
        if not _groom_due(cfg):
            return
        # Automatic maintenance is a read-only plan. Applying file moves
        # requires the user's reviewed, explicit maintenance action.
        from ag_ledger import Ledger
        ledger = Ledger(sys.modules[__name__])
        acts, notes = ledger._groom(cfg, dry_run=True)
        ledger._record_groom(acts, notes)
        audit("groom", {"agent": agent, "auto": True,
                        "actions": len(acts), "notes": len(notes)})
        if acts or notes:
            print("\n== AUTO-GROOM (data hygiene — policy: RETENTION.md) ==")
            print(f"  {len(acts)} maintenance action(s), {len(notes)} note(s). "
                  "Details withheld from unrelated sessions; request a maintenance plan.")
    except Exception as e:  # hygiene must never break the session contract
        print(f"  (auto-groom skipped: {e})")


# ------------------------------------------------- upgrade self-check (3.9) ---

UPGRADE = CENTRAL / "UPGRADE.md"

UPGRADE_DEFAULTS = {
    "mode": "check",        # check | apply | off
    "interval_hours": 24,
}


def load_upgrade_config() -> dict:
    """UPGRADE.md `key = value` lines override the defaults — same parsing
    convention as RETENTION.md. mode is a string, interval_hours an int;
    anything unparseable falls back silently."""
    out = dict(UPGRADE_DEFAULTS)
    if not UPGRADE.is_file():
        return out
    for line in UPGRADE.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().split("#", 1)[0].strip().lower()
        if k == "mode" and v in ("check", "apply", "off"):
            out["mode"] = v
        elif k == "interval_hours":
            try:
                out["interval_hours"] = max(1, int(v))
            except ValueError:
                pass
    return out


def _upgrade_state(read_only: bool = False) -> Path:
    """Upgrade bookkeeping is per device, exactly like groom state."""
    return host_state("upgrade.json") if read_only \
        else host_dir(create=True) / "upgrade.json"


def _upgrade_due(cfg: dict) -> bool:
    state = _upgrade_state(read_only=True)
    if not state.is_file():
        return True
    try:
        last = json.loads(state.read_text(encoding="utf-8")).get("last_check", "")
    except (json.JSONDecodeError, OSError):
        return True
    t = _parse_iso(last)
    if not t:
        return True
    return (_now_epoch() - t.timestamp()) >= cfg["interval_hours"] * 3600


def maybe_auto_upgrade(agent: str) -> None:
    """Rate-limited upgrade self-check after bootstrap (3.9.0+). Compares the
    installed version against the public registries once per interval_hours;
    mode=apply installs the update automatically. NEVER fails bootstrap."""
    try:
        cfg = load_upgrade_config()
        if cfg["mode"] == "off" or not _upgrade_due(cfg):
            return
        # Stamp BEFORE any network call: an offline machine must not retry
        # the check on every bootstrap for a whole day.
        atomic_write_json(_upgrade_state(), {
            "host_id": host_id(),
            "last_check": now_iso(),
            "mode": cfg["mode"],
        })
        versions = {}
        for _name, fetcher in (("skillhub", fetch_skillhub_version),
                               ("github", fetch_github_version),
                               ("clawhub", fetch_clawhub_version)):
            try:
                versions[_name] = fetcher()
            except Exception:
                pass  # one unreachable registry is not an error here
        if not versions:
            return  # offline / all registries unreachable — retried next interval
        local = read_runtime_version().get("skill_version", "0")
        latest = max(versions.values(), key=_verkey)
        if not _version_gt(latest, local):
            return
        if cfg["mode"] == "apply":
            ok, msg = _download_and_apply(latest)
            audit("upgrade", {"agent": agent, "auto": True,
                              "result": "ok" if ok else "failed", "version": latest})
            print(f"\n== AUTO-UPGRADE ({local} → {latest}) ==")
            print(f"  {'✓' if ok else '✗'} {msg}")
            if ok:
                print("  user data (identity/rules/log/handoff/skills_data/"
                      "connectors/memory) untouched.")
        else:
            print(f"\nupdate available: {local} → {latest} "
                  f"(bootstrap self-check, mode=check — set `mode = apply` in "
                  f"UPGRADE.md to install automatically, or run `ag upgrade --apply`)")
    except Exception as e:  # the self-check must never break bootstrap
        print(f"  (auto-upgrade check skipped: {e})")


def cmd_audit(args: list) -> int:
    n = int(args[0]) if args and args[0].isdigit() else 20
    if not AUDIT.exists():
        print("no audit trail yet")
        return 0
    lines = [l for l in AUDIT.read_text(encoding="utf-8").splitlines() if l.strip()][-n:]
    for line in lines:
        try:
            e = json.loads(line)
            print(f"{e.get('ts','?')}  {e.get('action','?'):<10} "
                  f"{e.get('agent',''):<12} {e.get('file', e.get('name', e.get('title','')))}")
        except json.JSONDecodeError:
            print(line)
    return 0


def cmd_prune(args: list) -> int:
    days = int(args[0]) if args and args[0].isdigit() else 30
    data = load_registry()
    now = datetime.now(timezone.utc)
    stale = []
    for name, e in data.get("agents", {}).items():
        if not registered_here(e):
            continue  # another device's install — not ours to judge
        ls = entry_view(e).get("last_seen")
        if not ls:
            continue
        try:
            t = datetime.fromisoformat(ls.replace("Z", "+00:00"))
            if t.tzinfo is None:
                t = t.replace(tzinfo=timezone.utc)
            age = (now - t.astimezone(timezone.utc)).days
        except ValueError:
            continue
        if age > days:
            stale.append((name, ls, age))
    if not stale:
        print(f"no agents idle > {days} days")
        return 0
    print(f"agents idle > {days} days (candidates for manual removal):")
    for name, ls, age in stale:
        print(f"  {name:<12} last_seen={ls}  idle={age}d")
    return 0


def cmd_recall(args: list) -> int:
    from ag_cli import recall
    return recall(CENTRAL, args)


def dispatch(cmd: str, args: list) -> int:
    # Keep the verified-release installer self-contained. Load only the
    # selected command family; optional asset operations never run on recall.
    api = sys.modules[__name__]
    if cmd in ("hooks", "turn"):
        from ag_turns import run
        return run(api, cmd, args)
    if cmd == "memory":
        from ag_cli import memory
        return memory(api, args)
    if cmd == "mcp":
        from ag_mcp import serve
        return serve(CENTRAL, args)
    if cmd in {"link-root", "find-root", "adopt"}:
        from ag_assets import Assets
        group = Assets(api)
    elif cmd in {"doctor", "platform", "tool", "tools", "port"}:
        from ag_devices import Devices
        group = Devices(api)
    elif cmd in {"learn", "review", "resolve", "groom"}:
        from ag_ledger import Ledger
        group = Ledger(api)
    else:
        group = None
    if group is not None:
        return getattr(group, "cmd_" + cmd.replace("-", "_"))(args)
    return _core(cmd, args)


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd in ("--help", "-h", "help"):
        print(__doc__)
        return 0
    if cmd == "--version":
        print(current_versions(Path(__file__).resolve().parent.parent)[1])
        return 0
    try:
        return dispatch(cmd, args)
    except (OSError, ValueError, RuntimeError, ImportError) as exc:
        print(f"{cmd} failed: {exc}", file=sys.stderr)
        return 1


def _core(cmd: str, args: list) -> int:
    table = {
        "init": cmd_init,
        "bootstrap": cmd_bootstrap,
        "recall": cmd_recall,
        "finish": cmd_finish,
        "task": cmd_task,
        "history": cmd_history,
        "inbox": cmd_inbox,
        "migrate": cmd_migrate,
        "upgrade": cmd_upgrade,
        "status": cmd_status,
        "register": cmd_register,
        "last-seen": cmd_last_seen,
        "send": cmd_send,
        "log": cmd_log,
        "focus": cmd_focus,
        "audit": cmd_audit,
        "prune": cmd_prune,
    }
    fn = table.get(cmd)
    if fn is None:
        print(f"unknown command: {cmd}\n\n{__doc__}", file=sys.stderr)
        return 2
    return fn(args)


if __name__ == "__main__":
    sys.exit(main())
