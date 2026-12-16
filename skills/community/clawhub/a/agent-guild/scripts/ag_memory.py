"""One authoritative record per (scope, key). No history or search cache to sync."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import re
from typing import Optional

from ag_storage import (_mkdir, _node, _read_bytes, _require, _write_json,
                        root_path, strict_json)


NAME = re.compile(r'[a-z0-9][a-z0-9_-]{0,62}')
LIMIT = 64 * 1024


def identifier(value):
    _require(isinstance(value, str) and NAME.fullmatch(value),
             'Use a lowercase ASCII identifier with letters, digits, _ or - (1-63).', 'invalid_name')
    return value


def scope(project=None):
    return 'shared' if project is None else 'project-' + identifier(project)


def _time(value):
    if not isinstance(value, str):
        raise ValueError('An ISO timestamp with time zone is required')
    try:
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if stamp.utcoffset() is None:
            raise ValueError('Include the time zone, for example +00:00')
        return stamp.astimezone(timezone.utc)
    except OverflowError as exc:
        raise ValueError('Timestamp out of range') from exc


def _field(value, limit, multiline=False):
    _require(isinstance(value, str) and value.strip() and len(value) <= limit and
             all(c.isprintable() or (multiline and c in '\r\n\t') for c in value),
             'Missing, oversized or invalid field')
    value.encode('utf-8')
    return value.strip()


@dataclass(frozen=True)
class Fact:
    key: str
    scope: str
    text: str
    author: str
    source: str
    aliases: list
    expires: Optional[str]
    updated: str
    revision: int
    previous: Optional[str]
    retired: bool
    schema: int = 1

    def validate(self, namespace, key):
        _require(self.key == identifier(key) and self.scope == namespace and
                 type(self.schema) is int and self.schema == 1 and type(self.retired) is bool and
                 type(self.revision) is int and 0 < self.revision < 2**63, 'Invalid fact metadata')
        _require((self.revision == 1 and self.previous is None) or
                 (self.revision > 1 and isinstance(self.previous, str) and
                  re.fullmatch('[a-f0-9]{64}', self.previous)), 'Invalid predecessor')
        _field(self.text, 8000, True)
        _field(self.author, 80)
        _field(self.source, 240)
        _require(isinstance(self.aliases, list) and len(self.aliases) <= 12, 'Too many aliases')
        for alias in self.aliases:
            _field(alias, 64)
        _time(self.updated)
        if self.expires is not None:
            _time(self.expires)
        return self

    def state(self, now):
        if self.retired:
            return 'retired'
        if self.expires and _time(self.expires) <= now:
            return 'expired'
        return 'active'

    def citation(self):
        return f'memory/facts/{self.scope}/k-{self.key}.json'


class Memory:
    def __init__(self, root, project=None):
        self.root = root_path(root)
        self.scope = scope(project)
        self.base = self.root / 'memory' / 'facts' / self.scope

    def directory(self, create=False):
        parent = self.root
        for name in ('memory', 'facts', self.scope):
            parent /= name
            if create:
                _mkdir(parent)
            elif _node(parent, 'dir', missing=True) is None:
                return False
        return True

    def _load(self, key):
        path = self.base / ('k-' + identifier(key) + '.json')
        if _node(path, 'file', missing=True) is None:
            return None, None
        data = _read_bytes(path, LIMIT)
        value = strict_json(data)
        try:
            record = Fact(**value).validate(self.scope, key)
        except TypeError as exc:
            raise ValueError('Invalid fact structure') from exc
        return record, hashlib.sha256(data).hexdigest()

    def get(self, key):
        identifier(key)
        return self._load(key)[0] if self.directory() else None

    def records(self):
        if not self.directory():
            return
        for path in sorted(self.base.iterdir()):
            if path.name.startswith('.'):
                continue
            _require(path.name.startswith('k-') and path.suffix == '.json',
                     'Unexpected file in facts; check for sync conflicts')
            record, _ = self._load(path.stem[2:])
            _require(record is not None, 'Fact changed during read; retry')
            yield record

    def commit(self, api, key, *, author, source, expected=0, text=None, aliases=(),
               expires=None, retire=False, preview=False):
        path = self.base / ('k-' + identifier(key) + '.json')
        _require(type(expected) is int and expected >= 0, 'Invalid expected revision')
        source, author = _field(source, 240), _field(author, 80)
        if not retire:
            text = _field(text, 8000, True)
            _require(len(aliases) <= 12, 'At most 12 aliases')
            aliases = sorted(set(_field(alias, 64) for alias in aliases))
            if expires is not None:
                expires = _time(expires).isoformat()
                _require(_time(expires) > datetime.now(timezone.utc), 'Expiry must be in the future')

        def plan(old, digest):
            revision = old.revision if old else 0
            _require(revision == expected, f'Read current revision {revision} before retrying',
                     'revision_conflict')
            _require(not retire or old is not None, 'No such fact', 'not_found')
            if retire and old.retired:
                return 'noop', old
            if retire:
                # A tombstone blocks stale updates, including a second create.
                record = Fact(key, self.scope, old.text, author, source, old.aliases, old.expires,
                              api.now_iso(), revision + 1, digest, True)
                return 'retire', record.validate(self.scope, key)
            if old and not old.retired and (text, source, aliases, expires) == (
                    old.text, old.source, old.aliases, old.expires):
                return 'noop', old
            record = Fact(key, self.scope, text, author, source, aliases, expires,
                          api.now_iso(), revision + 1, digest, False)
            return ('update' if old else 'add'), record.validate(self.scope, key)

        if preview:
            return plan(*(self._load(key) if self.directory() else (None, None)))
        self.directory(create=True)
        # One sidecar per scope, not per revision. Re-read under the writer lock.
        _node(self.base / '.writer.ag-lock', 'file', missing=True)
        with api._append_lock(self.base / 'writer'):
            operation, result = plan(*self._load(key))
            if operation != 'noop':
                _write_json(api, path, asdict(result))
        return operation, result


def visible(root, project=None):
    """An explicit project key shadows its shared counterpart before scoring.

    Retiring a local rule must not unexpectedly revive an older global value.
    """
    now = datetime.now(timezone.utc)
    seen = set()
    for selected in ([project, None] if project is not None else [None]):
        for record in Memory(root, selected).records():
            if record.key not in seen and record.state(now) == 'active':
                yield record
            seen.add(record.key)
