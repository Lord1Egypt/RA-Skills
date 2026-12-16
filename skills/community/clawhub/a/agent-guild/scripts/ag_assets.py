"""Optional asset discovery and user-selected linking. No scans during startup."""
from __future__ import annotations

import os
import shutil
import sys
from typing import Tuple
from fnmatch import fnmatch
from pathlib import Path

# --------------------------------------------------------------- adoption ---

# Where each asset class lands inside the guild.
# Note: `connectors` (credential store) is deliberately NOT adoptable — it is a
# manually-placed directory. Adopt must never auto-move credentials into a
# directory the user backs up.
ADOPT_DESTS = {
    "skills": "skills",
    "skills_data": "skills_data",
    "mcp": "mcp",
    "tools": "tools",
    "memory": "memory",
}

# Never adopt: rebuildable caches, credential stores, VCS/OS noise,
# runtime-internal bookkeeping, and the protocol's own skill.
EXCLUDE_NAMES = {
    ".venv", "venv", "node_modules", "__pycache__", ".git", ".DS_Store",
    ".env", "secrets", "cache", ".cache", "tmp", ".tmp", "dist", "build",
    "browsers",  # Playwright / Puppeteer browser binaries — rebuildable
    "agent-guild", "agent-commons",
    # runtime-internal metadata: owned by the host, not portable skills
    "agent-created-skills.json", "_bm_skillid_migration.json",
    "settings.json", "config.json", "mcp.json", ".skill-lock.json",
}

# Rebuildable binaries and runtime artifacts: adopt nothing with these suffixes.
EXCLUDE_SUFFIXES = (".app", ".pid", ".log", ".pyc", ".tmp")

# Platform-managed / vendor-wired packages: moving them breaks the host.
EXCLUDE_SUBSTRINGS = ("__skillhub", "connector-", "-connector", "marketplace",
                      "_migration", "-lock")

# Markers that identify a skill as host-wired rather than portable: its
# capability comes from a connector / MCP server the runtime manages, so moving
# the files detaches it from that wiring. Detected by content, not by a
# hardcoded vendor list — that keeps this portable across ecosystems.
HOST_WIRED_MARKERS = (
    "connector to access",
    "via connector",
    "connector config",
    "mcp connector",
    "official mcp",
    "(connector)",
)

# Users can add their own glob-ish patterns, one per line, in
# ~/.agent-guild/.adoptignore (blank lines and #comments ignored).
ADOPTIGNORE = ".adoptignore"

# Candidate locations per agent home, by asset class.
# `connectors` is intentionally absent: credentials are manually placed, never
# auto-adopted (see ADOPT_DESTS note above).
CANDIDATE_LAYOUT = {
    "skills": ["skills"],
    "skills_data": ["skills_data", "skill_data"],
    "mcp": ["mcp", "mcp_servers"],
    "tools": ["tools", "bin"],
    "memory": ["memory", "memories"],
}

# Agent-private memory files worth adopting (relative to agent home).
MEMORY_FILES = ["MEMORY.md", "SOUL.md", "USER.md", "IDENTITY.md"]


class Assets:
    def __init__(self, api):
        self.api = api

    # Candidate user-extensible skills roots, checked in order. Full-disk probing
    # is deliberately avoided — it is slow (30s+) and rarely needed.
    def _candidate_roots(self, name: str) -> list:
        home = Path.home()
        roots = [
            home / f".{name}" / "skills",
            home / f".{name}",
            home / ".config" / name / "skills",
            home / ".config" / name,
        ]
        if sys.platform == "darwin":
            roots += [
                home / "Library" / "Application Support" / name / "skills",
                home / "Library" / "Application Support" / name,
            ]
        elif os.name == "nt":
            appdata = os.environ.get("APPDATA")
            if appdata:
                roots += [Path(appdata) / name / "skills", Path(appdata) / name]
        return roots


    def cmd_find_root(self, args: list) -> int:
        """Locate a user-extensible skills dir by checking well-known paths.

        Order: registry entry → common paths. Never full-disk probes. If nothing
        is found, print a READONLY verdict and exit 0 — joining read-only is the
        correct fallback, not a failure. An agent's own install path is something
        it can look up; the user usually cannot.
        """
        agent = self.api.default_agent(args)
        entry = self.api.load_registry().get("agents", {}).get(agent, {})

        sr = entry.get("skills_root")
        if sr and sr != "platform-managed":
            p = Path(sr).expanduser()
            if p.is_dir():
                print(f"SKILLS_ROOT={p}\nTIER=dir-symlink-if-supported  (from registry)")
                print(f"NEXT=ag link-root {agent} --apply  (one link for ALL guild skills)")
                return 0

        for p in self._candidate_roots(agent):
            if p.is_dir():
                print(f"SKILLS_ROOT={p}\nTIER=dir-symlink-if-supported")
                print(f"NEXT=ag link-root {agent} --apply  (one link for ALL guild skills)")
                return 0

        print("SKILLS_ROOT=not-found")
        print("TIER=readonly")
        print("VERDICT=no user-extensible skills dir found — skip installation and "
              "join read-only (read central files each session).")
        return 0


    # ------------------------------------------------------------- link-root ---

    def _locate_linkable_root(self, agent: str) -> Path | None:
        """The agent's skills dir to consolidate: registry skills_root first,
        then candidate roots. Only ever targets a DEDICATED skills directory —
        an agent home itself (~/.<me>, ~/.config/<me>, ...) holds more than
        skills and must never be replaced by a link."""
        entry = self.api.load_registry().get("agents", {}).get(agent, {})
        sr = entry.get("skills_root")
        if sr and sr != "platform-managed":
            return Path(sr).expanduser()
        roots = self._candidate_roots(agent)
        agent_dirs = [p for p in roots if p.name != "skills" and p.is_dir()]
        if not agent_dirs:
            return None
        # existing dedicated skills dir wins; else a creatable <agent-dir>/skills
        for p in roots:
            if p.name == "skills" and p.is_dir():
                return p
        for p in roots:
            if p.name == "skills" and p.parent in agent_dirs:
                return p
        return None


    def cmd_link_root(self, args: list) -> int:
        """Point the agent's whole skills dir at the guild with ONE directory link.

        Replaces the per-skill link pattern (one symlink per guild skill) with a
        single link <skills_root> -> ~/.agent-guild/skills, so every new guild
        skill is instantly visible to the runtime — zero per-skill maintenance.

        Safety model (never loses data):
          - links matching guild names/targets -> removed (dir link replaces them)
          - links without a guild counterpart  -> recreated with the same target
          - links conflicting with guild names -> abort: resolve the conflict first
          - real adoptable skills         -> abort: run `ag adopt --apply` first
          - host-wired / platform items   -> abort: keep the per-skill tier
        """
        apply_ = "--apply" in args
        rest = [a for a in args if not a.startswith("-")]
        agent = self.api.default_agent(rest)
        if not self.api.CENTRAL.is_dir():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1
        guild = self.api.CENTRAL / "skills"
        if not guild.is_dir():
            print(f"{guild} missing — run `ag init` first", file=sys.stderr)
            return 1

        root = self._locate_linkable_root(agent)
        if root is None:
            print("SKILLS_ROOT=not-found — nothing to link; join read-only instead")
            return 1

        # Case 0: already a link to the guild (symlink OR Windows junction)
        if self.api.is_link(root):
            try:
                consolidated = root.resolve() == guild.resolve()
            except OSError:
                consolidated = False
            if consolidated:
                print(f"already consolidated: {root} -> {guild}")
                print(f"register (if not yet): ag register {agent} <home> dir-symlink {root}")
                return 0
            print(f"{root} is already a link elsewhere ({self.api.link_target(root)}) — "
                  "refusing to hijack it")
            return 1

        # Case 1: no skills dir yet — just create the directory link
        if not root.exists():
            if not root.parent.is_dir():
                print(f"cannot create {root}: parent {root.parent} does not exist "
                      "(never fabricate an agent home)")
                return 1
            if not apply_:
                print(f"DRY-RUN — would link {root} -> {guild}")
                print("re-run with --apply to execute")
                return 0
            ok, how = self.api.make_link(root, guild)
            if not ok or not (root / "agent-guild" / "SKILL.md").is_file():
                print(f"FAILED: {how}")
                return 1
            self.api.audit("link-root", {"agent": agent, "root": str(root), "mode": how})
            print(f"linked {root} -> {guild} ({how})")
            print("next: trigger-test the skill in your runtime, then "
                  f"`ag register {agent} <home> dir-symlink {root}`")
            return 0

        # Case 2: existing real directory — classify every child
        trash_items, move_items, adopt_items, block_items = [], [], [], []
        link_conflicts, link_targets = [], {}
        try:
            children = sorted(root.iterdir())
        except OSError as e:
            print(f"cannot read {root}: {e}", file=sys.stderr)
            return 1
        for child in children:
            if self.api.is_link(child):
                # The directory link replaces a child only when the SAME name
                # resolves to the SAME target. A differently named guild alias
                # still needs preserving; an unrelated same-name item conflicts.
                dest = guild / child.name
                try:
                    try:
                        target = child.resolve(strict=True)
                    except FileNotFoundError:
                        # Preserve dangling links too, but do not accept loops
                        # (non-strict resolve ignores ELOOP on recent Python).
                        target = child.resolve()
                    if dest.exists() or self.api.is_link(dest):
                        (trash_items if target == dest.resolve()
                         else link_conflicts).append(child)
                    else:
                        move_items.append(child)
                        link_targets[child] = target
                except (OSError, RuntimeError):
                    link_conflicts.append(child)
            elif child.name == ".DS_Store":
                trash_items.append(child)
            elif (child.is_dir() and (child / "SKILL.md").is_file()
                    and not self._is_host_wired_skill(child)
                    and not self._is_excluded(child.name, "skills")):
                adopt_items.append(child)
            else:
                block_items.append(child)

        print(f"{'CONSOLIDATING' if apply_ else 'DRY-RUN'} — "
              f"one directory link {root} -> {guild}")
        print(f"{'kind':<28} item")
        print("-" * 78)
        for c in trash_items:
            print(f"{'trash (guild already has it)':<28} {c.name}")
        for c in move_items:
            print(f"{'move into guild':<28} {c.name} -> {self.api.link_target(c)}")
        for c in adopt_items:
            print(f"{'ADOPT FIRST (blocks)':<28} {c.name}")
        for c in block_items:
            print(f"{'CANNOT MOVE (blocks)':<28} {c.name}")
        for c in link_conflicts:
            print(f"{'LINK CONFLICT (blocks)':<28} {c.name} -> {self.api.link_target(c)}")
        print("-" * 78)

        if link_conflicts:
            print("Resolve conflicting or unresolvable links before consolidating; "
                  "no items were changed.")
            return 1
        if adopt_items:
            print(f"{len(adopt_items)} real skill(s) still live outside the guild.")
            print("Run `ag adopt " + agent + " --apply` first, then retry link-root.")
            return 1
        if block_items:
            print(f"{len(block_items)} host-wired / platform-managed item(s) must stay "
                  "in a real directory — per-skill tier is the correct mode for "
                  "this runtime.")
            return 1
        if not apply_:
            print("re-run with --apply to execute")
            return 0

        # Execute
        for c in trash_items:
            if not self.api.to_trash(c):
                print(f"FAILED to trash {c} — aborted, nothing else touched")
                return 1
        for c in move_items:
            dest = guild / c.name
            if dest.exists() or self.api.is_link(dest):
                print(f"FAILED: {dest} appeared after planning — aborted")
                return 1
            # Moving a relative symlink verbatim changes its meaning. Create a
            # replacement using the target resolved at the original location,
            # then remove only the original link (also safe for junctions).
            ok, how = self.api.make_link(dest, link_targets[c])
            if not ok:
                print(f"FAILED to link {dest}: {how} — original link kept")
                return 1
            if not self.api.drop_link(c):
                self.api.drop_link(dest)
                print(f"FAILED to remove {c} — original link kept")
                return 1
        leftover = list(root.iterdir())
        if leftover:
            print(f"refusing to link: {root} is not empty after planning "
                  f"({', '.join(c.name for c in leftover)})")
            return 1
        try:
            os.rmdir(root)
        except OSError as e:
            print(f"FAILED to remove emptied dir {root}: {e}")
            return 1
        ok, how = self.api.make_link(root, guild)
        if not ok or not (root / "agent-guild" / "SKILL.md").is_file():
            print(f"FAILED: {how} (original dir contents are in trash)")
            return 1
        self.api.audit("link-root", {"agent": agent, "root": str(root), "mode": how,
                            "trashed": len(trash_items), "moved": len(move_items)})
        print(f"linked {root} -> {guild} ({how})")
        print(f"consolidated: trashed={len(trash_items)} moved_into_guild={len(move_items)}")
        print("next: trigger-test the skill in your runtime, then "
              f"`ag register {agent} <home> dir-symlink {root}`")
        return 0


    def agent_home(self, name: str) -> Path | None:
        """Resolve an agent's home dir on THIS device: registry first (host block,
        then the legacy flat field), finally the ~/.<name>/ convention."""
        entry = self.api.load_registry().get("agents", {}).get(name, {})
        home = self.api.entry_view(entry).get("home")
        if home and home != "platform-managed":
            p = Path(home).expanduser()
            if p.is_dir():
                return p
        p = Path(f"~/.{name}").expanduser()
        return p if p.is_dir() else None


    # ------------------------------------------------------------------ adopt ---

    def _user_ignores(self) -> list:
        """User-defined ignore patterns from ~/.agent-guild/.adoptignore."""
        p = self.api.CENTRAL / ADOPTIGNORE
        if not p.is_file():
            return []
        out = []
        for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                out.append(line)
        return out


    def _is_host_wired_skill(self, skill_dir: Path) -> bool:
        """True if this skill's capability comes from host-managed connector/MCP
        wiring, so its files are not portable on their own."""
        md = skill_dir / "SKILL.md"
        if not md.is_file():
            return False
        try:
            head = md.read_text(encoding="utf-8", errors="ignore")[:1500].lower()
        except OSError:
            return False
        return any(m in head for m in HOST_WIRED_MARKERS)


    def _is_excluded(self, name: str, kind: str = "") -> bool:
        if name in EXCLUDE_NAMES:
            return True
        if any(s in name for s in EXCLUDE_SUBSTRINGS):
            return True
        if name.endswith(EXCLUDE_SUFFIXES):
            return True
        for pat in self._user_ignores():
            if fnmatch(name, pat):
                return True
        return False


    def _scan_dir(self, src_dir: Path, dest_root: str) -> list[dict]:
        """Adoptable children of src_dir (real dirs/files, not symlinks)."""
        found = []
        if not src_dir.is_dir():
            return found
        for child in sorted(src_dir.iterdir()):
            if self.api.is_link(child):
                continue  # already linked somewhere — nothing to adopt
            if self._is_excluded(child.name, dest_root):
                continue
            if child.name.startswith("."):
                continue
            # A skill is a directory with a SKILL.md; loose files under skills/ are
            # host bookkeeping, not skills.
            if dest_root == "skills":
                if (child.is_dir() and (child / "SKILL.md").is_file()
                        and not self._is_host_wired_skill(child)):
                    found.append({"src": child, "dest": self.api.CENTRAL / dest_root / child.name, "kind": dest_root})
                continue
            if child.is_dir() or child.suffix in (".md", ".json", ".yaml", ".yml", ".toml"):
                found.append({
                    "src": child,
                    "dest": self.api.CENTRAL / dest_root / child.name,
                    "kind": dest_root,
                })
        return found


    def _scan_agent(self, home: Path, agent: str) -> list[dict]:
        items, seen_src, used_dest = [], set(), set()

        def add(src: Path, dest: Path, kind: str) -> None:
            key = src.resolve() if src.exists() else src
            if key in seen_src:
                return
            seen_src.add(key)
            # Two distinct sources can map to the same name (e.g. ~/.x/MEMORY.md and
            # ~/.x/memory/MEMORY.md). Disambiguate instead of silently overwriting.
            if dest in used_dest:
                try:
                    rel = src.parent.relative_to(home).as_posix()
                except ValueError:
                    rel = src.parent.name
                tag = rel.strip("./").replace("/", "-") or "home"
                dest = dest.with_name(f"{dest.stem}__{tag}{dest.suffix}")
            used_dest.add(dest)
            items.append({"src": src, "dest": dest, "kind": kind})

        for cls, subdirs in CANDIDATE_LAYOUT.items():
            dest_root = ADOPT_DESTS[cls]
            for sub in subdirs:
                src_dir = home / sub
                for it in self._scan_dir(src_dir, dest_root):
                    dest = it["dest"]
                    if cls == "memory":
                        # keep each agent's memory namespaced: memory/<agent>/
                        dest = self.api.CENTRAL / dest_root / agent / it["src"].name
                    add(it["src"], dest, it["kind"])

        # agent-private memory files sitting at the home root
        for fname in MEMORY_FILES:
            f = home / fname
            if f.is_file() and not self.api.is_link(f):
                add(f, self.api.CENTRAL / "memory" / agent / fname, "memory")
        return items


    def _link_back(self, src: Path, dest: Path) -> Tuple[bool, str]:
        """Move src -> dest, then link src -> dest. Verify; roll back on any failure.

        The verification step matters most for memory files: some runtimes recreate
        or refuse to follow links, and a silent failure would lose user data.
        """
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(src), str(dest))
        except OSError as e:
            return False, f"move failed: {e}"

        linked, how = self.api.make_link(src, dest)
        if not linked:
            shutil.move(str(dest), str(src))  # rollback
            return False, f"{how} (rolled back)"

        # Verify the link resolves to the new location and is still readable.
        ok, why = True, ""
        try:
            if not src.exists() or src.resolve() != dest.resolve():
                ok, why = False, "link does not resolve to target"
            elif dest.is_file():
                dest.read_bytes()
        except OSError as e:
            ok, why = False, f"unreadable after link: {e}"

        if not ok:
            try:
                src.unlink()
            except OSError:
                try:
                    shutil.rmtree(src)  # Windows junction
                except OSError:
                    pass
            shutil.move(str(dest), str(src))  # rollback
            return False, f"verification failed: {why} (rolled back)"
        return True, how


    def cmd_adopt(self, args: list) -> int:
        apply = "--apply" in args
        rest = [a for a in args if not a.startswith("-")]
        agent = self.api.default_agent(rest)
        home = self.agent_home(agent)
        if home is None:
            print(f"cannot resolve home for agent '{agent}' — "
                  f"pass a registered name or set AG_AGENT", file=sys.stderr)
            return 1
        if not self.api.CENTRAL.exists():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1

        items = self._scan_agent(home, agent)
        if not items:
            print(f"nothing to adopt from {home}")
            return 0

        print(f"{'ADOPTING' if apply else 'DRY-RUN'} — agent={agent} home={home}")
        print(f"{'kind':<12} {'name':<34} action")
        print("-" * 78)

        moved = skipped = failed = 0
        for it in items:
            src, dest, kind = it["src"], it["dest"], it["kind"]
            if dest.exists() or self.api.is_link(dest):
                print(f"{kind:<12} {src.name:<34} skip (already in guild)")
                skipped += 1
                continue
            if not apply:
                print(f"{kind:<12} {src.name:<34} would move -> {dest.relative_to(self.api.CENTRAL)}")
                continue
            ok, msg = self._link_back(src, dest)
            if ok:
                print(f"{kind:<12} {src.name:<34} moved + symlinked")
                self.api.audit("adopt", {"agent": agent, "kind": kind, "name": src.name})
                moved += 1
            else:
                print(f"{kind:<12} {src.name:<34} FAILED: {msg}")
                failed += 1

        print("-" * 78)
        if apply:
            print(f"moved={moved} skipped={skipped} failed={failed}")
        else:
            print(f"{len(items) - skipped} candidate(s). Re-run with --apply to execute.")
            print("Excluded by policy: caches (.venv/node_modules), credentials, "
                  "platform-managed packages (__skillhub/connector-*).")
        return 0 if failed == 0 else 1
