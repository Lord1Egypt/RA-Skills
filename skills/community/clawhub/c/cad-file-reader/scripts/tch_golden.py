#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tch_semantic golden 回归库：快照与校验。

用法：
    python3 tch_golden.py build --name A8 --run-dir 输出目录 --source 图.dwg --out golden.json
    python3 tch_golden.py verify --golden golden.json --run-dir 输出目录
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

CHANNELS = ("wall", "opening", "dimension", "multi")


def _reader_version() -> str:
    manifest = Path(__file__).resolve().parent.parent / "manifest.json"
    try:
        return json.loads(manifest.read_text(encoding="utf-8")).get("version", "unknown")
    except Exception:
        return "unknown"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_channel(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    count = data.get("wall") or data.get("opening") or data.get("dimension")
    if not count:
        by_type = data.get("by_type") or {}
        total = sum(int(v.get("total") or 0) for v in by_type.values())
        decoded = sum(int(v.get("decoded") or 0) for v in by_type.values())
        failed = sum(int(v.get("failed") or 0) for v in by_type.values())
        count = {"total": total, "decoded": decoded, "failed": failed}
    return {
        "schema": data.get("schema"),
        "source": data.get("source"),
        "count": count,
        "semantic_coverage": data.get("semantic_coverage"),
        "review_required": data.get("review_required"),
        "reason_codes": data.get("reason_codes") or {},
        "output_sha256": _sha256(path),
    }


def cmd_build(args):
    run_dir = Path(args.run_dir).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    source = Path(args.source).expanduser().resolve() if args.source else None
    payload = {
        "schema": "tch-golden-v1",
        "name": args.name,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "reader_version": _reader_version(),
        "source_file": str(source) if source else "unknown",
        "source_sha256": _sha256(source) if source and source.is_file() else "unknown",
        "channels": {},
    }
    for channel in CHANNELS:
        path = run_dir / (channel + ".json")
        if not path.is_file():
            raise SystemExit("缺少通道输出: %s" % path)
        payload["channels"][channel] = _snapshot_channel(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("golden 快照: %s" % out)
    return 0


def cmd_verify(args):
    golden = json.loads(Path(args.golden).expanduser().resolve().read_text(encoding="utf-8"))
    run_dir = Path(args.run_dir).expanduser().resolve()
    failures = []
    for channel in CHANNELS:
        expected = golden["channels"].get(channel)
        path = run_dir / (channel + ".json")
        if not expected or not path.is_file():
            failures.append("%s: missing" % channel)
            continue
        actual = _snapshot_channel(path)
        for key in ("schema", "count", "semantic_coverage", "review_required",
                    "reason_codes", "output_sha256"):
            if actual.get(key) != expected.get(key):
                failures.append("%s.%s expected=%r actual=%r" %
                                (channel, key, expected.get(key), actual.get(key)))
    if args.require_version and golden.get("reader_version") != _reader_version():
        failures.append("reader_version expected=%s actual=%s" %
                        (golden.get("reader_version"), _reader_version()))
    if failures:
        print("WB_FAIL golden 校验失败:")
        for line in failures:
            print(" - " + line)
        return 1
    print("WB_PASS golden 校验通过：%s" % golden.get("name"))
    return 0


def main():
    parser = argparse.ArgumentParser(description="天正 golden 回归库")
    sub = parser.add_subparsers(dest="cmd", required=True)

    build = sub.add_parser("build")
    build.add_argument("--name", required=True)
    build.add_argument("--run-dir", required=True)
    build.add_argument("--source", default=None)
    build.add_argument("--out", required=True)
    build.set_defaults(func=cmd_build)

    verify = sub.add_parser("verify")
    verify.add_argument("--golden", required=True)
    verify.add_argument("--run-dir", required=True)
    verify.add_argument("--require-version", action="store_true")
    verify.set_defaults(func=cmd_verify)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
