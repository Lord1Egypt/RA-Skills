#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""发布工程化校验：版本口径、脚本清单、后端架构、包洁净度、校验清单。

用法：
    python3 tch_release_check.py [技能根目录] [--write-sums]
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

EXPECT_VERSION = "0.65.0"
EXPECT_KINDS = ("wall", "opening", "dimension", "multi")
EXPECT_ARCHES = ("x86_64", "arm64")
SKIP_DIRS = {"__pycache__", ".git", ".DS_Store"}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--write-sums"]
    write_sums = "--write-sums" in sys.argv[1:]
    root = Path(args[0]).expanduser().resolve() if args else Path(__file__).resolve().parent.parent
    failures = []

    manifest_path = root / "manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        print("FAIL manifest 读取失败: %s" % exc)
        return 1
    version = str(manifest.get("version", ""))
    if version != EXPECT_VERSION:
        failures.append("manifest.version=%s，期望纯版本号 %s" % (version, EXPECT_VERSION))
    if manifest.get("name") != "cad-file-reader":
        failures.append("manifest.name 异常: %s" % manifest.get("name"))

    skill_text = (root / "SKILL.md").read_text(encoding="utf-8")
    if not re.search(r"^version:\s*%s\s*$" % re.escape(EXPECT_VERSION), skill_text, re.M):
        failures.append("SKILL.md version 不是纯 %s" % EXPECT_VERSION)

    missing_scripts = []
    for rel in manifest.get("scripts") or []:
        if not (root / rel).is_file():
            missing_scripts.append(rel)
    if missing_scripts:
        failures.append("manifest 声明脚本缺失: %s" % ", ".join(missing_scripts[:10]))

    for arch in EXPECT_ARCHES:
        for kind in EXPECT_KINDS:
            exe = root / "scripts" / "bin" / arch / ("tch_%s_backend" % kind)
            if not exe.is_file():
                failures.append("后端缺失: %s" % exe)
            elif not os.access(str(exe), os.X_OK):
                failures.append("后端无执行位: %s" % exe)

    symlinks = []
    caches = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath) / name
            if p.is_symlink():
                symlinks.append(str(p.relative_to(root)))
            if p.suffix in (".pyc",) or name == ".DS_Store":
                caches.append(str(p.relative_to(root)))
    if symlinks:
        failures.append("存在符号链接: %s" % ", ".join(symlinks[:10]))
    if caches:
        failures.append("存在缓存文件: %s" % ", ".join(caches[:10]))

    if write_sums and not failures:
        entries = []
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in sorted(filenames):
                p = Path(dirpath) / name
                if p.name == "SHA256SUMS":
                    continue
                rel = p.relative_to(root).as_posix()
                entries.append("%s  %s" % (_sha256(p), rel))
        (root / "SHA256SUMS").write_text("\n".join(sorted(entries)) + "\n", encoding="utf-8")

    if failures:
        print("WB_FAIL 发布校验失败:")
        for item in failures:
            print(" - " + item)
        return 1
    print("WB_PASS 发布校验通过：%s，%d 声明脚本，%d 后端" %
          (version, len(manifest.get("scripts") or []),
           len(EXPECT_ARCHES) * len(EXPECT_KINDS)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
