#!/usr/bin/env python3
"""Calculate one APC invoice locally. Read a JSON object from stdin."""
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, localcontext


REQUIRED = {'source', 'target', 'apc', 'rate', 'discountPct', 'taxPct',
            'taxableExtra', 'untaxedExtra', 'localFee', 'sourceDigits', 'targetDigits'}


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate field')
    return obj


def calculate(data):
    if not isinstance(data, dict) or not REQUIRED <= data.keys() <= REQUIRED | {'budget'}:
        raise ValueError('Check required and optional fields in SKILL.md')
    for key in ('source', 'target'):
        if not isinstance(data[key], str) or not re.fullmatch('[A-Z]{3}', data[key]):
            raise ValueError(f'{key}: expected a three-letter currency code')

    def unit(key):
        digits = data[key]
        if type(digits) is not int or not 0 <= digits <= 4:
            raise ValueError(f'{key}: expected integer 0–4')
        return Decimal(1).scaleb(-digits)

    def number(key, quantum=None):
        text = data[key]
        if not isinstance(text, str) or not re.fullmatch(r'[0-9]{1,15}(?:\.[0-9]{1,12})?', text):
            raise ValueError(f'{key}: expected a nonnegative decimal string')
        value = Decimal(text)
        if quantum is not None and value != value.quantize(quantum):
            raise ValueError(f'{key}: too many currency decimals')
        return value

    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        src, dst = unit('sourceDigits'), unit('targetDigits')
        rate = number('rate')
        if not rate or (data['source'] == data['target'] and (rate != 1 or src != dst)):
            raise ValueError('Use a positive rate; same currency requires rate 1 and equal digits')
        discount, tax = number('discountPct'), number('taxPct')
        if discount > 100:
            raise ValueError('discountPct must not exceed 100')
        net = (number('apc', src) * (100 - discount) / 100).quantize(src)
        base = net + number('taxableExtra', src)
        vat = (base * tax / 100).quantize(src)
        invoice = (base + vat + number('untaxedExtra', src)).quantize(src)
        converted = (invoice * rate).quantize(dst)
        total = (converted + number('localFee', dst)).quantize(dst)
        amounts = {'netApc': net, 'taxBase': base.quantize(src), 'tax': vat,
                   'invoice': invoice, 'converted': converted, 'total': total}
        if 'budget' in data:
            amounts['remaining'] = (number('budget', dst) - total).quantize(dst)
        return {'source': data['source'], 'target': data['target'],
                **{key: format(value, 'f') for key, value in amounts.items()}}


if __name__ == '__main__':
    try:
        request = json.load(sys.stdin, object_pairs_hook=unique_fields)
        print(json.dumps(calculate(request)))
    except (ValueError, RecursionError) as error:
        sys.exit(f'Invalid calculation: {error}')
