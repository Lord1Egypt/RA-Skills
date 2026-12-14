#!/usr/bin/env python3
"""Validate a 10x10 binary JSON matrix and optionally render a centered 18x18 SVG.
Usage: python3 validate-icon.py matrix.json [--svg preview.svg]
Quality/recognizability remains a separate review gate; valid dimensions are not approval.
"""
import argparse, hashlib, json
from pathlib import Path

def validate(rows):
    if not isinstance(rows, list) or len(rows) != 10:
        raise ValueError('Expected exactly ten rows.')
    if any(not isinstance(row, str) or len(row) != 10 or set(row) - {'0', '1'} for row in rows):
        raise ValueError('Each row must be a string of ten binary 0/1 pixels.')
    ink = [(x+4, y+4) for y, row in enumerate(rows) for x, bit in enumerate(row) if bit == '1']
    if not ink:
        raise ValueError('Icon must contain white ink.')
    return ink

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('matrix'); parser.add_argument('--svg')
    args = parser.parse_args()
    try:
        rows = json.loads(Path(args.matrix).read_text())
        ink = validate(rows)
    except (ValueError, OSError) as error:
        parser.exit(2, str(error) + '\n')
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 18 18" width="360" height="360" shape-rendering="crispEdges"><path fill="#000" d="M0 0h18v18H0z"/>' + ''.join('<rect x="%d" y="%d" width="1" height="1" fill="#fff"/>' % p for p in ink) + '</svg>\n'
    if args.svg: Path(args.svg).write_text(svg)
    print(json.dumps({'valid': True, 'canvas': [18,18], 'iconBox': [4,4,13,13], 'inkPixels': len(ink), 'bounds': [min(x for x,y in ink), min(y for x,y in ink), max(x for x,y in ink), max(y for x,y in ink)], 'svgSha256': hashlib.sha256(svg.encode()).hexdigest(), 'qualityApproved': False}))

if __name__ == '__main__': main()
