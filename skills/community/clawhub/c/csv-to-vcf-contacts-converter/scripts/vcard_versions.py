#!/usr/bin/env python3
"""vCard 2.1 and 4.0 output, made from the vCard 3.0 text that contacts_core.write_vcard produces.

2.1 is for older phones and older Outlook versions: no escaped commas, bare type names (TEL;CELL), and text
that isn't plain ASCII written as UTF-8 quoted-printable. 4.0 (RFC 6350) is for newer apps: lower-case types,
ANNIVERSARY, and photos as data: URIs. Standard library only.
"""
import re
from contacts_core import fold


def _unfold(text):
    return [x for x in re.sub(r"\r\n[ \t]", "", text).split("\r\n") if x]


def _parts(line):
    head, _, value = line.partition(":")
    bits = head.split(";")
    return bits[0], bits[1:], value


def _types(params):
    types, rest = [], []
    for p in params:
        k, eq, v = p.partition("=")
        if eq and k.upper() == "TYPE":
            types += [x for x in v.split(",") if x]
        elif not eq:
            types.append(k)
        else:
            rest.append(p)
    return types, rest


def _plain(value):
    """3.0 escaping to plain text, keeping the escaped ';' that 2.1 also uses inside structured values."""
    return re.sub(r"\\([\\,nN])", lambda m: "\n" if m.group(1) in "nN" else m.group(1), value)


def _qp(text):
    """UTF-8 quoted-printable with soft line breaks, as vCard 2.1 phones expect."""
    out, line = [], ""
    for b in text.replace("\r\n", "\n").encode("utf-8"):
        ch = chr(b)
        piece = ch if (33 <= b <= 126 and ch != "=") or ch == " " else ("=0D=0A" if ch == "\n" else f"={b:02X}")
        if len(line) + len(piece) > 73:
            out.append(line + "=")
            line = ""
        line += piece
    if line.endswith(" "):
        line = line[:-1] + "=20"
    return "\r\n".join(out + [line])


def to_21(text):
    lines = []
    for line in _unfold(text):
        name, params, value = _parts(line)
        if name == "PRODID":
            continue
        if name == "VERSION":
            lines.append("VERSION:2.1")
            continue
        types, rest = _types(params)
        rest = ["ENCODING=BASE64" if p.upper() == "ENCODING=B" else "VALUE=URL" if p.upper() == "VALUE=URI" else p
                for p in rest]
        if name == "PHOTO" and "ENCODING=BASE64" in rest:
            kind = next((t for t in types), "JPEG")
            data = "\r\n ".join(value[i:i + 74] for i in range(0, len(value), 74))
            lines.append(f"PHOTO;ENCODING=BASE64;TYPE={kind.upper()}:\r\n {data}\r\n")
            continue
        if name not in ("BEGIN", "END", "PHOTO", "URL"):
            value = _plain(value)
        head = ";".join([name] + [t.upper() for t in types] + rest)
        if re.search(r"[^\x20-\x7e]", value):
            lines.append(head + ";CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:" + _qp(value))
        else:
            lines.append(head + ":" + value)
    return "\r\n".join(lines) + "\r\n"


def to_40(text):
    lines = []
    for line in _unfold(text):
        name, params, value = _parts(line)
        if name == "VERSION":
            value = "4.0"
        elif name == "X-ANNIVERSARY":
            name = "ANNIVERSARY"
        types, rest = _types(params)
        types = [t.lower() for t in types if t.upper() != "INTERNET"]
        if name == "PHOTO":
            if any(p.upper() == "ENCODING=B" for p in rest):
                kind = (types[0] if types else "jpeg").lower()
                value, types = f"data:image/{kind};base64,{value}", []
            rest = []
        head = name + (";TYPE=" + ",".join(dict.fromkeys(types)) if types else "") + "".join(";" + p for p in rest)
        lines.append(fold(f"{head}:{value}"))
    return "\r\n".join(lines) + "\r\n"
