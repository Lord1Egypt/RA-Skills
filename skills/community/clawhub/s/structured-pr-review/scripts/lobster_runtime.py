"""Offline, content-pinned invocation of Lobster 2026.6.11 (Linux/pnpm)."""
import hashlib
import json
import os
from pathlib import Path
import stat
from process_policy import capture, checked, MIB
import sys
import tempfile


NODE = Path("/usr/bin/node")
NODE_SHA256 = "8f9c2a55879e9705cb285b6cdd649d95df642c6720f052cb30f300d2677da99f"
CLOSURE_SHA256 = "ab9b5ebcab469c318cc9d4c37cf9313dbd594d365e66e20f43ea40e67385ae5a"
AJV_DEPS = ("fast-deep-equal", "fast-uri", "json-schema-traverse", "require-from-string")


def _packages(install):
    pkg = Path(install)
    if not pkg.is_absolute():
        raise ValueError("an explicit absolute pnpm Lobster package directory is required")
    pkg = pkg.resolve(strict=True)
    if not pkg.is_dir() or pkg.name != "lobster" or pkg.parent.name != "@clawdbot":
        raise ValueError("not a pnpm Lobster package directory")
    modules = pkg.parent.parent
    ajv = (modules / "ajv").resolve(strict=True)
    return {"@clawdbot/lobster": pkg, "ajv": ajv, "yaml": modules / "yaml",
            **{name: ajv.parent / name for name in AJV_DEPS}}


def _snapshot(packages, dest):
    """Frame path + file hash; hash exactly the bytes staged for execution."""
    digest = hashlib.sha256()
    entries = count = total = 0
    for name, source in sorted(packages.items()):
        source = source.resolve(strict=True)
        paths = []
        queue = [source]
        while queue:
            with os.scandir(queue.pop()) as listing:
                for entry in listing:
                    entries += 1
                    if entries > 5000:
                        raise ValueError("oversized Lobster directory tree")
                    path = Path(entry.path)
                    if path.relative_to(source).parts[:2] == ("node_modules", ".bin"):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        queue.append(path)
                    else:
                        paths.append(path)
        for path in sorted(paths):
            rel = path.relative_to(source)
            mode = path.lstat().st_mode
            if not stat.S_ISREG(mode) or "node_modules" in rel.parts:
                raise ValueError("unexpected Lobster package entry")
            count += 1
            if count > 2000:
                raise ValueError("oversized Lobster package")
            with path.open("rb") as f:
                data = f.read(8 * 1024 * 1024 + 1)
            total += len(data)
            if len(data) > 8 * 1024 * 1024 or total > 32 * 1024 * 1024:
                raise ValueError("oversized Lobster package")
            key = name + "/" + rel.as_posix()
            digest.update(key.encode() + b"\0" + hashlib.sha256(data).digest())
            out = dest / key
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    return digest.hexdigest()


def run(root, install, workflow_digest, url):
    """Return the single final JSON object or raise; never acquire a runner."""
    root = Path(root).resolve(strict=True)
    workflow = (root / "workflows/review.yaml").read_bytes()
    if hashlib.sha256(workflow).hexdigest() != workflow_digest:
        raise ValueError("unexpected workflow digest")
    with tempfile.TemporaryDirectory(prefix="review-lobster-", dir="/tmp") as temp:
        tmp = Path(temp)
        modules = tmp / "node_modules"
        if _snapshot(_packages(install), modules) != CLOSURE_SHA256:
            raise ValueError("unexpected Lobster package closure")
        spec = tmp / "review.lobster"
        spec.write_bytes(workflow)
        # Lobster normally requests a login shell, which sources profiles
        # and can replace PATH (including the explicitly selected offline gh).
        shell = tmp / "step-shell"
        shell.write_text('#!/bin/sh\nexec /bin/sh -c "$2"\n')
        shell.chmod(0o700)
        # Construct from explicit inputs, not an ambient process environment.
        home = tmp / "home"
        home.mkdir(mode=0o700)
        safe = {"PATH": "/usr/bin:/bin", "HOME": str(home),
                "SPR_URL": url, "SPR_PYTHON": sys.executable,
                "LOBSTER_SHELL": str(shell), "LOBSTER_STATE_DIR": str(tmp / "state")}
        with checked(NODE, {0}).open("rb") as binary:
            node_hash = hashlib.sha256()
            for chunk in iter(lambda: binary.read(MIB), b""):
                node_hash.update(chunk)
            if node_hash.hexdigest() != NODE_SHA256:
                raise ValueError("unexpected Node binary")
            fd = binary.fileno()
            result = capture(
                [f"/proc/self/fd/{fd}", "--no-global-search-paths",
                 str(modules / "@clawdbot/lobster/bin/lobster.js"),
                 "run", "--mode", "tool", "--file", str(spec)],
                root, safe, 300, 32 * MIB, pass_fds=(fd,))
        report = json.loads(result)
        if (not isinstance(report, dict) or report.get("ok") is not True
                or report.get("status") != "ok" or not isinstance(report.get("output"), list)
                or len(report["output"]) != 1):
            raise ValueError("unexpected workflow envelope")
        item = report["output"][0]
        if isinstance(item, str):
            item = json.loads(item)
        if not isinstance(item, dict):
            raise ValueError("workflow did not produce a JSON object")
        return item
