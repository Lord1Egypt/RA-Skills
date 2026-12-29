"""Звіт: клітинки Markdown, продавець, таблиця + «Чисті кандидати»."""
import re
import time
from .parse import fresh_label
from .price import _fmt_price, price_num

MONTHS_GEN = {'січень': 'січня', 'лютий': 'лютого', 'березень': 'березня',
              'квітень': 'квітня', 'травень': 'травня', 'червень': 'червня',
              'липень': 'липня', 'серпень': 'серпня', 'вересень': 'вересня',
              'жовтень': 'жовтня', 'листопад': 'листопада', 'грудень': 'грудня'}

def seller_cell(s):
    """«★5.0 (1) · з березня 2015» / «без оцінок · з 2015»; рейтинг невідомий — лише «з …»."""
    if not s:
        return '—'
    parts = []
    if 'rating' in s:                       # рейтинг запитувався
        if s['rating'] is not None:
            try:
                r = float(s['rating'])
                parts.append(f"★{r:.1f} ({s.get('rating_count', 0)})")
            except (TypeError, ValueError):   # рядковий рейтинг — показати як є
                parts.append(f"★{s['rating']} ({s.get('rating_count', 0)})")
        else:
            parts.append('без оцінок')
    ms = (s.get('member_since') or '').strip()
    if ms:
        mm = ms.split()
        if mm and mm[0].lower() in MONTHS_GEN:
            mm[0] = MONTHS_GEN[mm[0].lower()]
        parts.append('з ' + ' '.join(mm).replace(' р.', ''))
    return ' · '.join(parts) or '—'

# ---------- звіт ----------
def cell(v):
    """Клітинка Markdown-таблиці: без переносів; '|' -> HTML-ентity &#124;."""
    return re.sub(r'\s+', ' ', str(v)).replace('|', '&#124;').strip()


def build_report(data, query, flags=True, details=True):
    """flags=False (--no-details/--no-flags): прапорці не оцінювались — секції «Чисті кандидати» немає."""
    lines = [f"# OLX: {query} — звіт ({time.strftime('%d.%m.%Y')})\n",
             f"Оголошень: {len(data)} | Джерело: olx.ua | curl_cffi"
             + (" + паралельні деталі" if details else "") + "\n",
             "| № | Ціна | Модель | Місто | Свіжість | Продавець | АКБ | Прапорці | Посилання |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, c in enumerate(data, 1):
        fl = '; '.join((c.get('reds') or []) + (c.get('goods') or [])) or '—'
        lines.append(f"| {i} | {cell(_fmt_price(c))} | {cell(c['title'][:50])} | {cell(c.get('city', ''))} "
                     f"| {cell(fresh_label(c.get('date')))} | {cell(seller_cell(c.get('seller') or {}))} "
                     f"| {cell(c.get('battery') or '—')} "
                     f"| {cell(fl)} | [посилання]({c['url']}) |")
    top = [c for c in data if not (c.get('reds') or [])][:10] if flags else []
    if top:
        lines.append("\n## Чисті кандидати (топ-10)\n")
        for c in top:
            lines.append(f"**{_fmt_price(c)} — {c['title'][:70]}** ({c['city']})\n\n{(c.get('desc') or '')[:400]}\n")
    return "\n".join(lines)
