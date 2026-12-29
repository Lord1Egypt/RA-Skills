"""One private folder for each engagement. Two engagements never share a file."""

from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")


class FolderError(ValueError):
    """A name that could lead to another folder."""


@dataclass(frozen=True)
class Engagement:
    root: Path  # the folder with all engagements
    name: str

    def __post_init__(self) -> None:
        self.inside()

    def inside(self, *parts: str) -> Path:
        """A folder of this engagement. No part can be a path of its own or a link to somewhere else."""
        path = self.root
        for part in (self.name, *parts):
            if not NAME.fullmatch(part):
                raise FolderError("Use letters, digits, - and _ for the name of an engagement, a revision or a run.")
            path = path / part
            if path.is_symlink():
                raise FolderError(f"{path} is a link. kudo writes only into real folders.")
        return path

    @property
    def folder(self) -> Path:
        return self.inside()

    def scope(self, revision: str) -> Path:
        return self.inside("scope", revision)

    def revisions(self) -> list[str]:
        folder = self.inside("scope")
        names = [path.name for path in folder.iterdir() if path.is_dir()] if folder.is_dir() else []
        return sorted(names, key=lambda name: (int(name) if name.isdigit() else 0, name))


def refuse_links(folder: Path) -> None:
    """kudo and its tools make none. One that somebody else has put there could lead to any other file of the user."""
    for place, folders, files in os.walk(folder):
        for name in (*folders, *files):
            if Path(place, name).is_symlink():
                raise FolderError(f"{Path(place, name)} is a link. kudo works only with real folders and files.")


def make_private(folder: Path) -> None:
    missing = []
    while not folder.exists():
        missing.append(folder)
        folder = folder.parent
    for new in reversed(missing):
        new.mkdir(mode=0o700)


def write_private(path: Path, content: str | bytes) -> None:
    """Writes the whole file or nothing. Only the user can read it."""
    make_private(path.parent)
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".new-")  # mkstemp makes it private
    temporary = Path(name)
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(content.encode() if isinstance(content, str) else content)
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
