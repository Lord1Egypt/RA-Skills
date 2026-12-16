"""Keep `path:line` citations short in the text and followable from the list at the end of the note.

Prose full of source-root paths is hard to read, and a bare file name is hard to follow. So the published text
names the file and line once at the end of each paragraph or table cell, and the note ends with the full path of
every file it shortened.
"""

from pathlib import Path
import re
from types import SimpleNamespace

from markdown_links import CODE
from source_scope import source_files


# Files a project names without an extension; any other word before a colon may be a host and port.
NO_EXTENSION = r"(?:[^\x60\s:*<>|\"\\]*/)?(?:Dockerfile|Containerfile|Makefile|Jenkinsfile|Procfile|Gemfile|Rakefile|Caddyfile|mvnw|gradlew)"
CITATION = re.compile(r"\x60([^\x60\s:*<>|\"\\]+\.[A-Za-z]\w{0,9}|" + NO_EXTENSION + r"):(\d+(?:[-–,]\d+)*)(\s[^\x60\n]*)?\x60")
ONE = r"\x60([^\x60\s:]+\.[A-Za-z]\w*|" + NO_EXTENSION + r"):([\d,–-]+)\x60"
SHORT = re.compile(ONE)
RUN = re.compile(rf"{ONE}(?:[ \t]*[,·][ \t]*{ONE})+")
GROUP = re.compile(rf"[ \t]*\({ONE}(?:[ \t]*[,·][ \t]*{ONE})*\)")
SHORTENED = re.compile(r"/?(?:\.{3}|…)/?")
# What `save` adds to a note, in the language of the note: heading, introduction, way back to the index.
LIST_HEADING = {"ko": "인용한 파일", "en": "Cited files"}
LIST_INTRO = {"ko": "본문에 파일명으로 적은 소스의 위치입니다.", "en": "Full paths of the files named in the text."}
BACK_LABEL = {"ko": "인수인계 첫 장으로", "en": "Back to the handover index"}
BACK = "|".join(map(re.escape, BACK_LABEL.values()))
# An author may use the plain English heading for a section of their own, so the introduction must follow it.
LIST = re.compile(rf"\n*^## (?:{LIST_HEADING['ko']}|{LIST_HEADING['en']}(?=[ \t]*\n\s*{re.escape(LIST_INTRO['en'])}))"
                  rf"[ \t]*\n.*?(?=^## |^\[(?:{BACK})\]|\Z)", re.M | re.S)
LISTED = re.compile(r"^- \x60([^\x60\n]+)\x60[ \t]*$", re.M)
RETURN_LINK = re.compile(rf"\n*^(\[(?:{BACK})\]\([^)\n]*\))\s*\Z", re.M)
HANGUL = re.compile("[가-힣]")
# These names do not say which file they are, so the folder stays with them.
COMMON_STEMS = {"index", "main", "mod", "page", "route", "layout", "default", "__init__", "application", "build",
                "package", "pom", "config", "settings"}
LISTED_ERRORS = 20
LISTED_CHOICES = 4


def listed_files(body):
    """Full paths a published note lists for the file names in its text."""
    return [path for section in LIST.findall(body.replace("\r\n", "\n")) for path in LISTED.findall(section)]


def note_language(body, previous=""):
    """Language of the text `save` adds: Korean for a Korean note, English for a note in any other language."""
    if f"## {LIST_HEADING['ko']}" in previous:
        return "ko"
    prose = CODE.sub("", body)
    return "en" if re.search(r"[^\W\d_]{2}", prose) and not HANGUL.search(prose) else "ko"


def ends_with(full, tail):
    return full == tail or full.endswith("/" + tail)


class Citations:
    def __init__(self, root, output, sources):
        self.root, self.output, self.sources = root, output, sources
        self.listed = None

    def files(self):
        """Source paths, listed only once a citation does not resolve. This handover is not source."""
        if self.listed is None:
            everything = SimpleNamespace(paths=["."], exclude=[], name=[])
            self.listed = [path.as_posix() for path in source_files(self.root, everything)
                           if not (self.root / path).is_relative_to(self.output)]
        return self.listed

    def is_source(self, path):
        plain = not path.startswith("/") and ".." not in path.split("/") and Path(path).as_posix() == path
        return plain and (self.root / path).is_file()

    def resolve(self, cited, hints):
        """The full path a citation means, or None with the problem when several files fit."""
        if cited in hints or self.is_source(cited):
            return cited, None
        parts = SHORTENED.split(cited)
        head = parts[0] if len(parts) > 1 else ""
        tail = parts[-1].removeprefix("./").lstrip("/")
        if not tail:
            return None, None
        for names in (hints, self.files()):
            found = [name for name in names if ends_with(name, tail) and (not head or name.startswith(head + "/"))]
            if len(found) == 1:
                return found[0], None
            if found:
                shown = ", ".join(found[:LISTED_CHOICES]) + (", ..." if len(found) > LISTED_CHOICES else "")
                return None, f"{cited} fits {len(found)} files; write one of {shown}"
        namesakes = [name for name in self.files() if "/" in tail and ends_with(name, tail.rsplit("/", 1)[-1])]
        if namesakes:
            shown = ", ".join(namesakes[:LISTED_CHOICES]) + (", ..." if len(namesakes) > LISTED_CHOICES else "")
            return None, f"{cited} is not in the source; the file of that name is {shown}"
        return None, None  # another repository, or a file that is not part of the source

    def unmatched(self, text):
        """Citations that name no file in the source, so nothing tracks them."""
        hints = listed_files(text)
        return list(dict.fromkeys(match[1] for match in CITATION.finditer(CODE.sub(
            lambda found: "" if found["fence"] else found[0], text)) if self.resolve(match[1], hints) == (None, None)))

    def short_names(self, paths):
        """The shortest form of each path that names only that file in the source."""
        names, known = {}, set(paths) | set(self.files())
        for path in paths:
            parts = path.split("/")
            size = 2 if parts[-1].split(".")[0].lower() in COMMON_STEMS or parts[-1].startswith("[") else 1
            while size < len(parts):
                name = "/".join(parts[-size:])
                shared = any(other != path and ends_with(other, name) for other in known)
                if not shared and not (self.root / name).is_file():
                    break
                size += 1
            else:
                # Every module has this file, so the module is what tells them apart.
                head, tail = parts[0] + "/", "/" + parts[-1]
                if len(parts) > 3 and not any(other != path and other.startswith(head) and other.endswith(tail)
                                              for other in known):
                    names[path] = f"{parts[0]}/…/{parts[-1]}"
                    continue
            names[path] = "/".join(parts[-size:])
        return names

    def past_end(self, path, numbers):
        if not (self.root / path).is_file():
            return None
        lines = self.sources.read(path)
        last = max(int(number) for number in re.findall(r"\d+", numbers))
        if lines is not None and last > len(lines):
            return f"{path}:{last} is past the end of the file ({len(lines)} lines)"
        return None

    def readable(self, body, previous="", language=None):
        """The body as it is published, and the citations in it that a reader could not follow."""
        hints = list(dict.fromkeys(listed_files(body) + listed_files(previous)))
        stripped = LIST.sub("\n\n", body)
        fences = [match.span() for match in CODE.finditer(stripped) if match["fence"]]
        cited = [match for match in CITATION.finditer(stripped)
                 if not any(start <= match.start() < end for start, end in fences)]
        hints += dict.fromkeys(match[1] for match in cited if match[1] not in hints and "/" in match[1]
                               and self.is_source(match[1]))
        full, problems = {}, {}
        for match in cited:
            path, problem = self.resolve(match[1], hints)
            if path is not None:
                full[match.start()] = path
                problem = self.past_end(path, match[2])
            if problem:
                problems[problem] = None
        names = self.short_names(sorted(set(full.values())))

        def shorten(match):
            path = full.get(match.start())
            return match[0] if path is None else f"`{names[path]}:{match[2]}{match[3] or ''}`"

        text = CITATION.sub(shorten, stripped)
        pieces, place = [], 0
        for match in CODE.finditer(text):
            if match["fence"]:
                pieces += [gather_citations(text[place:match.start()]), match[0]]
                place = match.end()
        text = "".join(pieces) + gather_citations(text[place:])
        return add_list(text, [path for path, name in names.items() if name != path],
                        language or note_language(body, previous)), list(problems)


    def statements(self, body, known=()):
        """The lines of a published note that cite source, mapped to the (path, first, last) ranges they cite."""
        hints, found = list(dict.fromkeys([*listed_files(body), *known])), {}
        text = CODE.sub(lambda match: "" if match["fence"] else match[0], LIST.sub("\n\n", body))
        heading = ""
        for line in text.split("\n"):
            if re.match(r"#{1,6} ", line):
                heading = CITATION.sub("", line).strip("# ")
            ranges = []
            for match in CITATION.finditer(line):
                path, _ = self.resolve(match[1], hints)
                for part in match[2].split(",") if path is not None else ():
                    ends = [int(number) for number in re.findall(r"\d+", part)]
                    ranges.append((path, ends[0], ends[-1]))
            if ranges:
                prose = re.sub(r"\s*\(\s*(?:[,·]\s*)*\)", "", CITATION.sub("", line))
                name = " ".join(prose.split()).strip("|-*#,· ")
                if not re.sub(r"근거|출처|evidence|source|[\W_\d]", "", name, flags=re.I):
                    name = heading or line.strip()  # a line of nothing but citations supports its section
                found.setdefault(name, []).extend(ranges)
        return found


def one_per_file(text):
    """`A.java:3`, `B.java:1`, `A.java:9` reads better as `A.java:3,9`, `B.java:1`."""
    files = {}
    for name, numbers in SHORT.findall(text):
        files.setdefault(name, {}).update(dict.fromkeys(numbers.split(",")))
    return ", ".join(f"`{name}:{','.join(numbers)}`" for name, numbers in files.items())


def gather(text):
    """Move bracketed citations scattered through a paragraph or cell to its end."""
    text = RUN.sub(lambda match: one_per_file(match[0]), text)
    groups = [match[0] for match in GROUP.finditer(text)]
    if len(groups) < 2:
        return text
    prose = GROUP.sub("", text)
    kept = prose.rstrip()
    return f"{kept} ({one_per_file(''.join(groups))}){prose[len(kept):]}"


def gather_citations(text):
    lines = text.split("\n")
    for number, line in enumerate(lines):
        if line.lstrip().startswith("|"):
            lines[number] = "".join(gather(cell) for cell in re.split(r"(?<!\\)(\|)", line))
        elif not line.startswith("#"):
            lines[number] = gather(line)
    return "\n".join(lines)


def add_list(body, paths, language):
    if not paths:
        return body
    back = RETURN_LINK.search(body)
    text = (body[:back.start()] if back else body).rstrip()
    text += f"\n\n## {LIST_HEADING[language]}\n\n{LIST_INTRO[language]}\n\n" + "\n".join(f"- `{path}`" for path in paths) + "\n"
    return text + (f"\n{back[1]}\n" if back else "")


def require_citations(problems):
    """Refuse notes whose reader could not find the cited line. ``problems`` maps note names to messages."""
    errors = [f"{name}: {message}" for name, messages in problems.items() for message in messages]
    if errors:
        hidden = len(errors) - LISTED_ERRORS
        raise ValueError("\n".join(errors[:LISTED_ERRORS] + ([f"and {hidden} more"] if hidden > 0 else [])))
