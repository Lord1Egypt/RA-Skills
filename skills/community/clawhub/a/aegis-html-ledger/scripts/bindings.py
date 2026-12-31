"""Resolve a project profile from user configuration, never from project content."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath

from proofs import digest, evidence_config, expired, receipt_index, unique


def profile_path(root):
    key = hashlib.sha256(os.fsencode(str(root))).hexdigest()
    return Path.home() / ".config/aegis-ledger/profiles" / (key + ".json")


def resolve(root, explicit=None, *, metadata=False):
    f = profile_path(root)
    try:
        stat = f.lstat()
    except FileNotFoundError:
        return explicit
    if (f.resolve() != f or f.is_relative_to(root) or not f.is_file() or
            (os.name == "posix" and (stat.st_uid != os.getuid() or stat.st_mode & 0o022))):
        raise ValueError("Unsafe Aegis profile")
    doc = json.loads(f.read_bytes(), object_pairs_hook=unique)
    if (not isinstance(doc, dict) or set(doc) != {"project", "scope", "index", "engine"}
            or doc["project"] != str(root) or doc["scope"] not in ("lab", "installed", "production")):
        raise ValueError("Invalid Aegis profile")
    options = dict(scope=doc["scope"])
    for name in ("index", "engine"):
        ref = doc[name]
        if ref is None:
            options[name] = None
            continue
        if not isinstance(ref, dict) or set(ref) != {"path", "sha256"} or not isinstance(ref["path"], str):
            raise ValueError("Invalid profile binding")
        p = Path(ref["path"])
        if not p.is_absolute() or p.resolve() != p or p.is_relative_to(root) or ((not metadata or name == "index") and digest(p) != ref["sha256"]):
            raise ValueError("Unavailable or changed profile binding: " + name)
        options[name] = p
    if not (options["index"] or options["engine"]) or (explicit and options != explicit):
        raise ValueError("Missing or conflicting evidence options")
    return options


def inputs(root, options, *, polling=False):
    paths = {root / "ISA.md"}
    if not options:
        return paths
    names = set()
    if options["index"]:
        index = options["index"]
        paths.add(index)
        data = receipt_index(root, index)
        for record in data["receipts"].values():
            names.update(record["files"])
    if options["engine"]:
        paths.add(options["engine"])
        text = (root / "ISA.md").read_text(encoding="utf-8-sig")
        try:
            doc = evidence_config(text)
        except ValueError:
            if not polling:
                raise
            doc = {"files": [], "pins": {}}
        names.update(doc["files"])
        names.update(k[5:] for k in doc["pins"] if k.startswith("file:"))
    for name in names:
        p = PurePosixPath(name)
        if (not p.parts or name != p.as_posix() or p.is_absolute() or ".." in p.parts
                or ":" in name or "\\" in name or any(ord(c)<32 for c in name)):
            raise ValueError("Invalid watch target")
        target = root
        for part in p.parts:
            target = target / part
            if target.is_symlink() or getattr(target, "is_junction", lambda: False)():
                if polling:
                    break
                raise ValueError("Linked watch target")
        paths.add(target)
    return paths


def stamp(source, explicit):
    root = source.parent
    profile = profile_path(root)
    config = resolve(root, explicit, metadata=True)
    paths = inputs(root, config, polling=True)
    paths.update((profile, root / "ledger.html", root / "aegis-web.html"))
    if config and config["engine"]:
        paths.update(p.parent for p in list(paths) if p.is_relative_to(root))
    result = []
    for path in sorted(paths):
        try:
            s = path.lstat()
            result.append((path, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns))
        except FileNotFoundError:
            result.append((path, None))
    if config and config["index"]:
        data = receipt_index(root, config["index"])
        result.extend(expired(rec["expires"]) for rec in data["receipts"].values() if "expires" in rec)
    return result
