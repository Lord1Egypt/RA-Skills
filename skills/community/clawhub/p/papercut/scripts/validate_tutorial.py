"""Offline Papercut 1.0.0 schema, integrity and delivered-file checks."""
import argparse
import json
import math
from pathlib import Path, PurePosixPath
import sys
import xml.etree.ElementTree as ET

try:
    from jsonschema import Draft202012Validator
except ImportError:
    raise SystemExit('Missing dependency: python -m pip install "jsonschema>=4.18,<5"')

SCHEMA = Path(__file__).resolve().parents[1] / 'references/tutorial.schema.json'


def simple_polygon(points):
    """Reject zero edges, zero area and non-adjacent segment intersections."""
    n = len(points)
    if len({tuple(p) for p in points}) != n:
        return False
    area = sum(points[i][0] * points[(i+1) % n][1] - points[(i+1) % n][0] * points[i][1] for i in range(n))
    if abs(area) < 1e-8:
        return False

    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])

    def on(a, b, p):
        return abs(cross(a, b, p)) < 1e-8 and all(min(a[k], b[k])-1e-8 <= p[k] <= max(a[k], b[k])+1e-8 for k in (0, 1))

    for i in range(n):
        a, b = points[i], points[(i+1) % n]
        for j in range(i+1, n):
            if j == i+1 or (i == 0 and j == n-1):
                continue
            c, d = points[j], points[(j+1) % n]
            if (cross(a,b,c)*cross(a,b,d) < 0 and cross(c,d,a)*cross(c,d,b) < 0) or any((on(a,b,c), on(a,b,d), on(c,d,a), on(c,d,b))):
                return False
    return True


def validate(data, root, check_files=True):
    root = Path(root).resolve()
    schema = json.loads(SCHEMA.read_text(encoding='utf-8'))
    errors = [f"schema/{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in Draft202012Validator(schema).iter_errors(data)]
    if errors:
        return errors

    def fail(message):
        errors.append(message)

    def index(items, name):
        result = {item['id']: item for item in items}
        if len(result) != len(items):
            fail(f'{name}: duplicate IDs')
        return result

    design = data['design']
    states = index(data['states'], 'states')
    assets = index(data['assets'], 'assets')
    cuts = index(design['cut_paths'], 'cut_paths')
    folds = index(design['folds'], 'folds')
    materials = index(data['materials'], 'materials')
    index(data['steps'], 'steps')
    index(design['regions'], 'regions')
    width, height = data['project']['paper']['width_mm'], data['project']['paper']['height_mm']

    def refs(values, target, context):
        for value in values:
            if value not in target:
                fail(f'{context}: unknown ID {value}')

    def points(values, context):
        if any(not math.isfinite(v) or v < 0 or v > (width, height)[k] for p in values for k, v in enumerate(p)):
            fail(f'{context}: coordinates outside paper or nonfinite')

    points(design['outline'], 'outline')
    if not simple_polygon(design['outline']):
        fail('outline: polygon is degenerate or self-intersecting')
    for region in design['regions']:
        g = region['geometry']
        points(g['points'], region['id'])
        if bool(g['points']) == bool(g['svg_path']):
            fail(f"{region['id']}: choose points or svg_path exclusively")
        if g['points'] and (len(g['points']) < 3 or not simple_polygon(g['points'])):
            fail(f"{region['id']}: invalid polygon")
    if not any(r['kind'] == 'keep' for r in design['regions']):
        fail('regions: at least one keep region required')
    for cut in cuts.values():
        points(cut['points'], cut['id'])
        if bool(cut['points']) == bool(cut['svg_path']) or (cut['points'] and len(cut['points']) < 2):
            fail(f"{cut['id']}: choose a polyline with >=2 points or svg_path")
    for fold in folds.values():
        points(fold['line'], fold['id'])
    if data['project']['technique'] == 'flat_cut' and folds:
        fail('flat_cut cannot contain folds')
    if data['project']['technique'] == 'fold_cut' and not folds:
        fail('fold_cut requires fold metadata')

    for state in states.values():
        if state['design_id'] != design['id']:
            fail(f"{state['id']}: wrong design_id")
        refs(state['fold_ids'], folds, state['id'])
        refs(state['completed_cut_ids'], cuts, state['id'])
        active = state['fold_ids']
        expected = folds[active[-1]]['layers_after'] if active and active[-1] in folds else 1
        if state['layers'] != expected:
            fail(f"{state['id']}: layers inconsistent with active folds")
        if state['detached'] and set(state['completed_cut_ids']) != set(cuts):
            fail(f"{state['id']}: detached before all cuts completed")

    previous = None
    for order, step in enumerate(data['steps'], 1):
        sid = step['id']
        if step['order'] != order:
            fail(f'{sid}: order must be consecutive')
        refs([step['before_state_id'], step['after_state_id']], states, sid)
        refs(step['asset_ids'], assets, sid)
        refs(step['material_ids'], materials, sid)
        refs(step['cut_ids'], cuts, sid)
        if previous is not None and previous != step['before_state_id']:
            fail(f'{sid}: broken state chain')
        previous = step['after_state_id']
        if step['before_state_id'] in states and step['after_state_id'] in states:
            before, after = states[step['before_state_id']], states[step['after_state_id']]
            old, new = set(before['completed_cut_ids']), set(after['completed_cut_ids'])
            if step['action'] == 'cut':
                if not step['cut_ids'] or old.intersection(step['cut_ids']) or new != old.union(step['cut_ids']):
                    fail(f'{sid}: cut state delta must equal new cut_ids')
            elif step['cut_ids'] or new != old:
                fail(f'{sid}: non-cut action cannot change cuts')
            if step['action'] == 'fold' and not set(before['fold_ids']) < set(after['fold_ids']):
                fail(f'{sid}: fold must add an active fold')
            if step['action'] == 'unfold' and not set(after['fold_ids']) < set(before['fold_ids']):
                fail(f'{sid}: unfold must remove an active fold')
            old_folds, new_folds = before['fold_ids'], after['fold_ids']
            if step['action'] == 'fold':
                if len(new_folds) != len(old_folds)+1 or new_folds[:-1] != old_folds:
                    fail(f'{sid}: fold must append one fold to the ordered stack')
            elif step['action'] == 'unfold':
                if len(new_folds) >= len(old_folds) or old_folds[:len(new_folds)] != new_folds:
                    fail(f'{sid}: unfold must remove folds from the end of the stack')
            elif new_folds != old_folds or before['layers'] != after['layers']:
                fail(f'{sid}: non-fold action must preserve fold stack and layers')
        diagrams = [assets[a] for a in step['asset_ids'] if a in assets and assets[a]['role'] == 'step_diagram' and assets[a]['source'] == 'geometry']
        if not any({step['before_state_id'], step['after_state_id']} <= set(a['state_ids']) for a in diagrams):
            fail(f'{sid}: needs a geometry diagram with before/after state references')

    roles = {a['role'] for a in assets.values()}
    for role in ('template', 'final_preview'):
        if role not in roles:
            fail(f'missing asset role: {role}')
    if data['request']['image_mode'] == 'hybrid' and not any(a['role'] == 'cover' and a['source'] == 'ai' for a in assets.values()):
        fail('hybrid mode requires an AI cover asset record')

    seen_paths = {}
    for asset in assets.values():
        aid = asset['id']
        if asset['design_id'] != design['id']:
            fail(f'{aid}: wrong design_id')
        refs(asset['state_ids'], states, aid)
        path = asset['path']
        if path is None:
            continue
        pp = PurePosixPath(path)
        if pp.is_absolute() or '..' in pp.parts or '\\' in path or ':' in path or not path.startswith('assets/'):
            fail(f'{aid}: path must stay in package assets/')
            continue
        target = (root / path).resolve()
        if not target.is_relative_to(root):
            fail(f'{aid}: path escapes package')
            continue
        canonical = str(target).casefold() if sys.platform == 'win32' else str(target)
        if canonical in seen_paths:
            fail(f'{aid}: duplicate asset path used by {seen_paths[canonical]}')
        seen_paths[canonical] = aid
        if not check_files:
            continue
        if not target.is_file() or target.stat().st_size == 0:
            fail(f'{aid}: missing/empty file {path}')
            continue
        try:
            content = target.read_bytes()
            mime = asset['media_type']
            if mime == 'image/svg+xml':
                svg = ET.fromstring(content)
                if svg.tag != '{http://www.w3.org/2000/svg}svg' or svg.get('data-design-id') != design['id']:
                    fail(f'{aid}: SVG root/design marker mismatch')
                for element in svg.iter():
                    tag = element.tag.rsplit('}', 1)[-1]
                    if tag in ('script', 'foreignObject'):
                        fail(f'{aid}: active SVG content')
                    for key, value in element.attrib.items():
                        if key.lower().startswith('on') or ('href' in key and not value.startswith('#')):
                            fail(f'{aid}: active or external SVG dependency')
            elif mime == 'image/png' and not content.startswith(b'\x89PNG\r\n\x1a\n'):
                fail(f'{aid}: PNG signature mismatch')
            elif mime == 'image/jpeg' and not content.startswith(b'\xff\xd8\xff'):
                fail(f'{aid}: JPEG signature mismatch')
            elif mime == 'image/webp' and not (content[:4] == b'RIFF' and content[8:12] == b'WEBP'):
                fail(f'{aid}: WebP signature mismatch')
        except (OSError, ET.ParseError) as exc:
            fail(f'{aid}: unreadable image: {exc}')

    if data['status'] == 'ready':
        if any(a['status'] != 'generated' for a in assets.values()):
            fail('ready requires all listed assets generated; omit explicitly declined optional assets')
        if any(data['validation'][key]['result'] != 'passed' for key in ('geometry_review', 'visual_review')):
            fail('ready requires passed geometry and visual review')
        last = states.get(data['steps'][-1]['after_state_id'])
        if last and (not last['detached'] or last['layers'] != 1):
            fail('ready requires final detached, unfolded result')
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tutorial', type=Path)
    parser.add_argument('--data-only', action='store_true', help='Do not check image files')
    args = parser.parse_args()
    try:
        data = json.loads(args.tutorial.read_text(encoding='utf-8'), parse_constant=lambda s: (_ for _ in ()).throw(ValueError(f'Nonfinite JSON: {s}')))
        errors = validate(data, args.tutorial.parent, not args.data_only)
    except (ValueError, OSError) as exc:
        errors = [str(exc)]
    print(json.dumps(dict(valid=not errors, files_checked=not args.data_only, physical_trial_verified=False, errors=errors), ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
