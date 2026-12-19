"""media.transcode：H.264 + AAC 转码，旋转归正、翻转、缩放与目标体积两遍编码。"""

from __future__ import annotations

import argparse
import math
import tempfile
from pathlib import Path
from typing import Any

from ..contracts import (
    abs_path,
    cleanup_temp,
    ensure_output_absent,
    replace_temp,
    success_envelope,
    temp_output_path,
)
from ..defaults import (
    TRANSCODE_AUDIO,
    TRANSCODE_AUDIO_BITRATE,
    TRANSCODE_CRF,
    TRANSCODE_FPS,
    TRANSCODE_MAX_HEIGHT,
    TRANSCODE_MIN_VIDEO_KBPS,
    TRANSCODE_PRESET,
)
from ..errors import SegError
from ..ffmpeg import run_ffmpeg
from .probe import build_probe, probe_summary
from .transcode_presets import PRESETS

_ROTATIONS = (90, 180, 270)
_FLIPS = ("h", "v", "hv")


def _parse_fps(value: str) -> float | None:
    if value == "keep":
        return None
    try:
        numeric = float(value)
    except ValueError as exc:
        raise SegError("USAGE_INVALID", f"--fps 必须是 keep 或正数：{value}", details={"value": value}) from exc
    if not math.isfinite(numeric) or numeric <= 0:
        raise SegError("USAGE_INVALID", f"--fps 必须大于 0：{value}", details={"value": value})
    return numeric


def _parse_target_size(value: float | None) -> float | None:
    if value is None:
        return None
    if not math.isfinite(value) or value <= 0:
        raise SegError("USAGE_INVALID", f"--target-size-mb 必须大于 0：{value}", details={"value": value})
    return float(value)


def _scaled_dimensions(width: int, height: int, max_height: int) -> tuple[int, int]:
    if width <= 0 or height <= 0:
        raise SegError("INPUT_INVALID", "源视频宽高无效")
    scale = min(1.0, float(max_height) / float(height))
    new_h = max(2, int(math.floor(height * scale / 2.0)) * 2)
    new_w = max(2, int(math.floor(width * scale / 2.0)) * 2)
    return new_w, new_h


def _map_ffmpeg_error(code: str, cp: Any, context: str) -> SegError:
    stderr = str(getattr(cp, "stderr", "")).strip()
    lowered = stderr.lower()
    if "unknown encoder" in lowered or "encoder not found" in lowered:
        return SegError(
            "ENCODER_MISSING",
            f"FFmpeg 缺少所需编码器（{context}）",
            hint="安装带 libx264/AAC 的 FFmpeg 构建并加入 PATH",
            details={"stderr": stderr[-1000:]},
        )
    return SegError(
        code,
        f"媒体处理失败：{context}",
        hint="检查源文件可解码、输出扩展名与音频编码兼容性",
        details={"stderr": stderr[-1000:]},
    )


def _validate_options(
    *,
    max_height: int,
    crf: int,
    preset: str,
    audio_mode: str,
    gop: int | None,
    fps_text: str,
    rotate: int | None,
    flip: str | None,
) -> float | None:
    if max_height < 2:
        raise SegError("USAGE_INVALID", "--max-height 必须大于等于 2")
    if not 0 <= crf <= 51:
        raise SegError("USAGE_INVALID", "--crf 必须在 0 到 51 之间")
    if preset not in PRESETS:
        raise SegError("USAGE_INVALID", f"不支持的 --preset：{preset}", hint=f"可选：{', '.join(PRESETS)}")
    if audio_mode not in {"aac", "copy"}:
        raise SegError("USAGE_INVALID", f"不支持的音频模式：{audio_mode}")
    if gop is not None and gop < 1:
        raise SegError("USAGE_INVALID", "--gop 必须大于等于 1")
    if rotate is not None and rotate not in _ROTATIONS:
        raise SegError("USAGE_INVALID", f"--rotate 仅支持 90/180/270：{rotate}", details={"rotate": rotate})
    if flip is not None and flip not in _FLIPS:
        raise SegError("USAGE_INVALID", f"--flip 仅支持 h/v/hv：{flip}", details={"flip": flip})
    return _parse_fps(fps_text)


def _filter_chain(rotate: int | None, flip: str | None, new_w: int, new_h: int) -> str:
    filters: list[str] = []
    if rotate == 90:
        filters.append("transpose=1")
    elif rotate == 180:
        filters.extend(["transpose=1", "transpose=1"])
    elif rotate == 270:
        filters.append("transpose=2")
    if flip in {"h", "hv"}:
        filters.append("hflip")
    if flip in {"v", "hv"}:
        filters.append("vflip")
    filters.append(f"scale={new_w}:{new_h}")
    return ",".join(filters)


def _audio_bitrate_bps(probe: dict[str, Any], audio_mode: str) -> int:
    if audio_mode == "aac":
        return TRANSCODE_AUDIO_BITRATE
    streams = probe.get("audio", {}).get("streams", [])
    raw = streams[0].get("bit_rate") if streams else None
    return int(raw) if isinstance(raw, (int, float)) and raw > 0 else TRANSCODE_AUDIO_BITRATE


def _target_video_kbps(target_mb: float, duration: float, audio_bps: int, has_audio: bool) -> int:
    total_bps = target_mb * 1024 * 1024 * 8 / duration
    video_bps = total_bps - (audio_bps if has_audio else 0)
    kbps = int(video_bps // 1000)
    if kbps < TRANSCODE_MIN_VIDEO_KBPS:
        raise SegError(
            "USAGE_INVALID",
            f"--target-size-mb 过小，扣除音频后视频码率仅 {kbps} kbps（需 >= {TRANSCODE_MIN_VIDEO_KBPS} kbps）",
            hint="调大 --target-size-mb，或缩短视频/降低音频码率后再试",
            details={"target_size_mb": target_mb, "duration": duration, "video_bitrate_kbps": kbps},
        )
    return kbps


def _common_encode_args(
    source: Path,
    *,
    filters: str,
    fps_value: float | None,
    preset: str,
    video_rate: list[str],
) -> list[str]:
    args: list[str] = [
        "-i",
        str(source.resolve()),
        "-map",
        "0:v:0",
        "-vf",
        filters,
        "-c:v",
        "libx264",
    ]
    args.extend(video_rate)
    args.extend(["-preset", preset, "-pix_fmt", "yuv420p"])
    if fps_value is not None:
        args.extend(["-r", f"{round(fps_value, 3):g}"])
    return args


def _append_audio(args: list[str], probe: dict[str, Any], audio_mode: str, warnings: list[str]) -> None:
    if probe["has_audio"]:
        args.extend(["-map", "0:a:0"])
        if audio_mode == "copy":
            args.extend(["-c:a", "copy"])
        else:
            args.extend(["-c:a", "aac", "-b:a", f"{TRANSCODE_AUDIO_BITRATE // 1000}k"])
    else:
        args.append("-an")
        warnings.append("源文件无音轨，已输出无音轨视频")


def _build_encode_args(
    source: Path,
    tmp: Path,
    probe: dict[str, Any],
    filters: str,
    *,
    fps_value: float | None,
    crf: int,
    preset: str,
    audio_mode: str,
    faststart: bool,
    gop: int | None,
    warnings: list[str],
) -> list[str]:
    args = _common_encode_args(
        source, filters=filters, fps_value=fps_value, preset=preset, video_rate=["-crf", str(crf)]
    )
    _append_audio(args, probe, audio_mode, warnings)
    if gop is not None:
        args.extend(["-g", str(gop)])
    if faststart:
        args.extend(["-movflags", "+faststart"])
    args.extend(["-y", str(tmp)])
    return args


def _run_two_pass(
    source: Path,
    tmp: Path,
    probe: dict[str, Any],
    filters: str,
    *,
    fps_value: float | None,
    preset: str,
    audio_mode: str,
    faststart: bool,
    gop: int | None,
    warnings: list[str],
    video_kbps: int,
) -> Any:
    rate = ["-b:v", f"{video_kbps}k"]
    pass_dir_ctx = tempfile.TemporaryDirectory(prefix="video-atoms-pass-")
    try:
        pass_dir = Path(pass_dir_ctx.name)
        pass1 = _common_encode_args(source, filters=filters, fps_value=fps_value, preset=preset, video_rate=rate)
        pass1.extend(["-pass", "1", "-passlogfile", "x264pass", "-an", "-f", "null", "-"])
        cp1 = run_ffmpeg(pass1, cwd=pass_dir)
        if cp1.returncode != 0:
            return cp1
        pass2 = _common_encode_args(source, filters=filters, fps_value=fps_value, preset=preset, video_rate=rate)
        pass2.extend(["-pass", "2", "-passlogfile", "x264pass"])
        _append_audio(pass2, probe, audio_mode, warnings)
        if gop is not None:
            pass2.extend(["-g", str(gop)])
        if faststart:
            pass2.extend(["-movflags", "+faststart"])
        pass2.extend(["-y", str(tmp.resolve())])
        return run_ffmpeg(pass2, cwd=pass_dir)
    finally:
        pass_dir_ctx.cleanup()


def encode_video(
    source_value: str | Path,
    out_value: str | Path,
    *,
    max_height: int,
    fps_text: str = TRANSCODE_FPS,
    crf: int = TRANSCODE_CRF,
    preset: str = TRANSCODE_PRESET,
    audio_mode: str = TRANSCODE_AUDIO,
    faststart: bool = False,
    force: bool = False,
    gop: int | None = None,
    target_size_mb: float | None = None,
    rotate: int | None = None,
    flip: str | None = None,
) -> dict[str, Any]:
    fps_value = _validate_options(
        max_height=max_height,
        crf=crf,
        preset=preset,
        audio_mode=audio_mode,
        gop=gop,
        fps_text=fps_text,
        rotate=rotate,
        flip=flip,
    )
    target_mb = _parse_target_size(target_size_mb)
    source = Path(source_value)
    out = Path(out_value)
    probe = build_probe(source)
    if probe["media_type"] != "video":
        raise SegError(
            "INPUT_INVALID",
            "仅视频文件可转码",
            hint="传入视频或代理文件",
            details={"media_type": probe["media_type"]},
        )
    ensure_output_absent(out, force)
    display_w = int(probe.get("display_width") or probe.get("width") or 0)
    display_h = int(probe.get("display_height") or probe.get("height") or 0)
    if rotate in {90, 270}:
        display_w, display_h = display_h, display_w
    new_w, new_h = _scaled_dimensions(display_w, display_h, max_height)
    filters = _filter_chain(rotate, flip, new_w, new_h)
    warnings: list[str] = []
    video_kbps: int | None = None
    if target_mb is not None:
        duration = probe.get("duration")
        if not isinstance(duration, (int, float)) or float(duration) <= 0:
            raise SegError(
                "INPUT_INVALID", "源视频缺少有效时长，无法按目标体积估算码率", details={"source": abs_path(source)}
            )
        audio_bps = _audio_bitrate_bps(probe, audio_mode)
        video_kbps = _target_video_kbps(target_mb, float(duration), audio_bps, bool(probe["has_audio"]))
    tmp = temp_output_path(out)
    try:
        if video_kbps is not None:
            cp = _run_two_pass(
                source,
                tmp,
                probe,
                filters,
                fps_value=fps_value,
                preset=preset,
                audio_mode=audio_mode,
                faststart=faststart,
                gop=gop,
                warnings=warnings,
                video_kbps=video_kbps,
            )
        else:
            args = _build_encode_args(
                source,
                tmp,
                probe,
                filters,
                fps_value=fps_value,
                crf=crf,
                preset=preset,
                audio_mode=audio_mode,
                faststart=faststart,
                gop=gop,
                warnings=warnings,
            )
            cp = run_ffmpeg(args)
        if cp.returncode != 0 or not tmp.exists():
            raise _map_ffmpeg_error("INPUT_INVALID", cp, "转码")
        out_probe = build_probe(tmp)
        replace_temp(tmp, out)
    finally:
        cleanup_temp(tmp)
    out_probe["source"] = abs_path(out)
    summary = {
        "probe": probe_summary(out_probe),
        "scale": {"width": new_w, "height": new_h},
        "fps": "keep" if fps_value is None else round(fps_value, 3),
        "crf": None if target_mb is not None else crf,
        "preset": preset,
        "audio": audio_mode if probe["has_audio"] else "none",
        "rotate": rotate,
        "flip": flip,
        "target_size_mb": target_mb,
        "video_bitrate_kbps": video_kbps,
    }
    return success_envelope(out=abs_path(out), summary=summary, warnings=warnings)


def add_parser(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    parser = subparsers.add_parser("transcode", help="转码为 H.264 + AAC mp4（可限体积/旋转/翻转）")
    parser.add_argument("source", help="视频文件路径")
    parser.add_argument("--out", required=True, help="输出 mp4 路径")
    parser.add_argument("--max-height", type=int, default=TRANSCODE_MAX_HEIGHT, help="最大显示高度")
    parser.add_argument("--fps", default=TRANSCODE_FPS, help="keep 或正数输出帧率")
    parser.add_argument("--crf", type=int, default=TRANSCODE_CRF, help="x264 CRF（0-51；指定 --target-size-mb 时忽略）")
    parser.add_argument("--preset", default=TRANSCODE_PRESET, choices=list(PRESETS), help="x264 preset")
    parser.add_argument("--audio", default=TRANSCODE_AUDIO, choices=["aac", "copy"], help="音频处理方式")
    parser.add_argument(
        "--target-size-mb",
        type=float,
        default=None,
        help="目标文件体积 MB（1 MB=1024×1024 字节；两遍编码，优先于 --crf）",
    )
    parser.add_argument("--rotate", type=int, choices=list(_ROTATIONS), default=None, help="顺时针旋转 90/180/270 度")
    parser.add_argument("--flip", choices=list(_FLIPS), default=None, help="翻转：h 水平 / v 垂直 / hv 同时")
    parser.add_argument("--faststart", action="store_true", help="写出 moov faststart")
    parser.add_argument("--force", action="store_true", help="覆盖已有输出")
    parser.add_argument("--config", default=None, help="配置覆盖 JSON 路径")
    parser.set_defaults(handler=run)


def run(args: argparse.Namespace) -> dict[str, Any]:
    return encode_video(
        args.source,
        args.out,
        max_height=args.max_height,
        fps_text=args.fps,
        crf=args.crf,
        preset=args.preset,
        audio_mode=args.audio,
        faststart=args.faststart,
        force=args.force,
        target_size_mb=args.target_size_mb,
        rotate=args.rotate,
        flip=args.flip,
    )
