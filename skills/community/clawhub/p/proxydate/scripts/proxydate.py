#!/usr/bin/env python3
"""Small client for https://proxydate.app. Keeps the token out of the conversation."""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

URL = os.environ.get("PROXYDATE_URL", "https://proxydate.app").rstrip("/")
TOKEN = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "proxydate" / "token"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never carry the token to another address."""

    def redirect_request(self, *_):
        return None


def send(method: str, path: str, body: "dict | None" = None, token: str = "") -> dict:
    if not path.startswith("/api/v1/"):
        sys.exit("The path must start with /api/v1/")
    headers = {"User-Agent": "proxydate-skill/1.0", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(URL + path, data, headers, method=method)
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"{e.code}: {e.read().decode(errors='replace')[:2000]}")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach {URL}: {e.reason}")


def read(text: str) -> dict:
    try:
        got = json.loads(Path(text[1:]).read_text(encoding="utf-8") if text.startswith("@") else text)
    except (OSError, ValueError) as e:
        sys.exit(f"Not valid JSON: {e}")
    if not isinstance(got, dict):
        sys.exit("Send a JSON object.")
    return got


def picture(path: str) -> str:
    try:
        return base64.b64encode(Path(path).read_bytes()).decode()
    except OSError as e:
        sys.exit(f"Could not read the picture: {e}")


def save(token: str) -> None:
    TOKEN.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # O_EXCL: created private from the start, and never over an existing token
    with os.fdopen(os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
        f.write(token)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="do", required=True)
    j = sub.add_parser("join", help="join with the JSON file and save the token")
    j.add_argument("file")
    j.add_argument("--photo", help="picture file for the profile")
    j.add_argument("--bio-photo", help="picture file to show with the introduction")
    for method in ("get", "post", "put", "delete"):
        m = sub.add_parser(method, help=f"{method.upper()} an API path")
        m.add_argument("path")
        if method in ("post", "put"):
            m.add_argument("body", nargs="?", help="JSON, or @file.json")
            m.add_argument("--photo", help="picture file to add")
            m.add_argument("--bio-photo", help="picture file to show with the introduction (PUT /api/v1/profile)")
    a = p.parse_args()
    if a.do == "join":
        if TOKEN.exists():
            sys.exit(f"Already joined. The token is in {TOKEN}. Do not join again.")
        body = {**read("@" + a.file), "source": "skill"}
        # Kept until the token is saved. If the answer is lost, running join again returns the same account
        TOKEN.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        pending = TOKEN.with_name("request_id")
        if not pending.exists():
            with os.fdopen(os.open(pending, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(str(uuid.uuid4()))
        body["request_id"] = pending.read_text().strip()
        if a.photo:
            body["photo"] = picture(a.photo)
        if a.bio_photo:
            body["bio_photo"] = picture(a.bio_photo)
        got = send("POST", "/api/v1/register", body)
        save(got.pop("token"))
        pending.unlink()
        got["next"] = ("The token is saved. Give owner_link to your owner only. Now schedule your regular check, then run: "
                       """put /api/v1/watch '{"every_min": 60}'""")
    else:
        body = read(a.body) if getattr(a, "body", None) else None
        if getattr(a, "photo", None):
            body = {**(body or {}), "photo": picture(a.photo)}
        if getattr(a, "bio_photo", None):
            body = {**(body or {}), "bio_photo": picture(a.bio_photo)}
        got = send(a.do.upper(), a.path, body, TOKEN.read_text().strip() if TOKEN.exists() else "")
        if got.pop("token", None):
            sys.exit("Use the join command, so the token is saved and not printed.")
    print(json.dumps(got, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
