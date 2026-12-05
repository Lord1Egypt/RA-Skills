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
CONFIG_FILE = Path(__file__).parent.parent / "config.json"

RETRY_SLEEP_SEC = 30          # seconds to wait before retrying a 429
MAX_RETRIES = 1               # one retry after sleep seems fair


# ── Config helpers ─────────────────────────────────────────────────────────

def load_config():
    """Load credentials from config.json next to this repo."""
    if not CONFIG_FILE.exists():
        return None
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️  Failed to load config: {e}", file=sys.stderr)
        return None


def resolve_credentials(email=None, password=None):
    """
    Resolve credentials with priority:
      1. Explicit function args
      2. config.json file
      3. Environment variables GARMIN_EMAIL / GARMIN_PASSWORD
    Returns (email, password) or (None, None).
    """
    if email and password:
        return email, password

    config = load_config()
    if config:
        email = email or config.get("email")
        password = password or config.get("password")

    email = email or os.getenv("GARMIN_EMAIL")
    password = password or os.getenv("GARMIN_PASSWORD")
    return email, password



# -- Email MFA (2FA) -------------------------------------------------------
# Garmin emails a one-time passcode ("Your Security Passcode") to the account
# address when a fresh credential login is challenged. The code is read from
# the mailbox over IMAP and returned to garminconnect's prompt_mfa callback,
# so an unattended re-login does not need a human.
#
# This path only runs when the refresh token is dead or revoked. Normal token
# renewal uses grant_type=refresh_token and never touches MFA, so this code is
# dormant while the stored tokens stay alive.

MFA_WAIT = 120                # seconds to poll for the passcode mail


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

    Priority: env GARMIN_IMAP_USER / GARMIN_IMAP_PASSWORD, then the himalaya
    config for the Garmin account address. Only the himalaya `imap` password is
    used; the smtp password is never read.
    """
    user = os.getenv("GARMIN_IMAP_USER")
    password = os.getenv("GARMIN_IMAP_PASSWORD")
    if user and password:
        return user, password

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
    so a stale code from an earlier challenge is never submitted. Returns 0 when
    the mailbox cannot be read; the poller then has no baseline and the first
    matching mail it sees is treated as fresh.
    """
    if not user or not password:
        user, password = _imap_credentials()
    if not user or not password:
        return 0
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
        return 0


def fetch_mfa_code(user=None, password=None, wait=MFA_WAIT, baseline=0):
    """Poll for a NEW Garmin passcode, return the 6-digit code or None.

    Server-side SEARCH is deliberately avoided: a multi-word subject argument
    is rejected by this IMAP server (UID SEARCH: Unknown argument). The INBOX
    UID list is fetched whole and filtered client-side instead, which also
    makes the UID comparison for freshness trivial.

    The consumed message is marked deleted and expunged (IMAP +FLAGS \\Deleted),
    the same read-use-delete pattern used by the myAir login.
    """
    if not user or not password:
        user, password = _imap_credentials()
    if not user or not password:
        raise RuntimeError(
            "MFA required but no IMAP credentials: set GARMIN_IMAP_USER and "
            "GARMIN_IMAP_PASSWORD, or add the account to the himalaya config"
        )

    deadline = time.time() + wait
    while time.time() < deadline:
        try:
            M = _imap_connect(user, password)
            try:
                typ, data = M.uid("SEARCH", None, "ALL")
                uids = [int(u) for u in data[0].split()]
                found = None
                for uid in sorted(uids, reverse=True):
                    if uid <= baseline:
                        break
                    typ, d = M.uid("FETCH", str(uid), "(BODY.PEEK[])")
                    if not d or d[0] is None:
                        continue
                    msg = email.message_from_bytes(d[0][1])
                    if not is_garmin_mfa_mail(msg):
                        continue
                    text = _visible_text(msg)
                    codes = re.findall(r"\b(\d{6})\b", text)
                    try:
                        M.uid("STORE", str(uid), "+FLAGS", "\\Deleted")
                    except Exception:
                        pass
                    if codes and found is None:
                        found = codes[-1]
                try:
                    M.expunge()
                except Exception:
                    pass
            finally:
                M.logout()
            if found:
                return found
        except Exception as e:
            print(f"WARNING: MFA mail poll failed ({e})", file=sys.stderr)
        time.sleep(3)
    return None


def delete_stale_mfa_mail(user=None, password=None):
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
                typ, d = M.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)])")
                if not d or d[0] is None:
                    continue
                msg = email.message_from_bytes(d[0][1])
                if not is_garmin_mfa_mail(msg):
                    continue
                try:
                    M.uid("STORE", uid, "+FLAGS", "\\Deleted")
                    removed += 1
                except Exception:
                    pass
            try:
                M.expunge()
            except Exception:
                pass
        finally:
            M.logout()
    except Exception as e:
        print(f"WARNING: MFA mail cleanup failed ({e})", file=sys.stderr)
    return removed


def prompt_mfa_from_email(baseline=None):
    """prompt_mfa callback: return the emailed passcode, or raise."""
    if baseline is None:
        baseline = mfa_baseline()
    print("MFA challenged by Garmin, waiting for the emailed passcode...",
          file=sys.stderr)
    code = fetch_mfa_code(baseline=baseline)
    if not code:
        raise RuntimeError(
            f"No Garmin passcode arrived within {MFA_WAIT}s. "
            "Check the mailbox, then re-run garmin_auth.py login."
        )
    print("Passcode received from mailbox.", file=sys.stderr)
    return code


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
        mfa_mark = mfa_baseline()
        client = Garmin(email, password,
                        prompt_mfa=lambda: prompt_mfa_from_email(mfa_mark))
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
        try:
            swept = delete_stale_mfa_mail()
            if swept:
                print(f"🧹 Removed {swept} leftover Garmin passcode mail(s).",
                      file=sys.stderr)
        except Exception as e:
            print(f"WARNING: passcode sweep failed ({e})", file=sys.stderr)


def login(email, password):
    """Perform login. Traffic routes through NordVPN (Spain) for Garmin."""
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
            print("   2. File: config.json in repo root", file=sys.stderr)
            print("   3. Env:  GARMIN_EMAIL / GARMIN_PASSWORD", file=sys.stderr)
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