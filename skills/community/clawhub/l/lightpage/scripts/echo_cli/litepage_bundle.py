"""Build deterministic, bounded static ZIPs without executing project code."""

import hashlib
import os
import stat
import unicodedata
import zipfile
from io import BytesIO
from pathlib import Path, PurePosixPath

from echo_cli.litepage_review import review

MAX_BYTES = 50 * 1024 * 1024
MAX_FILES = 1000
MAX_DOCUMENT_BYTES = 20 * 1024 * 1024
COVER_INPUT = ".litepage-cover"
MAX_COVER_BYTES = 20 * 1024 * 1024
EXTENSIONS = {
    ".md",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".mjs",
    ".json",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".ico",
    ".woff",
    ".woff2",
    ".ttf",
    ".txt",
    ".mp3",
    ".ogg",
    ".wav",
    ".mp4",
    ".webm",
    ".wasm",
}
IGNORED = {
    "node_modules",
    "__pycache__",
    "package.json",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
}


def bundle(source, preview=None):
    source = Path(source).expanduser().absolute()
    if source.is_symlink():
        raise RuntimeError("Publish a regular file or directory, not a symlink")
    if not source.exists():
        raise RuntimeError("Publish source does not exist")
    candidates = []
    if source.is_file():
        if source.suffix.lower() not in {".html", ".htm", ".md", ".txt"}:
            raise RuntimeError("Single-file publishing requires HTML, Markdown or TXT")
        suffix = source.suffix.lower()
        candidates = [("index" + (".html" if suffix == ".htm" else suffix), source)]
        if suffix in {".html", ".htm"}:
            agent = next(
                (path for path in source.parent.iterdir() if path.name == "Agent.md"), None
            )
            if agent is not None:
                candidates.append(("Agent.md", agent))
    else:
        # Traverse explicitly so excluded directories are never entered.
        pending = [source]
        visited = 0
        while pending:
            parent = pending.pop()
            for path in parent.iterdir():
                visited += 1
                if visited > 10_000:
                    raise RuntimeError(
                        "Too many entries; publish a dedicated static output directory"
                    )
                if (
                    path.name.startswith(".")
                    or path.name in IGNORED
                    or path.suffix.lower() == ".map"
                ):
                    continue
                if path.is_symlink():
                    raise RuntimeError(
                        "Symlinks are not included; copy public assets into the output directory"
                    )
                if path.is_dir():
                    pending.append(path)
                else:
                    candidates.append((path.relative_to(source).as_posix(), path))
                    if len(candidates) > MAX_FILES:
                        raise RuntimeError(f"Publish at most {MAX_FILES} static files")
    if not candidates:
        raise RuntimeError("Publish at least one static file")
    files, total, actual = {}, 0, 0
    canonical_names = set()
    for name, path in sorted(candidates):
        if (
            len(name) > 240
            or any(c in name for c in "\\%?#:")
            or any(unicodedata.category(c).startswith("C") for c in name)
            or PurePosixPath(name).suffix.lower() not in EXTENSIONS
        ):
            raise RuntimeError(f"Unsupported static asset: {name[:160]}")
        canonical = unicodedata.normalize("NFC", name).casefold()
        if canonical in canonical_names:
            raise RuntimeError("Asset names must not differ only by case or Unicode normalization")
        canonical_names.add(canonical)
        mode = path.lstat().st_mode
        if not stat.S_ISREG(mode):
            raise RuntimeError("Only regular static files can be uploaded")
        total += path.stat().st_size
        if total > MAX_BYTES:
            raise RuntimeError("Expanded assets exceed 50 MiB")
        with path.open("rb") as stream:
            value = stream.read(MAX_BYTES + 1)
        actual += len(value)
        if actual > MAX_BYTES:
            raise RuntimeError("Assets changed or exceed 50 MiB")
        if b"-----BEGIN " in value and b"PRIVATE KEY-----" in value:
            raise RuntimeError(f"Private key detected in {name[:160]}; remove it before publishing")
        files[name] = value
    entry = next((name for name in ("index.html", "index.md", "index.txt") if name in files), None)
    if entry is None or not files[entry]:
        raise RuntimeError(
            "Provide a nonempty index.html, index.md or index.txt at the output root"
        )
    documents = [entry] if entry != "index.html" else []
    documents.extend(
        name
        for name in files
        if PurePosixPath(name).name == "Agent.md"
        and str(PurePosixPath(name).with_name("index.html")) in files
    )
    for name in documents:
        if len(files[name]) > MAX_DOCUMENT_BYTES:
            raise RuntimeError("Markdown/TXT documents must not exceed 20 MiB")
        try:
            text = files[name].decode("utf-8")
        except UnicodeDecodeError:
            raise RuntimeError("Use UTF-8 for Markdown/TXT documents") from None
        if "\x00" in text:
            raise RuntimeError("Markdown/TXT documents must not contain NUL")
        if PurePosixPath(name).name == "Agent.md" and not text.strip():
            raise RuntimeError("Agent.md must be nonempty")
    inspection = review(files)
    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, value)
    data = output.getvalue()
    if len(data) > MAX_BYTES:
        raise RuntimeError("ZIP upload exceeds 50 MiB")
    summary = {
        "file_count": len(files),
        "size": sum(map(len, files.values())),
        "sha256": hashlib.sha256(data).hexdigest(),
        "entry_sha256": hashlib.sha256(files[entry]).hexdigest(),
        "entrypoint": entry,
        **inspection,
    }
    if preview is not None:
        return add_preview(data, summary, source, preview)
    return data, summary


def read_preview(path):
    fd = os.open(str(path.expanduser()), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        attrs = os.fstat(stream.fileno())
        if not stat.S_ISREG(attrs.st_mode) or not 0 < attrs.st_size <= MAX_COVER_BYTES:
            raise ValueError("Cover must be a nonempty regular file of at most 20 MiB")
        image = stream.read(MAX_COVER_BYTES + 1)
    if not 0 < len(image) <= MAX_COVER_BYTES:
        raise ValueError("Cover exceeds the input limits")
    if not (
        image.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff"))
        or (image[:4] == b"RIFF" and image[8:12] == b"WEBP")
    ):
        raise ValueError("Cover must be PNG, JPEG or WebP")
    return image


def add_preview(data, summary, source, path):
    source = Path(source).expanduser().resolve()
    path = Path(path).expanduser()
    try:
        if source.is_dir() and source in path.resolve().parents:
            return data, {
                **summary,
                "preview_warning": "封面已跳过。请把封面文件放在发布目录外。目录内的图片按作品资源发布。",
            }
        raw = read_preview(path)
    except (OSError, RuntimeError, ValueError):
        return data, {
            **summary,
            "preview_warning": "封面已跳过。请使用 20 MiB 以内的 PNG、JPEG 或 WebP 普通文件。",
        }
    warning = "封面已跳过。加上封面会超过发布包的文件数量或大小上限。"
    if summary["file_count"] >= MAX_FILES or summary["size"] + len(raw) > MAX_BYTES:
        return data, {**summary, "preview_warning": warning}
    output = BytesIO(data)
    with zipfile.ZipFile(output, "a") as archive:
        info = zipfile.ZipInfo(COVER_INPUT, date_time=(2026, 1, 1, 0, 0, 0))
        info.external_attr = (stat.S_IFREG | 0o600) << 16
        # Image inputs are already compressed. This entry is consumed only by the server.
        archive.writestr(info, raw)
    if output.tell() > MAX_BYTES:
        return data, {**summary, "preview_warning": warning}
    result = output.getvalue()
    return result, {
        **summary,
        "file_count": summary["file_count"] + 1,
        "size": summary["size"] + len(raw),
        "sha256": hashlib.sha256(result).hexdigest(),
    }
