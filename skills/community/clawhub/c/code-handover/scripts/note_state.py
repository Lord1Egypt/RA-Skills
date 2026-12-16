"""Local state that tells generated handover notes from manual edits."""

from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from evidence_changes import unpack


MARKER = re.compile(r"<!-- code-handover generated sha256:([0-9a-f]{64}) -->\n")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sidecar_file(path):
    """Evidence fingerprints live beside the note so they travel with the document folder."""
    return path.parent / ".code-handover" / f"{path.name}.json"


def state_file(path):
    """Per-user state written by 0.2.0. It is still read, never written."""
    location = os.environ.get("CODE_HANDOVER_STATE_DIR")
    if location:
        root = Path(location)
    elif os.environ.get("LOCALAPPDATA"):
        root = Path(os.environ["LOCALAPPDATA"]) / "CodeHandover"
    else:
        root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state") / "code-handover"
    key = digest(os.path.normcase(str(path.resolve())).encode())
    return root / "notes" / f"{key}.json"


def recovery_records(path):
    for candidate in (sidecar_file(path), state_file(path)):
        try:
            data = candidate.read_text(encoding="utf-8")
        except FileNotFoundError:
            continue
        try:
            records = json.loads(data)
        except ValueError as error:  # for example a merge conflict left in a committed record
            raise ValueError(f"Unreadable evidence record {candidate}: {error}") from None
        if not isinstance(records, dict):
            raise ValueError(f"Unreadable evidence record {candidate}: expected a JSON object")
        return records
    return {}


def snapshot(path):
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return {"state": "missing", "revision": None}, "", None
    rev = digest(data)
    try:
        body = data.decode("utf-8-sig").replace("\r\n", "\n")
    except UnicodeDecodeError:
        return {"state": "manual", "revision": rev}, "", None
    marker = MARKER.match(body)
    if marker:
        body = body[marker.end():]
        state = "generated" if digest(body.encode()) == marker[1] else "edited"
        evidence, visible = unpack(body) if state == "generated" else (None, body)
        return {"state": state, "revision": rev, "legacy": True}, visible, evidence
    records = recovery_records(path)
    checksum = digest(body.encode())
    state = "generated" if checksum in records else "edited" if records else "manual"
    return {"state": state, "revision": rev}, body, records.get(checksum)


def save_record(path, records):
    target = sidecar_file(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as cleanup:
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
            staged = Path(temp.name)
            cleanup.callback(staged.unlink, missing_ok=True)
            temp.write(json.dumps(records, ensure_ascii=False).encode("utf-8"))
        os.replace(staged, target)
