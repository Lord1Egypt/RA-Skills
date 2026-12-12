#!/usr/bin/env python3
"""Check whether an App Store search is still free to use as an app name.

Usage: name_check.py "sky map" --country us
Counts, in the first 25 App Store results, the apps whose name starts with the
search and the apps that have it elsewhere in the name. Uses Apple's public
iTunes Search API. No dependencies, no key.
"""
import argparse
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request


def normalize(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text).strip()


def position(name, term):
    """Return 'head', 'mid' or None for where the term sits in the name."""
    name, term = f" {normalize(name)} ", f" {normalize(term)} "
    index = name.find(term)
    if index < 0:
        return None
    return "head" if index == 0 else "mid"


def verdict(results, head, mid):
    if results < 5:
        return "check", "Too few results to judge. Look at the store by hand."
    if head:
        # New apps with 0 ratings counted down to #200. Depth shows one border: 0-2 rivals vs 3+.
        count = len(head)
        if count <= 2:
            return "taken, can fight", f"{count} app(s) start their name with it. New apps named with a search reach the top 10 about 16% of the time with up to 2 such rivals."
        return "taken, hard", f"{count} apps start their name with it. New apps named with a search reach the top 10 about 5% of the time with 3 or more such rivals, against 16% with up to 2."
    if len(mid) >= 2:
        return "free, crowded", f"Nobody starts with it, but {len(mid)} apps have it mid-name. New apps reach the top 10 about 5.5% of the time here, against 17% with none."
    if mid:
        return "free, one rival", "Nobody starts with it, and one app has it mid-name. New apps reach the top 10 about 10% of the time here, against 17% with none."
    return "free", "No app in the first 25 results has it in its name. Take it if people really search it."


# Storefront -> App Store language for the `lang` parameter. One app can carry a different name
# per language, so every search also asks for the storefront's default and keeps all the names:
# the default alone hides the Ukrainian name of an app in Ukraine, fr_ca alone hides English names
# in Canada. Copied from aso-keywords/cli/storefronts.py (NAME_LANGS).
STOREFRONT_LANG = {
    "ae": "ar_sa", "am": "ru_ru", "ar": "es_mx", "at": "de_de", "az": "ru_ru", "be": "nl_nl,fr_fr",
    "bh": "ar_sa", "bo": "es_mx", "ca": "fr_ca", "ch": "de_ch,fr_fr,it_it", "cl": "es_mx", "co": "es_mx",
    "cr": "es_mx", "cy": "el_gr", "cz": "cs_cz", "dk": "da_dk", "do": "es_mx", "dz": "ar_sa,fr_fr",
    "ec": "es_mx", "eg": "ar_sa", "fi": "fi_fi", "gr": "el_gr", "gt": "es_mx", "hn": "es_mx",
    "hr": "hr_hr", "hu": "hu_hu", "id": "id_id", "il": "he", "in": "hi_in", "jo": "ar_sa",
    "kg": "ru_ru", "kw": "ar_sa", "kz": "ru_ru,kk", "lb": "ar_sa,fr_fr", "lu": "fr_fr,de_de", "ma": "ar_sa,fr_fr",
    "mo": "zh_hk", "my": "ms_my,zh_cn", "no": "nb_no", "om": "ar_sa", "pa": "es_mx", "pe": "es_mx",
    "pk": "ur_pk", "pl": "pl_pl", "py": "es_mx", "qa": "ar_sa", "ro": "ro_ro", "sa": "ar_sa",
    "sg": "zh_cn", "si": "sl_si", "sk": "sk_sk", "sv": "es_mx", "th": "th_th", "tr": "tr_tr",
    "ua": "uk_ua,ru_ru", "uz": "ru_ru", "vn": "vi_vn",
}


def fetch(term, country, lang):
    params = {"term": term, "country": country, "media": "software", "limit": 25}
    if lang:
        params["lang"] = lang
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(f"https://itunes.apple.com/search?{query}", headers={"User-Agent": "app-name-check/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["results"]


def search(term, country):
    apps = {}
    for lang in [None, *filter(None, STOREFRONT_LANG.get(country, "").split(","))]:
        for app in fetch(term, country, lang):
            apps.setdefault(app["trackId"], {**app, "names": []})["names"].append(app["trackName"])
    return list(apps.values())


def row(place, app, term):
    """The app counts by its best name in any language, and that is the name shown."""
    ranked = {"head": 0, "mid": 1, None: 2}
    name = min(app["names"], key=lambda n: ranked[position(n, term)])
    return {"place": place, "name": name, "ratings": app.get("userRatingCount", 0), "in_name": position(name, term)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("term")
    parser.add_argument("--country", default="us", help="two-letter App Store country code")
    args = parser.parse_args()
    try:
        apps = search(args.term, args.country.lower())
    except Exception as error:
        sys.exit(f"Could not reach the iTunes Search API: {error}")
    rows = [row(i + 1, a, args.term) for i, a in enumerate(apps)]
    head = [r for r in rows if r["in_name"] == "head"]
    mid = [r for r in rows if r["in_name"] == "mid"]
    call, why = verdict(len(rows), head, mid)
    print(json.dumps({"term": args.term, "country": args.country.upper(), "results": len(rows), "starts_with_it": len(head), "mid_name": len(mid), "call": call, "why": why, "named_apps": head + mid, "first_place": rows[0] if rows else None}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
