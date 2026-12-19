#!/usr/bin/env python3
import argparse
import csv
import datetime
import io
import json
import os
import re
import sys
import tempfile
import time
import unicodedata
import urllib.request
import urllib.error
from pathlib import Path


VERSION = "1.3.0"
MAX_QUERY_LENGTH = 200
MAX_RESPONSE_BYTES = 20 * 1024 * 1024
MIN_PLAUSIBLE_ROWS = 1000
RETRY_SUPPRESSION_MINUTES = 60
SKILL_DIR = Path(__file__).resolve().parent
DATA_URLS = {
    "en": "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_en.csv",
    "zh-Hant": "https://online-price-watch.consumer.org.hk/opw/opendata/pricewatch_zh-Hant.csv",
}
HEADERS = {
    "en": ["Category 1", "Category 2", "Category 3", "Product Code", "Brand", "Product Name", "Supermarket Code", "Price", "Offers"],
    "zh-Hant": ["貨品分類1", "貨品分類2", "貨品分類3", "貨品編號", "品牌", "貨品名稱", "超市代號", "價格", "優惠"],
}
RETAILERS = {
    "PARKNSHOP": ("PARKnSHOP", "百佳"),
    "WELLCOME": ("Wellcome", "惠康"),
    "JASONS": ("Jasons Food & Living", "Jasons Food & Living"),
    "AEON": ("AEON", "AEON"),
    "WATSONS": ("Watsons", "屈臣氏"),
    "MANNINGS": ("Mannings", "萬寧"),
    "LUNGFUNG": ("Lung Fung", "龍豐"),
    "DCHFOOD": ("DCH Food Mart", "大昌食品"),
    "SASA": ("Sa Sa", "莎莎"),
}

ALIASES = {
    "雞蛋": ["雞蛋", "egg", "eggs"],
    "牛奶": ["牛奶", "鮮奶", "fresh milk", "milk"],
    "鮮奶": ["牛奶", "鮮奶", "fresh milk", "milk"],
    "橄欖油": ["橄欖油", "olive oil"],
    "可樂": ["可樂", "cola", "coke"],
    "米": ["米", "rice"],
    "廁紙": ["廁紙", "衛生紙", "toilet paper"],
    "洗頭水": ["洗頭水", "shampoo"],
    "牙膏": ["牙膏", "toothpaste"],
}


def log(msg):
    print(f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] {msg}", file=sys.stderr)


def hk_now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))


def detect_language(text):
    return "zh-HK" if any("\u4e00" <= char <= "\u9fff" for char in text) else "en"


def get_cache_dir():
    configured = os.environ.get("HK_SUPERMARKET_CACHE_DIR")
    if configured:
        path = Path(configured).expanduser()
    else:
        path = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache") / "hk-supermarket-shopping"
    try:
        path.mkdir(parents=True, exist_ok=True)
        return path
    except OSError:
        path = SKILL_DIR / "data"
        path.mkdir(parents=True, exist_ok=True)
        return path


def normalise_text(text):
    text = unicodedata.normalize("NFKC", text or "")
    text = text.lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_price(value):
    try:
        text = unicodedata.normalize("NFKC", str(value or "")).strip()
        text = re.sub(r"[^\d.,]", "", text)
        return float(text.replace(",", "")) if text else None
    except (TypeError, ValueError):
        return None


def validate_csv(content, language):
    try:
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        if reader.fieldnames is None:
            return None
        required = HEADERS[language]
        if not all(name in reader.fieldnames for name in required):
            return None
        rows = list(reader)
        if len(rows) < MIN_PLAUSIBLE_ROWS:
            return None
        valid = 0
        for row in rows[:100]:
            code = (row.get(required[3]) or "").strip()
            retailer = (row.get(required[6]) or "").strip()
            if code and retailer and parse_price(row.get(required[7])) is not None:
                valid += 1
        if valid < 10:
            return None
        return rows
    except (UnicodeDecodeError, csv.Error):
        return None


def download_language(language, injected_downloader=None):
    if injected_downloader is not None:
        try:
            returned = injected_downloader(language)
            if isinstance(returned, tuple):
                content = returned[0]
            else:
                content = returned
            if content is None:
                return "UPSTREAM_UNAVAILABLE", None, None
            rows = validate_csv(content, language)
            if rows is None:
                return "DATA_INVALID", content, None
            return "OK", content, rows
        except urllib.error.URLError:
            return "UPSTREAM_UNAVAILABLE", None, None
        except (TimeoutError, OSError):
            return "UPSTREAM_UNAVAILABLE", None, None
        except Exception:
            return "DATA_INVALID", None, None

    url = DATA_URLS[language]
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "hk-supermarket-shopping/1.3", "Accept": "text/csv"})
            with urllib.request.urlopen(req, timeout=30) as response:
                content = response.read(MAX_RESPONSE_BYTES + 1)
            if len(content) > MAX_RESPONSE_BYTES:
                return "DATA_INVALID", content, None
            rows = validate_csv(content, language)
            if rows is None:
                return "DATA_INVALID", content, None
            return "OK", content, rows
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            log(f"{language} download failed (attempt {attempt + 1}/4): {exc}")
            if attempt < 3:
                time.sleep(2)
        except Exception as exc:
            log(f"{language} response rejected (attempt {attempt + 1}/4): {exc}")
            return "DATA_INVALID", None, None
    return "UPSTREAM_UNAVAILABLE", None, None


def metadata_path(cache_dir):
    return cache_dir / "metadata.json"


def read_metadata(cache_dir):
    try:
        return json.loads(metadata_path(cache_dir).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def write_metadata(cache_dir, metadata):
    temp = metadata_path(cache_dir).with_suffix(".tmp")
    temp.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, metadata_path(cache_dir))


def cache_file(cache_dir, language):
    return cache_dir / f"pricewatch_{language}_last-good.csv"


def load_cached_csv(cache_dir, language):
    path = cache_file(cache_dir, language)
    if not path.exists():
        return None
    try:
        content = path.read_bytes()
        rows = validate_csv(content, language)
        return rows
    except OSError:
        return None


def atomically_save(cache_dir, language, content):
    destination = cache_file(cache_dir, language)
    fd, temp_name = tempfile.mkstemp(prefix="pricewatch-", dir=str(cache_dir))
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, destination)
        return True
    except OSError:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        return False


def ensure_data(cache_dir=None, downloader=None, now=None):
    cache_dir = cache_dir or get_cache_dir()
    cache_dir.mkdir(parents=True, exist_ok=True)
    metadata = read_metadata(cache_dir)
    current = now() if now is not None else hk_now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    today = current.astimezone(datetime.timezone(datetime.timedelta(hours=8))).date().isoformat()
    downloaded = {}
    refresh_failed = set()
    invalid_download = set()
    network_failed = set()
    warnings = []

    for language in ("en", "zh-Hant"):
        lang_meta = metadata.get(language, {})
        cached = load_cached_csv(cache_dir, language)
        data_date = lang_meta.get("refreshedDate")
        fetched_text = lang_meta.get("fetchedAt")
        cache_age = None
        if fetched_text:
            try:
                fetched_dt = datetime.datetime.fromisoformat(fetched_text)
                if fetched_dt.tzinfo is None:
                    fetched_dt = fetched_dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
                cache_age = current.astimezone(datetime.timezone(datetime.timedelta(hours=8))) - fetched_dt
            except (TypeError, ValueError):
                cache_age = datetime.timedelta(days=999)

        refresh_due = cached is None or data_date != today or (cache_age is not None and cache_age > datetime.timedelta(hours=24))
        if cache_age is not None and cache_age <= datetime.timedelta(hours=24) and data_date == today:
            refresh_due = False

        if not refresh_due and cached is not None:
            downloaded[language] = cached
            continue

        last_attempt_text = lang_meta.get("lastRefreshAttemptAt")
        if cached is not None and last_attempt_text:
            try:
                last_attempt = datetime.datetime.fromisoformat(last_attempt_text)
                if last_attempt.tzinfo is None:
                    last_attempt = last_attempt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
                if current.astimezone(datetime.timezone(datetime.timedelta(hours=8))) - last_attempt < datetime.timedelta(minutes=RETRY_SUPPRESSION_MINUTES):
                    downloaded[language] = cached
                    refresh_failed.add(language)
                    stale_warning = f"{language} refresh was suppressed within the 60-minute retry window"
                    warnings.append(stale_warning)
                    continue
            except (TypeError, ValueError):
                pass

        kind, content, rows = download_language(language, downloader)
        metadata.setdefault(language, {})
        metadata[language]["lastRefreshAttemptAt"] = current.isoformat()
        if rows is not None and atomically_save(cache_dir, language, content):
            metadata[language].update({
                "refreshedDate": today,
                "fetchedAt": current.isoformat(),
                "source": DATA_URLS[language],
                "language": language,
            })
            downloaded[language] = rows
        elif cached is not None:
            downloaded[language] = cached
            refresh_failed.add(language)
            if kind == "DATA_INVALID":
                invalid_download.add(language)
            else:
                network_failed.add(language)
            warnings.append(f"{language} refresh failed; using last-good data")
        elif kind == "DATA_INVALID":
            invalid_download.add(language)
            warnings.append(f"{language} download returned invalid CSV")
        else:
            network_failed.add(language)
            warnings.append(f"{language} download is unavailable")

    write_metadata(cache_dir, metadata)
    stale = False
    partial = "zh-Hant" not in downloaded or "en" not in downloaded
    partial = partial or bool(refresh_failed)

    if refresh_failed:
        stale = True
    for language, rows in downloaded.items():
        lang_meta = metadata.get(language, {})
        fetched = lang_meta.get("fetchedAt")
        if fetched:
            try:
                fetched_dt = datetime.datetime.fromisoformat(fetched)
                if fetched_dt.tzinfo is None:
                    fetched_dt = fetched_dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
                if current.astimezone(datetime.timezone(datetime.timedelta(hours=8))) - fetched_dt > datetime.timedelta(hours=24):
                    stale = True
            except (TypeError, ValueError):
                stale = True
        else:
            stale = True

    snapshot_dates = [
        metadata.get(language, {}).get("refreshedDate")
        for language in ("en", "zh-Hant")
        if language in downloaded
    ]
    snapshot_dates = [value for value in snapshot_dates if value]
    data_date = min(snapshot_dates) if snapshot_dates else today

    return {
        "rows": merge_language_rows(downloaded),
        "dataDate": data_date,
        "fetchedAt": current.isoformat(),
        "stale": stale,
        "partialData": partial,
        "invalidDownload": bool(invalid_download),
        "networkFailed": bool(network_failed),
        "missing": [language for language in ("en", "zh-Hant") if language not in downloaded],
        "refreshFailed": bool(refresh_failed),
        "warnings": warnings,
    }


def merge_language_rows(downloaded):
    merged = {}
    for language, rows in downloaded.items():
        is_zh = language == "zh-Hant"
        h = HEADERS[language]
        for row in rows:
            product_code = (row.get(h[3]) or "").strip()
            retailer_code = (row.get(h[6]) or "").strip().upper()
            price = parse_price(row.get(h[7]))
            if not product_code or not retailer_code or price is None:
                continue
            key = (product_code, retailer_code)
            item = merged.setdefault(key, {
                "productCode": product_code,
                "retailerCode": retailer_code,
                "brand": "",
                "nameEn": "",
                "nameZhHant": "",
                "categoryEn": ["", "", ""],
                "categoryZhHant": ["", "", ""],
                "priceHkd": price,
                "offerEn": None,
                "offerZhHant": None,
            })
            item["priceHkd"] = price
            if is_zh:
                item["brand"] = (row.get(h[4]) or item["brand"]).strip()
                item["nameZhHant"] = (row.get(h[5]) or "").strip()
                item["categoryZhHant"] = [(row.get(h[i]) or "").strip() for i in range(3)]
                item["offerZhHant"] = (row.get(h[8]) or "").strip() or None
            else:
                item["brand"] = (row.get(h[4]) or item["brand"]).strip()
                item["nameEn"] = (row.get(h[5]) or "").strip()
                item["categoryEn"] = [(row.get(h[i]) or "").strip() for i in range(3)]
                item["offerEn"] = (row.get(h[8]) or "").strip() or None
    return list(merged.values())


def parse_pack_size(name):
    text = unicodedata.normalize("NFKC", name or "").lower()
    text = text.replace(" ", "")
    patterns = [
        (r"(\d+(?:\.\d+)?)\s*(?:kg|公斤)", "kg"),
        (r"(\d+(?:\.\d+)?)\s*(?:g|克)", "g"),
        (r"(\d+(?:\.\d+)?)\s*(?:l|公升)", "l"),
        (r"(\d+(?:\.\d+)?)\s*(?:ml|毫升)", "ml"),
    ]
    for pattern, unit in patterns:
        match = re.search(pattern, text)
        if match:
            amount = float(match.group(1))
            count = 1
            multipack = re.search(r"(\d+)\s*[xX×]\s*(\d+(?:\.\d+)?)\s*(ml|毫升|l|公升)", text)
            if multipack:
                count = int(multipack.group(1))
                amount = float(multipack.group(2))
                unit = "l" if multipack.group(3) in ("l", "公升") else "ml"
                total = amount * count * (1000 if unit == "l" else 1)
            elif unit == "kg":
                total = amount * 1000
            elif unit == "g":
                total = amount
            elif unit == "l":
                total = amount * 1000
            else:
                total = amount
            if total <= 0:
                return None
            return {"packSizeText": match.group(0), "totalAmount": total, "unit": unit}

    count_match = re.search(r"(\d+)\s*(?:隻裝|隻|pieces?|pcs|slices?|片裝|片|個|包)", text)
    if count_match:
        count = int(count_match.group(1))
        if count > 0:
            return {"packSizeText": count_match.group(0), "totalAmount": count, "unit": "piece"}
    return None


def unit_price(price, pack):
    if not pack:
        return None
    unit = pack["unit"]
    total = pack["totalAmount"]
    if unit in ("g", "kg"):
        amount = price * 100 / total
        return {"amountHkd": round(amount, 2), "per": "100g"}
    if unit in ("ml", "l"):
        amount = price * 100 / total
        return {"amountHkd": round(amount, 2), "per": "100ml"}
    if unit == "piece":
        return {"amountHkd": round(price / total, 2), "per": "piece"}
    return None


def parse_effective_offer(price, offer):
    if not offer:
        return None, None
    text = unicodedata.normalize("NFKC", offer).lower()
    if re.search(r"buy\s*1\s*get\s*1\s*free|買\s*1\s*送\s*1|買一送一", text):
        return round(price / 2, 2), "Buy 1 get 1 free"
    if re.search(r"buy\s*2\s*get\s*1\s*free|買\s*2\s*送\s*1|買二送一", text):
        return round(price * 2 / 3, 2), "Buy 2 get 1 free"
    match = re.search(r"(\d+)\s+for\s+\$?(\d+(?:\.\d+)?)", text)
    if match:
        count, total = int(match.group(1)), float(match.group(2))
        if count > 0:
            return round(total / count, 2), f"{count} for ${total:.2f}"
    match = re.search(r"(\d+)\s*件?\s*\$(\d+(?:\.\d+)?)", text)
    if match:
        count, total = int(match.group(1)), float(match.group(2))
        if count > 0:
            return round(total / count, 2), f"{count} for ${total:.2f}"
    match = re.search(r"buy\s*2\s*save\s*(\d+(?:\.\d+)?)%|買兩件\s*減\s*(\d+(?:\.\d+)?)%", text)
    if match:
        pct = float(next(value for value in match.groups() if value))
        effective = price * 2 * (1 - pct / 100) / 2
        return round(effective, 2), f"Buy 2 save {pct:g}%"
    if re.search(r"buy\s*2nd\s*(?:at\s*)?half\s*price|買\s*第2件\s*半價|第二件半價", text):
        return round(price * 1.5 / 2, 2), "Buy 2nd at half price"
    return None, None


def aliases_for_query(query):
    terms = [normalise_text(query)]
    raw = normalise_text(query)
    for key, aliases in ALIASES.items():
        if key in query or raw in aliases:
            terms.extend(aliases)
    return list(dict.fromkeys(term for term in terms if term))


def score_row(item, query):
    terms = aliases_for_query(query)
    query_norm = normalise_text(query)
    names = [normalise_text(item["nameEn"]), normalise_text(item["nameZhHant"])]
    brand = normalise_text(item["brand"])
    category1 = normalise_text(item["categoryEn"][0]) + " " + normalise_text(item["categoryZhHant"][0])
    category2 = normalise_text(item["categoryEn"][1]) + " " + normalise_text(item["categoryZhHant"][1])
    category3 = normalise_text(item["categoryEn"][2]) + " " + normalise_text(item["categoryZhHant"][2])
    combined = " ".join(names + [brand, category1, category2, category3])

    for term in terms:
        if term and term in names:
            return 100

    query_tokens = [term for term in query_norm.split() if term]
    if brand and all(token in names[0] or token in names[1] for token in query_tokens) and brand:
        if any(token in brand for token in query_tokens):
            return 80

    if query_tokens and all(any(token in name for name in names) for token in query_tokens):
        return 60

    if brand and any(term in brand for term in terms if term):
        score = 40
    else:
        score = 0

    if any(term in category3 for term in terms if term):
        score = max(score, 30)
    elif any(term in category2 for term in terms if term):
        score = max(score, 20)
    elif any(term in category1 for term in terms if term):
        score = max(score, 10)

    partial = sum(1 for term in terms if term and any(term in name for name in names))
    if partial:
        score = max(score, 5 * partial)

    lowered = combined
    explicit = query_norm
    for false_phrase in ("milk powder", "milk tea", "chocolate milk", "body lotion", "egg noodle", "egg tart", "shampoo", "rice cracker", "rice cooker"):
        if false_phrase in lowered and false_phrase not in explicit:
            score -= 40
    return max(score, 0)


def search_items(rows, query, locale="en", limit=5, retailers=None):
    if retailers:
        unknown = [code for code in retailers if code.upper() not in RETAILERS]
        if unknown:
            return {"status": "INVALID_INPUT"}
        rows = [row for row in rows if row["retailerCode"] in {code.upper() for code in retailers}]

    grouped = {}
    for row in rows:
        code = row["productCode"]
        grouped.setdefault(code, []).append(row)

    ranked = []
    for code, members in grouped.items():
        base = dict(members[0])
        base["members"] = members
        base["score"] = score_row(base, query)
        ranked.append(base)
    ranked.sort(key=lambda item: (
        -item["score"],
        min(member["priceHkd"] for member in item["members"]),
        item["productCode"],
        min(member["retailerCode"] for member in item["members"]),
    ))
    ranked = [item for item in ranked if item["score"] > 0]
    if not ranked:
        return {"status": "NOT_FOUND", "results": []}

    top = ranked[0]["score"]
    second = ranked[1]["score"] if len(ranked) > 1 else 0
    top_categories = {item["categoryZhHant"][2] or item["categoryEn"][2] for item in ranked[:3]}
    ambiguous = (len(top_categories) >= 3 and top > 0) or (top > 0 and second > 0 and (top - second) / top < 0.10)
    if ambiguous:
        return {"status": "AMBIGUOUS_QUERY", "results": ranked[:limit]}
    return {"status": "OK", "results": ranked[:limit]}


def format_product(item, locale):
    is_zh = locale == "zh-HK"
    name = item["nameZhHant"] if is_zh and item["nameZhHant"] else item["nameEn"]
    categories = item["categoryZhHant"] if is_zh and any(item["categoryZhHant"]) else item["categoryEn"]
    members = sorted(item["members"], key=lambda member: member["priceHkd"])
    pack = parse_pack_size(name)
    prices = []
    for member in members:
        retailer_code = member["retailerCode"]
        names = RETAILERS.get(retailer_code, (retailer_code, retailer_code))
        offer = member["offerZhHant"] if is_zh and member["offerZhHant"] else member["offerEn"]
        effective, condition = parse_effective_offer(member["priceHkd"], offer)
        prices.append({
            "retailerCode": retailer_code,
            "retailerName": names[1] if is_zh else names[0],
            "priceHkd": round(member["priceHkd"], 2),
            "offer": offer,
            "effectivePriceHkd": effective,
            "offerCondition": condition,
        })
    cheapest = prices[0]
    highest = prices[-1]["priceHkd"]
    return {
        "productCode": item["productCode"],
        "brand": item["brand"],
        "name": name,
        "category": categories,
        "packSizeText": pack["packSizeText"] if pack else None,
        "cheapest": cheapest,
        "highestPriceHkd": highest if len(prices) > 1 else None,
        "priceDifferenceHkd": round(highest - cheapest["priceHkd"], 2) if len(prices) > 1 else None,
        "unitPrice": unit_price(cheapest["priceHkd"], pack),
        "prices": prices,
    }


def answer(query, locale=None, limit=5, retailers=None, budget=None, cache_dir=None, downloader=None, now=None):
    query = (query or "").strip()
    if not query or len(query) > MAX_QUERY_LENGTH:
        return {"status": "INVALID_INPUT", "query": query, "displayText": "Invalid query.", "exitCode": 1, "results": []}
    if limit < 1 or limit > 20:
        return {"status": "INVALID_INPUT", "query": query, "displayText": "Limit must be between 1 and 20.", "exitCode": 1, "results": []}
    if budget is not None:
        try:
            budget = float(budget)
            if budget < 0:
                raise ValueError
        except (TypeError, ValueError):
            return {"status": "INVALID_INPUT", "query": query, "displayText": "Budget must be a positive HKD amount.", "exitCode": 1, "results": []}

    locale = locale or detect_language(query)
    if locale not in ("zh-HK", "en"):
        return {"status": "INVALID_INPUT", "query": query, "displayText": "Locale must be zh-HK or en.", "exitCode": 1, "results": []}

    data = ensure_data(cache_dir, downloader, now)
    if not data["rows"]:
        status = "DATA_INVALID" if data["invalidDownload"] else "UPSTREAM_UNAVAILABLE"
        return {
            "status": status,
            "query": query,
            "locale": locale,
            "displayText": "No valid price data is available.",
            "exitCode": 1,
            "results": [],
            "source": "Consumer Council Online Price Watch",
            "dataDate": data["dataDate"],
            "fetchedAt": data["fetchedAt"],
            "stale": data["stale"],
            "partialData": data["partialData"],
            "warnings": data["warnings"],
        }

    search = search_items(data["rows"], query, locale, limit, retailers)
    status = search["status"]
    if status == "INVALID_INPUT":
        return {"status": status, "query": query, "locale": locale, "displayText": "Unknown retailer code.", "exitCode": 1, "results": []}

    formatted = [format_product(item, locale) for item in search["results"]]
    if status == "NOT_FOUND":
        display = "抱歉，找不到相關產品。" if locale == "zh-HK" else "No matching products were found."
    elif status == "AMBIGUOUS_QUERY":
        display = "查詢有多種可能，請提供品牌、容量或分類。" if locale == "zh-HK" else "The query is ambiguous; please provide a brand, size, or category."
    else:
        cheapest = formatted[0]["cheapest"]
        name = formatted[0]["name"]
        if locale == "zh-HK":
            display = f"{name}最平：{cheapest['retailerName']} ${cheapest['priceHkd']:.2f}"
        else:
            display = f"{name} is cheapest at {cheapest['retailerName']} ${cheapest['priceHkd']:.2f}"
        display += f"（資料日期：{data['dataDate']}；消委會每日更新）" if locale == "zh-HK" else f" (data date: {data['dataDate']}; Consumer Council daily update)"
        if data["stale"]:
            display += "；資料可能過時。" if locale == "zh-HK" else " Data may be out of date."
        if budget is not None and cheapest["priceHkd"] > 0:
            qty = int(budget // cheapest["priceHkd"])
            remain = budget - qty * cheapest["priceHkd"]
            display += f"；預算可買 {qty} 件（剩餘 ${remain:.2f}）" if locale == "zh-HK" else f"; your budget buys {qty} item(s) (${remain:.2f} remaining)"

    return {
        "status": status,
        "query": query,
        "locale": locale,
        "source": "Consumer Council Online Price Watch",
        "dataDate": data["dataDate"],
        "fetchedAt": data["fetchedAt"],
        "stale": data["stale"],
        "partialData": data["partialData"],
        "warnings": data["warnings"],
        "displayText": display,
        "answer": display,
        "results": formatted,
        "exitCode": 0,
    }


def main():
    parser = argparse.ArgumentParser(description="HK supermarket price comparison")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--locale", choices=["zh-HK", "en"])
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--store")
    parser.add_argument("--budget", type=float)
    args = parser.parse_args()
    retailers = [code.strip().upper() for code in args.store.split(",")] if args.store else None
    result = answer(" ".join(args.query), args.locale, args.limit, retailers, args.budget)
    print(json.dumps(result, ensure_ascii=True))
    sys.exit(result["exitCode"])


if __name__ == "__main__":
    main()
