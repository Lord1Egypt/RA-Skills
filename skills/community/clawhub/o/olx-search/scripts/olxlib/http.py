"""HTTP-шар OLX: куки, thread-local Session, get() з retry/backoff, рейтинг продавця."""
import os
import re
import sys
import threading
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
DEFAULT_COOKIES = str(SCRIPTS_DIR / 'olx_cookies.txt')

CAP = 1000          # OLX ріже видачу ≈ 1000 оголошень (перевірено 2026-08)
MAX_PAGES = 25      # пагінатор OLX показує максимум 25 сторінок
PAGE_RE = re.compile(r'[?&]page=(\d+)')   # [^\\"]*page=(\d+)\\" ламається, якщо після page=N ідуть інші параметри

# ---------- куки та з'єднання ----------
cookies = {}
_local = threading.local()   # keep-alive: окрема Session на потік (TLS-handshake лише раз)

OLX_DOMAINS = ('olx.ua', 'olx.io')   # куки з інших доменів у jar не застосовуємо (не слати чужі креденшели на OLX)

def load_cookies(path):
    if not os.path.exists(path):
        print(f"Увага: немає файлу кук {path} — продовжую без кук "
              f"(curl_cffi емулює TLS Chrome, працює без кук, 2026-08)", file=sys.stderr)
        return
    skipped = 0
    for line in open(path):
        if line.startswith('#') or not line.strip():
            continue
        p = line.strip().split('\t')
        if len(p) < 7:
            continue
        dom = p[0].lstrip('.').lower()
        if not any(dom == d or dom.endswith('.' + d) for d in OLX_DOMAINS):
            skipped += 1
            continue
        cookies[p[5]] = p[6]
    if skipped:
        print(f"Увага: пропущено {skipped} кук(и) з доменів, не пов'язаних з OLX",
              file=sys.stderr)

def get(url, retries=2):
    for i in range(retries + 1):
        try:
            s = getattr(_local, 's', None)
            if s is None:
                from curl_cffi import requests   # lazy: --help працює без curl_cffi
                s = _local.s = requests.Session()
            r = s.get(url, impersonate="chrome", cookies=cookies, timeout=20)
            if r.status_code == 200:
                return r
            if r.status_code in (403, 429) and i < retries:  # 403/429: backoff
                time.sleep(1.5 * (i + 1))
                continue
            return r
        except Exception:
            if i == retries:
                raise
            time.sleep(1.5 * (i + 1))

# ---------- рейтинг продавця ----------
RATING_URL = ("https://rating-cdn.css.olx.io/ratings/v1/public/olxua/user/"
              "{uuid}/eligibleClusters?includeScores=true")

_rating_cache = {}
_rating_lock = threading.Lock()

def fetch_rating(uuid):
    """Сумарна оцінка продавця + к-сть оцінок (CDN OLX; працює БЕЗ куків).
    Кешується на uuid у межах запуску; будь-який non-200 (403/500) = без оцінки."""
    if not uuid:
        return {}
    with _rating_lock:
        if uuid in _rating_cache:
            return dict(_rating_cache[uuid])
    res = {}
    try:
        r = get(RATING_URL.format(uuid=uuid))
        if r.status_code == 200:
            d = r.json()
            for cl in (d.get('clusters') or []):   # cluster «Seller» (pay_and_ship)
                sd = cl.get('scoreDetails') or {}
                if sd:
                    res = {'rating': sd.get('value'),
                           'rating_count': (sd.get('ratings') or {}).get('totalCount', 0),
                           'rating_deleted': (sd.get('ratings') or {}).get('deletedCount', 0),
                           'stars': sd.get('details') or {}}
                    break
            else:
                res = {'rating': None}   # API відповів, але оцінок немає
    except Exception:
        res = {}
    with _rating_lock:
        _rating_cache[uuid] = res
    return dict(res)
