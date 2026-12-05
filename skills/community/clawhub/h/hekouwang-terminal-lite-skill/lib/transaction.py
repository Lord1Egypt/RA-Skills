#!/usr/bin/env python3
"""Small, file-whitelisted transaction store for Hekouwang Terminal managed config."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path


def store_root() -> Path:
    return Path(os.environ.get("HKW_TRANSACTION_ROOT", "~/.config/hekouwang-terminal/transactions")).expanduser()


_MANAGED_FILES = (
    "~/.config/hekouwang-terminal/theme",
    "~/.config/hekouwang-terminal/auto.conf",
    "~/.config/ghostty/config",
    "~/.config/cmux/cmux.json",
    "~/.warp/settings.json",
    "~/.warp/settings.toml",
    "~/Library/Application Support/iTerm2/DynamicProfiles/hekouwang-active-theme.json",
    "~/Library/Application Support/iTerm2/DynamicProfiles/catppuccin-mocha.json",
    "~/Library/Application Support/tabby/config.yaml",
    "~/Library/Preferences/com.apple.Terminal.plist",
)


def _resolved(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _under(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def _managed(path: Path, product_root: str | None = None) -> bool:
    try:
        target = _resolved(path)
        home = Path.home().resolve()
    except OSError:
        return False
    for raw in _MANAGED_FILES:
        if target == _resolved(Path(raw)):
            return True
    if _under(target, home / ".config/hekouwang-terminal/current"):
        return True
    if os.environ.get("BAT_CONFIG_DIR"):
        bat_root = _resolved(Path(os.environ["BAT_CONFIG_DIR"]))
    elif os.environ.get("XDG_CONFIG_HOME"):
        bat_root = _resolved(Path(os.environ["XDG_CONFIG_HOME"])) / "bat"
    else:
        bat_root = home / ".config/bat"
    direct_files = (
        (home / ".config/ghostty/themes", "hekouwang-", ""),
        (bat_root / "themes", "hekouwang-", ".tmTheme"),
        (home / ".warp/themes", "", ".yaml"),
    )
    for root, prefix, suffix in direct_files:
        if target.parent == root and target.name.startswith(prefix) and target.name.endswith(suffix):
            return True
    if product_root:
        root = _resolved(Path(product_root))
        if target != root and _under(target, root):
            return True
    return False


def _directory_snapshot_allowed(path: Path, product_root: str | None = None) -> bool:
    target = _resolved(path)
    if target == _resolved(Path("~/.config/hekouwang-terminal/current")):
        return True
    return bool(product_root) and target == _resolved(Path(product_root)) / "config/themes"


def read_paths(path_file: Path, product_root: str | None = None) -> list[Path]:
    paths: list[Path] = []
    for raw in path_file.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        path = Path(raw).expanduser()
        if not _managed(path, product_root):
            raise SystemExit(f"path outside transaction whitelist: {path}")
        paths.append(path)
    return paths


def snapshot(label: str, path_file: Path, product_root: str | None = None) -> Path:
    root = store_root()
    root.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    tx = root / f"{stamp}-{os.getpid()}"
    data = tx / "data"
    data.mkdir(parents=True)
    entries = []
    for index, path in enumerate(read_paths(path_file, product_root)):
        entry = {"path": str(path), "kind": "missing", "copy": None}
        if path.is_symlink():
            entry.update(kind="symlink", target=os.readlink(path))
        elif path.is_file():
            rel = f"{index:03d}"
            shutil.copy2(path, data / rel)
            entry.update(kind="file", copy=rel)
        elif path.is_dir():
            if not _directory_snapshot_allowed(path, product_root):
                raise SystemExit(f"directory outside snapshot whitelist: {path}")
            rel = f"{index:03d}"
            shutil.copytree(path, data / rel, symlinks=True)
            entry.update(kind="dir", copy=rel)
        entries.append(entry)
    manifest = {
        "version": 1,
        "label": label,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "entries": entries,
    }
    (tx / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "latest").write_text(tx.name + "\n", encoding="utf-8")
    return tx


def resolve_tx(value: str) -> Path:
    root = _resolved(store_root())
    if value.startswith("latest-"):
        wanted = value[len("latest-"):]
        candidates = []
        if root.is_dir():
            candidates = sorted((p for p in root.iterdir() if p.is_dir() and (p / "manifest.json").is_file()), reverse=True)
        for candidate in candidates:
            try:
                manifest = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if str(manifest.get("label", "")).startswith(wanted):
                return candidate
        raise SystemExit(f"no {wanted} transaction snapshot")
    if value == "latest":
        marker = root / "latest"
        if not marker.is_file():
            raise SystemExit("no transaction snapshot")
        value = marker.read_text(encoding="utf-8").strip()
    tx = Path(value).expanduser()
    if not tx.is_absolute():
        tx = root / tx
    tx = _resolved(tx)
    if tx.parent != root or not (tx / "manifest.json").is_file():
        raise SystemExit(f"invalid transaction: {tx}")
    return tx


def _manifest_entries(tx: Path, product_root: str | None = None) -> list[dict]:
    manifest = json.loads((tx / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("version") != 1 or not isinstance(manifest.get("entries"), list):
        raise SystemExit("invalid transaction manifest")
    entries = manifest["entries"]
    seen = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise SystemExit("invalid transaction entry")
        try:
            path = Path(entry["path"]).expanduser()
            kind = entry["kind"]
        except (KeyError, TypeError):
            raise SystemExit("invalid transaction entry") from None
        if not _managed(path, product_root):
            raise SystemExit(f"rollback path outside whitelist: {path}")
        target = str(_resolved(path))
        if target in seen:
            raise SystemExit(f"duplicate rollback path: {path}")
        seen.add(target)
        if kind not in ("missing", "file", "symlink", "dir"):
            raise SystemExit(f"invalid rollback kind: {kind}")
        if kind == "dir" and not _directory_snapshot_allowed(path, product_root):
            raise SystemExit(f"rollback directory outside whitelist: {path}")
        if kind == "missing":
            if entry.get("copy") is not None:
                raise SystemExit("invalid missing-entry copy")
            continue
        expected = f"{index:03d}"
        if entry.get("copy") != expected:
            raise SystemExit("invalid rollback copy path")
        copied = tx / "data" / expected
        if kind == "file" and (not copied.is_file() or copied.is_symlink()):
            raise SystemExit(f"missing rollback file: {copied}")
        if kind == "dir" and (not copied.is_dir() or copied.is_symlink()):
            raise SystemExit(f"missing rollback directory: {copied}")
        if kind == "symlink" and not isinstance(entry.get("target"), str):
            raise SystemExit("invalid rollback symlink")
    return entries


def remove_existing(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def rollback(value: str, product_root: str | None = None) -> Path:
    tx = resolve_tx(value)
    entries = _manifest_entries(tx, product_root)
    for entry in reversed(entries):
        path = Path(entry["path"]).expanduser()
        remove_existing(path)
        kind = entry["kind"]
        if kind == "missing":
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "symlink":
            path.symlink_to(entry["target"])
        elif kind == "file":
            shutil.copy2(tx / "data" / entry["copy"], path)
        elif kind == "dir":
            shutil.copytree(tx / "data" / entry["copy"], path, symlinks=True)
    return tx


def history() -> None:
    root = store_root()
    if not root.is_dir():
        return
    for tx in sorted((p for p in root.iterdir() if p.is_dir() and (p / "manifest.json").is_file()), reverse=True):
        try:
            m = json.loads((tx / "manifest.json").read_text(encoding="utf-8"))
            print(f"{tx.name}\t{m.get('created_at', '')}\t{m.get('label', '')}")
        except (OSError, ValueError):
            continue


def plan(path_file: Path, product_root: str | None = None) -> None:
    for path in read_paths(path_file, product_root):
        state = "existing" if path.exists() or path.is_symlink() else "new"
        print(f"{state}\t{path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("snapshot")
    p.add_argument("--label", required=True)
    p.add_argument("--paths", type=Path, required=True)
    p.add_argument("--product-root")
    p = sub.add_parser("rollback")
    p.add_argument("transaction", nargs="?", default="latest")
    p.add_argument("--product-root")
    sub.add_parser("history")
    p = sub.add_parser("plan")
    p.add_argument("--paths", type=Path, required=True)
    p.add_argument("--product-root")
    args = parser.parse_args()
    if args.command == "snapshot":
        print(snapshot(args.label, args.paths, args.product_root))
    elif args.command == "rollback":
        print(rollback(args.transaction, args.product_root))
    elif args.command == "history":
        history()
    elif args.command == "plan":
        plan(args.paths, args.product_root)


if __name__ == "__main__":
    main()
