"""显式范围的技能库治理入口；用户可见说明由 agent 按语言偏好组织。"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from library import (atomic_write, configured, index, load_json, remember, save_json, scan, setup,
                     validate_config, update_checks)
from archives import migrate_archives, work_root
from operations import (OperationError, Session, apply_update, description, package, prepare, repair,
                        seal_stage, stage_copy, stage_git, sync_description)

DEFAULT_ROOT = Path(__file__).resolve().parents[1]


def parser():
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument('--root', type=Path, default=DEFAULT_ROOT, help='govern 自身目录；测试时可用隔离目录')
    sub = result.add_subparsers(dest='command', required=True)
    init = sub.add_parser('setup')
    init.add_argument('--language', required=True)
    init.add_argument('--description-language', required=True, help='follow、original 或目标语言')
    init.add_argument('--home', type=Path)
    init.add_argument('--source', type=Path)
    init.add_argument('--agent', action='append', default=[], help='名称=绝对技能根路径')
    sub.add_parser('status')
    sub.add_parser('prepare')
    migration = sub.add_parser('migrate-archives')
    migration.add_argument('--apply', action='store_true')
    configure = sub.add_parser('configure')
    configure.add_argument('--file', type=Path, required=True, help='已审阅的完整配置 JSON')
    for name in ('scan', 'check', 'updates'):
        cmd = sub.add_parser(name)
        scope = cmd.add_mutually_exclusive_group(required=True)
        scope.add_argument('--skill', action='append')
        scope.add_argument('--ecosystem')
        scope.add_argument('--all', action='store_true')
        cmd.add_argument('--agent', action='append', default=[], help='只处理列出的已配置端')
        if name == 'updates':
            cmd.add_argument('--remote', action='store_true', help='明确执行 Git 远端只读检查')
    index_cmd = sub.add_parser('index')
    index_cmd.add_argument('--agent', action='append', default=[], help='只索引列出的已配置端')
    desc = sub.add_parser('description')
    desc.add_argument('--path', type=Path, required=True)
    desc.add_argument('--revision', required=True)
    desc.add_argument('--tree-revision', help='存在 Codex 元数据时必填：实体目录指纹')
    desc.add_argument('--text', required=True)
    desc.add_argument('--apply', action='store_true')
    sync = sub.add_parser('sync-description')
    sync.add_argument('--path', type=Path, required=True)
    sync.add_argument('--revision', required=True, help='实体目录指纹')
    sync.add_argument('--apply', action='store_true')
    for name in ('stage-git', 'stage-copy'):
        cmd = sub.add_parser(name)
        cmd.add_argument('--path', type=Path, required=True)
        cmd.add_argument('--revision', required=True)
        cmd.add_argument('--allow-local-changes', action='store_true', help='仅在本地改动处理方式已讨论确定后使用')
        if name == 'stage-copy':
            cmd.add_argument('--from', dest='source', type=Path, required=True)
            cmd.add_argument('--upstream-revision')
        else:
            cmd.add_argument('--editable', action='store_true', help='创建不含 Git 元数据的固定编辑目录')
    seal = sub.add_parser('seal-stage')
    seal.add_argument('--stage', type=Path, required=True)
    seal.add_argument('--revision', required=True, help='原候选指纹')
    apply = sub.add_parser('apply-update')
    apply.add_argument('--stage', type=Path, required=True)
    apply.add_argument('--text', help='根据新版内容审阅的目标语言简介')
    apply.add_argument('--apply', action='store_true')
    fix = sub.add_parser('repair')
    fix.add_argument('--path', type=Path, required=True)
    fix.add_argument('--source', type=Path, required=True)
    fix.add_argument('--revision', required=True)
    fix.add_argument('--source-revision', required=True)
    fix.add_argument('--allow-drift', action='store_true', help='仅在内容差异处理方式已明确后使用')
    fix.add_argument('--apply', action='store_true')
    sub.add_parser('package')
    return result


def execute(args):
    root = args.root.resolve()
    if args.command == 'status':
        config = load_json(root / 'govern.config.json')
        return dict(setup_required=config is None, config=config)
    if args.command == 'package':
        with Session(root):
            return package(root)
    if args.command == 'setup':
        roots = None
        if args.source or args.agent:
            home = args.home or Path.home()
            roots = {'global': str((args.source or home / '.agents' / 'skills').absolute())}
            for item in args.agent:
                name, value = item.split('=', 1)
                if name == 'global' or name in roots:
                    raise ValueError('duplicate_agent')
                roots[name] = str(Path(value).absolute())
        with Session(root):
            return setup(root, args.language, args.description_language, args.home, roots)
    config = configured(root)
    with Session(root):
        if args.command == 'migrate-archives':
            return migrate_archives(config, root, args.apply)
        if args.command == 'prepare':
            return prepare(root)
        if args.command == 'configure':
            new = validate_config(load_json(args.file))
            save_json(root / 'govern.config.json', new)
            return {'configured': True}
        if args.command in ('scan', 'check', 'updates'):
            data = scan(config, root, args.skill, args.all, args.ecosystem, args.agent or None)
            remember(root, data)
            if args.command == 'updates':
                result = update_checks(config, root, data, args.remote)
            elif args.command == 'check':
                kinds = {'duplicate_copy', 'possible_drift', 'same_name_review', 'broken_link', 'external_link',
                         'read_failed', 'incomplete_read', 'ecosystem_ambiguous',
                         'metadata_invalid', 'metadata_mismatch', 'metadata_needs_refinement', 'metadata_unsupported'}
                result = {**data, 'findings': [f for f in data['findings'] if f['kind'] in kinds]}
            else:
                result = data
            save_json(root / 'reports' / (args.command + '-latest.json'), result)
            return result
        if args.command == 'index':
            data = load_json(root / 'inventory.json')
            if data is None:
                raise ValueError('inventory_required')
            atomic_write(root / 'INDEX.md', index(data, config, args.agent or None).encode('utf-8'))
            return {'index': str(root / 'INDEX.md'), 'snapshot_only': True}
        if args.command == 'description':
            return description(config, root, args.path, args.revision, args.text, args.apply, args.tree_revision)
        if args.command == 'sync-description':
            return sync_description(config, root, args.path, args.revision, args.apply)
        if args.command == 'stage-git':
            return stage_git(config, root, args.path, args.revision, args.allow_local_changes, args.editable)
        if args.command == 'seal-stage':
            return seal_stage(config, root, args.stage, args.revision)
        if args.command == 'stage-copy':
            return stage_copy(config, root, args.path, args.source, args.revision,
                              args.upstream_revision, args.allow_local_changes)
        if args.command == 'apply-update':
            return apply_update(config, root, args.stage, args.text, args.apply)
        if args.command == 'repair':
            return repair(config, root, args.path, args.source, args.revision,
                          args.source_revision, args.apply, args.allow_drift)


def main():
    args = parser().parse_args()
    try:
        result = execute(args)
    except OperationError as error:
        result = {'ok': False, **error.result}
        result.setdefault('batch_action', 'stop')
    except (ValueError, OSError, RuntimeError, KeyError, subprocess.SubprocessError) as error:
        result = {'ok': False, 'error': str(error), 'batch_action': 'stop'}
        if args.command == 'prepare':
            result.update(active_files_touched=False, phase='prepare_reports',
                          next_step='检查 govern 的 reports 路径是否被占用、是否可写；保留已有内容，不自动覆盖或扩大权限。')
        if args.command in ('stage-git', 'stage-copy', 'seal-stage'):
            result.update(active_files_touched=False, evidence=str(work_root(args.root) / 'staging'),
                          next_step='停止本批；保留暂存证据。冲突时定向检查目标后重新暂存；编辑内容问题可修正固定 editable 目录后重新封存。不要修改 payload 或手工复制 .git。')
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if isinstance(result, dict) and result.get('ok') is False else 0


if __name__ == '__main__':
    sys.exit(main())
