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
    python3 tools/build_skillhub_pack.py --zip-out /tmp/x.zip  # 指定 zip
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
# 保留的不是“所有 .sh”，而是下游模块或文档明确会调用的启动器。
# 七个算量模块会直接执行 cad_scan.sh / cad_statesync.sh / cad_validate.sh /
# cad_measure.sh / cad_landscape_geometry.sh / convert_dwg.sh；少一个就断链。
KEEP_SH = {
    "install_vendor", "ensure_runtime", "setup_linux", "run_preflight",
    "run_cad", "cad_scan", "cad_statesync", "cad_validate", "cad_measure",
    "cad_compare", "cad_normative", "cad_landscape_geometry", "convert_dwg",
}

# 无后缀文件一律不进轻量包：
#  - 8 个 tch_*_backend 是 Mach-O 二进制（约 10MB），SkillHub 只收文本且禁止二进制，
#    改由 GitHub Release 托管，首次运行 tch_bootstrap 按架构下载并校验 SHA256。
#  - `--help` 是历史误生成的 DXF 垃圾（无扩展名却被当文本文件收入）。
#  - `SHA256SUMS` 描述的是完整包，放进轻量包无意义且体积 200KB。
EXCLUDE_SUFFIX = {".ps1", ".pyc", ".zip", ".dxf", ".allow", ".bak", ".bat", ""}

# 轻量包不收录的用户无关文件：自测报告、纯开发构建工具、测试脚本、示例数据。
# 这些保留在 GitHub 完整包；删掉不影响端用户识图，也清掉 check_release 对
# build_skillhub_pack.py 内字符串 .py 的误报。
EXCLUDE_NAMES = {"VERIFICATION-selftest.md", "build_skillhub_pack.py"}
EXCLUDE_TOP_DIRS = {"examples"}
EXCLUDE_DIRS = {
    "vendor", ".git", "__pycache__", "outputs", "tests", "node_modules", ".github",
    "work",  # 本地备份目录（6 个 backup-* 子目录，含旧版脚本），不进包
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
    if rel.parts and rel.parts[0] in EXCLUDE_TOP_DIRS:
        return False
    if rel.name in EXCLUDE_NAMES:
        return False
    if rel.parent.name == "tools" and rel.name.startswith("test_"):
        return False
    # SkillHub 白名单校验会直接 400：不允许的扩展名 / 纯点文件。
    # .gitignore 就是被它挡回来的（「不允许的文件类型: .gitignore」），
    # 本地 check-only 看不出来，只有真上传才暴露。
    if rel.name in {
        ".gitignore", ".gitattributes", ".DS_Store",
        # 本机运行产物；空文件曾让 check_integration 的 JSON 闸门失败。
        # 自测结论写入 VERIFICATION-selftest.md，报告产物不进发布包。
        "cad-self-test-report.json", "cad-self-test-report.md",
    }:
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


def build(out: Path, make_zip: bool, check_only: bool, zip_out: Path | None = None) -> int:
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

    # _meta.json 是平台回填元数据（ownerId/publishedAt/slug/version）。
    # 本机 canonical 的 version 会滞后于 SKILL.md（平台发布后才回填），
    # 导致 check_integration 报版本不一致。轻量包内按 SKILL.md 版本对齐，
    # 只改包内副本，不回写本机 _meta.json。
    meta_path = out / "_meta.json"
    if meta_path.is_file():
        skill_md = (out / "SKILL.md").read_text(encoding="utf-8")
        m = re.search(r"(?m)^version:\s*([0-9][^\s]*)", skill_md)
        if m:
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                meta["version"] = m.group(1)
                meta_path.write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except Exception:
                pass

    # manifest 的 scripts 列必须与包内实物一致，否则安装后自检会报缺文件
    mp = out / "manifest.json"
    data: dict = {}
    if mp.is_file():
        data = json.loads(mp.read_text(encoding="utf-8"))
        data["scripts"] = sorted(
            f"scripts/{x.relative_to(out / 'scripts').as_posix()}"
            for x in (out / "scripts").rglob("*") if x.is_file()
        )
        missing = [rel for rel in data["scripts"] if not (out / rel).is_file()]
        if missing:
            print("❌ manifest scripts 指向包内不存在的文件：" + ", ".join(missing[:8]),
                  file=sys.stderr)
            return 1
        mp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")

    print(f"  文档适配 {patched} 个 .md；manifest scripts "
          f"{len(data.get('scripts', [])) if mp.is_file() else 0} 项")

    if make_zip:
        target_zip = zip_out or DEFAULT_ZIP
        target_zip.parent.mkdir(parents=True, exist_ok=True)
        if target_zip.exists():
            target_zip.unlink()
        # 必须打包 out，而不是原始 SKILL_DIR：README 的 .sh→run_cad.py 改写和
        # manifest 的 scripts 清单都发生在 out 里，打原始目录会把两者都丢回旧状态。
        out_files = [p for p in sorted(out.rglob("*")) if p.is_file()]
        with zipfile.ZipFile(target_zip, "w", zipfile.ZIP_DEFLATED) as z:
            for src in out_files:
                z.write(src, src.relative_to(out).as_posix())
        with zipfile.ZipFile(target_zip) as z:
            n = len(z.namelist())
        print(f"  zip 条目 {n} 个 -> {target_zip}")
        if n > MAX_ENTRIES:
            print("❌ zip 条目超限", file=sys.stderr)
            return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="构建 SkillHub 轻量包（含 Windows .cmd）")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--zip", action="store_true", help="同时打 zip")
    ap.add_argument("--zip-out", type=Path, default=None, help="指定 zip 输出路径")
    ap.add_argument("--check-only", action="store_true", help="只算条目数")
    ns = ap.parse_args(argv)
    return build(ns.out, ns.zip, ns.check_only, ns.zip_out)


if __name__ == "__main__":
    raise SystemExit(main())
