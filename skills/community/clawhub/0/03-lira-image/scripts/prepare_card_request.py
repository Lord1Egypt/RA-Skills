#!/usr/bin/env python3
"""Prepare one view's image-generation request for 16:9 6-Grid or 9:16 4-Grid Character Asset Card."""
import argparse
import json
import re
from pathlib import Path

from check_card_request import (
    BODY_BOUNDARY,
    LAYOUT_VIEWS,
    STUDIO_LOCK_EN,
    VIEW_FRAMING,
    VIEW_LABELS,
    check_request,
    request_prefix,
    sha256,
    validate_prompt,
)


def prepare_request(source, view, layout='6grid_16_9', framing_reference=None):
    if not isinstance(source, dict):
        raise ValueError('Input must be an image-argument JSON object.')
    prompt = source.get('prompt')
    validate_prompt(prompt, view, layout=layout, require_prefix=False)
    paths = source.get('referenced_image_paths', [])
    if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
        raise ValueError('referenced_image_paths must be a list of file paths.')

    assets = Path(__file__).resolve().parents[1] / 'assets' / 'framing'
    selected = (
        Path(framing_reference).expanduser().resolve()
        if framing_reference else assets / f'{view}.png'
    )
    expected_sha = sha256(selected)
    paths = list(paths)
    if not any(sha256(Path(p).expanduser()) == expected_sha for p in paths):
        paths.append(str(selected))

    if not prompt.lstrip().startswith(request_prefix(view)):
        if framing_reference:
            framing = 'Camera direction and framing follow the explicitly supplied single-view framing reference.'
        else:
            framing = VIEW_FRAMING[view]
            if view.startswith('body-'):
                framing += ' ' + BODY_BOUNDARY
        prompt = request_prefix(view) + '\n' + framing + '\n\n' + prompt.strip()

    has_gray = bool(re.search(r'(gray|grey)', prompt, re.I))
    has_soft = bool(re.search(r'(soft.*(?:facial|key|fill|light)|diffused.*light)', prompt, re.I))
    has_rim = bool(re.search(r'(rim\s*light|contour\s*light|edge\s*light)', prompt, re.I))
    if not (has_gray and has_soft and has_rim):
        prompt = prompt.rstrip() + '\n' + STUDIO_LOCK_EN

    framing_index = next(
        i for i, p in enumerate(paths, 1)
        if sha256(Path(p).expanduser()) == expected_sha
    )
    role = (
        f'Image {framing_index} controls ONLY the camera angle and frame boundaries for this single view—it is NOT a second character; '
        'do not transfer its mannequin face, white resin material, bald head, light gray outfit, or body build.'
    )
    if role not in prompt:
        prompt += '\n' + role

    request = dict(source, layout=layout, view=view, prompt=prompt, referenced_image_paths=paths)
    check_request(request, view, layout=layout, framing_reference=framing_reference)
    return request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Only this view: visible appearance, outfit, and reference roles')
    parser.add_argument('--view', choices=list(VIEW_LABELS), required=True)
    parser.add_argument('--layout', choices=list(LAYOUT_VIEWS), default='6grid_16_9')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--framing-reference', type=Path)
    args = parser.parse_args()
    try:
        source_obj = json.loads(args.source.read_text(encoding='utf-8'))
        request = prepare_request(source_obj, args.view, args.layout, args.framing_reference)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open('x', encoding='utf-8') as output:
            json.dump(request, output, ensure_ascii=False, indent=2)
            output.write('\n')
        print(json.dumps({
            'layout': args.layout,
            'view': args.view,
            'output': str(args.output),
            'input_checked': True,
            'image_generation_called': False,
        }, ensure_ascii=False))
    except (OSError, ValueError, KeyError, StopIteration, AttributeError, TypeError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
