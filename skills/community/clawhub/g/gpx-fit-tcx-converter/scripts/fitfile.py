#!/usr/bin/env python3
"""Read Garmin FIT activity files with the standard library: track points (time, position, altitude, heart rate,
cadence, power, speed, distance, temperature), sport, laps and device. Handles compressed timestamps, developer
fields (skipped), chained files and files cut short. Field numbers and scales follow the FIT SDK profile.
"""
import struct
from datetime import datetime, timedelta, timezone

FIT_EPOCH = datetime(1989, 12, 31, tzinfo=timezone.utc)
SEMI = 180.0 / 2 ** 31
# base type -> (struct code, size, invalid value)
BASE = {0x00: ("B", 1, 0xFF), 0x01: ("b", 1, 0x7F), 0x02: ("B", 1, 0xFF), 0x83: ("h", 2, 0x7FFF),
        0x84: ("H", 2, 0xFFFF), 0x85: ("i", 4, 0x7FFFFFFF), 0x86: ("I", 4, 0xFFFFFFFF), 0x07: ("s", 1, None),
        0x88: ("f", 4, None), 0x89: ("d", 8, None), 0x0A: ("B", 1, 0), 0x8B: ("H", 2, 0), 0x8C: ("I", 4, 0),
        0x0D: ("B", 1, 0xFF), 0x8E: ("q", 8, 0x7FFFFFFFFFFFFFFF), 0x8F: ("Q", 8, 0xFFFFFFFFFFFFFFFF), 0x90: ("Q", 8, 0)}
SPORTS = {0: "generic", 1: "running", 2: "cycling", 3: "transition", 4: "fitness_equipment", 5: "swimming",
          10: "training", 11: "walking", 12: "cross_country_skiing", 13: "alpine_skiing", 14: "snowboarding",
          15: "rowing", 16: "mountaineering", 17: "hiking", 19: "paddling", 21: "e_biking", 25: "golf",
          31: "rock_climbing", 37: "stand_up_paddleboarding", 41: "kayaking", 43: "snowshoeing"}
MANUFACTURERS = {1: "Garmin", 23: "Suunto", 32: "Wahoo", 255: "development", 260: "Zwift", 265: "Strava",
                 289: "Hammerhead", 294: "Coros", 70: "Sigma", 69: "Stages", 123: "Polar"}


class FitError(Exception):
    pass


def crc16(data, crc=0):
    table = [0x0000, 0xCC01, 0xD801, 0x1400, 0xF001, 0x3C00, 0x2800, 0xE401,
             0xA001, 0x6C00, 0x7800, 0xB401, 0x5000, 0x9C01, 0x8801, 0x4400]
    for b in data:
        tmp = table[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ table[b & 0xF]
        tmp = table[crc & 0xF]
        crc = (crc >> 4) & 0x0FFF
        crc = crc ^ tmp ^ table[(b >> 4) & 0xF]
    return crc


def when(ts):
    return FIT_EPOCH + timedelta(seconds=ts) if ts is not None else None


def _value(raw, base, size, endian):
    code, bsize, invalid = BASE.get(base & 0x9F, ("B", 1, None))
    if code == "s":
        text = raw.split(b"\0", 1)[0].decode("utf-8", "replace")
        return text or None
    n = size // bsize
    if n == 0:
        return None
    vals = struct.unpack(endian + code * n, raw[:n * bsize])
    if base & 0x1F == 0x0D:  # byte arrays are invalid only when every byte is 0xFF
        return None if all(v == 0xFF for v in vals) else (list(vals) if n > 1 else vals[0])
    vals = [None if (invalid is not None and v == invalid) or (code in "fd" and v != v) else v for v in vals]
    if n == 1:
        return vals[0]
    return None if all(v is None for v in vals) else vals


def read(data):
    """bytes -> {"points": [...], "sport", "sub_sport", "laps", "device", "type", "notes"}; raises FitError."""
    out = {"points": [], "sport": None, "laps": [], "device": None, "type": None, "notes": [], "sessions": []}
    pos = 0
    while pos < len(data):
        if len(data) - pos < 12:
            if data[pos:].strip(b"\0"):
                out["notes"].append("ignored a few bytes after the end of the file")
            break
        hsize = data[pos]
        if hsize not in (12, 14) or data[pos + 8:pos + 12] != b".FIT":
            if pos == 0:
                raise FitError("not a FIT file (no '.FIT' header)")
            out["notes"].append("ignored data after the end of the FIT file")
            break
        dsize = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        end = pos + hsize + dsize
        if end + 2 > len(data):
            out["notes"].append("the file is cut short (unexpected end); read what was there")
        elif crc16(data[pos:end]) != struct.unpack("<H", data[end:end + 2])[0]:
            out["notes"].append("the file's checksum doesn't match (it may be damaged); read it anyway")
        _records(data[pos + hsize:min(end, len(data))], out)
        pos = end + 2
        if pos < len(data) and "the file holds more than one FIT file; read them all" not in out["notes"]:
            out["notes"].append("the file holds more than one FIT file; read them all")
    return out


def _records(buf, out):
    defs, last_ts, pos, dist_acc, dist_last = {}, None, 0, 0.0, None
    while pos < len(buf):
        head = buf[pos]
        pos += 1
        if head & 0x80:  # compressed timestamp header
            local, offset = (head >> 5) & 0x3, head & 0x1F
            if last_ts is not None:
                last_ts = (last_ts & ~0x1F) + offset + (0x20 if offset < (last_ts & 0x1F) else 0)
            is_def, dev = False, False
        else:
            local, is_def, dev = head & 0x0F, bool(head & 0x40), bool(head & 0x20)
        if is_def:
            if pos + 5 > len(buf):
                break
            endian = ">" if buf[pos + 1] else "<"
            gnum, nf = struct.unpack(endian + "H", buf[pos + 2:pos + 4])[0], buf[pos + 4]
            pos += 5
            fields = [tuple(buf[pos + 3 * i:pos + 3 * i + 3]) for i in range(nf)]
            pos += 3 * nf
            devsize = 0
            if dev and pos < len(buf):
                nd = buf[pos]
                devsize = sum(buf[pos + 1 + 3 * i + 1] for i in range(nd) if pos + 3 * i + 2 < len(buf))
                pos += 1 + 3 * nd
            defs[local] = (gnum, endian, fields, devsize)
            continue
        if local not in defs:
            out["notes"].append("a record refers to a definition that isn't there; stopped reading")
            return
        gnum, endian, fields, devsize = defs[local]
        size = sum(f[1] for f in fields) + devsize
        if pos + size > len(buf):
            break
        msg, p = {}, pos
        for num, fsize, base in fields:
            msg[num] = _value(buf[p:p + fsize], base, fsize, endian)
            p += fsize
        pos += size
        if msg.get(253) is not None:
            last_ts = msg[253]
        elif head & 0x80:
            msg[253] = last_ts
        if gnum == 20:
            pt = _point(msg)
            if pt["dist"] is None and isinstance(msg.get(8), list) and None not in msg[8]:
                b = msg[8]  # compressed speed/distance: 12-bit speed (1/100 m/s), 12-bit distance (1/16 m)
                pt["speed"] = (b[0] | (b[1] & 0x0F) << 8) / 100.0
                raw = (b[1] >> 4) | (b[2] << 4)
                if dist_last is not None:
                    dist_acc += ((raw - dist_last) & 0xFFF) / 16.0
                dist_last = raw
                pt["dist"] = dist_acc
            if any(pt[k] is not None for k in ("lat", "hr", "dist", "speed", "power", "cad", "ele")):
                out["points"].append(pt)
        elif gnum == 0:
            out["type"] = msg.get(0)
            out["device"] = MANUFACTURERS.get(msg.get(1), f"maker {msg.get(1)}" if msg.get(1) is not None else None)
        elif gnum in (12, 18) and msg.get(5 if gnum == 18 else 0) is not None:
            sport = SPORTS.get(msg.get(5 if gnum == 18 else 0), "other")
            out["sport"] = out["sport"] or sport
            if gnum == 18:
                out["sessions"].append({"sport": sport, "start": when(msg.get(2)), "distance": _scale(msg.get(9), 100),
                                        "timer": _scale(msg.get(8), 1000)})
        elif gnum == 19:
            out["laps"].append({"start": when(msg.get(2)), "end": when(msg.get(253)), "distance": _scale(msg.get(9), 100),
                                "timer": _scale(msg.get(8), 1000)})


def _scale(v, s, off=0):
    return None if v is None or isinstance(v, list) else v / s - off


def _point(m):
    alt = _scale(m.get(78), 5, 500)
    alt = alt if alt is not None else _scale(m.get(2), 5, 500)
    speed = _scale(m.get(73), 1000)
    speed = speed if speed is not None else _scale(m.get(6), 1000)
    lat, lon = m.get(0), m.get(1)
    return {"t": when(m.get(253)), "lat": lat * SEMI if lat is not None and lon is not None else None,
            "lon": lon * SEMI if lat is not None and lon is not None else None, "ele": alt, "hr": m.get(3),
            "cad": m.get(4), "power": m.get(7), "temp": m.get(13), "speed": speed, "dist": _scale(m.get(5), 100)}
