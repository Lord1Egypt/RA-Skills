"""CLI 入口 - 命令行调用。"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from orchestrator import run as orchestrator_run


def _run_async(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as e:
        return e.value


def main():
    parser = argparse.ArgumentParser(description="本地会议纪要智能提取 Skill")
    parser.add_argument("file_path", help="会议音视频文件路径")
    parser.add_argument("--format", default="markdown", choices=["markdown", "json", "txt"], help="输出格式")
    parser.add_argument("--output-dir", default=None, help="输出目录")
    parser.add_argument("--style", default="concise", choices=["concise", "detailed", "bullet"], help="摘要风格")
    parser.add_argument("--no-mask", action="store_true", help="关闭脱敏")
    parser.add_argument("--no-diarization", action="store_true", help="关闭说话人分离")
    parser.add_argument("--speaker-count", type=int, default=0, help="说话人数量提示")
    args = parser.parse_args()

    result = _run_async(orchestrator_run(
        file_path=args.file_path,
        output_format=args.format,
        output_dir=args.output_dir,
        style=args.style,
        disable_mask=args.no_mask,
        enable_diarization=not args.no_diarization,
        speaker_count_hint=args.speaker_count,
    ))

    if result.status == "success":
        if result.data:
            if args.format == "json":
                print(json.dumps({"meta": result.meta, "warnings": result.warnings}, ensure_ascii=False, indent=2))
            else:
                print(f"处理完成！")
                print(f"议题数: {len(result.data.topics)}")
                print(f"决议数: {len(result.data.decisions)}")
                print(f"待办数: {len(result.data.action_items)}")
                if result.warnings:
                    print(f"警告: {result.warnings}")
        else:
            print(f"命中缓存: {result.meta}")
    else:
        print(f"错误 [{result.error_code}]: {result.error_message}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()