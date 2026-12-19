"""media.proxy：快速低码率代理文件（540p、GOP 6、CRF 28 默认）。"""

from __future__ import annotations

import argparse
from typing import Any

from ..defaults import PROXY_CRF, PROXY_GOP, PROXY_HEIGHT
from .transcode import encode_video


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("proxy", help="生成低码率代理视频")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出 mp4 路径")
    parser.add_argument("--height", type=int, default=PROXY_HEIGHT, help="最大高度（默认 540）")
    parser.add_argument("--gop", type=int, default=PROXY_GOP, help="关键帧间隔（默认 6）")
    parser.add_argument("--crf", type=int, default=PROXY_CRF, help="x264 CRF（默认 28）")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return encode_video(
        args.source,
        args.out,
        max_height=args.height,
        fps_text="keep",
        crf=args.crf,
        preset="medium",
        audio_mode="aac",
        faststart=True,
        force=args.force,
        gop=args.gop,
    )
