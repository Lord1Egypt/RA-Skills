"""Shared configuration handling for meshtastic-bridge (bridge.py, vmesh, setup.py).

Config format v2 (config.json):
  connection   {"type": "serial", "device": "/dev/meshtastic"} or {"type": "tcp", "host": "...", "port": 4403}
  contacts     {"ALIAS": {"node": "!xxxxxxxx", "send": true, "notify": true}}
  groups       {"Channel name": {"send": true, "notify": true, "members_only": true}}
  watch_nodes  {"LABEL": "!xxxxxxxx"}   shown in `vmesh status` only
  limits       max_text_bytes, max_per_hour, max_per_day, max_queue_age_s
  notify       OpenClaw hook settings (see setup-notify.sh)
Anything not in contacts or groups is ignored. v1 files are converted on load.
"""
import datetime as dt
import json
import os
import pathlib
import re
import time
import uuid

BASE = pathlib.Path(__file__).resolve().parent
CONFIG = BASE / "config.json"
DATA = BASE / "data"

DEFAULT_LIMITS = {"max_text_bytes": 200, "max_per_hour": 6, "max_per_day": 30, "max_queue_age_s": 600}
ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
GROUP_WORDS = ("group", "family", "famiglia")
AGENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
CHANNEL_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
TARGET_RE = re.compile(r"^[A-Za-z0-9@:._+-]{1,128}$")


def channel_label(index, name):
    """Display name of a channel: its name, or 'Primary' for an unnamed primary channel."""
    return name or ("Primary" if index == 0 else f"Channel {index}")


# Meshtastic's well-known default key. The firmware expands a 1-byte key n into this key with only
# the last byte changed, and treats every 16-byte key that matches it in the first 15 bytes as
# public (firmware src/mesh/Channels.cpp, cryptoKeyIsPublic).
DEFAULT_PSK = bytes([0xd4, 0xf1, 0xbb, 0x3a, 0x20, 0x29, 0x07, 0x59,
                     0xf0, 0xbc, 0xff, 0xab, 0xcf, 0x4e, 0x69, 0x01])


def has_open_key(psk):
    """True if anyone can read a channel with this key: no key, a 1-byte well-known key, or the
    16-byte default key family (whatever its last byte)."""
    key = bytes(psk)
    if len(key) <= 1:
        return True
    if len(key) < len(DEFAULT_PSK):
        # The firmware pads a short AES-128 key with zeros to 16 bytes (Channels::getKey), so a
        # truncated default key still lands in the public family.
        key = key.ljust(len(DEFAULT_PSK), b"\x00")
    return len(key) == len(DEFAULT_PSK) and key[:-1] == DEFAULT_PSK[:-1]


def node_id(value):
    """Return a node id as '!xxxxxxxx' from '!AABBCCDD', 'aabbccdd' or an int."""
    if isinstance(value, int):
        return "!%08x" % (value & 0xFFFFFFFF)
    v = str(value).strip().lower().lstrip("!")
    if not re.fullmatch(r"[0-9a-f]{8}", v):
        raise ValueError(f"not a node id: {value!r} (expected !xxxxxxxx)")
    return "!" + v


def normalise(raw):
    raw = dict(raw or {})
    if raw.get("version") == 2:
        cfg = raw
    else:  # v1: device, family_channel_name, dm_allowlist, flat limits, notify.kinds
        notify = dict(raw.get("notify") or {})
        kinds = notify.pop("kinds", ["dm", "family"])
        only_allowlisted = notify.pop("only_allowlisted", True)
        cfg = {"version": 2,
               "connection": {"type": "serial", "device": raw.get("device", "/dev/meshtastic")},
               "contacts": {alias: {"node": node, "send": True, "notify": "dm" in kinds}
                            for alias, node in (raw.get("dm_allowlist") or {}).items()},
               "groups": {},
               "watch_nodes": dict(raw.get("watch_nodes") or {}),
               "limits": {k: raw.get(k, v) for k, v in DEFAULT_LIMITS.items()},
               "inbox_max_bytes": raw.get("inbox_max_bytes", 5_000_000),
               "notify": notify}
        if raw.get("family_channel_name"):
            cfg["groups"][raw["family_channel_name"]] = {
                "send": True, "notify": "family" in kinds, "members_only": bool(only_allowlisted)}
        if raw.get("rooftop_node"):
            cfg["watch_nodes"].setdefault("rooftop", raw["rooftop_node"])
    cfg.setdefault("connection", {"type": "serial", "device": "/dev/meshtastic"})
    for key in ("contacts", "groups", "watch_nodes", "notify"):
        cfg[key] = dict(cfg.get(key) or {})
    limits = dict(DEFAULT_LIMITS)
    limits.update(cfg.get("limits") or {})
    cfg["limits"] = limits
    cfg.setdefault("inbox_max_bytes", 5_000_000)
    cfg.setdefault("log_ignored", False)
    cfg.setdefault("ignored_max_bytes", 1_000_000)
    cfg.setdefault("dm_open_fallback", False)
    for c in cfg["contacts"].values():
        c["node"] = node_id(c["node"])
        c.setdefault("send", True)
        c.setdefault("notify", True)
    for g in cfg["groups"].values():
        g.setdefault("send", True)
        g.setdefault("notify", True)
        g.setdefault("members_only", True)
    return cfg


def load(path=CONFIG):
    return normalise(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))


def save(cfg, path=CONFIG, keep_backups=5):
    """Write config atomically (mode 600), keeping a few timestamped backups."""
    path = pathlib.Path(path)
    if path.exists():
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"config.json.bak-{stamp}")
        backup.write_bytes(path.read_bytes())
        os.chmod(backup, 0o600)
        for old in sorted(path.parent.glob("config.json.bak-*"))[:-keep_backups]:
            old.unlink()
    tmp = path.with_name(".config.json.tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def describe(cfg):
    """Human-readable whitelist summary (used by vmesh contacts and setup.py list)."""
    yn = lambda b: "yes" if b else "no"  # noqa: E731
    lines = ["Contacts (private messages):"]
    if not cfg["contacts"]:
        lines.append("  (none)")
    for alias, c in cfg["contacts"].items():
        lines.append(f"  {alias:<14} {c['node']}   agent may send: {yn(c['send'])}   notifies agent: {yn(c['notify'])}")
    lines.append("Groups (channels):")
    if not cfg["groups"]:
        lines.append("  (none)")
    for name, g in cfg["groups"].items():
        who = "whitelisted contacts only" if g["members_only"] else "anyone on the channel"
        lines.append(f"  {name:<14} agent may send: {yn(g['send'])}   notifies agent: {yn(g['notify'])}   accepts: {who}")
    lim = cfg["limits"]
    lines.append(f"Limits: {lim['max_text_bytes']} bytes per message, {lim['max_per_hour']}/hour, {lim['max_per_day']}/day")
    lines.append("Everything else is ignored.")
    return "\n".join(lines)


def queue_message(to, text):
    """Queue an outgoing message for the bridge; returns the request file name."""
    now = dt.datetime.now(dt.timezone.utc)
    name = f"{now:%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}.json"
    outbox = DATA / "outbox"
    tmp = outbox / f".{name}.tmp"
    tmp.write_text(json.dumps({"to": to, "text": text, "queued": now.isoformat(timespec="seconds")},
                              ensure_ascii=False), encoding="utf-8")
    tmp.replace(outbox / name)
    return name


def wait_result(name, timeout=30):
    """Wait for the bridge to process a queued message; returns its result dict or None."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        for folder in ("sent", "rejected"):
            p = DATA / folder / name
            if p.exists():
                return json.loads(p.read_text(encoding="utf-8"))
        time.sleep(1)
    return None