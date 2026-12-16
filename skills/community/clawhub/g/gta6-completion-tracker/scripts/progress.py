"""Report gaps in a local GTA VI checklist on stdin, without changing the file."""
import json
import sys


def gaps(checklist):
    if not isinstance(checklist, list) or not checklist:
        raise ValueError("expected a nonempty array of requirements")
    seen = set()
    result = {"met": [], "remaining": [], "unverified": []}
    for row in checklist:
        if not isinstance(row, dict):
            raise ValueError("each requirement must be an object")
        name = row.get("name")
        if not isinstance(name, str) or not name.strip() or name.strip().casefold() in seen:
            raise ValueError("use unique, nonempty requirement names")
        seen.add(name.strip().casefold())
        target = row["required"]
        if type(target) is not int or target < 1:
            raise ValueError("required must be a positive whole number")
        if ("completed" in row) == ("ids" in row):
            raise ValueError("supply exactly one of completed or ids")
        if "ids" in row:
            ids = row["ids"]
            if not isinstance(ids, list) or not all(isinstance(i, str) and i.strip() for i in ids):
                raise ValueError("ids must be an array of nonempty strings")
            count = len({i.strip() for i in ids})
        else:
            count = row["completed"]
        if count is None:
            result["unverified"].append(name)
        elif type(count) is not int or count < 0:
            raise ValueError("completed must be null or a nonnegative whole number")
        elif count >= target:
            result["met"].append(name)
        else:
            result["remaining"].append(dict(name=name, needed=target-count))
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(gaps(json.load(sys.stdin)), ensure_ascii=False))
    except (KeyError, ValueError) as error:
        sys.exit(f"Invalid checklist: {error}")
