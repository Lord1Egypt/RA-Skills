#!/usr/bin/env python3
# 微信本地管家 —— 统一启动器
# 用法：python wechat-cli.py <命令> [选项]
#   python wechat-cli.py init
#   python wechat-cli.py sessions --limit 10
#   python wechat-cli.py history "群名" --limit 20 --mask
# 依赖（click / pycryptodome / zstandard）缺失时本启动器会尝试自动 pip 安装。

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)


def _ensure_deps():
    try:
        import click  # noqa: F401
        import Crypto  # noqa: F401
        import zstandard  # noqa: F401
        return
    except ImportError:
        pass
    req = os.path.join(HERE, "requirements.txt")
    sys.stderr.write("[wechat-cli] 检测到缺少依赖，正在尝试自动安装 (click/pycryptodome/zstandard)...\n")
    try:
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", req])
        sys.stderr.write("[wechat-cli] 依赖安装完成。\n")
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(
            f"[wechat-cli] 自动安装失败：{e}\n"
            f"请手动执行：{sys.executable} -m pip install -r {req}\n"
        )
        sys.exit(1)


if __name__ == "__main__":
    _ensure_deps()
    from wechat_cli.main import cli

    cli()
