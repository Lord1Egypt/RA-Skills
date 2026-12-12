#!/usr/bin/env python3
"""epub_forge 便捷入口：python epub_tool.py <子命令> ...

子命令：inspect / split / rearrange / export / reorder / toc / doctor
等价于在 lib/ 目录下执行 python -m epub_forge
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from epub_forge.cli import main
except ModuleNotFoundError as e:  # 依赖缺失时给出可执行的修复命令
    sys.stderr.write(f"缺少依赖: {e.name}。请先执行：\n"
                     f"  python3 -m pip install beautifulsoup4 pyyaml lxml\n"
                     f"（lxml 可选，未安装会自动回退标准库解析器）\n")
    raise SystemExit(3)

if __name__ == "__main__":
    raise SystemExit(main())
