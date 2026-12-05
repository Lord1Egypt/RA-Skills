#!/usr/bin/env python3
"""
setup.py - configuration wizard and whitelist manager for meshtastic-bridge.

  setup.py                        full wizard: connection (USB or Wi-Fi), udev rule, node radio
                                  settings, group channel, whitelist, limits, agent notifications
  setup.py list                   show the whitelist
  setup.py allow                  add contacts or groups, picking from what the bridge has heard
  setup.py allow contact ALIAS !NODEID [--receive-only] [--no-notify]
  setup.py allow group NAME [--anyone] [--receive-only] [--no-notify]
  setup.py deny NAME              remove a contact or a group

Everything that is not on the whitelist is ignored. The running bridge picks up
whitelist changes by itself. Meant to be run interactively by the owner of the machine.
This script never runs sudo: the one privileged step (the udev rule) is printed for you to run.
"""
import argparse
import base64
import getpass
import glob
import json
import os
import pathlib
import re
import secrets
import shlex
import shutil
import socket
import subprocess
import sys
import time

BASE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import meshcfg  # noqa: E402

UNIT = "meshtastic-bridge.service"
RULE_PATH = "/etc/udev/rules.d/99-meshtastic.rules"
RW = os.R_OK | os.W_OK
HEX4 = re.compile(r"^[0-9a-f]{4}$")
USER_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
CHIPS = {
    ("10c4", "ea60"): "Silicon Labs CP210x (Heltec V3, many ESP32 boards)",
    ("1a86", "7523"): "WCH CH340",
    ("1a86", "55d4"): "WCH CH9102",
    ("1a86", "55d3"): "WCH CH343",
    ("0403", "6001"): "FTDI FT232",
    ("303a", "1001"): "ESP32-S3 native USB (T-Deck, Heltec V4, T-Beam S3...)",
}
VENDORS = {"239a": "nRF52 board (RAK4631, T-Echo, ThinkNode M-series...)",
           "2886": "Seeed board (XIAO, Wio Tracker...)", "10c4": "Silicon Labs USB serial", "1a86": "WCH USB serial"}


# ---------------------------------------------------------------- prompts
def say(msg=""):
    print(msg, flush=True)


def ask(prompt, default=None):
    suffix = f" [{default}]" if default not in (None, "") else ""
    while True:
        try:
            value = input(f"{prompt}{suffix}: ").strip().lstrip("\ufeff")
        except EOFError:
            value = ""
        if value:
            return value
        if default is not None:
            return str(default)


def yes(prompt, default=True):
    while True:
        try:
            value = input(f"{prompt} [{'Y/n' if default else 'y/N'}]: ").strip().lower()
        except EOFError:
            value = ""
        if not value:
            return default
        if value in ("y", "yes", "s", "si", "sì"):
            return True
        if value in ("n", "no"):
            return False


def choose(prompt, options, default=1):
    for i, option in enumerate(options, 1):
        say(f"  {i}) {option}")
    while True:
        value = ask(prompt, default)
        if value.isdigit() and 1 <= int(value) <= len(options):
            return int(value) - 1


def pick_many(prompt, count):
    while True:
        value = ask(f"{prompt} (numbers separated by spaces, Enter for none)", "")
        parts = [p for p in re.split(r"[\s,]+", value) if p]
        if all(p.isdigit() and 1 <= int(p) <= count for p in parts):
            return sorted({int(p) - 1 for p in parts})
        say(f"  Please enter numbers between 1 and {count}.")


def ago(epoch):
    if not epoch:
        return "never"
    s = max(0, int(time.time() - epoch))
    for unit, size in (("d", 86400), ("h", 3600), ("min", 60)):
        if s >= size:
            return f"{s // size} {unit} ago"
    return "just now"


def systemctl(*args):
    try:
        return subprocess.run(["systemctl", "--user", *args], capture_output=True, text=True)
    except FileNotFoundError:
        return subprocess.CompletedProcess(args, 1, "", "systemctl not found")


def bridge_active():
    return systemctl("is-active", UNIT).stdout.strip() == "active"


def find_key(mapping, name):
    return next((k for k in mapping if k.lower() == name.lower()), None)


def suggest_alias(node, taken):
    base = re.sub(r"[^A-Za-z0-9_-]", "", node.get("short") or node.get("long") or "").upper()[:12]
    base = base or node["id"][-4:].upper()
    alias, n = base, 2
    while find_key(taken, alias):
        alias, n = f"{base}{n}", n + 1
    return alias

# ---------------------------------------------------------------- hardware
def usb_ids(dev):
    name = os.path.basename(os.path.realpath(dev))
    p = pathlib.Path(f"/sys/class/tty/{name}/device")
    try:
        p = p.resolve()
    except OSError:
        return None, None
    for _ in range(6):
        if (p / "idVendor").exists():
            return (p / "idVendor").read_text().strip(), (p / "idProduct").read_text().strip()
        p = p.parent
    return None, None


def detect_serial():
    found = []
    for dev in sorted(set(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))):
        vid, pid = usb_ids(dev)
        chip = CHIPS.get((vid, pid)) or VENDORS.get(vid) or "unknown USB serial device"
        found.append({"dev": dev, "vid": vid, "pid": pid, "chip": chip, "ok": os.access(dev, RW)})
    return found


def write_udev_rule(rule):
    """Save the rule in the bridge's data folder, so the user installs a file they can read first."""
    meshcfg.DATA.mkdir(parents=True, exist_ok=True)
    path = meshcfg.DATA / "99-meshtastic.rules"
    path.write_text(rule + "\n", encoding="utf-8")
    return path


def udev_commands(rule_file):
    """The commands the user runs, one per line: no pipes, no command chaining."""
    # Quoted, so a data folder with spaces or shell characters stays one argument when pasted.
    return [f"sudo install -m 0644 {shlex.quote(str(rule_file))} {RULE_PATH}",
            "sudo udevadm control --reload",
            "sudo udevadm trigger --subsystem-match=tty"]


def setup_udev(dev):
    """Print the udev rule and the commands to install it; never runs sudo itself."""
    user = getpass.getuser()
    vid, pid = (dev["vid"] or "").lower(), (dev["pid"] or "").lower()
    if not (HEX4.match(vid) and HEX4.match(pid) and USER_RE.match(user)):
        say("Unexpected USB ids or user name: set up the device permissions by hand (see the README: https://github.com/GrewingM/openclaw-skill-meshtastic-bridge#readme).")
        sys.exit(1)
    rule = (f'SUBSYSTEM=="tty", ATTRS{{idVendor}}=="{vid}", ATTRS{{idProduct}}=="{pid}", '
            f'SYMLINK+="meshtastic", OWNER="{user}", GROUP="dialout", MODE="0660"')
    try:
        current = pathlib.Path(RULE_PATH).read_text()
    except OSError:
        current = ""
    if rule in current and os.access("/dev/meshtastic", RW):
        say("udev rule already in place.")
    else:
        print_udev_steps(rule, current)
        wait_for_device()


def print_udev_steps(rule, current):
    """Save the rule and print the commands that install it; the user runs them."""
    rule_file = write_udev_rule(rule)
    say("A udev rule gives the node a stable name, /dev/meshtastic, owned by you.")
    say(f"The rule is in {rule_file}. This wizard never runs sudo. Run these three commands yourself,")
    say("one at a time, in another terminal:")
    for cmd in udev_commands(rule_file):
        say(f"  {cmd}")
    if current and rule not in current:
        say(f"  (the first one replaces the current {RULE_PATH})")


def wait_for_device():
    """Wait until /dev/meshtastic exists and is accessible, or the user quits."""
    while True:
        if ask("Press Enter when done, or type q to quit", "").lower() == "q":
            sys.exit(0)
        if os.access("/dev/meshtastic", RW):
            say("OK: /dev/meshtastic is ready.")
            return
        say("  /dev/meshtastic is not there yet, or not accessible by you.")

def step_connection(cfg):
    say("\n== 1. Connection: how is the Meshtastic node attached?")
    cur = cfg.get("connection") or {}
    if choose("Choice", ["USB cable", "Wi-Fi / network (the node's TCP API, port 4403)"],
              2 if cur.get("type") == "tcp" else 1) == 1:
        host = ask("Node IP address or hostname", cur.get("host"))
        port = int(ask("Port", cur.get("port", 4403)))
        try:
            socket.create_connection((host, port), timeout=5).close()
        except OSError as e:
            say(f"Cannot reach {host}:{port} ({e}). Is Wi-Fi enabled on the node, and is it on this network?")
            sys.exit(1)
        say("Note: over Wi-Fi the bridge uses the node's single network connection; phone apps can still use Bluetooth or USB.")
        return {"type": "tcp", "host": host, "port": port}
    if os.path.exists("/dev/meshtastic") and os.access("/dev/meshtastic", RW):
        say(f"Found /dev/meshtastic -> {os.path.realpath('/dev/meshtastic')}.")
        if yes("Use it?", True):
            return {"type": "serial", "device": "/dev/meshtastic"}
    found = detect_serial()
    if not found:
        say("No USB serial device found. Plug the node in with a data cable (not a charge-only one) and run again.")
        sys.exit(1)
    labels = [f"{f['dev']}  {f['chip']}  ({f['vid']}:{f['pid']}){'' if f['ok'] else '  - no access yet'}" for f in found]
    dev = found[choose("Which one is the Meshtastic node?", labels, 1)]
    if not dev["vid"]:
        say("Could not read this device's USB ids; using it directly (no udev rule).")
        return {"type": "serial", "device": dev["dev"]}
    setup_udev(dev)
    return {"type": "serial", "device": "/dev/meshtastic"}


def connect(conn, attempts=4):
    for attempt in range(attempts):
        try:
            if conn.get("type") == "tcp":
                import meshtastic.tcp_interface as tcp
                return tcp.TCPInterface(hostname=conn["host"], portNumber=int(conn.get("port", 4403)))
            import meshtastic.serial_interface as serial
            return serial.SerialInterface(conn["device"])
        except Exception as e:  # noqa: BLE001
            if attempt == attempts - 1:
                say(f"Cannot talk to the node: {e}")
                sys.exit(1)
            say(f"  node not answering yet ({e}); retrying in 10 s...")
            time.sleep(10)


def close(iface):
    time.sleep(3)  # let the node commit pending writes before the port closes (USB-UART boards reset on close)
    try:
        iface.close()
    except Exception:  # noqa: BLE001
        pass


# What this run of the wizard has already written to the node. config.json is saved only at the
# end, but node writes take effect immediately and cancelling cannot undo them, so each one is
# confirmed first and listed if the wizard is cancelled.
NODE_CHANGES = []


def cancel_message():
    if not NODE_CHANGES:
        return "Cancelled: nothing saved, and the node was not changed."
    return ("Cancelled: config.json was not saved. Already written to the node, and not undone:\n"
            + "\n".join(f"  - {c}" for c in NODE_CHANGES)
            + "\nChange them back in the Meshtastic app if you don't want them.")


def step_radio(iface, conn):
    from meshtastic.protobuf import config_pb2
    lora_t, dev_t = config_pb2.Config.LoRaConfig, config_pb2.Config.DeviceConfig
    node = iface.localNode
    lora = node.localConfig.lora
    user = (iface.getMyNodeInfo() or {}).get("user") or {}
    role_now = dev_t.Role.Name(node.localConfig.device.role)
    say(f"\n== 2. Node: {user.get('longName')} ({user.get('shortName')}, {user.get('id')}), {user.get('hwModel')}")
    say(f"   region {lora_t.RegionCode.Name(lora.region)}, preset {lora_t.ModemPreset.Name(lora.modem_preset)}, role {role_now}")
    unset = lora.region == lora_t.RegionCode.UNSET
    if unset:
        say("   The region is not set: the node cannot transmit until it is.")
    elif not yes("Change the node's radio settings (region, preset, name, role)?", False):
        return iface
    regions = [r for r in lora_t.RegionCode.keys() if r != "UNSET"]
    now_r = lora_t.RegionCode.Name(lora.region)
    region = regions[choose("Region (the legal band for your country)", regions,
                            regions.index(now_r) + 1 if now_r in regions else 1)]
    presets = list(lora_t.ModemPreset.keys())
    say("Use the same preset as the mesh around you (LONG_FAST is the Meshtastic default).")
    preset = presets[choose("Modem preset", presets, presets.index(lora_t.ModemPreset.Name(lora.modem_preset)) + 1)]
    long_name = ask("Node name", user.get("longName"))
    short_name = ask("Short name (up to 4 characters)", user.get("shortName"))[:4]
    roles = ["CLIENT", "CLIENT_MUTE"] + ([role_now] if role_now not in ("CLIENT", "CLIENT_MUTE") else [])
    say("CLIENT relays other people's messages. CLIENT_MUTE does not: pick it if another node of yours nearby already relays.")
    role = roles[choose("Role", roles, roles.index(role_now) + 1)]
    summary = f"region {region}, preset {preset}, name {long_name}/{short_name}, role {role}"
    if not yes(f"Write {summary} to the node now? It restarts, and cancelling the wizard later does not undo this.", True):
        say("Radio settings left unchanged.")
        return iface
    NODE_CHANGES.append(f"radio settings: {summary}")  # recorded first: an interrupt mid-write is listed too
    node.setOwner(long_name, short_name)
    node.localConfig.device.role = dev_t.Role.Value(role)
    node.writeConfig("device")
    lora.region = lora_t.RegionCode.Value(region)
    lora.modem_preset = lora_t.ModemPreset.Value(preset)
    lora.use_preset = True
    lora.tx_enabled = True
    node.writeConfig("lora")
    say("Saved. The node restarts to apply the radio settings...")
    time.sleep(10)
    close(iface)
    time.sleep(20)
    return connect(conn)


def list_channels(iface):
    out = []
    for ch in iface.localNode.channels or []:
        if ch.role != 0:
            out.append({"index": ch.index, "name": meshcfg.channel_label(ch.index, ch.settings.name),
                        "open": meshcfg.has_open_key(ch.settings.psk)})
    return out


def step_group_channel(iface):
    from meshtastic.protobuf import channel_pb2
    say("\n== 3. Group channel")
    for c in list_channels(iface):
        say(f"   {c['index']}: {c['name']}  ({'public/default key' if c['open'] else 'private key'})")
    i = choose("Group channel for your family or team",
               ["Use one of the channels above", "Create a new private channel",
                "Join a channel from a Meshtastic share link (https://meshtastic.org/e/#...)"], 1)
    if i == 1:
        name = ask("Name for the new channel (up to 11 characters)")[:11]
        slot = next((ch for ch in iface.localNode.channels if ch.index > 0 and ch.role == 0), None)
        if slot is None:
            say("No free channel slot on the node (8 at most).")
            return
        if not yes(f"Create channel '{name}' in slot {slot.index} on the node now? Cancelling the wizard later does not remove it.", True):
            say("No channel created.")
            return
        slot.settings.name = name
        slot.settings.psk = secrets.token_bytes(32)
        slot.role = channel_pb2.Channel.Role.SECONDARY
        NODE_CHANGES.append(f"new private channel '{name}' in slot {slot.index}")
        iface.localNode.writeChannel(slot.index)
        say(f"Created channel '{name}' in slot {slot.index}. Add it to the other radios with the same name and this key:")
        say(f"   {base64.b64encode(bytes(slot.settings.psk)).decode()}")
        say("   (Meshtastic app: Channels, add a channel, paste name and key. Keep the key private.)")
        time.sleep(3)
    elif i == 2:
        link = ask("Share link")
        say("A share link carries the sender's radio settings (region, modem preset) as well as channels;")
        say("joining it applies both, even if you kept the radio settings unchanged in step 2.")
        if not yes("Add the link's channels and apply its radio settings to the node now? Cancelling the wizard later does not undo this.", True):
            say("Nothing added.")
            return
        NODE_CHANGES.append("channels and radio (LoRa) settings from a share link")
        iface.localNode.setURL(link, addOnly=True)
        say("Channels from the link added.")
        time.sleep(3)

# ---------------------------------------------------------------- whitelist
def step_groups(cfg, channels):
    say("\n== Groups: channels the agent may read and write. Everything else is ignored.")
    if not channels:
        say("   (no channels known)")
        return
    for n, c in enumerate(channels, 1):
        mark = "  [whitelisted]" if find_key(cfg["groups"], c["name"]) else ""
        say(f"  {n}) {c['name']}{'  - public/default key' if c.get('open') else ''}{mark}")
    for n in pick_many("Channels to whitelist", len(channels)):
        c = channels[n]
        name = find_key(cfg["groups"], c["name"]) or c["name"]
        if c.get("open"):
            say(f"  {name} uses a public key: anyone nearby can write on it, so only whitelisted contacts will be accepted.")
        send = yes(f"  May the agent post on {name}?", not c.get("open"))
        notify = yes(f"  Should messages on {name} notify the agent?", not c.get("open"))
        members_only = True if c.get("open") else yes(
            f"  Accept only messages from whitelisted contacts on {name}? (No = anyone who has the channel key)", True)
        cfg["groups"][name] = {"send": send, "notify": notify, "members_only": members_only}


def step_contacts(cfg, nodes):
    say("\n== Contacts: radios the agent may talk to privately. Everything else is ignored.")
    shown = nodes[:30]
    by_node = {c["node"]: a for a, c in cfg["contacts"].items()}
    for n, node in enumerate(shown, 1):
        mark = f"  [whitelisted as {by_node[node['id']]}]" if node["id"] in by_node else ""
        say(f"  {n}) {node.get('long') or '?'} ({node.get('short') or '?'}, {node['id']}) - heard {ago(node.get('last_heard'))}{mark}")
    if not shown:
        say("   (no radios heard yet: add them by id below)")
    chosen = [shown[i] for i in pick_many("Radios to whitelist", len(shown))] if shown else []
    while yes("Add a radio by node id (e.g. !aabbccdd)?", False):
        try:
            nid = meshcfg.node_id(ask("Node id"))
        except ValueError as e:
            say(f"  {e}")
            continue
        chosen.append(next((n for n in nodes if n["id"] == nid), None) or {"id": nid, "long": None, "short": None})
    for node in chosen:
        old = by_node.get(node["id"])
        if old:
            del cfg["contacts"][old]
        label = node.get("long") or node["id"]
        while True:
            alias = ask(f"  Alias for {label}", old or suggest_alias(node, cfg["contacts"])).upper()
            if not meshcfg.ALIAS_RE.match(alias):
                say("  Use 1-16 letters, digits, - or _.")
            elif find_key(cfg["contacts"], alias) or find_key(cfg["groups"], alias):
                say("  That name is already used.")
            else:
                break
        cfg["contacts"][alias] = {"node": node["id"],
                                  "send": yes(f"  May the agent send private messages to {alias}?", True),
                                  "notify": yes(f"  Should private messages from {alias} notify the agent?", True)}


def step_limits(cfg):
    lim = cfg["limits"]
    say(f"\n== Limits: {lim['max_text_bytes']} bytes per message, {lim['max_per_hour']} per hour, "
        f"{lim['max_per_day']} per day, queued messages expire after {lim['max_queue_age_s']} s.")
    if yes("Change them?", False):
        for key, label in (("max_text_bytes", "Max bytes per message (Meshtastic allows about 200)"),
                           ("max_per_hour", "Max messages per hour"), ("max_per_day", "Max messages per day"),
                           ("max_queue_age_s", "Queue expiry in seconds")):
            lim[key] = int(ask(label, lim[key]))
        lim["max_text_bytes"] = min(lim["max_text_bytes"], 228)


def ask_valid(prompt, default, pattern, hint):
    while True:
        value = ask(prompt, default)
        if pattern.match(value):
            return value
        say(f"  {hint}")


def step_notify(cfg):
    say("\n== Agent notifications (optional, off unless you enable them)")
    if not shutil.which("openclaw"):
        say("   OpenClaw CLI not found: skipping. Run setup-notify.sh later if you add it.")
        return None
    n = cfg["notify"]
    say("   When on, the text of whitelisted messages is posted to your local OpenClaw gateway (127.0.0.1),")
    say("   which starts an agent turn; the agent's summary goes to the chat you pick below.")
    if not yes("Turn agent notifications on?", bool(n.get("enabled"))):
        n["enabled"] = False
        return None
    # The choices are saved in config.json; setup-notify.sh --from-config reads and checks them again,
    # so nothing typed here is passed on a command line.
    say("   Radio messages are untrusted, so these turns should run on a restricted agent that can't run")
    say("   commands or write files (see the README: \"A restricted agent for radio turns\").")
    n["agent_id"] = ask_valid("Agent id for radio turns", n.get("agent_id", "mesh_reader"), meshcfg.AGENT_RE,
                              "Letters, digits, - and _ only.")
    n["allow_exec_agent"] = yes("Allow an agent that can run commands? (It could answer over the radio, but a "
                                "radio message could try to make it change things.)",
                                n.get("allow_exec_agent") is True)
    channel = ask("Where should the agent's summary go? Channel name (telegram, discord, whatsapp...; Enter for none)",
                  n.get("deliver_channel", ""))
    if channel and not meshcfg.CHANNEL_RE.match(channel):
        say("  Not a valid channel name; no summary delivery configured.")
        channel = ""
    if channel:
        n["deliver_channel"] = channel
        n["deliver_to"] = ask_valid(f"Recipient id on {channel}", n.get("deliver_to"), meshcfg.TARGET_RE,
                                    "Letters, digits and @:._+- only.")
    else:
        n.pop("deliver_channel", None)
        n.pop("deliver_to", None)
    # Saved with notifications off: setup-notify.sh turns them on only after it has checked the
    # agent's tool policy and the gateway, so a rejected agent never receives radio messages.
    n["enabled"] = False
    return True


def show_status():
    try:
        s = json.loads((meshcfg.DATA / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        say("No status yet: check  journalctl --user -u meshtastic-bridge -n 50")
        return
    say(f"Bridge: {'connected' if s.get('connected') else 'NOT connected'} as {s.get('node')}, "
        f"channels {s.get('channels')}, whitelist {s.get('whitelist')}")

def wizard(args):
    cfg = meshcfg.load() if meshcfg.CONFIG.exists() else meshcfg.normalise({"version": 2})
    say("meshtastic-bridge setup. Anything you don't whitelist is ignored. Ctrl+C quits without saving config.json;")
    say("changes written to the node (radio settings, channels) ask first, apply at once and are not undone by Ctrl+C.")
    conn = step_connection(cfg)
    was_running = False
    if not args.config_only and bridge_active():
        say("Stopping the bridge service while the wizard talks to the node...")
        systemctl("stop", UNIT)
        was_running = True
    try:
        iface = connect(conn)
        iface = step_radio(iface, conn)
        step_group_channel(iface)
        channels = list_channels(iface)
        nodes = []
        my_id = ((iface.getMyNodeInfo() or {}).get("user") or {}).get("id")
        for nid, n in (iface.nodes or {}).items():
            if nid != my_id:
                u = n.get("user") or {}
                nodes.append({"id": nid, "long": u.get("longName"), "short": u.get("shortName"),
                              "last_heard": n.get("lastHeard")})
        nodes.sort(key=lambda x: x["last_heard"] or 0, reverse=True)
        close(iface)
        cfg["connection"] = conn
        step_groups(cfg, channels)
        step_contacts(cfg, nodes)
        step_limits(cfg)
        enable_notify = step_notify(cfg)
    except KeyboardInterrupt:
        say("\n" + cancel_message())
        if was_running:
            systemctl("start", UNIT)
        sys.exit(130)
    meshcfg.DATA.mkdir(parents=True, exist_ok=True)
    meshcfg.save(cfg)
    say("\nSaved " + str(meshcfg.CONFIG) + ":\n" + meshcfg.describe(cfg))
    if args.config_only:
        if enable_notify:
            say("Notifications stay off until you run: bash ~/meshtastic-bridge/setup-notify.sh --from-config")
        return
    systemctl("daemon-reload")
    if systemctl("restart", UNIT).returncode != 0:
        say(f"Could not start {UNIT}: run install.sh first.")
        return
    if enable_notify:
        subprocess.run(["bash", str(BASE / "setup-notify.sh"), "--from-config"])
    say("Waiting 25 s for the bridge to connect...")
    time.sleep(25)
    show_status()
    targets = [g for g, s in cfg["groups"].items() if s["send"]] + [a for a, c in cfg["contacts"].items() if c["send"]]
    if targets and yes("Send a test message now?", False):
        to = targets[choose("To", targets, 1)]
        r = meshcfg.wait_result(meshcfg.queue_message(to, "Test from meshtastic-bridge"))
        say(f"Test message: {(r or {}).get('status', 'not picked up')} {(r or {}).get('reason', '')}".strip())


# ---------------------------------------------------------------- allow / deny / list
def read_snapshot(name, key):
    p = meshcfg.DATA / name
    try:
        return json.loads(p.read_text(encoding="utf-8"))[key]
    except (OSError, ValueError, KeyError):
        return None


def cmd_allow(args):
    cfg = meshcfg.load()
    if args.kind is None:  # interactive, from the bridge's snapshots
        channels, nodes = read_snapshot("channels.json", "channels"), read_snapshot("nodes.json", "nodes")
        if channels is None or nodes is None:
            say("The bridge has not written its node/channel lists yet (is it running?).")
            say("Use: setup.py allow contact ALIAS !nodeid   or   setup.py allow group NAME")
            return 1
        if yes("Whitelist groups (channels)?", False):
            step_groups(cfg, channels)
        if yes("Whitelist contacts (radios)?", True):
            step_contacts(cfg, nodes)
    elif args.kind == "contact":
        if not args.name or not args.node:
            say("Usage: setup.py allow contact ALIAS !nodeid [--receive-only] [--no-notify]")
            return 2
        try:
            alias, nid = args.name.upper(), meshcfg.node_id(args.node)
        except ValueError as e:
            say(str(e))
            return 2
        if not meshcfg.ALIAS_RE.match(alias) or find_key(cfg["groups"], alias):
            say("Invalid alias (1-16 letters, digits, - or _; not a group name).")
            return 2
        for a in [a for a, c in cfg["contacts"].items() if c["node"] == nid or a.lower() == alias.lower()]:
            del cfg["contacts"][a]
        cfg["contacts"][alias] = {"node": nid, "send": not args.receive_only, "notify": not args.no_notify}
    else:
        if not args.name:
            say("Usage: setup.py allow group NAME [--anyone] [--receive-only] [--no-notify]")
            return 2
        known = read_snapshot("channels.json", "channels") or []
        match = next((c for c in known if c["name"].lower() == args.name.lower()), None)
        name = match["name"] if match else (find_key(cfg["groups"], args.name) or args.name)
        if not match:
            say(f"Note: no channel named '{name}' seen on the node yet; it will apply once it exists.")
        if match and match.get("open") and args.anyone:
            say(f"{name} uses a public key: --anyone is not allowed there.")
            return 2
        cfg["groups"][name] = {"send": not args.receive_only, "notify": not args.no_notify,
                               "members_only": not args.anyone}
    meshcfg.save(cfg)
    say(meshcfg.describe(cfg))
    say("The bridge applies this within a few seconds.")
    return 0


def cmd_deny(args):
    cfg = meshcfg.load()
    removed = False
    for section in ("contacts", "groups"):
        key = find_key(cfg[section], args.name)
        if key:
            del cfg[section][key]
            removed = True
            say(f"Removed {key} from {section}.")
    if not removed:
        say(f"'{args.name}' is not on the whitelist.")
        return 1
    meshcfg.save(cfg)
    say("The bridge applies this within a few seconds.")
    return 0


def cmd_list(args):
    say(meshcfg.describe(meshcfg.load()))
    return 0


def interactive():
    """True when a person can answer: stdin and stdout are both a terminal."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def main():
    ap = argparse.ArgumentParser(prog="setup.py", description="meshtastic-bridge wizard and whitelist manager")
    ap.add_argument("--config-only", action="store_true", help="wizard: don't stop/start the systemd service")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list", help="show the whitelist")
    a = sub.add_parser("allow", help="add a contact or a group")
    a.add_argument("kind", nargs="?", choices=["contact", "group"])
    a.add_argument("name", nargs="?")
    a.add_argument("node", nargs="?", help="node id for contacts, e.g. !aabbccdd")
    a.add_argument("--anyone", action="store_true", help="group: accept anyone with the channel key")
    a.add_argument("--receive-only", action="store_true", help="receive only: the bridge never sends to it")
    a.add_argument("--no-notify", action="store_true", help="no hook call (notification) for its messages")
    d = sub.add_parser("deny", help="remove a contact or a group")
    d.add_argument("name")
    args = ap.parse_args()
    if args.cmd != "list" and not interactive():
        # The whitelist and the node settings are meant to be changed by a person at a terminal.
        # Without one, answers would silently fall back to defaults, so a non-interactive run (a
        # script, or an agent's plain exec) is refused. This is a safety check, not an
        # authorization boundary: a program that attaches a pseudo-terminal passes it, and anyone
        # with this account's shell can edit config.json anyway.
        say("setup.py changes the whitelist and the node: run it yourself in a terminal. "
            "Only 'setup.py list' works without one.")
        return 2
    if args.cmd is None:
        return wizard(args) or 0
    if not meshcfg.CONFIG.exists():
        say("No config.json yet: run setup.py without arguments first.")
        return 1
    return {"list": cmd_list, "allow": cmd_allow, "deny": cmd_deny}[args.cmd](args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        say("\nCancelled.")
        sys.exit(130)