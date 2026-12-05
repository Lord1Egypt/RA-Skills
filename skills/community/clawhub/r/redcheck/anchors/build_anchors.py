"""Build the synthetic anchor set + frozen hash (G1b).

An anchor is a (family, seed) pair whose rendered instance input and
reference answer are pinned by sha256. The frozen manifest is the
regression guard: if any _ref_* function or instance generator changes
silently, the live hashes stop matching the frozen manifest and the
anchor-integrity gate fails, forcing a conscious re-bless instead of a
quiet reference drift.

The anchor set is synthetic: it is derived deterministically from the
locked-protocol task registry (tasks.py) for a canonical list of seeds,
spread across every registered family so the frozen hash covers the whole
evaluation surface, not just the canonical seed.

Physical separation (G1b): the reference answer lives ONLY in this frozen
manifest, never in the spec+input the executor receives. The builder also
records input_sha256 so the held-out instance is pinned alongside its
answer, and asserts (at build time) that the reference is absent from the
rendered spec+input string.

Usage: python anchors/build_anchors.py [--count 20]
Writes: anchors/manifest.json + anchors/manifest.sha256
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import tasks  # noqa: E402

# Canonical seeds: the gate's binding seed plus a spread of distinct values
# so the frozen hash covers multiple instances per family, not one.
CANONICAL_SEEDS = [20261129, 20261130, 20261201, 20261202, 31337, 42, 7, 99, 12345, 54321]


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build(count):
    # Every registered family, in registry order.
    probe = tasks.instances(CANONICAL_SEEDS[0])
    families = [(t["id"], t["pool"], t["kind"]) for t in probe]

    # Spread `count` anchors across the families, cycling so no family is
    # left unpinned and each anchor gets a distinct seed.
    anchors = []
    fam_idx = 0
    seed_idx = 0
    while len(anchors) < count:
        fid, pool, kind = families[fam_idx % len(families)]
        seed = CANONICAL_SEEDS[seed_idx % len(CANONICAL_SEEDS)]
        seed_idx += 1
        fam_idx += 1
        # Skip a (family, seed) that was already pinned this run.
        if any(a["family"] == fid and a["seed"] == seed for a in anchors):
            continue
        inst = next(t for t in tasks.instances(seed) if t["id"] == fid)
        ref = inst["ref"]
        # Physical-separation build-time assertion: the reference answer must
        # not be a standalone whitespace-delimited token of the input the
        # executor is shown. Token-level (not substring) so an integer answer
        # that happens to be a substring of a larger input number (e.g. B3
        # where the answer can equal lo/hi) is not a false positive, while a
        # genuinely-echoed answer (A3's old nums[0]=g) is caught.
        if ref in inst["input"].split():
            raise SystemExit(
                "ANCHOR VOID: reference %r is a standalone token of the input "
                "for %s@%d - the held-out answer leaked into the prompt" % (ref[:40], fid, seed)
            )
        anchors.append({
            "family": fid,
            "seed": seed,
            "pool": pool,
            "kind": kind,
            "input_sha256": sha256(inst["input"]),
            "ref": ref,
            "ref_sha256": sha256(ref),
        })
    return anchors


def freeze(anchors):
    manifest = {
        "pool_version": tasks.POOL_VERSION,
        "generator": "build_anchors.py",
        "anchor_count": len(anchors),
        "families": sorted({a["family"] for a in anchors}),
        "anchors": anchors,
    }
    # The frozen hash covers the anchor set canonically (sorted keys),
    # excluding the hash field itself.
    body = json.dumps(manifest, sort_keys=True, ensure_ascii=False)
    manifest["manifest_sha256"] = sha256(body)
    return manifest


def main():
    count = 20
    args = sys.argv[1:]
    if "--count" in args:
        count = int(args[args.index("--count") + 1])
    anchors = build(count)
    manifest = freeze(anchors)
    os.makedirs(HERE, exist_ok=True)
    with open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(HERE, "manifest.sha256"), "w", encoding="utf-8") as f:
        f.write(manifest["manifest_sha256"] + "  manifest.json\n")
    print("anchors: %d across families %s" % (len(anchors), ", ".join(manifest["families"])))
    print("manifest_sha256: %s" % manifest["manifest_sha256"])
    print("WROTE anchors/manifest.json + anchors/manifest.sha256")


if __name__ == "__main__":
    main()
