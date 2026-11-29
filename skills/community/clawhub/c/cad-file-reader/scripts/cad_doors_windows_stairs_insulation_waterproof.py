#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""入口：门窗/楼梯/保温/防水识图候选（转发到 cad_deep_geometry 的统一候选契约）。

为什么要有这个壳：文档、packs/*/SKILL.md、run_cad.py <子命令> 都按这个名字取入口，
而真正干活的是 cad_deep_geometry.py --pack doors_windows_stairs_insulation_waterproof。
壳只负责把 --pack 补上，其余参数原样透传。
"""
import runpy
import sys
from pathlib import Path

PACK = "doors_windows_stairs_insulation_waterproof"

sys.argv = [sys.argv[0], "--pack", PACK, *sys.argv[1:]]
runpy.run_path(str(Path(__file__).resolve().with_name("cad_deep_geometry.py")), run_name="__main__")
