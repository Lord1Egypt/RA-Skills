#!/usr/bin/env python3
"""显卡线程块驻留率核算，按单个计算单元独立估算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "显卡线程块驻留率核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不代表实测性能或最终审计结论。"
DEVICE = ("warp_width", "register_quantum", "shared_quantum_bytes",
          "max_blocks", "max_warps", "max_registers", "max_shared_bytes")
BLOCK = ("threads_per_block", "registers_per_thread", "shared_bytes")
OPTIONAL_ZERO = {"registers_per_thread", "shared_bytes", "max_registers", "max_shared_bytes"}
LABELS = {"blocks": "块数", "warps": "线程束", "registers": "寄存器", "shared": "共享内存"}


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def numeric_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,32}(?:\.0{1,32})?", token):
        raise ValueError("仅接受普通十进制整数，整数和小数部分各至多 32 位")
    # 已校验小数部分全为零，直接去除，避免零在二次校验时显示为 0E-7。
    return D(token.partition(".")[0])


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
                      parse_float=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


def require_fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象字段应为 " + ", ".join(keys))


def count(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为整数")
    n = numeric_token(str(value))
    if n < 0 or (not n and key not in OPTIONAL_ZERO):
        raise ValueError(f"{key} 超出允许范围")
    return n.to_integral_exact(rounding=ROUND_HALF_UP) if n else D(0)


def ceil_units(amount, quantum):
    return (amount + quantum - D(1)) // quantum


def evaluate(row, device):
    threads, registers, shared = (count(row[k], k) for k in BLOCK)
    warps = ceil_units(threads, device["warp_width"])
    rq, sq = device["register_quantum"], device["shared_quantum_bytes"]
    allocated = {
        "warps": warps,
        "registers": ceil_units(threads * registers, rq) * rq,
        "shared": ceil_units(shared, sq) * sq,
    }
    limits = {"blocks": device["max_blocks"], "warps": device["max_warps"] // warps}
    for resource, ceiling in (("registers", "max_registers"), ("shared", "max_shared_bytes")):
        if allocated[resource]:
            limits[resource] = device[ceiling] // allocated[resource]

    resident = min(limits.values())
    result = dict(id=row["id"], allocated={k: int(v) for k, v in allocated.items()},
                  limits={k: int(v) for k, v in limits.items()},
                  bottlenecks=[k for k, v in limits.items() if v == resident],
                  resident_blocks=int(resident), active_warps=None, active_warp_fraction=None,
                  status="OK" if resident else "CRITICAL")
    if resident:
        active = resident * warps
        fraction = (active / device["max_warps"]).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        result.update(active_warps=int(active), active_warp_fraction=format(fraction, "f"))
    return result


def calculate(data):
    require_fields(data, ("device", "blocks"))
    require_fields(data["device"], DEVICE)
    if not isinstance(data["blocks"], list) or not data["blocks"]:
        raise ValueError("blocks 必须为非空数组")
    with localcontext() as ctx:
        # 两个 32 位整数相乘及对齐均可精确表示，另留足比例舍入位。
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        device = {k: count(data["device"][k], k) for k in DEVICE}
        results = []
        seen = set()
        for row in data["blocks"]:
            require_fields(row, ("id", *BLOCK))
            name = row["id"]
            if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
                raise ValueError("块标识 id 无效")
            if name in seen:
                raise ValueError("块标识 id 重复")
            seen.add(name)
            results.append(evaluate(row, device))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    device={k: int(v) for k, v in device.items()}, results=results)


def build_demo_data():
    return dict(device=dict(warp_width=32, register_quantum=256, shared_quantum_bytes=256,
                            max_blocks=16, max_warps=64, max_registers=65536, max_shared_bytes=49152),
                blocks=[dict(id="均衡", threads_per_block=256, registers_per_thread=32, shared_bytes=6144),
                        dict(id="尾束", threads_per_block=129, registers_per_thread=33, shared_bytes=0),
                        dict(id="超限", threads_per_block=128, registers_per_thread=24, shared_bytes=49153)])


def render_markdown(report):
    d = report["device"]
    lines = [f"# {TITLE}", "", f"设备参数均为{report['policy']}。{report['disclaimer']}", "",
             f"线程束宽度 {d['warp_width']}，寄存器粒度 {d['register_quantum']}，"
             f"共享内存粒度 {d['shared_quantum_bytes']} 字节。",
             f"单元上限为 {d['max_blocks']} 块、{d['max_warps']} 束、"
             f"{d['max_registers']} 个寄存器和 {d['max_shared_bytes']} 字节共享内存。", "",
             "|方案|每块束数|每块寄存器|每块共享字节|各项可驻留块数|驻留块|活跃束|活跃束占比|瓶颈|状态|",
             "|---|---:|---:|---:|---|---:|---:|---:|---|---|"]
    for row in report["results"]:
        a = row["allocated"]
        limits = "、".join(f"{LABELS[k]} {v}" for k, v in row["limits"].items())
        tied = "、".join(LABELS[k] for k in row["bottlenecks"])
        status = "OK" if row["status"] == "OK" else "CRITICAL 单块无法驻留"
        lines.append(f"|{row['id']}|{a['warps']}|{a['registers']}|{a['shared']}|{limits}|"
                     f"{row['resident_blocks']}|{row['active_warps'] or '—'}|"
                     f"{row['active_warp_fraction'] or '—'}|{tied}|{status}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="单块无法驻留时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_json(args.input))
    except OSError:
        print("[ERROR] 无法读取输入文件", file=sys.stderr)
        return 1
    except (ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
