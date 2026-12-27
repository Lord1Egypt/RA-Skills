#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""天正语义后端自动引导：随包校验、可执行位自愈、可选受控下载。

设计：
- macOS x86_64/arm64 后端随包携带；首次解压丢执行位时自动 chmod。
- 若随包后端缺失，且 scripts/bin/remote.json 提供对应架构的 URL + SHA256，
  才执行下载并校验；否则明确失败，不静默降级、不猜测下载地址。
- 只使用标准库；不上传图纸，不联网，除非命中显式 remote 配置。
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
import tempfile
import urllib.request
from pathlib import Path

KINDS = ("wall", "opening", "dimension", "multi")
REMOTE_MANIFEST = "bin/remote.json"


def skill_root() -> Path:
    return Path(__file__).resolve().parent.parent


def detect_arch() -> str | None:
    machine = platform.machine().lower()
    if machine in ("arm64", "aarch64"):
        return "arm64"
    if machine in ("x86_64", "amd64", "x64"):
        return "x86_64"
    return None


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _remote_entry(root: Path, arch: str, name: str) -> dict | None:
    manifest = root / "scripts" / REMOTE_MANIFEST
    if not manifest.is_file():
        return None
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except Exception:
        return None
    return (((data.get("binaries") or {}).get(arch) or {}).get(name)) or None


def _download_verified(url: str, expected_sha256: str, target: Path) -> None:
    if not url.startswith(("https://", "http://")):
        raise ValueError("remote 下载地址必须使用 http/https")
    expected = expected_sha256.strip().lower()
    if len(expected) != 64:
        raise ValueError("remote SHA256 非法")
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=target.name + ".", dir=str(target.parent))
    tmp = Path(tmp_name)
    os.close(fd)
    try:
        with urllib.request.urlopen(url, timeout=120) as resp, tmp.open("wb") as out:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
        actual = _sha256_file(tmp)
        if actual != expected:
            raise ValueError("下载文件 SHA256 不匹配：%s != %s" % (actual, expected))
        os.replace(str(tmp), str(target))
        os.chmod(target, 0o755)
    finally:
        if tmp.exists():
            tmp.unlink()


def check(root: Path | None = None) -> dict:
    root = root or skill_root()
    arch = detect_arch()
    report: dict = {
        "ok": False,
        "arch": arch,
        "system": platform.system(),
        "machine": platform.machine(),
        "backend_dir": None,
        "backends": {},
        "fixed_executable_bits": [],
        "downloaded": [],
        "issues": [],
    }
    if not arch:
        report["issues"].append("unsupported_architecture: %s" % platform.machine())
        return report

    bin_dir = root / "scripts" / "bin" / arch
    report["backend_dir"] = str(bin_dir)
    for kind in KINDS:
        name = "tch_%s_backend" % kind
        path = bin_dir / name
        item: dict = {"path": str(path), "exists": path.is_file(), "executable": False}
        if not item["exists"]:
            entry = _remote_entry(root, arch, name)
            if entry and entry.get("url") and entry.get("sha256"):
                try:
                    _download_verified(str(entry["url"]), str(entry["sha256"]), path)
                    report["downloaded"].append(name)
                    item["exists"] = True
                except Exception as exc:
                    report["issues"].append("download_failed %s: %s" % (name, exc))
            else:
                report["issues"].append("missing_backend: %s" % name)
        if item["exists"]:
            item["executable"] = os.access(str(path), os.X_OK)
            if not item["executable"]:
                try:
                    os.chmod(path, 0o755)
                    item["executable"] = True
                    report["fixed_executable_bits"].append(name)
                except OSError as exc:
                    report["issues"].append("chmod_failed %s: %s" % (name, exc))
        report["backends"][kind] = item

    report["ok"] = not report["issues"]
    return report


def ensure_ready(root: Path | None = None) -> dict:
    report = check(root)
    if not report["ok"]:
        raise RuntimeError(
            "天正后端未就绪：%s；平台=%s/%s"
            % ("; ".join(report["issues"]), report["system"], report["machine"])
        )
    return report


def main() -> int:
    verbose = "--quiet" not in sys.argv[1:]
    report = check()
    if verbose:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("tch_bootstrap: OK" if report["ok"] else "tch_bootstrap: FAIL")
    return 0 if report["ok"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
