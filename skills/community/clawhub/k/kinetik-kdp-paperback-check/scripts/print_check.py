"""Offline KDP paperback geometry review. Reads Poppler pdfinfo text on stdin only."""

import argparse
from collections import defaultdict
from decimal import Decimal as D
import json
import re
import sys


# Source: Amazon KDP, Set Trim Size, Bleed, and Margins, kdp.amazon.com paperback table.
# Values in paper order. None means that combination is not listed as available.
PAPER = (
    "black-white",
    "black-cream",
    "black-groundwood",
    "standard-color",
    "premium-color",
)
LIMITS = {
    **dict.fromkeys(
        (
            "5x8",
            "5.06x7.81",
            "5.25x8",
            "5.5x8.5",
            "6x9",
            "6.14x9.21",
            "6.69x9.61",
            "7x10",
            "7.44x9.69",
            "7.5x9.25",
            "8x10",
        ),
        (828, 776, 812, 600, 828),
    ),
    "8.25x6": (800, 750, 784, 600, 800),
    "8.25x8.25": (800, 750, 784, 600, 800),
    "8.5x8.5": (590, 550, 578, 600, 590),
    "8.5x11": (590, 550, 578, 600, 590),
    "8.27x11.69": (780, 730, 764, None, 590),
}
MAX_BYTES = 2 * 1024 * 1024
TOLERANCE = D("0.05")  # points, local rounding allowance, not a printer tolerance
NUM = r"-?\d{1,6}(?:\.\d{1,8})?"
BOX = re.compile(rf"({NUM})\s+({NUM})\s+({NUM})\s+({NUM})")
SIZE = re.compile(rf"({NUM})\s+x\s+({NUM})\s+pts(?:\s+\([^()]*\))?")
ROW = re.compile(
    r"(?:Page\s+(?:(\d{1,5})\s+)?)?(size|rot|MediaBox|CropBox|TrimBox|BleedBox):\s*(.*)"
)
REQUIRED = {"size", "rot", "MediaBox", "CropBox"}


class ReviewError(Exception):
    """A fixed error code, never a string read from the document."""


def number(x):
    return format(x.normalize(), "f")


def matches(a, b):
    return len(a) == len(b) and all(abs(x - y) <= TOLERANCE for x, y in zip(a, b))


def dimensions(box):
    return (box[2] - box[0], box[3] - box[1])


def spans(pages):
    """Compact page runs, never repeat document text."""
    out = []
    start = last = None
    for i in sorted(set(pages)):
        if last is not None and i > last + 1:
            out.append(str(last) if start == last else f"{start}-{last}")
            start = i
        if last is None:
            start = i
        last = i
    if last is not None:
        out.append(str(last) if start == last else f"{start}-{last}")
    return ",".join(out)


def read_info(raw):
    if len(raw) > MAX_BYTES or not raw.strip() or b"%PDF-" in raw[:1024]:
        raise ReviewError("expected_bounded_pdfinfo_text")
    # The English numeric lines and box labels are ASCII. All other metadata is discarded.
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            text = raw.decode("utf-16")
        except UnicodeError:
            raise ReviewError("unsupported_encoding") from None
    else:
        text = raw.decode("utf-8-sig", "replace")
    if "\x00" in text:
        raise ReviewError("unsupported_encoding")
    pages = defaultdict(dict)
    count = encrypted = None
    for line in text.splitlines():
        if len(line) > 16384:
            raise ReviewError("oversize_line")
        if line.startswith("Pages:"):
            value = line[6:].strip()
            if count is not None or not re.fullmatch(r"[0-9]{1,5}", value):
                raise ReviewError("ambiguous_page_count")
            count = int(value)
            if not 1 <= count <= 1000:
                raise ReviewError("page_count_outside_reader_range")
            continue
        if line.startswith("Encrypted:"):
            if encrypted is not None:
                raise ReviewError("ambiguous_encryption")
            encrypted = line.partition(":")[2].strip()
            if encrypted != "no":
                raise ReviewError("encrypted_or_unknown")
            continue
        found = ROW.fullmatch(line.strip())
        if not found:
            continue
        label, field, value = found.groups()
        index = int(label or "1")
        if not 1 <= index <= 1000 or not label and count != 1:
            raise ReviewError("missing_or_invalid_page_numbers")
        if field in pages[index]:
            raise ReviewError("duplicate_measurement")
        if field == "rot":
            if not re.fullmatch(r"-?\d{1,4}", value):
                raise ReviewError("invalid_rotation")
            pages[index][field] = int(value)
            continue
        m = (SIZE if field == "size" else BOX).fullmatch(value)
        if not m:
            raise ReviewError("unreadable_dimensions")
        values = tuple(map(D, m.groups()))
        if min(values if field == "size" else dimensions(values)) <= 0:
            raise ReviewError("invalid_box")
        pages[index][field] = values
    if count is None or encrypted != "no":
        raise ReviewError("missing_header")
    if set(pages) != set(range(1, count + 1)):
        raise ReviewError("incomplete_page_range")
    if any(not REQUIRED.issubset(row) for row in pages.values()):
        raise ReviewError("missing_size_rotation_or_box")
    return pages


def inspect(pages, trim, bleed, paper):
    trim_pt = tuple(D(v) * 72 for v in trim.split("x"))
    bleed_pt = (trim_pt[0] + 9, trim_pt[1] + 18)
    target, opposite = (bleed_pt, trim_pt) if bleed else (trim_pt, bleed_pt)
    count = len(pages)
    bound = count + count % 2
    maximum = LIMITS[trim][PAPER.index(paper)]
    minimum = 72 if paper == "standard-color" else 24
    holds = []
    if maximum is None:
        holds.append("paper_combination_unavailable")
    elif count < minimum or bound > maximum:
        holds.append("check_source_page_limits")
    bad = defaultdict(list)
    groups = defaultdict(list)
    for i, page in pages.items():
        media, crop = page["MediaBox"], page["CropBox"]
        physical = dimensions(media)
        groups[physical].append(i)
        if page["rot"] != 0:
            bad["rotation_requires_review"].append(i)
        if not matches(crop, media) or not matches(page["size"], dimensions(crop)):
            bad["crop_or_visible_box_differs"].append(i)
        if not matches(physical, target):
            # A nominal ISO A4 export differs from KDP's rounded inch label by fractions of a point.
            a4 = (
                D(210) * 72 / D("25.4") + (9 if bleed else 0),
                D(297) * 72 / D("25.4") + (18 if bleed else 0),
            )
            if trim == "8.27x11.69" and matches(physical, a4):
                reason = "metric_a4_check_rounding"
            elif matches(physical, opposite):
                reason = "matches_other_bleed_setting"
            elif matches(physical, tuple(reversed(target))):
                reason = "width_height_swapped"
            elif (
                abs(physical[0] - 2 * target[0]) <= TOLERANCE
                and abs(physical[1] - target[1]) <= TOLERANCE
            ):
                reason = "possible_two_page_spread"
            else:
                reason = "wrong_media_size"
            bad[reason].append(i)
        # A default TrimBox or BleedBox can inherit the CropBox. Report that issue once.
        trim_box = page.get("TrimBox")
        if trim_box and not (
            matches(trim_box, media)
            or matches(trim_box, crop)
            or (
                matches(dimensions(trim_box), trim_pt)
                and all(
                    trim_box[k] >= media[k] - TOLERANCE
                    and trim_box[k + 2] <= media[k + 2] + TOLERANCE
                    for k in (0, 1)
                )
            )
        ):
            bad["trim_box_requires_review"].append(i)
        bleed_box = page.get("BleedBox")
        if (
            bleed
            and bleed_box
            and not (matches(bleed_box, media) or matches(bleed_box, crop))
        ):
            bad["bleed_box_requires_review"].append(i)
    gutter = next(
        (
            size
            for upper, size in (
                (150, "0.375"),
                (300, "0.5"),
                (500, "0.625"),
                (700, "0.75"),
                (828, "0.875"),
            )
            if 24 <= bound <= upper
        ),
        None,
    )
    return {
        "decision": "hold" if holds or bad else "review_in_print_previewer",
        "scope": "US paperback interior geometry only",
        "trim_in": trim,
        "bleed": bleed,
        "paper": paper,
        "file_pages": count,
        "rounded_print_pages": bound,
        "page_limits": [minimum, maximum] if maximum is not None else None,
        "target_page_pt": [number(a) for a in target],
        "target_page_in": [number(a / 72) for a in target],
        "observed_media": [
            {"points": [number(v) for v in size], "pages": spans(ids)}
            for size, ids in sorted(
                groups.items(), key=lambda p: (-len(p[1]), min(p[1]))
            )[:8]
        ],
        "other_size_groups": max(0, len(groups) - 8),
        "minimum_margin_in": {
            "inside": gutter,
            "outer_top_bottom": "0.375" if bleed else "0.25",
        },
        "holds": holds,
        "page_flags": {reason: spans(nums) for reason, nums in sorted(bad.items())},
        "verify_visually": [
            "content margins and gutter",
            "edge artwork and opposite edges",
            "image quality and fonts",
            "page order",
            "KDP Print Previewer and proof copy",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--trim", choices=list(LIMITS), required=True)
    parser.add_argument("--bleed", choices=("yes", "no"), required=True)
    parser.add_argument("--paper", choices=PAPER, required=True)
    args = parser.parse_args()
    try:
        result = inspect(
            read_info(sys.stdin.buffer.read(MAX_BYTES + 1)),
            args.trim,
            args.bleed == "yes",
            args.paper,
        )
    except ReviewError as exc:
        print(json.dumps({"decision": "hold", "error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 1 if result["decision"] == "hold" else 0


if __name__ == "__main__":
    sys.exit(main())
