"""Ціни: нормалізація в float і підпис для звіту."""
import re


def price_num(v):
    """Ціна як float (inf = немає/не парситься). Приймає: картку {'price': ...},
    API-оффер з params[].value.value, вкладений {'value': ...}, int/float,
    рядок '396 грн.' або None. Ніколи не кидає TypeError/ValueError."""
    if isinstance(v, dict):
        if 'params' in v:
            v = next((p.get('value') for p in (v.get('params') or [])
                      if isinstance(p, dict) and p.get('key') == 'price'), None)
        elif 'price' in v:
            v = v.get('price')
        if isinstance(v, dict):
            v = v.get('value')
            if isinstance(v, dict):
                v = v.get('value')
    if v is None or v == '' or isinstance(v, bool):
        return float('inf')
    if isinstance(v, (int, float)):
        return float(v)
    if str(v).strip().rstrip('.').lower() == 'безкоштовно':
        return 0.0
    m = re.search(r'\d+(?:[.,]\d+)?', str(v).replace('\xa0', '').replace(' ', ''))
    if not m:
        return float('inf')
    try:
        return float(m.group(0).replace(',', '.'))
    except ValueError:
        return float('inf')


def _fmt_price(c):
    """Числова ціна -> «N грн.»; «Безкоштовно» -> 0 грн. (через price_num);
    без числа — сирий підпис («Обмін», «Договірна») замість риски."""
    p = price_num(c)
    if p == float('inf'):
        raw = c.get('price')
        if isinstance(raw, str) and raw.strip():
            return ' '.join(raw.split())[:40]
        return '—'
    if p == int(p):
        return f'{int(p)} грн.'
    return ('%f' % p).rstrip('0').rstrip('.') + ' грн.'
