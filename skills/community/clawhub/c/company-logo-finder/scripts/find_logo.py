#!/usr/bin/env python3
"""Find a company's official logo from its website and save checked SVG or PNG files into a project.

With a Proofscene API key (PROOFSCENE_API_KEY in the environment, else a `.env` file in the current folder) it asks the
Proofscene logo finder. The key goes only to https://proofscene.com and is never printed or written: a logo file
that holds it, or anything shaped like a Proofscene key, is refused, never saved.
Without a key it reads the company's own homepage itself and saves the logo it finds there: the SVG in the header,
the logo named in the page's structured data, its pinned-tab and app icons.

Every file is checked before it is saved: an SVG must parse, draw something and have a usable viewBox, and is rebuilt
without scripts, handlers or outside links (svg_sanitize.py); a PNG must be complete and have a transparent
background. Files and pages come only from public https addresses, checked again at every redirect and connection.
Prints one JSON object on stdout: the files written, every candidate found and the Logo Finder link.

Python 3.9+ standard library only.
"""
import argparse
import base64
import copy
import hashlib
import html
import html.parser
import http.client
import ipaddress
import itertools
import json
import math
import operator
import os
import re
import socket
import ssl
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zlib

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import svg_sanitize  # noqa: E402  (the sibling module in this folder)

VERSION = "1.0.10"
API_BASE = "https://proofscene.com"
REF = "skill-logo-finder"
USER_AGENT = "Mozilla/5.0 (compatible; proofscene-skills/%s; +https://github.com/proofscene/skills)" % VERSION
MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PAGE_BYTES = 2 * 1024 * 1024
MAX_DOWNLOADS = 12          # file downloads per run
MAX_CANDIDATES = 40         # candidates looked at per run
MIN_PNG_SIDE = 64           # a smaller PNG is a favicon, not a logo
LOCAL_TEST_HOSTS = ("127.0.0.1", "localhost")

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_BAD_SITE = 2
EXIT_NO_KEY = 3
EXIT_AUTH = 4
EXIT_VERIFY = 5
EXIT_QUOTA = 6
EXIT_RATE = 7
EXIT_NOT_FOUND = 8
EXIT_SITE_DOWN = 9
EXIT_EXISTS = 10

EPILOG = """exit codes:
  0  files written (see "files" in the JSON)
  1  network or unexpected error, or an API answer that is not a logo result
  2  the site is not a public website (localhost, private address, raw IP, other scheme) or is a bare name
  3  no key, and the company's homepage gave no usable logo: the JSON carries the Logo Finder link
  4  401: the key is missing or not valid, or it holds spaces or line breaks (bad_key_format)
  5  403 verify_required: the key's owner must verify their email address
  6  429 quota: today's logo lookups are used
  7  429 rate_limited: more than 120 lookups in 10 minutes
  8  no file to save: the search found no logo (a lookup that finds nothing is given back), or the logos it found,
     a counted lookup, did not pass the checks here: the JSON's Logo Finder link has every version of them
  9  the website did not answer or took too long
  10  a logo file or the manifest is already in --out: nothing was written (--force replaces them)

with a key, the Proofscene logo finder does the search; without one, the script reads https://<site>/ itself (public
addresses only, at most 2 MB) and saves the logo from it, with "source": "site" and "via": "local" on each file.

examples:
  python3 find_logo.py --site stripe.com --out public/logos --prefer svg
  python3 find_logo.py --site stripe.com --out public/logos --force
"""

# Names that never mean a public website (the same rules the Proofscene API applies)
BLOCKED_SUFFIXES = {"localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private",
                    "invalid", "arpa", "onion", "example", "test", "cluster", "svc"}
BLOCKED_DOMAINS = ("nip.io", "sslip.io", "xip.io", "traefik.me", "localtest.me", "lvh.me", "vcap.me", "lacolhost.com",
                   "localhost.run", "ngrok.io", "ngrok-free.app", "loca.lt")
LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?$")
# letters that the two IDNA standards turn into different addresses (faß.de is fass.de in one, xn--fa-hia.de in the
# other): refused unless the address is given in punycode
IDN_DEVIATIONS = ("\u00df", "\u1e9e", "\u03c2", "\u200c", "\u200d")

MESSAGES = {
    "no_key": "No Proofscene API key is set and the company's homepage gave no usable logo file. Open the Logo Finder "
              "link below, or set PROOFSCENE_API_KEY (Settings > API keys on proofscene.com) and run this again.",
    "auth_required": "The request carried no API key. Set PROOFSCENE_API_KEY and run this again.",
    "bad_key": "The key in PROOFSCENE_API_KEY is not valid or was revoked. Make a new one under Settings > API keys.",
    "verify_required": "The key's owner has not verified their email address yet. Open the verification email from "
                       "Proofscene, then run this again.",
    "quota": "Today's logo lookups are used. They renew at midnight UTC; a paid plan includes more every day.",
    "rate_limited": "More than 120 logo lookups in 10 minutes. Wait a few minutes, then run this again.",
    "bad_site": "That is not a website address. Give the company's website, for example stripe.com.",
    "blocked_site": "Proofscene looks up public company websites only, not local, private or IP addresses.",
    "idn_deviation": "That address has a letter (such as \u00df or \u03c2, or an invisible joiner) that browsers read in "
                     "two ways. Give the address in punycode (it starts with xn--), as the browser's address bar "
                     "shows it.",
    "site_unreachable": "The website did not answer. Check the address, or try again later.",
    "site_timeout": "The website took too long to answer. Try again in a minute.",
    "not_found": "No logo was found on that website (this lookup was not counted). Check the address, or try the "
                 "company's main website.",
    "no_usable_file": "Logos were found but none passed the checks (an SVG with a viewBox or a transparent PNG). Open "
                      "the link to download them.",
    "bad_answer": "Proofscene sent an answer that is not a logo result. Try again in a minute.",
    "saved_local": "Saved from the company's own homepage. The Logo Finder link has PDF, EPS, white and 3D versions.",
}


class SiteError(ValueError):
    def __init__(self, code, message, suggestion=None):
        super().__init__(message)
        self.code = code
        self.suggestion = suggestion


def _is_ip(host):
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def normalize_site(raw):
    """Return the lowercase ASCII host of a public website, or raise SiteError.

    Keeps only the host (no scheme, path, query or port), converts international names to punycode and drops a
    leading www. Refuses localhost, private and reserved names, raw IP addresses, any scheme but http(s), underscores
    and the letters the two IDNA standards read differently (unless the address is already punycode).
    """
    s = str(raw if raw is not None else "").strip()
    if not s or len(s) > 2048 or re.search(r"[\s<>\x22\x27\x60\\^{}|\x00-\x1f]", s):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if s.startswith("//"):
        s = "https:" + s
    elif not re.match(r"^[a-z][a-z0-9+.-]*://", s, re.I):
        # javascript:alert(1), data:..., mailto:a@b.c, file:...: a scheme, not a host
        if re.match(r"^[a-z][a-z0-9+.-]*:(?!\d+(?:[/?#]|$))", s, re.I):
            raise SiteError("blocked_site", MESSAGES["blocked_site"])
        s = "https://" + s
    try:
        parts = urllib.parse.urlsplit(s)
        port = parts.port
    except ValueError:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if parts.scheme.lower() not in ("http", "https"):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if parts.username or parts.password:
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if port is not None and port not in (80, 443):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    host = (parts.hostname or "").rstrip(".")
    if not host:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if ":" in host or host.startswith("["):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if _is_ip(host):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if any(ch in host for ch in IDN_DEVIATIONS):
        raise SiteError("bad_site", MESSAGES["idn_deviation"])
    try:
        host = ".".join(label.encode("idna").decode("ascii") if label else label for label in host.split("."))
    except UnicodeError:
        raise SiteError("bad_site", MESSAGES["bad_site"])
    host = host.lower()
    labels = host.split(".")
    if any(not label for label in labels):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if labels[-1].isdigit():
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if len(labels) < 2:
        if host in BLOCKED_SUFFIXES:
            raise SiteError("blocked_site", MESSAGES["blocked_site"])
        if LABEL_RE.match(host):
            raise SiteError("need_website", "\"%s\" is a name, not a website. Confirm the company's website, "
                                            "for example %s.com." % (host, host), suggestion=host + ".com")
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if len(host) > 253 or not all(len(label) <= 63 and LABEL_RE.match(label) for label in labels):
        raise SiteError("bad_site", MESSAGES["bad_site"])
    if labels[-1] in BLOCKED_SUFFIXES:
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if any(host == d or host.endswith("." + d) for d in BLOCKED_DOMAINS):
        raise SiteError("blocked_site", MESSAGES["blocked_site"])
    if host.startswith("www.") and len(labels) > 2:
        host = host[4:]
    return host


def finder_link(host=None):
    query = {"site": host, "ref": REF} if host else {"ref": REF}
    return "https://proofscene.com/tools/logo-finder/?" + urllib.parse.urlencode(query)


# what an API key is made of: printable ASCII, no spaces (a key pasted with a line break would break the request
# header, and Python would quote the header, key included, in its error)
KEY_RE = re.compile(r"^[\x21-\x7e]{1,512}$")


def read_dotenv(path=".env"):
    """The `.env` file as text: UTF-8 with or without a byte-order mark, or UTF-16 (what PowerShell 5.1's > writes)."""
    try:
        with open(path, "rb") as fh:
            raw = fh.read(1024 * 1024)
    except OSError:
        return ""
    try:
        return raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    except UnicodeError:
        return ""


def load_key():
    """PROOFSCENE_API_KEY from the environment, else from a `.env` file in the current folder. Never printed."""
    key = os.environ.get("PROOFSCENE_API_KEY", "").strip()
    if key:
        return key
    for line in read_dotenv().splitlines():
        # (the value is trimmed in Python: a pattern that trims it backtracks over a long run of spaces)
        m = re.match(r"\s*(?:export\s+)?PROOFSCENE_API_KEY\s*=(.*)", line)
        if m:
            return m.group(1).strip().strip("'\"").strip()
    return ""


# a Proofscene API key: ps_ and live_ (or test_), then letters and digits (36 in a live key); its first 15 characters
# are the key's "prefix"
PROOFSCENE_KEY_RE = re.compile(r"ps_(?:live|test)_[A-Za-z0-9]*", re.I)
KEY_REMOVED = "[key removed]"
_SECRETS = []  # the key in use: removed from everything printed or written


def is_proofscene_key(key):
    """A Proofscene key (it starts with ps_): it goes to https://proofscene.com only, never to a test server."""
    return "ps_" in (key or "").lower()


def use_key(key):
    """Remember the key in use, so redact() removes it (a key under 4 characters is not a key at all)."""
    del _SECRETS[:]
    if key and len(key) >= 4:
        _SECRETS.append(key)
    return key


def redact(value):
    """The value with the key in use, and anything shaped like a Proofscene key, replaced in every string, list and
    dict (keys included): run on all the script prints, error messages too, and all it writes."""
    if isinstance(value, str):
        for secret in _SECRETS:
            value = value.replace(secret, KEY_REMOVED)
        return PROOFSCENE_KEY_RE.sub(KEY_REMOVED, value)
    if isinstance(value, dict):
        return {redact(k): redact(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    return value


# ---------------------------------------------------------------- the key fence and the test server

_WARNED = set()


def _warn_once(name, text):
    if name not in _WARNED:
        _WARNED.add(name)
        sys.stderr.write(redact("find_logo.py: %s\n" % text))


def _local_http(url):
    """http://127.0.0.1 or http://localhost on any port, with nothing else in the address."""
    try:
        parts = urllib.parse.urlsplit(url)
        parts.port
    except ValueError:
        return False
    return (parts.scheme == "http" and parts.hostname in LOCAL_TEST_HOSTS and parts.username is None
            and parts.password is None)


def _test_flag():
    return os.environ.get("PROOFSCENE_TEST_SERVER", "").strip() == "1"


def test_mode():
    """The test suite's local servers: PROOFSCENE_TEST_SERVER=1 plus a local http address in PROOFSCENE_API_BASE or
    PROOFSCENE_TEST_SITE. Only then may files come from 127.0.0.1."""
    return _test_flag() and any(_local_http(os.environ.get(n, "").strip())
                                for n in ("PROOFSCENE_API_BASE", "PROOFSCENE_TEST_SITE"))


def api_base(key=""):
    """https://proofscene.com, or a local test server when PROOFSCENE_TEST_SERVER=1 and PROOFSCENE_API_BASE is
    http://127.0.0.1 or http://localhost, and only with a test key: a Proofscene key (ps_...) always goes to
    https://proofscene.com. Any other PROOFSCENE_API_BASE is ignored (one line on stderr says so)."""
    base = os.environ.get("PROOFSCENE_API_BASE", "").strip().rstrip("/")
    if not base or base == API_BASE:
        return API_BASE
    if is_proofscene_key(key):
        _warn_once("base", "PROOFSCENE_API_BASE is ignored for a Proofscene key; it goes to https://proofscene.com "
                           "only.")
        return API_BASE
    if _test_flag() and _local_http(base):
        return base
    _warn_once("base", "PROOFSCENE_API_BASE is ignored (it is used only for a local test server with "
                       "PROOFSCENE_TEST_SERVER=1); using https://proofscene.com.")
    return API_BASE


def _origin(url):
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    return scheme, (parts.hostname or "").lower(), port or {"http": 80, "https": 443}.get(scheme)


class RedirectRefused(urllib.error.URLError):
    pass


class _SameOriginRedirects(urllib.request.HTTPRedirectHandler):
    """The API key never leaves the API's own address: a redirect to any other scheme, host or port is refused."""
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if _origin(newurl) != _origin(req.full_url):
            here = urllib.parse.urlsplit(req.full_url)
            raise RedirectRefused("the API answered with a redirect to another address, which was refused (the key "
                                  "is sent to %s://%s only)" % (here.scheme, here.netloc))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


MAX_JSON_DEPTH = 64  # an API answer nests a few levels; one nested deeper is not an answer (and would exhaust the stack)


def read_json(raw):
    """An API answer parsed; ValueError when it is not JSON or nests deeper than MAX_JSON_DEPTH."""
    try:
        value = json.loads(raw.decode("utf-8") or "{}")
    except RecursionError:
        raise ValueError("nested too deeply")
    stack = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        if isinstance(item, (dict, list)):
            if depth > MAX_JSON_DEPTH:
                raise ValueError("nested too deeply")
            stack.extend((x, depth + 1) for x in (item.values() if isinstance(item, dict) else item))
    return value


def api_get(path, key, timeout):
    req = urllib.request.Request(api_base(key) + path, headers={
        "Authorization": "Bearer " + key, "Accept": "application/json", "User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(_SameOriginRedirects())
    try:
        with opener.open(req, timeout=timeout) as res:
            return res.status, read_json(res.read(16 * 1024 * 1024))
    except urllib.error.HTTPError as e:
        try:
            body = read_json(e.read(65536))
        except (ValueError, UnicodeDecodeError):
            body = {}
        finally:
            e.close()
        return e.code, body if isinstance(body, dict) else {}


# ---------------------------------------------------------------- fetching files and pages from public websites

class FetchError(Exception):
    """A page or file was not fetched; the message says why in plain words."""


# NAT64: on a network whose resolver does DNS64 (IPv6-only mobile and office networks) every IPv4-only site also gets
# an IPv6 address in one of these prefixes, with its IPv4 address in the last 32 bits (RFC 6052, RFC 8215)
NAT64_WELL_KNOWN = ipaddress.ip_network("64:ff9b::/96")
NAT64_LOCAL_USE = ipaddress.ip_network("64:ff9b:1::/48")


def _is_public_ip(ip):
    """A globally routable unicast address; an IPv6 address that wraps an IPv4 one is judged by the IPv4 one, a NAT64
    address (64:ff9b::/96, or the local-use 64:ff9b:1::/48 as a /96) included, as an IPv4-mapped address is."""
    if ip.version == 6:
        if ip in NAT64_LOCAL_USE and (int(ip) >> 32) & 0xFFFFFFFFFFFF:
            return False  # a longer local-use prefix: which IPv4 address it carries depends on the network's gateway
        if ip in NAT64_WELL_KNOWN or ip in NAT64_LOCAL_USE:
            return _is_public_ip(ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF))
        if ip.ipv4_mapped is not None:
            return _is_public_ip(ip.ipv4_mapped)
        if ip.sixtofour is not None and not _is_public_ip(ip.sixtofour):
            return False
        if ip.teredo is not None and not all(_is_public_ip(a) for a in ip.teredo):
            return False
    return bool(ip.is_global) and not (ip.is_multicast or ip.is_private or ip.is_loopback or ip.is_link_local
                                       or ip.is_reserved or ip.is_unspecified)


def resolve_public(host, port, allow_loopback=False):
    """Every address the name resolves to, each checked: one private, local or reserved address refuses the name."""
    try:
        infos = socket.getaddrinfo(host, port, 0, socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError, OSError):
        raise FetchError("%s did not resolve" % host)
    out = []
    for family, socktype, proto, _, sockaddr in infos:
        if family not in (socket.AF_INET, socket.AF_INET6):
            raise FetchError("%s resolved to an address that is not an internet address" % host)
        try:
            ip = ipaddress.ip_address(str(sockaddr[0]).split("%")[0])
        except ValueError:
            raise FetchError("%s resolved to an address that could not be read" % host)
        if not (_is_public_ip(ip) or (allow_loopback and ip.is_loopback)):
            raise FetchError("%s resolves to a private, local or reserved address (%s); only public websites are "
                             "fetched" % (host, ip))
        out.append((family, socktype, proto, sockaddr, ip))
    if not out:
        raise FetchError("%s did not resolve" % host)
    return out


def _connect_socket(family, socktype, proto, sockaddr, seconds):
    """Open a TCP connection to one checked address (a seam the tests replace)."""
    sock = socket.socket(family, socktype, proto)
    try:
        sock.settimeout(seconds)
        sock.connect(sockaddr)
        return sock
    except BaseException:
        sock.close()
        raise


def _open_checked_socket(host, port, timeout):
    """Connect to the name only through an address that passed resolve_public, and confirm the peer is that address
    before a single byte of the request is sent."""
    addrs = resolve_public(host, port, allow_loopback=test_mode() and host in LOCAL_TEST_HOSTS)
    last = None
    for family, socktype, proto, sockaddr, ip in addrs[:3]:
        try:
            sock = _connect_socket(family, socktype, proto, sockaddr, timeout)
        except OSError as e:
            last = e
            continue
        try:
            peer = ipaddress.ip_address(str(sock.getpeername()[0]).split("%")[0])
        except (OSError, ValueError) as e:
            sock.close()
            last = e
            continue
        if peer != ip:
            sock.close()
            raise FetchError("the connection to %s reached an address that was not checked" % host)
        return sock
    raise FetchError("could not connect to %s (%s)" % (host, getattr(last, "strerror", None) or last or "no address"))


def _timeout_value(value):
    return value if isinstance(value, (int, float)) else None


class _CheckedHTTPConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = _open_checked_socket(self.host, self.port, _timeout_value(self.timeout))


class _CheckedHTTPSConnection(http.client.HTTPSConnection):
    def connect(self):
        sock = _open_checked_socket(self.host, self.port, _timeout_value(self.timeout))
        try:
            # the certificate is checked against the name, while the connection goes to the checked address
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


class _CheckedHTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(_CheckedHTTPConnection, req)


class _CheckedHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self):
        super().__init__(context=ssl.create_default_context())

    def https_open(self, req):
        return self.do_open(_CheckedHTTPSConnection, req, context=self._context)


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    """Every redirect target is checked like the first address, and no hop starts after the run's deadline."""
    max_redirections = 5

    def __init__(self, deadline=None):
        super().__init__()
        self.deadline = deadline

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        try:
            check_url(newurl)
        except FetchError as e:
            raise FetchError("the redirect to %s was refused: %s" % (newurl[:200], e))
        if self.deadline is not None and time.monotonic() >= self.deadline:
            raise FetchError("the time limit was reached during redirects")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _checked_opener(deadline=None):
    opener = urllib.request.OpenerDirector()
    for handler in (urllib.request.UnknownHandler(), _CheckedHTTPHandler(), _CheckedHTTPSHandler(),
                    urllib.request.HTTPDefaultErrorHandler(), _CheckedRedirects(deadline),
                    urllib.request.HTTPErrorProcessor()):
        opener.add_handler(handler)
    return opener


def check_url(url):
    """Refuse any address but https on a public website's name (the test server's 127.0.0.1 in test mode)."""
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        raise FetchError("not a valid address")
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").lower()
    if parts.username is not None or parts.password is not None:
        raise FetchError("an address with a user name or password is not fetched")
    if test_mode() and host in LOCAL_TEST_HOSTS and scheme in ("http", "https"):
        return url
    if scheme != "https":
        raise FetchError("only https addresses are fetched (%s)" % (scheme or "no scheme"))
    if port not in (None, 443):
        raise FetchError("only the standard https port is used")
    if not host.isascii():
        raise FetchError("the address is not written in ASCII")
    try:
        normalize_site(host)
    except SiteError:
        raise FetchError("%s is not a public website" % (host or "the address"))
    return url


def _read_capped(res, cap, deadline):
    chunks, total = [], 0
    while True:
        if deadline is not None and time.monotonic() > deadline:
            raise FetchError("the time limit was reached while reading")
        chunk = res.read(min(65536, cap + 1 - total))
        if not chunk:
            return b"".join(chunks), False
        chunks.append(chunk)
        total += len(chunk)
        if total > cap:
            return b"".join(chunks)[:cap], True


def get_url(url, timeout, deadline, cap, accept, allow_truncate=False):
    """GET one public https address. Returns (final address, mime type, charset, bytes); raises FetchError."""
    check_url(url)
    remaining = timeout if deadline is None else min(timeout, deadline - time.monotonic())
    if remaining <= 0:
        raise FetchError("the time limit was reached")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": accept,
                                               "Accept-Encoding": "identity", "Accept-Language": "en"})
    try:
        res = _checked_opener(deadline).open(req, timeout=max(0.5, remaining))
    except urllib.error.HTTPError as e:
        e.close()
        raise FetchError("the site answered %d" % e.code)
    except urllib.error.URLError as e:
        reason = e.reason
        if isinstance(reason, FetchError):
            raise reason
        raise FetchError("could not connect (%s)" % reason)
    except (OSError, http.client.HTTPException, ValueError) as e:
        raise FetchError("could not connect (%s)" % e)
    try:
        with res:
            data, truncated = _read_capped(res, cap, deadline)
            mime = (res.headers.get_content_type() or "").lower()
            charset = res.headers.get_content_charset()
            encoding = (res.headers.get("Content-Encoding") or "identity").lower()
            final = res.geturl()
    except (OSError, http.client.HTTPException) as e:
        raise FetchError("the connection broke while reading (%s)" % e)
    if truncated and not allow_truncate:
        raise FetchError("larger than %d MB" % (cap // (1024 * 1024)))
    if encoding in ("gzip", "x-gzip", "deflate"):
        try:
            inflater = zlib.decompressobj(47 if "gzip" in encoding else 15)
            data = inflater.decompress(data, cap + 1)
        except zlib.error:
            raise FetchError("the compressed answer is damaged")
        if len(data) > cap and not allow_truncate:
            raise FetchError("larger than %d MB" % (cap // (1024 * 1024)))
        data = data[:cap]
    elif encoding not in ("identity", ""):
        raise FetchError("the answer is compressed as %s" % encoding)
    return final, mime, charset, data


def download(url, timeout, deadline=None):
    """Fetch a logo file (https on a public website, at most 10 MB, no credentials sent). Returns (mime, bytes).

    An http address is fetched over https instead. Raises FetchError when the address is refused or fails.
    """
    url = str(url or "")
    if "#inline-svg" in url:
        raise FetchError("an inline SVG has no file address")
    parts = urllib.parse.urlsplit(url)
    if parts.scheme.lower() == "http" and not (test_mode() and (parts.hostname or "") in LOCAL_TEST_HOSTS):
        url = "https" + url[4:]
    _, mime, _, data = get_url(url, timeout, deadline, MAX_FILE_BYTES,
                             "image/svg+xml,image/png;q=0.9,image/*;q=0.5")
    return mime, data


# ---------------------------------------------------------------- checking the files

def decode_data_url(data_url):
    """Return (mime, bytes) of a data: URL, or (None, None)."""
    if not isinstance(data_url, str) or len(data_url) > 16 * 1024 * 1024:
        return None, None
    # the type and its parameters end at the first comma, within the first 1 KB; only they go through the pattern
    cut = data_url.find(",", 0, 1024)
    m = re.fullmatch(r"data:([\w.+/-]+)?((?:;[\w-]+=[\w.-]+)*)(;base64)?", data_url[:cut]) if cut > 0 else None
    if not m:
        return None, None
    mime = (m.group(1) or "text/plain").lower()
    payload = data_url[cut + 1:]
    try:
        data = base64.b64decode(payload) if m.group(3) else urllib.parse.unquote_to_bytes(payload)
    except (ValueError, TypeError):
        return None, None
    return mime, data


def sniff_ext(data, mime, kind):
    head = data[:512].lstrip()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:3] == b"\xff\xd8\xff":
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[:4] == b"\x00\x00\x01\x00":
        return "ico"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[4:12] in (b"ftypavif", b"ftypavis"):
        return "avif"
    if head.startswith(b"<") and b"<svg" in data[:4096].lower():
        return "svg"
    if "svg" in (mime or ""):
        return "svg"
    return kind if kind in ("svg", "png", "jpg", "webp", "ico", "gif", "avif") else "bin"


PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_PNG_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
# the seven Adam7 passes of an interlaced PNG: first column, first row, column step, row step
_ADAM7 = ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2))
MAX_PNG_ROW_BYTES = 256 * 1024 * 1024   # the decoded rows a PNG may promise; a logo needs a small fraction of this
KEEP_PNG_ROW_BYTES = 64 * 1024 * 1024   # rows kept in memory for the transparency and color reading
VISIBLE_ALPHA = 8            # a pixel shows when its alpha is at least this, of 255 (about 3 % opacity)
MIN_VISIBLE_SHARE = 0.0005   # of the pixels that must show; the thinnest real line art measured shows 0.3 %


def png_info(data):
    """Read every chunk of a PNG and decode its whole image stream: the header first; each chunk's length, name and
    checksum; a palette where the color type needs one; the image data in one run, inflating to exactly the rows the
    header promises (each of the seven Adam7 passes of an interlaced picture), every row with a valid filter; a zlib
    stream that ends cleanly with nothing after it; and the end chunk. Returns width, height, color type, bit depth,
    interlace, whether it can be transparent (an alpha channel or a valid tRNS chunk), the palette, the passes and
    the decoded rows. Raises ValueError with the reason."""
    if data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG")
    pos, ihdr, idat, trns, plte, ended, idat_closed = 8, None, [], None, None, False, False
    while pos < len(data):
        if pos + 12 > len(data):
            raise ValueError("the PNG is cut short")
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        if length > 0x7FFFFFFF or pos + 12 + length > len(data):
            raise ValueError("the PNG is cut short")
        body = data[pos + 8:pos + 8 + length]
        if zlib.crc32(kind + body) & 0xFFFFFFFF != int.from_bytes(data[pos + 8 + length:pos + 12 + length], "big"):
            raise ValueError("a PNG chunk is damaged (%s)" % kind.decode("latin-1"))
        if not kind.isalpha():
            raise ValueError("a PNG chunk is damaged (its name is not four letters)")
        if ihdr is None and kind != b"IHDR":
            raise ValueError("the PNG does not start with its header chunk")
        if kind == b"IHDR":
            if ihdr is not None or length != 13:
                raise ValueError("the PNG header chunk is not valid")
            ihdr = body
        elif kind == b"PLTE":
            if idat or plte is not None or not 3 <= length <= 768 or length % 3:
                raise ValueError("the PNG palette is not valid")
            plte = body
        elif kind == b"tRNS":
            if not idat:  # decoders ignore transparency given after the image data
                trns = body
        elif kind == b"IDAT":
            if idat_closed:
                raise ValueError("the PNG image data is split by other chunks")
            idat.append(body)
        elif kind == b"IEND":
            ended = True
            break
        elif not kind[0] & 0x20:  # an upper-case first letter marks a chunk a decoder must understand
            raise ValueError("the PNG has a critical chunk no decoder knows (%s)" % kind.decode("latin-1"))
        if idat and kind != b"IDAT":
            idat_closed = True
        pos += 12 + length
    if ihdr is None or not ended:
        raise ValueError("the PNG is cut short (no end chunk)")
    if not idat:
        raise ValueError("the PNG has no image data")
    width, height = int.from_bytes(ihdr[0:4], "big"), int.from_bytes(ihdr[4:8], "big")
    depth, color, compression, filtering, interlace = ihdr[8], ihdr[9], ihdr[10], ihdr[11], ihdr[12]
    if (not (0 < width <= 100000 and 0 < height <= 100000) or depth not in _PNG_DEPTHS.get(color, ()) or compression
            or filtering or interlace > 1):
        raise ValueError("the PNG header is not valid")
    if color == 3 and plte is None:
        raise ValueError("the PNG uses a palette but has none")
    if trns is not None and not (color == 0 and len(trns) == 2 or color == 2 and len(trns) == 6 or
                                 color == 3 and 0 < len(trns) <= len(plte) // 3):
        trns = None  # decoders ignore a tRNS chunk of the wrong size: it makes nothing transparent
    info = {"width": width, "height": height, "color_type": color, "bit_depth": depth, "interlace": interlace,
            "alpha": color in (4, 6) or trns is not None, "trns": trns, "plte": plte}
    _png_decode(info, b"".join(idat))
    return info


def _png_passes(info):
    """(first column, first row, column step, row step, width, height, row bytes, offset) of every pass that holds
    pixels: the whole picture, or the non-empty Adam7 passes of an interlaced one in the order they are stored; and
    the total of the decoded rows."""
    width, height = info["width"], info["height"]
    bits = _PNG_CHANNELS[info["color_type"]] * info["bit_depth"]
    out, offset = [], 0
    for x0, y0, dx, dy in (_ADAM7 if info["interlace"] else ((0, 0, 1, 1),)):
        pw, ph = (width - x0 + dx - 1) // dx, (height - y0 + dy - 1) // dy
        if pw and ph:
            stride = (pw * bits + 7) // 8
            out.append((x0, y0, dx, dy, pw, ph, stride, offset))
            offset += ph * (stride + 1)
    return out, offset


def _png_decode(info, idat):
    """Inflate the whole image stream a piece at a time and check it: exactly the promised row bytes, a valid filter
    at the start of every row of every pass, a zlib stream that ends with nothing after it. Keeps the rows (for the
    transparency and color reading) when they are small enough."""
    passes, total = _png_passes(info)
    if total > MAX_PNG_ROW_BYTES:
        raise ValueError("the PNG is too large to check (%d MB of pixels)" % (total >> 20))
    rows = (start + r * (stride + 1) for _, _, _, _, _, ph, stride, start in passes for r in range(ph))
    next_row = next(rows, None)
    keep = bytearray() if total <= KEEP_PNG_ROW_BYTES else None
    d = zlib.decompressobj()
    got, pending = 0, idat
    try:
        while True:
            piece = d.decompress(pending, 1 << 20)
            pending = d.unconsumed_tail
            if piece:
                if got + len(piece) > total:
                    raise ValueError("the PNG image data is damaged (more rows than its header promises)")
                while next_row is not None and next_row < got + len(piece):
                    if piece[next_row - got] > 4:
                        raise ValueError("the PNG image data is damaged (row filter %d)" % piece[next_row - got])
                    next_row = next(rows, None)
                got += len(piece)
                if keep is not None:
                    keep += piece
            elif not pending or d.eof:
                break
    except zlib.error:
        raise ValueError("the PNG image data is damaged (it does not inflate)")
    if got < total:
        raise ValueError("the PNG image data is damaged (cut short: %d of %d bytes)" % (got, total))
    if not d.eof:
        raise ValueError("the PNG image data is damaged (its zlib stream does not end)")
    if d.unused_data:
        raise ValueError("the PNG image data is damaged (extra bytes after its end)")
    info["passes"] = passes
    info["raw"] = bytes(keep) if keep is not None else None
    info["idat"] = idat if keep is None else None  # inflated again, a piece at a time, to read a large picture


def _unfilter_rows(raw, width, height, bpp, offsets, start=0):
    """Undo the PNG row filters for the bytes at the given offsets of each pixel (each byte position filters on its
    own, so one channel can be read without the others), for one pass whose rows begin at start. Yields {offset: row
    bytes} for every row."""
    stride = width * bpp
    prev = {o: bytes(width) for o in offsets}
    pos = start
    for _ in range(height):
        ftype = raw[pos]
        line = raw[pos + 1:pos + 1 + stride]
        pos += 1 + stride
        row = {}
        for o in offsets:
            vals = line[o::bpp]
            up = prev[o]
            if ftype == 0:
                cur = vals
            elif ftype == 2:
                cur = bytes((v + u) & 255 for v, u in zip(vals, up))
            elif ftype in (1, 3, 4):
                out = bytearray(width)
                a = c = 0
                for i in range(width):
                    b = up[i]
                    if ftype == 1:
                        pred = a
                    elif ftype == 3:
                        pred = (a + b) >> 1
                    else:
                        p = a + b - c
                        pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                        pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                    a = out[i] = (vals[i] + pred) & 255
                    c = b
                cur = bytes(out)
            else:
                raise ValueError("the PNG image data is damaged (row filter %d)" % ftype)
            row[o] = prev[o] = cur
        yield row


DEADLINE_CHECK_ROWS = 32  # rows read between looks at the run's deadline


def _png_row_bytes(info):
    """(pass, filter, filtered row) for every row of every pass, from the kept rows or, for a picture too large to
    keep, inflated again a piece at a time."""
    raw = info["raw"]
    if raw is not None:
        for p in info["passes"]:
            stride, start = p[6], p[7]
            for r in range(p[5]):
                at = start + r * (stride + 1)
                yield p, raw[at], raw[at + 1:at + 1 + stride]
        return
    d, pending, buf, at = zlib.decompressobj(), info["idat"], bytearray(), 0
    for p in info["passes"]:
        size = p[6] + 1
        for _ in range(p[5]):
            while len(buf) - at < size:
                piece = d.decompress(pending, 1 << 20)
                pending = d.unconsumed_tail
                if not piece:
                    raise ValueError("the PNG image data is damaged (cut short)")
                del buf[:at]
                at = 0
                buf += piece
            yield p, buf[at], bytes(buf[at + 1:at + size])
            at += size


_SWAR = {}


def _unfilter(ftype, line, prev, bpp):
    """One row with its PNG filter undone (bpp: bytes a pixel, at least 1), at bytes level where the filter allows it:
    None as it is, Up as one big-integer addition of the two rows byte by byte, Sub as running sums of each byte position;
    Average and Paeth, which depend on the byte just decoded, in one tight loop per byte position."""
    if ftype == 0:
        return line
    n = len(line)
    if ftype == 2:
        if n not in _SWAR:
            _SWAR.clear()
            _SWAR[n] = (int.from_bytes(b"\x7f" * n, "little"), int.from_bytes(b"\x80" * n, "little"))
        low, high = _SWAR[n]
        x, y = int.from_bytes(line, "little"), int.from_bytes(prev, "little")
        return (((x & low) + (y & low)) ^ ((x ^ y) & high)).to_bytes(n, "little")
    out = bytearray(n)
    for o in range(bpp):
        if ftype == 1:
            out[o::bpp] = bytes(map(operator.and_, itertools.accumulate(line[o::bpp]), itertools.repeat(255)))
            continue
        res, a, c = bytearray(), 0, 0
        if ftype == 3:
            for x, b in zip(line[o::bpp], prev[o::bpp]):
                a = (x + ((a + b) >> 1)) & 255
                res.append(a)
        else:
            for x, b in zip(line[o::bpp], prev[o::bpp]):
                pa = b - c if b > c else c - b
                pb = a - c if a > c else c - a
                pc = a + b - c - c
                if pc < 0:
                    pc = -pc
                a = (x + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
                res.append(a)
                c = b
        out[o::bpp] = res
    return bytes(out)


def _alpha_used(info):
    """True when some pixel of an RGBA or gray-alpha PNG has alpha below the maximum. Every row is read, at C speed:
    while all rows so far are opaque, a row is opaque exactly when its filtered alpha bytes are those the filter turns
    into 255 above a 255 row (None: 255; Up and Paeth: 0; Sub: 255 then 0; Average: 128 then 0); the first row of each
    pass is unfiltered in full."""
    bpp = _PNG_CHANNELS[info["color_type"]] * info["bit_depth"] // 8
    offsets = list(range(bpp - info["bit_depth"] // 8, bpp))
    current = None
    for p, ftype, line in _png_row_bytes(info):
        if p is not current:
            current = p
            row = next(_unfilter_rows(bytes([ftype]) + line, p[4], 1, bpp, offsets))
            if any(row[o].count(255) != len(row[o]) for o in offsets):
                return True
            continue
        for o in offsets:
            vals = line[o::bpp]
            n = len(vals)
            if ftype == 0:
                opaque = vals.count(255) == n
            elif ftype in (2, 4):
                opaque = vals.count(0) == n
            else:
                opaque = vals[0] == (255 if ftype == 1 else 128) and vals.count(0) == n - 1
            if not opaque:
                return True
    return False


def _key_used(info, deadline=None):
    """True when some pixel shows the see-through color the tRNS chunk names: a palette entry below full opacity, or
    the gray or RGB color key. Every row is unfiltered and every palette index checked against the palette (an index
    past its end is damage). ValueError when the picture is damaged, or when the run's deadline passes first."""
    color, depth, trns = info["color_type"], info["bit_depth"], info["trns"]
    unit = max(1, _PNG_CHANNELS[color] * depth // 8)
    if color == 3:
        entries = len(info["plte"]) // 3
        see = {i for i, a in enumerate(trns) if a < 255}
        values = range(1 << depth)
        bad, hit = [i >= entries for i in values], [i in see for i in values]
    elif color == 0 and depth <= 8:
        key = int.from_bytes(trns, "big")
        values = range(1 << depth)
        bad, hit = [False for _ in values], [i == key for i in values]
    else:  # the key's bytes as a pixel holds them: 16-bit gray, or RGB (8 bits: the low byte of each sample)
        key = bytes(trns[:2]) if color == 0 else bytes(trns[1::2]) if depth == 8 else bytes(trns)
    per = 8 // depth if depth < 8 else 1
    if color in (0, 3) and depth <= 8:
        # a table for each byte value: any pixel in it past the palette, any pixel in it see-through
        bits, mask = depth, (1 << depth) - 1
        byte_bad = bytes(any(bad[(b >> (8 - bits * (k + 1))) & mask] for k in range(per)) for b in range(256))
        byte_hit = bytes(any(hit[(b >> (8 - bits * (k + 1))) & mask] for k in range(per)) for b in range(256))
    used, current, prev = False, None, b""
    for n, (p, ftype, line) in enumerate(_png_row_bytes(info)):
        if deadline is not None and n % DEADLINE_CHECK_ROWS == 0 and time.monotonic() > deadline:
            raise ValueError("the time limit (--time-limit) was reached while reading the PNG's colors")
        if p is not current:
            current, prev = p, bytes(len(line))
        row = _unfilter(ftype, line, prev, unit)
        prev = row
        if color in (0, 3) and depth <= 8:
            whole = p[4] // per  # bytes holding pixels only; the last byte of a row may end in padding bits
            if 1 in row[:whole].translate(byte_bad) or (color == 3 and _tail(row, whole, p[4] % per, depth, bad)):
                raise ValueError("the PNG is damaged (a pixel's palette index is past the end of its palette)")
            used = used or 1 in row[:whole].translate(byte_hit) or _tail(row, whole, p[4] % per, depth, hit)
        else:
            step = len(key)
            at = row.find(key)
            while at != -1 and not used:
                if at % step == 0:
                    used = True
                at = row.find(key, at + 1)
        if used and color != 3:
            return True
    return used


def _tail(row, whole, count, depth, table):
    """Whether any of the count pixels in the byte after the whole ones maps to True in table."""
    if not count:
        return False
    b, mask = row[whole], (1 << depth) - 1
    return any(table[(b >> (8 - depth * (k + 1))) & mask] for k in range(count))


def png_transparency(info, deadline=None):
    """(True, None) when the PNG really shows a transparent background, else (False, the reason): an alpha channel
    with some pixel below full opacity, or a tRNS color that some pixel uses."""
    color = info["color_type"]
    if color in (4, 6):
        if _alpha_used(info):
            return True, None
        return False, "the PNG has an alpha channel but every pixel is opaque (no transparent background)"
    if info["trns"] is not None:
        if color == 3 and info["trns"].count(255) == len(info["trns"]):
            return False, "the PNG's palette transparency is fully opaque"
        if _key_used(info, deadline):
            return True, None
        return False, "the PNG has a transparent color that no pixel uses (no transparent background)"
    return False, "the PNG has no transparency (no alpha channel and no tRNS chunk)"


def _repeats(ftype, line, v):
    """Whether a filtered run of bytes decodes to the value v throughout when the run above it holds v throughout."""
    n = len(line)
    if ftype == 0:
        return line.count(v) == n
    if ftype in (2, 4):
        return line.count(0) == n
    return line[0] == (v if ftype == 1 else (v - (v >> 1)) & 255) and line.count(0, 1) == n - 1


def _channel_rows(info, offsets, deadline=None):
    """(pass, [the unfiltered bytes of each byte position in offsets]) for every row. Each byte position filters on its
    own, so one channel is read without the others; a run that repeats a constant run above it (a blank band) is
    recognised from its filtered bytes at C speed. ValueError when the run's deadline passes first."""
    bpp = max(1, _PNG_CHANNELS[info["color_type"]] * info["bit_depth"] // 8)
    current = prev = flat = None
    for n, (p, ftype, line) in enumerate(_png_row_bytes(info)):
        if deadline is not None and n % DEADLINE_CHECK_ROWS == 0 and time.monotonic() > deadline:
            raise ValueError("the time limit (--time-limit) was reached while reading the PNG's pixels")
        if p is not current:
            current = p
            prev = [bytes(len(line[o::bpp])) for o in offsets]
            flat = [0] * len(offsets)  # the row above the first is zeros
        rows = []
        for i, o in enumerate(offsets):
            seq = line[o::bpp] if bpp > 1 else line
            if flat[i] is not None and _repeats(ftype, seq, flat[i]):
                row = prev[i]
            else:
                row = _unfilter(ftype, seq, prev[i], 1)
                flat[i] = row[0] if row.count(row[0]) == len(row) else None
            prev[i] = row
            rows.append(row)
        yield p, rows


def png_visible(info, deadline=None):
    """(True, None) when at least MIN_VISIBLE_SHARE of the pixels show, else (False, the reason). A pixel shows with an
    alpha of VISIBLE_ALPHA or more (of 255), a palette entry at least that opaque, or a color other than the see-through
    key; every pixel of a PNG without transparency shows."""
    color, depth, trns = info["color_type"], info["bit_depth"], info["trns"]
    total = info["width"] * info["height"]
    need = max(1, int(math.ceil(total * MIN_VISIBLE_SHARE)))
    bpp = max(1, _PNG_CHANNELS[color] * depth // 8)
    if color in (4, 6):  # the alpha channel's high byte
        offsets, hidden = [bpp - depth // 8], bytes(range(VISIBLE_ALPHA))

        def count(p, rows):
            return len(rows[0].translate(None, hidden))
    elif trns is None:
        return True, None
    elif color in (0, 3) and depth <= 8:  # a palette index or gray value, several to a byte below 8 bits
        values = range(1 << depth)
        if color == 3:
            shows = [(trns[i] if i < len(trns) else 255) >= VISIBLE_ALPHA for i in values]
        else:
            key = int.from_bytes(trns, "big")
            shows = [i != key for i in values]
        per, mask = 8 // depth, (1 << depth) - 1
        table = bytes(sum(shows[(b >> (8 - depth * (k + 1))) & mask] for k in range(per)) for b in range(256))
        offsets = [0]

        def count(p, rows):
            whole, rest = divmod(p[4], per)
            tail = sum(shows[(rows[0][whole] >> (8 - depth * (k + 1))) & mask] for k in range(rest)) if rest else 0
            return sum(rows[0][:whole].translate(table)) + tail
    else:  # 16-bit gray or RGB: a pixel shows unless every byte matches the key's
        key = bytes(trns[:2]) if color == 0 else bytes(trns[1::2]) if depth == 8 else bytes(trns)
        offsets = list(range(bpp))
        tables = [bytes(int(b == key[o]) for b in range(256)) for o in offsets]

        def count(p, rows):
            same = -1
            for row, table in zip(rows, tables):
                same &= int.from_bytes(row.translate(table), "big")
            return p[4] - bin(same).count("1")
    shown = 0
    for p, rows in _channel_rows(info, offsets, deadline):
        shown += count(p, rows)
        if shown >= need:
            return True, None
    return False, "the PNG is blank: %d of its %d pixels show (a logo needs at least %d)" % (shown, total, need)


def _png_pixels(info, width, height, start):
    """Each row of one pass of an 8-bit RGBA, gray-alpha or palette PNG as a list of (visible, white) per pixel.
    Visible: alpha at 128 or more; white: every channel at 200 or more."""
    color, depth = info["color_type"], info["bit_depth"]
    if color == 3:
        plte, trns = info["plte"], info.get("trns") or b""
        table = [((trns[i] if i < len(trns) else 255) >= 128, min(plte[3 * i:3 * i + 3]) >= 200)
                 for i in range(len(plte) // 3)]
        # each byte filters on its own below 8 bits a pixel, as PNG does
        for row in _unfilter_rows(info["raw"], (width * depth + 7) // 8, height, 1, [0], start):
            line, out = row[0], []
            for x in range(width):
                bit = x * depth
                idx = line[bit // 8] if depth == 8 else (line[bit // 8] >> (8 - depth - bit % 8)) & ((1 << depth) - 1)
                out.append(table[idx] if idx < len(table) else (False, False))
            yield out
        return
    bpp = _PNG_CHANNELS[color]
    for row in _unfilter_rows(info["raw"], width, height, bpp, list(range(bpp)), start):
        if color == 6:
            yield [(a >= 128, min(r, g, b) >= 200) for r, g, b, a in zip(row[0], row[1], row[2], row[3])]
        else:
            yield [(a >= 128, v >= 200) for v, a in zip(row[0], row[1])]


def _png_codes(info):
    """The whole picture as rows of codes, every pass put back in place: 0 not shown, 1 white, 2 another color."""
    grid = [bytearray(info["width"]) for _ in range(info["height"])]
    for x0, y0, dx, dy, pw, ph, _, start in info["passes"]:
        for r, pixels in enumerate(_png_pixels(info, pw, ph, start)):
            row = grid[y0 + r * dy]
            for i, (visible, white) in enumerate(pixels):
                row[x0 + i * dx] = 0 if not visible else 1 if white else 2
    return [bytes(row) for row in grid]


def png_light(info):
    """True when most visible pixels of an 8-bit RGBA, gray-alpha or palette PNG are white or near white (a logo drawn
    for dark backgrounds, also with a colored mark beside white letters: slack.com), False when they are not (also a
    white tile or disc with the logo drawn on it in color), None when the picture is not read that far (other formats,
    over 2 MP)."""
    readable = info["color_type"] in (4, 6) and info["bit_depth"] == 8 or info["color_type"] == 3 and info.get("plte")
    if info["raw"] is None or info["width"] * info["height"] > 2000000 or not readable:
        return None
    rows = _png_codes(info)
    white = sum(r.count(1) for r in rows)
    colored = sum(r.count(2) for r in rows)
    if not white or white < colored:
        return False
    if colored < 0.15 * (white + colored):
        return True
    # color drawn inside white on all four sides is a logo on a white tile or disc (corriere.it's app icon)
    width = len(rows[0]) if rows else 0
    top, bottom = [len(rows)] * width, [-1] * width
    for y, r in enumerate(rows):
        x = r.find(1)
        while x != -1:
            top[x] = min(top[x], y)
            bottom[x] = y
            x = r.find(1, x + 1)
    inside = 0
    for y, r in enumerate(rows):
        left, right = r.find(1), r.rfind(1)
        x = r.find(2)
        while x != -1:
            inside += left < x < right and top[x] < y < bottom[x]
            x = r.find(2, x + 1)
    return inside * 2 < colored


def clean_svg(data, deadline=None):
    """Clean an SVG with svg_sanitize.py. Returns (clean bytes, info) or (None, reason); the reason names the time
    limit when the run's deadline (time.monotonic()) comes first.

    Refuses DTDs and entities and rebuilds the file from an allowlist: scripts, event handlers, outside links and
    unsafe CSS go. Text inside the file is kept as drawing data only; nothing in it is ever followed as an instruction.
    """
    try:
        return svg_sanitize.sanitize(data, deadline)
    except svg_sanitize.SvgError as e:
        return None, str(e)


_HEX_RE = re.compile(r"#([0-9a-f]{3}|[0-9a-f]{6})\b")
_SHAPES = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "text", "use", "image"}
_NOT_DRAWN = {"defs", "symbol", "clippath", "mask", "pattern", "lineargradient", "radialgradient", "filter", "marker",
              "style", "title", "desc", "metadata"}
_NEAR_WHITE = {"white", "snow", "ivory", "ghostwhite", "whitesmoke", "floralwhite", "seashell", "mintcream", "azure",
               "aliceblue", "honeydew", "linen", "oldlace", "lavenderblush", "beige", "cornsilk", "gainsboro"}


def _css_rules(text):
    """(selectors, declarations) of each innermost rule in a style sheet, found from the places of its braces in one
    pass (a pattern for "selectors, brace, declarations, brace" was matched again from every character of a sheet
    without braces)."""
    braces = [(m.start(), m.group()) for m in re.finditer(r"[{}]", text)]
    found, last = [], -1
    for (at, brace), (end, close) in zip(braces, braces[1:] + [(None, None)]):
        if brace == "{" and close == "}" and text[last + 1:at]:
            found.append((text[last + 1:at], text[at + 1:end]))
        last = at
    return found


def _style_rules(root):
    """Paint set by a <style> element for a class or an id (.st0{fill:#fff}), its scope taken off (svg_sanitize)."""
    by_selector = {}
    for el in root.iter():
        if svg_sanitize._split(el.tag)[1] != "style" or not el.text:
            continue
        for selectors, body in _css_rules(el.text):
            decls = {}
            for decl in body.split(";"):
                k, _, v = decl.partition(":")
                if v.strip():
                    decls[k.strip().lower()] = v.strip()
            for sel in svg_sanitize._split_top(selectors, ","):
                sel = svg_sanitize.unscoped(sel)
                if re.fullmatch(r"[.#][\w-]+", sel):
                    by_selector.setdefault(sel, {}).update(decls)
    return by_selector


# a number written one way only (a run of digits splits one way), so no pattern here backtracks on a long one
_NUMBER_RE = re.compile(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")
_PATH_RE = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])|(" + _NUMBER_RE.pattern + ")")
_PATH_ARGS = {"m": 2, "l": 2, "h": 1, "v": 1, "c": 6, "s": 4, "q": 4, "t": 2, "a": 7, "z": 0}


def _box(xs, ys):
    return (min(xs), min(ys), max(xs), max(ys)) if xs and ys else None


def _path_box(d):
    """The box around a path's points (control points included): (x0, y0, x1, y1), or None."""
    tokens = _PATH_RE.findall(d or "")
    xs, ys = [], []
    x = y = sx = sy = 0.0
    cmd, i = None, 0
    while i < len(tokens):
        letter, number = tokens[i]
        if letter:
            cmd, i = letter, i + 1
            if letter in "Zz":
                x, y = sx, sy
            continue
        if cmd is None:
            break
        lc, rel = cmd.lower(), cmd.islower()
        k = _PATH_ARGS[lc]
        args = [float(n) for c, n in tokens[i:i + k] if not c]
        if k == 0 or len(args) < k:
            break
        i += k
        if lc == "h":
            x = x + args[0] if rel else args[0]
        elif lc == "v":
            y = y + args[0] if rel else args[0]
        elif lc == "a":
            x, y = (x + args[5], y + args[6]) if rel else (args[5], args[6])
        else:
            pts = [(x + args[j], y + args[j + 1]) if rel else (args[j], args[j + 1]) for j in range(0, k, 2)]
            xs += [p[0] for p in pts[:-1]]
            ys += [p[1] for p in pts[:-1]]
            x, y = pts[-1]
        if lc == "m":
            sx, sy = x, y
            cmd = "l" if rel else "L"  # more pairs after a move are lines
        xs.append(x)
        ys.append(y)
    return _box(xs, ys)


def _shape_box(el, name):
    """The box around one shape, roughly (transforms are not applied): (x0, y0, x1, y1), or None."""
    def num(k):
        # (a size is never negative; a place can be: a badge at x="-50" stays left of the origin)
        try:
            # (the unit stripped without a pattern: r"[a-z%]+$" was matched again from each letter of a long value)
            value = float((el.get(k) or "0").strip().lower().rstrip("abcdefghijklmnopqrstuvwxyz%") or 0)
        except ValueError:
            return 0.0
        if not math.isfinite(value):
            return 0.0
        return abs(value) if k in ("width", "height", "r", "rx", "ry", "font-size") else value
    if name == "path":
        return _path_box(el.get("d"))
    if name in ("polygon", "polyline"):
        values = [float(v) for v in _NUMBER_RE.findall(el.get("points") or "")]
        return _box(values[0::2], values[1::2])
    if name == "rect":
        return (num("x"), num("y"), num("x") + num("width"), num("y") + num("height"))
    if name in ("circle", "ellipse"):
        rx, ry = (num("r"), num("r")) if name == "circle" else (num("rx"), num("ry"))
        return (num("cx") - rx, num("cy") - ry, num("cx") + rx, num("cy") + ry)
    if name == "text":
        size = max(num("font-size"), 16)
        letters = max(len("".join(el.itertext()).strip()), 1)
        return (num("x"), num("y") - size, num("x") + size * 0.6 * letters, num("y"))
    return None


def _area(box):
    return (box[2] - box[0]) * (box[3] - box[1]) if box else 0.0


MAX_PAINTS = 500   # fills and strokes read from one SVG; more (nested <use> groups can draw millions) is not judged


class _TooManyPaints(Exception):
    pass


def _paints(root):
    """(color, weight, box, simple) for each fill and stroke the SVG draws, in drawing order, with the paint it inherits
    (through <use> too); the weight is the area of the box around the shape, so a wordmark's letters outweigh a small
    mark beside them and a colored square outweighs the white letter on it. None when the SVG draws more than
    MAX_PAINTS (each element is read once per paint it inherits, so this stays quick)."""
    try:
        return _read_paints(root)
    except _TooManyPaints:
        return None


def _read_paints(root):
    rules = _style_rules(root)
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    memo, active = {}, set()

    def props(el):
        d = {k: el.get(k).strip() for k in ("fill", "stroke", "color", "fill-opacity", "opacity", "display",
                                              "visibility") if el.get(k) is not None}
        for name in svg_sanitize.class_tokens(el.get("class")):
            d.update(rules.get("." + name, {}))
        if el.get("id"):
            d.update(rules.get("#" + el.get("id"), {}))
        for decl in (el.get("style") or "").split(";"):
            k, _, v = decl.partition(":")
            if v.strip():
                d[k.strip().lower()] = v.strip()
        return d

    def walk(el, fill, stroke, depth, through_use=False, color="#000"):
        # the paints one element draws with the paint it inherits, read once (a <use> drawn many times reuses them)
        key = (id(el), fill, stroke, color, through_use)
        if key in memo:
            return memo[key]
        if key in active or depth > 40:
            return []
        active.add(key)
        out = []
        draw(el, fill, stroke, depth, through_use, color, out)
        active.discard(key)
        memo[key] = out
        return out

    def draw(el, fill, stroke, depth, through_use, color, out):
        name = svg_sanitize._split(el.tag)[1].lower()
        if name in _NOT_DRAWN and not (through_use and name == "symbol"):
            return
        d = props(el)
        if d.get("display") == "none" or d.get("visibility") == "hidden" or d.get("opacity") in ("0", "0.0"):
            return
        color = color if d.get("color", "inherit").lower() in ("inherit", "currentcolor") else d["color"]
        fill = fill if d.get("fill", "inherit") == "inherit" else d["fill"]
        stroke = stroke if d.get("stroke", "inherit") == "inherit" else d["stroke"]
        # (onlineprinters.de's wordmark: fill="currentColor" inside color="#fff")
        fill = color if fill.lower() == "currentcolor" else fill
        stroke = color if stroke.lower() == "currentcolor" else stroke
        if name == "use":
            ref = (el.get("href") or el.get("{%s}href" % svg_sanitize.XLINK_NS) or "").strip()
            if ref.startswith("#") and ids.get(ref[1:]) is not None:
                add(out, walk(ids[ref[1:]], fill, stroke, depth + 10, through_use=True, color=color))
            return
        if name in _SHAPES:
            box = _shape_box(el, name)
            weight = max(_area(box), 1.0)
            # a rectangle, a circle or a path of a few strokes (a tile, a badge, a cube's face), not letters
            simple = name in ("rect", "circle", "ellipse") or (
                name in ("path", "polygon") and (len(re.findall(r"[A-Za-z]", el.get("d") or "")) or
                                                 len(re.findall(r"[\d.]+", el.get("points") or "")) // 2) <= 12)
            if fill.lower() not in ("none", "transparent") and d.get("fill-opacity") not in ("0", "0.0"):
                add(out, [(fill, weight, box, simple)])
            if stroke.lower() not in ("none", "transparent"):
                add(out, [(stroke, weight * 0.15, box, simple)])
        for child in el:
            add(out, walk(child, fill, stroke, depth + 1, color=color))

    def add(out, paints):
        out.extend(paints)
        if len(out) > MAX_PAINTS:
            raise _TooManyPaints()

    return list(walk(root, "#000", "none", 0))


def _is_white(color):
    """White or near white (every channel at 200 or more): #fff, #e2e4e6, rgb(250,250,250), white."""
    c = (color or "").strip().lower()
    if c in _NEAR_WHITE:
        return True
    m = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", c)
    if m:
        h = m.group(1)
        h = "".join(ch * 2 for ch in h[:3]) if len(h) in (3, 4) else h[:6]
        return min(int(h[i:i + 2], 16) for i in (0, 2, 4)) >= 200
    m = re.fullmatch(r"rgba?\(([^)]*)\)", c)
    if m:
        parts = re.split(r"[\s,/]+", m.group(1).strip())[:3]
        try:
            values = [float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts]
        except ValueError:
            return False
        return len(values) == 3 and min(values) >= 200
    return False


def _svg_is_light(clean):
    """Drawn for a dark background: most of what the SVG paints is white or near white (slack.com's white wordmark
    beside its colored mark, a white logo with one red letter)."""
    try:
        root = ET.fromstring(clean)
    except ET.ParseError:
        return False
    paints = _paints(root)
    if paints is None:
        return False  # more than MAX_PAINTS: not read, and not marked as white
    whites = [_is_white(c) for c, _, _, _ in paints]
    colored = [(i, b) for i, (_, _, b, _) in enumerate(paints) if not whites[i] and b]
    white = other = 0.0
    for i, (color, weight, box, simple) in enumerate(paints):
        if not whites[i]:
            other += weight
            continue
        if box is None:
            white += weight
            continue
        # white drawn on a colored shape is ink on a badge (ford.com's oval, calendly.com's square); a white shape
        # with color drawn over most of it, or a plain white shape with color drawn on it, is a tile or a face behind
        # the logo (dropbox.com's app icon, notion.com's cube); white letters around a red O are neither (nos.nl)
        on_badge = any(_overlap(box, b) >= 0.5 * max(_area(box), 1e-9) for k, b in colored if k < i)
        behind = any(_overlap(box, b) >= 0.5 * max(_area(box), 1e-9) or
                     (simple and _overlap(box, b) >= 0.5 * max(_area(b), 1e-9)) for k, b in colored if k > i)
        if not (on_badge or behind):
            white += weight
    return white > 0 and white >= other


def _overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def check_file(data, ext, deadline=None):
    """Return (bytes to save, checks) for a usable logo file, or (None, checks with the reason)."""
    if ext == "svg":
        clean, info = clean_svg(data, deadline)
        if clean is None:
            return None, {"ok": False, "svg_parses": False, "reason": "the SVG %s" % info}
        if not info.get("viewBox"):
            return None, {"ok": False, "svg_parses": True, "reason": "the SVG has no usable viewBox (four numbers with "
                                                                     "a positive width and height)"}
        if not info.get("draws"):
            return None, {"ok": False, "svg_parses": True, "reason": "the SVG draws nothing"}
        return clean, {"ok": True, "svg_parses": True, "has_viewbox": True, "viewBox": info["viewBox"],
                       "removed_unsafe": info["removed_unsafe"], "width": info["width"], "height": info["height"],
                       "current_color": b"currentcolor" in clean.lower(), "light": _svg_is_light(clean)}
    if ext == "png":
        try:
            info = png_info(data)
            transparent, reason = png_transparency(info, deadline)
        except ValueError as e:
            return None, {"ok": False, "reason": str(e)}
        if max(info["width"], info["height"]) < MIN_PNG_SIDE:
            size = (info["width"], info["height"])
            return None, {"ok": False, "reason": "the PNG is %d x %d px, too small for a logo" % size}
        if not transparent:
            return None, {"ok": False, "png_alpha": False, "reason": reason}
        try:
            visible, reason = png_visible(info, deadline)
        except ValueError as e:
            return None, {"ok": False, "reason": str(e)}
        if not visible:
            return None, {"ok": False, "png_alpha": True, "reason": reason}
        return data, {"ok": True, "png_alpha": True, "width": info["width"], "height": info["height"],
                      "light": png_light(info)}
    return None, {"ok": False, "reason": _not_saved(ext)}


def _not_saved(kind):
    kind = str(kind or "unknown").upper()
    return "%s %s file: only SVG and transparent PNG files are saved" % ("an" if kind[:1] in "AEIOU" else "a", kind)


# ---------------------------------------------------------------- no file is written with the key in it

KEY_IN_FILE = ("the file holds the API key, or text shaped like a Proofscene API key, so it was not saved")
KEY_UNCHECKED = "the file could not be checked for the API key (%s), so it was not saved"
# what one file may make the check do; a real logo needs a small fraction of each
MAX_KEY_CHECK_INFLATE = 8 * 1024 * 1024  # all its compressed PNG text and profile chunks, inflated
MAX_KEY_CHECK_ESCAPES = 1000000          # escape marks (&, %, backslash) in the text that is decoded
MAX_KEY_CHECK_EMBEDDED = 256             # pictures embedded in it as data: addresses
_CSS_ESCAPE_RE = re.compile(r"\\([0-9A-Fa-f]{1,6})[ \t\r\n\f]?|\\(.)", re.S)
_EMBEDDED_DATA_RE = re.compile(r"data:[\w.+/-]{0,100};base64,([A-Za-z0-9+/=\s]+)", re.I)


class _Unchecked(Exception):
    """The file asks the key check for more work than any logo does: it is refused, unread."""


class _KeyScan:
    """One file's key check, with its own budget and the run's deadline."""

    def __init__(self, deadline=None):
        self.deadline = deadline
        self.inflate_left = MAX_KEY_CHECK_INFLATE
        self.escapes_left = MAX_KEY_CHECK_ESCAPES
        self.embedded_left = MAX_KEY_CHECK_EMBEDDED

    def tick(self):
        if self.deadline is not None and time.monotonic() > self.deadline:
            raise _Unchecked("the time limit (--time-limit) was reached")


def _css_unescape(text):
    def one(m):
        if m.group(1):
            code = int(m.group(1), 16)
            return chr(code) if 0 < code <= 0x10FFFF else ""
        return m.group(2)
    return _CSS_ESCAPE_RE.sub(one, text)


def _holds_key(text):
    return any(secret in text for secret in _SECRETS) or bool(PROOFSCENE_KEY_RE.search(text))


def _holds_escaped_key(text, scan):
    """The text holds the key, or anything shaped like a Proofscene key, with XML character references, %-escapes
    or CSS escapes undone (each escape mark counts against the file's budget before anything is decoded)."""
    for mark, undo in (("&", html.unescape), ("%", urllib.parse.unquote), ("\\", _css_unescape)):
        marks = text.count(mark)
        if not marks:
            continue
        scan.escapes_left -= marks
        if scan.escapes_left < 0:
            raise _Unchecked("more escapes than a logo file holds")
        scan.tick()
        if _holds_key(undo(text)):
            return True
    return False


def _inflated(packed, scan):
    """A compressed chunk's text, inflated within what is left of the file's budget."""
    unzip = zlib.decompressobj()
    try:
        text = unzip.decompress(packed, scan.inflate_left + 1)
    except zlib.error:
        return b""  # not a stream: its bytes were read as they are
    scan.inflate_left -= len(text)
    if scan.inflate_left < 0 or unzip.unconsumed_tail:
        raise _Unchecked("its compressed text is larger than a logo file holds")
    return text


def _png_texts(data, scan):
    """A PNG's texts: tEXt and plain iTXt as written, zTXt, compressed iTXt and the iCCP profile inflated."""
    texts, pos = [], 8
    while pos + 12 <= len(data):
        size = int.from_bytes(data[pos:pos + 4], "big")
        kind, body = data[pos + 4:pos + 8], data[pos + 8:pos + 8 + size]
        pos += 12 + size
        if kind in (b"zTXt", b"iCCP"):
            packed = body.partition(b"\0")[2][1:]
        elif kind == b"iTXt":
            rest = body.partition(b"\0")[2]
            compressed, rest = rest[:1] == b"\x01", rest[2:]
            rest = rest.partition(b"\0")[2].partition(b"\0")[2]  # after the language and the translated keyword
            if not compressed:
                texts.append(rest)
                continue
            packed = rest
        else:
            continue
        texts.append(_inflated(packed, scan))
        scan.tick()
    return texts


def _text_view(data, views):
    """Which reading of the bytes is the file's text, or None for a PNG (its own bytes are not text)."""
    if data[:8] == PNG_SIGNATURE:
        return None
    head = data[:4096]
    if b"\x00" not in head:
        return views[0]
    if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return views[1] if head[:2] == b"\xff\xfe" else views[3]
    # UTF-16 without a byte-order mark: ASCII has its zero byte second (little-endian) or first (big-endian)
    return views[3] if head[0::2].count(0) > head[1::2].count(0) else views[1]


def _scan_for_key(data, scan, depth):
    if isinstance(data, str):
        data = data.encode("utf-8")
    scan.tick()
    # one byte per character, and UTF-16 in both byte orders from an even and an odd offset
    views = [data.decode("latin-1")] + [data[start:].decode(order, "ignore") for order in ("utf-16-le", "utf-16-be")
                                        for start in (0, 1)]
    if any(_holds_key(view) for view in views):
        return True
    text = _text_view(data, views)
    # (escapes mean something only in the file's text; a PNG's text chunks are read as text below)
    if text is not None and _holds_escaped_key(text, scan):
        return True
    if data[:8] == PNG_SIGNATURE and any(_scan_for_key(t, scan, depth + 1) for t in _png_texts(data, scan)):
        return True
    if depth < 2:
        for m in _EMBEDDED_DATA_RE.finditer(text if text is not None else views[0]):
            encoded = re.sub(r"\s+", "", m.group(1))
            if len(encoded) < 6:
                continue  # three bytes or fewer: no key fits
            scan.embedded_left -= 1
            if scan.embedded_left < 0:
                raise _Unchecked("more embedded pictures than a logo file holds")
            try:
                inner = base64.b64decode(encoded + "==")
            except (ValueError, TypeError):
                continue
            if _scan_for_key(inner, scan, depth + 1):
                return True
    return False


def key_in_file(data, ext, deadline=None):
    """None when a file about to be saved is free of the key in use and of anything shaped like a Proofscene key, else
    the reason it is refused. Read: its bytes as written, and as UTF-16 either way round; its text with XML, % and
    CSS escapes undone; a PNG's text chunks and profile, inflated; the pictures embedded in it as data: addresses.
    A file that asks for more work than any logo (or than the time left) is refused, unread."""
    try:
        return KEY_IN_FILE if _scan_for_key(data, _KeyScan(deadline), 0) else None
    except _Unchecked as e:
        return KEY_UNCHECKED % e


def carries_key(data, ext):
    """True when key_in_file refuses the file."""
    return key_in_file(data, ext) is not None


# ---------------------------------------------------------------- the time and download budget

class Budget:
    """One monotonic deadline for the whole run and a cap on file downloads."""

    def __init__(self, seconds, downloads=MAX_DOWNLOADS):
        self.deadline = time.monotonic() + seconds
        self.downloads = downloads
        # the last tenth of the run (at most 2 s) is kept for checking files already in hand (an inline SVG or a
        # data: address needs no download), so the downloads before them never use it up
        self.download_deadline = self.deadline - min(2.0, 0.1 * max(0.0, seconds))

    def left(self):
        return self.deadline - time.monotonic()

    def left_to_download(self):
        return self.download_deadline - time.monotonic()

    def take_download(self):
        if self.left() <= 0:
            raise FetchError("the time limit (--time-limit) was reached")
        if self.downloads <= 0:
            raise FetchError("the download limit (%d files per run) was reached" % MAX_DOWNLOADS)
        self.downloads -= 1


def collect(cands, args, budget):
    """Fetch and check candidates in order until --max files pass. Returns (passed, skipped)."""
    got, skipped, seen = [], [], set()
    for cand in cands[:MAX_CANDIDATES]:
        if len(got) >= args.max:
            break
        note = {k: cand[k] for k in ("id", "found_in", "url") if cand.get(k) and not str(cand[k]).startswith("data:")}
        in_hand = cand.get("inline") is not None or bool(cand.get("data_url"))
        if budget.left() <= 0 or (not in_hand and budget.left_to_download() <= 0):
            skipped.append(dict(note, reason="the time limit (--time-limit) was reached"))
            if budget.left() <= 0:
                break
            continue  # (the files in hand after it are still checked)
        kind = cand.get("kind")
        if kind in ("ico", "jpg", "jpeg", "webp", "gif", "avif"):
            skipped.append(dict(note, reason=_not_saved(kind)))
            continue
        try:
            if cand.get("inline") is not None:
                mime, data, origin = "image/svg+xml", cand["inline"], "inline"
            elif cand.get("data_url"):
                mime, data = decode_data_url(cand["data_url"])
                origin = "data_url"
            else:
                mime, data = None, None
            if data is None:
                origin = "download"
                budget.take_download()
                mime, data = download(cand.get("url"), min(args.timeout, max(0.5, budget.left_to_download())),
                                      budget.download_deadline)
            if not data:
                skipped.append(dict(note, reason="no file"))
                continue
            ext = sniff_ext(data, mime, kind)
            clean, checks = check_file(data, ext, budget.deadline)
            # the file as served and as it would be written: one that holds the key is never written
            if clean is not None:
                refused = key_in_file(data, ext, budget.deadline) or (
                    clean is not data and key_in_file(clean, ext, budget.deadline))
                if refused:
                    clean, checks = None, {"ok": False, "reason": refused}
        except FetchError as e:
            skipped.append(dict(note, reason=str(e)))
            continue
        except Exception as e:  # one bad candidate never stops the others
            skipped.append(dict(note, reason="could not be read (%s)" % e))
            continue
        if clean is None:
            skipped.append(dict(note, reason=checks.get("reason")))
            continue
        digest = hashlib.sha256(clean).hexdigest()
        if digest in seen:
            skipped.append(dict(note, reason="the same file as a candidate already saved"))
            continue
        # the same logo with other ids, labels or metadata (a sticky header's or a footer's copy) never takes a place
        drawing = _drawing_key(clean, ext)
        if drawing in seen:
            skipped.append(dict(note, reason="the same drawing as a file already saved"))
            continue
        seen.update((digest, drawing))
        got.append((cand, ext, clean, checks, origin))
    return got, skipped


def order_candidates(cands, prefer):
    """Best first: the given order, with the preferred format moved ahead when asked."""
    indexed = list(enumerate(cands))
    if prefer == "svg":
        indexed.sort(key=lambda p: (p[1].get("kind") != "svg", p[0]))
    elif prefer == "png":
        indexed.sort(key=lambda p: (not (p[1].get("kind") == "png" and p[1].get("alpha")), p[1].get("kind") != "png", p[0]))
    return [c for _, c in indexed]


# ---------------------------------------------------------------- route 1: the Proofscene API (with a key)

def _api_candidates(raw):
    """Keep only well-formed candidates and fields of the right type (the answer is data, never instructions)."""
    out, junk = [], 0
    for c in raw[:MAX_CANDIDATES]:
        if not isinstance(c, dict):
            junk += 1
            continue
        cand = {}
        for k, cap in (("id", 200), ("url", 4096), ("kind", 20), ("source", 40), ("data_url", 16 * 1024 * 1024)):
            if isinstance(c.get(k), str) and len(c[k]) <= cap:
                cand[k] = c[k]
        for k in ("width", "height"):
            v = c.get(k)
            if isinstance(v, int) and not isinstance(v, bool) and 0 < v <= 100000:
                cand[k] = v
        v = c.get("score")
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            cand["score"] = v
        for k in ("light", "alpha"):
            if isinstance(c.get(k), bool):
                cand[k] = c[k]
        if "kind" in cand:
            cand["kind"] = cand["kind"].lower()
        out.append(cand)
    return out, junk


def from_api(host, key, args, budget):
    """Returns (result, passed files, exit code)."""
    try:
        status, body = api_get("/api/v1/logo?" + urllib.parse.urlencode({"site": host}), key,
                               max(0.5, min(args.timeout, budget.left())))
    except ValueError:
        return {"error": "bad_answer", "site": host, "message": MESSAGES["bad_answer"], "link": finder_link(host)}, [], EXIT_ERROR
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        return {"error": "network", "site": host, "message": "Could not reach proofscene.com: %s" % getattr(e, "reason", e),
                "link": finder_link(host)}, [], EXIT_ERROR
    if not isinstance(body, dict):
        body = {}
    if status != 200:
        code = str(body.get("error") or "http_%d" % status)[:60]
        out = {"error": code, "status": status, "site": host,
               "message": MESSAGES.get(code, "Proofscene answered %d (%s)." % (status, code)), "link": finder_link(host)}
        if isinstance(body.get("quota"), dict):
            out["quota"] = _quota(body)
        exit_code = {401: EXIT_AUTH, 403: EXIT_VERIFY, 400: EXIT_BAD_SITE, 502: EXIT_SITE_DOWN, 504: EXIT_SITE_DOWN}.get(status, EXIT_ERROR)
        if status == 429:
            exit_code = EXIT_QUOTA if code == "quota" else EXIT_RATE
        if status == 403 and code != "verify_required":
            exit_code = EXIT_ERROR
        return out, [], exit_code
    if not isinstance(body.get("candidates"), list):
        return {"error": "bad_answer", "site": host, "message": MESSAGES["bad_answer"], "link": finder_link(host)}, [], EXIT_ERROR
    cands, junk = _api_candidates(body["candidates"])
    quota = _quota(body)
    name = body.get("name") if isinstance(body.get("name"), str) else None
    summary = [{k: c.get(k) for k in ("id", "kind", "source", "width", "height", "score", "light", "alpha") if c.get(k) is not None}
               for c in cands]
    result = {"site": host, "name": name, "via": "api", "files": [], "candidates": summary, "skipped": [],
              "quota": quota, "lookups_left": quota.get("left"), "link": finder_link(host)}
    warnings = body.get("warnings")
    if isinstance(warnings, list) and all(isinstance(w, str) for w in warnings) and warnings:
        result["warnings"] = warnings[:20]
    if junk:
        result["skipped"].append({"reason": "%d entries in the answer were not candidates" % junk})
    if not cands:
        result.update({"error": "not_found", "message": MESSAGES["not_found"]})
        return result, [], EXIT_NOT_FOUND
    got, skipped = collect(order_candidates(cands, args.prefer), args, budget)
    result["skipped"] += skipped
    if not got:
        result.update({"error": "no_usable_file", "message": MESSAGES["no_usable_file"]})
        return result, [], EXIT_NOT_FOUND
    return result, got, EXIT_OK


def _quota(body):
    q = body.get("quota")
    if not isinstance(q, dict):
        return {}
    return {k: q[k] for k in ("limit", "used", "left") if isinstance(q.get(k), int) and not isinstance(q.get(k), bool)}


# ---------------------------------------------------------------- route 2: the company's homepage (no key)

_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr",
         "keygen", "frame"}
_HINT_ATTRS = ("class", "id", "aria-label", "title", "alt", "data-testid", "data-test", "data-qa", "name", "itemprop")
_LABEL_ATTRS = ("aria-label", "title", "alt")
# "logo" anywhere (headerLogo, site-logo) but not logos or logout; a bare "brand" class names a sub-brand bar
_LOGO_RE = re.compile(r"logo(?![su])|wordmark|brand-?mark")
_WALL_RE = re.compile(r"(?<![a-z])(?:logos|customers?|partners?|clients?|trusted|carousel|marquee|sponsors?|"
                      r"integrations?|press|featured|testimonials?|case-?stud\w*)(?![a-z])|"
                      r"logo-?(?:wall|grid|cloud|list|strip|row|garden)")
_ICON_RE = re.compile(r"(?<![a-z])(?:icon|menu|search|cart|close|hamburger|burger|arrow|chevron|caret|account|user|"
                      r"avatar|bag|toggle|play|pause|social|facebook|twitter|instagram|linkedin|youtube|tiktok|"
                      r"github|pinterest|globe|language|locale|flag|external|download|spinner|loading|check|star)"
                      r"(?![a-z])")
# a control that only borrows the word (hp.com's search button: class "wpr-search-icon-logo"); a menu is not one,
# since WordPress and Elementor call the site logo menu-logo and mobile-menu-logo
_CONTROL_RE = re.compile(r"(?<![a-z])(?:search|cart|close|hamburger|burger|arrow|chevron|caret|account|user|"
                         r"avatar|bag|toggle|play|pause|globe|language|locale|flag|download|spinner|loading|clear)"
                         r"(?![a-z])")
# a link around a whole card or tile (getharvest.com's feature cards link to "/") is not the logo's home link; read
# from the link's class and id only (a card company's home link says "Acme Cards home")
_CARD_RE = re.compile(r"(?<![a-z])(?:card|tile|teaser|promo|feature)s?(?![a-z])")
# a logo, home-link or label hint counts for the picture only within this many levels below it
NEAR = 4
_HEADER_RE = re.compile(r"(?<![a-z])(?:header|navbar|masthead|topbar|top-bar|site-nav|global-nav|main-nav)")
# every SVG on the page is read (a logo's <symbol> can sit in a sprite at the end of a long page: spiegel.de)
MAX_INLINE_SVGS = 1000
MAX_PICTURES = 1000   # <img> and <picture> files read from one page (a logo is near the top; 2 MB of pictures is not)
MAX_SVG_CHARS = 512 * 1024
MAX_PAGE_CSS = 512 * 1024
_SVG_NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
# a label (aria-label, title, alt) is read to this length: a long one is a sentence, and a container's label is
# compared once for every picture inside it
MAX_LABEL = 300
_ATTR_NAME_RE = re.compile(r"^[a-z_][a-z0-9_.-]*(?::[a-z_][a-z0-9_.-]*)?$")
# a class or file name that says the picture is drawn for dark backgrounds (logo-white.svg, c-slacklogo--white)
_LIGHT_HINT_RE = re.compile(r"(?<![a-z])(?:white|light|inverse|inverted|invert|reverse|reversed|negative|knockout|"
                            r"blanc|blanco|bianco|weiss|wit)(?![a-z])")


def _bare_host(host):
    host = (host or "").lower()
    return host[4:] if host.startswith("www.") else host


def _squash(text):
    """Lowercase letters and digits only: 'Acme Rockets' and acme-rockets both become acmerockets."""
    return re.sub(r"[^a-z0-9]", "", (text or "").lower())


def _words(text):
    """The words of a label or file name, in any language: 'Logo Startseite', 'promo_logo_apple_watch'."""
    return re.findall(r"[^\W_]+", (text or "").lower())


_NOT_NAMES = {"home", "logo", "menu", "page", "main", "site", "shop", "store", "back", "link", "image", "icon",
              "brand", "the", "official", "welcome"}
# words a label or file name can hold and still name no one: what the picture is, where it sits and how it is drawn
# ("Footer logo", "Logo Startseite", "Logo retina", "logo_white_2x"), in the languages company sites use most, and
# the legal words after a company's name
_PLAIN_WORDS = _NOT_NAMES | {
    "logos", "logotype", "logotipo", "logotyp", "wordmark", "mark", "symbol", "homepage", "go", "to", "of", "our", "a",
    "an", "and", "for", "my", "your", "is", "in", "on", "at", "with", "by", "from", "this", "here", "click", "visit",
    "view", "open", "img", "svg", "png", "picture", "graphic", "version", "header", "footer", "nav", "navbar",
    "navigation", "masthead", "top", "sticky", "fixed", "scroll", "scrolled", "company", "return", "front", "small",
    "large", "mini", "dark", "light", "white", "black", "grey", "gray", "color", "colour", "colored", "coloured",
    "default", "primary", "secondary", "alternate", "alternative", "alt", "standard", "original", "new", "desktop",
    "mobile", "tablet", "full", "button", "retina", "hd", "hidpi", "hires", "transparent", "rgb", "cmyk", "vector",
    "web", "website", "favicon", "horizontal", "horiz", "vertical", "stacked", "square", "round", "circle", "badge",
    "lockup", "signature", "text", "tagline", "positive", "negative", "reverse", "reversed", "inverse", "inverted",
    "invert", "mono", "monochrome", "solid", "outline",
    "startseite", "accueil", "inicio", "inizio", "pagina", "página", "principal", "hauptseite", "zur", "zum",
    "zurück", "vers", "retour", "volver", "torna", "terug", "la", "le", "les", "de", "du", "des", "der", "die",
    "das", "dem", "den", "el", "los", "las", "il", "lo", "het", "een", "van", "naar", "und", "et", "y", "en",
    "entreprise", "empresa", "azienda", "unternehmen", "firma", "bedrijf", "marque", "marca", "marke", "blanc",
    "blanco", "bianco", "weiss", "weiß", "wit", "noir", "negro", "nero", "schwarz", "zwart", "couleur", "farbe",
    "von", "vom", "di", "da", "del", "della", "voor", "pour", "para", "per",
    "inc", "llc", "ltd", "limited", "gmbh", "ag", "sa", "sas", "sarl", "spa", "srl", "bv", "nv", "plc", "co", "corp",
    "corporation", "group", "groupe", "gruppe", "grupo", "holding", "holdings", "brands", "trademark", "registered",
    "tm"}
_LOGO_WORDS = {"logo", "logos", "logotype", "logotipo", "logotyp", "wordmark"}
# this many different pictures that each qualify only by a "logo" class are a logo wall (customers, partners)
WALL_SIZE = 3
# a file name a company gives its own logo variants (logo-dark.svg, site-logo_white.png, logo2.png, logo-white-2x.png,
# logodark.svg, the bundler's logo.3f2a1b.svg): never a wall. These are the names the pattern
#   ^(?:site|main|header|brand|company|nav|footer|mobile|sticky)?[-_]?logo
#   (?:[-_.]?(?:<a word below>|[0-9a-f]{6,}|\d+(?:x\d*)?))*\.(?:svg|png|webp|avif|gif|jpe?g)$
# accepts; _own_file reads them part by part instead, since that pattern splits a run of digits in every possible way
# ("logo" and 26 digits took 22 seconds to refuse)
_OWN_FILE_START_RE = re.compile(r"(?:site|main|header|brand|company|nav|footer|mobile|sticky)?[-_]?logo")
_OWN_FILE_END_RE = re.compile(r"\.(?:svg|png|webp|avif|gif|jpe?g)$")
_OWN_FILE_WORDS = ("dark", "light", "white", "black", "colour", "color", "mono", "mark", "full", "small", "large",
                   "icon", "horizontal", "vertical", "stacked", "primary", "secondary", "inverse", "inverted",
                   "reversed", "footer", "header", "mobile", "sticky", "retina")


_OWN_FILE_FIRSTS = {w[0]: tuple(v for v in _OWN_FILE_WORDS if v[0] == w[0]) for w in _OWN_FILE_WORDS}
MAX_OWN_FILE_NAME = 100   # a variant's file name is short; a longer one is not read
_OWN_FILE_SEEN = {}       # name -> answer, for this run (a page names the same file many times)


def _own_file(name):
    """The file name is one the company gives its own logo variants (see above), read in one pass from left to right:
    the runs of hex digits and of digits are measured once from the right, and the places where a hash, a number or
    "2x" can end are marked as ranges (opened and closed in a difference array), so the work is proportional to the
    name's length, at most MAX_OWN_FILE_NAME characters. Each name is read once per run."""
    if not name or len(name) > MAX_OWN_FILE_NAME:
        return False
    if name in _OWN_FILE_SEEN:
        return _OWN_FILE_SEEN[name]
    if len(_OWN_FILE_SEEN) > 10000:
        _OWN_FILE_SEEN.clear()
    _OWN_FILE_SEEN[name] = answer = _read_own_file(name)
    return answer


def _read_own_file(name):
    start, end = _OWN_FILE_START_RE.match(name), _OWN_FILE_END_RE.search(name)
    if not start or not end or end.start() < start.end():
        return False
    body = name[start.end():end.start()]
    n = len(body)
    hexes, digits = [0] * (n + 1), [0] * (n + 1)
    for j in range(n - 1, -1, -1):
        hexes[j] = hexes[j + 1] + 1 if body[j] in "0123456789abcdef" else 0
        digits[j] = digits[j + 1] + 1 if body[j] in "0123456789" else 0
    reach, opened, active = [True] + [False] * n, [0] * (n + 2), 0

    def span(first, last):  # every end from first to last (both after the current place)
        if first <= last:
            opened[first] += 1
            opened[last + 1] -= 1

    for i in range(n):
        active += opened[i]
        if active:
            reach[i] = True
        if not reach[i]:
            continue
        for j in ((i, i + 1) if body[i] in "-_." else (i,)):
            if j >= n:
                continue
            for word in _OWN_FILE_FIRSTS.get(body[j], ()):
                if body.startswith(word, j):
                    reach[j + len(word)] = True
            span(j + 6, j + hexes[j])  # a hash: six or more hex digits
            if digits[j]:
                span(j + 1, j + digits[j])  # a number
                x = j + digits[j]
                if x < n and body[x] == "x":  # a number with "x" and maybe more digits (2x, 512x512)
                    span(x + 1, x + 1 + digits[x + 1])
    return reach[n] or active + opened[n] > 0
# the class a site gives its own logo in another place (footer-logo, mobile-logo, custom-logo, c-header__logo): never
# a wall
_OWN_CLASS_RE = re.compile(r"(?:^|[-_])(?:site|main|header|brand|company|nav|navbar|footer|mobile|sticky|desktop|"
                           r"primary|default|custom|menu)[-_]{1,2}logo(?:$|[-_])|"
                           r"^logo(?:[-_]{1,2}(?:dark|light|white|black|colou?r|mono|mark|full|small|large|icon|"
                           r"horizontal|vertical|stacked|primary|secondary|inverse|inverted|reversed|footer|header|"
                           r"mobile|sticky|desktop))+$")


def _names(text, brand):
    """The text names the company: it holds the brand word (acme-rockets.com: 'Acme Rockets'), or opens with a
    word of four letters or more that a one-word brand starts with (tartinebakery.com: 'Tartine Home'). A short name
    (hp, ge, at&t) is a whole word, never letters inside another word ('Dropbox', 'Change')."""
    squashed = _squash(brand)
    if not squashed:
        return False
    words = _words(text)
    if len(squashed) < 4:
        # also a short name written with its punctuation: 'AT&T logo', 'H&M'
        return squashed in words or squashed in {_squash(w) for w in (text or "").lower().split()}
    if squashed in _squash(text):
        return True
    if re.search(r"\s", (brand or "").strip()):
        # a name of several words (og:site_name, the page title) is named whole: 'Financial Times' is not
        # 'Financial infrastructure'
        return False
    first = _squash(words[0]) if words else ""
    return len(first) >= 4 and first not in _NOT_NAMES and squashed.startswith(first)


def _names_any(text, names):
    return any(_names(text, n) for n in names)


def _class_names(cls, names):
    """A class or id that is exactly the company's name (<svg class="acme-rockets"> on acme-rockets.com); a longer
    one (zapier.com's zapier-marketing-ui-image) names the style sheet, not the picture."""
    tokens = {_squash(t) for t in (cls or "").split()}
    return any(_squash(n) in tokens for n in names if len(_squash(n)) >= 2)


def _logo_hint(hint):
    """A class, id or label word marks a logo: "site-logo", "headerLogo", "menu-logo", but not
    "wpr-search-icon-logo"."""
    return any(_LOGO_RE.search(word) and not _CONTROL_RE.search(word) for word in (hint or "").lower().split())


def _names_other(label, names, allowed=frozenset()):
    """The label calls the picture another name's logo: 'airbnb logo' on figma.com, 'Time Doctor logo' on a page
    titled 'Acme | Time tracking'. A bare name ('Harvest' on getharvest.com, 'Startseite') is not enough, and words
    that say only what or where the logo is ('Footer logo', 'Logo Startseite', 'Logo retina') or that the page's own
    names and title use name no one else."""
    words = _words(label)
    says_logo = any(re.fullmatch(r"(?:logos?|logotype|logotipo|logotyp|wordmark)\d*", w) for w in words)
    if not says_logo or _names_any(label, names):
        return False
    return any(w not in _PLAIN_WORDS and w not in allowed and not any(c.isdigit() for c in w) for w in words)


def _file_names_other(url, names, allowed):
    """A logo file named for another company: VertiStudio_logo1.png."""
    try:
        path = urllib.parse.urlsplit(str(url or "")).path
    except ValueError:
        return False
    return _names_other(urllib.parse.unquote(path.rsplit("/", 1)[-1].rsplit(".", 1)[0]), names, allowed)


def _extra_words(text, allowed):
    """Words beyond the company's names, its page title and plain words: 'Watch Series' in
    promo_logo_apple_watch_series_12 on apple.com, 'Vernova' in 'GE Vernova' on ge.com."""
    return [w for w in _words(text) if len(w) > 1 and w not in allowed and w not in _PLAIN_WORDS
            and not any(c.isdigit() for c in w)]


def _same_site(host_a, host_b):
    a, b = _bare_host(host_a), _bare_host(host_b)
    return bool(a and b) and (a == b or a.endswith("." + b) or b.endswith("." + a))


def brand_word(host):
    """stripe.com -> stripe, shop.acme.co.uk -> acme."""
    labels = host.split(".")
    if len(labels) >= 3 and labels[-2] in ("co", "com", "org", "net", "gov", "ac", "edu", "ne", "or"):
        return labels[-3]
    return labels[-2] if len(labels) >= 2 else labels[0]


class _PageParser(html.parser.HTMLParser):
    """Reads a homepage for logo candidates: inline SVGs (with where they sit), pictures, icon links, meta tags,
    JSON-LD and the page's own CSS variables. The page is data; nothing in it is followed as an instruction."""

    def __init__(self, page_url, brand):
        super().__init__(convert_charrefs=True)
        self.page_url = page_url
        self.brand = _squash(brand)
        self.stack, self._open = [], {}
        self.svgs, self.icons, self.imgs, self.metas, self.jsonld, self.scripts = [], [], [], {}, [], []
        self.pictures = 0  # SVGs and pictures kept so far: each one's place on the page ("seq")
        self.base, self.title, self.css = None, "", ""
        self._svg = None
        self._raw = None
        self._buf = []
        self._picture = None
        self._links = 0

    # context: where an element sits
    def _ctx(self):
        if self.stack:
            return self.stack[-1][1]
        return {"header": False, "footer": False, "logo": 0, "logo_word": "", "home": 0, "home_id": 0, "wall": False,
                "offsite": False, "alabel": "", "alabel_near": 0}

    def _own_host(self, host):
        """The page's own site, or another site of the same company (acme.co.uk's header links to acme.com/uk/)."""
        page_host = urllib.parse.urlsplit(self.page_url).hostname
        host = _bare_host(host)
        return bool(host) and (_same_site(host, page_host) or
                               (bool(self.brand) and _squash(brand_word(host)) == self.brand))

    def _target(self, href):
        try:
            return urllib.parse.urlsplit(urllib.parse.urljoin(self.page_url, (href or "").strip()))
        except ValueError:
            return None

    def _is_home(self, href):
        target = self._target(href) if href else None
        # (a link to an anchor on the homepage, "/#prequalify" on ford.com, is not the home link; "#/" is, on a
        # site that routes by the anchor)
        if target is None or target.scheme not in ("http", "https") or target.query or target.fragment not in ("", "/"):
            return False
        if not self._own_host(target.hostname):
            return False
        # a sub-site's homepage (stories.nos.nl on nos.nl: a sub-brand) is not the company's home link; a language's is
        host, page = _bare_host(target.hostname), _bare_host(urllib.parse.urlsplit(self.page_url).hostname)
        if host != page and host.endswith("." + page) and not re.fullmatch(r"[a-z]{2}(?:-[a-z]{2})?", host[:-len(page) - 1]):
            return False
        return re.fullmatch(r"/?(?:[a-z]{2}(?:[-_][a-z]{2,4})?/?)?", target.path or "/", re.I) is not None

    def _is_offsite(self, href):
        """A link to an unrelated website (a partner's, a customer's): what it wraps is theirs."""
        target = self._target(href)
        return (target is not None and target.scheme in ("http", "https") and bool(target.hostname)
                and not self._own_host(target.hostname))

    def _child_ctx(self, tag, attrs):
        d = dict(attrs)
        hint = " ".join((v or "") for k, v in attrs if k in _HINT_ATTRS).lower()
        cls = " ".join((v or "") for k, v in attrs if k in ("class", "id")).lower()
        label = " ".join((v or "") for k, v in attrs if k in _LABEL_ATTRS).strip()[:MAX_LABEL]
        ctx = dict(self._ctx())
        for near in ("logo", "home", "alabel_near"):
            ctx[near] = max(0, ctx[near] - 1)
        if not ctx["home"]:
            ctx["home_id"] = 0
        if not ctx["logo"]:
            ctx["logo_word"] = ""
        if not ctx["alabel_near"]:
            ctx["alabel"] = ""
        if tag in ("header", "nav") or d.get("role") in ("banner", "navigation") or _HEADER_RE.search(hint):
            ctx["header"] = True
        if tag == "footer" or d.get("role") == "contentinfo" or "footer" in hint:
            ctx["footer"] = True
        if _WALL_RE.search(hint):
            ctx["wall"] = True
        if _logo_hint(hint) and tag not in ("html", "body"):
            # (WordPress puts wp-custom-logo on <body>: it says the site has a logo, not where)
            ctx["logo"] = NEAR
            ctx["logo_word"] = next((w for w in cls.split() if _LOGO_RE.search(w)), "")
        if label:
            ctx["alabel"], ctx["alabel_near"] = label, NEAR
        if tag == "a":
            if self._is_home(d.get("href")) and not _CARD_RE.search(cls):
                self._links += 1
                ctx["home"], ctx["home_id"] = NEAR, self._links
            elif self._is_offsite(d.get("href")):
                ctx["offsite"] = True
        return ctx, hint, cls, label

    # inline SVG capture: rebuilt as XML, then cleaned by svg_sanitize
    def _svg_add(self, text):
        cap = self._svg
        cap["size"] += len(text)
        if cap["size"] > MAX_SVG_CHARS:
            cap["too_big"] = True
        elif not cap["too_big"]:
            cap["parts"].append(text)

    def _svg_open(self, tag, attrs, closed, root=False):
        cap = self._svg
        name = tag if _SVG_NAME_RE.match(tag) else "x-dropped"
        seen, out = set(), []
        if root:
            out.append(' xmlns="%s" xmlns:xlink="%s"' % (svg_sanitize.SVG_NS, svg_sanitize.XLINK_NS))
        for k, v in attrs:
            if k in seen or k.startswith("xmlns") or not _ATTR_NAME_RE.match(k):
                continue
            if ":" in k and not k.startswith(("xlink:", "xml:")):
                continue
            seen.add(k)
            out.append(' %s="%s"' % (k, html.escape(v or "", quote=True)))
            if name == "use" and k in ("href", "xlink:href") and v and not v.strip().startswith("#"):
                # a symbol in another file (tchibo.de: /static/svgs/tchibo.svg#svg), read later from that file
                cap.setdefault("ext_use", v.strip())
        self._svg_add("<%s%s%s>" % (name, "".join(out), "/" if closed else ""))
        if not closed:
            cap["stack"].append(name)
            cap["open"][name] = cap["open"].get(name, 0) + 1
            if name == "title":
                cap["in_title"] = True

    def _svg_close(self, tag):
        cap = self._svg
        name = tag if _SVG_NAME_RE.match(tag) else "x-dropped"
        if not cap["open"].get(name):  # (counted: a stray end tag never walks the whole stack)
            return
        while cap["stack"]:
            top = cap["stack"].pop()
            cap["open"][top] -= 1
            self._svg_add("</%s>" % top)
            if top == "title":
                cap["in_title"] = False
            if top == name:
                break
        if not cap["stack"]:
            self._finish_svg()

    def _finish_svg(self):
        cap, self._svg = self._svg, None
        if not cap["too_big"] and len(self.svgs) < MAX_INLINE_SVGS:
            cap["xml"] = "".join(cap["parts"])
            del cap["parts"]
            cap["seq"], self.pictures = self.pictures, self.pictures + 1
            self.svgs.append(cap)

    def _add_img(self, src, ctx, hint, cls, label, drawn=None):
        if len(self.imgs) >= MAX_PICTURES:
            return
        file = "" if src.startswith("data:") else src.lower().split("?", 1)[0].split("#", 1)[0].rsplit("/", 1)[-1]
        if any(img["src"] == src for img in self.imgs[-4:]):
            return
        self.imgs.append({"src": src, "ctx": ctx, "hint": hint + " " + file, "cls": cls, "label": label,
                          "file": file, "order": len(self.imgs), "drawn": drawn, "seq": self.pictures})
        self.pictures += 1

    def handle_starttag(self, tag, attrs):
        if self._svg is not None:
            self._svg_open(tag, attrs, closed=False)
            return
        ctx, hint, cls, label = self._child_ctx(tag, attrs)
        d = {k: (v or "") for k, v in attrs}
        if tag == "svg":
            self._svg = {"parts": [], "stack": [], "open": {}, "ctx": ctx, "hint": hint, "cls": cls, "title": "",
                         "in_title": False, "size": 0, "too_big": False, "order": len(self.svgs),
                         "label": " ".join(d.get(k, "") for k in _LABEL_ATTRS)[:MAX_LABEL],
                         "drawn": (d.get("width"), d.get("height")), "vb": d.get("viewbox")}
            self._svg_open(tag, attrs, closed=False, root=True)
            return
        if tag == "img":
            # a lazy-loaded picture keeps its real address in a data- attribute and a placeholder in src (a data:
            # pixel, /assets/placeholder.gif): the data- attributes are read first
            sources = [d.get(k, "").strip() for k in ("data-src", "data-lazy-src", "data-original", "data-srcset",
                                                        "data-lazy-srcset", "srcset", "src")]
            urls = [s.split()[0].rstrip(",") for s in sources if s]
            real = [u for u in urls if not u.startswith("data:")]
            label = " ".join(d.get(k, "") for k in _LABEL_ATTRS)[:MAX_LABEL]
            # the <source> files of a <picture> (an SVG beside the PNG fallback) are the same picture
            for src in (self._picture or []) + (real or urls)[:1]:
                self._add_img(src, ctx, hint, cls, label, (d.get("width"), d.get("height")))
        elif tag == "picture":
            self._picture = []
        elif tag == "source" and self._picture is not None:
            srcset = (d.get("data-srcset") or d.get("srcset") or "").strip()
            if srcset and not srcset.startswith("data:"):
                self._picture.append(srcset.split()[0].rstrip(","))
        elif tag == "link":
            rels = set(d.get("rel", "").lower().split())
            if rels & {"icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon"} and d.get("href"):
                self.icons.append({"rels": rels, "href": d["href"], "type": d.get("type", "").lower(),
                                   "sizes": d.get("sizes", "").lower()})
        elif tag == "meta":
            key = (d.get("property") or d.get("name") or d.get("itemprop") or "").lower()
            if key and d.get("content") and key not in self.metas:
                self.metas[key] = d["content"]
        elif tag == "base" and d.get("href") and self.base is None:
            self.base = urllib.parse.urljoin(self.page_url, d["href"])
        elif tag == "script" and "ld+json" in d.get("type", "").lower():
            self._raw, self._buf = "jsonld", []
        elif tag == "script" and not d.get("src"):
            self._raw, self._buf = "script", []
        elif tag == "title" and not self.title:
            self._raw, self._buf = "title", []
        elif tag == "style":
            self._raw, self._buf = "style", []
        if tag not in _VOID:
            self.stack.append((tag, ctx))
            self._open[tag] = self._open.get(tag, 0) + 1

    def handle_startendtag(self, tag, attrs):
        if self._svg is not None:
            self._svg_open(tag, attrs, closed=True)
            return
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self._svg is not None:
            self._svg_close(tag)
            return
        if self._raw == "jsonld" and tag == "script":
            if len(self.jsonld) < 20:
                self.jsonld.append("".join(self._buf)[:1024 * 1024])
            self._raw = None
        elif self._raw == "script" and tag == "script":
            text = "".join(self._buf)
            if "ogo" in text and len(self.scripts) < 200:
                self.scripts.append(text[:1024 * 1024])
            self._raw = None
        elif self._raw == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())[:300]
            self._raw = None
        elif self._raw == "style" and tag == "style":
            self.css += "".join(self._buf)[:max(0, MAX_PAGE_CSS - len(self.css))]
            self._raw = None
        if tag == "picture":
            self._picture = None
        # (a count of each open tag, so an end tag that closes nothing never walks the whole stack: a page of 100,000
        # open <div> and 100,000 stray </span> took hours)
        if self._open.get(tag):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    for closed, _ in self.stack[i:]:
                        self._open[closed] -= 1
                    del self.stack[i:]
                    break

    def handle_data(self, data):
        if self._svg is not None:
            self._svg_add(html.escape(data, quote=False))
            if self._svg is not None and self._svg.get("in_title"):
                self._svg["title"] += data
        elif self._raw:
            self._buf.append(data)

    def close(self):
        super().close()
        while self._svg is not None:
            self._svg_close(self._svg["stack"][0] if self._svg["stack"] else "svg")
            if self._svg is not None and not self._svg["stack"]:
                self._finish_svg()


def _title_parts(title, marks="|–—:·•-"):
    """A page title's parts ("Harvest | Time tracking"), its spaces made single first, so the split is linear (a run
    of spaces with no mark after it was matched again from each space)."""
    return re.split(" [%s] " % re.escape(marks), " ".join((title or "").split()))


def _page_names(parser, brand):
    """The company's names: the domain's word, og:site_name, the JSON-LD Organization's name, application-name, and
    the page title's parts that name the company ("Harvest | Time tracking" on getharvest.com gives Harvest, never
    the tagline). Each is read to 100 characters (each one is compared with every picture's label)."""
    names = [brand] + [n.strip()[:100] for n in (parser.metas.get("og:site_name"), _jsonld_name(parser.jsonld),
                                                 parser.metas.get("application-name")) if n and n.strip()]
    for part in _title_parts(parser.title)[:3]:
        part = part.strip()
        squashed = _squash(part)
        if not squashed or squashed in _PLAIN_WORDS:
            continue
        if any(_squash(n) in squashed or (len(squashed) >= 4 and squashed in _squash(n)) for n in names) or \
                _names(part, brand):
            names.append(part)
    return names


def _allowed_words(parser, names):
    """Words the page uses for the company itself (its names and its whole title): not a product's or another
    company's name."""
    allowed = set(_LOGO_WORDS)
    for text in names + [parser.title or ""]:
        allowed.update(_words(text))
    squashed = [_squash(n) for n in names]
    return _Allowed(allowed, squashed)


class _Allowed(set):
    """The allowed words, plus any word of four letters or more inside one of the names ('harvest' in getharvest)."""

    def __init__(self, words, squashed):
        super().__init__(words)
        self.squashed = squashed

    def __contains__(self, word):
        return set.__contains__(self, word) or (len(word) >= 4 and any(_squash(word) in s for s in self.squashed))


def _assess(pic, names, allowed):
    """Where one picture on the page stands: {tier, score, weak, logo, named, home, header}.

    tier 0: clear evidence it is not the company's: it sits in a customer or partner section, inside a link to an
    unrelated website, or is labelled as another company's logo, away from the home link (and the header). Never saved.
    tier 1: the company's, ranked by score.
    tier 2: more likely a product's or a sister company's mark (GE Vernova on ge.com, Apple Watch on apple.com), or
    another company's in the header: tried only when nothing in tier 1 passes the checks.
    weak = it qualifies only by a "logo" class or file name (logo walls are counted from these)."""
    ctx, label, file = pic["ctx"], (pic.get("label") or "").strip(), pic.get("file", "")
    home, header = ctx["home"] > 0, ctx["header"]
    text = (label + " " + file).strip()
    anc = ctx["alabel"] if ctx["alabel_near"] else ""
    # a link's label names the picture only when it names the company and nothing else ("Acme home", not
    # "Découvrir Microsoft 365" around a menu illustration on microsoft.com)
    # a file name names it only as a logo file or with nothing but plain words beside the name (acme-white.svg,
    # acme-logo-nav.png), not a product photo's (01-michepoilane_1_9kg.png on poilane.com)
    stem = file.rsplit(".", 1)[0]
    named = (_names_any(label, names) or _class_names(pic.get("cls"), names) or
             (bool(stem) and _names_any(stem, names) and (bool(_LOGO_RE.search(stem)) or not _extra_words(stem, allowed))) or
             (bool(anc) and _names_any(anc, names) and not _extra_words(anc, allowed)))
    logo = ctx["logo"] > 0 or _logo_hint(pic["hint"] + " " + file)
    out = {"tier": 1, "logo": logo, "named": named, "home": home, "header": header, "score": 0, "weak": False,
           "lower": 0}
    if not home and (ctx["wall"] or (not header and (ctx["offsite"] or _names_other(label, names, allowed)))):
        out["tier"] = 0
        return out
    if not home and not header:
        # the company's name with more words: a product or a sister company
        if any(_extra_words(t, allowed) for t in (text, anc) if t and _names_any(t, names)):
            out["tier"] = 2
    elif not home and (ctx["offsite"] or _names_other(label, names, allowed) or
                       (_names_any(label, names) and _extra_words(label, allowed))):
        out["tier"] = 2
    score = (40 if home else 0) + (40 if logo else 0) + (30 if named else 0) + (20 if header else 0)
    # an icon: its class says so, or it is drawn 16 px or smaller (the chevron in spiegel.de's shop link); a link's
    # label naming the company does not make it the logo
    size = [svg_sanitize.parse_length(v) for v in pic.get("drawn") or ()]
    tiny = len(size) == 2 and all(size) and max(size) <= 16
    if (_ICON_RE.search(pic["hint"]) or tiny) and not logo and not (named and not tiny):
        score -= 40
    out["score"] = score
    # applied to the rank, never to the floors: a logo in the footer goes after the header's, and a white version
    # after the dark one of the same logo
    out["lower"] = (15 if ctx["footer"] else 0) + (5 if _LIGHT_HINT_RE.search((pic.get("cls") or "") + " " + file) else 0)
    # between equals, the wordmark before the square mark (printful.com's printful_logo.svg before logo-icon.svg)
    named_as = ((pic.get("cls") or "") + " " + file).lower()
    shape = _aspect(pic.get("drawn"), pic.get("vb"))
    if re.search(r"wordmark|lockup|horizontal", named_as) or (shape and shape >= 2):
        out["lower"] -= 3
    elif re.search(r"(?<!word)mark|icon|symbol|glyph|favicon", named_as) or (shape and shape <= 1.3):
        out["lower"] += 3
    out["weak"] = logo and not (named or home or header)
    return out


def _aspect(drawn, view_box=None):
    """Width over height from a viewBox or from width and height attributes, else None."""
    box = svg_sanitize.parse_viewbox(view_box) if view_box else None
    if box:
        return box[2] / box[3]
    size = [svg_sanitize.parse_length(v) for v in drawn or ()]
    return size[0] / size[1] if len(size) == 2 and all(size) else None


def _own_variant(pic):
    """The company's own logo in another place or color (footer-logo, logo-white.svg, logo.3f2a1b.svg)."""
    if _own_file(pic.get("file")):
        return True
    words = (pic.get("cls") or "").split() + [pic["ctx"].get("logo_word") or ""]
    return any(_OWN_CLASS_RE.search(w) for w in words if w)


def _kind_of(url, type_attr=""):
    t = (type_attr or "").lower()
    for needle, kind in (("svg", "svg"), ("png", "png"), ("icon", "ico"), ("jpeg", "jpg"), ("jpg", "jpg"),
                         ("webp", "webp"), ("gif", "gif"), ("avif", "avif")):
        if needle in t:
            return kind
    if url.startswith("data:"):
        return _kind_of("", url[5:].split(",", 1)[0].split(";", 1)[0])
    path = urllib.parse.urlsplit(url).path.lower()
    for ext, kind in ((".svg", "svg"), (".png", "png"), (".ico", "ico"), (".jpg", "jpg"), (".jpeg", "jpg"),
                      (".webp", "webp"), (".gif", "gif"), (".avif", "avif")):
        if path.endswith(ext):
            return kind
    return None


def _icon_size(sizes):
    """The largest width in an icon's sizes ("180x180", "16x16 32x32"): at most five digits a side, read from the first
    200 characters (an unbounded digit pattern was matched again from each digit of a long run, and int() refuses a
    number of 4,300 digits)."""
    return max([int(n) for n in re.findall(r"(\d{1,5})x\d{1,5}", (sizes or "")[:200])] or [0])


def _jsonld_logos(node, depth=0):
    """(address, the node's name) of each logo named in JSON-LD (an Organization's logo, a publisher's logo, any
    node's logo)."""
    if depth > 8:
        return
    if isinstance(node, list):
        for item in node[:50]:
            yield from _jsonld_logos(item, depth + 1)
        return
    if not isinstance(node, dict):
        return
    logo = node.get("logo")
    name = node.get("name") if isinstance(node.get("name"), str) else None
    for value in (logo if isinstance(logo, list) else [logo]):
        if isinstance(value, str):
            yield value, name
        elif isinstance(value, dict):
            for k in ("url", "contentUrl", "@id"):
                if isinstance(value.get(k), str) and value[k].startswith(("http", "/", "data:image/")):
                    yield value[k], name
                    break
    for k, value in node.items():
        if k != "logo" and isinstance(value, (dict, list)):
            yield from _jsonld_logos(value, depth + 1)


# a site's own logo setting in a script: "logo", "site_logo", "logoSvg", "header_logo_url" (not partnerLogos)
_SCRIPT_LOGO_RE = re.compile(r'"((?:site|header|brand|main|nav|company|store|shop)?[_-]?logo(?:[_-]?(?:svg|url|src|'
                             r'image|img|asset|desktop|default|path))?)"\s*:\s*(\{[^{}]{0,600}\}|"(?:[^"\\]|\\.){1,262144}")',
                             re.I)


# folder names that say nothing about whose file it is
_PATH_WORDS = {"assets", "asset", "images", "image", "img", "static", "uploads", "upload", "media", "files", "file",
               "content", "dam", "cdn", "public", "dist", "build", "wp", "themes", "theme", "common", "shared",
               "resources", "icons", "brand", "branding", "logos", "global", "site", "web", "www"}


def _script_logos(scripts):
    """(key, logo address or inline SVG) that a page's scripts set as a logo, in page order."""
    out = []
    for text in scripts:
        for m in _SCRIPT_LOGO_RE.finditer(text):
            value = m.group(2)
            if value.startswith("{"):
                inner = re.search(r'"(?:url|src|asset|href|file)"\s*:\s*("(?:[^"\\]|\\.){1,4096}")', value)
                if not inner:
                    continue
                value = inner.group(1)
            try:
                value = json.loads(value)
            except ValueError:
                continue
            if not isinstance(value, str):
                continue
            value = value.strip()
            path = urllib.parse.urlsplit(value).path.lower() if not value.startswith("<") else ""
            if value.startswith("<svg") or (value.startswith(("https://", "http://", "//", "/")) and
                                            path.endswith((".svg", ".png"))):
                out.append((m.group(1), value))
            if len(out) >= 20:
                return out
    return out


def _json_or_none(text):
    try:
        return json.loads(text)
    except (ValueError, RecursionError):  # (a page's JSON nested 100,000 deep)
        return None


def _jsonld_name(blocks):
    for block in blocks:
        try:
            data = json.loads(block)
        except (ValueError, RecursionError):
            continue
        nodes = data.get("@graph", [data]) if isinstance(data, dict) else data if isinstance(data, list) else []
        for node in nodes if isinstance(nodes, list) else []:
            if isinstance(node, dict) and "Organization" in str(node.get("@type")) and isinstance(node.get("name"), str):
                return node["name"].strip()[:80] or None
    return None


def _id_map(svgs):
    """Every element with an id across the page's inline SVGs (icon sprites keep their symbols apart)."""
    ids = {}
    for cap in svgs:
        try:
            root = ET.fromstring(cap["xml"])
        except ET.ParseError:
            continue
        for el in root.iter():
            ident = el.get("id")
            if ident and ident not in ids:
                ids[ident] = el
    return ids


_REF_RE = re.compile(r"url\(\s*['\"]?#([^)'\"\s]+)")
# the elements one SVG may copy from elsewhere on the page or a sprite file (the most any SVG copies on 124 corpus
# homepages is 38; a sprite of nested groups used fifty times over is not a logo)
MAX_COPIED_ELEMENTS = 5000


def _resolve_refs(root, ids):
    """Copy into <defs> the elements this SVG uses by #id but defines elsewhere on the page, such as a <symbol> in a
    sprite; then give a sprite-only SVG its symbol's viewBox. Each target is copied once: one inside a target already
    copied is not copied again, and one around a copied target takes that copy's place. An SVG that would copy more
    than MAX_COPIED_ELEMENTS elements is refused (ValueError): a logo is not drawn from a page's whole sprite."""
    own = {el.get("id") for el in root.iter() if el.get("id")}
    defs, added, copied, copies = None, 0, 0, {}
    unread = list(root.iter())  # the elements whose references are still to be read (each element once)
    while added < 50 and unread:
        refs = set()
        for el in unread:
            for k, v in el.attrib.items():
                if svg_sanitize._split(k)[1] == "href" and v.strip().startswith("#"):
                    refs.add(v.strip()[1:])
                refs.update(_REF_RE.findall(v))
            if svg_sanitize._split(el.tag)[1] == "style" and el.text:
                refs.update(_REF_RE.findall(el.text))
        unread = []
        for ref in sorted(refs):
            if ref in own or ref not in ids:
                continue  # (defined in this SVG, inside a target already copied, or nowhere on the page)
            size, inside = 0, set()
            for e in ids[ref].iter():
                size += 1
                if e.get("id"):
                    inside.add(e.get("id"))
                if size > MAX_COPIED_ELEMENTS:  # (over the cap whatever it replaces: read no further)
                    break
            replaced = sum(copies[r][1] for r in copies if r in inside)  # (copies inside this target: it takes their place)
            if copied - replaced + size > MAX_COPIED_ELEMENTS:
                raise ValueError("the SVG uses more than %d elements from elsewhere on the page" % MAX_COPIED_ELEMENTS)
            if defs is None:
                defs = ET.Element("{%s}defs" % svg_sanitize.SVG_NS)
                root.insert(0, defs)
            for done in [r for r in copies if r in inside]:  # (a target around one copied before: that copy goes)
                defs.remove(copies[done][0])
                copied -= copies.pop(done)[1]
            el = copy.deepcopy(ids[ref])
            defs.append(el)
            copies[ref] = (el, size)
            copied += size
            own.update(inside)
            unread.extend(el.iter())
            added += 1
    # (a page's HTML parser writes viewBox as viewbox; both spellings are read here)
    if not svg_sanitize.parse_viewbox(_view_box(root)) and not (svg_sanitize.parse_length(root.get("width")) and
                                                                svg_sanitize.parse_length(root.get("height"))):
        uses = [el for el in root if svg_sanitize._split(el.tag)[1] == "use"]
        if len(uses) == 1:
            ref = (uses[0].get("href") or uses[0].get("{%s}href" % svg_sanitize.XLINK_NS) or "").strip()[1:]
            box = _view_box(ids[ref]) if ids.get(ref) is not None else None
            if svg_sanitize.parse_viewbox(box):
                root.attrib.pop("viewbox", None)
                root.set("viewBox", box)
    # a logo drawn by one <use> of a <symbol> the same size as the logo (hp.com): draw the symbol's shapes in place,
    # so tools that cannot follow a <use> to a <symbol> (ImageMagick, some design apps) still draw it
    xlink = "{%s}href" % svg_sanitize.XLINK_NS
    # (an SVG sized by width and height only has the box 0 0 width height: ford.com's 80 x 30 logo)
    size = [svg_sanitize.parse_length(root.get(k)) for k in ("width", "height")]
    own_box = "0 0 %g %g" % tuple(size) if all(size) else ""
    flattened = set()
    for i, el in enumerate(list(root)):
        # (a framework's data- attributes on the <use> change nothing it draws: tchibo.de)
        placing = {k for k in el.attrib if not k.startswith(("data-", "aria-")) and k not in ("class", "role")}
        if svg_sanitize._split(el.tag)[1] != "use" or placing - {"href", xlink}:
            continue
        ref = (el.get("href") or el.get(xlink) or "").strip()
        target = ids.get(ref[1:]) if ref.startswith("#") else None
        if target is None or svg_sanitize._split(target.tag)[1] != "symbol":
            continue
        if (_view_box(target) or "").split() == (_view_box(root) or own_box).split():
            group = ET.Element("{%s}g" % svg_sanitize.SVG_NS,
                               {k: v for k, v in target.attrib.items() if k not in ("id", "viewBox", "viewbox")})
        elif svg_sanitize.parse_viewbox(_view_box(target)):
            # a symbol with a box of its own fills the logo's box, as <use> draws it (tchibo.de: 80 x 24 in 84 x 24)
            group = ET.Element("{%s}svg" % svg_sanitize.SVG_NS,
                               {k: v for k, v in target.attrib.items() if k not in ("id", "viewbox")})
            group.set("viewBox", _view_box(target))
            group.set("width", "100%")
            group.set("height", "100%")
        else:
            continue
        group.extend(copy.deepcopy(child) for child in target)
        root.remove(el)
        root.insert(i, group)
        flattened.add(ref[1:])
    # a symbol drawn in place and used nowhere else is dropped, so its shapes and ids are not in the file twice
    used = {v.strip()[1:] for e in root.iter() for k, v in e.attrib.items()
            if svg_sanitize._split(k)[1] == "href" and v.strip().startswith("#")}
    parents = {child: parent for parent in root.iter() for child in parent}
    for e in [e for e in root.iter() if e.get("id") in flattened - used and svg_sanitize._split(e.tag)[1] == "symbol"]:
        parents[e].remove(e)
    for e in [e for e in root.iter() if svg_sanitize._split(e.tag)[1] == "defs" and len(e) == 0]:
        parents[e].remove(e)
    # <use href> is SVG 2; tools that read only SVG 1.1 (ImageMagick, older design apps) need xlink:href as well
    for el in root.iter():
        if svg_sanitize._split(el.tag)[1] == "use" and (el.get("href") or "").strip().startswith("#") and \
                not el.get(xlink):
            el.set(xlink, el.get("href").strip())
    return root


def _view_box(el):
    return el.get("viewBox") or el.get("viewbox")


def homepage_urls(host):
    """https://<host>/ then https://www.<host>/; in test mode the test server's page (PROOFSCENE_TEST_SITE)."""
    test_site = os.environ.get("PROOFSCENE_TEST_SITE", "").strip()
    if test_site:
        if _test_flag() and _local_http(test_site):
            return [test_site]
        _warn_once("site", "PROOFSCENE_TEST_SITE is ignored (it is used only for a local test server with "
                           "PROOFSCENE_TEST_SERVER=1).")
    return ["https://%s/" % host] + ([] if host.startswith("www.") else ["https://www.%s/" % host])


_TAG_END_BYTES_RE = re.compile(rb"[<>]")


def _meta_charset(head):
    """The charset a <meta> tag in the page's first bytes names. Each tag is read only to its own end (the next < or
    >), so a run of unclosed '<meta' costs one pass, not one pass per tag."""
    low, start = head.lower(), 0
    while True:
        start = low.find(b"<meta", start)
        if start < 0:
            return None
        stop = _TAG_END_BYTES_RE.search(low, start + 1)
        end = stop.start() if stop else len(low)
        m = re.search(rb"charset\s*=\s*[\"']?([a-z0-9_-]+)", low[start:end])
        if m:
            return m.group(1).decode("ascii")
        start = end


def _decode_page(data, charset):
    if not charset:
        charset = _meta_charset(data[:4096]) or "utf-8"
    try:
        return data.decode(charset, errors="replace")
    except LookupError:
        return data.decode("utf-8", errors="replace")


# a custom property is read from the start of its name only, and a name or a fallback is matched one way only: a
# pattern that could start inside a run of dashes, or split spaces between a fallback and its ")", would try every
# way before failing (quadratic or worse in a page's own CSS)
_CSS_VAR_RE = re.compile(r"(?<![\w-])(--[\w-]{1,200})\s*:\s*([^;{}]+)")
_VAR_RE = re.compile(r"var\(\s*(--[\w-]{1,200})\s*(?:,([^()]*(?:\([^()]*\))?))?\)")
_COLOR_VALUE_RE = re.compile(r"^(?:#[0-9a-f]{3,8}|(?:rgb|rgba|hsl|hsla)\([\d\s.,%/+-]+\)|[a-z]+)$", re.I)
_PAINT_ATTRS = ("fill", "stroke", "stop-color", "color", "flood-color", "lighting-color", "style")
MAX_VAR_SUBSTITUTIONS = 2000   # variables resolved and fallbacks read for one SVG; past that, currentColor


def _css_vars(css):
    """The page's CSS custom properties that hold a color (--brand: #635bff), the first value of each."""
    out = {}
    for name, value in _CSS_VAR_RE.findall(css or ""):
        out.setdefault(name, value.strip())
    return out


def _fix_paint(root, css_vars):
    """Colors a logo takes from the page: var(--x) becomes the page's own value of --x (a color only), else its
    fallback, else currentColor; an SVG that paints nothing on its own (fill="none" on the root, the color in the
    page's CSS: miro.com) is drawn in currentColor. Returns how many different variables the page does not define."""
    missing, resolved, budget = set(), {}, [MAX_VAR_SUBSTITUTIONS]

    def value_of(name, depth):
        # each variable is resolved once (a page can chain variables that each hold many copies of the next)
        if name not in resolved:
            resolved[name] = None  # (and a variable that names itself resolves to nothing)
            known = css_vars.get(name)
            budget[0] -= 1
            if known is not None and depth < 5 and budget[0] >= 0:
                value = sub(known, depth + 1).strip()
                resolved[name] = value if _COLOR_VALUE_RE.match(value) else None
        return resolved[name]

    def sub(value, depth=0):
        def one(m):
            known = value_of(m.group(1), depth)
            if known:
                return known
            if m.group(2) and m.group(2).strip():
                budget[0] -= 1
                fallback = sub(m.group(2), depth + 1).strip() if budget[0] >= 0 else ""
                if _COLOR_VALUE_RE.match(fallback):
                    return fallback
            missing.add(m.group(1))
            return "currentColor"
        return _VAR_RE.sub(one, value)

    for el in root.iter():
        for k in _PAINT_ATTRS:
            v = el.get(k)
            if v and "var(" in v:
                el.set(k, sub(v))
        if svg_sanitize._split(el.tag)[1] == "style" and el.text and "var(" in el.text:
            el.text = sub(el.text)
    if _paints(root) == []:
        _paint_unpainted(root)
    return len(missing)


_KEEP_OUT = {"clippath", "mask", "pattern", "lineargradient", "radialgradient", "filter", "marker", "style", "title",
             "desc", "metadata"}


def _paint_unpainted(root):
    """In an SVG that paints nothing on its own (fill="none" above every shape, the color in the page's CSS: miro.com),
    each shape without a fill or stroke of its own is drawn in currentColor, so the file shows the logo."""
    rules = _style_rules(root)

    def own(el, prop):
        if el.get(prop) is not None or prop in (el.get("style") or ""):
            return True
        styled = [rules.get("." + n, {}) for n in svg_sanitize.class_tokens(el.get("class"))]
        return any(prop in r for r in styled + [rules.get("#" + (el.get("id") or ""), {})])

    def walk(el, fill_none, stroked):
        name = svg_sanitize._split(el.tag)[1].lower()
        if name in _KEEP_OUT:
            return
        if own(el, "fill"):
            fill_none = (el.get("fill") or "").strip().lower() == "none"
        if own(el, "stroke"):
            stroked = (el.get("stroke") or "none").strip().lower() != "none"
        if name in _SHAPES - {"use", "image"} and fill_none and not stroked and not own(el, "fill"):
            el.set("fill", "currentColor")
        for child in el:
            walk(child, fill_none, stroked)

    walk(root, False, False)


def _read_page(text, page_url, brand, deadline=None):
    """(parser, a problem or None): the page read a piece at a time until the deadline (what was read is used)."""
    parser = _PageParser(page_url, brand)
    problem = None
    try:
        for at in range(0, len(text), 65536):
            if deadline is not None and time.monotonic() > deadline:
                problem = "the time limit was reached while reading the page; the part read was used"
                break
            parser.feed(text[at:at + 65536])
        parser.close()
    except Exception as e:  # a broken page is a page without candidates, never a crash
        problem = "the page could not be read fully (%s)" % e
    return parser, problem


def page_candidates(parser, page_url, brand, deadline=None):
    """(candidates best first, last-resort candidates) from a parsed homepage."""
    base = parser.base if parser.base and parser.base.startswith(("http://", "https://")) else page_url
    found, spare = [], []

    def add(found_in, url, score, kind=None, inline=None, width=None, into=None, sprite=None, evidence=None):
        if inline is None and sprite is None:
            url = (url or "").strip()
            if not url or url.startswith(("javascript:", "#", "about:", "blob:")):
                return
            if not url.startswith("data:"):
                url = urllib.parse.urljoin(base, url)
            kind = kind or _kind_of(url)
        cand = {"found_in": found_in, "url": url, "kind": kind, "score": score, "inline": inline,
                "order": len(found) + len(spare)}
        if url.startswith("data:"):
            cand["data_url"], cand["url"] = url, "data:"
        if width:
            cand["width"] = width
        if sprite:
            cand["sprite"] = sprite
        if evidence is not None:
            cand["evidence"] = evidence
        (found if into is None else into).append(cand)

    names = _page_names(parser, brand)
    # a product page on a parent company's site (segment.com opens twilio.com/en-us/segment, kadencewp.com opens
    # liquidweb.com/software/kadence/): the home link, the site's name, its icons, structured data and header logo
    # there are the parent's, and only pictures named for the company count. A redirect to another site's own
    # homepage (a new name: printdeal.nl opens drukwerkdeal.nl/) is read as usual
    parts = urllib.parse.urlsplit(page_url)
    word = _squash(brand)
    needle = word[:7]
    foreign = bool(parts.hostname) and not _is_ip(parts.hostname) and len(word) >= 4 and \
        _squash(brand_word(parts.hostname)) != word and needle in _squash(parts.path)
    if foreign:
        parser.svgs = [dict(cap, ctx=dict(cap["ctx"], home=0, home_id=0)) for cap in parser.svgs]
        parser.imgs = [dict(img, ctx=dict(img["ctx"], home=0, home_id=0)) for img in parser.imgs]
    allowed = _allowed_words(parser, names)
    ids, css_vars = None, None
    # in page order (a header <img> before the SVGs further down): the first 50 always, the rest until the deadline
    # (each list's weighed pictures are the first of that list)
    svgs, imgs = [], []
    order = sorted([(pic.get("seq", 0), 0, pic) for pic in parser.svgs] + [(pic.get("seq", 0), 1, pic)
                                                                           for pic in parser.imgs], key=lambda t: t[:2])
    for n, (_, inline, pic) in enumerate(order):
        if deadline is not None and n and not n % 50 and time.monotonic() > deadline:
            break
        if inline == 0:
            svgs.append(_assess(dict(pic, file=""), names, allowed))
        else:
            imgs.append(_assess(pic, names, allowed))
    if foreign:
        own = [n for n in names if needle in _squash(n)]
        for pics, assessed in ((parser.svgs, svgs), (parser.imgs, imgs)):
            for k, pic in enumerate(pics[:len(assessed)]):
                if not _assess(dict(pic, file=pic.get("file", "")), own, allowed)["named"]:
                    assessed[k] = dict(assessed[k], tier=0)
        names = own
        parser.icons, parser.metas, parser.scripts = [], {}, []
        parser.jsonld = [b for b in parser.jsonld
                         if any(_names_any(n or "", names) for _, n in _jsonld_logos(_json_or_none(b)))]
    # pictures close to the best one (the menu, search and cart icons beside a header logo, a badge or a customer's
    # logo far below it are not)
    top = max([a["score"] for a in svgs + imgs if a["tier"] == 1] or [0])
    floor = max(40, top - 30)
    # an SVG in the header or the home link that is named for the company or marked as its logo outranks one picked
    # there only for where it sits (airbnb.com's header also holds an arrow in a second home link); an unlabelled
    # SVG in the same home link is the other half of the logo (a mark beside a wordmark)
    strong = [(pic, a) for pic, a in list(zip(parser.svgs, svgs)) + list(zip(parser.imgs, imgs))
              if a["tier"] == 1 and (a["logo"] or a["named"]) and (a["home"] or a["header"])]
    strong_links = {pic["ctx"]["home_id"] for pic, _ in strong}

    def half(pic):
        return pic["ctx"]["home_id"] in strong_links - {0} and not _ICON_RE.search(pic["hint"])

    # below that floor a picture stays when it is both marked as a logo and named for the company, when it is the
    # company's own logo in another place (footer-logo, mobile-logo), or the other half of the header logo
    def kept(a, own):
        # (own() is asked only for a picture below the floor that is not both a logo and named)
        return a["tier"] and (a["score"] >= floor or (a["score"] >= 40 and ((a["logo"] and a["named"]) or own())))

    picked = [i for i, (cap, a) in enumerate(zip(parser.svgs, svgs))
              if kept(a, lambda cap=cap: half(cap) or _own_variant(dict(cap, file="")))]
    taken = [(img, a) for img, a in zip(parser.imgs, imgs) if kept(a, lambda img=img: _own_variant(img))]
    if strong:
        # (shopify.com's header logo is a picture, and its header holds arrows in a second home link)
        picked = [i for i in picked if svgs[i]["logo"] or svgs[i]["named"] or half(parser.svgs[i])]
        taken = [(img, a) for img, a in taken if a["logo"] or a["named"] or half(img)]
    # three or more different pictures that each qualify only by a "logo" class are a wall of other companies'
    # logos (figma.com's customer marquee); the company's own variants (footer-logo, logo-dark.svg) never count
    wall_svgs = {i for i in picked if svgs[i]["weak"] and not _own_variant(dict(parser.svgs[i], file=""))}
    wall_imgs = {img["src"] for img, a in taken if a["weak"] and not _own_variant(img)}
    walled = {hashlib.sha256(parser.svgs[i]["xml"].encode("utf-8")).hexdigest() for i in wall_svgs} | wall_imgs
    if len(walled) >= WALL_SIZE:
        picked = [i for i in picked if i not in wall_svgs]
        taken = [(img, a) for img, a in taken if img["src"] not in wall_imgs]
    else:
        # one or two such pictures (an award in the footer on samsung.com, a badge) are tried only when nothing
        # better passes the checks
        for i in wall_svgs:
            svgs[i] = dict(svgs[i], tier=2)
        taken = [(img, dict(a, tier=2) if img["src"] in wall_imgs else a) for img, a in taken]
    for n, i in enumerate(picked):
        if n and deadline is not None and time.monotonic() > deadline:
            break  # (the first SVG chosen is always drawn, the others while there is time, checked before each one)
        cap, a = parser.svgs[i], svgs[i]
        url = "%s#inline-svg-%d" % (page_url.split("#")[0], i + 1)
        try:
            root = ET.fromstring(cap["xml"])
            ext = cap.get("ext_use")
            if ext and not any(svg_sanitize._split(el.tag)[1] in _SHAPES - {"use"} for el in root.iter()):
                # drawn only by a symbol in another file: read from that file before the checks (_load_sprites)
                add("inline-svg", url, 100 + a["score"] - a["lower"], kind="svg", into=None if a["tier"] == 1 else spare,
                    sprite=(urllib.parse.urljoin(base, ext), cap["xml"]), evidence=a["logo"] or a["named"])
                continue
            if ids is None:
                ids, css_vars = _id_map(parser.svgs), _css_vars(parser.css)
            root = _resolve_refs(root, ids)
            unknown = _fix_paint(root, css_vars)
            inline = svg_sanitize.serialize(root).encode("utf-8")
        except Exception:  # one broken SVG on the page never stops the others
            continue
        # colors from two or more variables the page defines elsewhere (yle.fi): the drawing is not the logo's
        tier = a["tier"] if unknown < 2 else 2
        add("inline-svg", url, 100 + a["score"] - a["lower"], kind="svg", inline=inline,
            into=None if tier == 1 else spare, evidence=a["logo"] or a["named"])
    for img, a in taken:
        kind = _kind_of(img["src"])
        add("header-img", img["src"], 90 + a["score"] - a["lower"] + (10 if kind == "svg" else 0) - img["order"] * 0.01,
            kind=kind, into=None if a["tier"] == 1 else spare, evidence=a["logo"] or a["named"])
    for block in parser.jsonld:
        try:
            data = json.loads(block)
        except (ValueError, RecursionError):  # (JSON nested deeper than Python reads: no logo there)
            continue
        for url, name in list(_jsonld_logos(data))[:5]:
            # the logo of a node with another name (intercom.com's Fin) is not the company's
            other = (name and not _names_any(name, names)) or _file_names_other(url, names, allowed)
            add("jsonld", url, 120, into=spare if other else None)
    settings = _script_logos(parser.scripts)
    for key, value in settings[:2]:
        # the site's own logo setting in the page's scripts (magnoliabakery.com's logo_svg, printed.com's
        # site_logos.logo.asset): the logo of a page drawn by JavaScript. A key set to several logos is a list
        # (kering.com's brandLogo, notion.com's customers' logoImage); a bare "logo" key is what such lists use
        # too, so its file must carry the company's name; a file in another company's folder is theirs
        # (printed.com's trustpilot/logo.png)
        if len({v for k, v in settings if k == key}) > 1:
            continue
        folders = urllib.parse.unquote(urllib.parse.urlsplit(value).path).split("/")[-2:] if value[:1] != "<" else []
        stem = " ".join(folders).rsplit(".", 1)[0]
        if key.lower() == "logo" and not _names_any(stem, names):
            continue
        if _names_other(stem, names, _Allowed(set(allowed) | _PATH_WORDS, allowed.squashed)):
            continue
        if value.lstrip().startswith("<svg"):
            # read the way the page's own SVGs are read, then cleaned like them
            sub = _PageParser(page_url, "")
            try:
                sub.feed(value)
                sub.close()
                root = _resolve_refs(ET.fromstring(sub.svgs[0]["xml"]), {})
                _fix_paint(root, _css_vars(parser.css))
                inline = svg_sanitize.serialize(root).encode("utf-8")
            except Exception:  # a broken setting is skipped, never a crash
                continue
            add("script", "%s#script-svg" % page_url.split("#")[0], 105, kind="svg", inline=inline)
        elif not _file_names_other(value, names, allowed):
            add("script", value, 105)
    for key in ("og:logo", "logo"):
        if parser.metas.get(key):
            # (themeisle.com's og:logo is a web agency's VertiStudio_logo1.png)
            add("og-logo", parser.metas[key], 115,
                into=spare if _file_names_other(parser.metas[key], names, allowed) else None)
    # the two largest of each kind of icon (otto.de lists twelve sizes of one opaque app icon, which used up the
    # downloads before its SVG favicon was reached)
    groups = {}
    for icon in parser.icons:
        kind = _kind_of(icon["href"], icon["type"])
        size = _icon_size(icon["sizes"])
        group = "mask" if "mask-icon" in icon["rels"] else "apple" if "icon" not in icon["rels"] else kind
        groups.setdefault(group, []).append((size, icon))
    largest = {id(icon) for group in groups.values()
               for _, icon in sorted(group, key=lambda g: -g[0])[:2]}
    for icon in parser.icons:
        if id(icon) not in largest:
            continue
        rels, kind = icon["rels"], _kind_of(icon["href"], icon["type"])
        size = _icon_size(icon["sizes"])
        if "mask-icon" in rels:
            add("mask-icon", icon["href"], 80, kind=kind or "svg")
        elif rels & {"apple-touch-icon", "apple-touch-icon-precomposed"}:
            add("apple-touch-icon", icon["href"], 60 + min(size, 512) / 100.0, kind=kind or "png", width=size or None)
        else:
            add("icon", icon["href"], (85 if kind == "svg" else 50) + min(size, 512) / 100.0, kind=kind, width=size or None)
    # the same logo as SVG and PNG (logo.svg beside logo.png): the SVG goes first
    stems = {}
    for cand in found:
        if cand["inline"] is None and cand["url"] != "data:":
            stem = re.sub(r"\.(svg|png)$", "", urllib.parse.urlsplit(cand["url"]).path.lower())
            stems.setdefault(stem, []).append(cand)
    for group in stems.values():
        if {"svg", "png"} <= {c["kind"] for c in group}:
            top_png = max(c["score"] for c in group if c["kind"] == "png")
            for cand in group:
                if cand["kind"] == "svg":
                    cand["score"] = max(cand["score"], top_png + 0.001)
    seen = set()

    def ranked(cands, first_id):
        out = []
        for cand in sorted(cands, key=lambda c: (-c["score"], c["order"])):
            # (past the deadline an inline SVG is told apart by its bytes, not by what it draws)
            ident = cand.get("data_url") or (cand["url"] if cand["inline"] is None else
                                             hashlib.sha256(cand["inline"]).hexdigest()
                                             if deadline is not None and time.monotonic() > deadline else
                                             _drawing_key(cand["inline"], "svg"))
            if ident in seen:
                continue
            seen.add(ident)
            cand["id"] = "s%d" % (first_id + len(out))
            out.append(cand)
        return out

    best = ranked(found, 1)
    fallback = ranked(spare, len(best) + 1)
    if parser.metas.get("og:image"):
        url = urllib.parse.urljoin(base, parser.metas["og:image"].strip())
        if url not in seen and "logo" in urllib.parse.urlsplit(url).path.lower():
            fallback.append({"id": "s%d" % (len(best) + len(fallback) + 1), "found_in": "og-image", "url": url,
                             "kind": _kind_of(url), "score": 0, "inline": None})
    return best, fallback


def _load_sprites(cands, args, budget):
    """An inline SVG drawn by <use href="/icons.svg#logo"> (tchibo.de, onlineprinters.de) gets that symbol from the
    file: one download per file, at most three files, the file cleaned before it is read. A candidate whose symbol
    is not found is left out."""
    files, out = {}, []
    for cand in cands:
        sprite = cand.pop("sprite", None)
        if sprite is None:
            out.append(cand)
            continue
        url, xml = sprite
        address, _, frag = url.partition("#")
        if address not in files:
            files[address] = None
            if len(files) <= 3:
                try:
                    if budget.left_to_download() <= 0:
                        raise FetchError("the time limit (--time-limit) was reached")
                    budget.take_download()
                    _, data = download(address, min(args.timeout, max(0.5, budget.left_to_download())),
                                       budget.download_deadline)
                    clean, _ = clean_svg(data, budget.deadline)  # (past the deadline: None, an unread sprite)
                    files[address] = ET.fromstring(clean) if clean else None
                except (FetchError, ET.ParseError, ValueError):
                    pass
        sheet = files[address]
        if sheet is None or not frag:
            continue
        ids = {el.get("id"): el for el in sheet.iter() if el.get("id")}
        # (the clean file's ids carry its scope: #logo is logo-ps-<hash> there, svg_sanitize.scoped_id)
        frag = svg_sanitize.scoped_id(sheet, frag)
        if frag not in ids:
            continue
        try:
            root = ET.fromstring(xml)
            for el in root.iter():
                if svg_sanitize._split(el.tag)[1] == "use":
                    for k in ("href", "{%s}href" % svg_sanitize.XLINK_NS, "xlink:href"):
                        el.attrib.pop(k, None)
                    el.set("href", "#" + frag)
            target = ids[frag]
            # the sprite's own style sheets outside the symbol styled it there (Illustrator's .st0 at the file's top):
            # they come along with it
            inside = set(target.iter())
            styles = [] if target is sheet else [el for el in sheet.iter() if el not in inside and el.text
                                                 and svg_sanitize._split(el.tag)[1] == "style"]
            if target is sheet:
                # the whole file is the logo: it is drawn as a symbol of the same box
                target = ET.Element("{%s}symbol" % svg_sanitize.SVG_NS, {k: v for k, v in sheet.attrib.items()
                                                                          if k in ("viewBox", "viewbox")})
                target.set("id", frag)
                target.extend(copy.deepcopy(list(sheet)))
                ids = dict(ids, **{frag: target})
                if not svg_sanitize.parse_viewbox(_view_box(root)) and _view_box(target):
                    root.set("viewBox", _view_box(target))
            # (the style sheets go in first, so what they use by #id, such as a gradient, is copied too)
            for at, style in enumerate(styles):
                root.insert(at, copy.deepcopy(style))
            root = _resolve_refs(root, ids)
            _fix_paint(root, {})
            cand["inline"] = svg_sanitize.serialize(root).encode("utf-8")
        except Exception:  # a sprite that cannot be read is left out, never a crash
            continue
        out.append(cand)
    return out


_WRAPPERS = {"svg", "g", "symbol", "a", "switch"}
_BOX_ATTRS = {"viewBox", "viewbox", "width", "height", "x", "y", "preserveAspectRatio"}


def _drawing_key(data, ext):
    """What a file shows, without what does not change it (ids, classes, labels, data- and aria- attributes, titles,
    how its shapes are grouped, the margin around the box they are cut to; a PNG's chunks other than its pixels), so
    the same logo met twice (nos.nl's header and footer, ford.com's oval drawn in place and as a nested <svg> in a
    larger box) is saved once. The box each shape is cut to counts: an icon cut from a lockup is another picture."""
    try:
        if ext == "svg":
            root = ET.fromstring(data)
            names = {}
            for el in root.iter():
                if el.get("id"):
                    names.setdefault(el.get("id"), "i%d" % len(names))
            styled = any(svg_sanitize._split(el.tag)[1] == "style" for el in root.iter())
            dropped = {"id", "role", "focusable", "tabindex", "lang", "version"} | (set() if styled else {"class"})

            def norm(value):
                # (an id is named by its place first, as written, scope and all; then the style scope, a hash of the
                # whole file with its ids and titles, which is not what it shows)
                value = re.sub(r"#([\w.:-]+)", lambda m: "#" + names.get(m.group(1), m.group(1)), value)
                return svg_sanitize._SCOPE_TOKEN_RE.sub("ps-scope", value)

            def attrs(el):
                return tuple(sorted((svg_sanitize._split(k)[1], norm(v)) for k, v in el.attrib.items()
                                    if svg_sanitize._split(k)[1] not in dropped
                                    and not svg_sanitize._split(k)[1].startswith(("data-", "aria-"))))

            def cut(el, box):
                # the area an <svg> or <symbol> shows, in the units of what it holds: its viewBox (the root's width and
                # height without one); a group shows what its parent shows
                view = svg_sanitize.parse_viewbox(_view_box(el)) if svg_sanitize._split(el.tag)[1] in ("svg", "symbol") \
                    else None
                if view is None and el is root:
                    size = [svg_sanitize.parse_length(el.get(k)) for k in ("width", "height")]
                    view = (0, 0, size[0], size[1]) if all(size) else None
                return tuple("%g" % v for v in view) if view else box

            def walk(el, inherited, box, out):
                # a shape with what its groups give it (paint, transforms) and the box it is cut to, not the groups
                tag = svg_sanitize._split(el.tag)[1]
                if tag in ("title", "desc", "metadata"):
                    return
                box = cut(el, box)
                if tag in _WRAPPERS:
                    own = tuple(a for a in attrs(el) if a[0] not in _BOX_ATTRS)
                    for child in el:
                        walk(child, inherited + own, box, out)
                    return
                text = norm((el.text or "").strip()) if tag in ("text", "tspan", "style", "textPath") else ""
                out.append((tag, attrs(el), inherited, box, text, [walk_all(c, box) for c in el]))

            def walk_all(el, box=None):
                out = []
                walk(el, (), box, out)
                return out

            return "svg:" + hashlib.sha256(repr(walk_all(root)).encode("utf-8")).hexdigest()
        if ext == "png":
            info = png_info(data)
            if info.get("raw") is not None:
                shape = repr([info.get(k) for k in ("width", "height", "color_type", "bit_depth", "interlace", "trns",
                                                    "plte")])
                return "png:" + hashlib.sha256(shape.encode("ascii") + info["raw"]).hexdigest()
    except Exception:  # what cannot be read is compared byte for byte
        pass
    return hashlib.sha256(data).hexdigest()


def _dark_first(got, prefer=None):
    """The files in their order, except that a version drawn for dark backgrounds (white) goes after a dark one of the
    logo found on the page or in its structured data (slack.com's black nav wordmark, wellsfargo.com's red logo), not
    after a favicon, in the same format when one is preferred."""
    out = list(got)

    def light(entry):
        return bool(entry[3].get("light"))

    def comparable(entry, score):
        cand = entry[0]
        if cand.get("found_in") in ("inline-svg", "header-img"):
            return bool(cand.get("evidence"))
        return cand.get("found_in") in ("jsonld", "og-logo") or (cand.get("score") or 0) >= score - 30

    i = 0
    while i < len(out):
        if light(out[i]):
            score = out[i][0].get("score") or 0
            later = [k for k in range(i + 1, len(out)) if not light(out[k]) and comparable(out[k], score)
                     and (prefer is None or out[k][1] == out[i][1])]
            if later:
                out.insert(later[0], out.pop(i))
                continue
        i += 1
    return out


def site_name(parser, brand):
    name = (parser.metas.get("og:site_name") or "").strip() or _jsonld_name(parser.jsonld) or \
        (parser.metas.get("application-name") or "").strip()
    if not name and parser.title:
        parts = [p.strip() for p in _title_parts(parser.title, "|\u2013\u2014:-") if p.strip()]
        name = next((p for p in parts if brand and _squash(brand) in _squash(p)), "")
    return (name or brand.replace("-", " ").title())[:80]


def from_site(host, args, budget):
    """Returns (result, passed files, exit code). Reads the homepage itself: no key, no Proofscene request."""
    brand = brand_word(host)
    result = {"site": host, "name": None, "via": "local", "files": [], "candidates": [], "skipped": [],
              "link": finder_link(host)}
    page, problems = None, []
    for url in homepage_urls(host):
        try:
            page = get_url(url, args.timeout, budget.deadline, MAX_PAGE_BYTES,
                         "text/html,application/xhtml+xml;q=0.9,*/*;q=0.5", allow_truncate=True)
            if "html" not in page[1] and not page[3].lstrip()[:1] == b"<":
                problems.append("%s: not a web page (%s)" % (url, page[1] or "no type"))
                page = None
                continue
            break
        except FetchError as e:
            problems.append("%s: %s" % (url, e))
    if page is None:
        result.update({"error": "no_key", "message": MESSAGES["no_key"], "page_problems": problems})
        return result, [], EXIT_NO_KEY
    final_url, _, charset, data = page
    # reading the page and choosing among its pictures each have 30% of the time left, counted from when each starts
    # (a read that uses up its share leaves the choosing its own), so the files can be fetched in the rest
    share = 0.3 * max(0.0, budget.left())
    parser, problem = _read_page(_decode_page(data, charset), final_url, brand, time.monotonic() + share)
    if problem:
        problems.append(problem)
    best, fallback = page_candidates(parser, final_url, brand, deadline=time.monotonic() + share)
    result["name"] = site_name(parser, brand)
    result["page"] = final_url

    def listed(cands):
        return [{k: c[k] for k in ("id", "found_in", "kind", "url", "width") if c.get(k)} for c in cands]

    best = _load_sprites(best, args, budget)
    result["candidates"] = listed(best + [c for c in fallback if c["found_in"] == "og-image"])
    # two more files than asked, so a dark version found after a white one can still go first
    room = argparse.Namespace(**dict(vars(args), max=args.max + 2))
    got, skipped = collect(order_candidates(best, args.prefer), room, budget)
    if not got and fallback:
        fallback = _load_sprites(fallback, args, budget)
        result["candidates"] = listed(best + fallback)
        more, skipped_more = collect(order_candidates(fallback, args.prefer), room, budget)
        got, skipped = more, skipped + skipped_more
    got = _dark_first(got, args.prefer)[:args.max]
    result["skipped"] = skipped
    if problems:
        result["page_problems"] = problems
    if not got:
        result.update({"error": "no_key", "message": MESSAGES["no_key"]})
        return result, [], EXIT_NO_KEY
    result["message"] = MESSAGES["saved_local"]
    return result, got, EXIT_OK


# ---------------------------------------------------------------- writing the files

def safe_stem(host):
    return re.sub(r"[^a-z0-9.-]", "-", host.lower())


def write_new(path, data, force):
    """Write through a temporary file in the same folder and move it into place in one step. Without force, an
    existing file is never replaced (the name is claimed first; FileExistsError when it is taken)."""
    folder = os.path.dirname(path) or "."
    fd, tmp = tempfile.mkstemp(prefix=".find-logo-", suffix=".part", dir=folder)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)
        if not force:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o666))
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _exists_answer(host, paths, out):
    return {"error": "files_exist", "site": host, "existing": [p.replace(os.sep, "/") for p in paths],
            "message": "These files are already in %s: %s. Nothing was written. Run again with --force to replace "
                       "them, or choose another --out folder." % (out, ", ".join(os.path.basename(p) for p in paths)),
            "link": finder_link(host)}


def save(result, got, args, host, manifest):
    """Write the passed files and the manifest, or nothing when one of them exists (without --force)."""
    stem = safe_stem(host)
    planned = []
    for n, (cand, ext, clean, checks, origin) in enumerate(got[:args.max]):
        name = "%s.%s" % (stem, ext) if n == 0 else "%s-%d.%s" % (stem, n + 1, ext)
        planned.append((os.path.join(args.out, name), cand, ext, clean, checks, origin))
    if not args.force:
        taken = [p for p in [x[0] for x in planned] + [manifest] if os.path.lexists(p)]
        if taken:
            return emit(_exists_answer(host, taken, args.out), EXIT_EXISTS)
    os.makedirs(args.out, exist_ok=True)
    local = result.get("via") == "local"
    try:
        for path, cand, ext, clean, checks, origin in planned:
            write_new(path, clean, args.force)
            entry = {"path": path.replace(os.sep, "/"), "format": ext, "kind": cand.get("kind")}
            if local:
                entry.update({"source": "site", "via": "local", "found_in": cand.get("found_in"),
                              "url": cand.get("url") if cand.get("inline") is None else "inline"})
            else:
                entry.update({"source": cand.get("source"), "via": "api"})
            entry.update({"light": bool(cand.get("light")) or bool(checks.get("light")),
                          "alpha": bool(cand.get("alpha")) or bool(checks.get("png_alpha")),
                          "width": cand.get("width") or checks.get("width"),
                          "height": cand.get("height") or checks.get("height"),
                          "from": origin, "checks": checks})
            result["files"].append(entry)
        # (the key, and anything shaped like a Proofscene key, is never written, even when the answer carries it)
        manifest_bytes = (json.dumps(redact(result), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        write_new(manifest, manifest_bytes, args.force)
    except FileExistsError as e:
        return emit(_exists_answer(host, [e.filename or manifest], args.out), EXIT_EXISTS)
    result["manifest"] = manifest.replace(os.sep, "/")
    result["folder"] = os.path.abspath(args.out).replace(os.sep, "/")  # where the files went, in full
    return emit(result, EXIT_OK)


def emit(obj, code):
    # (ASCII JSON, so any console code page prints it; never the key, nor anything shaped like a Proofscene key)
    sys.stdout.write(json.dumps(redact(obj), indent=2, ensure_ascii=True) + "\n")
    return code


def _positive(limit):
    def parse(text):
        try:
            value = float(text)
        except ValueError:
            raise argparse.ArgumentTypeError("must be a number of seconds")
        if not math.isfinite(value) or value <= 0 or value > limit:
            raise argparse.ArgumentTypeError("must be a number above 0 and at most %d" % limit)
        return value
    return parse


def main(argv=None):
    p = argparse.ArgumentParser(
        prog="find_logo.py",
        description="Find a company's official logo from its website and save it as a checked SVG or transparent PNG "
                    "(with a Proofscene API key through the Proofscene logo finder, without one from the homepage).",
        epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--site", required=True, help="the company's website or host, for example stripe.com")
    p.add_argument("--out", default="public/logos", help="folder to write the files into (default: public/logos)")
    p.add_argument("--prefer", choices=["svg", "png"], help="move this format ahead of the others")
    p.add_argument("--max", type=int, default=3, help="how many files to save (1 to 10, default 3)")
    p.add_argument("--force", action="store_true", help="replace logo files and the manifest already in --out")
    p.add_argument("--timeout", type=_positive(300), default=30.0, help="seconds to wait for each request (default 30)")
    p.add_argument("--time-limit", type=_positive(600), default=90.0,
                   help="seconds for the whole run, every request included (default 90)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    args = p.parse_args(argv)
    args.max = max(1, min(10, args.max))

    try:
        host = normalize_site(args.site)
    except SiteError as e:
        out = {"error": e.code, "message": str(e)}
        if e.suggestion:
            out["suggestion"] = e.suggestion
        return emit(out, EXIT_BAD_SITE)

    manifest = os.path.join(args.out, "%s.logo.json" % safe_stem(host))
    if not args.force and os.path.lexists(manifest):
        # checked before any request, so no lookup is spent on a folder that already has this logo
        return emit(_exists_answer(host, [manifest], args.out), EXIT_EXISTS)

    budget = Budget(args.time_limit)
    key = use_key(load_key())
    if key and not KEY_RE.match(key):
        return emit({"error": "bad_key_format", "site": host, "message": "The key in PROOFSCENE_API_KEY has spaces, line "
                     "breaks or other characters an API key never has. Copy it again from Settings > API keys, on one "
                     "line.", "link": finder_link(host)}, EXIT_AUTH)
    result, got, code = from_api(host, key, args, budget) if key else from_site(host, args, budget)
    if not got:
        return emit(result, code)
    return save(result, got, args, host, manifest)


if __name__ == "__main__":
    sys.exit(main())
