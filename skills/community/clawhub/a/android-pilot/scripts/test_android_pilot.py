"""Device-free unit tests for android_pilot's pure logic.

Run:  python test_android_pilot.py      (or: python -m pytest)
These cover parsing/matching/sanitising/validation — the parts that do not
touch adb — so they pass with no device attached.
"""
import subprocess
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

import android_pilot as ap


def fake_device():
    d = ap.Device.__new__(ap.Device)  # skip _adb_path(); no adb needed
    d.adb, d.serial, d._size = "adb", None, None
    return d


def cp(rc=0, out=b"", err=b""):
    return subprocess.CompletedProcess([], rc, out, err)


def el(text="", desc="", rid="", cls="android.widget.TextView",
       bounds=(0, 0, 100, 50), focused=None):
    attrib = {"text": text, "content-desc": desc, "resource-id": rid, "class": cls}
    if focused is not None:
        attrib["focused"] = focused
    return ap.Element(attrib, bounds)


class SanitizeXml(unittest.TestCase):
    def test_strips_invalid_control_chars(self):
        ET.fromstring(ap._sanitize_xml(b'<n text="a\x08b"/>'))  # backspace: must not raise

    def test_strips_invalid_numeric_refs(self):
        ET.fromstring(ap._sanitize_xml(b'<n text="x&#8;y"/>'))

    def test_keeps_emoji_and_korean(self):
        raw = '<n text="\U0001F389 안녕"/>'.encode("utf-8")
        root = ET.fromstring(ap._sanitize_xml(raw))
        self.assertIn("안녕", root.get("text"))

    def test_keeps_valid_entities(self):
        root = ET.fromstring(ap._sanitize_xml(b'<n text="a&amp;b &#65;"/>'))
        self.assertEqual(root.get("text"), "a&b A")


class Bounds(unittest.TestCase):
    def test_center_and_area(self):
        e = el(bounds=(10, 20, 30, 60))
        self.assertEqual(e.center, (20, 40))
        self.assertEqual(e.area, 20 * 40)

    def test_negative_bounds_parse(self):
        m = ap._BOUNDS_RE.search("[-5,-10][5,10]")
        self.assertEqual(tuple(int(x) for x in m.groups()), (-5, -10, 5, 10))

    def test_degenerate_area_zero(self):
        self.assertEqual(el(bounds=(0, 0, 0, 0)).area, 0)


class Match(unittest.TestCase):
    def setUp(self):
        self.els = [el(text="Sender"), el(text="Send", rid="a/send_btn"),
                    el(text="Send", bounds=(0, 0, 0, 0))]  # last is zero-area

    def test_substring_first_hit(self):
        self.assertEqual(ap.Device.match(self.els, text="Send").attrib["text"], "Sender")

    def test_case_sensitive(self):
        self.assertIsNone(ap.Device.match([el(text="Resend")], text="Send"))

    def test_exact(self):
        hit = ap.Device.match(self.els, text="Send", exact=True)
        self.assertEqual(hit.attrib["resource-id"], "a/send_btn")

    def test_index_out_of_range(self):
        self.assertIsNone(ap.Device.match(self.els, text="Send", exact=True, index=1))

    def test_no_selector_returns_none(self):
        self.assertIsNone(ap.Device.match(self.els))


class Labels(unittest.TestCase):
    def test_reading_order_and_dedup(self):
        els = [el(text="B", bounds=(0, 100, 50, 150)),
               el(text="A", bounds=(0, 0, 50, 50)),
               el(text="A", bounds=(0, 0, 50, 50))]  # duplicate of first row
        self.assertEqual(ap.Device.labels(els), ["A", "B"])

    def test_falls_back_to_content_desc(self):
        self.assertEqual(ap.Device.labels([el(desc="icon", cls="ImageView")]), ["icon"])


class FocusedEdit(unittest.TestCase):
    def test_prefers_focused(self):
        els = [el(text="search", cls="android.widget.EditText"),
               el(text="target", cls="android.widget.EditText", focused="true")]
        self.assertEqual(ap.Device.focused_edit(els), "target")

    def test_none_when_no_edit(self):
        self.assertIsNone(ap.Device.focused_edit([el(text="x")]))

    def test_none_when_unfocused(self):
        self.assertIsNone(ap.Device.focused_edit([el(cls="android.widget.EditText")]))


class TypeText(unittest.TestCase):
    def test_ascii_rejects_metacharacters(self):
        with self.assertRaises(ap.AdbError):
            fake_device().type_text("a&b", ascii_only=True)

    def test_ascii_rejects_non_ascii(self):
        with self.assertRaises(ap.AdbError):
            fake_device().type_text("안녕", ascii_only=True)

    def test_unicode_is_chunked(self):
        calls = []
        with mock.patch.object(ap.Device, "run_text",
                               lambda self, *a, **k: calls.append(a) or ""):
            fake_device().type_text("x" * 1700)  # 800 + 800 + 100
        self.assertEqual(len(calls), 3)


class Launch(unittest.TestCase):
    def test_fatal_surfaces(self):
        with mock.patch.object(ap.Device, "_run",
                               return_value=cp(1, err=b"error: more than one device")):
            with self.assertRaises(ap.AdbFatal):
                fake_device().launch("com.x", wait=0)

    def test_bad_activity_is_plain_error(self):
        with mock.patch.object(ap.Device, "_run",
                               return_value=cp(0, out=b"** No activities found to run")):
            with self.assertRaises(ap.AdbError) as ctx:
                fake_device().launch("com.x", wait=0)
            self.assertNotIsInstance(ctx.exception, ap.AdbFatal)

    def test_ok(self):
        with mock.patch.object(ap.Device, "_run", return_value=cp(0, out=b"Events injected: 1")):
            fake_device().launch("com.x", wait=0)  # must not raise


class Timeout(unittest.TestCase):
    def test_timeout_raises_adbtimeout(self):
        def boom(*a, **k):
            raise subprocess.TimeoutExpired("adb", 1)
        with mock.patch("subprocess.run", boom):
            with self.assertRaises(ap.AdbTimeout):
                fake_device().run_text("shell", "true")


class Fatal(unittest.TestCase):
    def test_quoted_serial_not_found(self):
        self.assertTrue(ap.Device._fatal("error: device 'EMU1' not found"))

    def test_unauthorized_and_multi(self):
        self.assertTrue(ap.Device._fatal("error: device unauthorized"))
        self.assertTrue(ap.Device._fatal("adb: more than one device/emulator"))

    def test_timeout_message_is_not_fatal(self):
        self.assertIsNone(ap.Device._fatal("adb timed out after 60s running 'shell'"))

    def test_normal_output_not_fatal(self):
        self.assertIsNone(ap.Device._fatal("List of devices attached\nEMU1\tdevice"))


class PackageValidation(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(ap._PKG_RE.fullmatch("com.pickle.client"))

    def test_rejects_injection(self):
        for bad in ("x;reboot", "$(id)", "a b", "../x"):
            self.assertIsNone(ap._PKG_RE.fullmatch(bad))


class DeviceLine(unittest.TestCase):
    def test_matches_states(self):
        for ln in ("EMU1\tdevice", "abc123   unauthorized", "x\toffline",
                   "0123\tno permissions (udev)"):
            self.assertTrue(ap._DEVICE_LINE.match(ln), ln)

    def test_ignores_daemon_noise(self):
        self.assertIsNone(ap._DEVICE_LINE.match("* daemon not running; starting now"))
        self.assertIsNone(ap._DEVICE_LINE.match("List of devices attached"))


class ImeValidation(unittest.TestCase):
    def test_rejects_shell_metacharacters_before_any_adb_call(self):
        d = fake_device()
        with mock.patch.object(ap, "ADB_IME", "com.x/.Ime; id"), \
                mock.patch.object(d, "_run") as run:
            with self.assertRaises(ap.AdbError):
                d.ime_set()
            run.assert_not_called()

    def test_accepts_plain_component(self):
        d = fake_device()
        with mock.patch.object(ap, "ADB_IME", "com.android.adbkeyboard/.AdbIME"), \
                mock.patch.object(d, "_run", return_value=cp(out=b"package:com.android.adbkeyboard\n")):
            self.assertTrue(d.ime_installed())


class CliParsing(unittest.TestCase):
    def _serial(self, argv):
        return ap.resolve_serial(ap.build_parser().parse_args(argv))

    def test_serial_before_subcommand(self):
        self.assertEqual(self._serial(["--serial", "EMU1", "devices"]), "EMU1")

    def test_serial_after_subcommand(self):
        self.assertEqual(self._serial(["devices", "--serial", "EMU2"]), "EMU2")

    def test_serial_absent(self):
        import os
        old = os.environ.pop("ANDROID_SERIAL", None)
        try:
            self.assertIsNone(self._serial(["devices"]))
        finally:
            if old is not None:
                os.environ["ANDROID_SERIAL"] = old


if __name__ == "__main__":
    unittest.main(verbosity=2)
