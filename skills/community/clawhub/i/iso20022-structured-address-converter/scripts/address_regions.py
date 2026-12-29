"""Town, region and district rules used by address_parse: UK and Irish counties, Japanese prefectures, Chinese
provinces and districts, Italian province codes, 'Town (Region)', and Hong Kong districts. Standard library only.

refine_town(f, parts, ctry, said_hk, plain, street_re, building_re) -> parts, notes
Moves a region that was read as the town into CtrySubDvsn and takes the town from the line before it."""
import re

UK_COUNTIES = set("""AVON|BEDFORDSHIRE|BERKSHIRE|BUCKINGHAMSHIRE|CAMBRIDGESHIRE|CHESHIRE|CLEVELAND|CORNWALL|CUMBRIA|CUMBERLAND|
DERBYSHIRE|DEVON|DORSET|COUNTY DURHAM|CO DURHAM|EAST SUSSEX|WEST SUSSEX|ESSEX|GLOUCESTERSHIRE|HAMPSHIRE|HEREFORDSHIRE|
HERTFORDSHIRE|HUNTINGDONSHIRE|ISLE OF WIGHT|KENT|LANCASHIRE|LEICESTERSHIRE|LINCOLNSHIRE|MIDDLESEX|NORFOLK|NORTHAMPTONSHIRE|
NORTHUMBERLAND|NORTH YORKSHIRE|SOUTH YORKSHIRE|WEST YORKSHIRE|EAST YORKSHIRE|EAST RIDING OF YORKSHIRE|NOTTINGHAMSHIRE|
OXFORDSHIRE|RUTLAND|SHROPSHIRE|SOMERSET|STAFFORDSHIRE|SUFFOLK|SURREY|TYNE AND WEAR|WARWICKSHIRE|WEST MIDLANDS|
WILTSHIRE|WORCESTERSHIRE|GREATER MANCHESTER|MERSEYSIDE|GREATER LONDON|WESTMORLAND|ANGLESEY|ISLE OF ANGLESEY|CLWYD|DYFED|
GWENT|GWYNEDD|MID GLAMORGAN|SOUTH GLAMORGAN|WEST GLAMORGAN|POWYS|PEMBROKESHIRE|CARMARTHENSHIRE|CEREDIGION|
MONMOUTHSHIRE|DENBIGHSHIRE|FLINTSHIRE|ABERDEENSHIRE|ANGUS|ARGYLL|ARGYLL AND BUTE|AYRSHIRE|BANFFSHIRE|BERWICKSHIRE|CAITHNESS|
CLACKMANNANSHIRE|DUMFRIESSHIRE|DUNBARTONSHIRE|EAST LOTHIAN|MIDLOTHIAN|WEST LOTHIAN|FIFE|INVERNESS-SHIRE|KINCARDINESHIRE|
KINROSS-SHIRE|LANARKSHIRE|MORAYSHIRE|MORAY|NAIRNSHIRE|PEEBLESSHIRE|PERTHSHIRE|RENFREWSHIRE|ROSS-SHIRE|ROXBURGHSHIRE|
SELKIRKSHIRE|STIRLINGSHIRE|SUTHERLAND|WIGTOWNSHIRE|ORKNEY|SHETLAND|COUNTY ANTRIM|COUNTY ARMAGH|COUNTY DOWN|
COUNTY FERMANAGH|COUNTY LONDONDERRY|COUNTY TYRONE|CO ANTRIM|CO ARMAGH|CO DOWN|CO FERMANAGH|CO LONDONDERRY|CO TYRONE"""
                  .replace("\n", "").split("|"))
JP_PREFECTURES = set("""HOKKAIDO AOMORI IWATE MIYAGI AKITA YAMAGATA FUKUSHIMA IBARAKI TOCHIGI GUNMA SAITAMA CHIBA TOKYO KANAGAWA
NIIGATA TOYAMA ISHIKAWA FUKUI YAMANASHI NAGANO GIFU SHIZUOKA AICHI MIE SHIGA KYOTO OSAKA HYOGO NARA WAKAYAMA TOTTORI SHIMANE
OKAYAMA HIROSHIMA YAMAGUCHI TOKUSHIMA KAGAWA EHIME KOCHI FUKUOKA SAGA NAGASAKI KUMAMOTO OITA MIYAZAKI KAGOSHIMA
OKINAWA""".split())
CN_PROVINCES = set("""ANHUI FUJIAN GANSU GUANGDONG GUIZHOU HAINAN HEBEI HEILONGJIANG HENAN HUBEI HUNAN JIANGSU JIANGXI JILIN
LIAONING QINGHAI SHAANXI SHANDONG SHANXI SICHUAN YUNNAN ZHEJIANG GUANGXI NINGXIA XINJIANG XIZANG TIBET""".split()) | {"INNER MONGOLIA"}
JP_LOCALITY = re.compile(r"(?:-|\s)?(?:KU|SHI|CHO|MACHI|MURA|GUN)$|\s(?:CITY|WARD|TOWN|VILLAGE)$")
CN_DISTRICT = re.compile(r"(?:\s|-)(?:DISTRICT|COUNTY|QU|XIAN|NEW AREA)$")


def region_kind(t, ctry):
    """t: upper-case plain text that was read as the town. Returns 'county'/'prefecture'/'province' or None."""
    t = re.sub(r"^CO\.\s*", "CO ", t).strip(" .,")
    if ctry == "GB" and t in UK_COUNTIES:
        return "county"
    if ctry in ("IE", "GB") and re.fullmatch(r"(?:CO|COUNTY)\s+[A-Z]+", t):
        return "county"
    if ctry == "JP":
        base = re.sub(r"(?:-|\s)(?:TO|FU|KEN|DO)$|\s+PREFECTURE$", "", t)
        if base in JP_PREFECTURES or base == "HOKKAI":
            return "prefecture"
    if ctry == "CN" and (re.sub(r"\s+(?:PROVINCE|AUTONOMOUS REGION|SHENG)$", "", t) in CN_PROVINCES
                         or t.endswith(" PROVINCE") or t.endswith(" AUTONOMOUS REGION")):
        return "province"
    return None


def _place_like(p, plain, street_re, building_re, maxlen=35):
    u = plain(p)
    return (p and not re.search(r"\d", p) and len(p) <= maxlen and not re.search(r"\b" + street_re + r"\b", u)
            and not building_re.search(u))


def refine_town(f, parts, ctry, said_hk, plain, street_re, building_re):
    notes = []
    town = f.get("TwnNm")
    if not town:
        return parts, notes
    m = re.fullmatch(r"(.+?)\s*\(([^()\d]{2,35})\)", town)  # 'Montréal (Québec)', 'Milano (MI)'
    if m and not f.get("CtrySubDvsn"):
        f["TwnNm"], f["CtrySubDvsn"] = m.group(1).strip(" ,"), m.group(2).strip()
        town = f["TwnNm"]
    m = re.fullmatch(r"(.+?)[\s,]+([A-Z]{2})", town)  # Italian province code: '20121 Milano MI'
    if ctry == "IT" and m and not f.get("CtrySubDvsn"):
        f["TwnNm"], f["CtrySubDvsn"] = m.group(1), m.group(2)
        town = f["TwnNm"]
    kind = region_kind(plain(town), ctry)
    if kind:
        prev = parts[-1] if parts else ""
        ok = _place_like(prev, plain, street_re, building_re)
        if ok and ctry == "JP":
            ok = bool(JP_LOCALITY.search(plain(prev)))
        if ok and ctry == "CN":
            ok = not CN_DISTRICT.search(plain(prev))
        if ok:
            f["TwnNm"] = prev
            f.setdefault("CtrySubDvsn", town)
            parts = parts[:-1]
            notes.append(f"{town} read as the {kind} (CtrySubDvsn), {prev} as the town")
        elif ctry in ("GB", "IE", "CN"):
            del f["TwnNm"]
            f.setdefault("CtrySubDvsn", town)
            notes.append(f"{town} is a {kind}, not a town; no town found before it")
    if ctry == "CN" and parts and CN_DISTRICT.search(plain(parts[-1])) and not re.search(r"\d", parts[-1]):
        f.setdefault("DstrctNm", parts[-1])
        parts = parts[:-1]
    return parts, notes


def hong_kong(f, parts, said_hk, plain, street_re, building_re):
    """Hong Kong: the address says 'Hong Kong', so that is the town; the area before it ('Central') is the district."""
    if not said_hk:
        return parts
    t = f.get("TwnNm")
    if t and plain(t) != "HONG KONG":
        f.setdefault("DstrctNm", t)
    elif parts and "DstrctNm" not in f and _place_like(parts[-1], plain, street_re, building_re):
        f["DstrctNm"] = parts[-1]
        parts = parts[:-1]
    f["TwnNm"] = "Hong Kong"
    return parts
