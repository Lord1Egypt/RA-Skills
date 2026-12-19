#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inspect a template DOCX to get body element indices for building an edit plan.

Usage: python3 inspect_template.py <template.docx>

Prints every top-level body element with its index: paragraphs (text preview,
style, has-drawing) and tables (first rows' cell text). Use these indices as
cell_edits.table, paragraph_edits.index, section_replace.start/end, and
donor_index in the plan JSON.
"""
import sys
import zipfile
import xml.etree.ElementTree as ET

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def ptext(el):
    return ''.join(t.text or '' for t in el.iter(W + 't'))


def main():
    path = sys.argv[1]
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('word/document.xml'))
    body = root.find(W + 'body')
    ti = 0
    for i, ch in enumerate(body):
        tag = ch.tag.replace(W, '')
        if tag == 'p':
            ppr = ch.find(W + 'pPr')
            style = ''
            if ppr is not None:
                ps = ppr.find(W + 'pStyle')
                if ps is not None:
                    style = ps.get(W + 'val', '')
            draw = ch.find('.//' + W + 'drawing') is not None
            print('%03d P[%s] draw=%s :: %s' % (i, style, draw, ptext(ch)[:110]))
        elif tag == 'tbl':
            rows = ch.findall(W + 'tr')
            print('%03d TABLE #%d rows=%d' % (i, ti, len(rows)))
            for ri, r in enumerate(rows[:5]):
                cells = ['/'.join(ptext(c).split())[:34] for c in r.findall(W + 'tc')]
                print('      r%d: %s' % (ri, ' | '.join(cells)))
            ti += 1
        else:
            print('%03d %s' % (i, tag))

    # Header paragraphs
    with zipfile.ZipFile(path) as z:
        if 'word/header1.xml' in z.namelist():
            hr = ET.fromstring(z.read('word/header1.xml'))
            print('\n--- HEADER paragraphs ---')
            for i, p in enumerate(hr.iter(W + 'p')):
                print('%03d %s' % (i, repr(ptext(p))))


if __name__ == '__main__':
    main()
