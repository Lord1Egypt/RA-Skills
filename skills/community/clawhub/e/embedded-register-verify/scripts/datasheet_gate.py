#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Datasheet 三步闭环与「最终状态对 spec」的确定性门禁脚本（P0-3 脚本化落地）。

与 scripts/verify.py check 分工：
  verify.py check 核「C 代码寄存器写入语句与 SVD 是否一致」（E01–E16）；
  本脚本执行 references/datasheet-loop.md §2–§5 的确定性检查（执行脚本，非参考阅读）：
    check-metadata  寄存器元数据必填字段与强制 Section/Table 编号校验
    golden          黄金向量门禁：真实重算 CRC（含剔除保留寄存器）/官方帧/ADC 例题 + 位图掩码校验
    final-state     最终状态对 spec：比对读回快照与带出处 spec 期望（支持 BRR 波特率、PSC/ARR 定时器派生量）
    unverified-template  输出 §4 三类必须保留为「未判定」的标准模板话术

退出码（P0-1）：0=门禁通过；1=有 ERROR / 向量不一致 / 状态不符（--strict 时含未判定项）；2=文件或参数格式错误。
"""
from __future__ import annotations

import argparse
import io
import json
import math
import sys

TEMPLATE_TEXT = {
    "crc-scope": {
        "category": "全局校验需剔除保留寄存器",
        "reason": "全局校验的参与范围（是否剔除保留寄存器与地址空洞）SVD 不含，未判定；需回手册 CRC 章节 Section/Table 确认参与范围后重算。",
        "nextEvidence": "手册 CRC 章节 → 建黄金向量（datasheet_gate.py golden 第一类）→ 与实读快照比对",
    },
    "bitmap-mask": {
        "category": "非 8 路/字节位图掩码",
        "reason": "位图掩码（未用位是否必须为 0）SVD 不含，未判定；需回手册寄存器表确认掩码与未用位规定。",
        "nextEvidence": "手册寄存器表逐位核对 → 元数据写明 mask 与 mustBeZero → 建反例（写未用位必须被拦）",
    },
    "addr-change": {
        "category": "改从机地址后新地址生效时机",
        "reason": "改地址后的生效时机与后续帧是否丢失属时序语义，SVD 不含，未判定；需回手册时序章节确认，并在改地址后插入总线空闲/重同步。",
        "nextEvidence": "手册时序章节 + 上板实测（改地址后连续发帧，用逻辑分析仪看丢帧）",
    },
}


class InputError(Exception):
    pass


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _to_int(v, label="数值"):
    if isinstance(v, bool):
        raise InputError(f"{label} 不能是布尔值")
    if isinstance(v, int):
        return v
    if isinstance(v, float) and math.isfinite(v) and v.is_integer():
        return int(v)
    if isinstance(v, str):
        s = v.strip().lower().replace("_", "")
        try:
            return int(s, 16) if s.startswith("0x") else int(s, 10)
        except ValueError as exc:
            raise InputError(f"{label} 无法解析为整数: {v!r}") from exc
    raise InputError(f"{label} 类型非法: {type(v).__name__}")


def _load_json(path):
    try:
        with io.open(path, encoding="utf-8-sig") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        raise InputError(f"JSON 读取失败 {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path} 顶层必须是 JSON 对象")
    return data


def _nonempty_str(v):
    return isinstance(v, str) and bool(v.strip())


# ---------------------------------------------------------------------------
# CRC-8 / checksum helpers (deterministic bit-wise implementation)
# ---------------------------------------------------------------------------

def crc8(data: bytes, poly=0x07, init=0x00, xor_out=0x00, refin=False, refout=False) -> int:
    def rev8(b):
        r = 0
        for i in range(8):
            if b & (1 << i):
                r |= 1 << (7 - i)
        return r
    crc = init & 0xFF
    for byte in data:
        if refin:
            byte = rev8(byte)
        crc ^= byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ poly) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
    if refout:
        crc = rev8(crc)
    return (crc ^ xor_out) & 0xFF


# ---------------------------------------------------------------------------
# 1. Metadata check (§2)
# ---------------------------------------------------------------------------

def check_metadata(doc: dict) -> dict:
    regs = doc.get("registers")
    if not isinstance(regs, list) or not regs:
        raise InputError("元数据文件须含非空 registers 数组")
    errors, unverified = [], []
    for i, r in enumerate(regs):
        tag = r.get("name") if isinstance(r, dict) and r.get("name") else f"registers[{i}]"
        if not isinstance(r, dict):
            errors.append({"item": tag, "code": "META-STRUCT", "detail": "寄存器条目不是对象"})
            continue
        for field in ("name", "address", "reserved", "writeSemantics", "readSemantics", "evidence"):
            if field not in r or r[field] in (None, "", {}):
                # reserved=0 is valid, so only None/"" missing
                if r.get(field) is None or r.get(field) == "":
                    errors.append({"item": tag, "code": "META-MISSING-FIELD", "detail": f"缺必填字段 {field}"})
        fields = r.get("fields")
        if not isinstance(fields, list) or not fields:
            errors.append({"item": tag, "code": "META-FIELDS", "detail": "fields 必须是非空数组"})
        else:
            for fi, f in enumerate(fields):
                if not isinstance(f, dict) or not _nonempty_str(f.get("name")):
                    errors.append({"item": f"{tag}.fields[{fi}]", "code": "META-FIELD-NAME", "detail": "位域缺 name"})
                    continue
                off = f.get("offset", f.get("lsb"))
                wid = f.get("width")
                if not isinstance(off, int) or isinstance(off, bool) or not isinstance(wid, int) or wid <= 0 or off < 0:
                    errors.append({"item": f"{tag}.{f['name']}", "code": "META-FIELD-RANGE", "detail": "位域 offset/lsb 或 width 非法"})
                for rf in ("access", "resetValue"):
                    if rf not in f:
                        errors.append({"item": f"{tag}.{f['name']}", "code": "META-FIELD-MISSING", "detail": f"位域缺 {rf}"})
        missing_ref = [k for k in ("section", "table") if not _nonempty_str(r.get(k))]
        if missing_ref:
            # datasheet-loop.md §2.1: 缺 Section/Table 编号一律当 [待确认]，不当已核验
            unverified.append({
                "item": tag, "code": "META-MISSING-SECTION-TABLE",
                "detail": f"元数据缺手册 {'/'.join(missing_ref)} 编号，一律按 [待确认] 处理，不能标已核验",
                "neededEvidence": "补手册 Section 与 Table 编号及页码摘录后重跑 check-metadata",
            })
        if _nonempty_str(r.get("address")) or isinstance(r.get("address"), int):
            try:
                _to_int(r["address"], f"{tag}.address")
            except InputError as exc:
                errors.append({"item": tag, "code": "META-ADDR", "detail": str(exc)})
    return {
        "gate": "check-metadata",
        "pass": not errors and not unverified,
        "errors": errors,
        "unverified": unverified,
        "summary": {"registerCount": len(regs), "errors": len(errors), "unverifiedItems": len(unverified)},
    }


# ---------------------------------------------------------------------------
# 2. Golden vectors (§3 + §4.1/§4.2 deterministic checks)
# ---------------------------------------------------------------------------

def _bytes_from_snapshot(snapshot, byte_order="big"):
    """snapshot: list of ints (bytes) OR list of {address, value, width?} sorted by address."""
    if not isinstance(snapshot, list) or not snapshot:
        raise InputError("golden 向量 inputs.snapshot 必须是非空数组")
    if all(isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= 255 for x in snapshot):
        return bytes(snapshot)
    entries = []
    for it in snapshot:
        if not isinstance(it, dict) or "value" not in it:
            raise InputError("snapshot 条目须为 0..255 字节或 {address, value, width?} 对象")
        addr = _to_int(it.get("address", len(entries)), "snapshot.address")
        val = _to_int(it["value"], "snapshot.value")
        width = _to_int(it.get("width", 8), "snapshot.width")
        if val < 0 or width not in (8, 16, 32) or val >= (1 << width):
            raise InputError(f"snapshot 值 {val} 超 width={width} 范围或非法")
        entries.append((addr, val, width))
    entries.sort(key=lambda t: t[0])
    out = bytearray()
    nb = 1 if entries[0][2] == 8 else (2 if entries[0][2] == 16 else 4)
    for _a, val, w in entries:
        out.extend(int(val).to_bytes(w // 8, byte_order))
    return bytes(out)


def compute_frame_hex(vec_input: dict, poly=0x07, init=0x00) -> str:
    addr = _to_int(vec_input["address"], "frame.address") & 0xFF
    cmd = _to_int(vec_input["command"], "frame.command") & 0xFF
    payload = vec_input.get("payload", [])
    if not isinstance(payload, list) or not all(isinstance(x, int) and 0 <= x <= 255 for x in payload):
        raise InputError("frame.payload 须为 0..255 整数字节数组")
    body = bytes([addr, cmd] + payload)
    crc_incl_addr = vec_input.get("crcIncludesAddress", True)
    crc_data = body if crc_incl_addr else body[1:]
    frame = body + bytes([crc8(crc_data, poly=poly, init=init)])
    return frame.hex().upper()


def golden_gate(doc: dict) -> dict:
    vectors = doc.get("vectors")
    if not isinstance(vectors, list) or not vectors:
        raise InputError("向量文件须含非空 vectors 数组")
    errors, unverified, passed = [], [], []
    for i, v in enumerate(vectors):
        if not isinstance(v, dict):
            errors.append({"index": i, "code": "VEC-STRUCT", "detail": "向量条目不是对象"})
            continue
        vid = v.get("id") or f"vectors[{i}]"
        vtype = v.get("type")
        inp = v.get("input") or {}
        src_ok = _nonempty_str(v.get("source")) and _nonempty_str(v.get("section"))
        try:
            actual = None
            ok = False
            detail = ""
            if vtype == "crc":
                # input: snapshot, excludeAddresses[], byteOrder, crc{poly,init,xorOut,refin,refout} OR excludeByteIndices[]
                snap = inp.get("snapshot")
                excl_addrs = {_to_int(a, "excludeAddresses") for a in (inp.get("excludeAddresses") or [])}
                if isinstance(snap, list) and snap and isinstance(snap[0], dict):
                    excl_idx = []
                    for it in snap:
                        if _to_int(it.get("address"), "address") not in excl_addrs:
                            pass
                    filtered = [it for it in snap if _to_int(it.get("address"), "address") not in excl_addrs]
                else:
                    # byte list: excludeByteIndices filters positions; excludeAddresses treated as byte indices if given
                    excl_bidx = {_to_int(a, "index") for a in (inp.get("excludeByteIndices") or inp.get("excludeAddresses") or [])}
                    filtered = [b for j, b in enumerate(snap or []) if j not in excl_bidx]
                data = _bytes_from_snapshot(filtered, inp.get("byteOrder", "big"))
                ccfg = inp.get("crc") or {}
                poly = _to_int(ccfg.get("poly", 7), "poly")
                init = _to_int(ccfg.get("init", 0), "init")
                xout = _to_int(ccfg.get("xorOut", 0), "xorOut")
                algo = ccfg.get("algorithm", "crc8")
                if algo == "crc8":
                    actual = crc8(data, poly=poly, init=init, xor_out=xout,
                                  refin=bool(ccfg.get("refin", False)), refout=bool(ccfg.get("refout", False)))
                elif algo == "sum8":
                    actual = sum(data) & 0xFF
                else:
                    raise InputError(f"不支持的校验算法 {algo!r}（支持 crc8/sum8）")
                expected = _to_int(v.get("expected"), f"{vid}.expected")
                # optional bitmap mustBeZero check on payload/mask vectors
                ok = (actual == expected)
                detail = f"重算 {algo}=0x{actual:02X}（参与字节 {len(data)} 个），手册期望 0x{expected:02X}"
            elif vtype == "frame":
                ccfg = (inp.get("crc") or {})
                poly = _to_int(ccfg.get("poly", 7), "poly")
                init = _to_int(ccfg.get("init", 0), "init")
                actual_hex = compute_frame_hex(inp, poly=poly, init=init)
                expected_hex = str(v.get("expected") or "").replace(" ", "").replace("0x", "").upper()
                ok = (actual_hex == expected_hex and bool(expected_hex))
                detail = f"编码帧 {actual_hex}，手册期望帧 {expected_hex}"
            elif vtype == "adc":
                # ADC code example: code = vin/vref * fullscale, fullscale = 2^bits - 1 or 2^bits per fullScaleMode
                vin = float(inp["vin"])
                vref = float(inp["vref"])
                bits = int(inp.get("bits", 12))
                if not (math.isfinite(vin) and math.isfinite(vref) and vref > 0 and 1 <= bits <= 32):
                    raise InputError("ADC 向量 vin/vref/bits 参数非法")
                fs = (2 ** bits) - 1 if inp.get("fullScaleMode", "max") == "max" else (2 ** bits)
                raw = vin / vref * fs
                rnd = inp.get("rounding", "round")
                if rnd == "floor":
                    actual = math.floor(raw)
                elif rnd == "trunc":
                    actual = math.trunc(raw)
                else:
                    actual = int(round(raw))
                expected = _to_int(v.get("expected"), f"{vid}.expected")
                ok = (actual == expected)
                detail = f"重算 ADC 码值 {actual}（{vin}V/{vref}V*{fs}={raw:.3f}），手册例题期望 {expected}"
            elif vtype == "bitmap-mask":
                # §4.2 bitmap mask verification: input.value & ~mask != 0 means writing unused bits -> ERROR
                val = _to_int(inp.get("value"), f"{vid}.input.value")
                mask = _to_int(inp.get("mask"), f"{vid}.input.mask")
                expected = _to_int(v.get("expected"), f"{vid}.expected")  # expected masked value
                unused_bits = val & (~mask & 0xFFFFFFFF)
                actual = val & mask
                if unused_bits:
                    ok = False
                    detail = f"写入未用位 0x{unused_bits:X} 非零（掩码 0x{mask:02X}），违反 mustBeZero；有效位结果 0x{actual:X}"
                else:
                    ok = (actual == expected)
                    detail = f"掩码后 0x{actual:02X}（无越界未用位），期望 0x{expected:02X}"
            else:
                raise InputError(f"未知向量类型 {vtype!r}（支持 crc/frame/adc/bitmap-mask）")
        except (InputError, KeyError, TypeError, ValueError) as exc:
            errors.append({"vectorId": vid, "code": "VEC-INPUT", "detail": str(exc)})
            continue

        if not ok:
            errors.append({"vectorId": vid, "type": vtype, "code": "GOLDEN-MISMATCH", "detail": detail})
        if not src_ok:
            unverified.append({
                "vectorId": vid, "code": "GOLDEN-MISSING-SOURCE",
                "detail": "向量缺 source 或 section（手册 Section/Table/页码）出处，不满足可追溯要求",
            })
        if ok and src_ok:
            passed.append(vid)
    return {
        "gate": "golden",
        "pass": not errors and not unverified,
        "errors": errors,
        "unverified": unverified,
        "passedVectors": passed,
        "summary": {"vectorCount": len(vectors), "passedCount": len(passed), "errors": len(errors), "unverifiedItems": len(unverified)},
    }


# ---------------------------------------------------------------------------
# 3. Final register state vs spec (§5)
# ---------------------------------------------------------------------------

def _lookup_target(snapshot: dict, path: str):
    """path can be 'registers.RCC_CFGR', 'RCC_CFGR', 'fields.RCC_CFGR.SW' or 'RCC_CFGR.SW'."""
    regs = snapshot.get("registers") or {}
    flds = snapshot.get("fields") or {}
    if path.startswith("registers."):
        return regs.get(path[len("registers."):])
    if path.startswith("fields."):
        return flds.get(path[len("fields."):])
    if path in regs:
        return regs[path]
    if path in flds:
        return flds[path]
    if "." in path and path in flds:
        return flds[path]
    return None


def _read_reg_int(snapshot, key):
    if not key:
        return None
    val = _lookup_target(snapshot, str(key))
    if val is None:
        return None
    return _to_int(val, str(key))


def final_state_gate(snap_doc: dict, spec_doc: dict) -> dict:
    snapshot = snap_doc.get("snapshot", snap_doc)
    expectations = spec_doc.get("expectations")
    if not isinstance(snapshot, dict):
        raise InputError("快照 JSON 必须是对象（含 registers/fields）或 snapshot 子对象")
    if not isinstance(expectations, list) or not expectations:
        raise InputError("spec JSON 须含非空 expectations 数组")
    mismatches, unverified, verified = [], [], []
    for i, e in enumerate(expectations):
        if not isinstance(e, dict):
            raise InputError(f"expectations[{i}] 不是对象")
        eid = e.get("id") or f"expectations[{i}]"
        target = e.get("target")
        cat = e.get("category", "generic")
        if not _nonempty_str(e.get("source")):
            unverified.append({"item": eid, "target": target, "detail": "spec 期望缺 source 出处（§5.3 要求来源手册 Section/Table），进未判定不猜"})
        if not _nonempty_str(target):
            mismatches.append({"item": eid, "detail": "期望项缺 target 名称"})
            continue
        tol_pct = e.get("tolerancePct")
        if tol_pct is not None and (not _is_num(tol_pct) or tol_pct < 0):
            raise InputError(f"{eid}.tolerancePct 必须是非负有限数")

        try:
            actual = None
            desc = ""
            if cat == "baud" and (e.get("brrTarget") or e.get("brrField")):
                brr_key = e.get("brrTarget") or e.get("brrField")
                brr = _read_reg_int(snapshot, brr_key)
                pclk = _to_int(e.get("pclk"), "pclk")
                osr = int(e.get("osr", 16))
                if brr is None or pclk <= 0 or osr not in (8, 16):
                    unverified.append({"item": eid, "target": target, "detail": f"快照缺有效 {brr_key} 读回值或 pclk/osr 非法，未判定"})
                    continue
                frac_bits = 4 if osr == 16 else 3
                div_actual = brr / float(1 << frac_bits)
                if div_actual <= 0:
                    mismatches.append({"item": eid, "target": target, "detail": f"{brr_key}=0 导致分频为 0，波特率无法建立"})
                    continue
                actual = pclk / (osr * div_actual)
                expected = float(e["expected"])
                err_pct = abs(actual - expected) / expected * 100.0 if expected else 100.0
                tol = tol_pct if tol_pct is not None else 2.0
                ok = err_pct <= tol
                desc = f"由 {brr_key}=0x{brr:X} 推得波特率 {actual:.2f} Baud，期望 {expected:.2f}，误差 {err_pct:.4f}%（限 {tol}%）"
            elif cat == "timer" and e.get("pscTarget") and e.get("arrTarget"):
                psc = _read_reg_int(snapshot, e["pscTarget"])
                arr = _read_reg_int(snapshot, e["arrTarget"])
                pclk = _to_int(e.get("pclk"), "pclk")
                if psc is None or arr is None or pclk <= 0:
                    unverified.append({"item": eid, "target": target, "detail": f"快照缺 PSC/ARR 读回值（{e['pscTarget']}/{e['arrTarget']}）或 pclk 非法，未判定"})
                    continue
                actual = pclk / float((psc + 1) * (arr + 1))
                expected = float(e["expected"])
                err_pct = abs(actual - expected) / expected * 100.0 if expected else 100.0
                tol = tol_pct if tol_pct is not None else 1.0
                ok = err_pct <= tol
                desc = f"由 PSC={psc} ARR={arr} 推得定时频率 {actual:.4f} Hz，期望 {expected} Hz，误差 {err_pct:.4f}%（限 {tol}%）"
            else:
                raw = _lookup_target(snapshot, target)
                if raw is None:
                    unverified.append({"item": eid, "target": target, "detail": "快照未提供该项读回值（未实测/未解码），记未判定而非按代码推断通过"})
                    if not _nonempty_str(e.get("source")):
                        pass
                    continue
                if isinstance(e["expected"], str) and not e["expected"].startswith("0x"):
                    actual = str(raw)
                    expected = e["expected"]
                    ok = (actual == expected)
                    desc = f"读回 {actual}，期望 {expected}"
                else:
                    expected = _to_int(e["expected"], f"{eid}.expected")
                    actual = _to_int(raw, f"{target} 读回值")
                    if "mask" in e:
                        m = _to_int(e["mask"], "mask")
                        ok = ((actual & m) == (expected & m))
                        desc = f"读回 0x{actual:X} & 掩码 0x{m:X} = 0x{actual & m:X}，期望掩码值 0x{expected & m:X}"
                    else:
                        ok = (actual == expected)
                        desc = f"读回 0x{actual:X}，期望 0x{expected:X}"
            if ok:
                verified.append({"item": eid, "target": target, "detail": desc, "source": e.get("source")})
            else:
                mismatches.append({"item": eid, "target": target, "detail": desc, "source": e.get("source")})
        except (InputError, KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            unverified.append({"item": eid, "target": target, "detail": f"期望项参数不可判（{exc}），进未判定"})

    return {
        "gate": "final-state",
        "pass": not mismatches and not unverified,
        "note": "本门核「读回最终寄存器状态是否满足 spec」；不替代 verify.py check 的语句级核验，离线脚本本身不连接调试器抓快照",
        "verified": verified,
        "mismatches": mismatches,
        "errors": mismatches,
        "unverified": unverified,
        "summary": {"expectations": len(expectations), "verifiedCount": len(verified),
                    "mismatchCount": len(mismatches), "errors": len(mismatches), "unverifiedItems": len(unverified)},
    }


def run_selftest() -> int:
    # 1. CRC excludes reserved register 0x7F: build synthetic snapshot + reference value computed by independent spec vector
    snap = [{"address": i, "value": (i * 3 + 1) & 0xFF} for i in range(0x80) if i != 0x7F]
    raw_all = [it["value"] for it in sorted(snap, key=lambda d: d["address"])]
    # independent known CRC-8/SMBUS check: "123456789" -> 0xF4
    assert crc8(b"123456789") == 0xF4
    r_ok = golden_gate({"vectors": [{
        "id": "crc1", "type": "crc", "section": "S1", "source": "manual p.1 Table T1",
        "input": {"snapshot": raw_all, "excludeAddresses": [], "crc": {"poly": 7, "init": 0}},
        "expected": crc8(bytes(raw_all)),
    }]})
    # snapshot excludeAddresses path with dict entries
    r_ex = golden_gate({"vectors": [{
        "id": "crc_excl", "type": "crc", "section": "S1", "source": "manual CRC Section",
        "input": {"snapshot": snap + [{"address": 0x7F, "value": 0xAA}], "excludeAddresses": ["0x7F"], "crc": {}},
        "expected": crc8(bytes([it["value"] for it in snap])),
    }]})
    assert r_ex["pass"] is True and not r_ex["errors"], r_ex
    assert r_ok["pass"] is True

    # bitmap mask 0x77: 0xFF must fail even if masked result equals expected
    r_bm = golden_gate({"vectors": [{
        "id": "bm_bad", "type": "bitmap-mask", "section": "R1", "source": "reg table",
        "input": {"value": "0xFF", "mask": "0x77"}, "expected": "0x77",
    }]})
    assert r_bm["pass"] is False and any(e["code"] == "GOLDEN-MISMATCH" for e in r_bm["errors"]), r_bm

    # metadata missing section -> unverified not pass
    r_meta = check_metadata({"registers": [{
        "name": "CTRL", "address": "0x00", "fields": [{"name": "EN", "offset": 0, "width": 1, "access": "RW", "resetValue": 0}],
        "reserved": "0xFFFFFFFE", "writeSemantics": "直写", "readSemantics": "普通读", "evidence": "manual p1",
    }]})
    assert r_meta["pass"] is False and len(r_meta["unverified"]) == 1 and not r_meta["errors"], r_meta

    # final-state BRR: 72MHz/115200 fixed BRR = 625 -> err 0%; wrong BRR=624 -> mismatch
    spec_b = {"expectations": [{"id": "uart_baud", "category": "baud", "target": "USART1 baud", "brrTarget": "USART1_BRR",
                                "pclk": 72000000, "expected": 115200, "tolerancePct": 0.1, "source": "RM Section 25"}]}
    assert final_state_gate({"registers": {"USART1_BRR": 625}}, spec_b)["pass"] is True
    assert final_state_gate({"registers": {"USART1_BRR": 620}}, spec_b)["pass"] is False
    # missing snapshot key -> unverified
    fu = final_state_gate({"registers": {}}, spec_b)
    assert fu["pass"] is False and len(fu["unverified"]) == 1 and not fu["mismatches"], fu
    print("datasheet_gate selftest OK")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="离线自检")
    sub = ap.add_subparsers(dest="cmd")

    cm = sub.add_parser("check-metadata", help="校验寄存器元数据必填字段与 Section/Table")
    cm.add_argument("--meta", required=True)
    cm.add_argument("--strict", action="store_true")

    gm = sub.add_parser("golden", help="黄金向量回归门禁（重算 CRC/官方帧/ADC/位图掩码）")
    gm.add_argument("--vectors", required=True)
    gm.add_argument("--strict", action="store_true")

    fs = sub.add_parser("final-state", help="最终寄存器快照对 spec 门")
    fs.add_argument("--snapshot", required=True)
    fs.add_argument("--spec", required=True)
    fs.add_argument("--strict", action="store_true")

    ut = sub.add_parser("unverified-template", help="输出三类未判定模板话术")
    ut.add_argument("--kind", choices=sorted(TEMPLATE_TEXT.keys()), default=None)

    args = ap.parse_args(sys.argv[1:] if argv is None else list(argv))
    if args.selftest:
        return run_selftest()
    try:
        if args.cmd == "check-metadata":
            out = check_metadata(_load_json(args.meta))
        elif args.cmd == "golden":
            out = golden_gate(_load_json(args.vectors))
        elif args.cmd == "final-state":
            out = final_state_gate(_load_json(args.snapshot), _load_json(args.spec))
        elif args.cmd == "unverified-template":
            out = TEMPLATE_TEXT if args.kind is None else TEMPLATE_TEXT[args.kind]
            print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
            return 0
        else:
            ap.print_help()
            return 2
        print(json.dumps(out, ensure_ascii=False, indent=2, allow_nan=False))
        if out.get("errors"):
            return 1
        if args.strict and out.get("unverified"):
            return 1
        # gates treat missing provenance / unverified items as blocking pass=True=False, but rc=0 unless strict (P0-1: caller must read unverified)
        return 0
    except InputError as exc:
        print(json.dumps({"error": str(exc), "code": "INPUT_OR_USAGE_ERROR"}, ensure_ascii=False), file=sys.stdout)
        return 2
    except OSError as exc:
        print(json.dumps({"error": str(exc), "code": "IO_ERROR"}, ensure_ascii=False), file=sys.stdout)
        return 2


if __name__ == "__main__":
    sys.exit(main())
