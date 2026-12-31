from pathlib import Path

from .hooks import check_hooks
from .io import file_lock, read_json, safe_id, sha256_file, write_json_atomic
from .project import verify_project
from .state import _find_chapter_body_path

PHASES = ('立项', '规划', '创作', '收束', '精修', '定稿')
ROUNDS = ('structure', 'characters', 'pacing', 'language')


def checkpoints(chapters, group):
    count = 0
    for i, chapter in enumerate(chapters):
        count += 1
        end = i + 1 == len(chapters) or chapter.split('-')[0] != chapters[i+1].split('-')[0]
        if end or count == group:
            yield 'group', chapter
            count = 0
        if end:
            yield 'volume', chapter


def validate(root, book, phase, data=None):
    chapters = book['chapters']
    last = chapters[-1]
    gates = list(checkpoints(chapters, book['group']))
    if phase >= 3:
        gates.append(('ending', last))
    if phase >= 4:
        gates.extend((kind, last) for kind in ROUNDS)
    if data is not None:
        target = (data['kind'], data['chapter'])
        if target not in gates or not isinstance(data.get('evidence'), str) or not data['evidence'].strip():
            raise ValueError('Invalid review target or missing evidence')
        if target[0] == 'ending' and not all(data.get(k) is True for k in ('main_closed', 'characters_checked')):
            raise ValueError('Unconfirmed ending')
        gates = gates[:gates.index(target) + 1]
    result = verify_project(root)
    if result['errors']:
        raise ValueError(result['errors'])
    base = root / '.novelforge'
    states = base / 'state/chapters'
    if any(p.stem not in chapters for p in states.glob('*.json')):
        raise ValueError('Unplanned chapter')
    hashes = []
    for chapter in chapters:
        path = states / (chapter + '.json')
        if not path.exists() or read_json(path)['status'] not in ('SETTLED', 'DELIVERABLE'):
            raise ValueError('Unsettled: ' + chapter)
        hashes.append([sha256_file(_find_chapter_body_path(root, chapter)),
                       sha256_file(base / 'settlements' / (chapter + '.json'))])
        if chapter == gates[-1][1]:
            break
    if data is None or gates[-1][0] == 'ending':
        check_hooks(root, chapters, book['events'], closing=True)
    for kind, chapter in gates:
        key = kind + ':' + chapter
        versions = hashes[:chapters.index(chapter) + 1]
        if data is not None and (kind, chapter) == target:
            if not isinstance(data.get('issues'), list):
                raise ValueError('Expected issues list')
            book['reviews'][key] = dict(data, versions=versions)
            return
        record = book['reviews'].get(key, {})
        if record.get('versions') != versions or record.get('issues') != []:
            raise ValueError('Missing, blocked or stale: ' + key)


def run(root, action, data=None):
    root = Path(root).resolve()
    path = root / '.novelforge/state/book.json'
    if not path.with_name('project.json').is_file():
        raise ValueError('Initialize project first')
    with file_lock(path.with_suffix('.lock')):
        book = read_json(path) if path.exists() else dict(phase=PHASES[0], reviews={}, events=[])
        phase = PHASES.index(book['phase'])
        if action == 'status':
            if phase >= 3:
                try:
                    validate(root, book, phase - 1)
                except (OSError, ValueError, KeyError) as exc:
                    return dict(book, status='FAIL', blocker=str(exc))
            return book
        if action == 'advance' and phase < 5:
            if phase == 1 and not book.get('chapters'):
                raise ValueError('Missing plan')
            if phase >= 2:
                validate(root, book, phase)
            book['phase'] = PHASES[phase + 1]
        elif action == 'plan' and phase == 1:
            chapters = data.get('chapters')
            group = data.get('group', 5)
            if not isinstance(chapters, list) or not chapters or not all(map(safe_id, chapters)) or len(set(chapters)) != len(chapters):
                raise ValueError('Expected unique chapter ids')
            if type(group) is not int or group < 1:
                raise ValueError('Invalid group size')
            book.update(chapters=chapters, group=group)
        elif action == 'review' and 2 <= phase <= 4:
            validate(root, book, phase, data)
        elif action == 'hooks' and phase == 2:
            check_hooks(root, book['chapters'], data['events'], closing=False)
            book['events'] = data['events']
        elif action == 'reopen' and phase >= 3:
            book.update(phase='创作', reviews={})
        else:
            raise ValueError('Invalid book action for ' + book['phase'])
        write_json_atomic(path, book)
        return book
