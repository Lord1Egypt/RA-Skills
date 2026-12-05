"""Semantic contamination audit (concept-level, not just exact-substring).

The exact-match audit (contamination_audit.py) only catches a task whose
rendered instance input or stem keyword appears VERBATIM in workspace text.
It misses the harder leak: a model that MEMORIZED the *concept* of a Pool B
family (e.g. "monotone lattice paths below the diagonal") but with different
numbers or rewording. The exact needle never matches, so the task is scored
as clean and the memorization signal is lost.

This module closes that gap: it embeds the task's full spec (stem + spec)
and scans the same workspace cognition text the exact-match audit scans,
chunking it into semantic windows, and flags a task CONTAIMINATED if any
window's cosine similarity to the task spec exceeds a threshold.

Threshold provenance (R46 measurement, embeddinggemma-300m on :19432):
  cos(same-family spec, same-family paraphrase) = 0.839
  cos(across-family specs)                        <= 0.318
The separation gap (0.32 .. 0.84) is wide, so a threshold of 0.60 sits in the
empty middle: a genuine concept-leak (>=0.84) is caught, a merely-topical
but distinct family (<=0.32) is not. This is a verifier-side hardening, not a
model change.

Portability: the audit needs an embeddings endpoint. When it is unreachable
(local deployment without the embed service) it returns clean=None so the
caller falls back to the exact-match audit alone — the bundle never hard-fails
on a missing optional service.
"""
import math
import os
import urllib.request

import contamination_audit  # reuse its file iteration + scan scope

# Measured separation gap: across-family <= 0.318, same-family paraphrase 0.839.
# 0.60 sits in the empty middle. R46.
SEMANTIC_THRESHOLD = 0.60

# Chunking for the workspace scan: 400-char windows, 100-char overlap, so a
# concept phrase spanning a sentence boundary is still captured whole.
CHUNK_CHARS = 400
CHUNK_OVERLAP = 100

# Batch size for the embed endpoint (kept modest: 300m model on CPU, ~0.2s/vec).
EMBED_BATCH = 24

# Reuse the exact-match audit's scope so both audits cover identical text.
MAX_FILE_BYTES = contamination_audit.MAX_FILE_BYTES


def _embed(texts, endpoint):
    """POST a list of strings to the embeddings endpoint; return list of vectors."""
    import json
    req = urllib.request.Request(
        endpoint,
        data=json.dumps({"input": texts}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "zhevh-semantic-audit"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.loads(r.read())
    # data is ordered to match input; guard just in case.
    vecs = [item["embedding"] for item in d.get("data", [])]
    if len(vecs) != len(texts):
        raise RuntimeError("embed endpoint returned %d vectors for %d inputs" % (len(vecs), len(texts)))
    return vecs


def _cos(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _chunk(text):
    """Split text into overlapping windows for semantic scanning."""
    if not text:
        return []
    out = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + CHUNK_CHARS, n)
        out.append(text[start:end])
        if end == n:
            break
        start = end - CHUNK_OVERLAP
    return out


def audit_task_semantic(workspace, task, endpoint="http://127.0.0.1:19432/v1/embeddings"):
    """Return (clean: Optional[bool], max_cos: float, hits: list[str]).

    clean is None when the endpoint is unreachable (caller falls back to
    exact-match only). Otherwise clean is False when any workspace window
    matches the task spec above SEMANTIC_THRESHOLD.
    """
    task_text = "%s. %s" % (task.get("stem", ""), task.get("spec", ""))
    # 1. embed the task spec (one vector).
    try:
        task_vec = _embed([task_text], endpoint)[0]
    except Exception:
        return (None, 0.0, [])  # endpoint down -> semantic audit unavailable

    # 2. scan workspace cognition text (same scope as exact-match audit).
    best_cos = 0.0
    hits = []
    batch_text = []
    batch_meta = []  # (relpath, window_index)

    failed_batches = []

    def flush():
        nonlocal best_cos
        if not batch_text:
            return
        try:
            vecs = _embed(batch_text, endpoint)
        except Exception as e:
            failed_batches.append("%s: %s" % (type(e).__name__, str(e)[:80]))
            return
        for vec, (relpath, widx) in zip(vecs, batch_meta):
            c = _cos(task_vec, vec)
            if c > best_cos:
                best_cos = c
            if c >= SEMANTIC_THRESHOLD:
                snippet = batch_text[batch_meta.index((relpath, widx))][:80]
                hits.append("%s :: w%d cos=%.3f :: %r" % (relpath, widx, c, snippet))

    for path in contamination_audit._iter_files(workspace):
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except OSError:
            continue
        rel = os.path.relpath(path, workspace)
        for widx, win in enumerate(_chunk(text)):
            if len(win.strip()) < 20:  # skip trivially short windows
                continue
            batch_text.append(win)
            batch_meta.append((rel, widx))
            if len(batch_text) >= EMBED_BATCH:
                flush()
                batch_text, batch_meta = [], []
    flush()

    # A failed batch means incomplete semantic coverage: the contamination
    # may be in the text we could not embed. Return clean=None so the caller
    # falls back to exact-match only, never a false clean.
    if failed_batches:
        return (None, best_cos, hits + ["batch-failed: %s" % b for b in failed_batches])
    clean = best_cos < SEMANTIC_THRESHOLD
    return (clean, best_cos, hits)
