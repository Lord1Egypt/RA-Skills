#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cad_block_explode.py — 按契约把图纸里指定的块炸开成可编辑图元。

架构红线（本脚本刻意如此设计，不是实现偷懒）：
  1. **不自行识图**。块清单、实例句柄、插入点、图层、旋转、缩放，全部来自
     cad-file-reader 的 `block_geometry` 产物；本脚本只做字段搬运。
  2. **不解析 DWG**。DWG 必须先由 cad-file-reader 转出 DXF 副本并重新识图。
  3. **不做推断**。目标是用户点名的块，或契约里精确匹配的句柄；找不到就报错，
     不按名字模糊扫描全图。
  4. **不改原图**。输出永远是副本；源图 sha256 与契约不一致时直接拒绝。

ezdxf 在这里只是"编辑载体"（打开副本、删引用、加图元、另存），
不承担任何语义判断，也不产出识图结论。

子命令：
  check    检查底座 / 总线 / 契约可用性
  ingest   把 cad-file-reader 产物搬成 explode 契约（可顺手推给 lis-skill-bus）
  list     从契约列块清单
  explode  按契约炸开，写副本 + 台账
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

CONTRACT_SCHEMA = "cad-explode-contract/v1"
LEDGER_SCHEMA = "cad-ex-ledger/v1"
READER_SKILL = "cad-file-reader"
BUS_SKILL = "lis-skill-bus"
# 与其余算量技能同一套门槛：底座 0.42.3 起才收录动态块匿名块（*U）并给原名，
# 低于这个版本 list/--block 原名会命中不了，所以不接受更低版本。
MIN_READER = (0, 42, 3)
MIN_BUS = (0, 1, 11)

# 入口闸门退出码：与 lis-skill-bus/lib/entry_gate.py 的算量技能约定一致
EXIT_READER = 20      # 缺 cad-file-reader 或版本过低
EXIT_BUS = 21         # 缺 lis-skill-bus 或版本过低
EXIT_CONTRACT = 22    # 契约无效（schema/来源/追溯/源图指纹）
EXIT_DRAWING = 23     # 直接给了 DWG/DWT 图纸（本技能不解析 DWG）
DRAWING_SUFFIXES = frozenset({".dwg", ".dwt"})
# --depth 0（炸到底）的硬上限：正常图纸嵌套不过几层，触顶基本就是循环嵌套的坏图
MAX_EXPLODE_LEVELS = 64

SKILL_DIR = Path(__file__).resolve().parent.parent
HOME = Path.home()
_SKILL_ROOTS = [
    HOME / ".workbuddy" / "skills",
    HOME / ".codex" / "skills",
]


# --------------------------------------------------------------------------
# 底座 / 总线发现
# --------------------------------------------------------------------------
def find_skill(name: str) -> Path | None:
    for root in _SKILL_ROOTS:
        candidate = root / name
        if candidate.is_dir():
            return candidate
    return None


def reader_scripts() -> Path | None:
    reader = find_skill(READER_SKILL)
    if reader is None:
        return None
    scripts = reader / "scripts"
    return scripts if (scripts / "cad_scan.sh").is_file() else None


def bus_client() -> Path | None:
    bus = find_skill(BUS_SKILL)
    if bus is None:
        return None
    client = bus / "skillbus_client.py"
    return client if client.is_file() else None


# --------------------------------------------------------------------------
# 入口闸门：与其余算量技能共用 lis-skill-bus 的 vendored entry_gate
# --------------------------------------------------------------------------
def _gate_module():
    """加载同目录的 vendored entry_gate（canonical 来自 lis-skill-bus/lib）。"""
    here = str(Path(__file__).resolve().parent)
    if here not in sys.path:
        sys.path.insert(0, here)
    import entry_gate  # noqa: WPS433

    return entry_gate


def _pin_gate_env() -> None:
    """把闸门钉到本技能实际要用的那份底座/总线上。

    本机可能同时存在 $HOME/.codex/skills（旧）与 $HOME/.workbuddy/skills（新）两套底座。
    entry_gate 的默认搜索顺序是 $HOME/.codex 在前，会命中旧版 0.41.1——要么误报
    "版本过低"，要么更糟：静默拿旧底座识图。所以先用本技能自己的发现结果填
    CAD_FILE_READER_HOME / SKILLBUS_HOME；用户显式设过就不覆盖。
    """
    reader = find_skill(READER_SKILL)
    if reader is not None and not str(os.environ.get("CAD_FILE_READER_HOME") or "").strip():
        os.environ["CAD_FILE_READER_HOME"] = str(reader)
    bus = find_skill(BUS_SKILL)
    if bus is not None and not str(os.environ.get("SKILLBUS_HOME") or "").strip():
        os.environ["SKILLBUS_HOME"] = str(bus)


def _vt(text) -> tuple[int, ...] | None:
    raw = str(text or "").strip()
    if not raw or not all(part.isdigit() for part in raw.split(".")):
        return None
    return tuple(int(part) for part in raw.split("."))


def _at_least(actual, minimum: tuple[int, ...]) -> bool:
    left, right = _vt(actual), minimum
    if left is None:
        return False
    width = max(len(left), len(right))
    return left + (0,) * (width - len(left)) >= right + (0,) * (width - len(right))


def _stop(code: int, message: str, hint: str = "") -> None:
    """按入口闸门格式报错并带退出码退出（stderr 给人看，码给脚本判）。"""
    text = f"[ENTRY_GATE {code}] {message}"
    if hint:
        text += "\n修复: " + hint
    print(text, file=sys.stderr)
    raise SystemExit(code)


def gate_snapshot() -> dict:
    """只读依赖快照：闸门口径 + 本技能自己的更严门槛。不安装、不联网。"""
    _pin_gate_env()
    gate = _gate_module()
    snap = gate.dependency_snapshot()
    reader = snap["cad_file_reader"]
    bus = snap["lis_skill_bus"]
    reader["skill_minimum"] = ".".join(str(x) for x in MIN_READER)
    reader["meets_skill_floor"] = _at_least(reader.get("version"), MIN_READER)
    bus["skill_minimum"] = ".".join(str(x) for x in MIN_BUS)
    bus["meets_skill_floor"] = _at_least(bus.get("version"), MIN_BUS)
    # 闸门自身只要求 0.41.0，炸块要 0.42.3；两个口径都留着，别只报一个误导人
    snap["ok"] = bool(reader["meets_skill_floor"] and bus["meets_skill_floor"])
    return snap


def require_deps(*, need_bus: bool = True) -> dict:
    """正式链路前置：底座必须有且达标（20），总线必须有且达标（21）。

    不下载、不自动装、不降级成"自己扫图"。缺什么就停，码给调用方判。
    """
    _pin_gate_env()
    gate = _gate_module()
    try:
        reader = gate.require_reader()
    except gate.GateError as exc:
        _stop(EXIT_READER, exc.message, exc.hint)
    floor = ".".join(str(x) for x in MIN_READER)
    if not _at_least(reader.get("version"), MIN_READER):
        _stop(
            EXIT_READER,
            f"cad-file-reader 版本 {reader.get('version') or '无法识别'} < {floor}"
            f"（{reader.get('path')}）：低于 {floor} 不收录动态块 *U 的原名，"
            "list / --block 原名会命中不了。",
            f"升级底座到 >= {floor} 后重跑；本技能不自行解图，也不会拿旧底座凑合。",
        )
    if not need_bus:
        return {"reader": reader, "bus": None}
    try:
        bus = gate.require_bus()
    except gate.GateError as exc:
        _stop(EXIT_BUS, exc.message, exc.hint)
    if not _at_least(bus.get("version"), MIN_BUS):
        _stop(
            EXIT_BUS,
            f"lis-skill-bus 版本 {bus.get('version') or '无法识别'} < "
            f"{'.'.join(str(x) for x in MIN_BUS)}（{bus.get('path')}）",
            "bash lis-skill-bus/install_skillbus.sh --apply",
        )
    return {"reader": reader, "bus": bus}


def reject_drawing_source(source: Path) -> None:
    """DWG/DWT 不解析：底座是唯一解图者，本技能只吃它转出的 DXF 副本。"""
    if source.suffix.lower() not in DRAWING_SUFFIXES:
        return
    _stop(
        EXIT_DRAWING,
        f"本技能不解析 {source.suffix.upper()[1:]}，也不直接炸 {source.name}。",
        "先用底座转出 DXF 副本，再对副本识图、再炸：\n"
        "  cad-file-reader/scripts/convert_dwg.sh 图.dwg --out 副本.dxf\n"
        "  cad-file-reader/scripts/cad_scan.sh 副本.dxf --with-geom --with-block-expand "
        "--detail-json 详情.json --format json -o 扫描\n"
        "  cad_block_explode.sh ingest --detail 详情.json --source 副本.dxf --push --project <项目>\n"
        "  炸完再由本技能写回 DWG（ODA），不需要你手工转。",
    )


def require_contract_origin(contract: dict, path: Path) -> dict:
    """契约来源闸门（码 22）：必须是 cad-file-reader 产物，且可追溯、与图同源。

    与算量技能的 contract_guard 同一套错误码语义，但不查坐标单位——炸块只搬
    块证据、不产出量，单位不影响几何编辑；这一点写在 docs 里，不是漏检。
    """
    problems: list[str] = []
    if contract.get("schema") != CONTRACT_SCHEMA:
        problems.append(f"schema={contract.get('schema')!r}，要求 {CONTRACT_SCHEMA}")
    prov = str(contract.get("provenance") or "").strip().lower()
    if prov not in ("reader", "bus", "cad-file-reader", "lis-skill-bus"):
        problems.append(
            f"provenance={prov or '缺失'}，必须是 reader/bus（证明块证据出自 cad-file-reader）"
        )
    contract_id = str(contract.get("contract_id") or "").strip()
    if not contract_id:
        problems.append("缺 contract_id，无法追溯这份契约是哪次识图产出的")
    source_sha = str((contract.get("source") or {}).get("sha256") or "")
    if len(source_sha) != 64 or any(c not in "0123456789abcdef" for c in source_sha.lower()):
        problems.append("缺 source.sha256（64 位十六进制），无法证明契约与这张图同源")
    if problems:
        _stop(
            EXIT_CONTRACT,
            "契约无效（" + "；".join(problems) + f"）：{path}",
            "回底座重新识图 → ingest 生成契约；不接受手工拼契约绕过来源校验。",
        )
    return {
        "provenance": prov,
        "contract_id": contract_id,
        "source_sha256": source_sha,
        "reader_version": (contract.get("reader") or {}).get("version"),
        "reader_published_version": (contract.get("reader") or {}).get("published_version"),
    }


def reader_versions() -> tuple[str | None, str | None]:
    """返回 (实际代码版本, 平台发布快照版本)。

    manifest.json 跟的是本地代码，_meta.json 是上次发布时的快照，两者经常不同步
    （实测底座 manifest 0.43.1、_meta 0.41.3）。只记一个会把"我用哪个版本识的图"
    记错，所以两个都留；判断能力够不够用一律以 manifest 为准。
    """
    reader = find_skill(READER_SKILL)
    if reader is None:
        return None, None

    def pick(name: str) -> str | None:
        try:
            data = json.loads((reader / name).read_text(encoding="utf-8"))
            value = data.get("version")
            return str(value) if value else None
        except Exception:
            return None

    published = pick("_meta.json")
    return (pick("manifest.json") or published), published


def reader_version() -> str | None:
    return reader_versions()[0]


def reader_too_old(version: str | None) -> bool:
    if not version:
        return False
    try:
        parts = tuple(int(x) for x in version.split(".")[:3])
    except ValueError:
        return False
    return parts < MIN_READER


def load_ezdxf():
    """仅作编辑载体；优先复用底座 vendor 里的同一份 ezdxf，避免版本漂移。"""
    scripts = reader_scripts()
    if scripts is not None:
        vendor = scripts.parent / "vendor"
        if vendor.is_dir():
            sys.path.insert(0, str(vendor))
    import ezdxf  # noqa: WPS433

    return ezdxf


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_bytes(path: Path) -> str:
    try:
        return sha256_file(path)
    except OSError:
        return ""


# --------------------------------------------------------------------------
# ingest：把 cad-file-reader 的产物搬成契约
# --------------------------------------------------------------------------
def _is_reader_artifact(payload: dict) -> bool:
    if not isinstance(payload, dict):
        return False
    return isinstance(payload.get("block_geometry"), list)


def build_contract(artifact_path: Path, source_file: Path | None) -> dict:
    """只搬运 cad-file-reader 给出的块证据，不做任何推断。"""
    payload = json.loads(artifact_path.read_text(encoding="utf-8"))
    if not _is_reader_artifact(payload):
        raise SystemExit(
            f"❌ {artifact_path.name} 里没有 block_geometry，不是 cad-file-reader 的块识图产物。\n"
            "   请先跑：\n"
            "     cad-file-reader/scripts/cad_scan.sh 图.dxf --with-geom --with-block-expand \\\n"
            "       --detail-json 详情.json --format json -o 扫描"
        )

    blocks: dict[str, dict] = {}
    nested: dict[str, list] = {}
    units = None
    sources: set[str] = set()
    block_notes: list[str] = []
    for entry in payload["block_geometry"]:
        src = entry.get("source_path")
        if src:
            sources.add(str(src))
        if entry.get("units"):
            units = entry.get("units")
        for note in entry.get("notes") or []:
            text = str(note).strip()
            if text and text not in block_notes:
                block_notes.append(text)
        for row in entry.get("blocks") or []:
            name = str(row.get("block_name") or row.get("name") or "")
            if not name:
                continue
            kind = str(row.get("source") or "")
            if kind == "dxf_block_definition":
                entry = blocks.setdefault(name, {"base_point": row.get("base_point"), "refs": []})
                if entry.get("base_point") is None:
                    entry["base_point"] = row.get("base_point")
                # 底座 0.42.3 起会收录动态块匿名块（*U）并给出 dynamic_of 原名
                if row.get("dynamic_of"):
                    entry["dynamic_of"] = str(row["dynamic_of"])
                if row.get("anonymous"):
                    entry["anonymous"] = True
                continue
            record = {
                "handle": row.get("handle"),
                "at": row.get("insert"),
                "layer": row.get("layer"),
                "rotation_deg": row.get("rotation_deg"),
                "scale": row.get("scale"),
                "parent": row.get("parent"),
                "kind": kind,
            }
            if kind == "dxf_top_insert":
                entry = blocks.setdefault(name, {"base_point": None, "refs": []})
                entry["refs"].append(record)
                # 实例级也可以反查原名：块定义行偶尔缺失，实例的 XDATA 更可靠
                if row.get("dynamic_of") and not entry.get("dynamic_of"):
                    entry["dynamic_of"] = str(row["dynamic_of"])
                if row.get("anonymous"):
                    entry["anonymous"] = True
            else:
                nested.setdefault(name, []).append(record)

    target = source_file
    if target is None:
        if len(sources) == 1:
            target = Path(next(iter(sources)))
        else:
            raise SystemExit("❌ 产物里有多张图或没有来源路径，请用 --source 指定这次要炸的图。")

    code_version, published_version = reader_versions()
    source_exists = Path(target).is_file()
    source_sha = _sha256_bytes(target) if source_exists else None
    # provenance + contract_id 是来源闸门（码 22）要的两样东西：
    # 前者证明块证据出自 cad-file-reader，后者让台账能追到"哪一次识图"。
    contract = {
        "schema": CONTRACT_SCHEMA,
        "provenance": "reader",
        "contract_id": f"cadex:{(source_sha or 'nohash')[:10]}",
        "reader": {
            "skill": READER_SKILL,
            "version": code_version,
            "published_version": published_version,
            "artifact": str(artifact_path),
            "artifact_sha256": _sha256_bytes(artifact_path),
            "block_geometry_entries": len(payload["block_geometry"]),
            "block_notes": block_notes[:60],
        },
        "source": {
            "file": str(target),
            "sha256": source_sha,
            "sha256_source": "local_hash" if source_exists else "missing_file",
        },
        "units": units,
        "blocks": blocks,
        "nested_blocks": nested,
        "boundary": (
            "只搬运 cad-file-reader 的块证据（块名/句柄/插入点/图层/旋转/缩放）；"
            "不含任何面积、长度、数量、造价结论，final_quantity=false。"
        ),
    }
    return contract


def cmd_ingest(args) -> int:
    # 契约是底座的产物：没有底座就没有可搬的东西（20）；要 --push 还得有总线（21）
    require_deps(need_bus=bool(args.push))
    artifact = Path(args.detail).expanduser().resolve()
    if not artifact.is_file():
        raise SystemExit(f"❌ 找不到识图产物：{artifact}")
    source = Path(args.source).expanduser().resolve() if args.source else None
    if source is not None:
        reject_drawing_source(source)      # 契约要挂 DXF 副本，不挂 DWG 原件
    contract = build_contract(artifact, source)
    out = Path(args.out).expanduser().resolve() if args.out else artifact.with_name(
        artifact.stem + ".explode-contract.json"
    )
    out.write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ 契约已生成：{out}")
    print(f"   块定义 {len(contract['blocks'])} 个，顶层引用 "
          f"{sum(len(b['refs']) for b in contract['blocks'].values())} 个")

    if args.push:
        client = bus_client()
        if client is None:
            raise SystemExit(
                "❌ 找不到 lis-skill-bus，无法推送契约。装好后重试：bash lis-skill-bus/install_skillbus.sh --apply"
            )
        import os
        import subprocess

        project = args.project or "default"
        sha = (contract.get("source") or {}).get("sha256") or ""
        # 总线的 find-contract 只认带 _id 的条目（_last 会被跳过），按底座同一约定生成
        entry = dict(contract)
        entry["_id"] = f"cadex:{project}:{(sha[:10] or 'noloc')}"
        entry["_source_sha256"] = sha
        entry_file = Path(tempfile.mkdtemp(prefix="cadex_push_")) / "entry.json"
        entry_file.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")

        cmd = [
            sys.executable, str(client), "push",
            "--project", project,
            "--skill", "cad-block-explode",
            "--entry-file", str(entry_file),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ))
        if proc.returncode != 0:
            print(proc.stdout[-500:], proc.stderr[-500:], file=sys.stderr)
            raise SystemExit("❌ 推送总线失败")
        print(f"✅ 已推送到总线：project={project}，entry={entry['_id']}")
        if proc.stdout.strip():
            print("   " + proc.stdout.strip().splitlines()[-1][:200])
    return 0


# --------------------------------------------------------------------------
# 契约读取与目标筛选
# --------------------------------------------------------------------------
def load_contract(path: Path) -> dict:
    if not path.is_file():
        _stop(EXIT_CONTRACT, f"契约文件不存在：{path}",
              "先跑 ingest 生成契约；本技能不接受没有契约的炸块。")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        _stop(EXIT_CONTRACT, f"契约 JSON 解析失败：{path} 第 {exc.lineno} 行：{exc.msg}",
              f"python3 -m json.tool {path}")
    if data.get("schema") != CONTRACT_SCHEMA and not _is_reader_artifact(data):
        _stop(
            EXIT_CONTRACT,
            f"{path.name} 既不是 {CONTRACT_SCHEMA} 契约，也不是 cad-file-reader 的块识图产物。",
            "先用 ingest 子命令把底座产物转成契约。",
        )
    if _is_reader_artifact(data) and data.get("schema") != CONTRACT_SCHEMA:
        data = build_contract(path, None)
    # 来源闸门放在这里：list 和 explode 都要过，避免"看清单能用、真炸才发现契约是拼的"
    data["_origin"] = require_contract_origin(data, path)
    return data


def verify_source(contract: dict, source: Path) -> tuple[bool, str]:
    want = (contract.get("source") or {}).get("sha256")
    got = sha256_file(source)
    if not want:
        return False, (
            "契约里没有源图 sha256（生成契约时原图不存在），无法证明契约与这张图同源。"
            "请对着现有文件重新 ingest。"
        )
    if want != got:
        return False, (
            f"源图指纹不一致：契约 {want[:12]}… ≠ 当前文件 {got[:12]}…。"
            "说明契约不是这张图识出来的，拒绝执行。"
        )
    return True, ""


def _handle_candidates(value) -> set[int]:
    """用户可能给十六进制（CAD 里看到的样子）或十进制（契约里的样子），两种都收。"""
    if value is None:
        return set()
    if isinstance(value, int):
        return {value}
    text = str(value).strip().upper().replace("0X", "")
    out: set[int] = set()
    for base in (16, 10):
        try:
            out.add(int(text, base))
        except ValueError:
            continue
    return out


def _norm_handle(value) -> int | None:
    """契约里的句柄是十进制整数；DXF 句柄是十六进制字符串。统一成整数比较。"""
    if value is None:
        return None
    if isinstance(value, int):
        return value
    text = str(value).strip().upper()
    try:
        return int(text, 16)
    except ValueError:
        return None


def _skipped_insert_notes(contract: dict) -> list[str]:
    """底座识图时自己记下"跳过了哪些块引用"——这里只读它的记录，不自己扫图。"""
    notes = (contract.get("reader") or {}).get("block_notes") or []
    return [str(n) for n in notes if "无同名块定义" in str(n)]


def top_refs(contract: dict) -> list[dict]:
    rows: list[dict] = []
    for name, block in (contract.get("blocks") or {}).items():
        for ref in block.get("refs") or []:
            if ref.get("kind") != "dxf_top_insert":
                continue
            row = {"block": name, **ref}
            # 动态块：块名是 *U1，用户认识的是 dynamic_of 里的原名
            if block.get("dynamic_of"):
                row["dynamic_of"] = block["dynamic_of"]
            if block.get("anonymous"):
                row["anonymous"] = True
            rows.append(row)
    return rows


def pick_targets(contract: dict, args) -> tuple[list[dict], list[str]]:
    warnings: list[str] = []
    refs = top_refs(contract)
    if not refs and not args.handle:
        raise SystemExit("❌ 契约里没有顶层块引用，没什么可炸的。")

    if args.block:
        names = []
        for raw in args.block:
            names += [p.strip() for p in str(raw).replace("，", ",").split(",") if p.strip()]
        # 用户眼里的"块名"可能是动态块原名（dynamic_of），也可能是 *U 内部名
        known = {ref["block"] for ref in refs if ref.get("block")}
        known |= {ref["dynamic_of"] for ref in refs if ref.get("dynamic_of")}
        unknown = [n for n in names if n not in known]
        if unknown:
            hint = ""
            skipped = _skipped_insert_notes(contract)
            if skipped:
                hint = (
                    f"\n   底座识图时跳过了 {len(skipped)} 个块引用（"
                    + "；".join(skipped[:3])
                    + "）。\n   这类多是动态块的匿名实例（*U 开头），底座不记块名，"
                    "所以要炸只能在图里选中它查句柄，再用 --handle 指定。"
                )
            elif any(n.startswith("*") for n in unknown):
                hint = (
                    "\n   注：*U 开头是动态块的匿名内部名，底座不记录这类实例的块名。"
                    "请在 CAD 里选中该实例查句柄，再用 --handle 指定。"
                )
            raise SystemExit(
                f"❌ 契约里没有这些块：{', '.join(unknown)}\n"
                f"   可用块名：{', '.join(sorted(known))}{hint}"
            )
        refs = [
            ref for ref in refs
            if (ref.get("block") in names) or (ref.get("dynamic_of") in names)
        ]

    if args.handle:
        # 每个用户输入单独成组：63 既可能是十六进制也可能是十进制，
        # 两个候选代表"同一个目标"，不能拆成两个目标。
        picked: list[dict] = []
        uncovered_inputs: list[dict] = []
        for raw in args.handle:
            candidates = _handle_candidates(raw)
            if not candidates:
                warnings.append(f"句柄写法认不出：{raw}")
                continue
            hit = [
                ref for ref in refs
                if _handle_candidates(ref.get("handle")) & candidates
            ]
            if hit:
                picked.extend(hit)
            else:
                uncovered_inputs.append({
                    "block": None,
                    "handle": str(raw).strip(),
                    "kind": "user_handle",
                    "at": None,
                    "layer": None,
                    "candidates": sorted(candidates),
                })
        if uncovered_inputs:
            # 用户显式给的句柄即使契约没覆盖也执行——目标由用户指定，不是本技能推测。
            # 典型场景：动态块 *U 匿名实例，底座不记录其块名。
            warnings.append(
                f"{len(uncovered_inputs)} 个句柄不在契约里（多为动态块匿名实例），"
                "按用户显式指定在图里直接查找："
                + ", ".join(item["handle"] for item in uncovered_inputs[:6])
            )
        refs = picked + uncovered_inputs

    if args.at:
        try:
            tx, ty = [float(v) for v in str(args.at).replace("，", ",").split(",")[:2]]
        except Exception:
            raise SystemExit("❌ --at 要写成 x,y（图纸坐标）")
        # 用户用 --handle 显式钉住的目标没有契约坐标，不该被 --at 悄悄过滤掉
        pinned = [ref for ref in refs if ref.get("kind") == "user_handle"]
        scoreable = [ref for ref in refs if ref.get("kind") != "user_handle"]
        if pinned:
            warnings.append(
                f"--at 只用于在契约块里挑最近的；{len(pinned)} 个 --handle 显式目标不受它影响，照炸"
            )
        if not scoreable:
            return pinned, warnings
        scored = []
        for ref in scoreable:
            at = ref.get("at") or [None, None]
            try:
                dist = math.hypot(float(at[0]) - tx, float(at[1]) - ty)
            except (TypeError, ValueError):
                dist = float("inf")
            scored.append((dist, ref))
        scored.sort(key=lambda item: item[0])
        near = [ref for dist, ref in scored if dist <= args.tol]
        if not near:
            if pinned:
                return pinned, warnings
            warnings.append(
                f"--at 附近 {args.tol} 内没有契约块，最近的在 {scored[0][0]:.1f} 处，已跳过"
            )
            return [], warnings
        refs = near + pinned

    if not refs and not warnings:
        warnings.append("没有匹配到要炸开的块引用")
    return refs, warnings


_BUILTIN_SYMBOLS = {
    "_archtick", "_closedfilled", "_closed", "_closedblank", "_oblique", "_open",
    "_open90", "_open30", "_dot", "_dotsmall", "_dotblank", "_dotsmallblank",
    "_small", "_none", "_box", "_boxfilled", "_datum", "_integral", "_user",
    "_center", "_origin", "_tick", "_arrow", "_solid",
}

# 天正一类国产插件自动生成的符号块（轴号、标高、索引），实测出现在装配式结构、
# 内装排版、钢结构预埋图上，单张图动辄几千个实例。它们不是 AutoCAD 内置名字，
# 所以单列一类，不混进"内置符号"里冒充。
_ADDON_SYMBOLS = {
    "_tsdbk", "_bwk", "_fzh", "_axiso", "_yzh", "_tsym", "_tsymh", "_dimbk",
    "_sym", "_tlabel", "_index", "_title",
}


def _cell(text, width: int) -> str:
    """按显示宽度截断并补空格：中文占两格，直接用 f-string 对齐整张表都是歪的。"""
    out: list[str] = []
    used = 0
    for ch in str(text):
        w = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        if used + w > width - 2:
            out.append("…")
            used += 1
            break
        out.append(ch)
        used += w
    return "".join(out) + " " * max(0, width - used)


def _classify_block_name(name: str) -> tuple[str, bool]:
    """给块名分类，并判断这个名字人能不能认出来。

    真实图 121 个块定义里大半是标注箭头（_ArchTick 之类）、外部参照（*X）、
    程序匿名块（A$C…/GUID），用户真正要炸的业务块埋在里面认不出来。
    分类只用来把噪音和候选分开，不改任何块语义。
    """
    text = str(name or "")
    upper = text.upper()
    # DWG 转换有时会把块名写成控制字符乱码（实测某结构图 4 个块名含 \x01），
    # 这种名字在终端里是一堆方块，说是"具名块"等于骗人。
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text) or "\ufffd" in text:
        return "名称乱码", False
    if upper.startswith("*X"):
        return "外部参照", True
    if upper.startswith("*D"):
        return "标注块", True
    if upper.startswith("*T"):
        return "表格块", True
    if upper.startswith("*U"):
        return "动态块", True
    if text.startswith("*"):
        return "匿名块", False
    if text.lower() in _BUILTIN_SYMBOLS:
        return "内置符号", True
    if text.lower() in _ADDON_SYMBOLS:
        return "软件符号", True
    if upper.startswith("A$C"):
        return "程序匿名块", False
    if text.startswith("{"):
        return "GUID块", False
    if text.isdigit():
        return "数字名块", False
    return "具名块", True


def _display_name(name: str, kind: str, dyn: str | None) -> str:
    """把名字转成人能看的样子：控制字符乱码不能原样打到终端，会撕掉整行。"""
    text = name
    if kind == "名称乱码":
        text = f"<名称乱码 {len(name)} 字符>"
    elif any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        text = "".join(ch if 32 <= ord(ch) != 127 else "?" for ch in text)
    return f"{text} → {dyn}" if dyn else text


def _fmt_num(value) -> str:
    """坐标一律十进制，不用科学计数法。

    真实建筑图坐标动辄上百万，`f"{1.00804e6:g}"` 会输出 `1.00804e+06`，
    用户既读不出也抄不进 `--at`。这里固定两位小数并去掉多余的零。
    """
    if value is None:
        return "-"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    text = f"{num:.2f}".rstrip("0").rstrip(".")
    return text or "0"


def print_block_table(contract: dict, min_instances: int = 1,
                      only_type: str | None = None) -> None:
    blocks = contract.get("blocks") or {}
    nested = contract.get("nested_blocks") or {}
    print(f"契约来源：{contract.get('reader', {}).get('artifact')}")
    print(f"源图：{contract.get('source', {}).get('file')}")
    print()
    head = (_cell("块名", 26) + _cell("类型", 12) + f"{'顶层引用':>10}{'嵌套':>6}  "
            + _cell("图层", 12) + "插入点（前3个）")
    print(head)
    print("-" * 104)
    kinds: Counter = Counter()
    unreadable = 0
    shown = 0
    hidden = 0
    def _order(block_name: str):
        block_kind, _ = _classify_block_name(block_name)
        # 填充/标注箭头/软件符号这类实例数最多，排在前面会把业务块挤到屏幕外
        return (block_kind in ("内置符号", "软件符号"),
                -len(blocks[block_name].get("refs") or []), block_name)

    for name in sorted(blocks, key=_order):
        entry = blocks[name]
        refs = entry.get("refs") or []
        kind, readable = _classify_block_name(name)
        kinds[kind] += 1
        if not readable:
            unreadable += 1
        if only_type and kind != only_type:
            continue
        if len(refs) < min_instances:
            hidden += 1
            continue
        dyn = entry.get("dynamic_of")
        label = _display_name(name, kind, dyn)
        layers = ",".join(sorted({str(r.get("layer")) for r in refs if r.get("layer")})) or "-"
        spots = "; ".join(
            f"({_fmt_num(r['at'][0])},{_fmt_num(r['at'][1])})" if r.get("at") else "-"
            for r in refs[:3]
        )
        flag = "" if refs else "  ⚠️ 仅块定义"
        warn = "" if readable else "  ⚠️ 名称不可辨"
        print(
            _cell(label, 26) + _cell(kind, 12) + f"{len(refs):>10}{len(nested.get(name) or []):>6}  "
            + _cell(layers, 12) + f"{spots or '-'}{flag}{warn}"
        )
        shown += 1
    print()
    print("顶层引用 = 可以直接炸的实例；嵌套出现 = 只作为别的块内子块存在，需先炸父块")
    summary = "、".join(f"{k} {v}" for k, v in kinds.most_common())
    print(f"共 {len(blocks)} 个块定义：{summary}（当前显示 {shown} 个）")
    if hidden:
        if min_instances <= 1:
            print(f"另有 {hidden} 个块只有定义、没有顶层引用，不能直接炸，已隐藏")
        else:
            print(f"已按 --min-instances {min_instances} 隐藏 {hidden} 个实例数不足的块")
    if unreadable:
        garbled = sum(1 for n in blocks if _classify_block_name(n)[0] == "名称乱码")
        hint = "其中 {0} 个块名认不出来（A$C…/GUID/纯数字{1}）".format(
            unreadable, "/转换乱码" if garbled else "")
        if garbled:
            hint += "，乱码是 DWG 转换时的编码问题，换个转换工具或让原设计院另存 DXF 更稳"
        print(hint + "。认不出就按位置炸：先用 --refs-for 或 CAD 里量坐标，再 --handle/--at")
    dynamic = {n: b["dynamic_of"] for n, b in blocks.items() if b.get("dynamic_of")}
    if dynamic:
        print("动态块（*U 匿名块）可用原名直接炸："
              + "、".join(f"{v}（{len(blocks[k].get('refs') or [])} 个实例）"
                          for k, v in dynamic.items()))
    if blocks:
        print("想确认是哪一个：list --refs-for <块名> 列出全部实例坐标与句柄，再 explode --handle <句柄>")


def print_block_refs(contract: dict, wanted: str) -> int:
    """列出某个块的每一个实例，供「按位置认块」用。"""
    blocks = contract.get("blocks") or {}
    name = wanted if wanted in blocks else None
    if name is None:
        # 允许只写一部分，块名太长时用户抄不全
        hits = [k for k in blocks if wanted.lower() in k.lower()]
        if len(hits) == 1:
            name = hits[0]
        elif hits:
            print(f"❌ “{wanted}”匹配到 {len(hits)} 个块，请写完整：")
            for hit in hits[:12]:
                print(f"   {hit}")
            return 2
        else:
            print(f"❌ 契约里没有块“{wanted}”。先用 list 看有哪些块。")
            return 2

    entry = blocks[name]
    refs = entry.get("refs") or []
    dyn = entry.get("dynamic_of")
    print(f"块：{name}" + (f" → 动态块原名 {dyn}" if dyn else ""))
    print(f"顶层引用 {len(refs)} 个；源图 {contract.get('source', {}).get('file')}")
    if not refs:
        print("这个块只有定义、没有顶层引用：它只作为别的块的内子块存在，需要先炸父块。")
        return 0
    print()
    head = (f"{'#':>4}  {'句柄':>8}  " + f"{'X':>14}{'Y':>16}  "
            + _cell("图层", 14) + f"{'旋转':>7}  缩放")
    print(head)
    print("-" * (len(head) + 6))
    for idx, ref in enumerate(refs, 1):
        at = ref.get("at") or []
        x = _fmt_num(at[0]) if len(at) > 0 else "-"
        y = _fmt_num(at[1]) if len(at) > 1 else "-"
        scale = ref.get("scale") or []
        scale_txt = "×".join(_fmt_num(s) for s in scale) if scale else "-"
        if scale and all(abs(float(s) - 1.0) < 1e-9 for s in scale):
            scale_txt = "原始"
        rot = ref.get("rotation_deg")
        rot_txt = f"{float(rot):g}" if rot is not None else "-"
        print(f"{idx:>4}  {str(ref.get('handle') or '-'):>8}  {x:>14}{y:>16}  "
              + _cell(str(ref.get("layer") or "-"), 14) + f"{rot_txt:>7}  {scale_txt}")
    print()
    print("炸其中一个：explode --source <图> --handle <句柄>")
    print("炸全部：explode --source <图> --block <块名>")
    return 0


# --------------------------------------------------------------------------
# 炸开
# --------------------------------------------------------------------------
def _inherit(entities, parent: dict, keep_layer: bool) -> Counter:
    touched: Counter = Counter()
    for entity in entities:
        dxf = entity.dxf
        try:
            if not keep_layer and str(getattr(dxf, "layer", "") or "") == "0":
                dxf.layer = parent["layer"]
                touched["layer"] += 1
            color = getattr(dxf, "color", 256)
            if (256 if color is None else int(color)) == 0:
                dxf.color = parent["color"] if parent["color"] not in (0, None) else 256
                touched["color"] += 1
            if str(getattr(dxf, "linetype", "") or "").upper() == "BYBLOCK":
                dxf.linetype = "BYLAYER" if str(parent["linetype"]).upper() == "BYBLOCK" else parent["linetype"]
                touched["linetype"] += 1
            lineweight = getattr(dxf, "lineweight", -1)
            if (-1 if lineweight is None else int(lineweight)) == -2:
                dxf.lineweight = -1 if parent["lineweight"] in (-2, None) else parent["lineweight"]
                touched["lineweight"] += 1
        except Exception:
            touched["skipped"] += 1
    return touched


def _snapshot(insert) -> dict:
    dxf = insert.dxf
    color = getattr(dxf, "color", 256)
    lineweight = getattr(dxf, "lineweight", -1)
    return {
        "layer": str(getattr(dxf, "layer", "0") or "0"),
        "color": 256 if color is None else int(color),
        "linetype": str(getattr(dxf, "linetype", "BYLAYER") or "BYLAYER"),
        "lineweight": -1 if lineweight is None else int(lineweight),
    }


def _array_replicas(entity) -> int:
    """MINSERT 的阵列份数；普通 INSERT 返回 1。"""
    try:
        cols = int(entity.dxf.get("column_count", 1) or 1)
        rows = int(entity.dxf.get("row_count", 1) or 1)
    except Exception:
        return 1
    return max(1, cols) * max(1, rows)


def _estimate_entities(doc, name: str, depth: int, level: int = 0,
                       path: frozenset[str] = frozenset()) -> int:
    """按 depth 推算炸一个实例会产出多少实体（含内嵌 MINSERT 阵列倍数）。

    只读者：遍历块定义数实体，不改文档，不产生识图结论。
    path 记录当前递归链上的块名：自引用/循环嵌套的坏图会让 --depth 0 无限下探，
    不拦住就会给出离谱的预估值（实测循环块曾报出 994）。
    """
    if name in path:
        return 0
    try:
        block = doc.blocks.get(name)
    except Exception:
        return 0
    path = path | {name}
    total = 0
    for entity in block:
        kind = entity.dxftype()
        replicas = _array_replicas(entity)
        if kind in ("INSERT", "MINSERT"):
            child = str(getattr(entity.dxf, "name", "") or "")
            if depth == 0 or level + 1 < depth:
                total += replicas * _estimate_entities(doc, child, depth, level + 1, path)
            else:
                total += replicas
        else:
            total += 1
    return total


def _layout_extents(doc):
    """合并所有布局的包围盒，用于炸开前后的一致性核对。"""
    from ezdxf import bbox as bbox_mod

    xmin = ymin = float("inf")
    xmax = ymax = float("-inf")
    for _space, layout in _iter_layouts(doc):
        try:
            ext = bbox_mod.extents(layout, fast=True)
        except Exception:
            continue
        if not ext.has_data:
            continue
        xmin, ymin = min(xmin, ext.extmin.x), min(ymin, ext.extmin.y)
        xmax, ymax = max(xmax, ext.extmax.x), max(ymax, ext.extmax.y)
    if xmin == float("inf"):
        return None
    return [round(xmin, 6), round(ymin, 6), round(xmax, 6), round(ymax, 6)]


def _compare_extents(before, after) -> dict:
    """炸开不应改变图形的整体范围；变了就说明有东西丢了或跑偏了。"""
    if before is None or after is None:
        missing = []
        if before is None:
            missing.append("炸开前")
        if after is None:
            missing.append("炸开后")
        return {
            "ok": None,
            "reason": "{}包围盒算不出来（图可能是空的，或含循环引用/ACIS 等不可解析对象），"
                      "本次无法核对是否丢图".format("与".join(missing)),
        }
    scale = max(before[2] - before[0], before[3] - before[1], 1.0)
    deltas = [abs(a - b) for a, b in zip(before, after)]
    max_delta = max(deltas)
    relative = max_delta / scale
    return {
        "ok": relative <= 1e-3,
        "before": before,
        "after": after,
        "max_delta": round(max_delta, 6),
        "relative_delta": round(relative, 8),
        "tol_relative": 1e-3,
    }


def _dynamic_original_name(insert) -> str | None:
    """动态块实例的名字是 *U123 这种内部名，真名挂在 XDATA 上。

    只是把内部名翻译成人能认的名字，不改变任何块语义。
    """
    for tag in ("AcDbBlockRepBTag", "AcDbBlockRepETag"):
        try:
            xdata = insert.get_xdata(tag)
        except Exception:
            continue
        for code, value in xdata:
            if code == 1005 and isinstance(value, str) and value:
                return value
    return None


def _uncovered_kinds(bucket: Counter) -> Counter:
    """把"契约没覆盖的实例"按 AutoCAD 内部块前缀分类。

    直接报"多为动态块匿名实例"是错的：实测真实图里出现的是 *X（外部参照）、
    *D（标注）、*T（表格），这些本来就不是可炸对象；真正可炸的具名块是另一类。
    分清楚才不会把用户推去对 XREF 用 --handle。
    """
    kinds: Counter = Counter()
    for label, cnt in bucket.items():
        base = str(label).split("（")[0].split("(")[0]
        if base.upper().startswith("*X"):
            kinds["xref"] += cnt
        elif base.upper().startswith("*D"):
            kinds["dim"] += cnt
        elif base.upper().startswith("*T"):
            kinds["table"] += cnt
        elif base.upper().startswith("*U"):
            kinds["dynamic"] += cnt
        elif base.startswith("*"):
            kinds["anon"] += cnt
        else:
            kinds["named"] += cnt
    return kinds


_DXF_VERSION_ALIASES = {
    "R12": "AC1009",
    "R2000": "AC1015",
    "R2004": "AC1018",
    "R2007": "AC1021",
    "R2010": "AC1024",
    "R2013": "AC1027",
    "R2018": "AC1032",
}


def _normalize_dxf_version(value) -> str | None:
    """用户说 R2018 还是 AC1032 都收，统一成 ezdxf 认的代号。"""
    if not value:
        return None
    text = str(value).strip().upper().replace(" ", "")
    if text in _DXF_VERSION_ALIASES:
        return _DXF_VERSION_ALIASES[text]
    if text.startswith("AC") and text[2:].isdigit():
        return text
    raise SystemExit(
        f"❌ 认不出 DXF 版本：{value}\n"
        f"   可用：{', '.join(_DXF_VERSION_ALIASES)}（或 AC1009/AC1015/… 这类代号）"
    )


def resolve_contract_from_bus(source: Path, project: str) -> Path:
    """不给 --contract 时，强制走总线按源图指纹取契约。取不到就停，不自行识图。"""
    client = bus_client()
    if client is None:
        raise SystemExit(
            "❌ 找不到 lis-skill-bus。正式链路必须是 cad-file-reader → 契约 → 总线 → 本技能；\n"
            "   装好总线（bash lis-skill-bus/install_skillbus.sh --apply）后重试，\n"
            "   或显式用 --contract 指定已生成的契约文件。"
        )
    import subprocess

    proc = subprocess.run(
        [sys.executable, str(client), "find-contract",
         "--project", project, "--source-file", str(source)],
        capture_output=True, text=True,
    )
    text = (proc.stdout or "").strip()
    try:
        payload = json.loads(text[text.index("{"):])
    except Exception:
        raise SystemExit(
            "❌ 从总线取契约失败，输出无法解析：\n" + (text or proc.stderr)[:500]
        )
    if not payload.get("hit"):
        raise SystemExit(
            f"❌ 总线里没有这张图的契约（project={project}，{payload.get('reason')}）。\n"
            "   先让底座识图并入库：\n"
            "     cad-file-reader/scripts/cad_scan.sh 图.dxf --with-geom --with-block-expand \\\n"
            "       --detail-json 详情.json --format json -o 扫描\n"
            "     cad_block_explode.sh ingest --detail 详情.json --source 图.dxf "
            f"--push --project {project}"
        )
    entry = payload.get("entry") or {}
    if entry.get("schema") != CONTRACT_SCHEMA:
        raise SystemExit(
            f"❌ 总线命中的条目不是 {CONTRACT_SCHEMA}（schema={entry.get('schema')}）。\n"
            "   请先 ingest 成 explode 契约再 push。"
        )
    tmp = Path(tempfile.mkdtemp(prefix="cad_bus_contract_")) / "contract.json"
    tmp.write_text(json.dumps(entry, ensure_ascii=False, indent=2), encoding="utf-8")
    return tmp


# ----------------------------------------------------------------- DWG 输出
#
# DWG 是闭源格式，能可靠写它的只有 ODA（Open Design Alliance）的官方转换器。
# 本机不要用 libredwg 兜底：实测它的 dxf2dwg 在真实图上写出的是损坏位流
# （dwgread 报 bit_read_RC buffer overflow、图层读不出），交出去比不交更糟。
# 所以这里只认 ODA：装了就用，没装就明说，绝不拿坏文件充数。

ODA_CANDIDATES = (
    "/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter",
    "/Applications/ODAFileConverter 2026.app/Contents/MacOS/ODAFileConverter",
    "/Applications/ODAFileConverter 2024.app/Contents/MacOS/ODAFileConverter",
    "~/Applications/ODAFileConverter.app/Contents/MacOS/ODAFileConverter",
)

# ODA 命令行只认 ACADxxxx 这套代号，用户更习惯说 R2013/R2000，两边都收
DWG_VERSION_MAP = {
    "R2000": "ACAD2000", "AC1015": "ACAD2000",
    "R2004": "ACAD2004", "AC1018": "ACAD2004",
    "R2007": "ACAD2007", "AC1021": "ACAD2007",
    "R2010": "ACAD2010", "AC1024": "ACAD2010",
    "R2013": "ACAD2013", "AC1027": "ACAD2013",
    "R2018": "ACAD2018", "AC1032": "ACAD2018",
    "ACAD2000": "ACAD2000", "ACAD2004": "ACAD2004", "ACAD2007": "ACAD2007",
    "ACAD2010": "ACAD2010", "ACAD2013": "ACAD2013", "ACAD2018": "ACAD2018",
}
DEFAULT_DWG_VERSION = "ACAD2013"   # AutoCAD 2012 起都能开，比 ACAD2018 兼容面广


def find_oda() -> Path | None:
    env = os.environ.get("ODA_FILE_CONVERTER")
    for raw in ([env] if env else []) + list(ODA_CANDIDATES):
        path = Path(raw).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def _oda_version(oda: Path) -> str | None:
    import plistlib

    try:
        with (oda.parent.parent / "Info.plist").open("rb") as fh:
            return str(plistlib.load(fh).get("CFBundleShortVersionString"))
    except Exception:  # noqa: BLE001
        return None


def _scan_dxf(path: Path) -> dict:
    """流式数 DXF 的实体数与图层名，不建实体树。

    回读校验要跑在大图上（50 万实体 / 100 MB+），用 ezdxf 全量解析要多花
    7 秒和近 1 GB 内存；这里只按组码配对扫一遍文本，秒级完成。
    """
    entities = 0
    layers: set[str] = set()
    section = None
    want_section_name = False
    in_layer_record = False
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        it = iter(fh)
        for raw in it:
            try:
                code = int(raw.strip())
            except ValueError:
                continue
            try:
                value = next(it).strip()
            except StopIteration:
                break
            if want_section_name:
                want_section_name = False
                if code == 2:
                    section = value.upper()
                continue
            if code == 0:
                in_layer_record = False
                tag = value.upper()
                if tag == "SECTION":
                    want_section_name = True
                elif tag == "ENDSEC":
                    section = None
                elif section == "ENTITIES":
                    entities += 1
                elif section == "TABLES":
                    in_layer_record = tag == "LAYER"
                continue
            if in_layer_record and code == 2:
                layers.add(value)
                in_layer_record = False
    return {"entities": entities, "layers": layers}


def _run_oda(oda: Path, src: Path, target: Path, kind: str, version: str,
             audit: bool = True, timeout: int = 900) -> Path:
    """按 ODA 命令行约定转一次：输入目录 输出目录 版本 类型 递归 审核 过滤。

    ODA 只按目录工作，会把目录里所有匹配文件都转一遍。所以每次都在临时目录里
    放一份输入、也只从临时输出目录里取结果，绝不把用户目录里别的图纸连带转掉。
    落地文件名按调用方给的 target 走，不让 ODA 用输入名推导——两者不一致时会写出错名。
    """
    work = Path(tempfile.mkdtemp(prefix="cad_ex_oda_"))
    try:
        indir, outdir = work / "in", work / "out"
        indir.mkdir()
        outdir.mkdir()
        staged = indir / src.name
        try:
            os.link(src, staged)      # 同卷硬链接，省一次 100 MB 拷贝
        except OSError:
            shutil.copy2(src, staged)
        cmd = [str(oda), str(indir), str(outdir), version, kind,
               "0", "1" if audit else "0", "*" + src.suffix.lower()]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"ODA 转换超时（>{timeout}s）")
        produced = sorted(p for p in outdir.iterdir()
                          if p.suffix.lower() == "." + kind.lower())
        if not produced:
            tail = ((proc.stdout or "") + (proc.stderr or "")).strip()[-300:]
            raise RuntimeError(f"ODA 没产出 {kind}（退出码 {proc.returncode}）{tail}")
        target.parent.mkdir(parents=True, exist_ok=True)
        os.replace(produced[0], target)
        return target
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _verify_dwg(oda: Path, dwg: Path, dxf: Path, version: str) -> dict:
    """把 DWG 转回 DXF，比对实体数与图层集合——这是「能打开且没丢东西」的硬证据。"""
    base = _scan_dxf(dxf)
    tmpdir = Path(tempfile.mkdtemp(prefix="cad_ex_verify_"))
    try:
        back = _run_oda(oda, dwg, tmpdir / "roundtrip.dxf", "DXF", version, audit=False)
        got = _scan_dxf(back)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"回读失败：{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    missing = sorted(base["layers"] - got["layers"])
    extra = sorted(got["layers"] - base["layers"])
    ok = base["entities"] == got["entities"] and not missing
    return {
        "ok": ok,
        "method": "ODA 回读 DWG→DXF，比对实体数与图层集合",
        "entities": got["entities"],
        "entities_expected": base["entities"],
        "layers": len(got["layers"]),
        "layers_expected": len(base["layers"]),
        "missing_layers": missing[:10],
        "extra_layers": extra[:10],
    }


def write_dwg(dxf: Path, dwg: Path, version: str, verify: bool = True) -> dict:
    """DXF → DWG。校验不过就删掉产物，只留 DXF，不交半成品。"""
    oda = find_oda()
    if oda is None:
        return {
            "ok": False, "reason": "no-oda",
            "hint": "没检测到 ODA File Converter，只输出 DXF；装好后同一命令自动带出 DWG",
        }
    result: dict = {
        "ok": False, "tool": "ODAFileConverter", "tool_path": str(oda),
        "version": version, "verification": "回读校验" if verify else "未做",
    }
    tool_version = _oda_version(oda)
    if tool_version:
        result["tool_version"] = tool_version
    try:
        produced = _run_oda(oda, dxf, dwg, "DWG", version)
        result["file"] = str(produced)
        result["bytes"] = produced.stat().st_size
        result["sha256"] = _sha256_bytes(produced)
        if verify:
            check = _verify_dwg(oda, produced, dxf, version)
            result["verify"] = check
            if not check.get("ok"):
                produced.unlink(missing_ok=True)
                result["reason"] = "verify-failed"
                return result
        result["ok"] = True
        return result
    except Exception as exc:  # noqa: BLE001
        Path(dwg).unlink(missing_ok=True)
        result["reason"] = f"{type(exc).__name__}: {exc}"
        return result


def cmd_explode(args) -> int:
    # 入口闸门：底座/总线缺一个都不进链路（20/21），与其余算量技能同一套码
    require_deps(need_bus=True)
    dxf_version = _normalize_dxf_version(getattr(args, "dxf_version", None))
    source = Path(args.source).expanduser().resolve()
    reject_drawing_source(source)          # DWG/DWT 在闸门就拦（23），不留给 ezdxf 报错
    if not source.is_file():
        raise SystemExit(f"❌ 找不到源图：{source}")
    if source.suffix.lower() != ".dxf":
        raise SystemExit(
            f"❌ 只接受 DXF：{source.name}\n"
            "   本技能不解析 DWG（识图红线）。请先用底座转出 DXF 副本：\n"
            "     cad-file-reader/scripts/convert_dwg.sh 图.dwg --out 副本.dxf\n"
            "   再对副本重新识图取契约：\n"
            "     cad-file-reader/scripts/cad_scan.sh 副本.dxf --with-geom --with-block-expand \\\n"
            "       --detail-json 详情.json --format json -o 扫描\n"
            "     cad_block_explode.sh ingest --detail 详情.json --source 副本.dxf"
        )

    if args.contract:
        contract_path = Path(args.contract).expanduser().resolve()
        contract = load_contract(contract_path)
    else:
        if not args.project:
            raise SystemExit(
                "❌ 没给 --contract 就必须给 --project，从总线按源图指纹取契约。\n"
                "   本技能不提供“自己扫一遍图”的退路。"
            )
        contract_path = resolve_contract_from_bus(source, args.project)
        contract = load_contract(contract_path)

    ok, reason = verify_source(contract, source)
    if not ok:
        _stop(EXIT_CONTRACT, reason,
              "对现在这份文件重新识图 → ingest 生成契约；拒绝用别的图识出来的契约开炸。")

    targets, warnings = pick_targets(contract, args)
    if not targets:
        for w in warnings:
            print(f"⚠️ {w}", file=sys.stderr)
        print("未做任何修改。", file=sys.stderr)
        return 1

    out = Path(args.out).expanduser().resolve() if args.out else source.with_name(
        f"{source.stem}_exploded.dxf"
    )
    if out.suffix.lower() != ".dxf":
        out = out.with_suffix(".dxf")
    if out == source:
        raise SystemExit("❌ 输出和源图相同，拒绝覆盖原图。")

    ezdxf = load_ezdxf()
    workdir = Path(tempfile.mkdtemp(prefix="cad_block_explode_"))
    try:
        doc = ezdxf.readfile(str(source), encoding=args.encoding)
        wanted: dict[int, dict] = {}
        for ref in targets:
            candidates = ref.get("candidates")
            handles = (
                [int(c) for c in candidates] if candidates
                else [_norm_handle(ref.get("handle"))]
            )
            for handle in handles:
                if handle:
                    wanted[handle] = ref
        pending = []
        seen_handles: set[int] = set()
        for space_name, layout in _iter_layouts(doc):
            for entity in layout:
                if entity.dxftype() not in ("INSERT", "MINSERT"):
                    continue
                handle = _norm_handle(getattr(entity.dxf, "handle", None))
                if handle in wanted and handle not in seen_handles:
                    pending.append(entity)
                    seen_handles.add(handle)
        found = seen_handles
        unresolved: list[str] = []
        for ref in targets:
            candidates = ref.get("candidates")
            group = {int(c) for c in candidates} if candidates else {_norm_handle(ref.get("handle"))}
            group = {g for g in group if g}
            if group and not (group & found):
                unresolved.append(str(ref.get("block") or ref.get("handle")))
        if unresolved:
            warnings.append(
                "有 {} 个目标在图里找不到对应句柄（{}）。图可能已被改过，或句柄写错了。".format(
                    len(unresolved), "、".join(unresolved[:6])
                )
            )
        if not pending:
            raise SystemExit(
                "❌ 指定的目标在当前图上一个都对不上（契约句柄或 --handle 给的句柄），拒绝盲炸。"
            )

        # 契约覆盖度如实提示：只计数，不参与目标选择，也不改任何判断
        # 底座只扫模型空间，所以图纸空间的实例单列：混在一起会让"未覆盖"虚高，
        # 用户会以为契约漏了模型空间里的块。
        contract_handles = {
            _norm_handle(ref.get("handle")) for ref in top_refs(contract)
        }
        uncovered: Counter = Counter()
        uncovered_paper: Counter = Counter()
        for space_name, layout in _iter_layouts(doc):
            bucket = uncovered if space_name == "Model" else uncovered_paper
            for entity in layout:
                if entity.dxftype() not in ("INSERT", "MINSERT"):
                    continue
                handle = _norm_handle(getattr(entity.dxf, "handle", None))
                if handle in contract_handles or handle in wanted:
                    continue
                name = str(getattr(entity.dxf, "name", "") or "?")
                real = _dynamic_original_name(entity) if name.startswith("*") else None
                label = f"{real}(动态)" if real else name
                bucket[label] += 1
        if uncovered:
            kinds = _uncovered_kinds(uncovered)
            parts = []
            if kinds["xref"]:
                parts.append(f"外部参照 *X {kinds['xref']} 个（块内无几何，本就不能炸）")
            if kinds["dim"]:
                parts.append(f"标注块 *D {kinds['dim']} 个（标注的箭头/符号，不是业务块）")
            if kinds["table"]:
                parts.append(f"表格块 *T {kinds['table']} 个")
            if kinds["dynamic"]:
                parts.append(f"动态块 *U {kinds['dynamic']} 个（本次契约没给原名，可用 --handle）")
            if kinds["anon"]:
                parts.append(f"其他匿名块 {kinds['anon']} 个")
            if kinds["named"]:
                parts.append(f"具名块 {kinds['named']} 个（不在本次契约内，重新识图可收进来）")
            actionable = kinds["named"] + kinds["anon"] + kinds["dynamic"]
            tail = ("要炸其中可炸的，在 CAD 里选中查句柄后用 --handle 指定"
                    if actionable else "这些都不是可炸的业务块，忽略即可")
            warnings.append(
                "图里另有 {} 个块实例不在契约覆盖内：{}。{}。".format(
                    sum(uncovered.values()),
                    "；".join(parts) if parts else "未分类",
                    tail,
                )
            )
        if uncovered_paper:
            warnings.append(
                "图纸空间还有 {} 个块实例（{}），底座只识模型空间，只能靠 --handle 指定。".format(
                    sum(uncovered_paper.values()),
                    "、".join(f"{k}×{v}" for k, v in uncovered_paper.most_common(3)),
                )
            )

        # 动态块实例的名字是 *U123 这种内部名；翻译成真名只是方便人看，不改语义
        dynamic_names: dict[str, str] = {}
        for insert in pending:
            name = str(getattr(insert.dxf, "name", "") or "")
            if name.startswith("*"):
                real = _dynamic_original_name(insert)
                if real:
                    dynamic_names.setdefault(name, real)

        if args.dry_run:
            total_now = sum(1 for _s, layout in _iter_layouts(doc) for _e in layout)
            projected = 0
            plan_map: dict[str, dict] = {}
            for insert in pending:
                name = str(getattr(insert.dxf, "name", "") or "")
                replicas = _array_replicas(insert)
                per_copy = _estimate_entities(doc, name, args.depth)
                projected += replicas * per_copy
                item = plan_map.setdefault(
                    name, {"block": name, "instances": 0, "replicas": 0, "per_copy": per_copy}
                )
                item["instances"] += 1
                item["replicas"] += replicas
            plan = list(plan_map.values())
            # 净增要减掉被替换掉的引用实体：每个目标 INSERT/MINSERT 炸完后自己消失，
            # 只留下 N 个新图元。只报"生成数"会高估，实例越多高估越多
            # （真实图 16 个实例：生成 48、净增 32，差的就是这 16 个引用）。
            removed = len(pending)
            net_added = projected - removed
            estimate = {
                "target_instances": len(pending),
                "target_copies": sum(item["replicas"] for item in plan),
                "depth": args.depth,
                "entities_now": total_now,
                "entities_generated": projected,
                "entities_removed": removed,
                "entities_projected_added": net_added,
                "entities_projected_after": total_now + net_added,
                "by_block": plan,
                "output": str(out),
                "output_exists": out.exists(),
                "dwg_output": (
                    str(out.with_suffix(".dwg")) if getattr(args, "dwg", True) else None
                ),
                "dwg_backend": (
                    str(find_oda()) if getattr(args, "dwg", True) and find_oda() else None
                ),
            }
            if args.json:
                print(json.dumps({"schema": LEDGER_SCHEMA, "dry_run": True,
                                  "estimate": estimate, "warnings": warnings},
                                 ensure_ascii=False, indent=2))
            else:
                print("🔍 干跑：只算不写，源图和磁盘都没动")
                print(f"   目标实例 {len(pending)} 个（阵列展开后 {estimate['target_copies']} 份）")
                for item in plan:
                    name, reps, per = item["block"], item["replicas"], item["per_copy"]
                    label = name if name not in dynamic_names else f"{name}（{dynamic_names[name]}）"
                    inst = item["instances"]
                    head = f"{label} ×{inst} 实例" if inst > 1 else label
                    print(f"     - {head}，共 {reps} 份画出，每份约 {per} 个图元")
                print(
                    f"   按 --depth {args.depth}：生成图元 {estimate['entities_generated']} 个，"
                    f"替换掉 {estimate['entities_removed']} 个引用，净增 {estimate['entities_projected_added']} 个；"
                    f"当前 {total_now} 个 → 约 {estimate['entities_projected_after']} 个"
                )
                if out.exists():
                    print(f"   注意：{out.name} 已存在，真正执行时要加 --overwrite")
                if estimate["dwg_output"]:
                    if estimate["dwg_backend"]:
                        print(f"   将同时写出：{Path(estimate['dwg_output']).name}"
                              f"（{DWG_VERSION_MAP.get(str(args.dwg_version).upper(), DEFAULT_DWG_VERSION)}"
                              "，写完回读校验）")
                    else:
                        print("   只出 DXF：本机没检测到 ODA，装好后同一命令自动带出 DWG")
                if uncovered:
                    kinds = _uncovered_kinds(uncovered)
                    actionable = kinds["named"] + kinds["anon"] + kinds["dynamic"]
                    print(
                        "   另有 {} 个实例不在契约覆盖内：外部参照 {}、标注块 {}、动态块 {}、具名块 {}；{}".format(
                            sum(uncovered.values()), kinds["xref"], kinds["dim"],
                            kinds["dynamic"], kinds["named"],
                            "确需处理用 --handle 指定" if actionable else "都不是可炸的业务块，可忽略",
                        )
                    )
                print("   去掉 --dry-run 即执行。")
            return 0

        if out.exists() and not args.overwrite:
            raise SystemExit(f"❌ 输出已存在：{out}（加 --overwrite 才覆盖）")

        extents_before = _layout_extents(doc)
        entities_before = sum(1 for _s, layout in _iter_layouts(doc) for _e in layout)
        stats = Counter()
        failed_detail: list[dict] = []
        inherit: Counter = Counter()
        touched_names: set[str] = {str(getattr(t.dxf, "name", "") or "") for t in pending}
        depth_limit = args.depth
        queue = pending
        level = 0
        parent_attr = {id(e): _snapshot(e) for e in queue}
        # --depth 0 表示"炸到底"，但循环嵌套的坏图（A 引 B、B 又引 A）永远到底不了。
        # 实测这种图 3 秒能跑近 3 万轮仍不收敛，所以必须有个硬上限兜底。
        max_levels = MAX_EXPLODE_LEVELS if depth_limit == 0 else depth_limit
        while queue and level < max_levels:
            level += 1
            nxt = []
            for insert in queue:
                snap = parent_attr.pop(id(insert), None) or _snapshot(insert)
                name = str(getattr(insert.dxf, "name", "") or "")
                try:
                    block_record = doc.blocks.get(name).block_record
                    if bool(getattr(block_record, "is_xref", False)):
                        stats["skipped_xref"] += 1
                        warnings.append(f"{name} 是外部参照，跳过（块内无几何）")
                        continue
                    inner = len(list(doc.blocks.get(name)))
                except Exception:
                    inner = -1
                if inner == 0:
                    try:
                        insert.get_layout().delete_entity(insert)
                        stats["dropped_empty"] += 1
                    except Exception:
                        stats["failed_empty"] += 1
                    continue
                try:
                    created = list(insert.explode())
                except Exception as exc:  # noqa: BLE001
                    stats[f"failed_{type(exc).__name__}"] += 1
                    failed_detail.append({
                        "block": name,
                        "handle": f"{_norm_handle(getattr(insert.dxf, 'handle', None)) or 0:X}",
                        "error": f"{type(exc).__name__}: {exc}"[:240],
                    })
                    continue
                stats["exploded"] += 1
                stats["generated"] += len(created)
                touched_names.add(name)
                inherit += _inherit(created, snap, args.keep_original_layer)
                for entity in created:
                    if entity.dxftype() in ("INSERT", "MINSERT"):
                        parent_attr[id(entity)] = _snapshot(entity)
                        nxt.append(entity)
            queue = nxt

        if queue and level >= max_levels:
            warnings.append(
                f"炸到第 {level} 层仍未收敛（还剩 {len(queue)} 个块引用），疑似循环嵌套，"
                "已强制停止；这些引用在输出里原样保留，建议回 CAD 查块定义。"
            )

        leftover = Counter(str(getattr(e.dxf, "name", "") or "") for e in queue)
        entities_after = sum(1 for _s, layout in _iter_layouts(doc) for _e in layout)
        after_inserts = sum(
            1 for _s, layout in _iter_layouts(doc)
            for e in layout if e.dxftype() in ("INSERT", "MINSERT")
        )

        # 炸开只该改变"分成几块"，不该改变图形的整体范围；范围变了就是有东西丢了
        if args.no_geometry_check:
            geometry_check = {"skipped": "--no-geometry-check"}
        else:
            geometry_check = _compare_extents(extents_before, _layout_extents(doc))
            if geometry_check.get("ok") is False:
                warnings.append(
                    "几何范围有变化（相对偏差 {:.2e}，容差 {:.0e}）：{} → {}。"
                    "请核对是否丢图（外部参照 / ACIS 实体 / 炸开失败项）。".format(
                        geometry_check["relative_delta"], geometry_check["tol_relative"],
                        geometry_check["before"], geometry_check["after"],
                    )
                )
            elif geometry_check.get("ok") is None:
                warnings.append(f"几何自检没跑成：{geometry_check.get('reason')}")

        if dxf_version:
            try:
                doc.dxfversion = dxf_version
            except Exception as exc:  # noqa: BLE001
                warnings.append(f"DXF 版本切到 {dxf_version} 失败：{type(exc).__name__}: {exc}")

        if args.purge_unused:
            stats["purged"] = 0  # 由下方函数返回真实数量
            purged = _purge(doc, touched_names)
            stats["purged"] = len(purged)
        else:
            purged = []

        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            doc.audit()
        except Exception as exc:  # noqa: BLE001
            warnings.append(f"写盘前自检异常：{type(exc).__name__}: {exc}")
        try:
            doc.saveas(str(out))
        except Exception as exc:  # noqa: BLE001
            raise SystemExit(
                f"❌ 写出失败：{type(exc).__name__}: {exc}\n"
                "   若启用了 --purge-unused，去掉它重试。"
            )

        # DXF 落盘后再转 DWG：转不出来不影响已写好的 DXF，只是少一份交付件
        dwg_info: dict | None = None
        if getattr(args, "dwg", True):
            dwg_target = out.with_suffix(".dwg")
            dwg_version = DWG_VERSION_MAP.get(
                str(getattr(args, "dwg_version", DEFAULT_DWG_VERSION) or "").strip().upper(),
                DEFAULT_DWG_VERSION,
            )
            dwg_info = write_dwg(
                out, dwg_target, dwg_version,
                verify=not getattr(args, "no_dwg_verify", False),
            )
            if not dwg_info.get("ok"):
                reason = dwg_info.get("reason")
                if reason == "no-oda":
                    warnings.append(
                        "没有生成 DWG：本机没检测到 ODA File Converter（DWG 需要它才能可靠写出）。"
                        "已输出 DXF，任何 CAD 都能打开；要 DWG 请装 ODA 后重跑同一命令。"
                    )
                elif reason == "verify-failed":
                    check = dwg_info.get("verify") or {}
                    warnings.append(
                        "DWG 回读校验没过，已删除产物：实体 {}/{}，图层 {}/{}，缺图层 {}".format(
                            check.get("entities"), check.get("entities_expected"),
                            check.get("layers"), check.get("layers_expected"),
                            "、".join(check.get("missing_layers") or []) or "无",
                        )
                    )
                else:
                    warnings.append(f"DWG 生成失败（{reason}），已保留 DXF。")

        ledger = {
            "schema": LEDGER_SCHEMA,
            "final_quantity": False,
            # 与算量技能台账同一组追溯字段：这份副本的块证据是哪个契约、哪张图来的
            "provenance": (contract.get("_origin") or {}).get("provenance") or "reader",
            "contract_id": (contract.get("_origin") or {}).get("contract_id"),
            "source_sha256": (contract.get("_origin") or {}).get("source_sha256"),
            "contract_sha256": _sha256_bytes(contract_path),
            "contract_mode": "formal",
            "reader": contract.get("reader"),
            "source": contract.get("source"),
            "action": {
                "contract": str(contract_path),
                "blocks": sorted({ref["block"] for ref in targets if ref.get("block")}),
                "user_handle_targets": sorted(
                    f"{ref['handle']:X}" if isinstance(ref.get("handle"), int) else str(ref.get("handle"))
                    for ref in targets if ref.get("kind") == "user_handle"
                ),
                "handles": sorted(f"{h:X}" for h in wanted if h is not None),
                "depth": args.depth,
                "keep_original_layer": args.keep_original_layer,
                "dxf_version": doc.dxfversion,
            },
            "dynamic_blocks": dynamic_names,
            "result": {
                "exploded": stats["exploded"],
                "generated": stats["generated"],
                "entities_before": entities_before,
                "entities_after": entities_after,
                "entities_delta": entities_after - entities_before,
                "dropped_empty": stats["dropped_empty"],
                "skipped_xref": stats["skipped_xref"],
                "failed": {k[7:]: v for k, v in stats.items() if k.startswith("failed_")},
                "failed_detail": failed_detail,
                "inherit": {k: v for k, v in inherit.items()},
                "nested_left": dict(leftover),
                "purged": purged,
                "inserts_after": after_inserts,
                "geometry_check": geometry_check,
                "uncovered_instances": dict(uncovered),
                "uncovered_paper_space": dict(uncovered_paper),
            },
            "output": {
                "file": str(out),
                "sha256": _sha256_bytes(out),
                "format": "DXF",
                "dwg": dwg_info,
            },
            "warnings": warnings,
            "boundary": "编辑台账，不是识图结论；不输出工程量。final_quantity=false。",
        }
        ledger_path = out.with_suffix(".ledger.json")
        ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")

        if args.json:
            print(json.dumps(ledger, ensure_ascii=False, indent=2))
        else:
            print(f"✅ 已写出：{out}")
            if dwg_info and dwg_info.get("ok"):
                check = dwg_info.get("verify") or {}
                tag = f"{dwg_info.get('version')}"
                if dwg_info.get("tool_version"):
                    tag += f"，ODA {dwg_info['tool_version']}"
                detail = ""
                if check.get("ok"):
                    detail = (
                        f"；回读校验通过：{check['entities']} 实体 / {check['layers']} 图层，"
                        f"与 DXF 一致"
                    )
                elif check:
                    detail = "；⚠️ 回读校验未通过"
                else:
                    detail = "；未做回读校验"
                print(f"   同时写出 DWG：{dwg_info['file']}（{tag}{detail}）")
            if dynamic_names:
                print("   动态块名翻译："
                      + "、".join(f"{k}→{v}" for k, v in dynamic_names.items()))
            print(f"   炸开实例 {stats['exploded']} 个；实体 {entities_before} → {entities_after}"
                  f"（净增 {entities_after - entities_before}）")
            print(
                f"   继承修正：图层 {inherit['layer']}、颜色 {inherit['color']}、"
                f"线型 {inherit['linetype']}"
            )
            if geometry_check.get("ok") is True:
                print(f"   几何自检：包围盒一致（偏差 {geometry_check['max_delta']:.2e}，未丢图）")
            elif geometry_check.get("ok") is False:
                print(f"   几何自检：⚠️ 包围盒变了，偏差 {geometry_check['relative_delta']:.2e}")
            else:
                print(f"   几何自检：无法核对 —— {geometry_check.get('reason')}")
            if stats["dropped_empty"]:
                print(f"   空块引用删除 {stats['dropped_empty']} 个")
            if stats["skipped_xref"]:
                print(f"   外部参照跳过 {stats['skipped_xref']} 个")
            for item in failed_detail[:3]:
                print(f"   ⚠️ 炸开失败：{item['block']} 句柄 {item['handle']}（{item['error']}）")
            if len(failed_detail) > 3:
                print(f"   …另有 {len(failed_detail) - 3} 个失败项，见台账 failed_detail")
            if failed_detail:
                print(f"   注意：这 {len(failed_detail)} 个实例在输出里仍是块引用，不是半途丢图。")
            if leftover:
                tail = "（深度已用尽，见上方警告）" if depth_limit == 0 else "（要一起炸加 --depth 0）"
                print("   内部嵌套块按设定保留："
                      + "、".join(f"{k}×{v}" for k, v in sorted(leftover.items()))
                      + tail)
            if purged:
                print(f"   已清理孤儿块定义：{', '.join(purged)}")
            for w in warnings:
                print(f"   ⚠️ {w}")
            print(f"   台账：{ledger_path.name}（含契约指纹，final_quantity=false）")
            if dwg_info and dwg_info.get("ok"):
                print("   源图未被修改；DWG 与 DXF 内容一致，可直接发出去或继续在 CAD 里编辑。")
            elif dwg_info and dwg_info.get("reason") == "no-oda":
                print("   提示：只输出了 DXF，任何 CAD 都能打开；要 DWG 需装 ODA File Converter 后重跑。")
            elif dwg_info and dwg_info.get("reason") == "verify-failed":
                print("   提示：DWG 回读校验没过，已删掉那份 DWG，只保留 DXF；"
                      "差异在台账 output.dwg.verify 里，别用手工另存顶替。")
            else:
                print("   提示：本次按 --no-dwg 只出 DXF；要 DWG 去掉该开关重跑。源图未被修改。")
        return 0
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def _iter_layouts(doc):
    yield "Model", doc.modelspace()
    for layout in doc.layouts:
        if layout.name != "Model":
            yield layout.name, layout


def _purge(doc, candidates: set[str]) -> list[str]:
    """只清本次炸开涉及的块；标注样式箭头块等非 INSERT 引用受保护。"""
    protected: set[str] = set()
    try:
        for style in doc.dimstyles:
            for attr in ("dimblk", "dimblk1", "dimblk2", "dimldrblk"):
                name = str(getattr(style.dxf, attr, "") or "")
                if name:
                    protected.add(name)
    except Exception:
        pass

    used: set[str] = set()
    for _s, layout in _iter_layouts(doc):
        for entity in layout:
            if entity.dxftype() in ("INSERT", "MINSERT"):
                used.add(str(getattr(entity.dxf, "name", "") or ""))
    changed = True
    while changed:
        changed = False
        for name in list(used):
            try:
                block = doc.blocks.get(name)
            except Exception:
                continue
            for entity in block:
                if entity.dxftype() in ("INSERT", "MINSERT"):
                    child = str(getattr(entity.dxf, "name", "") or "")
                    if child and child not in used:
                        used.add(child)
                        changed = True
    removed = []
    for name in sorted(candidates):
        if not name or name.startswith("*") or name in used or name in protected:
            continue
        try:
            doc.blocks.delete_block(name, safe=False)
            removed.append(name)
        except Exception:
            continue
    return removed


# --------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------
def cmd_check(args) -> int:
    snap = gate_snapshot()
    gate = _gate_module()
    reader = snap["cad_file_reader"]
    bus = snap["lis_skill_bus"]
    code_version, published_version = reader_versions()
    ezdxf_ok, ezdxf_version = False, None
    try:
        ez = load_ezdxf()
        ezdxf_ok, ezdxf_version = True, getattr(ez, "__version__", "?")
    except Exception:
        pass
    oda = find_oda()   # 不影响 ready：没有它只是不出 DWG

    blocking: list[str] = []
    exit_code = 0
    if not reader.get("found"):
        blocking.append(
            "cad-file-reader 未安装：本技能不自行解图，装底座后重试（scripts/setup.sh）"
        )
        exit_code = EXIT_READER
    elif not reader.get("meets_skill_floor"):
        blocking.append(
            f"cad-file-reader {reader.get('version') or '版本无法识别'} < "
            f"{reader['skill_minimum']}（动态块 *U 收录门槛）"
        )
        exit_code = EXIT_READER
    elif not bus.get("meets_skill_floor"):
        blocking.append(
            f"lis-skill-bus {bus.get('version') or '版本无法识别'} 缺失或 < "
            f"{bus['skill_minimum']}：正式链路 cad-file-reader → 契约 → 总线 → 本技能 断了"
        )
        exit_code = EXIT_BUS
    # ezdxf 只是编辑载体，缺了照样能列块清单，所以只提示不拦
    report = {
        "schema": "cad-explode-check/v1",
        "ready": exit_code == 0,
        "exit_code": exit_code,
        "gate": {
            "source": "lis-skill-bus/lib/entry_gate.py",
            "version": getattr(gate, "GATE_VERSION", "?"),
            "gate_reader_min": getattr(gate, "READER_MIN", "?"),
            "gate_bus_min": getattr(gate, "BUS_MIN", "?"),
            "skill_reader_min": reader["skill_minimum"],
            "skill_bus_min": bus["skill_minimum"],
        },
        "reader": {
            "found": reader.get("found"),
            "version": reader.get("version"),          # 判断能力以此为准（manifest）
            "published_version": published_version,    # _meta 快照，可能落后
            "path": reader.get("path") or None,
            "meets_skill_floor": reader.get("meets_skill_floor"),
        },
        "bus": {
            "found": bus.get("found"),
            "version": bus.get("version"),
            "path": bus.get("path") or None,
            "client": str(bus_client()) if bus_client() else None,
            "meets_skill_floor": bus.get("meets_skill_floor"),
        },
        "ezdxf": {"ok": ezdxf_ok, "version": ezdxf_version},
        "dwg": {"ok": oda is not None, "tool": str(oda) if oda else None,
                "version": _oda_version(oda) if oda else None,
                "note": "有了它才能输出 DWG；没有就只出 DXF" if not oda else None},
        "blocking": blocking,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        mark = "✅" if reader.get("meets_skill_floor") else "❌"
        print(f"cad-file-reader：{mark} {reader.get('version') or '未安装'}"
              f"（门槛 {reader['skill_minimum']}）")
        if published_version and published_version != reader.get("version"):
            print(f"                 发布快照 {published_version}（_meta，仅记录，不参与判断）")
        bus_mark = "✅" if bus.get("meets_skill_floor") else "❌"
        print(f"lis-skill-bus  ：{bus_mark} {bus.get('version') or '未安装'}"
              f"（门槛 {bus['skill_minimum']}）")
        print(f"ezdxf（编辑）  ：{'✅ ' + str(ezdxf_version) if ezdxf_ok else '❌ 不可用'}")
        print(f"DWG 输出      ：{'✅ ODA ' + str(_oda_version(oda) or '?') if oda else '⚠️ 未装 ODA，只出 DXF'}")
        if blocking:
            print(f"\n还缺（退出码 {exit_code}）：")
            for item in blocking:
                print("  -", item)
            print("\n本技能不会自己解图，缺底座就停在这里。")
        if not ezdxf_ok:
            print("\n⚠️ 编辑载体 ezdxf 不可用：只能 list，不能 explode。")
        elif not blocking:
            print("\n✅ 可以开工。下一步：")
            print("   1) 底座识图（唯一一次解图）：")
            print("      cad-file-reader/scripts/cad_scan.sh 图.dxf --with-geom --with-block-expand \\")
            print("        --detail-json 详情.json --format json -o 扫描")
            print("   2) 搬成契约并推给总线：")
            print("      cad_block_explode.sh ingest --detail 详情.json --source 图.dxf --push --project <项目>")
            print("   3) 看块清单后炸开：")
            print("      cad_block_explode.sh list    --contract 契约.json")
            print("      cad_block_explode.sh explode --project <项目> --source 图.dxf --block 块名")
    return exit_code


# --------------------------------------------------------------------------
def main() -> int:
    # 与其余算量技能对齐：--check-deps 直接等价 check，返回 0 / 20 / 21
    if "--check-deps" in sys.argv[1:]:
        rest = [a for a in sys.argv[1:] if a != "--check-deps"]
        return cmd_check(argparse.Namespace(json="--json" in rest))
    parser = argparse.ArgumentParser(
        prog="cad_block_explode",
        description="按 cad-file-reader 契约把指定块炸开成可编辑图元；不自行识图，不改原图。",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="检查底座/总线/契约可用性")
    p_check.add_argument("--json", action="store_true")

    p_ing = sub.add_parser("ingest", help="把 cad-file-reader 产物搬成 explode 契约")
    p_ing.add_argument("--detail", required=True, help="cad_scan --with-block-expand 输出的详情 JSON")
    p_ing.add_argument("--source", help="这份识图对应的图纸（DXF/DWG 路径，用于算指纹）")
    p_ing.add_argument("--out", help="契约输出路径")
    p_ing.add_argument("--push", action="store_true", help="顺手推送到 lis-skill-bus")
    p_ing.add_argument("--project", help="总线的项目标识（--push 时用）")

    p_list = sub.add_parser("list", help="从契约列块清单")
    p_list.add_argument("--contract", required=True)
    p_list.add_argument("--json", action="store_true")
    p_list.add_argument("--min-instances", type=int, default=1,
                        help="只显示顶层引用数 ≥ N 的块，滤掉零散噪音（默认 1）")
    p_list.add_argument("--type",
                        help="只看某一类：具名块 / 动态块 / 外部参照 / 标注块 / 内置符号 / 程序匿名块")
    p_list.add_argument("--refs-for", metavar="块名",
                        help="列出该块全部实例的句柄/坐标/旋转/缩放，用于按位置认块后取句柄")

    p_ex = sub.add_parser("explode", help="按契约炸开，写副本 + 台账")
    p_ex.add_argument("--contract", help="explode 契约 JSON；不给则强制从 lis-skill-bus 按源图指纹取")
    p_ex.add_argument("--source", required=True, help="要炸的 DXF（必须是契约识的那张）")
    p_ex.add_argument("--project", help="总线项目标识（不给 --contract 时必填，用于按指纹取契约）")
    p_ex.add_argument("--block", action="append", help="块名，可重复或逗号分隔")
    p_ex.add_argument("--handle", action="append", help="顶层实例句柄（十六进制或十进制）")
    p_ex.add_argument("--at", help="只炸离该坐标最近的目标，格式 x,y")
    p_ex.add_argument("--tol", type=float, default=200.0, help="--at 容差，图纸单位")
    p_ex.add_argument("--depth", type=int, default=1, help="1=只炸点名的块（默认）；0=连嵌套块炸到底")
    p_ex.add_argument("--out", help="输出 DXF（默认 <原名>_exploded.dxf）")
    p_ex.add_argument("--overwrite", action="store_true")
    p_ex.add_argument("--keep-original-layer", action="store_true", help="不让 0 层继承引用层")
    p_ex.add_argument("--purge-unused", action="store_true", help="清掉炸完变孤儿的块定义")
    p_ex.add_argument("--dry-run", action="store_true",
                      help="只估算会炸几个实例、产出多少图元，不写任何文件")
    p_ex.add_argument("--dxf-version", default=None,
                      help="输出 DXF 版本：R12/R2000/R2004/R2007/R2010/R2013/R2018，或 AC1027 这类代号")
    p_ex.add_argument("--dwg", dest="dwg", action="store_true",
                      help="同时输出 DWG（默认开启，需要 ODA File Converter）")
    p_ex.add_argument("--no-dwg", dest="dwg", action="store_false",
                      help="只输出 DXF，不生成 DWG")
    p_ex.add_argument("--dwg-version", default=DEFAULT_DWG_VERSION,
                      help=f"DWG 版本，默认 {DEFAULT_DWG_VERSION}（AutoCAD 2012 起都能开）；"
                           "可选 R2000/R2004/R2007/R2010/R2013/R2018")
    p_ex.add_argument("--no-dwg-verify", action="store_true",
                      help="跳过 DWG 回读校验（默认会转回来比对实体数与图层，不过就不交付）")
    p_ex.set_defaults(dwg=True)
    p_ex.add_argument("--no-geometry-check", action="store_true",
                      help="跳过炸开前后包围盒一致性自检（大图想省时间时用）")
    p_ex.add_argument("--encoding", default="utf-8", help="DXF 编码，默认 utf-8")
    p_ex.add_argument("--json", action="store_true")

    args = parser.parse_args()
    if args.cmd == "check":
        return cmd_check(args)
    if args.cmd == "ingest":
        return cmd_ingest(args)
    if args.cmd == "list":
        contract = load_contract(Path(args.contract).expanduser().resolve())
        if args.refs_for:
            return print_block_refs(contract, args.refs_for)
        if args.json:
            # _origin 是闸门运行时补的来源凭据，契约文件里没有，不混进原文输出
            print(json.dumps({k: v for k, v in contract.items() if k != "_origin"},
                             ensure_ascii=False, indent=2))
        else:
            print_block_table(contract, min_instances=args.min_instances,
                              only_type=args.type)
        return 0
    return cmd_explode(args)


if __name__ == "__main__":
    raise SystemExit(main())
