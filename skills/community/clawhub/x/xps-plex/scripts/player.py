"""Read playback evidence on the remote desktop. Only two fixed keys are allowed."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


def run(*args, binary=False):
    try:
        result = subprocess.run(args, capture_output=True, timeout=3, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if binary else result.stdout.decode(errors="replace").strip()


def query(*args):
    try:
        return json.loads(run(*args) or "null")
    except ValueError:
        return None


def target():
    window = query("hyprctl", "activewindow", "-j") or {}
    if (window.get("class") != "firefox" or "Plex" not in window.get("title", "")
            or not re.fullmatch(r"0x[0-9a-fA-F]+", window.get("address", ""))):
        return None
    try:
        args = Path(f"/proc/{int(window['pid'])}/cmdline").read_bytes().split(b"\0")
    except (OSError, ValueError, KeyError):
        return None
    profile = os.fsencode(Path.home() / ".mozilla/firefox/plex-proxy")
    return window if profile in args else None


def frame(window):
    if window.get("fullscreen") != 2:
        return None
    # Sample only the central part of the foreground window. Discard pixels locally.
    x, y = window["at"]
    w, h = window["size"]
    area = f"{x+w//4},{y+h//4} {w//2}x{h//2}"
    pixels = run("grim", "-g", area, "-s", "0.12", "-t", "ppm", "-", binary=True)
    return hashlib.sha256(pixels).digest() if pixels else None


def audio(pid):
    streams = query("pactl", "-f", "json", "list", "sink-inputs")
    if streams is None:
        return "unknown"
    matches = [s for s in streams if str(s.get("properties", {}).get(
        "application.process.id")) == str(pid)]
    if not matches:
        return "absent"
    if len(matches) != 1:
        return "ambiguous"
    stream = matches[0]
    if stream.get("mute"):
        return "stream muted"
    if stream.get("corked"):
        return "corked"
    levels = stream.get("volume", {}).values()
    if levels and not any(v.get("value") for v in levels):
        return "zero volume"
    return "active"


def sample(window):
    def media(*args):
        return run("playerctl", "-p", "firefox", *args)

    url = media("metadata", "xesam:url") or ""
    channel = re.fullmatch(r"https://watch\.plex\.tv/live-tv/channel/([a-z0-9-]+)/?(?:[?#].*)?", url)
    try:
        position = float(media("position") or "")
    except ValueError:
        position = None
    return (channel[1] if channel else None, media("status"), position,
            audio(window["pid"]), frame(window))


def classify(first, last, requested=None):
    channel, state, pos, sound, image = last
    if requested and channel and channel != requested:
        return "unverified (different media channel)"
    if not channel or first[0] != channel or state != first[1]:
        return "unverified"
    if image is None or first[4] is None:
        return "unverified"
    changed = first[4] != image
    if state == "Paused":
        return "unverified" if changed or sound == "active" else "paused (media session)"
    if state != "Playing" or pos is None or first[2] is None:
        return "unverified"
    delta = pos - first[2]
    if delta < -0.1:
        return "unverified"
    if delta < 0.1:
        return "unverified" if changed else "possible buffering (clock stalled)"
    if not changed:
        return "possible frozen video or static scene"
    return "playing (clock and visible pixels changed)"


def main(action, requested=None):
    window = target()
    if not window:
        if action == "playback-status":
            print("playback: unverified (dedicated Firefox Plex window not focused)")
            return
        raise SystemExit("Unverified: focus the dedicated Firefox Plex window first.")
    address = window["address"]
    print("window fullscreen:", window.get("fullscreen") == 2)
    print("player fullscreen: unverified")
    key = {"player-fullscreen": "f", "unmute": "m"}.get(action)
    if key:
        if action == "unmute" and audio(window["pid"]) != "absent":
            raise SystemExit("No toggle: check the existing Firefox audio stream first.")
        if (target() or {}).get("address") != address:
            raise SystemExit("Focus changed. No shortcut sent.")
        dispatch = f'hl.dsp.send_shortcut({{mods="",key="{key}",window="address:{address}"}})'
        if run("hyprctl", "dispatch", dispatch) != "ok":
            raise SystemExit("Hyprland did not acknowledge the shortcut.")
        print("shortcut sent:", key)
        time.sleep(0.5)
    if (target() or {}).get("address") != address:
        raise SystemExit("Unverified: focus changed before sampling.")
    first = sample(window)
    time.sleep(3)
    current = target()
    if not current or current["address"] != address:
        raise SystemExit("Unverified: the active window changed.")
    last = sample(current)
    print("media channel:", last[0] or "unknown")
    print("media status:", last[1] or "unknown")
    print("Firefox audio:", last[3])
    if action == "unmute":
        print("audio stream after shortcut:", "active" if last[3] == "active" else "unverified")
    print("default sink:", run("pactl", "get-sink-mute", "@DEFAULT_SINK@") or "unknown")
    print("playback:", classify(first, last, requested))


if __name__ == "__main__":
    main(sys.argv[1], None if sys.argv[2] == "none" else sys.argv[2])
