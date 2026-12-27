"""Check local, redacted one-order summaries. Never upload images or echo OCR text."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata


def by_row(blocks, separator=""):
    pieces = []
    for block in blocks:
        (x, y), (_, height) = block["box"]
        pieces.append((y + height / 2, height, x, block["text"]))
    rows = []
    for piece in sorted(pieces, reverse=True):
        cy, h, _, _ = piece
        if not rows or abs(rows[-1][0][0] - cy) > .45 * min(h, rows[-1][0][1]):
            rows.append([])
        rows[-1].append(piece)
    return [separator.join(v[3] for v in sorted(line, key=lambda p: p[2])) for line in rows]


def clean(s):
    return "".join(unicodedata.normalize("NFKC", s).split()).replace("−", "-")


_ASCII_WIDTH = {n: n - 0xFEE0 for n in range(0xFF01, 0xFF5F)}


def product_line(s):
    # Width and spacing may vary. Compatibility folding loses distinctions
    # such as 10² vs 102, and a missing word boundary can change a model code.
    return " ".join(unicodedata.normalize("NFC", s.translate(_ASCII_WIDTH)).split())


LABELS = {"商品合计": "gross", "商品总额": "gross", "商品优惠": "off", "优惠合计": "off",
          "运费": "shipping", "应付合计": "total", "应付总额": "total", "加购小件": "included",
          "运费券": "shipping_off", "运费抵扣": "shipping_off", "会员开通费": "membership_fee"}
# Names are kept so a membership discount cannot silently become a second coupon.
PARTS = ("店铺满减", "跨店满减", "平台券", "店铺券", "会员优惠", "88VIP优惠", "PLUS优惠")
MEMBERS = {"会员优惠", "88VIP优惠", "PLUS优惠"}
HEADERS = {"模拟订单", "确认订单", "订单结算", "确认下单", "填写订单"}
NAMES = set(LABELS) | set(PARTS)
VALUE = r"(-?)¥?([0-9]{1,8})(?:\.([0-9]{1,2}))?元?"
MONEY = re.compile("(" + "|".join(sorted(NAMES)) + r"):?" + VALUE)


class BillError(ValueError):
    """Static messages safe to display. Never put OCR or user input here."""


def pairs(rows):
    """Join an isolated known label only to the immediately following amount."""
    pending = None
    for raw in rows:
        if re.search(r"\d\s+\d", raw):
            raise BillError("金额中有分隔数字")
        line = clean(raw)
        if pending is not None:
            if not re.fullmatch(VALUE, line):
                raise BillError("金额与费用名称无法一一配对")
            line = pending + line
            pending = None
        elif line.removesuffix(":") in NAMES:
            pending = line
            continue
        m = MONEY.fullmatch(line)
        if not m:
            raise BillError("含未识别行或金额，需核对费用及版式")
        label = m[1]
        key = LABELS.get(label, label)
        if m[2] and key not in PARTS and key not in ("off", "shipping_off"):
            raise BillError("费用正负号与标签不匹配")
        yield key, int(m[3]) * 100 + int((m[4] or "").ljust(2, "0"))
    if pending is not None:
        raise BillError("缺少对应金额")


def audit(fields):
    """Recheck the same money rules at both the OCR and receiving boundaries."""
    required = {"gross","off","shipping","total"}
    if not required <= fields.keys() or not fields.keys() <= set(LABELS.values()) | {"discounts","off_source"}:
        raise BillError("需明确商品合计、优惠、运费、应付，不能省略费用")
    money = [v for k,v in fields.items() if k not in ("discounts","off_source")]
    if "discounts" in fields or "off_source" in fields:
        parts = fields.get("discounts")
        if (type(parts) is not dict or not parts or not parts.keys() <= set(PARTS)
                or fields.get("off_source") not in ("itemized", "matched")):
            raise BillError("优惠明细格式异常")
        if len(MEMBERS.intersection(parts)) > 1:
            raise BillError("多项会员优惠可能重叠")
        money.extend(parts.values())
    if not all(type(n) is int and 0 <= n < 10**10 for n in money):
        raise BillError("金额必须是整数分且在范围内")
    if "discounts" in fields and sum(fields["discounts"].values()) != fields["off"]:
        raise BillError("优惠明细与合计不符，不能重复扣减或补差")
    if fields.get("shipping_off", 0) > fields["shipping"]:
        raise BillError("运费抵扣超过运费")
    if (fields["off"] > fields["gross"] or fields.get("included", 0) > fields["gross"]
            or sum(components(fields).values()) != fields["total"]):
        raise BillError("金额不平，检查漏项或重复计入加购")


def components(row):
    return dict(gross=row["gross"], discount=-row["off"],
                net_shipping=row["shipping"] - row.get("shipping_off", 0),
                membership_fee=row.get("membership_fee", 0))


def difference(a, b):
    if a["simulated"] != b["simulated"]:
        raise BillError("模拟与实际摘要不能比较")
    before, after = components(a), components(b)
    return dict(first_minus_second=a["total"] - b["total"],
                second_cost_changes={k: after[k] - before[k] for k in before})


def check(lines, target):
    rows = [s for s in lines if s.strip()]
    if len(rows) < 2 or clean(rows[0]) not in HEADERS:
        raise BillError("未识别结算摘要，详情价或预估价不能代替应付")
    if not product_line(target) or product_line(rows[1]) != product_line(target):
        raise BillError("商品行与目标不一致，需核对型号、规格和件数")
    fields, parts = {}, {}
    for key, amount in pairs(rows[2:]):
        group = parts if key in PARTS else fields
        if key in group:
            raise BillError("金额字段重复，不能跨订单拼接")
        group[key] = amount
    if parts:
        fields["discounts"] = parts
        fields["off_source"] = "matched" if "off" in fields else "itemized"
        fields.setdefault("off", sum(parts.values()))
    audit(fields)
    return dict(status="consistent_only", simulated=clean(rows[0]) == "模拟订单", **fields)


def ocr(paths):
    if sys.platform != "darwin":
        raise ValueError("本地识图需要 macOS Vision，可改用 --text")
    files = [Path(p).resolve(strict=True) for p in paths]
    if any(not f.is_file() or f.suffix.lower() not in {".png", ".jpg", ".jpeg"} for f in files):
        raise ValueError("仅接受本地 PNG 或 JPEG 文件")
    if not shutil.which("swift") or not Path(__file__).with_name("read.swift").is_file():
        raise ValueError("本地 OCR 需要 Swift 和 read.swift，可改用 --text 输入脱敏文字摘要")
    with tempfile.TemporaryDirectory() as cache:
        result = subprocess.run(["swift", "-module-cache-path", cache,
                                 str(Path(__file__).with_name("read.swift")), *map(str, files)],
                                text=True, stdout=subprocess.PIPE, timeout=120, check=True)
    outputs = result.stdout.splitlines()
    if len(outputs) != len(paths):
        raise ValueError("OCR 结果数量异常")
    return [by_row(json.loads(row), separator=" ") for row in outputs]


def compare(summaries, target):
    bills = [check(lines, target) for lines in summaries]
    out = dict(unit="分", bills=bills)
    if len(bills) == 2:
        out.update(difference(*bills))
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", required=True, help="预期的完整商品行")
    p.add_argument("--text", action="store_true", help="UTF-8 摘要文件，- 为标准输入")
    p.add_argument("files", nargs="+")
    args = p.parse_args()
    if len(args.files) > 2 or args.files.count("-") > 1:
        p.error("接受一或两份摘要")
    try:
        if args.text:
            summaries = [(sys.stdin.read() if f == "-" else Path(f).read_text(encoding="utf-8")).splitlines()
                         for f in args.files]
        else:
            summaries = ocr(args.files)
        print(json.dumps(compare(summaries, args.target), ensure_ascii=False, indent=2))
    except subprocess.SubprocessError:
        p.error("本地 OCR 未完成，可改用脱敏文字摘要")
    except (ValueError, OSError) as e:
        p.error(str(e))
