"""Verify README's absolute GitHub latest download links against a local release."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen


def read_checksums(path):
    checksums = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)", line)
        if not match:
            raise ValueError("Invalid SHA256SUMS entry")
        digest, name = match.groups()
        if name in checksums:
            raise ValueError(f"Duplicate checksum for {name}")
        checksums[name] = digest.lower()
    return checksums


def digest_stream(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(256 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def check_downloads(readme, repo, checksums_file, online=False):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII):
        raise ValueError("Expected GitHub owner/repository")
    prefix = f"https://github.com/{repo}/releases/latest/download/"
    urls = re.findall(re.escape(prefix) + r"""[^\s<>()\[\]"'\x60]+""",
                      readme.read_text(encoding="utf-8-sig"), re.IGNORECASE)
    if not urls:
        raise ValueError(f"No absolute latest download links for {repo} in README")
    checksums = read_checksums(checksums_file)
    records = []
    for url in dict.fromkeys(urls):
        name = unquote(urlsplit(url).path.split("/", 6)[-1])
        if (not name or name in (".", "..") or any(c in name for c in '/\\:\x00')
                or PureWindowsPath(name).is_reserved()):
            raise ValueError(f"Invalid release asset filename in {url}")
        if name not in checksums:
            raise ValueError(f"README asset absent from SHA256SUMS: {name}")
        with (checksums_file.parent / name).open("rb") as local:
            if digest_stream(local) != checksums[name]:
                raise ValueError(f"Local checksum mismatch: {name}")
        record = {"asset": name, "sha256": checksums[name]}
        if online:
            with urlopen(url, timeout=45) as response:
                if response.status != 200 or digest_stream(response) != checksums[name]:
                    raise ValueError(f"Public download status or checksum mismatch: {name}")
                record["http_status"] = response.status
        records.append(record)
    return {"online": online, "downloads": records}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readme", type=Path)
    parser.add_argument("repo", help="GitHub owner/repository")
    parser.add_argument("checksums", type=Path, help="SHA256SUMS file alongside upload assets")
    parser.add_argument("--online", action="store_true", help="Also fetch each public README URL")
    args = parser.parse_args()
    try:
        report = check_downloads(args.readme, args.repo, args.checksums, args.online)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
