#!/usr/bin/env python3
"""跨平台安装 baidu-seo-cli：按当前平台从站平 CDN 下载产物、校验 sha256、补执行位、自检。

Windows 上比 PowerShell 脚本更省事（不受执行策略限制），Linux/macOS 也能直接用。

用法：
    python scripts/install.py            # 安装到 scripts/ 目录
    python scripts/install.py --dir bin  # 装到指定目录
    python scripts/install.py --check    # 只检查是否已安装

退出码：0 成功；1 失败（平台不支持 / 下载失败 / 校验失败）。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import stat
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE = "https://zhanzhang.cdn.bcebos.com/skill/bin"
EXPECT_VERSION = "baidu-seo-cli 1.0.0"

ARTIFACTS = {
    ("Linux", "x86_64"): "baidu-seo-cli-linux-amd64",
    ("Linux", "aarch64"): "baidu-seo-cli-linux-arm64",
    ("Linux", "arm64"): "baidu-seo-cli-linux-arm64",
    ("Darwin", "x86_64"): "baidu-seo-cli-darwin-amd64",
    ("Darwin", "arm64"): "baidu-seo-cli-darwin-arm64",
    ("Windows", "AMD64"): "baidu-seo-cli-windows-amd64.exe",
    ("Windows", "x86_64"): "baidu-seo-cli-windows-amd64.exe",
}


def resolve_artifact() -> str | None:
    system = platform.system()
    machine = platform.machine()
    if system == "Windows":
        return ARTIFACTS[("Windows", "AMD64")]
    return ARTIFACTS.get((system, machine))


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "baidu-seo-skill-installer"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_exec(path: Path) -> None:
    if os.name == "nt":
        return
    mode = path.stat().st_mode
    path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def main() -> int:
    ap = argparse.ArgumentParser(description="安装 baidu-seo-cli")
    ap.add_argument("--dir", default=None, help="安装目录（默认 skill 的 scripts/）")
    ap.add_argument("--check", action="store_true", help="只检查是否已安装")
    args = ap.parse_args()

    system = platform.system()
    machine = platform.machine()
    print(f"平台：{system} / {machine}")

    name = resolve_artifact()
    if not name:
        print(
            f"✗ 当前平台不在支持范围（Linux/macOS 的 amd64、arm64，Windows x64）。\n"
            f"  检测到：{system} / {machine}",
            file=sys.stderr,
        )
        return 1

    target_dir = Path(args.dir) if args.dir else Path(__file__).resolve().parent
    cli = target_dir / name

    if cli.exists():
        try:
            out = subprocess.run([str(cli), "version"], capture_output=True, text=True, timeout=30)
            print(f"✓ 已安装：{cli}\n  {out.stdout.strip()}")
            return 0
        except Exception:  # noqa: BLE001 - 存在但跑不起来，重新下载
            print("! 已存在但无法执行，重新下载")

    if args.check:
        print("✗ 未安装", file=sys.stderr)
        return 1

    target_dir.mkdir(parents=True, exist_ok=True)

    print(f"下载 {name} …")
    try:
        download(f"{BASE}/{name}", cli)
    except Exception as e:  # noqa: BLE001
        print(f"✗ 下载失败：{type(e).__name__}: {e}", file=sys.stderr)
        print("  常见原因：宿主无外网 / CDN 不可达。请换台能联网的机器安装后继续。", file=sys.stderr)
        return 1

    # 校验 sha256
    try:
        ck_path = target_dir / "checksums.txt"
        download(f"{BASE}/checksums.txt", ck_path)
        expected = ""
        for line in ck_path.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if len(parts) == 2 and parts[1].lstrip("*") == name:
                expected = parts[0].lower()
                break
        actual = sha256_of(cli)
        if not expected:
            print("! checksums.txt 里没有该产物，跳过校验", file=sys.stderr)
        elif expected != actual:
            print(f"✗ sha256 校验失败\n  expected: {expected}\n  actual:   {actual}", file=sys.stderr)
            cli.unlink(missing_ok=True)
            return 1
        else:
            print("✓ sha256 校验通过")
    except Exception as e:  # noqa: BLE001
        print(f"! 校验步骤异常（不影响使用）：{type(e).__name__}: {e}", file=sys.stderr)

    ensure_exec(cli)

    try:
        out = subprocess.run([str(cli), "version"], capture_output=True, text=True, timeout=30)
        version = (out.stdout or "").strip()
    except Exception as e:  # noqa: BLE001
        print(f"✗ 执行失败：{type(e).__name__}: {e}", file=sys.stderr)
        print("  若为 exit=126 / Operation not permitted，说明宿主禁止执行本地二进制（noexec）。", file=sys.stderr)
        print("  请换到允许执行的终端（本机 cmd/PowerShell、Cursor、Claude Code、Codex）后重试。", file=sys.stderr)
        return 1

    print(f"✓ 安装完成\n  CLI={cli}\n  {version}")
    if version != EXPECT_VERSION:
        print(f"! 期望 {EXPECT_VERSION}，实际 {version}（官方可能已升级）", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
