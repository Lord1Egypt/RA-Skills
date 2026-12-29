#!/usr/bin/env python3
"""Mesh monitor station: the part for the OpenClaw gateway machine.

  python3 mesh-station.py check [STATION]            is everything ready? changes nothing
  python3 mesh-station.py connect CODE [STATION]     pair, send once, then OpenClaw sends every minute
  python3 mesh-station.py status                     does it still work?
  python3 mesh-station.py show                       show what is sent, send nothing
  python3 mesh-station.py channels list              which channels may show their messages on the station?
  python3 mesh-station.py channels allow meshtastic 1 --name Family
  python3 mesh-station.py channels remove meshtastic 1
  python3 mesh-station.py channels station-on        let the station choose among all channels
  python3 mesh-station.py stations on                also send the list of all stations, stations off ends it
  python3 mesh-station.py map on                     also send the stations around you, map off ends it
  python3 mesh-station.py map streets on             load a street map once and store it on the station
  python3 mesh-station.py map satellite on           the same with a satellite picture
  python3 mesh-station.py mesh meshtastic off        send nothing of this mesh, the station reads a node of its own
  python3 mesh-station.py disconnect                 stop sending and forget the station

STATION is the name or address of the station, mesh-station.local if you leave it out.
The steps one by one: bind, push, and "service install" for a background service of its own
instead of an automation in OpenClaw.

It reads the read-only dashboard feed of openclaw-meshtastic and
openclaw-meshcore (whichever is installed) and hands the numbers to the station
over SSH. It never talks to a node, sends nothing on air and changes no setting.
Station names, ids of strangers, positions, keys and message text are left out.
The only names it sends are the ones on your own warning list.
Messages are the exception that you make yourself: "channels allow" sends the
texts of one channel, with the names of the senders, and "channels station-on"
those of every channel that somebody with the PIN chooses at the station. Direct
messages never leave, because the plugins do not write them to the file that this program reads.
With "stations on" it also sends the names of all stations that your radio knows, when
they were heard, over how many hops, what kind they are, signal and battery.
With "map on" it also sends the names of the stations that share a position, and
how far away and in which direction they are. Never a coordinate, also not yours.
"map streets on" and "map satellite on" also send a picture of the region, so the
display then shows where you are.
"""
import argparse
import base64
import errno
import hashlib
import hmac
import importlib.util
import json
import math
import os
import plistlib
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PLUGINS = (("meshtastic", "Meshtastic"), ("meshcore", "MeshCore"))
WARNING_FIELDS = ("kind", "since", "until", "text")
MAX_WARNINGS = 20
BIND_PORT = 8138
USER = "mesh-station"
HOME = Path(os.environ.get("MESH_STATION_HOME", Path.home() / ".config" / "mesh-station"))
SERVICE = "mesh-station-push"
STATION = "mesh-station.local"
CODE = re.compile(r"[A-HJ-NP-Z2-9]{12}")
STATE = Path.home() / ".openclaw" / "state"  # both plugins keep their messages and station lists here
MAX_CHANNELS = 8
MAX_LISTED = 40  # names that the station can choose from
STORES_S = 600  # how long the answer counts whether the plugins store messages
KEEP = 20  # messages per channel
EACH = 5  # of them from one sender on a channel, so that nobody fills the display
TAIL = 1024 * 1024  # of the file with the messages, enough for thousands
OLD_STATION = "not panel data"  # what a station answers that does not know messages yet
JOB_NAME = "Mesh Monitor Station: send numbers"
WORKS = "sending works"
LISTED_STATIONS = 500  # per mesh, the station takes no more
MAP_KM = 1000
MAP_STATIONS = LISTED_STATIONS
MAP_SHIFT_KM = 50  # further away from the middle of the street map, it does not fit any more
GROUNDS = {"streets": ("street map", 10), "satellite": ("satellite picture", 100)}  # MB to load, once
PERMISSIONS = ("channels.json", "station-chooses.json", "stores.json", "stations-on", "map-on", *(f"{kind}.json" for kind in GROUNDS))
MAP_BLUR_KM = 50  # a position less exact than this says nothing


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def percent(part, whole):
    part, whole = number(part), number(whole)
    return round(100 * part / whole, 1) if part is not None and whole else None


def first_json(text):
    """The OpenClaw command line may print a line before the JSON."""
    start = text.find("{")
    while start >= 0:
        try:
            return json.JSONDecoder().raw_decode(text[start:])[0]
        except ValueError:
            start = text.find("{", start + 1)
    return None


# ---- reading the feed: a list of allowed fields, everything else stays here ----

def battery(plugin, own):
    if plugin == "meshcore":
        millivolts = number(own.get("batteryMv"))
        return {"volts": round(millivolts / 1000, 2)} if millivolts else None
    level = number(own.get("batteryLevel"))
    if level is None:
        return None
    return {"usb": True} if level > 100 else {"percent": level}


def link(account, own):
    found = account.get("link")
    if isinstance(found, dict) and isinstance(found.get("connected"), bool):
        return {"connected": found["connected"], "since": found.get("since")}
    state = own.get("connectionState")
    if isinstance(state, str):
        return {"connected": state in ("connected", "ready"), "since": own.get("since")}
    return None


def warnings(account):
    found = account.get("warnings")
    if not isinstance(found, dict):
        return None

    def items(key):
        value = found.get(key)
        return [x for x in value if isinstance(x, dict)][:MAX_WARNINGS] if isinstance(value, list) else []

    def rows(key):
        # "node" says that the warning is about a watched node, not about the own radio.
        # The limit is for the line in the charts of the display.
        return [{**{f: str(w[f])[:200] for f in WARNING_FIELDS if w.get(f) is not None}, "node": bool(w.get("node")), "limit": number(w.get("limit"))}
                for w in items(key)]

    checks = found.get("checks") if isinstance(found.get("checks"), dict) else {}
    return {
        "enabled": found.get("enabled") is True,
        "checkedAt": found.get("checkedAt"),
        "checks": {k: str(checks[k])[:20] for k in ("noise", "reception") if checks.get(k)},
        "nodes": [{"name": str(n.get("name") or n.get("id"))[:40], "silentHours": number(n.get("silentHours")),
                   "battery": number(n.get("battery")), "unit": str(n.get("unit") or "%")[:4]} for n in items("nodes")],
        "open": rows("open"),
        "past": rows("past"),
    }


def history(account):
    """Hourly rows [time, noise, heard] for the last day, daily rows for the last month."""
    out = {}
    hourly = account.get("history")
    if isinstance(hourly, dict) and hourly.get("days") != 0 and isinstance(hourly.get("rows"), list):
        out["hours"] = [[r.get("ts"), number(r["gauges"].get("noiseFloorDbm")), number(r["gauges"].get("heard1h"))]
                        for r in hourly["rows"] if isinstance(r, dict) and isinstance(r.get("gauges"), dict)][-24:]
    daily = account.get("stationHistory")
    if isinstance(daily, dict) and isinstance(daily.get("days"), list):
        def middle(day, key):
            gauge = (day.get("gauges") or {}).get(key)
            return number(gauge.get("median")) if isinstance(gauge, dict) else None

        out["days"] = [[d.get("date"), middle(d, "noiseFloorDbm"), middle(d, "heard24h")]
                       for d in daily["days"] if isinstance(d, dict)][-30:]
    return out or None


PACKETS = ("text", "position", "telemetry", "name", "request", "confirmation", "path", "other", "hidden")


def kinds(account):
    """Packets of the last 24 hours by kind, only counts. Only newer plugins tell it."""
    found = account.get("packetKinds")
    counts = found.get("counts") if isinstance(found, dict) else None
    if not isinstance(counts, dict):
        return None
    return {"sinceS": number(found.get("sinceS")), "counts": {kind: counts[kind] for kind in PACKETS if number(counts.get(kind))}}


def reduce_account(plugin, label, account):
    own = account.get("own") or {}
    stations = account.get("stations") or {}
    airtime = account.get("airtime") or {}
    local = own.get("localStats") or {}
    window = airtime.get("windowMs")
    return {
        "id": plugin,
        "label": label,
        "link": link(account, own),
        "heard1h": number(stations.get("heard1h")),
        "heard24h": number(stations.get("heard24h")),
        "noiseDbm": number(own.get("noiseFloor")) if plugin == "meshcore" else number(local.get("noiseFloor")),
        "channelPercent": number(airtime.get("channelPercent")),
        "botPercent": percent(airtime.get("botUsedMs"), window),
        "botLimitPercent": percent(airtime.get("botBudgetMs"), window) if airtime.get("budgetEnabled") else None,
        "battery": battery(plugin, own),
        "spreadingFactor": number(own.get("spreadingFactor")),  # for the word next to a signal; only newer plugins tell it
        "kinds": kinds(account),
        "history": history(account),
        "warnings": warnings(account),
    }


def read_plugin(openclaw, plugin, label, account_id):
    params = {"hours": 24, "historyDays": 30}
    if account_id:
        params["accountId"] = account_id
    cmd = [openclaw, "gateway", "call", f"{plugin}.dashboard.snapshot", "--params", json.dumps(params), "--json"]
    problem = {"id": plugin, "label": label, "error": "no answer from the gateway"}
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=45, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return problem
    if done.returncode != 0:
        return None if "unknown method" in (done.stdout + done.stderr).lower() else problem
    doc = first_json(done.stdout)
    accounts = doc.get("accounts") if isinstance(doc, dict) else None
    if not accounts:
        return problem
    return reduce_account(plugin, label, accounts[0])


def left_out(plugin):
    """The owner switched this mesh off here with "mesh ... off", so nothing of it may leave."""
    return (HOME / f"{plugin}-off").exists()


def sent_plugins():
    """Everything that goes to the station starts from this list."""
    return tuple((plugin, label) for plugin, label in PLUGINS if not left_out(plugin))


def collect(openclaw, accounts):
    found = [read_plugin(openclaw, plugin, label, accounts.get(plugin)) for plugin, label in sent_plugins()]
    return {
        "version": 1,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "networks": [n for n in found if n],
    }


# ---- messages of the channels that the owner allowed -----------------------------

def allowed_channels():
    """{"meshtastic": {1: "Family"}}. The station can hide a channel. It can ask for another one only after "channels station-on"."""
    return numbered("channels.json") or {plugin: {} for plugin, _ in PLUGINS}


def numbered(file, key=None):
    """Channels by number and name for each plugin, or None if there is no such file."""
    try:
        stored = json.loads((HOME / file).read_text())
        stored = stored[key] if key else stored
        return {plugin: {int(index): str(name) for index, name in stored.get(plugin, {}).items()} for plugin, _ in PLUGINS}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def station_may_choose():
    return (HOME / "station-chooses.json").exists()


def all_channels(openclaw, accounts):
    """What the station can choose from: the names that the node tells, or a number for a channel with stored messages. The owner's names win.
    Also words for the display where the name is only a number. The number stays the name, so that better words switch no channel off."""
    known, labels, allowed, out = numbered("station-chooses.json", "names") or {}, numbered("station-chooses.json", "labels") or {}, allowed_channels(), {}
    for plugin, _ in PLUGINS:
        if left_out(plugin):
            out[plugin], labels[plugin] = {}, {}
            continue
        told, words = node_channels(openclaw, plugin, accounts.get(plugin))
        if not told:  # the last names while the node is away
            told, words = known.get(plugin, {}), labels.get(plugin, {})
        heard = {row[0] for row in read_messages(message_log(plugin, accounts.get(plugin)))}
        found = {i: allowed[plugin].get(i) or " ".join(told.get(i, "").split())[:32] or f"Channel {i}" for i in sorted({*told, *heard, *allowed[plugin]})}
        out[plugin] = dict(list(found.items())[:MAX_LISTED])
        labels[plugin] = {i: label for i, label in words.items() if out[plugin].get(i) == f"Channel {i}"}
    return out, labels


def plugin_stores(openclaw, plugin, account):
    """Does the plugin write the messages of channels to its log? None: no answer."""
    def setting(name, *more):
        for path in (*([f"channels.{plugin}.accounts.{account}.{name}"] if account else []), f"channels.{plugin}.{name}", *more):
            done = subprocess.run([openclaw, "config", "get", path], capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
            words = done.stdout.split()
            if done.returncode == 0 and words:
                return words[-1].strip('"')
            if not re.search(r"Config path (not found|is valid but unset)", done.stdout + done.stderr):
                raise OSError("no answer")
        return None

    try:
        return setting("groupPolicy", "channels.defaults.groupPolicy") in ("open", "allowlist") and setting("groupMonitorMode") in (None, "digest")
    except (OSError, subprocess.TimeoutExpired):
        return None


def stores(openclaw, accounts, fresh=False):
    """The same for both, asked again only every ten minutes."""
    file = HOME / "stores.json"
    try:
        kept = json.loads(file.read_text())
        if not fresh and 0 <= time.time() - kept["at"] < STORES_S:
            return kept["stores"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    found = {plugin: plugin_stores(openclaw, plugin, accounts.get(plugin)) for plugin, _ in PLUGINS}
    write_private(file, json.dumps({"at": time.time(), "stores": found}))
    return found


def message_log(plugin, account=None):
    """The group log of the plugin, see its docs/GROUP-LOG.md. It never holds direct messages."""
    if account and not re.fullmatch(r"[A-Za-z0-9_-]+", account):
        raise OSError("this account name cannot be used for messages")
    return STATE / (f"{plugin}-group-log" + (f".{account}" if account and account != "default" else "") + ".jsonl")


def read_messages(path):
    """(channel number, time, sender, name, text, id) from the end of the log, oldest first. Broken lines and reactions are left out."""
    try:
        with path.open("rb") as log:
            size = log.seek(0, os.SEEK_END)
            log.seek(max(0, size - TAIL))
            lines = log.read(TAIL).split(b"\n")[1 if size > TAIL else 0:]
    except FileNotFoundError:
        return []
    found = []
    for line in lines:
        try:
            row = json.loads(line)
            index = re.fullmatch(r"channel:(\d{1,3})", row["channel"])
            if index and row.get("kind") is None and isinstance(row["text"], str):
                at = datetime.fromisoformat(row["ts"].replace("Z", "+00:00")).timestamp()
                name = str(row.get("name") or "")
                sender = str(row.get("from") or row.get("senderPubkeyPrefix") or name)
                found.append((int(index[1]), at, sender, name, row["text"], hashlib.sha256(line).hexdigest()[:16]))
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            continue
    return found


def collect_messages(accounts, chosen=None, names=None, stored=None, labels=None):
    """The latest messages of the allowed or chosen channels, of the last day. The ids of the senders stay here."""
    out, since = {}, time.time() - 24 * 3600
    for plugin, channels in (allowed_channels() if chosen is None else chosen).items():
        if left_out(plugin):
            out[plugin] = {"channels": [], "messages": []}  # empty, so that the station forgets what it had
            continue
        rows = read_messages(message_log(plugin, accounts.get(plugin))) if channels else []
        kept = []
        for index in channels:
            count = {}
            for channel, at, sender, name, text, key in reversed(rows):
                if channel != index or at < since or sum(count.values()) >= KEEP or count.get(sender, 0) >= EACH:
                    continue
                count[sender] = count.get(sender, 0) + 1
                kept.append({"channel": index, "at": at, "name": name[:40], "text": text[:240], "id": key})
        listed, words = channels if names is None else names[plugin], (labels or {}).get(plugin, {})
        out[plugin] = {"channels": [{"index": i, "name": n, **({"label": words[i]} if i in words else {})} for i, n in sorted(listed.items())], "messages": kept}
        if stored and stored.get(plugin) is False:
            out[plugin]["stored"] = False
    return {"version": 1, "messages" if names is None else "choose": out}


def send_choice(openclaw, accounts):
    """The names of all channels go to the station, and it answers with the numbers of those that are switched on there.
    Only their texts are sent. A number counts only together with the name that the station saw, so another channel in the same place starts off again."""
    (names, labels), stored = all_channels(openclaw, accounts), stores(openclaw, accounts)
    chosen = numbered("station-chooses.json", "chosen") or {}
    chosen = {plugin: {i: n for i, n in chosen.get(plugin, {}).items() if names[plugin].get(i) == n} for plugin in names}
    for _ in range(2):  # once more when something else is switched on now
        answer = first_json(send(json.dumps(collect_messages(accounts, chosen, names, stored, labels), separators=(",", ":"))) or "")
        wanted = answer.get("chosen") if isinstance(answer, dict) else None
        if not isinstance(wanted, dict):
            raise OSError("the station did not say which channels it wants")
        left, now = MAX_CHANNELS, {}
        for plugin in names:
            asked = wanted.get(plugin) if isinstance(wanted.get(plugin), list) else []
            now[plugin] = {i: n for i, n in names[plugin].items() if i in asked}
            now[plugin] = dict(list(now[plugin].items())[:left])
            left -= len(now[plugin])
        if station_may_choose():  # the owner can take it back at any moment
            write_private(HOME / "station-chooses.json", json.dumps({"names": names, "labels": labels, "chosen": now}))
        if now == chosen:
            return
        chosen = now


def send_messages(openclaw, accounts):
    """In a document of its own, because a station before 2026.12.5 refuses it as a whole and so never writes a text to its card.
    Returns what went wrong. An empty list goes out, too: it clears the display after "channels remove"."""
    choose = station_may_choose()
    if not choose and not (HOME / "channels.json").exists():
        return None
    try:
        if choose:
            send_choice(openclaw, accounts)
        else:
            stored = stores(openclaw, accounts) if any(allowed_channels().values()) else None
            send(json.dumps(collect_messages(accounts, stored=stored), separators=(",", ":")))
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"the station needs version 2026.12.{7 if choose else 5} or newer to {'choose channels' if choose else 'show messages'}" if OLD_STATION in str(error) else str(error)
    return None


def node_channels(openclaw, plugin, account):
    """The names of the channels as the node tells them, {number: name}, and words for the first channel of Meshtastic when it has no name.
    The apps show the name of the radio preset then, for example LongFast. Both are empty when the plugin does not say."""
    try:
        told = openclaw_json(openclaw, "channels", "status", "--json")["channelAccounts"][plugin]
        found = next((a for a in told if a.get("accountId") == (account or "default")), told[0])
        told = found.get("meshChannels", [])
        return ({int(c["index"]): str(c.get("name") or "") for c in told},
                {int(c["index"]): str(c.get("presetName") or "Primary channel")[:32] for c in told if c.get("role") == "primary" and not c.get("name")})
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return {}, {}


def let_station_choose(openclaw, accounts, on):
    file = HOME / "station-chooses.json"
    if on:
        if not (HOME / "config.json").exists():
            sys.exit("Connect a station first.")
        before = file.exists()
        if not before:
            write_private(file, "{}")
        problem = send_messages(openclaw, accounts)
        if problem and not before:
            file.unlink(missing_ok=True)
            sys.exit(f"Nothing was changed, because the station did not answer as it should: {problem}")
        copy_program()
        print("The station may choose among all channels now." + (f" But it could not be reached: {problem}" if problem else " Switch them on there: Settings, What to show, Channels."))
        for plugin, label in sent_plugins():
            if stores(openclaw, accounts, fresh=True)[plugin] is False:
                print(f"{label}: {NOT_STORED}")
        return 1 if problem else 0
    file.unlink(missing_ok=True)
    if not (HOME / "channels.json").exists():
        write_private(HOME / "channels.json", json.dumps({plugin: {} for plugin, _ in PLUGINS}))  # so that an empty list clears the display
    problem = send_messages(openclaw, accounts) if (HOME / "config.json").exists() else None
    print("The station can no longer choose. " + ("Channels that you allowed one by one stay allowed." if any(allowed_channels().values()) else "No message leaves this computer any more."))
    if problem:
        print(f"But the station could not be told now: {problem}")
    return 1 if problem else 0


LEFT_OUT = "left out here, the station can read a node of its own"
NOT_STORED = "the plugin does not store the messages of channels, so there is nothing to show. It stores them only when groupPolicy admits the channel and groupMonitorMode is digest."


def channels(openclaw, accounts, action, plugin, index, name):
    if action in ("station-on", "station-off"):
        return let_station_choose(openclaw, accounts, action == "station-on")
    allowed = allowed_channels()
    if action == "list":
        print("The station " + ("may choose among all channels." if station_may_choose() else "may show only the channels that are allowed here."))
        stored = stores(openclaw, accounts, fresh=True)
        for plugin, label in PLUGINS:
            if left_out(plugin):
                print(f"{label}: {LEFT_OUT}")
            if stored[plugin] is False:
                print(f"{label}: {NOT_STORED}")
            rows = read_messages(message_log(plugin, accounts.get(plugin)))
            count = {}
            for row in rows:
                count[row[0]] = count.get(row[0], 0) + 1
            names, words = node_channels(openclaw, plugin, accounts.get(plugin))
            print(f"{label}:" + ("" if rows or names or allowed[plugin] else " no messages of channels are stored here"))
            for i in sorted({*count, *names, *allowed[plugin]}):
                shown = allowed[plugin].get(i) or names.get(i) or words.get(i) or "no name"
                print(f"  {i}  {json.dumps(shown, ensure_ascii=False)}, {count.get(i, 0)} messages stored, " + ("ALLOWED on the station" if i in allowed[plugin] else "not allowed"))
        return 0
    if plugin is None or index is None or not 0 <= index <= 255:
        sys.exit("Say which one, for example: channels allow meshtastic 1 --name Family")
    if action == "allow":
        if not name and index not in allowed[plugin]:
            names, words = node_channels(openclaw, plugin, accounts.get(plugin))
            name = names.get(index) or words.get(index)
        name = " ".join((name or allowed[plugin].get(index) or "").split())[:32]
        if not name:
            sys.exit("Give the channel a name for the display, for example --name Family")
        if index not in allowed[plugin] and sum(map(len, allowed.values())) >= MAX_CHANNELS:
            sys.exit(f"At most {MAX_CHANNELS} channels. Remove one first.")
        allowed[plugin][index] = name
    elif allowed[plugin].pop(index, None) is None:
        sys.exit("This channel was not allowed.")
    write_private(HOME / "channels.json", json.dumps(allowed))
    print(f"{plugin} channel {index}" + (f", {json.dumps(name, ensure_ascii=False)}, may show its messages on the station." if action == "allow" else " does not leave this computer any more."))
    if (HOME / "mesh-station.py").exists():
        copy_program()  # the automation runs this copy, and it can be older than this command
    if action == "allow" and not any(row[0] == index for row in read_messages(message_log(plugin, accounts.get(plugin)))):
        print("No message of this channel is stored yet. The plugin stores them only when groupPolicy admits the channel and groupMonitorMode is digest.")
    if action == "remove" and station_may_choose():
        print("But the station may still choose this channel. To end that, too: channels station-off")
    if not (HOME / "config.json").exists():
        print("No station is connected yet.")
        return 0
    if left_out(plugin):
        print(f"But nothing of this mesh is sent now: {LEFT_OUT}")
        return 0
    problem = send_messages(openclaw, accounts)
    print(f"But they could not be sent now: {problem}" if problem else "The station knows. " + (
        "Now switch the channel on there: Settings, What to show, Channels." if action == "allow" else "It shows them no longer."))
    return 1 if problem else 0


# ---- the stations of a mesh, only after "stations on" or "map on" -----------------

# What a station is for, in the few words that the display knows. direct.py has the same list.
KINDS = {"client": "client", "client_mute": "client", "client_hidden": "client", "client_base": "client", "tak": "client",
         "router": "router", "router_client": "router", "router_late": "router", "repeater": "repeater",
         "tracker": "tracker", "tak_tracker": "tracker", "lost_and_found": "tracker", "sensor": "sensor"}
MESHCORE_KINDS = {1: "client", 2: "repeater", 3: "room", 4: "sensor"}


def state_file(name):
    try:
        doc = json.loads((STATE / name).read_text())
        return doc if isinstance(doc, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def named(base, account):
    """The file of an account, as the plugins name it."""
    clean = re.sub(r"[^a-z0-9_-]", "-", (account or "default").strip().lower()).strip("-")[:64] or "default"
    return f"{base}.json" if clean == "default" else f"{base}.{clean}.json"


def place(record):
    """Latitude and longitude, or None. 0, 0 is how a node says that it does not know."""
    if not isinstance(record, dict):
        return None
    lat, lon = number(record.get("lat")), number(record.get("lon"))
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return lat, lon


def rows(doc, key):
    return [r for r in doc.get(key) or [] if isinstance(r, dict)] if isinstance(doc.get(key), list) else []


def meshtastic_stations(account):
    """The own place, and of each other station: name, place, last heard, hops, blur in km, (kind, signal in dB, battery in percent)."""
    own, found = None, []
    for n in rows(state_file(named("meshtastic-nodes", account)), "nodes"):
        if n.get("self") is True:
            own = place(n)
            continue
        bits = number(n.get("precisionBits"))
        blur = None if bits is None else 0 if bits >= 32 else 2 ** (32 - bits) * 1e-7 * 111.32 / 2
        hops = "MQTT" if n.get("viaMqtt") is True else number(n.get("hopsAway"))
        metrics = n["deviceMetrics"] if isinstance(n.get("deviceMetrics"), dict) else {}
        # The signal belongs to the last radio on the way, so it says something about this station only without a hop.
        about = (KINDS.get(str(n.get("role"))), number(n.get("snr")) if hops == 0 else None, number(metrics.get("batteryLevel")))
        name = "" if n.get("name") == n.get("id") else n.get("name")  # the plugin writes the id when it knows no name
        found.append((name, place(n), number(n.get("lastHeard")), hops, blur, about))
    return own, found


def meshcore_stations(account):
    status = state_file(named("meshcore-node-status", account))
    own_key = str(status.get("pubkey") or "").lower()
    found = []
    for c in rows(state_file("meshcore-advert-contacts.json"), "contacts"):
        key = str(c.get("publicKeyHex") or "").lower()
        if c.get("accountId", account or "default") != (account or "default") or not key or (own_key and key.startswith(own_key)):
            continue
        path = c.get("outPathLen")
        hops = path & 63 if isinstance(path, int) and path & 0xFF != 0xFF else None
        found.append((c.get("advName"), place(c), number(c.get("lastAdvert")), hops, 0, (MESHCORE_KINDS.get(number(c.get("type"))), None, None)))  # lastHeardAt is not a sign of life, every sync sets it
    return place(status.get("position")), found


def age_of(heard, now):
    """A clock that runs ahead tells nothing. Up to five minutes count as now."""
    return round(max(0, now - heard)) if heard and heard <= now + 300 else None


def km_from(centre, spot):
    """How far east and north a place is. street-map.py uses the same numbers."""
    return (((spot[1] - centre[1] + 540) % 360 - 180) * 111.32 * math.cos(math.radians(centre[0])), (spot[0] - centre[0]) * 110.574)


def middle_of(plugin, account):
    """The centre of a map, whether it is the own radio, all stations, and the ones with a usable position."""
    own, stations = (meshtastic_stations if plugin == "meshtastic" else meshcore_stations)(account)
    usable = [s for s in stations if s[1] and (s[4] is None or s[4] <= MAP_BLUR_KM)]
    centre = own or place(state_file(named(f"{plugin}-map-centre", account)))
    known = bool(centre)
    if not centre and usable:
        centre = tuple(sorted(s[1][axis] for s in usable)[len(usable) // 2] for axis in (0, 1))
    return centre, known, stations, usable


def around(plugin, account, now):
    """The map of one mesh in km from the own radio, or None if the plugin has no list. No coordinate is in it."""
    centre, known, stations, usable = middle_of(plugin, account)
    if not stations:
        return None
    found = []
    for name, spot, heard, hops, blur, _ in usable:
        east, north = km_from(centre, spot)
        if math.hypot(east, north) <= MAP_KM:
            found.append([str(name or "")[:40], round(east, 1), round(north, 1), age_of(heard, now), hops, blur and round(blur, 1)])
    found.sort(key=lambda s: math.inf if s[3] is None else s[3])
    out = {"centre": "own" if known else "middle", "total": len(stations), "stations": found[:MAP_STATIONS]}
    for kind in GROUNDS:
        ground = ground_centre(kind)
        if ground and centre:
            # Each mesh has a centre of its own, so the display must know how far the street map is moved against it.
            shift = [round(km, 2) for km in km_from(centre, ground[1])]
            if math.hypot(*shift) <= MAP_SHIFT_KM:
                out[kind] = [ground[0], *shift]
    return out


def collect_map(accounts):
    found = {plugin: around(plugin, accounts.get(plugin), time.time()) for plugin, _ in sent_plugins()}
    maps = {plugin: one for plugin, one in found.items() if one}
    # For both meshes on one map: how far the centre of the first one is from each centre.
    centres = {plugin: middle_of(plugin, accounts.get(plugin))[0] for plugin in maps}
    first = next(filter(None, centres.values()), None)
    for plugin, one in maps.items():
        shift = [round(km, 2) for km in km_from(centres[plugin], first)] if centres[plugin] else None
        if shift and math.hypot(*shift) <= MAP_SHIFT_KM:
            one["first"] = shift
    return {"version": 1, "maps": maps}


def collect_weather(account, now):
    """Sensors of the last day: name, seconds since they told, °C, % humidity, hPa. Only newer versions of the Meshtastic plugin keep it."""
    found = []
    for n in rows(state_file(named("meshtastic-nodes", account)), "nodes"):
        told = n["environment"] if isinstance(n.get("environment"), dict) else {}
        age = age_of(number(told.get("at")), now)
        values = [number(told.get(key)) for key in ("temperature", "relativeHumidity", "barometricPressure")]
        if age is not None and age < 24 * 3600 and any(value is not None for value in values):
            found.append(["" if n.get("name") == n.get("id") else str(n.get("name") or "")[:40], age, *(None if v is None else round(v, 1) for v in values)])
    return sorted(found, key=lambda row: row[1])[:LISTED_STATIONS]


def collect_stations(accounts, now=None):
    """All stations that the radios know, those heard last first: name, seconds since it was heard, hops, kind, signal, battery. And the weather."""
    out, now = {}, time.time() if now is None else now
    for plugin, _ in sent_plugins():
        stations = (meshtastic_stations if plugin == "meshtastic" else meshcore_stations)(accounts.get(plugin))[1]
        found = [[str(name or "")[:40], age_of(heard, now), hops, *about] for name, _, heard, hops, _, about in stations]
        found.sort(key=lambda s: math.inf if s[1] is None else s[1])
        if found:
            out[plugin] = {"total": len(found), "list": found[:LISTED_STATIONS]}
            weather = collect_weather(accounts.get(plugin), now) if plugin == "meshtastic" else []
            if weather:
                out[plugin]["weather"] = weather
    return {"version": 1, "stations": out}


def stations_are_on():
    return (HOME / "stations-on").exists()


def send_stations(accounts):
    """In a document of its own, for the same reason as the messages. Returns what went wrong."""
    if not stations_are_on():
        return None
    try:
        send(json.dumps(collect_stations(accounts), separators=(",", ":"), ensure_ascii=False))
    except (OSError, subprocess.TimeoutExpired) as error:
        return "the station needs version 2026.12.8 or newer for the list" if OLD_STATION in str(error) else str(error)
    return None


def switch_stations(action, accounts):
    if action == "on":
        if not (HOME / "config.json").exists():
            sys.exit("Connect a station first.")
        write_private(HOME / "stations-on", "")
        copy_program()
    if action == "off":
        (HOME / "stations-on").unlink(missing_ok=True)
        try:
            send(json.dumps({"version": 1, "stations": {}}))
        except (OSError, subprocess.TimeoutExpired):
            print("The station does not answer. It forgets the list by itself after 15 minutes.")
    problem = send_stations(accounts) if action == "on" else None
    print(f"The list of stations is {'on' if stations_are_on() else 'off'}." + (" Now switch it on at the display, too: Settings, What to show, List of stations." if action == "on" else ""))
    if problem:
        print(f"But it could not be sent now: {problem}")
    if action != "off":
        for plugin, label in sent_plugins():
            one = collect_stations(accounts)["stations"].get(plugin)
            print(f"{label}: " + (f"{one['total']} stations known" if one else "the plugin has no list of stations here"))
    return 1 if problem else 0


def map_is_on():
    return (HOME / "map-on").exists()


def send_map(accounts):
    """Also in a document of its own, for the same reason. Returns what went wrong."""
    if not map_is_on():
        return None
    try:
        send(json.dumps(collect_map(accounts), separators=(",", ":"), ensure_ascii=False))  # else 500 names of emoji are too much for the station
    except (OSError, subprocess.TimeoutExpired) as error:
        return "the station needs a newer version for the map" if OLD_STATION in str(error) else str(error)
    return None


def ground_centre(kind):
    """The name of the street map or satellite picture on the station and its middle. The middle stays on this computer."""
    try:
        stored = json.loads((HOME / f"{kind}.json").read_text())
        return (stored["id"], place(stored)) if isinstance(stored["id"], str) and place(stored) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def skill_part(name):
    """A program that only loads a region. It is only in the folder of the skill, the copy for the automation does not need it."""
    path = Path(__file__).resolve().with_name(f"{name}.py")
    if not path.exists():
        sys.exit(f"{path.name} is missing. Run this command from the folder of the skill.")
    sys.dont_write_bytecode = True  # a __pycache__ here looks like a local change to OpenClaw, and it refuses the next update
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), path)
    part = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(part)
    return part


def load_ground(kind, centre, source):
    """What the station gets, without a coordinate."""
    street_map = skill_part("street-map")
    if kind == "streets":
        return {"levels": street_map.cut(*centre, source or street_map.SOURCE)}
    found = skill_part("satellite").pictures(*centre, street_map.reader)
    return {"pictures": [[km, base64.b64encode(jpeg).decode()] for km, jpeg in found]}


def forget_ground(kind):
    """Returns what went wrong. The station keeps this on its card, so it must hear about it."""
    if not ground_centre(kind):
        return None
    try:
        send(json.dumps({"version": 1, kind: {}}))
    except (OSError, subprocess.TimeoutExpired) as error:
        return str(error)
    (HOME / f"{kind}.json").unlink(missing_ok=True)
    return None


def region(plugins, accounts):
    """Which mesh a street map is cut around, and where: the own radio first, else the middle of the stations."""
    centres = [(plugin, *middle_of(plugin, accounts.get(plugin))[:2]) for plugin, _ in plugins]
    return next(((p, c) for p, c, known in centres if c and known), None) or next(((p, c) for p, c, _ in centres if c), (None, None))


def grounds_of(plugin, accounts):
    """What on the station shows the region of this mesh. Before version 1.4.0 the file did not name the mesh."""
    return [kind for kind in GROUNDS if ground_centre(kind)
            and (json.loads((HOME / f"{kind}.json").read_text()).get("mesh") or region(PLUGINS, accounts)[0]) == plugin]


def switch_ground(kind, on, accounts, source=None):
    name, size = GROUNDS[kind]
    if not on:
        problem = forget_ground(kind)
        print(f"The station could not delete the {name}: {problem}. Try again when it is on." if problem else f"There is no {name} on the station any more.")
        return 1 if problem else 0
    if not map_is_on():
        sys.exit("Switch the map on first: map on")
    mesh, centre = region(sent_plugins(), accounts)  # a mesh that is left out must not decide it
    if not centre:
        sys.exit("No position is known yet, neither of your radio nor of another station.")
    print(f"Loading the region, about {size} MB ...", flush=True)
    try:
        found = load_ground(kind, centre, source)
    except (OSError, ValueError) as error:
        sys.exit(f"The {name} could not be loaded: {error}")
    key = secrets.token_hex(8)
    text = json.dumps({"version": 1, kind: {"id": key, **found}}, separators=(",", ":"), ensure_ascii=False)
    try:
        send(text)
    except (OSError, subprocess.TimeoutExpired) as error:
        old = any(words in str(error) for words in (OLD_STATION, "too much data"))
        sys.exit(f"The station needs version 2026.12.6 or newer for the {name}." if old else str(error))
    write_private(HOME / f"{kind}.json", json.dumps({"id": key, "lat": centre[0], "lon": centre[1], "mesh": mesh}))
    copy_program()
    problem = send_map(accounts)
    print(f"The {name} is on the station, {round(len(text.encode()) / 1000)} KB. It stays there and is not loaded again."
          + (f" But the stations could not be sent now: {problem}" if problem else ""))
    return 1 if problem else 0


def switch_map(action, accounts):
    if action == "on":
        if not (HOME / "config.json").exists():
            sys.exit("Connect a station first.")
        write_private(HOME / "map-on", "")
        copy_program()
    if action == "off":
        (HOME / "map-on").unlink(missing_ok=True)
        try:
            send(json.dumps({"version": 1, "maps": {}}))
        except (OSError, subprocess.TimeoutExpired):
            print("The station does not answer. It forgets the stations by itself after 15 minutes.")
        for kind, (name, _) in GROUNDS.items():
            if forget_ground(kind):
                print(f"The {name} is still on its card. Delete it later with: map {kind} off")
    problem = send_map(accounts) if action == "on" else None
    print(f"The map is {'on' if map_is_on() else 'off'}." + (" Now switch it on at the display, too: Settings, What to show, Map." if action == "on" else ""))
    if problem:
        print(f"But it could not be sent now: {problem}")
    for kind, (name, _) in GROUNDS.items():
        if ground_centre(kind):
            print(f"A {name} is on the station.")
    for plugin, label in sent_plugins():
        one = around(plugin, accounts.get(plugin), time.time())
        if one and action != "off":
            print(f"{label}: {len(one['stations'])} of {one['total']} stations have a position. "
                  + ("Distances count from your radio." if one["centre"] == "own" else
                     "Your radio has no position, so distances count from the middle of the stations. The station-map.py of the plugin can save a centre with --set-center."))
    return 1 if problem else 0


# ---- one mesh less, because the station has a node of its own for it ---------------

def switch_mesh(openclaw, accounts, plugin, action):
    if plugin is None or action is None:
        for one, label in PLUGINS:
            print(f"{label}: {LEFT_OUT if left_out(one) else 'sent to the station, if the plugin is installed'}")
        return 0
    if not (HOME / "config.json").exists():
        sys.exit("Connect a station first.")
    label, mark, grounds = dict(PLUGINS)[plugin], HOME / f"{plugin}-off", []
    if action == "off":
        if not any(n["id"] != plugin for n in collect(openclaw, accounts)["networks"]):
            sys.exit("Nothing was changed, because then there is nothing left to send. To end the connection: disconnect, and UNBIND at the display.")
        grounds = grounds_of(plugin, accounts)
        write_private(mark, "")
    else:
        mark.unlink(missing_ok=True)
    copy_program()
    print(f"{label} is " + ("left out from now on." if action == "off" else "sent again, with the channels, the list and the map that you allowed before."))
    for kind in grounds:
        name = GROUNDS[kind][0]
        print(f"The {name} showed the region of {label}, so it " + (f"must go, too, but the station does not answer. Delete it later with: map {kind} off" if forget_ground(kind)
              else f"is deleted on the station. Load it again for the other mesh with: map {kind} on"))
    problem = push(openclaw, accounts, None)
    if problem:
        print("But the station could not be told now. The automation tries again every minute.")
    if action == "off":
        print(f"Now choose the node at the display: Settings, Mesh setup, {label}, USB cable or Network. "
              "Never the node that OpenClaw uses: a node serves one connection, so OpenClaw would lose it.")
    else:
        print(f"At the display, set it back: Settings, Mesh setup, {label}, Through OpenClaw.")
    return problem


# ---- pairing (the protocol is described in station/admin.py) ---------------------

def bind_proof(code, *parts):
    clean = re.sub(r"[^A-Z0-9]", "", code.upper()).encode()
    secret = hashlib.pbkdf2_hmac("sha256", clean, b"mesh-monitor-station bind 1", 200_000)  # the Python of macOS has no scrypt
    return hmac.new(secret, json.dumps(parts).encode(), hashlib.sha256).hexdigest()


def write_private(path, text):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temp = path.with_name(f".{path.name}.{os.getpid()}")
    with os.fdopen(os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
        out.write(text)
    os.replace(temp, path)


def clean_address(host):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        sys.exit(f"The station address is a name or an IPv4 address, for example {STATION}")
    return host


def clean_code(code):
    code = re.sub(r"[^A-Z0-9]", "", code.upper())
    if not CODE.fullmatch(code):
        sys.exit("This is not a code of the station. It has 12 letters and digits, for example K7QM-2XPA-9RTD.")
    return code


def forget_permissions(host_key):
    """What the owner allowed was for one station. Another one, known by its host key, starts with everything off."""
    try:
        before = (HOME / "known_hosts").read_text().split()[1:3]
    except OSError:
        return
    if before != host_key.split():
        for name in PERMISSIONS:
            (HOME / name).unlink(missing_ok=True)
        print("This is another station than before. Messages, the list of stations and the map are off for it, until you allow them again. "
              "On the old station: Mesh setup, OpenClaw, UNBIND. It then deletes its street map and satellite picture, too.")


def bind(host, code, name, port=None):
    clean_address(host)
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    new_key = HOME / "key.new"
    for old in (new_key, HOME / "key.new.pub"):
        old.unlink(missing_ok=True)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", "", "-f", str(new_key)], check=True)
    key = " ".join((HOME / "key.new.pub").read_text().split()[:2])
    nonce = secrets.token_hex(16)
    ask = {"key": key, "nonce": nonce, "name": name, "proof": bind_proof(code, "gateway", key, nonce, name)}
    try:
        with socket.create_connection((host, port or BIND_PORT), timeout=10) as link_:
            link_.sendall(json.dumps(ask).encode() + b"\n")
            answer = json.loads(link_.makefile("rb").readline(4096) or b"{}")
    except (OSError, ValueError) as error:
        sys.exit(f"The station does not answer ({error}). Is the code still on its display?" + local_network_hint(error))
    if answer.get("error"):
        sys.exit("The station refused the code. Check it, and get a new one after three tries.")
    host_key, proof = str(answer.get("hostKey", "")), str(answer.get("proof", ""))
    if not re.fullmatch(r"ssh-ed25519 [A-Za-z0-9+/]{68}", host_key) or not hmac.compare_digest(
            bind_proof(code, "station", host_key, key, nonce).encode(), proof.encode()):
        sys.exit("The answer does not come from the station with this code. Nothing was saved.")
    forget_permissions(host_key)
    # The station has taken the new key by now, so the old one is of no use any more.
    new_key.replace(HOME / "key")
    (HOME / "key.new.pub").replace(HOME / "key.pub")
    write_private(HOME / "known_hosts", f"mesh-station {host_key}\n")
    write_private(HOME / "config.json", json.dumps({"host": host}))


# ---- sending --------------------------------------------------------------------

def send(text):
    try:
        host = json.loads((HOME / "config.json").read_text())["host"]
    except (OSError, ValueError, KeyError):
        raise OSError("not bound to a station yet") from None
    cmd = ["ssh", "-F", "none", "-T", "-i", str(HOME / "key"), "-o", "IdentitiesOnly=yes", "-o", "BatchMode=yes",
           "-o", "StrictHostKeyChecking=yes", "-o", f'UserKnownHostsFile="{HOME / "known_hosts"}"', "-o", "HostKeyAlias=mesh-station",
           "-o", "HostKeyAlgorithms=ssh-ed25519", "-o", "ConnectTimeout=10", f"{USER}@{host}", "receive"]
    done = subprocess.run(cmd, input=text, encoding="utf-8", errors="replace", capture_output=True, timeout=30)  # a name can hold half an emoji
    if done.returncode != 0:
        raise OSError(done.stderr.strip()[:200] or f"ssh ended with code {done.returncode}")
    return done.stdout[:4096]


def push(openclaw, accounts, every, job=False):
    last_words = None
    while True:
        started = time.monotonic()
        texts = send_messages(openclaw, accounts)  # first, because somebody waits for them
        problem = None
        try:
            send(json.dumps(collect(openclaw, accounts), separators=(",", ":")))
        except (OSError, subprocess.TimeoutExpired) as error:
            problem = str(error)
        missing = [f"{what}: {why}" for what, why in (("messages", texts), ("list of stations", None if problem else send_stations(accounts)), ("map", None if problem else send_map(accounts))) if why]
        words = problem or WORKS + (f", but not the {', not the '.join(missing)}" if missing else "")
        if words != last_words:  # one line per change, not one per minute
            print(f"{datetime.now().isoformat(timespec='seconds')} {words}", file=sys.stderr, flush=True)
            last_words = words
        if not every:
            return 1 if problem and not job else 0  # OpenClaw waits up to an hour after errors, but a station may be off for a while
        time.sleep(max(1, max(30, every) - (time.monotonic() - started)))


# ---- the way a user takes: check, connect, status, disconnect -----------------------

def local_network_hint(error):
    if sys.platform != "darwin" or getattr(error, "errno", None) != errno.EHOSTUNREACH:
        return ""
    return (" On a Mac this usually means that macOS blocks the local network for this program. A person must allow it once at the screen:"
            " System Settings, Privacy & Security, Local Network, often the entry named node.")


def reach(host):
    """None when the station answers, else what is wrong. SSH is the one port that is always open there."""
    try:
        socket.create_connection((host, 22), timeout=8).close()
    except socket.gaierror:
        return f"The name {host} is not known here. Use the address from the display."
    except OSError as error:
        return f"The station {host} does not answer ({error}). Is it on, and in the same network?" + local_network_hint(error)
    return None


def feed_problem(networks):
    if not networks:
        return "OpenClaw has no mesh numbers. It needs openclaw-meshtastic or openclaw-meshcore, version 2026.12.9 or newer, switched on."
    if all("error" in n for n in networks):
        return "The OpenClaw gateway does not answer, or the mesh plugins have no numbers yet."
    return None


def check(openclaw, accounts, host):
    """What connect needs, before the code with its five minutes is on the display. Returns the problems."""
    if not shutil.which(openclaw):
        return ["The openclaw command was not found. Add --openclaw with its full path."]
    networks = collect(openclaw, accounts)["networks"]
    for plugin, label in PLUGINS:
        if left_out(plugin):
            print(f"{label}: {LEFT_OUT}")
    for n in networks:
        print(f"{n['label']}: " + (n.get("error") or f"{n['heard24h'] or 0} stations heard in 24 hours"))
    return [p for p in (feed_problem(networks), reach(host)) if p]


def openclaw_json(openclaw, *args, timeout=60):
    """The answer of an openclaw command, or an OSError with its last words."""
    try:
        done = subprocess.run([openclaw, *args], capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise OSError("OpenClaw does not answer in time") from None
    answer = first_json(done.stdout)
    if done.returncode != 0 or not isinstance(answer, dict):
        words = (done.stderr.strip() or done.stdout.strip()).splitlines()
        raise OSError(words[-1][:200] if words else f"openclaw ended with code {done.returncode}")
    return answer


def find_jobs(openclaw):
    jobs = openclaw_json(openclaw, "cron", "list", "--all", "--json").get("jobs")
    return [j for j in jobs or [] if isinstance(j, dict) and j.get("declarationKey") == SERVICE]


def install_job(openclaw, accounts):
    """OpenClaw itself starts the sender every minute. So there is no second service, and on a Mac the
    network permission of the gateway is enough. The key makes sure that there is only one such job."""
    copy_program()
    command = [shutil.which("python3") or sys.executable, "-I", str(HOME / "mesh-station.py"), "push", "--job", "--openclaw", openclaw]
    for plugin, account in accounts.items():
        command += ["--account", f"{plugin}={account}"]
    more = ["--command-env", f"MESH_STATION_HOME={HOME}"] if "MESH_STATION_HOME" in os.environ else []
    for job in find_jobs(openclaw):  # a new one also takes over changed paths, and a job that was switched off
        openclaw_json(openclaw, "cron", "rm", job["id"], "--json")
    openclaw_json(openclaw, "cron", "add", "--declaration-key", SERVICE, "--name", JOB_NAME, "--every", "1m",
                  "--command-argv", json.dumps(command), *more, "--timeout-seconds", "150", "--no-deliver", "--json")
    return find_jobs(openclaw)[0]["id"]


def last_run(openclaw, job):
    """The words of the last run, or None if there was none."""
    entries = openclaw_json(openclaw, "cron", "runs", "--id", job, "--limit", "1").get("entries")
    if not entries:
        return None
    return str(entries[0].get("summary") or entries[0].get("error") or entries[0].get("status"))[:300]


def connect(openclaw, accounts, host, code, name):
    code = clean_code(code)
    clean_address(host)
    problems = check(openclaw, accounts, host)
    if problems:
        sys.exit("\n".join(["Not connected, the code was not used.", *problems]))
    found = shutil.which(openclaw)
    bind(host, code, name)
    print("Paired with the station.")
    send(json.dumps(collect(openclaw, accounts), separators=(",", ":")))
    print("The first numbers are on the display.")
    if service_files(found, {})[0].exists():
        service("remove", openclaw, {})
    try:
        job = install_job(found, accounts)
        openclaw_json(found, "cron", "run", job, "--wait", "--wait-timeout", "2m", timeout=150)
        words = last_run(found, job) or "it did not run"
    except OSError as error:
        sys.exit(f"The pairing works, but OpenClaw could not start sending every minute: {error}")
    if WORKS not in words:
        sys.exit(f"The pairing works, but the first automatic run did not: {words}")
    print("OpenClaw sends the numbers every minute from now on.")


def status(openclaw):
    try:
        host = json.loads((HOME / "config.json").read_text())["host"]
    except (OSError, ValueError, KeyError):
        print("Not connected to a station.")
        return 1
    print(f"Paired with {host}.")
    for plugin, label in PLUGINS:
        if left_out(plugin):
            print(f"{label}: {LEFT_OUT}")
    own = service_files(openclaw, {})[0].exists()
    if own:
        print(f"A background service of its own sends the numbers. Its messages: {HOME / 'push.log'}")
    jobs = find_jobs(openclaw)
    if not jobs:
        print("" if own else "But nothing sends the numbers. Connect again with a new code.", end="" if own else "\n")
        return 0 if own else 1
    words = last_run(openclaw, jobs[0]["id"]) or "no run yet"
    print("The automation in OpenClaw is " + ("on" if jobs[0].get("enabled") else "OFF") + f". Last run: {words}")
    return 0 if jobs[0].get("enabled") and WORKS in words else 1


def disconnect(openclaw):
    for kind in GROUNDS:
        forget_ground(kind)  # if the station is off, UNBIND there deletes it, too
    if service_files(openclaw, {})[0].exists():
        service("remove", openclaw, {})
    for job in find_jobs(openclaw):
        openclaw_json(openclaw, "cron", "rm", job["id"], "--json")
    for name in ("config.json", "key", "key.pub", "known_hosts", *PERMISSIONS, *(f"{plugin}-off" for plugin, _ in PLUGINS), "mesh-station.py"):
        (HOME / name).unlink(missing_ok=True)
    print("Nothing is sent any more. On the display: Mesh setup, OpenClaw, UNBIND.")


# ---- background service -------------------------------------------------------------

def service_files(openclaw, accounts):
    """Where the service goes, its text, and the commands to start and stop it."""
    command = [sys.executable, "-I", str(HOME / "mesh-station.py"), "push", "--every", "60", "--openclaw", openclaw]
    for plugin, account in accounts.items():
        command += ["--account", f"{plugin}={account}"]
    if sys.platform == "darwin":
        label = f"local.{SERVICE}"
        path = Path.home() / "Library" / "LaunchAgents" / f"{label}.plist"
        text = plistlib.dumps({
            "Label": label, "ProgramArguments": command, "RunAtLoad": True, "KeepAlive": True, "ThrottleInterval": 30,
            "EnvironmentVariables": {"PATH": os.environ.get("PATH", "")}, "StandardErrorPath": str(HOME / "push.log"),
        }).decode()
        domain = f"gui/{os.getuid()}"
        return path, text, [["launchctl", "bootstrap", domain, str(path)]], [["launchctl", "bootout", f"{domain}/{label}"]]
    path = Path.home() / ".config" / "systemd" / "user" / f"{SERVICE}.service"

    def quoted(value):
        return json.dumps(value, ensure_ascii=False).replace("%", "%%").replace("$", "$$")

    text = "\n".join(["[Unit]", "Description=Numbers for the mesh monitor station", "", "[Service]",
                      f"Environment={quoted('PATH=' + os.environ.get('PATH', '')).replace('$$', '$')}",
                      "ExecStart=" + " ".join(map(quoted, command)), "Restart=always", "RestartSec=30", "",
                      "[Install]", "WantedBy=default.target", ""])
    start = [["systemctl", "--user", "daemon-reload"], ["systemctl", "--user", "enable", "--now", path.name]]
    return path, text, start, [["systemctl", "--user", "disable", "--now", path.name]]


def copy_program():
    """What runs every minute must not depend on a folder you may delete."""
    source = Path(__file__).resolve()
    if source != HOME / "mesh-station.py":
        shutil.copyfile(source, HOME / "mesh-station.py")


def service(action, openclaw, accounts):
    found = shutil.which(openclaw)
    if action == "install" and not found:
        sys.exit("The openclaw command was not found. Add --openclaw with its full path.")
    path, text, start, stop = service_files(found or openclaw, accounts)
    if path.exists():
        for cmd in stop:
            subprocess.run(cmd, capture_output=True)
    if action == "remove":
        path.unlink(missing_ok=True)
        print("The service is removed. The station shows its last data as old.")
        return
    if not (HOME / "config.json").exists():
        sys.exit("Bind this machine to the station first.")
    copy_program()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    for cmd in start:
        for attempt in range(5):  # launchd needs a moment after bootout
            if subprocess.run(cmd, capture_output=attempt < 4).returncode == 0:
                break
            time.sleep(1)
        else:
            sys.exit(f"Could not start the service: {' '.join(cmd)}")
    print("The service sends the numbers every minute.")


def main():
    top = argparse.ArgumentParser(description="Send the numbers of the OpenClaw mesh plugins to the mesh monitor station.")
    sub = top.add_subparsers(dest="command", required=True)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--account", action="append", default=[], metavar="PLUGIN=ID", help="a named account")
    common.add_argument("--openclaw", default="openclaw", help="path of the openclaw command")
    look = sub.add_parser("check", parents=[common], help="is everything ready? changes nothing")
    look.add_argument("station", nargs="?", default=STATION)
    join = sub.add_parser("connect", parents=[common], help="pair with the station and keep sending")
    join.add_argument("code", help="the code on its display")
    join.add_argument("station", nargs="?", default=STATION)
    join.add_argument("--name", default="OpenClaw gateway", help="shown on the station")
    sub.add_parser("status", parents=[common], help="does it still work?")
    sub.add_parser("disconnect", parents=[common], help="stop sending and forget the station")
    everybody = sub.add_parser("stations", parents=[common], help="send the list of all stations, too")
    everybody.add_argument("action", nargs="?", choices=("on", "off", "state"), default="state")
    one = sub.add_parser("mesh", parents=[common], help="leave one mesh out, because the station reads a node of its own")
    one.add_argument("plugin", nargs="?", choices=[plugin for plugin, _ in PLUGINS])
    one.add_argument("action", nargs="?", choices=("on", "off"))
    chart = sub.add_parser("map", parents=[common], help="send the stations around you, too")
    chart.add_argument("action", nargs="?", choices=("on", "off", "state", *GROUNDS), default="state")
    chart.add_argument("switch", nargs="?", choices=("on", "off"), default="on", help="with streets or satellite: store it on the station, or delete it")
    chart.add_argument("--source", metavar="FILE", help="with streets: another PMTiles file with the layers of Protomaps, an https address or a file")
    pair = sub.add_parser("bind", help="pair this machine with the station")
    pair.add_argument("station", help="name or IP address of the station")
    pair.add_argument("code", help="the code on its display")
    pair.add_argument("--name", default="OpenClaw gateway", help="shown on the station")
    sub.add_parser("show", parents=[common], help="show the data and send nothing")
    once = sub.add_parser("push", parents=[common], help="send once")
    once.add_argument("--every", type=int, metavar="SECONDS", help="keep sending (at least 30)")
    once.add_argument("--job", action="store_true", help="for the automation: a station that is off is no error")
    sub.add_parser("service", parents=[common], help="send in the background").add_argument("action", choices=("install", "remove"))
    texts = sub.add_parser("channels", parents=[common], help="which channels may show their messages on the station")
    texts.add_argument("action", choices=("list", "allow", "remove", "station-on", "station-off"))
    texts.add_argument("plugin", nargs="?", choices=[plugin for plugin, _ in PLUGINS])
    texts.add_argument("channel", nargs="?", type=int, help="its number on the node")
    texts.add_argument("--name", help="what the display calls it")
    args = top.parse_args()
    if args.command == "bind":
        bind(args.station, clean_code(args.code), args.name)
        print("Bound. Next: python3 mesh-station.py show, then python3 mesh-station.py service install")
        return 0
    accounts = dict(a.split("=", 1) for a in args.account if "=" in a)
    if args.command == "show":
        print(json.dumps(collect(args.openclaw, accounts), indent=2))
        if any(allowed_channels().values()) and not station_may_choose():
            print(json.dumps(collect_messages(accounts), indent=2, ensure_ascii=False))
        if station_may_choose():
            names, labels = all_channels(args.openclaw, accounts)
            print(json.dumps(collect_messages(accounts, numbered("station-chooses.json", "chosen") or {}, names, labels=labels), indent=2, ensure_ascii=False))
        if stations_are_on():
            print(json.dumps(collect_stations(accounts), ensure_ascii=False))
        if map_is_on():
            print(json.dumps(collect_map(accounts), ensure_ascii=False))
        return 0
    if args.command == "mesh":
        return switch_mesh(args.openclaw, accounts, args.plugin, args.action)
    if args.command == "stations":
        return switch_stations(args.action, accounts)
    if args.command == "channels":
        return channels(args.openclaw, accounts, args.action, args.plugin, args.channel, args.name)
    if args.command == "service":
        return service(args.action, args.openclaw, accounts)
    if args.command == "check":
        problems = check(args.openclaw, accounts, clean_address(args.station))
        print("\n".join(problems) if problems else "Everything is ready. Now the code from the display is needed.")
        return 1 if problems else 0
    if args.command == "connect":
        return connect(args.openclaw, accounts, args.station, args.code, args.name)
    if args.command == "map" and args.action in GROUNDS:
        return switch_ground(args.action, args.switch == "on", accounts, args.source)
    if args.command == "map":
        return switch_map(args.action, accounts)
    if args.command == "status":
        return status(args.openclaw)
    if args.command == "disconnect":
        return disconnect(args.openclaw)
    return push(args.openclaw, accounts, args.every, args.job)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
    except OSError as error:
        sys.exit(str(error))
