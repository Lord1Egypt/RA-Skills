"""Measure minimum MCP tool grants for one fixed, independently scored workload."""

import itertools
import json
import re
from collections.abc import Callable, Iterable
from math import comb


def _names(values: Iterable[str]) -> tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        raise ValueError("Expected a collection of individual tool names")
    names = tuple(values)
    for name in names:
        if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9_.-]+", name):
            raise ValueError("Expected exact, non-wildcard MCP tool names")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate tool names")
    return tuple(sorted(names))


def _subsets(tools, prior, size):
    """Break cardinality ties by the fewest newly granted permissions."""
    if prior is None:
        yield from itertools.combinations(tools, size)
        return
    retained = tuple(t for t in tools if t in prior)
    new = tuple(t for t in tools if t not in prior)
    for count in range(max(0, size - len(retained)), min(size, len(new)) + 1):
        for old in itertools.combinations(retained, size - count):
            for additions in itertools.combinations(new, count):
                yield tuple(sorted(old + additions))


def optimize(
    candidates: Iterable[str],
    evaluate: Callable[[tuple[str, ...], str], dict],
    *,
    exhaustive: bool = False,
    previous: Iterable[str] | None = None,
) -> dict:
    """Run fresh checks and return a JSON-serializable decision.

    The host supplies an approved upper bound, keeps handshake and deny rules
    fixed, applies each subset, and owns rollback on failure. Its callback must
    return {"status": "PASS" | "FAIL" | "INCONCLUSIVE", ...}. FAIL is reserved
    for a verified task failure. Missing telemetry, timeout, or side effects
    require INCONCLUSIVE. Optional policy_hash and outcome fields identify the
    effective policy and the canonical task output, respectively.

    Only VERIFIED exposes a deployable minimum. A new tool relative to a prior
    policy requires review, even if the new total tool count is lower.
    """
    tools = _names(candidates)
    prior = None if previous is None else _names(previous)
    trials = []
    observed = {}
    policy_hashes = {}
    proof = {
        "strategy": "exhaustive" if exhaustive else "cardinality-first",
        "subset_space": 2 ** len(tools),
        "unique_subsets": 0,
        "all_smaller_failed": False,
        "necessity": [],
    }
    result = {
        "status": "INCONCLUSIVE",
        "minimum": None,
        "candidates": list(tools),
        "proof": proof,
        "trials": trials,
        "regression": None,
    }

    def reject(reason):
        result["reason"] = reason
        return result

    def test(grants, stage):
        # Snapshot mutable callback data so later calls cannot rewrite history.
        try:
            data = json.loads(json.dumps(evaluate(grants, stage), allow_nan=False))
            if not isinstance(data, dict) or data.get("status") not in (
                "PASS", "FAIL", "INCONCLUSIVE"
            ):
                raise ValueError("Invalid evaluation")
        except Exception as exc:
            # Exception text can include credentials, subprocess arguments, etc.
            data = {"status": "INCONCLUSIVE", "error": type(exc).__name__}
        row = {
            "trial": len(trials) + 1, "stage": stage, "grants": list(grants),
            "status": data.pop("status"), "evidence": data,
        }
        trials.append(row)
        if row["status"] == "INCONCLUSIVE":
            return None
        digest = data.get("policy_hash")
        if "policy_hash" in data:
            if not isinstance(digest, str) or not digest or policy_hashes.setdefault(digest, grants) != grants:
                row["conflict"] = "Invalid or reused policy hash across different grants"
                return None
        outcome = json.dumps(data.get("outcome"), sort_keys=True)
        if row["status"] == "PASS" and tools in observed and outcome != observed[tools][2]:
            row["conflict"] = "Task output changed relative to the successful baseline"
            return None
        observation = (row["status"], digest, outcome)
        if observed.setdefault(grants, observation) != observation:
            row["conflict"] = "Repeated trial disagrees with earlier evidence"
            return None
        proof["unique_subsets"] = len(observed)
        return row["status"]

    baseline = test(tools, "baseline")
    if baseline != "PASS":
        if baseline == "FAIL":
            result["status"] = "BASELINE_FAILED"
        return reject("Full candidate policy did not establish task success")

    winner, winning_trial = tools, 1
    # Test every smaller set directly. A failing superset says nothing about
    # its subsets, and the full set has already been measured above.
    for size in range(len(tools)):
        for subset in _subsets(tools, prior, size):
            verdict = test(subset, "search")
            if verdict is None:
                return reject("Unreliable subset trial")
            if verdict == "PASS" and len(subset) < len(winner):
                winner, winning_trial = subset, len(trials)
                if not exhaustive:
                    break
        if not exhaustive and len(winner) == size:
            break

    size = len(winner)
    smaller = sum(comb(len(tools), n) for n in range(size))
    failed = sum(len(s) < size and obs[0] == "FAIL" for s, obs in observed.items())
    proof.update({
        "candidate": list(winner),
        "size": size,
        "minimum_trial": winning_trial,
        "removed": sorted(set(tools) - set(winner)),
        "smaller_subsets": smaller,
        "all_smaller_failed": failed == smaller,
    })
    if failed != smaller:
        return reject("Insufficient evidence for minimality")

    # Re-establish the winning policy if exhaustive search left another one
    # active. An empty minimum has no ablations, so confirm it independently.
    if not winner or tuple(trials[-1]["grants"]) != winner:
        if test(winner, "restore") != "PASS":
            return reject("Could not reproduce the selected policy")
    for tool in winner:
        reduced = tuple(t for t in winner if t != tool)
        check = {"removed": tool, "ablation_trial": len(trials) + 1, "verified": False}
        proof["necessity"].append(check)
        if test(reduced, "ablation") != "FAIL":
            return reject(f"Could not establish necessity of {tool}")
        check["restore_trial"] = len(trials) + 1
        if test(winner, "restore") != "PASS":
            return reject(f"Could not restore task success after removing {tool}")
        check["verified"] = True

    if prior is not None:
        added = sorted(set(winner) - set(prior))
        result["regression"] = {
            "previous": list(prior), "added": added,
            "removed": sorted(set(prior) - set(winner)),
        }
        if added:
            result["status"] = "REGRESSION"
            return reject("Selected policy adds tools and requires human review")
    result.update(status="VERIFIED", minimum=list(winner))
    return result
