"""Build the installable folder archive and self-contained Markdown prompt."""
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NAME = "adaptive-tutor"
DIST = ROOT / "dist"
ARCHIVE = DIST / f"{NAME}.zip"
PORTABLE = DIST / f"{NAME}-portable.md"
ENTRY = ROOT / "SKILL.md"
RESOURCES = re.compile(r"\]\(((?:references|assets|scripts)/[a-z0-9_.-]+)\)")


def runtime_files():
    paths = ["SKILL.md", "agents/openai.yaml", "LICENSE"]
    paths += RESOURCES.findall(ENTRY.read_text(encoding="utf-8"))
    if len(paths) != len(set(paths)):
        raise ValueError("Reference each runtime resource once in SKILL.md")
    for rel in sorted(paths):
        file = ROOT / rel
        if not file.is_file() or file.resolve() != file:
            raise ValueError(f"Missing or linked resource: {rel}")
        yield file


def portable_text():
    source = ENTRY.read_text(encoding="utf-8")
    body = source.split("\n---\n", 1)[1]
    core, separator, _ = body.partition("\n## Further guidance\n")
    if not separator:
        raise ValueError("Cannot locate the end of the standalone instructions")
    sections = [core.strip()]
    for name in ("teaching-modes", "adaptive-learning"):
        section = (ROOT / "references" / f"{name}.md").read_text(encoding="utf-8")
        sections.append(re.sub(r"^(#+) ", r"#\1 ", section.strip(), flags=re.MULTILINE))
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8").strip()
    sections.append(f"<!--\n{license_text}\n-->")
    return "\n\n".join(sections) + "\n"


def build():
    files = list(runtime_files())
    prompt = portable_text()
    DIST.mkdir(exist_ok=True)
    with ZipFile(ARCHIVE, "w") as archive:
        for file in files:
            path = file.relative_to(ROOT).as_posix()
            # Store small text files verbatim. Fixed metadata also avoids clock and OS drift.
            entry = ZipInfo(f"{NAME}/{path}")
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, file.read_bytes())
    PORTABLE.write_text(prompt, encoding="utf-8", newline="\n")
    print(f"{ARCHIVE.name}: {len(files)} files")
    print(f"{PORTABLE.name}: {len(prompt)} characters")


if __name__ == "__main__":
    build()
