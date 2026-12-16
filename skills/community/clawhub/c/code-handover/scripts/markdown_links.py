"""Markdown link rules for a handover folder and the delivery check."""

import os
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from source_scope import link_or_junction


NOTE = re.compile(r"(?:details/)?(?:flows/)?[a-z0-9]+(?:-[a-z0-9]+)*\.md")
DEFINITION = re.compile(r"^[ ]{0,3}\[([^\]\n]+)\]:[ \t]*(.*)$", re.M)
REFERENCE = re.compile(r"\[([^\]\n]*)\](?:\[([^\]\n]*)\])?(?!\()", re.M)
CODE = re.compile(r"^[ ]{0,3}(?P<fence>\x60{3,}|~{3,})[^\n]*\n.*?^(?P=fence)[ \t]*$|(?P<tick>\x60+)[^\n]*?(?P=tick)", re.M | re.S)


def note_path(output, name):
    if (not isinstance(name, str) or not NOTE.fullmatch(name)
            or re.fullmatch(r"con|prn|aux|nul|com[1-9]|lpt[1-9]", Path(name).stem)):
        raise ValueError(f"Invalid note name: {name}")
    path = output / name
    ancestry = [path, *(parent for parent in path.parents if parent.is_relative_to(output))]
    ancestry.insert(0, path.parent / ".code-handover")  # `save` writes the evidence record here
    ancestry.insert(0, path.parent / ".code-handover" / f"{path.name}.json")
    for part in reversed(ancestry):
        if os.path.lexists(part) and link_or_junction(part):
            raise ValueError(f"Linked output path: {part}")
    return path


def destination(text):
    text = text.lstrip()
    if text.startswith("<"):
        end = text.find(">")
        if end < 0:
            raise ValueError("Unclosed Markdown link destination")
        return text[1:end]
    depth = 0
    chars = []
    for char in text:
        if char.isspace() or (char == ")" and not depth):
            break
        depth += (char == "(") - (char == ")")
        chars.append(char)
    if depth:
        raise ValueError("Unbalanced parentheses in Markdown link")
    return "".join(chars)


def file_links(body, note, output, source, *, portable=False, fragments=None):
    output = output.resolve()
    markdown = CODE.sub("", body)
    if portable and re.search(r"https?://|file://|(?<!\w)www\.|<\s*(?:a|img)\b", markdown, re.I):
        raise ValueError(f"Use Markdown links inside the handover folder and cite source as text: {note.name}")
    definitions = {m[1].casefold(): m[2] for m in DEFINITION.finditer(markdown)}
    markdown = DEFINITION.sub("", markdown)
    targets = [destination(markdown[m.end():]) for m in re.finditer(r"\]\(", markdown)]
    for match in REFERENCE.finditer(markdown):
        label = (match[2] or match[1]).casefold()
        if label in definitions:
            targets.append(destination(definitions[label]))
        elif match[2] is not None:
            raise ValueError(f"Unknown link reference in {note.name}: {label}")
    result = set()
    for target in targets:
        dest = urlsplit(target)
        local = unquote(dest.path)
        if portable and (dest.netloc or dest.scheme or local.startswith(("/", "\\")) or "\\" in local):
            raise ValueError(f"Use a relative link inside the handover folder in {note.name}: {target}")
        if dest.netloc or dest.scheme or not (dest.path or dest.fragment):
            continue
        path = (note.parent / local).resolve() if local else note
        if not path.is_relative_to(output) and (portable or not path.is_relative_to(source)):
            raise ValueError(f"Link outside handover folder in {note.name}: {dest.path}")
        if portable:
            relative = path.relative_to(output)
            image_dir = relative.parts[:1] == ("assets",) or relative.parts[:2] == ("details", "assets")
            if not NOTE.fullmatch(relative.as_posix()) and not (
                    image_dir and relative.suffix.lower() in {".svg", ".png"}):
                raise ValueError(f"Link to a handover note or image in {note.name}: {dest.path}")
        result.add(path)
        if fragments is not None and dest.fragment and path.suffix == ".md":
            fragments.append((path, unquote(dest.fragment)))
    return result


def heading_ids(body):
    ids = set()
    for match in re.finditer(r"^ {0,3}#{1,6}[ \t]+(.+)$", CODE.sub(
            lambda m: "" if m["fence"] else m[0].strip("\x60"), body), re.M):
        heading = re.sub(r"[ \t]+#+[ \t]*$", "", match[1]).strip().lower()
        heading = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", heading)
        base = re.sub(r"[^\w -]", "", heading).replace(" ", "-")
        slug = base
        n = 0
        while slug in ids:
            n += 1
            slug = f"{base}-{n}"
        ids.add(slug)
    return ids


FENCE = re.compile(r"^ {0,3}(\x60{3,}(?=[^\x60\n]*$)|~{3,})[ \t]*(\w*)")
MERMAID_PAIRS = (re.compile(r"\[(?![(/\\])([^\[\]]*)\]"), re.compile(r"\{([^{}]*)\}"), re.compile(r"\|([^|]*)\|"))


def block_errors(body, name):
    """Code blocks that never close, and flowchart labels that stop Mermaid from drawing anything."""
    errors = []
    fence, opened, language, flowchart = None, 0, "", False
    for number, line in enumerate(body.split("\n"), 1):
        if fence is None:
            match = FENCE.match(line)
            if match:
                fence, language, opened, flowchart = match[1], match[2].lower(), number, False
            continue
        closing = line.strip()
        if len(closing) >= len(fence) and set(closing) == {fence[0]}:
            fence = None
        elif language == "mermaid":
            flowchart = flowchart or re.match(r"\s*(?:flowchart|graph)\b", line) is not None
            plain = re.sub(r'"[^"]*"', "", line.partition("%%")[0])
            if flowchart and any("(" in label[1] or ")" in label[1]
                                 for pair in MERMAID_PAIRS for label in pair.finditer(plain)):
                errors.append(f'Quote the Mermaid label with parentheses in {name}:{number}, as in A["text (detail)"]')
    if fence is not None:
        errors.append(f"Code block is never closed in {name}:{opened}")
    return errors


def verified_links(body, note, output, planned, headings, issues=None):
    fragments = []
    errors = block_errors(body, note.name)
    targets = file_links(body, note, output, output, portable=True, fragments=fragments)
    for target in sorted(targets):
        if target not in planned and not target.is_file():
            errors.append(f"Broken file link in {note.name}: {target.relative_to(output)}")
    for target, fragment in fragments:
        if target not in headings:
            if target not in planned and not target.is_file():
                continue
            target_body = planned[target] if target in planned else target.read_text(encoding="utf-8-sig")
            headings[target] = heading_ids(target_body)
        if fragment not in headings[target]:
            errors.append(f"Unknown heading in {note.name}: {target.relative_to(output)}#{fragment}")
    if issues is not None:
        issues.extend(errors)
    elif errors:
        raise ValueError("\n".join(errors))
    return targets


def validate_delivery(output):
    """Read published Markdown and assets using only the delivery directory."""
    index = note_path(output, "index.md")
    notes = [index]
    headings, images, issues = {}, set(), {}
    for path in notes:
        name = path.relative_to(output).as_posix()
        try:
            body = path.read_text(encoding="utf-8-sig")
            problems = []
            targets = verified_links(body, path, output, {}, headings, problems)
            for target in sorted(targets):
                if not target.is_file():
                    continue
                if target.suffix == ".md" and target not in notes:
                    notes.append(target)
                elif target.suffix.lower() in {".png", ".svg"}:
                    images.add(target)
            if path != index and index not in targets:
                problems.append("Missing return link to index.md")
            if problems:
                issues[name] = "\n".join(problems)
        except (ValueError, OSError) as error:
            issues[name] = str(error)
    for image in sorted(images):
        try:
            if image.suffix.lower() == ".svg":
                if ElementTree.parse(image).getroot().tag.split("}")[-1] != "svg":
                    raise ValueError("Expected an SVG root element")
            else:
                with image.open("rb") as stream:
                    if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                        raise ValueError("Invalid PNG signature")
        except (ElementTree.ParseError, OSError, ValueError) as error:
            issues[image.relative_to(output).as_posix()] = str(error)
    return {"notes_checked": [p.relative_to(output).as_posix() for p in notes],
            "images_checked": len(images), "delivery_issues": issues}
