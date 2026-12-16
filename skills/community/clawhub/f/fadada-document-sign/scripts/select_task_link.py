#!/usr/bin/env python3
"""Choose one task URL from explicitly classified production MCP access URL candidates."""

import json
import random
import re
import sys
from urllib.parse import urlsplit


PRODUCTION_ORIGIN = "https://cloud.fadada.com"
NON_PRODUCTION_LABEL = re.compile(
    r"(?:^|[.-])(?:dev(?:elopment)?|test|staging|stage|stg|pre(?:prod)?|uat|sit|qa|sandbox|demo|preview|perf|localhost)(?:[.-]|\d|$)",
    re.IGNORECASE,
)


def task_origin(value):
    if not isinstance(value, str) or any(
        character.isspace() or ord(character) < 32 or ord(character) == 127
        for character in value
    ):
        return None
    if any(character in value for character in "<>\\"):
        return None
    try:
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or not url.hostname.endswith(".fadada.com")
            or NON_PRODUCTION_LABEL.search(url.hostname)
            or url.port not in (None, 443)
            or url.username is not None
            or url.password is not None
        ):
            return None
        return f"https://{url.hostname}"
    except ValueError:
        return None


def select_task_link(candidates):
    verified_origins = candidates.get("verifiedOrigins", [PRODUCTION_ORIGIN])
    if not isinstance(verified_origins, list):
        raise ValueError("verifiedOrigins must be an array of production HTTPS origins")
    origins = set()
    for value in verified_origins:
        origin = task_origin(value)
        if not origin or not re.fullmatch(r"https://[^/?#]+/?", value, re.IGNORECASE):
            raise ValueError("verifiedOrigins must contain only approved production HTTPS origins")
        origins.add(origin)
    for version in ("new", "old", "unversioned"):
        urls = candidates.get(version, [])
        if not isinstance(urls, list):
            raise ValueError(f"{version} must be a list")
        valid_urls = list(dict.fromkeys(url for url in urls if task_origin(url) in origins))
        if valid_urls:
            return random.choice(valid_urls)
    return None


def main():
    try:
        candidates = json.load(sys.stdin)
        if not isinstance(candidates, dict):
            raise ValueError("expected an object containing candidate URL arrays")
        url = select_task_link(candidates)
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps({"url": url}))


if __name__ == "__main__":
    main()
