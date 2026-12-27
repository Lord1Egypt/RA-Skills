#!/usr/bin/env python3
"""Reading spreadsheet column names: what each header means, and names for headers the shared reader misses."""
import re
from contacts_csv import GENERIC

ALIASES = [  # headers the shared reader doesn't know, read as: (pattern on the lower-cased header, new header)
    (r"\bmob\b|\bmob\.? ?no|mobile no", "Mobile"),
    (r"landline|telephone|\btel\b|fax|whatsapp|contact no", "{} Phone"),
    (r"^(business|firm|practice|shop|store|brand|account)$", "Company"), (r"suburb|locality", "City"),
    (r"^(salutation|prefix|honorific)$", "Notes ({})"),
]
NAMEISH = re.compile(r"customer|client|member|person|people|attendee|guest|student|patient|employee|owner|parent|"
                     r"player|supplier|vendor|volunteer|subscriber|recipient|who", re.I)
NOT_NAME = re.compile(r"\b(id|no|number|code|type|since|card|status|count|date|ref)\b|#", re.I)


def aliased(head, body, mapping):
    """Give headers the shared reader would miss a name it knows; find the name column if none is named."""
    out = list(head)
    for i, h in enumerate(head):
        if mapping.get(h.lower()) or field_of(h):
            continue
        for pat, new in ALIASES:
            if re.search(pat, h.lower()):
                out[i] = new.format(h)
                break
    if not any(field_of(h) in ("fn", "given", "family") for h in out):
        cols = [i for i, h in enumerate(out) if not field_of(h) and not mapping.get(head[i].lower())]
        named = [i for i in cols if NAMEISH.search(head[i]) and not NOT_NAME.search(head[i])]
        for i in named[:1] or [i for i in cols if _texty(body, i)][:1]:
            out[i] = "Name"
    return out


def _texty(body, i):
    vals = [r[i].strip() for r in body if i < len(r) and r[i].strip()]
    return bool(vals) and sum(bool(re.fullmatch(r"[^\d@]{2,}", v)) for v in vals) > len(vals) * 0.7


def field_of(header):
    hl = header.strip().lower()
    return next((f for p, f in GENERIC if re.search(p, hl)), None)


PLAIN = {"fn": "full name", "given": "first name", "family": "last name", "middle": "middle name", "emails": "email",
         "phones": "phone", "org": "company", "title": "job title", "dept": "department", "street": "street address",
         "city": "city", "region": "state/region", "code": "postcode", "country": "country", "note": "notes",
         "bday": "birthday", "urls": "website", "nickname": "nickname", "cats": "groups/labels"}
