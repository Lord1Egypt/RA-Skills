#!/usr/bin/env python3
"""FaceNinja from the command line, for people and AI agents: photos in, MetaHuman head out.

Standard library only, Python 3.9+, Linux, macOS and Windows (`python faceninja.py ...`).

  faceninja.py login [--no-wait]           sign in: approve a code in the browser, a new API key is saved
  faceninja.py whoami | balance            who is signed in, credits left (and the heads they make; balance: and auto-reload)
  faceninja.py make PHOTO... [--name N] [--formats glb,zip] [--out DIR] [--no-wait] [--max-wait S]
  faceninja.py make --scan PHOTO... [--focal-length auto|MM] [--texture pbr|raw] [--no-cleanup] ...
                                           a scan (beta): 2 to 15 photos of one session
  faceninja.py status ID [--wait] [--max-wait S]
  faceninja.py download ID [--formats glb,fbx,zip,extras,premium] [--texture-size 2k] [--scale measured] ... [--out DIR]
  faceninja.py batch DIR [--per-person-subfolders] [--yes] ...   (photos only)
  faceninja.py list [--all] | logout
  faceninja.py delete ID --yes             delete a head (one still being built is cancelled; its credits go back)
  faceninja.py photos ID [--download DIR | --zip FILE | --delete --yes]   a head's own photos
  faceninja.py webhooks [--add URL [--events ...] | --remove ID]           the account's webhook endpoints
  faceninja.py live ID [--new [--days N] [--label L] | --revoke LINK|all]  a head's private OBS stream links
  faceninja.py kit [--check] [--out DIR]   the Creator Kit (included with the first purchase)
  faceninja.py buy [PACK] [--promo CODE] [--wait]   a payment page link for credits (the user pays on it); no PACK: the packs
  faceninja.py purchases [--all] | referral         the purchase history (no invoices); the invite link
  faceninja.py update [--check | --rollback]  update the skill now (it also updates itself, at most hourly)
  faceninja.py guidance                     the server's current rules and notices for agents
  faceninja.py attest [--check | --revoke]  the user's promise about the photos, asked once per computer (see below)
  faceninja.py confirm ID [--confirmed-by-user | --decline] [--wait]   answer a paused head's confirmation (exit 76)
  faceninja.py choose ID --continue --confirmed-by-user [--wait] | --cancel   a head that asks about a photo (exit 77)

Before the first head on a computer the user must confirm, themselves, that they have the right to use the photos and
the consent of each person shown, that everyone shown is 18 or older, and that they follow the Content & Likeness
Policy. In a terminal `attest` (or the first `make`/`batch`) asks; an AI agent shows the user the text, asks, and only
after the user says yes runs `attest --confirmed-by-user`. Never confirm on the user's behalf.

Every command first checks (at most once an hour) whether faceninja.net has a newer skill. If so it downloads the
skill's files, checks their SHA-256, swaps them in (the old ones stay in .previous/), says so, and runs the command
with the new code. FACENINJA_NO_AUTOUPDATE=1 turns that off. It only ever writes inside the skill's own folder.

Add --json for one machine-readable JSON object on stdout (progress goes to stderr).
The API key comes from FACENINJA_API_KEY, else from the credentials file `login` writes
(~/.config/faceninja/credentials.json, %APPDATA%\\FaceNinja\\credentials.json on Windows). Keys are never printed.

Exit codes: 0 ok, 1 error, 2 bad usage, 3 needs the user's confirmation (--yes, or `attest`), 4 not signed in or sign-in refused,
5 not enough credits on the balance, 6 the head failed (its credits go back to your balance), 75 still running or still waiting (run the command again),
76 the head waits for the user's confirmation about the person in the photos (show them the statement; see `confirm`),
77 the head waits for the user's choice: a photo may show a different person (continue without it, or cancel; see `choose`).
"""
import argparse
import calendar
import hashlib
import datetime
import http.client
import json
import math
import mimetypes
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from pathlib import Path

__version__ = "1.10.3"  # 1.10.3: a completed head whose photos did not show the face from both sides says so (side_photos): what
                        #        the photos showed, which photos were not used and why, and what one more photo would do in a new
                        #        head. Shown as the server words it. Older servers never send it.
                        # 1.10.2: a refused upload may carry kind small_face (the face is too small to judge: a closer photo); shown as
                        #        the server words it, like every kind. Older servers never send it.
                        # 1.10.1: a face with too few pixels to read: face_too_small shows each photo with the face's width and
                        #        the width needed (error.photos), how to replace it and the photo-tips link (error.hint); a completed head made
                        #        without such a photo says so (photos_left_out). Older servers send neither: nothing changes.
                        # 1.10.0: the refusal back-off (429 rate_limited, kind refused_requests: too many of the account's requests were
                        #        refused in the last hour): waits the server's clock once (up to a minute) and retries once, then stops
                        #        with retry_after_s, next_eligible_at and reason_counts in the error (never a loop); too_many_failures
                        #        and upload_paused carry next_eligible_at too. Servers before it never send the kind.
                        # 1.9.1: a head whose photo may show a different person stops as awaiting_photo_choice (exit 77) instead of
                        #        failing; choose ID --continue --confirmed-by-user (built from the other photos, no new charge,
                        #        maybe less accurate) or --cancel (credits back). Older servers never send that status.
                        # 1.9.0: what Factory does, from the command line too: delete (cancels a head still being built),
                        #        make/batch --no-groom and --stubble, download --formats with the head's extras (preview, render, groom,
                        #        groom_md, match, masks, cameras, extras) and premium (the premium preview's images; a server without
                        #        the route says so), download --texture-size/--texture/--normal-map/--cornea/--scale (the file options),
                        #        photos (list, save, ZIP, delete), webhooks, live (OBS links), kit (the Creator Kit), list --all,
                        #        buy (a payment page link the user pays on; --wait), purchases (no invoices), referral. Commands
                        #        that need a newer server say so (404 "No route") and change nothing.
                        # 1.8.4: guidance only: SKILL.md says 14 free sample heads (eight Real-life detail, six Creator style); 1.8.3: guidance only: SKILL.md and reference/api.md tell the person to take off glasses (even clear ones), hats and
                        #        face jewellery and to keep hair off the face before the photos. Commands are unchanged.
                        # 1.8.2: status, make and batch say when a head that is still processing has its 3D preview ready (viewer_ready_at);
                        #        nothing else changes: the formats still wait for completed (a file asked for too early is exit 75 head_not_ready).
                        # 1.8.1: reference only (the optional account profile).
                        # 1.8.0: make takes --sex auto|female|male: the person's sex for the neck, shoulders and groom recipe (auto, the
                        #        default, reads it from the photos and sends nothing). make --main PHOTO makes that photo the main one
                        #        (main_photo_id); without it, a first photo turned 25 degrees or more next to a front photo gets a note
                        #        (the builder then uses the front photo by itself).
                        # 1.7.0: make and batch take --refine (0 to 30) and --makeup LOOK [--makeup-option KEY=VALUE ...]; download takes
                        #        --makeup (a look on a finished head: one a head, free during the beta; builders_busy is exit 75) and
                        #        --version N (an earlier version of the head); status shows the head's versions and its look.
                        # 1.6.1: SKILL.md says when scan is switched off (not_available).
                        # 1.6.0: credits: the balance, every cost and the confirmation rule are shown in credits with the heads next to
                        #        them ("500 credits (5 heads)"; 1 head = 100 credits, USD 9.99 per 100 credits). The CLI divides by the server's
                        #        own prices.credits_per_head (else prices.head, which older servers set to 1500) and takes the dollar price from
                        #        prices.price_per_head (else credits / credits_per_usd). Commands and exit codes are unchanged.
                        # 1.5.2: an unsure public-figure check pauses the head as awaiting_confirmation; make/status --wait stop with exit 76 and show
                        #        the statement; new `confirm ID --confirmed-by-user` (or --decline) answers it, then --wait resumes and downloads
                        # 1.5.1: docs only: the master is kept 90 days (was 1 year) in reference/api.md
                        # 1.5.0: `samples` lists the free sample heads only; they download on the website only (samples --download
                        #        answers samples_web_only and names the samples page); whoami shows the terms state from
                        #        /v1/account, and make/batch stop before uploading when the account must accept new terms;
                        #        a photo over 2048 px on the long side is uploaded as a JPEG copy at 2048 px (photo_conversion_required)
                        # 1.4.15: status lines show the stage and the expected finish (stage_detail, eta_at, eta_low/high)
                        # 1.4.13: a photo the upload check refuses is photo_not_accepted; --json errors carry its kind
                        # 1.4.12: docs only: sign-up on faceninja.net is open to anyone (no invitation)
                        # 1.4.11: docs only: the Creator Kit is included with the first purchase
                        # 1.4.10: docs only: the scan shooting advice follows the capture check (about 20 to 30 degrees to
                        #         each side at least; about 9 photos within 60 degrees of the front measure best)
                        # 1.4.9: where auto-reload is not offered (Link), balance says so and names the one-click top-up
                        # 1.4.8: balance and costs are printed in heads ("4.25 heads", "1 head (USD 15)" in the old unit), from the `heads` field of
                        #        /v1/account (older servers: credits / prices.head); the JSON keeps `credits` and adds `heads`
                        # 1.4.7: automatic checks: hints for the refusals public_figure and likeness_unverified; neutral
                        #        wording for a head that waits on its Factory page; the balance without a dollar value
                        # 1.4.6: docs only: the scan capture check's new issue code `glasses` (major; take them off and shoot again)
                        # 1.4.5: make --scan: a scan (beta) from 2 to 15 photos of one session; prints the capture check of a
                        #        scan head (a scan from one video follows the server's switch, prices.scan_video)
                        # 1.4.4: the removed head kind is gone from the script; old options answer one short error
                        # 1.4.2: MIT licence (LICENSE file in the package; installers and updates carry it); help and docs cover
                        #        heads from your own photos only
                        # 1.4.1: refreshed photo-head instructions and links; example polling loops stop on a status that needs the user.
                        # 1.4.0: says "test mode" on the test environment; `samples` lists without signing in
                        # 1.3.0: the user's attestation for the photos, asked once per computer and sent with every head; `samples` (the
                        #        free sample heads); heads take 10 to 20 minutes (hints, waiting text), hints for greyscale and blurry photos;
                        # 1.2.0: updates itself, shows the server's guidance; 401 is exit 4 everywhere, downloads retry and resume,
                        #        no tracebacks, long Retry-After fails fast (1.1.1); 1.1.0: formats made on request are waited for

DEFAULT_BASE = "https://faceninja.net"
MAX_PHOTOS = 15
USED_PHOTOS = 8             # up to 8 photos make the head; with more, the server picks the 8 that show the most directions
REFINE_MAX = 30             # options.refine: a whole percent, 0 (default: exactly as in the photos) to 30
MAKEUP_LOOKS = ("none", "natural", "cloud", "glass", "clean", "soft_glam", "latte", "flush", "douyin", "smoky", "groomed")
MAKEUP_OPTION_KEYS = ("intensity", "tone", "tone_amount", "coverage", "lip_color", "blush_color")
MAX_PHOTO_BYTES = 25 * 1024 * 1024
BATCH_CONFIRM_ABOVE = 5
HEAD_CREDITS = 100   # credits in one head; the CLI always uses the server's own prices.credits_per_head (older servers: 1500)
FORMATS = {"glb": "glb", "fbx": "fbx", "obj": "obj", "stl": "stl", "ply": "ply", "zip": "metahuman_zip", "metahuman_zip": "metahuman_zip"}
ALL_FORMATS = ["glb", "fbx", "obj", "stl", "ply", "metahuman_zip"]
# 1.9.0: the extra files a finished head lists in `assets` (and a scan's cameras), as Factory shows them: --formats takes their
# names too, `extras` is every one the head has. They are files as they were delivered: no ARKit choice and no file options.
ASSET_KINDS = {"preview": "preview_glb", "preview_glb": "preview_glb", "render": "render_front", "render_front": "render_front",
               "groom": "groom_json", "groom_json": "groom_json", "groom_md": "groom_md", "match": "metahuman_match",
               "metahuman_match": "metahuman_match", "masks": "texture_masks", "texture_masks": "texture_masks",
               "cameras_json": "cameras_json", "cameras_gltf": "cameras_gltf"}
EXTRA_ALIASES = {"extras": None, "cameras": ("cameras_json", "cameras_gltf")}
# 1.9.0: the premium hair & outfit preview images (two views), when the server makes them for the head
PREMIUM_KIND = "premium_preview"
# 1.9.0: file options for a model format (the API's file variants), and the formats each one shapes
FILE_OPTIONS = {"texture_size": ("1k", "2k", "4k"), "texture": ("jpg", "png", "none"), "normal_map": ("opengl", "directx"),
                "cornea": ("blend", "transmission", "none"), "scale": ("standard", "measured")}
FILE_OPTION_DEFAULTS = {"texture_size": "4k", "texture": "jpg", "normal_map": "opengl", "cornea": "blend", "scale": "standard"}
FILE_OPTIONS_APPLY = {"glb": ("texture", "normal_map", "texture_size", "cornea", "scale"), "fbx": ("texture", "normal_map", "texture_size", "cornea", "scale"),
                      "obj": ("texture", "normal_map", "texture_size", "cornea", "scale"), "stl": ("scale",), "ply": ("scale",), "metahuman_zip": ()}
WEBHOOK_EVENTS = ("head.completed", "head.failed", "head.awaiting_confirmation", "head.awaiting_photo_choice")
IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp",
               ".heic": "image/heic", ".heif": "image/heif", ".avif": "image/avif"}
# a scan (scan_reconstruction): 2 to 15 photos of one session, or one video of a slow head turn
SCAN_PHOTOS_MIN = 2
VIDEO_TYPES = {".mp4": "video/mp4", ".mov": "video/quicktime", ".m4v": "video/x-m4v", ".webm": "video/webm", ".mkv": "video/x-matroska"}
MAX_VIDEO_BYTES = 200 * 1024 * 1024
FOCAL_MM = (1, 2000)        # --focal-length: a 35 mm-equivalent focal length in mm, as the API takes it
SCAN_FLAGS = ("--scan", "--focal-length", "--texture", "--no-cleanup")
SCAN_TIPS = "/photo-tips#scan"
# A scan from one video: the published script keeps one line of each pair below, the first while FaceNinja offers scans
# from a video, the second while it does not.
# Whether a video is taken is the server's answer (prices.scan_video in /v1/account), asked before anything is sent.
OR_VIDEO = ""
SCAN_WHAT = "2 to 15 photos of one session"
VIDEO_TYPES_TEXT = ""
BATCH_SKIPPED = "Skipped {} file(s) that are not photos: batch makes heads from photos only."
VIDEO_CLOSED = "Scans from a video are not available yet; make the scan from 2 to {} photos of one session with --scan."
UPLOAD_TRIES = 3            # a video upload cut short is sent again from the start (its link lasts an hour)
FINAL = ("completed", "failed", "deleted")
USER_WAITS = ("awaiting_confirmation", "awaiting_photo_choice")   # 1.9.1: statuses only the user can move on
STATE_FILE = ".faceninja.json"
DOWNLOAD_TRIES = 3          # a download cut short is retried (and resumed) this many times, with a fresh link each time
LONG_RETRY_AFTER_S = 90     # a server that asks for a longer pause than this is not waited for: the command fails and says how long
BACKOFF_WAIT_MAX_S = 75     # 1.10.0: the refusal back-off's wait (1 to 60 s) is waited for once, up to this; longer is reported
BACKOFF_FIELDS = ("next_eligible_at", "reason_counts", "refusals", "counted", "room", "window_s", "failed_in_window")

EXIT_OK, EXIT_ERROR, EXIT_USAGE, EXIT_CONFIRM, EXIT_AUTH, EXIT_CREDITS, EXIT_FAILED, EXIT_PENDING = 0, 1, 2, 3, 4, 5, 6, 75
EXIT_LIKENESS = 76   # the head waits for the user's confirmation about the person in the photos
EXIT_PHOTO_CHOICE = 77   # 1.9.1: the head waits for the user's choice: a photo may show a different person

# The promise the user makes once per computer. A new version asks again.
ATTESTATION_VERSION = "2026-10-25"
ATTESTATION_TEXT = ("For every head I make with FaceNinja on this computer: I have the right to use the photos and the consent of each "
                    "person shown; they are 18 or older; I will follow the Content & Likeness Policy.")
ATTESTATION = {"rights_and_consent": True, "adult": True}


class FNError(Exception):
    def __init__(self, message, code="error", hint=None, exit_code=EXIT_ERROR, status=None, request_id=None, data=None):
        super().__init__(message)
        self.message, self.code, self.hint, self.exit_code = message, code, hint, exit_code
        self.status, self.request_id, self.data = status, request_id, data


# ---- output ----------------------------------------------------------------------------------------------------------

class Out:
    """Human lines on stdout, or (with --json) progress on stderr and one JSON object on stdout."""

    current = None   # the command's Out, for notes that come from the HTTP layer (test mode)

    def __init__(self, as_json):
        self.json = as_json
        self.extra = {}   # added to the JSON result: skill updates, guidance notices, test mode
        Out.current = self

    def say(self, *parts):
        print(" ".join(str(p) for p in parts), file=sys.stderr if self.json else sys.stdout, flush=True)

    def note(self, *parts):
        """A line for the person or agent on stderr, also without --json (stdout keeps the command's own output)."""
        print(" ".join(str(p) for p in parts), file=sys.stderr, flush=True)

    def result(self, data, human=None):
        if self.json:
            print(json.dumps(dict(data, **self.extra) if isinstance(data, dict) else data, indent=2), flush=True)
        elif human:
            print(human, flush=True)


def num(n):
    return "{:,}".format(int(n or 0))


def usd(amount):
    return "${:,.2f}".format(amount or 0)


def usd_short(amount):
    """$50 for a whole number of dollars, else $9.99 (rounded to cents first, so 9.99 * 5 is $49.95)."""
    amount = round(float(amount or 0), 2)
    return "${:,.0f}".format(amount) if amount == int(amount) else "${:,.2f}".format(amount)


def _clean(h):
    return int(h) if h == int(h) else h


def heads_of(units, per_head=HEAD_CREDITS):
    """A balance in heads: the credits / the server's credits per head, cut toward zero at two decimals, so it never
    overstates (425 -> 4.25, 1 -> 0.01, -500 -> -5; 6,375 on a server that counts 1,500 to a head -> 4.25). The server's `heads`
    field is the same number; this is for servers without it."""
    per = int(per_head) if per_head and per_head > 0 else HEAD_CREDITS
    c = int(units or 0)
    cents = abs(c) * 100 // per
    return _clean(-cents / 100.0 if c < 0 else cents / 100.0)


def heads_text(h):
    """'4.25 heads', '1 head', '0 heads' (English plural rules; a plain hyphen for a minus, for Windows consoles)."""
    h = float(h or 0)
    n = "{:,.2f}".format(abs(h)).rstrip("0").rstrip(".")
    return "{}{} {}".format("-" if h < 0 else "", n, "head" if abs(h) == 1 else "heads")


def credits_text(units, per_head=HEAD_CREDITS):
    """'500 credits (5 heads)', '100 credits (1 head)', '1 credit (0.01 heads)': credits first, the heads they make next to them."""
    c = int(units or 0)
    return "{}{:,} {} ({})".format("-" if c < 0 else "", abs(c), "credit" if abs(c) == 1 else "credits", heads_text(heads_of(c, per_head)))


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def balance_heads(acct, per_head):
    """The spendable balance in heads: the response's `heads`, else `credits` / `prices.head`."""
    return _clean(acct["heads"]) if _number(acct.get("heads")) else heads_of(acct.get("credits"), per_head)


def held_heads(acct, per_head):
    """The heads held by heads still being built: the response's `held_heads`, else `held_credits` / `prices.head`."""
    return _clean(acct["held_heads"]) if _number(acct.get("held_heads")) else heads_of(acct.get("held_credits"), per_head)


def key_prefix(key):
    return (key or "")[:12] + "..."


# ---- configuration and credentials -----------------------------------------------------------------------------

def config_dir():
    if os.environ.get("FACENINJA_CONFIG_DIR"):
        return Path(os.environ["FACENINJA_CONFIG_DIR"])
    if os.name == "nt":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "FaceNinja"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "faceninja"


def write_private(path, data):
    """JSON readable by the owner only (0600); the folder is made 0700 if we create it."""
    if not path.parent.exists():
        path.parent.mkdir(parents=True)
        try:
            os.chmod(path.parent, 0o700)
        except OSError:
            pass
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    try:
        os.chmod(str(tmp), 0o600)
    except OSError:
        pass
    os.replace(str(tmp), str(path))


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def norm_base(base):
    return (base or DEFAULT_BASE).strip().rstrip("/")


def load_credentials(base):
    """(key, source): the environment first, then the credentials file if it was made for this server."""
    env = (os.environ.get("FACENINJA_API_KEY") or "").strip()
    if env:
        return env, "FACENINJA_API_KEY"
    path = config_dir() / "credentials.json"
    c = read_json(path)
    if c and c.get("api_key") and norm_base(c.get("base_url")) == base:
        return c["api_key"], str(path)
    return None, None


def detect_client():
    e = os.environ
    if e.get("FACENINJA_CLIENT"):
        agent = e["FACENINJA_CLIENT"]
    elif e.get("CLAUDECODE") or e.get("CLAUDE_CODE_ENTRYPOINT"):
        agent = "Claude Code"
    elif any(k.startswith("CODEX_") for k in e):
        agent = "Codex"
    elif e.get("CURSOR_AGENT") or e.get("CURSOR_TRACE_ID"):
        agent = "Cursor"
    elif e.get("GEMINI_CLI"):
        agent = "Gemini CLI"
    elif any(k.startswith("OPENCLAW") for k in e):
        agent = "OpenClaw"
    elif any(k.startswith("AIDER_") for k in e):
        agent = "Aider"
    else:
        agent = "FaceNinja CLI"
    host = (socket.gethostname() or "").split(".")[0][:40] or None
    return {"agent": agent, "host": host, "os": platform.system() or None, "version": __version__}


# ---- HTTP ------------------------------------------------------------------------------------------------------------

class Api:
    def __init__(self, base, key=None, out=None):
        self.base, self.key, self.out = base, key, out
        self.ua = "faceninja-skill/{} (Python {}; {})".format(__version__, platform.python_version(), platform.system())

    def call(self, method, path, body=None, raw=None, content_type=None, headers=None, auth=True, timeout=60, retries=4, ok=(200, 201, 202)):
        """Returns (status, data, headers). Retries rate limits and transient failures; raises FNError otherwise."""
        url = path if path.startswith("http") else self.base + path
        h = {"Accept": "application/json", "User-Agent": self.ua, "FaceNinja-Skill-Version": __version__}
        h.update(headers or {})
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            h["Content-Type"] = "application/json"
        elif raw is not None:
            data = raw
            h["Content-Type"] = content_type or "application/octet-stream"
        if auth:
            if not self.key:
                raise not_signed_in(self.base)
            h["Authorization"] = "Bearer " + self.key
        attempt = 0
        backoff_waited = False   # 1.10.0: the refusal back-off is waited for once per call
        while True:
            attempt += 1
            req = urllib.request.Request(url, data=data, method=method, headers=h)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as res:
                    text = res.read().decode("utf-8", "replace")
                    note_skill_headers(self.base, url, res.headers)
                    return res.status, parse_json(text, res.status, self.base), res.headers
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace")
                note_skill_headers(self.base, url, e.headers)
                try:
                    payload = json.loads(text) if text.strip() else None
                except ValueError:
                    payload = None
                if e.code in ok:
                    return e.code, payload, e.headers
                err = (payload or {}).get("error") if isinstance(payload, dict) else None
                err = err if isinstance(err, dict) else {}
                retry_after = _int(e.headers.get("Retry-After"), 0)
                if e.code == 426 and err.get("code") == "skill_update_required":
                    raise FNError(err.get("message") or "This skill is too old for the API.", code="skill_update_required", status=426,
                                  hint=err.get("hint") or "Run: python faceninja.py update", request_id=err.get("request_id"))
                if e.code == 401 and auth:
                    # a revoked or unknown key is "sign in again" (exit 4) on every command, not only on the first call
                    raise FNError(err.get("message") or "The API key is not valid any more (revoked?).", code=err.get("code") or "unauthorized",
                                  exit_code=EXIT_AUTH,
                                  hint="Run: python faceninja.py login --force" + ("   (first unset FACENINJA_API_KEY: it wins over the saved key)" if os.environ.get("FACENINJA_API_KEY") else ""),
                                  status=401, request_id=err.get("request_id"))
                # 1.10.0: the refusal back-off: the account's requests keep being refused, so new heads and uploads wait 1 s, 2 s,
                # 4 s ... (up to 60 s). Wait the server's clock once and send the same request once more; a second refusal is
                # reported with the numbers, so the agent fixes the photos instead of retrying in a loop.
                if e.code == 429 and err.get("kind") == "refused_requests":
                    wait = backoff_wait(err, retry_after)
                    if not backoff_waited and wait <= BACKOFF_WAIT_MAX_S:
                        backoff_waited = True
                        if self.out:
                            self.out.say("  {} Waiting {} s, then trying once more.".format(plain(err.get("message") or "Too many refused requests.", 300), wait))
                        time.sleep(wait)
                        continue
                    raise FNError(err.get("message") or "Too many refused requests from this account.", code="rate_limited", status=429,
                                  hint=(err.get("hint") or "") + ("" if err.get("hint") else "Change the refused photos, then try again after next_eligible_at."),
                                  request_id=err.get("request_id"),
                                  data=dict({"retry_after": wait, "kind": "refused_requests"}, **{k: err[k] for k in BACKOFF_FIELDS if k in err}))
                # a re-download limit lasts hours, and a long Retry-After (the per-network sign-in limit says 10 minutes) would run
                # past an agent's shell timeout in silence: say so instead of retrying
                if (attempt <= retries and (e.code == 429 or e.code in (500, 502, 503, 504)) and err.get("code") not in ("redownload_limited", "makeup_limit")
                        and retry_after <= LONG_RETRY_AFTER_S):
                    wait = min(max(retry_after, 2 ** attempt), 60)
                    if self.out:
                        self.out.say("  server answered {} ({}); retrying in {} s".format(e.code, err.get("code") or "busy", wait))
                    time.sleep(wait)
                    continue
                hint = err.get("hint")
                if e.code == 429 and not hint:
                    hint = "Wait {} s, then run the same command again.".format(retry_after) if retry_after else "Wait a minute, then run the same command again."
                raise FNError(err.get("message") or "HTTP {} from {}".format(e.code, path), code=err.get("code") or "http_{}".format(e.code),
                              hint=hint, status=e.code, request_id=err.get("request_id"),
                              data=dict({"retry_after": retry_after}, **({"kind": err["kind"]} if err.get("kind") else {}),
                                        # 1.5.0: terms_not_accepted names the version to accept and where
                                        **{k: err[k] for k in ("terms_version", "accepted_version", "terms_url", "terms_changes", "accept_url") if k in err},
                                        # 1.7.0: makeup_limit lists the looks already made
                                        **{k: err[k] for k in ("limit", "looks") if k in err},
                                        # 1.10.0: too_many_failures / upload_paused say when (next_eligible_at)
                                        **{k: err[k] for k in BACKOFF_FIELDS if k in err}))
            except (urllib.error.URLError, http.client.HTTPException, OSError) as e:   # URLError, a cut-off answer (IncompleteRead), TLS and socket errors
                if attempt <= retries:
                    wait = min(2 ** attempt, 30)
                    if self.out:
                        self.out.say("  cannot reach {} ({}); retrying in {} s".format(self.base, getattr(e, "reason", e), wait))
                    time.sleep(wait)
                    continue
                raise FNError("Cannot reach {}: {}".format(self.base, getattr(e, "reason", e)), code="network",
                              hint="Check the connection, or FACENINJA_API_BASE if you changed the server.")

    def download(self, url, dest, expect_bytes=None, expect_sha=None, auth=False):
        """GET a signed link (never with the API key) into dest, checking size and SHA-256. A transfer cut short keeps its
        `.part` file and raises download_failed; the next call resumes it with an HTTP Range request. dest only appears
        once the file is complete and its checksum matches. 1.9.0: auth=True sends the key, to FaceNinja's own API paths only
        (a head's photo ZIP is streamed by the API itself, not by a signed link)."""
        tmp = dest.with_name(dest.name + ".part")
        have = tmp.stat().st_size if tmp.exists() else 0
        if have and (not expect_bytes or have >= expect_bytes):
            tmp.unlink()    # not the start of this file
            have = 0
        headers = {"User-Agent": self.ua}
        if auth and self.key and url.startswith(self.base + "/v1/"):
            headers["Authorization"] = "Bearer " + self.key
        if have:
            headers["Range"] = "bytes={}-".format(have)
        h = hashlib.sha256()
        n = 0
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as res:
                if have and res.status == 206 and (res.headers.get("Content-Range") or "").startswith("bytes {}-".format(have)):
                    with open(str(tmp), "rb") as f:
                        for chunk in iter(lambda: f.read(1 << 20), b""):
                            h.update(chunk)
                    n, mode = have, "ab"
                else:
                    mode = "wb"      # no earlier part, or the server sent the whole file again
                with open(str(tmp), mode) as f:
                    while True:
                        chunk = res.read(1 << 20)
                        if not chunk:
                            break
                        f.write(chunk)
                        h.update(chunk)
                        n += len(chunk)
        except urllib.error.HTTPError as e:
            if e.code == 416 and tmp.exists():
                tmp.unlink()
            raise FNError("Download failed: HTTP {}".format(e.code), code="download_failed", status=e.code, hint="Run download again; links are fresh each time.")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            raise FNError("Download interrupted after {} bytes: {}".format(num(tmp.stat().st_size if tmp.exists() else 0), getattr(e, "reason", e)),
                          code="download_failed", hint="Run download again; it resumes where it stopped.")
        if expect_bytes and n < expect_bytes:
            raise FNError("Download cut short: {} of {} bytes.".format(num(n), num(expect_bytes)), code="download_failed", hint="Run download again; it resumes where it stopped.")
        if (expect_bytes and n != expect_bytes) or (expect_sha and h.hexdigest() != expect_sha):
            tmp.unlink()
            raise FNError("Downloaded file is corrupted ({} bytes, checksum differs).".format(num(n)), code="download_corrupt", hint="Run download again.")
        os.replace(str(tmp), str(dest))
        return n, h.hexdigest()


    def location(self, path):
        """1.9.0: GET an API path that answers with a redirect to a signed link (the Creator Kit) and return that link,
        without following it (the link is fetched by download(), never with the key)."""
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        req = urllib.request.Request(self.base + path, method="GET", headers={"Accept": "application/json", "User-Agent": self.ua,
                                     "FaceNinja-Skill-Version": __version__, "Authorization": "Bearer " + (self.key or "")})
        try:
            with urllib.request.build_opener(NoRedirect).open(req, timeout=60) as res:
                raise FNError("Expected a download link from {}, got HTTP {}.".format(path, res.status), code="unexpected_answer")
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                return e.headers["Location"]
            text = e.read().decode("utf-8", "replace")
            try:
                err = (json.loads(text) or {}).get("error") if text.strip().startswith("{") else None
            except ValueError:
                err = None
            err = err if isinstance(err, dict) else {}
            raise FNError(err.get("message") or "HTTP {} from {}".format(e.code, path), code=err.get("code") or "http_{}".format(e.code),
                          hint=err.get("hint"), status=e.code, request_id=err.get("request_id"),
                          exit_code=EXIT_AUTH if e.code == 401 else EXIT_ERROR)

    def upload(self, slot, path, size):
        """PUT a file to an upload slot's link (POST /v1/photos/uploads), streamed from disk: exactly the headers the slot
        names plus Content-Length, never the API key (the link is the permission). A transfer cut short is sent again
        from the start; an answer that refuses the file is not."""
        headers = {str(k): str(v) for k, v in (slot.get("headers") or {}).items() if str(k).lower() != "content-length"}
        headers["Content-Length"] = str(size)
        headers.setdefault("User-Agent", self.ua)
        for attempt in range(1, UPLOAD_TRIES + 1):
            try:
                with open(str(path), "rb") as f:
                    body = Progress(f, size, path.name)
                    req = urllib.request.Request(slot["url"], data=body, method=str(slot.get("method") or "PUT").upper(), headers=headers)
                    with urllib.request.urlopen(req, timeout=120) as res:
                        res.read()
                    body.show(done=True)
                return
            except urllib.error.HTTPError as e:
                text = e.read().decode("utf-8", "replace")
                try:
                    err = (json.loads(text) or {}).get("error") if text.strip().startswith("{") else None
                except ValueError:
                    err = None
                err = err if isinstance(err, dict) else {}
                if e.code in (500, 502, 503, 504) and attempt < UPLOAD_TRIES:
                    reason = "HTTP {}".format(e.code)
                elif err.get("code"):     # FaceNinja refused the file itself (the video check runs on the stored bytes)
                    raise FNError(err.get("message") or "The upload of {} was refused: HTTP {}.".format(path.name, e.code), code=err["code"],
                                  status=e.code, request_id=err.get("request_id"), hint=err.get("hint"),
                                  data={"kind": err["kind"]} if err.get("kind") else None)
                else:                     # the storage link refused the transfer (expired, or a header it did not sign)
                    raise FNError("The upload of {} was refused: HTTP {}.".format(path.name, e.code), code="upload_failed", status=e.code,
                                  hint="Nothing was charged. Run the same command again; it asks for a new upload link.")
            except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
                reason = getattr(e, "reason", e)
                if attempt == UPLOAD_TRIES:
                    raise FNError("The upload of {} failed: {}".format(path.name, reason), code="upload_failed",
                                  hint="Nothing was charged. Check the connection, then run the same command again.")
            if self.out:
                self.out.note("  upload of {} interrupted ({}); sending it again ({}/{}) ...".format(path.name, reason, attempt, UPLOAD_TRIES - 1))
            time.sleep(2 * attempt)


class Progress:
    """A file on its way up: hands its bytes to the HTTP layer and says how far it got, on stderr (on a terminal one line
    that updates; otherwise a line at each quarter, so an agent's log stays short)."""

    def __init__(self, f, size, label):
        self.f, self.size, self.label, self.sent = f, size, label, 0
        self.tty = bool(sys.stderr and sys.stderr.isatty())
        self.quarter, self.shown_at = -1, 0.0

    def read(self, n=-1):
        left = self.size - self.sent        # never more than Content-Length, even if the file grew meanwhile
        b = self.f.read(left if n is None or n < 0 else min(n, left)) if left > 0 else b""
        self.sent += len(b)
        self.show()
        return b

    def show(self, done=False):
        pct = 100 * self.sent // max(1, self.size)
        line = "  uploading {}: {}% of {:.1f} MB".format(self.label, pct, self.size / 1e6)
        if self.tty:
            if done or time.time() - self.shown_at >= 0.5:
                self.shown_at = time.time()
                sys.stderr.write("\r" + line + ("\n" if done else ""))
                sys.stderr.flush()
        elif not done and pct < 100 and pct // 25 > self.quarter:
            self.quarter = pct // 25
            print(line, file=sys.stderr, flush=True)


def parse_json(text, status, base):
    """The JSON of an answer; a page that is not JSON (a captive portal, a proxy's error page) is an error, not a traceback."""
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except ValueError:
        raise FNError("{} answered HTTP {} with something that is not JSON (a proxy, captive portal or outage page?).".format(base, status),
                      code="bad_response", hint="Check the connection or FACENINJA_API_BASE, then run the command again.", status=status)


def backoff_wait(err, retry_after):
    """1.10.0: whole seconds until the server's clock for a refusal back-off: next_eligible_at, else Retry-After (at least 1)."""
    at = err.get("next_eligible_at")
    try:
        left = calendar.timegm(time.strptime(at, "%Y-%m-%dT%H:%M:%SZ")) - time.time() if at else 0
    except (TypeError, ValueError):
        left = 0
    return max(1, int(math.ceil(max(left, float(_int(err.get("retry_after_s"), 0)), float(retry_after or 0)))))


def _int(v, d):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


def not_signed_in(base):
    return FNError("Not signed in to {}.".format(base), code="not_signed_in", exit_code=EXIT_AUTH,
                   hint="Run: python faceninja.py login   (or set FACENINJA_API_KEY)")


def api_for(args, out, need_key=True):
    key, source = load_credentials(args.base)
    if need_key and not key:
        raise not_signed_in(args.base)
    api = Api(args.base, key, out)
    api.key_source = source
    return api


def account(api):
    try:
        return api.call("GET", "/v1/account")[1]
    except FNError as e:
        if e.status == 401:
            raise FNError("The saved API key is not valid any more (revoked?).", code="unauthorized", exit_code=EXIT_AUTH,
                          hint="Run: python faceninja.py login --force")
        raise


def terms_problem(a, base):
    """1.5.0: an FNError when /v1/account says the account has not accepted the current terms (heads would be refused with
    terms_not_accepted), so make and batch stop before uploading anything; None when they are current or the server is older."""
    t = a.get("terms") if isinstance(a, dict) else None
    if not isinstance(t, dict) or t.get("current") is not False:
        return None
    base = base.rstrip("/")
    url = t.get("url") or "{}/legal/terms-of-service".format(base)
    accept = t.get("accept_url") or "{}/factory".format(base)
    msg = ("FaceNinja's terms changed (version {}; this account accepted {}).".format(t.get("version"), t.get("accepted_version"))
           if t.get("accepted_version") else "This account has not accepted FaceNinja's terms (version {}) yet.".format(t.get("version")))
    hint = "Ask the user to read the terms at {} and accept them once at {} (one checkbox), then run this again. Nothing was uploaded.{}".format(
        url, accept, " What changed: {}".format(t["changes"]) if t.get("changes") else "")
    return FNError(msg, code="terms_not_accepted", exit_code=EXIT_CONFIRM, hint=hint, data={"terms": t})


def terms_line(a):
    t = a.get("terms") if isinstance(a, dict) else None
    if not isinstance(t, dict):
        return ""
    if t.get("current"):
        return "\nTerms: version {} accepted.".format(t.get("version"))
    return "\nTerms: version {} NOT accepted yet; heads are refused until the user accepts it at {} (terms: {}).{}".format(
        t.get("version"), t.get("accept_url"), t.get("url"), " What changed: {}".format(t["changes"]) if t.get("changes") else "")


def video_scans_open(api):
    """Whether the server takes a scan from one video now (prices.scan_video in /v1/account, the same switch
    as /api/me's; a server without the field takes none)."""
    return (account(api).get("prices") or {}).get("scan_video") is True


def head_price(acct):
    """(credits one head uses, its price in US dollars). The credits come from the server itself (`prices.credits_per_head`, else
    `prices.head`: 100 now, 1500 on older servers), so every division matches the server. The dollars are `prices.price_per_head`
    (9.99); a server without it gets credits / `credits_per_usd` (100 / 10.01, or 1500 / 100 on an older server), to cents."""
    p = acct.get("prices") or {}
    credits = HEAD_CREDITS
    for k in ("credits_per_head", "head"):
        if _number(p.get(k)) and p.get(k) >= 1:
            credits = int(p[k])
            break
    dollars = p.get("price_per_head")
    if not _number(dollars) or dollars <= 0:
        dollars = round(credits / float(p.get("credits_per_usd") or 10.01), 2)   # a server without price_per_head
    return credits, float(dollars)


def price_line(per_head, head_usd):
    """The line every balance and price shows: '1 head = 100 credits; USD 9.99 per 100 credits in every pack.'"""
    return "1 head = {:,} credits; {} per {:,} credits in every pack.".format(per_head, "USD " + usd_short(head_usd)[1:], per_head)


# ---- login / whoami / balance / logout ------------------------------------------------------------------------------

def cmd_login(args, out):
    api = Api(args.base, None, out)
    cdir = config_dir()
    pending_path = cdir / "pending-login.json"
    if os.environ.get("FACENINJA_API_KEY"):
        out.say("Note: FACENINJA_API_KEY is set and wins over the saved sign-in; unset it to use the key saved here.")
    key, source = load_credentials(args.base)
    if key and source != "FACENINJA_API_KEY" and not args.force:
        try:
            a = account(Api(args.base, key, out))
            return out.result({"ok": True, "status": "signed_in", "email": a.get("email"), "key_prefix": key_prefix(key), "credits": a.get("credits"), "heads": balance_heads(a, head_price(a)[0])},
                              "Already signed in to {} as {} (key {}). Use --force to sign in again.".format(args.base, a.get("email"), key_prefix(key)))
        except FNError as e:
            if e.exit_code != EXIT_AUTH:
                raise

    p = read_json(pending_path)
    fresh = False
    if not (p and norm_base(p.get("base_url")) == args.base and p.get("expires_at", 0) > time.time() + 15) or args.force_new:
        client = detect_client()
        name = args.client_name or "{}{}".format(client["agent"], " on " + client["host"] if client.get("host") else "")
        _, d, _ = api.call("POST", "/v1/device/code", body={"client_name": name, "client": client}, auth=False)
        p = {"base_url": args.base, "device_code": d["device_code"], "user_code": d["user_code"], "verification_uri": d["verification_uri"],
             "verification_uri_complete": d["verification_uri_complete"], "interval": d.get("interval", 5),
             "expires_at": time.time() + int(d.get("expires_in", 600)), "client_name": d.get("client_name", name)}
        write_private(pending_path, p)
        fresh = True

    left = int(p["expires_at"] - time.time())
    info = {"ok": True, "status": "pending", "user_code": p["user_code"], "verification_uri": p["verification_uri"],
            "verification_uri_complete": p["verification_uri_complete"], "expires_in": left, "client_name": p["client_name"]}
    msg = ("To sign in, open {}\nand approve the code {} (it expires in {} min). The page asks you to sign in to FaceNinja first if needed.\n"
           "The new API key will be named \"{}\".").format(p["verification_uri_complete"], p["user_code"], max(1, left // 60), p["client_name"])
    if fresh and not args.no_browser:
        try:
            if webbrowser.open(p["verification_uri_complete"]):
                msg += "\n(Opened the page in your browser.)"
        except Exception:
            pass
    if args.no_wait:
        return out.result(dict(info, tell_the_user="Open {} and approve the code {}.".format(p["verification_uri_complete"], p["user_code"]),
                               next="Send tell_the_user to the user as a message first, then run `faceninja.py login --json --max-wait 540` to wait for the approval."),
                          msg + "\nWhen it is approved, run: python faceninja.py login")
    out.say(msg)
    out.say("Waiting for approval...")

    interval = int(p.get("interval") or 5)
    deadline = time.time() + args.max_wait if args.max_wait else p["expires_at"] + 5
    while True:
        if time.time() + interval > deadline:
            raise FNError("Still waiting for the code {} to be approved.".format(p["user_code"]), code="authorization_pending",
                          exit_code=EXIT_PENDING, hint="Approve it at {}, then run login again.".format(p["verification_uri_complete"]))
        time.sleep(interval)
        try:
            _, tok, _ = api.call("POST", "/v1/device/token", body={"device_code": p["device_code"]}, auth=False, retries=2)
            break
        except FNError as e:
            if e.code == "authorization_pending":
                continue
            if e.code == "slow_down":
                interval = max(interval + 5, (e.data or {}).get("retry_after") or 0)
                continue
            if e.code in ("access_denied", "expired_token", "invalid_grant"):
                pending_path.unlink() if pending_path.exists() else None
                e.exit_code = EXIT_AUTH
                e.hint = "Run login again to get a new code." if e.code != "access_denied" else "The sign-in was denied in the browser."
            raise

    cred = {"base_url": args.base, "api_key": tok["access_token"], "key_id": tok.get("key_id"), "key_prefix": tok.get("key_prefix"),
            "key_name": tok.get("key_name"), "email": tok.get("email"), "created_at": tok.get("created_at")}
    path = cdir / "credentials.json"
    write_private(path, cred)
    pending_path.unlink() if pending_path.exists() else None
    out.result({"ok": True, "status": "signed_in", "email": tok.get("email"), "key_prefix": key_prefix(tok["access_token"]),
                "key_name": tok.get("key_name"), "credentials_file": str(path)},
               "Signed in as {}. API key {} (\"{}\") saved to {}".format(tok.get("email"), key_prefix(tok["access_token"]), tok.get("key_name"), path))


def cmd_whoami(args, out):
    api = api_for(args, out)
    a = account(api)
    price, _ = head_price(a)
    out.result({"ok": True, "email": a.get("email"), "account_id": a.get("id"), "key_prefix": key_prefix(api.key), "key_source": api.key_source,
                "base_url": args.base, "heads": balance_heads(a, price), "held_heads": held_heads(a, price), "credits": a.get("credits"),
                "held_credits": a.get("held_credits"), "head_price": price, "credits_per_head": price, "terms": a.get("terms")},
               "Signed in to {} as {}\nKey {} from {}\nBalance: {}{}".format(
                   args.base, a.get("email"), key_prefix(api.key), api.key_source, credits_text(a.get("credits"), price), terms_line(a)))


def auto_reload(api):
    """The account's auto-reload settings (None on a server without them)."""
    try:
        _, r, _ = api.call("GET", "/v1/account/auto-reload", retries=1)
        return r
    except FNError as e:
        if e.code in ("not_found", "method_not_allowed"):
            return None
        raise


def auto_reload_line(r, per_head=HEAD_CREDITS):
    if not r:
        return None, ""
    on = bool(r.get("enabled"))
    per_reload = (r.get("credits") or 0) + (r.get("bonus_credits") or 0)
    info = {"enabled": on, "state": r.get("state"), "threshold_heads": heads_of(r.get("threshold_credits"), per_head), "heads_per_reload": heads_of(per_reload, per_head),
            "threshold_credits": r.get("threshold_credits"), "amount_usd": r.get("amount"),
            "credits_per_reload": per_reload, "reloads_this_month": (r.get("this_month") or {}).get("reloads"),
            "max_reloads_per_month": r.get("max_reloads_per_month"), "max_usd_per_month": r.get("max_usd_per_month")}
    if not on and r.get("available") is False:
        # 1.4.9: heads sold through Link have no auto-reload; a low balance gets a one-click top-up the account holder confirms
        return info, ("\nAuto-reload: not offered. When the balance runs low, Factory > Billing offers a one-click credit purchase,"
                      " which the account holder confirms on the payment page.")
    if not on:
        why = {"declined": " (turned off after a declined payment)", "agreement_canceled": " (the payment method was removed)"}.get(r.get("off_reason") or "", "")
        return info, "\nAuto-reload: off{}. The account holder can turn it on in Factory > Billing.".format(why)
    cap = " Monthly limit reached until {}.".format(((r.get("this_month") or {}).get("resets_at") or "")[:10]) if r.get("state") == "cap_reached" else ""
    return info, ("\nAuto-reload: on. Below {} it buys {} for ${}; {} of {} top-ups used this month.{}\n"
                  "A head the balance cannot pay waits for the top-up (stage waiting_for_payment).").format(
        credits_text(r.get("threshold_credits"), per_head), credits_text(per_reload, per_head), r.get("amount"), info["reloads_this_month"] or 0, r.get("max_reloads_per_month"), cap)


def cmd_balance(args, out):
    api = api_for(args, out)
    a = account(api)
    price, head_usd = head_price(a)
    c = int(a.get("credits") or 0)
    bal, held = balance_heads(a, price), held_heads(a, price)
    ar, ar_text = auto_reload_line(auto_reload(api), price)
    out.result({"ok": True, "heads": bal, "held_heads": held, "credits": c, "held_credits": a.get("held_credits"), "head_price": price,
                "credits_per_head": price, "head_price_usd": head_usd, "heads_affordable": max(0, c) // price,
                "buy_url": args.base + "/factory#/billing", "auto_reload": ar},
               "{} on your balance: enough for {}. A head costs {}, {}.\n{}{}{}\nBuy credits: {}/factory#/billing".format(
                   credits_text(c, price), heads_text(max(0, c) // price), credits_text(price, price), usd_short(head_usd), price_line(price, head_usd),
                   "\nHeld by heads in progress: {}.".format(credits_text(a.get("held_credits") or 0, price)) if (a.get("held_credits") or held) else "", ar_text, args.base))


def cmd_logout(args, out):
    cdir = config_dir()
    path = cdir / "credentials.json"
    c = read_json(path)
    revoked = False
    if c and c.get("api_key") and not args.keep_key:
        try:
            Api(norm_base(c.get("base_url")), c["api_key"], out).call("DELETE", "/v1/keys/current", retries=1)
            revoked = True
        except FNError as e:
            if e.status == 401:
                revoked = True     # the server no longer knows the key: it is revoked already
            else:
                out.say("Could not revoke the key on the server ({}); revoke it in Factory > API keys.".format(e.message))
    for p in (path, cdir / "pending-login.json"):
        if p.exists():
            p.unlink()
    note = " FACENINJA_API_KEY is still set in your environment." if os.environ.get("FACENINJA_API_KEY") else ""
    out.result({"ok": True, "removed": bool(c), "revoked": revoked, "env_key_set": bool(os.environ.get("FACENINJA_API_KEY"))},
               ("Signed out: the saved key was {} and deleted.".format("revoked on the server" if revoked else "NOT revoked (still valid on the server)") if c else "No saved sign-in.") + note)


# ---- heads ------------------------------------------------------------------------------------------------------------

FORMATS_HELP = ("glb, fbx, obj, stl, ply, zip (MetaHuman ZIP) or all; extras: preview, render, groom, groom_md, match, masks, "
                "cameras, premium, or extras (every extra the head has)")


def parse_formats(s):
    """--formats → the file kinds to fetch. 1.9.0: the head's extra files (ASSET_KINDS), `cameras` (both camera files),
    `premium` (the premium preview's images) and `extras` (every extra file the head lists, resolved per head) too."""
    out = []
    for f in (s or "").replace(" ", "").lower().split(","):
        if not f:
            continue
        if f == "all":
            out.extend(ALL_FORMATS)
        elif f in FORMATS:
            out.append(FORMATS[f])
        elif f in ASSET_KINDS:
            out.append(ASSET_KINDS[f])
        elif f == "cameras":
            out.extend(EXTRA_ALIASES["cameras"])
        elif f in ("extras", "premium", PREMIUM_KIND):
            out.append("extras" if f == "extras" else PREMIUM_KIND)
        else:
            raise FNError("Unknown format {!r}. Use {}.".format(f, FORMATS_HELP), code="invalid_request", exit_code=EXIT_USAGE)
    return list(dict.fromkeys(out))


def parse_file_options(args):
    """1.9.0: download --texture-size/--texture/--normal-map/--cornea/--scale → the API's file options (defaults left out)."""
    o = {}
    for k in FILE_OPTIONS:
        v = getattr(args, k, None)
        if v is None:
            continue
        v = str(v).strip().lower()
        if v not in FILE_OPTIONS[k]:
            raise FNError("--{} is one of {}.".format(k.replace("_", "-"), ", ".join(FILE_OPTIONS[k])), code="invalid_request", exit_code=EXIT_USAGE)
        if v != FILE_OPTION_DEFAULTS[k]:
            o[k] = v
    return o


def file_options_for(fmt, opts):
    """The file options that shape `fmt` (the API refuses one that does not apply: field_not_applicable). Cornea on OBJ and
    FBX is only `none` (those formats carry no cornea material choice)."""
    keep = {k: v for k, v in (opts or {}).items() if k in FILE_OPTIONS_APPLY.get(fmt, ())}
    if fmt in ("obj", "fbx") and keep.get("cornea") not in (None, "none"):
        keep.pop("cornea")
    return keep


def parse_makeup(look, pairs, flag="--makeup"):
    """--makeup LOOK and --makeup-option KEY=VALUE ... -> (look, options) as the API takes them; (None, {}) without a look."""
    if not look:
        if pairs:
            raise FNError("--makeup-option needs --makeup LOOK.", code="invalid_request", exit_code=EXIT_USAGE)
        return None, {}
    look = look.strip().lower()
    if look not in MAKEUP_LOOKS:
        raise FNError("Unknown makeup look {!r}. Looks: {}.".format(look, ", ".join(MAKEUP_LOOKS)), code="invalid_request", exit_code=EXIT_USAGE)
    opts = {}
    for p in pairs or []:
        k, sep, v = p.partition("=")
        k, v = k.strip().lower().replace("-", "_"), v.strip()
        if not sep or k not in MAKEUP_OPTION_KEYS or not v:
            raise FNError("--makeup-option is KEY=VALUE with KEY one of {} (got {!r}).".format(", ".join(MAKEUP_OPTION_KEYS), p),
                          code="invalid_request", exit_code=EXIT_USAGE)
        if k in ("intensity", "tone_amount"):
            try:
                n = float(v)
            except ValueError:
                n = -1.0
            if not 0 <= n <= 1:
                raise FNError("makeup {} is a number from 0 to 1 (got {!r}).".format(k, v), code="invalid_request", exit_code=EXIT_USAGE)
            v = n
        opts[k] = v
    if look == "none" and opts:
        raise FNError("--makeup none takes no --makeup-option.", code="invalid_request", exit_code=EXIT_USAGE)
    return look, opts


def order_options(args):
    """The options --refine, --makeup, --sex, --no-groom and --stubble add to a new head (an empty dict without them)."""
    o = {}
    sex = (getattr(args, "sex", None) or "auto").strip().lower()   # 1.8.0: auto sends nothing (the request is the one it always was)
    if sex not in ("auto", "female", "male"):
        raise FNError("--sex is auto (read from the photos), female or male.", code="invalid_request", exit_code=EXIT_USAGE)
    if sex != "auto":
        if getattr(args, "scan", False):
            raise FNError("--sex applies to heads made from photos; a scan takes its neck and shoulders from the photos. Leave --sex out.",
                          code="field_not_applicable", exit_code=EXIT_USAGE)
        o["sex"] = sex
    refine = getattr(args, "refine", None)
    if refine is not None:
        if not 0 <= refine <= REFINE_MAX:
            raise FNError("--refine is a whole percent from 0 to {} (0: exactly as in the photos).".format(REFINE_MAX), code="invalid_request", exit_code=EXIT_USAGE)
        o["refine"] = refine
    # 1.9.0: --no-groom and --stubble, as Factory's Hair step sends them (left out: the request is the one it always was)
    if getattr(args, "no_groom", False):
        if getattr(args, "scan", False):
            raise FNError("--no-groom applies to heads made from photos; a scan makes no groom recipe. Leave --no-groom out.",
                          code="field_not_applicable", exit_code=EXIT_USAGE)
        o["groom"] = False
    stubble = getattr(args, "stubble", None)
    if stubble:
        if getattr(args, "scan", False) and getattr(args, "texture", None) == "raw":
            raise FNError("--stubble applies to the pbr texture; a raw texture is the skin as the photos show it. Leave --stubble out.",
                          code="field_not_applicable", exit_code=EXIT_USAGE)
        o["stubble"] = stubble
    look, mo = parse_makeup(getattr(args, "makeup", None), getattr(args, "makeup_option", None))
    if look and look != "none":
        o["makeup"] = look
        if mo:
            o["makeup_options"] = mo
    if o and getattr(args, "scan", False) and "makeup" in o:
        raise FNError("A scan cannot be ordered with a makeup look: make the scan, then add the look with download --makeup.",
                      code="field_not_applicable", exit_code=EXIT_USAGE)
    return o


def main_photo_arg(args, photos, scan):
    """1.8.0: --main PHOTO → that photo (one of the photos given); None without it."""
    m = getattr(args, "main", None)
    if not m:
        return None
    if scan:
        raise FNError("--main applies to heads made from photos; a scan uses every photo alike. Leave --main out.",
                      code="field_not_applicable", exit_code=EXIT_USAGE)
    want = Path(m).expanduser()
    for p in photos:
        if p == want or p.resolve() == want.resolve() or (not want.parent.name and p.name == want.name):
            return p
    raise FNError("--main {} is not one of the photos given.".format(m), code="invalid_request", exit_code=EXIT_USAGE,
                  hint="Name one of the photo files, e.g. --main {}".format(photos[0].name if photos else "front.jpg"))


def looks_like_image(path):
    """True when the first bytes are those of a JPEG, PNG, WebP, or HEIC/HEIF/AVIF file; a web page saved as photo.jpg is not."""
    with open(str(path), "rb") as f:
        b = f.read(16)
    return b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or (b[:4] == b"RIFF" and b[8:12] == b"WEBP") or b[4:8] == b"ftyp"


# 1.5.0: the API takes photos up to 2048 px on the long side (4,194,304 pixels); a larger one is 415 photo_conversion_required.
# The skill uploads a JPEG copy scaled to MAX_SIDE instead, made with a tool the computer has (standard library only here).
MAX_SIDE = 2048


def image_size(path):
    """(width, height) of a JPEG, PNG or WebP from its header, or None (HEIC/AVIF, or a header this cannot read)."""
    try:
        with open(str(path), "rb") as f:
            head = f.read(32)
            if head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR":
                return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
            if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
                kind, d = head[12:16], head[20:32]
                if kind == b"VP8X":
                    return int.from_bytes(d[4:7], "little") + 1, int.from_bytes(d[7:10], "little") + 1
                if kind == b"VP8L" and d[0] == 0x2f:
                    bits = int.from_bytes(d[1:5], "little")
                    return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
                if kind == b"VP8 ":
                    return int.from_bytes(d[6:8], "little") & 0x3fff, int.from_bytes(d[8:10], "little") & 0x3fff
                return None
            if head[:2] != b"\xff\xd8":
                return None
            f.seek(2)
            while True:
                b = f.read(1)
                while b and b != b"\xff":
                    b = f.read(1)
                while b == b"\xff":
                    b = f.read(1)
                if not b:
                    return None
                m = b[0]
                if m in (0xd8, 0x01) or 0xd0 <= m <= 0xd7:
                    continue
                n = int.from_bytes(f.read(2), "big")
                if 0xc0 <= m <= 0xcf and m not in (0xc4, 0xc8, 0xcc):
                    seg = f.read(5)
                    return int.from_bytes(seg[3:5], "big"), int.from_bytes(seg[1:3], "big")
                if n < 2:
                    return None
                f.seek(n - 2, 1)
    except (OSError, ValueError, IndexError):
        return None


def downscale_commands(src, dst):
    """The commands that can write `src` as a JPEG at most MAX_SIDE px on the long side, best first, among the tools found."""
    s, d, cmds = str(src), str(dst), []
    if sys.platform == "darwin" and shutil.which("sips"):
        cmds.append(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "92", "-Z", str(MAX_SIDE), s, "--out", d])
    fit = "{0}x{0}>".format(MAX_SIDE)
    if shutil.which("magick"):
        cmds.append(["magick", s, "-auto-orient", "-resize", fit, "-quality", "92", d])
    if os.name != "nt" and shutil.which("convert"):   # on Windows, convert.exe is the disk tool
        cmds.append(["convert", s, "-auto-orient", "-resize", fit, "-quality", "92", d])
    if shutil.which("ffmpeg"):
        cmds.append(["ffmpeg", "-y", "-loglevel", "error", "-i", s, "-frames:v", "1", "-q:v", "2", "-vf",
                     "scale=w='min({0},iw)':h='min({0},ih)':force_original_aspect_ratio=decrease".format(MAX_SIDE), d])
    return cmds


def downscaled_copy(src, tmpdir):
    """A JPEG copy of `src` at most MAX_SIDE px on the long side in `tmpdir`, or None when no tool on this computer can make one."""
    dst = Path(tmpdir) / (safe_name(Path(src).stem)[:80] + "-2048.jpg")
    for cmd in downscale_commands(src, dst):
        try:
            r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
        except (OSError, subprocess.SubprocessError):
            continue
        size = image_size(dst) if r.returncode == 0 and dst.is_file() else None
        if size and max(size) <= MAX_SIDE:
            return dst
    return None


def conversion_error(p, size=None):
    what = " ({} x {} px)".format(*size) if size else ""
    return FNError("{}{} is larger than the API takes, and no image tool on this computer could scale it down.".format(p.name, what),
                   code="photo_conversion_required", exit_code=EXIT_USAGE,
                   hint="Export it as a JPEG at no more than {} px on the long side and use that file (or install ImageMagick or ffmpeg, "
                        "and the skill does it). Nothing was uploaded or charged.".format(MAX_SIDE))


def upload_photo(api, out, p, tmpdir):
    """POST /v1/photos with `p`, or with a JPEG copy at MAX_SIDE px when `p` is larger (before the upload when its header says
    so; after a 415 photo_conversion_required otherwise, for HEIC and AVIF), with a one-line notice."""
    size = image_size(p)
    send, converted = p, False
    if size and max(size) > MAX_SIDE:
        send = downscaled_copy(p, tmpdir)
        if not send:
            raise conversion_error(p, size)
        converted = True
        out.say("  {} is {} x {} px: uploading a JPEG copy at {} px on the long side.".format(p.name, size[0], size[1], MAX_SIDE))
    while True:
        q = urllib.parse.urlencode({"filename": p.name[:120]})
        ctype = "image/jpeg" if converted else IMAGE_TYPES[p.suffix.lower()]
        try:
            _, ph, _ = api.call("POST", "/v1/photos?" + q, raw=send.read_bytes(), content_type=ctype, timeout=180)
            return ph
        except FNError as e:
            if e.code != "photo_conversion_required" or converted:
                raise
            send = downscaled_copy(p, tmpdir)
            if not send:
                raise conversion_error(p, size)
            converted = True
            out.say("  {}: the API asked for a smaller copy; uploading a JPEG at {} px on the long side.".format(p.name, MAX_SIDE))


def looks_like_video(path):
    """True when the first bytes are those of an MP4, MOV or M4V (ISO-BMFF / QuickTime boxes) or a WebM or MKV (EBML) file."""
    with open(str(path), "rb") as f:
        b = f.read(12)
    return b[:4] == b"\x1a\x45\xdf\xa3" or b[4:8] in (b"ftyp", b"moov", b"mdat", b"wide", b"free", b"skip", b"pnot")


def file_start(path):
    with open(str(path), "rb") as f:
        start = f.read(24).decode("latin-1")
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in start)


def check_photos(paths, videos_ok=False):
    photos = []
    for p in paths:
        p = Path(p).expanduser()
        if p.is_dir():
            raise FNError("{} is a folder, not a photo.".format(p), code="invalid_request", exit_code=EXIT_USAGE,
                          hint="`make` takes photo files (1 to 15 of ONE person). One head per photo in a folder: python faceninja.py batch {}".format(p))
        if not p.is_file():
            raise FNError("No such photo: {}".format(p), code="invalid_request", exit_code=EXIT_USAGE)
        ext = p.suffix.lower()
        if ext not in IMAGE_TYPES:
            raise FNError("{}: use JPEG, PNG, WebP, HEIC/HEIF or AVIF{}.".format(p.name, VIDEO_TYPES_TEXT if videos_ok else ""),
                          code="unsupported_media_type", exit_code=EXIT_USAGE)
        size = p.stat().st_size
        if size < 1000 or size > MAX_PHOTO_BYTES:
            raise FNError("{}: {} bytes; a photo must be between 1 KB and 25 MB.".format(p.name, num(size)), code="invalid_request", exit_code=EXIT_USAGE,
                          hint="Downscale large photos to about 4000 px on the long side.")
        if not looks_like_image(p):
            raise FNError("{}: this is not an image file (it starts with {!r}), whatever its extension says.".format(p.name, file_start(p)),
                          code="unsupported_media_type", exit_code=EXIT_USAGE, hint="A download that failed often leaves a web page or an error text named photo.jpg. Get the real photo and try again.")
        photos.append(p)
    if not 1 <= len(photos) <= MAX_PHOTOS:
        raise FNError("A head takes 1 to {} photos of one person; got {}.".format(MAX_PHOTOS, len(photos)), code="invalid_request", exit_code=EXIT_USAGE)
    return photos


def check_make_files(paths, scan, base):
    """`make`'s files: (photos, None), or ([], video) for a scan from one video. What the API would refuse (a video with
    photos, two videos, a scan from one photo) stops here, before anything is uploaded or spent."""
    files = [Path(p).expanduser() for p in paths]
    videos = [p for p in files if p.suffix.lower() in VIDEO_TYPES]
    tips = "How to shoot a scan: {}{}".format(base, SCAN_TIPS)
    if not videos:
        photos = check_photos(files, videos_ok=True)
        if scan and len(photos) < SCAN_PHOTOS_MIN:
            raise FNError("A scan takes {} to {} photos of one session (9 to 15 work best){}; got {} photo.".format(SCAN_PHOTOS_MIN, MAX_PHOTOS, OR_VIDEO, len(photos)),
                          code="invalid_request", exit_code=EXIT_USAGE, hint=tips)
        return photos, None
    if len(videos) > 1:
        raise FNError("A scan takes one video; got {}.".format(len(videos)), code="invalid_request", exit_code=EXIT_USAGE,
                      hint="Send the one video that shows the slow head turn best. " + tips)
    if len(files) > 1:
        raise FNError("A scan takes one video, or {} to {} photos of one session, not both.".format(SCAN_PHOTOS_MIN, MAX_PHOTOS), code="invalid_request",
                      exit_code=EXIT_USAGE, hint="Send the video on its own, or only the photos. " + tips)
    v = videos[0]
    if not v.is_file():
        raise FNError("No such video: {}".format(v), code="invalid_request", exit_code=EXIT_USAGE)
    size = v.stat().st_size
    if size > MAX_VIDEO_BYTES:
        raise FNError("{}: {:.1f} MB; a video can be at most 200 MB.".format(v.name, size / 1024 / 1024), code="video_too_large", exit_code=EXIT_USAGE,
                      hint="Film 5 to 15 seconds of a slow head turn: as the phone saves it, that is well under 200 MB. " + tips)
    if size < 1000 or not looks_like_video(v):
        raise FNError("{}: this is not a video file (it starts with {!r}), whatever its extension says.".format(v.name, file_start(v)),
                      code="unsupported_media_type", exit_code=EXIT_USAGE, hint="Send the phone's original MP4 or MOV file.")
    return [], v


def parse_focal(s):
    """--focal-length: "auto", or one 35 mm-equivalent focal length in mm for every photo (or the whole video)."""
    t = str(s).strip().lower()
    if t == "auto":
        return "auto"
    try:
        mm = float(re.sub(r"\s*mm$", "", t))
    except ValueError:
        mm = None
    if mm is None or not FOCAL_MM[0] <= mm <= FOCAL_MM[1]:
        raise FNError("--focal-length is auto, or one number: the 35 mm-equivalent focal length in mm, {} to {} (a phone's main camera is "
                      "about 24 to 28); got {!r}.".format(FOCAL_MM[0], FOCAL_MM[1], s), code="invalid_request", exit_code=EXIT_USAGE)
    mm = round(mm, 2)
    return int(mm) if mm == int(mm) else mm


def scan_options(args, video):
    """The options of a scan for POST /v1/heads, or None for a head that is not a scan. A video always makes a scan.
    groom is never sent: a scan makes none."""
    given = [flag for flag, v in (("--focal-length", args.focal_length), ("--texture", args.texture), ("--no-cleanup", args.no_cleanup)) if v]
    if not (args.scan or video):
        if given:
            raise FNError("{} only appl{} to a scan: add --scan (2 to {} photos of one session{}).".format(
                " and ".join(given), "ies" if len(given) == 1 else "y", MAX_PHOTOS, OR_VIDEO), code="invalid_request", exit_code=EXIT_USAGE)
        return None
    opts = {"scan_reconstruction": True}
    if args.focal_length is not None:
        opts["focal_length"] = parse_focal(args.focal_length)
    if args.texture:
        opts["texture"] = args.texture
    if args.no_cleanup:
        if args.texture == "raw":
            raise FNError("--no-cleanup applies to the pbr texture only; a raw texture is the skin as the photos show it.", code="invalid_request",
                          exit_code=EXIT_USAGE)
        opts["cleanup"] = False
    return opts


def file_digest(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(photos, name, scan=None):
    h = hashlib.sha256((name or "").encode("utf-8"))
    for d in sorted(file_digest(p) for p in photos):
        h.update(d.encode())
    if scan:    # a scan of the same files is another head than a head from them
        h.update(json.dumps(scan, sort_keys=True).encode())
    return h.hexdigest()[:32]


def load_state(out_dir):
    s = read_json(out_dir / STATE_FILE) or {}
    s.setdefault("heads", {})
    return s


def save_state(out_dir, state):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / STATE_FILE).write_text(json.dumps(state, indent=2), encoding="utf-8")


# ---- the user's attestation -------------------------------------------------------------------------------------

def attestation_file():
    return config_dir() / "attestation.json"


def attestation_record(base):
    """The confirmation stored for this server and the current text, or None."""
    rec = (read_json(attestation_file()) or {}).get(base)
    return rec if isinstance(rec, dict) and rec.get("version") == ATTESTATION_VERSION else None


def policy_url(base):
    return "{}/legal/content-policy".format(base)


def attestation_needed(base, out):
    return FNError(
        "The user has not confirmed the attestation on this computer yet. Show them this text and ask them; do not answer for them: \"{}\" "
        "(policy: {}). Only after they say yes, run: python faceninja.py attest --confirmed-by-user".format(ATTESTATION_TEXT, policy_url(base)),
        code="attestation_required", exit_code=EXIT_CONFIRM,
        hint="In a terminal the user can also run `python faceninja.py attest` and answer the question themselves.",
        data={"attestation": ATTESTATION_TEXT, "version": ATTESTATION_VERSION, "policy": policy_url(base)})


def save_attestation(base, how):
    data = read_json(attestation_file()) or {}
    data[base] = {"version": ATTESTATION_VERSION, "confirmed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "how": how,
                  "text": ATTESTATION_TEXT}
    write_private(attestation_file(), data)
    return data[base]


def ask_in_terminal(out, base):
    """A person at a terminal answers the question themselves (never when stdin is not a terminal)."""
    if out.json or not (sys.stdin and sys.stdin.isatty()):
        return False
    print("\n" + ATTESTATION_TEXT + "\nPolicy: " + policy_url(base), file=sys.stderr)
    try:
        answer = input("Type yes to confirm: ").strip().lower()
    except EOFError:
        return False
    return answer in ("yes", "y")


def report_attestation(api, rec):
    """Record the confirmation with the account once per key (evidence of who confirmed it, on which computer)."""
    if rec.get("recorded_key") == key_prefix(api.key):
        return
    c = detect_client()
    try:
        api.call("POST", "/v1/account/attestation", body={"attestation": ATTESTATION, "client": {"agent": c.get("agent"), "host": c.get("host"), "version": __version__}})
    except FNError as e:
        if e.status in (404, 405):   # an older server: nothing to record there
            return
        raise
    data = read_json(attestation_file()) or {}
    if isinstance(data.get(api.base), dict):
        data[api.base]["recorded_key"] = key_prefix(api.key)
        write_private(attestation_file(), data)


def require_attestation(api, out):
    """Before anything is uploaded: the user's confirmation for this computer, asked in a terminal if there is one."""
    rec = attestation_record(api.base)
    if rec is None:
        if not ask_in_terminal(out, api.base):
            raise attestation_needed(api.base, out)
        rec = save_attestation(api.base, "terminal")
        out.say("Thank you: confirmed for this computer.")
    report_attestation(api, rec)


def cmd_attest(args, out):
    rec = attestation_record(args.base)
    if args.revoke:
        data = read_json(attestation_file()) or {}
        data.pop(args.base, None)
        write_private(attestation_file(), data)
        return out.result({"ok": True, "attested": False}, "Forgotten: the next head asks again.")
    if args.check:
        if rec:
            return out.result({"ok": True, "attested": True, "version": rec["version"], "confirmed_at": rec.get("confirmed_at"), "text": ATTESTATION_TEXT},
                              "Confirmed on this computer on {} (version {}).".format(rec.get("confirmed_at"), rec["version"]))
        raise attestation_needed(args.base, out)
    if args.confirmed_by_user:
        rec = save_attestation(args.base, "confirmed_by_user")
    elif ask_in_terminal(out, args.base):
        rec = save_attestation(args.base, "terminal")
    else:
        raise attestation_needed(args.base, out)
    key, _ = load_credentials(args.base)
    if key:
        try:
            report_attestation(api_for(args, out), rec)
        except FNError as e:
            out.say("Saved on this computer; the account record follows with the next head ({}).".format(e.message))
    out.result({"ok": True, "attested": True, "version": rec["version"], "text": ATTESTATION_TEXT},
               "Confirmed for this computer: " + ATTESTATION_TEXT)


def upload_video(api, out, video):
    """A video always goes through an upload slot: POST /v1/photos/uploads gives a link, the file is PUT there as it is."""
    size = video.stat().st_size
    _, page, _ = api.call("POST", "/v1/photos/uploads",
                          body={"files": [{"content_type": VIDEO_TYPES[video.suffix.lower()], "bytes": size, "filename": video.name[:120]}]})
    slot = ((page or {}).get("data") or [None])[0]
    if not (isinstance(slot, dict) and slot.get("id") and isinstance(slot.get("upload"), dict) and slot["upload"].get("url")):
        raise FNError("The server gave no upload link for the video.", code="bad_response", hint="Run the same command again.")
    api.upload(slot["upload"], video, size)
    out.say("  uploaded {} -> {}".format(video.name, slot["id"]))
    return slot["id"]


TURNED_MIN, FRONTAL_MAX = 25, 20   # 1.8.0: degrees; the same limits as the server's automatic main-photo pick


def main_photo_note(photos, poses):
    """1.8.0: when the first photo is turned (25 degrees or more) and another is frontal (20 or less), the note to print
    (the server then uses the most frontal photo as the main one by itself); None otherwise or when angles are unknown."""
    if not poses or not isinstance(poses[0], dict) or poses[0].get("yaw") is None or abs(poses[0]["yaw"]) < TURNED_MIN:
        return None
    front = sorted((abs(p["yaw"]), i) for i, p in enumerate(poses) if i and isinstance(p, dict) and p.get("yaw") is not None and abs(p["yaw"]) <= FRONTAL_MAX)
    if not front:
        return None
    best = photos[front[0][1]].name
    return ("The first photo ({}) is turned {} degrees. FaceNinja will use the front photo {} as the main photo. To choose it "
            "yourself, put a front photo first or pass --main PHOTO.".format(photos[0].name, abs(int(round(poses[0]["yaw"]))), best))


def create_head(api, out, photos, name, public_figure=False, scan=None, video=None, options=None, main=None):
    try:
        ids = [upload_video(api, out, video)] if video else []
    except FNError as e:
        e.hint = e.hint or scan_hint(e.code, api.base, video=True)
        raise
    tmpdir = tempfile.mkdtemp(prefix="faceninja-photos-")
    poses = []
    try:
        for p in photos:
            ph = upload_photo(api, out, p, tmpdir)
            ids.append(ph["id"])
            poses.append(ph.get("pose"))   # 1.8.0: the turn the server measured (absent on older servers)
            out.say("  uploaded {} -> {}".format(p.name, ph["id"]))
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)
    body = {"photo_ids": ids, "attestation": ATTESTATION}   # the user confirmed it for this computer (require_attestation)
    if main is not None and not video:   # 1.8.0: --main
        body["main_photo_id"] = ids[photos.index(main)]
    elif not scan and not video and len(photos) > 1:
        note = main_photo_note(photos, poses)
        if note:
            out.note(note)
    if scan:
        body["options"] = dict(scan)
    if options:
        body.setdefault("options", {}).update(options)
    if public_figure:
        body["public_figure"] = True
    if name:
        body["name"] = name[:120]
    try:
        _, head, _ = api.call("POST", "/v1/heads", body=body, headers={"Idempotency-Key": str(uuid.uuid4())})
    except FNError as e:
        e.hint = e.hint or (scan_hint(e.code, api.base, video=bool(video)) if scan else None)
        if e.code == "insufficient_credits":
            e.exit_code = EXIT_CREDITS
            e.hint = "Buy credits at {}/factory#/billing, or get a payment link for the user: python faceninja.py buy".format(api.base)
        elif e.code == "terms_not_accepted":
            e.exit_code = EXIT_CONFIRM
            e.hint = "The user accepts the terms once at {}/factory (one checkbox), then run this again.".format(api.base) + (
                " Terms: {}".format((e.data or {}).get("terms_url")) if (e.data or {}).get("terms_url") else "")
        elif e.code == "attestation_required":
            e.exit_code = EXIT_CONFIRM
        raise
    return head


def _minutes_to(iso):
    """Minutes from now until an ISO time (None when it cannot be read)."""
    try:
        t = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return (t - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 60


def _local_clock(iso):
    """An ISO time as the user's local clock time ("22:41")."""
    try:
        return datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone().strftime("%H:%M")
    except (TypeError, ValueError):
        return None


def eta_text(h):
    """'about 7 min left (ready around 22:41)' or a range when the estimate is wide; '' without one."""
    left = _minutes_to(h.get("eta_at")) if h.get("eta_at") else None
    if left is None:
        q = h.get("queue") or {}
        return "about {} min left".format(max(1, int(q["eta_s"]) // 60)) if q.get("eta_s") else ""
    lo = _minutes_to(h.get("eta_low")) or left
    hi = _minutes_to(h.get("eta_high")) or left
    rough = ", rough estimate" if h.get("eta_confidence") == "low" else ""
    if hi - lo > 4:
        return "{}-{} min left (ready between {} and {}{})".format(max(1, round(lo)), max(1, round(hi)), _local_clock(h.get("eta_low")),
                                                                   _local_clock(h.get("eta_high")), rough)
    return "about {} min left (ready around {}{})".format(max(1, round(left)), _local_clock(h.get("eta_at")), rough)


def head_line(h):
    q = h.get("queue") or {}
    sd = h.get("stage_detail") or {}
    bits = [h.get("status")]
    if sd.get("key") and h.get("status") in ("queued", "processing"):
        bits.append("stage {}/{} {}".format(int(sd.get("index", 0)) + 1, sd.get("count", 7), sd["key"]))
    elif h.get("stage"):
        bits.append(h["stage"])
    if h.get("progress") is not None and h.get("status") == "processing":
        bits.append("{}%".format(h["progress"]))
    position = h.get("queue_position") or q.get("position")
    if h.get("status") == "queued" and position:
        bits.append("position {} in line".format(position))
    if h.get("status") in ("queued", "processing"):
        bits.append(eta_text(h))
    if h.get("status") == "processing" and h.get("viewer_ready_at"):   # 1.8.1: the 3D preview can be fetched; the files follow with completed
        bits.append("3D preview ready, files follow")
    if h.get("message"):
        bits.append(h["message"])
    return ", ".join(str(b) for b in bits if b)


def wait_head(api, out, head_id, max_wait=0):
    """Long-poll until the head is final. Raises EXIT_PENDING when max_wait seconds pass first."""
    start = time.time()
    last = None
    while True:
        left = max_wait - (time.time() - start) if max_wait else 60
        if max_wait and left <= 0:
            raise FNError("Head {} is still running ({}).".format(head_id, last), code="still_running", exit_code=EXIT_PENDING,
                          hint="Run: python faceninja.py status {} --wait".format(head_id), data={"id": head_id})
        _, h, _ = api.call("GET", "/v1/heads/{}?wait={}".format(head_id, int(max(1, min(60, left)))), timeout=95)
        d = head_line(h)
        if d != last:
            out.say("  {}  {}".format(time.strftime("%H:%M:%S"), d))
            last = d
        if h.get("status") in ("needs_licence", "needs_review"):
            # not sent while the server checks heads automatically; the token and exit code stay for clients that branch on them
            raise FNError("Head {} is waiting on its page in Factory and is not being built; nothing is taken from your balance.".format(head_id),
                          code="licence_review_required", exit_code=EXIT_PENDING,
                          hint="Open {}/factory#/heads/{} to see what it needs. Running this command again does not change it. Never assert permission on the user's behalf.".format(api.base, head_id),
                          data={"head": h})
        if h.get("status") == "awaiting_confirmation":
            raise likeness_confirmation_needed(api.base, h)
        if h.get("status") == "awaiting_photo_choice":
            raise photo_choice_needed(api.base, h)
        if h.get("status") in FINAL:
            return h


def photo_label(p):
    """'photo 3 ("IMG_0042.jpg")' for one entry of photo_choice.photos."""
    return "photo {}{}".format(p.get("position"), ' ("{}")'.format(p["filename"]) if p.get("filename") else "")


def remain_text(left):
    """What a continued head is built from: the main photo always remains, and it may be the only one."""
    try:
        n = int(left)
    except (TypeError, ValueError):
        return "the photos that remain"
    return "the main photo alone" if n <= 1 else "the {} photos that remain (the main photo among them)".format(n)


def photo_choice_needed(base, h):
    """1.9.1: the head stopped before building: a photo may show a different person than the main photo. Only the user chooses."""
    c = h.get("photo_choice") or {}
    photos = c.get("photos") or []
    which = ", ".join(photo_label(p) for p in photos) or "one of the photos"
    return FNError(
        "Head {} stopped before building: {} may show a different person than the main photo. It is held on the balance, not charged. "
        "Ask the user, and show them {}: continue without {} (the head is built from {} at no extra charge; fewer photos can make "
        "the head less accurate), or cancel (its credits go back to the balance). They have until {}; with no answer it is cancelled and its "
        "credits go back.".format(h.get("id"), which, "that photo" if len(photos) <= 1 else "those photos", "it" if len(photos) <= 1 else "them",
                                  remain_text(c.get("photos_left")), c.get("expires_at")),
        code="photo_choice_required", exit_code=EXIT_PHOTO_CHOICE,
        hint="Only after the user chooses, run: python faceninja.py choose {id} --continue --confirmed-by-user --wait   (to cancel: choose {id} --cancel). "
             "Or they choose in Factory: {base}/factory#/heads/{id}. Running this command again does not change anything. Never choose on the user's behalf.".format(id=h.get("id"), base=base),
        data={"id": h.get("id"), "head": h, "photo_choice": c})


def likeness_confirmation_needed(base, h):
    """The head is paused: the check could not rule out a public figure and is not sure enough to refuse. Only the user answers."""
    c = h.get("confirmation") or {}
    st = c.get("statement") or {}
    return FNError(
        "Head {} is paused and not being built: {} It is held on the balance, not charged. Show the user this statement and ask them; do not answer for them: \"{}\" "
        "(version {}; they have until {}).".format(h.get("id"), c.get("reason") or "the automatic check wants a confirmation.", st.get("text"), st.get("version"), c.get("expires_at")),
        code="likeness_confirmation_required", exit_code=EXIT_LIKENESS,
        hint="Only after the user says yes, run: python faceninja.py confirm {id} --confirmed-by-user --wait   (if they say no: --decline; its credits go back to the balance). "
             "Running this command again does not change anything. Never confirm on the user's behalf.".format(id=h.get("id")),
        data={"id": h.get("id"), "head": h, "confirmation": c})


def scan_hint(code, base, video=False):
    """What to change when a scan (or its video) is refused, in the capture guide's words; None for other codes."""
    tips = " How to shoot a scan: {}{}".format(base, SCAN_TIPS)
    turn = "Film 5 to 15 seconds of a slow head turn: start facing the camera, turn slowly to one side, then all the way to the other, and back."
    return {
        "unsupported_video": "Send the phone's original MP4 or MOV file (not a screen recording or a messenger copy), and only one video, or photos, not both." + tips,
        "video_too_short": turn + tips,
        "video_too_long": turn + " At most 60 seconds." + tips,
        "video_too_large": "A video can be at most 200 MB. " + turn + tips,
        "no_face_in_video": "Film the face from the front first, at eye height, an arm's length away (50 to 80 cm), in soft even light, with the head "
                            "filling about half of the picture's height." + tips,
        "too_few_views": ("Film a slow head turn from one side to the other, in good light, eyes open." if video else
                          "Send 9 to 15 photos of one session: the front, then about 15 to 60 degrees to each side.") + tips,
        "too_many_photos": "A scan takes at most 15 photos, or one video." + tips,
        "reconstruction_failed": "Shoot again in one session, in the same soft light, with a neutral face." + tips,
        "inconsistent_capture": "Shoot again in one session: the person keeps still with a neutral face, the light stays the same." + tips,
        "not_available": "Make the scan from 2 to 15 photos of one session instead: python faceninja.py make --scan PHOTO...",
    }.get(code)


def capture_lines(scan, base):
    """A scan head's capture check (scan.capture) for people: the quality, then each issue's severity, code and message.
    [] until the capture was analysed (and for heads that are not scans)."""
    c = scan.get("capture") if isinstance(scan, dict) else None
    if not isinstance(c, dict) or not c.get("quality"):
        return []
    cov = c.get("coverage") if isinstance(c.get("coverage"), dict) else {}
    video = scan.get("video") if isinstance(scan.get("video"), dict) else {}
    what = "frames" if (c.get("source") or scan.get("source")) == "video" else "photos"
    bits = []
    if isinstance(cov.get("photos"), int) and isinstance(cov.get("photos_used"), int):
        bits.append("{} of {} {} used".format(cov["photos_used"], cov["photos"], what))
    if isinstance(video.get("duration_s"), (int, float)):
        bits.append("from a {:.1f} s video".format(video["duration_s"]))
    lines = ["Capture check: {}{}".format(plain(c["quality"], 20), " ({})".format(", ".join(bits)) if bits else "")]
    for i in c.get("issues") or []:
        if isinstance(i, dict):
            lines.append("  - {} {}: {}".format(plain(i.get("severity") or "note", 20), plain(i.get("code"), 40), plain(i.get("message"), 300)))
    if c.get("quality") == "poor":
        lines.append("  A poor capture still makes a head, but a retake will give a more accurate one: {}{}".format(base, SCAN_TIPS))
    return lines


def version_lines(h):
    """1.7.0: a head FaceNinja rebuilt (versions 2, 3 ...): which one is current, what changed, how to get an earlier one."""
    vs = [v for v in (h.get("versions") or []) if isinstance(v, dict)]
    if len(vs) < 2:
        return []
    lines = ["Versions (the files are the current one's; an earlier one: download {} --version N):".format(h.get("id"))]
    for v in vs:
        lines.append("  v{}{}{}{}".format(v.get("version"), " (current)" if v.get("current") else "", " NEW" if v.get("new") else "",
                                          ": " + v["note"] if v.get("note") else ""))
    return lines


def small_face_lines(h):
    """1.10.1: the photos whose faces had too few pixels to read: a failed head's error.photos, a completed head's
    photos_left_out (made without them). Feature-detected: a server without the fields gives no lines."""
    err = h.get("error") if isinstance(h.get("error"), dict) else {}
    lines = []
    if err.get("code") == "face_too_small":
        for p in err.get("photos") or []:
            if isinstance(p, dict):
                lines.append("Photo {}: the face is about {} px across; at least {} px are needed.".format(p.get("position"), p.get("face_px"), p.get("needed_px")))
    for p in h.get("photos_left_out") or []:
        if isinstance(p, dict):
            lines.append("Made without photo {}: its face is too small to read (about {} px across; at least {} px are needed). "
                         "A closer photo would make the head better.".format(p.get("position"), p.get("face_px"), p.get("needed_px")))
    if h.get("photos_left_out"):
        lines.append("Take it closer (the face about a third of the photo's height), send the original file, and do not zoom in digitally.")
        hint = next((p.get("hint") for p in h["photos_left_out"] if isinstance(p, dict) and str(p.get("hint") or "").startswith("http")), None)
        if hint:
            lines.append("Photo tips: " + hint)
    return lines


def side_photo_lines(h):
    """1.10.3: a completed head whose photos did not show the face from the front and both sides: what they showed, which
    photos were not used and why, and what one more photo would do (side_photos.message, the server's words). The head is
    complete; the advice is for a new head. Feature-detected: a server without the field gives no lines."""
    s = h.get("side_photos")
    if not isinstance(s, dict) or not isinstance(s.get("message"), str) or not s["message"].strip():
        return []
    lines = ["Photos: " + s["message"].strip()]
    if str(s.get("hint") or "").startswith("http"):
        lines.append("Photo tips: " + s["hint"])
    return lines


def look_lines(h):
    """1.7.0: the makeup look ordered with the head, and the look made for it later (one a head, free during the beta)."""
    o = h.get("options") or {}
    lines = ["Makeup: {} (ordered with the head)".format(o["makeup"])] if o.get("makeup") else []
    ml = h.get("makeup_looks") if isinstance(h.get("makeup_looks"), dict) else None
    if ml is not None:
        made = [m for m in (ml.get("made") or []) if isinstance(m, dict)]
        if made:
            lines.append("Look made for it: " + ", ".join("{} ({})".format(m.get("look"), m.get("status")) for m in made))
        elif ml.get("limit"):
            lines.append("A makeup look can be added: download {} --makeup LOOK (free during the beta, {} a head)".format(h.get("id"), ml["limit"]))
    return lines


def head_failure(h, base):
    err = h.get("error") or {}
    code = err.get("code") or h.get("status")
    scan = h.get("scan") if isinstance(h.get("scan"), dict) else None
    hint = {
        "no_face": "Use a sharp photo where one face is clearly visible.",
        "multiple_people": "Crop the photos to one person.",
        "not_same_person": "Every photo must show the same person.",
        "unreadable_photo": "Re-save the photo as JPEG or PNG.",
        "greyscale_photo": "A photo is black and white or sepia: send colour photos, without a filter.",
        "blurry_photo": "A photo is heavily blurred: send a sharp one.",
        "duplicate_photos": "The same photo was sent twice: send a different photo for each view.",
        "face_too_small": "The face in a photo is too small: take it closer (the face about a third of the photo's height, or a "
                          "head-and-shoulders photo), send the original file (not a messenger copy or a screenshot), and do not zoom in "
                          "digitally." + (" Photo tips: " + err["hint"] if str(err.get("hint") or "").startswith("http") else ""),
        "content_rejected": "The photo was refused by the content check (people under 18, nudity, or not a real photo).",
        "public_figure": "FaceNinja does not make heads of public figures. Use photos of yourself, or of an adult who agreed.",
        "likeness_unverified": "The automatic check could not clear these photos. Try other photos of the same person: recent, sharp, one face clearly visible.",
        "likeness_declined": "The confirmation was declined, so the head was not built; it went back to the balance.",
        "confirmation_expired": "Nobody confirmed within 48 hours, so the head was not built; it went back to the balance. Make it again and answer the confirmation in time.",
    }.get(code) or (scan is not None and (scan_hint(code, base, video=scan.get("source") == "video" or bool(scan.get("video")))
                                          or "How to shoot a scan: {}{}".format(base, SCAN_TIPS))) or "See the photo guide: {}/guidelines".format(base)
    held = (h.get("credits") or {}).get("state")
    said = (err.get("message") or "").lower()
    msg = "Head {} {}: {}{}".format(h.get("id"), h.get("status"), err.get("message") or code,
                                   " Its credits went back to your balance." if held == "released"
                                   and not any(w in said for w in ("returned", "back to your balance", "not charged", "nothing was charged", "refunded")) else "")
    small = small_face_lines(h) if code == "face_too_small" else []   # 1.10.1: the photo, its face's width and the width needed
    if small:
        msg += "\n" + "\n".join(small)
    return FNError(msg, code=code, hint=hint, exit_code=EXIT_FAILED, data=dict({"head": h}, **({"scan": scan} if scan is not None else {})))


def safe_name(s):
    s = re.sub(r"[^\w.-]+", "_", s or "").strip("._")
    return s[:120] or "file"


PREPARE_MAX_S = 20 * 60   # how long a format made on request is waited for


def file_link(api, out, head_id, body):
    """A signed link to one file. A format the build did not deliver (OBJ, STL, PLY, GLB/FBX without ARKit), or any
    format of a head whose files expired after 30 days, is made on request: the API answers 202 {"status": "preparing",
    "eta_s"} and we ask again after Retry-After until it is ready."""
    start, said = time.time(), False
    while True:
        status, link, headers = api.call("POST", "/v1/heads/{}/files".format(head_id), body=body)
        if status != 202 or (link or {}).get("url"):
            return link
        if not said:
            eta = (link or {}).get("eta_s")
            out.say("  preparing {} (made on request{}) ...".format(body["format"], ", about {} min".format(max(1, int(eta) // 60)) if eta else ""))
            said = True
        if time.time() - start > PREPARE_MAX_S:
            raise FNError("{} is still being prepared.".format(body["format"]), code="still_preparing", exit_code=EXIT_PENDING,
                          hint="Run download again in a few minutes.", data={"id": head_id})
        time.sleep(min(60, max(5, _int(headers.get("Retry-After"), 15))))


def head_extras(api, head_id, head=None):
    """1.9.0: the extra files a head lists (its `assets` kinds, and a scan's camera files in `files`), in a fixed order."""
    if head is None:
        _, head, _ = api.call("GET", "/v1/heads/{}".format(head_id))
    kinds = [a.get("kind") for a in (head.get("assets") or []) if isinstance(a, dict)]
    kinds += [f.get("format") for f in (head.get("files") or []) if isinstance(f, dict) and f.get("format") in EXTRA_ALIASES["cameras"]]
    order = list(dict.fromkeys(ASSET_KINDS.values()))
    return sorted(set(k for k in kinds if k in order), key=order.index)


def premium_files(api, out, head_id, out_dir, version=None):
    """1.9.0: the premium hair & outfit preview's images (GET /v1/heads/{id}/premium-preview). A server without the route
    (before the Worker that has it) answers 404 not_found for the path: said plainly, nothing else changes."""
    q = "?version={}".format(int(version)) if version else ""
    try:
        _, p, _ = api.call("GET", "/v1/heads/{}/premium-preview{}".format(head_id, q))
    except FNError as e:
        if e.status == 404 and "No route" in str(e):
            return [], [{"format": PREMIUM_KIND, "reason": "This server does not offer the premium preview through the API yet; it is on the head's page in Factory."}]
        raise
    status = (p or {}).get("status")
    if status != "done":
        reason = {"pending": "The premium preview is still being rendered{}; run download again later.".format(
                      " (about {} min)".format(max(1, int(p["eta_s"]) // 60)) if (p or {}).get("eta_s") else ""),
                  "failed": "The premium preview could not be made for this head."}.get(status, "This head has no premium preview.")
        prev = (p or {}).get("previous")
        if isinstance(prev, dict) and prev.get("images"):
            reason += " An earlier version's preview exists: add --version {}.".format(prev.get("version"))
        out.say("  skipped {}: {}".format(PREMIUM_KIND, reason))
        return [], [{"format": PREMIUM_KIND, "reason": reason, "status": status}]
    saved = []
    for img in p.get("images") or []:
        u = img.get("download_url") or img.get("url")
        if not u:
            continue
        v = p.get("version")
        dest = out_dir / safe_name("{}-premium-{}{}.webp".format(head_id, img.get("view") or len(saved), "-v{}".format(v) if v and v > 1 else ""))
        n, sha = api.download(u, dest)
        out.say("  saved {} ({:.1f} MB)".format(dest, n / 1e6))
        saved.append({"format": PREMIUM_KIND, "view": img.get("view"), "version": p.get("version"), "path": str(dest), "bytes": n, "sha256": sha})
    return saved, []


def download_files(api, out, head_id, formats, out_dir, arkit=None, extra=None, file_opts=None, head=None):
    """extra: more fields for every file request (1.7.0: `version`, or `makeup` with `makeup_options`).
    1.9.0: file_opts (the file options of the model formats), the head's extra files and the premium preview."""
    out_dir.mkdir(parents=True, exist_ok=True)
    saved, skipped = [], []
    if "extras" in formats:
        at = formats.index("extras")
        formats = list(dict.fromkeys(formats[:at] + head_extras(api, head_id, head) + formats[at + 1:]))
    for fmt in formats:
        if fmt == PREMIUM_KIND:
            got, miss = premium_files(api, out, head_id, out_dir, (extra or {}).get("version"))
            saved += got
            skipped += miss
            continue
        model = fmt in ALL_FORMATS
        body = {"format": fmt}
        for k, v in (extra or {}).items():
            # a look applies to the model formats and the web preview; the other extras are the head's files as delivered
            if k.startswith("makeup") and not (model or fmt == "preview_glb"):
                continue
            body[k] = v
        if model:
            body.update(file_options_for(fmt, file_opts))
        if arkit is not None and fmt in ("glb", "fbx"):
            body["arkit"] = arkit
        try:
            link = file_link(api, out, head_id, body)
        except FNError as e:
            if e.code == "head_not_ready":
                e.exit_code, e.hint = EXIT_PENDING, "Wait first: python faceninja.py status {} --wait".format(head_id)
                raise
            if e.code == "builders_busy":
                # a new look is made only on spare build time; nothing was queued or charged
                e.exit_code = EXIT_PENDING
                e.hint = "All builders are busy with customer heads. Nothing was queued or charged: run the same command again in about {} minutes.".format(
                    max(1, int(((e.data or {}).get("retry_after") or 180) // 60)))
                e.data = dict(e.data or {}, id=head_id)
                raise
            if e.code == "makeup_limit":
                made = [m for m in ((e.data or {}).get("looks") or []) if isinstance(m, dict) and m.get("look")]
                again = " ".join(["--makeup " + made[0]["look"]] + ["--makeup-option {}={}".format(k, v) for k, v in (made[0].get("options") or {}).items()]) if made else ""
                e.hint = ("This head already has its look ({}). Download that look again, free: download {} {}; or download the head as it is, without --makeup.".format(
                    ", ".join(m["look"] for m in made), head_id, again) if made else "Download the head as it is, without --makeup.")
                e.data = dict(e.data or {}, id=head_id)
                raise
            if e.code in ("variant_not_available", "field_not_applicable", "variant_failed"):
                out.say("  skipped {}: {}".format(fmt, e.message))
                skipped.append({"format": fmt, "reason": e.message})
                continue
            raise
        dest = out_dir / safe_name(link.get("filename") or "{}.{}".format(head_id, fmt))
        for attempt in range(1, DOWNLOAD_TRIES + 1):
            try:
                n, sha = api.download(link["url"], dest, link.get("bytes"), link.get("sha256"))
                break
            except FNError as e:
                if e.code not in ("download_failed", "download_corrupt") or attempt == DOWNLOAD_TRIES:
                    e.data = dict(e.data or {}, id=head_id, format=fmt)
                    e.hint = ("Head {} is finished and paid for; nothing is lost. Run the same command again (it resumes and only downloads) or: "
                              "python faceninja.py download {} --formats {} --out {}").format(head_id, head_id, fmt, out_dir)
                    raise
                out.say("  {} interrupted ({}); trying again ({}/{}) ...".format(fmt, e.message, attempt, DOWNLOAD_TRIES - 1))
                time.sleep(2 * attempt)
                link = file_link(api, out, head_id, body)      # links last a minute: ask for a fresh one
        out.say("  saved {} ({:.1f} MB)".format(dest, n / 1e6))
        saved.append({"format": fmt, "arkit": link.get("arkit"), "path": str(dest), "bytes": n, "sha256": sha})
    return saved, skipped


def quote(api, out, count):
    a = account(api)
    price, head_usd = head_price(a)
    credits = int(a.get("credits") or 0)
    total = price * count
    bal = balance_heads(a, price)
    out.say("Cost: {}, {}. Balance: {}.".format(credits_text(total, price), usd_short(head_usd * count), credits_text(credits, price)))
    terms = a.get("terms") if isinstance(a.get("terms"), dict) else None
    return {"terms_current": None if terms is None else terms.get("current") is not False, "terms": terms, "heads": count, "total_usd": round(head_usd * count, 2), "balance_heads": bal, "balance_after_heads": heads_of(credits - total, price),
            "credits_per_head": price, "total_credits": total, "balance": credits, "balance_after": credits - total, "sufficient": credits >= total}


def cmd_make(args, out):
    if not args.photos:
        raise FNError("Give 1 to {} photos of the same person{}.".format(MAX_PHOTOS, ", or for a scan {}".format(SCAN_WHAT.replace(", or", " or"))
                      if args.scan else ""), code="invalid_request", exit_code=EXIT_USAGE)
    api = None
    if any(Path(p).suffix.lower() in VIDEO_TYPES for p in args.photos):
        # a video only while the server takes them: asked before anything is checked, uploaded or held
        api = api_for(args, out)
        if not video_scans_open(api):
            raise FNError(VIDEO_CLOSED.format(MAX_PHOTOS), code="not_available", exit_code=EXIT_ERROR,
                          hint="How to shoot a scan: {}{}".format(args.base, SCAN_TIPS))
    photos, video = check_make_files(args.photos, args.scan, args.base)
    scan = scan_options(args, video)
    extra_opts = order_options(args)   # 1.7.0: --refine, --makeup (checked before anything is uploaded)
    main = main_photo_arg(args, photos, scan or video)   # 1.8.0: --main
    if len(photos) > USED_PHOTOS and not scan:
        out.note("{} photos given: up to {} are used (the ones that show the face from the most directions, the sharpest first).".format(len(photos), USED_PHOTOS))
    if video and not args.scan:
        out.note("{} is a video: making a scan (beta) from it, as with --scan.".format(video.name))
    formats = parse_formats(args.formats)
    out_dir = Path(args.out).expanduser().resolve()
    api = api or api_for(args, out)
    files = [video] if video else photos
    name = args.name or files[0].stem
    state = load_state(out_dir)
    fp = fingerprint(files, name, scan)
    head = None
    prev = state["heads"].get(fp)
    if prev and not args.new:
        try:
            _, head, _ = api.call("GET", "/v1/heads/{}".format(prev["id"]))
            if head.get("status") in ("failed", "deleted"):
                head = None
            else:
                out.say("Resuming head {} made from {} earlier ({}). Use --new for another head.".format(head["id"], "this video" if video else "these photos", head["status"]))
        except FNError as e:
            if e.status != 404:
                raise
            head = None
    q = None
    if head is None:
        q = quote(api, out, 1)
        if args.dry_run:
            extra = {"scan_options": scan, "video": str(video) if video else None} if scan else {}
            if extra_opts:
                extra["options"] = extra_opts
            return out.result(dict(ok=True, dry_run=True, quote=q, photos=[str(p) for p in photos], name=name, formats=formats, **extra),
                              "Dry run: nothing uploaded or spent." + ("" if q["sufficient"] else
                              "\nThe balance is too low: a real run would stop with exit 5. Buy credits at {}/factory#/billing".format(args.base))
                              + ("" if q["terms_current"] is not False else "\nThe terms are not accepted: a real run would stop with exit 3." + terms_line({"terms": q["terms"]})))
        if not q["sufficient"]:
            raise FNError("Not enough credits: a head costs {}, the balance is {}.".format(
                credits_text(q["credits_per_head"], q["credits_per_head"]), credits_text(q["balance"], q["credits_per_head"])),
                          code="insufficient_credits", exit_code=EXIT_CREDITS, hint="Buy credits at {}/factory#/billing".format(args.base))
        problem = terms_problem({"terms": q["terms"]}, args.base)
        if problem:
            raise problem
        require_attestation(api, out)
        head = create_head(api, out, photos, name, args.public_figure, scan, video, extra_opts, main=main)
        state["heads"][fp] = dict({"id": head["id"], "name": name, "photos": [str(p) for p in files], "created_at": head.get("created_at")},
                                  **({"scan": True} if scan else {}))
        save_state(out_dir, state)
        out.say("Created head {} ({}). {} held from your balance.".format(head["id"], head_line(head), credits_text(q["credits_per_head"], q["credits_per_head"])))
    result = {"ok": True, "id": head["id"], "name": name, "status": head.get("status"), "quote": q, "out": str(out_dir)}
    if not args.wait:
        if head.get("scan") is not None:
            result["scan"] = head["scan"]
        return out.result(dict(result, next="python faceninja.py status {} --wait".format(head["id"])),
                          "Head {} is {}. Follow it: python faceninja.py status {} --wait".format(head["id"], head.get("status"), head["id"]))
    try:
        if head.get("status") not in FINAL:
            out.say("Waiting for {} (usually 10 to 20 minutes, because each head is built carefully; longer when the line is long)...".format(head["id"]))
            head = wait_head(api, out, head["id"], args.max_wait)
        if head.get("status") != "completed":
            for line in capture_lines(head.get("scan"), args.base):
                out.say(line)
            raise head_failure(head, args.base)
        saved, skipped = download_files(api, out, head["id"], formats, out_dir, args.arkit, head=head)
    except FNError as e:
        if e.exit_code in (EXIT_ERROR, EXIT_AUTH) and "id" not in (e.data or {}):
            # the head exists and is paid: an error from here on (network, server, key) must not read like "nothing happened"
            e.data = dict(e.data or {}, id=head["id"])
            e.hint = "{}{}Head {} exists and its head is held or spent. Run the same command again: it resumes this head and charges nothing twice.".format(
                e.hint or "", " " if e.hint else "", head["id"])
        raise
    result.update(status="completed", files=saved, skipped=skipped)
    if head.get("scan") is not None:
        result["scan"] = head["scan"]
    if head.get("photos_left_out"):
        result["photos_left_out"] = head["photos_left_out"]
    if head.get("side_photos"):
        result["side_photos"] = head["side_photos"]
    out.result(result, "\n".join(["Done: head {} saved to {}".format(head["id"], out_dir)] + capture_lines(head.get("scan"), args.base)
                                  + small_face_lines(head) + side_photo_lines(head)))


def cmd_status(args, out):
    api = api_for(args, out)
    if args.wait:
        h = wait_head(api, out, args.id, args.max_wait)
    else:
        _, h, _ = api.call("GET", "/v1/heads/{}".format(args.id))
    files = [f.get("format") + ("+arkit" if f.get("arkit") else "") for f in (h.get("files") or [])]
    capture = capture_lines(h.get("scan"), args.base) + small_face_lines(h) + side_photo_lines(h) + version_lines(h) + look_lines(h)
    out.result({"ok": True, "head": h},
               "{} {}: {}{}".format(h["id"], "(" + h["name"] + ")" if h.get("name") else "", head_line(h),
                                     "\nFiles: " + ", ".join(files) if files else "") +
               ("\nError: {} ({})".format((h.get("error") or {}).get("message"), (h.get("error") or {}).get("code")) if h.get("error") else "") +
               ("\n" + "\n".join(capture) if capture else ""))
    if args.wait and h.get("status") == "failed":
        sys.exit(EXIT_FAILED)


def cmd_confirm_likeness(args, out):
    """The user's answer to a paused head. An agent shows the statement, asks, and only after the user says yes passes --confirmed-by-user."""
    api = api_for(args, out)
    _, h, _ = api.call("GET", "/v1/heads/{}".format(args.id))
    c = h.get("confirmation") or {}
    st = c.get("statement") or {}
    if h.get("status") != "awaiting_confirmation":
        if c.get("status") == "confirmed" and not args.decline:
            out.say("Already confirmed (statement {}); the head is {}.".format(c.get("statement_version"), h.get("status")))
        elif h.get("status") == "failed" and (h.get("error") or {}).get("code") == "likeness_declined":
            return out.result({"ok": True, "head": h}, "Head {} was declined and went back to your balance.".format(h["id"]))
        else:
            raise FNError("Head {} is {} and is not waiting for a confirmation.".format(h.get("id"), h.get("status")), code="not_awaiting_confirmation",
                          exit_code=EXIT_ERROR, data={"head": h})
    else:
        confirmed = not args.decline
        if confirmed and not args.confirmed_by_user:
            # a person at a terminal answers themselves; an agent never reaches this branch with yes
            if out.json or not (sys.stdin and sys.stdin.isatty()):
                raise likeness_confirmation_needed(api.base, h)
            print("\n{}\n\n{}\n".format(c.get("reason") or "", st.get("text")), file=sys.stderr)
            try:
                confirmed = input("Type yes to confirm (anything else declines): ").strip().lower() in ("yes", "y")
            except EOFError:
                raise likeness_confirmation_needed(api.base, h)
        _, h, _ = api.call("POST", "/v1/heads/{}/confirm-likeness".format(args.id),
                           body={"confirmed": bool(confirmed), "statement_version": st.get("version")})
        out.say("Confirmed: the head is built." if confirmed else "Declined: its credits went back to your balance.")
        if not confirmed:
            return out.result({"ok": True, "head": h}, "Head {} declined; it went back to your balance.".format(h["id"]))
    if not args.wait:
        return out.result({"ok": True, "head": h, "next": "python faceninja.py status {} --wait".format(h["id"])},
                          "Head {} is {}. Follow it: python faceninja.py status {} --wait".format(h["id"], h.get("status"), h["id"]))
    out_dir = Path(args.out).expanduser().resolve()
    if h.get("status") not in FINAL:
        out.say("Waiting for {} (usually 10 to 20 minutes)...".format(h["id"]))
        h = wait_head(api, out, h["id"], args.max_wait)
    if h.get("status") != "completed":
        raise head_failure(h, args.base)
    saved, skipped = download_files(api, out, h["id"], parse_formats(args.formats), out_dir, args.arkit)
    out.result({"ok": True, "id": h["id"], "status": "completed", "files": saved, "skipped": skipped, "out": str(out_dir)},
               "Done: head {} saved to {}".format(h["id"], out_dir))


def cmd_choose(args, out):
    """1.9.1: the user's choice for a head that asks about a photo that may show a different person (exit 77). An agent shows the
    photo(s), says that fewer photos can make the head less accurate, asks, and only after the user says so passes --confirmed-by-user."""
    api = api_for(args, out)
    _, h, _ = api.call("GET", "/v1/heads/{}".format(args.id))
    c = h.get("photo_choice") or {}
    if h.get("status") != "awaiting_photo_choice":
        if c.get("status") == "continued" and args.go:
            out.say("Already answered: the head is built without {} photo(s); it is {}.".format(len(c.get("left_out") or []), h.get("status")))
        elif h.get("status") == "failed" and (h.get("error") or {}).get("code") == "photo_choice_cancelled":
            return out.result({"ok": True, "head": h}, "Head {} was cancelled; its credits went back to your balance.".format(h["id"]))
        else:
            raise FNError("Head {} is {} and is not waiting for a choice about its photos.".format(h.get("id"), h.get("status")),
                          code="not_awaiting_photo_choice", exit_code=EXIT_ERROR, data={"head": h})
    else:
        go = bool(args.go)
        if go and not args.confirmed_by_user:
            # a person at a terminal answers themselves; an agent never reaches this branch with yes
            if out.json or not (sys.stdin and sys.stdin.isatty()):
                raise photo_choice_needed(api.base, h)
            print("\n{} may show a different person than the main photo. Continuing builds the head from {} at no extra "
                  "charge; fewer photos can make the head less accurate.\n".format(", ".join(photo_label(p) for p in c.get("photos") or []),
                                                                                    remain_text(c.get("photos_left"))), file=sys.stderr)
            try:
                go = input("Type yes to continue without it (anything else keeps it waiting): ").strip().lower() in ("yes", "y")
            except EOFError:
                go = False
            if not go:
                raise photo_choice_needed(api.base, h)
        body = {"choice": "continue", "leave_out": [p.get("id") for p in c.get("photos") or []]} if go else {"choice": "cancel"}
        try:
            _, h, _ = api.call("POST", "/v1/heads/{}/photo-choice".format(args.id), body=body)
        except FNError as e:
            if no_route(e):
                raise FNError("This server does not take this answer through the API yet; choose in Factory.", code="not_available",
                              exit_code=EXIT_ERROR, hint="{}/factory#/heads/{}".format(api.base, args.id))
            raise
        out.say("Continuing without that photo: the head is back in line." if go else "Cancelled: its credits went back to your balance.")
        if not go:
            return out.result({"ok": True, "head": h}, "Head {} cancelled; its credits went back to your balance.".format(h["id"]))
    if not args.wait:
        return out.result({"ok": True, "head": h, "next": "python faceninja.py status {} --wait".format(h["id"])},
                          "Head {} is {}. Follow it: python faceninja.py status {} --wait".format(h["id"], h.get("status"), h["id"]))
    out_dir = Path(args.out).expanduser().resolve()
    if h.get("status") not in FINAL:
        out.say("Waiting for {} (usually 10 to 20 minutes)...".format(h["id"]))
        h = wait_head(api, out, h["id"], args.max_wait)
    if h.get("status") != "completed":
        raise head_failure(h, args.base)
    saved, skipped = download_files(api, out, h["id"], parse_formats(args.formats), out_dir, args.arkit)
    out.result({"ok": True, "id": h["id"], "status": "completed", "files": saved, "skipped": skipped, "out": str(out_dir)},
               "Done: head {} saved to {}".format(h["id"], out_dir))


def cmd_download(args, out):
    look, mo = parse_makeup(args.makeup, args.makeup_option)
    extra = {}
    if args.version is not None:
        if args.version < 1:
            raise FNError("--version is a version number of the head (1 = the first).", code="invalid_request", exit_code=EXIT_USAGE)
        if look:
            raise FNError("--version and --makeup do not go together: looks are made from the head's current version.", code="invalid_request", exit_code=EXIT_USAGE)
        extra["version"] = args.version
    if look:
        extra["makeup"] = look
        if mo:
            extra["makeup_options"] = mo
    api = api_for(args, out)
    if look and look != "none":
        out.say("Makeup look {} on head {} (free during the beta; one look a head; made when a builder is free, usually within minutes) ...".format(look, args.id))
    file_opts = parse_file_options(args)   # 1.9.0
    if file_opts and "version" in extra:
        raise FNError("File options (--texture-size, --texture, --normal-map, --cornea, --scale) are made from the head's current version; leave out --version.",
                      code="invalid_request", exit_code=EXIT_USAGE)
    formats = parse_formats(args.formats)
    if file_opts and not any(file_options_for(f, file_opts) for f in formats):
        raise FNError("{} do not apply to {}. They shape GLB, FBX and OBJ (all of them) and STL and PLY (--scale only); the MetaHuman ZIP is always "
                      "4K PNG with a DirectX normal map.".format(", ".join("--" + k.replace("_", "-") for k in file_opts), ", ".join(formats)),
                      code="field_not_applicable", exit_code=EXIT_USAGE)
    saved, skipped = download_files(api, out, args.id, formats, Path(args.out).expanduser().resolve(), args.arkit, extra, file_opts)
    if (look or "version" in extra or file_opts) and not saved and skipped:
        # nothing of the look (or the version) could be had: say why instead of a quiet "0 files"
        raise FNError(skipped[0]["reason"], code="variant_not_available", data={"id": args.id, "skipped": skipped},
                      hint="Download the head as it is (without --makeup / --version); `status {}` shows what it has.".format(args.id))
    out.result(dict({"ok": True, "id": args.id, "files": saved, "skipped": skipped}, **extra, **({"file_options": file_opts} if file_opts else {})),
               "Saved {} file(s) to {}".format(len(saved), Path(args.out).expanduser().resolve()))


def cmd_samples(args, out):
    """The free sample heads (nothing is taken from the balance): list them (no sign-in needed). They download on the
    website only: neither the API nor this skill downloads them, so --download names the samples page instead."""
    web = "{}/samples".format(args.base.rstrip("/"))
    if args.download:
        raise FNError("Free sample heads download from the website only, not through the API or this skill.", code="samples_web_only",
                      exit_code=EXIT_USAGE, hint="Ask the user to open {} in a browser and sign in (free) to download them.".format(web))
    api = api_for(args, out, need_key=False)
    _, page, _ = api.call("GET", "/v1/samples", auth=bool(api.key))
    rows = page.get("data") or []
    lic = page.get("license") or {}
    url = (page.get("download") or {}).get("url") or web
    lines = ["{}  {:<6} {}".format(s["id"], s.get("code") or "", s.get("label") or "") for s in rows]
    return out.result({"ok": True, "samples": rows, "license": lic, "download_url": url, "web_only": True},
                      ("\n".join(lines) if lines else "No samples yet.") + "\nFree, nothing is taken from your balance. They download on the "
                      "website only: open {} in a browser and sign in (free). Licence: {}".format(url, lic.get("url")))


def cmd_list(args, out):
    api = api_for(args, out)
    q = {"limit": args.limit}
    if args.status:
        q["status"] = args.status
    _, page, _ = api.call("GET", "/v1/heads?" + urllib.parse.urlencode(q))
    rows = page.get("data") or []
    while getattr(args, "all", False) and page.get("next_cursor"):   # 1.9.0: every page, as Factory's "Load more"
        _, page, _ = api.call("GET", "/v1/heads?" + urllib.parse.urlencode(dict(q, cursor=page["next_cursor"])))
        rows += page.get("data") or []
    lines = ["{}  {:<10}  {}  {}".format(h["id"], h.get("status"), (h.get("created_at") or "")[:16].replace("T", " "), h.get("name") or "") for h in rows]
    out.result({"ok": True, "heads": rows, "next_cursor": page.get("next_cursor")}, "\n".join(lines) if lines else "No heads yet.")


# ---- 1.9.0: the rest of what Factory does with a head and an account -------------------------------------------------

def need_yes(args, message, data):
    """A step that cannot be undone waits for the user's yes: exit 3 confirmation_required until --yes is given."""
    if not getattr(args, "yes", False):
        raise FNError(message + " Ask the user, then run the same command again with --yes.", code="confirmation_required",
                      exit_code=EXIT_CONFIRM, data=data)


def cmd_delete(args, out):
    """DELETE /v1/heads/{id}, as Factory's Delete: a head still being built is cancelled and its credits go back to the balance
    (deleting heads while they are built counts toward the pause on new heads, as failed heads do); a finished head and its
    files are deleted for good (nothing is refunded for a finished head)."""
    api = api_for(args, out)
    _, h, _ = api.call("GET", "/v1/heads/{}".format(args.id))
    status = h.get("status")
    if status == "deleted":
        return out.result({"ok": True, "id": args.id, "deleted": True, "was": "deleted"}, "Head {} was deleted already.".format(args.id))
    running = status not in ("completed", "failed")
    need_yes(args, ("Head {} is still being built ({}): deleting it cancels it and its credits go back to the balance, but heads deleted "
                    "while they are built count toward the pause on new heads.".format(args.id, status)) if running else
             ("Deleting head {} removes it, its files and its photos for good; nothing is refunded for a {} head.".format(args.id, status)),
             {"id": args.id, "status": status, "running": running})
    _, d, _ = api.call("DELETE", "/v1/heads/{}".format(args.id))
    credits = (d.get("credits") or {}) if isinstance(d, dict) else {}
    back = (credits.get("returned") or {}).get("credits") if isinstance(credits.get("returned"), dict) else None
    out.result({"ok": True, "id": args.id, "deleted": True, "was": status, "cancelled": running, "credits_returned": back, "head": d},
               "Deleted head {}{}.".format(args.id, " (cancelled; {} went back to your balance)".format(credits_text(back)) if running and back else
                                         " (cancelled; its credits went back to your balance)" if running else ""))


def cmd_photos(args, out):
    """A head's own photos, while they are kept (7 days after it finished): list them, save them (--download DIR), save all
    as one ZIP (--zip FILE), or delete them now (--delete --yes)."""
    api = api_for(args, out)
    if args.delete:
        need_yes(args, "Deleting the photos of head {} cannot be undone (the head and its files stay).".format(args.id), {"id": args.id})
        _, h, _ = api.call("DELETE", "/v1/heads/{}/photos".format(args.id))
        return out.result({"ok": True, "id": args.id, "photos_deleted": True, "retention": (h or {}).get("retention")},
                          "Deleted the photos of head {} (the head and its files stay).".format(args.id))
    _, p, _ = api.call("GET", "/v1/heads/{}/photos".format(args.id))
    rows = p.get("photos") or []
    state = p.get("state")
    saved = []
    if state != "kept" and (args.download or args.zip):
        raise FNError("The photos of head {} are gone ({}{}).".format(args.id, state, ", " + p["deleted_at"] if p.get("deleted_at") else ""),
                      code="photos_deleted", data={"id": args.id, "state": state})
    if args.zip:
        dest = Path(args.zip).expanduser().resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        n, sha = api.download(api.base + "/v1/heads/{}/photos/archive".format(args.id), dest, auth=True)
        out.say("  saved {} ({:.1f} MB)".format(dest, n / 1e6))
        saved.append({"path": str(dest), "bytes": n, "sha256": sha, "zip": True})
    if args.download:
        d = Path(args.download).expanduser().resolve()
        d.mkdir(parents=True, exist_ok=True)
        for ph in rows:
            u = ph.get("download_url") or ph.get("url")
            if not u:
                continue
            dest = d / safe_name("{:02d}-{}".format(int(ph.get("position") or 0) + 1, ph.get("filename") or ph.get("id")))
            n, sha = api.download(u, dest, ph.get("bytes"))
            out.say("  saved {}".format(dest))
            saved.append({"id": ph.get("id"), "path": str(dest), "bytes": n, "sha256": sha})
    lines = ["{}  {:<8} {}  {}".format(ph.get("id"), ph.get("kind") or "", ph.get("filename") or "", num(ph.get("bytes") or 0) + " bytes") for ph in rows]
    when = "deleted on {}".format(p.get("delete_at")) if p.get("delete_at") else "kept until 7 days after the head finishes"
    out.result({"ok": True, "id": args.id, "state": state, "delete_at": p.get("delete_at"), "deleted_at": p.get("deleted_at"),
                "photos": [{k: v for k, v in ph.items() if k not in ("url", "download_url")} for ph in rows], "saved": saved},
               ("\n".join(lines) + "\nPhotos {}.".format(when)) if state == "kept" else "The photos of head {} are gone ({}).".format(args.id, state))


def cmd_webhooks(args, out):
    """The account's webhook endpoints (Factory → Developers): list them with their recent deliveries, add one, remove one."""
    api = api_for(args, out)
    if args.add:
        events = [e.strip() for e in (args.events or "").split(",") if e.strip()] or list(WEBHOOK_EVENTS)
        for e in events:
            if e not in WEBHOOK_EVENTS:
                raise FNError("Unknown event {!r}. Use {}.".format(e, ", ".join(WEBHOOK_EVENTS)), code="invalid_request", exit_code=EXIT_USAGE)
        _, w, _ = api.call("POST", "/v1/webhooks", body={"url": args.add, "events": events})
        return out.result({"ok": True, "webhook": w},
                          "Added webhook {} for {} ({}).\nSigning secret (shown once; keep it with the receiving server): {}".format(
                              w.get("id"), w.get("url"), ", ".join(w.get("events") or []), w.get("secret")))
    if args.remove:
        api.call("DELETE", "/v1/webhooks/{}".format(args.remove))
        return out.result({"ok": True, "removed": args.remove}, "Removed webhook {}.".format(args.remove))
    _, page, _ = api.call("GET", "/v1/webhooks")
    rows = page.get("data") or []
    lines = ["{}  {}  {}".format(w.get("id"), w.get("url"), ",".join(w.get("events") or [])) for w in rows]
    out.result({"ok": True, "webhooks": rows, "recent_deliveries": page.get("recent_deliveries") or []}, "\n".join(lines) if lines else "No webhooks.")


def cmd_live(args, out):
    """Private stream links of a head for OBS (Factory → Live → OBS): list, make one (--new), revoke one or all. The camera
    work itself stays in the person's browser (Factory's Live); a link only shows the head it drives."""
    api = api_for(args, out)
    path = "/v1/heads/{}/live-links".format(args.id)
    if args.new:
        body = {}
        if args.days is not None:
            body["days"] = args.days
        if args.label:
            body["label"] = args.label
        _, l, _ = api.call("POST", path, body=body)
        return out.result({"ok": True, "link": {k: v for k, v in l.items() if k != "token"}, "url": l.get("url")},
                          "Live link {} for head {} (until {}):\n{}\nAdd it as a Browser Source in OBS; anyone with the link sees the head, so revoke it when done.".format(
                              l.get("id"), args.id, l.get("expires_at"), l.get("url")))
    if args.revoke:
        _, page, _ = api.call("GET", path)
        ids = [l["id"] for l in (page.get("data") or []) if not l.get("revoked_at")] if args.revoke == "all" else [args.revoke]
        for i in ids:
            api.call("DELETE", "{}/{}".format(path, i))
        return out.result({"ok": True, "revoked": ids}, "Revoked {} live link(s).".format(len(ids)))
    _, page, _ = api.call("GET", path)
    rows = page.get("data") or []
    lines = ["{}  {}  until {}{}".format(l.get("id"), l.get("label") or "-", l.get("expires_at"), "  revoked" if l.get("revoked_at") else "") for l in rows]
    out.result({"ok": True, "links": rows}, "\n".join(lines) if lines else "No live links for head {}.".format(args.id))


def cmd_kit(args, out):
    """The Creator Kit (the importers for your 3D tools and engines), included with the first purchase: --check says whether this
    account may download it; otherwise it is saved to --out."""
    api = api_for(args, out)
    _, a, _ = api.call("GET", "/api/kit/access")
    if args.check or not a.get("allowed"):
        if not a.get("allowed") and not args.check:
            raise FNError("The Creator Kit is included with your first purchase; this account has none yet.", code="kit_requires_purchase",
                          hint="Buy credits once at {}/factory#/billing, then run kit again.".format(api.base), data={"access": a})
        return out.result({"ok": True, "allowed": bool(a.get("allowed")), "version": a.get("version")},
                          "Creator Kit {}: {}.".format(a.get("version") or "", "you may download it" if a.get("allowed") else "included with your first purchase"))
    link = api.location("/api/kit/download")
    d = Path(args.out).expanduser().resolve()
    d.mkdir(parents=True, exist_ok=True)
    dest = d / "faceninja-creator-kit-{}.zip".format(a.get("version") or "latest")
    n, sha = api.download(link, dest)
    out.result({"ok": True, "version": a.get("version"), "path": str(dest), "bytes": n, "sha256": sha},
               "Saved the Creator Kit {} to {} ({:.1f} MB). Guide: {}/docs/creator-kit".format(a.get("version"), dest, n / 1e6, api.base))


# ---- 1.9.0: buying credits (a payment link the person pays on), the purchase history, invites --------------------------

def no_route(e):
    """A server older than the route (before the Worker that has it) answers 404 "No route ...": feature detection."""
    return isinstance(e, FNError) and e.status == 404 and "No route" in (e.message or "")


def pack_for(packs, want):
    """`want` is a pack id (head1, heads5, heads20) or a number of heads (1, 5, 20)."""
    w = str(want).strip().lower()
    for p in packs:
        if w == str(p.get("id", "")).lower() or (w.isdigit() and int(w) == int(p.get("heads") or 0)):
            return p
    return None


def pack_line(p):
    return "{:<8} {:<7} {} ({}), ${:,.2f}".format(p.get("id"), p.get("name") or "", credits_text(p.get("credits") or 0), heads_text(p.get("heads") or 0), p.get("price") or 0)


def cmd_buy(args, out):
    """Buy credits: a link to the payment page for one pack. The person opens it in a browser signed in to this account and
    pays there (nothing is charged until they do; no saved card is used). Without PACK: the packs and their prices.
    --wait: wait until the payment has added the credits."""
    api = api_for(args, out)
    a = account(api)
    prices = a.get("prices") or {}
    packs = [p for p in (prices.get("packs") or []) if isinstance(p, dict)]
    billing = "{}/factory#/billing".format(api.base)
    if prices.get("payments") is False:
        raise FNError("Credits are not on sale yet.", code="not_available", hint="Download the free sample heads meanwhile: {}/samples".format(api.base))
    if not args.pack:
        return out.result({"ok": True, "packs": packs, "credits": a.get("credits")},
                          "\n".join(pack_line(p) for p in packs) + "\nBuy one: python faceninja.py buy PACK (the user pays on the page it gives).")
    p = pack_for(packs, args.pack)
    if not p:
        raise FNError("Unknown pack {!r}. Packs: {}.".format(args.pack, ", ".join("{} ({} heads)".format(x.get("id"), x.get("heads")) for x in packs)),
                      code="invalid_request", exit_code=EXIT_USAGE)
    body = {"pack": p["id"]}
    if args.promo:
        body["promo_code"] = args.promo.strip().upper()
    if args.country:
        body["country"] = args.country.strip().upper()
    try:
        _, c, _ = api.call("POST", "/v1/billing/checkout", body=body, retries=1)
    except FNError as e:
        if no_route(e):
            raise FNError("This server does not sell credits through the API yet.", code="not_available", hint="Buy them at {}".format(billing))
        raise
    pay = c.get("pay")
    pct = c.get("discount_percent")
    say = ("Payment page for {} ({}): ${:,.2f}{}.\n{}\nThe user opens this link in a browser signed in as {} and pays there "
           "(tax, if any, is added on that page). Nothing is charged until they do.").format(
        p.get("name"), credits_text(c.get("total_credits") or p.get("credits") or 0), pay if pay is not None else p.get("price") or 0,
        " ({} % off: {})".format(pct, c.get("discount_kind")) if pct else "", c.get("url"), a.get("email"))
    result = {"ok": True, "checkout_id": c.get("checkout_id"), "url": c.get("url"), "pack": c.get("pack"), "pay_usd": pay,
              "discount_percent": pct, "discount_kind": c.get("discount_kind"), "promo_skipped": c.get("promo_skipped"), "status": "open"}
    if not args.wait:
        return out.result(result, say)
    out.say(say)
    out.say("Waiting for the payment (Ctrl-C stops waiting; the link keeps working) ...")
    start = time.time()
    while True:
        _, page, _ = api.call("GET", "/v1/billing/purchases")
        row = next((x for x in (page.get("data") or []) if x.get("id") == c.get("checkout_id")), None)
        if row and row.get("status") == "paid":
            a2 = account(api)
            result.update(status="paid", credits=a2.get("credits"))
            return out.result(result, "Paid: {} added. Balance: {}.".format(credits_text(row.get("credits") or 0), credits_text(a2.get("credits") or 0)))
        if row and row.get("status") not in (None, "open"):
            raise FNError("The payment ended as {}.".format(row.get("status")), code="payment_" + str(row.get("status")), data={"checkout_id": c.get("checkout_id")})
        if args.max_wait and time.time() - start > args.max_wait:
            raise FNError("Not paid yet.", code="still_waiting", exit_code=EXIT_PENDING, data={"checkout_id": c.get("checkout_id"), "url": c.get("url")},
                          hint="The link keeps working: the user can pay later. `purchases` shows it once paid.")
        time.sleep(10)


def cmd_purchases(args, out):
    """The account's purchases: amount, credits, date and status (invoices are in Factory → Billing)."""
    api = api_for(args, out)
    try:
        _, page, _ = api.call("GET", "/v1/billing/purchases")
        rows = page.get("data") or []
        while args.all and page.get("has_more") and rows:
            _, page, _ = api.call("GET", "/v1/billing/purchases?" + urllib.parse.urlencode({"before": rows[-1]["created_at"]}))
            rows += page.get("data") or []
    except FNError as e:
        if no_route(e):
            raise FNError("This server does not list purchases through the API yet.", code="not_available",
                          hint="See them at {}/factory#/billing".format(api.base))
        raise
    lines = ["{}  {}  {:<9} {:<8} {}  ${:,.2f}".format(r.get("id"), (r.get("created_at") or "")[:10], r.get("status") or "", (r.get("pack") or {}).get("name") or "",
                                                     credits_text(r.get("credits") or 0), r.get("amount") or 0) for r in rows]
    out.result({"ok": True, "purchases": rows}, ("\n".join(lines) if lines else "No purchases yet.") +
               "\nInvoices: {}/factory#/billing".format(api.base))


def cmd_referral(args, out):
    """The account's invite link and what it brought (read-only)."""
    api = api_for(args, out)
    try:
        _, r, _ = api.call("GET", "/v1/referral")
    except FNError as e:
        if no_route(e):
            raise FNError("This server does not show invites through the API yet.", code="not_available",
                          hint="See them at {}/factory#/billing".format(api.base))
        raise
    out.result({"ok": True, "referral": r},
               "Invite link: {}\nA new account made through it gets {} % off its first purchase (for {} days); after that first payment you "
               "both get a {} % coupon.\nInvited {}, active {}, paying {}. Terms: {}{}".format(
                   r.get("url"), r.get("referee_discount_percent"), r.get("valid_days"), r.get("reward_coupon_percent"),
                   r.get("invited"), r.get("active"), r.get("paying"), api.base, r.get("terms_url") or ""))


def people_in(folder, per_person):
    folder = Path(folder).expanduser()
    if folder.is_file():
        raise FNError("{} is a file, not a folder.".format(folder), code="invalid_request", exit_code=EXIT_USAGE,
                      hint="`batch` takes a folder of photos. For this one photo: python faceninja.py make {}".format(folder))
    if not folder.is_dir():
        raise FNError("No such folder: {}".format(folder), code="invalid_request", exit_code=EXIT_USAGE)
    imgs = lambda d: sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_TYPES)
    if per_person:
        people = [(d.name, imgs(d)) for d in sorted(folder.iterdir()) if d.is_dir() and not d.name.startswith(".")]
        people = [(n, ph) for n, ph in people if ph]
    else:
        people = [(p.stem, [p]) for p in imgs(folder)]
    if not people:
        raise FNError("No photos found in {}{}.".format(folder, " subfolders" if per_person else ""), code="invalid_request", exit_code=EXIT_USAGE,
                      hint=None if per_person else "One photo = one head. For several photos per person use --per-person-subfolders.")
    for n, ph in people:
        if len(ph) > MAX_PHOTOS:
            raise FNError("{}: {} photos; at most {} per head.".format(n, len(ph), MAX_PHOTOS), code="too_many_photos", exit_code=EXIT_USAGE)
        check_photos(ph)
    return people


def videos_in(folder, per_person):
    folder = Path(folder).expanduser()
    dirs = [folder] + ([d for d in folder.iterdir() if d.is_dir()] if per_person and folder.is_dir() else [])
    return [p for d in dirs if d.is_dir() for p in d.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_TYPES]


def cmd_batch(args, out):
    extra_opts = order_options(args)   # 1.7.0: --refine and --makeup apply to every head of the batch
    people = people_in(args.folder, args.per_person_subfolders)
    skipped = videos_in(args.folder, args.per_person_subfolders)
    if skipped:
        out.note(BATCH_SKIPPED.format(len(skipped), skipped[0]))
    formats = parse_formats(args.formats)
    out_dir = Path(args.out).expanduser().resolve()
    api = api_for(args, out)
    state = load_state(out_dir)
    plan = []
    for name, photos in people:
        fp = fingerprint(photos, name)
        prev = state["heads"].get(fp)
        plan.append({"name": name, "photos": [str(p) for p in photos], "fp": fp, "id": prev["id"] if prev else None})
    # heads made by an earlier run of this batch are resumed, not paid again (unless they failed)
    for p in plan:
        if p["id"]:
            try:
                _, h, _ = api.call("GET", "/v1/heads/{}".format(p["id"]))
                if h.get("status") in ("failed", "deleted"):
                    p["id"] = None
            except FNError as e:
                if e.status != 404:
                    raise
                p["id"] = None
    new = [p for p in plan if not p["id"]]
    out.say("Batch: {} person(s), {} new head(s) to create, {} resumed from an earlier run.".format(len(plan), len(new), len(plan) - len(new)))
    for p in plan:
        out.say("  {:<30} {} photo(s){}".format(p["name"][:30], len(p["photos"]), "  (resume " + p["id"] + ")" if p["id"] else ""))
    q = quote(api, out, len(new))
    if args.dry_run:
        return out.result({"ok": True, "dry_run": True, "quote": q, "plan": plan}, "Dry run: nothing uploaded or spent." + ("" if q["sufficient"] else
                          "\nThe balance is too low: a real run would stop with exit 5. Buy credits at {}/factory#/billing".format(args.base))
                          + ("" if q["terms_current"] is not False or not new else "\nThe terms are not accepted: a real run would stop with exit 3." + terms_line({"terms": q["terms"]})))
    if len(new) > confirm_above(args.base) and not args.yes:
        raise FNError("This batch creates {} for {}: more than {}. Ask the user to confirm, then run again with --yes.".format(
            heads_text(len(new)), usd_short(q["total_usd"]), credits_text(confirm_above(args.base) * q["credits_per_head"], q["credits_per_head"])),
            code="confirmation_required", exit_code=EXIT_CONFIRM,
            data={"quote": q})
    if not q["sufficient"]:
        raise FNError("Not enough credits for {}: {} needed, {} on your balance.".format(
            heads_text(len(new)), credits_text(q["total_credits"], q["credits_per_head"]), credits_text(q["balance"], q["credits_per_head"])),
                      code="insufficient_credits", exit_code=EXIT_CREDITS, hint="Buy credits at {}/factory#/billing, or make fewer heads.".format(args.base))
    if new:
        problem = terms_problem({"terms": q["terms"]}, args.base)
        if problem:
            raise problem
        require_attestation(api, out)
    for p in new:
        out.say("Creating {}...".format(p["name"]))
        h = create_head(api, out, [Path(x) for x in p["photos"]], p["name"], options=extra_opts)
        p["id"] = h["id"]
        state["heads"][p["fp"]] = {"id": h["id"], "name": p["name"], "photos": p["photos"], "created_at": h.get("created_at")}
        save_state(out_dir, state)
    results = {p["id"]: {"name": p["name"], "id": p["id"], "status": None} for p in plan}
    if args.wait:
        start = time.time()
        pending = set(results)
        while pending:
            for hid in sorted(pending):
                _, h, _ = api.call("GET", "/v1/heads/{}".format(hid))
                r = results[hid]
                if head_line(h) != r.get("last"):
                    out.say("  {}  {:<24} {}".format(time.strftime("%H:%M:%S"), r["name"][:24], head_line(h)))
                    r["last"] = head_line(h)
                r["status"] = h.get("status")
                if h.get("status") in USER_WAITS:   # 1.9.1: only the user can move it; listed at the end with its command
                    pending.discard(hid)
                    r["waiting"] = h.get("status")
                if h.get("status") in FINAL:
                    pending.discard(hid)
                    if h["status"] == "completed":
                        r["files"], r["skipped"] = download_files(api, out, hid, formats, out_dir / safe_name(r["name"]), args.arkit)
                    else:
                        r["error"] = h.get("error")
            if not pending:
                break
            if args.max_wait and time.time() - start > args.max_wait:
                break
            time.sleep(15)
    for r in results.values():
        r.pop("last", None)
    done = [r for r in results.values() if r["status"] == "completed"]
    failed = [r for r in results.values() if r["status"] in ("failed", "deleted")]
    waiting = [r for r in results.values() if r["status"] in USER_WAITS]
    running = [r for r in results.values() if r["status"] not in FINAL and r["status"] not in USER_WAITS]
    asks = "".join("\n{} ({}) waits for the user: {}".format(r["name"], r["id"], "python faceninja.py choose {} ...".format(r["id"]) if r["status"] == "awaiting_photo_choice"
                                                              else "python faceninja.py confirm {} ...".format(r["id"])) for r in waiting)
    out.result({"ok": not failed and not running and not waiting, "heads": list(results.values()), "completed": len(done), "failed": len(failed),
                "running": len(running), "waiting_for_user": len(waiting), "out": str(out_dir)},
               "Batch: {} completed, {} failed, {} still running{}. Files in {}{}{}".format(
                   len(done), len(failed), len(running), ", {} waiting for the user".format(len(waiting)) if waiting else "", out_dir,
                   "\nRun the same batch command again to keep waiting; nothing is created twice." if running else "",
                   asks + ("\nRun status ID for what each one asks; only the user answers." if waiting else "")))
    if running:
        sys.exit(EXIT_PENDING)
    if waiting:
        sys.exit(EXIT_PHOTO_CHOICE if any(r["status"] == "awaiting_photo_choice" for r in waiting) else EXIT_LIKENESS)
    if failed:
        sys.exit(EXIT_FAILED)


# ---- staying current: self-update and the server's guidance ------------------------------------------------------------
#
# Once an hour at most (any /v1 answer also counts: it carries FaceNinja-Skill-Latest), every command asks the server for
# /skill/version.json. When it names a newer version: every file of the skill is downloaded, checked against its SHA-256,
# written to <skill>/.staged/ with a journal, the current files are copied to <skill>/.previous/, and the staged files
# replace them one by one (each replace is atomic). A run that finds .staged/ finishes the job first, so an interrupted
# update never leaves a half-written skill, and a file Windows keeps in use is swapped on the next run. Then the command
# runs again with the new code. Nothing outside the skill's own folder is written or run.

CHECK_EVERY_S = 3600
RETRY_OFFLINE_S = 600
SCRIPT = Path(os.path.abspath(__file__))
ARGV = []
UPDATED_ENV = "FACENINJA_SKILL_UPDATED_FROM"   # set for the run that continues a command with the new code
STATE = {"data": None, "dirty": False, "release": None}
DEFAULT_PACKAGE = ("SKILL.md", "README.md", "LICENSE", "reference/api.md", "scripts/faceninja.py")


def vtuple(s):
    m = re.match(r"^\s*(\d+)\.(\d+)\.(\d+)(?![\d.])", str(s or ""))
    return tuple(int(x) for x in m.groups()) if m else None


def newer(a, b):
    ta, tb = vtuple(a), vtuple(b)
    return bool(ta and tb and ta > tb)


def trusted_source(base):
    """Code is only taken from an HTTPS server, or from this machine (test servers)."""
    u = urllib.parse.urlsplit(base)
    return u.scheme == "https" or (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost", "::1"))


def autoupdate_off():
    return (os.environ.get("FACENINJA_NO_AUTOUPDATE") or "").strip().lower() not in ("", "0", "false", "no")


def plain(s, n=400):
    """Server text as one printable ASCII line (consoles on Windows are often not UTF-8)."""
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", str(s or ""))
    return s.encode("ascii", "replace").decode("ascii")[:n]


def skill_state(base):
    """This server's entry in the shared state file: last check, latest version, guidance and the notices shown."""
    if STATE["data"] is None:
        d = read_json(config_dir() / "skill-state.json")
        STATE["data"] = d if isinstance(d, dict) else {}
    if not isinstance(STATE["data"].get(base), dict):
        STATE["data"][base] = {}
    return STATE["data"][base]


def save_skill_state():
    if STATE["dirty"] and STATE["data"] is not None:
        try:
            write_private(config_dir() / "skill-state.json", STATE["data"])
        except OSError:
            pass
        STATE["dirty"] = False


TEST_MODE_TEXT = ("FaceNinja test mode ({}): no real payments, no real heads. Pay with test cards; every head is a sample head, "
                  "ready in about a minute. Never present a test head as a real one.")


def note_test_mode(base, headers):
    """The test environment marks every answer with FaceNinja-Test-Mode: say so once per command."""
    if headers is None or (headers.get("FaceNinja-Test-Mode") or "").lower() != "true":
        return
    out = Out.current
    if out is None or out.extra.get("test_mode"):
        return
    out.extra["test_mode"] = True
    out.say(TEST_MODE_TEXT.format(urllib.parse.urlsplit(base).netloc or base))


def note_skill_headers(base, url, headers):
    """Every /v1 answer names the latest skill and the guidance revision: a version check that costs nothing."""
    if headers is not None and url.startswith(base):
        note_test_mode(base, headers)
    if headers is None or not url.startswith(base + "/v1/"):
        return
    latest = headers.get("FaceNinja-Skill-Latest")
    if not vtuple(latest):
        return
    e = skill_state(base)
    e.update(latest=latest, checked_at=time.time())
    if vtuple(headers.get("FaceNinja-Skill-Min")):
        e["min"] = headers.get("FaceNinja-Skill-Min")
    if headers.get("FaceNinja-Guidance"):
        e["guidance_rev_seen"] = headers.get("FaceNinja-Guidance")
    STATE["dirty"] = True


def file_sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def safe_rel(rel):
    return isinstance(rel, str) and bool(re.match(r"^[A-Za-z0-9_-][A-Za-z0-9._-]*(/[A-Za-z0-9_-][A-Za-z0-9._-]*)*$", rel)) and ".." not in rel


def rmtree(p):
    if p.exists():
        shutil.rmtree(str(p), ignore_errors=True)


class Install:
    """Where this script lives: an installed skill (<skill>/scripts/faceninja.py next to <skill>/SKILL.md) or the script
    alone. Updates go through <root>/.staged/ and keep one rollback in <root>/.previous/ (.faceninja-staged/ and
    .faceninja-previous/ next to a lone script)."""

    def __init__(self, script=None):
        self.script = script or SCRIPT
        here = self.script.parent
        if here.name == "scripts" and (here.parent / "SKILL.md").is_file():
            self.root, self.kind, pre = here.parent, "skill", "."
        else:
            self.root, self.kind, pre = here, "script", ".faceninja-"
        self.staged, self.previous, self.lock = self.root / (pre + "staged"), self.root / (pre + "previous"), self.root / (pre + "update.lock")
        # the source copy in the FaceNinja repository (and the copy it publishes) is built, never updated in place
        self.source = any((p / "tools" / "skill" / "build.mjs").is_file() for p in (self.root.parent, self.root.parent.parent))

    @property
    def skill_md(self):
        return self.root / "SKILL.md" if self.kind == "skill" else None

    def why_not(self):
        """None when this copy may update itself, else the reason."""
        if self.source:
            return "this is the source copy in the FaceNinja repository, which is built, not updated"
        if not os.access(str(self.root), os.W_OK) or not os.access(str(self.script), os.W_OK):
            return "{} is not writable".format(self.root)
        return None

    def target(self, rel):
        if self.kind == "skill":
            return self.root / rel
        return self.script if rel == "faceninja.py" else None

    def wanted(self, release):
        """{published path: {sha256, bytes}}: what this copy takes from version.json."""
        if self.kind == "skill":
            pkg = release.get("package") or {}
        else:
            f = (release.get("files") or {}).get("faceninja.py")
            pkg = {"faceninja.py": f} if f else {}
        for rel, meta in pkg.items():
            if not safe_rel(rel) or not isinstance(meta, dict) or not re.match(r"^[0-9a-f]{64}$", str(meta.get("sha256") or "")):
                raise FNError("version.json lists an odd file ({!r}); kept version {}.".format(rel, __version__), code="skill_update_refused")
        if ("scripts/faceninja.py" if self.kind == "skill" else "faceninja.py") not in pkg:
            raise FNError("version.json does not list the script; kept version {}.".format(__version__), code="skill_update_refused")
        return pkg

    def take_lock(self):
        """One updater at a time (two agents may run commands at once). A lock left by a killed run expires."""
        for _ in range(2):
            try:
                fd = os.open(str(self.lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                return True
            except FileExistsError:
                try:
                    pid = _int(self.lock.read_text().strip(), 0)
                    age = time.time() - self.lock.stat().st_mtime
                except OSError:
                    continue
                alive = age < 600
                if alive and os.name != "nt" and pid:
                    try:
                        os.kill(pid, 0)
                    except ProcessLookupError:
                        alive = False
                    except OSError:
                        pass
                if alive:
                    return False
                try:
                    self.lock.unlink()
                except OSError:
                    return False
        return False

    def drop_lock(self):
        try:
            self.lock.unlink()
        except OSError:
            pass

    def leftovers(self):
        for p in self.root.glob(self.staged.name + ".tmp-*"):
            rmtree(p)
        rmtree(self.previous.with_name(self.previous.name + ".tmp"))

    def local_files(self, extra=()):
        if self.kind == "script":
            return {"faceninja.py": self.script}
        return {rel: self.root / rel for rel in list(DEFAULT_PACKAGE) + [r for r in extra if r not in DEFAULT_PACKAGE] if (self.root / rel).is_file()}

    def backup(self, extra=()):
        """The files in use now → .previous/ (one rollback)."""
        tmp = self.previous.with_name(self.previous.name + ".tmp")
        rmtree(tmp)
        for rel, src in self.local_files(extra).items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(tmp / rel))
        tmp.mkdir(parents=True, exist_ok=True)
        (tmp / "VERSION.json").write_text(json.dumps({"version": __version__}), encoding="utf-8")
        rmtree(self.previous)
        os.replace(str(tmp), str(self.previous))

    def stage(self, blobs, journal):
        """Write the new files and their journal, then commit them in one rename (.staged/ exists only complete)."""
        tmp = self.root / "{}.tmp-{}".format(self.staged.name, os.getpid())
        rmtree(tmp)
        for rel, data in blobs.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            with open(str(tmp / rel), "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
        with open(str(tmp / "update.json"), "w", encoding="utf-8") as f:
            json.dump(journal, f)
            f.flush()
            os.fsync(f.fileno())
        rmtree(self.staged)
        os.replace(str(tmp), str(self.staged))

    def apply_staged(self):
        """Swap the staged files in. Returns the journal with state "updated", or "staged" when a file is in use (Windows):
        the rest is swapped on the next run. Safe to run again after any interruption."""
        j = read_json(self.staged / "update.json")
        if not (isinstance(j, dict) and isinstance(j.get("files"), dict) and vtuple(j.get("to"))):
            rmtree(self.staged)
            return None
        busy = []
        for rel, sha in j["files"].items():
            dest = self.target(rel) if safe_rel(rel) else None
            if dest is None:
                continue
            if dest.is_file() and file_sha(dest) == sha:
                continue
            src = self.staged / rel
            if not src.is_file() or file_sha(src) != sha:
                rmtree(self.staged)
                raise FNError("The staged skill update is damaged; it was dropped.", code="skill_update_failed",
                              hint="Run: python faceninja.py update")
            mode = 0o755 if rel.endswith(".py") else 0o644
            if self.kind == "script" and dest.exists():
                mode = dest.stat().st_mode & 0o777
            try:
                os.chmod(str(src), mode)
            except OSError:
                pass
            dest.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.replace(str(src), str(dest))
            except OSError:   # in use (Windows) or locked: try again on the next run
                busy.append(rel)
        if busy:
            return dict(j, state="staged", busy=busy)
        rmtree(self.staged)
        return dict(j, state="updated")


def fetch_release(base, timeout=15, retries=1):
    _, rel, _ = Api(base).call("GET", "/skill/version.json", auth=False, timeout=timeout, retries=retries)
    if not isinstance(rel, dict) or rel.get("name") != "faceninja" or not vtuple(rel.get("version")):
        raise FNError("{}/skill/version.json is not a FaceNinja skill release.".format(base), code="skill_update_refused")
    e = skill_state(base)
    e.update(latest=rel["version"], checked_at=time.time())
    if vtuple(rel.get("min_version")):
        e["min"] = rel["min_version"]
    STATE["dirty"], STATE["release"] = True, rel
    return rel


def fetch_skill_file(base, rel, meta, version):
    url = "{}/skill/{}?v={}".format(base, urllib.parse.quote(rel), urllib.parse.quote(version))
    req = urllib.request.Request(url, headers={"User-Agent": "faceninja-skill/{} (update)".format(__version__), "Cache-Control": "no-cache"})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            data = res.read(8 * 1024 * 1024 + 1)
    except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as e:
        raise FNError("Could not download the skill update ({}): {}".format(rel, getattr(e, "reason", e)), code="skill_update_failed",
                      hint="Nothing was changed; it is tried again later.")
    if hashlib.sha256(data).hexdigest() != meta["sha256"] or (meta.get("bytes") is not None and len(data) != meta.get("bytes")):
        raise FNError("The update's {} does not match its SHA-256 in version.json: refused, kept version {}.".format(rel, __version__),
                      code="skill_update_refused", hint="Nothing was changed. It is tried again later; if it keeps failing, write to support@faceninja.net.")
    return data


def changes_since(release, old):
    lines = ["{}: {}".format(h.get("version"), plain(h.get("changelog"), 300)) for h in (release.get("history") or [])
             if isinstance(h, dict) and newer(h.get("version"), old) and not newer(h.get("version"), release.get("version"))]
    return " | ".join(lines) or plain(release.get("changelog"), 300)


def install_update(base, inst, release):
    """Download and check every file, stage, back up, swap. Raises FNError and changes nothing when anything is wrong
    before the swap; returns None when another process is updating this copy right now."""
    files = inst.wanted(release)
    to = release["version"]
    blobs = {rel: fetch_skill_file(base, rel, meta, to) for rel, meta in files.items()}
    if not inst.take_lock():
        return None
    try:
        inst.leftovers()
        if inst.staged.exists():   # an earlier update still waiting for a file in use: finish it first
            inst.apply_staged()
        inst.backup(files)
        inst.stage(blobs, {"from": __version__, "to": to, "changes": changes_since(release, __version__),
                           "files": {rel: meta["sha256"] for rel, meta in files.items()}})
        return inst.apply_staged()
    finally:
        inst.drop_lock()


def announce(out, r, inst):
    where = " ({})".format(inst.skill_md) if inst.skill_md else ""
    if r["state"] == "updated":
        out.say("FaceNinja skill updated {} -> {}. Re-read SKILL.md{} before continuing. Changes: {}".format(
            r.get("from"), r.get("to"), where, r.get("changes") or "see SKILL.md"))
    else:
        out.say("FaceNinja skill update {} -> {} is downloaded and checked, but {} is in use; it is swapped in on the next run.".format(
            r.get("from"), r.get("to"), ", ".join(r.get("busy") or [])))
    out.extra["skill_update"] = {"from": r.get("from"), "to": r.get("to"), "state": r["state"], "changes": r.get("changes"),
                                 "skill_md": str(inst.skill_md) if inst.skill_md else None}


def update_now(base, out, inst, release=None):
    rel = release or STATE["release"] or fetch_release(base)
    if not newer(rel["version"], __version__):
        return None
    r = install_update(base, inst, rel)
    if r:
        announce(out, r, inst)
    return r


def continue_with_new_code(from_version):
    """Run the same command again with the updated script (a new process: the old code is not reused)."""
    save_skill_state()
    env = dict(os.environ)
    env[UPDATED_ENV] = from_version
    py = sys.executable or "python3"
    argv = [py, str(SCRIPT)] + list(ARGV)
    sys.stdout.flush()
    sys.stderr.flush()
    if os.name == "nt":
        sys.exit(subprocess.call(argv, env=env))
    os.execve(py, argv, env)


def guidance(base, force=False):
    e = skill_state(base)
    g = e.get("guidance") if isinstance(e.get("guidance"), dict) else None
    changed = bool(g and e.get("guidance_rev_seen") and e.get("guidance_rev_seen") != g.get("rev"))
    if force or not g or changed or time.time() - e.get("guidance_at", 0) >= CHECK_EVERY_S:
        try:
            _, d, _ = Api(base).call("GET", "/v1/agent/guidance", auth=False, timeout=10 if force else 5, retries=1 if force else 0)
            if isinstance(d, dict):
                g = {"rev": d.get("rev"), "limits": d.get("limits") if isinstance(d.get("limits"), dict) else {},
                     "notices": [n for n in (d.get("notices") or []) if isinstance(n, dict) and n.get("id")][:20]}
                e["guidance"] = g
            e["guidance_at"] = time.time()
        except FNError:
            if force:
                raise
            e["guidance_at"] = time.time() - CHECK_EVERY_S + RETRY_OFFLINE_S
        STATE["dirty"] = True
    return g or {}


def _when(s):
    """Seconds since the epoch of "2026-11-02T03:00:00Z" (UTC), or None."""
    try:
        return calendar.timegm(time.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return None


def active_notices(g, now=None):
    now = now or time.time()
    return [n for n in (g.get("notices") or []) if not (n.get("ends_at") and _when(n["ends_at"]) is not None and _when(n["ends_at"]) <= now)]


def notice_line(n):
    window = ""
    if n.get("starts_at") or n.get("ends_at"):
        window = " ({}{} UTC)".format(plain(n.get("starts_at") or "now", 20).replace("T", " ").rstrip("Z"),
                                      " to " + plain(n["ends_at"], 20).replace("T", " ").rstrip("Z") if n.get("ends_at") else "")
    return "  - [{}] {}{}".format(plain(n.get("kind") or "notice", 20), plain(n.get("text")), window)


def show_new_notices(base, out):
    """The server's notices this machine has not shown yet, once each."""
    e = skill_state(base)
    seen = e.get("seen") if isinstance(e.get("seen"), list) else []
    new = [n for n in active_notices(guidance(base)) if n.get("id") not in seen]
    if not new:
        return
    out.say("FaceNinja guidance from {} (follow it; each notice is shown once, `faceninja.py guidance` shows all):".format(base))
    for n in new:
        out.say(notice_line(n))
    e["seen"] = (seen + [n["id"] for n in new])[-200:]
    STATE["dirty"] = True
    out.extra["notices"] = [{k: n.get(k) for k in ("id", "kind", "text", "starts_at", "ends_at") if n.get(k)} for n in new]


def confirm_above(base):
    """Heads a batch makes without the user's confirmation: the server's guidance, else 5."""
    n = ((skill_state(base).get("guidance") or {}).get("limits") or {}).get("max_heads_without_asking")
    return n if isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 50 else BATCH_CONFIRM_ABOVE


def stay_current(args, out):
    """Before every command: finish a staged update, update when the server has a newer skill (checked at most hourly),
    and show the server's new notices. Problems here never stop the command."""
    inst = Install()
    if os.environ.get(UPDATED_ENV):
        out.extra["skill_updated"] = {"from": os.environ[UPDATED_ENV], "to": __version__,
                                      "skill_md": str(inst.skill_md) if inst.skill_md else None, "note": "Re-read SKILL.md before continuing."}
    elif not inst.why_not() and trusted_source(args.base):
        try:
            waiting = False
            if (inst.staged / "update.json").is_file() and inst.take_lock():
                try:
                    r = inst.apply_staged()
                finally:
                    inst.drop_lock()
                if r:
                    announce(out, r, inst)
                    waiting = r["state"] != "updated"   # a file still in use: no new download until it is swapped
                    if r["state"] == "updated" and r.get("to") != __version__:
                        continue_with_new_code(__version__)
            e = skill_state(args.base)
            if time.time() - e.get("checked_at", 0) >= CHECK_EVERY_S:
                try:
                    fetch_release(args.base, timeout=5, retries=0)
                except FNError:
                    e["checked_at"] = time.time() - CHECK_EVERY_S + RETRY_OFFLINE_S
                    STATE["dirty"] = True
            latest = e.get("latest")
            failed = e.get("update_failed") if isinstance(e.get("update_failed"), dict) else {}
            if waiting or not newer(latest, __version__):
                pass
            elif autoupdate_off():
                out.say("FaceNinja skill {} is available (this is {}). Automatic updates are off (FACENINJA_NO_AUTOUPDATE); "
                        "update with: python faceninja.py update".format(latest, __version__))
                out.extra["skill_update_available"] = {"current": __version__, "latest": latest}
            elif latest == e.get("skip_version"):
                pass   # rolled back from this version on purpose; a later one is taken
            elif failed.get("version") == latest and time.time() - failed.get("at", 0) < RETRY_OFFLINE_S:
                pass   # it just failed (a download, a checksum): not again on every command
            else:
                try:
                    r = update_now(args.base, out, inst)
                except FNError:
                    e["update_failed"] = {"version": latest, "at": time.time()}
                    STATE["dirty"] = True
                    raise
                e.pop("update_failed", None)
                if r and r["state"] == "updated":
                    continue_with_new_code(__version__)
        except (FNError, OSError, ValueError) as x:
            out.say("Could not update the FaceNinja skill ({}); continuing with {}.".format(plain(getattr(x, "message", x), 200), __version__))
    if args.cmd != "guidance":
        show_new_notices(args.base, out)


def cmd_update(args, out):
    inst = Install()
    why = inst.why_not()
    if args.rollback:
        if why:
            raise FNError("Cannot roll back: {}.".format(why), code="invalid_request", exit_code=EXIT_USAGE)
        v = (read_json(inst.previous / "VERSION.json") or {}).get("version")
        if not vtuple(v):
            raise FNError("There is no earlier version to go back to.", code="no_previous_version", exit_code=EXIT_USAGE)
        files = sorted(str(p.relative_to(inst.previous)).replace(os.sep, "/") for p in inst.previous.rglob("*") if p.is_file() and p.name != "VERSION.json")
        blobs = {rel: (inst.previous / rel).read_bytes() for rel in files if safe_rel(rel)}
        if not inst.take_lock():
            raise FNError("Another update of this skill is running; try again in a minute.", code="update_in_progress", exit_code=EXIT_PENDING)
        try:
            inst.leftovers()
            inst.stage(blobs, {"from": __version__, "to": v, "changes": "rolled back", "files": {r: hashlib.sha256(b).hexdigest() for r, b in blobs.items()}})
            inst.backup(blobs)
            r = inst.apply_staged()
        finally:
            inst.drop_lock()
        e = skill_state(args.base)
        e["skip_version"] = __version__
        STATE["dirty"] = True
        return out.result({"ok": True, "from": __version__, "to": v, "state": r and r["state"], "skip_version": __version__},
                          "FaceNinja skill rolled back {} -> {}. Re-read SKILL.md. Automatic updates skip {} and take the next version.".format(__version__, v, __version__))
    if (inst.staged / "update.json").is_file() and not why and inst.take_lock():
        try:
            r = inst.apply_staged()
        finally:
            inst.drop_lock()
        if r:
            announce(out, r, inst)
    rel = fetch_release(args.base)
    info = {"ok": True, "current": __version__, "latest": rel["version"], "min_version": rel.get("min_version"),
            "update_available": newer(rel["version"], __version__)}
    if args.check or not info["update_available"]:
        return out.result(info, "FaceNinja skill {}; the latest is {}{}.".format(__version__, rel["version"],
                          " (run `faceninja.py update` to update)" if info["update_available"] else ": up to date"))
    if why or not trusted_source(args.base):
        raise FNError("Cannot update: {}.".format(why or "updates come only from an https:// server"), code="invalid_request", exit_code=EXIT_USAGE)
    r = update_now(args.base, out, inst, rel)
    if r is None:
        raise FNError("Another update of this skill is running; try again in a minute.", code="update_in_progress", exit_code=EXIT_PENDING)
    skill_state(args.base).pop("skip_version", None)
    out.result(dict(info, updated=r["state"] == "updated", state=r["state"], to=r["to"], changes=r.get("changes")),
               "Done: {}.".format("updated to " + r["to"] if r["state"] == "updated" else "staged, finishes on the next run"))


def cmd_guidance(args, out):
    g = guidance(args.base, force=True)
    notices = active_notices(g)
    e = skill_state(args.base)
    e["seen"] = ((e.get("seen") if isinstance(e.get("seen"), list) else []) + [n["id"] for n in notices if n["id"] not in (e.get("seen") or [])])[-200:]
    STATE["dirty"] = True
    limits = g.get("limits") or {}
    lines = ["FaceNinja guidance from {} (follow it):".format(args.base)] + [notice_line(n) for n in notices] + (
        ["Limits: " + ", ".join("{} {}".format(plain(k, 40), plain(",".join(v) if isinstance(v, list) else v, 60)) for k, v in limits.items())] if limits else [])
    out.result({"ok": True, "rev": g.get("rev"), "limits": limits, "notices": notices}, "\n".join(lines) if notices or limits else "No guidance right now.")


# ---- command line -----------------------------------------------------------------------------------------------------

def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS, help="one JSON object on stdout, progress on stderr")
    common.add_argument("--base", default=argparse.SUPPRESS, help="API server (default $FACENINJA_API_BASE or {})".format(DEFAULT_BASE))

    ap = argparse.ArgumentParser(prog="faceninja.py", description="FaceNinja: your photos in, MetaHuman head out.", parents=[common])
    ap.add_argument("--version", action="version", version="faceninja.py " + __version__)
    sub = ap.add_subparsers(dest="cmd", metavar="COMMAND")

    s = sub.add_parser("login", parents=[common], help="sign in by approving a code in the browser")
    s.add_argument("--no-wait", action="store_true", help="print the code and exit; run login again to wait for the approval")
    s.add_argument("--max-wait", type=int, default=0, help="stop waiting after this many seconds (exit 75)")
    s.add_argument("--no-browser", action="store_true", help="do not open the approval page")
    s.add_argument("--client-name", help="name of the API key this creates (default: agent and host)")
    s.add_argument("--force", action="store_true", help="sign in again even if a working key is saved")
    s.add_argument("--force-new", action="store_true", help="ask for a new code instead of resuming a pending one")
    s.set_defaults(fn=cmd_login)

    sub.add_parser("whoami", parents=[common], help="who is signed in").set_defaults(fn=cmd_whoami)
    sub.add_parser("balance", parents=[common], help="credits left (and the heads they make) and what a head costs").set_defaults(fn=cmd_balance)

    def head_opts(p):
        p.add_argument("--formats", default="glb,zip", help="what to download: " + FORMATS_HELP + " (default glb,zip)")
        p.add_argument("--out", default="faceninja-out", help="folder for the files (default ./faceninja-out)")
        w = p.add_mutually_exclusive_group()
        w.add_argument("--wait", dest="wait", action="store_true", default=True, help="wait and download (default)")
        w.add_argument("--no-wait", dest="wait", action="store_false", help="create and return at once")
        p.add_argument("--max-wait", type=int, default=0, help="stop waiting after this many seconds (exit 75; run again to resume)")
        a = p.add_mutually_exclusive_group()
        a.add_argument("--arkit", dest="arkit", action="store_true", default=None, help="GLB/FBX with the 52 ARKit blendshapes (the default)")
        a.add_argument("--static", dest="arkit", action="store_false", help="GLB/FBX without blendshapes")
        p.add_argument("--dry-run", action="store_true", help="show the cost and balance, upload and spend nothing")
        p.add_argument("--refine", type=int, metavar="0-30", help="a slightly slimmer, sharper face, in percent (default 0: exactly as in the photos)")
        p.add_argument("--no-groom", action="store_true", help="no hair groom recipe (default: the head comes with one)")
        p.add_argument("--stubble", type=str.lower, choices=("keep", "none"), help="keep (default) or remove stubble from the skin")
        makeup_opts(p, "a makeup look for the skin, free: " + ", ".join(MAKEUP_LOOKS) + " (default none)")

    def makeup_opts(p, look_help):
        p.add_argument("--makeup", metavar="LOOK", help=look_help)
        p.add_argument("--makeup-option", action="append", metavar="KEY=VALUE",
                       help="tune the look (repeat): intensity=0-1, tone=keep|brighter|warmer|cooler|sun_kissed, tone_amount=0-1, "
                            "coverage=sheer|medium|full, lip_color=#rrggbb, blush_color=#rrggbb")

    make_help = "make heads from your photos, or a scan (beta) from several photos"
    make_help = "make heads from your photos"
    make_scan = "reconstruction from 2 to {} photos of one session. "
    focal_help = "with --scan: auto (default), or the lens's 35 mm-equivalent focal length in mm for every photo"
    s = sub.add_parser("make", parents=[common], help=make_help,
                       description="Make heads from your photos: 1 to {} photos of the same person make one head (up to 8 are used; put the "
                                   "front photo first and keep the same neutral expression). With --scan (beta): 3D "
                                   "{}How to shoot a scan: https://faceninja.net{}".format(MAX_PHOTOS, make_scan.format(MAX_PHOTOS), SCAN_TIPS))
    s.add_argument("--public-figure", action="store_true", help=argparse.SUPPRESS)   # kept for old scripts: FaceNinja refuses such a head
    s.add_argument("photos", nargs="*", metavar="PHOTO", help="photos of one person (JPEG, PNG, WebP, HEIC, AVIF); with --scan " + SCAN_WHAT)
    s.add_argument("--name", help="a name for the head (default: the first photo's file name)")
    s.add_argument("--new", action="store_true", help="make a new head even if these photos already made one in --out")
    s.add_argument("--scan", action="store_true", help="a scan (beta): 3D reconstruction from " + SCAN_WHAT)
    s.add_argument("--main", metavar="PHOTO", help="the photo the head starts from (one of the photos; default: the first, or a front photo when the first is turned)")
    s.add_argument("--sex", type=str.lower, choices=("auto", "female", "male"), default="auto",
                   help="the person's sex, for the neck, shoulders and groom recipe: auto (default: read from the photos), female or male")
    s.add_argument("--focal-length", metavar="auto|MM", help=focal_help)
    s.add_argument("--texture", type=str.lower, choices=("pbr", "raw"), help="with --scan: pbr (default; evenly lit skin with PBR maps) or raw (the skin as the photos show it)")
    s.add_argument("--no-cleanup", action="store_true", help="with --scan and the pbr texture: keep hair and marks on the skin as they are")
    head_opts(s)
    s.set_defaults(fn=cmd_make)

    s = sub.add_parser("status", parents=[common], help="where a head stands")
    s.add_argument("id")
    s.add_argument("--wait", action="store_true", help="wait until it is completed or failed")
    s.add_argument("--max-wait", type=int, default=0, help="stop waiting after this many seconds (exit 75)")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("confirm", parents=[common], help="answer the confirmation of a paused head (exit 76): the user confirms the statement, or declines")
    s.add_argument("id")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--confirmed-by-user", action="store_true",
                   help="the user read the statement just now and said yes (an agent passes this only after asking the user; never on its own)")
    g.add_argument("--decline", action="store_true", help="the user said no: the head is not built and goes back to the balance")
    s.add_argument("--wait", action="store_true", help="after confirming, wait for the head and download its files")
    s.add_argument("--max-wait", type=int, default=0, help="stop waiting after this many seconds (exit 75)")
    s.add_argument("--formats", default="glb,zip")
    s.add_argument("--out", default="faceninja-out")
    a = s.add_mutually_exclusive_group()
    a.add_argument("--arkit", dest="arkit", action="store_true", default=None)
    a.add_argument("--static", dest="arkit", action="store_false")
    s.set_defaults(fn=cmd_confirm_likeness)

    s = sub.add_parser("choose", parents=[common], help="answer a head that asks about a photo that may show a different person (exit 77)")
    s.add_argument("id")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--continue", dest="go", action="store_true",
                   help="build the head without the photo(s) it asks about (no new charge; fewer photos can make it less accurate)")
    g.add_argument("--cancel", dest="go", action="store_false", help="do not build it: its credits go back to the balance")
    s.add_argument("--confirmed-by-user", action="store_true",
                   help="the user saw the photo(s) just now and chose to continue (an agent passes this only after asking the user)")
    s.add_argument("--wait", action="store_true", help="after continuing, wait for the head and download its files")
    s.add_argument("--max-wait", type=int, default=0, help="stop waiting after this many seconds (exit 75)")
    s.add_argument("--formats", default="glb,zip")
    s.add_argument("--out", default="faceninja-out")
    a = s.add_mutually_exclusive_group()
    a.add_argument("--arkit", dest="arkit", action="store_true", default=None)
    a.add_argument("--static", dest="arkit", action="store_false")
    s.set_defaults(fn=cmd_choose)

    s = sub.add_parser("download", parents=[common], help="download a finished head's files (models, its extra files, the premium preview)")
    s.add_argument("id")
    s.add_argument("--formats", default="glb,zip", help="what to download: " + FORMATS_HELP + " (default glb,zip)")
    s.add_argument("--out", default="faceninja-out")
    a = s.add_mutually_exclusive_group()
    a.add_argument("--arkit", dest="arkit", action="store_true", default=None)
    a.add_argument("--static", dest="arkit", action="store_false")
    s.add_argument("--version", type=int, metavar="N", help="an earlier version of the head (see status); default: the current one")
    makeup_opts(s, "the files with a makeup look (free during the beta, one look a head; none: a head ordered with a look, without it)")
    # 1.9.0: the API's file options (a file made on request the first time, usually within a minute)
    s.add_argument("--texture-size", dest="texture_size", type=str.lower, choices=FILE_OPTIONS["texture_size"], help="texture size of GLB, FBX and OBJ (default 4k)")
    s.add_argument("--texture", type=str.lower, choices=FILE_OPTIONS["texture"], help="texture files of GLB, FBX and OBJ: jpg (default), png, or none")
    s.add_argument("--normal-map", dest="normal_map", type=str.lower, choices=FILE_OPTIONS["normal_map"], help="normal map convention of GLB, FBX and OBJ (default opengl)")
    s.add_argument("--cornea", type=str.lower, choices=FILE_OPTIONS["cornea"], help="eye cornea of the GLB: blend (default), transmission or none (OBJ and FBX: none only)")
    s.add_argument("--scale", type=str.lower, choices=FILE_OPTIONS["scale"], help="standard (default) or measured (sized from the eyes' irises); GLB, FBX, OBJ, STL, PLY")
    s.set_defaults(fn=cmd_download)

    batch_desc = ("One head per photo in a folder, or per subfolder with --per-person-subfolders. Photos only: a scan is made "
                  "with `make --scan`.")
    s = sub.add_parser("batch", parents=[common], help="one head per photo, or per subfolder with --per-person-subfolders (photos only)",
                       description=batch_desc)
    s.add_argument("folder")
    s.add_argument("--per-person-subfolders", action="store_true", help="each subfolder holds 1-15 photos of one person")
    s.add_argument("--yes", action="store_true", help="the user confirmed the cost (needed above {})".format(credits_text(BATCH_CONFIRM_ABOVE * HEAD_CREDITS)))
    head_opts(s)
    s.set_defaults(fn=cmd_batch)

    s = sub.add_parser("samples", parents=[common], help="list the free sample heads (they download on the website only)")
    # kept for old instructions: --download answers samples_web_only with the samples page (they download on the website only)
    s.add_argument("--download", metavar="ID", help=argparse.SUPPRESS)
    s.add_argument("--formats", help=argparse.SUPPRESS)
    s.add_argument("--out", help=argparse.SUPPRESS)
    s.set_defaults(fn=cmd_samples)

    s = sub.add_parser("list", parents=[common], help="your heads, newest first")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--status")
    s.add_argument("--all", action="store_true", help="every page, not only the newest --limit heads")
    s.set_defaults(fn=cmd_list)

    # 1.9.0: the rest of Factory's head page and Developers page
    s = sub.add_parser("delete", parents=[common], help="delete a head (a head still being built is cancelled and its credits go back)")
    s.add_argument("id")
    s.add_argument("--yes", action="store_true", help="the user confirmed (it cannot be undone)")
    s.set_defaults(fn=cmd_delete)

    s = sub.add_parser("photos", parents=[common], help="a head's own photos: list, save, save as one ZIP, or delete them now")
    s.add_argument("id")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--delete", action="store_true", help="delete the photos now (the head and its files stay); needs --yes")
    g.add_argument("--download", metavar="DIR", help="save every photo into DIR")
    s.add_argument("--zip", metavar="FILE", help="save all photos as one ZIP file")
    s.add_argument("--yes", action="store_true", help="the user confirmed the deletion")
    s.set_defaults(fn=cmd_photos)

    s = sub.add_parser("webhooks", parents=[common], help="the account's webhook endpoints: list (with recent deliveries), add, remove")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--add", metavar="URL", help="an https URL that receives head events (the signing secret is shown once)")
    g.add_argument("--remove", metavar="ID", help="remove this endpoint")
    s.add_argument("--events", help="with --add: a comma list of " + ", ".join(WEBHOOK_EVENTS) + " (default all)")
    s.set_defaults(fn=cmd_webhooks)

    s = sub.add_parser("live", parents=[common], help="a head's private stream links for OBS: list, make one, revoke")
    s.add_argument("id")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--new", action="store_true", help="make a link (shown once)")
    g.add_argument("--revoke", metavar="LINK|all", help="revoke one link, or all of this head's")
    s.add_argument("--days", type=int, help="with --new: how long the link works, 1 to 90 days (default 30)")
    s.add_argument("--label", help="with --new: a name for the link")
    s.set_defaults(fn=cmd_live)

    s = sub.add_parser("kit", parents=[common], help="download the Creator Kit (included with the first purchase)")
    s.add_argument("--out", default="faceninja-out", help="folder for the ZIP (default ./faceninja-out)")
    s.add_argument("--check", action="store_true", help="only say whether this account may download it")
    s.set_defaults(fn=cmd_kit)

    s = sub.add_parser("buy", parents=[common], help="buy credits: a payment page link the user opens and pays on (without PACK: the packs)")
    s.add_argument("pack", nargs="?", metavar="PACK", help="a pack id (head1, heads5, heads20) or its number of heads (1, 5, 20)")
    s.add_argument("--promo", metavar="CODE", help="a promotion code")
    s.add_argument("--country", metavar="CC", help="the buyer's billing country (two letters), for the currency and tax; default: where the request comes from")
    s.add_argument("--wait", action="store_true", help="wait until the user has paid and the credits are on the balance")
    s.add_argument("--max-wait", type=int, default=0, help="with --wait: stop waiting after this many seconds (exit 75; the link keeps working)")
    s.set_defaults(fn=cmd_buy)

    s = sub.add_parser("purchases", parents=[common], help="the account's purchases (amount, credits, date, status; invoices are in Factory)")
    s.add_argument("--all", action="store_true", help="every page")
    s.set_defaults(fn=cmd_purchases)

    sub.add_parser("referral", parents=[common], help="the account's invite link and what it brought").set_defaults(fn=cmd_referral)

    s = sub.add_parser("logout", parents=[common], help="revoke and forget the saved key")
    s.add_argument("--keep-key", action="store_true", help="forget the key here but leave it valid on the server")
    s.set_defaults(fn=cmd_logout)

    s = sub.add_parser("update", parents=[common], help="update the skill now (it also updates itself at most hourly)")
    u = s.add_mutually_exclusive_group()
    u.add_argument("--check", action="store_true", help="only say whether a newer version exists")
    u.add_argument("--rollback", action="store_true", help="go back to the version before the last update")
    s.set_defaults(fn=cmd_update)
    sub.add_parser("guidance", parents=[common], help="the server's current rules and notices for agents").set_defaults(fn=cmd_guidance)

    s = sub.add_parser("attest", parents=[common], help="the user confirms, once per computer, that they may use the photos (asked before the first head)")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="only say whether it is confirmed (exit 3 if not)")
    g.add_argument("--revoke", action="store_true", help="forget the confirmation; the next head asks again")
    g.add_argument("--confirmed-by-user", action="store_true",
                   help="the user read the text and said yes just now (an agent passes this only after asking the user; never on its own)")
    s.set_defaults(fn=cmd_attest)

    global ARGV
    ARGV = list(sys.argv[1:] if argv is None else argv)
    args, extra = ap.parse_known_args(argv)
    if extra and getattr(args, "cmd", None) == "make":
        print("Error: Heads from a text description are no longer offered. FaceNinja makes heads from photos.", file=sys.stderr)
        return EXIT_USAGE
    if extra and getattr(args, "cmd", None) == "batch" and any(x.split("=")[0] in SCAN_FLAGS for x in extra):
        print("Error: batch makes heads from photos only. A scan ({}): python faceninja.py make --scan FILE...".format(SCAN_WHAT),
              file=sys.stderr)
        return EXIT_USAGE
    if extra:
        ap.error("unrecognized arguments: " + " ".join(extra))
    args.json = getattr(args, "json", False)
    args.base = norm_base(getattr(args, "base", None) or os.environ.get("FACENINJA_API_BASE"))
    out = Out(args.json)
    if not getattr(args, "fn", None):
        ap.print_help()
        return EXIT_USAGE
    try:
        if args.cmd != "update":
            stay_current(args, out)
        args.fn(args, out)
        return EXIT_OK
    except FNError as e:
        # the API refuses a skill this old: update, then run the command once more with the new code
        if (e.code == "skill_update_required" and not os.environ.get(UPDATED_ENV) and not autoupdate_off() and not Install().why_not()
                and trusted_source(args.base)):
            try:
                r = update_now(args.base, out, Install(), fetch_release(args.base))
                if r and r["state"] == "updated":
                    continue_with_new_code(__version__)
            except (FNError, OSError, ValueError) as x:
                out.say("Could not update the FaceNinja skill: {}".format(plain(getattr(x, "message", x), 200)))
        if args.json:
            err = {"code": e.code, "message": e.message}
            if e.hint:
                err["hint"] = e.hint
            if e.request_id:
                err["request_id"] = e.request_id
            if (e.data or {}).get("retry_after"):
                err["retry_after_s"] = e.data["retry_after"]
            if (e.data or {}).get("kind"):   # photo_not_accepted: not_original, no_single_face, blank or small_face; rate_limited: refused_requests
                err["kind"] = e.data["kind"]
            for k in BACKOFF_FIELDS:   # 1.10.0: when the account may send the next request, and what was refused
                if k in (e.data or {}):
                    err[k] = e.data[k]
            extra = {k: v for k, v in (e.data or {}).items() if k not in ("retry_after", "kind") + BACKOFF_FIELDS}
            extra.update(out.extra)
            print(json.dumps(dict({"ok": False, "error": err}, **extra), indent=2, default=str), flush=True)
        else:
            print("Error: {}".format(e.message), file=sys.stderr)
            if e.hint:
                print("  {}".format(e.hint), file=sys.stderr)
            if (e.data or {}).get("next_eligible_at"):   # 1.10.0: when the next request may go
                print("  The next request may be sent at {} (in {} s).".format(e.data["next_eligible_at"], e.data.get("retry_after") or "?"), file=sys.stderr)
            if e.request_id:
                print("  (request id {})".format(e.request_id), file=sys.stderr)
        return e.exit_code
    except KeyboardInterrupt:
        print("\nStopped. A head that was created keeps building; check it with `faceninja.py list`.", file=sys.stderr)
        return 130
    except Exception as e:     # a bug or a full disk must reach an agent as one readable error, not a Python traceback
        msg = "{}: {}".format(type(e).__name__, e)
        hint = "Not a FaceNinja error. If a head was already created, run the same command again: it resumes. Otherwise report this to support@faceninja.net."
        if args.json:
            print(json.dumps(dict({"ok": False, "error": {"code": "unexpected_error", "message": msg, "hint": hint}}, **out.extra), indent=2, default=str), flush=True)
        else:
            print("Error: {}\n  {}".format(msg, hint), file=sys.stderr)
        return EXIT_ERROR
    finally:
        save_skill_state()


if __name__ == "__main__":
    sys.exit(main())
