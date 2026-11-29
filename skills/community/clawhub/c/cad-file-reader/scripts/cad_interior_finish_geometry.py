#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_interior_finish_geometry：精装修/室内深化识图（转发到 cad_deep_geometry 的统一候选契约）。

为什么需要这个壳：纯 Python 分发包（SkillHub 轻量包，不含 .sh/.cmd）里
`run_cad.py cad_interior_finish_geometry` 要分发到 `scripts/cad_interior_finish_geometry.py`；没有这个文件，这条命令在轻量包里
直接失效（只有 .sh 的包在 macOS/Linux 能用、Windows 与轻量包全废）。
壳只负责补 `--pack`，其余参数原样透传。
"""
import runpy
import sys
from pathlib import Path

PACK = "interior_finish"

sys.argv = [sys.argv[0], "--pack", PACK, *sys.argv[1:]]
runpy.run_path(str(Path(__file__).resolve().with_name("cad_deep_geometry.py")), run_name="__main__")
