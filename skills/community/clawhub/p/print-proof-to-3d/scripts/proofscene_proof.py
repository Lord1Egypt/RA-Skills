#!/usr/bin/env python3
"""Turn a print proof PDF into an interactive 3D proof link with the Proofscene API.

Commands:
  me        check the key: the workspace, its link address and plan
  send      send a proof PDF (--file) or its address (--url); with --publish, wait for the reading and publish the link
  wait      follow a sent proof until it is read (queued, running, syncing -> ready or error)
  publish   publish a read proof on a new or reserved link, with an optional title, client name and password
  reserve   reserve a link before the proof exists (order systems: a retry with the same --slug, title, client name
            and product type reuses its link; a link with a password once it is live, when the retry gives its title
            and client name, and the password given, if any, opens it)
  get       read one link by its id (prf_...) or its link code
  list      list the workspace's links, newest first

Reads the API key from PROOFSCENE_API_KEY (the environment, else a `.env` file in the current folder) and sends it
only to proofscene.com. Never prints or writes the key, nor anything shaped like a Proofscene key.
Takes the link's password from --password, or from PROOFSCENE_LINK_PASSWORD with --password-from-env (the variable is
read only then, so one left set from an earlier order never goes with another order's link), and sends it only with
the request that publishes or reserves the link, and to the link's own password form when a retry tries it. Never
prints it, argument errors included: a follow-up command carries --password-from-env in its place, which runs only with
PROOFSCENE_LINK_PASSWORD set (without it, exit 15 and nothing sent), so a retry never puts the link live without its
password.
Every follow-up command it prints is complete: "next_args" is the whole argument list (this Python, this script, the
arguments), ready to run as it is, with PROOFSCENE_LINK_PASSWORD set to the link's password when "next_env" names it;
"next" is the same command as one line for the shell (on Windows for PowerShell, 5.1 and 7 alike).
Python 3.9+ standard library only.
"""
import argparse
import difflib
import hashlib
import http.client
import ipaddress
import json
import math
import os
import re
import shlex
import ssl
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

VERSION = "1.0.10"
API_BASE = "https://proofscene.com"
REF = "skill-print-proof"
USER_AGENT = "proofscene-skills/%s (+https://github.com/proofscene/skills)" % VERSION
PDF_MAX = 32 * 1024 * 1024
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,58}[A-Za-z0-9]$|^[A-Za-z0-9]{1,2}$")
JOB_RE = re.compile(r"^stj_[A-Za-z0-9_-]{1,40}$")
WORKING = ("queued", "running", "syncing")
DONE = ("ready", "error")  # the only statuses that end a wait
# a dropped connection while following a reading is retried this many times in a row, once a check has answered
NETWORK_RETRIES = 3
NETWORK_ERRORS = (urllib.error.URLError, OSError, http.client.HTTPException)

EXIT = {"ok": 0, "error": 1, "input": 2, "no_key": 3, "auth": 4, "verify": 5, "quota": 6, "rate": 7, "too_large": 8,
        "failed": 9, "confirm": 10, "conflict": 11, "not_found": 12, "refused": 13, "server": 14, "no_password": 15}

# the link's password: given in this variable (or as --password), never printed; a printed follow-up command carries
# PASSWORD_FLAG in its place and runs only with the variable set
PASSWORD_ENV = "PROOFSCENE_LINK_PASSWORD"
PASSWORD_FLAG = "--password-from-env"

EPILOG = """exit codes:
   0  done
   1  network or unexpected error, or an answer that is not what the Proofscene API sends (bad_answer)
   2  bad arguments (a wait or timeout that is not a number of seconds above 0, an address Proofscene does not
      fetch, --password and a set PROOFSCENE_LINK_PASSWORD that differ: password_conflict), a missing file or
      not a PDF (checked before any upload)
   3  no key in PROOFSCENE_API_KEY (or .env): the JSON carries the how-it-works and demo links
   4  401: the key is missing or not valid, or it holds spaces or line breaks (bad_key_format)
   5  403 verify_required: the key's owner must verify their email address
   6  402 quota_exceeded or link_limit
   7  429 rate_limited: over 60 proofs in 10 minutes
   8  the PDF is over 32 MB (checked before upload), or 413
   9  the reading failed, or the wait ran out of time
  10  the reading has warnings (send --publish or publish): show them to the person, and once they confirm run the
      "next" command from the JSON (publish ... --yes)
  11  409 conflict (slug_taken, job_not_ready, publish_in_studio, name_required, job_has_link when publish names
      another link than the job's own, "proof", ...; link_attached when send
      --proof-id names a link whose earlier proof is not live yet: "published": false; link_live when that link is
      live and this send is not proven the same: --expect-sha256 missing or not this file's sha256, or a
      password, --title or --client the live link does not have, a password tried on the link itself; "differs"
      says which), or reserve found the link code taken by a link with another title, client name, product type or
      password, or by a link with a password that is not live yet, or whose title and client name this request
      leaves out ("differs" and "fix"); password_unconfirmed when the live link answers its password form in a way
      this script does not read: open the link and enter the password, and once it opens the proof run the same
      command without the password (no --password or --password-from-env)
  12  404 not found
  13  400, 411, 415 or 422 refused (the message says why)
  14  502, 503 or 504: try again in a minute; or a password that could not be tried on the live link just then (no
      answer, a 5xx or a pause after many tries: password_untried): run the "next" command, the same command, again
      in a few minutes
  15  --password-from-env without PROOFSCENE_LINK_PASSWORD, or with it empty (link_password_missing): nothing was
      sent; set it to the link's password and run the command again

examples:
  python3 proofscene_proof.py me
  export PROOFSCENE_LINK_PASSWORD=harbor   (PowerShell: $env:PROOFSCENE_LINK_PASSWORD = "harbor")
  python3 proofscene_proof.py send --file proof.pdf --publish --title "Harbor Hotel key card" --client "Harbor Hotel" \\
      --password-from-env
  python3 proofscene_proof.py send --url https://files.example.com/CG1042.pdf
  python3 proofscene_proof.py wait stj_4kq9x2m1za
  python3 proofscene_proof.py wait stj_4kq9x2m1za --publish --proof-id prf_8c1e2f9a7b --password-from-env
  python3 proofscene_proof.py publish stj_4kq9x2m1za --slug ORDER-1042
  python3 proofscene_proof.py reserve --slug ORDER-1042 --title "Order 1042 key cards"
  python3 proofscene_proof.py send --file proof.pdf --proof-id prf_8c1e2f9a7b --publish
  python3 proofscene_proof.py send --file proof.pdf --proof-id prf_8c1e2f9a7b --publish --expect-sha256 <its sha256>

the link's password: set PROOFSCENE_LINK_PASSWORD and add --password-from-env, which keeps it out of the command line
and the process list, and out of shell history and logs when the program that runs this script sets it (--password
works too). The variable is read only with --password-from-env, so one left set from an earlier order never goes with
another. It is never printed: a follow-up command carries --password-from-env in its place, and "next_env"
("then_env", "fix_env") names the variable to set before running it.
every send --file answer carries the PDF's sha256: an order system stores it and passes it back on a retry.
"""

MESSAGES = {
    "no_key": "No Proofscene API key is set. Make one under Settings > API keys and set it as PROOFSCENE_API_KEY "
              "(in .env, never in the code).",
    "auth_required": "The request carried no API key. Set PROOFSCENE_API_KEY and run this again.",
    "bad_key": "The key in PROOFSCENE_API_KEY is not valid or was revoked. Make a new one under Settings > API keys.",
    "verify_required": "The key's owner has not verified their email address yet. Open the verification email from "
                       "Proofscene, then run this again.",
    "quota_exceeded": "This month's 3D proofs are used. They renew with the plan's next month; a bigger plan or an "
                      "add-on gives more right away.",
    "link_limit": "Every live link of the plan is in use. Archive a link you no longer need, or choose a bigger plan.",
    "rate_limited": "More than 60 proofs sent in 10 minutes. Wait a few minutes, then send the rest.",
    "too_large": "The PDF is over 32 MB. Export the proof sheet smaller (flatten or downsample images) and send it again.",
    "bad_slug": "A link code is 1 to 60 letters, digits, hyphens or underscores, starting and ending with a letter or digit.",
    "slug_taken": "That link code is already used in the workspace. Choose another, or leave it out for a random one.",
    "name_required": "The workspace has not chosen its company link yet. Choose it once in the Proofscene dashboard.",
    "link_attached": "That reserved link already shows this same PDF (its sha256 is the one the first send printed), "
                     "so nothing new was sent.",
    "link_attached_not_live": "A proof sent earlier is already on this reserved link, and it is not live yet: it is "
                              "still being read, it waits for its warnings to be confirmed, or its reading failed. "
                              "Finish it with the next command the first send printed (wait, or publish ... --yes "
                              "after the person confirms; its job id is in that answer). To put a corrected PDF on "
                              "this link, delete the earlier proof in the 3D Proof Studio (studio_url), then send "
                              "again with the same --proof-id.",
    "link_live": "This reserved link is already live with its 3D proof (proof.url), so this PDF was not put on it. "
                 "When it is the same PDF the first send put there (a retry of the same order), nothing more is "
                 "needed: the link shows it; send it with --expect-sha256 and the sha256 that first answer printed, "
                 "and the answer is exit 0. For a corrected proof, delete the live proof in the 3D Proof Studio "
                 "(studio_url), then send it again with the same --proof-id, or send it to a new link code.",
    "link_live_by_address": " A PDF sent by address has no sha256 here: send the file itself to show it is the same.",
    "link_live_settings": "The live link's %s %s not match this send: publish the first send's job again with the "
                          "settings you want (publish <job> --proof-id <prf_...> with them; it updates the live link), "
                          "or change them in the 3D Proof Studio.",
    "password_untried": "The live link has a password, and this one could not be tried on it just now (no answer "
                        "from the link, or a pause after many tries).",
    "password_untried_next": "Nothing was changed: run the next command, the same one, again in a few minutes.",
    "password_unconfirmed": "The live link has a password, and its password form answered in a way this script does "
                            "not read, so this password could not be tried on it.",
    "password_unconfirmed_next": "Nothing was changed: open proof.url in a browser and enter the password; once it "
                                 "opens the proof, run the same command without --password and --password-from-env, "
                                 "which takes the link as it is.",
    "link_password_missing": "This command carries --password-from-env: it takes the link's password from "
                             "PROOFSCENE_LINK_PASSWORD, and that variable is not set (or is empty), so nothing was "
                             "sent. Set PROOFSCENE_LINK_PASSWORD to the link's password and run the command again.",
    "password_conflict": "--password and PROOFSCENE_LINK_PASSWORD give two different passwords, so nothing was sent "
                         "(a command printed for the next step takes the password from the variable). Give the link's "
                         "password once: as --password with the variable unset or holding the same password, or in "
                         "PROOFSCENE_LINK_PASSWORD with --password-from-env.",
    "password_env_ignored": "PROOFSCENE_LINK_PASSWORD is set, and this command did not read it (the variable is read "
                            "only with --password-from-env), so it put no password from the variable on any link. "
                            "When the variable is left from an earlier order, nothing is wrong. ",
    "password_env_ignored_live": "When this link is to have that password: it is live, and publishing its job onto "
                                 "it again with the flag puts the password on (this updates the live link and "
                                 "uploads nothing): publish %s --proof-id %s --password-from-env --yes",
    "password_env_ignored_live_no_job": "When this link is to have that password: it is live, and publishing the job "
                                        "of the send that made it onto it again with the flag puts the password on "
                                        "(this updates the live link and uploads nothing): publish <job> --proof-id "
                                        "%s --password-from-env --yes, with the job id (stj_...) that send printed. "
                                        "The 3D Proof Studio sets a link's password too.",
    "password_env_ignored_later": "When this order's link is to have that password, give --password-from-env to the "
                                  "command that publishes the link (publish, wait --publish or send --publish). A "
                                  "link that is already live takes it from publish <job> --proof-id <prf_...> "
                                  "--password-from-env --yes, which updates the live link and uploads nothing.",
    "password_env": "Set PROOFSCENE_LINK_PASSWORD to the link's password before running a command that names it in "
                    "next_env, then_env or fix_env: the command carries --password-from-env, never the password, and "
                    "stops before sending anything when the variable is not set.",
    "link_attached_unread":"A proof sent earlier is already on this reserved link, and the link could not be read to "
                            "see whether it is live. Read it with get %s; when it is not live, finish the earlier proof "
                            "with the next command its first send printed, or delete it in the 3D Proof Studio "
                            "(studio_url) and send again.",
    "reading_failed_on_link":"The reserved link keeps this proof until it is deleted: delete it in the 3D Proof Studio "
                              "(studio_url), then send the corrected PDF with the same --proof-id.",
    "link_not_found": "No reserved link with that proof_id in this workspace.",
    "job_has_link": "This proof is already on another link, the one in proof, and it is published there only, so no "
                    "link was changed. Publish it on that link (its --proof-id), or send the PDF to the link you "
                    "named: send --file <the PDF> --proof-id <that link>.",
    "bad_json": "Proofscene could not read the request's body as one JSON object, so nothing was made or published. "
                "Run the command again (a proxy between this computer and proofscene.com may have changed it).",
    "password_needs_reserved_link": "A proof published by itself at upload takes no password. Reserve the link with "
                                    "the password first (reserve), then send the PDF to it with --proof-id; send "
                                    "--publish and publish give the password when they publish.",
    "not_found": "Not found in this workspace.",
    "job_not_ready": "The proof is still being read. Run wait, then publish.",
    "publish_in_studio": "This proof was adjusted or paired in the 3D Proof Studio, so publish it there.",
    "publish_in_progress": "This proof is being published right now. Read it again in a moment.",
    "link_offline": "That link was taken offline. Publish on a new link.",
    "scene_changed": "The proof changed while it was being published. Publish again.",
    "weak_password": "A password needs at least 4 characters.",
    "bad_url": "That is not an http or https address of a PDF.",
    "blocked_url": "Proofscene fetches a PDF by address from your own server or file host. A PDF on proofscene.com "
                   "(such as the sample proof) or on a private network goes up as a file: download it, then run "
                   "send --file <the PDF>.",
    "empty_upload": "The upload was empty.",
    "length_required": "The upload had no declared length.",
    "not_pdf": "That file is not a PDF.",
    "pdf_or_json_required": "Send a PDF or a JSON body with its address.",
    "url_unreachable": "The address did not give a file. Check that it opens without signing in.",
    "url_timeout": "The address took too long to give the file. Try again, or upload the file itself.",
    "engine_unreachable": "Reading could not start. Send the proof again in a minute.",
    "viewer_unavailable": "Publishing could not finish. Try again in a minute.",
    "bad_answer": "Proofscene sent an answer that is not what its API sends (%s), so nothing was taken from it. Try "
                  "again in a minute.",
}

STATUS_EXIT = {400: "refused", 401: "auth", 402: "quota", 403: "verify", 404: "not_found", 409: "conflict", 411: "refused",
               413: "too_large", 415: "refused", 422: "refused", 429: "rate", 502: "server", 503: "server", 504: "server"}


class ApiError(Exception):
    def __init__(self, status, body):
        super().__init__("HTTP %d" % status)
        self.status = status
        self.body = body if isinstance(body, dict) else {}
        self.code = str(self.body.get("error") or "http_%d" % status)


class BadAnswer(Exception):
    """A 2xx answer that is not what the API sends (not JSON, or without the job, link or field the command needs)."""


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


_IGNORED_BASE_NOTED = []


def api_base(key=""):
    """The API address: https://proofscene.com. A local test server (http on 127.0.0.1 or localhost) is used only when
    PROOFSCENE_TEST_SERVER=1 is set too, and only with a test key: a Proofscene key (ps_...) always goes to
    https://proofscene.com. Any other PROOFSCENE_API_BASE is ignored, so the key never goes elsewhere."""
    base = os.environ.get("PROOFSCENE_API_BASE", "").strip().rstrip("/")
    if not base or base == API_BASE:
        return API_BASE
    if is_proofscene_key(key):
        return _ignored_base()
    try:
        parts = urllib.parse.urlsplit(base)
        parts.port  # noqa: B018 (raises ValueError on a bad port)
    except ValueError:
        parts = None
    if (os.environ.get("PROOFSCENE_TEST_SERVER") == "1" and parts is not None and parts.scheme == "http"
            and parts.hostname in ("127.0.0.1", "localhost") and parts.path in ("", "/") and not parts.query
            and not parts.username):
        return base
    return _ignored_base()


def _ignored_base():
    if not _IGNORED_BASE_NOTED:
        _IGNORED_BASE_NOTED.append(True)
        sys.stderr.write(redact("proofscene_proof.py: PROOFSCENE_API_BASE is ignored; the key goes to %s only.\n"
                                % API_BASE))
    return API_BASE


def origin(url):
    parts = urllib.parse.urlsplit(url)
    scheme = (parts.scheme or "").lower()
    try:
        port = parts.port or {"http": 80, "https": 443}.get(scheme)
    except ValueError:
        port = None
    return scheme, (parts.hostname or "").lower(), port


class SameOriginRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to the same scheme, host and port, so the Authorization header never leaves it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        newurl = urllib.parse.urljoin(req.full_url, newurl)
        if origin(newurl) != origin(req.full_url):
            raise urllib.error.URLError("refused a redirect from %s to another address (the key stays on %s)"
                                        % (origin(req.full_url)[1], origin(req.full_url)[1]))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_opener(*handlers):
    """An opener for http and https addresses only (no file:, ftp: or data:), with the environment's proxy settings, as
    urllib's own opener is without its file, FTP and data handlers; the handlers given are added (a redirect policy)."""
    opener = urllib.request.OpenerDirector()
    for handler in (urllib.request.ProxyHandler(), urllib.request.UnknownHandler(), urllib.request.HTTPHandler(),
                    urllib.request.HTTPSHandler(), urllib.request.HTTPDefaultErrorHandler(),
                    urllib.request.HTTPErrorProcessor()) + handlers:
        opener.add_handler(handler)
    return opener


# the API: redirects followed on the same address only; a link's own password form: no redirect followed (the
# viewer answers a right password with one)
API_OPENER = http_opener(SameOriginRedirects())
VIEWER_OPENER = http_opener()
LINK_OPENER = http_opener(urllib.request.HTTPRedirectHandler())  # (the link check: redirects followed, as a browser)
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


class Client:
    def __init__(self, key, timeout):
        self.key = key
        self.timeout = timeout
        self.base = api_base(key)

    def call(self, method, path, body=None, content_type=None, query=None, deadline=None):
        """One API request, held to the client's --timeout and, when a deadline (time.monotonic()) is given, ending by
        it (a wait's own end)."""
        url = self.base + path + ("?" + urllib.parse.urlencode(query) if query else "")
        headers = {"Authorization": "Bearer " + self.key, "Accept": "application/json", "User-Agent": USER_AGENT}
        data = None
        if body is not None:
            if isinstance(body, (bytes, bytearray)):
                data = bytes(body)
                headers["Content-Type"] = content_type or "application/pdf"
            else:
                data = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        seconds = self.timeout if deadline is None else max(0.1, min(self.timeout, deadline - time.monotonic()))
        try:
            with API_OPENER.open(req, timeout=seconds) as res:
                raw = res.read(4 * 1024 * 1024)
        except urllib.error.HTTPError as e:
            try:
                parsed = read_json(e.read(65536))
            except (ValueError, UnicodeDecodeError):
                parsed = {}
            raise ApiError(e.code, parsed)
        try:
            answer = read_json(raw)
        except ValueError as e:  # (UnicodeDecodeError is a ValueError too)
            raise BadAnswer("nested too deeply" if str(e) == "nested too deeply" else "not JSON")
        if not isinstance(answer, dict):
            raise BadAnswer("not a JSON object")
        return answer


# ---------------------------------------------------------------- what the API must answer

def valid_proof(p):
    """A link as the API sends it: an id and an http(s) address."""
    return (isinstance(p, dict) and isinstance(p.get("id"), str) and bool(p["id"]) and isinstance(p.get("url"), str)
            and p["url"].startswith(("https://", "http://")))


def need_proof(answer):
    """The answer's link (proof), or BadAnswer."""
    if not valid_proof(answer.get("proof")):
        raise BadAnswer("the answer has no link with an id and an address")
    return answer["proof"]


def need_job(answer):
    """The answer's job, with its id (stj_...) and status, or BadAnswer."""
    job = answer.get("job")
    if not isinstance(job, dict) or not isinstance(job.get("id"), str) or not JOB_RE.match(job["id"]):
        raise BadAnswer("the answer has no job id")
    if not isinstance(job.get("status"), str) or not job["status"]:
        raise BadAnswer("the job has no status")
    return job


# ---------------------------------------------------------------- output

# what every answer of this run carries besides its own fields: send --file puts the PDF's sha256 here, so the first
# answer of an order, whatever it says, gives the hash a retry proves itself with (--expect-sha256)
ANSWER_EXTRA = {}


def ignored_password_notice(obj):
    """password_env_ignored for this answer: what was not read, and how the link gets the password when it is meant
    to have it. An answer that shows a live link names the one command that puts the password on that link, with
    the link's id and, when the answer has it, its job (--yes with it: a reading with warnings was confirmed when the
    link went live, and publish stops at its warnings without it). The same send run again is no way to do it: it
    uploads the PDF again, or is refused on a link that is live."""
    proof = obj.get("proof") if isinstance(obj.get("proof"), dict) else {}

    def is_id(value):
        # (an id goes into a command to run only when it is written as one: prf_... or stj_..., nothing a shell reads)
        return isinstance(value, str) and ID_RE.fullmatch(value) is not None

    if obj.get("published") is True and is_id(proof.get("id")):
        if is_id(obj.get("job")):
            return (MESSAGES["password_env_ignored"]
                    + MESSAGES["password_env_ignored_live"] % (obj["job"], proof["id"]))
        return MESSAGES["password_env_ignored"] + MESSAGES["password_env_ignored_live_no_job"] % proof["id"]
    return MESSAGES["password_env_ignored"] + MESSAGES["password_env_ignored_later"]


def emit(obj, code="ok"):
    # (the key, and anything shaped like a Proofscene key, never reaches the output, even when an answer carries it)
    if isinstance(obj, dict) and ANSWER_EXTRA:
        obj = dict(obj, **ANSWER_EXTRA)
        if "password_env_ignored" in obj:
            obj["password_env_ignored"] = ignored_password_notice(obj)
    sys.stdout.write(json.dumps(redact(obj), indent=2, ensure_ascii=True) + "\n")
    return EXIT[code]


def fail(err):
    out = {"error": err.code, "status": err.status,
           "message": MESSAGES.get(err.code, "Proofscene answered %d (%s)." % (err.status, err.code))}
    for k in ("limit", "used", "live", "plan", "resets_at", "window_seconds", "studio_url", "max"):
        if k in err.body:
            out[k] = err.body[k]
    if err.code == "job_not_ready" and "status" in err.body:
        out["job_status"] = err.body["status"]
    if err.code == "publish_in_studio" and isinstance(err.body.get("studio_url"), str):
        out["message"] += " " + err.body["studio_url"]
    if err.code == "job_has_link" and valid_proof(err.body.get("proof")):
        # (the job's own link: the one it was sent to, or published on before)
        out["proof"] = proof_out(err.body["proof"])
        out["message"] += " That link: --proof-id %s." % err.body["proof"]["id"]
    code = STATUS_EXIT.get(err.status, "server" if err.status >= 500 else "refused")
    return emit(out, code)


def proof_out(p):
    if not isinstance(p, dict):
        return None
    keep = ("id", "slug", "url", "title", "client_name", "product_type", "status", "protected", "offline", "file_name",
            "view_count", "created_at", "updated_at")
    return {k: p.get(k) for k in keep if k in p}


def job_out(j):
    if not isinstance(j, dict):
        return None
    keep = ("id", "status", "file_name", "file_size", "name", "product", "faces", "warnings", "error", "problem",
            "published", "publish", "publish_error", "proof_id")
    out = {k: j.get(k) for k in keep if k in j}
    if isinstance(j.get("proof"), dict):
        out["proof"] = proof_out(j["proof"])
    return out


def check_link(url, timeout, base=None):
    """Open the published link (no key is sent) and say whether it opens and whether it asks for a password."""
    if not isinstance(url, str) or not url.startswith(("https://", "http://")):
        return {"opens": False, "reason": "no link"}
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if (base or api_base()) == API_BASE and not (url.startswith("https://") and (host == "proofscene.com" or host.endswith(".proofscene.com"))):
        return {"opens": None, "reason": "not checked: the link is not on proofscene.com; open it in a browser"}
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    try:
        with LINK_OPENER.open(req, timeout=timeout) as res:
            page = res.read(512 * 1024).decode("utf-8", errors="replace")
            return {"opens": res.status == 200, "status": res.status, "asks_password": asks_password(page)}
    except urllib.error.HTTPError as e:
        # a link with a password answers 401 (or 403) with its password form: it opens, and asks for the password
        if e.code in (401, 403):
            try:
                page = e.read(512 * 1024).decode("utf-8", errors="replace")
            except NETWORK_ERRORS:
                page = ""
            if asks_password(page):
                return {"opens": True, "status": e.code, "asks_password": True}
        return {"opens": False, "status": e.code}
    except NETWORK_ERRORS + (ValueError,) as e:
        return {"opens": False, "reason": str(getattr(e, "reason", e))}


def asks_password(page):
    """True when the page holds a password field (the viewer's form for a link with a password)."""
    return bool(re.search(r"<input\b[^<>]*\btype\s*=\s*[\"']?password\b", page or "", re.I))


PASSWORD_RETRY = "retry"  # password_opens: the link did not answer just then; the same run later can tell


def password_opens(url, password, timeout, base=None):
    """Whether this password opens the published link, tried as the link's own password form sends it: True when the
    viewer lets it in (302 back to the link itself), False when it answers with its password form again (401),
    PASSWORD_RETRY when it could not answer just then (no answer, a 5xx, 408, or 429 after many tries), None when its
    answer does not tell (not a link on proofscene.com, a redirect elsewhere, a 2xx, another 4xx).
    Only the password goes, to the link itself: no key, and no cookie is kept."""
    if not isinstance(url, str) or not url.startswith(("https://", "http://")) or not password:
        return None
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if (base or api_base()) == API_BASE and not (url.startswith("https://") and (host == "proofscene.com" or host.endswith(".proofscene.com"))):
        return None
    form = urllib.parse.urlencode({"password": password}).encode("utf-8")
    req = urllib.request.Request(url, data=form, method="POST", headers={
        "User-Agent": USER_AGENT, "Accept": "text/html", "Content-Type": "application/x-www-form-urlencoded"})
    try:
        with VIEWER_OPENER.open(req, timeout=timeout):
            return None  # (a 2xx: not how the viewer answers a password)
    except urllib.error.HTTPError as e:
        try:
            if e.code == 302:
                to = (e.headers.get("Location") or "").strip()
                there = urllib.parse.urlsplit(urllib.parse.urljoin(url, to))
                same = origin(there.geturl()) == origin(url) and there.path == urllib.parse.urlsplit(url).path
                return True if to and same else None
            if e.code == 401:
                return False if asks_password(e.read(512 * 1024).decode("utf-8", errors="replace")) else None
            return PASSWORD_RETRY if e.code in (408, 429) or e.code >= 500 else None
        except NETWORK_ERRORS:
            return PASSWORD_RETRY
        finally:
            e.close()
    except urllib.error.URLError as e:
        # (a certificate the link's host does not prove stays so: trying again changes nothing)
        return None if isinstance(e.reason, ssl.SSLCertVerificationError) else PASSWORD_RETRY
    except NETWORK_ERRORS:
        return PASSWORD_RETRY
    except ValueError:
        return None


# ---------------------------------------------------------------- commands

def cmd_me(c, args):
    me = c.call("GET", "/api/v1/me")
    company = me.get("company")
    if not isinstance(company, dict):
        raise BadAnswer("the answer has no workspace")
    key = me.get("key") if isinstance(me.get("key"), dict) else {}
    out = {"company": {k: company.get(k) for k in ("slug", "name", "link_base", "plan", "name_required") if k in company},
           "key_name": key.get("name")}
    if company.get("name_required"):
        out["message"] = MESSAGES["name_required"]
    return emit(out)


def read_pdf(path):
    """Open the file once, check its size on that handle and read at most 32 MB + 1 byte (a file that grows after the
    check is still caught)."""
    opened = False
    try:
        with open(path, "rb") as fh:
            opened = True
            info = os.fstat(fh.fileno())
            if not stat.S_ISREG(info.st_mode):
                return None, emit({"error": "file_not_found", "message": "%s is not a file" % path}, "input")
            if info.st_size > PDF_MAX:
                return None, emit({"error": "too_large", "size": info.st_size, "max": PDF_MAX,
                                   "message": MESSAGES["too_large"]}, "too_large")
            data = fh.read(PDF_MAX + 1)
    except OSError:
        if opened:
            raise  # (a file that opened and then could not be read is not a missing file)
        return None, emit({"error": "file_not_found", "message": "%s: file not found" % path}, "input")
    if len(data) > PDF_MAX:
        return None, emit({"error": "too_large", "size": len(data), "max": PDF_MAX, "message": MESSAGES["too_large"]},
                          "too_large")
    if not data:
        return None, emit({"error": "empty_upload", "message": MESSAGES["empty_upload"]}, "input")
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        return None, emit({"error": "not_pdf", "message": "%s is not a PDF file." % path}, "input")
    return data, None


class WaitInterrupted(Exception):
    """Following a reading stopped on network errors; the job itself carries on at Proofscene."""

    def __init__(self, job_id, cause):
        super().__init__(str(getattr(cause, "reason", cause)))
        self.job_id = job_id
        self.cause = cause


def poll(c, job_id, timeout, interval):
    """GET the job until it is ready or failed. Waits interval, then 1.5x longer each time, at most 15 s apart.

    A dropped connection or a 5xx answer is asked again up to NETWORK_RETRIES times in a row, and only once a check
    has answered: offline from the start, or still failing after the retries, it stops at once (WaitInterrupted).
    """
    deadline = time.monotonic() + timeout
    wait = max(0.05, interval)
    last = None
    answered = False
    misses = 0
    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            return last or {"id": job_id, "status": "unknown"}, True
        try:
            # no single request may run past the deadline
            last = need_job(c.call("GET", "/api/v1/jobs/" + urllib.parse.quote(job_id, safe=""), deadline=deadline))
            answered, misses = True, 0
        except ApiError as e:
            if e.status < 500 or not answered or misses >= NETWORK_RETRIES:
                raise
            misses += 1
        except NETWORK_ERRORS as e:
            if deadline - time.monotonic() <= 0.05:
                # the check was cut short by the deadline itself: the wait ran out of time, the network is fine
                return last or {"id": job_id, "status": "unknown"}, True
            if not answered or misses >= NETWORK_RETRIES:
                raise WaitInterrupted(job_id, e)
            misses += 1
        if (last or {}).get("status") in DONE:
            return last, False
        # any other status (queued, running, syncing, or one this script does not know) keeps the wait going
        left = deadline - time.monotonic()
        if left <= 0:
            return last or {"id": job_id, "status": "unknown"}, True
        time.sleep(min(wait, left))
        wait = min(15.0, wait * 1.5)


def publish_body(args, proof_id=None):
    body = {}
    if proof_id:
        body["proof_id"] = proof_id
    elif getattr(args, "slug", None):
        body["slug"] = args.slug
    if getattr(args, "title", None):
        body["title"] = args.title
    if getattr(args, "client", None):
        body["client_name"] = args.client
    if getattr(args, "remove_password", False):
        body["password"] = None
    elif getattr(args, "password", None):
        body["password"] = args.password
    return body


def do_publish(c, args, job_id, proof_id=None):
    res = c.call("POST", "/api/v1/jobs/%s/publish" % urllib.parse.quote(job_id, safe=""), body=publish_body(args, proof_id))
    proof = proof_out(need_proof(res))
    out = {"published": True, "job": job_id, "rev": res.get("rev"), "proof": proof}
    if not args.no_link_check:
        out["check"] = check_link(proof.get("url"), c.timeout, c.base)
    return out


def _option(flag, value):
    """An option and its value as arguments: --flag=value when the value starts with a dash (as two arguments, argparse
    would read the value as another option)."""
    return [flag + "=" + value] if value.startswith("-") else [flag, value]


def _link_options(args):
    """Every link option of the original command: where it goes (--proof-id or --slug), title, client, and the
    password as --password-from-env (the command takes it from PROOFSCENE_LINK_PASSWORD; it is never printed)."""
    argv = []
    for flag, name in (("--proof-id", "proof_id"), ("--slug", "slug"), ("--title", "title"), ("--client", "client")):
        value = vars(args).get(name)
        if value:
            argv += _option(flag, value)
    if getattr(args, "remove_password", False):
        argv.append("--remove-password")  # (the link's password goes off: no password is read or carried)
    elif vars(args).get("password"):
        argv.append(PASSWORD_FLAG)
    if getattr(args, "no_link_check", False):
        argv.append("--no-link-check")
    return argv


def _request_timeout(args):
    return ["--timeout", "%g" % args.timeout] if getattr(args, "timeout", 60.0) != 60.0 else []


def publish_args(args, job_id):
    """The publish command that carries every link option of the original command, as an argument list."""
    return _request_timeout(args) + ["publish", str(job_id)] + _link_options(args)


def wait_args(args, job_id):
    """The wait command that picks a reading up again with every link option of the original command, --publish when
    that command was to publish, and its own --wait-timeout and --interval: following it ends where the original would
    have (a reading that outlasts --wait-timeout or a dropped connection never loses the password, title, client name
    or link code, nor the time the caller gives each wait)."""
    argv = _request_timeout(args) + ["wait", str(job_id)] + _link_options(args)
    if getattr(args, "publish", False):
        argv.append("--publish")
    if getattr(args, "wait_timeout", 600.0) != 600.0:
        argv += ["--wait-timeout", "%g" % args.wait_timeout]
    if getattr(args, "interval", 2.0) != 2.0:
        argv += ["--interval", "%g" % args.interval]
    return argv


# a word PowerShell passes on as it is, without quotes: it starts with a letter (after an option's dashes), so it is
# never read as a number (10MB, 1e5), and holds no $ ` ' " , ; & | < > ( ) { } @ # or spaces
_PS_WORD_RE = re.compile(r"^-{0,2}[A-Za-z_][A-Za-z0-9_./:\\=-]*$")


def _ps_quote(arg):
    """One argument for PowerShell: as it is when plain, else in single quotes, where nothing is expanded ($ and `
    stay as they are) and a single quote (PowerShell also counts the curly ones) is written twice."""
    if _PS_WORD_RE.match(arg):
        return arg
    return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", arg) + "'"


def _crt_quote(arg, every_quote_counts):
    """One argument in double quotes, as the Windows C runtime reads it back (Python's own sys.argv), written so that
    PowerShell's Legacy argument passing hands it on as it is. That passing puts its own quotes round an argument when
    it finds a space outside quotes, and it finds the quotes by counting them: Windows PowerShell 5.1 counts every
    double quote (every_quote_counts), PowerShell 7 leaves out one that follows a backslash. So a double quote in the
    value is written twice (two more for both counts), and one that follows a backslash is written twice after its
    backslashes doubled for 5.1, and once after its backslashes doubled and one more for 7 (none more for its count).
    The backslashes before the closing quote are doubled."""
    out, slashes = [], 0
    for ch in arg:
        if ch == "\\":
            slashes += 1
            continue
        if ch != '"':
            out.append("\\" * slashes + ch)
        elif slashes and not every_quote_counts:
            out.append("\\" * (2 * slashes + 1) + '"')
        else:
            out.append("\\" * (2 * slashes) + '""')
        slashes = 0
    return '"' + "".join(out) + "\\" * (2 * slashes) + '"'


def _ps_passes_as_is(arg):
    """Whether every PowerShell gives a program this argument as it is. Windows PowerShell 5.1 (and PowerShell 7 set to
    Legacy) drops the double quotes in a value, drops an empty value, and turns the last backslash of a value with a
    space into a double quote."""
    return bool(arg) and '"' not in arg and not (arg.endswith("\\") and any(c.isspace() for c in arg))


def shell_line(argv, keep=()):
    """The command as one line for the shell this script ran in: PowerShell on Windows (& runs the program), sh, bash
    or zsh elsewhere and in Git Bash. Values in keep (placeholders such as <proof.pdf>) are left unquoted.

    For PowerShell the line is right in Windows PowerShell 5.1 and in PowerShell 7 alike. A value they would pass
    differently (a double quote in it, empty, or a space in it and a backslash at its end) is given already quoted for
    the Windows C runtime, and the program runs with PowerShell's Legacy argument passing, which passes such a value on
    as it is: set in a script block, for that one command, so the session keeps its own. A value with a backslash
    right before a double quote has no one spelling both read alike (see _crt_quote), so the line then carries the
    command twice and runs the one for the PowerShell it is in. (The --% token does not do it: PowerShell 7 splits the
    text after it at every space.)"""
    if os.name == "nt" and not os.environ.get("MSYSTEM"):
        if all(a in keep or _ps_passes_as_is(a) for a in argv[2:]):
            return "& " + " ".join(a if a in keep else _ps_quote(a) for a in argv)

        def words(every_quote_counts):
            return " ".join(a if a in keep else _ps_quote(a if n < 2 or _ps_passes_as_is(a)
                                                          else _crt_quote(a, every_quote_counts))
                            for n, a in enumerate(argv))

        old, new = words(True), words(False)
        legacy = "$PSNativeCommandArgumentPassing = 'Legacy'; & "
        if old == new:
            return "& { " + legacy + new + " }"
        return "& { if ($PSVersionTable.PSVersion.Major -lt 6) { & " + old + " } else { " + legacy + new + " } }"
    return " ".join(a if a in keep else shlex.quote(a) for a in argv)


def hide_password(argv):
    """The arguments with each --password VALUE (or --password=VALUE) and --password-from-env (or an abbreviation of
    it) given once as --password-from-env: a command this script prints names the variable that holds the link's
    password, never the password."""
    out, i, marked = [], 0, False
    while i < len(argv):
        arg = argv[i]
        if (arg == "--password" or arg.startswith("--password=")
                or (arg.startswith("--password-") and PASSWORD_FLAG.startswith(arg))):
            i += 2 if arg == "--password" else 1
            if not marked:
                out.append(PASSWORD_FLAG)
                marked = True
            continue
        out.append(arg)
        i += 1
    return out


def command(argv, keep=()):
    """A command of this script, complete: this Python, this script by its full path, then argv (a password in it given
    as --password-from-env). Returned as the argument list (run it as it is: subprocess.run(args)) and as one line for
    the shell."""
    full = [sys.executable or "python3", os.path.abspath(__file__)] + hide_password([str(a) for a in argv])
    return full, shell_line(full, keep)


def next_step(argv, name="next", keep=()):
    """{"next": the one-line command, "next_args": the same command as a complete argument list}; for a command that
    takes the link's password from PROOFSCENE_LINK_PASSWORD, also "next_env" (the variables to set before running it)
    and "env_message"."""
    full, line = command(argv, keep)
    out = {name: line, name + "_args": full}
    if PASSWORD_FLAG in full:
        out.update({name + "_env": [PASSWORD_ENV], "env_message": MESSAGES["password_env"]})
    return out


def finish_reading(c, args, job):
    """Wait for the reading and show it. With send --publish, publish a clean reading (nothing to confirm); a reading
    with warnings is never published here: it is shown, and the next command (publish ... --yes) runs once the person
    confirmed it."""
    job_id = job["id"]
    # every stop prints the wait that picks the reading up again and the publish for once it is read, both with every
    # link option of this command
    wait_again = dict(next_step(wait_args(args, job_id)), **next_step(publish_args(args, job_id), "then"))
    try:
        job, timed_out = poll(c, job_id, args.wait_timeout, args.interval)
    except WaitInterrupted as e:
        return emit(dict({"error": "network", "job": {"id": e.job_id}, "message": "Lost the connection to "
                          "proofscene.com while following the reading (%s). The proof is still being read there; when "
                          "the connection is back, run: wait %s" % (e, e.job_id)}, **wait_again), "error")
    except ApiError as e:
        if e.status < 500:
            raise
        # Proofscene kept answering 5xx while the reading was followed: the proof is not lost, so never send it again
        return emit(dict({"error": e.code, "status": e.status, "job": {"id": job_id}, "message": "Proofscene could "
                          "not answer while the reading was followed. Run this in a minute: wait %s" % job_id},
                         **wait_again), "server")
    except BadAnswer as e:
        return emit(dict({"error": "bad_answer", "job": {"id": job_id}, "message": MESSAGES["bad_answer"] % e +
                          " The proof is still being read there: wait %s" % job_id}, **wait_again), "error")
    shown = job_out(job)
    if timed_out:
        return emit(dict({"error": "wait_timeout", "job": shown, "message": "Still being read after %d s. Run: wait %s"
                          % (args.wait_timeout, job_id)}, **wait_again), "failed")
    if job.get("status") == "error":
        problem = job.get("problem") if isinstance(job.get("problem"), dict) else {}
        msg = " ".join(x for x in (problem.get("message"), problem.get("fix")) if isinstance(x, str) and x)
        out = {"error": "reading_failed", "job": shown, "message": msg or "The proof could not be read."}
        if getattr(args, "proof_id", None):
            # the failed proof stays on the reserved link until it is deleted in the Studio
            out["message"] += " " + MESSAGES["reading_failed_on_link"]
            out["studio_url"] = "%s?job=%s&ref=%s" % (STUDIO_URL, urllib.parse.quote(job_id, safe=""), REF)
        return emit(out, "failed")
    if not args.publish:
        return emit(dict({"job": shown}, **next_step(publish_args(args, job_id))))
    if job.get("published") and valid_proof(job.get("proof")):
        return emit({"published": True, "job": job_id, "proof": proof_out(job["proof"])})
    if job.get("warnings"):
        out = {"needs_confirmation": True, "job": shown, "message": "The reading has warnings. Show them to the "
               "person, and publish only after they confirm, with the next command: it keeps the link code, title, "
               "client name and password of this send, and adds --yes."}
        return emit(dict(out, **next_step(publish_args(args, job_id) + ["--yes"])), "confirm")
    return emit(do_publish(c, args, job_id, args.proof_id))


def cmd_send(c, args):
    if bool(args.file) == bool(args.url):
        return emit({"error": "input", "message": "Give either --file or --url."}, "input")
    if args.slug and not SLUG_RE.match(args.slug):
        return emit({"error": "bad_slug", "message": MESSAGES["bad_slug"]}, "input")
    if args.password is not None and len(args.password) < 4:
        return emit({"error": "weak_password", "message": MESSAGES["weak_password"]}, "input")
    query = {}
    if args.proof_id:
        query["proof_id"] = args.proof_id
    if args.expect_sha256 is not None and not re.fullmatch(r"[0-9A-Fa-f]{64}", args.expect_sha256):
        return emit({"error": "input", "message": "--expect-sha256 takes the 64-character sha256 a send printed."},
                    "input")
    if args.file:
        data, refused = read_pdf(args.file)
        if refused is not None:
            return refused
        ANSWER_EXTRA["sha256"] = hashlib.sha256(data).hexdigest()
        query["file_name"] = os.path.basename(args.file)
        body, ctype = data, "application/pdf"
    else:
        parts = urllib.parse.urlsplit(args.url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return emit({"error": "bad_url", "message": MESSAGES["bad_url"]}, "input")
        if not fetchable(parts):
            # Proofscene fetches public addresses only, never its own: the PDF goes up as a file (checked locally)
            return emit({"error": "blocked_url", "message": MESSAGES["blocked_url"], "download": args.url}, "input")
        body, ctype = {"url": args.url}, None
        if args.proof_id:
            body["proof_id"] = args.proof_id
    try:
        res = c.call("POST", "/api/v1/jobs", body=body, content_type=ctype, query=query or None)
    except ApiError as e:
        if e.code == "link_attached" and args.proof_id:
            if args.file:
                return link_taken(c, args, api_file_name(os.path.basename(args.file)), len(body),
                                  ANSWER_EXTRA["sha256"])
            return link_taken(c, args, None, None, None)
        return fail(e)
    job = need_job(res)
    if not args.publish and not args.wait:
        # two steps: wait, then publish with every link option given here
        return emit(dict({"job": job_out(job)}, **dict(next_step(wait_args(args, job["id"])),
                                                       **next_step(publish_args(args, job["id"]), "then"))))
    return finish_reading(c, args, job)


STUDIO_URL = "https://proofscene.com/dashboard/studio/"


def is_live(proof):
    """The API marks a link that shows a published 3D proof with settings.viewer "html"."""
    settings = proof.get("settings") if isinstance(proof, dict) else None
    return isinstance(settings, dict) and settings.get("viewer") == "html"


def api_file_name(name):
    """A PDF's name as the API records it on a link (v1.js and studio.js): .pdf added when missing, at most 160
    characters, anything but letters, digits, _ . ( ) space and - written as _."""
    name = name or "proof.pdf"
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return re.sub(r"[^\w.() -]+", "_", name[:160], flags=re.ASCII)


RUN_ARGV = []  # this run's own arguments, for a "next" that runs the same command again


def same_command(argv, args):
    """This run's arguments for a "next" that runs the same command again: a --password given as --password-from-env
    (and, as a safeguard, --password-from-env added after the command whenever this run has a password and the
    arguments do not name the flag)."""
    out = hide_password(argv)
    if getattr(args, "password", None) and not getattr(args, "remove_password", False) and PASSWORD_FLAG not in out:
        out.insert(out.index(args.command) + 1 if args.command in out else len(out), PASSWORD_FLAG)
    return out


def with_absolute_file(argv, path):
    """The arguments with the --file given (also as --file=, or an abbreviation of --file) as an absolute path, so a
    "next" that runs the same command again finds it from any folder."""
    out, i = list(argv), 0
    while i < len(out):
        name, eq, value = out[i].partition("=")
        if len(name) > 2 and "--file".startswith(name):
            if eq and value == path:
                out[i] = name + "=" + os.path.abspath(path)
            elif not eq and i + 1 < len(out) and out[i + 1] == path:
                out[i + 1] = os.path.abspath(path)
                i += 1
        i += 1
    return out


def untried(proof, opens):
    """A password given for a live link with a password that could not be tried on it: just then (opens is
    PASSWORD_RETRY: the link did not answer, or asked to wait after many tries) exit 14 with "next", this same command
    to run again; or from here at all (None: the link answers its form in a way this script does not read) exit 11,
    password_unconfirmed, the person opening the link to try it. Nothing differs yet, so nothing is reused, sent or
    changed."""
    if opens == PASSWORD_RETRY:
        return emit(dict({"error": "password_untried", "password_opens": None, "proof": proof,
                          "message": MESSAGES["password_untried"] + " " + MESSAGES["password_untried_next"]},
                         **next_step(RUN_ARGV)), "server")
    return emit({"error": "password_unconfirmed", "status": 409, "password_opens": None, "proof": proof,
                 "message": MESSAGES["password_unconfirmed"] + " " + MESSAGES["password_unconfirmed_next"]}, "conflict")


def link_taken(c, args, sent_name, sent_size, sent_sha256):
    """send --proof-id answered link_attached: an earlier proof holds the reserved link (the API says so whatever that
    proof's state). Success (exit 0) only when the link is live with this same PDF and these same settings: the API
    keeps no hash of a PDF, so the caller proves it is the same with --expect-sha256 (the sha256 the first send printed),
    and the link's recorded size agrees (its file name may differ: the same bytes can go up under a new temp name); a
    password, title or client name this send gives must be the live link's (a password is tried on the link itself:
    password_opens; only when the PDF, title and client name match, so no try is spent against the viewer's lockout
    when the answer is exit 11 whatever the password: publishing the first send's job again sets the password with the
    rest). Anything else exits 11: link_live (live, with what differs) or link_attached (not live yet)."""
    proof_id = args.proof_id
    try:
        proof = need_proof(c.call("GET", "/api/v1/proofs/" + urllib.parse.quote(proof_id, safe="")))
    except (ApiError, BadAnswer):
        proof = None
    if proof is not None and is_live(proof):
        expect = (getattr(args, "expect_sha256", None) or "").lower()
        differs = []
        if not (sent_sha256 and expect == sent_sha256 and proof.get("file_size") == sent_size):
            differs.append("pdf")
        settings = [name for name, field in (("title", "title"), ("client", "client_name"))
                    if vars(args).get(name) and not _same_text(vars(args)[name], proof.get(field), 120)]
        known = bool(differs or settings)  # (the answer is exit 11 whatever the password)
        opens = None
        if args.password:
            # (a link that says it has no password cannot be the one this password was given to)
            opens = False
            if proof.get("protected") is not False:  # (tried on the link only when nothing else differs: each try
                # counts against the viewer's lockout, and the first send's job published again sets the password)
                opens = None if known else password_opens(proof.get("url"), args.password, c.timeout, c.base)
            if opens is False:
                differs.append("password")
        differs += settings
        if not differs and args.password and opens in (None, PASSWORD_RETRY):
            return untried(proof_out(proof), opens)
        if not differs:
            out = {"already_attached": True, "published": True, "proof": proof_out(proof),
                   "message": MESSAGES["link_attached"]}
            if args.password:
                out["password_opens"] = True
            return emit(out)
        message = []
        if "pdf" in differs:
            message.append(MESSAGES["link_live"] + ("" if sent_sha256 else MESSAGES["link_live_by_address"]))
        names = [{"password": "password", "title": "title", "client": "client name"}[d] for d in differs if d != "pdf"]
        if names:
            listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
            message.append(MESSAGES["link_live_settings"] % (listed, "does" if len(names) == 1 else "do"))
        if args.password and opens in (None, PASSWORD_RETRY) and not known:
            message.append(MESSAGES["password_untried" if opens == PASSWORD_RETRY else "password_unconfirmed"])
        out = {"error": "link_live", "status": 409, "published": True, "differs": differs, "proof": proof_out(proof),
               "studio_url": STUDIO_URL + "?ref=" + REF, "message": " ".join(message)}
        if args.password:
            out["password_opens"] = opens if isinstance(opens, bool) else None
        return emit(out, "conflict")
    # (the API gives no job id from a link: the first send's own answer carries it)
    if proof is None:
        message = MESSAGES["link_attached_unread"] % proof_id
    else:
        message = MESSAGES["link_attached_not_live"]
    return emit({"error": "link_attached", "status": 409, "published": False if proof is not None else None,
                 "proof": proof_out(proof), "studio_url": STUDIO_URL + "?ref=" + REF, "message": message}, "conflict")


LOCAL_SUFFIXES = ("localhost", "local", "localdomain", "internal", "intranet", "lan", "home", "corp", "private",
                  "invalid", "arpa", "onion", "test", "example")


def fetchable(parts):
    """The checks Proofscene makes before it fetches a PDF by address: http or https on the default port, a public
    host name (no IP address, no local or private name, no credentials) and not proofscene.com itself."""
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        port = parts.port
    except ValueError:
        return False
    if parts.scheme not in ("http", "https") or not host or parts.username or parts.password:
        return False
    if port not in (None, 80, 443) or "." not in host:
        return False
    try:
        ipaddress.ip_address(host.strip("[]"))
        return False
    except ValueError:
        pass
    # a last label in digits or hex (127.1, 2130706433, 127.0.0.0x1) is an IP address to a resolver, never a name
    if re.fullmatch(r"\d+|0x[0-9a-f]*", host.split(".")[-1]) or host.split(".")[-1] in LOCAL_SUFFIXES:
        return False
    return not (host == "proofscene.com" or host.endswith(".proofscene.com"))


def cmd_wait(c, args):
    if not JOB_RE.match(args.job):
        return emit({"error": "input", "message": "A job id looks like stj_4kq9x2m1za."}, "input")
    if args.slug and not SLUG_RE.match(args.slug):
        return emit({"error": "bad_slug", "message": MESSAGES["bad_slug"]}, "input")
    if args.password is not None and len(args.password) < 4:
        return emit({"error": "weak_password", "message": MESSAGES["weak_password"]}, "input")
    return finish_reading(c, args, {"id": args.job})


def cmd_publish(c, args):
    if not JOB_RE.match(args.job):
        return emit({"error": "input", "message": "A job id looks like stj_4kq9x2m1za."}, "input")
    if args.slug and not SLUG_RE.match(args.slug):
        return emit({"error": "bad_slug", "message": MESSAGES["bad_slug"]}, "input")
    if args.password is not None and len(args.password) < 4:
        return emit({"error": "weak_password", "message": MESSAGES["weak_password"]}, "input")
    # read the job first: warnings are shown and confirmed before anything goes live
    job = need_job(c.call("GET", "/api/v1/jobs/" + urllib.parse.quote(args.job, safe="")))
    if job.get("warnings") and not args.yes:
        out = {"needs_confirmation": True, "job": job_out(job), "message": "The reading has warnings. Show them to the "
               "person, and publish only after they confirm, with the next command (it adds --yes)."}
        return emit(dict(out, **next_step(publish_args(args, args.job) + ["--yes"])), "confirm")
    return emit(do_publish(c, args, args.job, args.proof_id))


def cmd_reserve(c, args):
    if args.slug and not SLUG_RE.match(args.slug):
        return emit({"error": "bad_slug", "message": MESSAGES["bad_slug"]}, "input")
    if args.password is not None and len(args.password) < 4:
        return emit({"error": "weak_password", "message": MESSAGES["weak_password"]}, "input")
    body = {k: v for k, v in (("slug", args.slug), ("title", args.title), ("client_name", args.client),
                              ("product_type", args.product_type), ("password", args.password)) if v}
    try:
        res = c.call("POST", "/api/v1/proofs", body=body)
    except ApiError as e:
        if e.code == "slug_taken" and args.slug and not args.no_reuse:
            proof = need_proof(c.call("GET", "/api/v1/proofs/" + urllib.parse.quote(args.slug, safe="")))
            return reuse(args, proof_out(proof), is_live(proof), c)
        return fail(e)
    return emit({"reserved": True, "reused": False, "proof": proof_out(need_proof(res))})


def _same_text(value, stored, cap, live=False):
    """The request's value and the link's, compared as the API stores them (trimmed, cut to cap, empty = none). On a
    live link a value the request leaves out is not compared: publishing fills it (the proof sheet's name as the title,
    a product type, the client name the send gave)."""
    def norm(v):
        return v.strip()[:cap] if isinstance(v, str) else ""
    if live and not norm(value):
        return True
    return norm(value) == norm(stored)


def reuse(args, proof, live=False, c=None):
    """A taken --slug is reused only when the link is the one this request describes: the same title, client name and
    product type, and no password (a retry of the same reserve). On a live link a value the request leaves out is not
    compared (publishing fills it), except on a link with a password: that one is reused only when it is live and this
    request gives both its title and client name, matching (and a product type, when given, matching too), and a
    password the request gives opens it (tried on the link itself: password_opens). Such a link is the earlier run's
    own result (the password given at publish, as documented); a request that leaves the title or client out never
    gets it. Anything else stops (exit 11), so a link code is never shared across orders, products or clients by
    accident.

    The API has no route to change a link before its proof is published; title, client name and password are set
    when the proof is published onto the link (publish or send --publish with --proof-id).
    """
    protected = proof.get("protected") is not False  # (a link that does not say it is open counts as protected)
    # (a link with a password, live: the title and client name must be given, never taken as left out)
    must_give = ("title", "client") if protected and live else ()
    differs = [name for name, field, cap in (("title", "title", 120), ("client", "client_name", 120),
                                             ("product_type", "product_type", 60))
               if (name in must_give and not (vars(args).get(name) or "").strip())
               or not _same_text(vars(args).get(name), proof.get(field), cap, live)]
    opens = None
    if protected:
        if differs or not live:
            differs.append("password")
        elif args.password:
            opens = password_opens(proof.get("url"), args.password, c.timeout if c else 60.0, c.base if c else None)
            if opens in (None, PASSWORD_RETRY):
                # (the order's own link, its password not tried: run the same reserve again, or try the password on
                # the link and reserve without it; never another link code)
                return untried(proof, opens)
            if opens is False:
                differs.append("password")
    elif args.password:
        differs.append("password")
    if not differs:
        out = {"reserved": True, "reused": True, "published": live, "proof": proof,
               "message": ("This order's link is already live with its 3D proof and its password, so it was reused (no "
                           "second link)." if protected else
                           "A link with this code already exists for this same request, so it was reused (no second "
                           "link).")}
        if opens:
            out["password_opens"] = True
        return emit(out)
    out = {"reserved": False, "reused": False, "proof": proof, "error": "link_differs", "differs": differs}
    if protected and live and args.password and differs == ["password"]:
        out["password_opens"] = opens  # (tried on the link: it does not open it)
    names = [{"title": "title", "client": "client name", "product_type": "product type", "password": "password"}[d]
             for d in differs]
    listed = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    if protected:
        get_args, get_line = command(["get", proof["id"]])
        out.update({"message": "A link with this code already exists and has a password. A link with a password is "
                               "reused only when it is already live and this request gives its title and client name "
                               "(and, when given, its product type), matching, and a password given opens it. So "
                               "nothing was reused and nothing was changed.",
                    "fix": "Reserve with another --slug, or read the existing link as it is with get: " + get_line,
                    "fix_args": get_args})
    elif "product_type" in differs:
        out.update({"message": "A link with this code already exists and its %s %s not match this request (it is for "
                               "another product type), so it was not reused and nothing was changed."
                               % (listed, "does" if len(names) == 1 else "do"),
                    "fix": "Reserve this product with another --slug (a new link code)."})
    else:
        fix = ["send", "--file", "<proof.pdf>", "--proof-id", proof["id"], "--publish"]
        for flag, name in (("--title", "title"), ("--client", "client")):
            if vars(args).get(name):
                fix += _option(flag, vars(args)[name])
        if args.password:
            fix.append(PASSWORD_FLAG)
        out["message"] = ("A link with this code already exists and its %s %s not match this request, so it was not "
                          "reused and nothing was changed. If it is the same order, the fix command sets this "
                          "request's settings when the proof is published onto it (--proof-id %s); for another "
                          "order, reserve a new link code." % (listed, "does" if len(names) == 1 else "do",
                                                               proof["id"]))
        out.update(next_step(fix, "fix", keep=("<proof.pdf>",)))
    return emit(out, "conflict")


def cmd_get(c, args):
    res = c.call("GET", "/api/v1/proofs/" + urllib.parse.quote(args.proof, safe=""))
    out = {"proof": proof_out(need_proof(res))}
    if args.check:
        out["check"] = check_link(out["proof"].get("url"), c.timeout, c.base)
    return emit(out)


def cmd_list(c, args):
    query = {"limit": max(1, min(200, args.limit))}
    if args.before:
        query["before"] = args.before
    res = c.call("GET", "/api/v1/proofs", query=query)
    proofs, more = res.get("proofs"), res.get("next")
    if not isinstance(proofs, list) or not all(valid_proof(p) for p in proofs):
        raise BadAnswer("the answer has no list of links")
    if more is not None and not isinstance(more, str):
        raise BadAnswer("the next page is not a text value")
    return emit({"proofs": [proof_out(p) for p in proofs], "next": more})


def seconds(limit):
    """An argparse type: a finite number of seconds above 0, at most limit."""
    def parse(text):
        try:
            value = float(text)
        except ValueError:
            raise argparse.ArgumentTypeError("%r is not a number of seconds" % text)
        if not math.isfinite(value) or value <= 0 or value > limit:
            # (the limit with its comma: 3,600 is never a word of the arguments, which an error does not repeat)
            raise argparse.ArgumentTypeError("give a number of seconds above 0 and at most {:,}".format(limit))
        return value
    return parse


PASSWORD_REMOVED = "[password-removed]"
WORD_REMOVED = "[not-repeated]"
NOT_REPEATED = " (%s stands for a word of the command that is not repeated here, as it may be the link's password)"
DID_YOU_MEAN = " Did you mean %s?"
# (an option of a command, or one this script does not have, stands before the command: argparse reads the word after
# it as the command, as in --password-from-env publish ... and --file order.pdf send, or refuses the option, as in
# --yes publish .... Written first, the command is read)
COMMAND_FIRST = " (write the command first, then its options)"
_LATE = []  # (that option as an error shows it, whether the command after it takes it) when this run has one
NOT_READ = ("the arguments could not be read as they are written (no word of them is repeated here, as one may be the "
            "link's password): see --help for each option and its value")
_HIDDEN = []  # what this run's arguments give as the link's password: never in an argument error
_HINTS = []  # the options of this script that a left-out option of this run's arguments is written like
MIN_PASSWORD_CHARS = 4  # a link's password is 4 characters or more: a shorter word is none
ID_RE = re.compile(r"(?:stj|prf)_[A-Za-z0-9_-]{1,40}")
# (the commands that take a job or link id as their one word)
TAKES_AN_ID = ("wait", "publish", "get")


def option_strings(parser):
    """Every option of the parser and of its commands' parsers (--slug, --publish, -h, ...)."""
    return set().union(*option_kinds(parser))


def option_kinds(parser):
    """(the options that take a value, the options that take none) of the parser and of its commands' parsers."""
    valued, flags = set(), set()
    for action in parser._actions:
        (flags if action.nargs == 0 else valued).update(action.option_strings)
        if isinstance(action, argparse._SubParsersAction):
            for command in action.choices.values():
                more = option_kinds(command)
                valued |= more[0]
                flags |= more[1]
    return valued, flags


def password_values(argv, options=()):
    """What the arguments give as the link's password: the value after --password (or an abbreviation of it), as
    --password VALUE or --password=VALUE, and a value written onto --password-from-env (--password-from-env=VALUE, or
    a word after it that is no option). argparse repeats such a value in the error for an argument it refuses. Also
    a value written onto -- or --p (--p=VALUE: too short to be one option, so refused with the value repeated) and
    the word after --p, the value of -p and -P, other programs' short form, which this script does not take (-p VALUE,
    -p=VALUE, -pVALUE), and the
    value on or after a password option this script does not have (--passwd, --PASSWORD, --pwd, --link-password: any
    option it does not know with pass or pw in its name)."""
    found = []
    for i, arg in enumerate(argv):
        name, eq, value = arg.partition("=")
        after = argv[i + 1] if i + 1 < len(argv) else ""
        # (a word after it that argparse reads as an option is one: --publish, or --pub for it)
        option = after.startswith("-") and any(o.startswith(after.partition("=")[0]) for o in options)
        if name in ("-p", "-P"):
            found.append(value if eq else "" if option else after)
        elif len(name) <= 3 and name.startswith("--"):
            if eq:
                found.append(value)
            elif name == "--p" and not option:
                found.append(after)
        elif len(name) > 3 and "--password".startswith(name):
            found.append(value if eq else after)
        elif len(name) > 3 and PASSWORD_FLAG.startswith(name):
            found.append(value if eq else "" if option else after)
        elif name.startswith("-"):
            low = name.lower()
            if ("pass" in low or "pw" in low) and not any(o.startswith(name) for o in options):
                found.append(value if eq else "" if option else after)
            # (-pVALUE; -publish, one dash short of an option, is no password)
            if (not arg.startswith("--") and arg[:2] in ("-p", "-P")
                    and not any(o.startswith("-" + name) for o in options)):
                found.append(arg[2:])
    return [v for v in found if v]


NEGATIVE_NUMBER_RE = re.compile(r"-[0-9]+|-[0-9]*[.][0-9]+")


def arguments_to_show(argv, valued, flags, commands, main=()):
    """(the arguments as an argument error may repeat them, the options a left-out option is written like). The
    error for arguments argparse refuses is made from this list and never from the arguments themselves, so no word
    is in it that may be the link's password, however the option before it was mistyped (--pasword VALUE, --secret
    VALUE, --passwordVALUE, --password:VALUE, a long dash for the two hyphens, password VALUE) and wherever argparse
    would have put it in its message. What the list keeps is what this script knows by name or by place: the command
    (send, publish), where it is the first word that belongs to no option of this script (also after an option the
    script does not have: --json send is refused for --json, not for send), and the one job or link id (stj_...,
    prf_...) of a command that takes one, unless it is the password's own value (a password may be written like an
    id) or follows an option or a word this script does not know (-x prf_..., pw send), after which the place of an
    id is no longer known, and after a word that is no command the command's place is taken;
    an option of this script or the start of one (--slug, --pub); one letter after one hyphen (-p); the value of an
    option of this script that takes one, after it or written onto it (--limit 10.5, --file=order.pdf: the option's
    own value, which the error is about); and a word of fewer than 4 characters, which is no password. The
    password's own value (password_values, and the word after --password) is PASSWORD_REMOVED wherever it stands,
    also inside another word; every other word is WORD_REMOVED. A left-out word that argparse reads as an option
    keeps its hyphens, so argparse reads the list as it read the arguments."""
    options = valued | flags
    secrets = sorted(set(_HIDDEN), key=len, reverse=True)
    out, hints, value_of, stray, positional = [], [], None, False, False
    command, ids = None, 0

    def without_password(word):
        for secret in secrets:
            word = word.replace(secret, PASSWORD_REMOVED)
        return word

    def resolve(name):
        """The option a name stands for (itself, or the one option it starts), "" for the start of several, None for
        no option of this script."""
        if name in options:
            return name
        starts = [o for o in options if o.startswith(name)] if name.startswith("--") and len(name) > 2 else []
        if len(starts) > 1 and command is None:
            # (before the command argparse knows the main parser's options alone: --ti is --timeout there, whatever
            # option of a command starts the same)
            starts = [o for o in starts if o in main] if sum(o in main for o in starts) == 1 else starts
        return starts[0] if len(starts) == 1 else "" if starts else None

    def as_option(word):
        # (as argparse reads a word it does not know: an option, unless it is a negative number or holds a space)
        return (word.startswith("-") and len(word) > 1 and " " not in word
                and not NEGATIVE_NUMBER_RE.fullmatch(word))

    def left_out(word, short_is_none=True, plain=False):
        hyphens = "-" * min(len(word) - len(word.lstrip("-")), 2) if as_option(word) and not plain else ""
        if without_password(word) != word:
            return hyphens + PASSWORD_REMOVED
        if short_is_none and len(word) < MIN_PASSWORD_CHARS and not hyphens:
            return word
        return hyphens + WORD_REMOVED

    for arg in argv:
        owner, after_stray, value_of, stray = value_of, stray, None, False
        if positional:
            out.append(left_out(arg, plain=True))
            continue
        if arg == "--":
            positional = True
            out.append(arg)
            continue
        name, eq, value = arg.partition("=")
        option = resolve(name) if arg.startswith("-") else None
        if option is not None:
            if not eq:
                value_of = option if option in valued else None
                out.append(arg)
            elif option == "--password":
                out.append(name + eq + (PASSWORD_REMOVED if value else ""))
            elif option in valued:
                out.append(name + eq + without_password(value))
            else:
                out.append(name + eq + left_out(value) if value else arg)
        elif owner == "--password" and not as_option(arg):
            out.append(PASSWORD_REMOVED)
        elif owner and not as_option(arg):
            out.append(without_password(arg))
        elif re.fullmatch(r"-[A-Za-z]", arg):
            stray, ids = True, 0
            out.append(arg)
        elif as_option(arg):
            # an option this script does not have: its name may hold a value written onto it (--passwordVALUE)
            stray, ids = True, 0
            written = name.partition(":")[0].lower()
            like = max((o for o in options if len(o) > 3 and written.startswith(o)), key=len, default=None)
            like = like or (difflib.get_close_matches(written, sorted(options), 1, 0.75) or [None])[0]
            if like and like not in hints and without_password(arg) == arg:
                hints.append(like)
            out.append(left_out(arg))
        elif (without_password(arg) == arg
              and (arg in commands if command is None else not after_stray and ids and ID_RE.fullmatch(arg))):
            command, ids = (arg, int(arg in TAKES_AN_ID)) if command is None else (command, ids - 1)
            out.append(arg)
        else:
            # (a word this script has no place for: the word after it may be what it was meant to carry, and where no
            # command stood before it, it stands in the command's place)
            stray, ids, command = True, 0, command or ""
            out.append(left_out(arg, short_is_none=not after_stray))
    return out, hints


def whole_password_option(argv, options):
    """The arguments with a short form of --password (--pass, --passw, --pa) written out. argparse takes a short form
    that fits one option, and --password-from-env starts as --password does, so each short form would fit two; one
    that fits no third option still means --password, and the commands this script prints carry it as that."""
    out = []
    for n, arg in enumerate(argv):
        name, eq, value = arg.partition("=")
        if arg == "--":
            return out + list(argv[n:])
        if (len(name) > 3 and name != "--password" and "--password".startswith(name)
                and {o for o in options if o.startswith(name)} <= {"--password", PASSWORD_FLAG}):
            arg = "--password" + eq + value
        out.append(arg)
    return out


def main_options(parser):
    """The main parser's own options by name (-h, --timeout, --version): what argparse knows before the command."""
    return {name: action for action in parser._actions for name in action.option_strings}


def option_before_the_command(shown, parser):
    """The first option that is not the main parser's own (nor the start of one) and stands before the first word
    that is no option: an option of a command, or one this script does not have; "" when there is none. Read from
    the arguments as an error shows them (arguments_to_show), so it tells nothing they do not."""
    own = main_options(parser)
    words = iter(shown)
    for word in words:
        if word == "--" or not (word.startswith("-") and len(word) > 1 and " " not in word
                                and not NEGATIVE_NUMBER_RE.fullmatch(word)):
            return ""
        name, eq, _ = word.partition("=")
        starts = [o for o in own if o.startswith(name)] if name.startswith("--") and len(name) > 2 else []
        action = own.get(name) or (own[starts[0]] if len(starts) == 1 else None)
        if action is None:
            return name
        if action.nargs != 0 and not eq:
            next(words, None)
    return ""


def taken_by_the_command(option, shown, parser):
    """Whether the first command among the arguments as an error shows them takes this option (its name, or the
    start of one name): written after that command, argparse reads it."""
    commands = next(action.choices for action in parser._actions if isinstance(action, argparse._SubParsersAction))
    command = next((word for word in shown if word in commands), None)
    own = commands[command]._option_string_actions if command else {}
    starts = [o for o in own if o.startswith(option)] if option.startswith("--") and len(option) > 2 else []
    return option in own or len(starts) == 1


class ArgumentsRefused(Exception):
    """argparse refused the arguments. Its own message repeats words of them and is never shown."""


class Parser(argparse.ArgumentParser):
    """argparse's parser, with no password in its error messages. argparse repeats an argument it refuses: as written
    (an option a command does not take, an abbreviation it cannot place, with the value after it), through repr() (an
    invalid choice, a number it cannot read), or after the = of a flag that takes no value. So its message for the
    arguments as written is never shown (quiet: the error is raised as ArgumentsRefused); the arguments are read a
    second time as arguments_to_show() gives them, with every word left out that may be the password, and that
    reading's message is the one printed. No password is in it to remove, and its own words are whole."""

    quiet = False

    def error(self, message):
        if Parser.quiet:
            raise ArgumentsRefused()
        late = bool(_LATE) and (message.startswith("argument command: invalid choice:")
                                or _LATE[1] and message.startswith("unrecognized arguments: %s" % _LATE[0]))
        if WORD_REMOVED in message:
            message += NOT_REPEATED % WORD_REMOVED
        if late:
            message += COMMAND_FIRST
        for like in _HINTS:
            message = message.rstrip()
            message += ("" if message.endswith((".", "?", ")")) else ".") + DID_YOU_MEAN % like
        super().error(message)


def read_arguments(parser, argv):
    """The parsed arguments; for arguments argparse refuses, usage and an error that repeats none of their words
    that may be the link's password (exit 2, as argparse does)."""
    _HINTS[:] = []
    Parser.quiet = True
    try:
        return parser.parse_args(argv)
    except ArgumentsRefused:
        pass
    finally:
        Parser.quiet = False
    valued, flags = option_kinds(parser)
    shown, _HINTS[:] = arguments_to_show(argv, valued, flags, set(COMMANDS), set(main_options(parser)))
    late = option_before_the_command(shown, parser)
    _LATE[:] = [late, taken_by_the_command(late, shown, parser)] if late else []
    parser.parse_args(shown)
    # (read without the left-out word the arguments pass: the word itself was what argparse refused)
    parser.error(NOT_READ)


def take_link_password(args):
    """The link's password for this run, set as args.password: --password, or with --password-from-env the variable
    PROOFSCENE_LINK_PASSWORD, read only then (a variable left set from an earlier order never goes with a command that
    does not ask for it). Stops before anything is sent: link_password_missing (exit 15) when --password-from-env finds
    the variable missing or empty, password_conflict (exit 2) when --password and the variable differ, with or without
    --password-from-env: a command printed for the next step carries --password-from-env, so a variable left from
    another order would put that order's password on this link.
    --remove-password wins over both: the link's password goes off, and the variable is not read.
    A command that gives no password while the variable is set says so in its answer (password_env_ignored), so a
    forgotten --password-from-env is seen at once; the variable's value is still not read into the link.
    A line break at the end of the variable (a secret saved from a file) is no part of the password."""
    if not hasattr(args, "password") or getattr(args, "remove_password", False):
        return None  # (me, get and list take no password)
    given = os.environ.get(PASSWORD_ENV, "").rstrip("\r\n")
    if not args.password_from_env:
        if given and args.password is None:
            ANSWER_EXTRA["password_env_ignored"] = True  # (emit writes the notice for each answer)
        elif given and args.password != given:
            return emit({"error": "password_conflict", "message": MESSAGES["password_conflict"]}, "input")
        return None
    if not given:
        return emit({"error": "link_password_missing", "message": MESSAGES["link_password_missing"]}, "no_password")
    if args.password is not None and args.password != given:
        return emit({"error": "password_conflict", "message": MESSAGES["password_conflict"]}, "input")
    args.password = given
    return None


def build_parser():
    p = Parser(prog="proofscene_proof.py", description="Turn a print proof PDF into an interactive 3D proof link with "
               "the Proofscene API.", epilog=EPILOG, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--timeout", type=seconds(3600), default=60.0, help="seconds to wait for each request (default 60)")
    p.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    sub = p.add_subparsers(dest="command", metavar="command")
    sub.required = True

    sub.add_parser("me", help="check the key: workspace, link address and plan")

    def link_fields(sp, reserve=False):
        sp.add_argument("--slug", help="the link code, such as the job number (a random one when left out)")
        sp.add_argument("--title", help="the link's title (the proof sheet's job name when left out)")
        sp.add_argument("--client", help="the client's company name")
        sp.add_argument("--password", help="ask for this password before the proof opens (4+ characters); "
                        "--password-from-env gives it from PROOFSCENE_LINK_PASSWORD, without writing it in the command")
        sp.add_argument("--password-from-env", action="store_true", help="take the password from "
                        "PROOFSCENE_LINK_PASSWORD (the variable is read only with this), and stop before sending "
                        "anything when it is not set (the follow-up commands this script prints carry this in the "
                        "password's place)")
        if reserve:
            sp.add_argument("--product-type", help="what is printed, for example Key cards")
            sp.add_argument("--no-reuse", action="store_true", help="fail on a taken --slug instead of reusing that link")

    def waiting(sp):
        sp.add_argument("--wait-timeout", type=seconds(86400), default=600.0,
                        help="seconds to wait for the reading (default 600)")
        sp.add_argument("--interval", type=seconds(600), default=2.0,
                        help="first wait between checks in seconds (default 2)")

    s = sub.add_parser("send", help="send a proof PDF or its address")
    s.add_argument("--file", help="the proof PDF (up to 32 MB)")
    s.add_argument("--url", help="an http or https address of the proof PDF")
    s.add_argument("--proof-id", help="put the proof on a link reserved before (prf_...)")
    s.add_argument("--publish", action="store_true", help="wait for the reading, then publish the link")
    s.add_argument("--wait", action="store_true", help="wait for the reading and show it, without publishing")
    s.add_argument("--expect-sha256", help="a retry onto a live reserved link: the sha256 the first send of this PDF "
                                           "printed (it proves this is that same PDF)")
    # (no --yes here: a reading with warnings is shown first, and its "next" command publishes it once confirmed)
    s.add_argument("--no-link-check", action="store_true", help="do not open the published link to check it")
    link_fields(s)
    waiting(s)

    w = sub.add_parser("wait", help="follow a sent proof until it is read (with --publish, then publish it)")
    w.add_argument("job", help="the job id (stj_...)")
    w.add_argument("--publish", action="store_true", help="publish the link once read, as send --publish does")
    w.add_argument("--proof-id", help="publish onto a link reserved before (prf_...)")
    w.add_argument("--remove-password", action="store_true", help="take the password off the link")
    w.add_argument("--no-link-check", action="store_true", help="do not open the published link to check it")
    link_fields(w)
    waiting(w)

    pb = sub.add_parser("publish", help="publish a read proof")
    pb.add_argument("job", help="the job id (stj_...)")
    pb.add_argument("--proof-id", help="publish onto a link reserved before (prf_...)")
    pb.add_argument("--remove-password", action="store_true", help="take the password off the link")
    pb.add_argument("--yes", action="store_true", help="publish although the reading has warnings (after the person "
                                                      "confirmed them)")
    pb.add_argument("--no-link-check", action="store_true", help="do not open the published link to check it")
    link_fields(pb)

    r = sub.add_parser("reserve", help="reserve a link before the proof exists")
    link_fields(r, reserve=True)

    g = sub.add_parser("get", help="read one link")
    g.add_argument("proof", help="the link's id (prf_...) or its link code")
    g.add_argument("--check", action="store_true", help="also open the link and say whether it opens")

    ls = sub.add_parser("list", help="list the workspace's links")
    ls.add_argument("--limit", type=int, default=50, help="links per page, 1 to 200 (default 50)")
    ls.add_argument("--before", help="the next value from the previous page")
    return p


COMMANDS = {"me": cmd_me, "send": cmd_send, "wait": cmd_wait, "publish": cmd_publish, "reserve": cmd_reserve,
            "get": cmd_get, "list": cmd_list}


def main(argv=None):
    ANSWER_EXTRA.clear()  # (each run's answers carry only its own PDF's sha256, even when main() runs twice)
    parser = build_parser()
    options = option_strings(parser)
    argv = whole_password_option(list(sys.argv[1:] if argv is None else argv), options)
    RUN_ARGV[:] = argv
    _HIDDEN[:] = password_values(argv, options)
    args = read_arguments(parser, argv)
    refused = take_link_password(args)
    if refused is not None:
        return refused
    if getattr(args, "file", None):
        RUN_ARGV[:] = with_absolute_file(RUN_ARGV, args.file)
    RUN_ARGV[:] = same_command(RUN_ARGV, args)
    key = use_key(load_key())
    if not key:
        return emit({"error": "no_key", "message": MESSAGES["no_key"],
                     "links": {"how_it_works": "https://proofscene.com/how-it-works/?ref=" + REF,
                               "live_3d_proofs": "https://proofscene.com/demo/?ref=" + REF,
                               "api_keys": "https://proofscene.com/dashboard/settings/?ref=" + REF + "#api"}}, "no_key")
    if not KEY_RE.match(key):
        return emit({"error": "bad_key_format", "message": "The key in PROOFSCENE_API_KEY has spaces, line breaks or "
                     "other characters an API key never has. Copy it again from Settings > API keys, on one line."},
                    "auth")
    client = Client(key, args.timeout)
    try:
        return COMMANDS[args.command](client, args)
    except ApiError as e:
        return fail(e)
    except BadAnswer as e:
        return emit({"error": "bad_answer", "message": MESSAGES["bad_answer"] % e}, "error")
    except NETWORK_ERRORS + (ValueError,) as e:
        reason = str(getattr(e, "reason", e)).replace(key, "<key>")
        return emit({"error": "network", "message": "Could not reach proofscene.com: %s" % reason}, "error")


if __name__ == "__main__":
    sys.exit(main())
