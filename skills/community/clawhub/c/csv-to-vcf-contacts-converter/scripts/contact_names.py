#!/usr/bin/env python3
"""Splitting a full name into first, middle and last name, and telling businesses from people."""
import re

PREFIXES = {"mr", "mrs", "ms", "miss", "mx", "dr", "prof", "sir", "dame", "rev"}
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "phd", "md", "esq"}
BUSINESS = re.compile(r"^the\s|\b(ltd|limited|llc|inc|plc|gmbh|sarl|sas|corp|co\.|& co|company|associates|partners|"
                      r"services|solutions|group|café|cafe|restaurant|bakery|salon|clinic|surgery|school|church|club)\b", re.I)
PARTICLES = {"van", "von", "de", "da", "del", "della", "di", "du", "la", "le", "der", "den", "ter", "bin", "al", "dos", "das"}


def split_name(c):
    """A contact with only a full name ('Anna Smith', 'Smith, Anna', 'Dr Ana de la Cruz') gets first/last names,
    which phones sort by and CSV layouts need."""
    fn = c["fn"].strip()
    if not fn or c["given"] or c["family"] or re.search(r"[@()\d/]", fn):  # 'Plumber (emergency)' is a label
        return False
    if fn.lower() == c["org"].strip().lower() or BUSINESS.search(fn):  # a business, not a person
        c["org"] = c["org"] or fn
        if "X-ABShowAs:COMPANY" not in c["extra"]:
            c["extra"].append("X-ABShowAs:COMPANY")  # iPhone and Mac list it under the company name
        return False
    if fn.count(",") == 1 and len(fn.split(",")[1].split()) <= 2:
        last, first = [x.strip() for x in fn.split(",")]
        c["family"], c["given"], c["fn"] = last, first, f"{first} {last}"  # phones show FN: 'Anna Smith'
        return True
    toks = fn.split()
    if toks and toks[0].lower().strip(".") in PREFIXES and len(toks) > 1:
        c["prefix"] = toks.pop(0)
    if len(toks) > 1 and toks[-1].lower().strip(".,") in SUFFIXES:
        c["suffix"] = toks.pop().strip(",")
    if len(toks) == 1:
        c["given"] = toks[0]
    elif toks:
        i = next((k for k in range(1, len(toks) - 1) if toks[k].lower() in PARTICLES), len(toks) - 1)
        c["given"], c["middle"], c["family"] = toks[0], " ".join(toks[1:i]), " ".join(toks[i:])
    return True
