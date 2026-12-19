"""Try a free public sample or prepare and verify a job offline. Never pays or uploads files."""
import argparse
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import sys
import stat
import struct
import warnings
import zipfile
import zlib

SERVICE = "rescue_carousel"
PRICE = "0.25"
MAX = 2_900_000
CANVASES = {"4:5": (1080, 1350), "1:1": (1080, 1080), "1.91:1": (1080, 566)}
FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}

HOST = "kinetik-agents.netlify.app"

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
        samples = obj.get("samples")
        url = "https://" + HOST + "/examples/carousel-4x5.zip"
        if (not isinstance(samples, list) or len(samples) != 1 or not isinstance(samples[0], dict)
                or samples[0].get("url") != url or not isinstance(samples[0].get("sha256"), str)
                or not re.fullmatch("[0-9a-f]{64}", samples[0]["sha256"])):
            raise ValueError
    except (HTTPException, OSError, ValueError, RecursionError):
        fail("Free sample unavailable or invalid. No file was sent. No payment was attempted.")
    finally:
        connection.close()
    # Display public evidence as data. Labels and actions are defined locally.
    sample = {k: obj[k] for k in ("trial", "service", "price_usd", "payable", "summary", "evidence")}
    sample["examples"] = [{"label": "Three ordered JPEG files", "url": url, "sha256": samples[0]["sha256"]}]
    ref = obj.get("trial_ref")
    if isinstance(ref, str) and re.fullmatch("[0-9a-f]{32}", ref):
        sample["trial_ref"] = ref
    sample["next"] = {
        "required_input": "One to ten ordered JPEG, PNG or WebP stills. Each must be at most 24 megapixels and 16,384 pixels per side. Both original and prepared sets must fit 2,900,000 bytes each.",
        "free_check_usd": "0.00", "optional_job_usd": PRICE, "requires_upload_permission": False,
        "command": 'python3 "{baseDir}/prepare.py" --out job first.jpg second.png',
        "remote_check_requires_permission": True, "free_check_url": "https://" + HOST + "/v1/check",
        "action": "Substitute your own local files. Prepare privately with Pillow 10.3+ for free. Only with permission, POST job/check.json containing all re-encoded images for free eligibility. The optional $0.25 carousel requires separate approval.",
    }
    print(json.dumps(sample, ensure_ascii=True, indent=2))

# Only emit reviewed local text and bounded indices. A server response can contain private input.
GUIDANCE = {
    "unsafe_content": ("The file contains unsupported active or linked content.",
                       "Use a static export from a trusted source. Do not bypass file security checks."),
    "unsupported_format": ("The input format is unsupported.",
                           "Export single-frame JPEG, PNG or WebP images. Check the full ordered set again."),
    "size_limit": ("The input or output exceeds the service limits.",
                   "Keep each set within 2,900,000 bytes and JSON within 4,000,000 bytes. Recheck for free."),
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
    if item["state"] == "invalid_input" and code != "size_limit":
        code = "invalid_input"
    result = {"service": SERVICE, "state": item["state"], "payable": False, **advice(code)}
    if "slides" in item:
        slides = item["slides"]
        if (not isinstance(slides, list) or not 1 <= len(slides) <= 10
                or any(type(i) is not int or not 1 <= i <= 10 for i in slides) or len(set(slides)) != len(slides)):
            fail("Invalid slide positions. Recheck the original set.")
        result["slides"] = sorted(slides)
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
    images, kb = payload.get("images"), payload.get("max_kb")
    if (set(payload) != {"images", "aspect", "max_kb"} or payload["aspect"] not in CANVASES
            or not isinstance(images, list) or not 1 <= len(images) <= 10 or type(kb) is not int or not 1 <= kb <= 1024):
        fail("Invalid saved carousel input.")
    remaining = MAX
    for i, image in enumerate(images, 1):
        if (not isinstance(image, dict) or set(image) != {"name", "data_base64"}
                or image["name"] not in {f"slide-{i:02d}.{ext}" for ext in FORMATS.values()}):
            fail("Invalid saved slide entry.")
        size = len(base64.b64decode(image["data_base64"], validate=True))
        if not 0 < size <= remaining:
            fail("Invalid saved slide size.")
        remaining -= size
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

class PreparedBuffer(io.BytesIO):
    def __init__(self, limit):
        super().__init__()
        self.limit = limit

    def write(self, data):
        if self.tell() + len(data) > self.limit:
            fail("Prepared images exceed 2,900,000 bytes. Choose smaller exports.")
        return super().write(data)

def pixels(src):
    # Render the orientation and color profile before discarding metadata.
    ImageOps.exif_transpose(src, in_place=True)
    alpha = src.has_transparency_data
    profile = src.info.get("icc_profile")
    if src.mode in ("I;16", "I"):
        if alpha:
            fail("Export transparent 16-bit artwork as an 8-bit RGBA PNG first.")
        src = src.point(lambda v: v / 257 + 0.5).convert("L")
    color = src.convert("RGBA") if alpha else src
    if profile:
        rgb = src.getchannel("L") if src.mode == "LA" else color
        if rgb.mode not in ("L", "RGB", "CMYK"):
            rgb = rgb.convert("RGB")
        converted = ImageCms.profileToProfile(
            rgb, ImageCms.ImageCmsProfile(io.BytesIO(profile)), ImageCms.createProfile("sRGB"), outputMode="RGB"
        )
        if alpha:
            converted.putalpha(color.getchannel("A"))
        color = converted
    # A fresh image carries no EXIF, XMP, comments, location or embedded thumbnails.
    clean = Image.new("RGBA" if alpha else "RGB", color.size)
    clean.paste(color if color.mode == clean.mode else color.convert(clean.mode))
    return clean

def image_bytes(raw, expected=None, limit=MAX):
    formats = ("JPEG",) if expected else tuple(FORMATS)
    with warnings.catch_warnings():
        warnings.simplefilter("error", UserWarning)
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(raw), formats=formats) as src:
            kind = src.format
            if min(src.size) < 1 or max(src.size) > 16384 or src.width * src.height > 24_000_000:
                fail("Each image must be at most 24 MP and 16,384 pixels per side.")
            if (kind not in formats or getattr(src, "n_frames", 1) != 1
                    or getattr(src, "custom_mimetype", None) == "image/apng"
                    or (kind == "WEBP" and raw[12:16] == b"VP8X" and raw[20] & 2)):
                fail("Only single JPEG, PNG or WebP stills are supported.")
            if ((kind == "JPEG" and not raw.endswith(b"\xff\xd9"))
                    or (kind == "PNG" and not raw.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82"))
                    or (kind == "WEBP" and int.from_bytes(raw[4:8], "little") + 8 != len(raw))):
                fail("Incomplete image or unexpected trailing data.")
            if expected and src.size != expected:
                fail("Wrong slide dimensions. Recover using status.")
            src.verify()
        # verify() alone does not decode JPEG pixel data.
        with Image.open(io.BytesIO(raw), formats=formats) as src:
            src.load()
            if expected:
                if src.format != "JPEG" or src.size != expected or src.getexif().get(274, 1) != 1:
                    fail("Invalid slide format, dimensions or orientation.")
                return
            with pixels(src) as clean:
                out = PreparedBuffer(limit)
                options = {"JPEG": {"quality": 92, "optimize": True},
                           "PNG": {"compress_level": 6}, "WEBP": {"lossless": True}}
                clean.save(out, kind, **options[kind])
                return FORMATS[kind], out.getvalue()

def verify_slides(raw, order, report):
    images, kb = order["images"], order["max_kb"]
    canvas = CANVASES[order["aspect"]]
    if not isinstance(images, list) or not 1 <= len(images) <= 10 or type(kb) is not int or not 1 <= kb <= 1024:
        fail("Unexpected original order limits.")
    expected = [f"{i+1:02d}.jpg" for i in range(len(images))]
    if report is not None and (
            report["aspect"] != order["aspect"] or (report["width"], report["height"]) != canvas
            or report["max_kb"] != kb or len(report["items"]) != len(images)):
        fail("Slide report does not match the order.")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if (z.namelist() != expected or z.comment or z.infolist()[0].header_offset != 0
                or sum(item.file_size for item in z.infolist()) > MAX):
            fail("Unexpected slide names, sequence or total size.")
        for i, item in enumerate(z.infolist()):
            if (item.orig_filename != expected[i] or not 0 < item.file_size <= kb * 1000
                    or stat.S_IFMT(item.external_attr >> 16) not in (0, stat.S_IFREG)
                    or item.flag_bits & 1 or item.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                fail("Unexpected slide entry or size.")
            with z.open(item) as stream:
                data = stream.read(kb * 1000 + 1)
            if len(data) != item.file_size:
                fail("Incomplete slide.")
            image_bytes(data, canvas)
            if report is not None:
                row = report["items"][i]
                if (row["index"] != i + 1 or row["file"] != expected[i] or row["output_bytes"] != len(data)
                        or row["sha256"] != hashlib.sha256(data).hexdigest()):
                    fail("Slide bytes do not match the report.")

def verify(folder, result):
    receipt = json.loads(read(result, 4_000_000))
    key = json.loads(read(folder / "status.json", 150))["claim_key"]
    if not re.fullmatch(r"[0-9a-f]{64}", key) or receipt.get("order_id") != order_id(key):
        fail("Wrong order. Use status only.")
    if (receipt.get("state") != "sold" or receipt.get("service") != SERVICE
            or receipt.get("price_usd") != PRICE
            or not re.fullmatch(r"0x[0-9a-fA-F]{64}", receipt.get("payment_reference", ""))):
        fail("Missing or mismatched payment response. Do not pay again.")
    delivery = receipt["delivery"]
    if delivery["service"] != SERVICE:
        fail("Wrong product.")
    artifact = delivery["artifact"]
    raw = base64.b64decode(artifact["data_base64"], validate=True)
    if (artifact["filename"] != "carousel.zip" or not 0 < len(raw) <= MAX
            or hashlib.sha256(raw).hexdigest() != artifact["sha256"]):
        fail("File or hash mismatch. Recover using status.")
    order = json.loads(read(folder / "order.json", 4_000_000))
    if order["claim_key"] != key:
        fail("Order and recovery key disagree.")
    verify_slides(raw, order["input"], delivery.get("report"))
    save(folder / "carousel.zip", raw)
    print("Order and output checks passed. Reconcile the payment separately.")

def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--out", type=Path, help="Private job directory for preparation, quote or verification")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inspect", action="store_true", help="Check the saved files offline and show their roles")
    mode.add_argument("--trial", action="store_true", help="Get a public sample without uploading a file")
    mode.add_argument("--explain", type=Path, help="Explain a saved eligibility hold locally")
    mode.add_argument("--quote", choices=("tempo", "base"),
                      help="Preview unsigned request headers and body hash offline")
    mode.add_argument("--verify", type=Path)
    parser.add_argument("--aspect", choices=CANVASES, default="4:5")
    parser.add_argument("--max-kb", type=int, default=1024)
    parser.add_argument("files", nargs="*", type=Path)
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

    # Only local image work needs Pillow. Trials and unsigned previews use the standard library.
    global Image, ImageCms, ImageOps
    try:
        from PIL import Image, ImageCms, ImageFile, ImageOps
    except ImportError:
        fail("Use a Python environment with Pillow 10.3+ and color management available.")
    if not hasattr(Image.Image, "has_transparency_data"):
        fail("Use a Python environment with Pillow 10.3+.")
    Image.MAX_IMAGE_PIXELS = 24_000_000
    ImageFile.LOAD_TRUNCATED_IMAGES = False
    try:
        process(args)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        fail("Each image must be at most 24 megapixels.")
    except ImageCms.PyCMSError:
        fail("Could not verify the image color profile.")

def process(args):
    files = args.files
    if args.verify:
        if files:
            fail("Verification only needs a response and the existing job folder.")
        return verify(args.out, args.verify)
    if not 1 <= len(files) <= 10 or not 1 <= args.max_kb <= 1024:
        fail("Use 1 to 10 still images and a JPEG limit of 1 to 1024 KB.")
    remaining = cleaned_remaining = MAX
    items = []
    for i, f in enumerate(files, 1):
        raw = read(f, remaining)
        remaining -= len(raw)
        ext, cleaned = image_bytes(raw, limit=cleaned_remaining)
        cleaned_remaining -= len(cleaned)
        items.append({"name": f"slide-{i:02d}.{ext}", "data_base64": base64.b64encode(cleaned).decode("ascii")})
    payload = {"images": items, "aspect": args.aspect, "max_kb": args.max_kb}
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
    except (OSError, ValueError, TypeError, KeyError, IndexError, EOFError, AttributeError,
            SyntaxError, OverflowError, struct.error, RecursionError, zipfile.BadZipFile,
            UserWarning, zlib.error, RuntimeError):
        fail("Invalid file, response or output directory. Keep any previous job folder.")
