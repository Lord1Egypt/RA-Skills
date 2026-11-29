#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""入口：防火/无障碍/绿建节能识图候选（转发到 cad_deep_geometry 的统一候选契约）。

为什么要有这个壳：文档、packs/*/SKILL.md、run_cad.py <子命令> 都按这个名字取入口，
而真正干活的是 cad_deep_geometry.py --pack fire_prevention_accessibility_green_energy。
壳只负责把 --pack 补上，其余参数原样透传。
"""
import runpy
import sys
from pathlib import Path

PACK = "fire_prevention_accessibility_green_energy"

sys.argv = [sys.argv[0], "--pack", PACK, *sys.argv[1:]]
runpy.run_path(str(Path(__file__).resolve().with_name("cad_deep_geometry.py")), run_name="__main__")
