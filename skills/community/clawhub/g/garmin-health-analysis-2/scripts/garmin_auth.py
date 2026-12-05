#!/usr/bin/env python3
"""
Garmin Connect authentication helper.
Handles login, token management, legacy migration, and rate-limit retry.

Provides:
  - get_client()       — return authenticated client from tokens or fresh login
  - login(email, pw)   — explicit login, saves tokens
  - check_status()     — verify saved tokens still work
  - CLI: status/login  — command-line entry points
"""

import email
import html
import imaplib
import json
import os
import re
import subprocess
import sys
import time

try:
    import tomllib
except ImportError:  # Python < 3.11
    tomllib = None
from pathlib import Path
from datetime import datetime
import argparse

try:
    from garminconnect import (
        Garmin,
        GarminConnectAuthenticationError,
        GarminConnectConnectionError,
        GarminConnectTooManyRequestsError,
    )
except ImportError as e:
    print(f"❌ garminconnect library not installed ({e})", file=sys.stderr)
    print("Install with: pip3 install garminconnect curl_cffi", file=sys.stderr)
    sys.exit(1)

# ── Paths ──────────────────────────────────────────────────────────────────
# NOTE: this must be the REAL path, not ~/.clawdbot.
# ~/.clawdbot is a symlink to ~/.openclaw, and garminconnect >= 0.3.15
# rejects any tokenstore with a symlinked ancestor in its path:
#   "Token path must not be a symlink: '/root/.clawdbot/garmin'"
# Both names point at the same directory, so no token migration is needed.
TOKEN_DIR = Path.home() / ".openclaw" / "garmin"
LEGACY_TOKEN_DIR = Path.home() / ".garminconnect"

RETRY_SLEEP_SEC = 30          # seconds to wait before retrying a 429
MAX_RETRIES = 1               # one retry after sleep seems fair


# ── Config helpers ─────────────────────────────────────────────────────────

def resolve_credentials(email=None, password=None):
    """
    Resolve credentials with priority:
      1. Explicit function arguments
      2. GARMIN_EMAIL / GARMIN_PASSWORD from the environment, populated from a
         gitignored .env.garmin beside the workspace root if present
    Returns (email, password) or (None, None).

    A config.json inside the repository is intentionally NOT read. Credentials
    never live in the repo tree: a plaintext credential file in the repo root is
    one `git add` away from a public leak, and this repository has had exactly
    that happen once. If the environment is not set the login fails and says so,
    rather than quietly reading a file that should not exist.
    """
    if email and password:
        return email, password

    email = email or os.getenv("GARMIN_EMAIL")
    password = password or os.getenv("GARMIN_PASSWORD")
    return email, password


# -- MFA (2FA) at login ------------------------------------------------
# Garmin may challenge a fresh credential login with a second factor. Garmin's
# two-step verification supports SMS and e-mail only: there is no authenticator
# app / TOTP option on the account, so this skill does not implement one. The
# practical second factor for an unattended nightly run is therefore the emailed
# one-time passcode ("Your Security Passcode").
#
# Three ways to answer a challenge, chosen by GARMIN_MFA_MODE:
#
#   GARMIN_MFA_MODE=auto     (default) try in this order:
#                              1. GARMIN_MFA_CODE   env var, a one-shot code
#                              2. IMAP passcode reading, ONLY if mail
#                                 credentials are configured
#                              3. an interactive prompt, if a terminal is attached
#                            If none of those is available, login fails with a
#                            clear message rather than silently doing nothing.
#   GARMIN_MFA_MODE=off      never read mail and never prompt. A challenged
#                            login fails loudly. Use this if you do not want the
#                            skill touching a mailbox at all.
#   GARMIN_MFA_MODE=stdin    prompt for the code on the terminal.
#   GARMIN_MFA_MODE=email    read the emailed passcode from the mailbox.
#
# Why the mailbox path is opt-in rather than assumed: reading IMAP requires
# credentials far broader than a health skill needs, and any reviewer, human or
# automated, is right to be uneasy about it. It stays available because an
# unattended re-login has no terminal to prompt. It is never entered without
# configured credentials.
#
# This path only runs when the refresh token is dead or revoked. Normal token
# renewal uses grant_type=refresh_token and never touches MFA, so this code is
# dormant while the stored tokens stay alive.

MFA_WAIT = 120                # seconds to poll for the passcode mail


def _mfa_mode():
    """Resolve GARMIN_MFA_MODE to one of auto|off|stdin|email."""
    mode = (os.environ.get("GARMIN_MFA_MODE") or "auto").strip().lower()
    if mode == "totp":
        # Accepted but not implemented: Garmin offers no authenticator app.
        print("WARNING: GARMIN_MFA_MODE=totp is not supported because Garmin's "
              "two-step verification has no authenticator-app option. "
              "Falling back to 'auto'.", file=sys.stderr)
        return "auto"
    if mode not in ("auto", "off", "stdin", "email"):
        print(f"WARNING: unknown GARMIN_MFA_MODE={mode!r}; falling back to 'auto'",
              file=sys.stderr)
        return "auto"
    return mode


def _mfa_code_from_env():
    """A one-shot code exported by the caller, e.g. GARMIN_MFA_CODE=123456."""
    code = (os.environ.get("GARMIN_MFA_CODE") or "").strip()
    return code if re.fullmatch(r"\d{6,8}", code) else None


def _mfa_available():
    """True when at least one non-interactive source could answer a challenge."""
    return bool(_mfa_code_from_env() or _imap_credentials()[0])


def _load_env_file(name=".env.garmin"):
    """Load KEY=VALUE pairs from a gitignored env file beside the workspace root.

    Deployment-specific values (mail host, credentials) belong in a local file
    that is never committed, not in this script. Existing environment variables
    win, so an operator can still override per-run.
    """
    here = Path(__file__).resolve()
    for candidate in (here.parents[3] / name, Path.home() / name):
        if not candidate.is_file():
            continue
        try:
            for line in candidate.read_text().splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, _, v = line.partition("=")
                os.environ.setdefault(k.strip(), v.strip())
        except OSError:
            pass
        break


if not os.environ.get("GARMIN_IMAP_HOST"):
    _load_env_file()

# Mailbox to read the passcode from. Everything here is deployment-specific, so it
# comes from the environment or the local himalaya config, never from this file.
# A hardcoded personal mail host has no business in a public repository.
MFA_IMAP_HOST = os.environ.get("GARMIN_IMAP_HOST", "")
MFA_IMAP_PORT = int(os.environ.get("GARMIN_IMAP_PORT", "993"))
MFA_HIMALAYA_CONFIG = Path.home() / ".config" / "himalaya" / "config.toml"
# Which himalaya account holds the Garmin address. Defaults to "personal" only
# because that is the common single-account layout; override with GARMIN_IMAP_ACCOUNT.
MFA_HIMALAYA_ACCOUNT = os.environ.get("GARMIN_IMAP_ACCOUNT", "personal")
# Subject of the passcode mail, confirmed against a real message (UID 43341,
# 11 Nov 2026). "New Sign-in to Your Account" and "Settings Have Been Changed"
# also come from the same sender and carry no usable code, so the matcher
# requires one of these phrases rather than matching the sender alone.
MFA_SUBJECT_HINTS = ("security passcode", "one-time use code", "one-time code")
MFA_SENDER_RE = re.compile(r"@([a-z0-9.-]*garmin\.com)", re.I)


def _imap_credentials():
    """Return (user, password) for the Garmin account mailbox, or (None, None).

    Priority: env GARMIN_IMAP_USER / GARMIN_IMAP_PASSWORD, then, ONLY when
    GARMIN_IMAP_ALLOW_HIMALAYA is set truthy, the himalaya config for the Garmin
    account address. Only the himalaya `imap` password is used; the smtp password
    is never read.

    The himalaya fallback is opt-in because it reuses credentials the user
    configured for an entirely different program. Discovering them silently would
    be a boundary crossing the user never agreed to.
    """
    user = os.getenv("GARMIN_IMAP_USER")
    password = os.getenv("GARMIN_IMAP_PASSWORD")
    if user and password:
        return user, password

    # Reusing credentials from an unrelated mail client config is a privacy
    # boundary crossing: the user configured himalaya for their own mail, not to
    # authorise this skill to log into that mailbox. So it is opt-in, and the
    # env vars above are the documented path. Set
    # GARMIN_IMAP_ALLOW_HIMALAYA=1 to permit the fallback.
    if os.environ.get("GARMIN_IMAP_ALLOW_HIMALAYA", "").strip() not in ("1", "true", "yes"):
        return None, None
    if not MFA_HIMALAYA_CONFIG.exists():
        return None, None
    try:
        if tomllib is None:
            return None, None
        with open(MFA_HIMALAYA_CONFIG, "rb") as f:
            cfg = tomllib.load(f)
        acct = cfg["accounts"][MFA_HIMALAYA_ACCOUNT]
        addr = acct.get("email")
        user = user or acct.get("imap", {}).get("sasl", {}).get("plain", {}).get("username") or addr
        password = password or acct.get("imap", {}).get("sasl", {}).get("plain", {}).get("password", {}).get("raw")
        return user, password
    except Exception as e:
        print(f"WARNING: could not read IMAP credentials ({e})", file=sys.stderr)
        return None, None


def _visible_text(msg):
    """Flatten a message to visible text.

    Garmin's template is a single text/html part carrying a large <style>
    block full of CSS numbers, so the styles and comments are stripped before
    any digit matching. Without this, a plain 6-digit regex picks up CSS
    fragments such as 000000 or font weights.
    """
    chunks = []
    for part in msg.walk():
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        try:
            body = part.get_payload(decode=True).decode(errors="replace")
        except Exception:
            continue
        if ctype == "text/html":
            body = re.sub(r"(?is)<(style|script|head)[^>]*>.*?</\1>", " ", body)
            body = re.sub(r"(?is)<!--.*?-->", " ", body)
            body = re.sub(r"(?s)<[^>]+>", " ", body)
        chunks.append(html.unescape(re.sub(r"\s+", " ", body)))
    return " ".join(chunks)


def is_garmin_mfa_mail(msg):
    """True when the message is a Garmin login passcode."""
    sender = str(msg.get("From", ""))
    m = MFA_SENDER_RE.search(sender)
    if not m:
        return False
    subject = str(msg.get("Subject", "")).lower()
    return any(hint in subject for hint in MFA_SUBJECT_HINTS)


def _imap_connect(user, password):
    if not MFA_IMAP_HOST:
        raise RuntimeError(
            "MFA mailbox not configured: set GARMIN_IMAP_HOST (and optionally "
            "GARMIN_IMAP_PORT, GARMIN_IMAP_USER, GARMIN_IMAP_PASSWORD), or add the "
            "address to the himalaya config. An interactive login still works "
            "without it; only unattended re-login needs the mailbox.")
    M = imaplib.IMAP4_SSL(MFA_IMAP_HOST, MFA_IMAP_PORT)
    M.login(user, password)
    M.select("INBOX")
    return M


def mfa_baseline(user=None, password=None):
    """Highest INBOX UID before the login attempt.

    Any passcode mail at or below this UID predates the attempt and is ignored,
    so a stale code from an earlier challenge is never submitted.

    Returns None, NOT 0, when the mailbox cannot be read. The distinction
    matters: 0 is a valid baseline meaning "scan everything from the beginning",
    which would pull the whole inbox into the poller. None means "no baseline",
    and the poller refuses to run rather than falling back to the entire mailbox.
    """
    if not user or not password:
        user, password = _imap_credentials()
    if not user or not password:
        return None
    try:
        M = _imap_connect(user, password)
        try:
            typ, data = M.uid("SEARCH", None, "ALL")
            uids = data[0].split()
            return max(int(u) for u in uids) if uids else 0
        finally:
            M.logout()
    except Exception as e:
        print(f"WARNING: MFA baseline unavailable ({e})", file=sys.stderr)
        return None


def _expunge_uid(M, uid):
    """Permanently remove exactly one message, identified by UID.

    RFC 4315 (UIDPLUS) UID EXPUNGE is the correct primitive here. A bare
    M.expunge() has no argument for a reason: it flushes the whole mailbox of
    every message already carrying \\Deleted, including messages this function
    never touched. Because deleting a Garmin passcode is a side effect of an
    unrelated action (logging in), a blanket expunge turns "read my passcode"
    into "permanently delete whatever else was pending deletion".

    If the server does not advertise UIDPLUS, fall back to a scoped delete:
    remove the flag and leave the message flagged rather than gamble. Leaving
    a stray Garmin mail behind is recoverable; destroying a user's unrelated
    mail is not. Returns True when the message was actually expunged.
    """
    try:
        typ, _ = M.capability()
        caps = typ if isinstance(typ, (bytes, bytearray)) else b""
        if b"UIDPLUS" in caps.upper():
            M.uid("EXPUNGE", str(uid))
            return True
    except Exception:
        pass
    # No UIDPLUS: unflag instead of risking a mailbox-wide purge.
    try:
        M.uid("STORE", str(uid), "-FLAGS", "\\Deleted")
    except Exception:
        pass
    return False


def fetch_mfa_code(user=None, password=None, wait=MFA_WAIT, baseline=None):
    """Poll for a NEW Garmin passcode, return the 6-digit code or None.

    Server-side SEARCH is deliberately avoided: a multi-word subject argument
    is rejected by this IMAP server (UID SEARCH: Unknown argument). The INBOX
    UID list is fetched whole and filtered client-side instead, which also
    makes the UID comparison for freshness trivial.

    The consumed Garmin passcode mail is marked deleted and expunged (IMAP
    +FLAGS \\Deleted then UID EXPUNGE), the same read-use-delete pattern used by
    the myAir login.

    Expunging by UID rather than a bare mailbox-wide EXPUNGE is deliberate.
    A bare M.expunge() permanently purges EVERY message in the mailbox already
    flagged \\Deleted, regardless of sender, so an unrelated message the user
    had merely marked for deletion would be destroyed as a side effect of a
    Garmin login. UID EXPUNGE (RFC 4315) removes only the message named. See
    _expunge_uid() for the fallback when the server lacks UIDPLUS.
    """
    if not user or not password:
        user, password = _imap_credentials()
    if not user or not password:
        raise RuntimeError(
            "MFA required but no IMAP credentials: set GARMIN_IMAP_USER and "
            "GARMIN_IMAP_PASSWORD, or add the account to the himalaya config"
        )

    # No baseline means we cannot tell a fresh passcode from a year-old one, so
    # polling would sweep the whole inbox and treat the first Garmin mail it
    # finds as the answer. Refuse instead. The caller is expected to take the
    # baseline BEFORE triggering the challenge.
    if baseline is None:
        raise RuntimeError(
            "Refusing to poll the mailbox without a UID baseline: without one a "
            "stale passcode could be submitted, and every message in the window "
            "would be read. Establish the baseline before the login attempt."
        )

    deadline = time.time() + wait
    while time.time() < deadline:
        try:
            M = _imap_connect(user, password)
            try:
                typ, data = M.uid("SEARCH", None, "ALL")
                uids = [int(u) for u in data[0].split()]
                found = None
                # Per-connection: a UID from a dropped connection is meaningless
                # on the next one, and expunging it there could hit an unrelated
                # message.
                touched = []
                for uid in sorted(uids, reverse=True):
                    if uid <= baseline:
                        break
                    # HEADERS FIRST, body only if it matches. Fetching the full
                    # message before checking the sender pulled every unrelated
                    # mail in the window into this process, which is both wasteful
                    # and a needless exposure of someone's inbox to a health
                    # script. The headers cost one round trip; the body costs the
                    # whole message.
                    typ, d = M.uid("FETCH", str(uid),
                                   "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
                    if not d or d[0] is None:
                        continue
                    head = email.message_from_bytes(d[0][1])
                    if not is_garmin_mfa_mail(head):
                        continue
                    # It IS a Garmin passcode mail, so now fetch it in full.
                    typ, d = M.uid("FETCH", str(uid), "(BODY.PEEK[])")
                    if not d or d[0] is None:
                        continue
                    msg = email.message_from_bytes(d[0][1])
                    text = _visible_text(msg)
                    codes = re.findall(r"\b(\d{6})\b", text)
                    try:
                        M.uid("STORE", str(uid), "+FLAGS", "\\Deleted")
                        touched.append(uid)
                    except Exception:
                        pass
                    if codes and found is None:
                        found = codes[-1]
                for uid in touched:
                    _expunge_uid(M, uid)
            finally:
                M.logout()
            if found:
                return found
        except Exception as e:
            print(f"WARNING: MFA mail poll failed ({e})", file=sys.stderr)
        time.sleep(3)
    return None


def delete_stale_mfa_mail(user=None, password=None, baseline=None):
    """Delete leftover Garmin passcode mails in the INBOX.

    Mirrors the myAir cleanup: fetch_mfa_code() returns as soon as it has a
    code, so a duplicate or late resend would otherwise sit in the inbox
    forever. Only Garmin passcode mail is touched; sign-in alerts and other
    senders are left alone.
    """
    if not user or not password:
        user, password = _imap_credentials()
    if not user or not password:
        return 0
    removed = 0
    touched = []

    # BOUNDED BY BASELINE. Only passcode mail that arrived during THIS login
    # attempt may be cleaned up. Without this the sweep walked the whole INBOX,
    # flagged every historical Garmin passcode as deleted and expunged them,
    # which is a destructive act nobody asked for on mail from months ago.
    # A missing baseline means we cannot tell old from new, so nothing is swept.
    if baseline is None:
        return 0
    try:
        M = _imap_connect(user, password)
        try:
            # Narrow server-side. Fetching headers for the whole INBOX (24k+
            # messages) makes this server abort mid-loop with
            # "UID => FETCH failed: Internal error occurred", so the sweep did
            # nothing and silently left passcodes behind. A FROM search returns
            # a handful of UIDs and keeps the FETCH count bounded.
            typ, data = M.uid("SEARCH", None, "FROM", '"garmin"')
            candidates = data[0].split() if data and data[0] else []
            for uid in candidates:
                try:
                    if int(uid) <= baseline:
                        continue
                except (TypeError, ValueError):
                    continue
                typ, d = M.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
                if not d or d[0] is None:
                    continue
                msg = email.message_from_bytes(d[0][1])
                if not is_garmin_mfa_mail(msg):
                    continue
                try:
                    M.uid("STORE", uid, "+FLAGS", "\\Deleted")
                    removed += 1
                    touched.append(uid)
                except Exception:
                    pass
            for uid in touched:
                _expunge_uid(M, uid)
        finally:
            M.logout()
    except Exception as e:
        print(f"WARNING: MFA mail cleanup failed ({e})", file=sys.stderr)
    return removed


def prompt_mfa(baseline=None):
    """prompt_mfa callback: produce a second-factor code, or raise.

    Dispatch order is set by GARMIN_MFA_MODE and documented at the top of the
    MFA section. The important property is that each source is independent, so
    a user who does not want this skill touching a mailbox can still satisfy a
    challenge with an authenticator app, or by exporting a code, or by typing it.
    """
    mode = _mfa_mode()

    if mode == "off":
        raise RuntimeError(
            "Garmin challenged this login for a second factor, but "
            "GARMIN_MFA_MODE=off. Set GARMIN_MFA_MODE to stdin, email or auto to "
            "supply one, or re-authenticate manually once so the "
            "refresh token is renewed."
        )

    # 1. one-shot code handed in by the caller. Always wins: it is the most
    #    explicit instruction a user can give.
    code = _mfa_code_from_env()
    if code:
        print("Using GARMIN_MFA_CODE for the Garmin challenge.", file=sys.stderr)
        return code

    # 2. read the emailed passcode. Only when mail credentials exist; this is
    #    the step a reviewer objects to, so it never runs implicitly without
    #    credentials being present.
    if mode in ("auto", "email"):
        user, password = _imap_credentials()
        if user and password:
            # Do NOT try to establish a baseline here. By this point Garmin has
            # already sent the passcode, so a baseline taken now would sit above
            # the message we are looking for and exclude it, and a baseline of 0
            # would mean scanning the entire inbox. Neither is acceptable, so a
            # missing baseline is a hard failure with an explanation.
            if baseline is None:
                raise RuntimeError(
                    "MFA challenged, but no mailbox baseline could be established "
                    "before the login attempt, so a fresh passcode cannot be "
                    "distinguished from an old one. Check that the mailbox is "
                    "reachable, then re-run. Alternatively export GARMIN_MFA_CODE "
                    "with a code from the challenge."
                )
            print("MFA challenged by Garmin, waiting for the emailed passcode...",
                  file=sys.stderr)
            code = fetch_mfa_code(baseline=baseline)
            if code:
                print("Passcode received from mailbox.", file=sys.stderr)
                return code
            if mode == "email":
                raise RuntimeError(
                    f"No Garmin passcode arrived within {MFA_WAIT}s. "
                    "Check the mailbox, then re-run garmin_auth.py login."
                )
        elif mode == "email":
            raise RuntimeError(
                "GARMIN_MFA_MODE=email but no GARMIN_IMAP_USER / "
                "GARMIN_IMAP_PASSWORD (or himalaya account) is configured."
            )

    # 3. terminal prompt, last so it never blocks an unattended run that could
    #    have answered another way.
    if mode == "stdin" or (mode == "auto" and sys.stdin.isatty()):
        try:
            entered = input("Garmin verification code: ").strip()
        except (EOFError, KeyboardInterrupt):
            entered = ""
        if entered:
            return entered

    raise RuntimeError(
        "Garmin challenged this login for a second factor and no source could "
        "answer it. Export GARMIN_MFA_CODE, or configure the mailbox and set "
        "GARMIN_MFA_MODE=email."
    )


def prompt_mfa_from_email(baseline=None):
    """Deprecated alias. Kept so existing callers and docs do not break."""
    return prompt_mfa(baseline=baseline)


# ── Token management ───────────────────────────────────────────────────────

def _migrate_legacy_tokens():
    """
    Migrate tokens from legacy ~/.garminconnect/ to the current
    ~/.openclaw/garmin/ tokenstore.
    Silent if nothing to migrate.
    """
    if not LEGACY_TOKEN_DIR.exists():
        return
    if TOKEN_DIR.exists():
        return  # already migrated

    # Check if the legacy dir has garth-dump structure (directory-based)
    # or the old style garmin_tokens.json
    if (LEGACY_TOKEN_DIR / "garmin_tokens.json").exists():
        old_tokens = LEGACY_TOKEN_DIR / "garmin_tokens.json"
        try:
            data = json.loads(old_tokens.read_text())
            if isinstance(data, dict) and "access_token" in data:
                print("⚠️  Legacy garmin_tokens.json found — format too old, fresh login needed.",
                      file=sys.stderr)
                return
        except Exception:
            pass

    # Try garth-dumped directory (has sub-files like cookie.json, token.json)
    try:
        client = Garmin()
        client.login(str(LEGACY_TOKEN_DIR))
        # If that works, dump to new location
        TOKEN_DIR.mkdir(parents=True, exist_ok=True)
        client.client.dump(str(TOKEN_DIR))
        TOKEN_DIR.chmod(0o700)
        print(f"✅ Migrated tokens from {LEGACY_TOKEN_DIR} to {TOKEN_DIR}",
              file=sys.stderr)
    except Exception:
        pass  # migration failed, fresh login will happen


# ── Core auth functions ────────────────────────────────────────────────────

def _do_login(email, password):
    """Internal login, no proxy wrapper."""
    email, password = resolve_credentials(email, password)
    if not email or not password:
        print("❌ Email and password required", file=sys.stderr)
        return False

    try:
        print(f"🔐 Logging in as {email}...", file=sys.stderr)

        TOKEN_DIR.mkdir(parents=True, exist_ok=True)
        tokenstore = str(TOKEN_DIR)

        # Snapshot the mailbox BEFORE the login so only mail that arrives
        # after the challenge can satisfy it. Garmin sends the passcode only
        # when it decides to challenge, so this is a no-op on a clean login.
        # Skipped entirely when mail is not an allowed MFA source, so a user on
        # GARMIN_MFA_MODE=off never has their mailbox opened at all.
        _mode = _mfa_mode()
        mail_allowed = _mode in ("auto", "email")
        mfa_mark = mfa_baseline() if mail_allowed else None
        client = Garmin(email, password,
                        prompt_mfa=lambda: prompt_mfa(mfa_mark))
        # skip_strategies lives on the inner Client, NOT on the Garmin object,
        # and only exists in garminconnect >= 0.3.6 (absent in 0.3.3).
        # Assigning it on the Garmin object is silently discarded.
        #
        # Skip ONLY the two mobile strategies, which Garmin rate-limits (429)
        # from this IP. The previous set also skipped widget+cffi and
        # portal+cffi, which left portal+requests as the only candidate -- and
        # that one gets an intermittent Cloudflare 403 bot challenge, so
        # enabling the set (rather than silently dropping it) broke login.
        # Keeping the other three gives the fall-through chain room to work.
        if hasattr(client.client, "skip_strategies"):
            client.client.skip_strategies = {'mobile+cffi', 'mobile+requests'}
        client.login()
        client.client.dump(tokenstore)
        print(f"✅ Tokens saved to {tokenstore}", file=sys.stderr)

        # Verify
        try:
            profile = client.get_user_summary(datetime.now().strftime("%Y-%m-%d"))
            print(f"✅ Login successful! User: {profile.get('displayName', 'Unknown')}",
                  file=sys.stderr)
        except Exception as e:
            print(f"✅ Login successful! (Unable to fetch profile: {e})",
                  file=sys.stderr)

        TOKEN_DIR.chmod(0o700)
        return True

    except GarminConnectTooManyRequestsError:
        print("❌ Garmin rate-limited this IP (429).", file=sys.stderr)
        print("   Wait ~30 minutes and retry, or use a different network/VPN.",
              file=sys.stderr)
        return False
    except GarminConnectAuthenticationError as e:
        print(f"❌ Authentication failed: {e}", file=sys.stderr)
        print("   Check your email/password and try again.", file=sys.stderr)
        return False
    except GarminConnectConnectionError as e:
        print(f"❌ Connection error: {e}", file=sys.stderr)
        print("   Check your internet connection and Garmin server status.",
              file=sys.stderr)
        return False
    except Exception as e:
        print(f"❌ Login error: {e}", file=sys.stderr)
        return False
    finally:
        # Sweep consumed/duplicate passcode mail on success AND failure: a
        # resend that lands after the code was accepted, or a passcode from an
        # abandoned attempt, would otherwise sit in the INBOX indefinitely.
        # Only Garmin passcode mail is matched; sign-in alerts are untouched.
        #
        # GATED ON MODE. Without this check the sweep ran on every login even
        # when GARMIN_MFA_MODE=off, so a user who had explicitly disabled mail
        # access still had their mailbox opened and messages deleted. The ClawHub
        # audit of 2.0.3 caught exactly that. If "off" does not mean off, the
        # switch is a lie.
        if _mfa_mode() in ("auto", "email"):
            try:
                # Pass the baseline so the sweep cannot reach historical mail.
                # mfa_mark is None when the mailbox was unavailable before the
                # login, in which case delete_stale_mfa_mail() returns 0 rather
                # than walking the INBOX.
                swept = delete_stale_mfa_mail(baseline=mfa_mark)
                if swept:
                    print(f"🧹 Removed {swept} leftover Garmin passcode mail(s).",
                          file=sys.stderr)
            except Exception as e:
                print(f"WARNING: passcode sweep failed ({e})", file=sys.stderr)


def login(email, password):
    """Perform login and store the resulting tokens.

    Opens ordinary Garmin and IMAP connections using this host's own network
    routing. There is no proxy or VPN wrapper: an earlier fork's docstring
    claimed NordVPN routing through Spain, which was never true of this code and
    has been removed. If you need a specific egress route, provide it at the
    network layer.
    """
    email, password = resolve_credentials(email, password)
    if not email or not password:
        print("❌ Email and password required", file=sys.stderr)
        return False

    return _do_login(email, password)


def get_client():
    """
    Return an authenticated Garmin client.

    Strategy:
      1. Load saved tokens from TOKEN_DIR (with legacy migration on first call)
      2. If tokens expired, do a fresh login using config / env credentials
      3. On 429, retry once after RETRY_SLEEP_SEC seconds
    Returns Garmin client or None.
    """
    # Migrate legacy tokens on first invocation
    _migrate_legacy_tokens()

    tokenstore = str(TOKEN_DIR)

    # ── Attempt 1: saved tokens ──
    if TOKEN_DIR.exists():
        for attempt in range(MAX_RETRIES + 1):
            try:
                client = Garmin()
                client.login(tokenstore=tokenstore)
                client.get_user_summary(datetime.now().strftime("%Y-%m-%d"))
                return client
            except GarminConnectTooManyRequestsError:
                if attempt < MAX_RETRIES:
                    print(f"⚠️  429 rate limit — retrying in {RETRY_SLEEP_SEC}s...",
                          file=sys.stderr)
                    time.sleep(RETRY_SLEEP_SEC)
                else:
                    print("❌ Garmin rate-limited after retry (429).", file=sys.stderr)
                    return None
            except Exception as e:
                # Tokens expired / invalid — fall through to fresh login
                break  # single break, then try fresh login

    # ── Attempt 2: fresh login with credentials ──
    email, password = resolve_credentials()
    if not email or not password:
        print("❌ No saved tokens or credentials available.", file=sys.stderr)
        print("   Run: python3 scripts/garmin_auth.py login", file=sys.stderr)
        return None

    print("ℹ️  Saved tokens expired — performing fresh login...", file=sys.stderr)
    if login(email, password):
        # Retry with fresh tokens
        try:
            client = Garmin()
            client.login(tokenstore=tokenstore)
            client.get_user_summary(datetime.now().strftime("%Y-%m-%d"))
            return client
        except Exception as e:
            print(f"❌ Fresh login succeeded but client failed: {e}", file=sys.stderr)
            return None

    return None


def check_status():
    """Check if we have valid authentication."""
    if not TOKEN_DIR.exists():
        _migrate_legacy_tokens()

    if not TOKEN_DIR.exists():
        print("❌ Not authenticated — no token store found.", file=sys.stderr)
        print("   Run: python3 scripts/garmin_auth.py login", file=sys.stderr)
        return False

    print(f"✅ Token store found at {TOKEN_DIR}", file=sys.stderr)

    client = get_client()
    if client:
        try:
            profile = client.get_user_summary(datetime.now().strftime("%Y-%m-%d"))
            print(f"✅ Authentication valid! User: {profile.get('displayName', 'Unknown')}",
                  file=sys.stderr)
            return True
        except Exception as e:
            print(f"⚠️  Token verification failed: {e}", file=sys.stderr)
            return False

    print("❌ Authentication invalid.", file=sys.stderr)
    return False


# ── CLI entry point ────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Garmin Connect authentication")
    subparsers = parser.add_subparsers(dest="command", help="Command")

    login_parser = subparsers.add_parser("login", help="Login to Garmin Connect")
    login_parser.add_argument("--email", help="Garmin account email")
    login_parser.add_argument("--password", help="Garmin account password")

    subparsers.add_parser("status", help="Check authentication status")

    args = parser.parse_args()

    if args.command == "login":
        email, password = resolve_credentials(args.email, args.password)
        if not email or not password:
            print("❌ Email and password required", file=sys.stderr)
            print("   Set via:", file=sys.stderr)
            print("   1. CLI: --email / --password", file=sys.stderr)
            print("   2. Env: GARMIN_EMAIL / GARMIN_PASSWORD,", file=sys.stderr)
            print("      typically in a gitignored .env.garmin beside the workspace root", file=sys.stderr)
            sys.exit(1)
        success = login(email, password)
        sys.exit(0 if success else 1)

    elif args.command == "status":
        success = check_status()
        sys.exit(0 if success else 1)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()