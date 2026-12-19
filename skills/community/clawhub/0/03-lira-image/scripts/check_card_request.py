#!/usr/bin/env python3
"""Check a prepared single-view character card prompt and its framing-image arguments.

Supports both 16:9 6-Grid (6grid_16_9) and 9:16 4-Grid (4grid_9_16).
Usage: check_card_request.py request.json --view head-front [--layout 6grid_16_9|4grid_9_16]
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

LAYOUT_VIEWS = {
    '6grid_16_9': ['head-front', 'head-left', 'head-back', 'body-front', 'body-left', 'body-back'],
    '4grid_9_16': ['head-front', 'head-left', 'body-front', 'body-back'],
}

VIEW_LABELS = {
    'head-front': 'Front Head',
    'head-left': 'Side Profile Head',
    'head-back': 'Pure Rear Head',
    'body-front': 'Front Headless Body',
    'body-left': 'Side Profile Headless Body',
    'body-back': 'Pure Rear Headless Body',
}

VIEW_FRAMING = {
    'head-front': (
        '1:1 square tight head close-up, camera directly in front of the subject. '
        'Full crown, chin, and natural neck visible; crown-to-chin occupies ~80% of frame height '
        'with 1%-3% headroom, retaining only minimal shoulder roots and collar at the bottom.'
    ),
    'head-left': (
        '1:1 square tight left-profile head close-up, camera perpendicular to the subject left side; '
        'entire person rotated strictly 90 degrees facing image left, near shoulder occluding far shoulder. '
        'Full crown, nose profile, chin, and natural neck visible (~80% height), minimal collar/shoulder root.'
    ),
    'head-back': (
        '1:1 square tight pure rear head close-up, camera directly behind the subject facing away, '
        'showing only the back of the skull, back of ears, natural nape, and rear collar (~80% height).'
    ),
    'body-front': (
        '2:3 vertical front-facing headless body shot, camera directly in front of the subject standing upright '
        'with arms resting naturally at sides, framing from natural upper neck continuously down to complete shoe soles.'
    ),
    'body-left': (
        '2:3 vertical strict 90-degree left-profile headless body shot; neck, shoulders, ribcage, pelvis, and feet '
        'all face image left with near shoulder/arm occluding far shoulder/arm, framing from natural neck to complete shoe soles.'
    ),
    'body-back': (
        '2:3 vertical pure rear headless body shot, camera directly behind the subject facing away, '
        'showing only rear neck, rear collar, back fabric, backs of hands, rear trousers, and shoe heels from neck to soles.'
    ),
}

BODY_BOUNDARY = (
    'Top frame edge intersects upper-neck skin strictly below the entire jaw and occiput; '
    'only neck skin and studio gray background cross the top edge—all chin, jawline, mouth, ears, and skull remain above frame. '
    'Retain natural visible neck length flowing seamlessly into collar and shoulders, never capped or hollow; slight margin below shoes.'
)

STUDIO_LOCK_EN = (
    'Strictly fixed against a solid seamless neutral mid-gray studio backdrop (~#888888) with zero environment clutter or color tint; '
    'lit with professional studio portrait photography lighting combining soft diffused facial key/fill light '
    '(revealing natural skin pores and gentle facial modeling) with crisp, sharp rim/contour lighting tracing hair, ears, shoulders, '
    'sleeves, and outer silhouette cleanly off the mid-gray backdrop.'
)

HIGGSFIELD_LEAK_RE = re.compile(
    r'\b(?:higgsfield|soul\s*2\.0|soul\s*cinema|soul\s*id|ai\s*cast)\b', re.I
)
LEGACY_3VIEW_RE = re.compile(
    r'(?:三视图|三张并排|三联照|3-view\s*turnaround|three[- ]view|three\s+side[- ]by[- ]side)', re.I
)


def request_prefix(view):
    return (
        'Single subject only, appearing exactly once; one continuous photographic frame, one fixed camera angle.\n'
        f'Sole view for this request: {VIEW_LABELS[view]}.'
    )


def validate_prompt(prompt, view, layout='6grid_16_9', require_prefix=True):
    if layout not in LAYOUT_VIEWS:
        raise ValueError(f'Unsupported layout: {layout}')
    if view not in LAYOUT_VIEWS[layout]:
        raise ValueError(f'View {view} is not part of layout {layout} ({LAYOUT_VIEWS[layout]}).')
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError('Actual prompt must be a non-empty string.')
    if HIGGSFIELD_LEAK_RE.search(prompt):
        raise ValueError('Banned legacy platform term (Higgsfield/Soul/AI Cast) leaked into prompt.')
    if LEGACY_3VIEW_RE.search(prompt):
        raise ValueError('Legacy 3-view turnaround wording is abolished; use the Character Asset Card paradigm.')
    if '正背面' in prompt:
        raise ValueError('Ambiguous front-and-back phrase: use pure rear camera directly behind subject.')
    for other in VIEW_LABELS:
        if other != view and f'Sole view for this request: {VIEW_LABELS[other]}.' in prompt:
            raise ValueError('A different view contract is present in the prompt.')

    expected_direction = view.rsplit('-', 1)[1]
    directions = {
        'front': 'front', 'rear': 'back', 'back': 'back', 'side': 'left', 'left': 'left',
        '正面': 'front', '正前方': 'front', '背面': 'back', '正后方': 'back',
        '侧面': 'left', '左侧': 'left', '右侧': 'left',
    }
    for clause in re.split(r'[.;\n]', prompt):
        clause = clause.strip()
        if re.match(r'^(?:no\b|not\b|never\b|avoid\b|do not\b|without\b)', clause, re.I):
            continue
        if re.search(r'6-grid|4-grid|6grid|4grid|six-grid|four-grid|turnaround|multi-view|front/side/back|front,\s*side,\s*(?:and\s*)?back', clause, re.I):
            raise ValueError('Card-layout or multi-view planning text leaked into the single-view prompt.')
        if re.search(r'front(?:\s+view)?\s*(?:and|[/+&])\s*back', clause, re.I):
            raise ValueError('Multiple views are combined in one positive instruction.')
        if re.match(r'^(?:completion\s+note|production\s+record|source\s+note|module\s+list)\s*:', clause, re.I):
            raise ValueError('Production notes belong in the project record, not the image prompt.')
        if re.match(r'^(?:image\s*\d|ref(?:erence)?\s*[A-Za-z0-9])', clause, re.I):
            continue
        requested = re.findall(r'(?:generate|show|render|photograph|frame|capture).{0,32}?\b(front|side|rear|back)\s+(?:view|shot|head|body|profile)', clause, re.I)
        if any(directions[item.lower()] != expected_direction for item in requested):
            raise ValueError('A positive camera/view instruction conflicts with the selected view.')

    if require_prefix:
        if not prompt.lstrip().startswith(request_prefix(view)):
            raise ValueError('Missing single-subject/view prefix. Run prepare_card_request.py first.')
        has_gray = bool(re.search(r'(gray|grey)', prompt, re.I))
        has_soft_face = bool(re.search(r'(soft.*(?:facial|key|fill|light)|diffused.*light)', prompt, re.I))
        has_rim = bool(re.search(r'(rim\s*light|contour\s*light|edge\s*light)', prompt, re.I))
        if not (has_gray and has_soft_face and has_rim):
            raise ValueError(
                'Studio visual lock missing: prompt must enforce neutral mid-gray backdrop, '
                'soft facial light, and crisp sharp rim/contour light.'
            )


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_request(request, view, layout='6grid_16_9', framing_reference=None):
    validate_prompt(request.get('prompt'), view, layout=layout, require_prefix=True)
    assets = Path(__file__).resolve().parents[1] / 'assets' / 'framing'
    manifest = json.loads((assets / 'manifest.json').read_text(encoding='utf-8'))
    entries = manifest['references']
    selected = next(item for item in entries if item['view'] == view)
    expected = (
        Path(framing_reference).expanduser().resolve()
        if framing_reference else assets / selected['file']
    )
    expected_sha = sha256(expected)
    if not framing_reference and expected_sha != selected['sha256']:
        raise ValueError('Bundled framing file does not match its manifest SHA.')
    paths = request.get('referenced_image_paths')
    if not isinstance(paths, list) or not paths or not all(isinstance(p, str) for p in paths):
        raise ValueError('Actual referenced_image_paths must be a non-empty list of paths.')
    inputs = [(Path(p).expanduser().resolve(), sha256(Path(p).expanduser().resolve())) for p in paths]
    matches = [str(path) for path, digest in inputs if digest == expected_sha]
    if not matches:
        raise ValueError('Matching framing image is absent from actual image arguments.')
    if not framing_reference:
        wrong = {item['sha256'] for item in entries if item['view'] != view}
        if any(digest in wrong for _, digest in inputs):
            raise ValueError('Another bundled framing view is also present; pass only the matching view.')
        retired = {item['sha256'] for item in manifest.get('retired_references', [])}
        if any(digest in retired for _, digest in inputs):
            raise ValueError('A retired framing PNG is also present; remove the old reference before generation.')
    return {
        'layout': layout,
        'view': view,
        'framing_file': str(expected),
        'sha256': expected_sha,
        'matched_input_paths': matches,
        'framing_reference_in_arguments': True,
        'single_subject_view_prefix_in_prompt': True,
        'studio_lock_verified': True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('request', type=Path)
    parser.add_argument('--view', required=True, choices=list(VIEW_LABELS))
    parser.add_argument('--layout', default='6grid_16_9', choices=list(LAYOUT_VIEWS))
    parser.add_argument('--framing-reference', type=Path)
    args = parser.parse_args()
    try:
        request = json.loads(args.request.read_text(encoding='utf-8'))
        print(json.dumps(check_request(request, args.view, args.layout, args.framing_reference), ensure_ascii=False))
    except (OSError, ValueError, KeyError, StopIteration, AttributeError, TypeError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
