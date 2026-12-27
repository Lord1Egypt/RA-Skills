"""Compare a priced takeoff with the current takeoff at the quoted rates.

review() reads three workbook byte strings and returns a plain dict. It never
treats a blank quantity as zero, never prices from row position, and never
returns totals when the files are incomplete or ambiguous.
"""

from __future__ import annotations

import zipfile
from decimal import Decimal
from io import BytesIO
from typing import Any

from defusedxml import ElementTree
from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter

MAX_FILE_BYTES = 1_048_576
MAX_UNCOMPRESSED_BYTES = 4_194_304
MAX_ZIP_MEMBERS = 64
MAX_ROWS = 500
MAX_COLUMNS = 20

_TAKEOFF_HEADERS = ("Item", "Description", "Unit", "Quantity")
_QUOTE_HEADERS = ("Item", "Description", "Unit", "Quantity", "Unit price (USD)")
_MAIN_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def review(priced: bytes, quote: bytes, current: bytes) -> dict[str, Any]:
    """Return a receipt of quantity changes between two takeoffs.

    priced is the takeoff that was last priced. quote is the rate sheet used
    for that price. current is the latest takeoff. Matching uses item
    identifiers, not row order.
    """
    issues: list[str] = []
    priced_table = _read_table(priced, "priced takeoff", "Takeoff", _TAKEOFF_HEADERS, issues)
    quote_table = _read_table(quote, "quote", "Quote", _QUOTE_HEADERS, issues)
    current_table = _read_table(current, "current takeoff", "Takeoff", _TAKEOFF_HEADERS, issues)

    if priced_table is None or quote_table is None or current_table is None:
        return _needs_input(issues)

    _compare_membership(priced_table, current_table, quote_table, issues)
    if issues:
        return _needs_input(issues)

    lines = []
    quoted_cents = 0
    current_cents = 0
    changed = False
    quote_by_id = {row["id"]: row for row in quote_table["rows"]}
    current_by_id = {row["id"]: row for row in current_table["rows"]}

    for priced_row in priced_table["rows"]:
        item_id = priced_row["id"]
        current_row = current_by_id[item_id]
        quote_row = quote_by_id[item_id]
        before = priced_row["quantity"]
        after = current_row["quantity"]
        rate_cents = quote_row["rate_cents"]
        line_delta = (after - before) * rate_cents
        quoted_cents += before * rate_cents
        current_cents += after * rate_cents
        if before != after:
            changed = True
        lines.append(
            {
                "id": item_id,
                "description": priced_row["description"],
                "unit": priced_row["unit"],
                "before": before,
                "after": after,
                "rate_cents": rate_cents,
                "delta_cents": line_delta,
                "priced_cell": priced_row["quantity_cell"],
                "current_cell": current_row["quantity_cell"],
                "rate_cell": quote_row["rate_cell"],
            }
        )

    return {
        "outcome": "reprice" if changed else "unchanged",
        "quoted_cents": quoted_cents,
        "current_cents": current_cents,
        "delta_cents": current_cents - quoted_cents,
        "lines": lines,
        "issues": [],
    }


def _needs_input(issues: list[str]) -> dict[str, Any]:
    unique: list[str] = []
    for issue in issues:
        if issue not in unique:
            unique.append(issue)
    if not unique:
        unique.append("The workbooks could not be reviewed. Check each file and try again.")
    return {
        "outcome": "needs_input",
        "quoted_cents": None,
        "current_cents": None,
        "delta_cents": None,
        "lines": [],
        "issues": unique,
    }


def _read_table(
    payload: bytes,
    role: str,
    sheet_name: str,
    headers: tuple[str, ...],
    issues: list[str],
) -> dict[str, Any] | None:
    start_issues = len(issues)
    if not isinstance(payload, (bytes, bytearray)):
        issues.append(f"The {role} must be workbook bytes.")
        return None
    data = bytes(payload)
    if not data:
        issues.append(f"The {role} is empty. Provide the .xlsx file.")
        return None
    if len(data) > MAX_FILE_BYTES:
        issues.append(
            f"The {role} is larger than this review can read. Use a smaller workbook with only the table."
        )
        return None
    if not _inspect_zip(data, role, issues):
        return None

    try:
        workbook = load_workbook(
            BytesIO(data),
            data_only=False,
            keep_links=False,
            read_only=False,
        )
    except Exception:
        issues.append(f"The {role} could not be read as a workbook. Save it as an .xlsx file and try again.")
        return None

    try:
        return _parse_workbook(workbook, role, sheet_name, headers, issues, start_issues)
    finally:
        workbook.close()


def _inspect_zip(data: bytes, role: str, issues: list[str]) -> bool:
    try:
        archive = zipfile.ZipFile(BytesIO(data), "r")
    except zipfile.BadZipFile:
        issues.append(f"The {role} could not be read as a workbook. Save it as an .xlsx file and try again.")
        return False

    try:
        members = archive.infolist()
        if len(members) > MAX_ZIP_MEMBERS:
            issues.append(f"The {role} has too many internal parts for this review. Use a plain table workbook.")
            return False
        total = 0
        names = []
        for info in members:
            name = info.filename.replace("\\", "/")
            names.append(name)
            if name.startswith("/") or name.startswith("../") or "/../" in name:
                issues.append(f"The {role} contains an unsafe internal path. Save a clean .xlsx file.")
                return False
            if info.flag_bits & 0x1:
                issues.append(f"The {role} is password protected. Remove the password and try again.")
                return False
            total += info.file_size
            if total > MAX_UNCOMPRESSED_BYTES:
                issues.append(
                    f"The {role} is larger than this review can read. Use a smaller workbook with only the table."
                )
                return False
            lowered = name.lower()
            if "externallink" in lowered or lowered.endswith("vbaproject.bin"):
                issues.append(
                    f"The {role} contains linked or macro data. Use a plain workbook with values only."
                )
                return False
        if "[Content_Types].xml" not in names or "xl/workbook.xml" not in names:
            issues.append(f"The {role} is missing workbook parts. Save it as an .xlsx file and try again.")
            return False
        if not _inspect_relationships(archive, role, issues):
            return False
        if not _inspect_workbook_xml(archive, role, issues):
            return False
        return True
    finally:
        archive.close()


def _inspect_relationships(archive: zipfile.ZipFile, role: str, issues: list[str]) -> bool:
    rel_names = [name for name in archive.namelist() if name.endswith(".rels")]
    for name in rel_names:
        try:
            root = ElementTree.fromstring(archive.read(name))
        except Exception:
            issues.append(f"The {role} has unreadable workbook links. Save a clean .xlsx file.")
            return False
        for rel in root:
            target = (rel.get("Target") or "").strip()
            mode = (rel.get("TargetMode") or "").strip()
            if mode.lower() == "external" or target.lower().startswith(("http://", "https://", "file:")):
                issues.append(
                    f"The {role} contains an external link. Remove links to other files and try again."
                )
                return False
    return True


def _inspect_workbook_xml(archive: zipfile.ZipFile, role: str, issues: list[str]) -> bool:
    try:
        root = ElementTree.fromstring(archive.read("xl/workbook.xml"))
    except Exception:
        issues.append(f"The {role} has an unreadable workbook definition. Save it as an .xlsx file.")
        return False

    sheets = list(root.findall(f"{_MAIN_NS}sheets/{_MAIN_NS}sheet"))
    if len(sheets) != 1:
        issues.append(f"The {role} must contain exactly one worksheet.")
        return False
    state = (sheets[0].get("state") or "visible").lower()
    if state != "visible":
        issues.append(f"The {role} worksheet is hidden. Unhide the sheet and try again.")
        return False

    defined = root.find(f"{_MAIN_NS}definedNames")
    if defined is not None:
        for item in list(defined):
            text = "".join(item.itertext())
            if "[" in text or "http://" in text.lower() or "https://" in text.lower():
                issues.append(
                    f"The {role} contains an external reference. Remove links to other files and try again."
                )
                return False
    return True


def _parse_workbook(
    workbook: Any,
    role: str,
    sheet_name: str,
    headers: tuple[str, ...],
    issues: list[str],
    start_issues: int,
) -> dict[str, Any] | None:
    if workbook.sheetnames != [sheet_name]:
        issues.append(f"The {role} must contain one sheet named {sheet_name}.")
        return None

    sheet = workbook[sheet_name]
    if sheet.sheet_state != "visible":
        issues.append(f"The {role} worksheet is hidden. Unhide the sheet and try again.")
        return None
    if sheet.merged_cells.ranges:
        issues.append(f"The {role} has merged cells. Unmerge every cell and try again.")
        return None
    if sheet.max_row > MAX_ROWS or sheet.max_column > MAX_COLUMNS:
        issues.append(
            f"The {role} is larger than this review can read. Use a smaller workbook with only the table."
        )
        return None

    _check_hidden(sheet, role, issues)
    _check_headers(sheet, role, headers, issues)
    if len(issues) > start_issues:
        return None

    rows = _read_rows(sheet, role, headers, issues)
    if rows is None or len(issues) > start_issues:
        return None
    if not rows:
        issues.append(f"The {role} has no item rows. Add the takeoff or quote lines and try again.")
        return None
    return {"sheet": sheet_name, "rows": rows}


def _check_hidden(sheet: Any, role: str, issues: list[str]) -> None:
    for row_index, dimension in sheet.row_dimensions.items():
        if dimension.hidden:
            issues.append(
                f"The {role} has hidden row {row_index}. Unhide every row or remove the hidden row."
            )
            return
    for letter, dimension in sheet.column_dimensions.items():
        if dimension.hidden:
            issues.append(
                f"The {role} has hidden column {letter}. Unhide every column or remove the hidden column."
            )
            return


def _check_headers(sheet: Any, role: str, headers: tuple[str, ...], issues: list[str]) -> None:
    for index, expected in enumerate(headers, start=1):
        cell = sheet.cell(1, index)
        address = f"{sheet.title}!{get_column_letter(index)}1"
        if cell.comment is not None:
            issues.append(f"{address} on the {role} has a comment. Remove comments and try again.")
        if _is_formula(cell):
            issues.append(f"{address} on the {role} contains a formula. Enter the header {expected}.")
            continue
        value = cell.value
        if value != expected:
            issues.append(f"{address} on the {role} must be {expected}.")
    extra_start = len(headers) + 1
    for col in range(extra_start, min(sheet.max_column, MAX_COLUMNS) + 1):
        cell = sheet.cell(1, col)
        address = f"{sheet.title}!{get_column_letter(col)}1"
        if cell.comment is not None:
            issues.append(f"{address} on the {role} has a comment. Remove comments and try again.")
        if cell.value not in (None, ""):
            issues.append(
                f"{address} on the {role} is outside the table. Remove extra headers and notes."
            )


def _read_rows(
    sheet: Any,
    role: str,
    headers: tuple[str, ...],
    issues: list[str],
) -> list[dict[str, Any]] | None:
    width = len(headers)
    is_quote = width == 5
    rows: list[dict[str, Any]] = []
    seen: dict[str, str] = {}
    gap_after_data = False

    for row_index in range(2, sheet.max_row + 1):
        values = [sheet.cell(row_index, col).value for col in range(1, width + 1)]
        extra_values = []
        for col in range(width + 1, min(sheet.max_column, MAX_COLUMNS) + 1):
            extra_values.append((col, sheet.cell(row_index, col)))

        row_blank = all(value in (None, "") for value in values) and all(
            cell.value in (None, "") for _, cell in extra_values
        )
        if row_blank:
            if rows:
                gap_after_data = True
            continue
        if gap_after_data:
            issues.append(
                f"The {role} has extra rows below a blank gap. Remove extra notes or close the gap."
            )
            return None

        for col, cell in extra_values:
            address = f"{sheet.title}!{get_column_letter(col)}{row_index}"
            if cell.comment is not None:
                issues.append(f"{address} on the {role} has a comment. Remove comments and try again.")
            if cell.value not in (None, "") or _is_formula(cell):
                issues.append(
                    f"{address} on the {role} is outside the table. Remove extra notes and values."
                )

        for col in range(1, width + 1):
            cell = sheet.cell(row_index, col)
            if cell.comment is not None:
                address = f"{sheet.title}!{get_column_letter(col)}{row_index}"
                issues.append(
                    f"{address} on the {role} has a comment. Remove comments and try again."
                )
            if _is_formula(cell):
                address = f"{sheet.title}!{get_column_letter(col)}{row_index}"
                issues.append(
                    f"{address} on the {role} contains a formula. Replace it with a typed value."
                )

        item_cell = sheet.cell(row_index, 1)
        desc_cell = sheet.cell(row_index, 2)
        unit_cell = sheet.cell(row_index, 3)
        qty_cell = sheet.cell(row_index, 4)
        item_address = f"{sheet.title}!A{row_index}"
        qty_address = f"{sheet.title}!D{row_index}"

        item_id = _text_value(item_cell.value)
        description = _text_value(desc_cell.value)
        unit = _text_value(unit_cell.value)

        if item_id is None:
            issues.append(_text_issue(item_cell.value, item_address, role, "item identifier"))
        if description is None:
            issues.append(
                _text_issue(desc_cell.value, f"{sheet.title}!B{row_index}", role, "item description")
            )
        if unit is None:
            issues.append(_text_issue(unit_cell.value, f"{sheet.title}!C{row_index}", role, "unit"))

        quantity = _whole_quantity(qty_cell.value)
        if qty_cell.value in (None, ""):
            issues.append(
                f"{qty_address} on the {role} is blank. Enter the quantity. A blank cell is not zero."
            )
        elif quantity is None:
            issues.append(
                f"{qty_address} on the {role} must be a whole number quantity, not text or a fraction."
            )
        elif quantity < 0:
            issues.append(f"{qty_address} on the {role} is negative. Enter a quantity of zero or more.")

        rate_cents = None
        rate_cell = None
        if is_quote:
            price_cell = sheet.cell(row_index, 5)
            rate_cell = f"{sheet.title}!E{row_index}"
            if price_cell.value in (None, ""):
                issues.append(
                    f"{rate_cell} on the {role} is blank. Enter the unit price in dollars. A blank cell is not zero."
                )
            else:
                rate_cents = _price_cents(price_cell.value)
                if rate_cents is None:
                    issues.append(
                        f"{rate_cell} on the {role} must be a unit price in dollars with at most two decimal places."
                    )
                elif rate_cents < 0:
                    issues.append(
                        f"{rate_cell} on the {role} is negative. Enter a unit price of zero or more."
                    )

        if item_id is not None:
            if item_id in seen:
                issues.append(
                    f"Item {item_id} appears twice on the {role}, in {seen[item_id]} and {item_address}. Keep one row for each item."
                )
            else:
                seen[item_id] = item_address

        if (
            item_id is None
            or description is None
            or unit is None
            or quantity is None
            or quantity < 0
            or (is_quote and (rate_cents is None or rate_cents < 0))
        ):
            continue

        row = {
            "id": item_id,
            "description": description,
            "unit": unit,
            "quantity": quantity,
            "quantity_cell": qty_address,
            "row": row_index,
        }
        if is_quote:
            row["rate_cents"] = rate_cents
            row["rate_cell"] = rate_cell
        rows.append(row)

    return rows


def _compare_membership(
    priced_table: dict[str, Any],
    current_table: dict[str, Any],
    quote_table: dict[str, Any],
    issues: list[str],
) -> None:
    priced_by_id = {row["id"]: row for row in priced_table["rows"]}
    current_by_id = {row["id"]: row for row in current_table["rows"]}
    quote_by_id = {row["id"]: row for row in quote_table["rows"]}

    for item_id, priced_row in priced_by_id.items():
        if item_id not in current_by_id:
            issues.append(
                f"Item {item_id} is on the priced takeoff but missing from the current takeoff. Confirm whether it was removed."
            )
        if item_id not in quote_by_id:
            issues.append(
                f"Item {item_id} is on the priced takeoff but missing from the quote. Add the quoted rate before pricing."
            )

    for item_id in current_by_id:
        if item_id not in priced_by_id:
            issues.append(
                f"Item {item_id} is on the current takeoff but was not on the priced takeoff. Confirm the added item and its rate before pricing."
            )

    for item_id in quote_by_id:
        if item_id not in priced_by_id:
            issues.append(
                f"Item {item_id} is on the quote but was not on the priced takeoff. Confirm whether that quoted item belongs on this review."
            )

    for item_id, priced_row in priced_by_id.items():
        current_row = current_by_id.get(item_id)
        quote_row = quote_by_id.get(item_id)
        if current_row is not None:
            if current_row["description"] != priced_row["description"]:
                issues.append(
                    f"Item {item_id} has a different description on the current takeoff. Confirm the revised description before pricing."
                )
            if current_row["unit"] != priced_row["unit"]:
                issues.append(
                    f"Item {item_id} has a different unit on the current takeoff. Confirm the revised unit before pricing."
                )
        if quote_row is not None:
            if quote_row["quantity"] != priced_row["quantity"]:
                issues.append(
                    f"Item {item_id} has {quote_row['quantity']} at {quote_row['quantity_cell']} "
                    f"but {priced_row['quantity']} at {priced_row['quantity_cell']} in the priced file. "
                    "Choose the takeoff used for this quote."
                )
            if quote_row["description"] != priced_row["description"]:
                issues.append(
                    f"Item {item_id} has a different description on the quote. Confirm the quoted description before pricing."
                )
            if quote_row["unit"] != priced_row["unit"]:
                issues.append(
                    f"Item {item_id} has a different unit on the quote. Confirm the quoted unit before pricing."
                )


def _is_formula(cell: Any) -> bool:
    if cell.data_type == "f":
        return True
    value = cell.value
    return isinstance(value, str) and value.startswith("=")


def _text_value(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text


def _text_issue(value: Any, address: str, role: str, label: str) -> str:
    if value in (None, "") or (isinstance(value, str) and not value.strip()):
        return f"{address} on the {role} is blank. Enter the {label}."
    return f"{address} on the {role} must be text for the {label}."


def _whole_quantity(value: Any) -> int | None:
    if isinstance(value, bool) or value in (None, ""):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        number = Decimal(str(value))
    elif isinstance(value, Decimal):
        number = value
    else:
        return None
    if number != number.to_integral_value():
        return None
    return int(number)


def _price_cents(value: Any) -> int | None:
    if isinstance(value, bool) or value in (None, ""):
        return None
    if isinstance(value, int):
        amount = Decimal(value)
    elif isinstance(value, float):
        amount = Decimal(str(value))
    elif isinstance(value, Decimal):
        amount = value
    else:
        return None
    cents = amount * Decimal(100)
    if cents != cents.to_integral_value():
        return None
    return int(cents)
