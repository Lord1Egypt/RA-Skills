#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
旧项目残留物安全归档脚本

策略：
1. 纯缓存（__pycache__ / .pytest_cache / *.pyc）→ 直接删除（无归档价值）
2. 调试脚本（cdp_/pw_/chrome_/edge_ 等浏览器自动化调试脚本）→ 归档到 _archive/debug-scripts/
3. 调试产物（pw_/edit_/frame_ 等截图与 HTML）→ 归档到 _archive/debug-artifacts/
4. 运行时数据（task_store.db / audit.jsonl）→ 归档到 _archive/runtime-data/
5. 根目录临时调试脚本（_check_auto.py / _get_skills_page.py / _submit_article.py）→ 归档到 _archive/debug-scripts/

用法：
    python scripts/archive_residuals.py          # 实际执行
    python scripts/archive_residuals.py --dry-run # 只打印不执行
"""

from __future__ import annotations
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARCHIVE = ROOT / "_archive"

# === 1. 直接删除：纯缓存 ===
DELETE_DIRS = [
    "scripts/__pycache__",
    "tests/__pycache__",
    ".pytest_cache",
    ".codeartsdoer",   # IDE 缓存（可能不存在）
    ".idea",
    ".vscode",
]
DELETE_FILES = [
    ".merkle-snapshot.json",
]

# === 2. 归档：调试脚本 → _archive/debug-scripts/ ===
DEBUG_SCRIPTS = [
    # 根目录临时调试脚本
    "_check_auto.py",
    "_get_skills_page.py",
    "_submit_article.py",
    # scripts/ 下的浏览器自动化调试脚本
    "scripts/auto_fill.js",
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
]

# === 3. 归档：调试产物 → _archive/debug-artifacts/ ===
DEBUG_ARTIFACTS = [
    # reports/ 下的调试截图与 HTML
    "reports/pw_edit_filled.png",
    "reports/pw_edit_headless.png",
    "reports/pw_edit_page.png",
    "reports/pw_edit_page_15s.png",
    "reports/pw_edit_page_5s.png",
    "reports/pw_edit_persistent_headless.png",
    "reports/pw_gui_test.png",
    "reports/pw_homepage_headless.png",
    "reports/pw_edit_info.json",
    "reports/pw_page_info.json",
    "reports/edit_after_login.png",
    "reports/edit_filled.png",
    "reports/edit_body.html",
    "reports/edit_page.html",
    "reports/edit_page_elements.json",
    "reports/editor_elements.json",
    "reports/frame_0.html",
    "reports/frame_1.html",
    "reports/ms_auth_state.json",
    "reports/api_requests.json",
    "reports/real_asr_results.json",
    "reports/pytest_output.txt",
    "reports/deep_elements.json",
    "reports/login_page.png",
    "reports/modelscope_home.png",
]

# === 4. 归档：运行时数据 → _archive/runtime-data/ ===
RUNTIME_DATA = [
    "data/task_store.db",
    "data/audit.jsonl",
]


def delete_path(path: Path, dry_run: bool) -> bool:
    """删除文件或目录"""
    if not path.exists():
        return False
    if dry_run:
        print(f"  [DRY-DEL] {path.relative_to(ROOT)}")
        return True
    try:
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        print(f"  [DEL]     {path.relative_to(ROOT)}")
        return True
    except Exception as e:
        print(f"  [FAIL]    {path.relative_to(ROOT)} -> {e}")
        return False


def archive_path(src: Path, dst_dir: Path, dry_run: bool) -> bool:
    """把 src 移动到 dst_dir/src.name"""
    if not src.exists():
        return False
    rel = src.relative_to(ROOT)
    dst = dst_dir / src.name
    if dry_run:
        print(f"  [DRY-MV]  {rel} -> {dst.relative_to(ROOT)}")
        return True
    try:
        dst_dir.mkdir(parents=True, exist_ok=True)
        # 如果目标已存在，加 .1 .2 后缀
        if dst.exists():
            i = 1
            while True:
                cand = dst.with_name(f"{dst.stem}.{i}{dst.suffix}")
                if not cand.exists():
                    dst = cand
                    break
                i += 1
        shutil.move(str(src), str(dst))
        print(f"  [MV]      {rel} -> {dst.relative_to(ROOT)}")
        return True
    except Exception as e:
        print(f"  [FAIL]    {rel} -> {e}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="旧项目残留物安全归档")
    parser.add_argument("--dry-run", action="store_true", help="只打印不执行")
    args = parser.parse_args()

    print(f"[INFO] 项目根目录: {ROOT}")
    print(f"[INFO] 归档目录:   {ARCHIVE}")
    print()

    # === 统计 ===
    del_count = 0
    arch_count = 0

    # 1. 删除纯缓存
    print("[1/4] 删除纯缓存（无归档价值）...")
    for d in DELETE_DIRS:
        if delete_path(ROOT / d, args.dry_run):
            del_count += 1
    for f in DELETE_FILES:
        if delete_path(ROOT / f, args.dry_run):
            del_count += 1
    print()

    # 2. 归档调试脚本
    print("[2/4] 归档调试脚本 -> _archive/debug-scripts/...")
    debug_scripts_dir = ARCHIVE / "debug-scripts"
    for f in DEBUG_SCRIPTS:
        if archive_path(ROOT / f, debug_scripts_dir, args.dry_run):
            arch_count += 1
    print()

    # 3. 归档调试产物
    print("[3/4] 归档调试产物 -> _archive/debug-artifacts/...")
    debug_artifacts_dir = ARCHIVE / "debug-artifacts"
    for f in DEBUG_ARTIFACTS:
        if archive_path(ROOT / f, debug_artifacts_dir, args.dry_run):
            arch_count += 1
    print()

    # 4. 归档运行时数据
    print("[4/4] 归档运行时数据 -> _archive/runtime-data/...")
    runtime_dir = ARCHIVE / "runtime-data"
    for f in RUNTIME_DATA:
        if archive_path(ROOT / f, runtime_dir, args.dry_run):
            arch_count += 1
    print()

    # 清理空目录（data/ 如果空了就保留，不删；scripts/tests 的 __pycache__ 已删）
    print("[INFO] 检查空目录...")
    for d in ["data"]:
        p = ROOT / d
        if p.exists() and p.is_dir() and not any(p.iterdir()):
            print(f"  [INFO] {d}/ 目录为空，保留（运行时会自动重建）")

    print()
    print("=" * 50)
    print(f"[OK] 归档完成")
    print(f"  删除缓存项: {del_count}")
    print(f"  归档项:     {arch_count}")
    print(f"  归档目录:   {ARCHIVE}")
    if args.dry_run:
        print()
        print("[DRY RUN] 未实际执行，去掉 --dry-run 参数以实际执行")
    return 0


if __name__ == "__main__":
    sys.exit(main())
