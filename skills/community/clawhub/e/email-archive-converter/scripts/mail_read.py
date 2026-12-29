"""Read email archives: MBOX (Gmail Takeout, Thunderbird, Apple Mail export), single .eml files, folders of .eml
and zips of either. Yields dicts with decoded headers, a plain-text body, attachments and threading keys.
Standard library only."""
import email
import email.policy
import email.utils
import hashlib
import mailbox
import os
import re
import zipfile
from datetime import timezone
from html.parser import HTMLParser

FROM_ESC = re.compile(rb"(?m)^>(>*From )")  # mboxrd/mboxo: body lines ">From " were escaped when the mbox was written
SUBJ_PREFIX = re.compile(r"^\s*((re|fw|fwd|aw|wg|tr|rv|sv|vs|antw|r|i)\s*(\[\d+\])?\s*:\s*)+", re.I)


class _Text(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "blockquote", "hr", "section"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.href = [], 0, None

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "title"):
            self.skip += 1
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag == "li":
            self.out.append("- ")
        if tag == "a":
            self.href = dict(attrs).get("href")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "title") and self.skip:
            self.skip -= 1
        if tag == "a" and self.href and self.href.startswith("http"):
            self.out.append(f" ({self.href})")
            self.href = None
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


def html_to_text(h):
    p = _Text()
    try:
        p.feed(h)
    except Exception:  # malformed HTML: keep what we have
        pass
    t = re.sub(r"[ \t\u00a0]+", " ", "".join(p.out))
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", t).strip()


def _walk(msg):
    """Like Message.walk(), but doesn't descend into attached emails (message/rfc822)."""
    yield msg
    if msg.is_multipart() and msg.get_content_type() != "message/rfc822":
        for p in msg.get_payload():
            yield from _walk(p)


def _addrs(v):
    return [a.lower() for _, a in email.utils.getaddresses([str(v)]) if a] if v else []


def _addr_list(v):
    return ", ".join(f"{n} <{a}>" if n and a else (a or n) for n, a in email.utils.getaddresses([str(v)]) if n or a) if v else ""


def _body(msg):
    plain = html = None
    for part in _walk(msg):
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        ct = part.get_content_type()
        try:
            content = part.get_content()
        except (LookupError, ValueError, AssertionError):
            payload = part.get_payload(decode=True) or b""
            content = payload.decode("latin-1", "replace")
        if not isinstance(content, str):
            continue
        if ct == "text/plain" and plain is None:
            plain = content
        elif ct == "text/html" and html is None:
            html = content
    if plain and plain.strip():
        return plain.replace("\r\n", "\n").strip(), html
    return (html_to_text(html) if html else ""), html


def _attachments(msg):
    out = []
    for part in _walk(msg):
        if part.is_multipart():
            continue
        disp = part.get_content_disposition()
        name = part.get_filename()
        if disp != "attachment" and not (disp == "inline" and name) and not (name and part.get_content_maintype() != "text"):
            continue
        data = part.get_payload(decode=True) or b""
        name = name or f"attachment{len(out) + 1}"
        out.append({"name": re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip() or "attachment", "type": part.get_content_type(),
                    "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "data": data,
                    "inline": disp == "inline"})
    return out


def parse_message(raw, source, depth=0):
    msg = email.message_from_bytes(raw, policy=email.policy.default) if isinstance(raw, bytes) else raw
    fwd = []
    for part in _walk(msg):
        inner = part.get_payload() if part.get_content_type() == "message/rfc822" else None
        if inner and depth < 5:  # a forwarded email attached whole: read it as an email of its own
            fwd.append(parse_message(inner[0] if isinstance(inner, list) else inner, source, depth + 1))
    get = lambda h: str(msg.get(h, "") or "")  # noqa: E731
    try:
        dt = email.utils.parsedate_to_datetime(get("Date"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    except (TypeError, ValueError, IndexError):
        dt = None
    body, html = _body(msg)
    subj = re.sub(r"\s+", " ", get("Subject")).strip()
    refs = re.findall(r"<[^>]+>", get("References")) + re.findall(r"<[^>]+>", get("In-Reply-To"))
    mid = get("Message-ID").strip()
    labels = [l.strip() for l in get("X-Gmail-Labels").split(",") if l.strip()]
    return {"date": dt, "date_raw": get("Date"), "from": _addr_list(msg.get("From")), "to": _addr_list(msg.get("To")),
            "from_pairs": [(n, a.lower()) for n, a in email.utils.getaddresses([get("From")]) if a],
            "from_addrs": _addrs(msg.get("From")), "to_addrs": _addrs(msg.get("To")) + _addrs(msg.get("Cc")), "forwarded": fwd,
            "cc": _addr_list(msg.get("Cc")), "subject": subj or "(no subject)", "message_id": mid, "refs": refs,
            "labels": labels, "body": body, "html": html, "attachments": _attachments(msg), "source": source,
            "size": len(raw) if isinstance(raw, bytes) else 0,
            "thread_subject": SUBJ_PREFIX.sub("", subj).strip().lower()}


def _from_bytes_of_mbox(path):
    box = mailbox.mbox(path, factory=None, create=False)
    for key in box.iterkeys():
        try:
            raw = box.get_bytes(key)
        except Exception as e:  # damaged message in the middle of a big mbox
            yield None, f"{os.path.basename(path)} message {key}: {e}"
            continue
        yield FROM_ESC.sub(rb"\1", raw), f"{os.path.basename(path)}#{key}"


def _looks_mbox(head):
    return head.startswith(b"From ") or head.startswith(b"\nFrom ")


def iter_raw(paths):
    """Yield (raw_bytes_or_None, source_label_or_error) for every message in the given files and folders."""
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    yield from iter_raw([os.path.join(root, f)])
            continue
        low = p.lower()
        if zipfile.is_zipfile(p) and not low.endswith((".eml", ".mbox")):
            z = zipfile.ZipFile(p)
            for info in z.infolist():
                n = info.filename.lower()
                if info.is_dir():
                    continue
                if n.endswith(".eml"):
                    yield z.read(info), f"{os.path.basename(p)}:{info.filename}"
                elif n.endswith(".mbox") or "mbox" in os.path.basename(n):
                    tmp = os.path.join(os.path.dirname(os.path.abspath(p)), f".tmp-{os.getpid()}.mbox")
                    with open(tmp, "wb") as out:
                        with z.open(info) as src:
                            while True:
                                b = src.read(1 << 20)
                                if not b:
                                    break
                                out.write(b)
                    try:
                        yield from _from_bytes_of_mbox(tmp)
                    finally:
                        os.remove(tmp)
            continue
        with open(p, "rb") as f:
            head = f.read(200)
        if low.endswith(".mbox") or _looks_mbox(head):
            yield from _from_bytes_of_mbox(p)
        elif low.endswith((".eml", ".msg.eml", ".txt")) or re.match(rb"^[\w-]+:", head):
            if low.endswith(".msg"):
                yield None, f"{os.path.basename(p)}: Outlook .msg files aren't supported; save as .eml or export to mbox"
            else:
                yield open(p, "rb").read(), os.path.basename(p)
        elif low.endswith((".pst", ".ost", ".msg")):
            yield None, (f"{os.path.basename(p)}: Outlook {os.path.splitext(low)[1]} files aren't supported; "
                         "open them in Outlook and save messages as .eml, or import into Thunderbird and export mbox")
