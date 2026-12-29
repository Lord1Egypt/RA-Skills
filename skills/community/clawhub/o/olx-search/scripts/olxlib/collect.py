"""Збір діапазону: проба сторінки 1, cap-ділення BFS, паралельна пагінація листів."""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from .http import CAP, MAX_PAGES, PAGE_RE, get
from .parse import build_url, parse_cards
from .util import say

# Банер OLX «нічого не знайдено» рендериться як <p>…; рядки в i18n-JSON (у <script>) не рахуються
NO_MATCH_RE = re.compile(r'<(?:p|div|span|h[1-6])[^>]*>\s*Ми\s+(?:не знайшли оголошень|нічого не знайшли)')
# «Ми знайшли 240 оголошень» / «Ми знайшли понад 1 000 оголошень» / «1 000+»
COUNT_RE = re.compile(r'Ми знайшли\s+(понад\s+)?([\d\s]+?)\s*(\+)?\s*оголошень')

def _declared_count(h):
    """(declared, beyond) з «Ми знайшли [понад] N[+] оголошень»; (None, False) якщо немає."""
    m = COUNT_RE.search(h)
    if not m:
        return None, False
    digits = re.sub(r'\s+', '', m.group(2) or '')
    beyond = bool(m.group(1) or m.group(3))
    if not digits.isdigit():
        return None, beyond
    return int(digits), beyond

def probe_range(query, price_from, price_to, max_pages, state='any', full=False):
    """Сторінка 1 діапазону: (cards_p1, declared, capped, max_page);
    full=True -> (cards_p1, declared, beyond, capped, max_page, truncated).
    capped — заявлено >=1000 АБО «понад» АБО у hrefs є page=25; рахується ДО --max-pages.
    truncated — у hrefs є сторінки далі за max_pages (результат частковий через --max-pages)."""
    h1 = get(build_url(query, price_from, price_to, state=state)).text
    if NO_MATCH_RE.search(h1):   # OLX: «Ми не знайшли…» -> фолбек-картки, не результати
        res = ({}, 0, False, False, 1, False)
    else:
        cards = {c['url']: c for c in parse_cards(h1)}
        declared, beyond = _declared_count(h1)
        pages = [int(x) for x in PAGE_RE.findall(h1)]
        max_href = max(pages) if pages else 1
        max_page = min(max_href, max_pages)
        capped = ((declared is not None and declared >= CAP) or beyond or max_href >= MAX_PAGES)
        res = (cards, declared, beyond, capped, max_page, max_href > max_page)
    return res if full else res[:2] + res[3:5]

def collect(query, price_from, price_to, workers, max_pages, state='any', max_depth=6):
    """BFS-збір: проби всіх діапазонів рівня — ПАРАЛЕЛЬНО, далі пагінація
    усіх листів одним спільним пулом. (DFS був серійним на page-1: ~15s на великих зборах.)"""
    total, leaves, warnings = {}, [], []
    level = [(price_from, price_to, 0)]
    t_probes = time.time()
    while level:
        with ThreadPoolExecutor(max_workers=min(16, workers)) as ex:
            results = list(ex.map(
                lambda r: (r, probe_range(query, r[0], r[1], max_pages, state, full=True)), level))
        next_level = []
        for (pf, pt, d), (cards, declared, beyond, capped, max_page, truncated) in results:
            tag = f"[{pf if pf is not None else '?'}-{pt if pt is not None else '?'}]"
            shown = f"{'?' if declared is None else declared}{'+' if beyond else ''}"
            say(f"  діапазон {tag}: карток {len(cards)} | заявлено {shown} | cap: {'ТАК' if capped else 'ні'}")
            keep = True
            if capped:
                if pf is None and pt is None:
                    warnings.append("  ⚠️ ВИДАЧУ ЗРІЗАНО, але ціновий фільтр не задано — додай "
                                    "--price-from/--price-to, інакше збір неповний")
                elif pf is None or pt is None:
                    warnings.append(f"  ⚠️ діапазон {tag}: для ділення потрібні ОБИДВІ межі "
                                    "--price-from і --price-to — додай другу, інакше збір неповний")
                elif pt > pf and d < max_depth:
                    mid = (pf + pt) // 2
                    if mid > pf:  # запобігти безкінечному діленню мікро-діапазону
                        next_level += [(pf, mid, d + 1), (mid + 1, pt, d + 1)]
                        keep = False
                    else:
                        warnings.append(f"  ⚠️ діапазон {tag} замалий для ділення, але cap тримається — результати неповні")
                else:
                    warnings.append(f"  ⚠️ глибина/діапазон вичерпані на {tag}, а cap тримається — результати неповні")
            if keep:
                leaves.append((pf, pt, cards, max_page))
                if truncated:
                    warnings.append(f"  ⚠️ РЕЗУЛЬТАТ ЧАСТКОВИЙ: --max-pages {max_pages} обрізав пагінацію "
                                    f"діапазону {tag} — у пагінаторі є сторінки далі; збільш --max-pages "
                                    f"(дефолт {MAX_PAGES})")
        level = next_level
    for w in dict.fromkeys(warnings):
        print(w)
    # Пагінація всіх листів паралельно (один спільний пул замість пулу на лист)
    t_pag = time.time()
    tasks = [(pf, pt, p) for pf, pt, _, max_page in leaves
             for p in range(2, max_page + 1) if max_page > 1]
    if tasks:
        with ThreadPoolExecutor(max_workers=min(16, workers)) as ex:
            rest = list(ex.map(
                lambda t: parse_cards(get(build_url(query, t[0], t[1], t[2], state=state)).text), tasks))
        for cards in rest:
            for c in cards:
                total[c['url']] = c
    for pf, pt, cards, _ in leaves:
        total.update(cards)
    say(f"  [таймінг] проби: {t_pag - t_probes:.1f}s | пагінація: {time.time() - t_pag:.1f}s")
    return total
