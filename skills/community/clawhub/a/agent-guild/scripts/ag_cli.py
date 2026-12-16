"""CLI adapter: direct data in, bounded evidence or revision receipts out."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import sys

from ag_memory import Memory
from ag_search import compact, search
from ag_storage import StorageError


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise StorageError('usage', message, 2)


def failure(exc):
    print(compact({'ok': False, 'error': getattr(exc, 'code', 'invalid_input'), 'message': str(exc)}))
    return getattr(exc, 'exit_code', 1)


def memory(api, args):
    parser = Parser(prog='ag memory', allow_abbrev=False)
    subs = parser.add_subparsers(dest='action', required=True)
    for name in ('put', 'get', 'retire', 'status'):
        op = subs.add_parser(name, allow_abbrev=False)
        op.add_argument('--project')
        if name != 'status':
            op.add_argument('key')
        if name in ('put', 'retire'):
            op.add_argument('--agent', required=True)
            op.add_argument('--source', required=True, help='short attribution, not raw transcripts')
            op.add_argument('--expected-revision', type=int, required=name == 'retire', default=0)
            op.add_argument('--preview', action='store_true')
        if name == 'put':
            op.add_argument('--alias', action='append', default=[])
            op.add_argument('--expires', help='ISO 8601 with time zone')
    try:
        ns = parser.parse_args(args)
        store = Memory(api.CENTRAL, ns.project)
        now = datetime.now(timezone.utc)
        reply = {'ok': True, 'scope': store.scope}
        if ns.action == 'status':
            counts = dict(active=0, expired=0, retired=0)
            for record in store.records():
                counts[record.state(now)] += 1
            reply['counts'] = counts
        elif ns.action == 'get':
            record = store.get(ns.key)
            if not record:
                raise StorageError('not_found', 'Unknown key')
            state = record.state(now)
            reply.update(state=state, revision=record.revision, path=record.citation())
            if state == 'active':
                reply['fact'] = asdict(record)
        else:
            fields = {}
            if ns.action == 'put':
                if sys.stdin.isatty():
                    raise StorageError('usage', 'Supply a fact on stdin', 2)
                text = sys.stdin.read(8002)
                if len(text) > 8001:
                    raise StorageError('usage', 'Fact exceeds limit', 2)
                fields.update(text=text, aliases=ns.alias, expires=ns.expires)
            action, record = store.commit(api, ns.key, author=ns.agent, source=ns.source,
                                          expected=ns.expected_revision, preview=ns.preview,
                                          retire=ns.action == 'retire', **fields)
            reply.update(operation=action, revision=record.revision, path=record.citation(),
                         preview=ns.preview)
        print(compact(reply))
        return 0
    except (OSError, ValueError, StorageError) as exc:
        return failure(exc)


def recall(directory, args):
    parser = Parser(prog='ag recall', allow_abbrev=False)
    parser.add_argument('words', nargs='+')
    parser.add_argument('--limit', type=int, default=5)
    parser.add_argument('--budget', type=int, default=2400, help='UTF-8 bytes, including JSON fields')
    parser.add_argument('--project')
    parser.add_argument('--explain', action='store_true')
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--all', action='store_true', help='allow partial matches for multiple words')
    parser.add_argument('--facts-only', action='store_true')
    try:
        ns = parser.parse_args(args)
        query = ' '.join(ns.words)
        result = search(directory, query, project=ns.project, limit=ns.limit, budget=ns.budget,
                        match_all=len(ns.words) > 1 and not ns.all, explain=ns.explain,
                        facts_only=ns.facts_only)
        if ns.json or ns.explain:
            print(compact(result))
        elif not result['hits']:
            print('Increase --budget for citations' if result['truncated'] else 'no matches for: ' + query)
        else:
            for hit in result['hits']:
                where = str(hit['line']) if hit['line'] else 'r' + str(hit['revision'])
                source = ' [' + hit['source'] + ']' if 'source' in hit else ''
                print(f"{hit['path']}:{where}: {hit['text']}{source}")
            if result['truncated']:
                print('[partial results]')
        return 0 if result['hits'] else 1
    except (OSError, ValueError, StorageError) as exc:
        return failure(exc)
