# -*- coding: utf-8 -*-
"""波形判读回归：用合成波形验证 UART/I2C/SPI 解码与判据。

合成波形由测试代码按协议时序生成，不依赖外部样本；真实导出样本到位后
应另加一组「真实波形」用例（当前没有，不冒充）。
"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import waveform as wf  # noqa: E402


def uart_signal(value, baud, stop=1):
    period = 1.0 / baud
    sig = wf.Signal("TX", [(0.0, 1)])
    bits = [0] + [(value >> i) & 1 for i in range(8)] + [stop, 1]
    t = period
    for b in bits:
        sig.add(t, b)
        t += period
    return sig


def i2c_signals(addr=0x50, data=(0x00,), ack_data=0, ack_addr=0):
    scl = wf.Signal("SCL", [(0.0, 1)])
    sda = wf.Signal("SDA", [(0.0, 1)])
    t = 1.0
    sda.add(t, 0)                     # START
    bits = []
    a = (addr << 1) | 0
    bits += [(a >> i) & 1 for i in range(7, -1, -1)]
    bits.append(ack_addr)
    for d in data:
        bits += [(d >> i) & 1 for i in range(7, -1, -1)]
        bits.append(ack_data)
    for b in bits:
        t += 1
        scl.add(t, 0)
        t += 1
        sda.add(t, b)
        t += 1
        scl.add(t, 1)
    t += 1
    scl.add(t, 0)
    t += 1
    sda.add(t, 0)
    t += 1
    scl.add(t, 1)
    t += 1
    sda.add(t, 1)                     # STOP
    return scl, sda


def spi_signals(value, cpol=0, cpha=0, cs_asserted=True):
    sck = wf.Signal("SCK", [(0.0, cpol)])
    mosi = wf.Signal("MOSI", [(0.0, 0)])
    cs = wf.Signal("CS", [(0.0, 1)])
    t = 1.0
    if cs_asserted:
        cs.add(t, 0)
    for i in range(7, -1, -1):
        b = (value >> i) & 1
        t += 1
        mosi.add(t, b)
        t += 1
        sck.add(t, 1)          # CPOL=0/CPHA=0：上升沿采样
        t += 1
        sck.add(t, 0)
    if cs_asserted:
        cs.add(t + 1, 1)
    return sck, mosi, cs


def test_uart_decodes_byte():
    sig = uart_signal(0x41, 115200)
    r = wf.decode_uart(sig, 115200)
    assert len(r["frames"]) == 1
    assert r["frames"][0]["value"] == 0x41
    assert not r["findings"], r["findings"]


def test_uart_detects_baud_mismatch():
    sig = uart_signal(0x41, 115200)
    r = wf.decode_uart(sig, 96000)
    assert any(f[0] == "UART-BAUD-001" for f in r["findings"])


def test_uart_detects_framing_error():
    sig = uart_signal(0x41, 115200, stop=0)
    r = wf.decode_uart(sig, 115200)
    assert any(f[0] == "UART-FRAME-001" for f in r["findings"])


def test_i2c_decodes_address_and_data():
    scl, sda = i2c_signals(0x50, (0x00, 0x10))
    r = wf.decode_i2c(scl, sda)
    addrs = [f for f in r["frames"] if f["kind"] == "address"]
    data = [f for f in r["frames"] if f["kind"] == "data"]
    assert addrs and addrs[0]["addr"] == 0x50 and addrs[0]["rw"] == "W"
    assert [d["value"] for d in data] == [0x00, 0x10]
    assert all(f["ack"] for f in r["frames"])


def test_i2c_detects_nack():
    scl, sda = i2c_signals(0x50, (0x00,), ack_addr=1, ack_data=1)
    r = wf.decode_i2c(scl, sda)
    assert any(f[0] == "I2C-NACK-001" for f in r["findings"])


def test_spi_decodes_mosi():
    sck, mosi, cs = spi_signals(0xA5)
    r = wf.decode_spi(sck, mosi=mosi, cs=cs, cpol=0, cpha=0)
    assert [f["mosi"] for f in r["frames"]] == [0xA5]


def test_spi_detects_cs_not_asserted():
    sck, mosi, cs = spi_signals(0xA5, cs_asserted=False)
    r = wf.decode_spi(sck, mosi=mosi, cs=cs, cpol=0, cpha=0)
    assert any(f[0] == "SPI-CS-001" for f in r["findings"])


def test_parse_vcd_and_csv():
    vcd = """$timescale 1us $end
$var wire 1 ! D0 $end
$enddefinitions $end
#0
0!
#10
1!
#20
0!
"""
    ts, sigs = wf.parse_vcd(vcd)
    assert ts == 1e-6
    assert sigs["D0"].at(15e-6) == 1
    assert sigs["D0"].at(25e-6) == 0

    csv = "time,D0\n0,0\n10us,1\n20us,0\n"
    sigs2 = wf.parse_csv(csv)
    assert sigs2["D0"].at(15e-6) == 1


def test_vcd_scope_duplicate_signal_names():
    """真实 testbench 常见：tb.tx 与 dut.tx 同名。裸名歧义时必须报错，不能混用。"""
    vcd = """$timescale 1ns $end
$scope module tb $end
$var wire 1 ! tx $end
$scope module dut $end
$var wire 1 " tx $end
$upscope $end
$upscope $end
$enddefinitions $end
#0
0!
1"
#10
1!
0"
"""
    ts, sigs = wf.parse_vcd(vcd)
    assert "tb.tx" in sigs and "tb.dut.tx" in sigs
    assert "tx" not in sigs, "重名时不能给裸名别名"
    with pytest.raises(wf.WaveError):
        wf.resolve_signal(sigs, "tx")
    assert wf.resolve_signal(sigs, "tb.tx").at(5e-9) == 0
    assert wf.resolve_signal(sigs, "tb.dut.tx").at(5e-9) == 1


def test_i2c_same_time_scl_sda_fall_is_not_start():
    """零延迟 RTL：SCL 与 SDA 同刻变化时，不能把 SCL 下降当成 START。"""
    scl = wf.Signal("SCL", [(0.0, 1), (10.0, 0), (20.0, 1), (30.0, 0), (40.0, 1)])
    sda = wf.Signal("SDA", [(0.0, 1), (10.0, 0), (20.0, 1), (30.0, 0), (40.0, 1)])
    r = wf.decode_i2c(scl, sda)
    assert not r["frames"], r["frames"]
    assert not any(f[0] == "I2C-NACK-001" for f in r["findings"])


def test_cli_json_and_exit_code(tmp_path):
    sig = uart_signal(0x41, 115200)
    # 导出成 CSV 交给 CLI
    lines = ["time,D0"]
    for t, v in sig.transitions():
        lines.append("%.9f,%d" % (t, v))
    p = tmp_path / "u.csv"
    p.write_text("\n".join(lines), encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, os.path.join(SCRIPTS, "waveform.py"), "uart", str(p),
           "--channel", "D0", "--baud", "115200", "--json"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    d = json.loads(r.stdout)
    assert d["protocol"] == "uart"
    assert d["frames"][0]["value"] == 0x41


def test_parse_sr_synthetic(tmp_path):
    """.sr：zip + metadata + logic-1-* 原始采样；probe1=bit0。"""
    import zipfile
    p = tmp_path / "tiny.sr"
    md = ("[device 1]\n"
          "samplerate=1 MHz\n"
          "total probes=2\n"
          "probe1=SCL\n"
          "probe2=SDA\n"
          "unitsize=1\n")
    # SCL 恒高；SDA 前 2 个采样高，之后低
    data = bytes([0b11, 0b11, 0b01, 0b01, 0b01])
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("metadata", md)
        z.writestr("logic-1-1", data)
    ts, sigs = wf.parse_sr(str(p))
    assert ts == 1e6
    assert set(sigs) == {"SCL", "SDA"}
    assert sigs["SCL"].at(1e-6) == 1
    assert sigs["SDA"].at(1e-6) == 1
    assert sigs["SDA"].at(3e-6) == 0


def _write_sr(tmp_path, md, data, name="x.sr"):
    import zipfile
    p = tmp_path / name
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("metadata", md)
        z.writestr("logic-1-1", data)
    return str(p)


def test_parse_sr_rejects_bad_unitsize(tmp_path):
    p = _write_sr(tmp_path,
                  "[device 1]\nsamplerate=1 MHz\ntotal probes=1\nprobe1=SDA\nunitsize=0\n",
                  b"\x00")
    with pytest.raises(wf.WaveError):
        wf.parse_sr(p)


def test_parse_sr_rejects_bad_samplerate(tmp_path):
    p = _write_sr(tmp_path,
                  "[device 1]\nsamplerate=0\ntotal probes=1\nprobe1=SDA\nunitsize=1\n",
                  b"\x00")
    with pytest.raises(wf.WaveError):
        wf.parse_sr(p)


def test_parse_sr_sparse_probe_names(tmp_path):
    """probe1/probe3 不连续时也要按 bit 0 / bit 2 解析。"""
    md = ("[device 1]\nsamplerate=1 MHz\ntotal probes=3\n"
          "probe1=SDA\nprobe2=2\nprobe3=SCL\nunitsize=1\n")
    data = bytes([0b00000101, 0b00000001])  # SDA=1,SCL=1 -> SDA=1,SCL=0
    ts, sigs = wf.parse_sr(_write_sr(tmp_path, md, data))
    assert set(sigs) == {"SDA", "SCL"}
    assert sigs["SCL"].at(1.5e-6) == 0
    assert sigs["SDA"].at(1.5e-6) == 1


def test_parse_sr_streams_across_chunk_boundary(tmp_path):
    """数据超过 1 MiB 分块时，跨块边沿不能丢。"""
    md = "[device 1]\nsamplerate=1 MHz\ntotal probes=1\nprobe1=SDA\nunitsize=1\n"
    data = b"\x01" * 1_060_000 + b"\x00" * 40_000
    ts, sigs = wf.parse_sr(_write_sr(tmp_path, md, data))
    assert ts == 1e6
    assert sigs["SDA"].at(1.0) == 1
    assert sigs["SDA"].at(1.08) == 0


def test_parse_sr_bad_zip_is_waveerror(tmp_path):
    p = tmp_path / "bad.sr"
    p.write_bytes(b"not a zip file")
    with pytest.raises(wf.WaveError):
        wf.parse_sr(str(p))


def test_load_wave_streams_vcd_and_csv(tmp_path):
    """VCD/CSV 走行迭代器，不再整文件读入。"""
    vcd = tmp_path / "s.vcd"
    vcd.write_text(
        "$timescale 1ns $end\n"
        "$scope module m $end\n"
        "$var wire 1 ! tx $end\n"
        "$enddefinitions $end\n"
        "#0\n1!\n#10\n0!\n", encoding="utf-8")
    ts, sigs = wf.load_wave(str(vcd))
    assert ts == 1e-9
    assert sigs["tx"].at(5e-9) == 1
    assert sigs["tx"].at(15e-9) == 0

    csv = tmp_path / "s.csv"
    csv.write_text("t,tx\n0,0\n10n,1\n", encoding="utf-8")
    _, sigs2 = wf.load_wave(str(csv))
    assert sigs2["tx"].at(5e-9) == 0
    assert sigs2["tx"].at(15e-9) == 1


def test_parse_sr_logic_member_numeric_order(tmp_path):
    """logic-1-10 必须排在 logic-1-2 之后（按数字而不是字符串）。"""
    import zipfile
    md = "[device 1]\nsamplerate=1 MHz\ntotal probes=1\nprobe1=SDA\nunitsize=1\n"
    p = tmp_path / "order.sr"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("metadata", md)
        for i in range(1, 12):
            z.writestr("logic-1-%d" % i, bytes([1 if i == 11 else 0]))
    ts, sigs = wf.parse_sr(str(p))
    assert sigs["SDA"].at(9.5e-6) == 0
    assert sigs["SDA"].at(10.5e-6) == 1


def test_parse_sr_numpy_fast_matches_fallback(tmp_path, monkeypatch):
    md = "[device 1]\nsamplerate=1 MHz\ntotal probes=2\nprobe1=SDA\nprobe2=SCL\nunitsize=1\n"
    data = bytes([0b01, 0b11, 0b10, 0b00, 0b01, 0b01, 0b11])
    p = _write_sr(tmp_path, md, data)
    ts1, fast = wf.parse_sr(p)
    monkeypatch.setattr(wf, "_np", None)
    ts2, slow = wf.parse_sr(p)
    assert ts1 == ts2
    for name in fast:
        assert fast[name].transitions() == slow[name].transitions(), name


def test_parse_sr_max_samples_caps(tmp_path):
    md = "[device 1]\nsamplerate=1 MHz\ntotal probes=1\nprobe1=SDA\nunitsize=1\n"
    data = bytes([0, 1, 1, 0, 0, 1])
    ts, sigs = wf.parse_sr(_write_sr(tmp_path, md, data), max_samples=3)
    assert all(t < 3e-6 for t, v in sigs["SDA"].transitions())
