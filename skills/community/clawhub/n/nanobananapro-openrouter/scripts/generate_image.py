#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "requests>=2.31.0",
#     "pillow>=10.0.0",
# ]
# ///
"""
Generate and edit images via the OpenRouter unified Images API.

Default model: google/gemini-nano-banana-3 (override with --model or OPENROUTER_IMAGE_MODEL).

Usage:
    python scripts/generate_image.py --prompt "your image description"
    uv run scripts/generate_image.py --prompt "your image description" --resolution 2K --aspect-ratio 16:9
"""

from __future__ import annotations

import argparse
import base64
from datetime import datetime
from io import BytesIO
import os
from pathlib import Path
import re
import sys
from typing import Any

OPENROUTER_IMAGES_URL = "https://openrouter.ai/api/v1/images"
OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/images/models"
DEFAULT_MODEL = "google/gemini-nano-banana-3"
REQUEST_TIMEOUT_SECONDS = 180
MODELS_TIMEOUT_SECONDS = 30
MAX_INPUT_IMAGES = 14
MAX_INPUT_IMAGE_BYTES = 20 * 1024 * 1024  # 20 MB per reference image

VALID_RESOLUTIONS = ("512", "768", "1K", "1.5K", "2K", "2.5K", "3.5K", "4K", "8K")
RESOLUTION_LOOKUP = {item.lower(): item for item in VALID_RESOLUTIONS}

VALID_ASPECT_RATIOS = (
    "auto",
    "1:1",
    "1:4",
    "1:8",
    "2:3",
    "3:2",
    "3:4",
    "4:1",
    "4:3",
    "4:5",
    "5:4",
    "8:1",
    "9:16",
    "16:9",
    "21:9",
)
VALID_OUTPUT_FORMATS = ("png", "jpeg", "webp")
VALID_BACKGROUNDS = ("auto", "transparent", "opaque")

FORMAT_TO_EXTENSION = {
    "png": ".png",
    "jpeg": ".jpg",
    "webp": ".webp",
}
ALLOWED_EXTENSIONS_BY_FORMAT = {
    "png": (".png",),
    "jpeg": (".jpg", ".jpeg"),
    "webp": (".webp",),
}
PIL_FORMAT_TO_MIME = {
    "PNG": "image/png",
    "JPEG": "image/jpeg",
    "WEBP": "image/webp",
    "GIF": "image/gif",
}

MODEL_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}/[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
PIXEL_SIZE_PATTERN = re.compile(r"^[1-9][0-9]{1,4}x[1-9][0-9]{1,4}$")
SAFE_SEGMENT_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
OPENROUTER_KEY_PATTERN = re.compile(r"sk-or-[A-Za-z0-9_-]+")


def resolve_openrouter_token() -> str | None:
    """Read the OpenRouter bearer token from environment variables only."""
    for env_name in ("OPENROUTER_API_KEY", "OPENROUTER_KEY"):
        value = os.environ.get(env_name, "").strip()
        if value:
            return value
    return None


def resolve_model(provided_model: str | None) -> str:
    """Resolve model slug from CLI flag, OPENROUTER_IMAGE_MODEL env var, or default."""
    candidate = (provided_model or os.environ.get("OPENROUTER_IMAGE_MODEL") or DEFAULT_MODEL).strip()
    if not MODEL_ID_PATTERN.fullmatch(candidate):
        raise ValueError(
            f"Invalid model ID '{candidate}'. Expected format like 'google/gemini-nano-banana-3'."
        )
    return candidate


def normalize_resolution(value: str | None) -> str | None:
    """Normalize and validate resolution tier (case-insensitive, e.g. '4k' -> '4K')."""
    if value is None:
        return None
    normalized = RESOLUTION_LOOKUP.get(value.strip().lower())
    if not normalized:
        allowed = ", ".join(VALID_RESOLUTIONS)
        raise ValueError(f"Unsupported resolution '{value}'. Allowed values: {allowed}.")
    return normalized


def validate_pixel_size(value: str | None) -> str | None:
    """Validate explicit pixel size shorthand (e.g. '2048x1152')."""
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not PIXEL_SIZE_PATTERN.fullmatch(cleaned):
        raise ValueError(
            f"Invalid pixel size '{value}'. Expected WIDTHxHEIGHT such as '2048x1152'."
        )
    return cleaned


def redact_sensitive(text: str, token: str | None = None) -> str:
    """Remove bearer tokens or OpenRouter key strings from diagnostic output."""
    sanitized = text
    if token:
        sanitized = sanitized.replace(token, "[REDACTED]")
    sanitized = OPENROUTER_KEY_PATTERN.sub("[REDACTED]", sanitized)
    return sanitized[:500]


def get_output_root() -> Path:
    """Return the fixed skill-local output_images directory."""
    skill_root = Path(__file__).resolve().parent.parent
    return (skill_root / "output_images").resolve()


def generate_default_filename(prompt: str, output_format: str = "png") -> str:
    """Generate a safe timestamped filename derived from the prompt."""
    timestamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    words = re.findall(r"[A-Za-z0-9]+", prompt.lower())[:4]
    slug = "-".join(words)[:48].strip("-") or "generated"
    ext = FORMAT_TO_EXTENSION[output_format]
    return f"{timestamp}-{slug}{ext}"


def validate_filename(filename: str, output_format: str) -> str:
    """Ensure filename is a plain safe filename without directory traversal."""
    cleaned = filename.strip()
    if not cleaned:
        raise ValueError("Filename cannot be empty.")
    if any(sep in cleaned for sep in ("/", "\\", ":", "\x00")) or ".." in cleaned:
        raise ValueError(
            "Filename must be a plain filename without path separators, drive prefixes, or '..'."
        )
    if Path(cleaned).name != cleaned or not SAFE_SEGMENT_PATTERN.fullmatch(cleaned):
        raise ValueError(
            f"Invalid filename '{cleaned}'. Use letters, digits, hyphens, underscores, and dots only."
        )

    allowed_exts = ALLOWED_EXTENSIONS_BY_FORMAT[output_format]
    lower = cleaned.lower()
    if not any(lower.endswith(ext) for ext in allowed_exts):
        stem = Path(cleaned).stem if "." in cleaned else cleaned
        cleaned = f"{stem}{FORMAT_TO_EXTENSION[output_format]}"
    return cleaned


def resolve_safe_output_path(
    filename: str | None,
    prompt: str,
    output_format: str,
    subdir: str | None = None,
    overwrite: bool = False,
    output_root: Path | None = None,
) -> Path:
    """Resolve and validate an output path strictly contained inside output_images/."""
    base_root = (output_root if output_root is not None else get_output_root())
    if base_root.exists() and base_root.is_symlink():
        raise ValueError("Refusing to write into a symlinked output_images directory.")
    base_root = base_root.resolve()

    target_dir = base_root
    if subdir is not None:
        raw_subdir = subdir.strip()
        if not raw_subdir:
            raise ValueError("--subdir cannot be empty.")
        if raw_subdir.startswith(("/", "\\")) or ":" in raw_subdir or "\x00" in raw_subdir:
            raise ValueError("--subdir must be a relative path inside output_images/.")
        segments = [seg for seg in re.split(r"[/\\]+", raw_subdir) if seg != ""]
        if not segments:
            raise ValueError("--subdir must contain at least one valid directory name.")
        for seg in segments:
            if seg in (".", "..") or ".." in seg or not SAFE_SEGMENT_PATTERN.fullmatch(seg):
                raise ValueError(
                    f"Invalid subdirectory segment '{seg}'. Use safe relative names inside output_images/."
                )
            target_dir = target_dir / seg
            if target_dir.exists() and target_dir.is_symlink():
                raise ValueError(f"Refusing to traverse symlinked subdirectory '{seg}'.")

    safe_name = (
        validate_filename(filename, output_format)
        if filename
        else generate_default_filename(prompt, output_format)
    )
    candidate = target_dir / safe_name

    resolved_dir = target_dir.resolve()
    if not resolved_dir.is_relative_to(base_root):
        raise ValueError("Resolved output directory escapes output_images/.")
    resolved_candidate = candidate.resolve()
    if not resolved_candidate.is_relative_to(base_root):
        raise ValueError("Resolved output path escapes output_images/.")
    if candidate.is_symlink():
        raise ValueError("Refusing to overwrite a symlink target.")
    if candidate.exists() and not overwrite:
        raise FileExistsError(
            f"Refusing to overwrite existing file '{candidate}'. Pass --overwrite or choose a new filename."
        )
    return candidate


def encode_input_image(image_path: str) -> tuple[str, tuple[int, int]]:
    """Validate and encode a local reference image as a base64 data URL."""
    from PIL import Image as PILImage

    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input image not found: {image_path}")
    file_size = path.stat().st_size
    if file_size == 0:
        raise ValueError(f"Input image is empty: {image_path}")
    if file_size > MAX_INPUT_IMAGE_BYTES:
        raise ValueError(
            f"Input image exceeds maximum supported size ({MAX_INPUT_IMAGE_BYTES // (1024 * 1024)} MB): {image_path}"
        )

    raw_bytes = path.read_bytes()
    with PILImage.open(BytesIO(raw_bytes)) as img:
        img.load()
        dimensions = img.size
        img_format = (img.format or "").upper()
        mime_type = PIL_FORMAT_TO_MIME.get(img_format)
        if mime_type:
            encoded_bytes = raw_bytes
        else:
            buffer = BytesIO()
            converted = img.convert("RGBA") if "A" in img.getbands() else img.convert("RGB")
            converted.save(buffer, format="PNG")
            encoded_bytes = buffer.getvalue()
            mime_type = "image/png"

    b64 = base64.b64encode(encoded_bytes).decode("ascii")
    return f"data:{mime_type};base64,{b64}", dimensions


def auto_detect_resolution(dimensions: tuple[int, int]) -> str:
    """Pick a default resolution tier matching the reference image dimensions."""
    max_dim = max(dimensions)
    if max_dim >= 3000:
        return "4K"
    if max_dim >= 1500:
        return "2K"
    return "1K"


def build_image_payload(
    *,
    model: str,
    prompt: str,
    resolution: str | None = None,
    aspect_ratio: str | None = None,
    size: str | None = None,
    output_format: str | None = None,
    background: str | None = None,
    seed: int | None = None,
    input_data_urls: list[str] | None = None,
) -> dict[str, Any]:
    """Build an OpenRouter POST /api/v1/images request payload."""
    if size and (resolution or aspect_ratio):
        raise ValueError("Do not combine explicit pixel --size with --resolution or --aspect-ratio.")

    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "response_format": "b64_json",
    }

    if size:
        payload["size"] = size
    else:
        if resolution:
            payload["resolution"] = resolution
        if aspect_ratio:
            payload["aspect_ratio"] = aspect_ratio

    if output_format:
        payload["output_format"] = output_format
    if background:
        payload["background"] = background
    if seed is not None:
        payload["seed"] = seed
    if input_data_urls:
        payload["input_references"] = [
            {"type": "image_url", "image_url": {"url": url}} for url in input_data_urls
        ]
    return payload


def parse_api_error(resp: Any, token: str | None = None) -> str:
    """Extract a concise, secret-redacted error message from an OpenRouter response."""
    status = getattr(resp, "status_code", "unknown")
    message = ""
    limit_source = ""
    try:
        body = resp.json()
    except ValueError:
        body = None

    if isinstance(body, dict):
        error = body.get("error")
        if isinstance(error, dict):
            raw_msg = error.get("message")
            if isinstance(raw_msg, str):
                message = raw_msg.strip()
            metadata = error.get("metadata")
            if isinstance(metadata, dict):
                raw_source = metadata.get("limit_source")
                if isinstance(raw_source, str):
                    limit_source = raw_source.strip()

    if not message:
        message = (getattr(resp, "text", "") or "").strip()

    hint = ""
    if status == 402 and limit_source == "openrouter_in_flight_budget":
        hint = " (transient in-flight budget limit; wait and retry)"
    elif status == 402 and limit_source == "openrouter_credits":
        hint = " (insufficient OpenRouter credits or single-request cost exceeds limit)"
    elif status == 403 and limit_source == "openrouter_key_limit":
        hint = " (API key spending limit reached)"

    safe_message = redact_sensitive(message, token=token) if message else "Request failed"
    return f"OpenRouter API error (HTTP {status}): {safe_message}{hint}"


def post_openrouter_images(payload: dict[str, Any], token: str) -> dict[str, Any]:
    """Send an image generation request to the fixed OpenRouter Images endpoint."""
    import requests

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        OPENROUTER_IMAGES_URL,
        headers=headers,
        json=payload,
        timeout=REQUEST_TIMEOUT_SECONDS,
        allow_redirects=False,
    )
    if 300 <= resp.status_code < 400:
        raise RuntimeError(f"Unexpected HTTP redirect ({resp.status_code}) from OpenRouter endpoint.")
    if not resp.ok:
        raise RuntimeError(parse_api_error(resp, token=token))
    data = resp.json()
    if not isinstance(data, dict):
        raise RuntimeError("Unexpected non-object JSON response from OpenRouter.")
    return data


def fetch_image_models(model_filter: str | None = None) -> list[dict[str, Any]]:
    """Fetch available image models from OpenRouter's public discovery endpoint."""
    import requests

    resp = requests.get(
        OPENROUTER_MODELS_URL,
        timeout=MODELS_TIMEOUT_SECONDS,
        allow_redirects=False,
    )
    if not resp.ok:
        raise RuntimeError(parse_api_error(resp))
    body = resp.json()
    models = body.get("data") if isinstance(body, dict) else None
    if not isinstance(models, list):
        raise RuntimeError("Unexpected response format from OpenRouter image models endpoint.")

    if model_filter:
        needle = model_filter.strip().lower()
        models = [
            m
            for m in models
            if isinstance(m, dict)
            and (
                needle in str(m.get("id", "")).lower()
                or needle in str(m.get("name", "")).lower()
            )
        ]
    return models


def extract_b64_image(result: dict[str, Any]) -> str:
    """Extract inline base64 image data from an OpenRouter Images API response."""
    items = result.get("data")
    if not isinstance(items, list) or not items or not isinstance(items[0], dict):
        raise RuntimeError("No image data returned by OpenRouter.")

    first = items[0]
    b64_json = first.get("b64_json")
    if isinstance(b64_json, str) and b64_json.strip():
        if b64_json.startswith("data:") and "," in b64_json:
            return b64_json.split(",", 1)[1]
        return b64_json.strip()

    if first.get("url"):
        raise RuntimeError(
            "OpenRouter returned an external URL instead of inline b64_json; "
            "this script does not download arbitrary external URLs."
        )
    raise RuntimeError("Image response did not include b64_json content.")


def save_image_bytes(
    image_bytes: bytes,
    output_path: Path,
    output_format: str = "png",
    overwrite: bool = False,
) -> None:
    """Validate decoded image bytes with Pillow and save while preserving transparency when supported."""
    from PIL import Image as PILImage

    with PILImage.open(BytesIO(image_bytes)) as image:
        image.load()
        buffer = BytesIO()
        if output_format == "jpeg":
            if image.mode in ("RGBA", "LA") or (
                image.mode == "P" and "transparency" in image.info
            ):
                rgba = image.convert("RGBA")
                rgb = PILImage.new("RGB", rgba.size, (255, 255, 255))
                rgb.paste(rgba, mask=rgba.split()[3])
                rgb.save(buffer, format="JPEG", quality=95)
            elif image.mode != "RGB":
                image.convert("RGB").save(buffer, format="JPEG", quality=95)
            else:
                image.save(buffer, format="JPEG", quality=95)
        elif output_format == "webp":
            if image.mode in ("RGBA", "RGB"):
                image.save(buffer, format="WEBP", quality=95)
            elif "A" in image.getbands() or (
                image.mode == "P" and "transparency" in image.info
            ):
                image.convert("RGBA").save(buffer, format="WEBP", quality=95)
            else:
                image.convert("RGB").save(buffer, format="WEBP", quality=95)
        else:
            # PNG: preserve native RGBA/LA alpha transparency (supported by Nano Banana 3)
            if image.mode in ("RGBA", "RGB", "LA", "L"):
                image.save(buffer, format="PNG")
            elif image.mode == "P" and "transparency" in image.info:
                image.convert("RGBA").save(buffer, format="PNG")
            else:
                image.convert("RGB").save(buffer, format="PNG")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "wb" if overwrite else "xb"
    with open(output_path, mode) as fh:
        fh.write(buffer.getvalue())


def format_models_table(models: list[dict[str, Any]]) -> str:
    """Format discovered image models into a concise readable listing."""
    if not models:
        return "No matching OpenRouter image models found."
    lines: list[str] = []
    for item in models:
        model_id = item.get("id", "<unknown>")
        params = item.get("supported_parameters") or {}
        res = (params.get("resolution") or {}).get("values") or []
        ratios = (params.get("aspect_ratio") or {}).get("values") or []
        refs = params.get("input_references") or {}
        max_refs = refs.get("max", 0) if isinstance(refs, dict) else 0
        res_text = "/".join(res) if res else "-"
        ratio_text = f"{len(ratios)} ratios" if ratios else "-"
        lines.append(f"{model_id}  | res: {res_text} | aspect: {ratio_text} | max_refs: {max_refs}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate or edit images via OpenRouter's unified Images API "
            f"(default model: {DEFAULT_MODEL})."
        )
    )
    parser.add_argument(
        "--prompt",
        "-p",
        help="Image generation or editing prompt (required unless --list-models is used).",
    )
    parser.add_argument(
        "--model",
        "-m",
        help=(
            f"OpenRouter model ID (default: OPENROUTER_IMAGE_MODEL env var or '{DEFAULT_MODEL}')."
        ),
    )
    parser.add_argument(
        "--filename",
        "-f",
        help=(
            "Optional plain output filename saved inside output_images/ "
            "(auto-generated from timestamp and prompt if omitted)."
        ),
    )
    parser.add_argument(
        "--subdir",
        help="Optional relative subdirectory inside output_images/ (no '..' or absolute paths).",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting an existing file inside output_images/ (default: refuse).",
    )
    parser.add_argument(
        "--input-image",
        "-i",
        action="append",
        dest="input_images",
        help=(
            f"Reference image path for editing/guided generation; repeat up to {MAX_INPUT_IMAGES} times."
        ),
    )
    parser.add_argument(
        "--resolution",
        "-r",
        help=(
            "Resolution tier (Nano Banana 3 supports 1K, 2K, 4K; other models may accept "
            "512, 768, 1.5K, 2.5K, 3.5K, 8K). Defaults to 1K for text-to-image or matches "
            "input image size when editing."
        ),
    )
    parser.add_argument(
        "--aspect-ratio",
        "-a",
        choices=VALID_ASPECT_RATIOS,
        help="Output aspect ratio (e.g., 1:1, 16:9, 9:16, 4:3, 3:4, 21:9, auto).",
    )
    parser.add_argument(
        "--size",
        "-s",
        help=(
            "Explicit pixel dimensions (WIDTHxHEIGHT, e.g. 2048x1152) for models that use "
            "pixel sizes instead of --resolution/--aspect-ratio."
        ),
    )
    parser.add_argument(
        "--output-format",
        choices=VALID_OUTPUT_FORMATS,
        default="png",
        help="Output image format: png (default, preserves transparency), jpeg, or webp.",
    )
    parser.add_argument(
        "--background",
        choices=VALID_BACKGROUNDS,
        help="Optional background setting (auto, transparent, opaque) for models that support it.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="Optional integer seed for reproducible generation where supported.",
    )
    parser.add_argument(
        "--list-models",
        action="store_true",
        help="List available OpenRouter image models and exit (no API key required).",
    )
    parser.add_argument(
        "--filter",
        dest="model_filter",
        help="Optional substring filter when using --list-models (e.g., 'google' or 'banana').",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_models:
        try:
            models = fetch_image_models(args.model_filter)
            print(format_models_table(models))
            return 0
        except Exception as exc:
            print(f"Error listing OpenRouter image models: {exc}", file=sys.stderr)
            return 1

    if not args.prompt or not args.prompt.strip():
        print("Error: --prompt is required unless --list-models is specified.", file=sys.stderr)
        return 1

    token = resolve_openrouter_token()
    if not token:
        print(
            "Error: No OpenRouter API key found in environment. "
            "Set OPENROUTER_API_KEY (or OPENROUTER_KEY) before running.",
            file=sys.stderr,
        )
        return 1

    try:
        model = resolve_model(args.model)
        explicit_resolution = normalize_resolution(args.resolution)
        pixel_size = validate_pixel_size(args.size)
        if pixel_size and (explicit_resolution or args.aspect_ratio):
            raise ValueError(
                "Do not combine --size with --resolution or --aspect-ratio."
            )

        output_path = resolve_safe_output_path(
            filename=args.filename,
            prompt=args.prompt,
            output_format=args.output_format,
            subdir=args.subdir,
            overwrite=args.overwrite,
        )

        input_paths = args.input_images or []
        if len(input_paths) > MAX_INPUT_IMAGES:
            raise ValueError(
                f"Too many reference images ({len(input_paths)}). Maximum supported is {MAX_INPUT_IMAGES}."
            )

        input_data_urls: list[str] = []
        first_dimensions: tuple[int, int] | None = None
        for idx, img_path in enumerate(input_paths):
            data_url, dimensions = encode_input_image(img_path)
            input_data_urls.append(data_url)
            if idx == 0:
                first_dimensions = dimensions
            print(f"Loaded reference image: {img_path} ({dimensions[0]}x{dimensions[1]})")

        if pixel_size:
            effective_resolution = None
        elif explicit_resolution:
            effective_resolution = explicit_resolution
        elif first_dimensions is not None:
            effective_resolution = auto_detect_resolution(first_dimensions)
            print(f"Auto-selected resolution: {effective_resolution}")
        else:
            effective_resolution = "1K"

        payload = build_image_payload(
            model=model,
            prompt=args.prompt.strip(),
            resolution=effective_resolution,
            aspect_ratio=args.aspect_ratio,
            size=pixel_size,
            output_format=args.output_format,
            background=args.background,
            seed=args.seed,
            input_data_urls=input_data_urls or None,
        )

        action = "Editing" if input_data_urls else "Generating"
        size_desc = pixel_size or effective_resolution or "default"
        ratio_desc = f", aspect_ratio={args.aspect_ratio}" if args.aspect_ratio else ""
        print(f"{action} image with model={model} (size={size_desc}{ratio_desc})...")

        result = post_openrouter_images(payload=payload, token=token)
        b64_data = extract_b64_image(result)
        image_bytes = base64.b64decode(b64_data, validate=True)

        save_image_bytes(
            image_bytes=image_bytes,
            output_path=output_path,
            output_format=args.output_format,
            overwrite=args.overwrite,
        )
        full_path = output_path.resolve()
        print(f"Image saved: {full_path}")
        print(f"MEDIA: {full_path}")
        return 0

    except Exception as exc:
        print(f"Error generating image: {redact_sensitive(str(exc), token=token)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
