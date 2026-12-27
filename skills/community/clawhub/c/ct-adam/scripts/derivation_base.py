#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S3 派生/变换模板方法基类 — 可运行骨架。

设计来源：Phoenix TransformationBase（仅借鉴模式，不照抄代码）。
核心：固定骨架保证缺失值/类型/异常治理一致；子类只实现 compute()。
零依赖。

示例：
    class BaselineDerivation(DerivationBase):
        def compute(self, row, value):
            return value - row.get("BASE", 0)
        def get_meta(self):
            return {"name": "Change from Baseline", "category": "ADaM"}
"""
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional

MISSING = (None, "", "NA", "N/A", "NaN", "nan", ".", "null")


class DerivationError(ValueError):
    pass


class DerivationBase:
    # ---- 子类必须实现 ----
    def compute(self, row: Dict[str, Any], source_value: float) -> float:
        raise NotImplementedError

    def get_meta(self) -> Dict[str, str]:
        raise NotImplementedError

    # ---- 子类可覆盖的护栏 ----
    allow_zero: bool = True
    allow_negative: bool = True
    result_type: type = float

    def validate_custom(self, rows: List[Dict[str, Any]], source_col: str) -> None:
        """自定义预校验；失败抛 DerivationError。"""
        return None

    def prepare(self, rows: List[Dict[str, Any]]) -> None:
        """逐行计算前准备（如缓存查找表）。"""
        return None

    def complete(self, rows: List[Dict[str, Any]]) -> None:
        """收尾（保证执行，即使中途异常）。"""
        return None

    # ---- 固定骨架 ----
    def derive(self, rows: List[Dict[str, Any]], source_col: str,
               target_col: str, strict: bool = False) -> List[Dict[str, Any]]:
        """固定流程：预校验 → 准备 → 逐行变换 → 收尾。"""
        if not target_col:
            raise DerivationError("target column name is blank")
        if any(target_col in r for r in rows):
            raise DerivationError(f"column {target_col!r} already exists")
        self.validate_custom(rows, source_col)
        self.prepare(rows)
        try:
            for i, row in enumerate(rows):
                raw = row.get(source_col)
                # 统一缺失值语义
                if raw is None or (isinstance(raw, str) and raw.strip() in MISSING):
                    row[target_col] = None
                    continue
                try:
                    value = float(raw)
                except (TypeError, ValueError):
                    row[target_col] = None
                    continue
                # 值域护栏
                if (value == 0.0 and not self.allow_zero) or \
                   (value < 0.0 and not self.allow_negative):
                    row[target_col] = None
                    continue
                try:
                    result = self.compute(row, value)
                except Exception as e:
                    if strict:
                        raise DerivationError(f"row {i}: {e}") from e
                    row[target_col] = None
                    continue
                # 统一 NaN 清洗 + 类型收窄
                if result is None or (isinstance(result, float) and math.isnan(result)):
                    row[target_col] = None
                elif self.result_type is int:
                    row[target_col] = int(result)
                else:
                    row[target_col] = float(result)
        finally:
            self.complete(rows)
        return rows


__all__ = ["DerivationBase", "DerivationError", "MISSING"]
