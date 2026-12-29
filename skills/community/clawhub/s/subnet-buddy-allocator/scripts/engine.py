#!/usr/bin/env python3
"""云网段二分分配与碎片测算。"""

import argparse
import heapq
import ipaddress
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "云网段二分分配与碎片测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线规划辅助工具，不构成最终审计结论或部署批准。"
DEMO = {
    "block": "192.0.2.0/24",
    "reservations": ["192.0.2.64/26", "192.0.2.192/26"],
    "requests": [{"id": "缓存", "count": 25}, {"id": "批处理", "count": 100},
                 {"id": "应用", "count": 64}, {"id": "日志", "count": 32},
                 {"id": "监测", "count": 1}],
}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    value = D(token)
    return value if value else D(0)


def read_data(path):
    raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token)


def count(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("count 类型错误")
    n = decimal_token(str(value))
    if not 0 < n <= D("4294967296") or n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError("count 必须是 1 至 4294967296 的整数")
    return n.quantize(D(1), rounding=ROUND_HALF_UP)


def network(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9.]+/(?:0|[1-9][0-9]?)", value):
        try:
            return ipaddress.IPv4Network(value, strict=True)
        except ValueError:
            pass
    raise ValueError("必须提供对齐的 IPv4 CIDR")


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象字段须为 {names}")


def validate(data):
    fields(data, "block reservations requests")
    root = network(data["block"])
    if not isinstance(data["reservations"], list):
        raise ValueError("reservations 必须是数组")
    reserved = sorted(network(s) for s in data["reservations"])
    previous = None
    for net in reserved:
        if not net.subnet_of(root) or (previous and previous.overlaps(net)):
            raise ValueError("预留块越界或重叠")
        previous = net

    if not isinstance(data["requests"], list) or not data["requests"]:
        raise ValueError("requests 必须为非空数组")
    seen = set()
    jobs = []
    for row in data["requests"]:
        fields(row, "id count")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or any(not c.isprintable() for c in key) or key in seen):
            raise ValueError("请求 ID 无效或重复")
        seen.add(key)
        need = count(row["count"])
        size = D(1)
        while size < need:
            size *= D(2)
        jobs.append((size, key, need))
    return root, reserved, sorted(jobs, key=lambda job: (-job[0], job[1]))


def carve(root, reserved):
    """按地址遍历二分树，仅在子树含预留时继续分裂。"""
    remaining = iter(reserved)
    current = next(remaining, None)

    def visit(net):
        nonlocal current
        if current is None or not current.subnet_of(net):
            yield net
        elif current == net:
            current = next(remaining, None)
        else:
            for child in net.subnets():
                yield from visit(child)

    yield from visit(root)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        root, reserved, jobs = validate(data)
        # 每种容量一个最小堆，堆顶为最低网络地址。
        pools = {}

        def release(net):
            heapq.heappush(pools.setdefault(D(net.num_addresses), []), net)

        for net in carve(root, reserved):
            release(net)
        total = D(root.num_addresses)
        held = sum((D(net.num_addresses) for net in reserved), D(0))
        free = total - held
        slack = D(0)
        rows = []
        status = "OK"
        for size, key, need in jobs:
            capacity = min((s for s in pools if s >= size), default=None)
            row = dict(id=key, count=int(need), size=int(size), free_before=int(free),
                       largest_before=int(max(pools, default=D(0))), cidr=None, slack=None)
            rows.append(row)
            if capacity is None:
                status = "CRITICAL"
                row["result"] = "FRAGMENTATION" if free >= size else "INSUFFICIENT_SPACE"
                continue
            net = heapq.heappop(pools[capacity])
            if not pools[capacity]:
                del pools[capacity]
            while D(net.num_addresses) > size:
                net, upper = net.subnets()
                release(upper)
            free -= size
            slack += size - need
            row.update(result="ALLOCATED", cidr=str(net), slack=int(size - need))

        remainder = sorted(net for pool in pools.values() for net in pool)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    block=str(root), reservations=list(map(str, reserved)),
                    total=int(total), reserved=int(held), allocated=int(total - held - free),
                    slack=int(slack), free=int(free), free_blocks=list(map(str, remainder)),
                    requests=rows)


def markdown(report):
    r = report
    lines = [f"# {r['title']}", "", r["disclaimer"], "", f"策略参数：{r['policy']}",
             "", f"## {r['block']} · {r['status']}", "",
             f"总量 {r['total']}，预留 {r['reserved']}，已分配 {r['allocated']}"
             f"（含块内余量 {r['slack']}），空闲 {r['free']}。",
             "", "预留块：" + ("、".join(r["reservations"]) or "无"),
             "", "## 分配明细", "",
             "|ID|需求|块大小|分配前空闲|当时最大块|结果|网段|块内余量|",
             "|---|---:|---:|---:|---:|---|---|---:|"]
    labels = {"ALLOCATED": "已分配", "FRAGMENTATION": "碎片阻塞",
              "INSUFFICIENT_SPACE": "容量不足"}
    for item in r["requests"]:
        key = "".join(c if c.isalnum() or c == " " else f"&#{ord(c)};" for c in item["id"])
        cells = [key, item["count"], item["size"], item["free_before"], item["largest_before"],
                 labels[item["result"]], item["cidr"], item["slack"]]
        lines.append("|" + "|".join("—" if v is None else str(v) for v in cells) + "|")
    lines += ["", "## 剩余空闲块", "", "、".join(r["free_blocks"]) or "无"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在失败时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(DEMO if args.demo else read_data(args.input))
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效：{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
