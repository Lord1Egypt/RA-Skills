#!/usr/bin/env python3
"""Resolve a counterparty from already authorized query results."""

import json
import sys
import unicodedata


def normalize(value, *, identifier=False):
    if not isinstance(value, str):
        return ""
    value = unicodedata.normalize("NFKC", value).casefold()
    return ("" if identifier else " ").join(value.split())


def match_counterparty(request):
    name = normalize(request.get("name"))
    identifier = normalize(request.get("identifier"), identifier=True)
    records = request.get("records")
    if not (name or identifier) or not isinstance(records, list):
        raise ValueError("provide name or identifier and a records array")

    seen_by_id = {}
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("each candidate must be an object")
        record_id = record.get("oppositeId")
        if not isinstance(record_id, str) or not record_id.strip():
            raise ValueError("each candidate must have a string oppositeId")
        names, identifiers = seen_by_id.setdefault(record_id, (set(), set()))
        record_name = normalize(record.get("corpName"))
        record_identifier = normalize(record.get("unifiedIdentifier"), identifier=True)
        if record_name:
            names.add(record_name)
        if record_identifier:
            identifiers.add(record_identifier)

    exact_ids, candidate_ids, inconsistent_ids = set(), set(), set()
    for record_id, (names, identifiers) in seen_by_id.items():
        if (not name or name in names) and (not identifier or identifier in identifiers):
            exact_ids.add(record_id)
        if identifier in identifiers or (name and any(n.startswith(name) for n in names)):
            candidate_ids.add(record_id)
        if len(names) > 1 or len(identifiers) > 1:
            inconsistent_ids.add(record_id)

    if request.get("complete") is not True:
        status, ids = "incomplete", candidate_ids
    elif inconsistent_ids & (exact_ids or candidate_ids):
        status, ids = "inconsistent", inconsistent_ids & (exact_ids or candidate_ids)
    elif len(exact_ids) == 1:
        status, ids = "exact", exact_ids
    elif exact_ids:
        status, ids = "choose", exact_ids
    elif name and identifier and candidate_ids:
        status, ids = "conflict", candidate_ids
    else:
        status, ids = ("choose" if candidate_ids else "none"), candidate_ids
    return {"status": status, "candidateIds": sorted(ids)}


def main():
    try:
        request = json.load(sys.stdin)
        if not isinstance(request, dict):
            raise ValueError("expected a JSON object")
        result = match_counterparty(request)
    except ValueError as error:
        sys.exit(str(error))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
