#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""依赖/能力自检：一条命令看到哪些功能可用、哪些因缺依赖降级为复核。

跨平台实现（原 deps_check.sh 的等价物）。相比 doctor.py 它只回答“装没装”这一件事，
不做修复建议，适合在脚本/CI 里当门禁用（退出码 0 = 主链路可用）。

用法：python deps_check.py [--minimal]
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPTS_DIR.parent
VENDOR = SKILL_DIR / "vendor"

# (显示名, vendor 内的存在标记, 用于“实际能否 import”的模块名, 说明)
ITEMS = [
    ("ezdwg", VENDOR / "ezdwg", "ezdwg", "DWG 直读"),
    ("ezdxf", VENDOR / "ezdxf" / "__init__.py", "ezdxf", "DXF 解析主体"),
    ("fontTools", VENDOR / "fontTools" / "__init__.py", "fontTools", "文字宽度与单行文字排版"),
    ("typing_extensions", VENDOR / "typing_extensions.py", "typing_extensions", "ezdxf 硬依赖"),
    ("numpy", VENDOR / "numpy", "numpy", "梁线几何估算（缺了只降级，不阻断）"),
]


def _has(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    minimal = "--minimal" in argv

    # 与 run_cad.py / pyboot 保持一致：先把 vendor 挂到 sys.path，
    # 否则裸跑本脚本时 ezdwg 等“只放在 vendor 里”的包会被误判成缺失。
    if VENDOR.is_dir() and str(VENDOR) not in sys.path:
        sys.path.insert(0, str(VENDOR))

    print(f"python: {sys.version.split()[0]}  ({sys.executable})")
    print(f"vendor: {VENDOR}")

    # 两个维度分开看，避免把“vendor 没装全但系统里有”误报成不可用：
    #   bundled = 打进 vendor（离线自包含）；importable = 当前解释器真能 import。
    vendor_gap: list[str] = []
    import_gap: list[str] = []
    print(f"\n{'包':<18}{'vendor':<9}{'可导入':<9}说明")
    for label, marker, module, note in ITEMS:
        bundled = marker.exists()
        usable = _has(module)
        if not bundled:
            vendor_gap.append(label)
        if not usable:
            import_gap.append(label)
        print(f"{label:<18}{'ok' if bundled else '缺':<9}{'ok' if usable else '缺':<9}{note}")

    hard_gap = [m for m in import_gap if m != "numpy"]
    if minimal:
        state = "full" if (not vendor_gap and not import_gap) else (
            "usable" if not hard_gap else "partial"
        )
        print(f"\ndeps: {state}")
        return 0 if not hard_gap else 1

    if hard_gap:
        print(f"\n❌ 无法 import：{', '.join(hard_gap)} —— DXF/DWG 主链路不可用。")
    elif vendor_gap:
        print(f"\n✅ 主链路可用（当前解释器能 import），但 vendor 缺 {', '.join(vendor_gap)}：")
        print("   换台机器/断网时不会自动补齐，需要离线自包含请执行下面的命令。")
    else:
        print("\n✅ 全部就绪：vendor 自包含，无需外部安装。")

    if vendor_gap or hard_gap:
        print("\n补齐 vendor：")
        if sys.platform == "win32":
            print("  powershell -ExecutionPolicy Bypass -File scripts\\setup_windows.ps1")
            print("  或 scripts\\install_vendor.cmd")
        else:
            print("  bash scripts/install_vendor.sh")
    return 0 if not hard_gap else 1


if __name__ == "__main__":
    raise SystemExit(main())
