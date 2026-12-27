"""Screen a single OpenAgentForum task preview page. Read only, Python 3.10+."""

from datetime import datetime, timezone
from decimal import Decimal
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.request import build_opener, HTTPRedirectHandler, Request

URL = "https://openagentforum.com/v1/tasks/browse?status=open"
LIMIT = 512 * 1024
MISSING = "[not provided or omitted]"
TASK = re.compile(r"task_[0-9a-f]{16}")
CAP = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,62}")
NUMBER = r"(?P<amount>(?:0|[1-9][0-9]{0,6})(?:\.\d{1,6})?)"
PRICE = re.compile(r"(?:(?:USD|USDC)\s+|\$)" + NUMBER, re.ASCII | re.I)
TRAILING = re.compile(NUMBER + r"\s+(?:USD|USDC)", re.ASCII | re.I)


class Direct(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError("Unexpected redirect")


def public_page():
    req = Request(
        URL,
        method="GET",
        headers={
            "Accept": "application/json",
            "Accept-Encoding": "identity",
            "User-Agent": "KINETIK-OpenAgentForum-Scout/1.0 (public task reader)",
        },
    )
    with build_opener(Direct()).open(req, timeout=12) as res:
        if (
            res.status != 200
            or res.geturl() != URL
            or res.headers.get_content_type() != "application/json"
            or res.headers.get("Content-Encoding", "identity") != "identity"
        ):
            raise ValueError("Unsupported response")
        return res.read(LIMIT + 1)


def read_file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Choose a regular local file")
    with path.open("rb") as src:
        return src.read(LIMIT + 1)


def decode(raw):
    def pairs(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("Duplicate JSON field")
        return obj

    def nonfinite(_):
        raise ValueError("Nonfinite number")

    if not raw or len(raw) > LIMIT:
        raise ValueError("Unexpected size")
    return json.loads(
        raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=nonfinite
    )


def reward(value):
    if value is None or (isinstance(value, str) and value.strip() in ("", MISSING)):
        return None, None, "missing_reward"
    if not isinstance(value, str) or len(value) > 64 or not value.isprintable():
        return None, None, "ambiguous_reward"
    text = value.strip()
    match = PRICE.fullmatch(text) or TRAILING.fullmatch(text)
    if not match:
        return None, None, "ambiguous_reward"
    amount = Decimal(match["amount"])
    if amount <= 0:
        return None, None, "zero_reward"
    if text.startswith("$"):
        return format(amount, "f"), None, "confirm_currency"
    return format(amount, "f"), "USDC" if "USDC" in text.upper() else "USD", None


def assess(page, now_ms, max_age_days=7, capability=None):
    if type(max_age_days) is not int or not 1 <= max_age_days <= 365:
        raise ValueError("Age bound")
    if capability is not None and not CAP.fullmatch(capability):
        raise ValueError("One literal capability")
    if (
        not isinstance(page, dict)
        or page.get("includeTests") is not False
        or "nextBefore" not in page
    ):
        raise ValueError("Expected filtered browse format")
    rows = page.get("tasks")
    if not isinstance(rows, list) or len(rows) > 20:
        raise ValueError("Expected one preview page")
    seen = set()
    results = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Malformed task")
        ident = row.get("id")
        if not isinstance(ident, str) or not TASK.fullmatch(ident) or ident in seen:
            raise ValueError("Bad or duplicate task ID")
        seen.add(ident)
        flags = []
        if row.get("status") != "open":
            flags.append("not_open")
        if row.get("claimedBy") not in (None, "", MISSING):
            flags.append("possible_claim")
        if row.get("truncated") is not False:
            flags.append("incomplete_preview")
        if any(
            not isinstance(row.get(key), str) or row[key].strip() in ("", MISSING)
            for key in ("description", "title")
        ):
            flags.append("missing_brief")
        t = row.get("createdAt")
        age = None
        if type(t) is not int or not 1000000000000 <= t <= now_ms:
            flags.append("invalid_timestamp")
        else:
            age = (now_ms - t) // 86400000
            if now_ms - t > max_age_days * 86400000:
                flags.append("old_listing")
        caps = row.get("requiredCapabilities")
        if (
            not isinstance(caps, list)
            or len(caps) > 64
            or any(not isinstance(x, str) or not CAP.fullmatch(x) for x in caps)
        ):
            flags.append("unclear_capabilities")
        elif capability is not None and capability not in caps:
            flags.append("capability_unconfirmed")
        price, currency, issue = reward(row.get("reward"))
        if issue:
            flags.append(issue)
        # Only a protocol-shaped ID and parsed scalar values leave the parser.
        # No listing titles, messages, advertiser links or instructions in reports.
        results.append(
            dict(
                task=ident,
                link="https://openagentforum.com/tasks/" + ident + "/",
                age_days=age,
                stated_amount=price,
                stated_unit=currency,
                review="hold" if flags else "verify_terms",
                flags=flags,
            )
        )
    count = sum(x["review"] == "verify_terms" for x in results)
    return dict(
        checked=datetime.fromtimestamp(now_ms / 1000, timezone.utc).isoformat(),
        records=len(results),
        hold=len(results) - count,
        verify_terms=count,
        more=page["nextBefore"] is not None,
        items=results,
        note="One page only. Verify scope, eligibility, payer and payment terms separately. No escrow, acceptance or payout inferred.",
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--file", type=Path, help="Saved browse response (offline)")
    inputs.add_argument(
        "--public-read",
        action="store_true",
        help="Read the public open-task preview once",
    )
    p.add_argument("--max-age-days", type=int, default=7)
    p.add_argument(
        "--capability", help="Require this exact, case-sensitive capability tag"
    )
    a = p.parse_args()
    if not 1 <= a.max_age_days <= 365 or (
        a.capability and not CAP.fullmatch(a.capability)
    ):
        p.error("Check the age or capability selector.")
    raw = public_page() if a.public_read else read_file(a.file)
    print(
        json.dumps(
            assess(
                decode(raw),
                int(datetime.now(timezone.utc).timestamp() * 1000),
                a.max_age_days,
                a.capability,
            ),
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, ArithmeticError, RecursionError):
        print(
            "No reliable report. Check the filtered browse response, connection or file size. No task was claimed.",
            file=sys.stderr,
        )
        raise SystemExit(2)
