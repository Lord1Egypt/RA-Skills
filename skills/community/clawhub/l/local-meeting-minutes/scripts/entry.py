"""Skill 入口函数 - 封装 orchestrator.run 供魔搭 Skills 中心调用。"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional

from orchestrator import run as orchestrator_run


def invoke(
    file_path: str,
    output_format: str = "markdown",
    output_dir: Optional[str] = None,
    style: str = "concise",
    disable_mask: bool = False,
    enable_diarization: bool = True,
    speaker_hints: Optional[Dict[str, str]] = None,
    speaker_count_hint: int = 0,
    content_hint: Optional[str] = None,
) -> Dict[str, Any]:
    """魔搭 Skills 中心标准入口函数。

    参数:
        file_path: 会议音视频文件路径
        output_format: 输出格式 (markdown/json/txt)
        output_dir: 输出目录，None 时返回内容字符串
        style: 摘要风格 (concise/detailed/bullet)
        disable_mask: 关闭脱敏
        enable_diarization: 启用说话人分离
        speaker_hints: 说话人姓名映射
        speaker_count_hint: 说话人数量提示
        content_hint: 内容定位提示

    返回: dict 含 status/data/meta/warnings
    """
    result = asyncio.run(orchestrator_run(
        file_path=file_path,
        output_format=output_format,
        output_dir=output_dir,
        style=style,
        disable_mask=disable_mask,
        enable_diarization=enable_diarization,
        speaker_hints=speaker_hints,
        speaker_count_hint=speaker_count_hint,
        content_hint=content_hint,
    ))
    return {
        "status": result.status,
        "task_id": result.task_id,
        "meta": result.meta,
        "warnings": result.warnings,
        "error_code": result.error_code,
        "error_message": result.error_message,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python entry.py <file_path> [--format markdown]")
        sys.exit(1)
    result = invoke(file_path=sys.argv[1])
    print(f"Status: {result['status']}")
    if result["warnings"]:
        print(f"Warnings: {result['warnings']}")