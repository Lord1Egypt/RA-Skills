"""Check an exact set of flat SHA256 manifests in a dedicated staging directory."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def verify(root, manifests, expected_list=None):
    expected = set(manifests)
    if len(expected) != len(manifests) or not expected:
        raise ValueError("Specify each manifest once")
    files = {p.name: p for p in root.iterdir()}
    for path in files.values():
        if not path.is_file() or path.is_symlink() or path.resolve().parent != root.resolve():
            raise ValueError(f"Expected a regular file: {path.name}")
    for name in manifests:
        if name not in files:
            raise ValueError(f"Missing manifest: {name}")
        lines = files[name].read_text(encoding="utf-8-sig").splitlines()
        if not lines:
            raise ValueError(f"Empty manifest: {name}")
        for line in lines:
            match = re.fullmatch(r"([a-fA-F0-9]{64}) [ *](.+)", line)
            if not match:
                raise ValueError(f"Invalid SHA256 line in {name}")
            digest, target = match.groups()
            if target not in files or target in expected:
                raise ValueError(f"Missing or duplicate entry: {target}")
            expected.add(target)
            h = hashlib.sha256()
            with files[target].open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    h.update(chunk)
            if h.hexdigest() != digest.lower():
                raise ValueError(f"SHA256 mismatch: {target}")
    if set(files) != expected:
        raise ValueError(f"Unlisted assets: {sorted(set(files) - expected)}")
    if expected_list is not None:
        if expected_list.resolve().is_relative_to(root.resolve()):
            raise ValueError("Expected asset list must be outside the staging directory")
        if any(expected_list.samefile(path) for path in files.values()):
            raise ValueError("Expected asset list cannot be the same file as a staged asset")
        names = json.loads(expected_list.read_text(encoding="utf-8-sig"))
        if (not isinstance(names, list) or not names
                or not all(isinstance(name, str) and name.strip() for name in names)
                or len(set(names)) != len(names)):
            raise ValueError("Expected asset list must be a nonempty JSON array of unique filenames")
        actual = expected.difference(manifests)
        wanted = set(names)
        if wanted != actual:
            raise ValueError(f"Missing expected assets: {sorted(wanted - actual)}; "
                             f"Unexpected assets: {sorted(actual - wanted)}")
    print("SHA256 OK:", sorted(expected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("manifests", nargs="+")
    parser.add_argument("--expected", type=Path, help="Independent JSON list of asset names, excluding manifests")
    args = parser.parse_args()
    verify(args.root, args.manifests, args.expected)
