"""Деталі оголошення: продавець, JSON-LD (опис, ціна, фото), рейтинг."""
import json
import re
from .http import fetch_rating, get
from .parse import clean

PAT_LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S)
# uuid продавця — у подвійно-екранованому JSON __INIT_CONFIG__: \"uuid\":\"...\"
UUID_RE = re.compile(r'\\"uuid\\":\\"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\\"')
FETCH_SELLER = True   # --no-seller вимикає

def parse_seller(h):
    """Продавець з SSR оголошення: ім'я (user-profile-link), на OLX з (member-since),
    онлайн (lastSeen), uuid. Теги p/span/div — взаємозамінні."""
    s = {}
    m = re.search(r'<(p|span|div)[^>]*data-testid="member-since"[^>]*>(.*?)</\1>', h, re.S)
    if m:
        s['member_since'] = clean(m.group(2)).replace('на OLX з', '').strip()
    m = re.search(r'<(p|span|div)[^>]*data-testid="lastSeenBox"[^>]*>(.*?)</\1>', h, re.S)
    if m:
        s['last_seen'] = clean(m.group(2))
    m = re.search(r'<(\w+)[^>]*data-testid="user-profile-link"[^>]*>(.*?)</\1>', h, re.S)
    if m:
        # у <a> вкладено emotion-<style>, ім'я, «на OLX з …» і lastSeen — лишаємо тільки ім'я
        nm = re.split(r'\s+на OLX з\b|\s+Онлайн\b', clean(m.group(2)))[0].strip(' ·,')
        if nm:
            s['name'] = nm[:60]
    m = UUID_RE.search(h)
    if m:
        s['uuid'] = m.group(1)
    return s

def _ld_items(text):
    """Усі об'єкти з УСІХ application/ld+json блоків (single, list, @graph)."""
    for block in PAT_LD.findall(text):
        try:
            d = json.loads(block)
        except Exception:
            continue
        if isinstance(d, list):
            yield from d
        elif isinstance(d, dict):
            yield d
            graph = d.get('@graph')
            if isinstance(graph, list):
                yield from graph

def _ld_price(x):
    """Ціна з offers (dict або list); None, якщо її немає/порожня."""
    offers = x.get('offers')
    cands = [offers] if isinstance(offers, dict) else (offers if isinstance(offers, list) else [])
    for o in cands:
        if isinstance(o, dict):
            p = o.get('price')
            if p is not None and str(p).strip() != '' and str(p).lower() != 'none':
                return str(p)
    return None

def _is_product(x):
    """Product-like: @type Product/ProductGroup/IndividualProduct або є offers.
    Organization/BreadcrumbList/WebSite — явно НЕ продукт, навіть якщо несуть offers."""
    t = x.get('@type')
    ts = [str(v).lower() for v in (t if isinstance(t, list) else [t]) if v is not None]
    if any(v in ('organization', 'breadcrumblist', 'website') for v in ts):
        return False
    return any(v in ('product', 'productgroup', 'individualproduct') for v in ts) or 'offers' in x

def _ld_images(x):
    """URL-и фото з JSON-LD image (str або list), до 10; не-http і дублі відкидаються."""
    img = x.get('image')
    cands = [img] if isinstance(img, str) else (img if isinstance(img, list) else [])
    out = []
    for u in cands:
        if isinstance(u, dict):
            u = u.get('url')
        if isinstance(u, str) and u.startswith('http') and u not in out:
            out.append(u)
    return out[:10]

def fetch_details(c):
    r = get(c['url'])
    price, desc, seller, images = '', '', {}, []
    if r.status_code == 200:
        if FETCH_SELLER:
            seller = parse_seller(r.text)
        for x in _ld_items(r.text):
            if not isinstance(x, dict) or not x.get('name') or not _is_product(x):
                continue
            if not desc and x.get('description'):
                desc = clean(str(x.get('description', '')))[:4000]
            if not price:
                p = _ld_price(x)
                if p:
                    price = p
            if not images:
                images = _ld_images(x)
            if desc and price and images:
                break
    if FETCH_SELLER:
        seller.update(fetch_rating(seller.get('uuid', '')))
    return {**c, 'price': price or c.get('price', ''), 'desc': desc, 'seller': seller,
            'images': images}
