#!/usr/bin/env python3
"""Align images on one shared shape and render a match-cut mp4.

Usage:
  build_match_cut.py check  manifest.json     # validate only, no rendering
  build_match_cut.py render manifest.json     # validate, align, render mp4 + <output>.credits.md

Manifest (JSON):
{
  "output": "match-cut.mp4",
  "size": [1080, 1080],            # output width, height in pixels
  "fps": 30,
  "seconds": 5,                    # length of the cut; shots share it equally
  "target": {"cx": 0.5, "cy": 0.5, "r": 0.38},   # fractions of width, height, min(width, height)
  "end_card": {                    # optional; appended after the cut
    "text": "skillsmith.tech",
    "subtitle": "draft · tune · release",
    "seconds": 2,
    "bg": "#14100d",
    "ring": true,
    "ring_color": "#e89830",
    "color": "#f3d9a4",
    "font": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
  },
  "shots": [
    {"file": "clock.jpg", "cx": 412, "cy": 300, "r": 120,   # shape centre and radius, source pixels
     "title": "...", "creator": "...", "library": "Wikimedia Commons",
     "license": "CC0", "source_url": "https://..."}
  ]
}

Needs Pillow (`pip install pillow`) and ffmpeg on PATH. Exit codes: 0 ok, 1 manifest problem, 2 render failure.
Credits are written next to the mp4 as <stem>.credits.md (for match-cut.mp4 that is match-cut.credits.md).
"""
import re
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Exact-style allow list (applied to the string, or to the string with a trailing
# parenthetical stripped). Deny list is applied first to the whole string.
DENY_RE = re.compile(
    r"non-free|all rights reserved|rights reserved|some countries|\bgfdl\b|"
    r"\bcc[ -]?by\b|\bby-sa\b|\bby-nc\b|\bby-nd\b|\bcc[ -]?(?:sa|nc|nd)\b",
    re.I,
)
ALLOW_RE = re.compile(
    r"""^(
        cc0(?:[ -]?1\.0)?(?:\s+universal)?
        | cc-?zero
        | public\ domain(?:\ mark)?(?:\s*1\.0)?
        | pdm(?:\s*1\.0)?
        | pd-[a-z0-9-]+
        | no\ known\ copyright\ restrictions
        | no\ known\ restrictions\ on\ publication
        | https?://creativecommons\.org/publicdomain/(?:zero|mark)/[\d.]+/?
        | creativecommons\.org/publicdomain/(?:zero|mark)/[\d.]+/?
    )$""",
    re.I | re.X,
)
REQUIRED_SHOT = ("file", "cx", "cy", "r", "title", "library", "license", "source_url")
DEFAULT_TARGET = {"cx": 0.5, "cy": 0.5, "r": 0.38}
FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/Library/Fonts/Georgia.ttf",
    "C:\\Windows\\Fonts\\georgia.ttf",
)
DOUBLED_CREATOR_RE = re.compile(
    r"(?i)\b(unknown (?:artist|author|photographer))\1\b"
)


def _norm(text):
    t = str(text).strip().lower().replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", t)


def license_ok(text):
    """True only for a public-domain or CC0 dedication, never a mixed or 'some countries' string."""
    t = _norm(text)
    if not t or DENY_RE.search(t):
        return False
    core = re.sub(r"\s*\([^)]*\)\s*$", "", t).strip()
    return bool(ALLOW_RE.match(core) or ALLOW_RE.match(t))


def clean_creator(text):
    """Strip HTML and collapse Commons doubled labels like 'Unknown artistUnknown artist'."""
    t = re.sub(r"<[^>]+>", " ", str(text or ""))
    t = re.sub(r"\s+", " ", t).strip()
    t = DOUBLED_CREATOR_RE.sub(r"\1", t)
    n = len(t)
    if n >= 4 and n % 2 == 0 and t[: n // 2] == t[n // 2 :]:
        t = t[: n // 2].strip()
    return t


def parse_color(value, default):
    if not value:
        return default
    s = str(value).strip().lstrip("#")
    if s.lower().startswith("0x"):
        s = s[2:]
    if re.fullmatch(r"[0-9a-fA-F]{6}", s):
        return tuple(int(s[i : i + 2], 16) for i in (0, 2, 4))
    return default


def find_font(size, explicit=None):
    paths = ((explicit,) if explicit else ()) + FONT_CANDIDATES
    for p in paths:
        if p and Path(p).is_file():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def covers_frame(shot, im_size, out_size, target):
    """True if the placed source image covers every pixel of the output frame."""
    W, H = out_size
    tcx, tcy, tr = target["cx"] * W, target["cy"] * H, target["r"] * min(W, H)
    cx, cy, r = float(shot["cx"]), float(shot["cy"]), float(shot["r"])
    s = tr / r
    w, h = im_size
    ox, oy = tcx - s * cx, tcy - s * cy
    return ox <= 0 and oy <= 0 and ox + w * s >= W - 0.5 and oy + h * s >= H - 0.5


def validate(manifest, base):
    """Return (errors, warnings) for a loaded manifest. base = folder holding the image files."""
    errors, warnings = [], []
    shots = manifest.get("shots")
    if not isinstance(shots, list) or len(shots) < 2:
        return ["need at least 2 shots"], warnings
    size = manifest.get("size", [1080, 1080])
    fps = manifest.get("fps", 30)
    seconds = manifest.get("seconds", 5)
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and v > 0 for v in size)):
        errors.append("size must be [width, height] in whole pixels")
    if not isinstance(fps, int) or fps < 1:
        errors.append("fps must be a positive integer")
    if not isinstance(seconds, (int, float)) or seconds <= 0:
        errors.append("seconds must be positive")
    elif isinstance(fps, int) and fps >= 1 and len(shots) > fps * seconds:
        errors.append(f"{len(shots)} shots do not fit in {fps * seconds:g} frames; add seconds or drop shots")
    tgt = manifest.get("target", dict(DEFAULT_TARGET))
    for k in ("cx", "cy", "r"):
        if not isinstance(tgt.get(k), (int, float)) or not 0 < tgt[k] < 1:
            errors.append(f"target.{k} must be a fraction between 0 and 1")
    card = manifest.get("end_card")
    if card is not None:
        if not isinstance(card, dict):
            errors.append("end_card must be an object")
        else:
            if not str(card.get("text") or "").strip():
                errors.append("end_card.text is required")
            sec = card.get("seconds", 2)
            if not isinstance(sec, (int, float)) or sec <= 0:
                errors.append("end_card.seconds must be positive")
    seen = set()
    for i, s in enumerate(shots, 1):
        tag = f"shot {i}"
        for k in REQUIRED_SHOT:
            if k not in s or s[k] in ("", None):
                errors.append(f"{tag}: missing '{k}'")
        if any(f"{tag}: missing" in e for e in errors):
            continue
        if not license_ok(s["license"]):
            errors.append(f"{tag}: licence '{s['license']}' is not a public-domain or CC0 dedication")
        if not str(s["source_url"]).startswith("http"):
            errors.append(f"{tag}: source_url must be an http(s) link")
        if s["r"] <= 0:
            errors.append(f"{tag}: r must be positive")
        if s["file"] in seen:
            warnings.append(f"{tag}: '{s['file']}' already used; repeated images weaken the cut")
        seen.add(s["file"])
        path = base / s["file"]
        if not path.is_file():
            errors.append(f"{tag}: file not found: {path}")
            continue
        try:
            with Image.open(path) as im:
                w, h = im.size
        except Exception as exc:  # unreadable image
            errors.append(f"{tag}: cannot open image ({exc})")
            continue
        if not (0 <= s["cx"] < w and 0 <= s["cy"] < h):
            errors.append(f"{tag}: centre ({s['cx']}, {s['cy']}) is outside the {w}x{h} image")
        elif isinstance(size, list) and len(size) == 2 and not errors:
            scale = tgt["r"] * min(size) / s["r"]
            if scale > 4:
                warnings.append(f"{tag}: needs {scale:.1f}x upscale; will look soft, prefer a larger image")
            if not covers_frame(s, (w, h), size, tgt):
                warnings.append(
                    f"{tag}: placed image does not cover the {size[0]}x{size[1]} frame; "
                    "uncovered edges will show a blurred backdrop. Raise target.r (default 0.38) or use a tighter crop"
                )
    return errors, warnings


def place(im, shot, size, target):
    """Return an RGB frame with the shot's shape centre and radius moved onto the target."""
    W, H = size
    tcx, tcy, tr = target["cx"] * W, target["cy"] * H, target["r"] * min(W, H)
    im = im.convert("RGB")
    cx, cy, r = float(shot["cx"]), float(shot["cy"]), float(shot["r"])
    s = tr / r
    if s < 1:  # shrink first so the affine step does not alias
        im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
        cx, cy, s = cx * s, cy * s, 1.0
    # blurred cover-scaled backdrop for any area the image does not reach
    k = max(W / im.width, H / im.height)
    bg = im.resize((max(W, round(im.width * k)), max(H, round(im.height * k))), Image.BILINEAR)
    left, top = (bg.width - W) // 2, (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H)).filter(ImageFilter.GaussianBlur(24))
    # inverse affine: destination (x, y) -> source (x/s - (tcx - s*cx)/s, ...)
    ox, oy = tcx - s * cx, tcy - s * cy
    coeffs = (1 / s, 0, -ox / s, 0, 1 / s, -oy / s)
    moved = im.transform((W, H), Image.AFFINE, coeffs, resample=Image.BICUBIC)
    mask = Image.new("L", im.size, 255).transform((W, H), Image.AFFINE, coeffs, resample=Image.BILINEAR)
    return Image.composite(moved, bg, mask)


def frame_plan(n_shots, fps, seconds):
    """Frames each shot is held for, summing to fps*seconds, as even as possible."""
    total = round(fps * seconds)
    base, extra = divmod(total, n_shots)
    return [base + (1 if i < extra else 0) for i in range(n_shots)]


def mid_shot_frames(plan):
    """Middle frame index of the first, a middle, and the last shot (0-based)."""
    mids, start = [], 0
    for hold in plan:
        mids.append(start + hold // 2)
        start += hold
    if len(mids) >= 3:
        return [mids[0], mids[len(mids) // 2], mids[-1]]
    return mids


def render_end_card(size, target, card):
    """RGB still for the optional end card, with optional ring on the same target as the cut."""
    W, H = size
    bg = parse_color(card.get("bg"), (20, 16, 13))
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    if card.get("ring", True):
        tcx, tcy, tr = target["cx"] * W, target["cy"] * H, target["r"] * min(W, H)
        color = parse_color(card.get("ring_color"), (232, 152, 48))
        width = max(4, round(min(W, H) * 0.008))
        d.ellipse([tcx - tr, tcy - tr, tcx + tr, tcy + tr], outline=color, width=width)
    text = str(card.get("text") or "").strip()
    sub = str(card.get("subtitle") or "").strip()
    if text:
        font = find_font(max(24, round(min(W, H) * 0.078)), card.get("font"))
        bbox = d.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        color = parse_color(card.get("color"), (243, 217, 164))
        y = (H - th) / 2 - bbox[1] - (round(min(W, H) * 0.016) if sub else 0)
        d.text(((W - tw) / 2 - bbox[0], y), text, font=font, fill=color)
    if sub:
        font = find_font(max(16, round(min(W, H) * 0.031)), card.get("font"))
        bbox = d.textbbox((0, 0), sub, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        color = parse_color(card.get("subtitle_color") or card.get("ring_color"), (232, 152, 48))
        d.text(((W - tw) / 2 - bbox[0], H / 2 + round(min(W, H) * 0.046)), sub, font=font, fill=color)
    return im


def write_credits(path, manifest, video_name):
    lines = ["# Image credits", "", f"Video: {video_name}", ""]
    for i, s in enumerate(manifest["shots"], 1):
        who = clean_creator(s.get("creator"))
        by = f" by {who}" if who else ""
        lines.append(f"{i}. {s['title']}{by}, {s['library']}, {s['license']}. {s['source_url']}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render(manifest, base):
    size = tuple(manifest.get("size", [1080, 1080]))
    fps = manifest.get("fps", 30)
    seconds = manifest.get("seconds", 5)
    target = manifest.get("target", dict(DEFAULT_TARGET))
    out = (base / manifest.get("output", "match-cut.mp4")).resolve()
    if not shutil.which("ffmpeg"):
        print("ffmpeg not found on PATH", file=sys.stderr)
        return 2
    plan = frame_plan(len(manifest["shots"]), fps, seconds)
    card = manifest.get("end_card")
    with tempfile.TemporaryDirectory() as tmp:
        n = 0
        for shot, hold in zip(manifest["shots"], plan):
            with Image.open(base / shot["file"]) as im:
                frame = place(im, shot, size, target)
            for _ in range(hold):
                frame.save(Path(tmp) / f"f{n:05d}.jpg", quality=92)
                n += 1
        if isinstance(card, dict):
            end = render_end_card(size, target, card)
            for _ in range(max(1, round(fps * card.get("seconds", 2)))):
                end.save(Path(tmp) / f"f{n:05d}.jpg", quality=92)
                n += 1
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{tmp}/f%05d.jpg",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stderr, file=sys.stderr)
            return 2
    credits = out.with_suffix(".credits.md")
    write_credits(credits, manifest, out.name)
    review = ", ".join(str(i) for i in mid_shot_frames(plan))
    print(f"wrote {out} ({n} frames) and {credits.name}")
    print(f"review frames (mid-shot): {review}")
    return 0


def main(argv):
    if len(argv) != 3 or argv[1] not in ("check", "render"):
        print(__doc__)
        return 1
    mpath = Path(argv[2])
    try:
        manifest = json.loads(mpath.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"cannot read manifest: {exc}", file=sys.stderr)
        return 1
    errors, warnings = validate(manifest, mpath.parent)
    for w in warnings:
        print(f"WARN {w}")
    for e in errors:
        print(f"FAIL {e}")
    if errors:
        print(f"{len(errors)} fail, {len(warnings)} warn")
        return 1
    print(f"manifest ok: {len(manifest['shots'])} shots, {len(warnings)} warn")
    return render(manifest, mpath.parent) if argv[1] == "render" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
