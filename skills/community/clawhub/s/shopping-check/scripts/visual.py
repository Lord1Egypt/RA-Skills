"""Recognize a user-selected crop locally. Never forward the bitmap or OCR transcript."""
import base64
import json
import re
import struct
import subprocess
import unicodedata
from pathlib import Path

import bill

MAX_MESSAGE = 3 * 1024 * 1024
DETAIL = re.compile(r"(京东价|价格|售价|会员价|券后价|预估到手价|88VIP价|PLUS价):?¥?([0-9]{1,8})(?:\.([0-9]{1,2}))?元?")


def ensure(ok):
    if not ok:
        raise ValueError("请核实商品行、金额和图片格式")


def target(name):
    ensure(type(name) is str and name == bill.product_line(name) and 1 <= len(name) <= 80)
    # Retain the broader privacy check independently of product identity.
    screening = unicodedata.normalize("NFKC", name)
    ensure(len(screening) <= 80 and not re.search(
        r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]|\d{11}|@|https?:|收货|电话|地址|订单号|手机号", screening, re.I))
    return dict(kind="visual", name=name)


def parse(lines, name):
    target(name)
    ensure(3 <= len(lines) <= 30 and bill.product_line(lines[1]) == name)
    ensure(not any(re.search(r"\d\s+\d", s) for s in lines[2:]))
    header = bill.clean(lines[0])
    if header in ("商品详情", "模拟商品"):
        m = DETAIL.fullmatch(bill.clean(lines[2]))
        ensure(len(lines) == 3 and m)
        amount = int(m[2]) * 100 + int((m[3] or "").ljust(2, "0"))
        ensure(amount > 0)
        return dict(type="detail", simulated=header == "模拟商品", label=m[1], price=amount)
    checked = bill.check(lines, name)
    checked.pop("status")
    ensure(checked["gross"] > checked.get("included", 0))
    return dict(type="bill", **checked)


def validate(data, expected):
    ensure(type(data) is dict and set(data) == {"name","kind","records"} and
           all(data.get(k) == v for k,v in expected.items()))
    records = data["records"]
    ensure(type(records) is list and 1 <= len(records) <= 2)
    for record in records:
        ensure(type(record) is dict and type(record.get("simulated")) is bool)
        simulated = record["simulated"]
        ensure(record.get("type") in ("bill","detail") and record["type"] == records[0]["type"]
               and simulated == records[0]["simulated"])
        if record["type"] == "detail":
            ensure(set(record) == {"type","simulated","label","price"} and type(record["price"]) is int
                   and 0 < record["price"] < 10**10 and type(record["label"]) is str
                   and record["label"] in ("京东价","价格","售价","会员价","券后价","预估到手价","88VIP价","PLUS价"))
        else:
            ensure(record["type"] == "bill")
            fields = {k:v for k,v in record.items() if k not in ("type", "simulated")}
            bill.audit(fields)
            ensure(fields["gross"] > fields.get("included", 0))
    return data


def result(data):
    records = data["records"]
    detail = records[0]["type"] == "detail"
    out = dict(status="ocr_detail_only" if detail else "ocr_consistent_only", unit="分",
               name=data["name"], records=records)
    if len(records) == 2 and not detail:
        out.update(bill.difference(*records))
    return out


def recognize(data, state):
    try:
        ensure(set(data) == {"action","name","png"} and type(data["png"]) is str)
        target(data["name"])
        png = base64.b64decode(data["png"], validate=True)
        ensure(len(png) >= 24 and png[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
        w, h = struct.unpack(">II", png[16:24])
        ensure(0 < w <= 2400 and 0 < h <= 3000 and w*h <= 4000000)
        cmd = ["/usr/bin/swift", "-module-cache-path", str(state/"swift-cache"),
               str(Path(__file__).with_name("read.swift")), "-"]
        response = subprocess.run(cmd, input=png, capture_output=True, timeout=120, check=True)
        rows = bill.by_row(json.loads(response.stdout), separator=" ")
        return dict(status="review", record=parse(rows, data["name"]))
    except (subprocess.SubprocessError, OSError):
        return dict(status="unavailable")
    except bill.BillError as exc:
        return dict(status="unreadable", reason=str(exc))
    except (ValueError, TypeError, KeyError, IndexError):
        return dict(status="unreadable")
