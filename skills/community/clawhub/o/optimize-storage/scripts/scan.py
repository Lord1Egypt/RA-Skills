"""Count duplicate bytes in a trusted, stationary local directory."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path


MAX_UNIQUE = 100_000
MAX_DEPTH = 64


def linked(s):
    return stat.S_ISLNK(s.st_mode) or getattr(s, 'st_file_attributes', 0) & 1024


def fingerprint(path, original):
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    digest = hashlib.sha256()
    with os.fdopen(os.open(path, flags), 'rb') as stream:
        def check():
            s = os.fstat(stream.fileno())
            if (not os.path.samestat(original, s) or s.st_nlink != 1 or
                    s.st_size != original.st_size or s.st_mtime_ns != original.st_mtime_ns):
                raise OSError('File changed')
        check()
        remaining = original.st_size
        while remaining:
            chunk = stream.read(min(remaining, 256 * 1024))
            if not chunk:
                raise OSError('Short read')
            digest.update(chunk)
            remaining -= len(chunk)
        check()
    return digest.digest()


def files(folder, device, result, depth=0):
    # Stream entries instead of retaining a list of every name in each directory.
    try:
        with os.scandir(folder) as entries:
            for entry in entries:
                if entry.name.startswith('.'):
                    continue
                try:
                    s = os.lstat(entry.path)
                    if linked(s) or s.st_dev != device:
                        continue
                    if stat.S_ISDIR(s.st_mode):
                        if entry.name.lower() in ('node_modules', 'vendor'):
                            continue
                        if depth >= MAX_DEPTH:
                            result['errors'] += 1
                            continue
                        yield from files(entry.path, device, result, depth + 1)
                    elif stat.S_ISREG(s.st_mode) and s.st_size >= 4096:
                        if s.st_nlink == 1:
                            yield entry.path, s
                except OSError:
                    result['errors'] += 1
    except OSError:
        result['errors'] += 1


def scan(root):
    root = Path(root).absolute()
    if '..' in root.parts or any(linked(p.lstat()) for p in (*reversed(root.parents), root)) or not root.is_dir():
        raise ValueError('Choose a direct directory path')
    result = dict(files=0, logical_bytes=0, duplicate_files=0, duplicate_bytes=0,
                  errors=0, limit_reached=False)
    seen = set()
    for path, s in files(root, root.stat().st_dev, result):
        try:
            key = fingerprint(path, s)
        except OSError:
            result['errors'] += 1
            continue
        if key in seen:
            result['duplicate_files'] += 1
            result['duplicate_bytes'] += s.st_size
        elif len(seen) >= MAX_UNIQUE:
            result['limit_reached'] = True
            break
        else:
            seen.add(key)
        result['files'] += 1
        result['logical_bytes'] += s.st_size
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    try:
        report = scan(parser.parse_args().directory)
    except (ValueError, OSError):
        parser.error('Choose an accessible local directory without links or parent traversal')
    print(json.dumps(report))
    raise SystemExit(int(bool(report['errors'] or report['limit_reached'])))
