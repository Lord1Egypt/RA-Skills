from __future__ import annotations

import argparse
import sys

from browser_capture import capture_author, capture_video
from common import ToolError, load_config
from reporting import render_report, scaffold_report
from transcription import transcribe_media
from visuals import extract_frames

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Public interview/video transcript preparation tools."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    author = subparsers.add_parser(
        "author", help="List works exposed on a public creator profile."
    )
    author.add_argument("--url", required=True, help="Public douyin.com/user/... URL.")
    author.add_argument("--config", required=True, help="Path to config.json.")

    fetch = subparsers.add_parser(
        "fetch", help="Capture public page evidence and public media for one video."
    )
    fetch.add_argument("--url", required=True, help="Public video URL.")
    fetch.add_argument("--config", required=True, help="Path to config.json.")

    transcribe = subparsers.add_parser(
        "transcribe", help="Run local ASR and preserve segment and word timestamps."
    )
    transcribe.add_argument("--media", required=True, help="Audio or video file.")
    transcribe.add_argument("--out", required=True, help="Evidence output directory.")
    transcribe.add_argument("--config", required=True, help="Path to config.json.")
    transcribe.add_argument(
        "--language",
        default=None,
        help="ISO language code; omit to use asr.language from config.",
    )

    frames = subparsers.add_parser(
        "frames", help="Extract one-second stills and contact sheets."
    )
    frames.add_argument("--media", required=True, help="Video file.")
    frames.add_argument("--out", required=True, help="Evidence output directory.")
    frames.add_argument("--config", required=True, help="Path to config.json.")

    scaffold = subparsers.add_parser(
        "scaffold", help="Create an editable report.json from ASR and metadata."
    )
    scaffold.add_argument("--video-dir", required=True, help="Per-video folder.")
    scaffold.add_argument("--config", required=True, help="Path to config.json.")
    scaffold.add_argument(
        "--force", action="store_true", help="Overwrite an existing report.json."
    )

    render = subparsers.add_parser(
        "render", help="Validate report.json and write the two Markdown deliverables."
    )
    render.add_argument("--report", required=True, help="Path to report.json.")
    render.add_argument("--config", required=True, help="Path to config.json.")

    return parser


def _run(args: argparse.Namespace) -> int:
    config, _ = load_config(args.config)
    if args.command == "author":
        result = capture_author(args.url, config)
        print(f"OUTPUT={result}")
    elif args.command == "fetch":
        result = capture_video(args.url, config)
        print(f"OUTPUT={result}")
    elif args.command == "transcribe":
        json_path, text_path = transcribe_media(
            args.media, args.out, config, language_override=args.language
        )
        print(f"OUTPUT={json_path}")
        print(f"OUTPUT={text_path}")
    elif args.command == "frames":
        frames_dir, sheets_dir = extract_frames(args.media, args.out, config)
        print(f"OUTPUT={frames_dir}")
        print(f"OUTPUT={sheets_dir}")
    elif args.command == "scaffold":
        result = scaffold_report(args.video_dir, config, force=args.force)
        print(f"OUTPUT={result}")
    elif args.command == "render":
        transcript_path, summary_path = render_report(args.report, config)
        print(f"OUTPUT={transcript_path}")
        print(f"OUTPUT={summary_path}")
    else:
        raise ToolError(f"Unknown command: {args.command}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except ToolError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("ERROR: interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
