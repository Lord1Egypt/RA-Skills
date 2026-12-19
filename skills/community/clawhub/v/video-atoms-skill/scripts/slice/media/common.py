"""媒体原子的共享工具：帧提取、确定性画面指标与字体查找。"""

from __future__ import annotations

import io
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from ..contracts import abs_path
from ..errors import SegError
from ..ffmpeg import run_ffmpeg_bytes

IMAGE_CODECS = {"png", "mjpeg", "jpeg", "webp", "bmp", "tiff", "gif", "pnm", "qoi"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


def extract_frame_image(source: Path, time_seconds: float, width: int | None = None) -> Image.Image:
    """用 ffmpeg 在指定时间提取一帧并解码为 PIL RGB 图像。"""
    args: list[str] = [
        "-ss",
        f"{max(0.0, time_seconds):.3f}",
        "-i",
        str(source),
        "-frames:v",
        "1",
    ]
    if width is not None:
        args.extend(["-vf", f"scale={width}:-2"])
    args.extend(["-f", "image2pipe", "-vcodec", "png", "pipe:1"])
    cp = run_ffmpeg_bytes(args)
    if cp.returncode != 0 or not cp.stdout:
        stderr = cp.stderr.decode("utf-8", errors="replace").strip()
        raise SegError(
            "INPUT_INVALID",
            f"无法在 {time_seconds:.3f}s 提取画面",
            hint="确认源视频可解码且时间点在时长范围内",
            details={"source": abs_path(source), "t": time_seconds, "stderr": stderr[-800:]},
        )
    try:
        with Image.open(io.BytesIO(cp.stdout)) as img:
            return img.convert("RGB")
    except OSError as exc:
        raise SegError(
            "INPUT_INVALID",
            "提取的画面无法解码",
            details={"source": abs_path(source), "t": time_seconds, "error": str(exc)},
        ) from exc


def image_to_gray(img: Image.Image) -> np.ndarray:
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    return np.asarray(0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2], dtype=np.float32)


def frame_metrics(img: Image.Image) -> dict[str, float]:
    """确定性画面指标：亮度、锐度、对比度、过/欠曝比例。"""
    gray = image_to_gray(img)
    luma = float(gray.mean()) if gray.size else 0.0
    sharpness = float(cv2.Laplacian(gray, cv2.CV_32F).var()) if gray.size else 0.0
    contrast = float(gray.std()) if gray.size else 0.0
    over = float((gray >= 245.0).mean()) if gray.size else 0.0
    under = float((gray <= 10.0).mean()) if gray.size else 0.0
    return {
        "luma": luma,
        "sharpness": min(sharpness, 1e6),
        "contrast": contrast,
        "overexposed_ratio": over,
        "underexposed_ratio": under,
    }


def frame_diff(prev_gray: np.ndarray, cur_gray: np.ndarray) -> float:
    if prev_gray.shape != cur_gray.shape:
        cur_gray = cv2.resize(cur_gray, (prev_gray.shape[1], prev_gray.shape[0]), interpolation=cv2.INTER_AREA)
    return float(np.mean(np.abs(cur_gray - prev_gray)) / 255.0) if prev_gray.size else 0.0


def classify_motion(prev_gray: np.ndarray, cur_gray: np.ndarray, diff: float) -> str:
    if diff < 0.002 or prev_gray.size == 0:
        return "static"
    if prev_gray.shape != cur_gray.shape:
        cur_gray = cv2.resize(cur_gray, (prev_gray.shape[1], prev_gray.shape[0]), interpolation=cv2.INTER_AREA)
    try:
        (dx, dy), _ = cv2.phaseCorrelate(prev_gray, cur_gray)
    except cv2.error:
        return "mixed"
    if abs(dx) < 0.5 and abs(dy) < 0.5:
        return "static"
    if abs(dx) >= 2 * abs(dy):
        return "pan_right" if dx > 0 else "pan_left"
    if abs(dy) >= 2 * abs(dx):
        return "tilt_down" if dy > 0 else "tilt_up"
    return "mixed"


def decode_image_or_die(path: Path) -> Image.Image:
    try:
        with Image.open(path) as img:
            return img.copy()
    except OSError as exc:
        raise SegError(
            "INPUT_INVALID",
            f"无法读取图片：{path.name}",
            hint="确认图片文件完整且格式受 Pillow 支持",
            details={"path": abs_path(path), "error": str(exc)},
        ) from exc


def temporary_frame_dir() -> tempfile.TemporaryDirectory[str]:
    return tempfile.TemporaryDirectory(prefix="video-atoms-skill-")
