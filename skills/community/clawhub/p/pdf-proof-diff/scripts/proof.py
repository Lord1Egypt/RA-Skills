# SPDX-License-Identifier: MIT-0
"""Compare aligned, trusted print proofs locally. Emit a single JSON decision."""
import argparse
import json
import math
import re
import sys
from contextlib import ExitStack, closing
from pathlib import Path

LIMIT = 64 * 1024 * 1024
SCALE = 2


class Stop(Exception):
    def __init__(self, reason, **details):
        self.result = dict(decision="incomplete", reason=reason, **details)


def arguments():
    class Parser(argparse.ArgumentParser):
        def error(self, message):
            raise Stop("usage")

    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--allow", required=True, action="append",
                        help="One-based PDF pages, e.g. 2,5")
    args = parser.parse_args()
    if len(args.allow) != 1:
        raise Stop("invalid_allow")
    scope = args.allow[0]
    if not re.fullmatch(r"[1-9][0-9]{0,3}(,[1-9][0-9]{0,3}){0,999}", scope):
        raise Stop("invalid_allow")
    return args.before, args.after, sorted(set(map(int, scope.split(","))))


def snapshot(path, side):
    try:
        if not path.is_file():
            raise Stop("unreadable", side=side)
        with path.open("rb") as source:
            data = source.read(LIMIT + 1)
    except OSError:
        raise Stop("unreadable", side=side)
    if len(data) > LIMIT:
        raise Stop("file_limit", side=side)
    if not data.startswith(b"%PDF-") or not data.rstrip().endswith(b"%%EOF"):
        raise Stop("unsupported_input", side=side)
    return data


def geometry(page, number):
    fields = dict(size=page.get_size(), rotation=page.get_rotation(),
                  visible=page.get_bbox(), media=page.get_mediabox(),
                  crop=page.get_cropbox(), trim=page.get_trimbox(),
                  bleed=page.get_bleedbox(), art=page.get_artbox())
    for key in ("visible", "media", "crop", "trim", "bleed", "art"):
        box = fields[key]
        if (not box or not all(math.isfinite(x) and abs(x) <= 100000 for x in box)
                or not 0 < box[2] - box[0] <= 3600
                or not 0 < box[3] - box[1] <= 3600):
            raise Stop("unsafe_geometry", page=number)
    w, h = fields["size"]
    if not (1 <= w <= 3600 and 1 <= h <= 3600):
        raise Stop("unsafe_geometry", page=number)
    if math.ceil(w * SCALE) * math.ceil(h * SCALE) > 12_000_000:
        raise Stop("pixel_limit", page=number)
    return fields


def raster(page, width, height):
    with closing(page.render(scale=SCALE, draw_annots=True,
                             limit_image_cache=True)) as bitmap:
        if (bitmap.width, bitmap.height, bitmap.stride, bitmap.n_channels) != (
                width, height, width * 3, 3):
            raise ValueError()
        pixels = bytes(bitmap.buffer)
        if len(pixels) != width * height * 3:
            raise ValueError()
        return pixels


def bounds(a, b, width):
    """Find the smallest enclosing rectangle, skipping equal rows and known interior."""
    stride = width * 3
    left, top, right, bottom = width, None, 0, 0
    for start in range(0, len(a), stride):
        row = a[start:start + stride]
        other = b[start:start + stride]
        if row == other:
            continue
        if top is None:
            top = start // stride
        bottom = start // stride + 1
        if row[:left * 3] != other[:left * 3]:
            left = next(i for i in range(left)
                        if row[3*i:3*i+3] != other[3*i:3*i+3])
        if row[right * 3:] != other[right * 3:]:
            right = 1 + next(i for i in range(width - 1, right - 1, -1)
                             if row[3*i:3*i+3] != other[3*i:3*i+3])
    return [left, top, right, bottom]


def compare():
    before, after, allowed = arguments()
    try:
        import pypdfium2 as pdf
        version = str(pdf.PYPDFIUM_INFO)
    except Exception:
        raise Stop("renderer_unavailable")
    if version != "5.15.2":
        raise Stop("renderer_version")

    with ExitStack() as stack:
        docs = []
        for path, side in ((before, "before"), (after, "after")):
            data = snapshot(path, side)
            try:
                doc = stack.enter_context(closing(pdf.PdfDocument(data)))
                forms = doc.get_formtype()
            except Exception:
                raise Stop("open_failed", side=side)
            if forms:
                raise Stop("interactive_form", side=side)
            docs.append(doc)
        old, new = docs
        count = len(old)
        if count != len(new):
            raise Stop("page_count", before=count, after=len(new))
        if not 1 <= count <= 1000:
            raise Stop("page_limit")
        if allowed[-1] > count:
            raise Stop("allow_out_of_range", pages=count)

        locations = []
        changed = []
        for number in range(1, count + 1):
            try:
                with closing(old[number-1]) as a, closing(new[number-1]) as b:
                    first, second = geometry(a, number), geometry(b, number)
                    if first != second:
                        diff = {k: [v, second[k]] for k, v in first.items()
                                if v != second[k]}
                        raise Stop("geometry_changed", page=number, fields=diff)
                    w, h = (math.ceil(n * SCALE) for n in first["size"])
                    x, y = raster(a, w, h), raster(b, w, h)
                    if x != y:
                        changed.append(number)
                        locations.append(dict(page=number, canvas_px=[w, h],
                                              box_px=bounds(x, y, w)))
                    del x, y
            except Stop:
                raise
            except Exception:
                raise Stop("render_failed", page=number)

    outside = sorted(set(changed) - set(allowed))
    missing = sorted(set(allowed) - set(changed))
    decision = ("review_outside" if outside else
                "check_missing" if missing else "review_allowed")
    return dict(decision=decision, pages=count, allowed=allowed, changed=changed,
                outside=outside, missing=missing, locations=locations,
                pixels_per_unit=SCALE, renderer="pypdfium2 5.15.2")


def main():
    try:
        result = compare()
    except Stop as exc:
        result = exc.result
    except Exception:
        result = dict(decision="incomplete", reason="comparison_failed")
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return {"review_allowed": 0, "incomplete": 2}.get(result["decision"], 1)


if __name__ == "__main__":
    sys.exit(main())
