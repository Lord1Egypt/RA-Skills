# -*- coding: utf-8 -*-
"""Analyze Garmin Connect IQ .PRG files (read-only).

Usage:
    python analyze_prg.py [APPS_DIR] [OUTPUT_TXT]

Defaults: APPS_DIR=D:/GARMIN/APPS  OUTPUT_TXT=prg_analysis.txt
Identifies the private Monkey C bytecode container, extracts header magic,
ASCII strings (class/method names give away each app), and companion files.
"""
import os, re, struct, sys

APPS = sys.argv[1] if len(sys.argv) > 1 else 'D:/GARMIN/APPS'
OUTF = sys.argv[2] if len(sys.argv) > 2 else 'prg_analysis.txt'
OUT = []
def p(*a):
    OUT.append(' '.join(str(x) for x in a))

def hexdump(data, n=96):
    lines = []
    for off in range(0, min(len(data), n), 16):
        chunk = data[off:off+16]
        hx = ' '.join(f'{b:02X}' for b in chunk)
        asc = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        lines.append(f'  {off:04X}: {hx:<48} {asc}')
    return '\n'.join(lines)

def strings(data, minlen=5, limit=80):
    found = re.findall(rb'[\x20-\x7e]{%d,}' % minlen, data)
    out, seen = [], set()
    for s in found:
        t = s.decode('ascii')
        if t not in seen:
            seen.add(t); out.append(t)
        if len(out) >= limit:
            break
    return out

prgs = [f for f in os.listdir(APPS) if f.lower().endswith('.prg')]
p('=' * 70)
p('PRG FILES IN', APPS, '->', prgs)
for fn in sorted(prgs):
    path = os.path.join(APPS, fn)
    data = open(path, 'rb').read()
    p(''); p('=' * 70)
    p(f'FILE {fn}  size={len(data)} bytes')
    if len(data) == 0:
        p('  EMPTY FILE'); continue
    p('HEADER (first 96 bytes):'); p(hexdump(data, 96))
    magic = data[:4]
    p(f'magic bytes: {magic!r}  (ELF magic = 7f 45 4c 43)')
    p('contains D0 00 D0 00:', b'\xd0\x00\xd0\x00' in data[:64])
    p('contains 60 60 C0 DE:', b'\x60\x60\xc0\xde' in data[:64])
    p('ASCII STRINGS (dedup, first 80):')
    for s in strings(data):
        p('   ', s[:120])

p(''); p('=' * 70); p('COMPANION FILES')
for sub in ('SETTINGS', 'DATA', 'LOGS'):
    d = os.path.join(APPS, sub)
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            fp = os.path.join(d, fn); sz = os.path.getsize(fp)
            p(f'{fp}  ({sz} bytes)')
            if 0 < sz <= 2048:
                p(hexdump(open(fp, 'rb').read(), min(sz, 256)))

with open(OUTF, 'w', encoding='utf-8') as f:
    f.write('\n'.join(OUT))
print('written', len(OUT), 'lines ->', OUTF)
