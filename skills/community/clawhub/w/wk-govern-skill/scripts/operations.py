"""在明确目标和 revision 上执行操作；备份、隔离、记录集中在 govern。"""
import json
import os
import shutil
import stat
import subprocess
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path
import metadata as host_metadata

from archives import (archive_path, candidate_backup, clean_transaction, commit_archive,
                      create_archive, extract_archive, finish_backup, restore_attributes, work_root)

from library import (RUNTIME, atomic_write, description_language, exists, frontmatter, git, key,
                     linked, load_json, manifest, now, physical, remember, replace_description,
                     save_json, scan, sha, update_checks)


class OperationError(ValueError):
    def __init__(self, result):
        self.result = result
        super().__init__(result['error'])


class JunctionError(OSError):
    def __init__(self, message, diagnostics):
        self.diagnostics = diagnostics
        super().__init__(message)


class Session:
    """只协调本工具；外部编辑器仍须避免同时修改同一目标。"""
    def __init__(self, root):
        self.root = physical(Path(root).resolve())

    def __enter__(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = self.root / '.govern.lock'
        with self.lock.open('x', encoding='utf-8') as stream:
            stream.write(str(os.getpid()))
        return self

    def __exit__(self, *args):
        self.lock.unlink()


def location(config, path, global_only=False, entity=False):
    """技能实体须位于配置根内（支持分类子目录）；根自身与隐藏路径段一律拒绝。"""
    path = physical(path)
    matches = []
    for agent, base in config['roots'].items():
        try:
            if path == Path(base) or not path.is_relative_to(Path(base)):
                continue
        except (OSError, ValueError):
            continue
        matches.append(agent)
    if len(matches) != 1 or (global_only and matches[0] != 'global'):
        raise ValueError('target_must_be_direct_child_of_configured_root')
    try:
        parts = path.relative_to(Path(config['roots'][matches[0]])).parts
    except ValueError:
        parts = path.parts
    if any(part.startswith('.') for part in parts):
        raise ValueError('hidden_target_not_managed')
    if entity and not (path / 'SKILL.md').is_file():
        raise ValueError('skill_entry_required')
    return path, matches[0]


def prepare(root):
    reports = physical(Path(root) / 'reports')
    reports.mkdir(parents=True, exist_ok=True)
    # 目录已存在也可能没有写入权限；只探测工具自身目录，关闭后自动删除。
    with tempfile.TemporaryFile(dir=reports) as probe:
        probe.write(b'prepare')
        probe.flush()
    return {'prepared': True, 'reports': str(reports), 'active_files_touched': False}


def snapshot(path, root, include_git=False):
    physical(path)
    data = manifest(path, root, include_git=include_git)
    if not data['complete']:
        raise ValueError('incomplete_tree_or_internal_links')
    return data


def verify(path, root, expected):
    actual = snapshot(path, root)
    if actual['fingerprint'] != expected:
        raise ValueError('revision_conflict')
    return actual


def copy_tree(source, destination, runtime_root, include_git=True):
    data = snapshot(source, runtime_root, include_git=include_git)
    destination.mkdir(parents=True, exist_ok=True)
    for directory in sorted(data['directories'], key=lambda p: len(Path(p).parts)):
        (destination / directory).mkdir(parents=True, exist_ok=True)
    for relative in data['files']:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, target)


@contextmanager
def writable_git_file(path, relative):
    """只处理 Windows 仓库元数据的只读属性，不改变技能文件或 ACL。"""
    mode = None
    if os.name == 'nt' and Path(relative).parts[0] == '.git' and path.exists():
        current = path.stat()
        if current.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY:
            mode = current.st_mode
            path.chmod(mode | stat.S_IWRITE)
    try:
        yield
    finally:
        if mode is not None and path.exists():
            path.chmod(mode)


def synchronize(source, target, runtime_root, preserve_git=False):
    """目标须已通过 location/physical 校验；不递归删除链接或不明目录。"""
    src = snapshot(source, runtime_root, include_git=not preserve_git)
    dst = snapshot(target, runtime_root, include_git=not preserve_git)
    for relative in dst['files']:
        if relative not in src['files']:
            with writable_git_file(target / relative, relative):
                (target / relative).unlink()
    for relative in sorted(dst['directories'], key=lambda p: len(Path(p).parts), reverse=True):
        if relative not in src['directories']:
            (target / relative).rmdir()
    for relative in sorted(src['directories'], key=lambda p: len(Path(p).parts)):
        (target / relative).mkdir(parents=True, exist_ok=True)
    for relative in src['files']:
        if src['files'][relative] == dst['files'].get(relative):
            continue
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        with writable_git_file(dest, relative):
            atomic_write(dest, (source / relative).read_bytes())


def receipt(root, result):
    try:
        save_json(Path(root) / 'reports' / (result['id'] + '.json'), result)
    except OSError as error:
        result.update(ok=False, record_error=str(error), batch_action='stop')
    return result


def baseline(root, path, upstream_revision=None, preserve=False):
    file = Path(root) / 'inventory.json'
    data = load_json(file, {'version': 1, 'entries': [], 'baselines': {}})
    baselines = data.setdefault('baselines', {})
    old = baselines.get(key(path), {}) if preserve else {}
    baselines[key(path)] = {**old, 'installed_fingerprint': snapshot(path, root)['fingerprint'], 'recorded_at': now()}
    if upstream_revision:
        baselines[key(path)]['upstream_revision'] = upstream_revision
    save_json(file, data)


def targeted(config, root, path):
    name = frontmatter((path / 'SKILL.md').read_bytes()).get('name')
    if not isinstance(name, str):
        raise ValueError('invalid_name')
    # 变更前先记录当前实体及其实际别名，再通过已知路径定位其他端。
    data = scan(config, root, names=[path.name])
    if not any(key(row['target'] or row['path']) == key(path) for row in data['entries']):
        raise ValueError('target_not_in_scan')
    remember(root, data)
    return scan(config, root, names=[name])


def verify_scan(data, before):
    known = {(f['kind'], tuple(f['paths'])) for f in before['findings']}
    if any(f['kind'] in ('read_failed', 'incomplete_read', 'missing_entry', 'linked_entry', 'broken_link')
           and (f['kind'], tuple(f['paths'])) not in known for f in data['findings']):
        raise ValueError('structural_verification_failed')


def sync_description(config, root, path, revision, apply=False):
    path, _ = location(config, path, entity=True)
    verify(path, root, revision)
    entry = path / 'SKILL.md'
    old = entry.read_bytes()
    return description(config, root, entry, sha(old), frontmatter(old)['description'], apply,
                       tree_revision=revision)


def description(config, root, path, revision, text, apply=False, tree_revision=None):
    path = physical(Path(path).absolute())
    if path.name != 'SKILL.md':
        raise ValueError('entry_required')
    location(config, path.parent, entity=True)
    before_check = targeted(config, root, path.parent)
    old = path.read_bytes()
    if sha(old) != revision:
        raise ValueError('revision_conflict')
    new = old if frontmatter(old).get('description') == text else replace_description(old, text)
    metadata, changes = host_metadata.plan(path.parent, text)
    if metadata['status'] != 'absent' and tree_revision is None:
        raise ValueError('tree_revision_required')
    initial = snapshot(path.parent, root)
    if initial['files'].get('SKILL.md') != revision or (metadata.get('revision') and
            initial['files'].get(host_metadata.OPENAI) != metadata['revision']):
        raise ValueError('revision_conflict')
    if tree_revision is not None and initial['fingerprint'] != tree_revision:
        raise ValueError('revision_conflict')
    if new != old:
        changes['SKILL.md'] = new
    originals = {name: (path.parent / name).read_bytes() for name in changes}
    if any(sha(raw) != initial['files'].get(name) for name, raw in originals.items()):
        raise ValueError('revision_conflict')
    if 'agents/openai.yaml' in changes and sha(originals['agents/openai.yaml']) != metadata['revision']:
        raise ValueError('metadata_revision_conflict')
    result = dict(id=uuid.uuid4().hex, action='description', path=str(path), applied=False,
                  before=frontmatter(old).get('description'), after=text, revision=revision,
                  new_revision=sha(new), target_language=description_language(config),
                  length_review=len(text) > 80, check_before=before_check['findings'],
                  tree_revision=initial['fingerprint'], host_metadata=metadata,
                  changed_files=sorted(changes), unchanged=not changes)
    if not apply or not changes:
        return result
    verify(path.parent, root, initial['fingerprint'])
    backup = candidate_backup(config, root, path.parent, result['id'])
    result['recovery_archive'] = str(backup)
    state = load_json(Path(root) / 'inventory.json', {}).get('baselines', {}).get(key(path.parent))
    before_fingerprint = initial['fingerprint']
    clean_head = None
    if (path.parent / '.git').exists() and not state:
        status = git(path.parent, 'status', '--porcelain')
        head = git(path.parent, 'rev-parse', 'HEAD')
        if status['exit_code'] == head['exit_code'] == 0 and not status['stdout']:
            clean_head = head['stdout']
    attempted = []
    try:
        verify(path.parent, root, initial['fingerprint'])
        for name, content in sorted(changes.items()):
            target = path.parent / name
            if target.read_bytes() != originals[name]:
                raise ValueError('revision_conflict')
            attempted.append(name)
            atomic_write(target, content)
            if target.read_bytes() != content:
                raise ValueError('write_verification_failed')
        expected = {**initial['files'], **{name: sha(raw) for name, raw in changes.items()}}
        verify(path.parent, root, sha(json.dumps(expected, sort_keys=True, ensure_ascii=False).encode()))
        result.update(applied=True, function_verification='not_performed',
                      host_metadata_after=host_metadata.inspect(path.parent, text))
        if clean_head or state and state['installed_fingerprint'] == before_fingerprint:
            baseline(root, path.parent, clean_head, preserve=True)
        after = targeted(config, root, path.parent)
        verify_scan(after, before_check)
        remember(root, after)
        result['check_after'] = after['findings']
        finish_backup(root, path.parent, backup, result)
    except Exception as error:
        # 写入发生前的外部变更不能被旧备份覆盖。
        result.update(error=str(error), applied=False, restored=False)
        try:
            conflicts = []
            for name in reversed(attempted):
                target = path.parent / name
                try:
                    current = target.read_bytes()
                    if current == changes[name]:
                        atomic_write(target, originals[name])
                    elif current != originals[name]:
                        conflicts.append('concurrent_change_preserved:' + name)
                except OSError as restore_error:
                    conflicts.append(str(restore_error))
            if conflicts:
                raise ValueError('; '.join(conflicts))
            result['restored'] = snapshot(path.parent, root)['fingerprint'] == initial['fingerprint']
            if result['restored']:
                data = load_json(Path(root) / 'inventory.json', {'entries': [], 'baselines': {}})
                if state:
                    data['baselines'][key(path.parent)] = state
                else:
                    data.get('baselines', {}).pop(key(path.parent), None)
                save_json(Path(root) / 'inventory.json', data)
                remember(root, targeted(config, root, path.parent))
        except Exception as restore_error:
            result['restore_error'] = str(restore_error)
        receipt(root, result)
        raise OperationError(result) from error
    clean_transaction(root, backup, result)
    if not result.get('cleanup_error'):
        result.pop('recovery_archive', None)
    return receipt(root, result)


def stage_copy(config, root, path, source, revision, upstream_revision=None, allow_local_changes=False):
    path, _ = location(config, path, entity=True)
    source = physical(source)
    verify(path, root, revision)
    if key(source) == key(path) or source.is_relative_to(path) or path.is_relative_to(source):
        raise ValueError('stage_source_must_be_separate')
    old_meta = frontmatter((path / 'SKILL.md').read_bytes())
    new_meta = frontmatter((source / 'SKILL.md').read_bytes())
    host_metadata.protect_names(path, source)
    if not isinstance(new_meta.get('description'), str) or not new_meta['description'].strip():
        raise ValueError('candidate_description_required')
    if old_meta.get('name') != new_meta.get('name'):
        raise ValueError('upstream_name_change_requires_discussion')
    data = targeted(config, root, path)
    checks = update_checks(config, root, data)['items']
    current = next(c for c in checks if key(c['path']) == key(path))
    if current['decision'] == 'local_changes_review' and not allow_local_changes:
        raise ValueError('local_changes_review')
    if (path / '.git').exists() and not (source / '.git').is_dir():
        raise ValueError('git_update_requires_repository_payload')
    old_head = git(path, 'rev-parse', 'HEAD')['stdout'] if (path / '.git').exists() else None
    new_head = git(source, 'rev-parse', 'HEAD')['stdout'] if (source / '.git').exists() else None
    if old_head and git(source, 'merge-base', '--is-ancestor', old_head, 'HEAD')['exit_code'] and not allow_local_changes:
        raise ValueError('diverged_history_requires_discussion')
    token = uuid.uuid4().hex
    folder = work_root(root) / 'staging' / token
    payload = folder / 'payload'
    copy_tree(source, payload, root)
    # 自更新候选不能夹带另一台机器的治理数据。
    if key(path) == key(root):
        for name in RUNTIME:
            item = payload / name
            if exists(item):
                raise ValueError('self_update_payload_contains_runtime_data')
    info = dict(id=token, target=str(path), expected_revision=revision,
                candidate_revision=snapshot(payload, root)['fingerprint'],
                upstream_revision=upstream_revision, source_kind=current['source']['kind'],
                expected_git_head=old_head, candidate_git_head=new_head,
                baseline_unknown=current['baseline'] is None and current['source']['kind'] != 'git',
                allow_local_changes=allow_local_changes, created_at=now())
    save_json(folder / 'manifest.json', info)
    return {**info, 'stage': str(folder), 'description': new_meta.get('description')}


def stage_git(config, root, path, revision, allow_local_changes=False, editable=False):
    path, _ = location(config, path, entity=True)
    verify(path, root, revision)
    data = targeted(config, root, path)
    checks = update_checks(config, root, data)['items']
    check = next(c for c in checks if key(c['path']) == key(path))
    if check['source']['kind'] != 'git' or check['decision'] not in ('ready_for_staging', 'local_changes_review'):
        raise ValueError('git_configuration_review')
    if check['decision'] == 'local_changes_review' and not allow_local_changes:
        raise ValueError('local_changes_review')
    branch = check['remote_ref'].removeprefix('refs/heads/')
    if not branch or branch == check['remote_ref']:
        raise ValueError('unsupported_upstream_ref')
    acquisition = work_root(root) / 'staging' / ('acquire-' + uuid.uuid4().hex)
    acquisition.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(['git', 'clone', '--no-hardlinks', '--single-branch', '--branch', branch,
                             '--', check['remote_url'], str(acquisition)], capture_output=True,
                            text=True, encoding='utf-8', errors='replace', timeout=120,
                            env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
    if result.returncode:
        raise ValueError('git_staging_failed:' + result.stderr.strip())
    head = git(acquisition, 'rev-parse', 'HEAD')
    if head['exit_code']:
        raise ValueError('git_staging_head_failed')
    result = stage_copy(config, root, path, acquisition, revision, head['stdout'], allow_local_changes)
    if editable:
        folder = Path(result['stage'])
        edit = folder / 'editable'
        copy_tree(folder / 'payload', edit, root, include_git=False)
        verify(edit, root, result['candidate_revision'])
        info = load_json(folder / 'manifest.json')
        info.update(editable_path=str(edit), original_candidate_revision=result['candidate_revision'],
                    repository_revision=snapshot(folder / 'payload', root, include_git=True)['fingerprint'])
        save_json(folder / 'manifest.json', info)
        result.update(info)
    return result


def seal_stage(config, root, stage, revision):
    stage = physical(stage)
    if key(stage.parent) != key(work_root(root) / 'staging'):
        raise ValueError('stage_must_be_inside_govern')
    info = load_json(stage / 'manifest.json')
    if not info or not info.get('editable_path'):
        raise ValueError('editable_stage_required')
    edit = stage / 'editable'
    if key(Path(info['editable_path'])) != key(edit) or not edit.is_dir():
        raise ValueError('fixed_editable_directory_required')
    path, _ = location(config, Path(info['target']), entity=True)
    payload = stage / 'payload'

    def check_original():
        verify(path, root, info['expected_revision'])
        if revision != info['candidate_revision']:
            raise ValueError('revision_conflict')
        verify(payload, root, revision)
        if git(path, 'rev-parse', 'HEAD')['stdout'] != info['expected_git_head']:
            raise ValueError('git_revision_conflict')
        if git(payload, 'rev-parse', 'HEAD')['stdout'] != info['candidate_git_head']:
            raise ValueError('candidate_git_revision_conflict')
        if snapshot(payload, root, include_git=True)['fingerprint'] != info['repository_revision']:
            raise ValueError('candidate_repository_conflict')

    check_original()
    edited = snapshot(edit, root, include_git=True)
    if any('.git' in [part.lower() for part in Path(p).parts]
           for p in [*edited['files'], *edited['directories']]):
        raise ValueError('editable_contains_git_metadata')
    if 'SKILL.md' not in edited['files']:
        raise ValueError('candidate_entry_required')
    meta = frontmatter((edit / 'SKILL.md').read_bytes())
    host_metadata.protect_names(path, edit)
    if meta.get('name') != frontmatter((payload / 'SKILL.md').read_bytes()).get('name'):
        raise ValueError('upstream_name_change_requires_discussion')
    if not isinstance(meta.get('description'), str) or not meta['description'].strip():
        raise ValueError('candidate_description_required')
    if key(path) == key(root) and any(exists(edit / name) for name in RUNTIME):
        raise ValueError('self_update_payload_contains_runtime_data')
    if edited['fingerprint'] == revision:
        verify(edit, root, edited['fingerprint'])
        check_original()
        return {**info, 'stage': str(stage), 'reused': True}
    token = uuid.uuid4().hex
    folder = work_root(root) / 'staging' / token
    candidate = folder / 'payload'
    # 只有全部验证完成后才写 manifest；失败的部分目录不可应用。
    copy_tree(payload, candidate, root)
    synchronize(edit, candidate, root, preserve_git=True)
    verify(edit, root, edited['fingerprint'])
    verify(candidate, root, edited['fingerprint'])
    if snapshot(candidate / '.git', root, include_git=True)['fingerprint'] != snapshot(payload / '.git', root, include_git=True)['fingerprint']:
        raise ValueError('candidate_repository_conflict')
    check_original()
    sealed = {k: v for k, v in info.items() if k != 'editable_path'}
    sealed.update(id=token, candidate_revision=edited['fingerprint'], parent_stage=str(stage),
                  parent_candidate_revision=revision, created_at=now(),
                  repository_revision=snapshot(candidate, root, include_git=True)['fingerprint'])
    save_json(folder / 'manifest.json', sealed)
    return {**sealed, 'stage': str(folder), 'reused': False}


def apply_update(config, root, stage, text=None, apply=False):
    stage = physical(stage)
    if key(stage.parent) != key(work_root(root) / 'staging'):
        raise ValueError('stage_must_be_inside_govern')
    info = load_json(stage / 'manifest.json')
    if not info:
        raise ValueError('stage_manifest_required')
    path, _ = location(config, Path(info['target']), entity=True)
    installed = verify(path, root, info['expected_revision'])
    payload = stage / 'payload'
    candidate = verify(payload, root, info['candidate_revision'])
    if info.get('repository_revision') and snapshot(payload, root, include_git=True)['fingerprint'] != info['repository_revision']:
        raise ValueError('candidate_repository_conflict')
    if info.get('baseline_unknown') and not info['allow_local_changes']:
        raise ValueError('unknown_baseline_review_required')
    if info.get('expected_git_head') and git(path, 'rev-parse', 'HEAD')['stdout'] != info['expected_git_head']:
        raise ValueError('git_revision_conflict')
    if info.get('candidate_git_head') and git(payload, 'rev-parse', 'HEAD')['stdout'] != info['candidate_git_head']:
        raise ValueError('candidate_git_revision_conflict')
    entry = payload / 'SKILL.md'
    host_metadata.protect_names(path, payload)
    new = entry.read_bytes()
    if frontmatter(new).get('name') != frontmatter((path / 'SKILL.md').read_bytes()).get('name'):
        raise ValueError('upstream_name_change_requires_discussion')
    if description_language(config) != 'original' and text is None:
        raise ValueError('reviewed_description_required')
    if text is not None:
        new = replace_description(new, text)
    metadata, metadata_changes = host_metadata.plan(payload, frontmatter(new)['description'])
    expected_files = {**candidate['files'], 'SKILL.md': sha(new),
                      **{name: sha(raw) for name, raw in metadata_changes.items()}}
    expected_fingerprint = sha(json.dumps(expected_files, sort_keys=True, ensure_ascii=False).encode())
    data = targeted(config, root, path)
    blocking = [f for f in data['findings'] if f['kind'] in ('duplicate_copy', 'possible_drift', 'ecosystem_ambiguous')]
    if blocking:
        raise ValueError('pollution_or_ecosystem_review_required')
    result = dict(id=uuid.uuid4().hex, action='update', path=str(path), stage=str(stage), applied=False,
                  description=frontmatter(new).get('description'), upstream_revision=info.get('upstream_revision'),
                  function_verification='not_performed', check_before=data['findings'],
                  host_metadata=metadata, metadata_changed_files=sorted(metadata_changes))
    if not apply:
        return result
    backup = candidate_backup(config, root, path, result['id'])
    result['recovery_archive'] = str(backup)
    previous_baseline = load_json(Path(root) / 'inventory.json', {}).get('baselines', {}).get(key(path))
    verify(path, root, info['expected_revision'])
    verify(payload, root, info['candidate_revision'])
    if info.get('repository_revision') and snapshot(payload, root, include_git=True)['fingerprint'] != info['repository_revision']:
        raise ValueError('candidate_repository_conflict')
    metadata_phase = False
    try:
        synchronize(payload, path, root)
        atomic_write(path / 'SKILL.md', new)
        metadata_phase = True
        for name, content in metadata_changes.items():
            if (path / name).read_bytes() != (payload / name).read_bytes():
                raise ValueError('metadata_revision_conflict')
            atomic_write(path / name, content)
        if (path / 'SKILL.md').read_bytes() != new:
            raise ValueError('update_verification_failed')
        verify(path, root, expected_fingerprint)
        if info.get('candidate_git_head') and git(path, 'rev-parse', 'HEAD')['stdout'] != info['candidate_git_head']:
            raise ValueError('updated_git_revision_conflict')
        after = targeted(config, root, path)
        verify_scan(after, data)
        remember(root, after)
        baseline(root, path, info.get('upstream_revision'))
        finish_backup(root, path, backup, result)
        result.update(applied=True, check_after=after['findings'],
                      host_metadata_after=host_metadata.inspect(path, frontmatter(new)['description']))
    except Exception as error:
        result.update(error=str(error), restored=False, recovery_archive=str(backup))
        try:
            if metadata_phase and metadata_changes:
                for name in ('SKILL.md', *metadata_changes):
                    target = path / name
                    if not target.exists() or sha(target.read_bytes()) not in (
                            installed['files'].get(name), candidate['files'].get(name), expected_files.get(name)):
                        raise ValueError('concurrent_change_preserved:' + name)
            restored_source = extract_archive(backup, backup.parent / 'restore')
            synchronize(restored_source, path, root)
            restore_attributes(backup, path)
            result['restored'] = verify(path, root, info['expected_revision']) is not None
            inventory = load_json(Path(root) / 'inventory.json', {})
            if previous_baseline:
                inventory.setdefault('baselines', {})[key(path)] = previous_baseline
            else:
                inventory.get('baselines', {}).pop(key(path), None)
            save_json(Path(root) / 'inventory.json', inventory)
            remember(root, targeted(config, root, path))
        except Exception as restore_error:
            result['restore_error'] = str(restore_error)
        receipt(root, result)
        raise OperationError(result) from error
    clean_transaction(root, backup, result)
    if not result.get('cleanup_error'):
        result.pop('recovery_archive', None)
    return receipt(root, result)


def link_stamp(path):
    if not exists(path):
        return 'absent'
    if linked(path):
        return 'link:' + sha(os.readlink(path).encode('utf-8'))
    return None


def junction_preflight():
    available = os.name != 'nt' or shutil.which('powershell') is not None
    return {'tool': 'powershell' if os.name == 'nt' else 'os.symlink',
            'tool_available': available, 'capability': 'unconfirmed' if available else 'unavailable'}


def create_junction(root, path, target):
    if os.name != 'nt':
        path.symlink_to(target, target_is_directory=True)
        return
    executable = shutil.which('powershell')
    diagnostics = dict(reason='unknown', command=[executable or 'powershell'],
                       returncode=None, stdout='', stderr='')
    if executable is None:
        diagnostics['reason'] = 'tool_missing'
        raise JunctionError('junction_tool_missing', diagnostics)
    # readlink 返回的 Win32 前缀不能原样交给 New-Item，否则会被重复添加。
    target_text = str(target)
    if target_text.startswith('\\\\?\\UNC\\'):
        target_text = '\\\\' + target_text[8:]
    elif target_text.startswith('\\\\?\\'):
        target_text = target_text[4:]
    def quote(value):
        return "'" + str(value).replace("'", "''") + "'"
    script = work_root(root) / 'staging' / ('junction-' + uuid.uuid4().hex + '.ps1')
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text("$ErrorActionPreference = 'Stop'\n"
                      "[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)\n"
                      "try {\nNew-Item -ItemType Junction -Path " + quote(path)
                      + ' -Target ' + quote(target_text) + ' | Out-Null\n} catch {\n'
                      "$types = @(); $cause = $_.Exception\n"
                      "while ($null -ne $cause) { $types += $cause.GetType().FullName; $cause = $cause.InnerException }\n"
                      "$detail = @{category=$_.CategoryInfo.Category.ToString(); types=$types; message=$_.Exception.Message}\n"
                      "[Console]::Error.WriteLine(($detail | ConvertTo-Json -Compress))\nexit 1\n}\n",
                      encoding='utf-8-sig')
    command = [executable, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(script)]
    diagnostics['command'] = command
    try:
        completed = subprocess.run(command, capture_output=True, text=True, encoding='utf-8',
                                   errors='replace', timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        diagnostics['reason'] = ('timeout' if isinstance(error, subprocess.TimeoutExpired)
                                 else 'tool_missing' if isinstance(error, FileNotFoundError)
                                 else 'permission_denied' if isinstance(error, PermissionError) else 'unknown')
        for field in ('stdout', 'stderr'):
            value = getattr(error, field, '') or ''
            diagnostics[field] = value.decode('utf-8', errors='replace') if isinstance(value, bytes) else value
        raise JunctionError(str(error), diagnostics) from error
    diagnostics.update(returncode=completed.returncode, stdout=completed.stdout, stderr=completed.stderr)
    if completed.returncode:
        try:
            detail = json.loads(completed.stderr.strip())
        except (ValueError, TypeError):
            detail = None
        if isinstance(detail, dict):
            diagnostics['detail'] = detail
            if detail.get('category') in ('PermissionDenied', 'SecurityError'):
                diagnostics['reason'] = 'permission_denied'
            elif isinstance(detail.get('types'), list) and set(detail['types']) & {
                    'System.NotSupportedException', 'System.PlatformNotSupportedException',
                    'System.Management.Automation.PSNotSupportedException'}:
                diagnostics['reason'] = 'unsupported'
        error = subprocess.CalledProcessError(completed.returncode, command)
        raise JunctionError(str(error), diagnostics)


def remove_link(path):
    if not linked(path):
        raise ValueError('not_a_link')
    path.unlink() if path.is_symlink() else path.rmdir()


def repair(config, root, path, source, revision, source_revision, apply=False, allow_drift=False):
    source, _ = location(config, source, global_only=True, entity=True)
    path = Path(path).absolute()
    # 链接本身允许存在；其父目录必须是配置中的真实 agent 根。
    physical(path.parent)
    agents = [a for a, p in config['roots'].items() if a != 'global' and key(path.parent) == key(p)]
    if len(agents) != 1 or path.name.startswith('.'):
        raise ValueError('local_agent_child_required')
    verify(source, root, source_revision)
    meta = frontmatter((source / 'SKILL.md').read_bytes())
    rule = config.get('skills', {}).get(meta['name'], {})
    if agents[0] not in rule.get('deploy_to', []):
        raise ValueError('deployment_choice_required')
    stamp = link_stamp(path)
    old_target = os.readlink(path) if stamp and stamp.startswith('link:') else None
    if stamp is None:
        physical(path)
        original = verify(path, root, revision)
        if revision != source_revision and not allow_drift:
            raise ValueError('content_diff_requires_discussion')
    elif revision != stamp:
        raise ValueError('revision_conflict')
    result = dict(id=uuid.uuid4().hex, action='repair', path=str(path), source=str(source), applied=False,
                  preflight=junction_preflight(), active_files_touched=False)
    if not apply:
        return {**result, 'current_revision': stamp or revision}
    quarantine = work_root(root, config) / 'transactions' / result['id'] / 'entity'
    temporary = path.parent / ('.wk-govern-junction-' + result['id'])
    result.update(temporary_link=str(temporary), recovery_attempted=False, batch_action='stop')
    before_check = targeted(config, root, source)
    prepared_identity = None
    temporary_owned = False
    phase = 'prepare_link'

    def original_intact():
        if stamp is not None:
            return link_stamp(path) == stamp
        return exists(path) and not linked(path) and snapshot(path, root)['fingerprint'] == revision

    def is_prepared_link(candidate):
        if not exists(candidate) or not linked(candidate) or key(candidate) != key(source):
            return False
        info = candidate.lstat()
        return prepared_identity is None or (info.st_dev, info.st_ino) == prepared_identity

    try:
        if exists(temporary):
            raise ValueError('temporary_link_path_conflict')
        temporary_owned = True
        create_junction(root, temporary, source)
        if not is_prepared_link(temporary):
            raise ValueError('temporary_link_verification_failed')
        info = temporary.lstat()
        prepared_identity = (info.st_dev, info.st_ino)
        result['preflight']['capability'] = 'verified'
        verify(source, root, source_revision)
        if not original_intact():
            raise ValueError('revision_conflict')
        phase = 'replace_target'
        if stamp is None:
            quarantine.parent.mkdir(parents=True, exist_ok=True)
            result['quarantine'] = str(quarantine)
            result['active_files_touched'] = True
            shutil.move(str(path), str(quarantine))
        elif old_target:
            result['active_files_touched'] = True
            remove_link(path)
        phase = 'install_link'
        result['active_files_touched'] = True
        temporary.rename(path)
        phase = 'verify_link'
        if not linked(path) or key(path) != key(source):
            raise ValueError('link_verification_failed')
        verify(source, root, source_revision)
        after = targeted(config, root, source)
        verify_scan(after, before_check)
        remember(root, after)
        if stamp is None:
            phase = 'archive_quarantine'
            candidate = quarantine.parent / 'quarantine.zip'
            create_archive(quarantine, candidate, root, path)
            destination = archive_path(root, 'quarantine', path)
            replaced = destination.exists()
            commit_archive(candidate, destination)
            result.update(quarantine=str(destination), quarantine_format='zip',
                          quarantine_replaced=replaced, quarantine_revision=result['id'])
        result.update(applied=True, status='completed', phase='complete', batch_action='continue',
                      cleanup_succeeded=True, check_after=after['findings'])
    except Exception as error:
        result.update(error=str(error), status='failed', phase=phase, restored=False)
        if isinstance(error, JunctionError):
            result['diagnostics'] = error.diagnostics
        try:
            intact = original_intact()
            if not intact and result['active_files_touched'] and is_prepared_link(path):
                remove_link(path)
            if not intact and result['active_files_touched'] and stamp is None and quarantine.exists():
                result['recovery_attempted'] = True
                verify(quarantine, root, revision)
                if exists(path):
                    remaining = snapshot(path, root)
                    if any(original['files'].get(p) != h for p, h in remaining['files'].items()):
                        raise ValueError('restore_path_conflict')
                    synchronize(quarantine, path, root)
                else:
                    shutil.move(str(quarantine), str(path))
            elif not intact and result['active_files_touched'] and old_target:
                result['recovery_attempted'] = True
                if exists(path):
                    raise ValueError('restore_path_conflict')
                create_junction(root, path, Path(old_target))
            result['restored'] = original_intact()
            if result['active_files_touched'] and not result['restored']:
                raise ValueError('restore_verification_failed')
            if result['active_files_touched']:
                remember(root, targeted(config, root, source))
        except Exception as restore_error:
            result['restore_error'] = str(restore_error)
            if isinstance(restore_error, JunctionError):
                result['restore_diagnostics'] = restore_error.diagnostics
        try:
            if exists(temporary):
                if not temporary_owned or not is_prepared_link(temporary):
                    raise ValueError('temporary_link_identity_conflict')
                remove_link(temporary)
            result['cleanup_succeeded'] = True
        except Exception as cleanup_error:
            result.update(cleanup_succeeded=False, cleanup_error=str(cleanup_error))
        source_unchanged = False
        try:
            verify(source, root, source_revision)
            source_unchanged = True
        except Exception as source_error:
            result['source_verification_error'] = str(source_error)
        if (phase == 'prepare_link' and not result['active_files_touched'] and result['restored']
                and result.get('cleanup_succeeded') and source_unchanged
                and isinstance(error, JunctionError)
                and error.diagnostics['reason'] in ('tool_missing', 'permission_denied', 'unsupported')):
            result.update(status='skipped', batch_action='continue_independent',
                          next_step='该端链接修复未完成，原项已保留。检查环境限制；继续其他已授权且独立的任务，暂停依赖该修复的操作。不自动复制或提权。')
        receipt(root, result)
        raise OperationError(result) from error
    if stamp is None:
        clean_transaction(root, candidate, result)
    return receipt(root, result)


def package(root):
    import zipfile
    root = Path(root)
    data = snapshot(root, root)
    destination = root / 'dist' / 'wk-govern-skill.zip'
    destination.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in sorted(data['files']):
            if '__pycache__' not in Path(relative).parts and not relative.endswith(('.pyc', '.pyo')):
                archive.write(root / relative, 'wk-govern-skill/' + relative)
    return {'package': str(destination), 'runtime_data_included': False}
