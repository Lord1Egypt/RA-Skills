#!/usr/bin/env python3
"""
android-pilot: drive any Android app from the command line via adb.

Device/app agnostic. No hardcoded coordinates: every tap resolves the element's
live bounds from a fresh UI dump (parsed with a real XML parser), so scripts
survive resolution changes, reboots and minor layout shifts. Unicode/Korean
typing works through the ADBKeyboard IME.

Usage:
  python android_pilot.py devices
  python android_pilot.py launch <package>
  python android_pilot.py read
  python android_pilot.py find  --text "Send" [--exact] [--index N]
  python android_pilot.py tap   --text "Send"
  python android_pilot.py tap   --xy 540 1900
  python android_pilot.py type  "안녕하세요" [--into] [--clear] [--verify]
  python android_pilot.py wait  --text "Done" [--gone] [--timeout 120]
  python android_pilot.py screenshot out.png
  python android_pilot.py keyboard install ADBKeyboard.apk
  python android_pilot.py keyboard on

Targets the only connected device unless --serial (or $ANDROID_SERIAL) is given.
Exit code 0 on success, 1 on a handled failure, 2 on bad usage.
"""
from __future__ import annotations

import argparse
import base64
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

if __name__ == "__main__":  # keep Unicode output off the host console codepage
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8")
        except Exception:
            pass

ADB_IME = os.environ.get("ANDROID_PILOT_IME", "com.android.adbkeyboard/.AdbIME")
# `adb shell` joins its args into one string that the device's sh parses, so the
# IME id must be a plain component name (no spaces, quotes, ;, $ ...).
_IME_RE = re.compile(r"[A-Za-z0-9_.]+/[A-Za-z0-9_.]+")
CHUNK = 800        # chars per ADBKeyboard broadcast (stays under the argv limit)
SETTLE = 0.6       # pause after a focus/type before re-reading the screen
IDLE_WAIT = 0.7    # pause between dump retries while the UI settles
# Editable widget classes (not just EditText — search/address boxes subclass others).
_EDITABLE = ("EditText", "AutoCompleteTextView", "SearchView")
_BOUNDS_RE = re.compile(r"\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]")
_PKG_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.]*")
_DEVICE_LINE = re.compile(
    r"^(\S+)\s+(device|unauthorized|offline|recovery|bootloader|sideload|"
    r"authorizing|connecting|no permissions)")
_NUMREF_RE = re.compile(r"&#(x[0-9a-fA-F]+|[0-9]+);")
# Shell metacharacters refused on the --ascii path (space is handled separately).
_SHELL_META = set('&|;<>()$`\\"\'*?!#~[]{}%\t\n\r')
_PNG_HEAD = b"\x89PNG\r\n\x1a\n"
_PNG_TAIL = b"IEND\xaeB`\x82"
# Device states that mean "no point retrying" — match raw adb stderr, including
# the quoted-serial forms adb uses, e.g. "error: device 'EMU1' not found".
_FATAL_RE = re.compile(
    r"no devices/emulators found|more than one device|no permissions|"
    r"cannot connect|device (?:'[^']*' )?(?:not found|offline|unauthorized|"
    r"still authorizing)", re.I)


class AdbError(RuntimeError):
    """An adb command failed; message carries adb's own error text."""


class AdbFatal(AdbError):
    """Device gone/unauthorized/ambiguous — retrying cannot help."""


class AdbTimeout(AdbError):
    """adb call exceeded its timeout; may be transient."""


def _valid_xml_char(cp: int) -> bool:
    return (cp in (0x9, 0xA, 0xD) or 0x20 <= cp <= 0xD7FF
            or 0xE000 <= cp <= 0xFFFD or 0x10000 <= cp <= 0x10FFFF)


def _sanitize_xml(raw: bytes) -> bytes:
    """uiautomator can emit raw control chars and numeric refs to characters
    that are illegal in XML 1.0; expat rejects them. Strip both so the dump
    parses instead of killing read/find/tap/wait on an emoji or control byte."""
    s = raw.decode("utf-8", "replace")
    s = "".join(c for c in s if _valid_xml_char(ord(c)))

    def _ref(m: "re.Match") -> str:
        tok = m.group(1)
        try:
            cp = int(tok[1:], 16) if tok[0] in "xX" else int(tok)
        except ValueError:
            return ""
        return m.group(0) if _valid_xml_char(cp) else ""

    return _NUMREF_RE.sub(_ref, s).encode("utf-8")


def _ime() -> str:
    if not _IME_RE.fullmatch(ADB_IME):
        raise AdbError(f"ANDROID_PILOT_IME is not a valid IME component id: {ADB_IME!r}")
    return ADB_IME


def _adb_path() -> str:
    override = os.environ.get("ANDROID_PILOT_ADB")
    if override:
        if os.path.isfile(override):
            return override
        raise AdbError(f"ANDROID_PILOT_ADB points to a missing file: {override}")
    exe = shutil.which("adb")
    if exe:
        return exe
    bases = [os.environ.get("ANDROID_HOME"), os.environ.get("ANDROID_SDK_ROOT"),
             os.path.expanduser("~/Android/Sdk"),
             os.path.expanduser("~/Library/Android/sdk")]
    local = os.environ.get("LOCALAPPDATA")
    if local:
        bases.append(os.path.join(local, "Android", "Sdk"))
    for base in bases:
        if base:
            for name in ("adb", "adb.exe"):
                cand = os.path.join(base, "platform-tools", name)
                if os.path.isfile(cand):
                    return cand
    raise AdbError("adb not found. Install Android platform-tools, set ANDROID_HOME, "
                   "or set ANDROID_PILOT_ADB to the adb binary.")


class Element:
    """One node from the UI dump: its raw attributes and pixel bounds."""
    __slots__ = ("attrib", "bounds")

    def __init__(self, attrib: Dict[str, str], bounds: Tuple[int, int, int, int]):
        self.attrib = attrib
        self.bounds = bounds

    @property
    def center(self) -> Tuple[int, int]:
        x1, y1, x2, y2 = self.bounds
        return (x1 + x2) // 2, (y1 + y2) // 2

    @property
    def area(self) -> int:
        x1, y1, x2, y2 = self.bounds
        return max(0, x2 - x1) * max(0, y2 - y1)


class Device:
    """A single adb target. Methods wrap adb and raise AdbError/AdbFatal/AdbTimeout."""

    def __init__(self, serial: Optional[str] = None):
        self.adb = _adb_path()
        self.serial = serial
        self._size: Optional[Tuple[int, int]] = None

    # ---- low-level adb ----------------------------------------------------
    def _run(self, *args: str, timeout: float = 60) -> subprocess.CompletedProcess:
        base = [self.adb] + (["-s", self.serial] if self.serial else [])
        try:
            return subprocess.run(base + list(args), capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise AdbTimeout(f"adb timed out after {timeout:g}s running '{args[0]}'") from e
        except FileNotFoundError as e:
            raise AdbError(f"cannot execute adb at {self.adb}") from e

    @staticmethod
    def _dec(b: Optional[bytes]) -> str:
        return (b or b"").decode("utf-8", "replace")

    @staticmethod
    def _fatal(err: str) -> Optional[str]:
        m = _FATAL_RE.search(err)
        return m.group(0) if m else None

    def run_text(self, *args: str, timeout: float = 60) -> str:
        cp = self._run(*args, timeout=timeout)
        out, err = self._dec(cp.stdout), self._dec(cp.stderr)
        fatal = self._fatal(err)
        if fatal:
            raise AdbFatal(err.strip())
        if cp.returncode != 0 or err.lower().startswith("error:"):
            raise AdbError((err or out or f"adb exited {cp.returncode}").strip())
        return out

    def run_bytes(self, *args: str, timeout: float = 60) -> bytes:
        cp = self._run(*args, timeout=timeout)
        if cp.returncode != 0:
            err = self._dec(cp.stderr).strip()
            if self._fatal(err):
                raise AdbFatal(err)  # device vanished mid-call: don't let callers retry
            raise AdbError(err or f"adb exited {cp.returncode}")
        return cp.stdout or b""

    def screen_size(self) -> Tuple[int, int]:
        if self._size is None:
            out = self.run_text("shell", "wm", "size")
            m = re.search(r"Override size:\s*(\d+)x(\d+)", out) \
                or re.search(r"Physical size:\s*(\d+)x(\d+)", out)
            self._size = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        return self._size

    def _rm(self, remote: str) -> None:
        try:
            self._run("shell", "rm", "-f", remote)
        except AdbError:
            pass  # cleanup is best-effort; never mask the real error

    # ---- UI tree ----------------------------------------------------------
    def dump(self, retries: int = 6, deadline: Optional[float] = None) -> List[Element]:
        """Fetch and parse the UI tree. `deadline` (time.monotonic seconds) caps
        total time so callers like `wait` honor their own --timeout."""
        remote = f"/data/local/tmp/ap_{os.getpid()}.xml"
        last = ""
        for _ in range(retries):
            if deadline is not None and time.monotonic() >= deadline:
                last = last or "deadline exceeded before a usable dump"
                break
            to = 60.0 if deadline is None else min(60.0, max(1.0, deadline - time.monotonic()))
            try:
                cp = self._run("shell", "uiautomator", "dump", remote, timeout=to)
            except AdbTimeout as e:
                last = str(e)
                self._rm(remote)
                continue
            blob = self._dec(cp.stdout) + self._dec(cp.stderr)
            fatal = self._fatal(blob)
            if fatal:
                raise AdbFatal(fatal)  # unplugged / unauthorized: do not spin
            if "dumped to" in blob or "hierarchy" in blob.lower():
                try:
                    raw = self.run_bytes("exec-out", "cat", remote, timeout=to)
                except AdbFatal:
                    self._rm(remote)
                    raise  # device vanished mid-dump: abort, don't spin
                except AdbError as e:
                    last = f"could not read dump: {e}"
                    self._rm(remote)
                    time.sleep(0.5)
                    continue  # transient: retry
                self._rm(remote)
                try:
                    root = ET.fromstring(_sanitize_xml(raw))
                except ET.ParseError as e:
                    last = f"XML parse error: {e}"
                    time.sleep(0.5)
                    continue
                els = [Element(node.attrib, tuple(int(x) for x in m.groups()))
                       for node in root.iter("node")
                       for m in [_BOUNDS_RE.search(node.get("bounds", ""))] if m]
                if els:
                    return els
                last = "dump had no usable nodes"
            else:
                last = blob.strip() or "no 'dumped to' confirmation"
            time.sleep(IDLE_WAIT)
        raise AdbError(f"uiautomator dump failed: {last}. For canvas/game/WebView/"
                       "secure screens use 'screenshot' and 'tap --xy' instead.")

    @staticmethod
    def match(els: List[Element], *, text: str = "", desc: str = "", rid: str = "",
              cls: str = "", exact: bool = False, index: int = 0,
              onscreen: bool = True) -> Optional[Element]:
        def ok(have: str, want: str) -> bool:
            return True if not want else (have == want if exact else want in have)
        if not (text or desc or rid or cls):
            return None
        hits = [e for e in els
                if ok(e.attrib.get("text", ""), text)
                and ok(e.attrib.get("content-desc", ""), desc)
                and ok(e.attrib.get("resource-id", ""), rid)
                and ok(e.attrib.get("class", ""), cls)
                and (not onscreen or e.area > 0)]
        return hits[index] if -len(hits) <= index < len(hits) else None

    @staticmethod
    def labels(els: List[Element]) -> List[str]:
        """Visible text/content-desc in reading order, consecutive dups removed."""
        rows = sorted(((e.bounds[1], e.bounds[0],
                        (e.attrib.get("text") or e.attrib.get("content-desc") or "").strip())
                       for e in els), key=lambda r: (r[0], r[1]))
        out: List[str] = []
        for _, _, label in rows:
            if label and (not out or out[-1] != label):
                out.append(label)
        return out

    @staticmethod
    def _is_edit(cls: str) -> bool:
        return any(k in cls for k in _EDITABLE)

    @staticmethod
    def focused_edit(els: List[Element]) -> Optional[str]:
        """Text of the FOCUSED editable field, or None if none is focused.
        Returning None (not a guessed field) keeps --verify off the wrong box."""
        for e in els:
            if e.attrib.get("focused") == "true" and Device._is_edit(e.attrib.get("class", "")):
                return e.attrib.get("text", "")
        return None

    @staticmethod
    def first_edit(els: List[Element], rid: str = "", desc: str = "") -> Optional[Element]:
        """First on-screen editable field, optionally narrowed by resource-id or
        content-desc substring. Covers EditText and its search/autocomplete kin."""
        for e in els:
            if (Device._is_edit(e.attrib.get("class", "")) and e.area > 0
                    and (not rid or rid in e.attrib.get("resource-id", ""))
                    and (not desc or desc in e.attrib.get("content-desc", ""))):
                return e
        return None

    # ---- actions ----------------------------------------------------------
    def tap_xy(self, x: int, y: int) -> None:
        """Tap a raw coordinate, refusing clearly off-screen points."""
        # Use the larger screen dimension as the bound on both axes so landscape
        # orientation (where `wm size` still reports portrait WxH) is not falsely
        # rejected. Only clearly off-screen coordinates are refused.
        limit = max(self.screen_size() or (0, 0)) or 0
        if x < 0 or y < 0 or (limit and (x > limit or y > limit)):
            raise AdbError(f"refusing to tap off-screen coordinate ({x},{y})")
        self.run_text("shell", "input", "tap", str(x), str(y))

    def tap(self, el: Element) -> None:
        # el.center comes from the live UI tree, so it is already a valid on-screen
        # point in the current orientation; tap it directly without clipping.
        x, y = el.center
        self.run_text("shell", "input", "tap", str(x), str(y))

    def type_text(self, text: str, ascii_only: bool = False) -> None:
        """Type into the focused field. Unicode goes via ADBKeyboard; --ascii uses
        raw `input text` and refuses shell metacharacters and non-ASCII."""
        if ascii_only:
            if not text.isascii():
                raise AdbError("--ascii is ASCII-only; drop --ascii and use ADBKeyboard.")
            if _SHELL_META & set(text):
                raise AdbError("--ascii cannot send shell metacharacters safely; "
                               "use ADBKeyboard (drop --ascii).")
            self.run_text("shell", "input", "text", text.replace(" ", "%s"))
            return
        # ADBKeyboard inserts at the cursor; send in char-sized chunks to stay well
        # under the adb command-line length limit. The broadcast result code is NOT
        # a reliable success signal (real ADBKeyboard returns result=0 both when it
        # handled the text and when no receiver existed), so success is confirmed
        # only by --verify, never by the broadcast.
        for i in range(0, len(text), CHUNK):
            b64 = base64.b64encode(text[i:i + CHUNK].encode("utf-8")).decode("ascii")
            self.run_text("shell", "am", "broadcast", "-a", "ADB_INPUT_B64",
                          "--es", "msg", b64)

    def clear_text(self) -> None:
        self.run_text("shell", "am", "broadcast", "-a", "ADB_CLEAR_TEXT")

    def ime_installed(self) -> bool:
        pkg = _ime().split("/", 1)[0]
        want = f"package:{pkg}"
        return any(ln.strip() == want for ln in
                   self.run_text("shell", "pm", "list", "packages", pkg).splitlines())

    def _ime_active(self) -> bool:
        # Compare the package only: some devices normalize the component name
        # (com.pkg/.AdbIME vs com.pkg/com.pkg.AdbIME).
        pkg = _ime().split("/", 1)[0].lower()
        cur = self.run_text("shell", "settings", "get", "secure",
                            "default_input_method").strip().lower()
        return pkg in cur

    def ime_set(self) -> None:
        ime = _ime()
        self.run_text("shell", "ime", "enable", ime)
        self.run_text("shell", "ime", "set", ime)
        time.sleep(0.5)
        if not self._ime_active():
            raise AdbError("failed to activate ADBKeyboard as the default IME")

    def ime_ensure(self) -> None:
        if not self._ime_active():
            if not self.ime_installed():
                raise AdbError("ADBKeyboard not installed. Run: "
                               "python android_pilot.py keyboard install <ADBKeyboard.apk>")
            self.ime_set()

    def launch(self, package: str, wait: float = 4.0) -> None:
        """Start an app by package via its LAUNCHER activity, then pause `wait`s."""
        cp = self._run("shell", "monkey", "-p", package, "-c",
                       "android.intent.category.LAUNCHER", "1")
        blob = self._dec(cp.stdout) + self._dec(cp.stderr)
        fatal = self._fatal(blob)
        if fatal:
            raise AdbFatal(fatal)  # no/ambiguous/unauthorized device: real cause
        if cp.returncode != 0 or "No activities found" in blob or "aborted" in blob \
                or "** Error:" in blob or "cannot find package" in blob.lower():
            raise AdbError(f"could not launch '{package}' "
                           "(wrong package, or no LAUNCHER activity)")
        time.sleep(wait)

    def screenshot(self, out_path: str) -> None:
        """Save a PNG screenshot atomically, verifying its header and trailer."""
        png = self.run_bytes("exec-out", "screencap", "-p")
        if png[:8] != _PNG_HEAD:
            raise AdbError("screencap did not return a PNG (secure screen or adb error)")
        if not png.rstrip().endswith(_PNG_TAIL):
            raise AdbError("screenshot stream was truncated")
        tmp = out_path + ".part"
        try:
            with open(tmp, "wb") as f:
                f.write(png)
            os.replace(tmp, out_path)
        except OSError:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise


# --------------------------------------------------------------------------
# CLI commands
# --------------------------------------------------------------------------
def cmd_devices(d: Device, a: argparse.Namespace) -> int:
    rows = [m.group(0) for m in
            (_DEVICE_LINE.match(ln) for ln in d.run_text("devices").splitlines()) if m]
    if not rows:
        print("no devices attached", file=sys.stderr)
        return 1
    print("\n".join(rows))
    return 0


def _select(d: Device, a: argparse.Namespace) -> Optional[Element]:
    return d.match(d.dump(), text=a.text, desc=a.desc, rid=a.id, cls=a.cls,
                   exact=a.exact, index=a.index)


def cmd_launch(d: Device, a: argparse.Namespace) -> int:
    if not _PKG_RE.fullmatch(a.package):
        print(f"invalid package name: {a.package!r}", file=sys.stderr)
        return 2
    if a.wait < 0:
        print("--wait must be >= 0", file=sys.stderr)
        return 2
    d.launch(a.package, wait=a.wait)
    print(f"launched {a.package}")
    return 0


def cmd_read(d: Device, a: argparse.Namespace) -> int:
    for label in d.labels(d.dump()):
        print(label)
    return 0


def cmd_find(d: Device, a: argparse.Namespace) -> int:
    if not (a.text or a.desc or a.id or a.cls):
        print("find needs a selector (--text/--desc/--id/--cls)", file=sys.stderr)
        return 2
    e = _select(d, a)
    if not e:
        print("not found", file=sys.stderr)
        return 1
    b = e.bounds
    print(f"{b[0]},{b[1]},{b[2]},{b[3]}  center={e.center[0]},{e.center[1]}  "
          f"text={e.attrib.get('text','')!r} id={e.attrib.get('resource-id','')!r}")
    return 0


def cmd_tap(d: Device, a: argparse.Namespace) -> int:
    if a.xy:
        if a.text or a.desc or a.id or a.cls:
            print("note: --xy given, selector ignored", file=sys.stderr)
        d.tap_xy(a.xy[0], a.xy[1])
        print(f"tapped {a.xy[0]},{a.xy[1]}")
        return 0
    if not (a.text or a.desc or a.id or a.cls):
        print("tap needs --xy or a selector (--text/--desc/--id/--cls)", file=sys.stderr)
        return 2
    e = _select(d, a)
    if not e:
        print("element not found - nothing tapped", file=sys.stderr)
        return 1
    d.tap(e)
    print(f"tapped element at {e.center[0]},{e.center[1]}")
    return 0


def cmd_type(d: Device, a: argparse.Namespace) -> int:
    if not a.text and not a.clear:
        print("nothing to type (empty text and no --clear)", file=sys.stderr)
        return 2
    if (a.field_id or a.field_desc) and not a.into:
        print("--field-id/--field-desc require --into", file=sys.stderr)
        return 2
    if a.verify and not a.text:
        print("--verify has nothing to check without text", file=sys.stderr)
        return 2
    if not a.ascii:
        d.ime_ensure()
    if a.into:
        e = d.first_edit(d.dump(), rid=a.field_id, desc=a.field_desc)
        if not e:
            print("no matching text field to focus", file=sys.stderr)
            return 1
        d.tap(e)
        time.sleep(SETTLE)
    cleared = False
    if a.clear:
        if a.ascii:
            print("note: --clear is ignored with --ascii", file=sys.stderr)
        else:
            d.clear_text()
            cleared = True
    if a.text:
        d.type_text(a.text, ascii_only=a.ascii)
    if a.verify and a.text:
        time.sleep(SETTLE)
        got = d.focused_edit(d.dump())
        if got is None:
            print("could not verify: no focused text field (add --into)", file=sys.stderr)
            return 1
        if a.text not in got:
            print(f"type FAILED: field shows [{got}]", file=sys.stderr)
            return 1
        print("typed + verified")
        return 0
    done = (["cleared"] if cleared else []) + \
           (["typed" + (" (ascii)" if a.ascii else "")] if a.text else [])
    if not done:
        print("nothing to do", file=sys.stderr)
        return 2
    print(", ".join(done))
    return 0


def cmd_wait(d: Device, a: argparse.Namespace) -> int:
    if a.timeout <= 0 or a.poll <= 0:
        print("--timeout and --poll must be > 0", file=sys.stderr)
        return 2
    if not a.text:
        print("--text must be non-empty", file=sys.stderr)
        return 2
    deadline = time.monotonic() + a.timeout
    last_err = None

    def nap() -> None:  # never sleep past the deadline
        time.sleep(max(0.0, min(a.poll, deadline - time.monotonic())))

    while time.monotonic() < deadline:
        try:
            present = a.text in "\n".join(d.labels(d.dump(deadline=deadline)))
        except AdbFatal as e:
            print(f"error: {e}", file=sys.stderr)  # device gone: stop waiting
            return 1
        except AdbError as e:
            last_err = e  # transient dump failure/timeout: keep polling, remember why
            nap()
            continue
        if present != a.gone:
            print("gone" if a.gone else "found")
            return 0
        nap()
    print("timeout" + (f" (last error: {last_err})" if last_err else ""), file=sys.stderr)
    return 1


def cmd_screenshot(d: Device, a: argparse.Namespace) -> int:
    d.screenshot(a.out)
    print(f"saved {a.out}")
    return 0


def cmd_keyboard(d: Device, a: argparse.Namespace) -> int:
    if a.kb_action == "install":
        if not a.apk:
            print("apk path required: keyboard install <ADBKeyboard.apk>", file=sys.stderr)
            return 2
        if not os.path.isfile(a.apk):
            print(f"apk not found: {a.apk}", file=sys.stderr)
            return 2
        out = d.run_text("install", "-r", a.apk, timeout=180)
        print(out.strip())
        return 0 if "Success" in out else 1
    if a.kb_action == "on":
        if not d.ime_installed():
            print("ADBKeyboard not installed - run 'keyboard install <apk>' first",
                  file=sys.stderr)
            return 1
        d.ime_set()
        print("ADBKeyboard enabled + set as default IME")
        return 0
    d.run_text("shell", "ime", "reset")
    print("IME reset to device default")
    return 0


def build_parser() -> argparse.ArgumentParser:
    # --serial accepted before OR after the subcommand. Use distinct dests so the
    # subparser's copy cannot clobber a value parsed at the top level; main()
    # merges them (post-subcommand wins, then pre, then $ANDROID_SERIAL).
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--serial", dest="serial_post", default=None,
                        help="target this device serial (adb devices)")

    p = argparse.ArgumentParser(
        description="Drive any Android app via adb (dynamic locators).")
    p.add_argument("--serial", dest="serial_pre", default=None,
                   help="target this device serial (adb devices)")
    p.add_argument("--version", action="version", version="android-pilot 1.0.3")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("devices", parents=[common]).set_defaults(fn=cmd_devices)

    sp = sub.add_parser("launch", parents=[common])
    sp.add_argument("package")
    sp.add_argument("--wait", type=float, default=4.0)
    sp.set_defaults(fn=cmd_launch)

    sub.add_parser("read", parents=[common]).set_defaults(fn=cmd_read)

    for name, fn in (("find", cmd_find), ("tap", cmd_tap)):
        sp = sub.add_parser(name, parents=[common])
        sp.add_argument("--text", default="")
        sp.add_argument("--desc", default="")
        sp.add_argument("--id", default="")
        sp.add_argument("--cls", default="")
        sp.add_argument("--exact", action="store_true", help="exact match, not substring")
        sp.add_argument("--index", type=int, default=0, help="pick the Nth match (0-based)")
        if name == "tap":
            sp.add_argument("--xy", nargs=2, type=int, metavar=("X", "Y"))
        sp.set_defaults(fn=fn)

    sp = sub.add_parser("type", parents=[common],
                        epilog="Text beginning with '-' must follow '--', e.g. "
                               "android_pilot.py type -- -5")
    sp.add_argument("text")
    sp.add_argument("--into", action="store_true", help="focus a text field before typing")
    sp.add_argument("--field-id", dest="field_id", default="",
                    help="with --into, focus the field whose resource-id matches")
    sp.add_argument("--field-desc", dest="field_desc", default="",
                    help="with --into, focus the field whose content-desc matches")
    sp.add_argument("--clear", action="store_true", help="clear field first")
    sp.add_argument("--ascii", action="store_true", help="raw input, no ADBKeyboard (ASCII only)")
    sp.add_argument("--verify", action="store_true", help="confirm text landed in the focused field")
    sp.set_defaults(fn=cmd_type)

    sp = sub.add_parser("wait", parents=[common])
    sp.add_argument("--text", required=True)
    sp.add_argument("--gone", action="store_true", help="wait until the text disappears")
    sp.add_argument("--timeout", type=float, default=120)
    sp.add_argument("--poll", type=float, default=1.5)
    sp.set_defaults(fn=cmd_wait)

    sp = sub.add_parser("screenshot", parents=[common])
    sp.add_argument("out")
    sp.set_defaults(fn=cmd_screenshot)

    sp = sub.add_parser("keyboard", parents=[common])
    sp.add_argument("kb_action", choices=["install", "on", "off"])
    sp.add_argument("apk", nargs="?", help="ADBKeyboard.apk path (install only)")
    sp.set_defaults(fn=cmd_keyboard)
    return p


def resolve_serial(a: argparse.Namespace) -> Optional[str]:
    """Pick the device serial: after-subcommand wins, then before, then env."""
    return (getattr(a, "serial_post", None) or getattr(a, "serial_pre", None)
            or os.environ.get("ANDROID_SERIAL"))


def main(argv: Optional[List[str]] = None) -> int:
    a = build_parser().parse_args(argv)
    try:
        return a.fn(Device(resolve_serial(a)), a)
    except (AdbError, OSError, ET.ParseError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
