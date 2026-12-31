#!/usr/bin/env python3
"""Check OceanSeek's public Helm index or fetch a verified chart for review."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import subprocess
import sys
import tarfile

INDEX = "https://oceanbase.github.io/ob-operator/index.yaml"
RELEASES = "https://github.com/oceanbase/ob-operator/releases/download"
LOCK = Path(__file__).resolve().parent / "single_lab" / "files.lock"
STABLE = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"


def fetch(url):
    return subprocess.check_output([
        "curl", "-qfsSL", "--proto", "=https", "--proto-redir", "=https",
        "--connect-timeout", "10", "--max-time", "90", "--max-filesize", "16777216",
        "--retry", "2", url,
    ], timeout=300)


def pinned():
    rows = [line.split() for line in LOCK.read_text().splitlines()
            if line.startswith("helm oceanseek-")]
    row, = rows
    match = re.fullmatch(r"oceanseek-(" + STABLE + r")\.tgz", row[1])
    if not match or not re.fullmatch("[0-9a-f]{64}", row[2]):
        raise ValueError("Invalid pinned Helm release")
    return match[1], row[2]


def version_key(version):
    return tuple(map(int, version.split(".")))


def select(index, requested, pin):
    releases = {}
    for item in index["entries"]["oceanseek"]:
        version = item.get("version")
        if not isinstance(version, str) or not re.fullmatch(STABLE, version) or item.get("deprecated"):
            continue
        filename = "oceanseek-" + version + ".tgz"
        url = RELEASES + "/oceanseek-" + version + "/" + filename
        digest = item.get("digest", "")
        if (item.get("name") != "oceanseek" or version in releases
                or url not in item.get("urls", []) or not re.fullmatch("[a-f0-9]{64}", digest)):
            raise ValueError("Untrusted or duplicate release metadata for " + version)
        if version == pin[0] and digest != pin[1]:
            raise ValueError("Published digest differs from the pinned digest")
        releases[version] = (filename, url, digest)
    if not releases:
        raise ValueError("No stable OceanSeek release found")
    latest = max(releases, key=version_key)
    version = latest if requested == "latest" else requested
    if requested == "latest" and version_key(version) < version_key(pin[0]):
        raise ValueError("Index predates the pinned version")
    if version not in releases:
        raise ValueError("Requested version unavailable")
    return latest, version, releases[version]


def validate_chart(raw, digest, version, yaml):
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Chart SHA-256 mismatch")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
        names = set()
        size = 0
        meta = None
        for member in archive:
            size += member.size
            path = Path(member.name)
            if (not path.parts or path.parts[0] != "oceanseek" or ".." in path.parts
                    or not (member.isfile() or member.isdir()) or path in names
                    or len(names) >= 4096 or size > 64 * 1024 * 1024):
                raise ValueError("Unexpected Chart archive entry")
            names.add(path)
            if member.name == "oceanseek/Chart.yaml" and member.isfile():
                meta = yaml.safe_load(archive.extractfile(member))
        if not isinstance(meta, dict) or meta.get("name") != "oceanseek" or meta.get("version") != version:
            raise ValueError("Chart metadata mismatch")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="latest", help="latest stable (default) or X.Y.Z")
    parser.add_argument("--download", type=Path, metavar="DIR", help="save a new file without installing")
    args = parser.parse_args()
    try:
        import yaml
    except ImportError:
        parser.error("PyYAML is required for this optional command")
    try:
        pin = pinned()
        latest, version, (filename, url, digest) = select(yaml.safe_load(fetch(INDEX)), args.version, pin)
        print("Single-lab pin:", pin[0], " Latest stable:", latest, " Selected:", version)
        print("URL:", url)
        print("SHA-256:", digest)
        if latest != pin[0]:
            print("Newer chart available. Check the new chart and its images before installation.")
        if args.download:
            raw = fetch(url)
            validate_chart(raw, digest, version, yaml)
            args.download.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = args.download / filename
            with path.open("xb") as f:
                f.write(raw)
            print("Verified:", path)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, tarfile.TarError,
            subprocess.SubprocessError, yaml.YAMLError) as exc:
        parser.exit(1, "Helm release check failed: %s\n" % exc)


if __name__ == "__main__":
    main()
