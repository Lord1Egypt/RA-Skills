"""Render exact two-panel diagrams for unfolded single-polygon Papercut designs."""
import argparse
from html import escape
import json
from pathlib import Path
import sys


def render(data, root):
    d = data['design']
    states = {s['id']: s for s in data['states']}
    if (data['project']['technique'] != 'flat_cut' or d['geometry_type'] != 'polygon' or d['folds']
            or any(s['layers'] != 1 or s['fold_ids'] for s in states.values())
            or len(d['regions']) != 1 or d['regions'][0]['kind'] != 'keep'
            or d['regions'][0]['geometry']['points'] != d['outline']
            or any(c['svg_path'] or len(c['points']) < 2 for c in d['cut_paths'])):
        raise ValueError('Flat renderer supports one unfolded polygon keep-region only; author folded/curved/holed SVGs manually.')
    w, h = data['project']['paper']['width_mm'], data['project']['paper']['height_mm']
    color = data['project']['paper']['color']
    if len(color) != 7 or color[0] != '#' or any(c not in '0123456789abcdefABCDEF' for c in color[1:]):
        raise ValueError('Paper color must be a six-digit hex color.')
    pale = '#' + ''.join(f'{round(int(color[i:i+2],16)*0.25+255*0.75):02x}' for i in (1,3,5))
    cuts = {c['id']: c for c in d['cut_paths']}
    # Exact boundary partition ensures the displayed cut progression matches the retained polygon.
    def stock_edge(a, b):
        return any(a[k] == b[k] == edge for k, edge in ((0,0),(0,w),(1,0),(1,h)))
    expected = {(tuple(a), tuple(b)) for a,b in zip(d['outline'], d['outline'][1:]+d['outline'][:1]) if not stock_edge(a,b)}
    actual = []
    for cut in cuts.values():
        actual.extend((tuple(a), tuple(b)) for a, b in zip(cut['points'], cut['points'][1:]))
    if len(actual) != len(expected) or set(actual) != expected:
        raise ValueError('Cut polylines must partition the outline boundary once in the same order.')
    accessible = set()
    for step in data['steps']:
        for cid in step['cut_ids']:
            line = cuts[cid]['points']
            start = line[0]
            on_stock = start[0] in (0,w) or start[1] in (0,h)
            if not on_stock and tuple(start) not in accessible:
                raise ValueError('Cut must start at a stock edge or an already cut point; inset outlines require a custom approach-cut SVG.')
            accessible.update(map(tuple,line))
    root = Path(root).resolve()
    assets = {a['id']: a for a in data['assets']}
    # Preflight all destinations before writing any file, including reused step assets.
    writes = [aid for step in data['steps'] for aid in step['asset_ids'] if assets[aid]['role'] == 'step_diagram']
    writes += [a['id'] for a in assets.values() if a['role'] in ('template','final_preview')]
    if len(writes) != len(set(writes)):
        raise ValueError('Each rendered step needs its own diagram asset; asset reuse would overwrite a step.')
    destinations = set()
    for asset in assets.values():
        path = asset['path'] or (f'assets/{asset["id"]}.svg' if asset['id'] in writes else None)
        if path is None:
            continue
        target = (root / path).resolve()
        if not target.is_relative_to(root / 'assets'):
            raise ValueError('Asset target must stay in package assets/')
        canonical = str(target).casefold() if sys.platform == 'win32' else str(target)
        if canonical in destinations:
            raise ValueError('Duplicate asset destinations would overwrite an image.')
        destinations.add(canonical)
        if asset['id'] in writes and (asset['media_type'] != 'image/svg+xml' or target.suffix.lower() != '.svg'):
            raise ValueError('Rendered diagram targets must use SVG format and .svg paths.')
    outline = ' '.join(f'{x},{y}' for x, y in d['outline'])

    def header(vw, vh, physical=False):
        size = f'width="{w}mm" height="{h}mm"' if physical else f'width="1200" height="{round(1200*vh/vw)}"'
        return f'<svg xmlns="http://www.w3.org/2000/svg" {size} viewBox="0 0 {vw} {vh}" data-design-id="{escape(d["id"])}"><defs><pattern id="discard" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L6 0" stroke="#d5ccbf" stroke-width=".4"/></pattern></defs>'

    def panel(state, active=(), template=False):
        detached = state['detached'] and not template
        parts = []
        if not detached:
            parts.append(f'<rect width="{w}" height="{h}" fill="{"#ffffff" if template else pale}" stroke="#786b5d" stroke-width=".4"/>')
            if state['traced'] or template:
                parts.append(f'<rect width="{w}" height="{h}" fill="url(#discard)"/>')
        if detached or state['traced'] or template:
            parts.append(f'<polygon points="{outline}" fill="{"#ffffff" if template else color}" stroke="#302d2b" stroke-width=".65"/>')
        if not template:
            for cid in state['completed_cut_ids']:
                pts = ' '.join(f'{x},{y}' for x,y in cuts[cid]['points'])
                parts.append(f'<polyline points="{pts}" fill="none" stroke="#24765c" stroke-width="1.3"/>')
            for cid in active:
                pts = ' '.join(f'{x},{y}' for x,y in cuts[cid]['points'])
                start = cuts[cid]['points'][0]
                end = cuts[cid]['points'][-1]
                parts.extend([f'<polyline points="{pts}" fill="none" stroke="#c12431" stroke-width="1.8" stroke-dasharray="3 2"/>',
                    f'<circle cx="{start[0]}" cy="{start[1]}" r="2.5" fill="#fff" stroke="#c12431" stroke-width=".7"/>',
                    f'<rect x="{end[0]-2}" y="{end[1]-2}" width="4" height="4" fill="#c12431"/>'])
        return ''.join(parts)

    def save(asset, svg):
        path = asset['path'] or f'assets/{asset["id"]}.svg'
        target = (root / path).resolve()
        if not target.is_relative_to(root / 'assets'):
            raise ValueError('SVG target must stay in package assets/')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(svg + '</svg>', encoding='utf-8')
        asset.update(path=path, status='generated', reason=None)

    for step in data['steps']:
        before, after = states[step['before_state_id']], states[step['after_state_id']]
        vw, vh = w*2+30, h+64
        svg = header(vw, vh)
        svg += f'<rect width="{vw}" height="{vh}" fill="#fffdf8"/><g font-family="Microsoft YaHei, sans-serif" fill="#302d2b">'
        svg += f'<text x="10" y="11" font-size="6">{step["order"]:02d}  {escape(step["title"])}</text>'
        for x, label, state, active in ((10, '操作前 / BEFORE', before, step['cut_ids']), (w+20, '操作后 / AFTER', after, ())):
            svg += f'<text x="{x}" y="22" font-size="4">{label} · {escape(state["label"])}</text><g transform="translate({x},28)">{panel(state,active)}</g>'
        svg += f'<text x="10" y="{h+40}" font-size="3.6">实线：描线　斜纹：废纸　虚线：本步剪线（圆点起、方点止）　粗实线：已剪</text>'
        svg += f'<text x="10" y="{h+49}" font-size="3.5">{escape(step["checkpoint"])}</text></g>'
        for aid in step['asset_ids']:
            if assets[aid]['role'] == 'step_diagram':
                save(assets[aid], svg)
    for asset in assets.values():
        if asset['role'] == 'template':
            svg = header(w,h,True) + panel(states[data['steps'][-1]['after_state_id']], template=True)
            svg += '<g font-family="sans-serif" font-size="3" fill="#302d2b"><path d="M10 10h20M10 8v4M30 8v4" stroke="#302d2b" stroke-width=".4"/><text x="10" y="17">20 mm — print 100%</text></g>'
            save(asset, svg)
        elif asset['role'] == 'final_preview':
            svg = header(w,h) + f'<rect width="{w}" height="{h}" fill="#fffdf8"/><polygon points="{outline}" fill="{color}"/>'
            save(asset, svg)
    data['validation']['visual_review'] = dict(result='not_checked', method='', evidence='')
    if data['status'] == 'ready':
        data['status'] = 'draft'
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tutorial', type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.tutorial.read_text(encoding='utf-8'))
        from validate_tutorial import validate
        errors = validate(data, args.tutorial.parent, check_files=False)
        if errors:
            raise ValueError('Invalid input data: ' + '; '.join(errors))
        data = render(data, args.tutorial.parent)
        args.tutorial.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    except (ValueError, KeyError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(f'Rendered geometry assets: {args.tutorial.parent / "assets"}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
