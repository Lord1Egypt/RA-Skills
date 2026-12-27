#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ct-adam · U6 XPT 导出 (scripts/xport_export.py)

纯本地、不联网：将 ADaM CSV 转换为 SAS Transport (.xpt) 文件，支持 v5 / v8，
可选写入变量标签（label_map，来源于 ADaMIG 元数据）。

为何采用纯 Python struct 编码（而非 xport 库）：
  - 本环境 xport==3.2.1 的 v56.dump 在写出时会丢弃变量标签（label 字段），
    而 FDA 递交要求变量标签随数据一起导出；
  - xport.v89.dump 直接 NotImplementedError，v8 不可用；
  因此这里用自包含 struct 编码，完全掌控 label 字段与 v8 头记录，
  且不引入任何外部网络依赖（仅标准库）。

XPORT 数值格式：IBM 主机 8 字节双精度浮点（big-endian），与 SAS / pandas
read_sas / R haven 一致；字符字段左对齐、右补空格，ISO-8859-1 编码，
按任务要求截断到 200 字节。变量标签写入 namestr 的 40 字节 label 字段。

CLI（默认不启用，仅在显式调用时执行）：
    python xport_export.py --input a.csv --output a.xpt [--version v5|v8] [--labels labels.json]

返回（export_to_xpt）：{"rows":int,"variables":[...],"version":str,"dataset":str,
                      "date_formats":{var:kind},"warnings":[str]}
日期变量：ADaM 中以 DT/DTM/TM 结尾且值为 ISO 文本者自动转 SAS 数值日期并写
DATE/DATETIME/TIME format（可用 --no-auto-date / --date-formats 覆盖）；字符字段
仅 ISO-8859-1，非 Latin-1 字符（中文等）显式告警，--strict-encoding 时拒绝导出。
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import math
import os
import re
import struct
import sys

# ---------------------------------------------------------------------------
# XPORT 头记录常量（v5 严格对齐 pandas.io.sas.sas_xport 的 _correct_* 字节串，
# 以保证 pandas.read_sas 可无损读回验证；v8 为 SAS v8 传输格式对应的规范头）。
# 优先复用 pandas 内部常量，缺失时回退到等价的硬编码常量，确保模块自包含。
# ---------------------------------------------------------------------------
try:  # pragma: no cover - 仅用于精确对齐，pandas 必然存在
    from pandas.io.sas.sas_xport import (  # type: ignore
        _correct_line1 as _LIB_V5,
        _correct_header1 as _MEMBER_V5,
        _correct_header2 as _DSCRPTR_V5,
        _correct_obs_header as _OBS_V5,
    )
    _HAVE_PANDAS_CONST = True
except Exception:  # pragma: no cover
    _HAVE_PANDAS_CONST = False
    _LIB_V5 = (
        "HEADER RECORD*******LIBRARY HEADER RECORD!!!!!!!"
        "000000000000000000000000000000    "
    )
    _MEMBER_V5 = (
        "HEADER RECORD*******MEMBER  HEADER RECORD!!!!!!!"
        "000000000000000001600000000"
    )
    _DSCRPTR_V5 = (
        "HEADER RECORD*******DSCRPTR HEADER RECORD!!!!!!!"
        "000000000000000000000000000000    "
    )
    _OBS_V5 = (
        "HEADER RECORD*******OBS     HEADER RECORD!!!!!!!"
        "000000000000000000000000000000    "
    )

# 单条 namestr 记录固定 140 字节（标准 XPORT，非 VAX 的 136）
_NAMESTR_SIZE = 140
_FIELD_STRUCT = ">hhhh8s40s8shhh2s8shhl52s"
assert struct.calcsize(_FIELD_STRUCT) == _NAMESTR_SIZE

_CHAR_MAX = 200  # 任务要求：字符字段截断到 200 字节

# ── ADaM 日期变量 → SAS format（数值日期，而非字符文本）────────────────────────
# 命名口径：ADaM 分析日期变量以 DT / DTM / TM 结尾；DTC（SDTM 原始字符日期）不转。
_DATE_NAME_RE = re.compile(r"(?:DTM|DT|TM)$", re.I)
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DATETIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}(?:\.\d+)?$")
_TIME_RE = re.compile(r"^\d{2}:\d{2}:\d{2}(?:\.\d+)?$")
_SAS_EPOCH = datetime.date(1960, 1, 1)
_SAS_FORMAT = {  # SAS format 名（≤8 字节）、字段宽度、小数位
    "date": ("DATE", 9, 0),
    "datetime": ("DATETIME", 20, 0),
    "time": ("TIME", 8, 0),
}


def _detect_date_kind(name, values, override=None):
    """按变量名后缀 + 值形态判定日期变量：date / datetime / time / None。"""
    if override is not None:
        return override if override in _SAS_FORMAT else None
    if not _DATE_NAME_RE.search(str(name)):
        return None
    vals = [str(v).strip() for v in values if str(v).strip() not in ("", ".")]
    if not vals:
        return None
    if all(_DATETIME_RE.match(v) for v in vals):
        return "datetime"
    if all(_DATE_RE.match(v) for v in vals):
        return "date"
    if all(_TIME_RE.match(v) for v in vals):
        return "time"
    return None


def _iso_to_sas_number(value, kind):
    """ISO 日期/时间文本 → SAS 数值（1960-01-01 起天数 / 秒数）；缺失返回 None。"""
    s = "" if value is None else str(value).strip()
    if s == "" or s.upper() in (".", "NA", "N/A", "NULL"):
        return None
    try:
        if kind == "date":
            d = datetime.datetime.strptime(s[:10], "%Y-%m-%d").date()
            return float((d - _SAS_EPOCH).days)
        if kind == "datetime":
            dt = datetime.datetime.strptime(s[:19].replace("T", " "), "%Y-%m-%d %H:%M:%S")
            return float((dt - datetime.datetime(1960, 1, 1)).total_seconds())
        if kind == "time":
            h, m, sec = s.split(":")[:3]
            return int(h) * 3600 + int(m) * 60 + float(sec)
    except (ValueError, OverflowError):
        return None
    return None


def _latin1_bytes(text, what, warnings, strict):
    """ISO-8859-1 编码文本；非 Latin-1 字符显式告警（或 strict 模式下拒绝）。"""
    s = "" if text is None else str(text)
    try:
        s.encode("iso-8859-1")
    except UnicodeEncodeError:
        msg = (f"{what} 含非 Latin-1 字符（XPORT v5/v8 文本字段仅 ISO-8859-1，无法保真；"
               f"默认替换为 '?'，strict 模式拒绝导出）：{s[:40]!r}；"
               f"请使用 ASCII 标签或转码后再导出。")
        if strict:
            raise ValueError(msg)
        if msg not in warnings:
            warnings.append(msg)
    return s.encode("iso-8859-1", "replace")


# ---------------------------------------------------------------------------
# IBM 8 字节双精度 <-> IEEE 754 double（XPORT 数值标准格式）
# 算法同 xport 库参考实现（ieee_to_ibm / ibm_to_ieee），此处自包含实现。
# ---------------------------------------------------------------------------
def ieee_to_ibm(value) -> bytes:
    """IEEE 754 double -> IBM 主机 8 字节浮点（big-endian）。"""
    if value is None:
        return b"\x5f" + b"\x00" * 7  # SAS '.' 缺失 -> 读回为 NaN
    f = float(value)
    if f == 0.0 and not math.isnan(f):
        return b"\x00" * 8
    if math.isnan(f):
        return b"\x5f" + b"\x00" * 7
    if math.isinf(f):
        raise ValueError("XPORT 不支持无穷大数值")

    bits = struct.pack(">d", f)
    ulong, = struct.unpack(">Q", bits)
    sign = (ulong & (1 << 63)) >> 63            # 1-bit 符号
    exponent = ((ulong & (0x7FF << 52)) >> 52) - 1023  # 11-bit 指数
    mantissa = ulong & 0x000FFFFFFFFFFFFF        # 52-bit 尾数

    if exponent > 248:
        raise OverflowError("数值过大，超出 IBM 浮点表示范围")
    if exponent < -260:
        return b"\x00" * 8  # 超小量按 0 处理

    # IEEE 尾数隐含 1.x；IBM 隐含 0.x，需补偿
    mantissa = 0x0010000000000000 | mantissa
    # 指数：base 2 -> base 16
    quotient, remainder = divmod(exponent, 4)
    exponent = quotient
    mantissa <<= remainder
    exponent += 1        # 补偿隐含位
    exponent += 64       # IBM  Excess-64

    sign <<= 63
    exponent <<= 56
    return struct.pack(">Q", sign | exponent | mantissa)


# ---------------------------------------------------------------------------
# CSV 读取与类型推断（仅用标准库 csv 模块，零外部依赖）
# ---------------------------------------------------------------------------
def _read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    if not rows:
        return [], []
    return rows[0], rows[1:]


def _infer_types(header, data, char_max=_CHAR_MAX, date_kinds=None):
    """返回 [(name, is_numeric, width)]，并对每列做类型推断。

    - 已判定为日期/时间格式的列 -> 数值型（SAS 数值日期，8 字节 IBM 双精度）
    - 全部非空值可解析为 float -> 数值型（固定 8 字节 IBM 双精度）
    - 否则 -> 字符型（宽度 = min(列内最大字节长度, 200)，至少 1）
    """
    ncol = len(header)
    specs = []
    columns = [[] for _ in range(ncol)]
    for r in data:
        for i in range(ncol):
            columns[i].append(r[i] if i < len(r) else "")

    for i, name in enumerate(header):
        col = columns[i]
        if (date_kinds or {}).get(name):
            specs.append((name, True, 8))
            continue
        is_num = True
        maxlen = 0
        for v in col:
            s = "" if v is None else str(v)
            if s == "":
                continue
            maxlen = max(maxlen, len(s.encode("iso-8859-1", "replace")))
            # 前导零的数值文本（如 SUBJID='0001' / SITEID='003'）必须按字符导出，
            # 否则数值化会丢失前导零造成数据失真（同 dataset_viewer CSV 口径）
            t = s.strip()
            if re.match(r"^[+-]?0\d", t):
                is_num = False
            try:
                float(t)
            except ValueError:
                is_num = False
        if is_num:
            specs.append((name, True, 8))
        else:
            width = max(1, min(maxlen, char_max))
            specs.append((name, False, width))
    return specs


# ---------------------------------------------------------------------------
# XPORT 头记录构造
# ---------------------------------------------------------------------------
def _pad80(s: str) -> bytes:
    return s.encode("ascii", "replace").ljust(80, b" ")


def _now_str() -> str:
    return datetime.datetime.now().strftime("%d%b%y:%H:%M:%S").upper()


def _library_header(version: str) -> bytes:
    if version == "v8":
        # V8 库头记录名固定 8 字符字段 "LIBV8   "（ReadStat/SAS 按 %8s 解析，
        # 不能用 str.replace 缩短字段，否则后续 "HEADER" 会挤进名称字段）
        return _pad80("HEADER RECORD*******LIBV8   HEADER RECORD!!!!!!!"
                      "000000000000000000000000000000  ")
    return _pad80(_LIB_V5)


def _real_header() -> bytes:
    # prefix(24) + version(8) + OS(8) + _(24) + created(16) = 80
    sasver = "9.4    "
    sasos = "WIN     "
    return _pad80("SAS     SAS     SASLIB  " + sasver + sasos + " " * 24 + _now_str())


def _second_header() -> bytes:
    return _pad80(_now_str())


def _member_headers(version: str, dsname: str):
    if version == "v8":
        # V8：MEMBV8 / DSCPTV8 头记录名各占 8 字符字段；成员头尾部标注 desc 长度 140
        mh = _pad80("HEADER RECORD*******MEMBV8  HEADER RECORD!!!!!!!"
                    "000000000000000001600000000140  ")
        dscr = _pad80("HEADER RECORD*******DSCPTV8 HEADER RECORD!!!!!!!"
                      "000000000000000000000000000000  ")
    else:
        mh = _pad80(_MEMBER_V5 + "140  ")
        dscr = _pad80(_DSCRPTR_V5)

    sasver = "9.4    "
    sasos = "WIN     "
    now = _now_str()
    if version == "v8":
        ds = dsname.ljust(32)[:32]
        data = "SAS     " + ds + "SASDATA " + sasver + sasos + now
    else:
        ds = dsname.ljust(8)[:8]
        data = "SAS     " + ds + "SASDATA " + sasver + sasos + " " * 24 + now
    mh_data = _pad80(data)
    # modified(16) + _(16) + label(40) + type(8) = 80
    mh_sec = _pad80(now + " " * 16 + " " * 40 + " " * 8)
    # XPORT 顺序：MEMBER 头 -> DSCRPTR 头 -> member 数据 -> 第二 member 数据
    return [mh, dscr, mh_data, mh_sec]


def _namestr_header(nvar: int, version: str) -> bytes:
    kind = "NAMSTV8" if version == "v8" else "NAMESTR"
    # 前缀固定 48 字节，使 nvar 落在 [54:58]（pandas 解析位置）
    prefix = "HEADER RECORD*******" + kind + " HEADER RECORD!!!!!!!"
    # 校正前缀长度，避免星号/空格计数偏差导致记录非 80 字节
    prefix = prefix.ljust(48, "0")[:48]
    nvar_field = "%04d" % nvar
    rec = prefix + "0" * (54 - 48) + nvar_field + "0" * (80 - 54 - 4)
    assert len(rec) == 80, f"namestr header len={len(rec)}"
    return rec.encode("ascii", "replace")


def _obs_header(version: str, nobs: int = 0) -> bytes:
    if version == "v8":
        # ReadStat/SAS 对 V8 观测头记录名为 OBSV8（"OBS" 仅 V5）；
        # 头记录尾部第 1 个数字字段写观测行数（右对齐 15 位 + 17 空格），
        # 全空格会被 ReadStat 判为非法头记录（实测 pyreadstat 拒绝读取）
        return _pad80("HEADER RECORD*******OBSV8   HEADER RECORD!!!!!!!"
                      + str(int(nobs)).rjust(15) + " " * 17)
    return _pad80(_OBS_V5)


# ---------------------------------------------------------------------------
# 主导出函数
# ---------------------------------------------------------------------------
def export_to_xpt(csv_path, xpt_path, label_map=None, version="v5",
                  dataset_name=None, date_formats=None, auto_date=True,
                  strict_encoding=False) -> dict:
    """将 ADaM CSV 转为 .xpt（SAS Transport v5 / v8）。

    参数
    ----
    csv_path  : str         输入 CSV 路径
    xpt_path  : str         输出 .xpt 路径
    label_map : dict|None   {变量名: 标签}，可选，来自 ADaMIG 元数据
    version   : str         "v5" | "v8"
    dataset_name : str|None 显式数据集名（如 ADPC/PP/ADSL）。给定则不从文件名推断，
                            用于 NCA→CDISC PK 域导出等场景；None 保持旧行为。
    date_formats : dict|None {变量名: "date"|"datetime"|"time"|None} 显式格式覆盖；
                             None 清除自动判定。未列出的列按 auto_date 自动判定。
    auto_date : bool        自动把 ADaM 日期变量（名以 DT/DTM/TM 结尾且值为 ISO 文本）
                            导出为 SAS 数值日期 + DATE/DATETIME/TIME format（默认开）。
    strict_encoding : bool  True 时文本字段含非 Latin-1 字符（中文等）直接拒绝导出；
                            False 时替换成 '?' 并在返回 warnings 中显式告警。

    返回
    ----
    dict : {"rows":int, "variables":[str], "version":str, "dataset":str,
            "date_formats":{var: kind}, "warnings":[str]}
    """
    version = str(version).lower()
    if version not in ("v5", "v8"):
        raise ValueError("version 仅支持 v5 / v8")

    label_map = label_map or {}
    warnings = []

    header, data = _read_csv(csv_path)
    if not header:
        raise ValueError("CSV 无表头，无法导出 XPT")

    # 日期格式判定：显式覆盖优先，auto_date 控制自动判定
    date_kinds = {}
    if auto_date:
        for i, name in enumerate(header):
            vals = [r[i] if i < len(r) else "" for r in data]
            kind = _detect_date_kind(name, vals)
            if kind:
                date_kinds[name] = kind
    for name, kind in (date_formats or {}).items():
        if kind is None:
            date_kinds.pop(name, None)
        elif kind in _SAS_FORMAT:
            date_kinds[name] = kind
        else:
            raise ValueError(f"date_formats[{name!r}] 非法：{kind!r}（仅 date/datetime/time/None）")
    specs = _infer_types(header, data, date_kinds=date_kinds)

    # 数据集名：显式 dataset_name 优先；否则取文件名去 adam_ 前缀，
    # 截断到 8(v5) / 32(v8)（向后兼容旧行为）
    if dataset_name:
        base = str(dataset_name)
    else:
        base = os.path.splitext(os.path.basename(csv_path))[0]
        if base.lower().startswith("adam_"):
            base = base[5:]
    dsname = base.upper()[:(32 if version == "v8" else 8)]
    if not dsname:
        dsname = "DATASET"

    # namestr 记录
    pos = 0
    namestrs = []
    for idx, (name, is_num, width) in enumerate(specs, start=1):
        ntype = 1 if is_num else 2
        label = label_map.get(name, "")
        label_b = _latin1_bytes(label, f"变量 {name} 的标签", warnings,
                                strict_encoding)[:40].ljust(40, b" ")
        name_b = name.encode("ascii", "replace")[:8].ljust(8, b" ")
        if version == "v8":
            # V8 变量名从 longname（offset 88，32 字节空格填充）读取，nname 仅保留 8 字符短名
            rest_b = name.encode("ascii", "replace")[:32].ljust(32, b" ") + b"\x00\x00" + b" " * 18
        else:
            rest_b = b" " * 52
        kind = date_kinds.get(name)
        if kind:
            fmt_name, fmt_w, fmt_d = _SAS_FORMAT[kind]
            form_b = fmt_name.encode("ascii")[:8].ljust(8, b" ")
            nfl, nfd = fmt_w, fmt_d
        else:
            form_b, nfl, nfd = b" " * 8, 0, 0
        rec = struct.pack(
            _FIELD_STRUCT,
            ntype,        # ntype   1=数值 2=字符
            0,            # nhfun   哈希（恒 0）
            width,        # nlng    观测中字段长度
            idx,          # nvar0   变量序号
            name_b,       # nname   变量名
            label_b,      # nlabel  变量标签（≤40 字节）
            form_b,       # nform   输出格式（日期变量 DATE/DATETIME/TIME）
            nfl,          # nfl     格式宽度
            nfd,          # nfd     格式小数位
            0,            # nfj     0=左对齐
            b" " * 2,     # nfill   保留
            form_b,       # niform  输入格式（与输出格式一致）
            nfl,          # nifl
            nfd,          # nifd
            pos,          # npos    字段偏移
            rest_b,       # rest（V8: longname[32] + labeln[2] + rest[18]）
        )
        namestrs.append(rec)
        pos += width

    namestr_blob = b"".join(namestrs)
    if len(namestr_blob) % 80:
        namestr_blob += b" " * (80 - len(namestr_blob) % 80)

    # 观测记录（流式拼接，末尾补齐到 80）
    obs_blob = b""
    for r in data:
        rec = b""
        for i, (name, is_num, width) in enumerate(specs):
            raw = r[i] if i < len(r) else ""
            s = "" if raw is None else str(raw)
            if is_num:
                kind = date_kinds.get(name)
                if kind:
                    num = _iso_to_sas_number(s, kind)
                else:
                    try:
                        num = float(s) if s.strip() != "" else None
                    except (ValueError, OverflowError):
                        num = None
                if num is None:
                    # 标准 SAS 缺失（. = 0x2E + 7 个 0）；0x5F 是特殊缺失 ._，SAS 端
                    # 与普通缺失 `.` 语义不同（如 `x = .` 判定），不可混用
                    rec += b"\x2e" + b"\x00" * 7
                else:
                    try:
                        rec += ieee_to_ibm(num)
                    except (ValueError, OverflowError):
                        rec += b"\x2e" + b"\x00" * 7
            else:
                b = _latin1_bytes(s, f"变量 {name} 的值", warnings,
                                  strict_encoding)[:width].ljust(width, b" ")
                rec += b
        obs_blob += rec
    if len(obs_blob) % 80:
        obs_blob += b" " * (80 - len(obs_blob) % 80)

    out = bytearray()
    out += _library_header(version)
    out += _real_header()
    out += _second_header()
    out += b"".join(_member_headers(version, dsname))
    out += _namestr_header(len(specs), version)
    out += namestr_blob
    out += _obs_header(version, len(data))
    out += obs_blob

    with open(xpt_path, "wb") as f:
        f.write(bytes(out))

    return {
        "rows": len(data),
        "variables": [s[0] for s in specs],
        "version": version,
        "dataset": dsname,
        "date_formats": dict(date_kinds),
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# CLI（默认不启用，仅显式调用时执行）
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="ct-adam U6 XPT 导出（纯本地，SAS Transport v5/v8）")
    ap.add_argument("--input", required=True, help="输入 ADaM CSV 路径")
    ap.add_argument("--output", required=True, help="输出 .xpt 路径")
    ap.add_argument("--version", default="v5", choices=["v5", "v8"],
                    help="XPT 版本（默认 v5）")
    ap.add_argument("--labels", default=None,
                    help="变量标签 JSON 文件 {var: label}（可选，来自 ADaMIG 元数据）")
    ap.add_argument("--no-auto-date", action="store_true",
                    help="关闭 ADaM 日期变量（DT/DTM/TM + ISO 值）自动转 SAS 数值日期 + format")
    ap.add_argument("--date-formats", default=None,
                    help='显式日期格式覆盖 JSON，如 \'{"ADT":"date","ADTM":"datetime"}\'；'
                         '值为 null 表示保持字符')
    ap.add_argument("--strict-encoding", action="store_true",
                    help="文本字段含非 Latin-1 字符（如中文）时拒绝导出（默认替换为 ? 并告警）")
    args = ap.parse_args(argv)

    label_map = None
    if args.labels:
        with open(args.labels, "r", encoding="utf-8") as f:
            label_map = json.load(f)
    date_formats = None
    if args.date_formats:
        date_formats = json.loads(args.date_formats)

    info = export_to_xpt(args.input, args.output,
                         label_map=label_map, version=args.version,
                         date_formats=date_formats, auto_date=not args.no_auto_date,
                         strict_encoding=args.strict_encoding)
    print(f"[完成] XPT 已写出：{args.output}")
    print(f"[统计] 版本 {info['version']} | 数据集 {info['dataset']} | "
          f"变量 {len(info['variables'])} | 行 {info['rows']}")
    if info.get("date_formats"):
        print(f"[日期格式] {', '.join(f'{k}={v}' for k, v in info['date_formats'].items())}")
    print(f"[变量] {', '.join(info['variables'])}")
    for warning in info.get("warnings", []):
        sys.stderr.write(f"[警告] {warning}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
