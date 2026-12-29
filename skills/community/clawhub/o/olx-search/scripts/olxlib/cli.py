"""Головний пайплайн CLI: пошук -> фільтри -> деталі -> прапорці -> звіт/JSON."""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from . import details, util
from .analyze import analyze
from .collect import collect
from .http import load_cookies
from .options import build_parser, validate
from .price import _fmt_price, price_num
from .parse import fresh_label
from .report import build_report
from .details import fetch_details


def empty_hint(queries, city=None):
    """Підказка при 0 результатах (після пошуку або після фільтра назв)."""
    variants = []
    for q in queries:
        q = (q or '').strip()
        if q and q not in variants:
            variants.append(q)
        if q and ' ' in q:
            head = q.split()[0]
            if head not in variants:
                variants.append(head)
    lines = ["⚠️ 0 результатів — підказка:"]
    if variants:
        lines.append("  Спробуй варіанти запитів: " + " | ".join(variants[:5]))
    lines.append("  Перевір --state any (без фільтра стану), прибери зайві --title-include/--title-exclude "
                 "або спробуй іншу форму токена (укр./рос./латиниця).")
    if city:
        lines.append(f'  Фільтр міста --city "{city}" застосовано: спробуй ширший regex '
                     f'(напр. Львів/Lviv) або прибери --city.')
    else:
        lines.append("  Місто фільтрується через --city (напр. --city Львів; латиниця "
                     "Lviv/Kyiv/Kiev/Odesa/Odessa/Kharkiv/Dnipro теж працює) або прибери фільтри.")
    return "\n".join(lines)

# ---------- main ----------
def main():
    ap = build_parser()
    args = ap.parse_args()
    city_rx = validate(ap, args)
    details.FETCH_SELLER = not args.no_seller
    util.SUMMARY = args.summary

    out_md, out_json = args.out + '_report.md', args.out + '_data.json'
    out_dir = os.path.dirname(os.path.abspath(out_md))
    try:                             # тека --out: створюємо ДО збору, щоб не втратити результат
        os.makedirs(out_dir, exist_ok=True)
    except OSError as e:
        sys.exit(f"Не можу створити теку для --out {out_dir}: {e}")
    if not os.access(out_dir, os.W_OK):
        sys.exit(f"Тека для --out недоступна для запису: {out_dir}")

    load_cookies(args.cookies)
    t0 = time.time()

    raw_q = ([args.query] if args.query else []) + (args.queries.split(',') if args.queries else [])
    queries = []
    for q in raw_q:
        q = (q or '').strip()
        if not q or q in queries:
            continue
        try:
            q.encode('utf-8')
        except UnicodeEncodeError:
            print("Помилка: аргумент запиту містить не-UTF8 байт — перевір кодування.", file=sys.stderr)
            sys.exit(2)
        queries.append(q)
    if not queries:
        print("Потрібен --query або --queries", file=sys.stderr)
        sys.exit(2)

    total = {}
    for q in queries:
        util.say(f"Збір: {q} [ціна {args.price_from}-{args.price_to}] стан={args.state} (cap-ділення глибиною {args.max_split_depth})")
        for url, c in collect(q, args.price_from, args.price_to,
                              args.workers, args.max_pages, args.state, max_depth=args.max_split_depth).items():
            total[url] = c
        util.say(f"  [multi-q] унікальних накопичено: {len(total)}")
    cards = list(total.values())
    util.say(f"Разом унікальних: {len(cards)} | пошук: {time.time() - t0:.1f}s")

    if args.title_include or args.title_exclude:
        cards = [c for c in cards
                 if (not args.title_include or re.search(args.title_include, c['title'], re.I))
                 and (not args.title_exclude or not re.search(args.title_exclude, c['title'], re.I))]
        util.say(f"Після фільтра назв: {len(cards)}")

    if city_rx:
        cards = [c for c in cards if re.search(city_rx, c.get('city') or '', re.I)]
        util.say(f"Після фільтра міста: {len(cards)}")

    if not args.no_details:
        t_det = time.time()
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            cards = list(ex.map(fetch_details, cards))
        util.say(f"Деталі: {len(cards)} | {time.time() - t_det:.1f}s")

    flags_on = not (args.no_details or args.no_flags)   # прапорці оцінюються лише з деталями
    data = sorted((analyze(c) if flags_on else c for c in cards), key=price_num)

    open(out_md, 'w', encoding='utf-8').write(build_report(
        data, ', '.join(queries), flags=flags_on, details=not args.no_details))
    open(out_json, 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"Збережено: {out_md}, {out_json} | усього {time.time() - t0:.1f}s")

    if not data:
        print(empty_hint(queries, args.city))
        sys.exit(2)

    n_red = sum(1 for c in data if c.get('reds'))
    NOT_EVAL = "прапорці не оцінювались (--no-details/--no-flags)"
    if args.summary or args.top is not None:
        print(f"📊 {len(data)} оголошень | " + (f"🚨 червоних: {n_red}" if flags_on else NOT_EVAL))
        if args.top is not None:
            for c in data[:max(0, args.top)]:
                print(f"  {_fmt_price(c)} | {(c.get('title') or '')[:60]} | {c.get('city', '')} "
                      f"| {fresh_label(c.get('date'))} | {c.get('url', '')}")
        return

    if not flags_on:
        print(f"{NOT_EVAL} — «червоних» немає, бо перевірки не було")
        return
    print(f"🚨 червоних: {n_red} | чистих: {len(data) - n_red}")
    for c in data:
        if c.get('reds'):
            print(f"  {c['price'] or '—':>8} | {c['title'][:50]:<50} | {','.join(c['reds'])}")
