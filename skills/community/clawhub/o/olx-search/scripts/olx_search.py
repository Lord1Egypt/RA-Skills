#!/usr/bin/env python3
"""Тонкий вхід OLX-пошуковика. Реалізація — у пакеті scripts/olxlib/."""
import sys
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from olxlib.http import (CAP, MAX_PAGES, DEFAULT_COOKIES, cookies, get,
                         load_cookies, fetch_rating)
from olxlib.parse import (clean, parse_cards, UA_MON, fresh_label, build_url,
                          CITY_ALIASES, normalize_city)
from olxlib.price import price_num, _fmt_price
from olxlib.details import (parse_seller, fetch_details, FETCH_SELLER,
                            _ld_items, _ld_price, _is_product, _ld_images)
from olxlib.collect import collect, probe_range
from olxlib.analyze import RED, SCREEN_INTACT, GOOD, BAT, has_neg, analyze
from olxlib.report import seller_cell, build_report, cell
from olxlib.cli import main

if __name__ == '__main__':
    main()
