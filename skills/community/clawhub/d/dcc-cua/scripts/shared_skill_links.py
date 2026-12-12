"""Inspect or link Agent Skills to one user-level installation; never download code."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import uuid

AGENTS = {
    "codex": ".codex",
    "claude-code": ".claude",
    "codebuddy": ".codebuddy",
    "workbuddy": ".workbuddy",
    "gemini-cli": ".gemini",
    "cursor": ".cursor",
    "github-copilot": ".copilot",
    "windsurf": ".codeium/windsurf",
    "opencode": ".config/opencode",
    "cline": ".agents",
    "roo": ".roo",
    "kiro-cli": ".kiro",
    "amp": ".config/agents",
    "openhands": ".openhands",
    "continue": ".continue",
    "replit": ".config/agents",
    "openclaw": ".openclaw",
}
SKILLS = {"dcc-cua", "dcc-mcp", "dcc-mcp-creator", "dcc-mcp-skills-creator", "dcc-model-quality", "dcc-tree-workflow"}
CONFIG_ENV = {"codex": "CODEX_HOME", "claude-code": "CLAUDE_CONFIG_DIR"}


def agent_root(home: Path, agent: str) -> Path:
    configured = os.environ.get(CONFIG_ENV.get(agent, ""), "").strip()
    if configured:
        return Path(configured).expanduser().absolute()
    if agent in {"amp", "opencode", "replit"}:
        config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config").expanduser().absolute()
        return config / ("opencode" if agent == "opencode" else "agents")
    if agent == "openclaw":
        for directory in (".openclaw", ".clawdbot", ".moltbot"):
            if (home / directory).is_dir():
                return home / directory
    return home / AGENTS[agent]


def detected_agents(home: Path) -> list[str]:
    detection = {"cline": home / ".cline", "amp": agent_root(home, "amp").parent / "amp",
                 "replit": home / ".replit"}
    return [agent for agent in AGENTS if detection.get(agent, agent_root(home, agent)).is_dir()]


def skill_version(directory: Path) -> str | None:
    text = (directory / "SKILL.md").read_text(encoding="utf-8")
    header = text.split("---", 2)[1] if text.startswith("---") else ""
    version = re.search(r'^\s+version:\s*["\']?([^"\'\s]+)', header, re.MULTILINE)
    return version.group(1) if version else None


def exists(path: Path) -> bool:
    return os.path.lexists(path)


def identity(path: Path) -> dict:
    document = path / "SKILL.md"
    if not document.is_file():
        return {"path": str(path), "state": "missing"}
    digest = hashlib.sha256()
    for file in sorted(path.rglob("*")):
        if file.is_file() and "__pycache__" not in file.parts and file.suffix not in {".pyc", ".pyo"}:
            data = file.read_bytes()
            digest.update(file.relative_to(path).as_posix().encode() + b"\0")
            digest.update(str(len(data)).encode() + b"\0" + data)
    return {"path": str(path), "resolved_path": str(path.resolve()), "state": "present",
            "version": skill_version(path), "sha256": digest.hexdigest()}


def inspect(home: Path, agents: list[str], skills: list[str]) -> dict:
    root = home / ".agents" / "skills"
    entries = []
    for skill in skills:
        canonical = root / skill
        source = identity(canonical)
        for agent in agents:
            alias = agent_root(home, agent) / "skills" / skill
            current = identity(alias)
            linked = exists(alias) and alias.resolve() == canonical.resolve()
            entries.append({"agent": agent, "skill": skill, "canonical": source,
                            "installed": current, "shared": linked,
                            "drift": current.get("sha256") != source.get("sha256")})
    return {"canonical_root": str(root), "entries": entries}


def directory_link(destination: Path, source: Path) -> None:
    try:
        destination.symlink_to(source, target_is_directory=True)
    except OSError:
        if os.name != "nt":
            raise
        environment = dict(os.environ, DCC_SKILL_LINK=str(destination), DCC_SKILL_SOURCE=str(source))
        # Constant PowerShell code; paths are data, never interpolated shell text.
        subprocess.run([
            "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
            "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path $env:DCC_SKILL_LINK -Target $env:DCC_SKILL_SOURCE | Out-Null",
        ], env=environment, check=True, capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW)


def link_one(home: Path, agent: str, skill: str, *, migrate: bool = False,
             allow_external_agent_root: bool = False) -> dict:
    if agent not in AGENTS or skill not in SKILLS:
        raise ValueError("unknown agent or Skill")
    canonical = home / ".agents" / "skills" / skill
    alias = agent_root(home, agent) / "skills" / skill
    for parent in (canonical.parent, home / ".agents" / "backups"):
        if not parent.resolve().is_relative_to(home.resolve()):
            raise ValueError("managed Skill directory escapes the selected home")
    if not allow_external_agent_root and not alias.parent.resolve().is_relative_to(home.resolve()):
        raise ValueError("configured agent directory is outside home; inspect it and explicitly allow --allow-external-agent-root")
    if not (canonical / "SKILL.md").is_file() or canonical.is_symlink() or getattr(canonical, "is_junction", lambda: False)():
        raise ValueError(f"install a regular canonical Skill first: {canonical}")
    if exists(alias) and alias.resolve() == canonical.resolve():
        return {"agent": agent, "skill": skill, "state": "already_shared"}
    if alias.is_symlink() and not Path(os.readlink(alias)).is_absolute():
        raise ValueError("private relative link preserved; resolve it before migration")
    if exists(alias) and not migrate:
        raise ValueError(f"existing private copy preserved: {alias}; inspect it, then use --migrate to retain a backup and link")
    alias.parent.mkdir(parents=True, exist_ok=True)
    nonce = uuid.uuid4().hex
    staged = alias.with_name(f".{skill}-{nonce}.link")
    backup = home / ".agents" / "backups" / "dcc-mcp" / agent / f"{skill}-{nonce}"
    if not backup.parent.resolve().is_relative_to(home.resolve()):
        raise ValueError("backup directory escapes the selected home")
    moved = False
    try:
        directory_link(staged, canonical)
        if staged.resolve() != canonical.resolve():
            raise ValueError("staged link does not resolve to the canonical Skill")
        if exists(alias):
            backup.parent.mkdir(parents=True, exist_ok=True)
            alias.rename(backup)
            moved = True
        staged.rename(alias)
    except BaseException:
        if moved and not exists(alias):
            backup.rename(alias)
        raise
    finally:
        if staged.is_symlink():
            staged.unlink()
        elif getattr(staged, "is_junction", lambda: False)():
            staged.rmdir()
    return {"agent": agent, "skill": skill, "state": "linked", "backup": str(backup) if moved else None}


def install_shared(home: Path, source: Path, agents: list[str], skills: list[str], *,
                   migrate: bool = False, allow_external_agent_root: bool = False) -> list[dict]:
    """Install one validated local package into the canonical root, even for one agent."""
    if not set(skills).issubset(SKILLS) or not set(agents).issubset(AGENTS):
        raise ValueError("unknown agent or Skill")
    source = source.resolve()
    versions = {skill_version(source / skill) for skill in skills}
    if len(versions) != 1 or None in versions:
        raise ValueError("selected Skills must come from one versioned package")
    for agent in agents:
        parent = agent_root(home, agent) / "skills"
        if not allow_external_agent_root and not parent.resolve().is_relative_to(home.resolve()):
            raise ValueError("configured agent directory is outside home; explicitly allow --allow-external-agent-root")
        for skill in skills:
            alias = parent / skill
            canonical = home / ".agents/skills" / skill
            if exists(alias) and alias.resolve() != canonical.resolve():
                if not migrate:
                    raise ValueError("existing private copy preserved; use --migrate to back it up")
                if alias.is_symlink() and not Path(os.readlink(alias)).is_absolute():
                    raise ValueError("private relative link preserved; resolve it before migration")
    installed = []
    for skill in skills:
        origin = source / skill
        canonical = home / ".agents/skills" / skill
        if not canonical.parent.resolve().is_relative_to(home.resolve()):
            raise ValueError("canonical Skill directory escapes the selected home")
        for item in [origin, *origin.rglob("*")]:
            if item.is_symlink() or getattr(item, "is_junction", lambda: False)():
                raise ValueError("release package must contain regular files and directories")
        if canonical.is_symlink() or getattr(canonical, "is_junction", lambda: False)():
            raise ValueError("canonical Skill must be a regular directory")
        if canonical.is_dir() and identity(canonical)["sha256"] == identity(origin)["sha256"]:
            continue
        canonical.parent.mkdir(parents=True, exist_ok=True)
        nonce = uuid.uuid4().hex
        staged = canonical.with_name(f".{skill}-{nonce}.stage")
        backup = home / ".agents/backups/dcc-mcp/canonical" / f"{skill}-{nonce}"
        if not backup.parent.resolve().is_relative_to(home.resolve()):
            raise ValueError("canonical backup directory escapes home")
        moved = False
        try:
            shutil.copytree(origin, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
            if identity(staged)["sha256"] != identity(origin)["sha256"]:
                raise ValueError("staged Skill differs from its package")
            if exists(canonical):
                backup.parent.mkdir(parents=True, exist_ok=True)
                canonical.rename(backup)
                moved = True
            staged.rename(canonical)
        except BaseException:
            if moved and not exists(canonical):
                backup.rename(canonical)
            raise
        finally:
            if (staged.is_dir() and not staged.is_symlink()
                    and not getattr(staged, "is_junction", lambda: False)()
                    and staged.parent.resolve() == canonical.parent.resolve()):
                shutil.rmtree(staged)
        installed.append({"skill": skill, "version": skill_version(canonical),
                          "backup": str(backup) if moved else None})
    return installed + [link_one(home, agent, skill, migrate=migrate,
                                allow_external_agent_root=allow_external_agent_root)
                        for agent in agents for skill in skills]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["status", "link", "install"], nargs="?", default="status")
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--agent", choices=sorted(AGENTS), action="append")
    parser.add_argument("--skill", choices=sorted(SKILLS), action="append")
    parser.add_argument("--migrate", action="store_true", help="Preserve private copies in .agents/backups before replacing them with links")
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[2], help="Local versioned release package's skills directory")
    parser.add_argument("--allow-external-agent-root", action="store_true", help="Allow the explicitly configured agent root outside --home")
    args = parser.parse_args()
    home = args.home.expanduser().absolute()
    agents = sorted(set(args.agent or detected_agents(home)))
    source_roots = [args.source] if args.command == "install" else [home / ".agents/skills"]
    if args.command == "status":
        source_roots += [agent_root(home, agent) / "skills" for agent in agents]
    skills = sorted(set(args.skill or [name for name in SKILLS if any((root / name / "SKILL.md").is_file() for root in source_roots)]))
    if not skills:
        if args.command != "status":
            parser.error("no source Skills found; install a versioned package first")
    if args.command == "status":
        print(json.dumps(inspect(home, agents, skills), ensure_ascii=False, indent=2))
        return 0
    changes = (install_shared(home, args.source, agents, skills, migrate=args.migrate,
                              allow_external_agent_root=args.allow_external_agent_root)
               if args.command == "install" else
               [link_one(home, agent, skill, migrate=args.migrate,
                         allow_external_agent_root=args.allow_external_agent_root)
                for agent in agents for skill in skills])
    print(json.dumps({"changes": changes, "restart_agents": True, "inspection": inspect(home, agents, skills)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(1)
