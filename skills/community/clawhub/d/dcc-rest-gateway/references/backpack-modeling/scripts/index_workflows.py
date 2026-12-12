"""Compile verified native UI workflow notes into dcc-cua v2 context indexes."""

import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import tempfile

MAX_CONTEXT_BYTES = 2 * 1024 * 1024
BUILTIN_ALIASES = {"unreal": "ue", "unreal-engine": "ue"}


def text_map(note, name):
    values = note.get(name)
    if not isinstance(values, dict) or not values:
        raise ValueError(f"expected a nonempty {name} map")
    for key, value in values.items():
        if not re.fullmatch(r"[A-Za-z0-9._-]+", key) or not isinstance(value, str) or not value.strip():
            raise ValueError(f"invalid {name} entry {key!r}")
    return values


def compile_notes(source, output):
    if output.exists():
        raise ValueError("choose a new output directory for this index snapshot")
    groups = defaultdict(dict)
    for path in sorted(source.glob("*.json")):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_CONTEXT_BYTES:
            raise ValueError(f"invalid workflow note: {path.name}")
        note = json.loads(path.read_text(encoding="utf-8"))
        try:
            if type(note["schemaVersion"]) is not int or note["schemaVersion"] != 2:
                raise ValueError("expected schemaVersion 2")
            verification = note["verification"]
            if verification["status"] in ("attempted", "failed", "unconfirmed"):
                continue
            if verification["status"] != "verified" or not isinstance(verification.get("readback"), str) or not verification["readback"].strip():
                raise ValueError("verified operation requires an application readback")
            profile = note["profileId"]
            if (not isinstance(profile, str)
                    or not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,79}", profile)
                    or profile.endswith(".")
                    or re.fullmatch(r"(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?", profile)):
                raise ValueError("invalid portable profile ID")
            if profile in BUILTIN_ALIASES:
                raise ValueError(f"profile ID {profile!r} is an alias; use {BUILTIN_ALIASES[profile]!r}")
            workflow = note["id"]
            if not isinstance(workflow, str) or not workflow.strip() or workflow in groups[profile]:
                raise ValueError("empty or duplicate workflow ID within profile")
            fences = text_map(note, "fences")
            selectors = text_map(note, "selectors")
            if "app.version" not in fences or "mode" not in selectors:
                raise ValueError("expected app.version identity and mode selector")
            groups[profile][workflow] = note
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{path.name}: {error}") from error

    if not groups:
        raise ValueError("no verified workflow notes found")

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as staging:
        snapshot = Path(staging) / "snapshot"
        for profile, notes in groups.items():
            documents = snapshot / profile / "workflows"
            documents.mkdir(parents=True)
            entries = []
            for number, (workflow, note) in enumerate(sorted(notes.items()), 1):
                relative = f"workflows/{number:04}.json"
                write_json(snapshot / profile / relative, note)
                entries.append(dict(id=workflow, path=relative, identities=note["fences"], selectors=note["selectors"]))
            write_json(snapshot / profile / "index.json", dict(schemaVersion=2, profileId=profile, documents=entries))
        os.rename(snapshot, output)
    return sum(len(notes) for notes in groups.values())


def write_json(path, value):
    data = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(data) > MAX_CONTEXT_BYTES:
        raise ValueError(f"generated {path.name} exceeds the context file size limit")
    path.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Directory of reviewed workflow notes (*.json)")
    parser.add_argument("--output", required=True, type=Path, help="New directory for the generated snapshot")
    args = parser.parse_args()
    try:
        count = compile_notes(args.source, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Indexed {count} verified workflows")
