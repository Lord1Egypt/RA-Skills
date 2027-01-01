import { Unzip, UnzipInflate } from "../../third-party/fflate/index.mjs";
import { parseXmlTree } from "./xml-reader.mjs";

export const LIMITS = Object.freeze({
  compressed: 20 * 1048576,
  expanded: 100 * 1048576,
  entry: 20 * 1048576,
  entries: 2500,
  cells: 250000,
  sheets: 100,
  xmlNodes: 1000000,
  comparisons: 5000000,
  reportedCoordinates: 10000,
  resolvedOptions: 1000,
});
const fail = (message) => {
  throw Error(message);
};
export const safeText = (value) =>
  String(value ?? "")
    .replace(/[\u0000-\u001f\u007f-\u009f\u202a-\u202e\u2066-\u2069]/g, "")
    .trim();
function validateZipDirectory(bytes) {
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  let end = -1;
  for (
    let at = bytes.length - 22;
    at >= Math.max(0, bytes.length - 65557);
    at--
  ) {
    if (
      view.getUint32(at, true) === 0x06054b50 &&
      at + 22 + view.getUint16(at + 20, true) === bytes.length
    ) {
      end = at;
      break;
    }
  }
  if (end < 0) fail("Incomplete ZIP directory.");
  const entries = view.getUint16(end + 10, true),
    size = view.getUint32(end + 12, true),
    offset = view.getUint32(end + 16, true);
  if (
    view.getUint16(end + 4, true) ||
    view.getUint16(end + 6, true) ||
    view.getUint16(end + 8, true) !== entries ||
    entries === 65535 ||
    entries > LIMITS.entries ||
    offset + size !== end
  )
    fail("Unsupported split, ZIP64 or inconsistent ZIP package.");
  let cursor = offset;
  for (let index = 0; index < entries; index++) {
    if (cursor + 46 > end || view.getUint32(cursor, true) !== 0x02014b50)
      fail("Invalid ZIP directory record.");
    const flags = view.getUint16(cursor + 8, true),
      local = view.getUint32(cursor + 42, true);
    if (flags & (1 | 64 | 8192))
      fail("Encrypted ZIP workbooks are unsupported.");
    if (local + 30 > offset || view.getUint32(local, true) !== 0x04034b50)
      fail("Invalid ZIP local header.");
    if (
      view.getUint16(local + 6, true) !== flags ||
      view.getUint16(local + 8, true) !== view.getUint16(cursor + 10, true)
    )
      fail("Inconsistent ZIP entry headers.");
    const compressed = view.getUint32(cursor + 20, true);
    if (
      local +
        30 +
        view.getUint16(local + 26, true) +
        view.getUint16(local + 28, true) +
        compressed >
      offset
    )
      fail("Incomplete ZIP entry.");
    cursor +=
      46 +
      view.getUint16(cursor + 28, true) +
      view.getUint16(cursor + 30, true) +
      view.getUint16(cursor + 32, true);
  }
  if (cursor !== end) fail("Inconsistent ZIP directory length.");
}
export function unzipWorkbook(bytes) {
  if (!(bytes instanceof Uint8Array) || bytes.length > LIMITS.compressed)
    fail("Use an .xlsx file no larger than 20 MiB.");
  if (bytes[0] !== 0x50 || bytes[1] !== 0x4b)
    fail(
      "Expected an unencrypted .xlsx ZIP package; encrypted and legacy Excel files are unsupported.",
    );
  validateZipDirectory(bytes);
  const files = new Map(),
    names = new Set();
  let count = 0,
    total = 0,
    error = null;
  const unzip = new Unzip((file) => {
    const name = file.name;
    if (++count > LIMITS.entries)
      fail("The workbook has too many ZIP entries.");
    if (
      !name ||
      /[\u0000-\u001f\\]/.test(name) ||
      name.startsWith("/") ||
      /^[a-z]:/i.test(name) ||
      name.split("/").some((p) => p === ".." || p === ".") ||
      names.has(name)
    )
      fail("Unsafe or duplicate ZIP entry path.");
    names.add(name);
    if (/vbaProject|vbaData|xl\/macrosheets\//i.test(name))
      fail("Macro workbooks are unsupported.");
    if (![0, 8].includes(file.compression))
      fail("Unsupported ZIP compression method.");
    // Retain bounded XML parts, including relationship-named comments and styles.
    // Binary media is counted against expansion limits but is never decoded.
    const retain = /(?:\.xml|\.rels)$/i.test(name);
    let size = 0,
      chunks = [];
    file.ondata = (err, data, final) => {
      if (err) {
        error = err;
        return;
      }
      size += data.length;
      total += data.length;
      if (size > LIMITS.entry || total > LIMITS.expanded)
        fail("Expanded ZIP exceeds safe size limits.");
      if (retain) chunks.push(data);
      if (final && retain) {
        const all = new Uint8Array(size);
        let offset = 0;
        for (const chunk of chunks) {
          all.set(chunk, offset);
          offset += chunk.length;
        }
        const decoded = new TextDecoder("utf-8", { fatal: true }).decode(all);
        if (/<!DOCTYPE|<!ENTITY/i.test(decoded))
          fail("XML DTD and entity declarations are unsupported.");
        files.set(name, decoded);
        chunks = [];
      }
    };
    file.start();
  });
  unzip.register(UnzipInflate);
  for (let offset = 0; offset < bytes.length; offset += 4096) {
    unzip.push(
      bytes.subarray(offset, offset + 4096),
      offset + 4096 >= bytes.length,
    );
    if (error) {
      const known = [
        "Expanded ZIP exceeds safe size limits.",
        "XML DTD and entity declarations are unsupported.",
      ];
      fail(
        known.includes(error.message)
          ? error.message
          : "The workbook ZIP could not be read.",
      );
    }
  }
  for (const name of [
    "[Content_Types].xml",
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
  ]) {
    if (!files.has(name)) fail("Required workbook parts are missing.");
  }
  if (/macroEnabled|vbaProject/i.test(files.get("[Content_Types].xml")))
    fail("Macro workbooks are unsupported.");
  return {
    files,
    entryNames: [...names],
    expandedBytes: total,
    compressedBytes: bytes.length,
  };
}
function xml(source, budget) {
  return parseXmlTree(source, budget, LIMITS.xmlNodes);
}

const text = (node) =>
  node
    ? node.parts.map((p) => (typeof p === "string" ? p : text(p))).join("")
    : "";
const all = (node, name) => {
  const found = [],
    visit = (n) => {
      for (const c of n.children) {
        if (c.name === name) found.push(c);
        visit(c);
      }
    };
  visit(node);
  return found;
};
const child = (node, name) => node.children.find((n) => n.name === name);
const val = (node, name) => text(child(node, name));

function booleanAttribute(value) {
  if (value === "1" || value === "true") return true;
  if (value === "0" || value === "false") return false;
  return value === undefined ? undefined : null;
}

function styleIndex(value) {
  return /^\d+$/.test(value ?? "") ? Number(value) : null;
}

function parseProtectionStyles(source, budget) {
  if (!source) return [{ locked: true, status: "DEFAULT_LOCKED" }];
  const doc = xml(source, budget);
  const root = child(doc, "styleSheet");
  if (!root) fail("The styles part has no styleSheet root.");
  const bases =
    child(root, "cellStyleXfs")?.children.filter((n) => n.name === "xf") || [];
  const formats =
    child(root, "cellXfs")?.children.filter((n) => n.name === "xf") || [];
  const baseLocked = (base) => {
    const protection = base && child(base, "protection");
    const explicit = protection && booleanAttribute(protection.attrs.locked);
    return explicit === undefined || !protection ? true : explicit;
  };
  if (!formats.length) return [{ locked: true, status: "DEFAULT_LOCKED" }];
  return formats.map((format) => {
    const baseId =
      format.attrs.xfId === undefined ? null : styleIndex(format.attrs.xfId);
    if (
      format.attrs.xfId !== undefined &&
      (baseId === null || !bases[baseId])
    ) {
      return { locked: null, status: "UNRESOLVED_BASE_STYLE" };
    }
    const inherited = baseId === null ? true : baseLocked(bases[baseId]);
    const protection = child(format, "protection");
    const apply = booleanAttribute(format.attrs.applyProtection);
    if (apply === null)
      return { locked: null, status: "INVALID_APPLY_PROTECTION" };
    if (apply === false || !protection)
      return { locked: inherited, status: "INHERITED" };
    const explicit = booleanAttribute(protection.attrs.locked);
    return {
      locked: explicit === undefined ? inherited : explicit,
      status:
        explicit === null
          ? "INVALID_LOCKED_VALUE"
          : explicit === undefined
            ? "INHERITED"
            : "EXPLICIT",
    };
  });
}

function resolvedCellStyle(book, sheet, address, explicitIndex) {
  const position = coordinate(address);
  let index = explicitIndex;
  let source = "cell";
  if (index === undefined) {
    const row = sheet.rowStyles.get(position.row);
    if (row !== undefined) {
      index = row;
      source = "row";
    } else {
      const columns = sheet.columnStyles.filter((c) => {
        if (++book.budget.comparisons > LIMITS.comparisons)
          fail("Style intersection complexity exceeds the checker limit.");
        return position.col >= c.min && position.col <= c.max;
      });
      const choices = [...new Set(columns.map((c) => c.style))];
      index = choices.length > 1 ? null : (choices[0] ?? 0);
      source = choices.length ? "column" : "default";
    }
  }
  const format = index === null ? null : book.styles[index];
  return {
    styleIndex: index,
    styleSource: source,
    locked: format?.locked ?? null,
    styleStatus: format?.status || "UNRESOLVED_STYLE",
  };
}

function coordinateAccess(book, sheet, address) {
  const position = coordinate(address);
  const cell = sheet.cells.get(address);
  const style = cell || resolvedCellStyle(book, sheet, address, undefined);
  const formula = cell?.formula !== null && cell?.formula !== undefined;
  const testedContains = (range) => {
    if (++book.budget.comparisons > LIMITS.comparisons)
      fail("Formula/merge intersection complexity exceeds the checker limit.");
    return contains(range, position);
  };
  const formulaRange = sheet.formulaRanges.find((r) => testedContains(r.range));
  const merged = sheet.mergeRegions.find(
    (r) =>
      testedContains(r.range) &&
      (position.col !== r.range.start.col ||
        position.row !== r.range.start.row),
  );
  const reason =
    formula || formulaRange
      ? "FORMULA_OR_FORMULA_RANGE"
      : merged
        ? "MERGED_NON_ANCHOR"
        : sheet.uncheckedStructures.some((item) =>
              /formula range|merged range/i.test(item),
            )
          ? "UNRESOLVED_FORMULA_OR_MERGE_RANGE"
          : sheet.protectionActive === null
            ? "UNRESOLVED_SHEET_PROTECTION"
            : sheet.protectionActive && style.locked === null
              ? "UNRESOLVED_STYLE"
              : sheet.protectionActive && style.locked
                ? "LOCKED_CELL"
                : "WRITABLE";
  return {
    address,
    styleIndex: style.styleIndex,
    styleSource: style.styleSource,
    locked: style.locked,
    writable: reason === "WRITABLE",
    reason,
    formulaRange: formulaRange?.ref || null,
    mergedRange: merged?.ref || null,
  };
}
export function columnNumber(col) {
  if (!/^[A-Z]{1,3}$/i.test(col)) return 0;
  const n = col
    .toUpperCase()
    .split("")
    .reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0);
  return n <= 16384 ? n : 0;
}
function coordinate(value) {
  const m = /^\$?([A-Z]{1,3})\$?([1-9]\d{0,6})$/i.exec(value || "");
  if (!m) return null;
  const col = columnNumber(m[1]),
    row = Number(m[2]);
  return col && row <= 1048576 ? { col, row } : null;
}
function region(value) {
  const pieces = value.split(":");
  if (pieces.length > 2) return null;
  const start = coordinate(pieces[0]),
    end = coordinate(pieces[1] || pieces[0]);
  return start && end && start.row <= end.row && start.col <= end.col
    ? { start, end }
    : null;
}
function contains(range, position) {
  return (
    position.col >= range.start.col &&
    position.col <= range.end.col &&
    position.row >= range.start.row &&
    position.row <= range.end.row
  );
}
function column(n) {
  let out = "";
  while (n) {
    n--;
    out = String.fromCharCode(65 + (n % 26)) + out;
    n = Math.floor(n / 26);
  }
  return out;
}
function worksheetPath(target) {
  if (!target || /[\\?#\u0000]/.test(target)) return null;
  const value = target.startsWith("/") ? target.slice(1) : "xl/" + target,
    parts = [];
  for (const p of value.split("/")) {
    if (p === "..") {
      if (!parts.length) fail("Invalid workbook relationship path.");
      parts.pop();
    } else if (p && p !== ".") parts.push(p);
  }
  const joined = parts.join("/");
  return /^xl\/worksheets\/[^/]+\.xml$/.test(joined) ? joined : null;
}
function parseBook(packageData) {
  const budget = { nodes: 0, cells: 0, comparisons: 0 },
    { files } = packageData;
  const wb = xml(files.get("xl/workbook.xml"), budget),
    rels = xml(files.get("xl/_rels/workbook.xml.rels"), budget);
  const relationships = new Map(
    all(rels, "Relationship")
      .filter((r) => r.attrs.TargetMode !== "External")
      .map((r) => [r.attrs.Id, r.attrs.Target]),
  );
  const shared = files.has("xl/sharedStrings.xml")
    ? all(xml(files.get("xl/sharedStrings.xml"), budget), "si").map((s) =>
        all(s, "t").map(text).join(""),
      )
    : [];
  const sheets = all(wb, "sheet").map((s, index) => ({
    name: s.attrs.name || "Unnamed",
    index,
    state: s.attrs.state || "visible",
    path: worksheetPath(
      relationships.get(
        s.attrs["r:id"] ||
          Object.entries(s.attrs).find(([n]) => n.endsWith(":id"))?.[1],
      ),
    ),
    cells: null,
    rules: null,
    maxRow: 0,
  }));
  if (!sheets.length || sheets.length > LIMITS.sheets)
    fail("No readable worksheets, or too many worksheets.");
  const names = all(wb, "definedName").map((n) => ({
    name: n.attrs.name,
    local: n.attrs.localSheetId ?? null,
    formula: text(n),
  }));
  const styles = parseProtectionStyles(files.get("xl/styles.xml"), budget);
  const contentTypes = xml(files.get("[Content_Types].xml"), budget);
  const partKinds = new Map();
  for (const entry of all(contentTypes, "Override")) {
    const type = entry.attrs.ContentType || "";
    const name = (entry.attrs.PartName || "").replace(/^\//, "");
    if (/threadedcomments\+xml$/i.test(type))
      partKinds.set(name, "threaded-comment");
    else if (/spreadsheetml\.comments\+xml$/i.test(type))
      partKinds.set(name, "classic-comment");
    else if (/person\+xml$/i.test(type)) partKinds.set(name, "comment-person");
  }
  const metadata = [];
  for (const [part, source] of files)
    if (part.startsWith("docProps/")) {
      const doc = xml(source, budget);
      for (const tag of [
        "creator",
        "lastModifiedBy",
        "company",
        "Company",
        "Manager",
        "manager",
      ])
        for (const n of all(doc, tag))
          if (text(n).trim())
            metadata.push({ part, kind: tag, value: text(n) });
      for (const n of all(doc, "property"))
        metadata.push({
          part,
          kind: "custom-property",
          value: (n.attrs.name || "") + " " + text(n),
        });
    }
  return {
    ...packageData,
    budget,
    sheets,
    shared,
    names,
    metadata,
    styles,
    partKinds,
  };
}
function loadSheet(book, sheet) {
  if (sheet.cells) return sheet;
  if (!sheet.path || !book.files.has(sheet.path))
    fail("One or more worksheets cannot be read safely.");
  const doc = xml(book.files.get(sheet.path), book.budget),
    nodes = all(doc, "c");
  book.budget.cells += nodes.length;
  if (book.budget.cells > LIMITS.cells)
    fail("Total cell count exceeds the checker limit.");
  sheet.cells = new Map();
  sheet.rowStyles = new Map();
  sheet.columnStyles = [];
  sheet.hiddenRows = [];
  sheet.hiddenColumns = [];
  sheet.uncheckedStructures = [];
  for (const row of all(doc, "row")) {
    const number = Number(row.attrs.r);
    if (!Number.isInteger(number) || number < 1 || number > 1048576) continue;
    if (booleanAttribute(row.attrs.hidden) === true)
      sheet.hiddenRows.push(number);
    if (
      booleanAttribute(row.attrs.customFormat) === true &&
      row.attrs.s !== undefined
    ) {
      sheet.rowStyles.set(number, styleIndex(row.attrs.s));
    }
  }
  for (const entry of all(doc, "col")) {
    const min = Number(entry.attrs.min),
      max = Number(entry.attrs.max);
    if (
      !Number.isInteger(min) ||
      !Number.isInteger(max) ||
      min < 1 ||
      max < min ||
      max > 16384
    ) {
      sheet.uncheckedStructures.push("Invalid column range");
      continue;
    }
    if (booleanAttribute(entry.attrs.hidden) === true)
      sheet.hiddenColumns.push({ min, max });
    if (entry.attrs.style !== undefined)
      sheet.columnStyles.push({
        min,
        max,
        style: styleIndex(entry.attrs.style),
      });
  }
  sheet.formulaRanges = [];
  for (const n of nodes) {
    const raw = n.attrs.r,
      position = coordinate(raw);
    if (!position) fail("A worksheet contains an invalid cell address.");
    const address = raw.replaceAll("$", "").toUpperCase();
    if (sheet.cells.has(address))
      fail("A worksheet contains duplicate cell addresses.");
    let value = val(n, "v");
    if (n.attrs.t === "s") {
      if (!/^\d+$/.test(value) || Number(value) >= book.shared.length)
        fail("A shared string reference is invalid.");
      value = book.shared[Number(value)];
    } else if (n.attrs.t === "inlineStr")
      value = all(n, "t").map(text).join("");
    const formula = child(n, "f");
    if (formula?.attrs.ref) {
      const range = region(formula.attrs.ref.replaceAll("$", "").toUpperCase());
      if (range)
        sheet.formulaRanges.push({
          ref: formula.attrs.ref,
          range,
          type: formula.attrs.t || "normal",
        });
      else
        sheet.uncheckedStructures.push(
          `Unresolved formula range at ${address}`,
        );
    }
    const style = resolvedCellStyle(
      book,
      sheet,
      address,
      n.attrs.s === undefined ? undefined : styleIndex(n.attrs.s),
    );
    sheet.cells.set(address, {
      value,
      position,
      formula: formula ? text(formula) : null,
      ...style,
    });
    sheet.maxRow = Math.max(sheet.maxRow, position.row);
  }
  sheet.rules = all(doc, "dataValidation").map((n) => {
    const ranges = (n.attrs.sqref || val(n, "sqref"))
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .map(region);
    return {
      type: n.attrs.type,
      ranges: ranges.filter(Boolean),
      unsupported:
        !ranges.length ||
        ranges.some((r) => !r) ||
        (n.namespace &&
          n.namespace !==
            "http://schemas.openxmlformats.org/spreadsheetml/2006/main"),
      formula: val(n, "formula1"),
      sqref: n.attrs.sqref || val(n, "sqref") || "",
    };
  });
  if (sheet.rules.length > 10000) fail("Too many data validation rules.");
  const protection = all(doc, "sheetProtection")[0];
  sheet.protection = protection ? { ...protection.attrs } : null;
  // CT_SheetProtection.sheet defaults to false; the mere presence of the tag
  // does not mean the sheet is protected.
  sheet.protectionActive = protection
    ? (booleanAttribute(protection.attrs.sheet) ??
      (protection.attrs.sheet === undefined ? false : null))
    : false;
  sheet.protected = sheet.protectionActive === true;
  sheet.merged = all(doc, "mergeCell")
    .map((n) => n.attrs.ref)
    .filter(Boolean);
  sheet.mergeRegions = [];
  for (const ref of sheet.merged) {
    const range = region(ref.replaceAll("$", "").toUpperCase());
    if (range) sheet.mergeRegions.push({ ref, range });
    else sheet.uncheckedStructures.push("Unresolved merged range");
  }
  sheet.headersFooters = [
    "oddHeader",
    "oddFooter",
    "evenHeader",
    "evenFooter",
    "firstHeader",
    "firstFooter",
  ].flatMap((kind) =>
    all(doc, kind).map((entry) => ({ kind, value: text(entry) })),
  );
  return sheet;
}
function optionsFor(book, sheet, formula, visited = new Set()) {
  const f = formula.trim().replace(/^=/, "");
  if (f.startsWith('"') && f.endsWith('"'))
    return f
      .slice(1, -1)
      .split(",")
      .map((s) => s.replaceAll('""', '"'));
  const scoped =
    book.names.find(
      (n) =>
        (n.name || "").toLowerCase() === f.toLowerCase() &&
        n.local === String(sheet.index),
    ) ||
    book.names.find(
      (n) =>
        (n.name || "").toLowerCase() === f.toLowerCase() && n.local === null,
    );
  if (scoped) {
    const key = `${sheet.index}:${f.toLowerCase()}`;
    if (visited.has(key)) return null;
    visited.add(key);
    return optionsFor(book, sheet, scoped.formula, visited);
  }
  let target = sheet,
    reference = f;
  const match = /^(?:'((?:[^']|'')+)'|([^!]+))!(.+)$/.exec(f);
  if (match) {
    target = book.sheets.find(
      (s) =>
        s.name.toLowerCase() ===
        (match[1]?.replaceAll("''", "'") || match[2]).toLowerCase(),
    );
    reference = match[3];
  }
  if (!target || /[\[\]()]/.test(reference)) return null;
  if (
    match &&
    book.names.some(
      (entry) => (entry.name || "").toLowerCase() === reference.toLowerCase(),
    )
  ) {
    return optionsFor(book, target, reference, visited);
  }
  const range = region(reference);
  if (
    !range ||
    (range.end.col - range.start.col + 1) *
      (range.end.row - range.start.row + 1) >
      LIMITS.resolvedOptions
  )
    return null;
  loadSheet(book, target);
  const out = [];
  for (let row = range.start.row; row <= range.end.row; row++)
    for (let col = range.start.col; col <= range.end.col; col++) {
      const address = column(col) + row,
        cell = target.cells.get(address);
      if (cell?.formula !== null && cell?.formula !== undefined) return null;
      if (coordinateAccess(book, target, address).reason.includes("FORMULA"))
        return null;
      out.push(cell?.value || "");
    }
  return out;
}
const location = (sheet, address) => safeText(sheet.name) + "!" + address;
export function checkWorkbook(
  bytes,
  {
    mapping = null,
    oldNames = [],
    filename = "workbook.xlsx",
    now = new Date(),
    maxCoordinates = 2000,
  } = {},
) {
  if (
    !Number.isInteger(maxCoordinates) ||
    maxCoordinates < 1 ||
    maxCoordinates > LIMITS.reportedCoordinates
  ) {
    fail("Coordinate report limit must be between 1 and 10,000.");
  }
  const book = parseBook(unzipWorkbook(bytes));
  const report = {
    tool: "vendor-preflight",
    version: "1.0.0",
    website: "https://vendorpreflight.com",
    filename: safeText(filename),
    checkedAt: now.toISOString(),
    mode: "OFFLINE_READ_ONLY",
    coverage: {
      blankAnswers: mapping
        ? "mapped question rows only"
        : "NOT_ASSESSED: explicit question/answer mapping required",
      dropdowns:
        "Populated non-formula cells with resolvable standard list rules; exact string matching.",
      oldNames: oldNames.length
        ? "Literal user-supplied text only"
        : "NOT_ASSESSED: no old customer names supplied",
      leakLayers: [
        "Worksheet cells and sheet names (including hidden sheets, rows and columns)",
        "Classic and threaded comments / authors",
        "Print headers and footers",
        "Document core, app and custom properties",
        "Threaded-comment person records",
      ],
      excluded: [
        "Images and embedded objects",
        "Formula evaluation and cached-formula accuracy",
        "Evidence, contractual or legal checks",
        "Excel rendering and repair checks",
      ],
    },
    findings: {
      blankAnswers: [],
      invalidDropdowns: [],
      uncheckedValidations: [],
      formulaCells: [],
      comments: [],
      metadata: [],
      hiddenSheets: [],
      hiddenRows: [],
      hiddenColumns: [],
      headersFooters: [],
      lockedAnswers: [],
      unwritableAnswers: [],
      oldNameMatches: [],
      placeholderMatches: [],
      externalLinks: [],
      unsupportedParts: [],
    },
    summary: {},
  };
  const f = report.findings,
    terms = oldNames.map((s) => s.trim().toLocaleLowerCase()).filter(Boolean);
  if (terms.length > 20 || terms.some((s) => s.length > 200))
    fail(
      "Use at most 20 old-name phrases, each no longer than 200 characters.",
    );
  const search = (value, where) => {
    if (terms.some((t) => value.toLocaleLowerCase().includes(t)))
      f.oldNameMatches.push(where);
    if (
      /\b(?:TODO|TBD|INSERT_CLIENT|REPLACE_ME)\b|\[(?:customer|client)\s*name\]/i.test(
        value,
      )
    ) {
      f.placeholderMatches.push(where);
    }
  };
  for (const sheet of book.sheets) {
    loadSheet(book, sheet);
    if (sheet.state !== "visible")
      f.hiddenSheets.push({
        sheet: safeText(sheet.name),
        state: safeText(sheet.state),
      });
    f.hiddenRows.push(
      ...sheet.hiddenRows.map((row) => ({ sheet: safeText(sheet.name), row })),
    );
    f.hiddenColumns.push(
      ...sheet.hiddenColumns.map(({ min, max }) => ({
        sheet: safeText(sheet.name),
        range: `${column(min)}:${column(max)}`,
      })),
    );
    for (const header of sheet.headersFooters) {
      f.headersFooters.push({ sheet: safeText(sheet.name), kind: header.kind });
      search(header.value, location(sheet, `[${header.kind}]`));
    }
    search(sheet.name, location(sheet, "[sheet name]"));
    const resolved = new Map();
    for (const rule of sheet.rules) {
      const options =
        rule.type === "list" && !rule.unsupported
          ? optionsFor(book, sheet, rule.formula)
          : null;
      resolved.set(rule, options);
      if (!options)
        f.uncheckedValidations.push({
          sheet: safeText(sheet.name),
          reason: rule.unsupported
            ? "Unsupported validation structure"
            : rule.type !== "list"
              ? "Non-list validation not evaluated"
              : "List formula or named range could not be resolved",
        });
    }
    sheet.resolvedRules = resolved;
    for (const [address, cell] of sheet.cells) {
      const where = location(sheet, address);
      search(cell.value, where);
      if (cell.formula !== null) {
        f.formulaCells.push(where);
        search(cell.formula, where + " [formula text]");
        continue;
      }
      if (!cell.value.trim()) continue;
      for (const rule of sheet.rules) {
        if (++book.budget.comparisons > LIMITS.comparisons)
          fail("Validation intersection complexity exceeds the checker limit.");
        const options = resolved.get(rule);
        if (!options) continue;
        if (
          rule.ranges.some((r) => contains(r, cell.position)) &&
          !options.includes(cell.value)
        ) {
          f.invalidDropdowns.push({
            location: where,
            reason: "Value is not an exact dropdown option",
            allowedOptionCount: options.length,
          });
          break;
        }
      }
    }
  }
  if (mapping) {
    const sheet = book.sheets.find((s) => s.name === mapping.sheet),
      qc = String(mapping.questionColumn || "").toUpperCase(),
      ac = String(mapping.answerColumn || "").toUpperCase(),
      first = mapping.firstRow ?? 1,
      last = mapping.lastRow ?? sheet?.maxRow;
    if (!sheet || !columnNumber(qc) || !columnNumber(ac) || qc === ac)
      fail(
        "Choose an existing sheet and distinct valid question and answer columns.",
      );
    if (
      !Number.isInteger(first) ||
      !Number.isInteger(last) ||
      first < 1 ||
      last < first ||
      last > 1048576 ||
      last - first >= 10000
    )
      fail("Mapped range must contain 1–10,000 rows.");
    let questions = 0;
    for (let row = first; row <= last; row++) {
      const question = sheet.cells.get(qc + row);
      if (!question?.value.trim() || question.formula !== null) continue;
      questions++;
      const address = ac + row,
        answer = sheet.cells.get(address);
      sheet.mappedCoordinates ??= new Set();
      sheet.mappedCoordinates.add(address);
      const access = coordinateAccess(book, sheet, address);
      if (!access.writable)
        f.unwritableAnswers.push({
          location: location(sheet, address),
          reason: access.reason,
        });
      if (access.reason === "LOCKED_CELL")
        f.lockedAnswers.push(location(sheet, address));
      if (access.reason === "FORMULA_OR_FORMULA_RANGE") continue;
      if (!(answer?.value || "").trim())
        f.blankAnswers.push(location(sheet, ac + row));
    }
    report.mapping = {
      sheet: safeText(sheet.name),
      questionColumn: qc,
      answerColumn: ac,
      firstRow: first,
      lastRow: last,
      questionRows: questions,
    };
  }
  for (const [part, source] of book.files)
    if (
      /^(?:xl\/comments|xl\/threadedComments\/)/i.test(part) ||
      /comment$/.test(book.partKinds.get(part) || "")
    ) {
      const doc = xml(source, book.budget);
      for (const n of [
        ...all(doc, "comment"),
        ...all(doc, "threadedComment"),
      ]) {
        const where =
          safeText(part) + "!" + safeText(n.attrs.ref || "[unknown cell]");
        f.comments.push({
          part: safeText(part),
          cell: safeText(n.attrs.ref || "unknown"),
        });
        search(text(n), where);
      }
      for (const n of all(doc, "author"))
        search(text(n), safeText(part) + " [comment author]");
    }
  for (const metadata of book.metadata) {
    f.metadata.push({ part: safeText(metadata.part), kind: metadata.kind });
    search(
      metadata.value,
      safeText(metadata.part) + " [" + metadata.kind + "]",
    );
  }
  for (const [part, source] of book.files)
    if (
      /^xl\/persons\//i.test(part) ||
      book.partKinds.get(part) === "comment-person"
    ) {
      const doc = xml(source, book.budget);
      for (const n of all(doc, "person")) {
        f.metadata.push({ part: safeText(part), kind: "comment-person" });
        search(
          Object.values(n.attrs).join(" "),
          safeText(part) + " [comment person]",
        );
      }
    }
  f.oldNameMatches = [...new Set(f.oldNameMatches)];
  f.placeholderMatches = [...new Set(f.placeholderMatches)];
  f.externalLinks = book.entryNames
    .filter((n) => /^xl\/externalLinks\//.test(n))
    .map(safeText);
  for (const [part, source] of book.files)
    if (/\.rels$/i.test(part)) {
      const relationships = xml(source, book.budget);
      if (
        all(relationships, "Relationship").some(
          (rel) => rel.attrs.TargetMode === "External",
        )
      )
        f.externalLinks.push(safeText(part));
    }
  f.externalLinks = [...new Set(f.externalLinks)];
  f.unsupportedParts = book.entryNames
    .filter((n) => /^xl\/(?:embeddings|pivotCache|charts|media)\//.test(n))
    .map(safeText);
  report.summary = {
    sheets: book.sheets.length,
    cells: book.budget.cells,
    compressedBytes: book.compressedBytes,
    expandedBytes: book.expandedBytes,
    ...Object.fromEntries(
      Object.entries(f).map(([name, items]) => [name, items.length]),
    ),
  };
  report.structure = book.sheets.map((sheet) => {
    const coordinates = [
      ...new Set([...sheet.cells.keys(), ...(sheet.mappedCoordinates || [])]),
    ];
    const listed = [];
    let observedWritableCount = 0;
    for (const address of coordinates) {
      const access = coordinateAccess(book, sheet, address);
      if (access.writable) observedWritableCount++;
      if (listed.length < maxCoordinates) listed.push(access);
    }
    return {
      sheet: safeText(sheet.name),
      visibility: sheet.state,
      sheetProtection: sheet.protection,
      protectionActive: sheet.protectionActive,
      passwordHashVerification:
        "NOT_PERFORMED; attributes reported without cracking or validating passwords",
      formulaRanges: sheet.formulaRanges.map(({ ref, type }) => ({
        ref,
        type,
      })),
      mergedRanges: sheet.merged,
      rowStyleDefaults: [...sheet.rowStyles].map(([row, style]) => ({
        row,
        style,
      })),
      columnStyleDefaults: sheet.columnStyles,
      listedCoordinates: listed,
      observedCoordinateCount: coordinates.length,
      observedWritableCount,
      omittedCoordinateCount: Math.max(0, coordinates.length - listed.length),
      coordinateCoverage:
        coordinates.length > maxCoordinates
          ? "PARTIAL_REPORT: coordinate list capped; counts cover observed/mapped positions"
          : "OBSERVED_AND_MAPPED_ONLY: uninstantiated blank grid not enumerated",
      uncheckedStructures: sheet.uncheckedStructures,
      dropdowns: sheet.rules.map((rule) => ({
        sqref: rule.sqref,
        type: rule.type,
        status: sheet.resolvedRules.get(rule) ? "RESOLVED" : "UNCHECKED",
        options: sheet.resolvedRules.get(rule) || null,
      })),
    };
  });
  const gradingRules = [
    ["oldNameMatches", 45, "A supplied prior-customer phrase remains"],
    ["comments", 20, "Classic or threaded comments remain"],
    ["hiddenSheets", 10, "Hidden or veryHidden worksheets remain"],
    ["hiddenRows", 5, "Hidden rows exist"],
    ["hiddenColumns", 5, "Hidden columns exist"],
    [
      "metadata",
      5,
      "Author, organization, custom or comment-person metadata exists",
    ],
    ["placeholderMatches", 15, "Placeholder text remains"],
    ["externalLinks", 10, "External workbook parts or relationships exist"],
    [
      "invalidDropdowns",
      15,
      "Populated values fail an exact supported dropdown",
    ],
    ["uncheckedValidations", 5, "Some validation rules could not be checked"],
  ];
  const deductions = gradingRules
    .filter(([key]) => f[key].length)
    .map(([key, points, reason]) => ({
      category: key,
      points,
      reason,
      count: f[key].length,
    }));
  const score = Math.max(
    0,
    100 - deductions.reduce((total, item) => total + item.points, 0),
  );
  report.hygiene = {
    score,
    grade:
      score >= 96
        ? "A+"
        : score >= 88
          ? "A"
          : score >= 76
            ? "B"
            : score >= 62
              ? "C"
              : score >= 45
                ? "D"
                : "F",
    method:
      "Deterministic presence-based heuristic, not a probability, safety certificate, security score or compliance result",
    deductions,
  };
  report.note =
    "Read-only indicators, not a certification that a workbook is safe to send. Raw cell values, metadata values and search phrases are omitted; resolved dropdown options and protection attributes are intentionally returned. File/sheet names and options can contain customer information. Keep reports local and review output before sharing with an MCP host.";
  return report;
}
