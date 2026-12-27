#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建变体开关：同一套源码产出「体检+验收」与「体检+自愈」两个独立版本。

运行源码时默认 VARIANT=all（三项全开）；打包时通过 PyInstaller 运行时钩子
设置 PAN_DL_VARIANT 为 audit 或 heal，从而只启用对应的一组卖点功能。
"""

import os

VARIANT = (os.environ.get("PAN_DL_VARIANT") or "all").strip().lower()

ENABLE_PRECHECK = True
ENABLE_REPORT = VARIANT in ("all", "audit")
ENABLE_HEAL = VARIANT in ("all", "heal")

VARIANT_TAG = {
    "audit": "体检验收版",
    "heal": "体检自愈版",
}.get(VARIANT, "")
