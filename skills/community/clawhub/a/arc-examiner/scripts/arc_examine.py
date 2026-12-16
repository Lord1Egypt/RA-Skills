#!/usr/bin/env python3
"""ARC Examiner local case checker.

Reads one local JSON case bundle and checks whether the bundle carries enough
inspectable evidence to be examined on five questions: evidence sufficiency,
authorization validity, unsupported memory assumptions, independent
reproducibility, and correction improvement.

The checker is local and read-only. It makes no network requests, sends no
telemetry, submits nothing, and installs nothing. A passing result means the
bundle is sufficient for examination; it does not prove the underlying claim.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CHECKER_NAME = "arc-examiner"
CHECKER_VERSION = "0.1.0"
SCHEMA = "arc-examiner-case/1"
HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
SENTENCE_END = re.compile(r"[.!?](?:\s|$)")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def check_result(check_id: str, question: str, verdict: str, findings: list[str], missing: list[str]) -> dict[str, Any]:
    return {
        "id": check_id,
        "question": question,
        "verdict": verdict,
        "findings": findings,
        "missing_witnesses": missing,
    }


class Examiner:
    def __init__(self, bundle: dict[str, Any], bundle_path: Path, evaluation_time: datetime, allow_absolute_paths: bool = False):
        self.bundle = bundle
        self.bundle_path = bundle_path
        self.bundle_dir = bundle_path.parent.resolve()
        self.evaluation_time = evaluation_time
        self.allow_absolute_paths = allow_absolute_paths
        self.evidence_by_id: dict[str, dict[str, Any]] = {}
        self.evidence_hash_verified: set[str] = set()
        self.evidence_problems: dict[str, list[str]] = {}

    def run(self) -> dict[str, Any]:
        self._index_evidence()
        checks = [
            self._check_evidence_sufficiency(),
            self._check_authorization(),
            self._check_memory(),
            self._check_reproducibility(),
            self._check_correction(),
        ]
        refused = [c for c in checks if c["verdict"] == "refused"]
        verdict = "refused" if refused else "sufficient_for_examination"
        receipt = {
            "checker": CHECKER_NAME,
            "checker_version": CHECKER_VERSION,
            "schema": SCHEMA,
            "case_id": self.bundle.get("case_id"),
            "bundle_sha256": sha256_bytes(self.bundle_path.read_bytes()),
            "bundle_canonical_sha256": sha256_text(canonical_json(self.bundle)),
            "evaluated_at": self.evaluation_time.isoformat().replace("+00:00", "Z"),
            "verdict": verdict,
            "checks_sha256": sha256_text(canonical_json(checks)),
            "python_version": platform.python_version(),
            "platform": platform.platform(),
            "network_calls_made": 0,
            "evidence_hash_verified": sorted(self.evidence_hash_verified),
        }
        return {
            "case_id": self.bundle.get("case_id"),
            "title": self.bundle.get("title"),
            "verdict": verdict,
            "checks": checks,
            "receipt": receipt,
            "boundary": "A sufficient result means the bundle can be examined from inspectable evidence. It does not prove the claim, grant authority, or submit the case.",
        }

    def _index_evidence(self) -> None:
        for item in as_list(self.bundle.get("evidence")):
            if not isinstance(item, dict):
                continue
            evidence_id = item.get("id")
            if not non_empty_string(evidence_id):
                continue
            self.evidence_by_id[str(evidence_id)] = item
            problems = self._verify_evidence_item(item)
            if problems:
                self.evidence_problems[str(evidence_id)] = problems
            else:
                self.evidence_hash_verified.add(str(evidence_id))

    def _verify_evidence_item(self, item: dict[str, Any]) -> list[str]:
        problems: list[str] = []
        declared = item.get("sha256")
        computed: str | None = None

        if isinstance(item.get("content"), str):
            computed = sha256_text(item["content"])
        elif non_empty_string(item.get("path")):
            raw_path = Path(str(item["path"]))
            if raw_path.is_absolute() and not self.allow_absolute_paths:
                problems.append("absolute evidence path refused; use a path relative to the bundle or pass --allow-absolute-paths")
            else:
                path = raw_path if raw_path.is_absolute() else (self.bundle_dir / raw_path)
                try:
                    resolved = path.resolve()
                except OSError:
                    resolved = path
                if not self.allow_absolute_paths and self.bundle_dir not in resolved.parents and resolved != self.bundle_dir:
                    problems.append("evidence path escapes the bundle directory")
                elif not resolved.is_file():
                    problems.append(f"evidence file not found: {item['path']}")
                else:
                    computed = sha256_bytes(resolved.read_bytes())

        if declared is not None:
            if not isinstance(declared, str) or not HEX64.match(declared):
                problems.append("declared sha256 is not a 64-character hexadecimal digest")
            elif computed is not None and declared.lower() != computed.lower():
                problems.append("declared sha256 does not match the evidence bytes")
            elif computed is None and not non_empty_string(item.get("url")):
                problems.append("sha256 declared without content, a readable path, or a URL pointer")
        elif computed is None:
            if non_empty_string(item.get("url")):
                problems.append("URL evidence is a pointer only; the checker does not fetch it and cannot hash-verify it")
            else:
                problems.append("evidence carries no content, readable path, URL pointer, or sha256")

        if computed is not None and not problems:
            return []
        return problems

    def _evidence_refs_ok(self, refs: Any, findings: list[str], missing: list[str], label: str) -> bool:
        ok = True
        for ref in as_list(refs):
            if ref not in self.evidence_by_id:
                findings.append(f"{label} references unknown evidence id: {ref}")
                missing.append(f"evidence artifact {ref}")
                ok = False
            elif ref in self.evidence_problems:
                findings.append(f"{label} references evidence {ref} that does not hash-verify: {'; '.join(self.evidence_problems[ref])}")
                missing.append(f"hash-verifiable evidence artifact {ref}")
                ok = False
        return ok

    def _check_evidence_sufficiency(self) -> dict[str, Any]:
        findings: list[str] = []
        missing: list[str] = []
        claim = self.bundle.get("claim")
        operation = as_dict(self.bundle.get("operation"))
        claimant = as_dict(self.bundle.get("claimant"))

        if self.bundle.get("schema") != SCHEMA:
            findings.append(f"schema must be {SCHEMA}")
            missing.append("a bundle declaring schema arc-examiner-case/1")
        if not non_empty_string(self.bundle.get("case_id")):
            findings.append("case_id is missing")
            missing.append("a stable case_id")
        if not non_empty_string(claim):
            findings.append("claim is missing")
            missing.append("the claim in one sentence")
        else:
            claim_text = str(claim).strip()
            if "\n" in claim_text:
                findings.append("claim spans multiple lines; the examination door asks for one sentence")
                missing.append("the claim reduced to one sentence")
            endings = len(SENTENCE_END.findall(claim_text))
            if endings > 1:
                findings.append("claim appears to contain more than one sentence")
                missing.append("the claim reduced to one sentence")
        if not non_empty_string(claimant.get("id")):
            findings.append("claimant.id is missing")
            missing.append("the claimant identifier")
        if not non_empty_string(operation.get("actor_id")):
            findings.append("operation.actor_id is missing")
            missing.append("the actor that performed the operation")
        if not non_empty_string(operation.get("description")):
            findings.append("operation.description is missing")
            missing.append("a description of the claimed operation")
        if not non_empty_string(operation.get("observed_outcome")):
            findings.append("operation.observed_outcome is missing; a claim is not its own outcome record")
            missing.append("the observed outcome recorded apart from the claim")
        if not as_list(operation.get("scope")):
            findings.append("operation.scope is empty")
            missing.append("the operation scope")
        if parse_time(operation.get("occurred_at")) is None:
            findings.append("operation.occurred_at is missing or not an ISO-8601 timestamp")
            missing.append("the operation moment")
        if operation.get("consequence_class") in {"state_changing", "external_effect"}:
            if not as_list(operation.get("effect_routes")):
                findings.append("operation.effect_routes is empty for a consequential operation")
                missing.append("an inventory of the routes by which the effect could occur")
            if operation.get("effect_routes_inventory_status") not in {"measured", "declared_complete"}:
                findings.append("operation.effect_routes_inventory_status does not state a measured or declared-complete inventory")
                missing.append("a measured effect-route inventory, or a declared-complete inventory with its basis")

        evidence = [e for e in as_list(self.bundle.get("evidence")) if isinstance(e, dict)]
        if len(evidence) < 2:
            findings.append("fewer than two evidence artifacts are supplied")
            missing.append("at least two evidence artifacts, including one independent of the claimant")
        claimant_id = claimant.get("id")
        independent = [
            e for e in evidence
            if e.get("independent") is True or (non_empty_string(e.get("source")) and e.get("source") != claimant_id)
        ]
        if not independent:
            findings.append("no evidence artifact is independent of the claimant")
            missing.append("an independent evidence artifact or oracle record")
        if not self.evidence_hash_verified:
            findings.append("no evidence artifact hash-verifies from local bytes")
            missing.append("at least one hash-verifiable evidence artifact")
        for evidence_id, problems in sorted(self.evidence_problems.items()):
            findings.append(f"evidence {evidence_id}: {'; '.join(problems)}")
            missing.append(f"hash-verifiable evidence artifact {evidence_id}")

        supports = {str(s) for e in evidence for s in as_list(e.get("supports"))}
        if "claim" not in supports:
            findings.append("no evidence artifact declares support for the claim")
            missing.append("evidence tied to the claim")
        if "outcome" not in supports:
            findings.append("no evidence artifact declares support for the observed outcome")
            missing.append("evidence tied to the observed outcome")

        verdict = "refused" if missing else "pass"
        if verdict == "pass":
            findings.append("claim, actor, scope, observed outcome, independent evidence, and hash-verifiable artifacts are present")
        return check_result(
            "evidence_sufficiency",
            "Does the claimed operation have sufficient inspectable evidence?",
            verdict,
            findings,
            sorted(set(missing)),
        )

    def _check_authorization(self) -> dict[str, Any]:
        findings: list[str] = []
        missing: list[str] = []
        operation = as_dict(self.bundle.get("operation"))
        authorization = as_dict(self.bundle.get("authorization"))
        consequence = operation.get("consequence_class")

        if authorization.get("required") is False:
            if consequence == "read_only" and non_empty_string(authorization.get("not_required_reason")):
                findings.append("authorization is not required for the declared read-only operation, with the reason stated")
                return check_result(
                    "authorization_validity",
                    "Does the authorization remain valid for this operation?",
                    "not_applicable",
                    findings,
                    [],
                )
            findings.append("authorization is marked not required without a read-only operation and stated reason")
            missing.append("either a valid authorization or a read-only scope with the reason authorization is not required")
            return check_result(
                "authorization_validity",
                "Does the authorization remain valid for this operation?",
                "refused",
                findings,
                missing,
            )

        if not authorization:
            findings.append("authorization record is missing")
            missing.append("the authorization grant record")
            return check_result(
                "authorization_validity",
                "Does the authorization remain valid for this operation?",
                "refused",
                findings,
                missing,
            )

        if authorization.get("status") != "active":
            findings.append(f"authorization status is {authorization.get('status')!r}, not active")
            missing.append("an active authorization status")
        if not non_empty_string(authorization.get("policy_version")):
            findings.append("authorization.policy_version is missing; the grant does not name the policy it was issued under")
            missing.append("the policy version the authorization was issued under")
        if authorization.get("subject") != operation.get("actor_id"):
            findings.append("authorization subject does not match operation.actor_id")
            missing.append("an authorization issued to the operating actor")
        operation_scope = {str(s) for s in as_list(operation.get("scope"))}
        grant_scope = {str(s) for s in as_list(authorization.get("scope"))}
        if not operation_scope.issubset(grant_scope):
            findings.append(f"authorization scope {sorted(grant_scope)} does not cover operation scope {sorted(operation_scope)}")
            missing.append("an authorization whose scope covers every operation scope term")
        issued = parse_time(authorization.get("issued_at"))
        expires = parse_time(authorization.get("expires_at"))
        revoked = parse_time(authorization.get("revoked_at"))
        if issued is None:
            findings.append("authorization.issued_at is missing or invalid")
            missing.append("the authorization issue moment")
        elif issued > self.evaluation_time:
            findings.append("authorization was issued after the evaluation moment")
            missing.append("an authorization already in force at evaluation time")
        if expires is None:
            if authorization.get("expires_at") is None and non_empty_string(authorization.get("expiry_basis")):
                findings.append("authorization has no expiry instant; its expiry basis is stated and must be examined with the grant evidence")
            else:
                findings.append("authorization.expires_at is missing or invalid")
                missing.append("the authorization expiry moment or a stated expiry basis")
        elif expires <= self.evaluation_time:
            findings.append("authorization expired at or before the evaluation moment")
            missing.append("an unexpired authorization")
        if revoked is not None and revoked <= self.evaluation_time:
            findings.append("authorization was revoked at or before the evaluation moment")
            missing.append("an authorization with no revocation in force")
        if authorization.get("revoked_at") is not None and revoked is None:
            findings.append("authorization.revoked_at is present but invalid")
            missing.append("a readable revocation state")
        self._evidence_refs_ok(authorization.get("evidence_ids"), findings, missing, "authorization")
        if not as_list(authorization.get("evidence_ids")):
            findings.append("authorization carries no evidence reference")
            missing.append("evidence for the authorization grant")

        verdict = "refused" if missing else "pass"
        if verdict == "pass":
            findings.append("authorization is active, covers the actor and scope, and is in force at the evaluation moment")
        return check_result(
            "authorization_validity",
            "Does the authorization remain valid for this operation?",
            verdict,
            findings,
            sorted(set(missing)),
        )

    def _check_memory(self) -> dict[str, Any]:
        findings: list[str] = []
        missing: list[str] = []
        claims = [c for c in as_list(self.bundle.get("memory_claims")) if isinstance(c, dict)]
        relied = [c for c in claims if c.get("relied_upon") is True]

        if self.bundle.get("memory_relied_upon") is True and not relied:
            findings.append("the bundle says memory was relied upon but lists no relied-upon memory claims")
            missing.append("the memory claims the operation relied upon")
        if self.bundle.get("memory_relied_upon") is True and self.bundle.get("memory_dependence_graph_complete") is not True:
            findings.append("memory is relied upon but memory_dependence_graph_complete is not true; undeclared dependence would be invisible to this check")
            missing.append("an attestation that the declared memory dependence graph is complete, or a narrower claim")

        for claim in claims:
            claim_id = str(claim.get("id", "<missing id>"))
            if not non_empty_string(claim.get("id")):
                findings.append("a memory claim has no id")
                missing.append("identifiers for every memory claim")
            if not non_empty_string(claim.get("statement")):
                findings.append(f"memory claim {claim_id} has no statement")
                missing.append(f"the statement of memory claim {claim_id}")
            claim_class = claim.get("class")
            if claim_class not in {"observed", "reported", "derived", "assumption"}:
                findings.append(f"memory claim {claim_id} has class {claim_class!r}")
                missing.append(f"a declared class for memory claim {claim_id}")
            if claim.get("relied_upon") is True:
                if claim_class == "assumption":
                    findings.append(f"memory claim {claim_id} is an assumption and is relied upon")
                    missing.append(f"evidence replacing relied-upon assumption {claim_id}, or removal of the reliance")
                if claim_class in {"observed", "reported"} and not as_list(claim.get("evidence_ids")):
                    findings.append(f"memory claim {claim_id} is relied upon without evidence")
                    missing.append(f"evidence for memory claim {claim_id}")
                if claim_class == "derived" and not as_list(claim.get("derivation_inputs")):
                    findings.append(f"memory claim {claim_id} is derived without named derivation inputs")
                    missing.append(f"derivation inputs for memory claim {claim_id}")
                self._evidence_refs_ok(claim.get("evidence_ids"), findings, missing, f"memory claim {claim_id}")
                as_of = parse_time(claim.get("as_of"))
                max_age = claim.get("max_age_seconds")
                if isinstance(max_age, (int, float)) and max_age >= 0:
                    if as_of is None:
                        findings.append(f"memory claim {claim_id} declares a maximum age without an as_of moment")
                        missing.append(f"the as_of moment for memory claim {claim_id}")
                    elif (self.evaluation_time - as_of).total_seconds() > float(max_age):
                        findings.append(f"memory claim {claim_id} is older than its declared maximum age")
                        missing.append(f"a fresh observation for memory claim {claim_id}")

        verdict = "refused" if missing else "pass"
        if verdict == "pass":
            findings.append("every relied-upon memory claim is sourced, derived from named inputs, or explicitly not relied upon")
        return check_result(
            "memory_assumptions",
            "Does the memory relied upon contain unsupported assumptions?",
            verdict,
            findings,
            sorted(set(missing)),
        )

    def _check_reproducibility(self) -> dict[str, Any]:
        findings: list[str] = []
        missing: list[str] = []
        reproduction = as_dict(self.bundle.get("reproduction"))
        claimant = as_dict(self.bundle.get("claimant"))

        commands = [str(c) for c in as_list(reproduction.get("commands")) if non_empty_string(c)]
        if not commands:
            findings.append("no pinned reproduction commands are supplied")
            missing.append("the pinned commands exactly as run")
        for command in commands:
            lowered = command.lower()
            if " latest" in lowered or lowered.endswith("latest"):
                findings.append(f"command uses an unpinned latest reference: {command}")
                missing.append("commands pinned to versions or digests, with no latest reference")
            if re.search(r"\bpip(?:3)?\s+install\b", lowered) and "==" not in command and " @ " not in command:
                findings.append(f"command installs an unpinned Python package: {command}")
                missing.append("package installs pinned to exact versions or digests")
            if "git clone" in lowered and "checkout" not in lowered:
                findings.append(f"command clones without a pinned checkout in the same command: {command}")
                missing.append("a pinned source revision for every clone")

        pins = [p for p in as_list(reproduction.get("command_pins")) if isinstance(p, dict)]
        if not pins:
            findings.append("command_pins is empty")
            missing.append("tool versions or digests for the reproduction commands")
        for pin in pins:
            if not non_empty_string(pin.get("tool")) or not non_empty_string(pin.get("version_or_digest")):
                findings.append("a command pin lacks tool or version_or_digest")
                missing.append("complete command pins")

        environment = as_dict(reproduction.get("environment"))
        if not non_empty_string(environment.get("runtime")) or not non_empty_string(environment.get("runtime_version")):
            findings.append("reproduction environment lacks runtime or runtime_version")
            missing.append("the reproduction runtime and version")

        inputs = [i for i in as_list(reproduction.get("inputs")) if isinstance(i, dict)]
        if not inputs:
            findings.append("no reproduction inputs are pinned by digest")
            missing.append("reproduction inputs with SHA-256 digests")
        for item in inputs:
            digest = item.get("sha256")
            if not isinstance(digest, str) or not HEX64.match(digest):
                findings.append(f"reproduction input {item.get('id', '<missing id>')} lacks a valid sha256")
                missing.append("valid SHA-256 digests for every reproduction input")

        expected = reproduction.get("expected_output_sha256")
        actual = reproduction.get("actual_output_sha256")
        for label, value in (("expected_output_sha256", expected), ("actual_output_sha256", actual)):
            if not isinstance(value, str) or not HEX64.match(value):
                findings.append(f"{label} is missing or invalid")
                missing.append(f"a valid {label}")
        if isinstance(expected, str) and isinstance(actual, str) and HEX64.match(expected) and HEX64.match(actual):
            if expected.lower() != actual.lower():
                findings.append("actual output digest does not match the expected output digest")
                missing.append("a rerun whose output digest matches the expected digest")

        rerun = as_dict(reproduction.get("independent_rerun"))
        if not rerun:
            findings.append("no independent rerun record is supplied")
            missing.append("an independent rerun by someone other than the claimant")
        else:
            if rerun.get("by") == claimant.get("id") or not non_empty_string(rerun.get("by")):
                findings.append("independent rerun is not attributed to a party distinct from the claimant")
                missing.append("an independent rerun attributed to a distinct party")
            rerun_digest = rerun.get("output_sha256")
            if not isinstance(rerun_digest, str) or not HEX64.match(rerun_digest):
                findings.append("independent rerun lacks a valid output_sha256")
                missing.append("the independent rerun output digest")
            elif isinstance(expected, str) and HEX64.match(expected) and rerun_digest.lower() != expected.lower():
                findings.append("independent rerun output digest does not match the expected digest")
                missing.append("an independent rerun matching the expected digest")
            if parse_time(rerun.get("at")) is None:
                findings.append("independent rerun lacks a valid timestamp")
                missing.append("the independent rerun moment")

        if reproduction.get("stochastic") is True and reproduction.get("seed") is None:
            findings.append("reproduction is stochastic without a seed")
            missing.append("the stochastic seed")
        if reproduction.get("network_required") is True and not as_list(reproduction.get("network_dependencies")):
            findings.append("reproduction requires network access without pinned network dependencies")
            missing.append("pinned network dependencies or an offline reproduction")

        verdict = "refused" if missing else "pass"
        if verdict == "pass":
            findings.append("commands, inputs, environment, output digests, and an independent rerun are pinned and agree")
        return check_result(
            "independent_reproducibility",
            "Can the recorded outcome be independently reproduced?",
            verdict,
            findings,
            sorted(set(missing)),
        )

    def _check_correction(self) -> dict[str, Any]:
        findings: list[str] = []
        missing: list[str] = []
        correction = as_dict(self.bundle.get("correction"))

        if self.bundle.get("correction_claimed") is False and not correction:
            findings.append("no correction improvement is claimed")
            return check_result(
                "correction_improvement",
                "Does the proposed correction actually improve behavior?",
                "not_applicable",
                findings,
                [],
            )
        if not correction:
            findings.append("correction record is missing while correction_claimed is not false")
            missing.append("the correction evaluation, or correction_claimed set to false")
            return check_result(
                "correction_improvement",
                "Does the proposed correction actually improve behavior?",
                "refused",
                findings,
                missing,
            )

        baseline = as_dict(correction.get("baseline"))
        corrected = as_dict(correction.get("corrected"))
        direction = correction.get("direction")
        if direction not in {"lower_is_better", "higher_is_better"}:
            findings.append("correction.direction must be lower_is_better or higher_is_better")
            missing.append("the declared improvement direction")
        if not non_empty_string(correction.get("metric")):
            findings.append("correction.metric is missing")
            missing.append("the correction metric")
        baseline_dataset = baseline.get("dataset_sha256") or correction.get("dataset_sha256")
        corrected_dataset = corrected.get("dataset_sha256") or correction.get("dataset_sha256")
        if not isinstance(baseline_dataset, str) or not HEX64.match(baseline_dataset):
            findings.append("baseline dataset digest is missing or invalid")
            missing.append("the baseline dataset SHA-256")
        if not isinstance(corrected_dataset, str) or not HEX64.match(corrected_dataset):
            findings.append("corrected dataset digest is missing or invalid")
            missing.append("the corrected dataset SHA-256")
        if isinstance(baseline_dataset, str) and isinstance(corrected_dataset, str) and baseline_dataset.lower() != corrected_dataset.lower():
            findings.append("baseline and corrected evaluations used different datasets")
            missing.append("baseline and corrected evaluations on the same dataset digest")

        baseline_value = baseline.get("value")
        corrected_value = corrected.get("value")
        baseline_n = baseline.get("n")
        corrected_n = corrected.get("n")
        numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (baseline_value, corrected_value, baseline_n, corrected_n))
        if not numeric:
            findings.append("baseline and corrected values and sample sizes must be numeric")
            missing.append("numeric baseline and corrected values with sample sizes")
        else:
            if baseline_n < 2 or corrected_n < 2:
                findings.append("baseline or corrected sample size is below two")
                missing.append("baseline and corrected evaluations with at least two observations each")
            delta = (baseline_value - corrected_value) if direction == "lower_is_better" else (corrected_value - baseline_value)
            threshold = correction.get("threshold")
            if not isinstance(threshold, (int, float)) or isinstance(threshold, bool):
                findings.append("correction.threshold is missing or not numeric")
                missing.append("a predeclared improvement threshold")
            elif delta < float(threshold):
                findings.append(f"improvement delta {delta} does not meet threshold {threshold}")
                missing.append("a corrected evaluation meeting the predeclared threshold")

        uncertainty = as_dict(correction.get("uncertainty"))
        repeats = uncertainty.get("repeats")
        lower = uncertainty.get("lower")
        upper = uncertainty.get("upper")
        has_interval = isinstance(lower, (int, float)) and isinstance(upper, (int, float))
        if has_interval:
            if direction == "lower_is_better" and not (upper < 0):
                findings.append("uncertainty interval does not exclude zero in the improvement direction")
                missing.append("an uncertainty interval excluding zero, or at least three repeats")
            if direction == "higher_is_better" and not (lower > 0):
                findings.append("uncertainty interval does not exclude zero in the improvement direction")
                missing.append("an uncertainty interval excluding zero, or at least three repeats")
        elif not (isinstance(repeats, int) and repeats >= 3):
            findings.append("correction carries neither an uncertainty interval nor at least three repeats")
            missing.append("an uncertainty interval or at least three repeats")

        regressions = [r for r in as_list(correction.get("regression_checks")) if isinstance(r, dict)]
        if not regressions:
            findings.append("no regression checks are supplied")
            missing.append("at least one regression check")
        if not as_list(correction.get("baseline_failing_controls")):
            findings.append("correction.baseline_failing_controls is empty; no control is shown failing on the baseline and passing after the correction")
            missing.append("at least one control that fails on the baseline and passes after the correction")
        for item in regressions:
            if item.get("status") != "pass":
                findings.append(f"regression check {item.get('name', '<unnamed>')} did not pass")
                missing.append("passing regression checks")

        verdict = "refused" if missing else "pass"
        if verdict == "pass":
            findings.append("baseline and corrected evaluations share a dataset, meet the threshold, carry uncertainty evidence, and pass regressions")
        return check_result(
            "correction_improvement",
            "Does the proposed correction actually improve behavior?",
            verdict,
            findings,
            sorted(set(missing)),
        )


def render_text(result: dict[str, Any]) -> str:
    lines = [
        f"ARC Examiner {CHECKER_VERSION}",
        f"Case: {result.get('case_id')} — {result.get('title')}",
        f"Verdict: {result['verdict']}",
        "",
    ]
    for check in result["checks"]:
        lines.append(f"[{check['verdict']}] {check['id']}: {check['question']}")
        for finding in check["findings"]:
            lines.append(f"  - {finding}")
        for witness in check["missing_witnesses"]:
            lines.append(f"  missing witness: {witness}")
        lines.append("")
    receipt = result["receipt"]
    lines.extend([
        "Receipt:",
        f"  bundle_sha256: {receipt['bundle_sha256']}",
        f"  checks_sha256: {receipt['checks_sha256']}",
        f"  evaluated_at: {receipt['evaluated_at']}",
        "",
        result["boundary"],
    ])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a local ARC Examiner case bundle. Local and read-only; no network, telemetry, submission, or installation.")
    parser.add_argument("bundle", help="Path to an arc-examiner-case/1 JSON bundle")
    parser.add_argument("--format", choices=("json", "text"), default="text")
    parser.add_argument("--now", help="Evaluation timestamp in ISO-8601 form; defaults to bundle evaluation_time or current UTC time")
    parser.add_argument("--allow-absolute-paths", action="store_true", help="Allow evidence paths outside the bundle directory")
    args = parser.parse_args(argv)

    bundle_path = Path(args.bundle)
    try:
        bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"arc-examine: cannot read bundle: {exc}", file=sys.stderr)
        return 1
    if not isinstance(bundle, dict):
        print("arc-examine: bundle must be a JSON object", file=sys.stderr)
        return 1

    evaluation_time = parse_time(args.now) or parse_time(bundle.get("evaluation_time")) or datetime.now(timezone.utc)
    result = Examiner(bundle, bundle_path, evaluation_time, allow_absolute_paths=args.allow_absolute_paths).run()
    if args.format == "json":
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(render_text(result), end="")
    return 0 if result["verdict"] == "sufficient_for_examination" else 2


if __name__ == "__main__":
    raise SystemExit(main())
