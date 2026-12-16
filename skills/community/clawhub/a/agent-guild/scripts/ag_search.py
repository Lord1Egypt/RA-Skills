"""Scope first, rank next, pack last. No persistent secondary copy of a note."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
import math
import re
import stat
import unicodedata

from ag_memory import visible
from ag_storage import _node, _read_bytes, root_path


@dataclass(frozen=True)
class Passage:
    path: str
    line: int
    text: str
    title: str
    scope: str = 'shared'
    source: str = ''
    revision: int = 0


TOKEN = re.compile(r'[\u3400-\u9fff]+|[^\W_\u3400-\u9fff]+', re.UNICODE)


def normalize(value):
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def tokens(value):
    for word in TOKEN.findall(normalize(value)):
        if len(word) > 1 and '\u3400' <= word[0] <= '\u9fff':
            for i in range(len(word) - 1):
                yield word[i:i + 2]
        else:
            yield word


def _markdown(folder, depth=0):
    if depth > 8:
        raise ValueError('Nested memory exceeds eight levels')
    for path in sorted(folder.iterdir()):
        if path.name.startswith('.') or path.name.casefold() in ('private', 'archive', 'index.md'):
            continue
        info = _node(path)
        if stat.S_ISDIR(info.st_mode):
            yield from _markdown(path, depth + 1)
        elif path.suffix.lower() == '.md':
            yield path


def _notes(path, root):
    # A heading is a retrieval cue, not an instruction for the reader.
    rel = path.relative_to(root).as_posix()
    heading = ''
    heading_line_no = 1
    body = _read_bytes(path, 2 * 1024 * 1024).decode('utf-8-sig')
    block = []
    start = 1
    for no, raw in enumerate(body.splitlines() + [''], 1):
        line = raw.strip()
        heading_line = re.match(r'^#{1,6}\s+(.+)', line)
        if block and (not line or heading_line or re.match(r'^(?:[-*+] |\d+\. )', line)
                      or sum(map(len, block)) + len(line) > 800):
            yield Passage(rel, start, ' '.join(block), heading)
            block = []
        if heading_line:
            heading = heading_line[1][:128]
            heading_line_no = no
        elif line:
            if not block:
                start = no
            block.append(line)
    if heading and not any(x.strip() and not x.startswith('#') for x in body.splitlines()):
        yield Passage(rel, heading_line_no, heading, '')


def corpus(directory, project=None, *, facts_only=False):
    root = root_path(directory)
    for fact in visible(root, project):
        yield Passage(fact.citation(), 0, fact.text, ' '.join([fact.key, *fact.aliases]),
                      fact.scope, fact.source, fact.revision)
    if facts_only:
        return
    folder = root / 'memory'
    if _node(folder, 'dir', missing=True) and _node(folder / 'shared', 'dir', missing=True):
        for path in _markdown(folder / 'shared'):
            yield from _notes(path, root)


def rank(passages, query, *, match_all=False):
    phrase = normalize(query)
    terms = set(tokens(phrase))
    if not terms or len(query) > 512 or len(terms) > 80 or not query.isprintable():
        raise ValueError('Expected 1..80 search terms, at most 512 characters')
    count, total = 0, 0
    frequency = Counter()
    candidates = []
    for item in passages:
        count += 1
        body = Counter(tokens(item.text))
        title = set(tokens(item.title))
        hits = terms.intersection(body.keys() | title)
        length = sum(body.values())
        total += length
        if not hits or (match_all and hits != terms):
            continue
        frequency.update(hits)
        # Store only query-term frequencies, not a full-text index.
        candidates.append((item, length, {k: body[k] for k in sorted(hits)}, title & hits))
    average = max(1, total / max(count, 1))
    result = []
    for item, length, hits, title in candidates:
        score = 0.0
        for term, occurrences in hits.items():
            weight = math.log1p((count - frequency[term] + .5) / (frequency[term] + .5))
            tf = occurrences + (2 if term in title else 0)
            score += weight * (tf * 2.2) / (tf + 1.2 * (.25 + .75 * length / average))
        coverage = len(hits) / len(terms)
        exact = phrase in normalize(item.text) or phrase in normalize(item.title)
        if not exact and coverage < .25:
            continue
        score = score * coverage + 2 * exact + .4 * bool(item.revision) + .5 * (item.scope != 'shared')
        result.append((score, item, {'terms': list(hits), 'title': sorted(title),
                                    'phrase': exact, 'score': round(score, 5)}))
    return sorted(result, key=lambda x: (-x[0], x[1].path, x[1].line))


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def search(directory, query, *, project=None, budget=2400, limit=5, explain=False,
           match_all=False, facts_only=False):
    """Budget covers the whole serialized JSON document, not an estimated token count."""
    if (type(limit) is not int or not 1 <= limit <= 50 or type(budget) is not int
            or not 256 <= budget <= 65536 or not isinstance(query, str)):
        raise ValueError('Expected text query, limit 1..50 and budget 256..65536 bytes')
    ranked = rank(corpus(directory, project, facts_only=facts_only), query, match_all=match_all)
    seen = set()
    result = {'ok': True, 'authority': 'notes_only', 'truncated': False, 'hits': []}
    for _, item, why in ranked:
        fingerprint = normalize(item.text)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        if len(result['hits']) == limit:
            result['truncated'] = True
            break
        row = {'path': item.path, 'line': item.line, 'text': item.text, 'scope': item.scope}
        if item.revision:
            row.update(revision=item.revision, source=item.source)
        if explain:
            row['why'] = why
        result['hits'].append(row)
        if len(compact(result).encode()) <= budget:
            continue
        result['truncated'] = True
        # Preserve the matching window, never slice through a UTF-8 sequence.
        row['partial'] = True
        row['text'] = ''
        room = budget - len(compact(result).encode())
        if room < 24:
            result['hits'].pop()
            continue
        anchor = min((pos for key in why['terms'] if (pos := item.text.lower().find(key)) >= 0), default=0)
        width = min(room, len(item.text))
        while width > 0:
            start = min(max(0, anchor - width // 3), len(item.text) - width)
            row['text'] = item.text[start:start + width]
            size = len(compact(row['text']).encode()) - 2
            if size <= room:
                break
            width = min(width - 1, width * room // size)
        if width <= 0:
            result['hits'].pop()
        break
    return result
