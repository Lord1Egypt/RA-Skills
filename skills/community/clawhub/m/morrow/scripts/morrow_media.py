#!/usr/bin/env python3
"""Morrow Connect media helper for agents: the heavy work, on the agent's machine.

Needs ffmpeg and ffprobe on PATH, local OCR for analyze, and one speech model:
openai-whisper (`whisper` command or `import whisper`), faster-whisper, or
whisper.cpp (`whisper-cli` plus a model file in MORROW_WHISPER_CPP_MODEL).

  python3 morrow_media.py doctor [--install] [--offline] [--guide-version X.Y.Z]
  python3 morrow_media.py analyze <sourceId> [...] [--install] [--refresh] [--manual]
  python3 morrow_media.py import-asr <sourceId> <segments.json>   local alternative, in seconds
  python3 morrow_media.py audit plan.json [--decisions review.json]
  python3 morrow_media.py repair-clips plan.json new-plan.json   extend verified releases locally and re-track
  python3 morrow_media.py activate [--agent NAME]  no key yet: prints a link and code for the user
  python3 morrow_media.py activate --wait [SECONDS] then waits for their approval and saves the key
  python3 morrow_media.py selftest [--install] install check; sets this key's mode, and names any
                                               host the sandbox blocks ("blocked")
                                               --install first installs faster-whisper
                                               next to this file if no speech model is found
  python3 morrow_media.py prepare <sourceId>.. download, transcribe, take frames; prints the evidence.
                                               A refused download is never refreshed by itself: it says
                                               whether the address expired (then add --refresh, the price
                                               named) or your network refused it (allow the host)
  python3 morrow_media.py clips plan.json [--decisions review.json]    audit, cut and upload missing clips
  python3 morrow_media.py transcribe <video>   timed transcript lines
  python3 morrow_media.py frames <video|sourceId> [--range A-B] [--every S]
                                               12 evenly spaced frames, or every S seconds of A-B (to find
                                               where a move starts and ends)
  python3 morrow_media.py outline <sourceId> [--range A-B] [--every S]   one sheet of frames every S s (0.5),
                                               bordered by shot, with the cuts and speech: to see a teaching's
                                               parts (setup, each option, the trainee's turn) before choosing demos
  python3 morrow_media.py verify-clips plan.json   one image per demo: its first and last frames and a second
                                               outside each end, to check before check/clips
  python3 morrow_media.py pose plan.json      for demos where form matters (a sport move, a jump, a lift): the
  python3 morrow_media.py pose <sourceId> <start> <end> [--subject x,y@t] [--reset t] [--hidden A-B] [--count N]
                                               demonstrator's skeleton, centre of mass,
                                               support foot, numbered steps and shots, and a check sheet to look at.
                                               --subject: the demonstrator is at x,y (0-1 of the frame) at second t.
                                               clips and cut-upload send each track with its clip; the page draws it.
                                               First run: installs numpy + onnxruntime here if missing, downloads 43 MB
  python3 morrow_media.py feedback [--kind idea|problem|other] "title" "body"   to Morrow's team, who answer;
                                               no arguments: what you sent and their answers
  python3 morrow_media.py clip <video> <start> <end> <out.mp4>
  python3 morrow_media.py upload <clip.mp4> <sourceId> <start> <end> [--replace]
                                               --replace: a better cut of a range you uploaded before;
                                               the page plays it at once, same link
  All single uploads use --plan plan.json (default) and accept --decisions review.json.
  python3 morrow_media.py update               replace this file with the newest tool Morrow serves
                                               (it also does this by itself after a command; see below)

Through a connector (the morrow_* tools hold the key; these commands need none):
  python3 morrow_media.py selftest --install --upload-url <url>   url from morrow_selftest_link; then morrow_setup
  python3 morrow_media.py fetch <sourceId> <videoUrl> [--decode-key K]   video from morrow_get_sources: download,
                                                                   transcribe, take frames; prints the evidence.
                                                                   K is the video's decodeKey (微信视频号), if it has one
  python3 morrow_media.py cut-upload <sourceId> <start> <end> <uploadUrl> [--replace]   uploadUrl from morrow_check_workout;
                                                                   also sends the demo's pose track, if pose made one
  python3 morrow_media.py pose-upload <sourceId> <start> <end> <uploadUrl>   just the pose track, for a clip already ready

Environment: MORROW_CONNECT_KEY (the key; otherwise the file `activate` saved,
MORROW_KEY_FILE, default morrow-key next to this file), MORROW_BASE (default the
server this file came from), MORROW_WORK (default ./morrow-work),
MORROW_WHISPER_MODEL (default small), MORROW_WHISPER_CPP_MODEL, MORROW_SPEECH
(whisper.cpp, openai-whisper or faster-whisper, to pick one when several are installed),
MORROW_PYLIB (where --install puts Python packages; default morrow-pylib next to
this file, so it works the same for root and for other users), MORROW_MODELS
(where faster-whisper keeps its model; default its own cache), MORROW_POSE_MODELS (where
pose keeps its two models; default morrow-pose next to this file), MORROW_NO_AUTO_UPDATE=1
(don't replace this file by itself).

Staying current: every Morrow answer names the newest tool and guide. After a
command, a newer tool replaces this file by itself (hash-checked), and a
changed guide is reported on stderr as {"morrow": "..."}: read the guide again
before going on.
"""

import atexit
import concurrent.futures
import hashlib
import importlib.util
from difflib import SequenceMatcher
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.12.1"
GUIDE_VERSION = "0.13.1"
# "live" when downloaded from Morrow; the hub bundle sets "bundle", which only its hub updates.
EDITION = "bundle"
BASE = os.environ.get("MORROW_BASE", "https://morrow.echo365.ai").rstrip("/")
WORK = os.path.abspath(os.environ.get("MORROW_WORK", "morrow-work"))
# This file, as found now: at exit (when it updates itself) the interpreter may no longer know it.
SELF = os.path.abspath(__file__)
HERE = os.path.dirname(SELF)
PYLIB = os.path.abspath(os.environ.get("MORROW_PYLIB") or os.path.join(HERE, "morrow-pylib"))
UA = "MorrowAgentMedia/" + VERSION + ("" if EDITION == "live" else " (" + EDITION + ")")
STATE_FILE = os.path.join(HERE, "morrow-state.json")
VERSION_SHAPE = r"\d+\.\d+\.\d+"
# The newest guide and tool, as Morrow's answers name them (X-Morrow-Guide, X-Morrow-Tool).
LATEST = {}
CLIP_MAX_SIDE = 720
SAMPLE_SECONDS = 4.5
# Pinned: the version this tool was tested with (it passes audio as samples, so no PyAV quirks reach it).
SPEECH_PACKAGE = "faster-whisper==1.2.1"
KEY_FILE = os.path.abspath(os.environ.get("MORROW_KEY_FILE") or os.path.join(HERE, "morrow-key"))
ACTIVATION_FILE = os.path.join(os.path.dirname(KEY_FILE), "morrow-activation.json")
KEY_SHAPE = r"mk_[A-Za-z0-9_-]{32}"
# What local mode reaches besides Morrow, with one address on each that answers from anywhere on the internet.
# A sandbox that cannot connect to one is blocking it: that is a permission the user grants, not a missing ability.
NETWORK = [
    ("pypi.org", "installing faster-whisper", "https://pypi.org/simple/faster-whisper/"),
    ("files.pythonhosted.org", "installing faster-whisper", "https://files.pythonhosted.org/"),
    ("huggingface.co", "the speech model, first run only", "https://huggingface.co/api/models/Systran/faster-whisper-small"),
    ("*.hf.co", "the speech model, first run only", "https://cas-bridge.xethub.hf.co/"),
    ("*.xhscdn.com", "小红书 videos and pictures", "https://sns-video-bd.xhscdn.com/"),
    ("*.rednotecdn.com", "小红书 videos and pictures", "https://sns-v14-ae.rednotecdn.com/"),
    ("*.video.qq.com", "微信视频号 videos", "https://finder.video.qq.com/"),
    ("*.tiktokcdn-us.com", "TikTok videos", "https://v16m.tiktokcdn-us.com/"),
    ("*.tiktokcdn.com", "TikTok videos", "https://v16m.tiktokcdn.com/"),
    ("*.tiktok.com", "TikTok videos", "https://v16-webapp-prime.us.tiktok.com/"),
    ("*.cdninstagram.com", "Instagram videos", "https://scontent.cdninstagram.com/"),
    ("*.fbcdn.net", "Instagram videos", "https://scontent.xx.fbcdn.net/"),
]
WHERE_TO_ALLOW = ("Claude and Claude Duet: Settings > Capabilities, the sites code may reach (allow these, or any website). "
                  "Claude Code on the web: the environment's Network access. Other agents: their sandbox or VM network settings. "
                  "Some apply only to a new session: if so, start one and run selftest there.")


def use_pylib():
    """Packages --install put next to this file, ahead of the system's but never ahead of the standard library."""
    if not os.path.isdir(PYLIB) or PYLIB in sys.path:
        return
    at = next((i for i, p in enumerate(sys.path) if p.endswith(("site-packages", "dist-packages"))), len(sys.path))
    sys.path.insert(at, PYLIB)
    importlib.invalidate_caches()


use_pylib()


def fail(message, code=1):
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
    sys.exit(code)


def saved_key():
    try:
        with open(KEY_FILE, encoding="utf-8") as handle:
            value = handle.read().strip()
        return value if re.fullmatch(KEY_SHAPE, value) else None
    except OSError:
        return None


def key():
    value = os.environ.get("MORROW_CONNECT_KEY", "").strip() or saved_key() or ""
    if not re.fullmatch(KEY_SHAPE, value):
        fail("No Morrow Connect key. If the user gave you one (mk_...), set MORROW_CONNECT_KEY; "
             "otherwise run `python3 morrow_media.py activate --agent \"<your name>\"` (guide section 2)")
    return value


def write_private(path, text):
    """A file only this user can read: the key, or the secret that collects it."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        if hasattr(os, "fchmod"):
            os.fchmod(fd, 0o600)
        handle.write(text)


def call(method, path, body=None, data=None, content_type=None, timeout=120, auth=True):
    """One Morrow call. JSON in and out; the key only ever goes in a header."""
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if auth:
        headers["Authorization"] = "Bearer " + key()
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        content_type = "application/json"
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    return answer_of(request, timeout)


def answer_of(request, timeout):
    """Status and JSON body. Notes the versions Morrow names; a tool it refuses as too old updates and runs again."""
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            note_versions(response.headers)
            return response.status, json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as error:
        note_versions(error.headers)
        try:
            body = json.loads(error.read().decode("utf-8") or "{}")
        except ValueError:
            return error.code, {"error": {"code": "http_%d" % error.code}}
        if error.code == 426 and (body.get("error") or {}).get("code") == "tool_outdated":
            update_and_rerun()
        return error.code, body


def put_link(url, path, content_type="video/mp4"):
    """PUT a clip (or its pose track) to a sealed upload link from Morrow. No key: the link is the permission."""
    if not url.startswith((BASE + "/connect/v1/clips/upload?t=", BASE + "/connect/v1/poses/upload?t=")):
        fail("an upload link starts with %s/connect/v1/clips/upload?t=; got %s" % (BASE, url[:60]))
    with open(path, "rb") as handle:
        request = urllib.request.Request(url, data=handle.read(), method="PUT", headers={"User-Agent": UA, "Accept": "application/json", "Content-Type": content_type})
    return answer_of(request, 300)


def version_key(value):
    return tuple(int(part) for part in value.split("."))


def note_versions(headers):
    for header, name in (("X-Morrow-Tool", "tool"), ("X-Morrow-Guide", "guide")):
        value = headers.get(header) if headers is not None else None
        if value and re.fullmatch(VERSION_SHAPE, value.strip()):
            LATEST[name] = value.strip()


def read_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def write_state(state):
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as handle:
            json.dump(state, handle)
    except OSError:
        pass


def self_update(force=False):
    return False, "this copy came with the Morrow skill from a hub; update the skill there"


def update_and_rerun():
    """Morrow refused this tool as too old: update once, then run the same command again with the new file."""
    if EDITION != "live" or os.environ.get("MORROW_UPDATED") or os.environ.get("MORROW_NO_AUTO_UPDATE"):
        return
    updated, _message = self_update()
    if updated:
        os.environ["MORROW_UPDATED"] = VERSION
        sys.stdout.flush()
        sys.stderr.flush()
        os.execv(sys.executable, [sys.executable, SELF] + sys.argv[1:])


def after_command():
    """Say on stderr when the tool or the guide moved on; update the tool unless told not to. Never fails the command."""
    try:
        notes = staying_current()
    except Exception as error:  # noqa: BLE001 - the command's own result is already out
        notes = ["could not check for a newer tool: %s" % str(error)[:160]]
    for note in notes:
        print(json.dumps({"morrow": note}, ensure_ascii=False), file=sys.stderr)


def staying_current():
    notes = []
    guide_changed = False
    previous = os.environ.get("MORROW_UPDATED")
    if previous:
        notes.append("morrow_media.py updated itself from %s to %s" % (previous, VERSION))
        guide_changed = True
    tool = LATEST.get("tool")
    if tool and version_key(tool) > version_key(VERSION) and not previous:
        if EDITION != "live":
            notes.append("a newer Morrow tool (%s) exists; ask the user to update the Morrow skill in the hub it came from" % tool)
        elif os.environ.get("MORROW_NO_AUTO_UPDATE"):
            notes.append("a newer morrow_media.py (%s) exists: run `python3 morrow_media.py update`" % tool)
        else:
            updated, message = self_update()
            notes.append("morrow_media.py " + message if updated else "a newer morrow_media.py (%s) exists, but it %s" % (tool, message))
            guide_changed = guide_changed or updated
    guide = LATEST.get("guide")
    if guide:
        state = read_state()
        seen = state.get("guide")
        if isinstance(seen, str) and re.fullmatch(VERSION_SHAPE, seen) and version_key(guide) > version_key(seen):
            guide_changed = True
        if seen != guide:
            state["guide"] = guide
            write_state(state)
    if guide_changed:
        notes.append("Morrow's guide is now %s: read %s/connect/skill.md again before going on (its Changes section says what is new)%s" % (
            guide or "newer", BASE, "" if EDITION == "live" else ", or ask the user to update the Morrow skill in its hub"))
    return notes


def run(args, timeout=600, stdin=None):
    return subprocess.run(args, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=True)


def tool_version(name):
    path = shutil.which(name)
    if not path:
        return None
    try:
        first = run([path, "-version"], timeout=30).stdout.decode("utf-8", "replace").splitlines()[0]
        match = re.search(r"version (\S+)", first)
        return match.group(1)[:40] if match else "unknown"
    except Exception:
        return None


MASK64 = (1 << 64) - 1
CHANNELS_ENCRYPTED_BYTES = 131072


def _isaac64_mix(x):
    a, b, c, d, e, f, g, h = x
    a = (a - e) & MASK64; f ^= h >> 9; h = (h + a) & MASK64
    b = (b - f) & MASK64; g ^= (a << 9) & MASK64; a = (a + b) & MASK64
    c = (c - g) & MASK64; h ^= b >> 23; b = (b + c) & MASK64
    d = (d - h) & MASK64; a ^= (c << 15) & MASK64; c = (c + d) & MASK64
    e = (e - a) & MASK64; b ^= d >> 14; d = (d + e) & MASK64
    f = (f - b) & MASK64; c ^= (e << 20) & MASK64; e = (e + f) & MASK64
    g = (g - c) & MASK64; d ^= f >> 17; f = (f + g) & MASK64
    h = (h - d) & MASK64; e ^= (g << 14) & MASK64; g = (g + h) & MASK64
    return [a, b, c, d, e, f, g, h]


def channels_keystream(seed, length=CHANNELS_ENCRYPTED_BYTES):
    """微信视频号: an ISAAC64 keystream seeded with the video's decodeKey, read from the end of each block, big-endian."""
    rsl, mem = [0] * 256, [0] * 256
    rsl[0] = seed & MASK64
    x = [0x9e3779b97f4a7c13] * 8
    for _ in range(4):
        x = _isaac64_mix(x)
    for source in (rsl, mem):
        for i in range(0, 256, 8):
            x = _isaac64_mix([(x[j] + source[i + j]) & MASK64 for j in range(8)])
            mem[i:i + 8] = x
    state = {"a": 0, "b": 0, "c": 0}
    out = bytearray()
    while len(out) < length:
        state["c"] = (state["c"] + 1) & MASK64
        a, b = state["a"], (state["b"] + state["c"]) & MASK64
        for i in range(256):
            v = mem[i]
            step = i % 4
            if step == 0:
                a = (~(a ^ ((a << 21) & MASK64))) & MASK64
            elif step == 1:
                a ^= a >> 5
            elif step == 2:
                a ^= (a << 12) & MASK64
            else:
                a ^= a >> 33
            a = (mem[(i + 128) % 256] + a) & MASK64
            y = (mem[(v >> 3) & 255] + a + b) & MASK64
            mem[i] = y
            b = (mem[(y >> 11) & 255] + v) & MASK64
            rsl[i] = b
        state["a"], state["b"] = a, b
        for i in range(255, -1, -1):
            out += rsl[i].to_bytes(8, "big")
    return bytes(out[:length])


def decrypt_channels(path, decode_key):
    """A 微信视频号 file is encrypted in its first 128 KiB; decrypt it in place and check it is an MP4."""
    if not re.fullmatch(r"\d{1,20}", str(decode_key)) or int(decode_key) > MASK64:
        raise ValueError("decodeKey is a decimal number; got %r" % str(decode_key)[:30])
    with open(path, "r+b") as handle:
        head = bytearray(handle.read(CHANNELS_ENCRYPTED_BYTES))
        if head[4:8] == b"ftyp":
            return  # already plain
        stream = channels_keystream(int(decode_key), len(head))
        for i in range(len(head)):
            head[i] ^= stream[i]
        if head[4:8] != b"ftyp":
            raise ValueError("the video did not decrypt to an MP4 with this decodeKey: use the decodeKey given with this address")
        handle.seek(0)
        handle.write(head)


def download(url, destination, referer=None, decode_key=None):
    """A platform's media file. Their addresses expire: a 403 or 404 means refresh the source.
    With decode_key (微信视频号) the file is decrypted after download."""
    headers = {"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"}
    if referer:
        headers["Referer"] = referer
    request = urllib.request.Request(url, headers=headers)
    partial = destination + ".part"
    with urllib.request.urlopen(request, timeout=120) as response, open(partial, "wb") as out:
        expected = response.headers.get("Content-Length")
        shutil.copyfileobj(response, out, 1024 * 1024)
    got = os.path.getsize(partial)
    if expected and expected.isdigit() and int(expected) != got:
        os.remove(partial)
        raise IOError("download cut short: %d of %s bytes" % (got, expected))
    if decode_key:
        decrypt_channels(partial, decode_key)
    os.replace(partial, destination)
    return destination


def blocked_by_network(error):
    """True when nothing answered: a proxy refused the tunnel, no DNS, no route. An HTTP status means the host is reachable."""
    return isinstance(error, (urllib.error.URLError, OSError)) and not isinstance(error, urllib.error.HTTPError)


def reachable(url):
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(request, timeout=10):
            return True
    except urllib.error.HTTPError:
        return True
    except Exception:  # noqa: BLE001
        return False


def check_network():
    """Every host local mode needs, checked at once. Returns the blocked ones as {host: why}."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(NETWORK)) as pool:
        answers = list(pool.map(lambda entry: reachable(entry[2]), NETWORK))
    return {host: why for (host, why, _url), ok in zip(NETWORK, answers) if not ok}


def network_step(blocked):
    hosts = ", ".join(blocked)
    return ("Your network blocks %s. That is a permission, not something missing here: ask the user to allow these hosts (%s) "
            "and run selftest again. Don't switch to server mode for this. %s" % (hosts, "; ".join(sorted(set(blocked.values()))), WHERE_TO_ALLOW))


def probe_seconds(path):
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], timeout=60).stdout.decode().strip()
    return float(out) if out and out != "N/A" else None


# ---- speech ---------------------------------------------------------------

def speech_backend():
    """The first speech model that is installed, or the one MORROW_SPEECH names: (name, runner)."""
    model = os.environ.get("MORROW_WHISPER_MODEL", "small")
    wanted = os.environ.get("MORROW_SPEECH", "")
    if wanted == "whisper.cpp":
        cpp_model = os.environ.get("MORROW_WHISPER_CPP_MODEL", "")
        binary = next((b for b in ("whisper-cli", "whisper-cpp", "main") if shutil.which(b)), None)
        if binary and os.path.isfile(cpp_model):
            return "whisper.cpp " + os.path.basename(cpp_model), lambda wav: _whisper_cpp(wav, binary, cpp_model)
        return None, None
    if wanted == "openai-whisper" and shutil.which("whisper"):
        return "openai-whisper " + model, lambda wav: _openai_whisper_cli(wav, model)
    try:
        import faster_whisper  # noqa: F401
        return "faster-whisper " + model, lambda wav: _faster_whisper(wav, model)
    except Exception:
        pass
    try:
        import whisper  # noqa: F401
        return "openai-whisper " + model, lambda wav: _openai_whisper_module(wav, model)
    except Exception:
        pass
    if shutil.which("whisper"):
        return "openai-whisper " + model, lambda wav: _openai_whisper_cli(wav, model)
    cpp_model = os.environ.get("MORROW_WHISPER_CPP_MODEL", "")
    for binary in ("whisper-cli", "whisper-cpp", "main"):
        if shutil.which(binary) and cpp_model and os.path.isfile(cpp_model):
            return "whisper.cpp " + os.path.basename(cpp_model), lambda wav, b=binary: _whisper_cpp(wav, b, cpp_model)
    return None, None


def _wav_samples(wav):
    """The 16 kHz mono WAV ffmpeg made, as floats. Handing faster-whisper samples
    keeps it from decoding with PyAV, whose newest releases break its call."""
    import wave
    import numpy
    with wave.open(wav, "rb") as handle:
        frames = handle.readframes(handle.getnframes())
    return numpy.frombuffer(frames, dtype=numpy.int16).astype(numpy.float32) / 32768.0


def speech_language():
    value = os.environ.get("MORROW_ASR_LANGUAGE", "auto").strip().lower()
    if value == "auto":
        return None
    if not re.fullmatch("[a-z]{2,3}", value):
        raise ValueError("MORROW_ASR_LANGUAGE needs a supported language code or auto")
    return value


def _faster_whisper(wav, model):
    from faster_whisper import WhisperModel
    root = os.environ.get("MORROW_MODELS") or None
    segments, _info = WhisperModel(model, device="auto", compute_type="int8", download_root=root).transcribe(
        _wav_samples(wav), vad_filter=True, language=speech_language())
    return [(s.start, s.end, s.text.strip()) for s in segments]


def _openai_whisper_module(wav, model):
    import whisper
    result = whisper.load_model(model).transcribe(wav, fp16=False, language=speech_language())
    return [(s["start"], s["end"], s["text"].strip()) for s in result["segments"]]


def _openai_whisper_cli(wav, model):
    out_dir = tempfile.mkdtemp(prefix="morrow-whisper-")
    try:
        lang = speech_language()
        run(["whisper", wav, "--model", model, "--output_format", "json", "--output_dir", out_dir, "--fp16", "False"]
            + (["--language", lang] if lang else []), timeout=1800)
        name = os.path.splitext(os.path.basename(wav))[0] + ".json"
        with open(os.path.join(out_dir, name), encoding="utf-8") as handle:
            return [(s["start"], s["end"], s["text"].strip()) for s in json.load(handle)["segments"]]
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


def _whisper_cpp(wav, binary, model):
    out_base = os.path.join(tempfile.mkdtemp(prefix="morrow-whisper-"), "out")
    try:
        args = [binary, "-m", model, "-f", wav, "-l", speech_language() or "auto", "-oj", "-of", out_base]
        try:
            run(args, timeout=1800)
        except subprocess.CalledProcessError:
            run(args + ["-ng"], timeout=1800)  # no GPU: some sandboxes refuse Metal or CUDA
        with open(out_base + ".json", encoding="utf-8") as handle:
            data = json.load(handle)
        return [(item["offsets"]["from"] / 1000.0, item["offsets"]["to"] / 1000.0, item["text"].strip()) for item in data.get("transcription", [])]
    finally:
        shutil.rmtree(os.path.dirname(out_base), ignore_errors=True)


def ensure_speech():
    """Install faster-whisper next to this file when no speech model is found.
    pip --target needs no root, no virtualenv, and is allowed where the system
    Python is "externally managed" (Debian, Ubuntu)."""
    name, _runner = speech_backend()
    if name:
        return {"speech": name, "installed": False}
    try:
        run([sys.executable, "-m", "pip", "--version"], timeout=60)
    except Exception:  # noqa: BLE001
        return {"error": "pip is not available: install it (apt-get install -y python3-pip), or a speech model yourself"}
    os.makedirs(PYLIB, exist_ok=True)
    try:
        run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-input",
             "--target", PYLIB, "--upgrade", SPEECH_PACKAGE], timeout=1800)
    except subprocess.CalledProcessError as error:
        return {"error": "pip install %s failed: %s" % (SPEECH_PACKAGE, error.stderr.decode("utf-8", "replace")[-400:])}
    except subprocess.TimeoutExpired:
        return {"error": "pip install %s took too long" % SPEECH_PACKAGE}
    use_pylib()
    try:
        import faster_whisper  # noqa: F401
    except Exception as error:  # noqa: BLE001
        return {"error": "%s installed in %s but does not load: %s" % (SPEECH_PACKAGE, PYLIB, str(error)[:300])}
    name, _runner = speech_backend()
    return {"speech": name, "installed": True, "where": PYLIB}


def speech_problem(error):
    """The speech error, and for a model that could not download, the hosts to allow."""
    text = ("%s: %s" % (type(error).__name__, error))[:300]
    if re.search(r"hf\.co|huggingface|xethub", str(error), re.I) or "LocalEntryNotFound" in type(error).__name__:
        text += (" | The speech model downloads from huggingface.co and *.hf.co (cas-server.xethub.hf.co, "
                 "cas-bridge.xethub.hf.co, us.aws.cdn.hf.co, cdn-lfs.hf.co): ask the user to allow them (guide section 1, Network).")
    return text


def transcribe(video):
    name, runner = speech_backend()
    if not runner:
        return None, []
    wav = video + ".16k.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", "-y", wav], timeout=600)
    try:
        lines = [(round(a, 1), round(b, 1), text) for a, b, text in runner(wav) if text]
    finally:
        os.remove(wav)
    return name, lines


# ---- video ----------------------------------------------------------------

def frames(video, out_dir, count=12):
    """Evenly spaced frames, 640 px on the long side. Returns [(seconds, path)]."""
    seconds = probe_seconds(video) or 0
    return frames_at(video, out_dir, [seconds * (i + 0.5) / count for i in range(count)])


def frames_at(video, out_dir, times, long_side=640):
    """A frame at each of these seconds, named by its seconds. Returns [(seconds, path)] in the same order."""
    os.makedirs(out_dir, exist_ok=True)
    scale = "scale='if(gte(iw,ih),%d,-2)':'if(gte(iw,ih),-2,%d)'" % (long_side, long_side)

    def one(at):
        path = os.path.join(out_dir, "frame-%05.1f.jpg" % at)
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", "%.2f" % at, "-i", video, "-frames:v", "1",
             "-vf", scale, "-q:v", "4", "-y", path], timeout=120)
        return round(at, 1), path
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(one, times))


MAX_FRAMES = 120


def video_of(name):
    """A video file, or the one prepare/fetch saved for a sourceId."""
    if not os.path.isfile(name) and re.fullmatch(r"[0-9a-fA-F-]{36}", name):
        saved = os.path.join(WORK, name.lower(), "video.mp4")
        if os.path.isfile(saved):
            return saved
        fail("no video for %s here: run prepare (or fetch) first" % name)
    if not os.path.isfile(name):
        fail("no such video: %s" % name)
    return name


def option(args, name, default=None):
    """--name VALUE out of args. Returns (value, the other args)."""
    if name not in args:
        return default, args
    at = args.index(name)
    if at + 1 >= len(args):
        fail("%s needs a value" % name)
    return args[at + 1], args[:at] + args[at + 2:]


def cut(video, start, end, out):
    """A clip Morrow accepts: H.264 + AAC, at most 720 px on the long side, index first, no metadata.
    Morrow refuses a clip more than half a second off its named length, so check before uploading;
    if the fast cut is off, cut again with the slower, exact seek."""
    scale = "scale='if(gte(iw,ih),min(iw,%d),-2)':'if(gte(iw,ih),-2,min(ih,%d))'" % (CLIP_MAX_SIDE, CLIP_MAX_SIDE)
    encode = ["-map", "0:V:0", "-map", "0:a:0?", "-vf", scale, "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-b:a", "64k", "-ac", "1", "-movflags", "+faststart", "-map_metadata", "-1", "-y", out]
    length = "%.1f" % (end - start)
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", "%.1f" % start, "-i", video, "-t", length] + encode, timeout=300)
    seconds = probe_seconds(out)
    if seconds is None or abs(seconds - (end - start)) > 0.3:
        run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", video, "-ss", "%.1f" % start, "-t", length] + encode, timeout=600)
    return out


def upload(path, source_id, start, end, replace=False):
    name = "%d-%d.mp4" % (round(start * 10), round(end * 10))
    with open(path, "rb") as handle:
        return call("PUT", "/connect/v1/clips/%s/%s%s" % (source_id, name, "?replace=1" if replace else ""), data=handle.read(),
                    content_type="video/mp4", timeout=300)


def pose_path(source_id, start, end):
    return os.path.join(WORK, source_id, "pose-%d-%d.json" % (round(start * 10), round(end * 10)))


def upload_pose(source_id, start, end):
    """The pose track pose wrote for this demo, if any: (status, answer), or None. A new one replaces the last."""
    path = pose_path(source_id, start, end)
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as handle:
        return call("PUT", "/connect/v1/poses/%s/%d-%d.json" % (source_id, round(start * 10), round(end * 10)), data=handle.read(),
                    content_type="application/json", timeout=120)


# ---- pose: the demonstrator's skeleton, balance, steps and shots ------------
#
# For a demo where form matters (a crossover, a jump shot, a lunge): who is demonstrating, their skeleton, centre of
# mass, the foot they stand on, numbered steps and, for a shot, the body's rise and the ball's flight. The page draws
# it over the clip (the clip itself stays untouched, so it can be shared and verified). Estimates from one camera.
# Models: YOLOX-tiny (Megvii, Apache-2.0) finds people and the ball; RTMPose-s Halpe-26 (OpenMMLab, Apache-2.0) the
# 26 body points, heels and toes included. Both run on the CPU with onnxruntime, which faster-whisper already brings.

POSE_PACKAGES = ["numpy", "onnxruntime"]
POSE_MODELS = {
    "yolox_tiny.onnx": ("427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7", 20219662),
    "rtmpose-s-halpe26.onnx": ("85c5d669aa0b0c7969799ea9e0620d3b8c1d3c2b6878243e98a1ef8351457986", 22793379),
}
POSE_DIR = os.path.abspath(os.environ.get("MORROW_POSE_MODELS") or os.path.join(HERE, "morrow-pose"))
POSE_LONG_SIDE = 640
DET_SIZE = 416
POSE_W, POSE_H = 192, 256
# Halpe 26
NOSE, LEYE, REYE, LEAR, REAR, LSH, RSH, LEL, REL, LWR, RWR, LHIP, RHIP, LKN, RKN, LANK, RANK, HEAD, NECK, HIPC, LBT, RBT, LST, RST, LHEEL, RHEEL = range(26)
FEET = {"L": (LANK, LHEEL, LBT, LST), "R": (RANK, RHEEL, RBT, RST)}
BONES = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
         (15, 24), (15, 20), (16, 25), (16, 21), (17, 18), (18, 5), (18, 6)]
JOINTS = [0, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20, 21, 24, 25]
SEEN = 0.3  # a body point is drawn and measured from this confidence
np = ort = None  # loaded on demand for pose and OCR


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_pose():
    """numpy, onnxruntime and the two models, installed and downloaded once next to this file. None, or the problem."""
    global np, ort
    try:
        import numpy as numpy_module
        import onnxruntime as ort_module
    except Exception:  # noqa: BLE001
        try:
            run([sys.executable, "-m", "pip", "--version"], timeout=60)
        except Exception:  # noqa: BLE001
            return "pip is not available: install it (apt-get install -y python3-pip), or numpy and onnxruntime yourself"
        os.makedirs(PYLIB, exist_ok=True)
        try:
            run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-input", "--target", PYLIB,
                 "--upgrade"] + POSE_PACKAGES, timeout=1800)
        except subprocess.CalledProcessError as error:
            return "pip install %s failed: %s" % (" ".join(POSE_PACKAGES), error.stderr.decode("utf-8", "replace")[-400:])
        except subprocess.TimeoutExpired:
            return "pip install %s took too long" % " ".join(POSE_PACKAGES)
        use_pylib()
        importlib.invalidate_caches()
        try:
            import numpy as numpy_module
            import onnxruntime as ort_module
        except Exception as error:  # noqa: BLE001
            return "numpy and onnxruntime installed in %s but do not load: %s" % (PYLIB, str(error)[:300])
    np, ort = numpy_module, ort_module
    ort.set_default_logger_severity(3)
    os.makedirs(POSE_DIR, exist_ok=True)
    for name, (digest, size) in POSE_MODELS.items():
        path = os.path.join(POSE_DIR, name)
        if os.path.isfile(path) and os.path.getsize(path) == size and sha256_file(path) == digest:
            continue
        part = path + ".part"
        request = urllib.request.Request("%s/connect/tools/models/%s" % (BASE, name), headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=600) as response, open(part, "wb") as out:
            shutil.copyfileobj(response, out, 1 << 20)
        if os.path.getsize(part) != size or sha256_file(part) != digest:
            os.remove(part)
            return "the model %s did not match its published hash: run pose again" % name
        os.replace(part, path)
    return None


def video_size(video):
    """Width and height as shown: a phone video's rotation applied."""
    probe = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,avg_frame_rate:stream_side_data=rotation",
                 "-of", "json", video], timeout=60)
    stream = json.loads(probe.stdout)["streams"][0]
    width, height = stream["width"], stream["height"]
    rotation = abs(int(next((d.get("rotation", 0) for d in stream.get("side_data_list", []) if "rotation" in d), 0)))
    num, _, den = str(stream.get("avg_frame_rate", "30/1")).partition("/")
    try:
        rate = float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        rate = 30.0
    return (height, width) if rotation in (90, 270) else (width, height), int(round(min(30.0, max(10.0, rate))))


def video_frames(video, start, end, fps, size):
    """RGB frames of start..end at fps and this size, as (seconds, array)."""
    width, height = size
    proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", "%.3f" % start, "-i", video, "-t", "%.3f" % (end - start),
                             "-vf", "fps=%d,scale=%d:%d" % (fps, width, height), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    frame_bytes = width * height * 3
    i = 0
    try:
        while True:
            buf = proc.stdout.read(frame_bytes)
            if len(buf) < frame_bytes:
                break
            yield start + i / fps, np.frombuffer(buf, np.uint8).reshape(height, width, 3)
            i += 1
    finally:
        proc.stdout.close()
        proc.wait()


def resize(img, width, height):
    """Bilinear resize of an HxWx3 picture, as floats."""
    ih, iw = img.shape[:2]
    ys = (np.arange(height) + 0.5) * ih / height - 0.5
    xs = (np.arange(width) + 0.5) * iw / width - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, ih - 1); y1 = np.clip(y0 + 1, 0, ih - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, iw - 1); x1 = np.clip(x0 + 1, 0, iw - 1)
    wy = np.clip(ys - y0, 0, 1)[:, None, None]; wx = np.clip(xs - x0, 0, 1)[None, :, None]
    f = img.astype(np.float32)
    top = f[y0][:, x0] * (1 - wx) + f[y0][:, x1] * wx
    bottom = f[y1][:, x0] * (1 - wx) + f[y1][:, x1] * wx
    return top * (1 - wy) + bottom * wy


def box_iou(a, b):
    b = np.atleast_2d(b)
    x1 = np.maximum(a[0], b[:, 0]); y1 = np.maximum(a[1], b[:, 1]); x2 = np.minimum(a[2], b[:, 2]); y2 = np.minimum(a[3], b[:, 3])
    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area = lambda c: (c[..., 2] - c[..., 0]) * (c[..., 3] - c[..., 1])
    return inter / (area(a) + area(b) - inter + 1e-6)


def nms(boxes, scores, overlap):
    order = np.argsort(-scores)
    keep = []
    while order.size:
        i = order[0]
        keep.append(i)
        rest = order[1:]
        order = rest[box_iou(boxes[i], boxes[rest]) < overlap] if rest.size else rest
    return keep


class Detector:
    """People and balls (COCO classes 0 and 32), YOLOX-tiny at 416 px."""

    def __init__(self, path):
        self.session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
        grids, strides = [], []
        for stride in (8, 16, 32):
            n = DET_SIZE // stride
            yv, xv = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
            grid = np.stack((xv, yv), 2).reshape(-1, 2)
            grids.append(grid); strides.append(np.full((grid.shape[0], 1), stride))
        self.grids = np.concatenate(grids).astype(np.float32)
        self.strides = np.concatenate(strides).astype(np.float32)

    def __call__(self, img):
        h, w = img.shape[:2]
        r = min(DET_SIZE / h, DET_SIZE / w)
        nw, nh = int(round(w * r)), int(round(h * r))
        pad = np.full((DET_SIZE, DET_SIZE, 3), 114, np.float32)
        pad[:nh, :nw] = resize(img, nw, nh)
        x = pad[:, :, ::-1].transpose(2, 0, 1)[None].copy()  # BGR, 0-255, as this export expects
        out = self.session.run(None, {"images": x.astype(np.float32)})[0][0]
        xy = (out[:, :2] + self.grids) * self.strides
        wh = np.exp(out[:, 2:4]) * self.strides
        boxes = np.concatenate([xy - wh / 2, xy + wh / 2], 1) / r
        found = {}
        for name, cls, floor in (("person", 0, 0.35), ("ball", 32, 0.2)):
            score = out[:, 4] * out[:, 5 + cls]
            keep = score > floor
            b, s = boxes[keep], score[keep]
            found[name] = [(b[i].tolist(), float(s[i])) for i in nms(b, s, 0.5)]
        return found


class Poser:
    """26 body points in a person's box, RTMPose-s (SimCC)."""
    MEAN = (123.675, 116.28, 103.53)
    STD = (58.395, 57.12, 57.375)

    def __init__(self, path):
        self.session = ort.InferenceSession(path, providers=["CPUExecutionProvider"])

    def __call__(self, img, box):
        x1, y1, x2, y2 = box
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        bw, bh = (x2 - x1) * 1.25, (y2 - y1) * 1.25
        if bw / bh > POSE_W / POSE_H:
            bh = bw * POSE_H / POSE_W
        else:
            bw = bh * POSE_W / POSE_H
        us = cx - bw / 2 + (np.arange(POSE_W) + 0.5) * bw / POSE_W
        vs = cy - bh / 2 + (np.arange(POSE_H) + 0.5) * bh / POSE_H
        crop = sample(img, us, vs)
        x = ((crop - np.array(self.MEAN, np.float32)) / np.array(self.STD, np.float32)).transpose(2, 0, 1)[None].astype(np.float32)
        sx, sy = (a[0] for a in self.session.run(None, {"input": x}))
        px, py = sx.argmax(1) / 2.0, sy.argmax(1) / 2.0
        conf = np.minimum(sx.max(1), sy.max(1))
        return np.stack([cx - bw / 2 + (px + 0.5) * bw / POSE_W, cy - bh / 2 + (py + 0.5) * bh / POSE_H, conf], 1)


def sample(img, xs, ys):
    """Bilinear samples of img on the grid xs (columns) by ys (rows); black outside."""
    ih, iw = img.shape[:2]
    f = img.astype(np.float32)
    x0 = np.floor(xs - 0.5).astype(int); y0 = np.floor(ys - 0.5).astype(int)
    wx = (xs - 0.5 - x0)[None, :, None]; wy = (ys - 0.5 - y0)[:, None, None]

    def at(yy, xx):
        inside = ((yy >= 0) & (yy < ih))[:, None] & ((xx >= 0) & (xx < iw))[None, :]
        v = f[np.clip(yy, 0, ih - 1)][:, np.clip(xx, 0, iw - 1)]
        v[~inside] = 0
        return v
    return (at(y0, x0) * (1 - wx) + at(y0, x0 + 1) * wx) * (1 - wy) + (at(y0 + 1, x0) * (1 - wx) + at(y0 + 1, x0 + 1) * wx) * wy


def colours(img, box):
    """What a person wears: a hue x saturation histogram of the box's middle, grey pixels by brightness; sums to 1."""
    h, w = img.shape[:2]
    x1, y1, x2, y2 = box
    bw, bh = x2 - x1, y2 - y1
    cx1, cx2 = int(max(0, x1 + bw * 0.2)), int(min(w, x2 - bw * 0.2))
    cy1, cy2 = int(max(0, y1 + bh * 0.15)), int(min(h, y1 + bh * 0.7))
    if cx2 - cx1 < 2 or cy2 - cy1 < 2:
        return np.full(48, 1 / 48)
    p = img[cy1:cy2, cx1:cx2].reshape(-1, 3).astype(np.float32) / 255
    mx, mn = p.max(1), p.min(1)
    d = mx - mn + 1e-6
    r, g, b = p[:, 0], p[:, 1], p[:, 2]
    hue = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    sat = d / (mx + 1e-6)
    bins = np.where(sat < 0.25, 36 + np.clip((mx * 12).astype(int), 0, 11),
                    np.clip((hue * 12).astype(int), 0, 11) * 3 + np.clip((sat * 3).astype(int), 0, 2))
    counts = np.bincount(bins, minlength=48).astype(np.float32)
    return counts / counts.sum()


def colour_gap(a, b):
    """0 for the same clothes, 1 for nothing in common."""
    return 0.5 * float(np.abs(a - b).sum())


def background(img, boxes, width=192):
    """A small grey picture with the people blanked and its edges faded: what the camera's movement is measured on."""
    h, w = img.shape[:2]
    height = int(round(h * width / w))
    grey = resize(img, width, height).mean(2)
    weight = np.ones_like(grey)
    k = width / w
    for b in boxes:
        x1, y1, x2, y2 = [int(round(v * k)) for v in b]
        weight[max(0, y1 - 2):max(0, y2 + 2), max(0, x1 - 2):max(0, x2 + 2)] = 0
    grey = (grey - (grey[weight > 0].mean() if (weight > 0).any() else grey.mean())) * weight
    return grey * np.outer(np.hanning(height), np.hanning(width)), k


def camera_shift(a, b):
    """How far the picture moved from a to b (dx, dy in a's pixels), by phase correlation."""
    spectrum = np.fft.fft2(b) * np.conj(np.fft.fft2(a))
    spectrum /= np.abs(spectrum) + 1e-9
    r = np.fft.ifft2(spectrum).real
    py, px = np.unravel_index(np.argmax(r), r.shape)
    h, w = r.shape

    def peak(line, m, p):
        left, right = line[(p - 1) % m], line[(p + 1) % m]
        d = left - 2 * line[p] + right
        return p + (0.5 * (left - right) / d if abs(d) > 1e-9 else 0.0)
    y, x = peak(r[:, px], h, py), peak(r[py, :], w, px)
    return x - w if x > w / 2 else x, y - h if y > h / 2 else y


def detect_all(video, start, end, fps, size, detector):
    """Each frame's people and balls, how the camera moved since the last frame, and whether it is a cut."""
    found_frames, diffs = [], []
    previous, last_bg = None, None
    for t, img in video_frames(video, start, end, fps, size):
        found = detector(img)
        small = resize(img, 32, 32)
        levels = small.astype(np.int32) // 32
        signature = np.bincount((levels[..., 0] * 64 + levels[..., 1] * 8 + levels[..., 2]).ravel(), minlength=512).astype(np.float32)
        signature /= signature.sum()
        thumb = small.mean(2)
        diffs.append((0.0, 0.0) if previous is None else (float(np.abs(signature - previous[0]).sum()), float(np.abs(thumb - previous[1]).mean())))
        previous = (signature, thumb)
        bg, k = background(img, [b for b, _ in found["person"]])
        move = (0.0, 0.0) if last_bg is None else tuple(v / k for v in camera_shift(last_bg, bg))
        last_bg = bg
        people = [{"box": b, "score": s, "colours": colours(img, b)} for b, s in found["person"]]
        found_frames.append({"t": t, "people": people, "balls": found["ball"], "cut": False, "size": img.shape[:2], "move": move})
    # A cut is a jump in the picture well above the frames around it: a fast pan changes every frame a lot, a cut once.
    for i in range(1, len(found_frames)):
        hist_gap, picture_gap = diffs[i]
        around = [diffs[j][1] for j in range(max(1, i - 3), min(len(found_frames), i + 4)) if j != i]
        base = float(np.median(around)) if around else 0.0
        found_frames[i]["cut"] = (picture_gap > 35 and picture_gap > 1.7 * base) or (hist_gap > 0.8 and picture_gap > 25)
        if found_frames[i]["cut"]:
            found_frames[i]["move"] = (0.0, 0.0)
    return found_frames


def scene_of(found_frames, i):
    return sum(1 for f in found_frames[1:i + 1] if f["cut"])


def camera_pan(found_frames, after, upto):
    """The camera's movement from frame after to frame upto, as a box offset."""
    mx = sum(found_frames[j]["move"][0] for j in range(after + 1, upto + 1))
    my = sum(found_frames[j]["move"][1] for j in range(after + 1, upto + 1))
    return np.array([mx, my, mx, my])


def track(found_frames):
    """People followed through each scene: greedy matching on where they should be (their speed and the camera's),
    what they wear and their size. A cut ends every track."""
    tracks, active = [], []
    for fi, f in enumerate(found_frames):
        if f["cut"]:
            active = []
        candidates = []
        for ti, tr in enumerate(active):
            last = tr["boxes"][-1]
            gap = fi - tr["frames"][-1]
            if gap > 8:
                continue
            predicted = np.array(last) + tr["velocity"] * gap + camera_pan(found_frames, tr["frames"][-1], fi)
            for di, person in enumerate(f["people"]):
                b = np.array(person["box"])
                overlap = float(box_iou(predicted, b[None])[0])
                last_height = last[3] - last[1]
                size = abs(math.log(max(b[3] - b[1], 1) / max(last_height, 1)))
                centre = math.hypot((predicted[0] + predicted[2] - b[0] - b[2]) / 2, (predicted[1] + predicted[3] - b[1] - b[3]) / 2) / max(last_height, 1)
                if overlap < 0.05 and centre > 0.6:
                    continue
                cost = (1 - overlap) + 2.0 * colour_gap(tr["colours"], person["colours"]) + size + 0.5 * centre
                candidates.append((cost, ti, di))
        candidates.sort()
        used_tracks, used_people = set(), set()
        for cost, ti, di in candidates:
            if ti in used_tracks or di in used_people or cost > 1.6:
                continue
            used_tracks.add(ti); used_people.add(di)
            tr, person = active[ti], f["people"][di]
            b = np.array(person["box"])
            gap = fi - tr["frames"][-1]
            tr["velocity"] = 0.6 * tr["velocity"] + 0.4 * (b - np.array(tr["boxes"][-1]) - camera_pan(found_frames, tr["frames"][-1], fi)) / gap
            tr["boxes"].append(b.tolist()); tr["frames"].append(fi); tr["people"].append(di)
            tr["colours"] = 0.9 * tr["colours"] + 0.1 * person["colours"]
        for di, person in enumerate(f["people"]):
            if di not in used_people:
                tr = {"boxes": [person["box"]], "frames": [fi], "people": [di], "colours": person["colours"].copy(), "velocity": np.zeros(4),
                      "scene": scene_of(found_frames, fi)}
                tracks.append(tr); active.append(tr)
    return tracks


def split_on_contact(found_frames, tracks):
    """Tracks cut where their person overlaps someone else: two people in contact can swap there, so the pieces
    before, during and after are joined back (or not) on their own clothes and positions."""
    pieces = []
    for tr in tracks:
        piece = None
        for f, b, d in zip(tr["frames"], tr["boxes"], tr["people"]):
            others = [p["box"] for k, p in enumerate(found_frames[f]["people"]) if k != d]
            touching = bool(others) and float(box_iou(np.array(b), np.array(others)).max()) > 0.15
            if piece is None or piece["touching"] != touching:
                piece = {"frames": [], "boxes": [], "people": [], "scene": tr["scene"], "touching": touching}
                pieces.append(piece)
            piece["frames"].append(f); piece["boxes"].append(b); piece["people"].append(d)
    for piece in pieces:
        piece["colours"] = np.mean([found_frames[f]["people"][d]["colours"] for f, d in zip(piece["frames"], piece["people"])], 0)
    return pieces


def hinted(found_frames, box, f, hints, fps):
    """+1 when a hint points inside this box at this frame, -1 when it points elsewhere then, 0 without a hint then."""
    h, w = found_frames[f]["size"]
    for t, x, y in hints:
        if abs(found_frames[f]["t"] - t) < 0.5 / fps + 1e-6:
            return 1 if box[0] <= x * w <= box[2] and box[1] <= y * h <= box[3] else -1
    return 0


def activity(found_frames, tr, fps):
    """How much a track moves: its median speed in body heights a second over 0.3 s, the camera's movement taken out."""
    fs, bs = tr["frames"], tr["boxes"]
    lag = max(2, int(round(0.3 * fps)))
    speeds = []
    for k in range(len(fs)):
        j = k + 1
        while j < len(fs) and fs[j] - fs[k] < lag:
            j += 1
        if j >= len(fs) or fs[j] - fs[k] > 2 * lag:
            continue
        a, b = np.array(bs[k]), np.array(bs[j]) - camera_pan(found_frames, fs[k], fs[j])
        height = max((a[3] - a[1] + b[3] - b[1]) / 2, 1)
        moved = math.hypot((b[0] + b[2] - a[0] - a[2]) / 2, (b[1] + b[3] - a[1] - a[3]) / 2) + abs((b[3] - b[1]) - (a[3] - a[1])) + abs((b[2] - b[0]) - (a[2] - a[0]))
        speeds.append(moved / height / ((fs[j] - fs[k]) / fps))
    return float(np.median(speeds)) if speeds else 0.0


def stitch(main, pieces, found_frames, hints, fps):
    """A track with the pieces it broke into (a jump, a turn, contact) joined back on: a piece that starts or ends in
    the frames it is missing, near where it was, in the same clothes; or one a hint points at. Hints come first: a
    frame where one points at someone else is no frame of the subject, the piece one points at joins (taking its
    frames over), and a piece a hint points away from never joins, however near and alike it is (a defender in the
    same team's shirt, standing where the subject just was)."""
    boxes = {f: b for f, b in zip(main["frames"], main["boxes"]) if hinted(found_frames, b, f, hints, fps) >= 0}
    marks = {id(piece): [hinted(found_frames, b, f, hints, fps) for f, b in zip(piece["frames"], piece["boxes"])] for piece in pieces}
    for piece in pieces:
        if piece is not main and max(marks[id(piece)], default=0) > 0:
            boxes.update((f, b) for f, b, mark in zip(piece["frames"], piece["boxes"], marks[id(piece)]) if mark >= 0)
    changed = True
    while changed:
        changed = False
        for piece in pieces:
            if piece is main or len(piece["frames"]) < 2 or any(f in boxes for f in piece["frames"]) or min(marks[id(piece)], default=0) < 0:
                continue
            first, last = piece["frames"][0], piece["frames"][-1]
            join = False
            before = max((f for f in boxes if f < first), default=None)
            after = min((f for f in boxes if f > last), default=None)
            for near, mine, gap in ((before, piece["boxes"][0], None if before is None else first - before),
                                    (after, piece["boxes"][-1], None if after is None else after - last)):
                if near is None or gap > 15:
                    continue
                a, b = np.array(boxes[near]), np.array(mine)
                centre = math.hypot((a[0] + a[2] - b[0] - b[2]) / 2, (a[1] + a[3] - b[1] - b[3]) / 2) / max(a[3] - a[1], 1)
                if centre < 0.35 * (1 + gap / 10) and colour_gap(piece["colours"], main["colours"]) < 0.5:
                    join = True
            if join:
                boxes.update(zip(piece["frames"], piece["boxes"]))
                changed = True
    order = sorted(boxes)
    return {**main, "frames": order, "boxes": [boxes[f] for f in order]}


def pick_subject(found_frames, tracks, fps, hints=()):
    """Per scene, the demonstrator: the joined-up track that is big, central, near the ball, there throughout and
    moving; in a later scene, also dressed like the last one. A hint (t, x, y: 0-1 of the frame) decides outright."""
    scenes = {}
    for piece in split_on_contact(found_frames, tracks):
        scenes.setdefault(piece["scene"], []).append(piece)
    chosen, previous = {}, None
    for scene in sorted(scenes):
        n = sum(1 for i in range(len(found_frames)) if scene_of(found_frames, i) == scene)
        best, best_score = None, -1e18
        for piece in scenes[scene]:
            if len(piece["frames"]) < 3 or piece["touching"]:
                continue
            tr = stitch(piece, scenes[scene], found_frames, hints, fps)
            score = 0.0
            for fi, b in zip(tr["frames"], tr["boxes"]):
                h, w = found_frames[fi]["size"]
                area = (b[2] - b[0]) * (b[3] - b[1]) / (w * h)
                central = 1 - min(1, abs((b[0] + b[2]) / 2 / w - 0.5) * 1.2)
                mw, mh = (b[2] - b[0]) * 0.4, (b[3] - b[1]) * 0.25
                ball = any(b[0] - mw <= (bb[0] + bb[2]) / 2 <= b[2] + mw and b[1] - mh <= (bb[1] + bb[3]) / 2 <= b[3] + mh
                           for bb, _ in found_frames[fi]["balls"])
                score += math.sqrt(area) * (0.5 + central) * (1.8 if ball else 1.0) + 1e6 * hinted(found_frames, b, fi, hints, fps)
            score *= math.sqrt(len(tr["frames"]) / max(n, 1)) * (0.4 + min(activity(found_frames, tr, fps), 1.5))
            if previous is not None:
                score *= 1.6 - colour_gap(tr["colours"], previous)
            if score > best_score:
                best, best_score = tr, score
        if best is not None:
            chosen[scene] = best
            previous = best["colours"]
    return chosen


def subject_boxes(found_frames, chosen, fps):
    """The demonstrator's box in every frame, gaps of up to half a second filled in between."""
    boxes = [None] * len(found_frames)
    for tr in chosen.values():
        pairs = list(zip(tr["frames"], tr["boxes"]))
        for fi, b in pairs:
            boxes[fi] = b
        for (f0, b0), (f1, b1) in zip(pairs, pairs[1:]):
            if 1 < f1 - f0 <= max(10, fps // 2):
                for fi in range(f0 + 1, f1):
                    a = (fi - f0) / (f1 - f0)
                    boxes[fi] = [x0 + (x1 - x0) * a for x0, x1 in zip(b0, b1)]
    return boxes


def possession_votes(frames):
    """One vote per frame, only when the ball is much closer to one of two sizeable people."""
    votes = set()
    for i, f in enumerate(frames):
        if len(f["people"]) < 2:
            continue
        boxes = [p["box"] for p in f["people"]]
        tallest = max(b[3] - b[1] for b in boxes)
        for ball, _ in f["balls"]:
            if not .06 * tallest <= ball[3] - ball[1] <= .32 * tallest:
                continue
            x, y = (ball[0] + ball[2]) / 2, (ball[1] + ball[3]) / 2
            near = sorted((math.hypot(x - (l + r) / 2, y - (t + b) / 2) / (b - t), j)
                          for j, (l, t, r, b) in enumerate(boxes) if b - t >= .55 * tallest and b > t)
            if len(near) >= 2 and near[0][0] < .58 and near[1][0] - near[0][0] > .16:
                votes.add((i, near[0][1]))
                break
    return votes


def follow_subject(frames, tracks, fps, hints):
    """Use sustained possession to repair a split track. Never override an explicit choice of another person."""
    votes = possession_votes(frames)
    leaders, anchors = {}, []
    for scene in sorted({tr["scene"] for tr in tracks}):
        ranked = []
        for tr in tracks:
            if tr["scene"] != scene:
                continue
            strong = [i for i, d in zip(tr["frames"], tr["people"]) if (i, d) in votes]
            ranked.append((len(strong), strong, tr))
        ranked.sort(key=lambda row: -row[0])
        score, strong, tr = ranked[0]
        if score < max(4, fps // 5) or score < 2 * sum(r[0] for r in ranked[1:]):
            continue
        if strong[-1] - strong[0] < .25 * fps:
            continue
        hit = [hinted(frames, b, i, hints, fps) for i, b in zip(tr["frames"], tr["boxes"])]
        if -1 in hit and 1 not in hit:
            continue
        by_frame = dict(zip(tr["frames"], tr["boxes"]))
        if any(hinted(frames, p["box"], i, hints, fps) == 1 and hinted(frames, b, i, hints, fps) < 0
               for i, b in by_frame.items() for p in frames[i]["people"]):
            continue
        leaders[scene] = tr
        if 1 not in hit:
            i = strong[len(strong)//2]
            l, t, r, b = by_frame[i]
            height, width = frames[i]["size"]
            anchors.append((frames[i]["t"], (l + r) / (2 * width), (t + b) / (2 * height)))
    chosen = pick_subject(frames, tracks, fps, list(hints) + anchors)
    boxes = subject_boxes(frames, chosen, fps)
    repaired = []
    for tr in leaders.values():
        # A partial detection (head and shoulders only) may briefly be all we have.
        # Keep following it rather than switching to the taller person next to it.
        known = dict(zip(tr["frames"], tr["boxes"]))
        first = tr["frames"][0]
        # Walk backwards over a brief occlusion, stopping at a cut or loss of continuity.
        last = known[first]
        for index in range(first - 1, max(-1, first - fps - 1), -1):
            if frames[index+1]["cut"]:
                break
            x = (last[0] + last[2]) / 2 - frames[index+1]["move"][0]
            ranked = []
            for person in frames[index]["people"]:
                box = person["box"]
                gap = colour_gap(person["colours"], tr["colours"])
                dx = abs((box[0]+box[2])/2 - x) / max(1, last[3]-last[1], box[3]-box[1])
                if dx < .22 and gap < .5 and hinted(frames, box, index, hints, fps) >= 0:
                    ranked.append((gap + 2*dx, box))
            if not ranked:
                break
            last = min(ranked)[1]
            known[index] = last
        for i, j in zip(tr["frames"], tr["frames"][1:]):
            if not 1 < j - i <= fps // 3:
                continue
            x = (known[i][0] + known[i][2] + known[j][0] + known[j][2]) / 4
            for index in range(i + 1, j):
                near = [p for p in frames[index]["people"]
                        if abs((p["box"][0] + p["box"][2]) / 2 - x) < .22 * (known[i][3] - known[i][1])
                        and colour_gap(p["colours"], tr["colours"]) < .55
                        and hinted(frames, p["box"], index, hints, fps) >= 0]
                if near:
                    known[index] = min(near, key=lambda p: colour_gap(p["colours"], tr["colours"]))["box"]
                elif not any(hinted(frames, p["box"], index, hints, fps) > 0 for p in frames[index]["people"]):
                    known[index] = None
        for i, b in known.items():
            if boxes[i] != b:
                repaired.append(i)
                boxes[i] = b
    return boxes, repaired


def uncertain_contact(frames, boxes, kps, fps):
    """Suppress short intervals where a larger foreground person covers a poorly observed torso."""
    hidden = set()
    for i, (frame, box, pose) in enumerate(zip(frames, boxes, kps)):
        if box is None or np.mean(pose[[LSH, RSH, LHIP, RHIP], 2]) >= SEEN:
            continue
        l, top, r, bottom = box
        for person in frame["people"]:
            x1, y1, x2, y2 = person["box"]
            if (y2-y1 > 1.25*(bottom-top) and y1 < top and y2 > bottom
                    and min(r,x2) - max(l,x1) > .5*(r-l)):
                hidden.add(i)
                break
    # Include neighbouring uncertain frames only within the same shot.
    for i in list(hidden):
        for direction in (-1, 1):
            for step in range(1, max(2, round(.1*fps)) + 1):
                j = i + direction*step
                if j < 0 or j >= len(frames) or frames[max(j, j-direction)]["cut"]:
                    break
                if boxes[j] is None or np.mean(kps[j, [LSH, RSH, LHIP, RHIP], 2]) >= .5:
                    break
                hidden.add(j)
    return sorted(hidden)


def smooth(kps, scenes):
    """Confidence-weighted average over two frames either side, never across a cut."""
    out = kps.copy()
    n = len(kps)
    for i in range(n):
        if np.isnan(kps[i, 0, 0]):
            continue
        total, weights = np.zeros((26, 2)), np.zeros((26, 1))
        for j in range(max(0, i - 2), min(n, i + 3)):
            if scenes[j] != scenes[i] or np.isnan(kps[j, 0, 0]):
                continue
            w = kps[j, :, 2:3] * (1.0, 0.5, 0.25)[abs(j - i)]
            total += kps[j, :, :2] * w; weights += w
        out[i, :, :2] = np.where(weights > 1e-6, total / np.maximum(weights, 1e-6), kps[i, :, :2])
    return out


def body_heights(kps):
    height = np.full(len(kps), np.nan)
    for i, k in enumerate(kps):
        if np.isnan(k[0, 0]):
            continue
        ankles = (k[LANK, 1] + k[RANK, 1]) / 2
        top = k[HEAD, 1] if k[HEAD, 2] > SEEN else k[NOSE, 1] - 0.08 * abs(ankles - k[NOSE, 1])
        height[i] = abs(ankles - top)
    return height


def typical(values, idx):
    seen = [values[i] for i in idx if not np.isnan(values[i])]
    return float(np.median(seen)) if seen else None


def balance(found_frames, kps, scenes, fps, resets=(), count=None):
    """Centre of mass (hips 0.65, shoulders 0.35), the foot or feet on the ground, the ground under the body, where the
    body comes to rest, and numbered steps."""
    n = len(found_frames)
    com, support, ground = [None] * n, [None] * n, [None] * n
    height = body_heights(kps)
    feet = {s: np.full((n, 2), np.nan) for s in "LR"}
    for i in range(n):
        k = kps[i]
        if np.isnan(k[0, 0]):
            continue
        com[i] = (0.65 * (k[LHIP, :2] + k[RHIP, :2]) / 2 + 0.35 * (k[LSH, :2] + k[RSH, :2]) / 2).tolist()
        for s, points in FEET.items():
            pts = k[list(points)]
            ok = pts[:, 2] > 0.25
            if ok.any():
                feet[s][i] = [pts[ok, 0].mean(), pts[ok, 1].max()]
    contact = {s: np.zeros(n, bool) for s in "LR"}
    half = max(2, fps // 2)
    # Where the feet are on the floor: the camera's movement since the scene began taken out, so a foot planted while
    # a handheld camera follows the player reads as still.
    pan = np.zeros((n, 2))
    for i in range(1, n):
        pan[i] = 0 if scenes[i] != scenes[i - 1] else pan[i - 1] + found_frames[i]["move"]
    floor_feet = {s: feet[s] - pan for s in "LR"}
    reach = max(1, int(round(0.3 * fps)))
    for scene in sorted(set(scenes)):
        idx = [i for i in range(n) if scenes[i] == scene and not np.isnan(height[i])]
        body = typical(height, idx)
        if body is None or len(idx) < 3:
            continue
        inside = set(idx)
        for s in "LR":
            foot = floor_feet[s]
            for i in idx:
                if np.isnan(foot[i, 0]):
                    continue
                a = next((j for j in range(i - 1, i - 3, -1) if j in inside and not np.isnan(foot[j, 0])), i)
                b = next((j for j in range(i + 1, i + 3) if j in inside and not np.isnan(foot[j, 0])), i)
                speed = float(np.hypot(*(foot[b] - foot[a]))) / ((b - a) / fps) / body if b != a else 0.0
                # each foot's own floor: the lowest it gets within 0.3 s. The far foot stands higher in the picture
                # than the near one, so the lower foot of the two is no floor for both; and a player coming at the
                # camera moves the floor down the picture, so the window is short and the margin wide.
                lows = [foot[j, 1] for j in range(i - reach, i + reach + 1) if j in inside and not np.isnan(foot[j, 1])]
                floor = max(lows) if lows else foot[i, 1]
                # on the ground: still on the floor, and not lifted (a jump's top is still too, but high)
                contact[s][i] = speed < 0.8 and foot[i, 1] > floor - 0.12 * body
            votes = contact[s].copy()
            for i in idx:
                near = [contact[s][j] for j in (i - 1, i, i + 1) if j in inside]
                votes[i] = sum(near) * 2 > len(near)
            contact[s] = votes
        for i in idx:
            left, right = contact["L"][i], contact["R"][i]
            support[i] = "B" if left and right else "L" if left else "R" if right else None
            lows = [feet[s][i, 1] for s in "LR" if not np.isnan(feet[s][i, 1])]
            ground[i] = max(lows) if lows else None
    rests = settled(found_frames, scenes, com, pan, kps, height, fps)
    steps = footwork(found_frames, scenes, contact, feet, floor_feet, height, fps, rests, resets, count)
    # a rest is the end of a move only near its steps; a player dribbling on the spot is not between moves
    near = lambda r: any(found_frames[r[0]]["t"] - 2 <= x["t"] <= found_frames[r[1]]["t"] + 2 for x in steps)
    return com, support, ground, height, [r for r in rests if near(r)], steps


LEG_POINTS = [LKN, RKN, *FEET["L"], *FEET["R"]]


def settled(found_frames, scenes, com, pan, kps, height, fps):
    """Where the demonstrator comes to rest, for at least 0.2 s: the body still over the floor (its path under 0.25
    body heights a second, 0.2 s either side; a path, so a quick back-and-forth is not rest) and the legs quiet about
    the hips (under 0.6; the points jitter about 0.5 when standing). The legs matter: a player stepping at a camera
    that follows him keeps his body still in the picture. Kept strict, since a rest found mid-move would cut the
    move's count in two; the agent names the resets it sees (--reset). A move ends at a rest: the next step is
    counted from 1. Returns [(first frame, last frame)]."""
    n = len(found_frames)
    body_floor = np.array([c if c is not None else [np.nan, np.nan] for c in com], float) - pan
    hips = (kps[:, LHIP, :2] + kps[:, RHIP, :2]) / 2
    legs = kps[:, LEG_POINTS, :2] - hips[:, None, :]
    w = max(1, int(round(0.2 * fps)))
    still = np.zeros(n, bool)

    def pace(gaps, body):
        gaps = [g for g in gaps if not np.isnan(g)]
        return sum(gaps) / (len(gaps) / fps) / body if len(gaps) >= w else None

    for scene in sorted(set(scenes)):
        idx = [i for i in range(n) if scenes[i] == scene]
        body = typical(height, idx)
        if body is None:
            continue
        for i in idx:
            a, b = max(idx[0], i - w), min(idx[-1], i + w)
            moved = pace([float(np.hypot(*(body_floor[j + 1] - body_floor[j]))) for j in range(a, b)], body)
            swung = pace([float(np.nanmean(np.hypot(*(legs[j + 1] - legs[j]).T))) if not (np.isnan(legs[j]).all() or np.isnan(legs[j + 1]).all())
                          else np.nan for j in range(a, b)], body)
            still[i] = moved is not None and swung is not None and moved < 0.25 and swung < 0.6
    runs, i = [], 0
    while i < n:
        if not still[i]:
            i += 1
            continue
        j = i
        # one frame that reads moving is not the end of a rest
        while j + 1 < n and scenes[j + 1] == scenes[i] and (still[j + 1] or (j + 2 < n and still[j + 2] and scenes[j + 2] == scenes[i])):
            j += 1
        if found_frames[j]["t"] - found_frames[i]["t"] >= 0.2 - 0.5 / fps:
            runs.append((i, j))
        i = j + 1
    return runs


def footwork(found_frames, scenes, contact, feet, floor_feet, height, fps, rests=(), resets=(), count=None):
    """Numbered steps: a foot that lands somewhere new on the floor after time in the air. A move's steps are counted
    from 1, and the count starts again after the move: where the body comes to rest (rests), at a time the agent names
    (resets: the coach says "again", or one option of a move ends and the next begins), or after a second with no
    step. A longer run is split at its longest pauses into parts of at most 8, and a part of 2-8 is kept. When the
    coach counts aloud ("一二, 一二"), count is his number: every that many steps are one repetition, numbered from 1
    again, however smoothly the player flows on. Each step is marked where the foot is in the picture."""
    n = len(found_frames)
    out = []

    def apart(a, b):
        # the body came to rest after the first landed, or the agent named a reset between them
        return any(a["i"] <= r0 < b["i"] for r0, _ in rests) or any(a["t"] < at <= b["t"] for at in resets)

    for scene in sorted(set(scenes)):
        idx = [i for i in range(n) if scenes[i] == scene]
        body = typical(height, idx)
        if body is None:
            continue
        landings = []
        for s in "LR":
            air, last_at, last_i = 0, None, -99
            for i in idx:
                if np.isnan(feet[s][i, 0]):
                    continue
                if contact[s][i]:
                    at = floor_feet[s][i]
                    if air >= 2 and last_at is not None and np.hypot(*(at - last_at)) > 0.15 * body and i - last_i > 0.25 * fps:
                        x, y = feet[s][i]
                        landings.append({"i": i, "t": found_frames[i]["t"], "foot": s, "x": float(x), "y": float(y)})
                        last_i = i
                    last_at, air = at, 0
                else:
                    air += 1
        # a foot set down while the body stays at rest squares the stance: it is no step of a move
        landings = sorted((x for x in landings if not any(r0 <= x["i"] <= r1 for r0, r1 in rests)), key=lambda step: step["i"])
        sequences, sequence = [], []
        for step in landings + [None]:
            if step is None or (sequence and (step["t"] - sequence[-1]["t"] > 1.0 or apart(sequence[-1], step))):
                sequences.append(sequence)
                sequence = []
            if step is not None:
                sequence.append(step)
        if count:
            # the coach's count: each run of steps in repetitions of `count`, each numbered from 1
            parts = [q[k:k + count] for q in sequences if len(q) >= 2 for k in range(0, len(q), count)]
        else:
            while any(len(q) > 8 for q in sequences):
                # a long run of moves: split at its longest pause, so each part is numbered from 1 again
                k = next(k for k, q in enumerate(sequences) if len(q) > 8)
                q = sequences[k]
                cut = max(range(1, len(q)), key=lambda j: (q[j]["t"] - q[j - 1]["t"], -abs(j - len(q) / 2)))
                sequences[k:k + 1] = [q[:cut], q[cut:]]
            parts = [q for q in sequences if 2 <= len(q) <= 8]
        for q in parts:
            for k, x in enumerate(q):
                x.update({"n": k + 1, "until": min(q[-1]["t"] + 1.5, found_frames[-1]["t"])})
            out.extend(q)
    return out


def ball_track(found_frames, kps, height):
    """The ball nearest the demonstrator's hands (or where it just was), frame by frame."""
    points, last = [None] * len(found_frames), None
    for i, f in enumerate(found_frames):
        if f["cut"]:
            last = None
        k = kps[i]
        refs = ([np.array(last[1])] if last is not None and i - last[0] <= 6 else []) + ([] if np.isnan(k[0, 0]) else [k[LWR, :2], k[RWR, :2]])
        if not f["balls"] or not refs:
            continue
        reach = 1.2 * (height[i] if not np.isnan(height[i]) else 200)
        best = None
        for b, _ in f["balls"]:
            c = np.array([(b[0] + b[2]) / 2, (b[1] + b[3]) / 2])
            d = min(float(np.hypot(*(c - r))) for r in refs)
            if d < reach and (best is None or d < best[0]):
                best = (d, c)
        if best is not None:
            points[i] = best[1].tolist()
            last = (i, points[i])
    return points


def joint_angle(a, b, c):
    u, v = a - b, c - b
    cosine = float(u @ v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-6)
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def derivative(y, fps):
    """Smoothed slope (quadratic Savitzky-Golay over 7 points) of a series with gaps (nan)."""
    d = np.full(len(y), np.nan)
    w = np.array([-3, -2, -1, 0, 1, 2, 3], np.float64) / 28.0
    for i in range(3, len(y) - 3):
        seg = y[i - 3:i + 4]
        if not np.isnan(seg).any():
            d[i] = float(seg @ w) * fps
    return d


def flight_path(points, wrist, head_y, body, fps):
    """Camera-relative observations in seconds from release. Reject dribbles, teleports and a ball still in hand."""
    path = []
    for t, x, y in points:
        if not path:
            if t > .12:
                break
            if y > head_y + .04 * body or math.hypot(x - wrist[0], y - wrist[1]) > .32 * body:
                continue
        else:
            last, px, py = path[-1]
            dt = t - last
            if dt > max(.14, 2.1 / fps):
                break
            if dt <= 0 or math.hypot(x - px, y - py) > body * (6 * dt + .035):
                continue
            if t - path[0][0] < .15 and y - py > body * .035:
                continue
        path.append((t, x, y))
    if len(path) < 3:
        return []
    early = [p for p in path if p[0] - path[0][0] <= .25]
    if len(early) < 3:
        return []
    _, x, y = min(early, key=lambda p: p[2])
    if path[0][2] - y < .065 * body or math.hypot(x - wrist[0], y - wrist[1]) < .16 * body:
        return []
    return path


def basketball_centre(img, wrist, body):
    """Fallback for a small orange ball near a rim. Find a compact patch, then require independent motion checks."""
    h, w = img.shape[:2]
    radius = max(4, round(.085 * body))
    x, y = (round(v) for v in wrist)
    left, top = max(0, x-4*radius), max(0, y-6*radius)
    crop = img[top:min(h, y+radius), left:min(w, x+4*radius)]
    if min(crop.shape[:2]) < radius:
        return None
    r, g, b = crop.astype(np.int32).transpose(2, 0, 1)
    ys, xs = np.where((r > 85) & (r > g*1.32) & (g > b*1.18) & (r-b > 48))
    if len(xs) < .45*radius**2:
        return None
    # Exclude separate objects such as the rim, using the densest square as the seed.
    mask = np.zeros(r.shape, np.int32)
    mask[ys, xs] = 1
    sums = np.pad(mask, radius).cumsum(0).cumsum(1)
    d = 2*radius
    area = sums[d:, d:] - sums[d:, :-d] - sums[:-d, d:] + sums[:-d, :-d]
    cy, cx = np.unravel_index(area.argmax(), area.shape)
    keep = (xs-cx)**2 + (ys-cy)**2 < (radius*1.2)**2
    if not .45*radius**2 < keep.sum() < 4*radius**2:
        return None
    if min(xs[keep].std(), ys[keep].std()) < radius*.22:
        return None
    return [float(left + xs[keep].mean()), float(top + ys[keep].mean())]


def confirm_flight(video, detector, size, frames, kps, scenes, height, ball, fps, shot):
    """For uncertain detections, run the existing detector on a crop around the raised wrist."""
    i = round((shot["release"] - frames[0]["t"]) * fps)
    k = kps[i]
    w = LWR if shot["hand"] == "L" else RWR
    wrist = k[w, :2]
    body = typical(height, [j for j in range(max(0, i-5), i+1) if scenes[j] == scenes[i]]) or 0
    if body < 24 or k[w, 2] <= SEEN or wrist[1] > k[HEAD, 1] + .1 * body:
        return []
    indices = []
    for j in range(i, min(len(frames), i + 3 * fps)):
        if scenes[j] != scenes[i]:
            break
        indices.append(j)
    offsets = np.cumsum([(0, 0) if j == i else frames[j]["move"] for j in indices], axis=0)
    points = {j: ball[j] for j in indices if ball[j] is not None}

    def check():
        stable = [((j-i)/fps, *(points[j] - offsets[j-i])) for j in indices if j in points]
        path = flight_path(stable, wrist, k[HEAD, 1], body, fps)
        if not path:
            return []
        # A rising ball must separate from the moving hand as well as the release point.
        result = [i + round(t * fps) for t, _, _ in path]
        if not any(kps[j, w, 2] > SEEN and math.dist(points[j], kps[j, w, :2]) > .16 * body
                   for j in result[1:] if j - i <= .32 * fps):
            return []
        return result

    flight = check()
    if not flight:
        side = min(*size, max(128, round(1.3 * body)))
        left = max(0, min(size[0] - side, int(wrist[0] - side / 2)))
        top = max(0, min(size[1] - side, int(wrist[1] - side * .65)))
        at = frames[i]["t"]
        orange = {}
        for offset, (_, img) in enumerate(video_frames(video, at, at + .27, fps, size)):
            if offset >= len(indices):
                continue
            j = indices[offset]
            if kps[j, w, 2] > SEEN:
                centre = basketball_centre(img, kps[j, w, :2], body)
                if centre:
                    orange[j] = centre
            candidates = detector(img[top:top+side, left:left+side])["ball"]
            for (x1, y1, x2, y2), _ in candidates:
                if .05 * body < y2-y1 < .32 * body:
                    points[j] = [(x1+x2)/2 + left, (y1+y2)/2 + top]
                    break
        flight = check()
        ball_frames = sum(bool(frames[j]["balls"]) for j in range(max(0, i - 2*fps), i+1) if scenes[j] == scenes[i])
        if not flight and ball_frames >= 3 and len(orange) >= 4 and shot["B"] > .35:
            points = orange
            flight = check()
            if len(flight) < 4:
                return []
    return [(j, points[j]) for j in flight]


def shots(found_frames, kps, scenes, height, ball, fps, video, detector, size):
    """Each shot: the shooting wrist above the head with the elbow straightening. Times, and ShotFlow's scale-free
    pair from the body's rise (the camera's tilt taken out): B, the fastest rise before release, and A1, the rise
    when the push starts; A1/B is how much of the jump the arms still ride. The ball's flight when it is seen."""
    n = len(found_frames)
    out = []
    tilt = np.zeros(n)
    for i in range(1, n):
        tilt[i] = 0.0 if scenes[i] != scenes[i - 1] else tilt[i - 1] + found_frames[i]["move"][1]
    hip_y = np.array([np.nan if np.isnan(kps[i, 0, 0]) else (kps[i, LHIP, 1] + kps[i, RHIP, 1]) / 2 - tilt[i] for i in range(n)])
    rise = np.full(n, np.nan)
    for scene in sorted(set(scenes)):
        idx = [i for i in range(n) if scenes[i] == scene]
        rise[idx[0]:idx[-1] + 1] = -derivative(hip_y[idx[0]:idx[-1] + 1], fps)
        rise[idx[0]:idx[0] + int(0.2 * fps)] = np.nan  # the pose settles after a cut
    ok = lambda j: 0 <= j < n and not np.isnan(kps[j, 0, 0])
    used_until = -1
    for i in range(n):
        if i <= used_until or not ok(i) or np.isnan(height[i]):
            continue
        k = kps[i]
        wrist = min((LWR, RWR), key=lambda w: k[w, 1])
        shoulder, elbow_joint = (LSH, LEL) if wrist == LWR else (RSH, REL)
        elbow = lambda j: joint_angle(kps[j, shoulder, :2], kps[j, elbow_joint, :2], kps[j, wrist, :2])
        if not (k[wrist, 2] > SEEN and k[wrist, 1] < k[HEAD, 1] and elbow(i) > 150):
            continue
        scene = scenes[i]
        body = typical(height, [j for j in range(n) if scenes[j] == scene]) or height[i]
        # the push starts where the elbow is most bent with the ball up at the face, in the 0.6 s before
        look = [j for j in range(max(0, i - int(0.6 * fps)), i) if scenes[j] == scene and ok(j)]
        raised = [j for j in look if kps[j, wrist, 1] <= kps[j, NOSE, 1] + 0.05 * body] or [j for j in look if kps[j, wrist, 1] < kps[j, shoulder, 1]]
        if not raised:
            # A very fast gather can go from below the shoulder to overhead in a single frame.
            raised = [j for j in look[-3:] if kps[j, wrist, 1] < kps[j, shoulder, 1] + .16 * body]
        if not raised:
            continue
        push = min(raised, key=elbow)
        if out and found_frames[push]["t"] <= out[-1]["release"] + 0.3:
            continue
        span = [j for j in range(push, min(n, i + int(0.2 * fps) + 1)) if scenes[j] == scene and ok(j)]
        straightest = max(elbow(j) for j in span)
        release = next(j for j in span if elbow(j) >= max(140.0, 0.92 * straightest))
        if release <= push:
            prior = [j for j in look[-4:] if j < push and kps[j, wrist, 1] - kps[push, wrist, 1] > .1 * body]
            if not prior:
                continue
            push = prior[-1]
        # the start: where the shooting hand last began to rise before the push
        start, flat = push, 0
        while start - 1 >= max(0, push - fps) and scenes[start - 1] == scene and ok(start - 1):
            if kps[start - 1, wrist, 1] > kps[start, wrist, 1] + 0.004 * body:
                flat = 0
            else:
                flat += 1
                if flat > 2:
                    break
            start -= 1
        start += flat
        window = [j for j in range(max(0, release - int(0.8 * fps)), release + 1) if scenes[j] == scene and not np.isnan(rise[j])]
        if not window:
            continue
        top = max(window, key=lambda j: rise[j])
        b_value = float(rise[top]) / body
        a1 = None if np.isnan(rise[push]) else float(rise[push]) / body
        dip_window = [j for j in range(max(0, top - fps), top + 1) if scenes[j] == scene and not np.isnan(hip_y[j])]
        low = max(dip_window, key=lambda j: hip_y[j]) if dip_window else top
        still = [j for j in dip_window if not np.isnan(rise[j]) and abs(rise[j]) / body < 0.12 and abs(j - low) <= fps // 3]
        pause = (max(still) - min(still) + 1) / fps if still else 0.0
        kt = kps[top]
        axis = (kt[LSH, :2] + kt[RSH, :2]) / 2 - (kt[LHIP, :2] + kt[RHIP, :2]) / 2
        lean = round(abs(math.degrees(math.atan2(axis[0], -axis[1]))))
        panned = float(sum(abs(found_frames[j]["move"][1]) for j in range(start, release + 1))) / body
        jumped = b_value > 0.5
        # Slowed-down video: after take-off the hips fall back at g, about 5.8 body heights/s² (6-7 for a child).
        slow = 1.0
        fall = [j for j in range(top, min(n, top + int(0.5 * fps))) if scenes[j] == scene and not np.isnan(rise[j])]
        if jumped and len(fall) >= 6:
            g = -np.polyfit([found_frames[j]["t"] for j in fall], [rise[j] / body for j in fall], 1)[0]
            if g > 0.3:
                slow = max(1.0, math.sqrt(5.8 / g))
        slow = round(slow, 1) if slow >= 1.4 else 1.0
        shot = {
            "start": found_frames[start]["t"], "push": found_frames[push]["t"], "takeoff": found_frames[top]["t"], "release": found_frames[release]["t"],
            "hand": "L" if wrist == LWR else "R", "jumped": jumped, "B": round(b_value, 2), "A1": None if a1 is None else round(a1, 2),
            "ratio": round(max(-0.2, min(1.05, a1 / b_value)) * 100, 1) if jumped and a1 is not None else None,
            "shotTime": round((found_frames[release]["t"] - found_frames[start]["t"]) / slow, 2), "pause": round(pause / slow, 2), "lean": lean,
            "cameraMoved": panned > 0.25, "slowMotion": slow if slow > 1 else None,
            "curve": [[found_frames[j]["t"], None if np.isnan(rise[j]) else round(float(rise[j]) / body, 3)]
                      for j in range(max(0, release - int(1.3 * fps)), min(n, release + int(0.5 * fps))) if scenes[j] == scene],
        }
        flight = confirm_flight(video, detector, size, found_frames, kps, scenes, height, ball, fps, shot)
        if not flight:
            used_until = i + max(1, fps // 6)
            continue
        path = [[found_frames[j]["t"], *point] for j, point in flight]
        apex = min(flight, key=lambda item: item[1][1] - tilt[item[0]])[0]
        a, b = path[0], path[min(3, len(path)-1)]
        shot["ball"] = {"path": path, "apex": found_frames[apex]["t"],
                        "seen": round(path[-1][0] - shot["release"], 2),
                        "launch": round(math.degrees(math.atan2(a[2] - b[2], abs(b[1] - a[1]) + 1e-6)))}
        out.append(shot)
        used_until = release + fps
    return out


def pose_track(video, start, end, hints=(), resets=(), hidden=(), count=None):
    """Everything above for start..end of a video, in pixels of 640-px frames."""
    (width, height), fps = video_size(video)
    scale = POSE_LONG_SIDE / max(width, height)
    size = (int(round(width * scale / 2) * 2), int(round(height * scale / 2) * 2))
    detector = Detector(os.path.join(POSE_DIR, "yolox_tiny.onnx"))
    poser = Poser(os.path.join(POSE_DIR, "rtmpose-s-halpe26.onnx"))
    # Look past the cut for releases. No extra frame enters the uploaded track.
    until = end + .55
    found_frames = detect_all(video, start, until, fps, size, detector)
    if not found_frames:
        return None
    boxes, repaired = follow_subject(found_frames, track(found_frames), fps, hints)
    # where the agent saw the demonstrator hidden (behind a defender, say), whoever stands there is not them
    boxes = [None if any(a <= f["t"] <= b for a, b in hidden) else box for f, box in zip(found_frames, boxes)]
    scenes = [scene_of(found_frames, i) for i in range(len(found_frames))]
    kps = np.full((len(found_frames), 26, 3), np.nan)
    for i, (_t, img) in enumerate(video_frames(video, start, until, fps, size)):
        if i < len(boxes) and boxes[i] is not None:
            kps[i] = poser(img, boxes[i])
    occluded = uncertain_contact(found_frames, boxes, kps, fps)
    for i in occluded:
        kps[i] = np.nan
        boxes[i] = None
    kps = smooth(kps, scenes)
    body = body_heights(kps)
    ball = ball_track(found_frames, kps, body)
    events = shots(found_frames, kps, scenes, body, ball, fps, video, detector, size)
    n = sum(f["t"] < end - 1e-6 for f in found_frames)
    if not n:
        return None
    kept, extend = [], None
    for event in events:
        if event["release"] >= end - 1e-6 or sum(p[0] < end - 1e-6 for p in event["ball"]["path"]) < 3:
            if event["push"] < end + .18 and event["release"] <= end + .35 and not any(
                    f["cut"] and f["t"] <= event["release"] for f in found_frames[n:]):
                limit = next((f["t"] for f in found_frames[n:] if f["cut"]), found_frames[-1]["t"] + 1/fps)
                target = min(math.floor(limit * 10 + 1e-6), math.ceil((event["release"] + .15) * 10 - 1e-6)) / 10
                if target > max(event["release"], end):
                    extend = {"release": round(event["release"], 3), "end": target}
            continue
        event["curve"] = [p for p in event["curve"] if p[0] < end - 1e-6]
        flight = event["ball"]
        path = [p for p in flight["path"] if p[0] < end - 1e-6]
        flight.update(path=path, seen=round(path[-1][0] - event["release"], 2))
        if flight["apex"] >= end - 1e-6:
            flight["apex"] = min(path, key=lambda p: p[2])[0]
        kept.append(event)
    found_frames, kps, scenes = found_frames[:n], kps[:n], scenes[:n]
    com, support, ground, _, rests, steps = balance(found_frames, kps, scenes, fps, resets, count)
    return {"fps": fps, "size": size, "frames": found_frames, "kps": kps, "boxes": boxes[:n], "scenes": scenes, "com": com,
            "support": support, "ground": ground, "rests": rests, "steps": steps, "ball": ball[:n], "shots": kept,
            "extend": extend, "repaired": sorted(i for i in repaired if i < n and boxes[i] is not None),
            "occluded": [i for i in occluded if i < n]}


def pose_document(result, start, end, hints, resets=()):
    """The track as the page reads it: positions in thousandths of the frame's width and height, times in seconds of
    the source video."""
    width, height = result["size"]
    x = lambda v: int(round(v / width * 1000))
    y = lambda v: int(round(v / height * 1000))
    at = lambda p: None if p is None else [x(p[0]), y(p[1])]
    t = lambda v: round(float(v), 3)
    kp = []
    for k in result["kps"]:
        if np.isnan(k[0, 0]):
            kp.append(None)
            continue
        row = []
        for j in range(26):
            row += [x(k[j, 0]), y(k[j, 1])] if k[j, 2] > SEEN else [None, None]
        kp.append(row)
    shot_list = []
    for shot in result["shots"]:
        entry = {key: (t(value) if key in ("start", "push", "takeoff", "release") else value) for key, value in shot.items() if key not in ("curve", "ball")}
        entry["curve"] = [[t(a), b] for a, b in shot["curve"]]
        if "ball" in shot:
            entry["ball"] = {**shot["ball"], "apex": t(shot["ball"]["apex"]), "path": [[t(p[0]), x(p[1]), y(p[2])] for p in shot["ball"]["path"]]}
        shot_list.append(entry)
    return {
        "v": 1, "tool": VERSION, "model": "yolox-tiny+rtmpose-s-halpe26", "start": round(start, 1), "end": round(end, 1),
        "fps": result["fps"], "t0": t(result["frames"][0]["t"]), "aspect": round(width / height, 4),
        "kp": kp, "com": [at(p) for p in result["com"]], "support": "".join(s or "." for s in result["support"]),
        "ground": [None if g is None else y(g) for g in result["ground"]],
        "cuts": [t(f["t"]) for f in result["frames"] if f["cut"]],
        "steps": [{"n": s["n"], "foot": s["foot"], "t": t(s["t"]), "x": x(s["x"]), "y": y(s["y"]), "until": t(s["until"])} for s in result["steps"]][:64],
        "rests": [[t(result["frames"][a]["t"]), t(result["frames"][b]["t"])] for a, b in result["rests"]][:64],
        "resets": [t(r) for r in resets],
        "shots": shot_list, "hints": [[t(h[0]), round(h[1], 3), round(h[2], 3)] for h in hints],
    }


# The check sheet: the same drawing the page makes, on frames across the clip, for the agent to look at.
FONT = {
    "0": "01110100011001110101110011000101110", "1": "00100011000010000100001000010001110", "2": "01110100010000100010001000100011111",
    "3": "11110000010000101110000010000111110", "4": "00010001100101010010111110001000010", "5": "11111100001111000001000011000101110",
    "6": "00110010001000011110100011000101110", "7": "11111000010001000100010000100001000", "8": "01110100011000101110100011000101110",
    "9": "01110100011000101111000010001001100", "L": "10000100001000010000100001000011111", "R": "11110100011000111110101001001010001",
    "B": "11110100011000111110100011000111110", ".": "00000000000000000000000000110001100", "s": "00000000000111110000011100000111110",
}
COLOURS = {"skeleton": (255, 214, 10), "joint": (0, 229, 255), "com": (255, 59, 48), "support": (52, 199, 89), "ball": (255, 149, 0),
           "other": (235, 235, 235), "text": (255, 255, 255), "dark": (20, 20, 20)}


def paint(img, ys, xs, alpha, colour):
    region = img[ys, xs].astype(np.float32)
    img[ys, xs] = (region * (1 - alpha) + np.array(colour, np.float32) * alpha).astype(np.uint8)


def draw_line(img, p, q, colour, width):
    h, w = img.shape[:2]
    r = width / 2
    x0, x1 = int(max(0, min(p[0], q[0]) - r - 1)), int(min(w, max(p[0], q[0]) + r + 2))
    y0, y1 = int(max(0, min(p[1], q[1]) - r - 1)), int(min(h, max(p[1], q[1]) + r + 2))
    if x1 <= x0 or y1 <= y0:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    d = np.array(q, np.float32) - np.array(p, np.float32)
    along = np.clip(((xs - p[0]) * d[0] + (ys - p[1]) * d[1]) / (float(d @ d) or 1e-6), 0, 1)
    distance = np.hypot(xs - (p[0] + along * d[0]), ys - (p[1] + along * d[1]))
    paint(img, slice(y0, y1), slice(x0, x1), np.clip(r + 0.5 - distance, 0, 1)[..., None], colour)


def draw_circle(img, c, radius, colour, ring=None):
    h, w = img.shape[:2]
    x0, x1 = int(max(0, c[0] - radius - 2)), int(min(w, c[0] + radius + 3))
    y0, y1 = int(max(0, c[1] - radius - 2)), int(min(h, c[1] + radius + 3))
    if x1 <= x0 or y1 <= y0:
        return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32) + 0.5
    distance = np.hypot(xs - c[0], ys - c[1])
    alpha = np.clip(radius + 0.5 - distance, 0, 1) if ring is None else np.clip(ring / 2 + 0.5 - np.abs(distance - radius), 0, 1)
    paint(img, slice(y0, y1), slice(x0, x1), alpha[..., None], colour)


def draw_text(img, text, x, y, scale, colour):
    for dx, dy, ink in ((-1, 0, COLOURS["dark"]), (1, 0, COLOURS["dark"]), (0, -1, COLOURS["dark"]), (0, 1, COLOURS["dark"]), (0, 0, colour)):
        left = x
        for ch in text:
            bits = FONT.get(ch)
            if bits:
                for k, bit in enumerate(bits):
                    if bit == "1":
                        ya, xa = int(y + (k // 5) * scale + dy), int(left + (k % 5) * scale + dx)
                        img[max(0, ya):max(0, ya + scale), max(0, xa):max(0, xa + scale)] = ink
            left += 6 * scale


def draw_pose(img, i, result, scale):
    """Frame i's demonstrator, balance, steps and ball onto img (the analysed frame resized by scale)."""
    point = lambda p: (p[0] * scale, p[1] * scale)
    size = max(img.shape[:2])
    width = max(2, size // 160)
    scene, t = result["scenes"][i], result["frames"][i]["t"]
    me = result["boxes"][i]
    for person in result["frames"][i]["people"]:
        b = person["box"]
        if me is None or box_iou(np.array(b), np.array([me]))[0] < 0.6:
            corners = [point((b[0], b[1])), point((b[2], b[1])), point((b[2], b[3])), point((b[0], b[3]))]
            for p, q in zip(corners, corners[1:] + corners[:1]):
                draw_line(img, p, q, COLOURS["other"], 1)
    for step in result["steps"]:
        if result["scenes"][step["i"]] == scene and step["t"] <= t <= step["until"]:
            x, y = point((step["x"], step["y"]))
            draw_text(img, str(step["n"]), x - 6, y + 4, max(2, size // 200), COLOURS["text"])
    k = result["kps"][i]
    if not np.isnan(k[0, 0]):
        for a, b in BONES:
            if k[a, 2] > SEEN and k[b, 2] > SEEN:
                draw_line(img, point(k[a]), point(k[b]), COLOURS["skeleton"], width)
        for j in JOINTS:
            if k[j, 2] > SEEN:
                draw_circle(img, point(k[j]), width * 0.9, COLOURS["joint"])
        trail = [result["com"][j] for j in range(max(0, i - int(1.5 * result["fps"])), i + 1) if result["com"][j] is not None and result["scenes"][j] == scene]
        for p, q in zip(trail, trail[1:]):
            draw_line(img, point(p), point(q), COLOURS["com"], max(1, width - 1))
        com = result["com"][i]
        if com is not None:
            if result["ground"][i] is not None:
                draw_line(img, point(com), point((com[0], result["ground"][i])), COLOURS["com"], 1)
            draw_circle(img, point(com), width * 2, COLOURS["com"])
        on = result["support"][i]
        for side in ("L", "R") if on == "B" else (on,) if on else ():
            ankle = point(k[LANK if side == "L" else RANK])
            draw_circle(img, ankle, width * 4, COLOURS["support"], ring=width)
            draw_text(img, side, ankle[0] + width * 5, ankle[1] - width * 2, max(2, size // 220), COLOURS["support"])
    for shot in result["shots"]:
        path = [p for p in shot.get("ball", {}).get("path", []) if p[0] <= t]
        for p, q in zip(path, path[1:]):
            draw_line(img, point(p[1:]), point(q[1:]), COLOURS["ball"], max(1, width - 1))
    h, w = img.shape[:2]
    for f in (0.25, 0.5, 0.75):  # quarter marks, to read a --subject position off the frame
        draw_line(img, (w * f, 0), (w * f, h * 0.03), COLOURS["text"], 1)
        draw_line(img, (0, h * f), (w * 0.03, h * f), COLOURS["text"], 1)
    draw_text(img, "%.1fs" % t, 4, 4, max(2, size // 150), COLOURS["text"])
    return img


def pose_sheet(video, result, out, tiles=8, long_side=300):
    """Frames across the clip with the track drawn, four to a row: shot releases and the frames around them included."""
    n = len(result["frames"])
    picks = set(int(round(v)) for v in np.linspace(0, n - 1, tiles))
    for shot in result["shots"]:
        picks.update(i for i, f in enumerate(result["frames"]) if abs(f["t"] - shot["release"]) < 0.5 / result["fps"])
    # Sample both sides of repairs, abrupt changes and blind spots. Uniform samples alone miss short swaps.
    risks = set()
    fixed = set(result["repaired"]) | set(result["occluded"])
    for j in sorted(fixed):
        if j-1 not in fixed or j+1 not in fixed:
            risks.update([max(0, j-1), j, min(n-1, j+1)])
    for issue in result.get("warnings", []):
        if issue["reason"] in ("jump", "lost"):
            j = round((issue["start"] - result["frames"][0]["t"]) * result["fps"])
            risks.update([max(0, j-1), j, min(n-1, j+1)])
    risks = sorted(risks - picks)
    if risks:
        picks.update(risks[round(x)] for x in np.linspace(0, len(risks)-1, min(12, len(risks))))
    picks = sorted(picks)
    width, height = result["size"]
    scale = long_side / max(width, height)
    tw, th = int(round(width * scale / 2) * 2), int(round(height * scale / 2) * 2)
    drawn = []
    for i, (_t, img) in enumerate(video_frames(video, result["frames"][0]["t"], result["frames"][0]["t"] + n / result["fps"], result["fps"], (tw, th))):
        if i in picks:
            drawn.append(draw_pose(img.copy(), i, result, scale))
    while len(drawn) % 4:
        drawn.append(np.zeros_like(drawn[0]))
    rows = [np.concatenate([np.pad(d, ((3, 3), (3, 3), (0, 0))) for d in drawn[k:k + 4]], 1) for k in range(0, len(drawn), 4)]
    sheet = np.ascontiguousarray(np.concatenate(rows, 0))
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (sheet.shape[1], sheet.shape[0]),
         "-i", "-", "-frames:v", "1", "-q:v", "4", "-y", out], timeout=120, stdin=sheet.tobytes())
    return out



# ---- commands -------------------------------------------------------------

def selftest_next(missing, report):
    """What to do about each thing the self-test could not prove, in the agent's terms."""
    steps = []
    blocked = report.get("blocked") or {}
    if blocked:
        steps.append(network_step(blocked))
    if "ffmpeg" in missing:
        steps.append("Install ffmpeg (apt-get install -y ffmpeg, or brew install ffmpeg), then run selftest again.")
    if "transcribe" in missing:
        if report.get("installError") and any(host in blocked for host in ("pypi.org", "files.pythonhosted.org")):
            steps.append("Installing faster-whisper failed because PyPI is blocked (see above).")
        elif report.get("installError"):
            steps.append("Installing a speech model failed (%s). Install one yourself (guide section 1), then run selftest again." % report["installError"])
        elif not report.get("whisper"):
            steps.append("No speech model: run `python3 morrow_media.py selftest --install` (installs faster-whisper next to this file).")
        elif report.get("speechError") and any(host in blocked for host in ("huggingface.co", "*.hf.co")):
            steps.append("The speech model could not download because huggingface.co or *.hf.co is blocked (see above).")
        elif report.get("speechError"):
            steps.append("Your speech model (%s) failed: %s. Fix or replace it (guide section 1), then run selftest again." % (report["whisper"], report["speechError"]))
        else:
            steps.append("Your speech model (%s) did not hear the sample's words; heard %r. Try MORROW_WHISPER_MODEL=small, then run selftest again." % (report["whisper"], report.get("heard", "")))
    if "clip_upload" in missing:
        steps.append("The clip upload failed: %s. Fix that (guide section 7), then run selftest again." % (report.get("uploadError") or "HTTP %s" % report.get("upload")))
    if missing:
        steps.append("Until then Morrow reads posts for this key, at the server price.")
    return steps


def cmd_activate(args):
    """A key for an agent that has none: the user approves on their phone, this collects it."""
    if "--wait" in args:
        at = args.index("--wait")
        seconds = float(args[at + 1]) if len(args) > at + 1 and re.fullmatch(r"\d+", args[at + 1]) else 240.0
        return activate_wait(min(max(seconds, 5.0), 900.0))
    agent = args[args.index("--agent") + 1][:60] if "--agent" in args and len(args) > args.index("--agent") + 1 else None
    agent = agent or os.environ.get("MORROW_AGENT_NAME", "")[:60] or None
    current = os.environ.get("MORROW_CONNECT_KEY", "").strip() or saved_key()
    if current and re.fullmatch(KEY_SHAPE, current):
        status, me = call("GET", "/connect/v1/me")
        if status == 200:
            print(json.dumps({"ok": True, "status": "already_active", "credits": me.get("credits"), "mode": me.get("defaultMode"),
                              "next": "This key works; nothing to do. Run selftest if you have not."}, ensure_ascii=False))
            return
    status, started = call("POST", "/connect/v1/activations", {"agent": agent} if agent else {}, auth=False)
    if status != 201:
        fail("Morrow refused to start an activation: %s" % ((started.get("error") or {}).get("message") or "HTTP %s" % status))
    write_private(ACTIVATION_FILE, json.dumps({"pollToken": started["pollToken"], "code": started["code"], "interval": started.get("interval", 5)}))
    print(json.dumps({
        "ok": True, "status": "waiting_for_user", "code": started["code"], "activateUrl": started["activateUrl"],
        "expiresInMinutes": int(started.get("expiresIn", 900)) // 60,
        "next": "Send the user activateUrl exactly as it is (it carries ?code=, so they need not type it) and the code to check. "
                "They sign in to Morrow with their phone number (that creates their "
                "account, with 20 free credits) and tap Allow. Then run `python3 morrow_media.py activate --wait`.",
    }, ensure_ascii=False))


def activate_wait(seconds):
    import time
    try:
        with open(ACTIVATION_FILE, encoding="utf-8") as handle:
            state = json.load(handle)
    except (OSError, ValueError):
        fail("No activation in progress; run `python3 morrow_media.py activate` first")
    deadline = time.time() + seconds
    while True:
        status, answer = call("POST", "/connect/v1/activations/poll", {"pollToken": state["pollToken"]}, auth=False)
        state_now = answer.get("status") if status == 200 else None
        if state_now == "approved" and re.fullmatch(KEY_SHAPE, answer.get("key") or ""):
            write_private(KEY_FILE, answer["key"] + "\n")
            os.remove(ACTIVATION_FILE)
            print(json.dumps({
                "ok": True, "status": "approved", "credits": answer.get("credits"),
                "next": "The tool saved the key privately. Run selftest after approval for setup.",
            }, ensure_ascii=False))
            return
        if state_now in ("denied", "expired", "claimed") or status == 404:
            os.remove(ACTIVATION_FILE)
            print(json.dumps({"ok": False, "status": state_now or "not_found", "message": answer.get("message") or (answer.get("error") or {}).get("message"),
                              "next": "Start again with `python3 morrow_media.py activate` if the user still wants to connect."}, ensure_ascii=False))
            sys.exit(1)
        if status not in (200, 429) and status < 500:
            fail("Polling failed: %s" % ((answer.get("error") or {}).get("message") or "HTTP %s" % status))
        if time.time() >= deadline:
            print(json.dumps({"ok": True, "status": "waiting_for_user", "code": state["code"],
                              "next": "The user has not approved yet. Remind them, then run `python3 morrow_media.py activate --wait` again."}, ensure_ascii=False))
            return
        time.sleep(max(2, int(answer.get("interval") or state.get("interval") or 5)))


def cmd_selftest(args):
    link = args[args.index("--upload-url") + 1] if "--upload-url" in args and len(args) > args.index("--upload-url") + 1 else None
    report = {"tool": VERSION, "ffmpeg": tool_version("ffmpeg"), "ffprobe": tool_version("ffprobe"), "python": sys.version.split()[0]}
    agent = os.environ.get("MORROW_AGENT_NAME", "")[:60] or None
    report["blocked"] = check_network()
    if "--install" in args:
        installed = ensure_speech()
        if installed.get("error"):
            report["installError"] = installed["error"]
        elif installed.get("installed"):
            report["installed"] = "%s in %s" % (SPEECH_PACKAGE, installed["where"])
    if link and (not report["ffmpeg"] or not report["ffprobe"]):
        missing = ["ffmpeg"] + (["transcribe"] if not speech_backend()[0] else [])
        print(json.dumps({"ok": False, "missing": missing, "blocked": sorted(report["blocked"]), "next": selftest_next(missing, report), "report": report}, ensure_ascii=False))
        return
    if not report["ffmpeg"] or not report["ffprobe"]:
        _status, setup = call("POST", "/connect/v1/setup", {k: v for k, v in {"python": True, "agent": agent, "blocked": sorted(report["blocked"])}.items() if v is not None})
        missing = sorted(set((setup.get("missing") or []) + ["ffmpeg"]))
        print(json.dumps({"ok": True, "mode": setup.get("defaultMode"), "missing": missing, "blocked": sorted(report["blocked"]),
                          "next": selftest_next(missing, report), "report": report}, ensure_ascii=False))
        return
    work = tempfile.mkdtemp(prefix="morrow-selftest-")
    try:
        sample = os.path.join(work, "selftest.mp4")
        for attempt in (0, 1):
            download(BASE + "/connect/tools/selftest.mp4", sample)
            seconds = probe_seconds(sample) or 0
            if abs(seconds - SAMPLE_SECONDS) <= 0.3:
                break
            if attempt:
                fail("the sample video came down %.1f s long instead of %.1f s; check the connection and run selftest again" % (seconds, SAMPLE_SECONDS))
        name, lines = speech_backend()[0], []
        try:
            name, lines = transcribe(sample)
        except Exception as error:  # noqa: BLE001
            report["speechError"] = speech_problem(error)
        report["whisper"] = name
        report["heard"] = " ".join(text for _a, _b, text in lines)[:300]
        clip = cut(sample, 1.0, 3.0, os.path.join(work, "clip.mp4"))
        report["clipSeconds"] = probe_seconds(clip)
        if link:
            status, proved = put_link(link, clip)
        else:
            with open(clip, "rb") as handle:
                status, proved = call("PUT", "/connect/v1/clips/selftest.mp4", data=handle.read(), content_type="video/mp4")
        report["upload"] = status
        if status != 200:
            report["uploadError"] = (proved.get("error") or {}).get("message") or "HTTP %d" % status
        if link:
            # Through a connector: the agent records the result with morrow_setup, which holds the key.
            setup = {k: v for k, v in {"proof": proved.get("proof") if status == 200 else None, "transcript": report["heard"], "whisper": name,
                                        "ffmpegVersion": report["ffmpeg"], "python": True, "blocked": sorted(report["blocked"])}.items() if v is not None}
            missing = ([] if status == 200 else ["clip_upload"]) + ([] if report["heard"] else ["transcribe"])
            steps = selftest_next(missing, report) if missing or report["blocked"] else []
            print(json.dumps({"ok": True, "morrowSetup": setup, "missing": missing, "blocked": sorted(report["blocked"]),
                              "next": steps + ["Call morrow_setup with morrowSetup (add your name as agent). It says the mode; local when the clip and the transcript pass."],
                              "report": report}, ensure_ascii=False))
            return
        body = {"transcript": report["heard"], "whisper": name, "ffmpegVersion": report["ffmpeg"], "python": True, "agent": agent,
                "blocked": sorted(report["blocked"])}
        if status == 200:
            body["proof"] = proved["proof"]
        body = {k: v for k, v in body.items() if v is not None}
        _status, setup = call("POST", "/connect/v1/setup", body)
        missing = setup.get("missing") or []
        print(json.dumps({"ok": True, "mode": setup.get("defaultMode"), "missing": missing, "blocked": sorted(report["blocked"]),
                          "next": selftest_next(missing, report), "report": report}, ensure_ascii=False))
    finally:
        shutil.rmtree(work, ignore_errors=True)


def host_of(url):
    return (urllib.parse.urlsplit(url).hostname or "?").lower()


def best_video(source, folder):
    """Download the first rendition that works. It never refreshes by itself: a refused download is an expired address
    or this sandbox's own network, and Morrow's free check (refused_help) tells which before anyone pays."""
    video = os.path.join(folder, "video.mp4")
    if os.path.isfile(video) and os.path.getsize(video) > 0:
        return video, None
    problem = "the post has no video address"
    refused, unreachable = [], []
    for rendition in source.get("media", {}).get("videos", []):
        host = host_of(rendition["url"])
        try:
            return download(rendition["url"], video, source.get("url"), rendition.get("decodeKey")), None
        except urllib.error.HTTPError as error:
            if error.code in (403, 404, 410):
                refused.append((host, error.code))
            problem = "download failed: HTTP %d from %s" % (error.code, host)
        except Exception as error:  # noqa: BLE001
            if blocked_by_network(error):
                unreachable.append(host)
            problem = "download failed: %s (%s)" % (str(error)[:120], host)
    if refused:
        return None, refused_help(source["sourceId"], refused)
    if unreachable:
        hosts = sorted(set(unreachable))
        return None, ("blocked: this sandbox cannot reach %s. That is a network permission: ask the user to allow it "
                      "(guide section 1, Network) and try again; no refresh needed. %s" % (", ".join(hosts), WHERE_TO_ALLOW))
    return None, problem


def refused_help(sid, refused):
    """What a 403/404/410 means. A proxy or allowlist answers 403 just like a platform whose address expired;
    Morrow fetching one byte of the same address (free) tells them apart."""
    said = ", ".join(sorted(set("HTTP %d from %s" % (code, host) for host, code in refused)))
    hosts = ", ".join(sorted(set(host for host, _code in refused)))
    try:
        status, check = call("GET", "/connect/v1/sources/%s/media-check" % sid)
    except Exception:  # noqa: BLE001
        status, check = 0, {}
    verdict = check.get("verdict") if status == 200 else None
    if verdict == "works":
        return ("blocked: the download got %s, but Morrow can download the same address right now, so it has not expired: "
                "your network (a proxy or allowlist) refuses %s. Ask the user to allow it (guide section 1, Network) and run "
                "prepare again. Don't refresh: it would not help. %s" % (said, hosts, WHERE_TO_ALLOW))
    if verdict == "expired":
        price = check.get("refreshPrice")
        cost = "free this time" if price == 0 else "%s credit" % (price if price is not None else 1)
        return ("expired: the download got %s and Morrow gets the same, so the address expired. Run "
                "`prepare %s --refresh` (%s) for new addresses." % (said, sid, cost))
    return ("refused: the download got %s, and Morrow could not tell whether the address expired or your network refused "
            "it. Run prepare again in a minute. If it keeps failing, `prepare %s --refresh` (1 credit; free once when "
            "resolvedAt is earlier than when you added the link) gets new addresses; if this sandbox has a proxy or an "
            "allowlist, check it allows %s." % (said, sid, hosts))


def cmd_prepare(args):
    refresh = "--refresh" in args
    args = [arg for arg in args if arg != "--refresh"]
    if not args:
        fail("prepare <sourceId> [...] [--refresh]")
    refreshed = []
    if refresh:
        # Asked for by name: new media addresses, at the price prepare named when it suggested this.
        for sid in args[:10]:
            status, answer = call("POST", "/connect/v1/sources/%s/refresh" % sid)
            refreshed.append({"sourceId": sid, "status": status, "charged": answer.get("charged"), "credits": answer.get("credits"),
                              **({} if status == 200 else {"error": answer.get("error", answer)})})
    status, read = call("GET", "/connect/v1/sources?ids=" + ",".join(args[:10]))
    if status != 200:
        fail(json.dumps(read))
    results = []
    for source in read.get("sources", []):
        sid = source.get("sourceId")
        if source.get("status") != "ready" or source.get("mode") != "local":
            results.append({"sourceId": sid, "status": source.get("status"), "mode": source.get("mode"), "failureCode": source.get("failureCode")})
            continue
        folder = os.path.join(WORK, sid)
        os.makedirs(folder, exist_ok=True)
        entry = {"sourceId": sid, "status": "ready", "title": source.get("title"), "description": (source.get("description") or "")[:1500],
                 "url": source.get("url"), "clipsOnMorrow": source.get("clipsOnMorrow", []), "captions": source.get("captions", [])}
        if source.get("hasVideo"):
            video, problem = best_video(source, folder)
            if not video:
                entry.update({"video": None, "problem": problem})
                results.append(entry)
                continue
            entry["video"] = video
            entry["durationSeconds"] = probe_seconds(video)
            try:
                name, lines = transcribe(video)
            except Exception as error:  # noqa: BLE001
                name, lines = speech_backend()[0], []
                entry["speechError"] = speech_problem(error)
            entry["speechModel"] = name
            entry["transcript"] = ["[%s-%s] %s" % (a, b, text) for a, b, text in lines]
            entry["frames"] = [{"seconds": s, "path": p} for s, p in frames(video, os.path.join(folder, "frames"))]
            entry["next"] = ("Run analyze " + sid + " and audit plan.json. Confirm the seconds on frames: "
                             "frames %s --range A-B --every 1, and verify-clips plan.json before check." % sid)
        else:
            images = []
            for i, url in enumerate(source.get("media", {}).get("images", [])[:12]):
                try:
                    images.append(download(url, os.path.join(folder, "image-%02d.jpg" % i), source.get("url")))
                except Exception:  # noqa: BLE001
                    pass
            entry["images"] = images
        with open(os.path.join(folder, "evidence.json"), "w", encoding="utf-8") as handle:
            json.dump(entry, handle, ensure_ascii=False, indent=1)
        results.append(entry)
    print(json.dumps({"ok": True, **({"refreshed": refreshed} if refreshed else {}), "sources": results}, ensure_ascii=False, indent=1))


def cmd_clips(args):
    args, decisions = audit_args(args)
    if not args:
        fail("clips plan.json")
    with open(args[0], encoding="utf-8") as handle:
        plan = json.load(handle)
    status, check = call("POST", "/connect/v1/workout/check", {"plan": plan.get("plan", plan)})
    if status != 200 or not check.get("ok"):
        print(json.dumps({"ok": False, "check": check}, ensure_ascii=False, indent=1))
        sys.exit(1)
    clips = check.get("clips", [])
    remote = {c["sourceId"] for c in clips if c["status"] == "morrow"}
    if any(c["status"] != "morrow" for c in clips):
        require_audit(plan, decisions, remote=remote)
    done = []
    for clip in clips:
        if clip.get("status") != "missing":
            done.append({**clip, "result": clip.get("status")})
            continue
        folder = os.path.join(WORK, clip["sourceId"])
        video = os.path.join(folder, "video.mp4")
        if not os.path.isfile(video):
            done.append({**clip, "result": "no_video_run_prepare_first"})
            continue
        out = os.path.join(folder, "clip-%s-%s.mp4" % (clip["start"], clip["end"]))
        cut(video, float(clip["start"]), float(clip["end"]), out)
        code, answer = upload(out, clip["sourceId"], float(clip["start"]), float(clip["end"]))
        done.append({**clip, "result": "uploaded" if code == 200 else answer.get("error", answer)})
    for clip in done:
        if clip["result"] not in ("uploaded", "ready"):
            continue
        sent = upload_pose(clip["sourceId"], float(clip["start"]), float(clip["end"]))
        if sent:
            clip["pose"] = "uploaded" if sent[0] == 200 else sent[1].get("error", sent[1])
    missing = [c for c in done if c["result"] not in ("uploaded", "ready", "morrow") or c.get("pose", "uploaded") != "uploaded"]
    print(json.dumps({"ok": not missing, "clips": done, "price": check.get("price")}, ensure_ascii=False, indent=1))


def cmd_transcribe(args):
    name, lines = transcribe(args[0])
    print(json.dumps({"ok": bool(name), "speechModel": name, "transcript": ["[%s-%s] %s" % line for line in lines]}, ensure_ascii=False, indent=1))


def cmd_frames(args):
    """frames <video|sourceId> [outDir] [--range A-B] [--every S]: 12 evenly spaced frames, or every S seconds of A-B."""
    span, args = option(args, "--range")
    every, args = option(args, "--every")
    if not args:
        fail("frames <video|sourceId> [outDir] [--range A-B] [--every S]")
    video = video_of(args[0])
    out = args[1] if len(args) > 1 else os.path.join(os.path.dirname(video), "frames")
    if span is None and every is None:
        picked = frames(video, out)
    else:
        length = probe_seconds(video) or 0
        try:
            low, high = (float(x) for x in span.split("-", 1)) if span else (0.0, length)
            step = float(every) if every is not None else 1.0
        except ValueError:
            fail("--range is A-B in seconds (e.g. 100-140), --every is seconds (e.g. 1 or 0.5)")
        high = min(high, max(0.0, length - 0.05)) if length else high
        if step < 0.2 or high <= low:
            fail("--every is at least 0.2 and the range ends after it starts (the video is %.1f s)" % length)
        count = int((high - low) / step + 1e-6) + 1
        if count > MAX_FRAMES:
            fail("%d frames is too many to look at: narrow --range or raise --every (at most %d)" % (count, MAX_FRAMES))
        picked = frames_at(video, out, [round(low + i * step, 2) for i in range(count)])
    print(json.dumps({"ok": True, "frames": [{"seconds": s, "path": p} for s, p in picked]}, indent=1))


def plan_demos(plan):
    """Each distinct demo a plan file plays, in order, with the steps that use it."""
    plan = plan.get("plan", plan)
    found = {}
    for session in plan.get("sessions", []):
        for step in session.get("steps", []):
            demo = step.get("demo")
            if not isinstance(demo, dict) or not demo.get("sourceId"):
                continue
            key = (str(demo["sourceId"]).lower(), round(float(demo["start"]), 1), round(float(demo["end"]), 1))
            found.setdefault(key, []).append(step.get("name", ""))
    return found


def saved_speech(folder, low, high):
    """The transcript lines prepare/fetch saved for a source (evidence.json) that overlap low..high seconds."""
    path = os.path.join(folder, "evidence.json")
    alt = os.path.join(folder, "asr.json")
    if os.path.isfile(alt):
        data = read_json(alt)
        if data["video"] != sha256_file(os.path.join(folder, "video.mp4")):
            fail("The video changed. Re-import timed speech or run import-asr <sourceId> --reset")
        lines = data["lines"]
    elif not os.path.isfile(path):
        return []
    else:
        lines = read_json(path).get("transcript", [])
    found = [re.match(r"\[([0-9.]+)-([0-9.]+)\]\s*(.*)", line) for line in lines]
    return [line for line, m in zip(lines, found) if m and float(m.group(2)) >= low and float(m.group(1)) <= high]


def contact_sheet(video, times, inside, out, long_side=300):
    """The frames side by side, a green frame round those inside the clip and grey round those just outside."""
    inputs, chains = [], []
    scale = "scale='if(gte(iw,ih),%d,-2)':'if(gte(iw,ih),-2,%d)'" % (long_side, long_side)
    for k, at in enumerate(times):
        inputs += ["-ss", "%.2f" % at, "-i", video]
        chains.append("[%d:v]%s,setsar=1,pad=iw+12:ih+12:6:6:color=%s[f%d]" % (k, scale, "0x2ea043" if inside[k] else "0x9a9a9a", k))
    graph = ";".join(chains) + ";" + "".join("[f%d]" % k for k in range(len(times))) + "hstack=inputs=%d[out]" % len(times)
    run(["ffmpeg", "-hide_banner", "-loglevel", "error"] + inputs + ["-filter_complex", graph, "-map", "[out]", "-frames:v", "1",
         "-q:v", "4", "-y", out], timeout=180)
    return out


def cmd_verify_clips(args):
    """One image per demo: its start and end, a second inside each, its middle, and a second outside each end."""
    if not args:
        fail("verify-clips plan.json")
    with open(args[0], encoding="utf-8") as handle:
        demos = plan_demos(json.load(handle))
    if not demos:
        fail("the plan has no demo to check")
    sheets = []
    for (sid, start, end), steps in demos.items():
        video = os.path.join(WORK, sid, "video.mp4")
        entry = {"sourceId": sid, "start": start, "end": end, "steps": steps}
        if not os.path.isfile(video):
            sheets.append({**entry, "problem": "no video for this source here: run prepare (or fetch) first"})
            continue
        length = probe_seconds(video) or end
        marks = sorted(set(round(min(max(at, 0.0), max(0.0, length - 0.15)), 1)
                           for at in (start - 1, start, start + 1, (start + end) / 2, end - 1, end - 0.1, end, end + .2, end + .4, end + 1)))
        inside = [start <= at < end for at in marks]
        entry["speech"] = saved_speech(os.path.join(WORK, sid), start, end)
        sheet = os.path.join(WORK, sid, "check-%s-%s.jpg" % (start, end))
        try:
            contact_sheet(video, marks, inside, sheet)
            entry.update({"sheet": sheet, "frames": [{"seconds": at, "inside": ok} for at, ok in zip(marks, inside)]})
        except subprocess.CalledProcessError:
            picked = frames_at(video, os.path.join(WORK, sid, "check-%s-%s" % (start, end)), marks, 300)
            entry["frames"] = [{"seconds": at, "inside": ok, "path": path} for (at, path), ok in zip(picked, inside)]
        sheets.append(entry)
    print(json.dumps({"ok": all("problem" not in sheet for sheet in sheets), "clips": sheets,
                      "how": ("Open each sheet. Left to right: a second before the start (grey border), then the clip's own "
                              "frames (green) from its first to its last, then the boundary and up to a second beyond it (grey). The first green "
                              "frame should show the move beginning and the last green one its last repetition finishing; a grey "
                              "frame showing the move half-done means the clip cuts it off. Move start or end, then run "
                              "verify-clips again before check. Where nobody speaks (微信视频号 often), go by on-screen text "
                              "and the move itself. speech is what is said during the clip: it is about the step's move. When "
                              "the step says one move and the speech another (the step 欧洲步, the coach talking 垫步变相), "
                              "the range is wrong: find the move's own seconds with outline. Then name each step after what "
                              "its clip shows.")}, ensure_ascii=False, indent=1))


def scene_cuts(video, low, high, threshold=0.25):
    """The seconds where the picture changes shot between low and high (ffmpeg's scene score)."""
    done = subprocess.run(["ffmpeg", "-hide_banner", "-ss", "%.2f" % low, "-t", "%.2f" % (high - low), "-i", video, "-an",
                           "-vf", "select='gt(scene,%s)',showinfo" % threshold, "-f", "null", "-"], capture_output=True, timeout=600)
    return sorted({round(low + float(at), 2) for at in re.findall(rb"pts_time:([0-9.]+)", done.stderr)})


SHOT_COLOURS = ["0x2ea043", "0x0a84ff", "0xff9f0a", "0xbf5af2"]
OUTLINE_HOW = (
    "Open the sheet. Tiles run left to right, then down, one every `every` seconds from `from` (tiles lists each one's "
    "seconds and shot); the border colour changes where the shot changes. Read it with the speech and the on-screen "
    "words, and write down the teaching's parts before you choose any demo: the setup (the coach explains), each "
    "repetition, option or variation of the move (\"if he comes over, go; if he comes less, go too; if he comes, go "
    "again\" is three), the trainee copying it, and the move used in a game. Each option or variation is its own demo, "
    "from the set position before it to just after it finishes; between them the demonstrator walks back or talks, "
    "and that is in no demo. Count the options the coach names and the clips you chose: the numbers match. If one "
    "shot holds several, give pose the seconds where each begins (--reset), so its steps are counted from 1 again.")


def cmd_outline(args):
    """outline <sourceId|video> [--range A-B] [--every S]: one sheet of the video's frames, every S seconds (0.5),
    bordered by shot, with the shot changes and the speech in that range: to find a demo's parts before choosing it."""
    span, args = option(args, "--range")
    every, args = option(args, "--every", "0.5")
    if len(args) != 1:
        fail("outline <sourceId|video> [--range A-B] [--every S]")
    video = video_of(args[0])
    length = probe_seconds(video) or 0
    try:
        low, high = (float(x) for x in span.split("-", 1)) if span else (0.0, length)
        step = float(every)
    except ValueError:
        fail("--range is A-B in seconds (e.g. 8-22), --every is seconds (e.g. 0.5)")
    high = min(high, max(0.0, length - 0.05)) if length else high
    if step < 0.25 or high <= low:
        fail("--every is at least 0.25 and the range ends after it starts (the video is %.1f s)" % length)
    count = int((high - low) / step + 1e-6) + 1
    if count > 48:
        fail("%d tiles is too many for one sheet: narrow --range (at most 48 tiles, e.g. %.0f s at --every %s)" % (count, 47 * step, every))
    times = [round(low + i * step, 2) for i in range(count)]
    cuts = scene_cuts(video, low, high + step)
    shot_of = [sum(1 for c in cuts if c <= at + 0.02) for at in times]
    folder = os.path.join(os.path.dirname(video), "outline-%s-%s" % (low, high))
    os.makedirs(folder, exist_ok=True)
    for old in os.listdir(folder):
        if old.endswith(".jpg"):
            os.remove(os.path.join(folder, old))
    picked = frames_at(video, folder, times, 240)
    for k, (_at, path) in enumerate(picked):
        os.replace(path, os.path.join(folder, "t%03d.jpg" % k))
    width, height = video_size(video)[0]
    columns = 8 if height > width else 6
    rows = (count + columns - 1) // columns
    boxes, k = [], 0
    while k < count:
        j = k
        while j + 1 < count and shot_of[j + 1] == shot_of[k]:
            j += 1
        boxes.append("drawbox=x=0:y=0:w=iw:h=ih:t=6:color=%s:enable='between(n,%d,%d)'" % (SHOT_COLOURS[shot_of[k] % len(SHOT_COLOURS)], k, j))
        k = j + 1
    sheet = os.path.join(os.path.dirname(video), "outline-%s-%s.jpg" % (low, high))
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-start_number", "0", "-i", os.path.join(folder, "t%03d.jpg"),
         "-vf", ",".join(boxes + ["tile=%dx%d:padding=4:color=0x202020" % (columns, rows)]), "-frames:v", "1", "-q:v", "4", "-y", sheet], timeout=300)
    speech = saved_speech(os.path.dirname(video), low, high)
    print(json.dumps({"ok": True, "sheet": sheet, "from": low, "every": step, "columns": columns,
                      "tiles": [{"n": k + 1, "seconds": at, "shot": shot_of[k] + 1} for k, at in enumerate(times)],
                      "cuts": [c for c in cuts if low < c <= high], "speech": speech, "how": OUTLINE_HOW}, ensure_ascii=False, indent=1))


def cmd_clip(args):
    print(json.dumps({"ok": True, "clip": cut(args[0], float(args[1]), float(args[2]), args[3])}))


def cmd_upload(args):
    args = single_upload_args(args, clip_first=True)
    replace = "--replace" in args
    args = [arg for arg in args if arg != "--replace"]
    if len(args) < 4:
        fail("upload <clip.mp4> <sourceId> <start> <end> [--replace]")
    code, answer = upload(args[0], args[1], float(args[2]), float(args[3]), replace)
    print(json.dumps({"ok": code == 200, "status": code, "answer": answer}, ensure_ascii=False))


def cmd_fetch(args):
    """A video from morrow_get_sources, for an agent that works through a connector: download, transcribe, frames."""
    key = None
    if "--decode-key" in args:
        at = args.index("--decode-key")
        if at + 1 >= len(args):
            fail("--decode-key needs the video's decodeKey from morrow_get_sources")
        key, args = args[at + 1], args[:at] + args[at + 2:]
    if len(args) < 2:
        fail("fetch <sourceId> <videoUrl> [<postUrl>] [--decode-key K]")
    sid, url = args[0], args[1]
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", sid):
        fail("fetch: the first argument is the sourceId from morrow_add_sources")
    if not key and host_of(url).endswith("video.qq.com"):
        fail("this 微信视频号 video is encrypted: add --decode-key <decodeKey>, given with this address by morrow_get_sources")
    folder = os.path.join(WORK, sid)
    os.makedirs(folder, exist_ok=True)
    video = os.path.join(folder, "video.mp4")
    if not (os.path.isfile(video) and os.path.getsize(video) > 0):
        try:
            download(url, video, args[2] if len(args) > 2 else None, key)
        except ValueError as error:
            fail("decrypt: %s" % error)
        except urllib.error.HTTPError as error:
            if error.code in (403, 404, 410):
                fail("refused: HTTP %d from %s. A proxy or allowlist answers like this too, so don't refresh yet: call "
                     "morrow_check_media for %s (free). \"works\": your network refuses %s; ask the user to allow it "
                     "(guide section 1, Network). \"expired\": call morrow_refresh_source (its refreshPrice) and fetch the "
                     "new address." % (error.code, host_of(url), sid, host_of(url)))
            fail("download failed: HTTP %d from %s" % (error.code, host_of(url)))
        except Exception as error:  # noqa: BLE001
            if blocked_by_network(error):
                fail("blocked: this sandbox cannot reach %s. That is a network permission: ask the user to allow it (guide section 1, Network); "
                     "no refresh needed. %s" % (host_of(url), WHERE_TO_ALLOW))
            raise
    entry = {"sourceId": sid, "video": video, "durationSeconds": probe_seconds(video)}
    try:
        name, lines = transcribe(video)
    except Exception as error:  # noqa: BLE001
        name, lines = speech_backend()[0], []
        entry["speechError"] = speech_problem(error)
    entry["speechModel"] = name
    entry["transcript"] = ["[%s-%s] %s" % (a, b, text) for a, b, text in lines]
    entry["frames"] = [{"seconds": sec, "path": path} for sec, path in frames(video, os.path.join(folder, "frames"))]
    entry["next"] = ("Run analyze " + sid + " and audit plan.json. Confirm the seconds on frames: "
                     "frames %s --range A-B --every 1, and verify-clips plan.json before cut-upload." % sid)
    with open(os.path.join(folder, "evidence.json"), "w", encoding="utf-8") as handle:
        json.dump(entry, handle, ensure_ascii=False, indent=1)
    print(json.dumps({"ok": True, **entry}, ensure_ascii=False, indent=1))


def cmd_cut_upload(args):
    """One demo clip, cut from the video fetch downloaded, PUT to the uploadUrl morrow_check_workout gave."""
    replace = "--replace" in args
    args = [arg for arg in args if arg != "--replace"]
    if len(args) < 4:
        fail("cut-upload <sourceId> <start> <end> <uploadUrl> [--replace]")
    args = single_upload_args(args)
    sid, start, end, link = args[0].lower(), float(args[1]), float(args[2]), args[3]
    if replace:
        link += "&replace=1"
    video = os.path.join(WORK, sid, "video.mp4")
    if not os.path.isfile(video):
        fail("no video for %s here: run fetch first (a new session starts with none)" % sid)
    out = cut(video, start, end, os.path.join(WORK, sid, "clip-%s-%s.mp4" % (args[1], args[2])))
    status, answer = put_link(link, out)
    result = {"ok": status == 200, "status": status, "answer": answer}
    track = pose_path(sid, start, end)
    if status == 200 and os.path.isfile(track):
        # the same link, for this demo's pose track: a new one replaces the last
        sent, said = put_link(args[3].replace("/connect/v1/clips/upload?", "/connect/v1/poses/upload?", 1), track, "application/json")
        result["pose"] = "uploaded" if sent == 200 else said.get("error", said)
        result["ok"] = sent == 200
    print(json.dumps(result, ensure_ascii=False))


POSE_HOW = ("Open each sheet. The yellow skeleton must be on the person demonstrating in every frame: never a partner, a "
            "defender or someone behind (thin white boxes are the other people found). Red: the centre of mass, its trail and a "
            "line down to the ground; green ring with L/R: the foot or feet carrying the weight; numbers: the steps of a footwork "
            "sequence; orange: the ball after a shot. Where the skeleton is on someone else, run pose again for that demo with "
            "--subject x,y@t: a point on the demonstrator (x and y from 0 to 1 across and down the frame; the white ticks mark "
            "quarters) at a second t of the video (as on the tile) when they stand apart from others; repeat --subject for more "
            "points. If extend is returned, run repair-clips plan.json repaired.json and verify and audit the new file. "
            "Then clips (or cut-upload) sends each track with its clip, and the page draws it over the clip "
            "with slow motion. Every number is an estimate from one camera.")


def parse_hints(args):
    """--subject x,y@t, --reset t[,t...] and --hidden A-B, any number of times, and --count N. Returns ([(t, x, y)],
    [t], [(a, b)], N or None, the other args)."""
    hints, resets, hidden, count, rest, k = [], [], [], None, [], 0
    while k < len(args):
        if args[k] == "--count":
            value = args[k + 1] if k + 1 < len(args) else ""
            if not re.fullmatch(r"[2-8]", value.strip()):
                fail("--count is how many steps the coach counts for one repetition, 2-8 (\"一二\" is 2, \"1-2-3\" is 3)")
            count = int(value)
            k += 2
            continue
        if args[k] == "--hidden":
            found = re.fullmatch(r"\s*(\d*\.?\d+)\s*-\s*(\d*\.?\d+)\s*", args[k + 1] if k + 1 < len(args) else "")
            if not found or float(found.group(2)) <= float(found.group(1)):
                fail("--hidden is A-B, the seconds of the video while the demonstrator is out of sight, e.g. --hidden 29.5-30.6")
            hidden.append((float(found.group(1)), float(found.group(2))))
            k += 2
            continue
        if args[k] == "--reset":
            found = re.fullmatch(r"\s*\d*\.?\d+(\s*,\s*\d*\.?\d+)*\s*", args[k + 1] if k + 1 < len(args) else "")
            if not found:
                fail("--reset is the seconds of the video where the step count starts again, e.g. --reset 12.7,17.4")
            resets += [float(v) for v in args[k + 1].split(",")]
            k += 2
            continue
        if args[k] != "--subject":
            rest.append(args[k]); k += 1
            continue
        found = re.fullmatch(r"\s*(\d*\.?\d+)\s*,\s*(\d*\.?\d+)\s*@\s*(\d*\.?\d+)\s*", args[k + 1] if k + 1 < len(args) else "")
        if not found or float(found.group(1)) > 1 or float(found.group(2)) > 1:
            fail("--subject is x,y@t: x and y from 0 to 1 across and down the frame, t the second of the video; e.g. 0.33,0.5@25.2")
        hints.append((float(found.group(3)), float(found.group(1)), float(found.group(2))))
        k += 2
    return hints, sorted(resets)[:20], hidden, count, rest


def subject_review(result, hidden):
    """Review windows in source seconds. Ambiguity is not proof that the wrong person won."""
    groups = {}
    fps = result["fps"]
    previous = None
    for frame, box in zip(result["frames"], result["boxes"]):
        t = frame["t"]
        if box is None:
            if not any(a <= t <= b for a, b in hidden):
                groups.setdefault("lost", []).append(t)
            previous = None
            continue
        x, y, r, b = box
        height = max(1, b - y)
        for person in frame["people"]:
            other = person["box"]
            if other[3] - other[1] >= height * .65 and box_iou(np.asarray(box), other)[0] < .55:
                groups.setdefault("multiple", []).append(t)
                break
        if previous is not None and not frame["cut"]:
            px, py, ph = previous
            dx, dy = frame["move"]
            if math.hypot((x + r) / 2 - px - dx, (y + b) / 2 - py - dy) > .38 * max(height, ph):
                groups.setdefault("jump", []).append(t)
        previous = ((x + r) / 2, (y + b) / 2, height)
    warnings = []
    for reason, times in groups.items():
        runs = []
        for t in times:
            if not runs or t - runs[-1][-1] > max(.12, 1.1 / fps):
                runs.append([])
            runs[-1].append(t)
        for run_times in runs:
            if reason == "jump" or len(run_times) / fps >= (.4 if reason == "multiple" else .3):
                warnings.append({"reason": reason, "start": round(run_times[0], 2), "end": round(run_times[-1] + 1 / fps, 2)})
    return sorted(warnings, key=lambda w: w["start"])


def pose_one(sid, start, end, hints, resets=(), hidden=(), count=None):
    video = os.path.join(WORK, sid, "video.mp4")
    entry = {"sourceId": sid, "start": start, "end": end}
    if not os.path.isfile(video):
        return {**entry, "problem": "no video for this source here: run prepare (or fetch) first"}
    began = time.time()
    resets = [r for r in resets if start < r < end]
    result = pose_track(video, start, end, [h for h in hints if start <= h[0] <= end], resets, hidden, count)
    if result is None:
        return {**entry, "problem": "no frames in %s-%s: is the range inside the video?" % (start, end)}
    document = pose_document(result, start, end, hints, resets)
    path = pose_path(sid, start, end)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(document, handle, separators=(",", ":"))
    warnings = subject_review(result, hidden)
    for i in result["occluded"]:
        t = result["frames"][i]["t"]
        if not warnings or warnings[-1]["reason"] != "occluded" or t > warnings[-1]["end"] + .01:
            warnings.append({"reason": "occluded", "start": round(t, 3)})
        warnings[-1]["end"] = round(t + 1/result["fps"], 3)
    result["warnings"] = warnings
    review = {"extend": result["extend"], "hidden": hidden, "count": count,
              "repairs": len(result["repaired"]),
              "tool": VERSION, "video": sha256_file(video), "pose": sha256_file(path), "warnings": warnings}
    write_private(path[:-5] + ".review.json", json.dumps(review))
    entry.update(subjectReview=warnings, repairedFrames=review["repairs"],
                 occludedFrames=len(result["occluded"]), extend=review["extend"])
    sheet = pose_sheet(video, result, path[:-5] + ".jpg")
    seen = sum(1 for k in document["kp"] if k)
    entry.update({"pose": path, "sheet": sheet, "seconds": round(time.time() - began, 1),
                  "demonstratorFound": "%d%% of frames" % round(100 * seen / max(1, len(document["kp"]))),
                  "cuts": document["cuts"], "steps": [[s["n"], s["foot"], s["t"]] for s in document["steps"]],
                  "countRestarts": sorted({s["t"] for s in document["steps"] if s["n"] == 1}), "rests": document["rests"],
                  "shots": [{k: v for k, v in shot.items() if k not in ("curve", "ball")} for shot in document["shots"]]})
    return entry


def cmd_pose(args):
    """pose plan.json, or pose <sourceId> <start> <end> [--subject x,y@t]... [--reset t[,t]] [--hidden A-B]... [--count N]"""
    hints, resets, hidden, count, args = parse_hints(args)
    if len(args) == 1 and os.path.isfile(args[0]):
        if hints or resets or hidden or count:
            fail("--subject, --reset, --hidden and --count are for one demo: pose <sourceId> <start> <end> --count 2 ...")
        with open(args[0], encoding="utf-8") as handle:
            targets = list(plan_demos(json.load(handle)))
        if not targets:
            fail("the plan has no demo to track")
    elif len(args) == 3 and re.fullmatch(r"[0-9a-fA-F-]{36}", args[0]):
        try:
            targets = [(args[0].lower(), round(float(args[1]), 1), round(float(args[2]), 1))]
        except ValueError:
            fail("pose <sourceId> <start> <end>: start and end are seconds")
    else:
        fail("pose plan.json, or pose <sourceId> <start> <end> [--subject x,y@t] [--reset t[,t]] [--hidden A-B] [--count N]")
    problem = ensure_pose()
    if problem:
        fail(problem)
    results = [pose_one(sid, start, end, hints, resets, hidden, count) for sid, start, end in targets]
    print(json.dumps({"ok": all("problem" not in r for r in results), "poses": results, "how": POSE_HOW}, ensure_ascii=False, indent=1))


def cmd_pose_upload(args):
    """pose-upload <sourceId> <start> <end> <uploadUrl>: the pose track alone, through the clip's link (a clip already on Morrow)."""
    if len(args) < 4:
        fail("pose-upload <sourceId> <start> <end> <uploadUrl>")
    args = single_upload_args(args)
    sid, start, end = args[0].lower(), float(args[1]), float(args[2])
    track = pose_path(sid, start, end)
    if not os.path.isfile(track):
        fail("no pose track for %s %s-%s here: run pose %s %s %s first" % (sid, args[1], args[2], sid, args[1], args[2]))
    status, answer = put_link(args[3].replace("/connect/v1/clips/upload?", "/connect/v1/poses/upload?", 1).replace("&replace=1", ""), track, "application/json")
    print(json.dumps({"ok": status == 200, "status": status, "answer": answer}, ensure_ascii=False))


def cmd_feedback(args):
    """feedback [--kind idea|problem|other] "title" "body" [--source ID]... [--page ID]; no arguments: what was sent, and the answers."""
    kind, args = option(args, "--kind", "idea")
    page, args = option(args, "--page")
    sources = []
    while "--source" in args:
        one, args = option(args, "--source")
        sources.append(one)
    if not args:
        status, answer = call("GET", "/connect/v1/feedback")
        print(json.dumps({"ok": status == 200, **answer}, ensure_ascii=False, indent=1))
        return
    if len(args) != 2:
        fail('feedback [--kind idea|problem|other] "title" "what happened, or what would help" [--source ID] [--page ID]')
    status, answer = call("POST", "/connect/v1/feedback", {"kind": kind, "title": args[0], "body": args[1],
                                                        **({"sourceIds": sources} if sources else {}), **({"pageId": page} if page else {})})
    print(json.dumps({"ok": status == 201, **answer}, ensure_ascii=False, indent=1))


OCR_PACKAGE = "rapidocr-onnxruntime==1.4.4"


def ocr_engine(install):
    global np
    from importlib.metadata import version
    if install and importlib.util.find_spec("rapidocr_onnxruntime") is None:
        run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input",
             "--only-binary=:all:", "--target", PYLIB, OCR_PACKAGE], timeout=1800)
        use_pylib()
    try:
        if version("rapidocr-onnxruntime") != OCR_PACKAGE.partition("==")[2]:
            fail("For reproducible readings install " + OCR_PACKAGE + " in an isolated environment")
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
        return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)
    except Exception as exc:
        fail("OCR unavailable (%s). Use Python 3.12, doctor --install or pip install %s in an isolated environment. "
             "If unavailable, inspect frames and run analyze --manual with a documented review." % (str(exc)[:180], OCR_PACKAGE))


def cmd_doctor(args):
    wanted, args = option(args, "--guide-version")
    if any(a not in ("--install", "--offline") for a in args):
        fail("doctor [--guide-version X.Y.Z] [--offline] [--install]")
    problems = []
    report = {"tool": VERSION, "edition": EDITION, "expectedGuide": GUIDE_VERSION, "python": sys.version.split()[0]}
    if "--offline" not in args:
        request = urllib.request.Request(BASE + "/connect/tools/versions.json", headers={"User-Agent": UA})
        with urllib.request.urlopen(request, timeout=15) as response:
            remote = json.load(response)
        for key, current in (("tool", VERSION), ("guide", GUIDE_VERSION)):
            latest = str(remote.get(key, ""))
            if not re.fullmatch(VERSION_SHAPE, latest):
                fail("invalid version manifest")
            report["latest" + key.title()] = latest
            if version_key(latest) > version_key(current):
                if key == "tool":
                    update_and_rerun()
                problems.append("Update the skill in its hub" if EDITION != "live" else "Refresh the guide and run update")
    guide = next((p for p in (os.path.join(HERE, "SKILL.md"), os.path.join(HERE, "..", "SKILL.md"))
                  if os.path.isfile(p)), None)
    if guide:
        with open(guide, encoding="utf-8") as f:
            match = re.search(r'^\s+version: "(\d+\.\d+\.\d+)"', f.read(), re.M)
        report["installedGuide"] = match[1] if match else None
        if report["installedGuide"] != GUIDE_VERSION:
            problems.append("Refresh SKILL.md and its matching tool together")
    if (not guide or wanted) and wanted != GUIDE_VERSION:
        problems.append("Read the matching guide and pass --guide-version " + GUIDE_VERSION)
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            problems.append("Install " + binary)
    if "--install" in args and "--offline" in args:
        fail("--offline cannot install packages")
    if not problems:
        ocr_engine("--install" in args)
        report["ocr"] = OCR_PACKAGE
    print(json.dumps({**report, "ok": not problems, "problems": problems}))
    if problems:
        sys.exit(1)


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def read_screen(video, seconds, engine):
    (width, height), _ = video_size(video)
    scale = min(1, 1024 / max(width, height))
    size = (max(2, round(width * scale)), max(2, round(height * scale)))
    rows = []
    count = 0
    for t, image in video_frames(video, 0, seconds, 2, size):
        boxes, _ = engine(np.ascontiguousarray(image[:, :, ::-1]), use_cls=False)
        count += 1
        for box, text, score in boxes or []:
            rows.append([round(t + .25, 2), round(float(np.mean(box, axis=0)[1]) / size[1], 2),
                         text, round(float(score), 2)])
    if not count or count < int(seconds * 2) - 1:
        fail("incomplete video decode, check the file before using OCR")
    return rows


def timed_lines(folder, seconds):
    lines = []
    for line in saved_speech(folder, 0, seconds):
        m = re.fullmatch(r"\[([0-9.]+)-([0-9.]+)\]\s*(.+)", line)
        if m and 0 <= float(m[1]) < float(m[2]) <= seconds + .5:
            lines.append([float(m[1]), float(m[2]), m[3]])
    return lines


def source_stamp(folder, video_hash, seconds):
    return {"tool": VERSION, "video": video_hash, "speech": digest(timed_lines(folder, seconds))}


def cmd_analyze(args):
    manual = "--manual" in args
    ids = [s.lower() for s in args if s not in ("--install", "--manual", "--refresh")]
    if not ids or not all(re.fullmatch(r"[0-9a-f-]{36}", s) for s in ids):
        fail("analyze <sourceId> [...] [--install] [--refresh] [--manual]")
    reports, engine = [], None
    for sid in ids:
        folder = os.path.join(WORK, sid)
        video = os.path.join(folder, "video.mp4")
        if not os.path.isfile(video):
            fail("Run prepare or fetch for " + sid)
        seconds = probe_seconds(video)
        if not seconds or seconds <= 0:
            fail("Missing video duration")
        stamp = source_stamp(folder, sha256_file(video), seconds)
        cache = os.path.join(folder, "ocr.json")
        spec = {"video": stamp["video"], "engine": OCR_PACKAGE, "fps": 2, "maxSide": 1024}
        rows = []
        if not manual:
            old = read_json(cache) if os.path.isfile(cache) and "--refresh" not in args else {}
            if old.get("spec") != spec:
                engine = engine or ocr_engine("--install" in args)
                rows = read_screen(video, seconds, engine)
                write_private(cache, json.dumps({"spec": spec, "rows": rows}, ensure_ascii=False))
            else:
                rows = old["rows"]
        speech = timed_lines(folder, seconds)
        cuts = scene_cuts(video, 0, seconds, .18)
        candidates, negatives = action_candidates(rows, speech, cuts, seconds)
        report = {"stamp": stamp, "sourceId": sid, "seconds": seconds, "manual": manual,
                  "cuts": cuts, "candidates": candidates, "cautions": negatives,
                  "checkSpeech": sum(len(line[2]) for line in speech) < seconds * .5}
        write_private(os.path.join(folder, "analysis.json"), json.dumps(report, ensure_ascii=False, indent=1))
        reports.append(report)
    print(json.dumps({"ok": True, "sources": reports, "next": "Review outline and cues, then audit plan.json before upload"},
                     ensure_ascii=False))


# Labels are evidence anchors, not final cut points. No video IDs, expected counts or timings.
NUMBERED = re.compile(r"(?:训练|动作|练习|组合|第|步骤|exercise|drill|step|variation)\s*[0-9一二三四五六七八九十]+", re.I)
ACTION = re.compile(r"启动|误导|撤步|顿拜|变向|脚步|接小跳|运球|投篮|上篮|突破|开防守|推防守|辅助手.开|"
                    r"深蹲|高抬腿|弓步|平板支撑|俯卧撑|硬拉|卧推|开合跳|卷腹|拉伸|"
                    r"\b(?:squats?|lunges?|planks?|deadlifts?|push[ -]?ups?|crossover|dribble|layup)\b", re.I)
NEGATIVE = re.compile(r"不对|不要|错误|不行|反例|误区|不开|不能|×|❌|[\u4e00-\u9fff]X$|\b(?:wrong|mistakes?|avoid|don't)\b", re.I)


def cue_kind(text, y):
    if NEGATIVE.search(text):
        return "caution"
    if re.search(r"[\w]\s*[+＋]\s*[\w]", text) and not re.fullmatch(r"[\d+＋ ]+", text):
        return "combo"
    if NUMBERED.search(text):
        return "numbered"
    if (y is None or .16 < y < .68) and 3 <= len(text) <= (10 if re.search("[一-龥]", text) else 32) and ACTION.search(text):
        return "action"
    return None


def action_candidates(rows, speech, cuts, seconds):
    groups = []
    for t, y, raw, confidence in sorted(rows):
        text = re.sub(r"^(?:比如|例如|e\.g\.)[:： ]*", "", raw.strip()).replace("＋", "+")
        kind = cue_kind(text, y)
        if not kind or confidence < .72:
            continue
        for g in reversed(groups):
            if g["kind"] != kind or t - g["last"] > .8 or abs(y - g["y"]) > .08:
                continue
            if any(g["last"] < cut <= t for cut in cuts) and text not in g["votes"]:
                continue
            if kind == "combo" and text not in g["votes"] and (len(g["frames"]) >= 2 or confidence >= .95):
                continue
            if text in g["votes"] or (kind != "numbered" and any(
                    SequenceMatcher(None, text, prev).ratio() >= .65 for prev in g["votes"])):
                break
        else:
            g = {"kind": kind, "first": text, "start": t, "y": y, "votes": {}, "frames": set()}
            groups.append(g)
        g["last"] = t
        g["frames"].add(t)
        g["votes"][text] = g["votes"].get(text, 0) + confidence

    anchors, cautions = [], []
    for g in groups:
        a, b = g["start"], g["last"]
        if g["kind"] == "caution":
            cautions.append({"start": a, "end": b, "text": g["first"]})
            continue
        if len(g["frames"]) < 2 and max(g["votes"].values()) < .95 and g["kind"] == "action":
            continue
        context = " ".join(s for lo, hi, s in speech if lo < b + .5 and hi > a - .5)
        # Use corroboration for near ties, retaining all observed readings for review.
        preceding = [s for t, _, s, conf in rows if a - 5 <= t < a and conf >= .9 and ("（" in s or "(" in s)]

        def weight(s):
            support = sum(any(s[i:i+2] in line for line in preceding) for i in range(len(s)-1))
            return g["votes"][s] + .20 * len(set(s) & set(context)) + support
        variants = sorted(g["votes"], key=weight, reverse=True)
        anchors.append({"label": variants[0], "variants": variants[1:], "kind": g["kind"], "via": "ocr",
                        "start": max(0, a - .25), "end": min(seconds, b + .25)})
    # An uncertain middle frame can split one title. Rejoin neighbouring readings within a shot.
    joined = []
    for item in anchors:
        if joined and item["kind"] == joined[-1]["kind"] == "action":
            prev = joined[-1]
            if (0 <= item["start"] - prev["end"] <= .6
                    and not any(prev["end"] <= cut <= item["start"] for cut in cuts)
                    and SequenceMatcher(None, prev["label"], item["label"]).ratio() >= .8):
                prev["end"] = item["end"]
                prev["variants"] = sorted((set(prev["variants"] + item["variants"] + [item["label"]])) - {prev["label"]})
                continue
        joined.append(item)
    anchors = joined
    for a, b, text in speech:
        kind = cue_kind(text, None)
        if kind == "caution":
            if not any(a <= c["end"] and b >= c["start"] for c in cautions):
                cautions.append({"start": a, "end": b, "text": text})
        elif kind and not any(x["via"] == "ocr" and x["start"] < b + 1 and x["end"] > a - 1 for x in anchors):
            anchors.append({"label": text, "variants": [], "kind": kind, "via": "speech", "start": a, "end": min(seconds, b)})
    result = []
    for item in sorted(anchors, key=lambda c: c["start"]):
        a, b = item["start"], item["end"]
        if any(a <= c["end"] and b >= c["start"] for c in cautions):
            continue
        mid = (a + b) / 2
        low = max((t for t in cuts if t <= mid), default=0)
        high = min((t for t in cuts if t > mid), default=seconds)
        item["scene"] = [low, high]
        item["context"] = list(dict.fromkeys(text for t, _, text, score in rows
            if a - 5 <= t < a and score >= .9 and ("（" in text or "(" in text)))[:6]
        item["speech"] = [s for start, end, s in speech if start < min(high, b + 2) and end > max(low, a - 4)]
        item["id"] = "cue-" + digest(item)[:10]
        result.append(item)
    return result, cautions


def coverage(candidates, demos):
    """Assign by the majority of the label's visible time, never by a boundary touch."""
    matches = {}
    for c in candidates:
        a, b = c["start"], c["end"]
        overlap, key = max(((min(end, b) - max(start, a), (start, end))
                            for start, end in demos), default=(0, None))
        matches[c["id"]] = key if b > a and overlap >= .5 * (b - a) else None
    return matches


def name_conflict(names, cue, candidates):
    """Strong match to a different label in this video. No translation or similarity model."""
    def score(label):
        words = re.sub(r"[\s+]+", "", label.lower())
        pairs = set(zip(words, words[1:]))
        return max((len(pairs.intersection(zip(name, name[1:]))) for name in names), default=0)

    names = [re.sub(r"\s+", "", n.lower()) for n in names if isinstance(n, str)]
    if cue["kind"] != "action" or not names:
        return None
    # A minimal pair such as push/pull can differ by just one leading verb.
    label = cue["label"]
    for other in candidates:
        alt = other["label"]
        if other["kind"] != "action" or alt == label:
            continue
        if (len(label) == len(alt) and label[1:] == alt[1:] and re.match("[一-龥]", alt)
                and any(alt[0] in name and label[0] not in name for name in names)):
            return alt
        if score(alt) >= 2 and not score(label):
            return alt
    return None


def unfinished_reach(track):
    """A fast reach overhead at the cut merits inspection even if no ball could be tracked."""
    rows = track["kp"]
    n = round(.16 * track["fps"])
    if len(rows) <= n or not rows[-1] or not rows[-1-n]:
        return False
    first, last = rows[-1-n], rows[-1]
    if any(c >= track["end"] - .2 for c in track["cuts"]):
        return False
    for y in (2*LWR+1, 2*RWR+1):
        h = 2*HEAD+1
        if None not in (last[y], first[y], last[h], first[h]):
            if last[y] < last[h] and first[y]-first[h] > 20 and first[y]-last[y] > 50:
                return True
    return False


def track_problems(track, start, end, warnings):
    """Recheck the serialized overlay, independently of the reviewer's explanation. No inference dependencies."""
    fps, rows, aspect = track["fps"], track["kp"], track["aspect"]
    if (not rows or any(r is not None and len(r) != 52 for r in rows)
            or track["start"] != start or track["end"] != end or not 5 <= fps <= 60
            or abs(track["t0"] - start) > 1/fps or abs(len(rows) / fps - (end-start)) > .2):
        return ["range or frame count mismatch"]
    centres = []
    for row in rows:
        points = [] if not row else [row[2*j:2*j+2] for j in (5, 6, 11, 12) if None not in row[2*j:2*j+2]]
        centres.append(tuple(sum(axis)/len(points) for axis in zip(*points)) if len(points) >= 2 else None)
    problems = []
    if sum(bool(c) for c in centres) < .5 * len(rows):
        problems.append("less than half of the clip has a visible torso")
    for j, centre in enumerate(centres):
        if not centre:
            continue
        at = track["t0"] + j/fps
        if any(abs(cut-at) <= .15 for cut in track["cuts"]):
            continue
        if not any(w["reason"] in ("multiple", "jump") and w["start"]-.2 <= at <= w["end"]+.2 for w in warnings):
            continue
        for lag in range(1, min(j, max(1, round(fps*.1))) + 1):
            prev = centres[j-lag]
            if prev is None:
                break
            displacement = math.hypot((prev[0]-centre[0])*aspect, prev[1]-centre[1])
            if displacement > 65 + 450 * lag/fps:
                problems.append("abrupt subject switch near %.2fs" % at)
                break
        if len(problems) >= 3:
            break
    for shot in track["shots"]:
        path = shot.get("ball", {}).get("path", [])
        index = round((shot["release"] - track["t0"]) * fps)
        row = rows[index] if 0 <= index < len(rows) else None
        wrist = 18 if shot["hand"] == "L" else 20
        if (not row or None in row[wrist:wrist+2] or len(path) < 3 or
                not start <= shot["release"] < end or
                any(t < shot["release"] or t >= end for t, x, y in path) or
                any(not 0 < b[0]-a[0] <= max(.15, 2.11/fps) for a, b in zip(path, path[1:]))):
            problems.append("unverified release at %.2fs" % shot["release"])
            continue
        # Gross discontinuities survive camera movement. Do not require upward screen motion on a tilted camera.
        span = [row[k] for k in range(1, len(row), 2) if row[k] is not None]
        body = max(40, max(span)-min(span))
        def distance(a, b):
            return math.hypot((a[0]-b[0])*aspect, a[1]-b[1])
        if (distance(path[0][1:], row[wrist:wrist+2]) > .55 * body or
                any(distance(a[1:], b[1:]) > body * (.15 + 8*(b[0]-a[0])) for a,b in zip(path, path[1:])) or
                (not shot["cameraMoved"] and min(y for t,x,y in path) >= path[0][2] - .025 * body)):
            problems.append("inconsistent ball path at %.2fs" % shot["release"])
    return problems


def repair_clips(plan, output):
    """Write a new plan and recompute the changed tracks. Preserve human hints and the original plan."""
    if os.path.exists(output):
        fail("Choose a new file for the repaired plan")
    changes = {}
    demos = plan_demos(plan)
    for sid, a, b in demos:
        if not re.fullmatch(r"[0-9a-f-]{36}", sid) or not 0 <= a < b:
            fail("Invalid demo")
        path = pose_path(sid, a, b)
        if not os.path.isfile(path):
            continue
        sidecar = path[:-5]+".review.json"
        review = read_json(sidecar) if os.path.isfile(sidecar) else {}
        video = os.path.join(WORK, sid, "video.mp4")
        if (review.get("tool") != VERSION or review.get("pose") != sha256_file(path)
                or review.get("video") != sha256_file(video)):
            fail("Stale pose. Run pose first")
        extend = review.get("extend")
        if not extend:
            continue
        target = extend["end"]
        if (not b < target <= min(b+.6, a+20) or any(s == sid and a < c < target for s,c,_ in demos)
                or (sid,a,target) in demos):
            fail("Cannot safely extend %s %s-%s. Check the next clip or the 20s limit" % (sid,a,b))
        key = (sid, a, b)
        if any(s == sid and c == a and change[0] == target for (s, c, _), change in changes.items()):
            fail("Two repairs would overwrite the same overlay. Resolve the ranges first.")
        changes[key] = (target, read_json(path), review)
    if changes:
        problem = ensure_pose()
        if problem:
            fail(problem)
    for (sid,a,b), (target, track, review) in changes.items():
        dest = pose_path(sid, a, target)
        if os.path.exists(dest):
            # Do not overwrite an independent review or manual corrections on the longer cut.
            meta = read_json(dest[:-5] + ".review.json") if os.path.isfile(dest[:-5] + ".review.json") else {}
            if (meta.get("tool") != VERSION or meta.get("video") != review["video"]
                    or meta.get("pose") != sha256_file(dest)):
                fail("Existing longer pose needs review. Inspect " + dest)
            existing = read_json(dest)
            if (existing.get("hints") != track["hints"] or existing.get("resets") != track.get("resets")
                    or any(meta.get(k) != review.get(k) for k in ("hidden", "count"))):
                fail("The longer cut has different manual corrections. Inspect " + dest)
            result = {"shots": existing["shots"], "extend": meta.get("extend")}
        else:
            result = pose_one(sid, a, target, track["hints"], track.get("resets", []), review["hidden"], review["count"])
        if (result.get("problem") or result.get("extend") or
                not any(abs(s["release"] - review["extend"]["release"]) < .15 for s in result["shots"])):
            fail("Could not verify the new release, inspect %s %s-%s" % (sid,a,target))
    for session in plan.get("plan", plan)["sessions"]:
        for step in session["steps"]:
            demo = step.get("demo")
            if not demo:
                continue
            change = changes.get((demo["sourceId"].lower(), round(float(demo["start"]), 1), round(float(demo["end"]), 1)))
            if change:
                demo["end"] = change[0]
    with open(output, "x", encoding="utf-8") as handle:
        json.dump(plan, handle, indent=2, ensure_ascii=False)
    print(json.dumps({"plan": output, "changes": [{"sourceId": s, "start": a, "end": b, "newEnd": v[0]}
                                                for (s,a,b), v in changes.items()], "next": "verify-clips and audit the new plan"}))


def cmd_repair_clips(args):
    if len(args) != 2:
        fail("repair-clips plan.json new-plan.json")
    repair_clips(read_json(args[0]), args[1])


def audit_plan(plan, decisions, remote=()):
    demos = plan_demos(plan)
    plan = plan.get("plan", plan)
    shooting = set()
    for session in plan.get("sessions", []):
        for step in session.get("steps", []):
            d = step.get("demo")
            text = re.sub(r"假投篮|假投|pump fake|shot fake", "", " ".join(str(step.get(k, "")) for k in ("name", "instruction")), flags=re.I)
            if isinstance(d, dict) and d.get("sourceId") and re.search(r"投篮|跳投|上篮|投籃|上籃|\b(?:lay[- ]?up|jump shot|shoot|jumper)\b", text, re.I):
                shooting.add((str(d["sourceId"]).lower(), round(float(d["start"]), 1), round(float(d["end"]), 1)))
    ids = sorted(set(str(s).lower() for s in plan.get("sources", [])) | {d[0] for d in demos})
    if not ids or any(not re.fullmatch(r"[0-9a-f-]{36}", s) for s in ids):
        fail("Provide a plan with source IDs")
    issues, checked, matched, blocked, stamps = [], [], [], [], {}
    for sid in ids:
        if sid in remote:
            continue
        folder = os.path.join(WORK, sid)
        video = os.path.join(folder, "video.mp4")
        path = os.path.join(folder, "analysis.json")
        local = {(a, b): names for (s, a, b), names in demos.items() if s == sid}
        if not os.path.isfile(video):
            if not local and os.path.isfile(os.path.join(folder, "evidence.json")) and "images" in read_json(os.path.join(folder, "evidence.json")):
                continue
            blocked.append("Missing local video for " + sid + ". Fetch it before auditing local demos.")
            continue
        if not os.path.isfile(path):
            blocked.append("Run analyze " + sid)
            continue
        report = read_json(path)
        stamp = source_stamp(folder, sha256_file(video), report["seconds"])
        if report["sourceId"] != sid or stamp != report["stamp"]:
            blocked.append("Stale analysis. Run analyze " + sid)
            continue
        checked.append(sid)
        stamps[sid] = digest(report)
        candidates = report["candidates"]
        matches = coverage(candidates, local)
        by_range = {}
        if report["manual"] or not candidates:
            issues.append({"kind": "manual-inventory", "sourceId": sid})
        for cue in candidates:
            key = matches[cue["id"]]
            detail = {"sourceId": sid, "cue": cue["label"], "window": [cue["start"], cue["end"]]}
            if not key:
                partial = [[a, b] for a, b in local if a < cue["end"] and b > cue["start"]]
                issues.append({"kind": "partial" if partial else "uncovered", **detail, "overlap": partial})
                continue
            matched.append({**detail, "demo": list(key)})
            by_range.setdefault(key, []).append(cue["label"])
            conflict = name_conflict(local[key], cue, candidates)
            if conflict:
                issues.append({"kind": "name-conflict", **detail, "steps": local[key], "possible": conflict})
            if cue["variants"]:
                issues.append({"kind": "ambiguous-text", **detail, "variants": cue["variants"], "steps": local[key]})
        for (a, b), names in local.items():
            demo = {"sourceId": sid, "demo": [a, b], "steps": names}
            if not 0 <= a < b <= report["seconds"] + .1:
                blocked.append("Invalid range " + str(demo))
                continue
            labels = by_range.get((a, b), [])
            if len(labels) > 1:
                issues.append({"kind": "merged", **demo, "cues": labels})
            negative = [c["text"] for c in report["cautions"] if a <= (c["start"] + c["end"]) / 2 < b]
            if negative:
                issues.append({"kind": "counterexample", **demo, "text": negative})
            path = pose_path(sid, a, b)
            if os.path.isfile(path):
                sidecar = path[:-5] + ".review.json"
                review = read_json(sidecar) if os.path.isfile(sidecar) else {}
                if (review.get("tool") != VERSION or review.get("pose") != sha256_file(path)
                        or review.get("video") != stamp["video"]):
                    blocked.append("Stale pose. Run pose %s %s %s" % (sid, a, b))
                    continue
                if review.get("extend"):
                    blocked.append("Truncated shot at %(release)s. Run repair-clips or extend to %(end)s and rerun pose. " % review["extend"] + str(demo))
                if review.get("warnings"):
                    issues.append({"kind": "subject", **demo, "windows": review["warnings"], "track": review["pose"][:12]})
                try:
                    track = read_json(path)
                    failures = track_problems(track, a, b, review["warnings"])
                except (KeyError, IndexError, ValueError, TypeError, ZeroDivisionError):
                    failures = ["invalid pose evidence"]
                if failures:
                    blocked.append("Rerun pose with corrected hints or omit the overlay: " + ", ".join(failures) + " " + str(demo))
                    continue
                if review.get("extend"):
                    continue
                if not any(s["release"] > b - .35 for s in track["shots"]) and unfinished_reach(track):
                    issues.append({"kind": "check-ending", **demo, "track": review["pose"][:12]})
                    continue
                if track["shots"]:
                    continue
            if (sid, a, b) in shooting:
                issues.append({"kind": "release-unconfirmed", **demo,
                               "track": review["pose"][:12] if os.path.isfile(path) else None})
    if not checked and not blocked:
        blocked.append("No local videos audited")
    for issue in issues:
        issue["id"] = issue["kind"] + "-" + digest([issue, plan, stamps[issue["sourceId"]]])[:12]
        decision = decisions.get(issue["id"])
        expected = "exclude" if issue["kind"] == "uncovered" else "reviewed"
        if (isinstance(decision, dict) and decision.get("action") == expected
                and isinstance(decision.get("reason"), str) and decision["reason"].strip()):
            issue["decision"] = decision
    pending = sum("decision" not in issue for issue in issues)
    return {"ok": not blocked and not pending, "tool": VERSION, "checked": checked, "matched": matched,
            "blocked": blocked, "issues": issues, "pending": pending,
            "next": ("Fix issues, or document each deliberate exclusion / visual review by id in --decisions. Re-run audit."
                     if blocked or pending else "Ready for workout check and upload with the same decisions.")}


def audit_args(args):
    path, args = option(args, "--decisions")
    decisions = read_json(path) if path else {}
    if not isinstance(decisions, dict):
        fail("Expected a JSON object keyed by issue ID")
    return args, decisions


def cmd_audit(args):
    args, decisions = audit_args(args)
    if len(args) != 1:
        fail("audit plan.json [--decisions review.json]")
    result = audit_plan(read_json(args[0]), decisions)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    if not result["ok"]:
        sys.exit(1)


def require_audit(plan, decisions, target=None, remote=()):
    if target and target not in plan_demos(plan):
        fail("Demo not in the audited plan")
    report = audit_plan(plan, decisions, remote)
    if not report["ok"]:
        print(json.dumps(report, ensure_ascii=False))
        sys.exit(1)


def single_upload_args(args, clip_first=False):
    plan_path, args = option(args, "--plan", "plan.json")
    args, decisions = audit_args(args)
    if len(args) < 4:
        fail("Expected sourceId start end uploadUrl [--plan plan.json] [--decisions review.json]")
    if not os.path.isfile(plan_path):
        fail("Local upload requires --plan plan.json for audit")
    sid, start, end = args[1:4] if clip_first else args[:3]
    key = (sid.lower(), round(float(start), 1), round(float(end), 1))
    require_audit(read_json(plan_path), decisions, key)
    return args


def cmd_import_asr(args):
    if len(args) != 2 or not re.fullmatch(r"[a-f0-9-]{36}", args[0].lower()):
        fail("import-asr <sourceId> <segments.json>|--reset")
    folder = os.path.join(WORK, args[0].lower())
    video = os.path.join(folder, "video.mp4")
    path = os.path.join(folder, "asr.json")
    if not os.path.isfile(video):
        fail("Fetch the video first")
    if args[1] == "--reset":
        if os.path.isfile(path):
            os.remove(path)
        print(json.dumps({"ok": True, "next": "Re-run analyze to use the original evidence.json transcript"}))
        return
    data = read_json(args[1])
    if (not isinstance(data, dict) or not isinstance(data.get("model"), str) or not data["model"].strip()
            or not isinstance(data.get("segments"), list) or not data["segments"]):
        fail("Supply model and a non-empty segments list")
    duration = probe_seconds(video)
    lines, prev = [], 0
    for seg in data["segments"]:
        if not isinstance(seg, dict):
            fail("Each segment needs start, end and text")
        a, b, s = (seg.get(k) for k in ("start", "end", "text"))
        if (type(a) not in (int, float) or type(b) not in (int, float) or not prev <= a < b <= duration + .05
                or not isinstance(s, str) or not s.strip() or round(a, 3) >= round(b, 3)):
            fail("Expected ordered, non-overlapping segments in seconds within the original video")
        lines.append("[%.3f-%.3f] %s" % (a, b, " ".join(s.split())))
        prev = b
    write_private(path, json.dumps({"video": sha256_file(video), "model": data["model"], "lines": lines}, ensure_ascii=False))
    print(json.dumps({"ok": True, "segments": len(lines), "next": "Run analyze " + args[0]}))


def cmd_update(args):
    updated, message = self_update(force="--force" in args)
    print(json.dumps({"ok": updated or message.startswith("already"), "updated": updated, "message": message,
                      **({"next": "Read the guide again: %s/connect/skill.md" % BASE} if updated else {})}, ensure_ascii=False))


COMMANDS = {"repair-clips": cmd_repair_clips, "doctor": cmd_doctor, "analyze": cmd_analyze, "audit": cmd_audit, "import-asr": cmd_import_asr,
            "activate": cmd_activate, "selftest": cmd_selftest, "prepare": cmd_prepare, "clips": cmd_clips, "transcribe": cmd_transcribe,
            "frames": cmd_frames, "outline": cmd_outline, "clip": cmd_clip, "upload": cmd_upload, "fetch": cmd_fetch, "cut-upload": cmd_cut_upload,
            "update": cmd_update, "verify-clips": cmd_verify_clips, "pose": cmd_pose, "pose-upload": cmd_pose_upload,
            "feedback": cmd_feedback}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    if sys.argv[1] != "update":
        atexit.register(after_command)
    try:
        COMMANDS[sys.argv[1]](sys.argv[2:])
    except subprocess.CalledProcessError as error:
        fail("%s failed: %s" % (os.path.basename(error.cmd[0]), error.stderr.decode("utf-8", "replace")[-400:]))
    except (FileNotFoundError, ValueError) as error:
        fail(str(error)[:300])
    except urllib.error.URLError as error:
        fail("network: %s. If this sandbox blocks the host, ask the user to allow it (guide section 1, Network). %s" % (str(error.reason)[:200], WHERE_TO_ALLOW))
    except subprocess.TimeoutExpired as error:
        fail("%s took too long" % os.path.basename(error.cmd[0]))
