#!/usr/bin/env python3
"""Read DWG/DXF CAD files and emit structured or human-readable summaries."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional

# ---- 内存闸（2026-08-31 加，整档 ezdwg/ezdxf 解析会吃 GB 级内存，曾导致系统卡死被长按电源键）----
DEFAULT_CAP_MB = 4096       # 单进程硬上限（RLIMIT_AS）：超了就 MemoryError，不拖垮整机
DEFAULT_MAX_FILE_MB = 20    # 入口大小闸：超过即拒绝整档解析，改走 scripts/cad_scan.sh 低内存路径（本机图纸 20~75MB 常见）

from cad_common import peak_rss_mb, swallow
from cad_preflight import preflight_file
from platform_paths import find_tool
def apply_mem_cap(cap_mb: int) -> str:
    """macOS 没有可用的 RLIMIT_AS，改用进程内看门狗（见 mem_guard.py）。"""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mem_guard
        mem_guard.start(cap_mb)
        return "watchdog:%dMB" % cap_mb
    except Exception as exc:
        return "watchdog-failed:%s" % exc

VENDOR_DIR = Path(__file__).resolve().parent.parent / "vendor"
if VENDOR_DIR.exists():
    sys.path.insert(0, str(VENDOR_DIR))

def _file_meta(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "path": str(path),
        "file_name": path.name,
        "size_bytes": stat.st_size,
        "modified": stat.st_mtime,
    }

def _jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "x") and hasattr(value, "y"):
        z = getattr(value, "z", 0)
        return [value.x, value.y, z]
    return str(value)

def _layer_flags(layer: Any) -> dict[str, Any]:
    flags: dict[str, Any] = {}
    for output_name, method_name in (
        ("frozen", "is_frozen"),
        ("off", "is_off"),
        ("locked", "is_locked"),
    ):
        fn = getattr(layer, method_name, None)
        if callable(fn):
            try:
                flags[output_name] = bool(fn())
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("_layer_flags", exc)
    return flags

def _header_value(doc: Any, key: str) -> Any:
    try:
        if key in doc.header:
            return _jsonable(doc.header.get(key))
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("_header_value", exc)
    return None

def _raw_dwg_layers(path: Path) -> tuple[list[dict[str, Any]], dict[int, str]]:
    try:
        import ezdwg
    except ImportError:
        return [], {}

    name_by_handle: dict[int, str] = {}
    layers: list[dict[str, Any]] = []
    try:
        for handle, name in ezdwg.raw.decode_layer_names(str(path)) or []:
            name_by_handle[handle] = str(name or "")
            layers.append(
                {
                    "handle": handle,
                    "name": str(name or ""),
                    "color": None,
                    "true_color": None,
                    "linetype": "",
                    "frozen": None,
                    "off": None,
                    "locked": None,
                }
            )
    except Exception:
        return [], {}

    try:
        for handle, color, true_color in ezdwg.raw.decode_layer_colors(str(path)) or []:
            for layer in layers:
                if layer["handle"] == handle:
                    layer["color"] = _jsonable(color)
                    layer["true_color"] = _jsonable(true_color)
    except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
        swallow("_raw_dwg_layers", exc)
    return layers, name_by_handle

def _raw_dwg_blocks(path: Path) -> list[dict[str, Any]]:
    try:
        import ezdwg

        names = ezdwg.raw.decode_block_header_names(str(path)) or []
    except Exception:
        return []

    blocks: list[dict[str, Any]] = []
    seen: set[str] = set()
    for handle, name in names:
        block_name = str(name or "")
        if block_name and block_name not in seen:
            seen.add(block_name)
            blocks.append({"name": block_name, "handle": handle, "description": "", "base_point": None})
    return blocks

def read_dwg_direct(path: Path, max_text: int) -> Optional[dict[str, Any]]:
    try:
        import ezdwg
    except ImportError:
        return None

    try:
        doc = ezdwg.read(str(path))
    except Exception as exc:
        return {"ok": False, "error": f"ezdwg could not read DWG: {exc}"}

    layers, layer_name_by_handle = _raw_dwg_layers(path)
    entity_counts: dict[str, int] = {}
    layer_counts: dict[str, int] = {}
    text_items: list[dict[str, Any]] = []
    insert_names: set[str] = set()

    try:
        entities = list(doc.modelspace().iter_entities())
    except Exception:
        try:
            entities = list(
                doc.modelspace().query(
                    "LINE LWPOLYLINE ARC CIRCLE ELLIPSE POINT TEXT MTEXT DIMENSION INSERT MINSERT HATCH SPLINE"
                )
            )
        except Exception as exc:
            return {"ok": False, "error": f"ezdwg could not decode DWG entities: {exc}"}

    for entity in entities:
        dxftype = str(getattr(entity, "dxftype", ""))
        entity_counts[dxftype] = entity_counts.get(dxftype, 0) + 1
        dxf = getattr(entity, "dxf", {}) or {}
        layer_handle = dxf.get("layer_handle")
        default_layer = next(iter(layer_name_by_handle.values()), "0") if layer_name_by_handle else "0"
        if layer_handle in (None, 0):
            layer_name = default_layer or "0"
        else:
            layer_name = layer_name_by_handle.get(layer_handle, f"handle:{layer_handle}")
        layer_counts[layer_name] = layer_counts.get(layer_name, 0) + 1

        if dxftype in ("INSERT", "MINSERT"):
            insert_name = dxf.get("name")
            if insert_name:
                insert_names.add(str(insert_name))

        if dxftype in ("TEXT", "MTEXT") and len(text_items) < max_text:
            text = str(dxf.get("text") or dxf.get("raw_text") or "").strip()
            if text:
                text_items.append(
                    {
                        "space": "Model",
                        "layer": layer_name,
                        "type": dxftype,
                        "text": text,
                        "handle": str(getattr(entity, "handle", "") or ""),
                        "rotation": _dxf_rotation(getattr(entity, "dxf", {})),
                    }
                )

    try:
        header = doc.header_variables() or {}
    except Exception:
        header = {}

    result: dict[str, Any] = {
        "ok": True,
        "format": "DWG",
        "version": str(getattr(doc, "version", "") or ""),
        "header": {
            "$ACADVER": str(getattr(doc, "version", "") or ""),
            "$INSUNITS": header.get("insunits"),
            "$EXTMIN": header.get("extmin"),
            "$EXTMAX": header.get("extmax"),
            "$LTSCALE": header.get("ltscale"),
        },
        "layers": layers,
        "layer_counts": dict(sorted(layer_counts.items(), key=lambda item: -item[1])),
        "blocks": _raw_dwg_blocks(path),
        "block_references": sorted(insert_names),
        "text": text_items,
        "text_count_total": sum(
            count for dxftype, count in entity_counts.items() if dxftype in ("TEXT", "MTEXT")
        ),
        "entity_counts": dict(sorted(entity_counts.items(), key=lambda item: -item[1])),
        "direct_dwg_reader": "ezdwg",
    }
    return result

def _entity_text(entity: Any) -> str:
    if entity.dxftype() == "MTEXT":
        plain = getattr(entity, "plain_text", None)
        if callable(plain):
            try:
                return plain()
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("_entity_text", exc)
    return str(getattr(entity.dxf, "text", "") or "")

def _dxf_rotation(dxf: Any) -> float | None:
    try:
        value = getattr(dxf, "rotation", None)
        return round(float(value), 6) if value is not None else None
    except (TypeError, ValueError):
        return None


def read_dxf(path: Path, max_text: int) -> dict[str, Any]:
    try:
        import ezdxf
    except ImportError:
        return {"ok": False, "error": "ezdxf is not installed; run pip install ezdxf or restore the skill vendor directory."}

    try:
        doc = ezdxf.readfile(str(path))
    except Exception as exc:
        return {"ok": False, "error": f"Cannot parse DXF: {exc}"}

    entity_counts: dict[str, int] = {}
    layer_counts: dict[str, int] = {}
    text_items: list[dict[str, Any]] = []
    insert_names: set[str] = set()

    def scan_space(space: Any, space_name: str) -> None:
        for entity in space:
            dxftype = entity.dxftype()
            entity_counts[dxftype] = entity_counts.get(dxftype, 0) + 1
            layer = str(getattr(entity.dxf, "layer", "0") or "0")
            layer_counts[layer] = layer_counts.get(layer, 0) + 1

            if dxftype == "INSERT":
                insert_names.add(str(getattr(entity.dxf, "name", "") or ""))

            if dxftype in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF") and len(text_items) < max_text:
                text = _entity_text(entity).strip()
                if text:
                    text_items.append(
                        {
                            "space": space_name,
                            "layer": layer,
                            "type": dxftype,
                            "text": text,
                            "handle": str(getattr(entity.dxf, "handle", "") or ""),
                            "rotation": _dxf_rotation(getattr(entity, "dxf", {})),
                        }
                    )

    scan_space(doc.modelspace(), "Model")
    for layout_name in doc.layouts.names():
        if layout_name.lower() != "model":
            try:
                scan_space(doc.layout(layout_name), layout_name)
            except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
                swallow("scan_space", exc)

    layers = []
    for layer in doc.layers:
        layers.append(
            {
                "name": str(layer.dxf.name),
                "color": _jsonable(getattr(layer.dxf, "color", None)),
                "linetype": str(getattr(layer.dxf, "linetype", "") or ""),
                **_layer_flags(layer),
            }
        )

    blocks = []
    for block in doc.blocks:
        record = getattr(block, "block_record", None)
        base_point = None
        if record is not None:
            base_point = _jsonable(getattr(record.dxf, "base_point", None))
        blocks.append(
            {
                "name": str(block.name),
                "description": str(getattr(block, "description", "") or ""),
                "base_point": base_point,
            }
        )

    header_keys = [
        "$ACADVER",
        "$INSUNITS",
        "$DWGCODEPAGE",
        "$EXTMIN",
        "$EXTMAX",
        "$TDCREATE",
        "$TDUPDATE",
        "$LTSCALE",
    ]
    header = {key: _header_value(doc, key) for key in header_keys}

    result: dict[str, Any] = {
        "ok": True,
        "format": "DXF",
        "version": str(doc.dxfversion or ""),
        "header": header,
        "layers": layers,
        "layer_counts": dict(sorted(layer_counts.items(), key=lambda item: -item[1])),
        "blocks": blocks,
        "block_references": sorted(insert_names),
        "text": text_items,
        "text_count_total": sum(
            count for dxftype, count in entity_counts.items() if dxftype in ("TEXT", "MTEXT", "ATTRIB", "ATTDEF")
        ),
        "entity_counts": dict(sorted(entity_counts.items(), key=lambda item: -item[1])),
    }
    result.update(_file_meta(path))
    return result

_ODA_INSTALL_TRIED = False


def _find_oda_converter(auto_install: bool = True) -> Optional[str]:
    """定位 ODA File Converter；找不到时按设置**自动下载安装一次**。

    为什么默认自动装：DWG→DXF 只有 ODA 转得干净（LibreWPG 丢代理对象，天正图转到手
    是空的）。而 ODA 官网要填表才给下载链接，普通用户基本卡在这一步——所以没装就替
    用户装，而不是丢一句「请自行安装」。

    只尝试一次：失败后同进程内不再重试，避免每个文件都去拉 80MB。
    关闭：环境变量 ``CAD_ODA_AUTO_INSTALL=0``。
    """
    global _ODA_INSTALL_TRIED
    hit = find_tool("ODAFileConverter")
    if hit or not auto_install or _ODA_INSTALL_TRIED:
        return hit
    _ODA_INSTALL_TRIED = True
    try:
        import cad_oda_install
    except Exception as exc:                     # 老版本目录里可能没这个模块
        print(f"[cad-reader] 未找到 ODA，且自动安装模块不可用：{exc}", file=sys.stderr)
        return None
    if not cad_oda_install.auto_install_enabled():
        return None
    print("[cad-reader] 未找到 ODA File Converter，开始自动下载安装"
          "（约 80 MB，仅首次；CAD_ODA_AUTO_INSTALL=0 可关闭）…", file=sys.stderr)
    exe, note = cad_oda_install.ensure_oda(
        allow_install=True, log=lambda s: print(f"[cad-reader] {s}", file=sys.stderr))
    print(f"[cad-reader] {note}", file=sys.stderr)
    return exe or find_tool("ODAFileConverter")

def _find_dwg2dxf() -> Optional[str]:
    return find_tool("dwg2dxf")

def _dwg_version(src: Path) -> str:
    """读 DWG 头里的版本号（AC1015 → "1015"）。读不出返回空串。"""
    try:
        with src.open("rb") as fh:
            h = fh.read(6)
    except Exception:
        return ""
    if h.startswith(b"AC"):
        return h[2:6].decode("ascii", "replace")
    return ""


def _convert_with_ezdwg(src: Path, outdir: Path) -> tuple[Optional[Path], str]:
    try:
        from ezdwg.convert import to_dxf
    except Exception as exc:
        return None, f"ezdwg conversion unavailable: {exc}"
    try:
        out = outdir / (src.stem + ".dxf")
        result = to_dxf(str(src), str(out), dxf_version="R2010")
        dxf_path = Path(result.output_path)
        if dxf_path.exists():
            return dxf_path, (
                f"Converted with ezdwg.to_dxf "
                f"(written {result.written_entities}/{result.total_entities})"
            )
    except Exception as exc:
        return None, f"ezdwg conversion failed: {exc}"
    return None, "ezdwg conversion returned no output"

def _convert_with_dwg2dxf(exe: str, src: Path, outdir: Path) -> Optional[Path]:
    output = outdir / (src.stem + ".dxf")
    commands = [
        [exe, "-o", str(output), str(src)],
        [exe, str(src)],
    ]
    for command in commands:
        try:
            subprocess.run(command, cwd=str(outdir), timeout=120, check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            continue
        if output.exists():
            return output
        dxf_files = list(outdir.glob("*.dxf"))
        if dxf_files:
            return dxf_files[0]
    return None

_ODA_VERSIONS = {"ACAD9", "ACAD10", "ACAD12", "ACAD13", "ACAD14", "ACAD2000",
                 "ACAD2004", "ACAD2007", "ACAD2010", "ACAD2013", "ACAD2018"}


def _oda_version(v: str) -> str:
    """把内部版本写法（R2018 / AC1027 / ACAD2013）统一成 ODA 认的 ACAD20xx。

    这一步不能省：ODA 只认 ACAD20xx，传 ``R2018`` 之类它既不报错也不退出，
    实测直接把进程拖死（exit 137、零输出），排查起来毫无线索。
    """
    s = (v or "").strip().upper()
    if s in _ODA_VERSIONS:
        return s
    # DWG 头里的 AC#### 也不好认，先查表
    ac_map = {"1009": "ACAD12", "1012": "ACAD14", "1013": "ACAD14", "1014": "ACAD14",
              "1015": "ACAD2000", "1018": "ACAD2004", "1021": "ACAD2007",
              "1024": "ACAD2010", "1027": "ACAD2013", "1032": "ACAD2018"}
    if s in ac_map:
        return ac_map[s]
    if s.startswith("AC") and s[2:] in ac_map:
        return ac_map[s[2:]]
    m = re.fullmatch(r"R(\d{2,4})", s) or re.fullmatch(r"ACAD(\d{2,4})", s)
    if m:
        n = m.group(1)
        s = f"ACAD{2000 if n == '2000' else n}"
        if s in _ODA_VERSIONS:
            return s
    return "ACAD2018"


def _convert_with_oda(exe: str, src: Path, outdir: Path,
                      out_version: str = "ACAD2018",
                      audit: int = 0) -> tuple[Optional[Path], str]:
    """用 ODA File Converter 转 DXF（命令行批处理模式，不需要开 GUI）。

    ODA 只吃目录、不吃单文件，而且输出文件名跟着输入走。因此先把源文件复制成
    纯 ASCII 名再转：中文名或全角括号会让它的过滤器匹配不上，静默输出 0 个文件。
    转完再把结果改回原 stem，方便下游按文件名对应。

    返回 (dxf 或 None, 错误说明)。失败时 ODA 会在输出目录留一个 ``*.dxf.err``，
    里面的原文很有价值——例如 ``CRC does not match`` 说明**源文件本身坏了**，
    而不是解析能力不够。这条必须透传出去，否则用户只会看到「没读出来」。
    """
    in_dir = outdir / "oda-in"
    dxf_dir = outdir / "oda-dxf"
    try:
        in_dir.mkdir(parents=True, exist_ok=True)
        dxf_dir.mkdir(parents=True, exist_ok=True)
        # 用 copyfile 不用 copy2：copy2 会连时间戳一起复制（utime），
        # 在受限沙箱的临时目录里会报 EPERM，等于整个转换静默失败。
        shutil.copyfile(src, in_dir / "src.dwg")
        # 最后一个 "0" 是 audit 开关。开审计会让 ODA 往图层表里塞一批
        # $TD_AUDIT_GENERATED_(xxxx) 假图层（实测 152 层里 6 成是这种），
        # 反而把真图层挤掉，所以必须关掉。
        command = [exe, str(in_dir), str(dxf_dir), _oda_version(out_version), "DXF", "0",
                   "1" if audit else "0", "*.dwg"]
        # 绝不能 capture_output：ODA 会把逐实体的错误刷到 stdout/stderr，
        # 遇到几十万实体的图，缓冲能吃掉 10 GB 内存（实测 10.3 GB 后被系统杀掉）。
        # 我们要的只是「转出来了没有」，日志一律丢弃。
        subprocess.run(command, timeout=600, check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"
    dxf_files = sorted(dxf_dir.glob("*.dxf"))

    def _err_text() -> str:
        for e in dxf_dir.glob("*.err"):
            try:
                raw = e.read_text(encoding="utf-8", errors="replace")
            except Exception:
                return ""
            # 原始形态：OdError thrown during readFile of drawing "/tmp/xxx/src.dwg" :
            #             CRC does not match
            # 只留最后那句原因，临时路径对用户没有意义。
            tail = raw.rsplit(":", 1)[-1] if ":" in raw else raw
            return " ".join(tail.split())
        return ""

    def _dxf_complete(p: Path) -> bool:
        """DXF 必须以 EOF 结尾才算写完。

        ODA 偶尔会「写一半就失败」：既留下一个几十 MB 的 .dxf，又留下 .err
        （实测 "Invalid Symbol Table name"，DXF 缺 ENDSEC）。这种半成品能读进
        一两层、零文字，看上去像「这张图是空的」——比直接报错更危险。
        """
        try:
            with p.open("rb") as fh:
                fh.seek(0, 2)
                size = fh.tell()
                fh.seek(max(0, size - 400))
                return b"EOF" in fh.read()
        except Exception:
            return False

    if not dxf_files:
        return None, _err_text() or "无输出（ODA 未生成 DXF，也未给出原因）"
    if not _dxf_complete(dxf_files[0]):
        return None, _err_text() or "转出的 DXF 不完整（缺 EOF），已丢弃"
    target = outdir / (src.stem + ".dxf")
    try:
        shutil.move(str(dxf_files[0]), str(target))
    except Exception:
        return dxf_files[0], ""
    return target, ""

def _oda_convert(src: Path, out_version: str = "ACAD2018") -> tuple[Optional[Path], str]:
    """ODA 转换 + 审计兜底，返回 (临时目录里的 dxf / None, 说明)。

    为什么要两轮：关审计时 ODA 遇到「块记录名为空」这类脏数据会**在写文件阶段
    中止**，留下一个几十 MB 却没有 EOF 的 DXF（实测天正图报
    ``Empty Record name: <AcDbBlockReference> (295)``）。而开审计后同一份文件能
    完整转出——代价是图层表里可能多出 ``$TD_AUDIT_GENERATED_*`` 假图层。
    所以顺序是：先按常规关审计快跑一遍，写不完再开审计重来。
    """
    oda = _find_oda_converter()
    if not oda:
        return None, "未找到 ODAFileConverter（本机未安装）"
    first_err = ""
    for audit in (0, 1):
        with tempfile.TemporaryDirectory(prefix="cad-reader-") as tmp:
            dxf, err = _convert_with_oda(oda, src, Path(tmp), out_version, audit=audit)
            if dxf:
                # 临时目录一退出就删，必须先复制到独立目录再返回
                stable = Path(tempfile.mkdtemp(prefix="cad-dwg-dxf-"))
                target = stable / dxf.name
                shutil.copyfile(dxf, target)
                note = f"Converted with ODAFileConverter ({oda})"
                if audit:
                    note += "；已开 ODA 审计（源图块记录有空名，不开审计写不完 DXF），" \
                            "图层表可能含 $TD_AUDIT_GENERATED_* 假图层"
                return target, note
            if audit == 0:
                first_err = err
    return None, f"ODA 转换失败：{first_err}" if first_err else "ODA 转换失败"


def convert_dwg_to_dxf(src: Path, prefer_libredwg: bool = False,
                       prefer_oda: bool = False,
                       out_version: str = "ACAD2018") -> tuple[Optional[Path], str]:
    """把 DWG 转成 DXF。

    prefer_libredwg=True 时先用 dwg2dxf（LibreDWG）。触发场景：ezdwg 直读几何正常
    但图层名全空——此时 ezdwg 自带的 to_dxf 转出来同样是占位名（LAYER_1891 之类），
    只有 dwg2dxf 能保住真实图层名（实测 AC1015：65 层全对）。

    prefer_oda=True 时直接上 ODA File Converter。触发场景：dwg2dxf 转出来图层名还是
    空串（实测 57 个 AC1014/1015/1021 属于这一类），或 AC1032 这类 LibreDWG 转出
    结构损坏、ezdxf 连 recover 都读不进的文件。

    **指定了某个引擎就只试那一个**，失败直接如实返回。调用方（cad_scan）自己按
    LibreDWG → ODA 排序列，内部再兜一遍底是重复劳动，而且危险：ezdwg 自带的
    to_dxf 遇到 AC1032 会一路吃掉 13 GB 内存然后被系统杀掉（实测 exit 137）。
    """
    def persist(dxf: Path) -> Path:
        """把临时目录里的 DXF 复制到独立临时目录，避免 with 退出后被删。"""
        stable = Path(tempfile.mkdtemp(prefix="cad-dwg-dxf-"))
        target = stable / dxf.name
        shutil.copyfile(dxf, target)
        return target

    dwg2dxf = _find_dwg2dxf()
    oda = _find_oda_converter()

    if prefer_oda:
        if not oda:
            return None, "未找到 ODAFileConverter（本机未安装）"
        return _oda_convert(src, out_version)

    if prefer_libredwg:
        if not dwg2dxf:
            return None, "未找到 dwg2dxf（LibreDWG 未安装）"
        with tempfile.TemporaryDirectory(prefix="cad-reader-") as tmp:
            dxf = _convert_with_dwg2dxf(dwg2dxf, src, Path(tmp))
            if dxf:
                return persist(dxf), f"Converted with dwg2dxf ({dwg2dxf})"
            return None, "LibreDWG 转换失败（无输出）"

    oda_err = ""
    # 默认链（未指定引擎）。先看版本号，因为这一档在两个老引擎上都是坑：
    #   · ezdwg 的 to_dxf 遇到 AC1028 以上会失控吃内存（13 GB 后被杀）
    #   · dwg2dxf 能出文件，但结构是坏的（MTEXT 里的换行破坏组码，ezdxf 报
    #     Invalid group code），属于「转出了但读不了」
    # 所以新版本有 ODA 就直接用 ODA，别在两个坏结果里挑。
    _ver = _dwg_version(src)
    _ver_new = bool(_ver) and _ver >= "1028"

    if _ver_new:
        if oda:
            dxf, err = _oda_convert(src, out_version)
            if dxf:
                return dxf, err
            oda_err = err
        return None, (f"ODA 转换失败：{oda_err}" if oda_err
                      else f"AC{_ver} 需要 ODA File Converter，本机未安装")

    with tempfile.TemporaryDirectory(prefix="cad-reader-") as tmp:
        dxf, note = _convert_with_ezdwg(src, Path(tmp))
        if dxf:
            return persist(dxf), note

    if dwg2dxf:
        with tempfile.TemporaryDirectory(prefix="cad-reader-") as tmp:
            dxf = _convert_with_dwg2dxf(dwg2dxf, src, Path(tmp))
            if dxf:
                return persist(dxf), f"Converted with dwg2dxf ({dwg2dxf})"

    if oda:
        dxf, oda_err = _oda_convert(src, out_version)
        if dxf:
            return dxf, oda_err

    if oda_err:
        return None, f"ODA 转换失败：{oda_err}"
    return None, "No DWG converter found"

def render_svg(src: Path, out_dir: Path, stem: Optional[str] = None) -> tuple[Optional[str], str]:
    try:
        import ezdxf
        from ezdxf.addons.drawing import Frontend, RenderContext, layout
        from ezdxf.addons.drawing.svg import SVGBackend
    except Exception as exc:
        return None, f"SVG renderer is unavailable: {exc}"

    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        doc = ezdxf.readfile(str(src))
        space = doc.modelspace()
        try:
            if len(space) == 0:
                for name in doc.layouts.names():
                    if name.lower() != "model":
                        space = doc.layout(name)
                        break
        except Exception as exc:  # noqa: BLE001 - 记录后降级，由 swallow() 记账
            swallow("render_svg", exc)

        backend = SVGBackend()
        frontend = Frontend(RenderContext(doc), backend)
        frontend.draw_layout(space)
        page = layout.Page(1000, 1000, units=layout.Units.mm)
        target = out_dir / ((stem or src.stem) + "-preview.svg")
        target.write_text(backend.get_string(page), encoding="utf-8")
        return str(target), ""
    except Exception as exc:
        return None, f"SVG render failed: {exc}"

def render_dwg_svg(src: Path, out_dir: Path) -> tuple[Optional[str], str]:
    try:
        import ezdwg

        doc = ezdwg.read(str(src))
        with tempfile.TemporaryDirectory(prefix="cad-dwg-render-") as tmp:
            dxf_path = Path(tmp) / "render.dxf"
            doc.export_dxf(str(dxf_path))
            return render_svg(dxf_path, out_dir, stem=src.stem)
    except Exception as exc:
        return None, f"DWG SVG render failed: {exc}"

def _detect_kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".dwg":
        return "DWG"
    if suffix in (".dxf", ".dwt"):
        return "DXF"
    try:
        with open(path, "rb") as handle:
            head = handle.read(32)
    except Exception:
        return "UNKNOWN"
    if head.startswith(b"AC"):
        return "DWG"
    if b"SECTION" in head or b"\x00SECT" in head:
        return "DXF"
    return "UNKNOWN"

def process_file(path: Path, max_text: int, render: bool, render_dir: Path) -> dict[str, Any]:
    kind = _detect_kind(path)
    if kind == "DWG":
        direct = read_dwg_direct(path, max_text)
        if direct and direct.get("ok"):
            result = direct
            direct_error = None
        else:
            direct_error = direct.get("error") if direct else None
            dxf, note = convert_dwg_to_dxf(path)
            if dxf is None:
                error = note
                if direct_error:
                    error = f"{direct_error} {note}"
                result = {
                    "ok": False,
                    "format": "DWG",
                    "error": error,
                    "fix": "Install LibreDWG (brew install libredwg) or ODAFileConverter, or save the DWG as DXF from CAD software.",
                }
            else:
                result = read_dxf(dxf, max_text)
                result["format"] = "DWG (converted to DXF)"
                result["conversion"] = note
                if direct_error:
                    result["direct_error"] = direct_error
    elif kind == "DXF":
        result = read_dxf(path, max_text)
    else:
        result = {"ok": False, "format": "UNKNOWN", "error": "Unrecognized file format; expected .dwg, .dxf, or .dwt."}

    result.update(_file_meta(path))

    if render:
        if kind == "DWG" and result.get("ok"):
            preview, render_note = render_dwg_svg(path, render_dir)
        else:
            preview, render_note = render_svg(path, render_dir)
        result["preview_svg"] = preview
        result["render_note"] = render_note
    return result

def _collect_files(paths: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            pattern = "**/*" if recursive else "*"
            files.extend(p for p in path.glob(pattern) if p.suffix.lower() in (".dwg", ".dxf", ".dwt"))
        elif path.exists():
            files.append(path)
    return sorted(dict.fromkeys(files))

def format_text(result: dict[str, Any]) -> str:
    lines = [f"File: {result.get('path', '')}"]
    if not result.get("ok"):
        lines.append(f"Status: ERROR - {result.get('error', 'unknown')}")
        if result.get("fix"):
            lines.append(f"Fix: {result['fix']}")
        return "\n".join(lines)

    lines.append(f"Format: {result.get('format', '')} | Version: {result.get('version', '')}")
    lines.append(f"Size: {result.get('size_bytes', 0)} bytes")

    layers = result.get("layers") or []
    if layers:
        names = [layer.get("name", "") for layer in layers]
        preview = ", ".join(names[:40])
        if len(names) > 40:
            preview += f" (+{len(names) - 40} more)"
        lines.append(f"Layers ({len(names)}): {preview}")

    layer_counts = result.get("layer_counts") or {}
    if layer_counts:
        top = ", ".join(f"{name}={count}" for name, count in list(layer_counts.items())[:20])
        lines.append(f"Entities by layer: {top}")

    text = result.get("text") or []
    if text:
        lines.append(f"Text ({result.get('text_count_total', len(text))} total, {len(text)} shown):")
        for item in text[:20]:
            lines.append(f"  [{item['space']}] {item['text']}")

    blocks = result.get("blocks") or []
    if blocks:
        lines.append(f"Blocks ({len(blocks)}): {', '.join(block['name'] for block in blocks[:30])}")

    entities = result.get("entity_counts") or {}
    if entities:
        top = ", ".join(f"{name}={count}" for name, count in list(entities.items())[:25])
        lines.append(f"Entity types: {top}")

    if result.get("preview_svg"):
        lines.append(f"Preview SVG: {result['preview_svg']}")
    return "\n".join(lines)

def main() -> int:
    import pyboot
    pyboot.ensure_utf8_io()
    import i18n
    raw = sys.argv[1:]
    lang = i18n.argv_lang(raw)
    parser = argparse.ArgumentParser(description=i18n.T(lang, "read_desc"))
    parser.add_argument("paths", nargs="+", help=i18n.T(lang, "paths_help"))
    parser.add_argument("--json", action="store_true", help=i18n.T(lang, "json_help"))
    parser.add_argument("--output", help=i18n.T(lang, "output_help"))
    parser.add_argument("--max-text", type=int, default=500, help=i18n.T(lang, "max_text_help"))
    parser.add_argument("--render", action="store_true", help=i18n.T(lang, "render_help"))
    parser.add_argument("--render-dir", default=".", help=i18n.T(lang, "render_dir_help"))
    parser.add_argument("--recursive", action="store_true", help=i18n.T(lang, "recursive_help"))
    parser.add_argument("--cap-mb", dest="cap_mb", type=int, default=DEFAULT_CAP_MB,
                        help=i18n.T(lang, "cap_help"))
    parser.add_argument("--max-file-mb", dest="max_file_mb", type=int, default=DEFAULT_MAX_FILE_MB,
                        help=i18n.T(lang, "max_file_help"))
    parser.add_argument("--allow-big", dest="allow_big", action="store_true",
                        help=i18n.T(lang, "allow_big_help"))
    i18n.add_lang_arg(parser, default=lang)
    args = parser.parse_args(raw)
    lang = args.lang
    cap_state = apply_mem_cap(args.cap_mb)

    files = _collect_files(args.paths, args.recursive)
    if not files:
        print(i18n.T(lang, "no_files_found"))
        return 1

    render_dir = Path(args.render_dir)
    results: list[dict[str, Any]] = []
    for path in files:
        pf = preflight_file(path)
        if not pf.get("ok"):
            results.append({
                "ok": False,
                "status": "error",
                **( _file_meta(path) if path.exists() else {"path": str(path), "file_name": path.name, "size_bytes": 0} ),
                "error": pf.get("reason") or i18n.T(lang, "preflight_fail"),
                "hint": i18n.T(lang, "preflight_hint"),
            })
            continue
        size = path.stat().st_size
        mb = size / 1048576.0
        if mb > args.max_file_mb and not args.allow_big:
            results.append({
                "ok": False,
                "status": "error",
                **_file_meta(path),
                "error": i18n.T(lang, "file_too_big", mb=mb, max=args.max_file_mb),
                "hint": i18n.T(lang, "big_hint"),
            })
            continue
        try:
            rs = process_file(path, args.max_text, args.render, render_dir)
            rs.setdefault("status", "ok" if rs.get("ok", True) else "error")
            results.append(rs)
        except MemoryError:
            results.append({
                "ok": False,
                "status": "error",
                **_file_meta(path),
                "error": i18n.T(lang, "memory_cap_error", cap=args.cap_mb, peak=peak_rss_mb()),
                "hint": i18n.T(lang, "cap_hint"),
            })
    print(i18n.T(lang, "memory_cap_note", cap=cap_state, peak=peak_rss_mb()), file=sys.stderr)
    output: str
    if args.json:
        output = json.dumps(results if len(results) > 1 else results[0], indent=2, ensure_ascii=False)
    else:
        output = "\n\n".join(format_text(result) for result in results)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output, encoding="utf-8")
        print(i18n.T(lang, "written_to", paths=output_path))
    else:
        print(output)

    return 0 if all(result.get("ok", False) for result in results) else 2


if __name__ == "__main__":
    raise SystemExit(main())
