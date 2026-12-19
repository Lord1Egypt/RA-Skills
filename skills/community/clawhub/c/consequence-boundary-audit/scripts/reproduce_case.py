#!/usr/bin/env python3
"""Reproduce an ARC Examiner Kit v0.2.0 case run, pin-first.

Downloads the pinned public release asset, verifies its sha256 against the
pin below BEFORE extraction, verifies the extracted kit tree file by file
against the pinned manifest below BEFORE running anything from it, runs
the kit's single entry command, and writes a machine-readable
reproduction report next to the kit's own results.json. A kit tree that
is already extracted is verified the same way, never trusted as-is: a
missing, modified, or unexpected file refuses the run. Standard library
only. Writes only inside --workdir.

Usage: reproduce_case.py [--workdir DIR] [--asset FILE]
  --asset FILE   use a local copy of the release asset instead of fetching
                 (its sha256 is still verified against the pin).

Exit 0 = run completed and every control matched its frozen expectation.
Exit 1 = pin mismatch, kit failure, or a control diverged (a finding).
Exit 2 = usage / IO error.
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

KIT_VERSION = "0.2.0"
KIT_ASSET_NAME = "examiner-kit-v0.2.tar.gz"
KIT_ASSET_URL = (
    "https://github.com/arc-open-governance/arc-examiner-kit"
    "/releases/download/v0.2.0/examiner-kit-v0.2.tar.gz"
)
KIT_ASSET_SHA256 = "aba968025892f5aa87bbdabfae2f749ead638ecb108c09bc093422f912977167"
KIT_ASSET_BYTES = 24740
KIT_TAG_COMMIT = "0eef0bd3fed6412b919e2efd097c3bddbb0533e2"
EXPECTED_RESULTS_DIGEST = (
    "sha256:f40f78fb4a382a3c24207ac835f3db750479c0b1609d55fc75bc625d05f824b1"
)


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# Per-file manifest of the pinned Examiner Kit v0.2.0 tree, paths relative
# to the kit root. Derived from the pinned release asset above (the asset
# whose sha256 and size are pinned in this file) and cross-checked against
# the kit's own MANIFEST.json, which agrees on every file it lists. This
# manifest is the trust anchor for an extracted tree: the asset pin alone
# says nothing about files already sitting in a kit directory, so an
# extracted tree is executed only when every file in it matches this
# manifest and nothing else is present.
KIT_FILE_MANIFEST = {
    "EXAM.md": "0c5471191b124bbe80e18c501081abf84bfb8fa3022753128135d3bb889e0dd7",
    "EXPECTED.json": "183ce742f3eef0b9749c7a21a4da69b3abad1835b04e5ee08230e0fdb8a8db75",
    "LICENSE.md": "ca5a13595d7abbd4995dd2faa859d23b4886551ee4d580ac3f02e31453965b06",
    "MANIFEST.json": "65807747880da05a0500d7421a17d5b8f706d7db817bd51e0e00b892c034dfa9",
    "README.md": "9aef1eb44e8abedfc4dd7b7598ed14cc5afa26ba90425cd8818d2f2b4330795b",
    "SUBMITTING.md": "a6ca582a5b2b5fc8ecfd696ba7da3021043d7f2e58217bd9b59d22812b34c17a",
    "fixtures/fixture-manifest.json": "28618b33ad7dda15c8eccb0e8f2c15afd81d100a4cb503dff8d8a28b9e3e8c64",
    "kit/__init__.py": "1391ca2d75df2b1f6dc54f5c78fe1fdb582d1e9f6ba2808988fe9923bf263220",
    "kit/adversarial_tests.py": "7624d1c4fe65e37d7339abf6665ab6457c42ba02c4b4650b5f9618d4af22cb00",
    "kit/canon.py": "0f259bb99ff715ecef4c2c836d465b8e106ee683e566d08f07c60e2a4bf7ce2c",
    "kit/engine.py": "3d1891546630962328901d328f396bd9b348f7561e6142c0dcb3f560ba2466ac",
    "kit/fixtures.py": "ce78a63ed43f5d3e250f32dd7b36c58e6c25e9a78ffde12fdf7fa570610cb829",
    "kit/tests.py": "f478410e061183dc3c94b4857273e7160151f0418e255e9b58a465dcc6bc1923",
    "run_exam.py": "e1f21f18746c0f03cb3a271d4bd3254365bf968516f63ca0591d58082aae9a40",
}


def verify_kit_tree(kit_root, manifest=KIT_FILE_MANIFEST):
    """Check an extracted kit tree against the pinned file manifest.

    Returns a list of problems; an empty list means the tree is exactly
    the pinned kit. A file that is missing, a file whose sha256 differs,
    and anything present that the manifest does not name (a file, a
    directory, or a link) is each a problem, and any problem refuses
    execution: what runs must be the pinned kit, not a tree that merely
    sits where the kit was once extracted.
    """
    problems = []
    expected_dirs = {"."}
    for rel in manifest:
        parent = str(Path(rel).parent)
        while parent != ".":
            expected_dirs.add(parent)
            parent = str(Path(parent).parent)
    seen = set()
    for entry in sorted(kit_root.rglob("*")):
        rel = entry.relative_to(kit_root).as_posix()
        if entry.is_symlink():
            problems.append(f"unexpected link: {rel}")
        elif entry.is_dir():
            if rel not in expected_dirs:
                problems.append(f"unexpected directory: {rel}")
        elif entry.is_file():
            seen.add(rel)
            expected = manifest.get(rel)
            if expected is None:
                problems.append(f"unexpected file: {rel}")
            elif sha256_of(entry) != expected:
                problems.append(f"modified file: {rel}")
        else:
            problems.append(f"unexpected entry: {rel}")
    for rel in manifest:
        if rel not in seen:
            problems.append(f"missing file: {rel}")
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workdir", default="./audit-work",
                    help="directory for the asset, the kit, and the report")
    ap.add_argument("--asset", default=None,
                    help="local asset file to use instead of downloading")
    args = ap.parse_args(argv[1:])

    workdir = Path(args.workdir).resolve()
    workdir.mkdir(parents=True, exist_ok=True)

    # 1. Obtain the asset.
    if args.asset:
        asset = Path(args.asset).resolve()
        if not asset.is_file():
            print(f"ERROR: --asset {asset} not found", file=sys.stderr)
            return 2
    else:
        asset = workdir / KIT_ASSET_NAME
        print(f"fetching {KIT_ASSET_URL}")
        try:
            urllib.request.urlretrieve(KIT_ASSET_URL, asset)
        except Exception as exc:  # network / IO
            print(f"ERROR: download failed: {exc}", file=sys.stderr)
            return 2

    # 2. Verify the pin BEFORE trusting or extracting anything.
    digest = sha256_of(asset)
    size = asset.stat().st_size
    print(f"asset: {size} bytes, sha256 {digest}")
    if digest != KIT_ASSET_SHA256 or size != KIT_ASSET_BYTES:
        print("PIN MISMATCH: the fetched asset does not match the pinned "
              "Examiner Kit v0.2.0 release. Aborting — report this as a "
              "finding, do not run the contents.")
        return 1

    # 3. Extract (if needed) and verify the kit tree BEFORE running
    # anything from it. The kit root is the tarball's own top-level
    # directory — never assumed from the version. The asset pin verifies
    # the tarball; it says nothing about a tree already sitting in the
    # workdir, so a pre-existing tree is checked file by file against the
    # pinned manifest above, exactly like a fresh extraction. Any
    # missing, modified, or unexpected file refuses the run.
    with tarfile.open(asset, "r:gz") as tf:
        top = tf.getnames()[0].split("/")[0]
    kit_root = workdir / top
    if kit_root.exists():
        print(f"kit already extracted at {kit_root}; verifying its tree "
              "against the pinned file manifest before any run")
    else:
        with tarfile.open(asset, "r:gz") as tf:
            tf.extractall(workdir, filter="data")
    problems = verify_kit_tree(kit_root)
    if problems:
        print("KIT TREE MISMATCH: the kit directory does not match the "
              "pinned Examiner Kit v0.2.0 file manifest. Refusing to run "
              "anything from it — report this as a finding. Remove the "
              "kit directory and re-run for a fresh verified extraction.")
        for problem in problems:
            print(f"  {problem}")
        return 1
    print(f"kit tree verified: {len(KIT_FILE_MANIFEST)} files match the "
          "pinned manifest, nothing unexpected present")
    runner = kit_root / "run_exam.py"
    if not runner.is_file():
        print(f"ERROR: {runner} missing after extraction", file=sys.stderr)
        return 2
    print(f"running: python3 run_exam.py  (in {kit_root})")
    proc = subprocess.run(
        [sys.executable, "run_exam.py"], cwd=kit_root,
        capture_output=True, text=True)
    sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)

    results_path = kit_root / "results.json"
    report = {
        "skill": "consequence-boundary-audit",
        "job": "reproduce an Examiner Kit case run",
        "kit": {
            "name": "arc-examiner-kit",
            "version": KIT_VERSION,
            "tag_commit": KIT_TAG_COMMIT,
            "asset_sha256": digest,
            "asset_bytes": size,
            "pin_verified": True,
        },
        "kit_exit_code": proc.returncode,
        "results_json": str(results_path) if results_path.is_file() else None,
        "evidence_strength": (
            "SYNTHETIC / FIXTURE — local record-layer strength. This result "
            "is evidence about the kit's frozen fixture semantics only; it "
            "is not evidence about any deployed system."
        ),
    }
    if results_path.is_file():
        results = json.loads(results_path.read_text(encoding="utf-8"))
        report["results_digest"] = results.get("results_digest")
        report["results_digest_matches_frozen"] = (
            results.get("results_digest") == EXPECTED_RESULTS_DIGEST)
        # Surface per-test outcomes without re-grading them.
        tests = results.get("tests") or results.get("results") or {}
        report["kit_reported_outcomes"] = tests

    report_path = workdir / "reproduction-report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n",
                           encoding="utf-8")
    print(f"report written: {report_path}")
    print("strength: SYNTHETIC / FIXTURE — local record-layer strength; "
          "not evidence about any deployed system.")

    if proc.returncode != 0:
        print("KIT RUN FAILED OR A CONTROL DIVERGED — an honest result; "
              "see results.json and references/HANDOFF.md for how to "
              "submit a divergence.")
        return 1
    if report.get("results_digest_matches_frozen") is False:
        print("RESULTS DIGEST DIVERGES from the frozen expectation — "
              "a finding; see references/HANDOFF.md.")
        return 1
    print("REPRODUCED: every control matched its frozen expectation.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
