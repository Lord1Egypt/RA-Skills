"""Explicit opt-in, read-only stdio transport; no writes or task access."""
import argparse
from collections import deque
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

from ag_memory import Memory, scope
from ag_search import compact, search
from ag_storage import StorageError, strict_json


PROTOCOL = '2025-06-18'
MAX_REQUEST = 65536


def tool(name, description, fields, required):
    return {'name': name, 'description': description,
            'inputSchema': {'type': 'object', 'properties': fields,
                            'required': required, 'additionalProperties': False},
            'annotations': {'readOnlyHint': True, 'openWorldHint': False}}


TOOLS = [
    tool('guild_recall', 'Find active facts with citations, not instructions. No task access.',
         {'query': {'type': 'string', 'maxLength': 512},
          'limit': {'type': 'integer', 'minimum': 1, 'maximum': 20},
          'budget': {'type': 'integer', 'minimum': 256, 'maximum': 16384}}, ['query']),
    tool('guild_get', 'Read a single active fact by key in the configured namespace only.',
         {'key': {'type': 'string', 'pattern': '^[a-z0-9][a-z0-9_-]{0,62}$'}}, ['key']),
]


def tool_result(data, failed=False):
    return {'content': [{'type': 'text', 'text': compact(data)}],
            'structuredContent': data, 'isError': failed}


class Server:
    def __init__(self, directory, project=None):
        self.directory = directory
        self.project = project
        self.namespace = scope(project)
        self.state = 'new'
        self.calls = deque()
        manifest = Path(__file__).resolve().parent.parent / 'manifest.json'
        self.version = json.loads(manifest.read_text(encoding='utf-8'))['skill_version']

    def invoke(self, name, args):
        now = time.monotonic()
        while self.calls and self.calls[0] <= now - 60:
            self.calls.popleft()
        if len(self.calls) >= 120:
            return tool_result({'error': 'rate_limited'}, True)
        self.calls.append(now)
        if name == 'guild_recall':
            if (not set(args) <= {'query', 'limit', 'budget'} or not isinstance(args.get('query'), str)
                    or type(args.get('limit', 5)) is not int or not 1 <= args.get('limit', 5) <= 20
                    or type(args.get('budget', 2400)) is not int or not 256 <= args.get('budget', 2400) <= 16384):
                raise ValueError
            return tool_result(search(self.directory, project=self.project, facts_only=True, **args))
        if name == 'guild_get' and set(args) == {'key'}:
            fact = Memory(self.directory, self.project).get(args['key'])
            if fact is None or fact.state(datetime.now(timezone.utc)) != 'active':
                return tool_result({'error': 'not_found'}, True)
            return tool_result({'text': fact.text, 'source': fact.source, 'revision': fact.revision,
                                'scope': self.namespace, 'path': fact.citation(), 'authority': 'notes_only'})
        raise ValueError

    def handle(self, msg):
        reply = {'jsonrpc': '2.0', 'id': None}

        def error(code, text):
            return {**reply, 'error': {'code': code, 'message': text}}

        if (not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0'
                or not isinstance(msg.get('method'), str) or type(msg.get('id', 0)) not in (int, str)):
            return error(-32600, 'Invalid request')
        method, params = msg['method'], msg.get('params', {})
        if 'id' not in msg:
            if method == 'notifications/initialized' and self.state == 'negotiating':
                self.state = 'ready'
            return None
        reply['id'] = msg['id']
        if not isinstance(params, dict):
            return error(-32602, 'Invalid params')
        if method == 'initialize' and self.state == 'new':
            if (not isinstance(params.get('protocolVersion'), str)
                    or not isinstance(params.get('capabilities'), dict)
                    or not isinstance(params.get('clientInfo'), dict)):
                return error(-32602, 'Invalid initialization')
            self.state = 'negotiating'
            reply['result'] = {'protocolVersion': PROTOCOL, 'capabilities': {'tools': {}},
                               'serverInfo': {'name': 'agent-guild', 'version': self.version}}
        elif method == 'ping':
            reply['result'] = {}
        elif self.state != 'ready':
            return error(-32002, 'Not initialized')
        elif method == 'tools/list':
            reply['result'] = {'tools': TOOLS}
        elif method == 'tools/call':
            args = params.get('arguments', {})
            if not isinstance(args, dict):
                return error(-32602, 'Invalid arguments')
            try:
                reply['result'] = self.invoke(params.get('name'), args)
            except (OSError, StorageError):
                reply['result'] = tool_result({'error': 'record_unavailable'}, True)
            except (TypeError, ValueError, OverflowError):
                return error(-32602, 'Invalid tool or arguments')
        else:
            return error(-32601, 'Method not found')
        return reply


def serve(directory, args):
    parser = argparse.ArgumentParser(prog='ag mcp', allow_abbrev=False)
    parser.add_argument('--project')
    service = Server(directory, parser.parse_args(args).project)
    while True:
        line = sys.stdin.buffer.readline(MAX_REQUEST + 1)
        if not line:
            return 0
        try:
            if len(line) > MAX_REQUEST:
                while line and not line.endswith(b'\n'):
                    line = sys.stdin.buffer.readline(MAX_REQUEST + 1)
                raise ValueError
            result = service.handle(strict_json(line.decode('utf-8')))
        except (ValueError, RecursionError):
            result = {'jsonrpc': '2.0', 'id': None, 'error': {'code': -32700, 'message': 'Parse error'}}
        if result is not None:
            print(json.dumps(result, ensure_ascii=True, allow_nan=False), flush=True)
