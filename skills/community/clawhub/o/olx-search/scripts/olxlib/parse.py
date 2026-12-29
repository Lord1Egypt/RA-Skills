"""Парсинг карток пошуку, свіжість дати, URL пошуку, аліаси міст."""
import html
import re
import time
from urllib.parse import urlencode, quote


def clean(s):
    """Чистий текст з HTML; вирізає emotion-<style> (вкладений у <a> картки)."""
    s = re.sub(r'<style[^>]*>.*?</style>', ' ', s, flags=re.S)
    s = re.sub(r'<script[^>]*>.*?</script>', ' ', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    return html.unescape(re.sub(r'\s+', ' ', s)).strip()

TITLE_RE = re.compile(r'<a[^>]*data-testid="card-title-link"[^>]*>.*?</a>', re.S)
# Тег-незалежно (p/span/div) + бекреф на власний закривний тег: ціна не «з'їдає» сусідню локацію
PRICE_RE = re.compile(r'<(p|span|div)[^>]*data-testid="ad-price"[^>]*>(.*?)</\1>', re.S)
LOC_RE = re.compile(r'<(p|span|div)[^>]*data-testid="location-date"[^>]*>(.*?)</\1>', re.S)
HREF_RE = re.compile(r'href="(/d/uk/obyavlenie/[^"]+)"')
L_CARD_RE = re.compile(r'<div[^>]*data-testid="l-card"')

def _card_from_block(block):
    """Одна картка з її власного блоку: title+url, price, location-date."""
    m = TITLE_RE.search(block)
    if not m:
        return None
    a = m.group(0)
    href = HREF_RE.search(a)
    if not href:
        return None
    pm = PRICE_RE.search(block)
    lm = LOC_RE.search(block)
    loc = clean(lm.group(2)) if lm else ''
    if ' - ' in loc:
        city, date = loc.split(' - ', 1)
        city, date = city.strip(), date.strip()
    else:
        city, date = loc.strip(), ''
    return {'title': clean(a)[:90],
            'url': 'https://www.olx.ua' + href.group(1).split('?')[0],
            'city': city, 'date': date,
            'price': clean(pm.group(2)) if pm else ''}

def parse_cards(h):
    """Картки зі сторінки пошуку: title, url, city, date (дата = «свіжість»), price.
    Кожне поле — з блоку СВОЄЇ картки (data-testid="l-card"), а не zip за індексом.
    Без контейнерів (синтетика) — сегмент від title-link до наступного title-link.
    Відома межа фолбеку: якщо в контейнерлес-розмітці ціна стоїть ПЕРЕД назвою,
    поля зсуваються (живі сторінки OLX завжди мають l-card і title-before-price)."""
    titles = list(TITLE_RE.finditer(h))
    if not titles:
        return []
    starts = [m.start() for m in L_CARD_RE.finditer(h)]
    if starts:
        blocks = [h[s:e] for s, e in zip(starts, starts[1:] + [len(h)])]
        if sum(len(TITLE_RE.findall(b)) for b in blocks) == len(titles):
            return [c for b in blocks if (c := _card_from_block(b))]
    out = []
    for i, m in enumerate(titles):
        end = titles[i + 1].start() if i + 1 < len(titles) else len(h)
        c = _card_from_block(h[m.start():end])
        if c:
            out.append(c)
    return out

UA_MON = {'січ': 1, 'лют': 2, 'бер': 3, 'кві': 4, 'тра': 5, 'чер': 6,
          'лип': 7, 'сер': 8, 'вер': 9, 'жов': 10, 'лис': 11, 'гру': 12}

def fresh_label(datestr, now=None):
    """Бакет свіжості: останні 3 дні / останні 7 днів / 2 тижні / місяць / старіше місяця."""
    if not datestr:
        return '—'
    from datetime import date
    now = now or time.time()
    s = datestr.lower()
    days = None
    if 'сьогодні' in s or 'сегодня' in s:
        days = 0
    elif 'вчора' in s or 'вчера' in s:
        days = 1
    else:
        m = re.search(r'(\d{1,2})\s+([а-яіїєґ]+)\.?\s*(\d{4})?', s)
        if m:
            mon = UA_MON.get(m.group(2)[:3])
            if mon:
                today = date.fromtimestamp(now)
                year = int(m.group(3)) if m.group(3) else today.year
                if not m.group(3) and mon > today.month:
                    year -= 1
                try:
                    days = (today - date(year, mon, int(m.group(1)))).days
                except ValueError:
                    days = None
    if days is None:
        return '—'
    if days < 0:
        days = 0
    if days <= 3:
        return 'останні 3 дні'
    if days <= 7:
        return 'останні 7 днів'
    if days <= 14:
        return '2 тижні'
    if days <= 30:
        return 'місяць'
    return 'старіше місяця'

def build_url(query, price_from, price_to, page=None, state='any'):
    # слаг q-: нижній регістр, '/' і '\\' -> '-', пробіли -> '-', далі percent-encode (safe='')
    slug = query.strip().lower().replace('/', '-').replace('\\', '-')
    q = quote(re.sub(r'\s+', '-', slug), safe='')
    params = {}
    if price_from is not None:
        params['search[filter_float_price:from]'] = price_from
    if price_to is not None:
        params['search[filter_float_price:to]'] = price_to
    if state and state != 'any':
        params['search[filter_enum_state]'] = state
    qs = urlencode(params)
    url = f"https://www.olx.ua/uk/list/q-{q}/" + ('?' + qs if qs else '')
    if page and page > 1:
        url += ('&' if qs else '?') + f"page={page}"
    return url

CITY_ALIASES = {'lviv': 'Львів', 'kyiv': 'Київ', 'kiev': 'Київ', 'odesa': 'Одеса',
                'odessa': 'Одеса', 'kharkiv': 'Харків', 'dnipro': 'Дніпро'}

def normalize_city(rx):
    """Латинські аліаси міст -> українська (whole-word, case-insens)."""
    return re.sub(r'\b[A-Za-z]+\b',
                  lambda m: CITY_ALIASES.get(m.group(0).lower(), m.group(0)), rx)
