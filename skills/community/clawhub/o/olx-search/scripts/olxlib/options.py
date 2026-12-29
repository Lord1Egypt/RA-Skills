"""CLI-опції: argparse-декларація, дефолти, валідація (воркери/діапазон/regex)."""
import argparse
import re
import sys
from .http import DEFAULT_COOKIES, MAX_PAGES
from .parse import normalize_city


def build_parser():
    ap = argparse.ArgumentParser(description='OLX.ua пошук + деталі (curl_cffi)')
    ap.add_argument('--query', help='запит, напр. ipad-lte (або --queries)')
    ap.add_argument('--queries', help='кілька запитів через кому; картки дедупляться за URL')
    ap.add_argument('--title-include', help='regex (re.I): лишити лише картки, чия назва матчить — ДО деталей')
    ap.add_argument('--title-exclude', help='regex (re.I): викинути картки, чия назва матчить — ДО деталей')
    ap.add_argument('--city', metavar='REGEX',
                    help='regex (re.I) по місту картки, матч будь-де (напр. Львів ловить «Львів, Залізничний»; '
                         'латиниця Lviv/Kyiv/Kiev/Odesa/Odessa/Kharkiv/Dnipro теж працює) — ДО деталей')
    ap.add_argument('--no-flags', action='store_true',
                    help='без прапорців iCloud/екран/АКБ (для запчастин і не-техніки); прапорці не оцінюються')
    ap.add_argument('--price-from', type=int)
    ap.add_argument('--price-to', type=int)
    ap.add_argument('--workers', type=int, default=40,
                    help='воркери (>=1; keep-alive; 40 = 28 req/s, 60 = 33 req/s — стеля сервера)')
    ap.add_argument('--max-pages', type=int, default=MAX_PAGES)
    ap.add_argument('--max-split-depth', type=int, default=6,
                    help='макс. глибина рекурсивного ділення ціни при cap')
    ap.add_argument('--state', choices=['used', 'new', 'any'], default='any',
                    help='стан: за замовчуванням any (used/new звужують лише де стан заповнений)')
    ap.add_argument('--cookies', default=DEFAULT_COOKIES,
                    help='Netscape jar; дефолт — olx_cookies.txt поруч зі скриптом')
    ap.add_argument('--out', default='olx', help='префікс файлів (report.md, data.json)')
    ap.add_argument('--no-details', action='store_true',
                    help='тільки картки, без деталей (прапорці/описи/продавець/фото не збираються)')
    ap.add_argument('--no-seller', action='store_true',
                    help='без даних продавця: ні рейтингу, ні «на OLX з», ні last_seen; колонка Продавець = — '
                         '(економить ~1 запит на оголошення)')
    ap.add_argument('--summary', action='store_true',
                    help='компактний stdout: лише підсумок (повні дані — у файлах)')
    ap.add_argument('--top', type=int, default=None, metavar='N',
                    help='показати в stdout лише топ-N рядків (повні дані — у файлах)')
    return ap


def validate(ap, args):
    if args.workers < 1:
        ap.error('--workers має бути >= 1')
    if args.max_pages < 1:
        ap.error('--max-pages має бути >= 1')
    if args.max_split_depth < 0:
        ap.error('--max-split-depth має бути >= 0')
    if (args.price_from is not None and args.price_to is not None
            and args.price_from > args.price_to):
        ap.error('--price-from не може бути більшим за --price-to')
    city_rx = normalize_city(args.city) if args.city else None
    for opt, rx in (('--title-include', args.title_include), ('--title-exclude', args.title_exclude),
                    ('--city', city_rx)):           # валідація ДО будь-якого мережевого запиту
        if rx:
            try:
                re.compile(rx)
            except re.error as e:
                print(f"Помилка: невалідний regex для {opt}: {e}", file=sys.stderr)
                sys.exit(2)
    return city_rx
