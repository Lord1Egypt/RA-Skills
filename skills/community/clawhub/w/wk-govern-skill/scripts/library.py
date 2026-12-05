"""技能库事实、配置与定向检查；不执行技能正文中的命令。"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml
import metadata as host_metadata

AGENTS = ('dsh', 'claude', 'codex', 'gemini', 'cursor', 'copilot', 'openclaw', 'hermes', 'workbuddy')
CATEGORIES = dict(zip(
    ('thinking', 'engineering', 'design', 'documents', 'media', 'visualization',
     'skill-management', 'research', 'reverse-engineering', 'environment'),
    ('人物视角·思维决策', '代码架构·工程流程', '设计·视觉', '文档·办公', '图像·视频·内容创作',
     '图表·可视化', '技能管理', '搜索·研究', '逆向·系统分析', '系统环境·团队协作')))
RUNTIME = {'govern.config.json', 'inventory.json', 'INDEX.md', '.govern.lock',
           'reports', 'backups', 'quarantine', 'staging', 'dist', '__pycache__'}
FRONT = re.compile(rb'\A(?:\xef\xbb\xbf)?---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)', re.S)


def now():
    return datetime.now(timezone.utc).isoformat()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def key(path):
    return os.path.normcase(str(Path(path).resolve()))


def exists(path):
    return os.path.lexists(path)


def linked(path):
    stat = Path(path).lstat()
    return Path(path).is_symlink() or bool(getattr(stat, 'st_file_attributes', 0) & 0x400)


def physical(path):
    path = Path(path).absolute()
    if any(linked(p) for p in (path, *path.parents) if exists(p)):
        raise ValueError('linked_write_path')
    return path


def atomic_write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()


def save_json(path, value):
    atomic_write(path, (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8'))


def load_json(path, default=None):
    return json.loads(Path(path).read_text(encoding='utf-8-sig')) if Path(path).exists() else default


def frontmatter(data):
    match = FRONT.match(data)
    if not match:
        raise ValueError('missing_frontmatter')
    meta = yaml.safe_load(match[1].decode('utf-8'))
    if not isinstance(meta, dict):
        raise ValueError('invalid_frontmatter')
    return meta


def replace_description(old, text):
    if not isinstance(text, str) or not text.strip() or '\n' in text or '\r' in text:
        raise ValueError('description_must_be_nonempty_single_line')
    meta = frontmatter(old)
    match = FRONT.match(old)
    header = match[1].decode('utf-8')
    nodes = yaml.compose(header)
    fields = [(k, v) for k, v in nodes.value if k.value == 'description']
    if len(fields) != 1:
        raise ValueError('description_must_occur_once')
    field, value = fields[0]
    if not isinstance(value, yaml.ScalarNode):
        raise ValueError('description_must_be_scalar')
    replacement = 'description: ' + json.dumps(text, ensure_ascii=False)
    end = value.end_mark.index
    if header[:end].endswith('\n') and header[end:] and not header[end:].startswith(('\r', '\n')):
        replacement += '\r\n' if b'\r\n' in old else '\n'
    header = header[:field.start_mark.index] + replacement + header[end:]
    new = old[:match.start(1)] + header.encode('utf-8') + old[match.end(1):]
    if frontmatter(new) != {**meta, 'description': text}:
        raise ValueError('unrelated_metadata_changed')
    return new


def manifest(path, runtime_root=None, include_git=False):
    """不追随内部链接；不完整的清单不能用来确认相同副本或安全写入。"""
    path = Path(path)
    files, directories, errors, skipped = {}, [], [], []
    is_self = runtime_root is not None and key(path) == key(runtime_root)
    for base, dirs, names in os.walk(path, followlinks=False, onerror=lambda e: errors.append(str(e))):
        for name in list(dirs):
            child = Path(base) / name
            relative = child.relative_to(path)
            if (name == '.git' and not include_git) or (is_self and (relative.parts[0] in RUNTIME or name == '__pycache__')):
                dirs.remove(name)
                continue
            try:
                if linked(child):
                    skipped.append(relative.as_posix())
                    dirs.remove(name)
                else:
                    directories.append(relative.as_posix())
            except OSError as error:
                errors.append(str(error))
                dirs.remove(name)
        for name in names:
            child = Path(base) / name
            relative = child.relative_to(path)
            if (name == '.git' and not include_git) or (is_self and (relative.parts[0] in RUNTIME or name.endswith(('.pyc', '.pyo')))):
                continue
            try:
                if linked(child):
                    skipped.append(relative.as_posix())
                else:
                    files[relative.as_posix()] = sha(child.read_bytes())
            except OSError as error:
                errors.append(str(error))
    complete = path.is_dir() and not errors and not skipped
    fingerprint = sha(json.dumps(files, sort_keys=True, ensure_ascii=False).encode()) if complete else None
    return dict(files=files, directories=directories, file_count=len(files), fingerprint=fingerprint,
                errors=errors, skipped_links=skipped, complete=complete)


def validate_config(config):
    for field in ('communication_language', 'description_language'):
        if not isinstance(config.get(field), str) or not config[field].strip():
            raise ValueError('language_setup_required')
    roots = config.get('roots', {})
    if not roots.get('global') or any(not Path(p).is_absolute() for p in roots.values()):
        raise ValueError('absolute_roots_required')
    resolved = list(map(key, roots.values()))
    if len(set(resolved)) != len(resolved):
        raise ValueError('duplicate_roots')
    for left in roots.values():
        for right in roots.values():
            if key(left) != key(right) and Path(left).resolve().is_relative_to(Path(right).resolve()):
                raise ValueError('nested_roots')
    for name, rule in config.get('skills', {}).items():
        if rule.get('category') and rule['category'] not in CATEGORIES:
            raise ValueError('unknown_category:' + name)
        if any(a not in roots or a == 'global' for a in rule.get('deploy_to', [])):
            raise ValueError('unknown_deployment_agent:' + name)
    return config


def setup(root, communication_language, description_language, home=None, roots=None):
    root = Path(root).resolve()
    home = Path(home or Path.home())
    previous = load_json(root / 'govern.config.json', {})
    configured = roots if roots is not None else previous.get('roots') or {'global': str(home / '.agents' / 'skills'), **{
        agent: str(home / ('.' + agent) / 'skills') for agent in AGENTS
        if (home / ('.' + agent) / 'skills').is_dir()}}
    config = {**previous, 'version': 1, 'communication_language': communication_language,
              'description_language': description_language, 'roots': configured,
              'ecosystems': previous.get('ecosystems', {}), 'skills': previous.get('skills', {})}
    validate_config(config)
    save_json(root / 'govern.config.json', config)
    return config


def configured(root):
    config = load_json(Path(root) / 'govern.config.json')
    if config is None:
        raise ValueError('setup_required')
    return validate_config(config)


def description_language(config):
    value = config['description_language']
    return config['communication_language'] if value == 'follow' else value


def git(path, *args):
    result = subprocess.run(['git', '-C', str(path), *args], capture_output=True, text=True,
                            encoding='utf-8', errors='replace', timeout=45,
                            env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0'})
    return dict(exit_code=result.returncode, stdout=result.stdout.strip(), stderr=result.stderr.strip())


def source_for(path, meta, rule):
    if rule.get('source'):
        return rule['source']
    if (path / '.git').exists():
        return {'kind': 'git'}
    if (path / '_meta.json').is_file() and not linked(path / '_meta.json'):
        return {'kind': 'market', 'metadata': load_json(path / '_meta.json'), 'identifier_verified': False}
    nested = meta.get('metadata', {})
    repository = (nested.get('repository') if isinstance(nested, dict) else None) or meta.get('repository')
    return {'kind': 'repository', 'url': repository, 'baseline': 'unknown'} if isinstance(repository, str) and repository else {'kind': 'unknown'}


NESTED_SKIP = {'__pycache__', 'node_modules', '.git', '.venv', 'venv', '.idea', '.vscode'}


def descend(agent, folder, paths, depth=1, limit=4):
    """分类目录下钻：只登记含 SKILL.md 的目录，不读取技能正文。"""
    if depth > limit:
        return
    try:
        children = sorted(folder.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return
    for child in children:
        if child.name.startswith('.') or child.name in NESTED_SKIP:
            continue
        if not (child.is_dir() or linked(child)):
            continue
        if linked(child) or (child / 'SKILL.md').is_file():
            paths.append((agent, child))
        else:
            descend(agent, child, paths, depth + 1, limit)


def catalog(config, agents=None):
    """只枚举一级目录名；无 SKILL.md 的分类目录继续下钻。不读取其他技能正文。"""
    roots, paths = [], []
    for agent, value in config['roots'].items():
        if agents and agent not in agents:
            continue
        root = Path(value)
        info = dict(agent=agent, path=str(root), status='ok', excluded=[], files=[])
        roots.append(info)
        try:
            for path in sorted(root.iterdir(), key=lambda p: p.name.lower()):
                if path.name.startswith('.'):
                    info['excluded'].append(path.name)
                elif path.is_dir() or linked(path):
                    if linked(path) or (path / 'SKILL.md').is_file():
                        paths.append((agent, path))
                    else:
                        descend(agent, path, paths)
                else:
                    info['files'].append(path.name)
        except OSError as error:
            info.update(status='missing' if not root.exists() else 'unreadable', error=str(error))
    return roots, paths


def scan(config, runtime_root, names=None, all_skills=False, ecosystem=None, agents=None):
    if sum((bool(names), bool(all_skills), bool(ecosystem))) != 1:
        raise ValueError('choose_skills_ecosystem_or_all')
    runtime_root = Path(runtime_root)
    roots, paths = catalog(config, agents)
    previous = load_json(runtime_root / 'inventory.json', {'entries': []})
    selected = set(names or [])
    if ecosystem:
        group = config.get('ecosystems', {}).get(ecosystem)
        if group is None and ecosystem.startswith('prefix:'):
            group = {'prefixes': [ecosystem[7:]], 'members': []}
        if not group or not (group.get('prefixes') or group.get('members')):
            raise ValueError('unknown_ecosystem')
        selected.update(group.get('members', []))
        selected.update(p.name for _, p in paths if any(p.name.startswith(x) for x in group.get('prefixes', [])))
        selected.update(n for n, r in config.get('skills', {}).items() if r.get('ecosystem') == ecosystem)
    alias_map = {name: {name, *config.get('skills', {}).get(name, {}).get('aliases', [])} for name in selected}
    known_map = {name: set() for name in selected}
    for row in previous['entries']:
        for name in selected:
            if row.get('name') == name or row.get('directory') in alias_map[name] or name in row.get('selected_by', []):
                alias_map[name].add(row['directory'])
                known_map[name].add(key(row.get('target') or row['path']))
    prefix_counts = Counter(p.name.split('-')[0] + '-' for p in {p.name: p for _, p in paths}.values() if '-' in p.name)
    result = dict(scanned_at=now(), scope={'all': all_skills, 'skills': sorted(selected), 'ecosystem': ecosystem},
                  roots=roots, entries=[], findings=[], coverage='top_level_names_and_known_aliases', not_found=[])
    cache = {}
    for agent, path in paths:
        matched = [name for name in selected if path.name in alias_map[name] or key(path) in known_map[name]]
        if not all_skills and not matched:
            continue
        try:
            relative = str(path.relative_to(Path(config['roots'][agent])))
        except ValueError:
            relative = None
        row = dict(agent=agent, path=str(path), directory=path.name, relative=relative, name=path.name,
                   selected_by=matched,
                   checked_at=result['scanned_at'], type='entity', target=None, revision=None, fingerprint=None,
                   file_count=0, description='', description_language='und', category=None, ecosystem=None, issues=[])
        result['entries'].append(row)
        try:
            if linked(path):
                row.update(type='symlink' if path.is_symlink() else 'junction', target=str(path.resolve()))
                if not path.exists():
                    row['issues'].append('broken_link')
                    continue
                if not path.resolve().is_relative_to(Path(config['roots']['global']).resolve()):
                    row['issues'].append('external_link')
            resolved = key(path)
            if resolved not in cache:
                cache[resolved] = manifest(path, runtime_root)
            snapshot = cache[resolved]
            row.update(file_count=snapshot['file_count'], fingerprint=snapshot['fingerprint'],
                       read_errors=snapshot['errors'], skipped_links=snapshot['skipped_links'])
            if not snapshot['complete']:
                row['issues'].append('incomplete_read')
            if snapshot['file_count'] == 0:
                row['issues'].append('empty_directory')
            entry = path / 'SKILL.md'
            if not entry.is_file():
                row['issues'].append('missing_entry')
                continue
            if linked(entry):
                row['issues'].append('linked_entry')
                continue
            raw = entry.read_bytes()
            meta = frontmatter(raw)
            name = meta.get('name')
            row.update(name=name if isinstance(name, str) else path.name, revision=sha(raw))
            if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name) or len(name) > 64:
                row['issues'].append('name_review')
            rule = config.get('skills', {}).get(row['name'], {})
            if row['name'] != path.name and path.name not in rule.get('aliases', []) and not rule.get('naming_exception'):
                row['issues'].append('directory_alias_review')
            desc = meta.get('description')
            row['description'] = desc if isinstance(desc, str) else ''
            row['host_metadata'] = host_metadata.inspect(path, row['description'])
            status = row['host_metadata']['status']
            if status in ('invalid', 'mismatch', 'needs_refinement'):
                row['issues'].append('metadata_' + status)
            if row['host_metadata']['unsupported']:
                row['issues'].append('metadata_unsupported')
            if not row['description'].strip():
                row['issues'].append('missing_description')
            elif len(row['description']) > 80:
                row['issues'].append('description_length_review')
            tags = meta.get('tags', [])
            row['original_tags'] = [t for t in tags if isinstance(t, str)] if isinstance(tags, list) else []
            row['category'] = rule.get('category') or next((code for code, label in CATEGORIES.items()
                if isinstance(tags, list) and (label in tags or code in tags)), None)
            if row['category'] is None:
                row['issues'].append('classification_needed')
            matches = [g for g, r in config.get('ecosystems', {}).items()
                if row['name'] in r.get('members', []) or any(row['name'].startswith(p) for p in r.get('prefixes', []))]
            if rule.get('ecosystem'):
                row['ecosystem'] = rule['ecosystem']
            elif len(matches) == 1:
                row['ecosystem'] = matches[0]
            elif len(matches) > 1:
                row['issues'].append('ecosystem_ambiguous')
            else:
                prefix = row['name'].split('-')[0] + '-'
                if '-' in row['name'] and prefix_counts[prefix] >= 2:
                    row.update(ecosystem='prefix:' + prefix, ecosystem_basis='prefix_only')
            row['source'] = source_for(path, meta, rule)
            row['exclusive_to'] = rule.get('exclusive_to')
            row['deploy_to'] = rule.get('deploy_to', [])
        except (OSError, ValueError, yaml.YAMLError, RuntimeError) as error:
            row['issues'].append('read_failed')
            row['error'] = str(error)
    for row in result['entries']:
        result['findings'].extend(dict(kind=i, paths=[row['path']]) for i in row['issues'])
    groups = defaultdict(list)
    for row in result['entries']:
        groups[row['name']].append(row)
    for name, rows in groups.items():
        entities = [r for r in rows if r['type'] == 'entity' and r['revision']]
        global_rows = [r for r in entities if r['agent'] == 'global']
        rule = config.get('skills', {}).get(name, {})
        independent = set(map(key, rule.get('independent_paths', [])))
        for source in global_rows:
            for local in entities:
                if local['agent'] == 'global' or key(local['path']) in independent:
                    continue
                same = source['fingerprint'] and source['fingerprint'] == local['fingerprint']
                result['findings'].append(dict(kind='duplicate_copy' if same else 'possible_drift',
                    name=name, paths=[source['path'], local['path']]))
        if len(entities) > 1 and not global_rows:
            result['findings'].append(dict(kind='same_name_review', name=name, paths=[r['path'] for r in entities]))
    for name in selected:
        candidate_names = {name, *config.get('skills', {}).get(name, {}).get('aliases', [])}
        if not any(r['name'] == name or r['directory'] in candidate_names for r in result['entries']):
            result['not_found'].append(name)
    return result


def remember(root, data):
    path = Path(root) / 'inventory.json'
    old = load_json(path, {'version': 1, 'entries': [], 'baselines': {}})
    if data['scope']['all']:
        successful = {r['agent'] for r in data['roots'] if r['status'] == 'ok'}
        kept = [r for r in old['entries'] if r['agent'] not in successful]
    else:
        names = set(data['scope']['skills'])
        current = {r['path'] for r in data['entries']}
        successful = {r['agent'] for r in data['roots'] if r['status'] == 'ok'}
        kept = [r for r in old['entries'] if not (r['agent'] in successful and
            (r['path'] in current or r['name'] in names or set(r.get('selected_by', [])) & names))]
    old.update(entries=kept + data['entries'], last_scan={k: v for k, v in data.items() if k != 'entries'})
    save_json(path, old)
    return old


def update_checks(config, root, data, remote=False):
    checks, seen = [], set()
    baselines = load_json(Path(root) / 'inventory.json', {}).get('baselines', {})
    for row in data['entries']:
        path = Path(row['target'] or row['path'])
        if key(path) in seen or not row['revision']:
            continue
        seen.add(key(path))
        check = dict(path=str(path), name=row['name'], source=row['source'], remote_checked=False,
                     fingerprint=row['fingerprint'], baseline=baselines.get(key(path)))
        checks.append(check)
        try:
            if row['source']['kind'] == 'git':
                status = git(path, 'status', '--porcelain')
                head = git(path, 'rev-parse', 'HEAD')
                repository = git(path, 'rev-parse', '--show-toplevel')
                upstream = git(path, 'rev-parse', '--abbrev-ref', '--symbolic-full-name', '@{upstream}')
                check.update(status=status, head=head, upstream=upstream)
                if any(x['exit_code'] for x in (status, head, repository, upstream)) or key(repository['stdout']) != key(path):
                    check['decision'] = 'git_configuration_review'
                    continue
                managed = check['baseline'] and check['baseline'].get('installed_fingerprint') == row['fingerprint']
                ahead = git(path, 'rev-list', '--count', '@{upstream}..HEAD')
                check['local_commits'] = int(ahead['stdout']) if ahead['exit_code'] == 0 else None
                check['decision'] = 'local_changes_review' if (
                    status['stdout'] and not managed or check['local_commits']) else 'ready_for_staging'
                branch = git(path, 'symbolic-ref', '--short', 'HEAD')
                remote_name = git(path, 'config', '--get', 'branch.' + branch['stdout'] + '.remote')
                merge = git(path, 'config', '--get', 'branch.' + branch['stdout'] + '.merge')
                url = git(path, 'remote', 'get-url', remote_name['stdout'])
                check.update(branch=branch['stdout'], remote_url=url['stdout'], remote_ref=merge['stdout'])
                if any(x['exit_code'] for x in (branch, remote_name, merge, url)):
                    check['decision'] = 'git_configuration_review'
                elif remote:
                    latest = git(path, 'ls-remote', '--refs', remote_name['stdout'], merge['stdout'])
                    check.update(remote_checked=latest['exit_code'] == 0, remote_result=latest)
                    if latest['exit_code'] == 0 and latest['stdout']:
                        check['remote_revision'] = latest['stdout'].split()[0]
                        check['update_available'] = check['remote_revision'] != head['stdout']
            else:
                check['decision'] = {'market': 'verify_identifier_and_destination',
                    'repository': 'source_known_baseline_review', 'ecosystem': 'read_scoped_update_entry',
                    'unknown': 'ask_source'}.get(row['source']['kind'], 'source_review')
                if check['baseline'] and check['baseline'].get('installed_fingerprint') != row['fingerprint']:
                    check['decision'] = 'local_changes_review'
        except (OSError, subprocess.SubprocessError) as error:
            check.update(decision='check_failed', error=str(error))
    return dict(checked_at=now(), scope=data['scope'], items=checks)


def index(data, config, agents=None):
    entries = {}
    for row in data.get('entries', []):
        if not row['revision'] or (agents and row['agent'] not in agents):
            continue
        identity = key(row['target'] or row['path'])
        entries.setdefault(identity, {**row, 'available_agents': []})['available_agents'].append(row['agent'])
    # 固定机器标识；用户可见的本地化报告由 agent 组织。
    lines = ['# Installed skill index', '',
             'Scope: ' + (', '.join(agents) if agents else 'all configured roots') + '.',
             'Snapshot only; inspect the current entry before routing.',
             'A global entity does not imply availability in every agent. Unscanned entries may be stale.', '']
    def cell(value):
        return str(value).replace('|', '\\|').replace('\r', ' ').replace('\n', ' ')
    for category in [*CATEGORIES, 'unclassified']:
        rows = [r for r in entries.values() if (r['category'] or 'unclassified') == category]
        lines += [f'## {category} ({len(rows)})', '',
                  '| name | description | ecosystem | agents | entry | revision | checked_at | metadata |',
                  '|---|---|---|---|---|---|---|---|']
        for row in sorted(rows, key=lambda r: r['name']):
            values = (row['name'], row['description'], row['ecosystem'] or '', ', '.join(row['available_agents']),
                      Path(row['target'] or row['path']) / 'SKILL.md', row['revision'], row['checked_at'],
                      row.get('host_metadata', {}).get('status', 'not_checked'))
            lines.append('| ' + ' | '.join(map(cell, values)) + ' |')
        lines.append('')
    return '\n'.join(lines)
