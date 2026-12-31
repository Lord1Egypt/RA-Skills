"""Read explicit, operator-selected proof indexes. Never interpret ISA commands."""
import hashlib
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import PurePosixPath

from isa import coverage


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate evidence field")
    return result


def digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Evidence unavailable")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(131072), b""):
            h.update(chunk)
    return h.hexdigest()


def artifacts(root, files):
    if not isinstance(files, dict) or not files:
        raise ValueError("Missing receipt artifacts")
    for name, expected in files.items():
        p = PurePosixPath(name)
        if (not p.parts or name != p.as_posix() or p.is_absolute() or ".." in p.parts
                or ":" in name or "\\" in name or not re.fullmatch("[0-9a-f]{64}", str(expected))):
            raise ValueError("Invalid receipt binding")
        path = root
        for part in p.parts:
            path = path / part
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError("Linked receipt path")
        if digest(path) != expected:
            return False
    return True


def evidence_config(text):
    blocks = re.findall(r"^## Evidence bindings\s*\n```json\s*\n(.*?)\n```\s*$", text, re.S | re.M)
    if len(blocks) != 1:
        raise ValueError("Expected one evidence binding")
    expected = json.loads(blocks[0], object_pairs_hook=unique)
    if (not isinstance(expected, dict) or not isinstance(expected.get("files"), list)
            or not all(isinstance(item, str) for item in expected["files"])
            or not isinstance(expected.get("pins"), dict)):
        raise ValueError("Invalid evidence inventory")
    return expected


def blood_review(source, text, engine):
    if not engine.is_absolute() or not engine.is_file() or engine.resolve().is_relative_to(source.parent):
        raise ValueError("Select an installed Blood reviewer outside the project")
    expected = evidence_config(text)
    try:
        p = subprocess.run([str(engine), str(source.parent), "--review"], capture_output=True,
                           cwd=engine.parent, stdin=subprocess.DEVNULL, timeout=20, check=True)
    except subprocess.SubprocessError as exc:
        raise ValueError("Blood review unavailable") from exc
    actual = json.loads(p.stdout, object_pairs_hook=unique)
    if not isinstance(actual, dict) or not isinstance(expected, dict) or not actual.get("pins"):
        raise ValueError("Incomplete Blood observation")
    old, new = expected.get("pins"), actual["pins"]
    if not all(isinstance(t, dict) and all(re.fullmatch("[0-9a-f]{64}", str(v)) for v in t.values())
               for t in (old, new)):
        raise ValueError("Unreadable pins")
    return dict(observed=len(new), changed=sorted(k for k in old.keys() | new.keys()
                                                 if old.get(k) != new.get(k)))


def receipt_index(root, index):
    if index.is_symlink() or not index.is_file() or index.resolve().is_relative_to(root):
        raise ValueError("Select an external receipt index")
    data = json.loads(index.read_bytes(), object_pairs_hook=unique)
    if not isinstance(data, dict) or data.get("schema") != "aegis.receipts.v1" or not isinstance(data.get("receipts"), dict):
        raise ValueError("Invalid receipt index")
    for entry in data["receipts"].values():
        if not isinstance(entry, dict) or not isinstance(entry.get("files"), dict) or not entry["files"]:
            raise ValueError("Missing receipt artifacts")
        if "expires" in entry:
            expired(entry["expires"])
    return data


def expired(when):
    if not isinstance(when, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z", when):
        raise ValueError("Expected UTC receipt expiry")
    return datetime.fromisoformat(when[:-1] + "+00:00") <= datetime.now(timezone.utc)


def attach(report, source, index):
    data = receipt_index(source.parent, index)
    by_id = {c["id"]: c for c in report["criteria"]}
    requests = data.get("requirements", {})
    if not isinstance(requests, dict):
        raise ValueError("Invalid requirements map")
    for key, targets in requests.items():
        if (not key.strip() or not isinstance(targets, list) or not targets
                or any(not isinstance(x, str) or x not in by_id for x in targets)):
            report["findings"].append("Unmapped requirement: " + key)
        else:
            report["requirements"][key] = targets
    for key, entry in data["receipts"].items():
        if key not in by_id:
            report["findings"].append("Orphan receipt: " + key)
            continue
        c = by_id[key]
        required = {"criterion", "files", "scope", "revision", "ref", "result"}
        if (not isinstance(entry, dict) or not required <= entry.keys() <= required | {"expires"}
                or entry["scope"] not in ("lab", "installed", "production")
                or entry["result"] not in ("partial", "pass", "fail")
                or any(not isinstance(entry[k], str) or not entry[k].strip() for k in required - {"files"})):
            raise ValueError("Invalid receipt: " + key)
        state = entry["result"]
        if "expires" in entry and expired(entry["expires"]):
            state = "expired"
        try:
            if entry["criterion"] != c["fingerprint"] or not artifacts(source.parent, entry["files"]):
                state = "changed"
        except (ValueError, OSError):
            state = "unavailable"
        c["receipt"] = {k: entry[k] for k in ("scope", "revision", "ref")} | {"state": state}
        if state in ("expired", "changed", "unavailable", "fail"):
            report["findings"].append(key + ": " + state)
        if state in ("pass", "fail"):
            c["verified"] = {"scope": entry["scope"], "passed": state == "pass"}


def review(source, info, index=None, engine=None, scope=None):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != info["sha256"]:
        raise ValueError("ISA changed during review")
    text = raw.decode("utf-8-sig")
    r = coverage(text)
    r["sha256"] = info["sha256"]
    titles = {c["id"]: c["text"] for c in info["criteria"]}
    for c in r["criteria"]:
        contract = {k: c[k] for k in ("id", "anti", "strategy", "after")}
        contract["text"] = titles[c["id"]]
        c["fingerprint"] = hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()
    r["requirements"] = {}
    if index:
        attach(r, source, index)
    if engine and not r["pending"]:
        try:
            r["blood"] = blood_review(source, text, engine)
        except (ValueError, OSError):
            r["findings"].append("Blood observation unavailable")
        else:
            if r["blood"]["changed"]:
                r["findings"].append("Evidence drift")
    rows = r["criteria"]
    r["executable"] = [c["id"] for c in rows if c["command"]]
    r["unbound"] = [c["id"] for c in rows if not c["command"]]
    r["unmapped"] = [c["id"] for c in rows if not (c["strategy"] or c["command"])]
    r["next"] = "inspect" if r["pending"] else "review" if r["findings"] else "consider"
    r["ready"] = []
    r["scope"] = scope
    confirmed = {c["id"] for c in rows if scope and c["verified"] == {"scope": scope, "passed": True}}
    for c in rows:
        if c["id"] in confirmed or c["declared"] not in ("partial", "open") or r["next"] != "consider":
            continue
        if set(c["after"]) <= confirmed:
            r["ready"].append(c["id"])
    if digest(source) != info["sha256"]:
        raise ValueError("ISA changed during review")
    return r
