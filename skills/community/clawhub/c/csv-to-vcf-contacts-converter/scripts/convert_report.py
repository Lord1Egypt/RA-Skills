#!/usr/bin/env python3
"""The text convert_contacts.py prints: --inspect output and the conversion report."""
import os
from contacts_core import fallback_name

NAMES = {"vcf": "vCard 3.0", "vcf3": "vCard 3.0", "vcf4": "vCard 4.0", "vcf21": "vCard 2.1", "google": "Google CSV",
         "csv": "Google CSV", "outlook": "Outlook CSV", "xlsx": "Excel (.xlsx)"}


def inspect_text(contacts, info):
    out = [f"Read {len(contacts)} contacts."]
    out += [f"- {src}: {layout}" for src, layout in info["layouts"]]
    if info["mapping"]:
        out += ["", "Columns:"] + [f"- {src}: {orig!r} -> {field}" for src, orig, _, field in info["mapping"]]
    out += [f"Note: {n}" for n in info["notes"]]
    if info["skipped"]:
        out.append(f"Empty rows skipped: {len(info['skipped'])} ({', '.join(info['skipped'][:5])})")
    out += ["", "First contacts:"]
    for c in contacts[:5]:
        out.append(f"- {fallback_name(c)} | {c['org'] or '-'} | emails {', '.join(v for _, v in c['emails']) or '-'} | "
                   "phones " + (", ".join(f"{v} ({t or 'no type'})" for t, v in c["phones"]) or "-"))
    if info["warn"]:
        out += ["", f"Warnings ({len(info['warn'])}):"] + [f"- {w}" for w in info["warn"][:20]]
    return "\n".join(out)


def report_text(args, contacts, info, paths, overflow, lost):
    out = ["# Contacts converted", "",
           f"{len(contacts)} contacts from {', '.join(s for s, _ in info['layouts'])} to {NAMES[args.to]}: "
           + ", ".join(os.path.basename(p) for p in paths) + ".", ""]
    out += [f"- {src}: read as {layout}" for src, layout in info["layouts"]]
    if info["mapping"]:
        out += ["", "## Columns", "", "| File | Column | Read as |", "|---|---|---|"]
        out += [f"| {src} | {orig} | {field} |" for src, orig, _, field in info["mapping"]]
    out += ["", "## Check", ""]
    if lost:
        out.append(f"**{len(lost)} item(s) didn't carry over:** " + "; ".join(lost[:20]))
    else:
        out.append("Nothing lost: every name, email address and phone number in the input is in the output.")
    if args.phones == "international":
        out.append(f"{info['changed']} phone number(s) rewritten in international form (+...), reading numbers "
                   f"without a country code as {args.country.upper()}.")
    if overflow:
        moved = [f"{who}: {x}" for who, items in overflow for x in items]
        out += ["", f"Outlook has room for 3 emails and one phone per type; {len(moved)} item(s) went into Notes:"]
        out += [f"- {o}" for o in moved[:20]]
    photos = sum(1 for c in contacts if c["photo"])
    if photos and args.to in ("google", "csv", "outlook", "xlsx"):
        out.append(f"{photos} contact photo(s) can't go into a spreadsheet; convert to vCard to keep them.")
    if info["split"]:
        out.append(f"First and last names were taken from the full name for {info['split']} contact(s), "
                   "so phones can sort them.")
    if info["local"] and args.phones == "keep":
        out.append(f"{info['local']} phone number(s) have no country code: fine on a phone in that country; add "
                   "--phones international --country XX if they'll be dialled from abroad.")
    if info["noname"]:
        out.append(f"{info['noname']} contact(s) have no name or company; they are named after their email or phone.")
    if info["skipped"]:
        out.append(f"{len(info['skipped'])} empty row(s) skipped: {', '.join(info['skipped'][:10])}.")
    out += [f"- {n}" for n in info["notes"]]
    if info["warn"]:
        out += ["", "## To check", ""] + [f"- {w}" for w in info["warn"][:50]]
        if len(info["warn"]) > 50:
            out.append(f"- and {len(info['warn']) - 50} more")
    return "\n".join(out) + "\n"
