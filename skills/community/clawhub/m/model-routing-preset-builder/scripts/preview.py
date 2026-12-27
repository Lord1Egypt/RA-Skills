#!/usr/bin/env python3
"""Read-only preview from a router edition and an inspected settings snapshot."""
import argparse
import json
import re
from pathlib import Path
import sys


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('duplicate JSON key')
        obj[key] = value
    return obj


def load_json(path):
    return json.loads(path.read_text(), object_pairs_hook=unique_object)


def safe_identifier(value):
    return value is None or (isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.:/-]{1,128}', value) is not None)


def preview(edition, policy_path, current, preset):
    if set(current) != {'roles', 'available_models'}:
        raise ValueError('snapshot must contain roles and availability lists')
    roles = current['roles']
    if not isinstance(roles, dict) or not roles:
        raise ValueError('snapshot must include at least one role')
    if not isinstance(current['available_models'], dict) or not all(safe_identifier(k) and k is not None and isinstance(v, list) and all(safe_identifier(x) and x is not None for x in v) for k, v in current['available_models'].items()):
        raise ValueError('invalid snapshot')
    if edition == 'gpt-only':
        data = load_json(policy_path)
        if data.get('schema_version') != 1 or preset not in data.get('presets', {}):
            raise ValueError('unknown GPT-only preset or schema')
        p = data['presets'][preset]
        mapping = {r['label']: p['classes'][r['class']] for r in data['roles']}
        if len(mapping) != len(data['roles']):
            raise ValueError('duplicate policy role')
    else:
        if preset is not None:
            raise ValueError('OpenClaw task choices are not GPT-only presets')
        source = policy_path.read_text()
        if '| Work | Starting choice | Effort / native control | Selection boundary |' not in source:
            raise ValueError('not an OpenClaw subscription task table')
        rows = [line.split('|')[1:-1] for line in source.splitlines() if line.startswith('|')]
        task_rows = [r for r in rows if len(r) == 4 and r[0].strip() not in ('Work', '---')]
        mapping = {r[0].strip(): {'guidance': [v.strip() for v in r[1:]]} for r in task_rows}
        if len(mapping) != len(task_rows):
            raise ValueError('duplicate policy task')
    out = []
    for role, settings in roles.items():
        if role not in mapping:
            raise ValueError('role or task absent from selected edition')
        if not isinstance(settings, dict) or set(settings) != {'model', 'effort', 'runtime', 'billing', 'fallback'}:
            raise ValueError('invalid role snapshot')
        for field in ('model', 'effort'):
            entry = settings[field]
            if not isinstance(entry, dict) or set(entry) != {'value', 'binding'} or entry['binding'] not in ('explicit', 'inherited', 'unbound', 'unknown') or not safe_identifier(entry['value']) or (entry['binding'] == 'explicit' and entry['value'] is None):
                raise ValueError('invalid binding')
        for field in ('runtime', 'billing', 'fallback'):
            value = settings[field]
            if value is not None and (not isinstance(value, str) or len(value) > 256 or any(ord(c) < 32 or ord(c) == 127 for c in value)):
                raise ValueError('invalid scalar setting')
        row = {'role': role, 'current': {k: settings[k] for k in ('model', 'effort')}, 'proposal': {}, 'guidance': mapping[role].get('guidance')}
        for field in ('model', 'effort'):
            entry = settings[field]
            recommendation = mapping[role].get(field)
            if entry['binding'] == 'explicit':
                result = {'value': entry['value'], 'status': 'preserved-explicit'}
            elif any(settings[k]['binding'] == 'unknown' for k in ('model', 'effort')):
                result = {'value': entry['value'], 'status': 'binding-unknown'}
            elif edition != 'gpt-only':
                result = {'value': entry['value'], 'status': 'choice-required'}
            elif field == 'effort' and settings['model']['binding'] == 'explicit' and settings['model']['value'] != mapping[role]['model']:
                result = {'value': entry['value'], 'status': 'choice-required'}
            elif (mapping[role]['model'] not in current['available_models'] or
                  (settings['effort']['value'] if settings['effort']['binding'] == 'explicit' else mapping[role]['effort']) not in current['available_models'].get(mapping[role]['model'], [])):
                result = {'value': entry['value'], 'status': 'unavailable-or-unverified'}
            else:
                result = {'value': recommendation, 'status': 'unchanged' if entry['value'] == recommendation else 'proposed'}
            row['proposal'][field] = result
        for field in ('runtime', 'billing', 'fallback'):
            row['proposal'][field] = {'status': 'unchanged', 'observed': settings[field] is not None}
        out.append(row)
    return {'edition': edition, 'preset': preset, 'policy': str(policy_path), 'roles': out, 'writes': False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--edition', required=True, choices=('gpt-only', 'openclaw-subscriptions'))
    ap.add_argument('--policy', type=Path, required=True)
    ap.add_argument('--snapshot', type=Path, required=True)
    ap.add_argument('--preset')
    a = ap.parse_args()
    try:
        print(json.dumps(preview(a.edition, a.policy, load_json(a.snapshot), a.preset), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
