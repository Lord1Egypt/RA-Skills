"""Runtime health, device portability and executable resolution."""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from contextlib import nullcontext
from pathlib import Path

# ------------------------------------------------------- portability audit ---

_SKIP_WALK = {".git", ".trash", "__pycache__", "node_modules", ".venv"}

# Paths that only exist on one machine: a home dir with a specific user name,
# or a Windows drive-rooted user profile.
_MACHINE_PATH_RE = re.compile(
    r"(?:/Users/|/home/|/root/)[A-Za-z0-9._-]+/"
    r"|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+"
)

# Shared, user-owned text: statements here are supposed to hold on every
# device, so a machine path in them is a portability bug.
SHARED_LINT_DIRS = ("identity", "rules", "toolchain", "projects", "memory/shared")
SHARED_LINT_FILES = ("handoff/shared-state/current-focus.md",)

_WIN_EXT = {".ps1", ".bat", ".cmd"}
_POSIX_EXT = {".sh", ".command", ".zsh", ".bash"}


class Devices:
    def __init__(self, api):
        self.api = api

    # ----------------------------------------------------------------- doctor ---

    def cmd_doctor(self, args: list) -> int:
        """Health check: broken links, missing files, registry / version drift."""
        if not self.api.CENTRAL.exists():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1

        problems = 0
        print("== broken links in the guild ==")
        dangling = []
        for root, dirs, files in os.walk(self.api.CENTRAL, followlinks=False):
            for name in list(dirs) + files:
                p = Path(root) / name
                if self.api.is_link(p) and not p.exists():
                    dangling.append(p)
        if dangling:
            for p in dangling:
                print(f"  ✗ {p} -> {self.api.link_target(p)}")
            problems += len(dangling)
        else:
            print("  ok — none")

        print("\n== broken links in registered agent homes ==")
        reg = self.api.load_registry()
        local_agents = {n: e for n, e in reg.get("agents", {}).items()
                        if self.api.registered_here(e)}
        remote_agents = {n: e for n, e in reg.get("agents", {}).items()
                         if not self.api.registered_here(e)}
        agent_dangling = []
        for name, entry in local_agents.items():
            sr = self.api.entry_view(entry).get("skills_root")
            if not sr or sr == "platform-managed":
                continue
            d = Path(sr).expanduser()
            if not d.is_dir():
                continue
            try:
                children = list(d.iterdir())
            except OSError:
                continue
            for child in children:
                if self.api.is_link(child) and not child.exists():
                    agent_dangling.append((name, child))
        if agent_dangling:
            for name, p in agent_dangling:
                print(f"  ✗ [{name}] {p} -> {self.api.link_target(p)}")
            problems += len(agent_dangling)
        else:
            print("  ok — none")

        print("\n== link direction (the guild owns its payloads) ==")
        outbound = self._outbound_links()
        if outbound:
            for p, t in outbound:
                print(f"  ✗ {p.relative_to(self.api.CENTRAL)} -> {t}")
            print("  the guild must not link OUT: every other device sees a dead "
                  "link. Fix: `ag port --apply` (moves the payload in, links the "
                  "old path back into the guild).")
            problems += len(outbound)
        else:
            print("  ok — no links pointing outside the guild")

        print("\n== skills dir consolidation (advisory, not an error) ==")
        guild_resolved = (self.api.CENTRAL / "skills").resolve()
        consolidated = per_skill = 0
        for name, entry in local_agents.items():
            sr = self.api.entry_view(entry).get("skills_root")
            if not sr or sr == "platform-managed":
                continue
            d = Path(sr).expanduser()
            if self.api.is_link(d):
                try:
                    if d.resolve() == guild_resolved:
                        consolidated += 1
                        continue
                except OSError:
                    pass
            n = 0
            if d.is_dir():
                try:
                    for child in d.iterdir():
                        if self.api.is_link(child):
                            try:
                                if child.resolve().parent == guild_resolved:
                                    n += 1
                            except OSError:
                                pass
                except OSError:
                    pass
            if n:
                per_skill += 1
                print(f"  ℹ [{name}] {n} per-skill link(s) into the guild — "
                      f"consolidate: `ag link-root {name} --apply`")
        if not per_skill:
            print("  ok — no per-skill link sprawl detected")
        print(f"  (dir-linked agents: {consolidated}, per-skill agents: {per_skill})")

        print("\n== core protocol files ==")
        required = [
            "registry.json", "ONBOARDING.md",
            "skills/agent-guild/SKILL.md", "skills/agent-guild/manifest.json",
            "identity/profile.md", "rules/universal.md",
        ]
        missing = [r for r in required if not (self.api.CENTRAL / r).is_file()]
        if missing:
            for r in missing:
                print(f"  ✗ missing: {r}")
            problems += len(missing)
        else:
            print("  ok — all present")

        bad_json = []
        for rel in ("registry.json", "skills/agent-guild/manifest.json"):
            p = self.api.CENTRAL / rel
            if p.is_file():
                try:
                    json.loads(p.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError) as e:
                    bad_json.append((rel, str(e)))
        if bad_json:
            for rel, e in bad_json:
                print(f"  ✗ unparseable JSON: {rel} ({e})")
            problems += len(bad_json)

        print(f"\n== registry drift (this device: {self.api.host_id()}) ==")
        drift = 0
        for name, entry in local_agents.items():
            v = self.api.entry_view(entry)
            home = v.get("home", "")
            # "platform-managed" is a sentinel (no real home dir), not a path
            if home and home != "platform-managed" and not Path(home).expanduser().exists():
                print(f"  ✗ [{name}] home does not exist: {home}")
                drift += 1
            sr = v.get("skills_root")
            if sr and sr != "platform-managed" and not Path(sr).expanduser().exists():
                print(f"  ✗ [{name}] skills_root does not exist: {sr}")
                drift += 1
        if not drift:
            print("  ok — none")
        problems += drift
        if remote_agents:
            print("  other devices (not checked here): " + ", ".join(
                f"{n} @ {', '.join(self.api.other_hosts(e))}" for n, e in remote_agents.items()))
        legacy_flat = [n for n, e in reg.get("agents", {}).items()
                       if not isinstance(e.get("hosts"), dict) or not e["hosts"]]
        if legacy_flat:
            print(f"  ℹ {len(legacy_flat)} entry(ies) still store device paths flat "
                  f"— run `ag port --apply` to scope them per device")

        print(f"\n== protocol version drift (central={self.api.PROTOCOL_VERSION}) ==")
        stale_proto = []
        central_major = self.api.PROTOCOL_VERSION.split(".")[0]
        for name, entry in reg.get("agents", {}).items():
            pv = str(entry.get("protocol_version", "0"))
            if pv.split(".")[0] != central_major:
                stale_proto.append((name, pv))
        if stale_proto:
            for name, pv in stale_proto:
                print(f"  ✗ [{name}] joined under {pv} — MAJOR bump, must re-run ONBOARDING.md")
            problems += len(stale_proto)
        else:
            print("  ok — all agents on the current major version")

        print("\n== portability (multi-device readiness) ==")
        port_findings = self._portability_findings()
        if port_findings:
            for f in port_findings:
                print(f"  ! {f}")
            print("  detail + mechanical fixes: `ag port` / `ag port --apply`")
        else:
            print("  ok — nothing device-specific leaking into shared files")

        print(f"\n{'=' * 60}")
        if problems:
            print(f"{problems} problem(s) found. Suggested fixes:")
            print("  broken links      → delete the link (never the target)")
            print("  outbound links    → `ag port --apply` (payload moves into the guild)")
            print("  missing files     → `ag init` refills gaps without touching data")
            print("  registry drift    → `ag register <agent> <home> <tier> <skills_root>`")
            print("  version drift     → re-run ONBOARDING.md, then re-register")
            return 1
        print("All checks passed.")
        return 0


    def _resolve_link(self, p: Path, raw: str) -> Path:
        try:
            base = Path(raw) if os.path.isabs(raw) else (p.parent / raw)
            return base.resolve()
        except OSError:
            return Path(raw)


    def _inside_guild(self, path: Path) -> bool:
        try:
            central = self.api.CENTRAL.resolve()
        except OSError:
            return False
        return path == central or central in path.parents


    def _walk_links(self):
        """Every link inside the guild, without descending through links."""
        for root, dirs, files in os.walk(self.api.CENTRAL, followlinks=False):
            rootp = Path(root)
            for name in list(dirs) + list(files):
                p = rootp / name
                if self.api.is_link(p):
                    yield p, self.api.link_target(p)
            dirs[:] = [d for d in dirs
                       if d not in _SKIP_WALK and not self.api.is_link(rootp / d)]


    def _outbound_links(self) -> list:
        """Links from the guild to an external path — the payload then exists on
        exactly one device and every other device sees a dead link."""
        return [(p, raw) for p, raw in self._walk_links()
                if not self._inside_guild(self._resolve_link(p, raw))]


    def _absolute_internal_links(self) -> list:
        """Links that stay inside the guild but store an absolute path: they break
        as soon as the user name, home dir, or drive letter differs."""
        return [(p, raw) for p, raw in self._walk_links()
                if os.path.isabs(raw) and self._inside_guild(self._resolve_link(p, raw))]


    def _machine_paths_in_shared(self, limit: int = 40) -> list:
        """(relpath, lineno, snippet) for machine paths written into shared text."""
        hits = []
        targets = []
        for rel in SHARED_LINT_DIRS:
            d = self.api.CENTRAL / rel
            if d.is_dir():
                targets += [p for p in sorted(d.rglob("*.md")) if p.is_file()]
        for rel in SHARED_LINT_FILES:
            p = self.api.CENTRAL / rel
            if p.is_file():
                targets.append(p)
        for p in targets:
            if "archive" in p.parts:
                continue
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                m = _MACHINE_PATH_RE.search(line)
                if m:
                    hits.append((str(p.relative_to(self.api.CENTRAL)), i, m.group(0)))
                    if len(hits) >= limit:
                        return hits
        return hits


    def _declared_platforms(self, skill_dir: Path) -> list:
        """`platforms` as declared by a skill (manifest.json or SKILL.md
        frontmatter). Empty list means "undeclared" = portable by default."""
        mf = skill_dir / "manifest.json"
        if mf.is_file():
            try:
                d = json.loads(mf.read_text(encoding="utf-8"))
                p = d.get("platforms")
                if isinstance(p, list) and p:
                    return [str(x) for x in p]
            except (OSError, ValueError):
                pass
        sk = skill_dir / "SKILL.md"
        if sk.is_file():
            try:
                head = sk.read_text(encoding="utf-8", errors="ignore")[:2000]
            except OSError:
                return []
            m = re.search(r"^platforms:\s*\[?([^\]\n]+)\]?\s*$", head, re.M)
            if m:
                return [x.strip().strip("\"'") for x in m.group(1).split(",") if x.strip()]
        return []


    def _skill_platform_hints(self) -> list:
        """Skills whose payload is clearly single-platform yet declare nothing."""
        out = []
        root = self.api.CENTRAL / "skills"
        if not root.is_dir():
            return out
        for d in sorted(root.iterdir()):
            if not d.is_dir() or d.name.startswith("."):
                continue
            if self._declared_platforms(d):
                continue
            exts = set()
            for p in d.rglob("*"):
                if p.is_file() and not set(p.parts) & _SKIP_WALK:
                    exts.add(p.suffix.lower())
            win, posix = exts & _WIN_EXT, exts & _POSIX_EXT
            if win and not posix:
                out.append((d.name, "windows"))
            elif posix and not win and (exts & {".command"}):
                out.append((d.name, "macos"))
        return out


    def _legacy_host_state(self) -> list:
        """Pre-3.3 host state still sitting at the guild root."""
        out = []
        for new_name, legacy_name in self.api._LEGACY_STATE.items():
            legacy = self.api.CENTRAL / legacy_name
            if legacy.exists() and not (self.api.host_dir() / new_name).exists():
                out.append((legacy, new_name))
        return out


    def _portability_findings(self) -> list:
        """Short one-line findings, used by `ag doctor`."""
        out = []
        n = len(self._outbound_links())
        if n:
            out.append(f"{n} link(s) point outside the guild (dead on other devices)")
        n = len(self._absolute_internal_links())
        if n:
            out.append(f"{n} internal link(s) store an absolute path (not portable)")
        n = len(self._legacy_host_state())
        if n:
            out.append(f"{n} host-scoped state file(s) still at the guild root")
        hits = self._machine_paths_in_shared(limit=6)
        if hits:
            out.append("machine paths inside shared text: " + ", ".join(
                f"{f}:{i}" for f, i, _ in hits[:3])
                + (" ..." if len(hits) > 3 else ""))
        undeclared = [d for d in (self.api.CENTRAL / "tools").iterdir()
                      if d.is_dir() and not (d / self.api.TOOL_MANIFEST).is_file()
                      and not d.name.startswith(".")] if self.api.TOOLS.is_dir() else []
        if undeclared:
            out.append(f"{len(undeclared)} tool(s) without {self.api.TOOL_MANIFEST} "
                       f"(other devices cannot tell 'not for me' from 'missing')")
        return out


    # ----------------------------------------------------------- platform tools ---

    def _tool_index(self) -> dict:
        """slug -> {dir, manifest, declared} for everything under tools/."""
        idx = {}
        if not self.api.TOOLS.is_dir():
            return idx
        try:
            entries = sorted(self.api.TOOLS.iterdir())
        except OSError:
            return idx
        for d in entries:
            if not d.is_dir() or d.name.startswith("."):
                continue
            mf = d / self.api.TOOL_MANIFEST
            man = {}
            if mf.is_file():
                try:
                    man = json.loads(mf.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    man = {}
            keys = {self.api._slug(d.name)}
            if man.get("name"):
                keys.add(self.api._slug(str(man["name"])))
            # `doxygen-1.18.0-official` should also answer to `doxygen`
            keys.add(self.api._slug(d.name).split("-")[0])
            for k in keys:
                if k:
                    idx.setdefault(k, {"dir": d, "manifest": man,
                                       "declared": mf.is_file()})
        return idx


    def _discover_exec(self, d: Path) -> Path | None:
        """Best-guess executable inside a tool dir (used to seed a manifest)."""
        want = self.api._slug(d.name).split("-")[0]
        cands = []
        for root, dirs, files in os.walk(d):
            dirs[:] = [x for x in dirs if x not in _SKIP_WALK and not x.startswith(".")]
            for f in files:
                p = Path(root) / f
                if p.suffix.lower() in (".json", ".md", ".txt", ".cfg", ".yml",
                                        ".yaml", ".plist", ".dylib", ".so"):
                    continue
                if p.is_symlink():
                    continue
                if os.name == "nt":
                    ok = p.suffix.lower() in (".exe", ".bat", ".cmd", ".ps1")
                else:
                    ok = os.access(p, os.X_OK)
                if ok:
                    cands.append(p)
        if not cands:
            return None
        cands.sort(key=lambda p: (0 if self.api._slug(p.stem) == want else 1,
                                  len(p.parts), len(p.name)))
        return cands[0]


    def resolve_tool(self, name: str) -> dict:
        """Where is `name` runnable on THIS device?

        Order: manifest entry for <os>-<arch> -> manifest entry for <os> ->
        manifest `any` -> PATH. An honest "unavailable + how to install here" beats
        a path that only exists on one machine.
        """
        tag, osx = self.api.platform_tag(), self.api.detect_os()
        out = {"name": name, "status": "unavailable", "path": "", "how": "",
               "hint": "", "install": "", "declared": []}
        entry = self._tool_index().get(self.api._slug(name))
        if entry is None:
            w = shutil.which(name)
            if w:
                out.update(status="ok", path=w, how="PATH (undeclared tool)")
            else:
                out["hint"] = (f"no tools/*/{self.api.TOOL_MANIFEST} declares '{name}' and it "
                               f"is not on PATH")
            return out

        d, man = entry["dir"], entry["manifest"]
        plats = man.get("platforms") or {}
        out["declared"] = sorted(plats)
        for key in (tag, osx):
            spec = plats.get(key)
            if not isinstance(spec, dict):
                continue
            rel = spec.get("exec")
            if rel:
                p = d / rel
                if p.exists():
                    out.update(status="ok", path=str(p), how=f"declared:{key}")
                    return out
                out["hint"] = f"declared for {key} but the file is missing: {p}"
            on_path = spec.get("exec_on_path")
            if on_path:
                w = shutil.which(on_path)
                if w:
                    out.update(status="ok", path=w, how=f"PATH:{key}")
                    return out
        anyspec = man.get("any") if isinstance(man.get("any"), dict) else {}
        on_path = anyspec.get("exec_on_path") or man.get("exec_on_path")
        if on_path:
            w = shutil.which(on_path)
            if w:
                out.update(status="ok", path=w, how="PATH:any")
                return out
        w = shutil.which(str(man.get("name") or name))
        if w:
            out.update(status="ok", path=w, how="PATH")
            return out

        for key in (tag, osx):
            spec = plats.get(key)
            if isinstance(spec, dict) and spec.get("install"):
                out["install"] = str(spec["install"])
                break
        out["install"] = out["install"] or str(anyspec.get("install") or man.get("install") or "")
        if not out["hint"]:
            declared = ", ".join(out["declared"]) or "none"
            out["hint"] = (f"not available on {tag} (declared platforms: {declared})")
        return out


    def cmd_tool(self, args: list) -> int:
        """Print the executable path for this device. Exit 3 when unavailable, so
        a caller can branch instead of running a path that does not exist."""
        rest = [a for a in args if not a.startswith("-")]
        if not rest:
            print("usage: ag tool <name> [--json]", file=sys.stderr)
            return 2
        info = self.resolve_tool(rest[0])
        if "--json" in args:
            print(json.dumps(info, ensure_ascii=False, indent=2))
            return 0 if info["status"] == "ok" else 3
        if info["status"] == "ok":
            print(info["path"])
            return 0
        print(f"{info['name']}: {info['hint']}", file=sys.stderr)
        if info["install"]:
            print(f"install on {self.api.platform_tag()}: {info['install']}", file=sys.stderr)
        return 3


    def cmd_tools(self, args: list) -> int:
        idx = self._tool_index()
        if not idx:
            print(f"no tools under {self.api.TOOLS}")
            return 0
        seen, rows = set(), []
        for key, e in sorted(idx.items()):
            d = e["dir"]
            if d in seen:
                continue
            seen.add(d)
            info = self.resolve_tool(key)
            rows.append((d.name, info, e["declared"]))
        print(f"platform: {self.api.platform_tag()}   (tools/ declared for this device)")
        print(f"{'tool':<32} {'status':<12} resolved / hint")
        print("-" * 78)
        for name, info, declared in rows:
            status = "ok" if info["status"] == "ok" else "unavailable"
            detail = info["path"] if info["status"] == "ok" else info["hint"]
            if not declared:
                status = status + "*"
            print(f"{name:<32} {status:<12} {detail}")
        if any(not d for _, _, d in rows):
            print(f"\n* no {self.api.TOOL_MANIFEST} — run `ag port --apply` to declare this "
                  f"device's platform for it")
        print("\nusage in scripts:  BIN=$(ag tool <name>) || handle-unavailable")
        return 0


    # ------------------------------------------------------------ ag platform ---

    def cmd_platform(self, args: list) -> int:
        facts = self.api.platform_facts()
        if "--json" in args:
            print(json.dumps(facts, ensure_ascii=False, indent=2))
            return 0
        print(f"host-id   : {facts['host_id']}")
        print(f"platform  : {facts['platform']}  (os={facts['os']}, arch={facts['arch']})")
        print(f"links     : {facts['links']}")
        print(f"python    : {facts['python']} ({facts['python_version']})")
        print(f"guild     : {facts['central']}")
        print(f"host state: hosts/{facts['host_id']}/")
        others = [h for h in facts["known_hosts"] if h != facts["host_id"]]
        print(f"other devices: {', '.join(others) if others else '(none seen yet)'}")
        print("\nscope rules:")
        print("  shared   — true everywhere            -> normal guild paths")
        print("  platform — one os+arch                -> tools/<t>/tool.json, ag tool <t>")
        print(f"  host     — this device only           -> hosts/{facts['host_id']}/")
        return 0


    # ---------------------------------------------------------------- ag port ---

    def _internalize(self, link: Path, raw: str) -> str:
        """Turn an outbound link into guild-owned payload.

        The guild owns its payloads; other devices must find the real files here.
        So: drop the link, move the external target in, then link the old external
        path back INTO the guild (inbound links are the portable direction).
        """
        target = self._resolve_link(link, raw)
        if not target.exists():
            return (f"dangling outbound link left untouched: "
                    f"{link.relative_to(self.api.CENTRAL)} -> {raw} (target missing)")
        if not self.api.drop_link(link):
            return f"could not drop link {link} — skipped"
        try:
            shutil.move(str(target), str(link))
        except OSError as e:
            self.api.make_link(link, target)  # restore, never leave the guild worse off
            return f"move failed for {link.name}: {e}"
        ok, how = self.api.make_link(target, link)
        back = f", old path linked back ({how})" if ok else \
               f", old path NOT recreated ({how}) — payload now lives only in the guild"
        self.api.audit("port_internalize", {"path": str(link), "from": str(target)})
        return f"internalized {link.relative_to(self.api.CENTRAL)} <- {target}{back}"


    def _relativize(self, link: Path, raw: str) -> str:
        """Rewrite an absolute intra-guild link as a relative one.

        The relative path is computed against the guild's own (unresolved) layout,
        so it stays short and inside the guild even when the guild itself sits
        behind a symlinked mount point.
        """
        target = self._resolve_link(link, raw)
        try:
            inside = self.api.CENTRAL / target.relative_to(self.api.CENTRAL.resolve())
        except ValueError:
            inside = target
        try:
            rel = os.path.relpath(str(inside), str(link.parent))
        except ValueError as e:
            return f"cannot relativize {link.name}: {e}"
        if not self.api.drop_link(link):
            return f"could not drop link {link} — skipped"
        ok, how = self.api.make_link(link, Path(rel))
        if not ok:
            self.api.make_link(link, target)
            return f"relativize failed for {link.name} ({how}) — absolute link restored"
        self.api.audit("port_relativize", {"path": str(link), "target": rel})
        return f"{link.relative_to(self.api.CENTRAL)} -> {rel} (relative, portable)"


    def _seed_tool_manifest(self, d: Path) -> str:
        """Declare the CURRENT device's platform for an undeclared tool.

        Nothing is moved: a tool's internals often depend on their own layout.
        Declaring is enough — another device then gets an honest "not available
        here" plus an install hint instead of a broken path.
        """
        exe = self._discover_exec(d)
        tag = self.api.platform_tag()
        name = self.api._slug(d.name).split("-")[0] or self.api._slug(d.name)
        man = {
            "name": name,
            "description": f"{name} — declared per platform; resolve with `ag tool {name}`",
            "platforms": {},
            "any": {"exec_on_path": name},
        }
        if exe:
            man["platforms"][tag] = {"exec": str(exe.relative_to(d))}
        (d / self.api.TOOL_MANIFEST).write_text(
            json.dumps(man, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.api.audit("port_declare_tool", {"tool": d.name, "platform": tag})
        return (f"{d.name}/{self.api.TOOL_MANIFEST} created "
                + (f"({tag} -> {exe.relative_to(d)})" if exe
                   else "(no executable found; only PATH fallback declared)"))


    def cmd_port(self, args: list) -> int:
        """Portability audit for a guild shared by several devices.

        Default is a DRY-RUN report. `--apply` performs only the mechanical,
        reversible fixes; user-written text is never rewritten automatically.
        """
        if not self.api.CENTRAL.exists():
            print(f"{self.api.CENTRAL} missing — run `ag init` first", file=sys.stderr)
            return 1
        apply_ = "--apply" in args
        hid = self.api.host_id()
        did, todo = [], []

        print("== this device ==")
        print(f"  host-id  : {hid}")
        print(f"  platform : {self.api.platform_tag()}   links: {self.api.link_capability()}")
        others = [h for h in self.api.known_hosts() if h != hid]
        print(f"  others   : {', '.join(others) if others else '(none seen yet)'}")

        print("\n== host-scoped state ==")
        legacy = self._legacy_host_state()
        if not legacy:
            print(f"  ok — already under hosts/{hid}/")
        for src, new_name in legacy:
            if apply_:
                dest = self.api.host_dir(create=True) / new_name
                try:
                    shutil.move(str(src), str(dest))
                    did.append(f"moved {src.name} -> hosts/{hid}/{new_name}")
                except OSError as e:
                    todo.append(f"could not move {src.name}: {e}")
            else:
                todo.append(f"move {src.name} -> hosts/{hid}/{new_name}")

        print("\n== registry scoping ==")
        changed = []
        with self.api._append_lock(self.api.REGISTRY) if apply_ else nullcontext():
            reg = self.api.load_registry()
            for name, entry in reg.get("agents", {}).items():
                hosts = entry.get("hosts")
                if isinstance(hosts, dict) and hosts:
                    continue
                if apply_:
                    if self.api.fold_entry_to_host(entry, hid):
                        changed.append(name)
                else:
                    todo.append(f"fold device paths of '{name}' into hosts.{hid}")
            if apply_ and changed:
                reg["protocol_version"] = self.api.PROTOCOL_VERSION
                self.api.save_registry(reg, "port", "port_registry")
                did.append(f"scoped {len(changed)} registry entry(ies) to {hid}: "
                           + ", ".join(changed))
        if not changed and not any(t.startswith("fold ") for t in todo):
            print("  ok — every entry is already device-scoped")

        print("\n== link direction (guild owns payloads, links point inward) ==")
        outbound = self._outbound_links()
        if not outbound:
            print("  ok — no outbound links")
        for p, raw in outbound:
            if apply_:
                did.append(self._internalize(p, raw))
            else:
                todo.append(f"internalize {p.relative_to(self.api.CENTRAL)} -> {raw} "
                            f"(move payload in, link the old path back)")
        absolute = self._absolute_internal_links()
        if not absolute:
            print("  ok — no absolute intra-guild links")
        for p, raw in absolute:
            if apply_:
                did.append(self._relativize(p, raw))
            else:
                todo.append(f"relativize {p.relative_to(self.api.CENTRAL)} -> {raw}")

        print("\n== platform tools ==")
        undeclared = []
        if self.api.TOOLS.is_dir():
            for d in sorted(self.api.TOOLS.iterdir()):
                if d.is_dir() and not d.name.startswith(".") \
                        and not (d / self.api.TOOL_MANIFEST).is_file():
                    undeclared.append(d)
        if not undeclared:
            print(f"  ok — every tool declares its platforms ({self.api.TOOL_MANIFEST})")
        for d in undeclared:
            if apply_:
                did.append(self._seed_tool_manifest(d))
            else:
                todo.append(f"declare platforms for tools/{d.name} "
                            f"({self.api.TOOL_MANIFEST})")
        print("  recommended layout for multi-platform payloads: "
              "tools/<name>/bin/<os>-<arch>/…")

        print("\n== shared text vs machine paths (report only) ==")
        hits = self._machine_paths_in_shared()
        if not hits:
            print("  ok — no machine paths in shared files")
        for f, i, snippet in hits:
            print(f"  ! {f}:{i}  {snippet}")
        if hits:
            print(f"  fix by hand: use ~ / a placeholder, or move the fact to "
                  f"hosts/{hid}/{self.api.HOST_NOTES}")

        print("\n== single-platform skills without a declaration (report only) ==")
        hints = self._skill_platform_hints()
        if not hints:
            print("  ok — nothing obviously platform-locked is undeclared")
        for name, guess in hints:
            print(f"  ! skills/{name}: payload looks {guess}-only — add "
                  f"\"platforms\": [\"{guess}\"] to its manifest")

        print(f"\n{'=' * 60}")
        if apply_:
            for d in did:
                print(f"  ✓ {d}")
            for t in todo:
                print(f"  ! {t}")
            print(f"\napplied {len(did)} fix(es)."
                  + (f" {len(todo)} need a human." if todo else ""))
        else:
            for t in todo:
                print(f"  → {t}")
            print(f"\n{len(todo)} mechanical fix(es) available — run "
                  f"`ag port --apply`." if todo else
                  "\nnothing mechanical to fix.")
        return 0
