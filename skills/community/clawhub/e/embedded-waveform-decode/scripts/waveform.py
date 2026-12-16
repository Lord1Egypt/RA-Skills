#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""波形离线判读：VCD/CSV → UART / I2C / SPI 解码与判据。

只读文件，不接仪器、不联网、不执行用户代码。
支持：
  - VCD（$timescale/$var/值变化）
  - CSV（time,ch1,ch2,...；时间列支持 s/ms/us/ns）
  - Sigrok .sr 原生解析（zip metadata + logic-1-*，流式读取）

输出：帧表 + 判据（ACK/毛刺/波特率偏差/CPOL-CPHA）+ 未验证项。
"""
from __future__ import annotations

import argparse
import bisect
import json
import os
import re
import sys

try:
    import numpy as _np
except Exception:  # pragma: no cover - 环境没装 numpy 时走纯 Python
    _np = None

try:
    import etk_evidence
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import etk_evidence

__version__ = "1.0.5"

TIME_UNITS = {
    "s": 1.0, "ms": 1e-3, "us": 1e-6, "µs": 1e-6, "ns": 1e-9,
    "ps": 1e-12,
    # 单字母简写（CSV 常见：10n / 5u / 2m）
    "m": 1e-3, "u": 1e-6, "µ": 1e-6, "n": 1e-9, "p": 1e-12,
}

_SR_MAX_SAMPLES_DEFAULT = 20_000_000


def _sr_max_samples():
    """.sr 默认最多解析 20M 采样；可用 WAVEFORM_MAX_SAMPLES 调整。"""
    try:
        v = int(os.environ.get("WAVEFORM_MAX_SAMPLES", "") or _SR_MAX_SAMPLES_DEFAULT)
    except ValueError:
        return _SR_MAX_SAMPLES_DEFAULT
    return v if v > 0 else _SR_MAX_SAMPLES_DEFAULT


class WaveError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Signal(object):
    def __init__(self, name, transitions=None):
        self.name = name
        self.t = []
        self.v = []
        for t, v in transitions or []:
            self.add(t, v)

    def add(self, t, v):
        if self.t and t < self.t[-1]:
            # 保持时间有序；乱序直接报错，避免静默丢边沿
            raise WaveError("E_TIME_ORDER", "%s 的时间戳乱序：%g < %g" % (self.name, t, self.t[-1]))
        if self.t and self.t[-1] == t:
            self.v[-1] = v
            return
        self.t.append(t)
        self.v.append(v)

    def at(self, t):
        i = bisect.bisect_right(self.t, t) - 1
        if i < 0:
            return self.v[0] if self.v else None
        return self.v[i]

    def transitions(self):
        return list(zip(self.t, self.v))

    def edges(self, rising=True):
        out = []
        for i in range(1, len(self.v)):
            if self.v[i - 1] == 0 and self.v[i] == 1 and rising:
                out.append(self.t[i])
            elif self.v[i - 1] == 1 and self.v[i] == 0 and not rising:
                out.append(self.t[i])
        return out

    def start(self):
        return self.t[0] if self.t else 0.0

    def end(self):
        return self.t[-1] if self.t else 0.0


def _unit_factor(unit):
    u = (unit or "s").strip().lower()
    return TIME_UNITS.get(u, 1.0)


def parse_vcd(text):
    """兼容入口：字符串 VCD。"""
    return parse_vcd_lines(text.splitlines())


def parse_vcd_lines(lines):
    """从行迭代器解析 VCD，返回 (timescale_seconds, {name: Signal})。

    支持层级作用域：同名信号用 `scope.name` 全路径区分；同一 id 被多个
    $var 复用时，多个名字指向同一个 Signal（本机 tb_uart.vcd 实测形态）。
    逐行读取，不要求把整个文件读进内存。
    """
    timescale = 1e-9
    signals = {}
    id_to_sig = {}
    scopes = []
    t = 0.0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("$timescale"):
            m = re.search(r"([0-9.]+)\s*([a-zA-Zµ]+)", line)
            if m:
                timescale = float(m.group(1)) * _unit_factor(m.group(2))
            continue
        if line.startswith("$scope"):
            parts = line.split()
            if len(parts) >= 3:
                scopes.append(parts[2])
            continue
        if line.startswith("$upscope"):
            if scopes:
                scopes.pop()
            continue
        if line.startswith("$var"):
            parts = line.split()
            # $var wire 1 ! D0 $end
            if len(parts) >= 5:
                code = parts[3]
                name = parts[4]
                full = ".".join(scopes + [name]) if scopes else name
                if code in id_to_sig:
                    sig = id_to_sig[code]
                else:
                    sig = Signal(full)
                    id_to_sig[code] = sig
                signals[full] = sig
            continue
        if line.startswith("$enddefinitions"):
            continue
        if line.startswith("#"):
            try:
                t = float(line[1:]) * timescale
            except ValueError:
                continue
            continue
        if line[0] in "01xzXZ" and len(line) >= 2:
            code = line[1:]
            sig = id_to_sig.get(code)
            if sig:
                sig.add(t, 1 if line[0] == "1" else 0)
            continue
        if line[0] in "bB":
            parts = line.split()
            if len(parts) >= 2:
                code = parts[1]
                sig = id_to_sig.get(code)
                if sig:
                    bits = parts[0][1:]
                    try:
                        sig.add(t, int(bits, 2))
                    except ValueError:
                        pass
    # 裸名唯一时补一个别名，方便 `--channel tx`；重名则必须写全路径
    bare = {}
    for full in signals:
        bare.setdefault(full.split(".")[-1], []).append(full)
    for name, fulls in bare.items():
        if len(fulls) == 1 and name not in signals:
            signals[name] = signals[fulls[0]]
    return timescale, signals


def _parse_time(s):
    s = s.strip()
    m = re.match(r"^([0-9.eE+\-]+)\s*([a-zA-Zµ]*)$", s)
    if not m:
        raise WaveError("E_CSV", "CSV 时间列不认识：%s" % s)
    return float(m.group(1)) * _unit_factor(m.group(2) or "s")


def parse_csv(text):
    """兼容入口：字符串 CSV。第一列必须是时间。"""
    return parse_csv_lines(text.splitlines())


def parse_csv_lines(lines):
    """从行迭代器解析 CSV（逗号/分号/Tab），第一列必须是时间。"""
    it = (l for l in lines if l.strip() and not l.strip().startswith("#"))
    try:
        first = next(it)
    except StopIteration:
        raise WaveError("E_CSV", "CSV 至少需要表头 + 一行数据")
    header = [h.strip() for h in re.split(r"[,;\t]", first)]
    if len(header) < 2:
        raise WaveError("E_CSV", "CSV 第一行至少需要时间列 + 一个通道")
    signals = {h: Signal(h) for h in header[1:] if h}
    for line in it:
        cols = [c.strip() for c in re.split(r"[,;\t]", line)]
        if len(cols) < 2:
            continue
        t = _parse_time(cols[0])
        for name, val in zip(header[1:], cols[1:]):
            if not name or val == "":
                continue
            if val.lower() in ("x", "z", "-"):
                continue
            try:
                signals[name].add(t, 1 if float(val) != 0 else 0)
            except ValueError:
                raise WaveError("E_CSV", "通道 %s 的值不是 0/1：%s" % (name, val))
    return signals


def _parse_rate(text):
    """解析 '8 MHz' / '8000000' / '20 kHz' 这类采样率。"""
    s = str(text).strip()
    m = re.search(r"([0-9.]+)\s*([kKmMgG]?)\s*Hz", s)
    if m:
        val = float(m.group(1))
        u = m.group(2).lower()
        return val * {"": 1, "k": 1e3, "m": 1e6, "g": 1e9}[u]
    try:
        return float(s)
    except ValueError:
        return 1e6


def _decode_sr_fast(buf, take, unitsize, active, sample_no, samplerate, signals, last):
    """numpy 快路径：按位向量化找跳变，只对跳变点走 Python。"""
    dtype = {1: "u1", 2: "<u2", 4: "<u4", 8: "<u8"}[unitsize]
    vals = _np.frombuffer(buf[:take * unitsize], dtype=dtype)
    for bit, name in active:
        b = ((vals >> bit) & 1).astype(_np.int8)
        sig = signals.get(name)
        if sig is None:
            sig = Signal(name)
            signals[name] = sig
        prev = last[name]
        if prev is None:
            sig.add(0.0, int(b[0]))
            last[name] = int(b[0])
        elif int(b[0]) != prev:
            sig.add(sample_no / samplerate, int(b[0]))
            last[name] = int(b[0])
        changes = _np.flatnonzero(b[1:] != b[:-1]) + 1
        for idx in changes:
            i = int(idx)
            sig.add((sample_no + i) / samplerate, int(b[i]))
            last[name] = int(b[i])


def parse_sr(path, max_samples=None):
    """解析 .sr，并把 zip 损坏/IO 错误统一成 WaveError。"""
    import zipfile
    try:
        return _parse_sr(path, max_samples)
    except (zipfile.BadZipFile, OSError) as e:
        raise WaveError("E_SR", ".sr 读取失败：%s" % e)


def _parse_sr(path, max_samples=None):
    """解析 sigrok .sr：zip 内 metadata + logic-1-* 原始采样。

    流式读取（不把整个 logic 成员读进内存），默认最多 20M 采样。
    probeN 对应 bit(N-1)，支持 probe 名不连续（probe1/probe3）；unitsize 必须 1..16。
    """
    import zipfile

    max_samples = max_samples or _sr_max_samples()
    chunk_size = 1 << 20  # 1 MiB
    with zipfile.ZipFile(path) as z:
        md = z.read("metadata").decode("utf-8", "replace")
        info, probes = {}, {}
        for line in md.splitlines():
            line = line.strip()
            if not line or line.startswith("[") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip()
            m = re.fullmatch(r"probe(\d+)", k, re.I)
            if m:
                probes[int(m.group(1)) - 1] = v
            else:
                info[k.lower()] = v
        samplerate = _parse_rate(info.get("samplerate", "1 MHz"))
        if not samplerate or samplerate <= 0:
            raise WaveError("E_SR", ".sr 的 samplerate 非法：%r" % info.get("samplerate"))
        try:
            unitsize = int(info.get("unitsize", "1") or 1)
        except ValueError:
            raise WaveError("E_SR", ".sr 的 unitsize 不是整数：%r" % info.get("unitsize"))
        if not (1 <= unitsize <= 16):
            raise WaveError("E_SR", ".sr 的 unitsize=%d 超出 1..16" % unitsize)
        active = [(bit, name) for bit, name in sorted(probes.items())
                  if bit < unitsize * 8 and name and not name.isdigit()]
        if not active:
            raise WaveError("E_SR", ".sr 的 metadata 里没有可用的 probe 名")
        if len(active) > 64:
            active = active[:64]  # 防止畸形 metadata 用几千个 probe 拖垮解析
        signals, last = {}, {name: None for _, name in active}
        sample_no = 0

        def _logic_key(name):
            base, _, idx = name.rpartition("-")
            return (base, int(idx) if idx.isdigit() else 1 << 30, name)

        for n in sorted((x for x in z.namelist() if x.startswith("logic-1-")),
                        key=_logic_key):
            if sample_no >= max_samples:
                break
            with z.open(n) as fh:
                carry = b""
                while sample_no < max_samples:
                    chunk = fh.read(chunk_size)
                    if not chunk:
                        break
                    buf = carry + chunk
                    count = len(buf) // unitsize
                    if count == 0:
                        carry = buf
                        continue
                    take = min(count, max_samples - sample_no)
                    if _np is not None and unitsize in (1, 2, 4, 8):
                        _decode_sr_fast(buf, take, unitsize, active, sample_no,
                                        samplerate, signals, last)
                    else:
                        for i in range(take):
                            val = int.from_bytes(buf[i * unitsize:(i + 1) * unitsize], "little")
                            t = (sample_no + i) / samplerate
                            for bit, name in active:
                                v = (val >> bit) & 1
                                if last[name] is None or v != last[name]:
                                    signals.setdefault(name, Signal(name)).add(t, v)
                                    last[name] = v
                    sample_no += take
                    carry = buf[take * unitsize:]
                    if take < count:
                        break
    return samplerate, signals


def load_wave(path, max_samples=None):
    if not os.path.isfile(path):
        raise WaveError("E_FILE", "文件不存在：%s" % path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".sr":
        return parse_sr(path, max_samples)
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        first = fh.readline()
        fh.seek(0)
        if ext == ".vcd" or first.lstrip().startswith("$"):
            return parse_vcd_lines(fh)
        return {}, parse_csv_lines(fh)


# ---------------------------------------------------------------- UART
def decode_uart(sig, baud, data_bits=8, parity=None, stop_bits=1):
    period = 1.0 / baud
    frames, findings = [], []
    end = sig.end()
    t = sig.start()
    measured = []
    while True:
        # 找空闲高 → 起始低
        start_t = None
        trans = sig.transitions()
        for i in range(1, len(trans)):
            if trans[i - 1][1] == 1 and trans[i][1] == 0 and trans[i][0] >= t:
                start_t = trans[i][0]
                break
        if start_t is None:
            break
        if sig.at(start_t + 0.5 * period) != 0:
            findings.append(("UART-START-001", "high", "起始位中点不是低电平", start_t))
            t = start_t + period
            continue
        bits = []
        for i in range(data_bits):
            bits.append(sig.at(start_t + (1.5 + i) * period))
        stop_t = start_t + (1.5 + data_bits) * period
        stop = sig.at(stop_t)
        value = 0
        for i, b in enumerate(bits):
            if b:
                value |= (1 << i)
        # 实测位宽：起始低电平持续到第一次上升
        rise = None
        for i in range(1, len(trans)):
            if trans[i][0] > start_t and trans[i][1] == 1:
                rise = trans[i][0]
                break
        if rise:
            measured.append(1.0 / (rise - start_t))
        frames.append({
            "start": start_t, "value": value, "data": bits,
            "stop": stop, "ok": stop == 1,
            "hex": "0x%02X" % value,
        })
        if stop != 1:
            findings.append(("UART-FRAME-001", "high", "停止位不是高电平，帧错误", start_t))
        t = start_t + (1.5 + data_bits + stop_bits) * period
        if t >= end:
            break
    baud_measured = None
    if measured:
        measured.sort()
        baud_measured = measured[len(measured) // 2]
        err = abs(baud_measured - baud) / baud
        if err > 0.02:
            findings.append(("UART-BAUD-001", "medium",
                             "实测波特率 %.0f，与配置 %d 偏差 %.2f%%" % (baud_measured, baud, err * 100),
                             frames[0]["start"] if frames else 0))
    return {"protocol": "uart", "baud": baud, "baud_measured": baud_measured,
            "frames": frames, "findings": findings}


# ---------------------------------------------------------------- I2C
def decode_i2c(scl, sda, freq=None):
    frames, findings = [], []
    # 合并事件，按时间扫描
    events = []
    for t, v in scl.transitions():
        events.append((t, "scl", v))
    for t, v in sda.transitions():
        events.append((t, "sda", v))
    events.sort(key=lambda e: (e[0], 0 if e[1] == "sda" else 1))

    frame = None
    bitcount = 0
    cur = 0
    is_addr = True
    scl_rises = []
    low_starts = []

    def finish_frame(nack_bit, now, continue_bus=True):
        nonlocal frame, cur, bitcount, is_addr
        if frame is None:
            return
        if not continue_bus and 0 < bitcount < 8:
            findings.append(("I2C-INCOMPLETE-001", "medium",
                             "STOP 前有未满 8 位的残帧，已丢弃", frame["start"]))
            frame = None
            cur = 0
            bitcount = 0
            return
        if bitcount == 0 and cur == 0:
            if not continue_bus:
                frame = None
            return
        if is_addr:
            addr = (cur >> 1) & 0x7F
            rw = "R" if (cur & 1) else "W"
            frame.update({"kind": "address", "addr": addr, "rw": rw})
            is_addr = False
        else:
            frame.update({"kind": "data", "value": cur})
        frame["ack"] = (nack_bit == 0)
        frames.append(frame)
        if nack_bit != 0:
            findings.append(("I2C-NACK-001", "high",
                             "第 %d 帧 NACK（%s）" % (len(frames), "地址" if frame["kind"] == "address" else "数据"),
                             frame["start"]))
        cur = 0
        bitcount = 0
        frame = {"start": now} if continue_bus else None

    for idx, (t, kind, v) in enumerate(events):
        prev_sda = sda.at(t - 1e-12) if t > 0 else None
        prev_scl = scl.at(t - 1e-12) if t > 0 else None
        scl_now = scl.at(t)
        if kind == "sda" and prev_scl == 1 and scl_now == 1 and prev_sda is not None:
            if v == 0 and prev_sda == 1:      # START
                if frame is not None:
                    finish_frame(1, t, continue_bus=False)
                frame = {"start": t}
                bitcount = 0
                cur = 0
                is_addr = True
            elif v == 1 and prev_sda == 0:    # STOP
                if frame is not None:
                    finish_frame(1, t, continue_bus=False)
                frame = None
        elif kind == "scl":
            if v == 0:
                low_starts.append(t)
            elif v == 1 and prev_scl == 0:
                scl_rises.append(t)
                if frame is not None:
                    if bitcount < 8:
                        cur = (cur << 1) | (1 if sda.at(t - 1e-12) else 0)
                        bitcount += 1
                    else:
                        finish_frame(1 if sda.at(t - 1e-12) else 0, t, continue_bus=True)
    if frame is not None:
        finish_frame(1, scl.end(), continue_bus=False)

    # 时钟频率与拉伸
    f_meas = None
    if len(scl_rises) >= 2:
        periods = [b - a for a, b in zip(scl_rises, scl_rises[1:])]
        periods.sort()
        f_meas = 1.0 / periods[len(periods) // 2]
        if freq:
            err = abs(f_meas - freq) / freq
            if err > 0.10:
                findings.append(("I2C-FREQ-001", "medium",
                                 "实测 SCL %.1f kHz，与配置 %.1f kHz 偏差 %.1f%%"
                                 % (f_meas / 1e3, freq / 1e3, err * 100), scl_rises[0]))
    if low_starts:
        lows = [b - a for a, b in zip(low_starts, low_starts[1:])]
        if lows and max(lows) > 10 * (sorted(lows)[len(lows) // 2] or 1):
            findings.append(("I2C-STRETCH-001", "medium", "检测到异常长的 SCL 低电平（时钟拉伸/从机卡住）",
                             low_starts[lows.index(max(lows))]))
    return {"protocol": "i2c", "freq": freq, "freq_measured": f_meas,
            "frames": frames, "findings": findings}


# ---------------------------------------------------------------- SPI
def decode_spi(sck, mosi=None, miso=None, cs=None, cpol=0, cpha=0, bits=8):
    # 采样边沿
    sample_rising = (cpol == 0 and cpha == 0) or (cpol == 1 and cpha == 1)
    edges = sck.edges(rising=sample_rising)
    findings = []
    active_edges = []
    if cs is not None:
        for t in edges:
            if cs.at(t) == 0:
                active_edges.append(t)
        if not active_edges and edges:
            findings.append(("SPI-CS-001", "high", "SCK 有边沿但 CS 未拉低", edges[0]))
    else:
        active_edges = edges
        findings.append(("SPI-CS-002", "medium", "未提供 CS 通道，无法判断帧边界", edges[0] if edges else 0))

    def pack(sig):
        out, cur, n = [], 0, 0
        for t in active_edges:
            b = 1 if (sig is not None and sig.at(t)) else 0
            cur = (cur << 1) | b
            n += 1
            if n == bits:
                out.append(cur)
                cur, n = 0, 0
        return out, n

    mosi_bytes, rem = pack(mosi)
    miso_bytes, _ = pack(miso) if miso is not None else ([], 0)
    if rem:
        findings.append(("SPI-BITS-001", "medium", "位宽不是 %d 的整数倍，末字节可能被截断" % bits,
                         active_edges[-1] if active_edges else 0))
    if mosi_bytes and all(b in (0x00, 0xFF) for b in mosi_bytes):
        findings.append(("SPI-MODE-001", "medium",
                         "MOSI 解码全为 0x00/0xFF，可能 CPOL/CPHA 不匹配或从机未驱动", active_edges[0]))
    return {"protocol": "spi", "cpol": cpol, "cpha": cpha, "bits": bits,
            "frames": [{"mosi": m, "miso": (miso_bytes[i] if i < len(miso_bytes) else None)}
                       for i, m in enumerate(mosi_bytes)],
            "findings": findings}


def resolve_signal(sigs, name):
    """按裸名/全路径找通道；重名时要求写全路径。"""
    if name in sigs:
        return sigs[name]
    matches = sorted(k for k in sigs if k.endswith("." + name))
    if len(matches) == 1:
        return sigs[matches[0]]
    if not matches:
        raise WaveError("E_CHANNEL", "找不到通道 %s（可用：%s）" % (name, ", ".join(sorted(sigs))))
    raise WaveError("E_CHANNEL", "通道 %s 有多个匹配：%s；请写全路径（scope.name）"
                    % (name, ", ".join(matches)))


def add_findings(rep, result):
    for fid, sev, msg, t in result.get("findings", []):
        rep.add(etk_evidence.finding(
            fid, sev, "verified" if "NACK" in fid or "FRAME" in fid else "inferred",
            msg, "时间 %.9f s" % t,
            evidence=[etk_evidence.evidence("artifact", "波形导出", msg)],
            next_action="按帧表核对从机手册/配置；必要时换 CPOL/CPHA 或核对波特率。"))


def render_text(result):
    p = result["protocol"]
    lines = []
    if p == "uart":
        lines.append("协议：UART @ %d（实测 %.0f）" % (result["baud"], result.get("baud_measured") or 0))
        lines.append("帧表：")
        for i, f in enumerate(result["frames"], 1):
            lines.append("  #%d %s stop=%s" % (i, f["hex"], "OK" if f["ok"] else "ERR"))
    elif p == "i2c":
        lines.append("协议：I2C（实测 SCL %.1f kHz）" % ((result.get("freq_measured") or 0) / 1e3))
        lines.append("帧表：")
        for i, f in enumerate(result["frames"], 1):
            if f["kind"] == "address":
                lines.append("  #%d %s 0x%02X %s" % (i, f["rw"], f["addr"], "ACK" if f["ack"] else "NACK"))
            else:
                lines.append("  #%d DATA 0x%02X %s" % (i, f["value"], "ACK" if f["ack"] else "NACK"))
    else:
        lines.append("协议：SPI CPOL=%d CPHA=%d %d bit" % (result["cpol"], result["cpha"], result["bits"]))
        lines.append("帧表：")
        for i, f in enumerate(result["frames"], 1):
            lines.append("  #%d MOSI 0x%02X MISO %s" % (
                i, f["mosi"], "-" if f["miso"] is None else "0x%02X" % f["miso"]))
    if result.get("findings"):
        lines.append("")
        lines.append("判据：")
        for fid, sev, msg, t in result["findings"]:
            lines.append("  [%s] %s %s（t=%.9f）" % (sev, fid, msg, t))
    else:
        lines.append("")
        lines.append("判据：未发现异常（不代表协议语义正确，需结合从机手册）")
    return "\n".join(lines)


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(
        prog="waveform.py",
        description="波形离线判读：VCD/CSV → UART/I2C/SPI 解码与判据",
        epilog="""示例:
  python waveform.py uart wave.vcd --channel D0 --baud 115200
  python waveform.py i2c wave.csv --scl D0 --sda D1 --freq 400000
  python waveform.py spi wave.vcd --sck D0 --mosi D1 --cs D2 --cpol 0 --cpha 0
  python waveform.py i2c wave.csv --scl D0 --sda D1 --report-json r.json
""",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--max-samples", type=int, default=None,
                    help=".sr 最多解析采样数（默认 20M；也可用 WAVEFORM_MAX_SAMPLES）")
    sub = ap.add_subparsers(dest="cmd")

    p = sub.add_parser("uart", help="UART 解码")
    p.add_argument("wave", help="VCD/CSV 文件")
    p.add_argument("--channel", required=True, help="UART 数据通道名（VCD 里的 var 名 / CSV 列名）")
    p.add_argument("--baud", type=float, required=True, help="配置波特率（如 115200）")
    p.add_argument("--data-bits", type=int, default=8)
    p.add_argument("--json", action="store_true")
    p.add_argument("--report-json", help="写统一证据报告")
    p.add_argument("--md-out", help="写 Markdown")

    p = sub.add_parser("i2c", help="I2C 解码")
    p.add_argument("wave")
    p.add_argument("--scl", required=True)
    p.add_argument("--sda", required=True)
    p.add_argument("--freq", type=float, help="配置 SCL 频率（如 400000）")
    p.add_argument("--json", action="store_true")
    p.add_argument("--report-json")
    p.add_argument("--md-out")

    p = sub.add_parser("spi", help="SPI 解码")
    p.add_argument("wave")
    p.add_argument("--sck", required=True)
    p.add_argument("--mosi")
    p.add_argument("--miso")
    p.add_argument("--cs")
    p.add_argument("--cpol", type=int, choices=(0, 1), default=0)
    p.add_argument("--cpha", type=int, choices=(0, 1), default=0)
    p.add_argument("--bits", type=int, default=8)
    p.add_argument("--json", action="store_true")
    p.add_argument("--report-json")
    p.add_argument("--md-out")

    args = ap.parse_args(argv)
    if args.cmd is None:
        ap.print_help()
        return 0
    try:
        ts, sigs = load_wave(args.wave, args.max_samples)
        if args.cmd == "uart":
            result = decode_uart(resolve_signal(sigs, args.channel), args.baud, args.data_bits)
        elif args.cmd == "i2c":
            result = decode_i2c(resolve_signal(sigs, args.scl), resolve_signal(sigs, args.sda), args.freq)
        else:
            result = decode_spi(
                resolve_signal(sigs, args.sck),
                resolve_signal(sigs, args.mosi) if args.mosi else None,
                resolve_signal(sigs, args.miso) if args.miso else None,
                resolve_signal(sigs, args.cs) if args.cs else None,
                args.cpol, args.cpha, args.bits)
        result["wave"] = args.wave
        result["timescale_seconds"] = ts
    except WaveError as exc:
        payload = {"tool": "embedded-waveform-decode", "version": __version__,
                   "error": str(exc), "code": exc.code}
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print("%s：%s" % (exc.code, exc))
        return 2 if exc.code.startswith("E_") and exc.code not in ("E_SR", "E_CHANNEL") else 3

    if args.report_json or args.md_out:
        rep = etk_evidence.Report("embedded-waveform-decode", __version__,
                                  {"kind": "artifact", "path": args.wave})
        add_findings(rep, result)
        try:
            if args.report_json:
                with open(args.report_json, "w", encoding="utf-8") as f:
                    json.dump(rep.to_dict(), f, ensure_ascii=False, indent=2)
            if args.md_out:
                with open(args.md_out, "w", encoding="utf-8") as f:
                    f.write(etk_evidence.render_md(rep))
        except OSError as exc:
            print("E_WRITE：%s" % exc)
            return 2

    if args.json:
        print(json.dumps({"tool": "embedded-waveform-decode", "version": __version__,
                          **result}, ensure_ascii=False, indent=2, default=str))
    else:
        print(render_text(result))
    return 1 if result.get("findings") else 0


if __name__ == "__main__":
    sys.exit(main())
