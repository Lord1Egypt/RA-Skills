#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown", "beautifulsoup4", "pymdown-extensions", "playwright"]
# ///
"""Export a Markdown article for X Articles.

X's post composer is plain text; the Article editor is rich text and accepts an
HTML paste. This builds that paste: prose with real headings and lists, fenced
code, media placeholders, an ordered asset manifest, and assembly instructions.

It never posts. Tables become bullet lists by default; --tables image
screenshots them instead.
"""

from __future__ import annotations

import argparse
from html import escape
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path

import markdown
from bs4 import BeautifulSoup, NavigableString, Tag

BASE = "https://github.com/j3ffyang/ai-thoughts/blob/main/docs/"
NUMBERED_SECTION = re.compile(r"(?:[〇零一二三四五六七八九十百千]+、|\d+(?:、|[.)]\s+))")

def _default_out(source: Path, name: str) -> Path:
    """Where a converter artifact lands.

    docs/ holds articles and their translations only. Every converter output is
    regenerable, so for an article there it goes to exports/ at the repo root.
    """
    if source.parent.name == "docs":
        return source.parent.parent / "exports" / name
    return source.with_name(name)

def article_document(md_text: str) -> tuple[BeautifulSoup, str]:
    """Keep prose rich and parse nested fences without syntax-highlighting markup."""
    fragment = markdown.markdown(
        TRANSLATION_HEADER.sub("", FRONTMATTER.sub("", md_text, count=1)),
        extensions=["extra", "sane_lists", "nl2br", "pymdownx.highlight", "pymdownx.superfences"],
        extension_configs={"pymdownx.highlight": {"use_pygments": False}},
    )
    soup = BeautifulSoup(fragment, "html.parser")
    heading = soup.find("h1")
    title = heading.get_text() if heading else ""
    if heading:
        heading.decompose()
    for tag in soup.find_all(["h1", "h4", "h5", "h6"]):
        tag.name = "h2" if tag.name == "h1" else "h3"
    for link in soup.find_all("a", href=True):
        link["href"] = urllib.parse.urljoin(BASE, link["href"])
    return soup, title

def table_to_list(table: Tag, soup: BeautifulSoup, source_dir: Path) -> Tag:
    """The Article editor has no table. Each row becomes one bullet: the first
    cell bolded, the rest joined with a middle dot — the shape the Medium and
    LinkedIn converters use, and far cheaper than one PNG per table."""
    ul = soup.new_tag("ul")
    for tr in table.find_all("tr"):
        cells = [_squash(inline_text(c, [], source_dir)) for c in tr.find_all(["th", "td"])]
        cells = [c for c in cells if c]
        if not cells:
            continue
        li = soup.new_tag("li")
        first = soup.new_tag("strong")
        first.string = cells[0]
        li.append(first)
        if len(cells) > 1:
            li.append(NavigableString(" — " + " · ".join(cells[1:])))
        ul.append(li)
    return ul

def export_article(source: Path, out: Path,
                   article_code: str = "fenced", tables: str = "list") -> int:
    """Write an HTML body and ordered assets for manual assembly in X Articles."""
    soup, title = article_document(source.read_text(encoding="utf-8"))
    out.parent.mkdir(parents=True, exist_ok=True)
    assets = out.parent / f"{out.stem}-assets"
    assets.mkdir(parents=True, exist_ok=True)
    items: list[dict] = []
    counts = {"code": 0, "table": 0, "image": 0}

    # One document-order walk keeps placeholder IDs and assembly instructions aligned.
    for tag in list(soup.find_all(["pre", "table", "img"])):
        # Images inside a table are included in its screenshot, not separate blocks.
        if tag.find_parent("table"):
            continue
        if tag.name == "table" and tables != "image":
            tag.replace_with(table_to_list(tag, soup, source.parent))
            continue
        kind = {"pre": "code", "table": "table", "img": "image"}[tag.name]
        counts[kind] += 1
        identifier = f"{kind.upper()}-{counts[kind]:02d}"
        item = {"id": identifier, "kind": kind}
        if kind == "code":
            holder = tag.find("code") or tag
            code = holder.get_text()
            classes = [*tag.get("class", []), *holder.get("class", [])]
            language = next((c.removeprefix("language-") for c in classes
                             if c.startswith("language-")), "")
            fence_language = {"sh": "bash", "shell": "bash"}.get(language.lower(), language)
            language = {"sh": "Bash", "bash": "Bash", "shell": "Bash",
                        "sql": "SQL"}.get(language.lower(), language or "Plain text")
            path = assets / f"{identifier.lower()}.txt"
            path.write_text(code, encoding="utf-8")
            item.update(path=str(path.resolve()), language=language, presentation=article_code)
            if article_code == "fenced":
                # Keep the exact structure tested in the Article editor. These
                # fences remain visible text; they do not create native panels.
                longest = max((len(m.group()) for m in re.finditer(r"`+", code)), default=0)
                fence = "`" * max(3, longest + 1)
                pre = soup.new_tag("pre")
                content = soup.new_tag("code")
                if fence_language:
                    content["class"] = [f"language-{fence_language}"]
                content.string = f"{fence}{fence_language}\n{code.rstrip(chr(10))}\n{fence}"
                pre.append(content)
                tag.replace_with(pre)
                items.append(item)
                continue
            label = f"【{identifier}: Insert → Code · {language}】"
        elif kind == "table":
            path = assets / f"{identifier.lower()}.png"
            render_block_png(tag, path, "table")
            item.update(path=str(path.resolve()), alt="Table screenshot")
            label = f"【{identifier}: Insert → Media】"
        else:
            src = tag.get("src", "")
            item["alt"] = tag.get("alt", "")
            if urllib.parse.urlparse(src).scheme or src.startswith("//"):
                raise ValueError(f"Article image needs a local upload file: {src}")
            path = (source.parent / urllib.parse.unquote(src)).resolve()
            if not path.is_file():
                raise ValueError(f"Missing article image: {path}")
            item["path"] = str(path)
            label = f"【{identifier}: Insert → Media】"
        items.append(item)
        placeholder = soup.new_tag("span" if kind == "image" else "p")
        placeholder.string = label
        tag.replace_with(placeholder)

    # Remove serialization-only whitespace. <p> separates paragraphs; <br> keeps
    # soft line breaks. Do not paste literal newlines between HTML block elements.
    for node in list(soup.find_all(string=True)):
        if not node.strip() and "\n" in node and not node.find_parent(["pre", "code"]):
            node.extract()
    for node in soup.find_all(True):
        # No styling wrappers or renderer classes are needed in the paste payload.
        for attr in list(node.attrs):
            if attr not in ("href", "title") and not (attr == "class" and node.name == "code"):
                del node[attr]
    for heading in soup.find_all("h2"):
        if NUMBERED_SECTION.match(heading.get_text(strip=True)):
            heading.name = "strong"
            heading.wrap(soup.new_tag("p"))
    fragment = (f'<!doctype html>\n<html><head><meta charset="utf-8"><title>{escape(title)}</title>'
                f'</head><body>\n{soup}\n</body></html>\n')
    out.write_text(fragment, encoding="utf-8")
    manifest = out.with_suffix(".json")
    manifest.write_text(json.dumps({"title": title, "body": str(out.resolve()),
                                    "articleCode": article_code,
                                    "items": items}, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    guide = out.with_name(f"{out.stem}-instructions.md")
    lines = [
        "# X Articles assembly", "", f"Title: {title}", "",
        "1. Enter the title in the article title field.",
        f"2. Open `{out.name}` in a browser.",
        "3. Click inside the rendered page. Press Ctrl+A, then Ctrl+C.",
        "4. Paste with Ctrl+V into an empty article body.",
        "5. Replace each placeholder at its position, in the order below.", "",
        *([
        "Code is already in the body as visible fences with language labels.",
        "These are plain-text code groups, not native syntax-highlighted panels.",
        "The code files below are reference copies. No manual code insertion is needed.", "",
        ] if article_code == "fenced" else [
        "For code, delete the placeholder text without removing its paragraph.",
        "Keep the cursor there.",
        "Choose Insert → Code.",
        "Select the indicated language.",
        "Paste the entire code file as plain text.",
        "If a language is unavailable, select a suitable editor option manually.",
        "Click Insert.", "",
        ]),
        "For each image (and any table screenshot), replace the placeholder through Insert → Media.",
        ("Tables are already in the body as bullet lists." if not counts["table"]
         else "Tables use screenshots. Native table insertion has not been tested."),
        "Review the assembled draft before publishing.", "",
    ]
    for item in items:
        details = item.get("language", item.get("alt", ""))
        lines.append(f"- {item['id']} — {details}: `{item['path']}`")
    guide.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"article: {out}\ntitle: {title}\ninstructions: {guide}\nmanifest: {manifest}")
    print(f"blocks: {counts['code']} code, {counts['table']} tables, {counts['image']} images")
    print(f"Open {out.resolve().as_uri()} in a browser. Copy the rendered page, then paste into X. " + (
        "Code is included as literal fences; replace media placeholders."
        if article_code == "fenced" else
        "Assemble native code blocks through Insert → Code."))
    return 0

FRONTMATTER = re.compile(r"\A---\n.*?\n---\n", re.S)

TRANSLATION_HEADER = re.compile(
    r"^(?:>\s*)?(?:繁体版|簡體版|简体版)：.*$\n?|^\*\*原文：\*\*.*$\n?",
    re.M,
)

def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()

def inline_text(tag: Tag, images: list[Path], source_dir: Path) -> str:
    """Flatten inline markup to plain text, collecting any images found."""
    out: list[str] = []
    for child in tag.children:
        if isinstance(child, NavigableString):
            out.append(str(child))
            continue
        if not isinstance(child, Tag):
            continue
        name = child.name
        if name == "img":
            src = child.get("src", "")
            if src and not src.startswith(("http://", "https://", "data:")):
                images.append((source_dir / src).resolve())
            continue
        if name == "a":
            href = child.get("href", "")
            label = _squash(child.get_text())
            if href and not href.startswith(("#", "mailto:")):
                if href.startswith(("http://", "https://")):
                    out.append(f"{label} ({href})" if label and label != href else href)
                    continue
                out.append(f"{label} ({BASE.rstrip('/')}/{href.lstrip('./')})"
                           if label and label != href else href)
                continue
            out.append(label)
            continue
        if name == "code":
            out.append(f"`{child.get_text()}`")
            continue
        out.append(inline_text(child, images, source_dir))
    return "".join(out)

def _block_page(fragment: str, kind: str) -> str:
    """A minimal page that renders one block the way its screenshot should look."""
    if kind == "code":
        style = (
            "body { margin: 0; background: #fff; }"
            "pre { display: inline-block; margin: 16px; padding: 14px 18px;"
            " background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 6px;"
            " font: 14px/1.55 ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;"
            " color: #111; white-space: pre; }"
        )
    else:
        style = (
            "body { margin: 0; background: #fff;"
            " font: 15px/1.45 -apple-system, 'Segoe UI', Roboto, sans-serif; }"
            "table { border-collapse: collapse; margin: 16px; }"
            "th, td { border: 1px solid #c9ced6; padding: 8px 14px;"
            " text-align: left; vertical-align: top; }"
            "th { background: #f2f5f8; }"
            "code { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }"
        )
    return (
        '<!doctype html><html><head><meta charset="utf-8">'
        f"<style>{style}</style></head><body>{fragment}</body></html>"
    )

def render_block_png(tag: Tag, out: Path, kind: str) -> None:
    """Screenshot one code block or table with headless Chromium, then trim it.

    The sibling skills draw tables this way; X needs the same trick for code,
    because X renders neither. Chromium renders at 2x for crisp text and
    ImageMagick trims the surplus window.
    """
    out = out.resolve()
    width = 900
    if kind == "table":
        rows = tag.find_all("tr")
        cols = max((len(r.find_all(["th", "td"])) for r in rows), default=1)
        width = max(900, 300 * cols)
    src = out.with_name(f".{out.stem}.src.html")
    shot = out.with_name(f".{out.stem}.shot.png")
    src.write_text(_block_page(str(tag), kind), encoding="utf-8")
    subprocess.run(
        ["chromium", "--headless", "--no-sandbox", "--disable-gpu",
         "--hide-scrollbars", "--force-device-scale-factor=2",
         f"--window-size={width},4000", f"--screenshot={shot}",
         src.as_uri()],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        timeout=120, check=True,
    )
    # Trim, cap the long edge at twice the widest display width, drop metadata
    # and palette-reduce: a table or code block is flat colour, so 64 colours is
    # visually free. The filename never changes — the bytes are uploaded.
    subprocess.run(
        ["magick", str(shot), "-trim", "+repage",
         "-bordercolor", "white", "-border", "12",
         "-resize", "1600x>", "-strip", "-colors", "64", str(out)],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        timeout=60, check=True,
    )
    for leftover in (src, shot):
        leftover.unlink(missing_ok=True)

def export_text(source: Path, out: Path, clip: bool) -> int:
    soup, title = article_document(source.read_text(encoding="utf-8"))
    lines = [title] if title else []
    images: list[Path] = []
    for tag in soup.find_all(True, recursive=False):
        if tag.name == "pre":
            lines.append(tag.get_text().rstrip("\n"))
        elif tag.name in ("ul", "ol"):
            for i, item in enumerate(tag.find_all("li", recursive=False), 1):
                prefix = f"{i}." if tag.name == "ol" else "•"
                lines.append(f"{prefix} {_squash(inline_text(item, images, source.parent))}")
        elif tag.name == "table":
            for row in tag.find_all("tr"):
                cells = row.find_all(["th", "td"])
                lines.append(" | ".join(_squash(inline_text(cell, images, source.parent)) for cell in cells))
        else:
            text = _squash(inline_text(tag, images, source.parent))
            if not text:
                continue
            if tag.name in ("h2", "h3") and NUMBERED_SECTION.match(text):
                text = f"【{text}】"
            elif tag.name == "blockquote":
                text = f"> {text}"
            lines.append(text)
    lines.extend(f"  [image: {image.name}]" for image in images)
    payload = ("\n".join(lines) + "\n").encode("utf-8")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(payload)
    print(f"text: {out}")
    if clip:
        subprocess.run(["wl-copy", "--type", "text/plain"], input=payload, check=True)
    return 0


def copy_rendered_page(path: Path) -> None:
    from playwright.sync_api import Error, sync_playwright

    chromium = shutil.which("chromium")
    if not chromium:
        raise ValueError("HTML --clip needs Chromium on PATH")
    if not shutil.which("wl-paste"):
        raise ValueError("HTML --clip needs wl-paste to verify the Wayland clipboard")
    if not sys.stdin.isatty():
        raise ValueError("Run HTML --clip in an interactive terminal to keep the clipboard available")
    try:
        with sync_playwright() as playwright:
            # XWayland can publish a clipboard offer without a physical input event.
            platform = "x11" if os.environ.get("DISPLAY") else "wayland"
            browser = playwright.chromium.launch(executable_path=chromium, headless=False,
                                                 args=[f"--ozone-platform={platform}"])
            page = browser.new_page(java_script_enabled=False, offline=True,
                                    permissions=["clipboard-write"])
            page.goto(path.resolve().as_uri())
            page.bring_to_front()
            expected = page.evaluate("""async () => {
                const range = document.createRange();
                range.selectNodeContents(document.body);
                const selection = window.getSelection();
                selection.removeAllRanges();
                selection.addRange(range);
                const text = selection.toString();
                const body = document.createElement("div");
                body.append(range.cloneContents());
                await navigator.clipboard.write([new ClipboardItem({
                    "text/html": new Blob([body.innerHTML], {type: "text/html"}),
                    "text/plain": new Blob([text], {type: "text/plain"})
                })]);
                return {text, html: body.innerHTML};
            }""")
            original = BeautifulSoup(expected["html"], "html.parser")
            # The compositor can publish the new MIME offer after clipboard.write resolves.
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                plain, html = [subprocess.run(["wl-paste", "--no-newline", "--type", mime],
                                              capture_output=True, timeout=5)
                               for mime in ("text/plain", "text/html")]
                if not (plain.returncode or html.returncode) and plain.stdout == expected["text"].encode():
                    copied = BeautifulSoup(html.stdout.decode("utf-8"), "html.parser")
                    if (list(copied.stripped_strings) == list(original.stripped_strings)
                            and copied.find_all("strong") == original.find_all("strong")):
                        break
                time.sleep(0.1)
            else:
                raise ValueError("Wayland clipboard did not match the rendered article")
            input("Verified HTML and plain text. Paste into X with Ctrl+V, then press Enter here: ")
    except (Error, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"Chromium clipboard copy failed: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Export a Markdown article for X Articles.")
    ap.add_argument("source", type=Path, help="Markdown article")
    modes = ap.add_mutually_exclusive_group()
    modes.add_argument("--article", action="store_true", help="export browser-copy HTML (default)")
    modes.add_argument("--text", action="store_true", help="export plain text with bracketed headings")
    ap.add_argument("--out", type=Path, help="output file (.txt or .html)")
    ap.add_argument("--tables", choices=("list", "image"),
                    help="list: one bullet per row (default); image: one screenshot per table")
    ap.add_argument("--article-code", choices=("fenced", "native"),
                    help="fenced: literal fences in the body (default); native: placeholders plus code files")
    ap.add_argument("--clip", action="store_true", help="also copy the export to the Wayland clipboard")
    args = ap.parse_args(argv)

    if args.text and (args.tables or args.article_code):
        ap.error("--tables and --article-code are HTML options")
    suffix = "-twitter.txt" if args.text else "-twitter-article.html"
    out = args.out or _default_out(args.source, args.source.stem + suffix)
    if out.suffix.lower() != Path(suffix).suffix:
        ap.error(f"--out must use a {Path(suffix).suffix} filename")
    if not args.source.is_file():
        print(f"no such file: {args.source}", file=sys.stderr)
        return 1
    try:
        if not args.text:
            export_article(args.source, out, args.article_code or "fenced", args.tables or "list")
            if args.clip:
                copy_rendered_page(out)
            return 0
        return export_text(args.source, out, args.clip)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"article export failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
