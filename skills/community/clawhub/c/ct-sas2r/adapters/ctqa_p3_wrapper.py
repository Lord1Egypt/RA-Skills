#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P3 提示词保真度 —— ct-sas2r 出站 payload 构造入口。

被 ct-base P3 套件加载（prompt.build_payload），把采样 env 构造成六字段出站信封。
深拷贝保护确保 P3-04（调用方 env 污染）不误报；build_envelope 只读 params。

单一真源：信封结构取自 adapters/coze_client.py::build_envelope（§4.2 六字段），
本 wrapper 只做 env -> 参数的适配，不复制信封逻辑。
"""
from __future__ import annotations

import copy
import os
import sys

_ADAPTERS_DIR = os.path.dirname(os.path.abspath(__file__))
if _ADAPTERS_DIR not in sys.path:
    sys.path.insert(0, _ADAPTERS_DIR)

from coze_client import build_envelope  # type: ignore[import-untyped]


def build_payload(env: dict, **kwargs) -> dict:
    """从采样 env 构造出站 payload。

    env 字段：action / params / mode / entry_point。
    深拷贝 env（P3-04 防护），build_envelope 对 params 只读。
    """
    e = copy.deepcopy(env or {})
    return build_envelope(
        action=e.get("action", "plan"),
        params=e.get("params") or {},
        mode=e.get("mode", "run"),
        entry_point=e.get("entry_point", "ctqa"),
    )
