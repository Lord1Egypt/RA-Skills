"""Offline walkway demo. Builds three workbooks in memory and prints the review.

The tables match the published Last Priced walkway example: issue 2 as the
priced takeoff, the matching quote, and issue 4 as the current takeoff.
No files are written.
"""

from __future__ import annotations

import importlib.util
import sys
import zipfile
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

SKILL_DIR = Path(__file__).resolve().parent
COMPARE_PATH = SKILL_DIR / "compare.py"
COMPARE_MODULE = "last_priced_packaged_compare"

TAKEOFF_HEADERS = ("Item", "Description", "Unit", "Quantity")
QUOTE_HEADERS = ("Item", "Description", "Unit", "Quantity", "Unit price (USD)")

ISSUE_2_ROWS = (
    ("MT-07", "Wall mount", "piece", 35),
    ("RD-11", "Galvanized rod", "piece", 80),
    ("PL-03", "Floor plate", "piece", 60),
    ("AN-41", "Expanding anchor", "piece", 140),
)
ISSUE_4_ROWS = (
    ("AN-41", "Expanding anchor", "piece", 140),
    ("PL-03", "Floor plate", "piece", 60),
    ("MT-07", "Wall mount", "piece", 43),
    ("RD-11", "Galvanized rod", "piece", 74),
)
QUOTE_ROWS = (
    ("RD-11", "Galvanized rod", "piece", 80, 10.8),
    ("PL-03", "Floor plate", "piece", 60, 14.25),
    ("MT-07", "Wall mount", "piece", 35, 8.1),
    ("AN-41", "Expanding anchor", "piece", 140, 1.5),
)


def load_compare():
    spec = importlib.util.spec_from_file_location(COMPARE_MODULE, COMPARE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("The packaged compare.py could not be loaded.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[COMPARE_MODULE] = module
    spec.loader.exec_module(module)
    loaded = Path(getattr(module, "__file__", "")).resolve()
    if loaded != COMPARE_PATH.resolve():
        raise RuntimeError("The loaded compare module is not the packaged file.")
    return module


def workbook_bytes(sheet_name: str, headers: tuple[str, ...], rows: tuple[tuple[object, ...], ...]) -> bytes:
    def cell_xml(col: int, row: int, value: object) -> str:
        letter = chr(ord("A") + col - 1)
        ref = f"{letter}{row}"
        if isinstance(value, str):
            return f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'
        return f'<c r="{ref}"><v>{value}</v></c>'

    sheet_rows = []
    header_cells = "".join(cell_xml(index, 1, header) for index, header in enumerate(headers, start=1))
    sheet_rows.append(f'<row r="1">{header_cells}</row>')
    for row_index, row in enumerate(rows, start=2):
        cells = "".join(cell_xml(index, row_index, value) for index, value in enumerate(row, start=1))
        sheet_rows.append(f'<row r="{row_index}">{cells}</row>')

    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        "<sheetData>"
        + "".join(sheet_rows)
        + "</sheetData></worksheet>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        "<sheets>"
        f'<sheet name="{escape(sheet_name)}" sheetId="1" r:id="rId1"/>'
        "</sheets></workbook>"
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )

    output = BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    return output.getvalue()


def walkway_bytes() -> tuple[bytes, bytes, bytes]:
    priced = workbook_bytes("Takeoff", TAKEOFF_HEADERS, ISSUE_2_ROWS)
    quote = workbook_bytes("Quote", QUOTE_HEADERS, QUOTE_ROWS)
    current = workbook_bytes("Takeoff", TAKEOFF_HEADERS, ISSUE_4_ROWS)
    return priced, quote, current


def main() -> int:
    compare = load_compare()
    try:
        compare.require_python()
        priced, quote, current = walkway_bytes()
        result = compare.review_bytes(priced, quote, current)
    except RuntimeError as exc:
        result = compare.needs_input([str(exc)])
        print(compare.canonical(result))
        return 2
    print(compare.canonical(result))
    if result.get("outcome") == "needs_input":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
