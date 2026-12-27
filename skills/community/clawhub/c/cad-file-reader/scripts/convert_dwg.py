#!/usr/bin/env python3
"""Convert DWG/DWT files to DXF using the vendored ezdwg converter."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
VENDOR_DIR = SCRIPT_DIR.parent / "vendor"
if VENDOR_DIR.is_dir():
    sys.path.insert(0, str(VENDOR_DIR))

SUPPORTED_SUFFIXES = {".dwg", ".dwt"}

from cad_common import peak_rss_mb, swallow
from cad_preflight import preflight_file
def start_watchdog(cap_mb: int) -> str:
    """挂独立进程内存看门狗（不受 GIL 卡死影响）。返回可诊断的状态串。"""
    try:
        sys.path.insert(0, str(SCRIPT_DIR))
        import mem_guard

        wpid = mem_guard.start_external(cap_mb, name="dwg转换独立内存闸")
        if wpid is not None:
            return f"external-process:{cap_mb}MB:pid={wpid}"
        # 降级路径：无 fork / 读不到内存时退回进程内线程看门狗（GIL 卡死时无效）
        t = mem_guard.start(cap_mb, name="dwg转换内存闸")
        if t is None:
            return f"degraded:no-guard:{cap_mb}MB"
        return f"in-process-thread:{cap_mb}MB"
    except Exception as exc:
        return f"watchdog-failed:{exc}"

def collect_files(paths: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            pattern = "**/*" if recursive else "*"
            files.extend(
                p for p in path.glob(pattern) if p.suffix.lower() in SUPPORTED_SUFFIXES
            )
        elif path.exists():
            files.append(path)
    return sorted(dict.fromkeys(files))

def resolve_output(src: Path, out_arg: str | None, multiple: bool) -> Path:
    if out_arg is None:
        return Path.cwd() / (src.stem + ".dxf")
    out = Path(out_arg)
    if not multiple and out.suffix.lower() == ".dxf":
        return out
    return out / (src.stem + ".dxf")

def _ver_before_1028(src: Path) -> bool:
    """是否为走 ezdwg.to_dxf 的旧版 DWG（AC1018 等，AC1028+ 走 ODA）。"""
    try:
        with src.open("rb") as fh:
            head = fh.read(6)
        if head.startswith(b"AC"):
            return head[2:6].decode("ascii", "replace") < "1028"
    except Exception:
        pass
    return False


def convert_one(src: Path, out: Path, args: argparse.Namespace) -> dict:
    if out.exists() and not args.overwrite:
        return {
            "ok": True,
            "status": "exists",
            "input": str(src),
            "output": str(out),
            "note": "已存在，未变更；如需覆盖请加 --overwrite",
        }

    # 新版本 DWG（AC1028+，如 2018 的 AC1032）不能用 ezdwg.to_dxf：它会一路吃内存，
    # 撞上本脚本自己的 watchdog 被 SIGKILL（exit 137，日志一片空白，像是进程莫名其妙
    # 没了）。这类交给 read_cad 的统一转换层，它会走 ODA。
    _ver = ""
    try:
        with src.open("rb") as _fh:
            _h = _fh.read(6)
        if _h.startswith(b"AC"):
            _ver = _h[2:6].decode("ascii", "replace")
    except Exception:
        _ver = ""
    if _ver and _ver >= "1028":
        from read_cad import convert_dwg_to_dxf
        dxf, note = convert_dwg_to_dxf(src, out_version=args.dxf_version or "ACAD2018")
        if not dxf:
            return {"ok": False, "status": "failed", "input": str(src),
                    "output": str(out), "note": f"AC{_ver}：{note}"}
        if Path(dxf) != out:
            shutil.copyfile(dxf, out)
        return {"ok": True, "status": "converted", "input": str(src),
                "output": str(out), "note": f"AC{_ver}，{note}"}

    from ezdwg.convert import to_dxf

    result = to_dxf(
        str(src),
        str(out),
        types=args.types,
        dxf_version=args.dxf_version,
        strict=args.strict,
        include_unsupported=args.include_unsupported,
        preserve_colors=not args.no_colors,
        modelspace_only=args.modelspace_only,
        explode_dimensions=not args.native_dimensions,
        flatten_inserts=args.flatten_inserts,
        dim_block_policy=args.dim_block_policy,
    )
    return {
        "ok": True,
        "status": "converted",
        "input": str(src),
        "output": str(out),
        "total_entities": result.total_entities,
        "written_entities": result.written_entities,
        "skipped_entities": result.skipped_entities,
        "skipped_by_type": result.skipped_by_type,
    }

def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    parser = argparse.ArgumentParser(
        description="Convert DWG/DWT to DXF with vendored ezdwg (no CAD software required)."
    )
    parser.add_argument("paths", nargs="+", help="DWG/DWT file(s) or folder(s)")
    parser.add_argument("--out", help="Output DXF file, or directory for batches")
    parser.add_argument("--recursive", action="store_true", help="Search folders recursively")
    parser.add_argument(
        "--dxf-version",
        default="R2010",
        help="DXF version for ezdxf.new(), e.g. R2000/R2004/R2010/R2018 (default: R2010)",
    )
    parser.add_argument("--types", help='Entity filter passed to query(), e.g. "LINE ARC LWPOLYLINE"')
    parser.add_argument("--strict", action="store_true", help="Fail if any entity cannot be converted")
    parser.add_argument(
        "--include-unsupported",
        action="store_true",
        help="Also query unsupported entity types (keeps skip reporting)",
    )
    parser.add_argument("--no-colors", action="store_true", help="Skip DWG color resolution for speed")
    parser.add_argument("--modelspace-only", action="store_true", help="Export model space entities only")
    parser.add_argument(
        "--native-dimensions",
        action="store_true",
        help="Keep DIMENSION entities instead of exploding them to primitives (default: explode)",
    )
    parser.add_argument(
        "--flatten-inserts",
        action="store_true",
        help="Explode INSERT/MINSERT references into primitives in model space",
    )
    parser.add_argument(
        "--dim-block-policy",
        choices=("smart", "legacy"),
        default="smart",
        help="Anonymous dimension block INSERT handling policy",
    )
    parser.add_argument("--overwrite", action="store_true", help="Replace existing output DXF files")
    parser.add_argument(
        "--max-file-mb",
        type=int,
        default=200,
        help="Entry gate: refuse files larger than this unless --allow-big (default: 200)",
    )
    parser.add_argument("--allow-big", action="store_true", help="Convert files larger than --max-file-mb")
    parser.add_argument(
        "--force-full",
        action="store_true",
        help="强制全量解析超大图（跳过低内存闸门，仍受独立进程内存闸约束）",
    )
    parser.add_argument("--cap-mb", type=int, default=int(os.environ.get("CAD_MEM_LIMIT_MB", "4096")),
                        help="Watchdog memory cap in MB (default: 4096)")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args()

    cap_state = start_watchdog(args.cap_mb)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("main", exc)

    files = collect_files(args.paths, args.recursive)
    if not files:
        print("No .dwg or .dwt files found.")
        return 1

    results: list[dict] = []
    for src in files:
        pf = preflight_file(src)
        if not pf.get("ok"):
            results.append({
                "ok": False,
                "status": "skipped",
                "input": str(src),
                "output": str(resolve_output(src, args.out, len(files) > 1)),
                "error": pf.get("reason", "快速失败：输入不是可识别的 DWG/DXF"),
            })
            continue
        mb = src.stat().st_size / 1048576.0
        out = resolve_output(src, args.out, len(files) > 1)
        if mb > args.max_file_mb and not args.allow_big:
            results.append({
                "ok": False,
                "status": "too-big",
                "input": str(src),
                "output": str(out),
                "error": f"文件 {mb:.0f}MB 超过入口上限 {args.max_file_mb}MB，需加 --allow-big",
            })
            continue
        # 大图前置闸门：>BIG_GUARD_MB 且走全量颜色/全实体解析时，
        # 已知会吃几十 GB 内存（2026-12-18 事故），默认拒绝，要求低内存参数。
        # 独立看门狗是最后一道防线，闸门是"不让它走到那一步"的第一道。
        big_guard_mb = 8.0
        low_mem = (args.no_colors and args.modelspace_only and bool(args.types))
        if (mb > big_guard_mb and not low_mem and not args.force_full
                and _ver_before_1028(src)):
            results.append({
                "ok": False,
                "status": "needs-low-memory",
                "input": str(src),
                "output": str(out),
                "error": (
                    f"文件 {mb:.0f}MB 偏大，全量解析（含颜色/全实体）会导致内存暴涨。"
                    " 请改用低内存参数：--no-colors --modelspace-only "
                    '--types "LINE LWPOLYLINE ARC CIRCLE TEXT MTEXT"；'
                    "确认要承担风险可加 --force-full（仍受独立进程内存闸约束）"
                ),
            })
            continue
        try:
            out.parent.mkdir(parents=True, exist_ok=True)
            results.append(convert_one(src, out, args))
        except Exception as exc:
            results.append({
                "ok": False,
                "status": "error",
                "input": str(src),
                "output": str(out),
                "error": f"{type(exc).__name__}: {exc}",
            })

    print(f"[dwg转换内存闸] cap={cap_state} 已用峰值 RSS={peak_rss_mb()}MB", file=sys.stderr)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for item in results:
            if item.get("status") == "exists":
                print(f"已存在，未变更: {item['output']}")
            elif not item.get("ok"):
                print(f"失败: {item['input']} -> {item['output']}: {item.get('error')}")
            else:
                print(f"input: {item['input']}")
                print(f"output: {item['output']}")
                if item.get("total_entities") is None:
                    # ODA 路径不逐实体统计，别打一排 None 让人以为转空了
                    print(f"note: {item.get('note') or '已转换'}")
                else:
                    print(
                        "total_entities: {total}  written_entities: {written}  skipped_entities: {skipped}".format(
                            total=item.get("total_entities"),
                            written=item.get("written_entities"),
                            skipped=item.get("skipped_entities"),
                        )
                    )
                if item.get("skipped_by_type"):
                    print(f"skipped_by_type: {item['skipped_by_type']}")
    return 0 if all(item.get("ok", False) for item in results) else 2

if __name__ == "__main__":
    raise SystemExit(main())
