"""Optional, read-only source-document diagnostics for human maintainers.

Usage:
  slim.py breakdown FILE
  slim.py coupling LITERAL FILE [FILE ...]
  slim.py verify SOURCE COMPANION --start FULL_HEADING [--end FULL_HEADING]

No recursive walk. Results go to stdout. A coupling run only covers the
explicit inputs; zero matches never prove there are no dependencies.
"""
import argparse
import json
from pathlib import Path
import re
import sys

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES = 32


def read(path):
    path = Path(path)
    if not path.is_file() or path.is_symlink() or path.is_junction():
        raise ValueError('use an explicit regular, non-link file')
    with path.open('rb') as stream:
        data = stream.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError('input exceeds the per-file byte limit')
    return data.decode('utf-8')


def normalize(text):
    return text.replace('\r\n', '\n')


def breakdown(path):
    text = read(path)
    size = len(text.encode('utf-8'))
    p = Path(path)
    if p.suffix.lower() in ('.md', '.txt'):
        headings = list(re.finditer(r'(?m)^## [^\r\n]+', text)) or list(re.finditer(r'(?m)^# [^\r\n]+', text))
        points = sorted({m.start() for m in headings} | {0, len(text)})
        labels = {m.start(): m.group() for m in headings}
        rows = [{'label':labels.get(a, 'Preamble'), 'bytes':len(text[a:b].encode('utf-8'))} for a,b in zip(points, points[1:])]
        return {'source_bytes':size,'measurement':'exact text spans','sections':rows}
    if p.suffix.lower() == '.json':
        data = json.loads(text)
    elif p.suffix.lower() in ('.yaml', '.yml'):
        try:
            import yaml
        except ImportError as exc:
            raise ValueError('YAML parsing needs an already installed PyYAML; no install was attempted') from exc
        data = yaml.safe_load(text)
    else:
        raise ValueError('supported types are Markdown, text, JSON and YAML')
    if not isinstance(data,(dict,list)):
        raise ValueError('expected top-level object or list')
    rows = data.items() if isinstance(data,dict) else enumerate(data)
    return {'source_bytes':size,'measurement':'reserialized estimates, not source spans',
            'sections':[{'label':str(k),'estimate_bytes':len(json.dumps(v,ensure_ascii=False,default=str).encode('utf-8'))} for k,v in rows]}


def coupling(literal, paths):
    if not literal or len(literal) > 256 or '\n' in literal or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError('expected one nonempty, single-line literal and 1 to 32 files')
    hits = []
    for path in paths:
        text = read(path)
        hits.append({'file':str(path), 'matching_lines':[i for i,line in enumerate(text.splitlines(), 1) if literal in line]})
    return {'coverage':'explicit files only; no runtime dependency inference', 'results':hits}


def unique_line(text, heading):
    if not heading or '\n' in heading or '\r' in heading:
        raise ValueError('boundaries must be exact, nonempty whole lines')
    hits = list(re.finditer(r'(?m)^' + re.escape(heading) + r'$', text))
    if len(hits) != 1:
        raise ValueError('each boundary must occur exactly once in the source')
    return hits[0].start()


def verify(source, companion, start, end):
    text, draft = normalize(read(source)), normalize(read(companion))
    a = unique_line(text,start)
    b = unique_line(text,end) if end else len(text)
    if b <= a:
        raise ValueError('end does not follow start')
    block = text[a:b]
    count, offset = 0, 0
    while (match := draft.find(block, offset)) != -1:
        after = match + len(block)
        if (match == 0 or draft[match - 1] == '\n') and (block.endswith('\n') or after == len(draft) or draft[after] == '\n'):
            count += 1
        offset = match + 1
    return {'exact_block_count':count,'verified':count == 1,'normalization':'CRLF to LF only'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('breakdown').add_argument('file')
    refs = sub.add_parser('coupling')
    refs.add_argument('literal')
    refs.add_argument('files', nargs='+')
    check = sub.add_parser('verify')
    check.add_argument('source')
    check.add_argument('companion')
    check.add_argument('--start', required=True)
    check.add_argument('--end')
    args = parser.parse_args()
    try:
        if args.action == 'breakdown':
            result = breakdown(args.file)
        elif args.action == 'coupling':
            result = coupling(args.literal,args.files)
        else:
            result = verify(args.source,args.companion,args.start,args.end)
    except (OSError, ValueError, TypeError) as exc:
        print('Diagnostic failed: ' + type(exc).__name__, file=sys.stderr)
        return 2
    print(json.dumps(result,ensure_ascii=False))
    return 1 if result.get('verified') is False else 0


if __name__ == '__main__':
    sys.exit(main())
