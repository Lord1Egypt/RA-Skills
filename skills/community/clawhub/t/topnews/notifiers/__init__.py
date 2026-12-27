# -*- coding: utf-8 -*-
"""推送模块：控制台输出 + 文件存档。"""
from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

# 技能根目录 = 本文件所在包的上一级
SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS_DIR = os.path.join(SKILL_ROOT, "reports")


class BaseNotifier:
    async def send(self, report: str) -> None:
        raise NotImplementedError


class ConsoleNotifier(BaseNotifier):
    """输出到控制台（stdout）。"""

    async def send(self, report: str) -> None:
        print(report)


class FileNotifier(BaseNotifier):
    """存档到 reports/YYYY-MM-DD_<label>_brief.txt。"""

    def __init__(self, label: str = "pre_market", reports_dir: Optional[str] = None, ext: str = "txt"):
        self.label = label
        self.reports_dir = reports_dir or REPORTS_DIR
        # Markdown 版存档为 .md，纯文本兼容版沿用 .txt；非法后缀回退 txt
        self.ext = "md" if str(ext).lower().lstrip(".") == "md" else "txt"

    async def send(self, report: str) -> str:
        # 存档为非关键副作用：只读目录/磁盘满等失败不应拖垮已生成的简报
        try:
            os.makedirs(self.reports_dir, exist_ok=True)
            filename = f"{datetime.now().strftime('%Y-%m-%d')}_{self.label}_brief.{self.ext}"
            path = os.path.join(self.reports_dir, filename)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(report)
            logger.info("简报已存档: %s", path)
            return path
        except OSError as exc:  # noqa: BLE001
            logger.warning("简报存档失败（不影响简报输出）: %s", exc)
            return ""


__all__ = ["BaseNotifier", "ConsoleNotifier", "FileNotifier", "REPORTS_DIR"]
