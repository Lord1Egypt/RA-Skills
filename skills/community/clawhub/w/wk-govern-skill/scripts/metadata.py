"""端侧简介检查与最小字节替换；不推测未知宿主格式。"""
import hashlib
import json
import os
from pathlib import Path

import yaml

OPENAI = 'agents/openai.yaml'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unlinked(path, root):
    for part in (path, *path.parents):
        if part == root:
            break
        if os.path.lexists(part) and (part.is_symlink() or getattr(part.lstat(), 'st_file_attributes', 0) & 0x400):
            raise ValueError('linked_metadata_path')


def parse(raw):
    text = raw.decode('utf-8-sig')
    if any(isinstance(t, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken)) for t in yaml.scan(text)):
        raise ValueError('metadata_anchors_unsupported')
    node = yaml.compose(text)

    def validate(item):
        if isinstance(item, yaml.MappingNode):
            keys = []
            for key, value in item.value:
                if not isinstance(key, yaml.ScalarNode) or key.tag != 'tag:yaml.org,2002:str':
                    raise ValueError('metadata_invalid_key')
                if key.value in keys:
                    raise ValueError('metadata_duplicate_key')
                keys.append(key.value)
                validate(value)
        elif isinstance(item, yaml.SequenceNode):
            for value in item.value:
                validate(value)

    if not isinstance(node, yaml.MappingNode):
        raise ValueError('metadata_mapping_required')
    validate(node)
    data = yaml.safe_load(text)
    interface = data.get('interface', {})
    if not isinstance(interface, dict):
        raise ValueError('metadata_interface_mapping_required')
    for field in ('display_name', 'short_description'):
        if field in interface and not isinstance(interface[field], str):
            raise ValueError('metadata_string_required:' + field)
    return text, node, data


def inspect(skill, description):
    skill = Path(skill)
    result = {'path': OPENAI, 'status': 'absent', 'unsupported': []}
    agents = skill / 'agents'
    try:
        unlinked(agents, skill)
        if agents.is_dir():
            result['unsupported'] = sorted(p.relative_to(skill).as_posix() for p in agents.iterdir()
                if p.suffix.lower() in ('.yaml', '.yml') and p.name != 'openai.yaml')
        path = skill / OPENAI
        unlinked(path, skill)
        if not path.exists():
            return result
        raw = path.read_bytes()
        result['revision'] = digest(raw)
        _, _, data = parse(raw)
        interface = data.get('interface', {})
        result['names'] = {k: interface[k] for k in ('display_name',) if k in interface}
        if 'short_description' not in interface:
            result['status'] = 'field_absent'
            return result
        result.update(before=interface['short_description'], after=description,
                      length_compatible=25 <= len(description) <= 64 and '\n' not in description and '\r' not in description)
        result['status'] = ('needs_refinement' if not result['length_compatible'] else
                            'in_sync' if result['before'] == description else 'mismatch')
    except (OSError, ValueError, yaml.YAMLError) as error:
        result.update(status='invalid', error=str(error))
    return result


def replacement(raw, description):
    text, node, data = parse(raw)
    interface = next(value for key, value in node.value if key.value == 'interface')
    value = next(value for key, value in interface.value if key.value == 'short_description')
    if not isinstance(value, yaml.ScalarNode):
        raise ValueError('metadata_scalar_required')
    quoted = json.dumps(description, ensure_ascii=False)
    end = value.end_mark.index
    if text[:end].endswith('\n') and text[end:] and not text[end:].startswith(('\r', '\n')):
        quoted += '\r\n' if '\r\n' in text else '\n'
    changed = text[:value.start_mark.index] + quoted + text[end:]
    expected = {**data, 'interface': {**data['interface'], 'short_description': description}}
    if parse(changed.encode('utf-8'))[2] != expected:
        raise ValueError('unrelated_metadata_changed')
    return (b'\xef\xbb\xbf' if raw.startswith(b'\xef\xbb\xbf') else b'') + changed.encode('utf-8')


def plan(skill, description):
    record = inspect(skill, description)
    if record['status'] == 'invalid':
        raise ValueError(record['error'])
    if record['status'] == 'needs_refinement':
        raise ValueError('metadata_description_needs_refinement:25-64')
    changes = {}
    if record['status'] == 'mismatch':
        raw = (Path(skill) / OPENAI).read_bytes()
        if digest(raw) != record['revision']:
            raise ValueError('metadata_revision_conflict')
        changes[OPENAI] = replacement(raw, description)
    return record, changes


def protect_names(current, candidate):
    old = inspect(current, '')
    new = inspect(candidate, '')
    if old['status'] == 'invalid' or new['status'] == 'invalid':
        raise ValueError(old.get('error') or new.get('error'))
    for key, value in old.get('names', {}).items():
        if new.get('names', {}).get(key) != value:
            raise ValueError('display_name_change_requires_discussion')
