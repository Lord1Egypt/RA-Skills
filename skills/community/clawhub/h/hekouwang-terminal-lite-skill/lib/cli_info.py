#!/usr/bin/env python3
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys


SCHEMA_VERSION = 1
ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def read_text(path):
    try:
        value = path.read_text(encoding="utf-8").strip()
        return value or None
    except (OSError, UnicodeError):
        return None


def read_key_values(path):
    values = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
        return values
    for line in lines:
        line = line.strip()
        if line.startswith("export "):
            line = line[7:]
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def theme_names(root):
    themes_dir = root / "config" / "themes"
    names = []
    try:
        paths = sorted(themes_dir.glob("*.json"))
    except OSError:
        return names
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data.get("Profiles"), list) and data["Profiles"]:
                names.append(path.stem)
        except (OSError, UnicodeError, ValueError, TypeError):
            continue
    return names


def collect(root, home):
    root = root.resolve()
    home = home.resolve()
    scripts = root / "scripts"
    themes_dir = root / "config" / "themes"
    runtime = home / ".config" / "hekouwang-terminal"
    version = read_text(root / "VERSION") or "unknown"
    themes = theme_names(root)

    modules = {
        "community_palettes": (root / "config" / "themes" / "palettes" / "community.py").is_file(),
        "brand_palettes": (themes_dir / "palettes" / "brand.py").is_file(),
        "pro_generator": (themes_dir / "generators" / "pro.py").is_file(),
        "pro_apply": (themes_dir / "_apply_pro.sh").is_file(),
        "scene_engine": (root / "config" / "scenes" / "_engine.py").is_file(),
        "typography_engine": (root / "config" / "typography" / "_engine.py").is_file(),
        "workspace": (themes_dir / "_workspace_pro.sh").is_file(),
        "palette_derive": (themes_dir / "palettes" / "_derive.py").is_file(),
        "theme_import": (themes_dir / "palettes" / "_import.py").is_file(),
        "theme_preview": (themes_dir / "_preview.py").is_file(),
    }
    edition = "pro" if modules["brand_palettes"] else "lite"
    theme_command = (scripts / "theme.sh").is_file() and bool(themes)
    multi_terminal = modules["pro_generator"] and modules["pro_apply"]
    toolchain = multi_terminal
    scenes = modules["scene_engine"] and (scripts / "scene.sh").is_file()
    optical = modules["typography_engine"] and (scripts / "font.sh").is_file()
    workspaces = modules["workspace"] and (scripts / "workspace.sh").is_file()
    palette = modules["palette_derive"] and (scripts / "palette.sh").is_file()
    theme_import = modules["theme_import"] and (scripts / "import.sh").is_file()
    unlock = (scripts / "unlock.sh").is_file()

    capabilities = {
        "theme": theme_command,
        "theme_preview": theme_command and modules["theme_preview"],
        "doctor": (scripts / "doctor.sh").is_file(),
        "sync": (scripts / "sync.sh").is_file(),
        "install": (scripts / "install.sh").is_file(),
        "migrate": (scripts / "migrate.sh").is_file(),
        "update": (scripts / "update.sh").is_file(),
        "uninstall": (scripts / "uninstall.sh").is_file(),
        "pro_install": unlock,
        "pro_rollback": unlock,
        "multi_terminal": multi_terminal,
        "follow_system": multi_terminal,
        "toolchain": toolchain,
        "scenes": scenes,
        "optical_font": optical,
        "workspace": workspaces,
        "workspaces": workspaces,
        "palette": palette,
        "import": theme_import,
    }
    targets = {
        "iterm2": theme_command,
        "ghostty": multi_terminal,
        "warp": multi_terminal,
        "tabby": multi_terminal,
        "cmux": multi_terminal,
        "apple_terminal": multi_terminal,
        "bat": toolchain,
        "fzf": toolchain,
        "eza": toolchain,
        "delta": toolchain,
        "tmux": toolchain,
        "vscode": modules["pro_generator"],
        "cursor": modules["pro_generator"],
    }
    commands = {
        "theme": theme_command,
        "doctor": capabilities["doctor"],
        "scene": scenes,
        "font": optical,
        "workspace": workspaces,
        "palette": palette,
        "import": theme_import,
        "sync": capabilities["sync"],
        "install": capabilities["install"],
        "migrate": capabilities["migrate"],
        "update": capabilities["update"],
        "uninstall": capabilities["uninstall"],
        "pro": unlock,
    }

    typography = read_key_values(runtime / "typography")
    scene = read_key_values(runtime / "scene")
    if not scene:
        scene = read_key_values(runtime / "scene.env")
    current_theme = read_text(runtime / "theme")
    state = {
        "current_theme": current_theme,
        "profile_deployed": (home / "Library" / "Application Support" / "iTerm2" / "DynamicProfiles" / "hekouwang-active-theme.json").is_file(),
        "p3": (runtime / "p3").is_file(),
        "auto_theme": (home / "Library" / "LaunchAgents" / "com.hekouwang.terminal.autotheme.plist").is_file(),
        "node_manager": read_text(runtime / "node-manager"),
        "optical_font": typography.get("FONT_ID"),
        "optical_density": typography.get("DENSITY"),
        "scene": scene.get("SCENE_ID") or scene.get("HKW_SCENE"),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "product": "hekouwang-terminal",
        "product_slug": "hekouwang-terminal-skill" if edition == "pro" else "hekouwang-terminal-lite-skill",
        "version": version,
        "edition": edition,
        "current_theme": current_theme,
        "themes": themes,
        "capabilities": capabilities,
        "commands": commands,
        "targets": targets,
        "modules": modules,
        "state": state,
    }


def emit_json(data):
    print(json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2))


def capabilities_text(info):
    for key in ("product", "product_slug", "version", "edition"):
        print("meta\t%s\t%s" % (key, info[key]))
    print("meta\tcurrent_theme\t%s" % (info["current_theme"] or ""))
    for group in ("capabilities", "targets"):
        for key in sorted(info[group]):
            print("%s\t%s\t%d" % (group, key, 1 if info[group][key] else 0))


def doctor_json(root, home):
    info = collect(root, home)
    script = root / "scripts" / "doctor.sh"
    stdout = ""
    stderr = ""
    if not script.is_file():
        return_code = 127
        stderr = "missing script: scripts/doctor.sh"
    else:
        env = os.environ.copy()
        env["HKW_NO_PROMO"] = "1"
        try:
            proc = subprocess.run(
                ["bash", str(script), "--status"],
                cwd=str(root),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True,
                errors="replace",
                check=False,
            )
            return_code = proc.returncode
            stdout = proc.stdout
            stderr = proc.stderr
        except OSError as exc:
            return_code = 127
            stderr = str(exc)
    ok = return_code == 0
    result = {
        "schema_version": SCHEMA_VERSION,
        "product": info["product"],
        "product_slug": info["product_slug"],
        "version": info["version"],
        "edition": info["edition"],
        "command": "doctor",
        "mode": "status",
        "read_only": True,
        "ok": ok,
        "status": "passed" if ok else "failed",
        "exit_code": return_code,
        "current_theme": info["current_theme"],
        "state": info["state"],
        "checks": {
            "doctor_status": {
                "ok": ok,
                "status": "passed" if ok else "failed",
                "exit_code": return_code,
            },
            "active_profile": {
                "ok": info["state"]["profile_deployed"],
                "status": "deployed" if info["state"]["profile_deployed"] else "missing",
            },
            "theme": {
                "ok": info["current_theme"] is not None,
                "status": "pinned" if info["current_theme"] else "not_deployed",
            },
        },
        "stdout": ANSI_RE.sub("", stdout),
        "stderr": ANSI_RE.sub("", stderr),
    }
    emit_json(result)
    return return_code


def main(argv=None):
    parser = argparse.ArgumentParser(add_help=True)
    subparsers = parser.add_subparsers(dest="command", required=True)

    cap = subparsers.add_parser("capabilities")
    cap.add_argument("--root", required=True)
    cap.add_argument("--json", action="store_true")
    cap.add_argument("--text", action="store_true")

    doctor = subparsers.add_parser("doctor")
    doctor.add_argument("--root", required=True)
    doctor.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    root = Path(args.root)
    home = Path(os.environ.get("HOME", str(Path.home())))
    if args.command == "capabilities":
        info = collect(root, home)
        if args.text:
            capabilities_text(info)
        else:
            emit_json(info)
        return 0
    if args.command == "doctor":
        if not args.json:
            parser.error("doctor output must be JSON")
        return doctor_json(root, home)
    return 2


if __name__ == "__main__":
    sys.exit(main())
