"""Install the native Antigravity plugin bundle with Skills, Rules, and Studio MCP App."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


SKILL_NAMES = ("human-writing", "fiction-craft", "longform-studio")


def _ignore_pycache(_directory: str, names: list[str]) -> set[str]:
    return {name for name in names if name == "__pycache__" or name.endswith(".pyc")}


def install_antigravity_plugin(
    repo_root: Path,
    target_dir: Path,
    *,
    python_executable: str | None = None,
    workspace_root: str = ".",
) -> Path:
    """Package the Antigravity plugin directory cleanly into target_dir."""

    repo_root = repo_root.resolve()
    target_dir = target_dir.expanduser().resolve()
    plugin_src = repo_root / "plugins" / "antigravity"
    if not (plugin_src / "plugin.json").is_file():
        raise FileNotFoundError(f"Missing Antigravity plugin manifest at {plugin_src / 'plugin.json'}")
    if not (repo_root / "humanwriting" / "mcp_server.py").is_file():
        raise FileNotFoundError("Missing humanwriting/mcp_server.py runtime.")

    target_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(plugin_src / "plugin.json", target_dir / "plugin.json")

    rules_dst = target_dir / "rules"
    if rules_dst.exists():
        shutil.rmtree(rules_dst)
    shutil.copytree(plugin_src / "rules", rules_dst)

    skills_dst = target_dir / "skills"
    if skills_dst.exists():
        shutil.rmtree(skills_dst)
    skills_dst.mkdir(parents=True, exist_ok=True)
    for skill_name in SKILL_NAMES:
        src_skill = repo_root / "skills" / skill_name
        if not (src_skill / "SKILL.md").is_file():
            raise FileNotFoundError(f"Missing skill bundle: {src_skill}")
        shutil.copytree(src_skill, skills_dst / skill_name)

    runtime_dst = target_dir / "humanwriting"
    if runtime_dst.exists():
        shutil.rmtree(runtime_dst)
    shutil.copytree(repo_root / "humanwriting", runtime_dst, ignore=_ignore_pycache)

    logo_src = repo_root / "assets" / "logo.png"
    if logo_src.is_file():
        assets_dst = target_dir / "assets"
        assets_dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(logo_src, assets_dst / "logo.png")

    resolved_python = (python_executable or sys.executable).strip()
    mcp_config = {
        "mcpServers": {
            "human-writing": {
                "command": resolved_python,
                "args": [
                    "-I",
                    "-X",
                    "utf8",
                    "-c",
                    "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('humanwriting.mcp_server',run_name='__main__')",
                    "${PLUGIN_ROOT}",
                    "--profile",
                    "agent",
                    "--root",
                    workspace_root,
                ],
            }
        }
    }
    (target_dir / "mcp_config.json").write_text(
        json.dumps(mcp_config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return target_dir


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--target",
        type=Path,
        default=Path.home() / ".gemini" / "config" / "plugins" / "human-writing",
        help="Destination plugin directory (default: ~/.gemini/config/plugins/human-writing).",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Workspace root passed to humanwriting.mcp_server --root (default: '.').",
    )
    parser.add_argument(
        "--python",
        dest="python_executable",
        help="Explicit Python executable path (default: current sys.executable).",
    )
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[1]
    installed = install_antigravity_plugin(
        repo_root,
        args.target,
        python_executable=args.python_executable,
        workspace_root=args.root,
    )
    print(f"Installed Antigravity plugin to: {installed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
