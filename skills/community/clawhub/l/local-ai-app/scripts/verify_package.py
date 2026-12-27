"""Read a ZIP, check required file paths and CRCs without extracting or launching it."""
import argparse
import zipfile
from pathlib import PureWindowsPath


def verify(path, required):
    seen = set()
    files = set()
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            name = entry.filename
            key = PureWindowsPath(name)
            if (key.anchor or "\\" in name or ":" in name or key in seen
                    or any(part in {"", ".", ".."} or part.endswith((" ", "."))
                           for part in name.removesuffix("/").split("/"))
                    or (entry.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError(f"Unexpected ZIP path: {name}")
            seen.add(key)
            if not entry.is_dir() and entry.file_size:
                files.add(name)
        missing = set(required) - files
        if missing:
            raise ValueError(f"Missing or empty: {sorted(missing)}")
        bad = archive.testzip()
        if bad:
            raise ValueError(f"Bad CRC: {bad}")
    print("ZIP OK:", sorted(required))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("required", nargs="+")
    args = parser.parse_args()
    verify(args.archive, args.required)
