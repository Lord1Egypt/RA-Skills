#!/usr/bin/env python3
"""Check the hreflang tags of a page: codes, self reference and return links.
Python 3.8 or newer, no packages needed.

Usage: python3 hreflang_check.py https://example.com/page/ [--delay 1]
"""
import argparse
import re
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

UA = "Mozilla/5.0 (compatible; hreflang-check/1.0)"
# ISO 639-1 languages and ISO 3166-1 alpha-2 regions
LANGUAGES = set((
    "aa ab ae af ak am an ar as av ay az ba be bg bi bm bn bo br bs ca ce ch co cr cs cu cv "
    "cy da de dv dz ee el en eo es et eu fa ff fi fj fo fr fy ga gd gl gn gu gv ha he hi ho "
    "hr ht hu hy hz ia id ie ig ii ik io is it iu ja jv ka kg ki kj kk kl km kn ko kr ks ku "
    "kv kw ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mr ms mt my na nb nd ne ng nl nn "
    "no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc sd se sg sh si sk sl "
    "sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn to tr ts tt tw ty ug uk ur uz ve "
    "vi vo wa wo xh yi yo za zh zu "
).split())
REGIONS = set((
    "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO "
    "BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ "
    "DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP "
    "GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG "
    "KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML "
    "MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE "
    "PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL "
    "SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM "
    "US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW "
).split())
HINTS = {"uk": "use GB for the United Kingdom", "eu": "the EU is not a country, use one tag per language or country",
         "en": "EN is not a country, use GB", "la": "LA is Laos, not Latin America: use es or one tag per country"}


class Head(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.tags, self.canonical, self.robots = base, [], "", ""

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "").strip() for k, v in attrs}
        if tag == "base" and a.get("href"):
            self.base = urljoin(self.base, a["href"])
        elif tag == "meta" and a.get("name", "").lower() == "robots":
            self.robots = a.get("content", "").lower()
        elif tag == "link" and a.get("href"):
            rel = a.get("rel", "").lower().split()
            if "alternate" in rel and a.get("hreflang"):
                self.tags.append((a["hreflang"], a["href"], urljoin(self.base, a["href"])))
            elif "canonical" in rel and not self.canonical:
                self.canonical = urljoin(self.base, a["href"])


def same(a, b):
    return a.split("#")[0] == b.split("#")[0]


def read(url):
    """Return (status, final address, list of (code, href, address), canonical, noindex)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=20) as res:
            status, final, headers = res.status, res.geturl(), res.headers
            text = res.read(5_000_000).decode(headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, url, [], "", False
    except (OSError, ValueError, LookupError) as err:
        return str(err)[:80], url, [], "", False
    p = Head(final)
    p.feed(text)
    for line in headers.get_all("Link") or []:
        for href, rest in re.findall(r"<([^>]+)>([^<]*)", line):
            code = re.search(r'hreflang="?([\w-]+)', rest)
            if code and "alternate" in rest:
                p.tags.append((code.group(1), href, urljoin(final, href)))
    noindex = "noindex" in p.robots or "noindex" in " ".join(headers.get_all("X-Robots-Tag") or []).lower()
    return status, final, p.tags, p.canonical, noindex


def code_problem(code):
    if code.lower() == "x-default":
        return ""
    parts = code.split("-")
    if "_" in code:
        return "underscore instead of a hyphen"
    if parts[0].lower() not in LANGUAGES:
        hint = " (a region alone is not allowed)" if parts[0].upper() in REGIONS else ""
        return f"unknown language {parts[0]}{hint}"
    rest = parts[1:]
    if rest and len(rest[0]) == 4 and rest[0].isalpha():
        rest = rest[1:]
    if len(rest) > 1:
        return "too many parts"
    if rest and (rest[0].upper() not in REGIONS or rest[0].lower() in ("uk", "eu")):
        return f"unknown region {rest[0]}" + (f": {HINTS[rest[0].lower()]}" if rest[0].lower() in HINTS else "")
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url")
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between two requests (default 1)")
    args = ap.parse_args()
    status, final, tags, canonical, noindex = read(args.url)
    if status != 200:
        sys.exit(f"The page could not be read: {status}")
    print(f"{final}\n{len(tags)} hreflang tags\n")
    problems = []
    if not tags:
        sys.exit("No hreflang tags in the HTML or in the HTTP header. They can also stand in the XML sitemap.")
    if noindex:
        problems.append("The page itself is noindex, so its hreflang tags have no effect.")
    if canonical and not same(canonical, final):
        problems.append(f"The canonical names another page: {canonical}")
    if not any(same(u, final) for _, _, u in tags):
        problems.append("The page does not list itself. Every version has to name itself as well.")
    seen = {}
    for code, href, url in tags:
        if not re.match(r"https?://", href):
            problems.append(f"{code}: the address is not complete: {href}")
        if code_problem(code):
            problems.append(f"{code}: {code_problem(code)}")
        if seen.get(code.lower(), url) != url:
            problems.append(f"{code}: used for two addresses")
        seen.setdefault(code.lower(), url)
    if "x-default" not in seen:
        print("NOTE  no x-default. It is optional and names the page for everybody else.")
    checked = {}
    for code, _, url in tags:
        if same(url, final):
            print(f"SELF  {code:10} {url}")
            continue
        if url not in checked:
            if checked:
                time.sleep(args.delay)
            checked[url] = read(url)
        s, f, back, canon, no = checked[url]
        errors = []
        if s != 200:
            errors.append(f"answers with {s}" if isinstance(s, int) else f"could not be read ({s})")
        else:
            if not same(f, url):
                errors.append(f"redirects to {f}")
            if no:
                errors.append("is noindex")
            if canon and not same(canon, f):
                errors.append(f"canonical names {canon}")
            if not any(same(u, final) for _, _, u in back):
                errors.append("has no link back to this page")
        print(f"{'FAIL' if errors else 'OK':5} {code:10} {url}" + (" : " + ", ".join(errors) if errors else ""))
        problems += [f"{code}: {url} {e}" for e in errors]
    print("\n" + (f"{len(problems)} problem(s):\n- " + "\n- ".join(problems) if problems else "No problems found."))


if __name__ == "__main__":
    main()
