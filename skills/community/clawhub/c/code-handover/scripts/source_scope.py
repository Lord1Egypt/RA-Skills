"""Select source files for analysis: exclusions, source-relative paths and link-safe walking."""

from fnmatch import fnmatchcase
import os
from pathlib import Path
import re
import stat


EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".gradle", ".nuxt", ".next", ".output", ".venv",
    "__pycache__", "node_modules", "vendor",
    ".idea", "playwright-report", "test-results", ".code-handover",
}
OUTPUT_DIRS = {"build", "dist", "target", "coverage"}
SOURCE_DIRS = {"src", "pages", "components"}
ENVIRONMENT_FILE = re.compile(r"\.env(?:\.(?:local|dev|development|test|qa|stage|staging|prod|production))?$")
SECRET_SUFFIXES = {".key", ".pem", ".p12", ".pfx", ".jks", ".tfstate", ".kdbx"}
JAVA_BUILD_NAMES = {"pom.xml", "settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts", "gradle.properties"}
MANIFEST_NAMES = JAVA_BUILD_NAMES | {
    "package.json", "pnpm-workspace.yaml", "pyproject.toml", "requirements.txt",
    "go.mod", "go.work", "cargo.toml", "gemfile", "composer.json",
}


class MissingSourceError(ValueError):
    """The named path does not exist below the source root."""


def is_manifest(path):
    return path.name.lower() in MANIFEST_NAMES or path.suffix.lower() in {".sln", ".csproj", ".fsproj"}


def excluded(root, path):
    name = path.name.lower()
    if (name in EXCLUDED_DIRS or name.startswith(".env") or ENVIRONMENT_FILE.search(name) or name == ".jqwik-database"
            or path.suffix.lower() in SECRET_SUFFIXES | {".log"}):
        return True
    if name not in OUTPUT_DIRS:
        return False
    parents = tuple(path.relative_to(root).parents)
    for index, parent in enumerate(parents):
        if parent.name.lower() in SOURCE_DIRS:
            # A nested manifest starts a new module inside the outer source tree.
            return any(
                is_manifest(entry) and not link_or_junction(entry) and entry.is_file()
                for directory in parents[:index + 1]
                for entry in (root / directory).iterdir()
            )
    return True


def link_or_junction(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def source_path(root, name):
    relative = Path(name)
    if relative.anchor or ".." in relative.parts:
        raise ValueError(f"Invalid source-relative path: {name}")
    path = root
    for part in relative.parts:
        path /= part
        if excluded(root, path):
            raise ValueError(f"Not readable by design (environment file, secret, log or generated output): {name}")
        try:
            linked = link_or_junction(path)
        except FileNotFoundError:
            raise MissingSourceError(f"No such file or directory below the source root: {name}") from None
        if linked:
            raise ValueError(f"Source path crosses a link or reparse point: {name}")
    return path


GLOB_CHARACTERS = set("*?[]!\\")


def gitignored_directories(root):
    """Plain directory entries (``out/``, ``/generated/``) from the root .gitignore.

    Only unambiguous names are used: no globs, negations or nested patterns. A source folder is never
    hidden by a misconfigured ignore file.
    """
    names, paths = set(), set()
    try:
        lines = (root / ".gitignore").read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeDecodeError):
        return names, paths
    for line in lines:
        entry = line.strip()
        if not entry.endswith("/") or entry.startswith("#") or GLOB_CHARACTERS & set(entry):
            continue
        entry = entry.rstrip("/")
        anchored = entry.startswith("/")
        entry = entry.lstrip("/")
        if not entry or entry.lower() in SOURCE_DIRS or ".." in entry.split("/"):
            continue
        if anchored or "/" in entry:
            paths.add(entry)
        else:
            names.add(entry)
    return names, paths


def walk_files(root, path, omitted, ignored=((), ())):
    names, paths = ignored

    def fail(error):
        raise error

    def generated(directory):
        return directory.name in names or directory.relative_to(root).as_posix() in paths

    for current, dirs, files in os.walk(path, onerror=fail):
        directory = Path(current)
        dirs[:] = sorted(
            name for name in dirs
            if directory / name not in omitted
            and not generated(directory / name)
            and not excluded(root, directory / name)
            and not link_or_junction(directory / name)
        )
        for name in sorted(files):
            candidate = directory / name
            if not excluded(root, candidate) and not link_or_junction(candidate) and candidate.is_file():
                yield candidate


def source_files(root, args):
    scopes = [source_path(root, name) for name in args.paths]
    omitted = [Path(name) for name in args.exclude]
    if any(path.anchor or not path.parts or ".." in path.parts for path in omitted):
        raise ValueError("--exclude requires a source-relative path below the root.")
    omitted = {root / path for path in omitted}
    seen = set()
    ignored = ((), ()) if getattr(args, "no_gitignore", False) else gitignored_directories(root)
    for scope in scopes:
        if omitted.intersection((scope, *scope.parents)):
            continue
        if not scope.is_dir() and not scope.is_file():
            raise ValueError(f"Expected a file or directory: {scope}")
        candidates = walk_files(root, scope, omitted, ignored) if scope.is_dir() else (scope,)
        for path in candidates:
            relative = path.relative_to(root)
            if relative in seen or path in omitted:
                continue
            seen.add(relative)
            if not args.name or any(fnmatchcase(path.name, pattern) for pattern in args.name):
                yield relative
