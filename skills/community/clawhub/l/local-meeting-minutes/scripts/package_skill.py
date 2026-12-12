#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Skills 中心上传打包脚本

功能：
1. 自动清理 __pycache__ / *.pyc / 运行时数据 / 调试截图
2. 按 UPLOAD_CHECKLIST.md 的排除清单过滤
3. 生成 dist/local-meeting-minutes-1.0.0.zip

用法：
    python scripts/package_skill.py
    python scripts/package_skill.py --output dist/custom.zip
"""

from __future__ import annotations
import argparse
import fnmatch
import os
import sys
import zipfile
from pathlib import Path

# 项目根目录（本脚本在 scripts/ 下，根目录是上一级）
ROOT = Path(__file__).resolve().parent.parent
VERSION = "1.0.0"
DEFAULT_OUTPUT = ROOT / "dist" / f"local-meeting-minutes-{VERSION}.zip"

# === 排除规则（与 UPLOAD_CHECKLIST.md 保持一致）===
EXCLUDE_DIRS = {
    # Python 缓存
    "__pycache__",
    ".pytest_cache",
    # 模型权重（用户自行下载）
    "models",
    # 运行时数据
    "data",
    # IDE 缓存
    ".codeartsdoer",
    ".idea",
    ".vscode",
    # 构建产物
    "dist",
    "build",
    ".eggs",
    "*.egg-info",
    # Git
    ".git",
    ".github",
    # 归档目录（历史残留物，不参与打包）
    "_archive",
}

EXCLUDE_FILES_PATTERNS = [
    # 字节码
    "*.pyc",
    "*.pyo",
    "*.pyd",
    # 调试截图（非证据物）
    "pw_*.png",
    "pw_*.json",
    "cdp_*.png",
    "edit_*.png",
    "edit_*.html",
    "frame_*.html",
    "ms_auth_state.json",
    "api_requests.json",
    "real_asr_results.json",
    "pytest_output.txt",
    "ms_auth_state.json",
    # 调试脚本（不影响 Skill 主体）
    # 注意：保留 cdp_*.py 之外的核心调试脚本可选项，这里默认排除
    "auto_fill.js",
    "_check_auto.py",
    "_get_skills_page.py",
    "_submit_article.py",
    # 系统文件
    ".DS_Store",
    "Thumbs.db",
    "*.swp",
    "*.swo",
    # 索引快照
    ".merkle-snapshot.json",
]

# 额外排除指定路径（精确匹配，相对 ROOT）
EXCLUDE_PATHS = {
    # 调试脚本目录
    "scripts/cdp_auto_submit.py",
    "scripts/cdp_check_status.py",
    "scripts/cdp_copy_cookies.py",
    "scripts/cdp_edge.py",
    "scripts/cdp_fresh_profile.py",
    "scripts/cdp_launch.py",
    "scripts/cdp_launch_diag.py",
    "scripts/cdp_submit_article.py",
    "scripts/cdp_submit_final.py",
    "scripts/check_cdp.py",
    "scripts/chrome_cdp_final.py",
    "scripts/chrome_launch_submit.py",
    "scripts/chrome_persistent.py",
    "scripts/edge_cdp_submit.py",
    "scripts/extract_cookies.py",
    "scripts/launch_chrome_cdp.py",
    "scripts/pw_alipay_login.py",
    "scripts/pw_analyze_edit.py",
    "scripts/pw_check_body.py",
    "scripts/pw_deep_inspect.py",
    "scripts/pw_final_submit.py",
    "scripts/pw_find_edit.py",
    "scripts/pw_find_entry.py",
    "scripts/pw_find_submit.py",
    "scripts/pw_gui_test.py",
    "scripts/pw_headless_check.py",
    "scripts/pw_interactive_submit.py",
    "scripts/pw_intercept_api.py",
    "scripts/pw_persistent_headless.py",
    "scripts/pw_same_session.py",
    "scripts/pw_stealth_final.py",
    "scripts/pw_stealth_submit.py",
    "scripts/pw_submit.py",
    "scripts/quick_submit.py",
    "scripts/real_asr_demo.py",
    "scripts/search_api.py",
    "scripts/search_api2.py",
    "scripts/search_api3.py",
    # 运行时数据
    "data/task_store.db",
    "data/audit.jsonl",
}

# 根目录允许保留的 .md 文件白名单（官方规范：根目录必须且仅可包含 1 个 SKILL.md）
ROOT_KEEP_MD = {"SKILL.md"}

# 二进制文件扩展名黑名单（魔搭 Skills 中心规范：只允许纯文本文件）
# 来源：https://cloud.tencent.com/document/product/1759/134602
BINARY_EXTS = {
    # 可执行文件
    ".exe", ".dll", ".so", ".dylib", ".bin", ".obj",
    # 图片/媒体文件
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp", ".ico", ".tiff",
    ".mp3", ".wav", ".m4a", ".flac", ".aac", ".ogg",
    ".mp4", ".avi", ".mov", ".mkv", ".webm",
    ".svg",  # SVG 视为图片类
    # 压缩/归档文件
    ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar",
    # 文档二进制
    ".pdf", ".docx", ".xlsx", ".pptx", ".doc", ".xls", ".ppt",
    # 其他
    ".whl", ".egg", ".pyc", ".pyo", ".pyd",
    ".db", ".sqlite", ".sqlite3", ".jsonl",  # 运行时数据
}


def should_exclude(rel_path: Path) -> bool:
    """判断相对路径是否应被排除"""
    rel_str = rel_path.as_posix()

    # 1. 精确路径匹配
    if rel_str in EXCLUDE_PATHS:
        return True

    # 2. 任一目录段命中排除目录
    for part in rel_path.parts:
        for pat in EXCLUDE_DIRS:
            if fnmatch.fnmatch(part, pat):
                return True

    # 3. 文件名模式匹配
    fname = rel_path.name
    for pat in EXCLUDE_FILES_PATTERNS:
        if fnmatch.fnmatch(fname, pat):
            return True

    # 4. 二进制文件扩展名黑名单（魔搭 Skills 中心规范）
    if rel_path.suffix.lower() in BINARY_EXTS:
        return True

    return False


def collect_files() -> list[Path]:
    """收集所有需要打包的文件"""
    included: list[Path] = []
    excluded: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(ROOT):
        # 原地修改 dirnames 实现 prune
        dirnames[:] = [d for d in dirnames if not any(
            fnmatch.fnmatch(d, pat) for pat in EXCLUDE_DIRS
        )]

        for fname in filenames:
            abs_path = Path(dirpath) / fname
            rel_path = abs_path.relative_to(ROOT)
            if should_exclude(rel_path):
                excluded.append(rel_path)
            else:
                included.append(rel_path)

    return included, excluded


def make_zip(output: Path, included: list[Path], flatten_root_md: bool = False) -> tuple[int, int]:
    """生成 zip 文件

    Args:
        output: 输出 zip 路径
        included: 待打包的相对路径列表
        flatten_root_md: 是否把根级非 SKILL.md/README.md 的 .md 文件移到 docs/_meta/ 下
    """
    output.parent.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    file_count = 0
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel in sorted(included):
            abs_path = ROOT / rel
            arc_rel = rel  # arcname 中的相对路径
            # 可选：把根级非保留 .md 移到 docs/_meta/
            if flatten_root_md and len(rel.parts) == 1 and rel.suffix == ".md":
                if rel.name not in ROOT_KEEP_MD:
                    arc_rel = Path("docs") / "_meta" / rel.name
            arcname = f"local-meeting-minutes/{arc_rel.as_posix()}"
            zf.write(abs_path, arcname=arcname)
            total_bytes += abs_path.stat().st_size
            file_count += 1
    return file_count, total_bytes


def fmt_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def main() -> int:
    parser = argparse.ArgumentParser(description="打包 Skills 中心上传 zip")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help=f"输出 zip 路径（默认：{DEFAULT_OUTPUT}）")
    parser.add_argument("--dry-run", action="store_true",
                        help="只列出文件，不实际打包")
    parser.add_argument("--show-excluded", action="store_true",
                        help="显示被排除的文件列表")
    parser.add_argument("--flatten-root-md", action="store_true",
                        help="把根级非 SKILL.md/README.md 的 .md 文件移到 docs/_meta/ 下（符合魔搭 Skills 中心规范）")
    args = parser.parse_args()

    print(f"[INFO] 项目根目录: {ROOT}")
    print(f"[INFO] 输出路径:   {args.output}")
    if args.flatten_root_md:
        print(f"[INFO] 模式:       flatten-root-md（根目录仅保留 SKILL.md，其他 .md 移到 docs/_meta/）")
    print()

    included, excluded = collect_files()

    print(f"[INFO] 待打包文件数: {len(included)}")
    print(f"[INFO] 已排除文件数: {len(excluded)}")
    print()

    if args.show_excluded:
        print("[EXCLUDED FILES]")
        for p in sorted(excluded):
            print(f"  - {p.as_posix()}")
        print()

    # 显示根目录文件清单（便于核对）
    root_files = [p for p in included if len(p.parts) == 1]
    print(f"[ROOT FILES] 根目录文件数: {len(root_files)}")
    for p in sorted(root_files):
        if args.flatten_root_md and p.name not in ROOT_KEEP_MD and p.suffix == ".md":
            tag = f" [→docs/_meta/{p.name}]"
        else:
            tag = " [保留]"
        print(f"  {p.name}{tag}")
    print()

    if args.dry_run:
        print("[DRY RUN] 不实际打包。前 20 个待打包文件：")
        for p in sorted(included)[:20]:
            print(f"  + {p.as_posix()}")
        if len(included) > 20:
            print(f"  ... 共 {len(included)} 个文件")
        return 0

    print("[INFO] 正在压缩...")
    file_count, total_bytes = make_zip(args.output, included, flatten_root_md=args.flatten_root_md)
    zip_size = args.output.stat().st_size

    print()
    print("[OK] 打包完成")
    print(f"  文件数:    {file_count}")
    print(f"  原始大小:  {fmt_size(total_bytes)}")
    print(f"  压缩大小:  {fmt_size(zip_size)}")
    print(f"  压缩率:    {(1 - zip_size / total_bytes) * 100:.1f}%")
    print(f"  输出路径:  {args.output}")
    print()
    print("[NEXT] 上传步骤：")
    print(f"  1. 访问 https://www.modelscope.cn/skills")
    print(f"  2. 上传 {args.output.name}")
    print(f"  3. 添加标签「AI PC」")
    print(f"  4. License 选 Apache-2.0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
