"""Offline projection of ClawTrim's recorded Grafana lab, with exact policy matching."""
from hashlib import sha256
import json
from pathlib import Path

MAX_BYTES = 4096
CODES = {"APPROVE": 0, "BLOCK": 1, "INVALID": 2, "REVIEW": 3}
EVIDENCE = Path(__file__).resolve().parents[1] / "references" / "grafana.json"
DIGEST = "586f60977044b36a6ba8465c125b77b0e8a8a344288c815dcfd6327656051997"
ALLOW = "          - allow: {method: tools/call, tool: "
DENY_BLOCK = "        deny_rules:"


def load():
    """Read and authenticate the exact bundled bytes before interpreting them."""
    error = "Recorded evidence failed verification."
    try:
        if EVIDENCE.parent.is_symlink() or EVIDENCE.is_symlink() or not EVIDENCE.is_file():
            raise ValueError(error)
        with EVIDENCE.open("rb") as stream:
            raw = stream.read(32769)
    except OSError:
        raise ValueError(error) from None
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError(error)
    return json.loads(raw)


def demo():
    return load()["summary"]


def _row(data, grants):
    for row in data["rows"]:
        if row["candidate"] == grants:
            return row
    raise ValueError("Expected a unique subset of the six recorded read grants.")


def _render(data, row):
    lines = "".join(ALLOW + name + "}\n" for name in row["candidate"])
    return data["template"].replace(DENY_BLOCK, lines + DENY_BLOCK, 1).encode("ascii")


def policy(grants):
    """Return the exact recorded lab policy for a collection of read grant names."""
    data = load()
    if isinstance(grants, (str, bytes)):
        raise ValueError("Expected a collection of grant names.")
    try:
        return _render(data, _row(data, sorted(grants)))
    except TypeError:
        raise ValueError("Expected a collection of grant names.") from None


def _identify(data, raw):
    if raw is None:
        return _row(data, data["summary"]["minimum"])
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES or not raw.isascii():
        raise ValueError("Expected an ASCII lab policy of at most 4096 bytes.")
    # Only normalize CRLF, one optional final newline and a contiguous grant block.
    lines = raw.decode("ascii").replace("\r\n", "\n").removesuffix("\n").split("\n")
    indexes = [i for i, line in enumerate(lines) if line.startswith(ALLOW)]
    if indexes and indexes[-1] - indexes[0] + 1 == len(indexes):
        start, end = indexes[0], indexes[-1] + 1
        lines[start:end] = sorted(lines[start:end])
    grants = [lines[i][len(ALLOW):-1] for i in indexes]
    row = _row(data, grants)
    # The candidate is never parsed as YAML. Compare the entire policy, even when
    # the grant names are known and a trial with those names exists.
    if ("\n".join(lines) + "\n").encode("ascii") != _render(data, row):
        raise ValueError("Unsupported policy. Use the exact recorded Grafana lab template.")
    return row


def review(baseline=None, candidate=None):
    """Reproduce lab.policy_review.Catalog for two recorded policies, offline."""
    data = load()
    summary = data["summary"]
    before = _identify(data, baseline)
    row = _identify(data, candidate)
    minimum = summary["minimum"]
    old, new = set(before["candidate"]), set(row["candidate"])
    added = sorted(new - old)
    excess = sorted(new - set(minimum))
    if row["task"] == "FAIL":
        verdict, reason = "BLOCK", "A required Grafana read was denied."
    elif excess:
        verdict, reason = "REVIEW", "The task passed with unnecessary read access."
    elif added:
        verdict, reason = "REVIEW", "The minimum would grant access absent from the baseline."
    elif row["task"] == "PASS" and row["candidate"] == minimum:
        verdict, reason = "APPROVE", "The recorded minimum passes without adding access."
    else:
        raise ValueError("Unknown task result.")
    return {
        **row, "verdict": verdict, "reason": reason,
        "source": summary["source"], "write_denied": summary["write_denied"],
        "baseline": before["candidate"], "baseline_trial": before["trial"],
        "minimum": minimum, "minimum_trial": summary["minimum_trial"],
        "added": added, "excess": excess, "removed": sorted(old - new),
        "missing": sorted(set(minimum) - new),
    }
