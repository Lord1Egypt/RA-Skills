#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 quark_gui.py 打包成单文件 exe：双击即用，无需 Python 或 bat。"""

import argparse
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def build_crc_dll():
    """仅在 DLL 缺失或 C 源码更新时重编译；否则复用仓库内 DLL，避免打包产生无意义二进制改动。"""
    dll = os.path.join(HERE, "crc64_fast.dll")
    src = os.path.join(HERE, "crc64_fast.c")
    if os.path.exists(dll) and os.path.exists(src) and os.path.getmtime(dll) >= os.path.getmtime(src):
        return dll
    candidates = ["gcc"]
    for base in (r"C:\Qt\Tools\mingw1310_64\bin", r"C:\mingw64\bin", r"C:\msys64\mingw64\bin"):
        candidates.append(os.path.join(base, "gcc.exe"))
    for cc in candidates:
        try:
            r = subprocess.run([cc, "-O2", "-shared", "-static-libgcc", "-o", dll, src],
                               cwd=HERE, shell=False, capture_output=True)
            if r.returncode == 0 and os.path.exists(dll):
                return dll
        except Exception:
            continue
    return dll if os.path.exists(dll) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build single-file exe for a specific feature variant")
    ap.add_argument("--variant", choices=("audit", "heal", "all"), default="all",
                    help="audit = preflight + verification report; heal = preflight + risk wizard")
    ap.add_argument("--name", default="网盘直链下载器", help="Output exe name")
    a = ap.parse_args(argv)
    dll = build_crc_dll()
    hook = os.path.join(HERE, "_build", f"variant_hook_{a.variant}.py")
    os.makedirs(os.path.dirname(hook), exist_ok=True)
    with open(hook, "w", encoding="utf-8") as f:
        f.write('import os\nos.environ["PAN_DL_VARIANT"] = "' + a.variant + '"\n')
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--onefile", "--noconsole", "--clean",
        "--name", a.name,
        "--runtime-hook", hook,
        "--hidden-import", "requests",
        "--hidden-import", "i18n",
        "--hidden-import", "share_utils",
        "--hidden-import", "crc64_utils",
        "--hidden-import", "notify_utils",
        "--hidden-import", "baidu_login",
        "--hidden-import", "variant",
        "--hidden-import", "precheck",
        "--hidden-import", "verify_report",
        "--hidden-import", "url_guard",
        "--exclude-module", "cryptography",
        "--exclude-module", "setuptools",
        "--exclude-module", "wheel",
        "--exclude-module", "pytest",
        "--distpath", HERE,
        "--workpath", os.path.join(HERE, "_build"),
        "--specpath", os.path.join(HERE, "_build"),
        os.path.join(HERE, "quark_gui.py"),
    ]
    if dll:
        cmd += ["--add-binary", dll + ";."]
    # 固定参数列表 + shell=False，不接受任何外部输入，避免命令注入
    return subprocess.run(cmd, cwd=HERE, shell=False, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
