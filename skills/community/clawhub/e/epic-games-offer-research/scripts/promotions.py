#!/usr/bin/env python3
"""Label time windows from one Epic free-promotions response."""
import argparse
import datetime as dt
import json
import sys


def instant(value):
    if not isinstance(value, str):
        raise ValueError("timestamp must be a string")
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp needs a timezone")
    return parsed.astimezone(dt.timezone.utc)


def classify(response, at):
    if response.get("code") != 200:
        raise ValueError("expected a successful Crawlora response")
    elements = response["data"]["Catalog"]["searchStore"]["elements"]
    if not isinstance(elements, list):
        raise ValueError("expected a list of offers")
    rows, invalid = [], 0
    seen = set()
    for offer in elements:
        identity = (offer.get("namespace"), offer.get("id"))
        if not all(identity):
            invalid += 1
            continue
        promotions = offer.get("promotions") or {}
        for group in ("promotionalOffers", "upcomingPromotionalOffers"):
            for block in promotions.get(group) or []:
                for window in block.get("promotionalOffers") or []:
                    try:
                        start, end = instant(window.get("startDate")), instant(window.get("endDate"))
                        if end <= start:
                            raise ValueError("invalid interval")
                    except (ValueError, TypeError, AttributeError):
                        invalid += 1
                        continue
                    key = (*identity, start, end)
                    if key in seen:
                        continue
                    seen.add(key)
                    status = "active" if start <= at < end else "upcoming" if at < start else "expired"
                    if status != "expired":
                        rows.append({"title": offer.get("title"), "namespace": identity[0],
                                     "offer_id": identity[1], "status": status,
                                     "start_utc": start.isoformat(), "end_utc": end.isoformat()})
    return {"as_of_utc": at.isoformat(), "offers": rows, "invalid_windows_or_ids": invalid}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--at", help="Timezone-aware ISO 8601 observation time")
    args = parser.parse_args()
    try:
        at = instant(args.at) if args.at else dt.datetime.now(dt.timezone.utc)
        result = classify(json.load(sys.stdin), at)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Invalid response or time: {error}\n")
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
