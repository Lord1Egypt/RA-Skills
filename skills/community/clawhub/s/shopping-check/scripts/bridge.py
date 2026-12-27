"""One foreground shopping request. Chrome launches a short-lived stdio relay per click."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import socket
import struct
import sys
import time
import tempfile

try:
    import fcntl
except ImportError:
    raise SystemExit("当前系统不支持本机扩展接口，可改用脱敏文字摘要和 bill.py --text")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import basket
import bill
import visual

HOST = "org.shopping_check.local"
LIMIT = 4096
DEMO = "平底锅 T26 26cm"


def require(condition):
    if not condition:
        raise ValueError("请求或摘要不符合限定条件")


def setup(args):
    require(re.fullmatch("[a-p]{32}", args.extension) and args.profile.is_dir())
    origin = "chrome-extension://" + args.extension + "/"
    folder = args.profile.resolve() / "NativeMessagingHosts"
    folder.mkdir(mode=0o700, exist_ok=True)
    runner = folder / (HOST + ".sh")
    manifest = folder / (HOST + ".json")
    command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "host",
               "--state", str(args.state.absolute()), "--expected", origin]
    spec = dict(name=HOST, description="Shopping check local relay", path=str(runner),
                type="stdio", allowed_origins=[origin])
    with runner.open("x", encoding="utf-8") as f:
        f.write('#!/bin/sh\nexec ' + shlex.join(command) + ' "$@"\n')
    runner.chmod(0o700)
    try:
        with manifest.open("x", encoding="utf-8") as f:
            json.dump(spec, f)
    except OSError:
        runner.unlink()
        raise
    print(manifest)


def frame(value):
    body = json.dumps(value, ensure_ascii=False).encode()
    require(0 < len(body) <= LIMIT)
    return struct.pack("=I", len(body)) + body


def read_frame(stream, limit=LIMIT):
    n, = struct.unpack("=I", stream.read(4))
    require(0 < n <= limit)
    body = stream.read(n)
    require(len(body) == n)
    data = json.loads(body.decode(), object_pairs_hook=basket.unique)
    require(type(data) is dict)
    return data


def endpoint(state):
    info = state.lstat()
    require(not state.is_symlink() and state.is_dir() and info.st_uid == os.getuid()
            and not info.st_mode & 0o077)
    return state / "request.sock"


def relay(args):
    reply = {"status": "offline"}
    try:
        require(args.origin == args.expected)
        data = read_frame(sys.stdin.buffer, visual.MAX_MESSAGE)
        if data.get("action") == "ocr":
            args.state.mkdir(mode=0o700, exist_ok=True)
            endpoint(args.state)
            sys.stdout.buffer.write(frame(visual.recognize(data, args.state)))
            return
        # Keep OCR data out of the socket even for malformed messages.
        require("png" not in data)
        frame(data)
        with socket.socket(socket.AF_UNIX) as conn:
            conn.settimeout(2)
            conn.connect(str(endpoint(args.state)))
            with conn.makefile("rb") as stream:
                ticket = read_frame(stream)
                if data == {"action": "probe"}:
                    reply = ticket
                elif ticket.get("token") and ticket["token"] == data.get("token"):
                    conn.sendall(frame(data))
                    reply = read_frame(stream)
                else:
                    reply = {"status": "rejected"}
    except (OSError, ValueError, struct.error, RecursionError):
        pass
    sys.stdout.buffer.write(frame(reply))


def product_target(value):
    item = value.split("/")
    if len(item) == 2 and item[0] == "京东":
        item.append(item[1])
    require(len(item) == 3)
    site, ident, sku = item
    require(site in ("京东", "淘宝", "天猫") and re.fullmatch("[1-9][0-9]{0,19}", sku))
    if site == "京东":
        require(ident == sku or re.fullmatch("product-[a-zA-Z0-9_-]{1,64}", ident))
    else:
        require(re.fullmatch("[1-9][0-9]{0,19}", ident))
    return dict(kind="candidate", site=site, id=ident, sku=sku)


def summary(data, expected):
    require(type(data) is dict)
    title = data.get("name")
    require(type(title) is str and 0 < len(title.strip()) <= 96 and
            not re.search(r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]|\d{11}|@|https?:|收货|电话|地址|订单号|手机号", title, re.I))
    if expected["kind"] == "visual":
        return visual.validate(data, expected)
    if expected["kind"] == "candidate":
        require(set(data) == set(expected) | {"name","variants","bound","label","price"})
        require(all(data[k] == v for k,v in expected.items()))
        choices = data["variants"]
        require(type(choices) is list and 1 <= len(choices) <= 6)
        for choice in choices:
            require(type(choice) is str and 0 < len(choice.strip()) <= len(choice) <= 40 and
                    not re.search(r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]|\d{11}|@|https?:|收货|电话|地址|订单号|手机号|无货|缺货|售罄|下架", choice, re.I))
        require(type(data["bound"]) is bool)
        if data["price"] is None:
            require(data["label"] is None)
        else:
            require(data["bound"] and type(data["price"]) is int and 0 < data["price"] < 10**10)
            require(data["label"] in ("京东价","价格","售价","活动价","券后价","到手价","预估到手价","会员价","88VIP价","PLUS价"))
        return data
    if expected["kind"] == "listing":
        require(set(data) == {"site", "id", "kind", "name", "price", "shipping", "stock"})
        require(all(data[k] == v for k, v in expected.items()))
        require(type(data["price"]) is int and 0 < data["price"] < 10**10)
        if data["site"] == "万翔商城":
            require(data["shipping"] == "待核" and data["stock"] in ("可配送", "有货"))
        else:
            require(data["shipping"] in ("待核", "当前地区显示免运费") and data["stock"] == "有货")
        return data
    fields = {"gross": "商品合计", "off": "商品优惠", "fee": "运费", "total": "应付合计", "extra": "加购小件"}
    require(set(data) == {"kind", "name", *fields} and data["kind"] == "demo" and title == DEMO)
    require(all(type(data[k]) is int and 0 <= data[k] < 10**10 for k in fields))
    require((data["extra"] > 0) == expected["bundle"] and data["gross"] > data["extra"])
    lines = ["模拟订单", title]
    for key, label in fields.items():
        n = data[key]
        if n or key != "extra":
            lines.append(f"{label} {n//100}.{n%100:02d}")
    bill.check(lines, DEMO)
    return lines


def result(rows, demo):
    if not demo and rows[0]["kind"] == "visual":
        return visual.result(rows[0])
    if not demo and rows[0]["kind"] == "candidate":
        require(all(row["kind"] == "candidate" for row in rows))
        return dict(status="candidates_only", unit="分", candidates=rows)
    if not demo:
        out = dict(status="listing_only", unit="分", listings=rows)
        if len(rows) == 2:
            out["display_first_minus_second"] = rows[0]["price"] - rows[1]["price"]
        return out
    out = bill.compare(rows, DEMO)
    spec = json.loads((Path(__file__).resolve().parents[1] / "references/demo.json").read_text(encoding="utf8"))
    model = basket.optimize(spec)
    for row, plan in zip(out["bills"], [model["baseline"], model["best"]]):
        if (row["gross"], row["off"], row["shipping"], row["total"], row.get("included", 0)) != (
                plan["gross"], plan["discount"], plan["postage"], plan["total"],
                sum(spec["extras"][key] for key in plan["added"])):
            raise ValueError("摘要与模拟商城规则不符，停止比较")
    return dict(status="simulation_only", name=DEMO, model=model, **out)


def request(args):
    if args.demo:
        targets = [dict(kind="demo", name=DEMO, bundle=b) for b in (False, True)]
    elif args.visual is not None:
        targets = [visual.target(bill.product_line(args.visual))]
    elif args.product:
        require(1 <= len(args.product) <= 2)
        targets = [product_target(value) for value in args.product]
        require(len(targets) == 1 or targets[0] != targets[1])
    else:
        require(1 <= len(args.listing) <= 2 and len(set(args.listing)) == len(args.listing))
        targets = []
        for item in args.listing:
            require(re.fullmatch(r"(万翔商城|新橙柿)/[0-9]{1,20}", item))
            site, ident = item.split("/")
            targets.append(dict(kind="listing", site=site, id=ident))
    require(1 <= args.timeout <= 180)
    args.state.mkdir(mode=0o700, exist_ok=True)
    path = endpoint(args.state)
    with (args.state / "lock").open("a") as lock, socket.socket(socket.AF_UNIX) as listener:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if path.is_socket():
            path.unlink()  # Only a stale socket can remain after acquiring the lock.
        listener.bind(str(path))
        try:
            listener.listen(3)
            deadline = time.monotonic() + args.timeout
            code = f"{secrets.randbelow(1000000):06d}"
            print(f"READY {code} {args.timeout}s", file=sys.stderr, flush=True)
            rows = []
            token = secrets.token_urlsafe(24)
            while len(rows) < len(targets):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError
                listener.settimeout(remaining)
                conn, _ = listener.accept()
                with conn, conn.makefile("rb") as stream:
                    conn.settimeout(min(1, remaining))
                    reply = {"status": "rejected"}
                    try:
                        expected = targets[len(rows)]
                        conn.sendall(frame(dict(status="ready", code=code, token=token, target=expected)))
                        if not stream.peek(1):  # Probe or stale ticket, no summary sent.
                            continue
                        data = read_frame(stream)
                        require(time.monotonic() < deadline)
                        if set(data) == {"token", "data"} and data["token"] == token:
                            row = summary(data["data"], expected)
                            output = result(rows + [row], args.demo)
                            require(time.monotonic() < deadline)
                            rows.append(row)
                            token = secrets.token_urlsafe(24)
                            reply = dict(status="accepted", more=len(rows) < len(targets))
                    except (OSError, ValueError, struct.error, RecursionError):
                        pass
                    try:
                        conn.sendall(frame(reply))
                    except OSError:
                        pass
            print(json.dumps(output, ensure_ascii=False))
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True)
    for name, action in (("setup", setup), ("host", relay), ("request", request)):
        sub = commands.add_parser(name)
        sub.set_defaults(run=action)
        sub.add_argument("--state", type=Path, default=Path(tempfile.gettempdir()) / f"shopping-check-{os.getuid()}")
        if name == "setup":
            sub.add_argument("--profile", type=Path, required=True, help="Dedicated Chrome user data directory")
            sub.add_argument("--extension", required=True)
        elif name == "host":
            sub.add_argument("--expected", required=True)
            sub.add_argument("origin")
        else:
            options = sub.add_mutually_exclusive_group(required=True)
            options.add_argument("--demo", action="store_true", help="26cm single, then bundle")
            options.add_argument("--visual", help="接收经人工核对的截图摘要，指定完整商品行")
            options.add_argument("--product", action="append", help="京东/SKU 或 平台/页面标识/SKU，可指定两次，仅收集线索")
            options.add_argument("--listing", action="append", help="商城/商品编号，可指定两次")
            sub.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args()
    try:
        args.run(args)
    except (TimeoutError, socket.timeout):
        parser.error("请求已过期，没有输出商品或账单")
    except BlockingIOError:
        parser.error("已有请求在等待")
    except (OSError, ValueError) as error:
        parser.error(str(error))
