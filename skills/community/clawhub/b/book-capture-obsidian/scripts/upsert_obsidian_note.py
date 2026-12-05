#!/usr/bin/env python3
"""Idempotent Obsidian note upsert for resolved book metadata."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from typing import Any, Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common_atomic import PublicationError, publish_text
from common_config import get_env_csv, get_env_str
from common_isbn import isbn13_to_isbn10, normalize_isbn
from common_json import fail_and_print, make_result, print_json, read_json_file
from common_markdown import inert_markdown

STAGE = "upsert_obsidian_note"
BEGIN_MARKER = "<!-- BOOK_CAPTURE:BEGIN AUTO -->"
END_MARKER = "<!-- BOOK_CAPTURE:END AUTO -->"
USER_MARKER = "<!-- BOOK_CAPTURE:USER_NOTES -->"

MetadataDict = Dict[str, Any]

# Generated headings and fallback text. Set BOOK_CAPTURE_NOTE_LANGUAGE=pt for
# Portuguese notes; anything else uses English.
NOTE_LABELS: Dict[str, Dict[str, str]] = {
    "en": {
        "summary": "Summary",
        "related": "Related",
        "fallback": "Book by {authors}, published by {publisher} ({year}).",
        "unknown_author": "unknown author",
        "unknown_publisher": "unknown publisher",
        "unknown_year": "unknown year",
    },
    "pt": {
        "summary": "Sinopse",
        "related": "Relacionados",
        "fallback": "Obra de {authors}, publicada por {publisher} ({year}).",
        "unknown_author": "autor desconhecido",
        "unknown_publisher": "editora desconhecida",
        "unknown_year": "ano desconhecido",
    },
}


def _note_labels() -> Dict[str, str]:
    language = get_env_str("BOOK_CAPTURE_NOTE_LANGUAGE", "en").lower()
    return NOTE_LABELS.get(language[:2], NOTE_LABELS["en"])

SHELF_BASE_TAGS: Dict[str, List[str]] = {
    "bios": ["biography"],
    "comics-manga-drawings": ["graphic-novel"],
    "cooking": ["cooking"],
    "cultura": ["culture"],
    "distopias": ["dystopia", "fiction"],
    "fantasia": ["fantasy", "fiction"],
    "fiction-general": ["fiction", "literary-fiction"],
    "historia-mitologia": ["history"],
    "horror-mistery": ["horror", "mystery", "fiction"],
    "mgmt-econ-psych": ["management", "economics", "psychology"],
    "mistério": ["mystery", "fiction"],
    "other": ["non-fiction"],
    "philosophy-essays": ["philosophy", "essays"],
    "politics-scipol": ["politics", "political-science"],
    "read": ["reading-list"],
    "romances-de-epoca": ["romance", "historical-fiction"],
    "sci-com": ["science", "technology"],
    "sci-fi": ["science-fiction"],
    "self-help": ["self-help", "personal-development"],
    "to-read": ["to-read"],
    "travel": ["travel"],
}

SEMANTIC_KEYWORD_TAGS: List[Tuple[str, str]] = [
    ("science fiction", "science-fiction"),
    ("sci fi", "science-fiction"),
    ("space opera", "space-opera"),
    ("cyberpunk", "cyberpunk"),
    ("dystopia", "dystopia"),
    ("post apocalyptic", "post-apocalyptic"),
    ("time travel", "time-travel"),
    ("first contact", "first-contact"),
    ("military science fiction", "military-sci-fi"),
    ("artificial intelligence", "ai-robotics"),
    ("robot", "ai-robotics"),
    ("manga", "manga"),
    ("graphic novel", "graphic-novel"),
    ("comics", "graphic-novel"),
    ("fantasy", "fantasy"),
    ("horror", "horror"),
    ("mystery", "mystery"),
    ("thriller", "thriller"),
    ("biography", "biography"),
    ("autobiography", "memoir"),
    ("memoir", "memoir"),
    ("philosophy", "philosophy"),
    ("politics", "politics"),
    ("economics", "economics"),
    ("management", "management"),
    ("psychology", "psychology"),
    ("history", "history"),
    ("mythology", "mythology"),
    ("culture", "culture"),
    ("science", "science"),
    ("technology", "technology"),
    ("innovation", "innovation"),
    ("ethics", "ethics"),
]


def _slugify_filename(value: str) -> str:
    text = unicodedata.normalize("NFKC", str(value or "Book")).strip()
    if not text:
        text = "Book"

    out_chars: List[str] = []
    for char in text:
        if char.isspace():
            out_chars.append(" ")
            continue

        category = unicodedata.category(char)
        if category and category[0] in {"L", "N", "M"}:
            out_chars.append(char)
        else:
            out_chars.append(" ")

    clean = "".join(out_chars)
    clean = re.sub(r"\s+", " ", clean).strip()
    clean = clean.rstrip(".")
    return clean or "Book"


def _as_str_list(values: Any) -> List[str]:
    if not isinstance(values, list):
        return []
    out: List[str] = []
    seen = set()
    for value in values:
        text = str(value).strip()
        if text and text not in seen:
            seen.add(text)
            out.append(text)
    return out


def _normalize_tag(value: str) -> str:
    tag = (value or "").strip().lower()
    if not tag:
        return ""
    tag = tag.replace("&", " and ")
    for token in ["/", "\\", "(", ")", "[", "]", "{", "}", ",", ":", ";", "!", "?", "'", '"', "`"]:
        tag = tag.replace(token, " ")
    tag = "-".join(tag.split())
    while "--" in tag:
        tag = tag.replace("--", "-")
    return tag.strip("-")


def _normalize_text(value: Any) -> str:
    text = unicodedata.normalize("NFKD", str(value or "")).lower()
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _dedupe_preserve(values: List[str]) -> List[str]:
    out: List[str] = []
    seen = set()
    for value in values:
        if not value:
            continue
        if value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def _clean_summary(value: Any) -> Optional[str]:
    text = str(value or "").strip().replace("\r\n", "\n").replace("\r", "\n")
    if not text:
        return None
    text = html.unescape(text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = text.strip()
    if len(text) > 1400:
        text = text[:1397].rstrip() + "..."
    return text or None


def _infer_semantic_tags(title: str, categories: List[str], description: Optional[str], shelf_norm: str) -> List[str]:
    tags: List[str] = []
    tags.extend(SHELF_BASE_TAGS.get(shelf_norm, []))

    text_parts = [title, " ".join(categories), description or ""]
    haystack = _normalize_text(" ".join(text_parts))

    for keyword, tag in SEMANTIC_KEYWORD_TAGS:
        if keyword in haystack:
            tags.append(tag)

    # Keep category-derived tags, but bounded to avoid noise.
    for category in categories:
        tag = _normalize_tag(category)
        if tag:
            tags.append(tag)

    series_name, _series_index = _series_info_from_title(title)
    if series_name:
        series_slug = _normalize_tag(series_name)
        if series_slug:
            tags.append(f"series-{series_slug}")

    return _dedupe_preserve([_normalize_tag(t) for t in tags if _normalize_tag(t)])


def _parse_year_from_date(value: Any) -> Optional[int]:
    text = str(value or "").strip()
    if not text:
        return None
    match = re.search(r"(\d{4})", text)
    if not match:
        return None
    year = int(match.group(1))
    if year < 1000 or year > 3000:
        return None
    return year


def _yaml_scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(str(value), ensure_ascii=False)


def _yaml_list(values: List[str]) -> str:
    if not values:
        return "[]"
    return "\n".join(f"  - {_yaml_scalar(item)}" for item in values)


def _safe_http_url(value: Any) -> Optional[str]:
    text = str(value or "").strip()
    if text.startswith("http://") or text.startswith("https://"):
        text = text.replace("http://", "https://")
        if "google" in text and "zoom=1" in text:
            text = text.replace("zoom=1", "zoom=2")
        return text
    return None


def _series_info_from_title(title: str) -> Tuple[Optional[str], Optional[str]]:
    # Ex: "Leviathan Wakes (The Expanse, #1)"
    m = re.search(r"\(([^\)#]+),\s*#([0-9]+)\)", title)
    if not m:
        return None, None
    return m.group(1).strip(), m.group(2).strip()


def _series_tag(value: str) -> str:
    text = re.sub(r"[^A-Za-z0-9]+", "", str(value or "").lower())
    return text.strip()


def _identity_text(value: Any) -> str:
    # Fuzzy title matching is not identity; retain accents and punctuation.
    return " ".join(unicodedata.normalize("NFKC", str(value or "")).casefold().split())


def _capture_key(metadata: MetadataDict) -> Optional[str]:
    url = urlparse(metadata.get("source_url") or "")
    provider = None
    if url.hostname == "openlibrary.org":
        match = re.match(r"^/(works/OL[0-9]+W|books/OL[0-9]+M)(?:/|$)", url.path)
        if match:
            provider = "openlibrary:" + match.group(1)
    elif url.hostname in {"books.google.com", "www.books.google.com"}:
        volume = parse_qs(url.query).get("id", [""])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]+", volume):
            provider = "google_books:" + volume
    authors = metadata.get("authors") or []
    if not provider and not authors:
        return None
    # Work IDs do not establish edition identity. Include available copy hints.
    parts = [provider or "title-author", _identity_text(metadata["title"]),
             [_identity_text(a) for a in authors],
             _identity_text(metadata.get("publisher")), metadata.get("year")]
    digest = hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode("utf-8")).hexdigest()
    return "capture-v1:" + digest


def _prepare_metadata(payload: MetadataDict) -> Tuple[Optional[str], Optional[str], Optional[MetadataDict], Optional[MetadataDict], Optional[str]]:
    """Accept envelope and raw metadata payload contracts."""
    if not isinstance(payload, dict):
        return None, None, None, None, "metadata payload must be a JSON object"

    if isinstance(payload.get("metadata"), dict):
        metadata = payload["metadata"]
    else:
        metadata = payload

    title = str(metadata.get("title") or "").strip()
    if not title:
        return None, None, None, None, "metadata payload missing title"

    isbn_value = (
        payload.get("isbn13")
        or payload.get("isbn_13")
        or payload.get("isbn")
        or metadata.get("isbn13")
        or metadata.get("isbn_13")
        or metadata.get("isbn")
    )
    isbn13 = normalize_isbn(str(isbn_value or ""))

    goodreads = payload.get("goodreads") if isinstance(payload.get("goodreads"), dict) else {}
    goodreads_book_id = str(
        payload.get("goodreads_book_id")
        or payload.get("book_id")
        or goodreads.get("book_id")
        or ""
    ).strip() or None

    categories_raw = _as_str_list(metadata.get("categories") or [])
    categories = _dedupe_preserve([_normalize_tag(value) for value in categories_raw if _normalize_tag(value)])

    published_date = str(metadata.get("published_date") or "").strip() or None
    explicit_year = _parse_year_from_date(metadata.get("year") or payload.get("year"))
    parsed_year = _parse_year_from_date(published_date)
    year = explicit_year or parsed_year

    clean_metadata: MetadataDict = {
        "authors": _as_str_list(metadata.get("authors") or []),
        "categories": categories,
        "cover_image": _safe_http_url(metadata.get("cover_image") or payload.get("cover")),
        "description": _clean_summary(metadata.get("description")),
        "language": str(metadata.get("language") or "").strip() or None,
        "page_count": metadata.get("page_count"),
        "published_date": published_date,
        "publisher": str(metadata.get("publisher") or "").strip() or None,
        "source": str(metadata.get("source") or payload.get("source") or "manual").strip() or "manual",
        "source_url": _safe_http_url(metadata.get("source_url")),
        "title": title,
        "year": year,
    }

    try:
        if clean_metadata["page_count"] is not None:
            clean_metadata["page_count"] = int(clean_metadata["page_count"])
            if clean_metadata["page_count"] < 1:
                clean_metadata["page_count"] = None
    except Exception:
        clean_metadata["page_count"] = None

    if not isbn13 and not goodreads_book_id:
        clean_metadata["capture_key"] = _capture_key(clean_metadata)
        if not clean_metadata["capture_key"]:
            return None, None, None, None, "non-ISBN capture requires a provider identity or title and author"

    shelf = str(payload.get("shelf") or goodreads.get("exclusive_shelf") or "inbox").strip().lower() or "inbox"
    shelf_norm = _normalize_tag(shelf)

    input_tags = _dedupe_preserve([_normalize_tag(value) for value in _as_str_list(payload.get("tags") or []) if _normalize_tag(value)])
    semantic_tags = _infer_semantic_tags(
        title=title,
        categories=categories_raw,
        description=clean_metadata.get("description"),
        shelf_norm=shelf_norm,
    )

    tags: List[str] = []
    for tag in input_tags + semantic_tags:
        if not tag:
            continue
        if tag == shelf_norm or tag == f"shelf-{shelf_norm}":
            continue
        if tag not in tags:
            tags.append(tag)

    if "book" not in tags:
        tags.insert(0, "book")

    # Keep tags rich but bounded and deterministic.
    tags = tags[:12]

    extras: MetadataDict = {
        "shelf": shelf,
        "tags": tags,
    }

    return isbn13, goodreads_book_id, clean_metadata, extras, None


def _render_managed_block(
    isbn13: Optional[str],
    goodreads_book_id: Optional[str],
    metadata: MetadataDict,
    extras: MetadataDict,
    related_links: Optional[List[str]] = None,
) -> str:
    isbn10 = isbn13_to_isbn10(isbn13) if isbn13 else None
    authors = metadata.get("authors") or []
    published_year = metadata.get("year") or _parse_year_from_date(metadata.get("published_date"))
    tags = extras.get("tags") or []
    labels = _note_labels()
    summary = _clean_summary(metadata.get("description"))
    if not summary:
        summary = labels["fallback"].format(
            authors=", ".join(authors) if authors else labels["unknown_author"],
            publisher=metadata.get("publisher") or labels["unknown_publisher"],
            year=str(published_year) if published_year else labels["unknown_year"],
        )

    frontmatter_lines = [
        "---",
        f"title: {_yaml_scalar(metadata['title'])}",
        "author:",
        _yaml_list(authors),
        f"publisher: {_yaml_scalar(metadata.get('publisher'))}",
        f"year: {_yaml_scalar(published_year)}",
        f"isbn_10: {_yaml_scalar(isbn10)}",
        f"isbn_13: {_yaml_scalar(isbn13)}",
        f"cover: {_yaml_scalar(metadata.get('cover_image'))}",
        f"shelf: {_yaml_scalar(extras.get('shelf'))}",
        f"source: {_yaml_scalar(metadata.get('source'))}",
        f"source_url: {_yaml_scalar(metadata.get('source_url'))}",
        "tags:",
        _yaml_list(tags),
    ]
    if goodreads_book_id:
        # Retain this compatible key even when ISBN identity is also known.
        frontmatter_lines.append(f"goodreads_book_id: {_yaml_scalar(goodreads_book_id)}")

    if metadata.get("capture_key"):
        frontmatter_lines.append("capture_key: " + _yaml_scalar(metadata["capture_key"]))

    frontmatter_lines.append("---")

    body_lines = [
        *frontmatter_lines,
        "",
        f"# {inert_markdown(metadata['title'])}",
        "",
        f"## {labels['summary']}",
        inert_markdown(summary),
    ]

    links = [link for link in (related_links or []) if link]
    if links:
        body_lines.extend([
            "",
            f"## {labels['related']}",
            *[f"- {link}" for link in links],
        ])

    return "\n".join(body_lines).strip() + "\n"


def _split_by_markers(content: str) -> Tuple[bool, str, str]:
    begin_idx = content.find(BEGIN_MARKER)
    end_idx = content.find(END_MARKER)
    if begin_idx == -1 or end_idx == -1 or end_idx < begin_idx:
        return False, "", content

    end_after = end_idx + len(END_MARKER)
    prefix = content[:begin_idx]
    suffix = content[end_after:]
    return True, prefix, suffix


def _extract_user_notes(existing: str) -> str:
    # Frontmatter and legacy generated blocks cannot impersonate user headings.
    fm_end = re.search(r"\r?\n---\r?\n", existing[4:]) if existing.startswith(("---\n", "---\r\n")) else None
    body_start = 4 + fm_end.end() if fm_end else 0
    body = existing[body_start:]
    boundary = re.search(r"(?m)^" + re.escape(USER_MARKER) + r"[ \t]*\r?$", body)
    heading = re.search(r"(?m)^## User Notes[ \t]*\r?$", body)
    legacy_begin = body.find(BEGIN_MARKER)
    # The earliest established user section wins over marker examples inside it.
    candidates = [(m.start(), kind, m) for kind, m in (("heading", heading), ("boundary", boundary)) if m]
    first = min(candidates, default=None, key=lambda item: item[0])
    if first and (legacy_begin < 0 or first[0] < legacy_begin):
        _, kind, match = first
        suffix = body[match.start():] if kind == "heading" else body[match.end():]
        return suffix[1:] if kind == "boundary" and suffix.startswith("\n") else suffix
    # Either user boundary inside an apparent old block is ambiguous (it
    # may be a marker example spanning personal text); retain the whole note.
    legacy_end = body.find(END_MARKER)
    if first and legacy_begin >= 0 and first[0] < legacy_end:
        return "## User Notes\n\n" + existing
    has_markers, prefix, suffix = _split_by_markers(existing)
    if has_markers:
        # Everything outside the old generated block is uncertain/personal,
        # including frontmatter; retain it rather than reclassifying it.
        return "## User Notes\n\n" + prefix + suffix
    return "## User Notes\n\n" + existing


_TEXT_CACHE: Dict[str, Tuple[Tuple[int, int], str]] = {}


def _read_text_exact(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return handle.read()


def _read_note_cached(path: Path) -> Optional[str]:
    """Read a note once per change; bulk migrations rescan the library per row."""
    try:
        stat = path.stat()
        signature = (stat.st_mtime_ns, stat.st_size)
        key = str(path)
        cached = _TEXT_CACHE.get(key)
        if cached and cached[0] == signature:
            return cached[1]
        # Library scans only derive ASCII identities and related-note hints. The
        # note being rewritten is read strictly by _read_text_exact instead.
        text = path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return None
    _TEXT_CACHE[key] = (signature, text)
    return text


def _identity_scalar(raw: str) -> Optional[str]:
    """Only simple scalar forms used by identity fields; not a YAML loader."""
    if raw.startswith('"'):
        value, end = json.JSONDecoder().raw_decode(raw)
        tail = raw[end:].strip()
        if tail and not tail.startswith("#"):
            raise ValueError("unsupported identity scalar suffix")
        return str(value) if value is not None else None
    if raw.startswith("'"):
        match = re.fullmatch(r"'((?:[^']|'')*)'\s*(?:#.*)?", raw)
        if not match:
            raise ValueError("invalid quoted identity scalar")
        return match[1].replace("''", "'")
    value = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
    return None if value in {"", "~", "null", "Null", "NULL", "None"} or value.startswith("#") else value


def _frontmatter_lookup(path: Path, key: str) -> Optional[str]:
    text = _read_note_cached(path)
    if text is None:
        return None
    lines = text.splitlines()
    if not lines:
        return None
    start = None
    for i, line in enumerate(lines[:20]):
        if line.strip() == "---":
            start = i
            break
    if start is None:
        return None

    for line in lines[start + 1 : start + 80]:
        if line.strip() == "---":
            break
        if line.startswith(f"{key}:"):
            raw = line.split(":", 1)[1].strip()
            return _identity_scalar(raw)
    return None


def _note_identity(path: Path) -> Tuple[Optional[str], Optional[str]]:
    isbns = {normalized for key in ("isbn_13", "isbn_10")
             if (normalized := normalize_isbn(_frontmatter_lookup(path, key) or ""))}
    if len(isbns) > 1:
        raise ValueError(f"note has conflicting ISBN identity: {path}")
    return next(iter(isbns), None), _frontmatter_lookup(path, "goodreads_book_id")


def _compatible_identity(path: Path, isbn13: Optional[str], goodreads_id: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    """Path selection does not authorize identity conflicts or downgrades."""
    known_isbn, known_gr = _note_identity(path)
    if ((known_isbn and isbn13 and known_isbn != isbn13) or
            (known_gr and goodreads_id and known_gr != goodreads_id)):
        raise ValueError(f"note has an incompatible identity: {path}")
    shared_key = bool((known_isbn and known_isbn == isbn13) or
                      (known_gr and known_gr == goodreads_id))
    if (known_isbn or known_gr) and not shared_key:
        raise ValueError(f"note has an incompatible identity (unrelated weaker key): {path}")
    return isbn13 or known_isbn, goodreads_id or known_gr


def _may_be_identity_match(path: Path, values: List[str]) -> bool:
    """Conservative raw check for a note whose identity fields cannot be parsed."""
    try:
        raw = path.name.encode("utf-8") + b"\n" + path.read_bytes()
    except OSError:
        return True
    compact = re.sub(rb"[\s-]", b"", raw)
    for value in values:
        # Whole-token match, so a short Goodreads ID is not found inside other numbers.
        token = re.compile(rb"(?<![0-9A-Za-z])" + re.escape(value.encode("utf-8")) + rb"(?![0-9A-Za-z])")
        if token.search(raw) or token.search(compact):
            return True
    return False


def _find_existing_note(vault_path: str, notes_dir: str, isbn13: Optional[str], goodreads_book_id: Optional[str], capture_key: Optional[str] = None, skipped: Optional[List[Path]] = None) -> Optional[Path]:
    root = Path(vault_path).expanduser() / Path(notes_dir)
    if not root.exists():
        return None

    wanted = [v for v in (isbn13, isbn13_to_isbn10(isbn13) if isbn13 else None, goodreads_book_id, capture_key) if v]
    isbn_matches, goodreads_matches, capture_matches = [], [], []
    for note_path in sorted(root.rglob("*.md")):
        if not _is_within_vault(note_path, vault_path):
            raise ValueError(f"existing note path escapes vault root: {note_path}")
        try:
            existing_isbn, existing_gr = _note_identity(note_path)
        except ValueError:
            # A malformed unrelated note must not block every capture. One that
            # mentions the requested identity may be the match, so stay strict.
            if _may_be_identity_match(note_path, wanted):
                raise
            if skipped is not None:
                skipped.append(note_path)
            continue
        if isbn13 and (existing_isbn == isbn13 or
                       (not existing_isbn and note_path.name.endswith(f"({isbn13}).md"))):
            isbn_matches.append(note_path)
        if goodreads_book_id and existing_gr == goodreads_book_id:
            goodreads_matches.append(note_path)
        if capture_key and not any(_frontmatter_lookup(note_path, k)
                                   for k in ("isbn_13", "isbn_10", "goodreads_book_id")):
            if _frontmatter_lookup(note_path, "capture_key") == capture_key:
                capture_matches.append(note_path)
    matches = isbn_matches or goodreads_matches or capture_matches
    if len(matches) > 1:
        raise ValueError("ambiguous identity: multiple existing notes match; choose --target-note")
    if matches:
        _compatible_identity(matches[0], isbn13, goodreads_book_id)
        return matches[0]
    return None



def _candidate_filename(metadata: MetadataDict) -> str:
    title = _slugify_filename(str(metadata.get("title") or "Book"))
    author = _slugify_filename((metadata.get("authors") or ["Unknown Author"])[0])
    publisher = _slugify_filename(str(metadata.get("publisher") or "Unknown Publisher"))
    year = metadata.get("year") or _parse_year_from_date(metadata.get("published_date"))
    year_text = str(year) if year else "Unknown Year"

    core = f"{title} - {author}".strip()
    suffix = f"({publisher}, {year_text})".strip()
    filename = f"{core} {suffix}".strip()
    filename = re.sub(r"\s+", " ", filename)
    return (filename or "Book") + ".md"


def _same_path(path_a: Path, path_b: Path) -> bool:
    return path_a.expanduser().resolve() == path_b.expanduser().resolve()


def _next_available_note_path(path: Path, ignore_path: Optional[Path] = None) -> Path:
    path = path.expanduser()
    ignore_resolved = ignore_path.expanduser().resolve() if ignore_path else None

    def _is_available(candidate: Path) -> bool:
        candidate_resolved = candidate.expanduser().resolve()
        if ignore_resolved is not None and candidate_resolved == ignore_resolved:
            return True
        return not candidate.exists() and not candidate.is_symlink()

    if _is_available(path):
        return path

    stem = path.stem
    suffix = path.suffix
    idx = 2
    while True:
        candidate = path.with_name(f"{stem} ({idx}){suffix}")
        if _is_available(candidate):
            return candidate
        idx += 1


def _build_note_path(
    isbn13: Optional[str],
    goodreads_book_id: Optional[str],
    metadata: MetadataDict,
    target_note: Optional[str],
    vault_path: str,
    notes_dir: str,
    skipped: Optional[List[Path]] = None,
) -> Tuple[Path, Optional[Path]]:
    if target_note:
        return Path(target_note).expanduser(), None

    existing = _find_existing_note(vault_path=vault_path, notes_dir=notes_dir, isbn13=isbn13, goodreads_book_id=goodreads_book_id, capture_key=metadata.get("capture_key"), skipped=skipped)
    if existing:
        canonical = existing.with_name(_candidate_filename(metadata))
        # Keep numbered collision suffixes stable on a re-run.
        suffix = existing.stem.removeprefix(canonical.stem)
        if re.fullmatch(r" \([0-9]+\)", suffix):
            return existing, existing
        return canonical, existing

    vault = Path(vault_path).expanduser()
    rel_dir = Path(notes_dir)
    base = vault / rel_dir / _candidate_filename(metadata)
    return _next_available_note_path(base), None


def _is_within_vault(note_path: Path, vault_path: str) -> bool:
    vault_root = Path(vault_path).expanduser().resolve()
    note_abs = note_path.expanduser().resolve()
    return note_abs == vault_root or vault_root in note_abs.parents


def _wiki_link(path: Path, vault_root: Path) -> str:
    rel = path.resolve().relative_to(vault_root.resolve())
    no_ext = rel.with_suffix("").as_posix()
    return f"[[{no_ext}]]"


def _parse_frontmatter_quick(path: Path) -> MetadataDict:
    data: MetadataDict = {"title": None, "author": [], "tags": []}
    text = _read_note_cached(path)
    if text is None:
        return data
    if not text.startswith("---\n"):
        return data
    end = text.find("\n---\n", 4)
    if end == -1:
        return data
    fm = text[4:end]

    # title
    m_title = re.search(r"^title:\s*(.+)$", fm, flags=re.M)
    if m_title:
        data["title"] = m_title.group(1).strip().strip('"')

    # author list
    m_author_block = re.search(r"^author:\s*\n((?:\s*-\s*.+\n?)*)", fm, flags=re.M)
    authors: List[str] = []
    if m_author_block:
        for line in m_author_block.group(1).splitlines():
            mm = re.match(r"\s*-\s*(.+)", line)
            if mm:
                authors.append(mm.group(1).strip().strip('"'))
    data["author"] = authors

    # tags list
    m_tags_block = re.search(r"^tags:\s*\n((?:\s*-\s*.+\n?)*)", fm, flags=re.M)
    tags: List[str] = []
    if m_tags_block:
        for line in m_tags_block.group(1).splitlines():
            mm = re.match(r"\s*-\s*(.+)", line)
            if mm:
                tags.append(_normalize_tag(mm.group(1).strip().strip('"')))
    data["tags"] = [t for t in tags if t]
    return data


_PROFILE_CACHE: Dict[str, Tuple[Tuple[int, int], Tuple[str, List[str], set]]] = {}


def _note_profile(path: Path) -> Optional[Tuple[str, List[str], set]]:
    """Normalized (title, authors, tags) of a note, cached until the file changes."""
    try:
        stat = path.stat()
    except Exception:
        return None
    signature = (stat.st_mtime_ns, stat.st_size)
    key = str(path)
    cached = _PROFILE_CACHE.get(key)
    if cached and cached[0] == signature:
        return cached[1]
    parsed = _parse_frontmatter_quick(path)
    profile = (
        _normalize_text(parsed.get("title") or path.stem),
        [_normalize_text(a) for a in (parsed.get("author") or []) if _normalize_text(a)],
        {_normalize_tag(t) for t in (parsed.get("tags") or []) if _normalize_tag(t)},
    )
    _PROFILE_CACHE[key] = (signature, profile)
    return profile


def _collect_related_links(
    note_path: Path,
    vault_path: str,
    notes_dir: str,
    metadata: MetadataDict,
    tags: List[str],
    limit_library: int = 4,
    limit_learnings: int = 2,
) -> List[str]:
    vault_root = Path(vault_path).expanduser().resolve()
    library_root = (vault_root / notes_dir).resolve()
    related_roots = [
        (vault_root / folder).resolve()
        for folder in get_env_csv("BOOK_CAPTURE_RELATED_DIRS", [])
    ]

    current_title = _normalize_text(metadata.get("title") or "")
    current_authors = [_normalize_text(a) for a in (metadata.get("authors") or []) if _normalize_text(a)]
    current_tags = {_normalize_tag(t) for t in tags if _normalize_tag(t) and _normalize_tag(t) != "book"}

    library_scored: List[Tuple[float, Path]] = []
    current_path = str(note_path.resolve())
    if library_root.exists() and _is_within_vault(library_root, vault_path):
        for candidate in library_root.rglob("*.md"):
            if not _is_within_vault(candidate, vault_path):
                raise ValueError(f"related note path escapes vault root: {candidate}")
            if str(candidate.resolve()) == current_path:
                continue
            profile = _note_profile(candidate)
            if profile is None:
                continue
            cand_title, cand_authors, cand_tags = profile

            score = 0.0
            if current_authors and cand_authors:
                if set(current_authors) & set(cand_authors):
                    score += 4.0
            if current_tags and cand_tags:
                score += min(2.0, float(len(current_tags & cand_tags)) * 0.6)
            if current_title and cand_title and current_title != cand_title:
                overlap = len(set(current_title.split()) & set(cand_title.split()))
                if overlap >= 2:
                    score += 0.8
            if score > 0:
                library_scored.append((score, candidate))

    library_scored.sort(key=lambda x: (-x[0], str(x[1]).lower()))
    library_links = [_wiki_link(path, vault_root) for _, path in library_scored[:limit_library]]

    learning_links: List[str] = []
    if related_roots and current_tags:
        learning_scored: List[Tuple[float, Path]] = []
        tag_tokens = set()
        for tag in current_tags:
            tag_tokens.update(_normalize_text(tag).split())
        candidates = [
            path
            for root in related_roots
            if root.exists() and (root == vault_root or vault_root in root.parents)
            for path in root.rglob("*.md")
            if _is_within_vault(path, vault_path)
        ]
        for candidate in candidates:
            name_tokens = set(_normalize_text(candidate.stem).split())
            overlap = len(tag_tokens & name_tokens)
            if overlap:
                learning_scored.append((float(overlap), candidate))
        learning_scored.sort(key=lambda x: (-x[0], str(x[1]).lower()))
        learning_links = [_wiki_link(path, vault_root) for _, path in learning_scored[:limit_learnings]]

    out = _dedupe_preserve(library_links + learning_links)
    return out


def _upsert_note_core(payload: MetadataDict, vault_path: str, notes_dir: str, target_note: Optional[str], dry_run: bool = False, refile_dir: Optional[str] = None) -> dict:
    if not vault_path.strip() or not Path(vault_path).expanduser().is_dir():
        return make_result(
            STAGE,
            ok=False,
            error="an existing vault directory is required (--vault-path or BOOK_CAPTURE_VAULT_PATH)",
            note_path=None,
        )
    isbn13, goodreads_book_id, metadata, extras, error = _prepare_metadata(payload)
    if error or metadata is None or extras is None:
        return make_result(STAGE, ok=False, error=error or "invalid metadata payload", note_path=None)

    skipped_notes: List[Path] = []
    note_path, matched_existing_path = _build_note_path(
        isbn13=isbn13,
        goodreads_book_id=goodreads_book_id,
        metadata=metadata,
        target_note=target_note,
        vault_path=vault_path,
        notes_dir=notes_dir,
        skipped=skipped_notes,
    )

    if refile_dir:
        note_path = Path(refile_dir) / note_path.name
        if matched_existing_path is None:
            note_path = _next_available_note_path(note_path)
    for candidate in (note_path, matched_existing_path):
        if candidate is not None and not _is_within_vault(candidate, vault_path):
            return make_result(STAGE, ok=False, error=f"target note path escapes vault root: {candidate}", note_path=str(candidate))
    note_path = note_path.expanduser().resolve()
    for ancestor in note_path.parents:
        if ancestor.exists() and not ancestor.is_dir():
            raise ValueError(f"destination ancestor is not a directory: {ancestor}")
    source = matched_existing_path.expanduser().resolve() if matched_existing_path else note_path
    if source.exists():
        isbn13, goodreads_book_id = _compatible_identity(source, isbn13, goodreads_book_id)
        if isbn13 or goodreads_book_id:
            metadata.pop("capture_key", None)
    moved = source != note_path
    if moved and (note_path.exists() or note_path.is_symlink()):
        return make_result(STAGE, ok=False, error=f"target note path already exists: {note_path}", note_path=str(note_path))
    existing_content = _read_text_exact(source) if source.exists() else None
    created = existing_content is None
    previous_note_path = str(source) if moved else None

    related_links = _collect_related_links(
        note_path=source,
        vault_path=vault_path,
        notes_dir=notes_dir,
        metadata=metadata,
        tags=extras.get("tags") or [],
    )

    managed = _render_managed_block(
        isbn13=isbn13,
        goodreads_book_id=goodreads_book_id,
        metadata=metadata,
        extras=extras,
        related_links=related_links,
    )
    user_notes = _extract_user_notes(existing_content) if existing_content is not None else "## User Notes\n"
    preserved_user_content = existing_content is not None
    new_content = managed.rstrip() + "\n\n" + USER_MARKER + "\n" + user_notes
    if not new_content.endswith("\n"):
        new_content += "\n"
    updated = existing_content != new_content
    if not dry_run and (updated or moved):
        try:
            publish_text(note_path, new_content, replace=not created and not moved,
                         source=source if moved else None)
        except PublicationError as exc:
            return make_result(STAGE, ok=False, error=f"note publication failed: {exc}",
                               note_path=str(note_path), previous_note_path=previous_note_path,
                               published=exc.published, cleanup_pending=exc.cleanup_pending)
        finally:
            for path in (source, note_path):
                _TEXT_CACHE.pop(str(path), None)
                _PROFILE_CACHE.pop(str(path), None)

    return make_result(
        STAGE,
        ok=True,
        error=None,
        note_path=str(note_path),
        dry_run=dry_run,
        capture_key=metadata.get("capture_key"),
        created=created,
        updated=updated,
        preserved_user_content=preserved_user_content,
        isbn13=isbn13,
        title=metadata["title"],
        shelf=extras.get("shelf"),
        tags=extras.get("tags") or [],
        related_links=related_links,
        moved=moved,
        previous_note_path=previous_note_path,
        warnings=[f"skipped note with unreadable identity fields: {path}" for path in skipped_notes],
    )


def _resolve_upsert_args(*args: Any, **kwargs: Any) -> Tuple[Optional[MetadataDict], str, str, Optional[str], Optional[str]]:
    """Support both canonical and legacy/test call patterns."""
    payload = kwargs.get("payload") or kwargs.get("book")
    target_note = kwargs.get("target_note") or kwargs.get("note_path") or kwargs.get("path") or kwargs.get("file_path")
    vault_path = kwargs.get("vault_path") or get_env_str("BOOK_CAPTURE_VAULT_PATH", "")
    notes_dir = kwargs.get("notes_dir") or get_env_str("BOOK_CAPTURE_NOTES_DIR", "Books")

    if len(args) == 4 and isinstance(args[0], dict):
        payload = args[0]
        vault_path = str(args[1])
        notes_dir = str(args[2])
        target_note = str(args[3]) if args[3] else None
    elif len(args) == 3 and isinstance(args[0], dict):
        payload = args[0]
        vault_path = str(args[1])
        notes_dir = str(args[2])
    elif len(args) >= 2:
        a0, a1 = args[0], args[1]
        if isinstance(a0, (str, Path)) and isinstance(a1, dict):
            target_note = str(a0)
            payload = a1
        elif isinstance(a0, dict) and isinstance(a1, (str, Path)):
            payload = a0
            target_note = str(a1)
    elif len(args) == 1:
        if isinstance(args[0], dict):
            payload = args[0]
        elif isinstance(args[0], (str, Path)):
            target_note = str(args[0])

    if payload is None:
        return None, str(vault_path), str(notes_dir), str(target_note) if target_note else None, "missing payload/book argument"

    if not isinstance(payload, dict):
        return None, str(vault_path), str(notes_dir), str(target_note) if target_note else None, "payload/book must be a JSON object"

    return payload, str(vault_path), str(notes_dir), str(target_note) if target_note else None, None


def upsert_note(*args: Any, **kwargs: Any) -> dict:
    """Public upsert entrypoint.

    Canonical call:
      upsert_note(payload=<dict>, vault_path=<str>, notes_dir=<str>, target_note=<str|None>)

    Also accepts legacy/test patterns such as:
      upsert_note(note_path, payload)
      upsert_note(payload, note_path)
      upsert_note(note_path=<path>, book=<dict>)
    """
    payload, vault_path, notes_dir, target_note, error = _resolve_upsert_args(*args, **kwargs)
    if error or payload is None:
        return make_result(STAGE, ok=False, error=error or "invalid arguments", note_path=None)
    try:
        return _upsert_note_core(payload=payload, vault_path=vault_path, notes_dir=notes_dir, target_note=target_note, dry_run=bool(kwargs.get("dry_run", False)), refile_dir=kwargs.get("refile_dir"))
    except (OSError, UnicodeError, ValueError) as exc:
        return make_result(STAGE, ok=False, error=f"note planning/write failed: {exc}", note_path=target_note)


def _self_check() -> dict:
    payload = {
        "isbn13": "9780201633610",
        "shelf": "sci-com",
        "metadata": {
            "title": "Design Patterns",
            "authors": ["Gamma", "Helm", "Johnson", "Vlissides"],
            "publisher": "Addison-Wesley",
            "published_date": "1994",
            "source": "self_check",
            "description": "Classic software engineering patterns reference.",
        },
        "tags": ["software", "patterns"],
    }
    isbn13, goodreads_book_id, metadata, extras, error = _prepare_metadata(payload)
    ok = bool((isbn13 or goodreads_book_id) and metadata and extras and not error)
    return make_result(
        STAGE,
        ok=ok,
        error=error,
        checks={
            "prepared_isbn13": isbn13,
            "prepared_title": metadata.get("title") if metadata else None,
            "prepared_year": metadata.get("year") if metadata else None,
            "prepared_shelf": extras.get("shelf") if extras else None,
            "has_book_tag": "book" in (extras.get("tags") or []) if extras else False,
        },
    )


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-json", help="Path to metadata JSON, or - for stdin (resolve_metadata output)")
    parser.add_argument("--vault-path", default=get_env_str("BOOK_CAPTURE_VAULT_PATH", ""), help="Obsidian vault root (required)")
    parser.add_argument("--notes-dir", default=get_env_str("BOOK_CAPTURE_NOTES_DIR", "Books"), help="Notes directory inside vault")
    parser.add_argument("--target-note", default=get_env_str("BOOK_CAPTURE_TARGET_NOTE", ""), help="Optional explicit note path")
    parser.add_argument("--self-check", action="store_true", help="Run internal quick checks")
    args = parser.parse_args(argv)

    if args.self_check:
        result = _self_check()
        print_json(result)
        return 0 if result.get("ok") else 1

    if not args.metadata_json:
        return fail_and_print(STAGE, "--metadata-json is required", note_path=None)

    try:
        payload = json.load(sys.stdin) if args.metadata_json == "-" else read_json_file(args.metadata_json)
    except Exception as exc:
        return fail_and_print(STAGE, f"failed to read metadata JSON: {exc}", note_path=None)

    result = upsert_note(
        payload=payload,
        vault_path=args.vault_path,
        notes_dir=args.notes_dir,
        target_note=args.target_note or None,
    )
    print_json(result)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
