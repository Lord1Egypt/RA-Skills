"""Opt-in native event handlers and a portable user-rule fallback.

No network, transcript access or automatic memory writes. The adapter choice
is local to (device, agent). A configuration is not proof of delivery.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sys

from ag_storage import (_mkdir, _node, _path, _read_bytes, _require, _write_json,
                        root_path, StorageError, strict_json)

DEFAULT_EVENTS = ('UserPromptSubmit', 'Stop')
NATIVE = {
    'claude': ('.claude/settings.json', DEFAULT_EVENTS),
    'codex': ('.codex/hooks.json', DEFAULT_EVENTS),
    'gemini': ('.gemini/settings.json', ('BeforeAgent', 'AfterAgent')),
}
ADAPTERS = (*NATIVE, 'rules')
MAX_INPUT = 1024 * 1024
MAX_SESSIONS = 64
NOTICE = ('Agent Guild: load core rules once or on change. Recall on demand; '
          'resume only a user selection. Checkpoint substantive work before replying.')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def recommend(name):
    value = name.lower().replace('_', '-')
    return {'claude-code': 'claude', 'gemini-cli': 'gemini', 'codex-cli': 'codex'}.get(
        value, value if value in NATIVE else 'rules')


def _agent(name):
    _require(isinstance(name, str) and re.fullmatch(r'[\w][\w.-]{0,79}', name), 'Invalid agent')
    return name


def registration(args):
    parser = argparse.ArgumentParser(prog='ag register', add_help=False, allow_abbrev=False)
    parser.add_argument('--adapter', choices=ADAPTERS)
    opts, rest = parser.parse_known_args(args)
    if not rest or any(x.startswith('--') for x in rest):
        raise ValueError('Use register NAME HOME TIER [ROOT] [--adapter TYPE]')
    try:
        _agent(rest[0])
    except StorageError as exc:
        raise ValueError(str(exc)) from exc
    return rest, opts.adapter


def hint(name, adapter):
    base = f'ag turn before {name} --session S --turn T'
    entry = Path(__file__).resolve().with_name('ag.py')
    if adapter == 'rules':
        return {'mode': 'user_rule', 'confirmed': False, 'adapter': 'rules',
                'ag_argv': [sys.executable, '-B', str(entry)],
                'instruction': (f'Each turn call agent-guild: {base}; before replying, checkpoint '
                                f'substantive work then ag turn after {name} --session S --turn T. '
                                'Keep S per conversation and T unique per turn. No auto-resume.')}
    return {'mode': 'native_candidate', 'confirmed': False, 'adapter': adapter,
            'events': NATIVE[adapter][1], 'review': f'ag hooks plan {name}'}


def _json(path, default):
    if _path(path, 'file', missing=True) is None:
        return default
    obj = strict_json(_read_bytes(path, MAX_INPUT).decode('utf-8-sig'))
    _require(isinstance(obj, dict), 'Expected a JSON object')
    return obj


def binding(root, host, name):
    _agent(name)
    _require(isinstance(host, str) and re.fullmatch('[a-z0-9_-]{1,200}', host), 'Invalid device')
    obj = _json(root / 'registry.json', {})
    block = obj.get('agents', {}).get(name, {}).get('hosts', {}).get(host, {})
    adapter = block.get('turn_adapter')
    _require(adapter in ADAPTERS, 'Register this agent on this device first')
    return adapter


def _state_path(root, host, name, adapter, create=False):
    folder = root
    for piece in ('hosts', host, 'turns'):
        folder = folder / piece
        if create:
            _mkdir(folder)
        elif _node(folder, 'dir', missing=True) is None:
            return None
    return folder / (digest((name + ':' + adapter).encode())[:32] + '.json')


def _fingerprint(api, root):
    # Repeated calls inspect only size and mtime, never the body or a task tree.
    marks = []
    for rel, _ in api.BOOTSTRAP_FILES:
        path = root / rel
        if not _node(path.parent, 'dir', missing=True):
            marks.append(None)
            continue
        info = _node(path, 'file', missing=True)
        marks.append([info.st_size, info.st_mtime_ns] if info else None)
    return digest(json.dumps(marks).encode())[:20]


def _identifier(value):
    _require(isinstance(value, str) and 0 < len(value) <= 512, 'Missing session or turn id')
    return digest(value.encode())[:32]


def observe(api, root, host, name, adapter, phase, session, turn, *, native):
    """Pair only an exact session/turn match. Session-only pairs are provisional."""
    sid = _identifier(session)
    tid = _identifier(turn) if turn is not None else None
    path = _state_path(root, host, name, adapter, create=True)
    _node(path.with_name('.' + path.name + '.ag-lock'), 'file', missing=True)
    with api._append_lock(path):
        state = _json(path, {'sessions': {}, 'paired': 0, 'inferred': 0, 'manual': 0, 'gaps': 0})
        sessions = state.pop('sessions')
        key = ('native:' if native else 'rule:') + sid
        _require(isinstance(sessions, dict), 'Invalid turn state')
        last = sessions.pop(key, {})
        changed = False
        missed = False
        outcome = 'unmatched'
        if phase == 'before':
            fingerprint = _fingerprint(api, root)
            changed = fingerprint != last.get('core')
            if tid and tid == last.get('turn'):
                outcome = 'duplicate'
            else:
                if last.get('open'):
                    state['gaps'] += 1
                    missed = True
                last = {'open': True, 'turn': tid, 'core': fingerprint}
                outcome = 'started'
        elif last.get('open') and last['turn'] == tid:
            last['open'] = False
            outcome = ('paired' if tid else 'inferred') if native else 'manual'
            state[outcome] += 1
        elif last and tid and last.get('turn') == tid:
            outcome = 'duplicate'
        else:
            state['gaps'] += 1
        if last:
            sessions[key] = last
        while len(sessions) > MAX_SESSIONS:
            oldest = sessions.pop(next(iter(sessions)))
            state['gaps'] += int(oldest['open'])
        state.update(last=outcome, at=api.now_iso(), sessions=sessions)
        _write_json(api, path, state)
    return {'outcome': outcome, 'load_core': changed and outcome == 'started', 'missed_stop': missed}


def _command(api, root, host, name, adapter):
    entry = Path(api.__file__).resolve(strict=True)
    words = [str(Path(sys.executable).absolute()), '-E', '-s', '-B', str(entry),
             'hooks', 'event', name, '--root', str(root), '--device', host, '--adapter', adapter]
    _require(all(x.isprintable() for x in words), 'Unsupported command path')
    if os.name == 'nt':
        # Use double quoted, slash-normalized paths accepted by common Windows
        # launchers. Reject shell interpolation instead of guessing an escape.
        _require(all(not re.search(r'["%$`!^&|<>]', x) for x in words), 'Use the user rule on this path')
        return ' '.join('"' + x.replace('\\', '/') + '"' for x in words)
    return shlex.join(words)


def _review(api, root, host, name, adapter, remove):
    relative, events = NATIVE[adapter]
    target = Path.home().resolve() / relative
    _require(_node(target.parent, 'dir', missing=True), 'Runtime directory missing; verify the adapter')
    exists = _path(target, 'file', missing=True) is not None
    original = _read_bytes(target, MAX_INPUT) if exists else b''
    config = strict_json(original.decode('utf-8-sig')) if exists else {}
    _require(isinstance(config, dict) and isinstance(config.get('hooks', {}), dict),
             'Expected a JSON settings object with object-valued hooks')
    config = deepcopy(config)
    hooks = config.setdefault('hooks', {})
    command = _command(api, root, host, name, adapter)
    group = {'hooks': [{'type': 'command', 'command': command}]}
    disabled = config.get('disableAllHooks') is True
    present = []
    for event in events:
        items = hooks.get(event, [])
        _require(isinstance(items, list) and all(isinstance(i, dict) for i in items),
                 'Invalid event group; no changes')
        count = items.count(group)
        if count:
            present.append(event)
        if remove and count:
            hooks[event] = [i for i in items if i != group]
            if not hooks[event]:
                del hooks[event]
        elif not remove and not count:
            hooks[event] = items + [group]
    action = 'disable' if remove else 'enable'
    change = bool(present) if remove else len(present) != len(events)
    plan = {'action': action, 'path': str(target), 'events': list(events), 'configured': present,
            'disabled_by_host': disabled,
            'command': command, 'change': change, 'adapter': adapter, 'device': host}
    plan['confirm'] = digest(original + json.dumps([exists, plan], sort_keys=True).encode())[:24]
    return plan, config, original if exists else None


def configure(api, root, host, name, adapter, action, confirmation=None, remove=False):
    status = hint(name, adapter)
    path = _state_path(root, host, name, adapter)
    state = _json(path, {}) if path else {}
    if action == 'status':
        status['receipts'] = {key: state.get(key, 0) for key in ('paired', 'inferred', 'manual', 'gaps')}
        status.update(last=state.get('last'), at=state.get('at'),
                      pending=sum(bool(row['open']) for row in state.get('sessions', {}).values()))
        if adapter in NATIVE:
            if not (Path.home() / NATIVE[adapter][0]).parent.exists():
                status.update(configured=False, reason='runtime_directory_missing')
                return status
            plan, _, _ = _review(api, root, host, name, adapter, False)
            status['configured_events'] = plan['configured']
            status['configured'] = not plan['change'] and not plan['disabled_by_host']
            status['disabled_by_host'] = plan['disabled_by_host']
            status['confirmed'] = (status['configured'] and state.get('last') == 'paired'
                                   and not status['pending'])
        return status
    if adapter == 'rules':
        _require(action == 'plan', 'Apply or remove the short rule in the host settings')
        return status
    if action == 'plan':
        return _review(api, root, host, name, adapter, remove)[0]
    _require(action in ('enable', 'disable'), 'Invalid configuration action')
    lock = root / 'turn-config'
    _node(root / '.turn-config.ag-lock', 'file', missing=True)
    with api._append_lock(lock):
        plan, updated, before = _review(api, root, host, name, adapter, action == 'disable')
        _require(confirmation == plan['confirm'], 'Review the current plan first', 'stale_plan')
        _require(action == 'disable' or not plan['disabled_by_host'], 'Hooks disabled by host')
        if plan['change']:
            target = Path(plan['path'])
            value = json.dumps(updated, ensure_ascii=False, indent=2).encode('utf-8')
            _require(len(value) < MAX_INPUT - 4096, 'Settings too large')
            current = _read_bytes(target, MAX_INPUT) if _path(target, 'file', missing=True) else None
            _require(current == before, 'Settings changed during review', 'stale_plan')
            # Discard old verification on every re-install. Never back up
            # third-party settings (which could contain credentials) to guild data.
            if path is not None and state:
                _node(path.with_name('.' + path.name + '.ag-lock'), 'file', missing=True)
                with api._append_lock(path):
                    _write_json(api, path, {'sessions': {}, 'paired': 0, 'inferred': 0, 'manual': 0, 'gaps': 0})
            _write_json(api, target, updated)
        return {'action': action, 'changed': plan['change'], 'confirmed': False}


def run(api, cmd, args):
    is_event = cmd == 'hooks' and args[:1] == ['event']
    parser = argparse.ArgumentParser(prog='ag ' + cmd, allow_abbrev=False)
    if cmd == 'turn':
        parser.add_argument('action', choices=['before', 'after'])
        parser.add_argument('--session', required=True)
        parser.add_argument('--turn', required=True)
    elif is_event:
        parser.add_argument('action', choices=['event'])
        parser.add_argument('--root', required=True)
        parser.add_argument('--device', required=True)
        parser.add_argument('--adapter', choices=list(NATIVE), required=True)
    else:
        parser.add_argument('action', choices=['plan', 'enable', 'disable', 'status'])
        parser.add_argument('--remove', action='store_true', help='preview disabling the installed pair')
        parser.add_argument('--confirm')
    parser.add_argument('agent')
    ns = parser.parse_args(args)
    try:
        root = root_path(ns.root if is_event else api.CENTRAL)
        host = api.host_id()
        adapter = binding(root, host, ns.agent)
        if is_event:
            _require((ns.device, ns.adapter) == (host, adapter), 'Registration changed')
            data = sys.stdin.buffer.read(MAX_INPUT + 1)
            _require(len(data) <= MAX_INPUT, 'Event too large')
            event = strict_json(data)
            _require(isinstance(event, dict), 'Expected event object')
            kind = event.get('hook_event_name')
            events = NATIVE[adapter][1]
            _require(kind in events, 'Unexpected event')
            phase = 'before' if kind == events[0] else 'after'
            result = observe(api, root, host, ns.agent, adapter, phase, event.get('session_id'),
                             event.get('turn_id'), native=True)
            response = {}
            if result['load_core'] or result['missed_stop']:
                note = NOTICE if result['load_core'] else ''
                if result['missed_stop']:
                    note += ' Previous stop missing; verify current work. Do not resume another task.'
                response['hookSpecificOutput'] = {'hookEventName': kind, 'additionalContext': note.strip()}
        elif cmd == 'turn':
            response = observe(api, root, host, ns.agent, adapter, ns.action, ns.session, ns.turn, native=False)
            if response['load_core']:
                response['notice'] = NOTICE
        else:
            _require(not ns.remove or ns.action == 'plan', '--remove only applies to plan')
            response = configure(api, root, host, ns.agent, adapter, ns.action, ns.confirm, ns.remove)
        print(json.dumps(response, ensure_ascii=True))
        return 0
    except (StorageError, ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        if is_event:
            print('{}')
            print('Guild event unavailable; check registration and hook status.', file=sys.stderr)
            return 1
        print(json.dumps({'ok': False, 'error': getattr(exc, 'code', 'unavailable'),
                          'message': str(exc) if isinstance(exc, StorageError) else 'Check local settings and registry'}))
        return 1
