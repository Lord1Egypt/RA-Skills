#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 SkillHub 轻量分发包（含 Windows 启动器）。

为什么要单独一个构建器
----------------------
SkillHub 对 zip 条目数硬卡 200，而完整包有 400+ 文件、其中 63 个是 .cmd。
上一版为了压条目数把 .cmd 全部剥掉，结果 Windows 用户装完只能看到 .sh，
文档里写的 `scripts\\xxx.cmd` 在包里根本不存在——Windows 体验等于没有。

本构建器改为**按需保留 Windows 入口**：文档正文真正引用到的 .cmd 全留，
其余子命令统一用 `scripts\\run_cad.cmd <子命令>` 走（它是全量入口，
任何一个 scripts/<名>.py 都能分发），因此既不超 200 条，也不断链。

用法
----
    python3 tools/build_skillhub_pack.py                 # 构建到 /tmp/cad-file-reader-lite
    python3 tools/build_skillhub_pack.py --zip           # 同时生成 zip
    python3 tools/build_skillhub_pack.py --out /tmp/x    # 指定目录
    python3 tools/build_skillhub_pack.py --check-only    # 只算条目数，不落盘

约束（改这里之前先读）
----------------------
- 上限 200 是 **zip 条目数**，不是字节数；超了 SkillHub 直接拒收。
- .dxf / .allow / .ps1 不收（平台规则），.allow 只在本地脱敏扫描时用。
- 轻量包不随附 vendor：Windows 由 ensure_runtime.cmd 首次运行自动 pip 装，
  macOS/Linux 由 ensure_runtime.sh 自动补齐；两个脚本都必须在包里。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
# 打包产物落用户缓存目录，不用 /tmp：固定 /tmp 路径可预测，别人能预先放同名 zip。
if sys.platform == "darwin":
    _CACHE_HOME = Path.home() / "Library" / "Caches"
else:
    _CACHE_HOME = Path(os.environ.get("XDG_CACHE_HOME") or (Path.home() / ".cache"))
_PACK_HOME = _CACHE_HOME / "cad-file-reader" / "pack"
DEFAULT_OUT = _PACK_HOME / "cad-file-reader-lite"
DEFAULT_ZIP = _PACK_HOME / "cad-file-reader-skillhub.zip"
MAX_ENTRIES = 200

# Windows 启动器：**轻量包一个都不放**。
# 实测 SkillHub 服务端按扩展名拒收批处理文件——.cmd 与 .bat 都返回
# 400「不允许的文件类型」，这不是 200 条那种数量限制，改名/换皮都绕不过。
# 所以 Windows 体验改成两条不依赖批处理的路：
#   1) scripts/run_cad.py 自己会补 vendor（首次运行自动装 .pyd），直接可跑；
#   2) tools/gen_windows_launchers.py 在用户本机生成全部 73 个 .cmd（认 .py 来源）。
# 完整包（GitHub / 本地）仍然预生成，不受此限。
WINDOWS_LAUNCHERS: set[str] = set()

# 没有 .py 等价物、纯 shell 的环境脚本：轻量包里保留 .sh 给 macOS/Linux
KEEP_SH = {"install_vendor", "ensure_runtime", "setup_linux", "run_preflight"}

EXCLUDE_SUFFIX = {".ps1", ".pyc", ".zip", ".dxf", ".allow", ".bak", ".bat"}
EXCLUDE_DIRS = {
    "vendor", ".git", "__pycache__", "outputs", "tests", "node_modules", ".github",
    # 本地跑测试留下的缓存：曾把 scripts/.pytest_cache/CACHEDIR.TAG 打进包，
    # SkillHub 直接 400「不允许的文件类型」。测试产物一律不进包。
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".local", ".idea", ".vscode",
}

# 文档里的 shell 入口 -> 跨平台 Python 入口（.sh 不进轻量包，必须改写）
SH_REF_RE = re.compile(r"(?:bash\s+)?scripts/([A-Za-z0-9_]+)\.sh")


def wanted(rel: Path) -> bool:
    """轻量包是否收录该文件（rel 为相对技能根的路径）。"""
    if any(part in EXCLUDE_DIRS for part in rel.parts):
        return False
    if ".bak" in rel.name or ".before" in rel.name:
        return False
    if rel.name.startswith("test_") and rel.parent.name == "scripts":
        return False
    suffix = rel.suffix
    if suffix in EXCLUDE_SUFFIX:
        return False
    if suffix == ".cmd":
        return rel.stem in WINDOWS_LAUNCHERS
    if suffix == ".sh":
        return rel.stem in KEEP_SH
    return True


def build(out: Path, make_zip: bool, check_only: bool) -> int:
    files = [p for p in sorted(SKILL_DIR.rglob("*"))
             if p.is_file() and wanted(p.relative_to(SKILL_DIR))]
    entries = len(files)

    print(f"轻量包文件数 {entries} 个（SkillHub 上限 {MAX_ENTRIES}）")
    print(f"  Windows 启动器 {sum(1 for p in files if p.suffix == '.cmd')} 个 / "
          f"shell 环境脚本 {sum(1 for p in files if p.suffix == '.sh')} 个")
    if entries > MAX_ENTRIES:
        print(f"❌ 超出上限 {entries - MAX_ENTRIES} 个：需要从 WINDOWS_LAUNCHERS "
              f"或文档里再砍，别指望 SkillHub 放宽。", file=sys.stderr)
        return 1
    if check_only:
        return 0

    if out.exists():
        shutil.rmtree(out)
    for src in files:
        dst = out / src.relative_to(SKILL_DIR)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 文档适配：.sh 不在包里，命令改写成 run_cad.py（三平台等价写法见 SKILL.md）
    patched = 0
    for md in out.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        new = SH_REF_RE.sub(lambda m: f"python3 scripts/run_cad.py {m.group(1)}", text)
        if new != text:
            md.write_text(new, encoding="utf-8")
            patched += 1

    # manifest 的 scripts 列必须与包内实物一致，否则安装后自检会报缺文件
    mp = out / "manifest.json"
    if mp.is_file():
        data = json.loads(mp.read_text(encoding="utf-8"))
        data["scripts"] = sorted(
            f"scripts/{x.name}" for x in (out / "scripts").iterdir() if x.is_file()
        )
        mp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")

    print(f"  文档适配 {patched} 个 .md；manifest scripts "
          f"{len(data['scripts']) if mp.is_file() else 0} 项")

    if make_zip:
        if DEFAULT_ZIP.exists():
            DEFAULT_ZIP.unlink()
        with zipfile.ZipFile(DEFAULT_ZIP, "w", zipfile.ZIP_DEFLATED) as z:
            for src in files:
                z.write(src, src.relative_to(SKILL_DIR).as_posix())
        with zipfile.ZipFile(DEFAULT_ZIP) as z:
            n = len(z.namelist())
        print(f"  zip 条目 {n} 个 -> {DEFAULT_ZIP}")
        if n > MAX_ENTRIES:
            print("❌ zip 条目超限", file=sys.stderr)
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="构建 SkillHub 轻量包（含 Windows .cmd）")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--zip", action="store_true", help="同时打 zip")
    ap.add_argument("--check-only", action="store_true", help="只算条目数")
    ns = ap.parse_args(argv)
    return build(ns.out, ns.zip, ns.check_only)


if __name__ == "__main__":
    raise SystemExit(main())
