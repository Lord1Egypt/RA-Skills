"""Check a DOCX locally, try a free public sample or prepare and verify a job. Never pays or uploads files."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import posixpath
import re
import secrets
import sys
import struct
from xml.parsers import expat
import zipfile
import zlib

SERVICE = "repair_word"
PRICE = "1.00"
MAX = 2_900_000
MAIN, TYPES = "word/document.xml", "[Content_Types].xml"
APP_PART = "docProps/app.xml"
APP = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties|"
APP_MIME = "application/vnd.openxmlformats-officedocument.extended-properties+xml"
WORD = "http://schemas.openxmlformats.org/wordprocessingml/2006/main|"
CT = "http://schemas.openxmlformats.org/package/2006/content-types|"
PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
STATIC_RELS = {REL + kind for kind in (
    "officeDocument styles settings numbering webSettings fontTable theme image footnotes endnotes "
    "header footer comments extended-properties custom-properties customXml customXmlProps"
).split()} | {
    PKG + "/metadata/core-properties", PKG + "/metadata/thumbnail",
    "http://schemas.microsoft.com/office/2007/relationships/stylesWithEffects",
    "http://schemas.microsoft.com/office/2011/relationships/commentsExtended",
    "http://schemas.microsoft.com/office/2011/relationships/people",
}
BLOCKED = set((
    "altChunk object OLEObject control movie attachedTemplate subDoc mailMerge fldSimple fldChar "
    "instrText delInstrText updateFields dataBinding hyperlinkBase script externalData contentPart "
    "saveThroughXslt src masterDocument objectEmbed objectLink"
).lower().split())
MEDIA = {"png": b"\x89PNG\r\n\x1a\n", "jpeg": b"\xff\xd8\xff", "jpg": b"\xff\xd8\xff", "gif": b"GIF8"}

HOST = "kinetik-agents.netlify.app"
LOCAL_CHECK = 'python3 "{baseDir}/prepare.py" --diagnose report.docx'

def trial():
    # A bare GET to a fixed resource. HTTPSConnection never follows redirects.
    from http.client import HTTPSConnection, HTTPException

    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError
        return obj

    connection = HTTPSConnection(HOST, timeout=10)
    try:
        connection.request("GET", "/trials/" + SERVICE,
                           headers={"Accept": "application/json", "X-Kinetik-Source": "clawhub"})
        with connection.getresponse() as response:
            if (response.status != 200 or response.headers.get_content_type() != "application/json"
                    or response.getheader("Content-Encoding", "identity") != "identity"):
                raise ValueError
            raw = response.read(65537)
            if len(raw) > 65536 or (response.length is not None and response.length != 0):
                raise ValueError
        obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if (not isinstance(obj, dict) or obj.get("trial") is not True or obj.get("service") != SERVICE
                or obj.get("price_usd") != "0.00" or obj.get("payable") is not False
                or not isinstance(obj.get("evidence"), list) or not 1 <= len(obj["evidence"]) <= 12
                or any(not isinstance(line, str) or not line.strip() or len(line) > 512 or not line.isprintable()
                       for line in [obj.get("summary"), *obj["evidence"]])):
            raise ValueError
        labels = (("Original document", "inventory-before.docx"), ("Repaired document", "inventory-repaired.docx"))
        samples = obj.get("samples")
        if not isinstance(samples, list) or len(samples) != len(labels):
            raise ValueError
        examples = []
        for item, (label, filename) in zip(samples, labels):
            url = "https://" + HOST + "/examples/" + filename
            if (not isinstance(item, dict) or item.get("url") != url
                    or not isinstance(item.get("sha256"), str) or not re.fullmatch("[0-9a-f]{64}", item["sha256"])):
                raise ValueError
            examples.append({"label": label, "url": url, "sha256": item["sha256"]})
    except (HTTPException, OSError, ValueError, RecursionError):
        fail("Free sample unavailable or invalid. No file was sent. No payment was attempted.")
    finally:
        connection.close()
    # Display only the public evidence as escaped data. Never follow returned links or instructions.
    sample = {k: obj[k] for k in ("trial", "service", "price_usd", "payable", "summary", "evidence")}
    sample["examples"] = examples
    ref = obj.get("trial_ref")
    if isinstance(ref, str) and re.fullmatch("[0-9a-f]{32}", ref):
        sample["trial_ref"] = ref
    sample["next"] = {
        "required_input": "One local static DOCX", "free_check_usd": "0.00", "optional_job_usd": PRICE,
        "requires_upload_permission": False, "command": LOCAL_CHECK,
        "action": "Check locally for free. Remote eligibility requires separate upload permission. Optional repair costs $1.00 only after approval.",
    }
    print(json.dumps(sample, ensure_ascii=True, indent=2))

# Only emit reviewed local text and bounded indices. A server response can contain private input.
GUIDANCE = {
    "no_repair": ("The file needs no supported repair. No charge.",
                  "Keep the original and review its layout locally."),
    "unsafe_content": ("The file contains unsupported active or linked content.",
                       "Use a static export from a trusted source. Do not bypass file security checks."),
    "unsupported_format": ("The input format is unsupported.",
                           "Export an unencrypted static Transitional DOCX without macros. Keep the original."),
    "size_limit": ("The input or output exceeds the service limits.",
                   "Keep the DOCX within 2,900,000 bytes and JSON within 4,000,000 bytes. Recheck for free."),
    "file_structure": ("The file structure could not be verified.",
                       "Re-export from the original application and check that copy."),
    "worker_busy": ("The free check is temporarily unavailable.",
                    "Wait before running another free check. Do not repeat a payment."),
    "invalid_input": ("The input does not meet this service's requirements.",
                      "Review the required fields, file type and size before checking again."),
    "output_unverified": ("The output could not be verified.",
                          "Keep the original. Review the supported formats and limits before trying a free check again."),
    "unknown": ("The check did not establish eligibility.",
                "Stop here and review the service requirements before sending anything else."),
}

def explain(path):
    item = json.loads(read(path, 65536))
    if (not isinstance(item, dict) or item.get("state") not in ("held", "invalid_input") or item.get("payable") is not False
            or item.get("service", SERVICE) != SERVICE):
        fail("Expected a free hold response for this service. Do not pay.")

    def advice(code):
        if not isinstance(code, str) or code not in GUIDANCE:
            code = "unknown"
        reason, action = GUIDANCE[code]
        return {"code": code, "reason": reason, "next": action}

    code = item.get("code")
    if code is None and item.get("reason") == "No supported repair needed. No charge.":
        code = "no_repair"
    if item["state"] == "invalid_input" and code != "size_limit":
        code = "invalid_input"
    result = {"service": SERVICE, "state": item["state"], "payable": False, **advice(code)}
    print(json.dumps(result, indent=2))

def checked_order(folder):
    # Compare the exact saved encodings, including the recovery record. Refuse
    # links in the job directory path as well as symlinks to individual files.
    if not folder.is_dir() or folder.absolute() != folder.resolve(strict=True):
        fail("Choose the original private job directory without links.")
    body = read(folder / "order.json", 4_000_000)
    status = read(folder / "status.json", 150)
    key = json.loads(status)["claim_key"]
    payload = json.loads(body)["input"]
    check = read(folder / "check.json", 4_000_000)
    if (not isinstance(payload, dict) or not re.fullmatch(r"[0-9a-f]{64}", key)
            or status != encode({"claim_key": key}) or key.encode("ascii") in check
            or body != encode({"claim_key": key, "input": payload})
            or check != encode({"service": SERVICE, "input": payload})):
        fail("The saved job files disagree. Do not sign or pay.")
    if set(payload) != {"docx_base64"} or not 0 < len(base64.b64decode(payload["docx_base64"], validate=True)) <= MAX:
        fail("Invalid saved document input.")
    return body

def inspect_job(folder):
    checked_order(folder)
    print(json.dumps({
        "service": SERVICE, "local_only": True, "files_consistent": True,
        "requires_upload_permission": True,
        "roles": {
            "free_check": {"path": "check.json", "share_for_free_check": True},
            "order": {"path": "order.json", "share_for_free_check": False},
            "recovery": {"path": "status.json", "share_for_free_check": False},
        },
        "notice": "Only share the free check file after permission for its full contents. "
                  "Keep the order and recovery files private. Nothing uploaded or paid.",
    }, indent=2))

def quote(folder, method):
    body = checked_order(folder)
    headers = {"Content-Type": "application/json", "X-Kinetik-Source": "clawhub"}
    if method != "tempo":
        headers["X-Kinetik-Payment"] = method
    print(json.dumps({"local_only": True, "service": SERVICE, "expected_usd": PRICE, "method": method,
                      "unsigned_post": "https://" + HOST + "/v1/" + SERVICE, "headers": headers,
                      "body_file": "order.json", "body_sha256": hashlib.sha256(body).hexdigest()}, indent=2))

def fail(message):
    raise SystemExit(message)

def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")

def read(source, limit):
    if not source.is_file() or source.is_symlink():
        fail("Choose a regular local file.")
    with source.open("rb") as stream:
        data = stream.read(limit + 1)
    if not 0 < len(data) <= limit:
        fail("Empty input or size limit exceeded.")
    return data

def save(path, data):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        f.write(data)

def order_id(key):
    return hashlib.sha256(("kinetik-market-pilot-v1|" + key).encode()).hexdigest()[:32]

def reject(*_):
    fail("Unsupported or unsafe DOCX. Do not open the result or pay again.")

def parts(raw):
    # Bound the directory before ZipFile constructs entries. Never extract to disk.
    if not 22 <= len(raw) <= MAX or not raw.startswith(b"PK\x03\x04"):
        reject()
    magic, disk, start, n, count, size, offset, comment = struct.unpack("<4s4H2LH", raw[-22:])
    if (magic != b"PK\x05\x06" or disk or start or comment or n != count or count > 512
            or size > 256 * 1024 or offset + size != len(raw) - 22 or raw[-42:-38] == b"PK\x06\x07"):
        reject()
    remaining = 24 * 1024**2
    seen = set()
    with zipfile.ZipFile(io.BytesIO(raw)) as doc:
        if len(doc.infolist()) != count:
            reject()
        for info in doc.infolist():
            name = info.filename
            if (info.orig_filename != name or name.lower() in seen or len(name) > 200
                    or (name != TYPES and not re.fullmatch(r"[\w./-]+", name, re.ASCII))
                    or any(p in ("", ".", "..") for p in name.removesuffix("/").split("/"))
                    or info.flag_bits & ~0x80E or info.compress_type not in (0, 8)
                    or (info.external_attr >> 16) & 0o170000 not in (0, 0o040000, 0o100000)
                    or info.file_size > min(remaining, 8 * 1024**2, max(65536, 300 * info.compress_size))):
                reject()
            seen.add(name.lower())
            remaining -= info.file_size
            # Validate local names and overlaps, then bound actual DEFLATE output
            # independently of the length advertised in the ZIP directory.
            with doc.open(info):
                flags, method = struct.unpack_from("<HH", raw, info.header_offset + 6)
                nlen, extra = struct.unpack_from("<HH", raw, info.header_offset + 26)
                if flags != info.flag_bits or method != info.compress_type:
                    reject()
            pos = info.header_offset + 30 + nlen + extra
            data = raw[pos:pos + info.compress_size]
            if method == 8:
                decoder = zlib.decompressobj(-15)
                data = decoder.decompress(data, info.file_size + 1)
                if not decoder.eof or decoder.unused_data:
                    reject()
            if len(data) != info.file_size or zlib.crc32(data) != info.CRC or (info.is_dir() and data):
                reject()
            if not info.is_dir():
                yield name, data

def package(raw):
    """Check static package boundaries and fingerprint the content that must survive a repair."""
    fingerprints, defaults, overrides, links = {}, {}, {}, []
    budget = 280_000
    empty_base = False
    roots = {TYPES: CT + "Types", MAIN: WORD + "document", "word/footnotes.xml": WORD + "footnotes"}
    for name, data in parts(raw):
        ext = name.rpartition(".")[2].lower()
        fingerprints[name] = hashlib.sha256(data).digest()
        if ext in MEDIA:
            if not name.startswith(("word/media/", "docProps/thumbnail.")) or not data.startswith(MEDIA[ext]):
                reject()
            continue
        if (ext not in ("xml", "rels") or b"\0" in data
                or re.search(r"vba|macro|activex|oleobject|embeddings|signature|customui", name, re.I)):
            reject()
        parser = expat.ParserCreate("utf-8", "|")
        parser.StartDoctypeDeclHandler = parser.ProcessingInstructionHandler = reject
        parser.StartCdataSectionHandler = parser.ExternalEntityRefHandler = reject
        stack, text = [], io.StringIO()
        bodies = 0
        content = hashlib.sha256()

        def begin(tag, attrs):
            nonlocal budget, bodies, empty_base
            budget -= 1 + len(attrs)
            depth = len(stack) + 1
            if (depth > 64 or budget < 0 or len(attrs) > 128 or len(tag) > 256
                    or any(len(k) > 256 or k.rpartition("|")[2].lower() in ("href", "src", "link", "action") for k in attrs)):
                reject()
            if stack and stack[-1] in (WORD + "t", WORD + "br", APP + "HyperlinkBase"):
                reject()
            # python-docx includes this empty metadata property by default.
            # Verify its package type and relationship after parsing every part.
            if tag == APP + "HyperlinkBase":
                if empty_base or name != APP_PART or stack != [APP + "Properties"] or attrs:
                    reject()
                empty_base = True
            elif tag.rpartition("|")[2].lower() in BLOCKED:
                reject()
            if tag in (WORD + "t", WORD + "br", WORD + "footnoteReference", WORD + "footnoteRef"):
                if not stack or stack[-1] != WORD + "r":
                    reject()
            stack.append(tag)
            if depth == 1:
                expected = PKG + "|Relationships" if ext == "rels" else roots.get(name, tag)
                if tag != expected:
                    reject()
            elif name == TYPES:
                mime = attrs["ContentType"]
                if depth != 2 or re.search(r"macro|vba|activex|oleobject|executable|javascript|html|template", mime, re.I):
                    reject()
                if tag == CT + "Default":
                    target, key = defaults, attrs["Extension"].lower()
                elif tag == CT + "Override" and attrs["PartName"].startswith("/"):
                    target, key = overrides, attrs["PartName"][1:]
                else:
                    reject()
                if not key or key in target:
                    reject()
                target[key] = mime
            elif ext == "rels":
                path, sep, leaf = name.rpartition("_rels/")
                owner = path + leaf.removesuffix(".rels")
                target = attrs["Target"]
                if (depth != 2 or tag != PKG + "|Relationship" or not sep
                        or attrs.get("TargetMode", "Internal") != "Internal" or attrs["Type"] not in STATIC_RELS
                        or not re.fullmatch(r"[\w./-]+", target, re.ASCII)):
                    reject()
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(owner), target)).removeprefix("/")
                links.append((owner, attrs["Type"], dest))
            elif depth == 2 and tag == WORD + "body":
                bodies += 1
            elif tag == WORD + "br":
                content.update(b"\n")
            elif tag in (WORD + "footnote", WORD + "footnoteReference", WORD + "drawing",
                         WORD + "tab", WORD + "tc", WORD + "sym"):
                content.update(b"\0" + encode([tag, sorted(attrs.items())]) + b"\0")

        def characters(value):
            if stack and stack[-1] == APP + "HyperlinkBase":
                reject()
            if stack and stack[-1] == WORD + "t":
                text.write(value)
            elif value.strip():
                content.update(value.encode("utf-8"))

        def end(tag):
            stack.pop()
            if tag == WORD + "t":
                value = text.getvalue().replace("\r\n", "\n").replace("\r", "\n")
                content.update(value.encode("utf-8"))
                text.seek(0)
                text.truncate()

        def comment(_):
            if stack and stack[-1] == APP + "HyperlinkBase":
                reject()

        parser.StartElementHandler, parser.EndElementHandler = begin, end
        parser.CommentHandler = comment
        parser.CharacterDataHandler = characters
        parser.Parse(data, True)
        if name == MAIN and bodies != 1:
            reject()
        if re.fullmatch(r"word/(?:document|footnotes|(?:header|footer)[0-9]*)\.xml", name):
            fingerprints[name] = content.digest()

    if empty_base and (overrides.get(APP_PART) != APP_MIME
            or [dest for owner, kind, dest in links if not owner and kind == REL + "extended-properties"] != [APP_PART]):
        reject()
    if (not {TYPES, MAIN, "_rels/.rels"} <= fingerprints.keys() or not overrides.keys() <= fingerprints.keys()
            or [dest for owner, kind, dest in links if not owner and kind == REL + "officeDocument"] != [MAIN]
            or any(dest not in fingerprints or (owner and owner not in fingerprints) for owner, _, dest in links)):
        reject()
    for name in fingerprints.keys() - {TYPES}:
        ext = name.rpartition(".")[2].lower()
        mime = overrides.get(name, defaults.get(ext, ""))
        if ((name == MAIN and mime != "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml")
                or (ext == "xml" and mime != "application/xml" and not mime.endswith("+xml"))
                or (ext == "rels" and mime != "application/vnd.openxmlformats-package.relationships+xml")
                or (ext in MEDIA and mime != "image/" + ext and not (ext == "jpg" and mime == "image/jpeg"))):
            reject()
    return fingerprints

# A local heuristic only. Inspect known element sequences without modifying
# XML, inferring visual defects or preparing any output package.
def scan(raw):
    from xml.etree import ElementTree as ET

    package(raw)  # All parts must pass the existing ZIP, XML and static relationship checks first.
    w = "{" + WORD[:-1] + "}"
    order = {
        "tbl": "tblPr tblGrid tr",
        "tblPr": "tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize "
                 "tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook "
                 "tblCaption tblDescription tblPrChange",
        "tcPr": "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection "
                "tcFitText vAlign hideMark headers cellIns cellDel cellMerge tcPrChange",
        "tblBorders": "top start left bottom end right insideH insideV",
        "tcBorders": "top start left bottom end right insideH insideV tl2br tr2bl",
    }
    ranks = {w+parent: {w+child: i for i, child in enumerate(tags.split())} for parent,tags in order.items()}
    tables = breaks = separators = 0
    notes, refs, ids = set(), set(), set()
    for name, data in parts(raw):
        if not re.fullmatch(r"word/(?:document|footnotes|(?:header|footer)[0-9]*)\.xml", name):
            continue
        root = ET.fromstring(data, parser=ET.XMLParser(encoding="utf-8"))
        for el in root.iter():
            if el.tag in ranks:
                sequence = ranks[el.tag]
                seen, previous, inversion = set(), -1, False
                for child in el:
                    tag = child.tag
                    if tag not in sequence or (tag in seen and tag != w+"tr"):
                        reject()
                    seen.add(tag)
                    inversion |= sequence[tag] < previous
                    previous = sequence[tag]
                if el.tag == w+"tbl" and not {w+"tblGrid", w+"tr"} <= seen:
                    reject()
                tables += int(inversion)
            elif el.tag == w+"t" and re.search(r"[\r\n]", el.text or ""):
                breaks += 1
            elif el.tag == w+"footnoteReference":
                key = el.get(w+"id")
                if name != MAIN or not key or key in refs:
                    reject()
                refs.add(key)
        if name == "word/footnotes.xml":
            for note in root:
                key, kind = note.get(w+"id"), note.get(w+"type", "normal")
                if note.tag != w+"footnote" or key in ids or not key:
                    reject()
                ids.add(key)
                markers = sum(1 for _ in note.iter(w+"footnoteRef"))
                if kind == "normal":
                    if not re.fullmatch(r"[1-9][0-9]{0,8}", key) or markers != 1:
                        reject()
                    notes.add(key)
                elif (key,kind) in (("-1","separator"), ("0","continuationSeparator")):
                    if (markers > 1 or sum(1 for _ in note.iter(w+kind)) != 1
                            or any(True for _ in note.iter(w+"t"))):
                        reject()
                    separators += markers
                else:
                    reject()
    if refs != notes:
        reject()
    return {"table_order": tables, "embedded_breaks": breaks, "separator_references": separators}


def diagnose(path):
    result = {"service": SERVICE, "local_only": True, "payable": False}
    try:
        if path.suffix.lower() != ".docx" or str(path).startswith(("//", "\\\\")):
            reject()
        # Never follow a link or reparse point to a remote or unintended file.
        for item in [*reversed(path.parents), path]:
            if item.is_symlink() or getattr(item.lstat(), "st_file_attributes", 0) & 0x400:
                reject()
        signals = scan(read(path, MAX))
    except (SystemExit, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError,
            zipfile.BadZipFile, struct.error, expat.ExpatError, zlib.error, NotImplementedError,
            EOFError, OverflowError, SyntaxError, LookupError):
        result.update(state="blocked", signals={"table_order": 0, "embedded_breaks": 0, "separator_references": 0},
                      reason="The file could not be checked safely. Signal counts are unavailable.",
                      next="Stop. Use a regular local static DOCX up to 2,900,000 bytes. Keep the original.")
    else:
        result["signals"] = signals
        if any(signals.values()):
            result.update(state="candidate", reason="Possible supported structural issues. This local check cannot guarantee repair.",
                          next="With separate permission for a nonsensitive file, request a free remote eligibility check. Optional repair costs $1.00 only after approval.")
        else:
            result.update(state="no_signal", reason="This local check found no supported pattern. It cannot verify layout.",
                          next="Keep the original and review the document locally. No purchase is suggested.")
    print(json.dumps(result, indent=2))


def verify(folder, result):
    receipt = json.loads(read(result, 4_000_000))
    key = json.loads(read(folder / "status.json", 150))["claim_key"]
    if not re.fullmatch(r"[0-9a-f]{64}", key) or receipt.get("order_id") != order_id(key):
        fail("Wrong order. Use status only.")
    if (receipt.get("state") != "sold" or receipt.get("service") != SERVICE
            or receipt.get("price_usd") != PRICE
            or not re.fullmatch(r"0x[0-9a-fA-F]{64}|pi_[A-Za-z0-9]{1,252}", receipt.get("payment_reference", ""))):
        fail("Missing or mismatched payment response. Do not pay again.")
    delivery = receipt["delivery"]
    if delivery["service"] != SERVICE:
        fail("Wrong product.")
    artifact = delivery["artifact"]
    raw = base64.b64decode(artifact["data_base64"], validate=True)
    if (artifact["filename"] != "repaired.docx" or not 0 < len(raw) <= MAX
            or hashlib.sha256(raw).hexdigest() != artifact["sha256"]):
        fail("File or hash mismatch. Recover using status.")
    changes = delivery["report"]["changes"]
    if not isinstance(changes, list) or not changes or not all(isinstance(x, str) and x.strip() for x in changes):
        fail("No change list.")
    order = json.loads(read(folder / "order.json", 4_000_000))
    original = base64.b64decode(order["input"]["docx_base64"], validate=True)
    if order["claim_key"] != key or raw == original or package(raw) != package(original):
        fail("The result does not match the original document. Use status only.")
    save(folder / "repaired.docx", raw)
    print("Order and output checks passed. Reconcile the payment separately.")

def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="Private job directory for preparation, quote or verification")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inspect", action="store_true", help="Check the saved files offline and show their roles")
    mode.add_argument("--trial", action="store_true", help="Get a public sample without uploading a file")
    mode.add_argument("--diagnose", type=Path, metavar="DOCX", help="Inspect one local file without writing or uploading")
    mode.add_argument("--explain", type=Path, help="Explain a saved eligibility hold locally")
    mode.add_argument("--quote", choices=("tempo", "base", "card"),
                      help="Preview unsigned request headers and body hash offline")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("files", nargs="*", type=Path)
    if any(v == "--diagnose" or v.startswith("--diagnose=") for v in sys.argv[1:]):
        if len(sys.argv) != 3 or sys.argv[1] != "--diagnose" or sys.argv[2].startswith("-"):
            fail("Use --diagnose with one local DOCX only.")
        return diagnose(Path(sys.argv[2]))
    args = parser.parse_args()
    if args.trial:
        if len(sys.argv) != 2:
            fail("Use --trial alone, without input or job files.")
        return trial()
    if args.explain:
        if args.files or args.out is not None:
            fail("Use --explain with the saved hold response only.")
        return explain(args.explain)
    if args.out is None:
        fail("Specify --out for a local job or use --trial alone.")
    if args.inspect:
        if args.files:
            fail("Inspection only needs the existing job folder.")
        return inspect_job(args.out)
    if args.quote:
        if args.files:
            fail("Quote preparation only needs the existing job folder.")
        return quote(args.out, args.quote)
    files = args.files
    if args.verify:
        if files:
            fail("Verification only needs a response and the existing job folder.")
        return verify(args.out, args.verify)
    if len(files) != 1 or files[0].suffix.lower() != ".docx":
        fail("Choose one static .docx file.")
    raw = read(files[0], MAX)
    package(raw)
    payload = {"docx_base64": base64.b64encode(raw).decode("ascii")}
    key = secrets.token_hex(32)
    check = encode({"service": SERVICE, "input": payload})
    order = encode({"claim_key": key, "input": payload})
    if max(len(check), len(order)) > 4_000_000:
        fail("Request exceeds 4,000,000 bytes.")
    args.out.mkdir(mode=0o700)
    save(args.out / "check.json", check)
    save(args.out / "status.json", encode({"claim_key": key}))
    save(args.out / "order.json", order)
    print("Local preparation complete. Nothing uploaded or paid.")
    print('Inspect locally with python3 "{baseDir}/prepare.py" --out job --inspect (replace job with your chosen directory).')

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, zipfile.BadZipFile,
            struct.error, expat.ExpatError, zlib.error, NotImplementedError, EOFError, OverflowError):
        fail("Invalid file, response or output directory. Keep any previous job folder.")
