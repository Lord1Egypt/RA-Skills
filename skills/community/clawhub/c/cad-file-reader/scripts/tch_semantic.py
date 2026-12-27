#!/usr/bin/env python3
"""天正语义解析工具（墙/洞口/尺寸标注/多类对象四通道，自动引导+复核摘要）。

用法：
    python3 tch_semantic.py <图纸.dwg> [输出目录] [--cache-dir 目录] [--no-cache]

输出（默认写到 输出目录，缺省为 ./tch_semantic_out）：
    wall.json      墙语义（tch-wall-semantic-v1，含 height）
    opening.json   洞口语义（tch-opening-semantic-v1）
    dimension.json 尺寸标注语义（tch-dimension-semantic-v1）
    multi.json     多类对象语义（tch-multi-semantic-v1）
    review_summary.json 分层复核摘要（accepted/review/rejected + 置信度）

每个通道 JSON 含 schema/parsed_by/semantic_coverage/review_required/
reason_codes/items/failures。failures 为按“宁缺毋错”拒收的对象。
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import tch_bootstrap  # noqa: E402

CHANNELS = (
    ("wall", "墙"),
    ("opening", "洞口"),
    ("dimension", "尺寸标注"),
    ("multi", "多类对象"),
)
OUTPUTS = [name for name, _ in CHANNELS]


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _version():
    manifest = os.path.join(os.path.dirname(HERE), "manifest.json")
    try:
        with open(manifest, "r", encoding="utf-8") as fh:
            return json.load(fh).get("version", "unknown")
    except Exception:
        return "unknown"


def backend_path(kind):
    exe = os.path.join(HERE, "bin", tch_bootstrap.detect_arch() or "unsupported",
                       "tch_%s_backend" % kind)
    if not os.path.isfile(exe):
        raise RuntimeError("后端缺失或未适配当前架构: %s" % exe)
    return exe


def run_backend(kind, dwg, out_path):
    exe = backend_path(kind)
    proc = subprocess.run(
        [exe, dwg, out_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
    )
    summary = proc.stdout.strip()
    if proc.returncode != 0:
        raise RuntimeError("%s 后端失败(rc=%d): %s" % (kind, proc.returncode, summary))
    with open(out_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data, summary


def _cache_dir(arg_cache):
    if arg_cache:
        return os.path.abspath(os.path.expanduser(arg_cache))
    env = os.environ.get("CAD_TCH_CACHE_DIR")
    return os.path.abspath(os.path.expanduser(env)) if env else None


def _restore_cache(cache_root, key, out_dir):
    if not cache_root:
        return False
    src_dir = os.path.join(cache_root, key)
    if not all(os.path.isfile(os.path.join(src_dir, n + ".json")) for n in OUTPUTS):
        return False
    for name in OUTPUTS:
        shutil.copy2(os.path.join(src_dir, name + ".json"),
                     os.path.join(out_dir, name + ".json"))
    return True


def _save_cache(cache_root, key, out_dir):
    if not cache_root:
        return
    dst_dir = os.path.join(cache_root, key)
    os.makedirs(dst_dir, exist_ok=True)
    for name in OUTPUTS:
        shutil.copy2(os.path.join(out_dir, name + ".json"),
                     os.path.join(dst_dir, name + ".json"))


def _confidence(coverage):
    if not isinstance(coverage, (int, float)):
        return 0.50
    return round(0.70 + 0.25 * max(0.0, min(1.0, coverage)), 3)


def _status(review_required, coverage):
    if review_required:
        return "review"
    if isinstance(coverage, (int, float)) and coverage >= 0.995:
        return "accepted"
    return "review"


def write_review_summary(out_dir, dwg, dwg_sha, data_by_kind, bootstrap, cache_hit, elapsed):
    channels = {}
    all_rejections = []
    for kind, label in CHANNELS:
        data = data_by_kind.get(kind) or {}
        cov = data.get("semantic_coverage")
        failures = data.get("failures") or []
        if failures:
            all_rejections.append({
                "channel": kind,
                "count": len(failures),
                "handles": [str(f.get("handle", "")) for f in failures[:50]],
                "reason_codes": data.get("reason_codes") or {},
            })
        channels[kind] = {
            "label": label,
            "schema": data.get("schema"),
            "status": _status(bool(data.get("review_required")), cov),
            "coverage_confidence": _confidence(cov),
            "semantic_coverage": cov,
            "review_required": bool(data.get("review_required")),
            "reason_codes": data.get("reason_codes") or {},
            "rejected": len(failures),
        }
    summary = {
        "schema": "tch-review-summary-v1",
        "reader_version": _version(),
        "source": {"file": os.path.basename(dwg), "sha256": dwg_sha},
        "runtime": {
            "arch": bootstrap.get("arch"),
            "system": bootstrap.get("system"),
            "cache_hit": cache_hit,
            "elapsed_seconds": round(elapsed, 3),
        },
        "contract": {"final_quantity": False, "review_policy": "宁缺毋错"},
        "levels": {"accepted": [], "review": [], "rejected": all_rejections},
        "channels": channels,
    }
    path = os.path.join(out_dir, "review_summary.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    return path


def main():
    parser = argparse.ArgumentParser(description="天正四通道语义解析")
    parser.add_argument("dwg", help="输入 DWG")
    parser.add_argument("out_dir", nargs="?", default=None, help="输出目录")
    parser.add_argument("--cache-dir", default=None, help="结果缓存目录")
    parser.add_argument("--no-cache", action="store_true", help="禁用缓存")
    parser.add_argument("--bootstrap-json", default=None, help="写出自动引导报告")
    args = parser.parse_args()

    dwg = os.path.abspath(os.path.expanduser(args.dwg))
    if not os.path.isfile(dwg):
        print("输入文件不存在: %s" % dwg)
        return 2
    out_dir = os.path.abspath(os.path.expanduser(
        args.out_dir or os.path.join(os.getcwd(), "tch_semantic_out")))
    os.makedirs(out_dir, exist_ok=True)

    started = time.perf_counter()
    try:
        bootstrap = tch_bootstrap.ensure_ready()
    except Exception as exc:
        print("❌ 天正后端引导失败: %s" % exc)
        return 3
    if args.bootstrap_json:
        with open(os.path.abspath(os.path.expanduser(args.bootstrap_json)), "w",
                  encoding="utf-8") as fh:
            json.dump(bootstrap, fh, ensure_ascii=False, indent=2)

    print("图纸: %s" % dwg)
    print("后端: %s / %s" % (bootstrap.get("system"), bootstrap.get("arch")))

    dwg_sha = _sha256_file(dwg)
    cache_root = None if args.no_cache else _cache_dir(args.cache_dir)
    cache_key = hashlib.sha256(("%s|%s" % (_version(), dwg_sha)).encode("utf-8")).hexdigest()[:24]
    cache_hit = bool(cache_root and _restore_cache(cache_root, cache_key, out_dir))
    if cache_hit:
        print("缓存: 命中 %s" % os.path.join(cache_root, cache_key))

    data_by_kind = {}
    exit_code = 0
    if not cache_hit:
        for kind, label in CHANNELS:
            out_path = os.path.join(out_dir, "%s.json" % kind)
            try:
                data, summary = run_backend(kind, dwg, out_path)
                data_by_kind[kind] = data
            except Exception as exc:
                print("[%s] 失败: %s" % (label, exc))
                exit_code = 1
                continue
            cov = data.get("semantic_coverage")
            stat = {}
            for token in summary.split():
                if "=" in token:
                    key, _, value = token.partition("=")
                    stat[key] = value
            cov_txt = ("%.2f%%" % (cov * 100)) if isinstance(cov, (int, float)) else "未知"
            print("[%s] 总数=%s 解出=%s 拒收=%s 覆盖=%s" %
                  (label, stat.get("TOTAL", "?"), stat.get("DECODED", "?"),
                   stat.get("FAILED", "?"), cov_txt))
            if kind == "multi":
                for type_key, type_val in (data.get("by_type") or {}).items():
                    total = type_val.get("total") or 0
                    decoded = type_val.get("decoded") or 0
                    print("       · %-22s %d/%d (%.1f%%)" %
                          (type_key, decoded, total, 100.0 * decoded / total if total else 0.0))
        if exit_code == 0:
            _save_cache(cache_root, cache_key, out_dir)

    if cache_hit:
        for kind, _ in CHANNELS:
            try:
                with open(os.path.join(out_dir, kind + ".json"), "r", encoding="utf-8") as fh:
                    data_by_kind[kind] = json.load(fh)
            except Exception as exc:
                print("[%s] 缓存读取失败: %s" % (kind, exc))
                exit_code = 1

    summary_path = write_review_summary(
        out_dir, dwg, dwg_sha, data_by_kind, bootstrap, cache_hit,
        time.perf_counter() - started)
    print("复核摘要: %s" % summary_path)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
