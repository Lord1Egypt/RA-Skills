"""归档读写与工具工作区；不在技能发现目录中展开历史入口。"""
import json
import os
import shutil
import stat
import uuid
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath

from library import (atomic_write, exists, key, load_json, manifest,
                     physical, save_json, sha)


def work_root(root, config=None):
    config = config or load_json(Path(root) / 'govern.config.json', {})
    path = physical(Path.home() / '.agents' / 'wk-govern-data' / sha(key(root).encode()))
    for value in config.get('roots', {}).values():
        managed = Path(value).resolve()
        if path.is_relative_to(managed) or managed.is_relative_to(path):
            raise ValueError('work_directory_overlaps_skill_root')
    return path


def position_key(path):
    # 隔离完成后原位置已是 junction；不能跟随它把不同端归档合并。
    return os.path.normcase(os.path.abspath(path))


def archive_path(root, kind, target):
    return physical(Path(root) / kind / (sha(position_key(target).encode()) + '.zip'))


def tree(path, root):
    data = manifest(physical(path), root, include_git=True)
    if not data['complete']:
        raise ValueError('incomplete_tree_or_internal_links')
    return data


def remove_tree(path, boundary):
    """只删除明确边界内、已确认没有链接的工具副本。"""
    path, boundary = physical(path), physical(boundary)
    if path == boundary or not path.is_relative_to(boundary):
        raise ValueError('cleanup_outside_workspace')
    data = tree(path, None)
    for relative in data['files']:
        item = path / relative
        if os.name == 'nt' and item.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY:
            item.chmod(item.stat().st_mode | stat.S_IWRITE)
        item.unlink()
    for relative in sorted(data['directories'], key=lambda p: len(Path(p).parts), reverse=True):
        (path / relative).rmdir()
    path.rmdir()


def create_archive(source, destination, root, target, scope='full'):
    source, destination = physical(source), physical(destination)
    data = tree(source, root)
    attributes = {p: {'mode': (source / p).stat().st_mode,
                      'mtime_ns': (source / p).stat().st_mtime_ns}
                  for p in data['files']}
    metadata = dict(version=1, target=str(target), scope=scope, archive_revision=destination.parent.name,
                    files=data['files'], directories=data['directories'], attributes=attributes)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('manifest.json', json.dumps(metadata, ensure_ascii=False))
        for relative in data['directories']:
            archive.write(source / relative, 'entity/' + relative + '/')
        for relative in data['files']:
            archive.write(source / relative, 'entity/' + relative)
    inspect_archive(destination)
    after = tree(source, root)
    if after['files'] != data['files'] or set(after['directories']) != set(data['directories']):
        raise ValueError('archive_source_changed')
    return metadata


def safe_relative(value):
    if not isinstance(value, str) or not value or '\\' in value or ':' in value or '\x00' in value:
        raise ValueError('unsafe_archive_path')
    parts = PurePosixPath(value).parts
    if value.startswith('/') or any(p in ('.', '..') for p in parts) or '/'.join(parts) != value:
        raise ValueError('unsafe_archive_path')
    return value


def inspect_archive(path):
    physical(path)
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if len(set(n.lower() for n in names)) != len(names):
                raise ValueError('duplicate_archive_path')
            data = json.loads(archive.read('manifest.json'))
            if data.get('version') != 1 or data.get('scope') not in ('full', 'entry_only'):
                raise ValueError('invalid_archive_manifest')
            files = data['files']
            directories = data['directories']
            if not isinstance(files, dict) or not isinstance(directories, list) or set(
                    data['attributes']) != set(files):
                raise ValueError('invalid_archive_manifest')
            expected = {'manifest.json'}
            for relative in files:
                expected.add('entity/' + safe_relative(relative))
            for relative in directories:
                expected.add('entity/' + safe_relative(relative) + '/')
            if set(names) != expected:
                raise ValueError('archive_file_list_conflict')
            for item in archive.infolist():
                mode = item.external_attr >> 16
                if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ValueError('archive_links_not_allowed')
            for relative, fingerprint in files.items():
                attrs = data['attributes'][relative]
                if stat.S_IFMT(attrs['mode']) != stat.S_IFREG:
                    raise ValueError('archive_links_not_allowed')
                if sha(archive.read('entity/' + relative)) != fingerprint:
                    raise ValueError('archive_hash_conflict')
            # 文件不能同时被当成父目录使用；Windows 不接受尾随点、空格和设备名。
            all_paths = [*files, *directories]
            file_names = {p.lower() for p in files}
            if len({p.lower() for p in all_paths}) != len(all_paths):
                raise ValueError('duplicate_archive_path')
            for relative in all_paths:
                parts = PurePosixPath(relative).parts
                if any('/'.join(parts[:i]).lower() in file_names
                       for i in range(1, len(parts))):
                    raise ValueError('archive_path_conflict')
                if any(p.endswith(('.', ' ')) or p.split('.')[0].upper() in
                       {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)),
                        *(f'LPT{i}' for i in range(1, 10))} for p in parts):
                    raise ValueError('unsafe_archive_path')
            return data
    except (zipfile.BadZipFile, KeyError, TypeError, AttributeError, json.JSONDecodeError) as error:
        raise ValueError('invalid_archive:' + str(error)) from error


def extract_archive(archive_path, destination):
    data = inspect_archive(archive_path)
    destination = physical(destination)
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(archive_path) as archive:
        for relative in data['directories']:
            (destination / relative).mkdir(parents=True, exist_ok=True)
        for relative in data['files']:
            item = destination / relative
            item.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(item, archive.read('entity/' + relative))
            attrs = data['attributes'][relative]
            os.utime(item, ns=(attrs['mtime_ns'], attrs['mtime_ns']))
            item.chmod(attrs['mode'])
    if tree(destination, None)['files'] != data['files']:
        raise ValueError('archive_restore_verification_failed')
    return destination


def candidate_backup(config, root, target, token):
    folder = work_root(root, config) / 'transactions' / token
    candidate = folder / 'backup.zip'
    create_archive(target, candidate, root, target)
    data = inspect_archive(candidate)
    if data['files'] != tree(target, root)['files']:
        raise ValueError('archive_source_changed')
    return candidate


def restore_attributes(archive, target):
    data = inspect_archive(archive)
    for relative, attrs in data['attributes'].items():
        item = physical(Path(target) / safe_relative(relative))
        os.utime(item, ns=(attrs['mtime_ns'], attrs['mtime_ns']))
        item.chmod(attrs['mode'])


def commit_archive(candidate, destination):
    """先在正式目录形成已验证的临时 ZIP，再以原子替换提交。"""
    inspect_archive(candidate)
    destination = physical(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name('.' + destination.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        shutil.copyfile(candidate, temporary)
        inspect_archive(temporary)
        os.replace(temporary, destination)
    finally:
        if exists(temporary):
            temporary.unlink()


def finish_backup(root, target, candidate, result):
    data = inspect_archive(candidate)
    if key(data['target']) != key(target) or data['archive_revision'] != result['id']:
        raise ValueError('backup_identity_conflict')
    destination = archive_path(root, 'backups', target)
    replaced = destination.exists()
    commit_archive(candidate, destination)
    result.update(backup=str(destination), backup_format='zip', backup_scope='full',
                  backup_replaced=replaced, backup_revision=result['id'])


def clean_transaction(root, candidate, result):
    try:
        remove_tree(candidate.parent, work_root(root))
    except (ValueError, OSError) as error:
        result.update(cleanup_error=str(error), recovery_archive=str(candidate), batch_action='stop', ok=False)


def migrate_archives(config, root, apply=False):
    """每个位置仅保留最新有效历史项；先记迁移证据，再清理已核实的旧副本。"""
    root = physical(root)
    work = work_root(root, config)
    log_path = root / 'reports' / 'archive-migration.json'
    log = load_json(log_path, {'version': 1, 'items': []})
    pending, errors = [], []
    handled = set()
    # 清理可能在删除部分文件后中断；以提交前记录的清单识别剩余文件。
    for record in log['items']:
        destination = Path(record.get('archive', ''))
        if not record.get('cleanup') or not destination.is_file():
            continue
        remaining = [item for item in record['cleanup'] if exists(Path(item['path']))]
        if not remaining:
            continue
        try:
            if record['kind'] not in ('backups', 'quarantine') or destination != archive_path(
                    root, record['kind'], Path(record['target'])):
                raise ValueError('migration_archive_path_conflict')
            archived = inspect_archive(destination)
            if archived['files'] != record['files'] or archived['scope'] != record['scope']:
                raise ValueError('migration_archive_changed')
            for item in remaining:
                old = physical(Path(item['path']))
                boundary = physical(root / record['kind'])
                if old.parent != boundary:
                    raise ValueError('legacy_archive_path_conflict')
                handled.add(str(old))
                current = tree(old, None)
                if any(item['files'].get(p) != h for p, h in current['files'].items()) or (
                        set(current['directories']) - set(item['directories'])):
                    raise ValueError('legacy_archive_changed')
                pending.append({'kind': record['kind'], 'old': str(old), 'archive': str(destination),
                                'resume_cleanup': True})
                if apply:
                    remove_tree(old, boundary)
        except (ValueError, OSError) as error:
            handled.update(item['path'] for item in remaining)
            errors.append({'path': str(destination), 'error': str(error)})
    for kind, field in (('backups', 'backup'), ('quarantine', 'quarantine')):
        folder = physical(root / kind)
        if not folder.exists():
            continue
        groups = {}
        for old in folder.iterdir():
            if str(old) in handled:
                continue
            if old.suffix == '.zip' and old.is_file():
                inspect_archive(old)
                continue
            try:
                physical(old)
                report = load_json(root / 'reports' / (old.name + '.json'))
                if not report or not report.get(field) or not report.get('path'):
                    raise ValueError('legacy_archive_owner_unknown')
                source = physical(Path(report[field]))
                if source != old and not source.is_relative_to(old):
                    raise ValueError('legacy_archive_path_conflict')
                target = Path(report['path'])
                if report.get('action') == 'description':
                    target = target.parent
                    scope = 'entry_only'
                    source = source.parent
                else:
                    scope = 'full'
                if key(target.parent) not in {key(p) for p in config['roots'].values()}:
                    raise ValueError('legacy_archive_target_unmanaged')
                content = tree(source, None)
                old_content = tree(old, None)
                prefix = source.relative_to(old).as_posix()
                expected_files = content['files'] if source == old else {
                    prefix + '/' + p: h for p, h in content['files'].items()}
                if old_content['files'] != expected_files:
                    raise ValueError('legacy_archive_has_unaccounted_files')
                if scope == 'entry_only' and set(content['files']) != {'SKILL.md'}:
                    raise ValueError('legacy_entry_backup_conflict')
                if scope == 'entry_only' and sha((source / 'SKILL.md').read_bytes()) != report.get('revision'):
                    raise ValueError('legacy_archive_revision_conflict')
                rank = report.get('completed_at') or report.get('created_at')
                rank = int(datetime.fromisoformat(rank).timestamp() * 1_000_000_000) if rank else (
                    root / 'reports' / (old.name + '.json')).stat().st_mtime_ns
                groups.setdefault(position_key(target), []).append(dict(old=old, source=source, target=target,
                                                               scope=scope, rank=rank, files=content['files'],
                                                               old_files=old_content['files'],
                                                               old_directories=old_content['directories']))
            except (ValueError, OSError) as error:
                errors.append({'path': str(old), 'error': str(error)})
        for group in groups.values():
            group.sort(key=lambda item: item['rank'])
            latest = group[-1]
            destination = archive_path(root, kind, latest['target'])
            entry = dict(kind=kind, target=str(latest['target']), archive=str(destination),
                         scope=latest['scope'], selected=str(latest['old']),
                         superseded=[str(item['old']) for item in group[:-1]],
                         sources=[str(item['old']) for item in group])
            pending.append(entry)
            if len(group) > 1 and group[-2]['rank'] == latest['rank']:
                errors.append({'path': str(destination), 'error': 'legacy_archive_order_ambiguous'})
                continue
            if not apply:
                continue
            try:
                previous = next((i for i in log['items'] if i.get('archive') == str(destination)
                                 and set(entry['sources']).issubset(i['sources'])), None)
                if destination.exists():
                    if not previous or inspect_archive(destination)['files'] != previous['files']:
                        raise ValueError('migration_archive_already_exists')
                else:
                    transaction = work / 'transactions' / uuid.uuid4().hex
                    candidate = transaction / 'migration.zip'
                    create_archive(latest['source'], candidate, None, latest['target'], latest['scope'])
                if not previous:
                    log['items'].append({**entry, 'files': latest['files'],
                        'cleanup': [{'path': str(i['old']), 'files': i['old_files'],
                                     'directories': i['old_directories']} for i in group]})
                    save_json(log_path, log)
                if not destination.exists():
                    commit_archive(candidate, destination)
                    clean_transaction(root, candidate, entry)
                for item in group:
                    if tree(item['old'], None)['files'] != item['old_files']:
                        raise ValueError('legacy_archive_changed')
                    remove_tree(item['old'], folder)
                entry['migrated'] = True
            except (ValueError, OSError) as error:
                entry['error'] = str(error)
                errors.append({'path': str(destination), 'error': str(error)})
    legacy_stage = physical(root / 'staging')
    if legacy_stage.exists():
        destination = work / 'staging'
        entry = {'kind': 'staging', 'old': str(legacy_stage), 'new': str(destination)}
        pending.append(entry)
        if apply:
            try:
                original = tree(legacy_stage, None)
                previous = next((i for i in log['items'] if i.get('kind') == 'staging'
                                 and i['old'] == str(legacy_stage)), None)
                if destination.exists() and not previous:
                    raise ValueError('migration_stage_destination_exists')
                if previous and previous.get('destination_files'):
                    if tree(destination, None)['files'] != previous['destination_files'] or any(
                            previous['files'].get(p) != h for p, h in original['files'].items()) or (
                            set(original['directories']) - set(previous['directories'])):
                        raise ValueError('migration_stage_changed_during_cleanup')
                    remove_tree(legacy_stage, root)
                    entry['migrated'] = True
                    return {'applied': apply, 'items': pending, 'errors': errors, 'ok': not errors,
                            'migration_record': str(log_path),
                            'history_policy': 'previous_versions_replaced_not_restorable'}
                if not previous:
                    previous = {**entry, 'files': original['files'], 'directories': original['directories']}
                    log['items'].append(previous)
                    save_json(log_path, log)
                elif previous['files'] != original['files']:
                    raise ValueError('legacy_stage_changed')
                destination.parent.mkdir(parents=True, exist_ok=True)
                # 只允许恢复本命令记载的未完成迁移，不合并不明工作区。
                if destination.exists():
                    existing = tree(destination, None)
                    if set(existing['files']) - set(original['files']):
                        raise ValueError('migration_stage_destination_changed')
                    for relative, fingerprint in existing['files'].items():
                        if original['files'][relative] == fingerprint:
                            continue
                        if relative.count('/') == 1 and relative.endswith('/manifest.json'):
                            expected = load_json(legacy_stage / relative)
                            actual = load_json(destination / relative)
                            for field in ('editable_path', 'parent_stage'):
                                if expected.get(field):
                                    old_path = Path(expected[field])
                                    if old_path.is_relative_to(legacy_stage):
                                        expected[field] = str(destination / old_path.relative_to(legacy_stage))
                            if actual == expected:
                                continue
                        raise ValueError('migration_stage_destination_changed')
                shutil.copytree(legacy_stage, destination, copy_function=shutil.copy2, dirs_exist_ok=True)
                if tree(destination, None)['files'] != original['files']:
                    raise ValueError('migration_stage_verification_failed')
                for item in destination.iterdir():
                    if not item.is_dir() or not (item / 'manifest.json').is_file():
                        continue
                    info = load_json(item / 'manifest.json')
                    for field in ('editable_path', 'parent_stage'):
                        if info.get(field):
                            old_path = Path(info[field])
                            if old_path.is_relative_to(legacy_stage):
                                info[field] = str(destination / old_path.relative_to(legacy_stage))
                    save_json(item / 'manifest.json', info)
                previous['destination_files'] = tree(destination, None)['files']
                save_json(log_path, log)
                if tree(legacy_stage, None)['files'] != original['files']:
                    raise ValueError('legacy_stage_changed')
                remove_tree(legacy_stage, root)
                entry['migrated'] = True
            except (ValueError, OSError) as error:
                errors.append({'path': str(destination), 'error': str(error)})
    return {'applied': apply, 'items': pending, 'errors': errors,
            'ok': not errors, 'migration_record': str(log_path),
            'history_policy': 'previous_versions_replaced_not_restorable'}
