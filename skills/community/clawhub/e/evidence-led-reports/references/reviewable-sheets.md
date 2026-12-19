# Reviewable sheets

A sheet built for a person to review exists to collect their decisions quickly and correctly. Every layout choice serves that. These rules work in any spreadsheet tool. The request examples use the Google Sheets API v4 because it is common, and translate directly to other tools.

## Layout rules

1. The reviewer's input column goes first and stays frozen. Column A is their decision, column B their notes, evidence from C onwards. Freeze the header row and the input columns so they never scroll sideways to reach the box they must fill.
2. The first tab is only what they must decide. If a tracker has a hundred rows and nine need the reviewer, those nine get their own first tab. Everything else lives behind it.
3. Delete empty columns. After every build or rewrite, delete grid columns past the last used one. Measure "used" from displayed values, since array formulas spill, and re-check the column count afterwards because some tools add one back.
4. Give the decision column a dropdown with options that fit the tab (one set across the workbook, such as "Agree, Discuss, Drop", so colours and filters work the same on every tab), and allow free text so the reviewer can type an answer you didn't anticipate.
5. Colour the decision cells by value (green agree, amber discuss, red drop) so a filled sheet reads at a glance. Tint the input columns differently from the evidence columns so they read as "fill me in".
6. Priority comes from data. When the reviewer must choose what to do first, score priority from measured values (for example quintiles of traffic or revenue across the rows on the list), put the method and raw metrics on a visible data tab, and attach a one-line reason to each score as a cell note.
7. Say only what's relevant per row. If the free route gets what's needed, don't mention paid tiers. Leave a cell blank when it would only repeat the same value down a column.
8. Sort so like rows sit together, and colour the one distinction the reviewer scans for.
9. Rows the reviewer rejects stay on the tab, sorted to the bottom, so they can see and reverse them.
10. Keep one business or client per sheet unless the owner asks for a combined view. A combined view gets a column saying which business each row belongs to.
11. Share it before sending the link to anyone but the owner, and give edit access to people who need to fill in status. Before filing a sheet in a shared folder, check who inherits access. Anything about named people's performance stays private.

## Keeping reviewer input across rebuilds

- Never put an input column beside a live FILTER or QUERY range. When the source changes, rows shift and the reviewer's answers land on the wrong item. Build the tab as values from a script instead.
- The rebuild script reads the existing tab first and carries every input across by a stable key (an ID, a URL, a name). If the key lives inside a formula such as a HYPERLINK, read with the formula render option or the key is lost and every input silently drops.
- Prove the carry once by writing a test value, rebuilding, and reading it back.
- Never re-run a whole-tab builder over a sheet people are editing. Builders usually clear every tab and write defaults, wiping their work. Edit the builder's data source, then run a patch that carries status across by key, with a dry run that prints before and after counts.
- Back up the tab's values (with formulas) immediately before any multi-tab write, and re-read a tab's length right before appending to it.
- Before inserting or moving a column, search scripts and scheduled jobs that reference the sheet by column letter and update them, preferably to header names.

## Ledgers and totals

- Totals rows go last, and every amount is a number. Text amounts never sum. Insert new rows above the totals and widen the formula ranges, since rows appended below a totals row are silently left out.
- Split money totals into "paid so far" and "agreed, not yet paid". Put a real date in the paid-date column only for paid rows, so the paid subtotal can sum on it.
- Reconcile a paid total to the bank or payment records before showing it.
- A totals-row ratio must reference its own row. Read both totals rows back after writing, since an off-by-one between adjacent totals rows swaps figures silently.
- Definitions of computed columns go in a header cell note, not a separate notes tab.

## Checking the result

- Read colours and values back through the API. Vision reading of wide tables often misplaces cells.
- Export each tab to PDF and look at it for clipped headers, ambiguous labels and rows that don't add up. Check every tab, including the last.
- Display strings like "month and year" or a currency symbol can be parsed into numbers or dates when written with user-entered input. Write raw values, or prefix display strings with an apostrophe.
- Grow the grid before clearing and writing. A write past the column count fails after the clear has already blanked the tab.

## Google Sheets API v4 examples

Freeze, decision dropdown and conditional colour, sent as one batchUpdate.

```python
OPTIONS = ["Agree", "Discuss", "Drop"]
reqs = [
    {"updateSheetProperties": {
        "properties": {"sheetId": sheet_id,
                       "gridProperties": {"frozenRowCount": 1, "frozenColumnCount": 2}},
        "fields": "gridProperties(frozenRowCount,frozenColumnCount)"}},
    {"setDataValidation": {
        "range": {"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": n_rows,
                  "startColumnIndex": 0, "endColumnIndex": 1},
        "rule": {"condition": {"type": "ONE_OF_LIST",
                               "values": [{"userEnteredValue": o} for o in OPTIONS]},
                 "showCustomUi": True, "strict": False}}},  # strict False allows free text
]
for text, (r, g, b) in zip(OPTIONS, [(0.80, 0.93, 0.80), (1.0, 0.94, 0.80),
                                     (0.98, 0.83, 0.83)]):
    reqs.append({"addConditionalFormatRule": {"index": 0, "rule": {
        "ranges": [{"sheetId": sheet_id, "startRowIndex": 1, "endRowIndex": n_rows,
                    "startColumnIndex": 0, "endColumnIndex": 1}],
        "booleanRule": {"condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": text}]},
                        "format": {"backgroundColor": {"red": r, "green": g, "blue": b},
                                   "textFormat": {"bold": True}}}}}})
sheets.spreadsheets().batchUpdate(spreadsheetId=SPREADSHEET_ID, body={"requests": reqs}).execute()
```

Restructure in place. Size the grid exactly, then write values.

```python
sheets.spreadsheets().values().clear(spreadsheetId=SPREADSHEET_ID, range=f"'{tab}'", body={}).execute()
sheets.spreadsheets().batchUpdate(spreadsheetId=SPREADSHEET_ID, body={"requests": [
    {"updateSheetProperties": {
        "properties": {"sheetId": sheet_id,
                       "gridProperties": {"columnCount": n_cols, "rowCount": len(rows) + 20}},
        "fields": "gridProperties(columnCount,rowCount)"}}]}).execute()
sheets.spreadsheets().values().update(
    spreadsheetId=SPREADSHEET_ID, range=f"'{tab}'!A1",
    valueInputOption="RAW", body={"values": rows}).execute()
```

Reapply formatting after a rewrite, since a new column order invalidates old conditional rules and widths. Deleting more conditional rules than exist returns an error, so send deletes separately or retry without them.

Read decisions back. The API omits trailing empty cells, so pad each row before indexing.

```python
values = sheets.spreadsheets().values().get(
    spreadsheetId=SPREADSHEET_ID, range=f"'{tab}'").execute().get("values", [])
header, body = values[0], values[1:]
for row in body:
    row = row + [""] * (len(header) - len(row))
    decision, note = row[0].strip(), row[1].strip()
```
