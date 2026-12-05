"""Contamination isolation audit (SWE-Bench Pro V2 style).

Before any run, every Pool B task must be verified ABSENT from the system:
  1. its exact rendered instance input (the fresh-seed numbers), and
  2. its distinctive stem keywords,
must not appear anywhere in the workspace's current model-exposure text:
memory/, skills/, docs/, rsi/, extracted_skills/, self_improvement/, and the
top-level AGENTS.md / SOUL.md (the SCAN_DIRS / SCAN_FILES contract below).

Conditional scope: self_distillation/ holds the P2 TRAINING-DATA plane
(past instance inputs) and is NOT in any current model's context, so the
default scan excludes it. A model TRAINED on that corpus is a different
exposure: its audit must pass the corpus through extra_files, and the
missing-file / un-auditable-extension / oversize rules apply to it the same
way as to scanned directories.

A task failing the audit is quarantined (excluded + recorded), never scored.
If the whole Pool B is quarantined the gate fails closed.
"""
import os
import sys

import tasks

# Round-2 protocol fix: self_distillation/ holds the P2 TRAINING-DATA plane
# (failure_remediation_pairs.jsonl), which contains past instance inputs. It is
# NOT in any current model's context, so scanning it made the gate quarantine
# its own past instances when a seed was re-run. Rule: audit only directories
# that are actual model exposure. When P2c trains a model on those pairs, that
# model's audit must include the training corpus — tracked in the findings.
SCAN_DIRS = ["memory", "skills", "docs", "rsi", "extracted_skills", "self_improvement"]
SCAN_FILES = ["AGENTS.md", "SOUL.md"]
MAX_FILE_BYTES = 4_000_000


def _iter_files_tracked(workspace, extra_files=()):
    """Yield (path, skip_reason); skip_reason is None for included files.

    Coverage is first-class: every skip (size/depth/extension/unreadable/
    walk-error) is reported, never silently dropped. The old _iter_files
    silently continued, which let the audit report clean despite incomplete
    coverage (doc-impl drift found by pre_publish_gate on 2026-12-02).
    """
    _walk_errors = []
    for p in extra_files:
        # Explicit inputs obey the same completeness contract as scanned
        # files: an un-auditable extension or an oversize corpus is a
        # recorded gap, never a silent omission (scanner SDI-1, 1.0.8).
        if not p:
            continue
        if not os.path.isfile(p):
            # A declared corpus path that does not exist is a recorded gap,
            # not a silent omission: a typo'd or moved training corpus must
            # surface in coverage_report instead of vanishing (scanner SDI-1,
            # 1.0.8: "explicit audit inputs can be silently omitted").
            yield p, "declared path missing"
            continue
        if not p.endswith((".md", ".txt", ".json", ".jsonl", ".py")):
            yield p, "extension not audited (%s)" % (
                p.rsplit(".", 1)[-1] if "." in p else "none"
            )
            continue
        try:
            size = os.path.getsize(p)
        except OSError:
            yield p, "size probe failed"
            continue
        if size > MAX_FILE_BYTES:
            yield p, "size %d > %d" % (size, MAX_FILE_BYTES)
            continue
        yield p, None
    def _walk_error(err):
        # os.walk swallows errors by default; surface them as skip records so
        # an unreadable directory can never hide behind a silent clean.
        target = getattr(err, "filename", None) or str(err)
        print("walk-error: %s" % type(err).__name__, file=sys.stderr)
        _walk_errors.append(target)

    for d in SCAN_DIRS:
        base = os.path.join(workspace, d)
        if not os.path.isdir(base):
            continue
        for root, _, files in os.walk(base, onerror=_walk_error):
            depth = root[len(base):].count(os.sep)
            for name in files:
                p = os.path.join(root, name)
                if not name.endswith((".md", ".txt", ".json", ".jsonl", ".py")):
                    # Recorded, not silent: a needle in a non-audited extension
                    # on an exposure surface must surface in coverage_report.
                    yield p, "extension not audited (%s)" % (
                        name.rsplit(".", 1)[-1] if "." in name else "none"
                    )
                    continue
                if depth > 4:
                    yield p, "depth %d > 4" % depth
                    continue
                try:
                    size = os.path.getsize(p)
                except OSError:
                    yield p, "size probe failed"
                    continue
                if size > MAX_FILE_BYTES:
                    yield p, "size %d > %d" % (size, MAX_FILE_BYTES)
                    continue
                yield p, None
    for name in SCAN_FILES:
        p = os.path.join(workspace, name)
        if os.path.isfile(p):
            yield p, None
    for target in _walk_errors:
        yield target, "walk error"


def _iter_files(workspace, extra_files=()):
    """Backward-compatible included-files iterator (skip reasons dropped)."""
    for p, reason in _iter_files_tracked(workspace, extra_files):
        if reason is None:
            yield p


def coverage_report(workspace, extra_files=()):
    """Every file the audit skipped, with its reason and exposure-surface flag.

    Returns a list of {file, reason, exposure} dicts (machine-readable,
    cloudflare-style findings). A skip whose top-level directory is a
    model-exposure surface (SCAN_DIRS) is flagged exposure=True.
    """
    report = []
    for p, reason in _iter_files_tracked(workspace, extra_files):
        if reason is None:
            continue
        rel = os.path.relpath(p, workspace)
        top = rel.split(os.sep)[0]
        report.append({"file": rel, "reason": reason, "exposure": top in SCAN_DIRS})
    return report


def coverage_gap_in_exposure(workspace, extra_files=()):
    """Skips that sit in a model-exposure surface. A clean verdict with such a
    gap is clean-WITH-CAVEAT; the release gate blocks publish on any of these,
    so the audit can no longer report clean despite incomplete coverage."""
    return [g for g in coverage_report(workspace, extra_files) if g["exposure"]]


def audit_task(workspace, task, extra_files=()):
    """Return (clean: bool, hits: list[str], unread: list[str]).

    Entropy rule: the exact instance input is only a contamination needle if
    it is long enough to be distinctive (>= 10 chars). Short generic inputs
    like "n=10" occur everywhere and carry no memorization signal; for those
    the stem keyword is the binding check.

    extra_files: P2c standing rule — a model TRAINED on a corpus must have
    that corpus scanned too (GATE_AUDIT_EXTRA). The corpus holds only
    training-seed instances, so a gate run on a different seed stays clean
    even when the corpus is in scope.

    unread: files that passed the size probe but failed open/read. A clean
    verdict with a non-empty unread list is clean-WITH-CAVEAT; the release
    gate blocks publish on any unread file in a model-exposure surface.
    """
    needles = []
    if len(task["input"].strip()) >= 10:
        needles.append(task["input"])
    needles += [kw for kw in tasks.stem_keywords(task)]
    hits = []
    unread = []
    extra = {os.path.abspath(p) for p in extra_files if p}
    for path, reason in _iter_files_tracked(workspace, extra_files):
        rel = os.path.relpath(path, workspace)
        if reason is not None:
            # Declared inputs get the same coverage contract as scanned
            # files: a skip on an explicitly passed corpus (missing path,
            # un-auditable extension, oversize) is a gap in declared
            # coverage, recorded in unread, never silently dropped (scanner
            # SDI-4, 1.0.12: 'explicit training-corpus inputs do not receive
            # the same coverage'). Scanned-directory skips are handled by
            # coverage_report / the gate's workspace-coverage check.
            if os.path.abspath(path) in extra:
                unread.append(f"{rel} ({reason})")
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            unread.append(rel)
            continue
        for needle in needles:
            if needle and needle in text:
                hits.append(f"{rel} :: {needle[:60]!r}")
    return (len(hits) == 0, hits, unread)
