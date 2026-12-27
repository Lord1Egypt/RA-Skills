#!/usr/bin/env python3
"""Check a contacts file before importing it, and confirm nothing was lost from the originals.

    python check_contacts.py merged.vcf [--list] [--against google.csv iphone.vcf --country GB]

Checks a .vcf for the problems that make imports fail or come out wrong: cards not closed, missing VERSION or
FN (some apps drop those cards), lines over 75 bytes, text that isn't UTF-8, and leftover quoted-printable
encoding. Also reads .csv files. --list prints every contact with its emails and phones. --against compares with
the original files and lists any email, phone, website, address or note that isn't in the checked file.
Prints VALID when there are no errors. Standard library only.
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contacts_core import display_name
from dedupe_contacts import load, lost_check


def check_vcf(raw):
    errors, warnings = [], []
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return ["not UTF-8 text: Google and Apple may garble accented names"], []
    lines = text.replace("\r\n", "\n").split("\n")
    if "\n" in text and "\r\n" not in text:
        warnings.append("lines end with LF only; the standard asks for CRLF (most apps cope)")
    depth, n, card = 0, 0, []
    for i, ln in enumerate(lines, 1):
        u = ln.upper()
        if len(ln.encode("utf-8")) > 75 and len(warnings) < 20:
            warnings.append(f"line {i} is longer than 75 bytes (not folded)")
        if u.startswith("BEGIN:VCARD"):
            if depth:
                errors.append(f"line {i}: a new card starts before the previous one ends")
            depth, n, card = 1, n + 1, []
        elif u.startswith("END:VCARD"):
            if not depth:
                errors.append(f"line {i}: END:VCARD without BEGIN")
            names = {x.split(";")[0].split(":")[0].split(".")[-1].upper() for x in card}
            if "VERSION" not in names:
                errors.append(f"card {n}: no VERSION")
            if "FN" not in names and not any(x.startswith("VERSION:2.1") for x in card):
                errors.append(f"card {n}: no FN (display name); some apps skip the card")
            if "QUOTED-PRINTABLE" in " ".join(card).upper() and any(x.startswith("VERSION:3") or x.startswith("VERSION:4") for x in card):
                warnings.append(f"card {n}: quoted-printable encoding in a vCard 3.0/4.0 (only 2.1 allows it)")
            depth = 0
        elif depth:
            card.append(ln)
    if depth:
        errors.append("the last card has no END:VCARD (file cut short?)")
    if not n:
        errors.append("no BEGIN:VCARD found")
    return errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--against", nargs="+", help="the original files, to confirm nothing was lost")
    ap.add_argument("--country", default="US")
    a = ap.parse_args()
    raw = open(a.file, "rb").read()
    errors, warnings = ([], [])
    if a.file.lower().endswith((".vcf", ".vcard")):
        errors, warnings = check_vcf(raw)
    contacts, files = load([a.file])
    print(f"== {a.file}: {files[0][1]}, {len(contacts)} contact(s)")
    if a.against:
        originals, _ = load(a.against)
        missing, counts = lost_check(originals, contacts, a.country)
        if missing:
            for k, v in missing.items():
                errors.append(f"{len(v)} {k} from the originals missing: {', '.join(map(str, v[:5]))}")
        else:
            print("Nothing lost: " + ", ".join(f"{v} {k}" for k, v in counts.items() if v) + " from the originals are all here")
    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("WARNING", w)
    if a.list:
        for c in sorted(contacts, key=lambda c: (display_name(c) or c["org"]).lower()):
            bits = [v for _, v in c["emails"]] + [v for _, v in c["phones"]]
            print(f"  {display_name(c) or c['org'] or '(no name)'}" + (f" ({c['org']})" if c["org"] and display_name(c) else "")
                  + (": " + ", ".join(bits) if bits else ""))
    print("VALID" if not errors else "PROBLEMS FOUND")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
