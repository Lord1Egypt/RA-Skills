"""归档覆盖、恢复及迁移的隔离回归。"""
import json
import os
import shutil
import stat
import zipfile
from pathlib import Path
from unittest.mock import patch

from test_govern import LibraryFixture, arc, lib, ops


class ArchiveTest(LibraryFixture):
    def describe(self, target, text):
        entry = target / 'SKILL.md'
        return ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), text, True)

    def prepared(self, target):
        candidate = self.base / ('candidate-' + str(len(list(self.base.glob('candidate-*')))))
        shutil.copytree(target, candidate)
        (candidate / 'resource.txt').write_text('new')
        return Path(ops.stage_copy(self.config, self.root, target, candidate,
                                  self.fingerprint(target), 'v2', True)['stage'])

    def legacy(self, target, token, text, order, kind='backups'):
        folder = self.root / kind / token
        folder.mkdir(parents=True)
        if kind == 'backups':
            entry = folder / 'SKILL.md'
            entry.write_bytes(lib.replace_description((target / 'SKILL.md').read_bytes(), text))
            report = dict(id=token, action='description', path=str(target / 'SKILL.md'),
                          backup=str(entry), revision=lib.sha(entry.read_bytes()), applied=True)
        else:
            source = folder / target.name
            shutil.copytree(target, source)
            report = dict(id=token, action='repair', path=str(target), quarantine=str(source), applied=True)
        report['completed_at'] = f'2026-11-15T00:00:{order:02d}+00:00'
        lib.save_json(self.root / 'reports' / (token + '.json'), report)
        return folder

    def test_repeated_description_keeps_one_full_backup_and_no_discoverable_entry(self):
        target = self.make()
        (target / 'resource.txt').write_text('retained')
        first = self.describe(target, 'First summary.')
        before_second = arc.tree(target, self.root)['files']
        second = self.describe(target, 'Second summary.')
        self.assertEqual(first['backup'], second['backup'])
        self.assertTrue(second['backup_replaced'])
        data = arc.inspect_archive(Path(second['backup']))
        self.assertEqual(data['files'], before_second)
        self.assertEqual(data['archive_revision'], second['id'])
        self.assertNotEqual(data['archive_revision'], first['id'])
        self.assertEqual(len(list((self.root / 'backups').iterdir())), 1)
        self.assertEqual(list(self.root.rglob('SKILL.md')), [])
        self.assertEqual(list((arc.work_root(self.root) / 'transactions').iterdir()), [])

    def test_update_then_description_shares_one_complete_backup(self):
        target = self.make()
        stage = self.prepared(target)
        first = ops.apply_update(self.config, self.root, stage, 'Version two.', True)
        current = arc.tree(target, self.root)['files']
        second = self.describe(target, 'Shorter summary.')
        self.assertEqual(first['backup'], second['backup'])
        self.assertEqual(arc.inspect_archive(Path(second['backup']))['files'], current)
        self.assertIn('resource.txt', current)
        self.assertFalse(stage.is_relative_to(self.root))
        self.assertTrue(stage.is_relative_to(arc.work_root(self.root)))

    def test_repeated_updates_replace_one_archive_with_immediately_previous_state(self):
        target = self.make()
        first = ops.apply_update(self.config, self.root, self.prepared(target), 'First update.', True)
        before = arc.tree(target, self.root)['files']
        second = ops.apply_update(self.config, self.root, self.prepared(target), 'Second update.', True)
        self.assertEqual(first['backup'], second['backup'])
        self.assertEqual(arc.inspect_archive(Path(second['backup']))['files'], before)
        self.assertEqual(len(list((self.root / 'backups').glob('*.zip'))), 1)

    def test_update_archive_commit_failure_restores_original_baseline(self):
        target = self.make()
        ops.baseline(self.root, target, 'v1')
        baseline = lib.load_json(self.root / 'inventory.json')['baselines'][lib.key(target)]
        before = arc.tree(target, self.root)['files']
        stage = self.prepared(target)
        with patch('archives.commit_archive', side_effect=OSError('commit failed')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, 'New.', True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(arc.tree(target, self.root)['files'], before)
        self.assertEqual(lib.load_json(self.root / 'inventory.json')['baselines'][lib.key(target)], baseline)

    def test_cleanup_failure_keeps_recovery_location_and_stops_after_successful_commit(self):
        target = self.make()
        with patch('archives.remove_tree', side_effect=OSError('cleanup failed')):
            result = self.describe(target, 'Committed summary.')
        self.assertTrue(result['applied'])
        self.assertFalse(result['ok'])
        self.assertEqual(result['batch_action'], 'stop')
        self.assertTrue(Path(result['recovery_archive']).is_file())
        self.assertTrue(Path(result['backup']).is_file())

    def test_same_name_at_different_locations_has_separate_backup(self):
        first, second = self.make(), self.make(agent='codex')
        a = self.describe(first, 'Global summary.')
        b = self.describe(second, 'Local summary.')
        self.assertNotEqual(a['backup'], b['backup'])
        self.assertEqual(len(list((self.root / 'backups').glob('*.zip'))), 2)

    def test_archive_commit_failure_restores_active_and_preserves_previous_package(self):
        target = self.make()
        prior = Path(self.describe(target, 'Prior summary.')['backup'])
        original_archive, original_entry = prior.read_bytes(), (target / 'SKILL.md').read_bytes()
        with patch('archives.commit_archive', side_effect=PermissionError('commit denied')):
            with self.assertRaises(ops.OperationError) as caught:
                self.describe(target, 'Rejected summary.')
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(prior.read_bytes(), original_archive)
        self.assertEqual((target / 'SKILL.md').read_bytes(), original_entry)
        self.assertTrue(Path(caught.exception.result['recovery_archive']).is_file())

    def test_failed_update_preserves_previous_archive_and_restores_from_current_candidate(self):
        target = self.make()
        prior = Path(self.describe(target, 'Before update.')['backup'])
        old_zip, before = prior.read_bytes(), arc.tree(target, self.root)['files']
        stage = self.prepared(target)
        sync = ops.synchronize
        calls = 0
        def fail_once(source, destination, root):
            nonlocal calls
            calls += 1
            if calls == 1:
                (destination / 'partial.txt').write_text('partial')
                raise OSError('injected update failure')
            return sync(source, destination, root)
        with patch('operations.synchronize', side_effect=fail_once):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, 'New.', True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(arc.tree(target, self.root)['files'], before)
        self.assertEqual(prior.read_bytes(), old_zip)

    def test_corrupt_candidate_prevents_active_write(self):
        target = self.make()
        original = (target / 'SKILL.md').read_bytes()
        create = arc.create_archive
        def corrupt(*args, **kwargs):
            result = create(*args, **kwargs)
            Path(args[1]).write_bytes(b'corrupt')
            return result
        # 候选完成后、第一次活跃写入前必须再次验证。
        with patch('archives.create_archive', side_effect=corrupt):
            with self.assertRaises(ValueError):
                self.describe(target, 'Never written.')
        self.assertEqual((target / 'SKILL.md').read_bytes(), original)

    def test_safe_extract_retains_git_bytes_empty_directory_and_readonly_mode(self):
        target = self.make()
        (target / '.git/objects').mkdir(parents=True)
        readonly = target / '.git/objects/test'
        readonly.write_bytes(b'git metadata')
        readonly.chmod(stat.S_IREAD)
        self.addCleanup(lambda: readonly.chmod(stat.S_IWRITE) if readonly.exists() else None)
        (target / 'empty').mkdir()
        candidate = arc.candidate_backup(self.config, self.root, target, 'attributes')
        restored = arc.extract_archive(candidate, candidate.parent / 'restored')
        self.assertEqual((restored / '.git/objects/test').read_bytes(), b'git metadata')
        self.assertTrue((restored / 'empty').is_dir())
        if os.name == 'nt':
            self.assertTrue((restored / '.git/objects/test').stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        arc.remove_tree(candidate.parent, arc.work_root(self.root))

    def test_rejects_corrupt_zip_and_unsafe_path_without_extracting(self):
        candidate = self.base / 'bad.zip'
        candidate.write_bytes(b'bad')
        with self.assertRaises(ValueError):
            arc.extract_archive(candidate, self.base / 'out')
        self.assertFalse((self.base / 'out').exists())
        for relative in ('../outside', '/absolute', 'C:/escape', 'dir\\escape', 'NUL.txt', 'trailing.'):
            with zipfile.ZipFile(candidate, 'w') as archive:
                archive.writestr('manifest.json', json.dumps(dict(version=1, scope='full',
                    files={relative: lib.sha(b'bad')}, directories=[],
                    attributes={relative: {'mode': stat.S_IFREG | 0o600, 'mtime_ns': 0}})))
                archive.writestr('entity/' + relative, b'bad')
            with self.assertRaises(ValueError):
                arc.extract_archive(candidate, self.base / 'out')
            self.assertFalse((self.base / 'out').exists())

    def test_rejects_link_entry_and_hash_mismatch(self):
        target = self.make()
        candidate = arc.candidate_backup(self.config, self.root, target, 'tamper')
        with zipfile.ZipFile(candidate) as archive:
            metadata = archive.read('manifest.json')
        for mode, content in ((stat.S_IFLNK | 0o777, b'target'), (stat.S_IFREG | 0o600, b'bad')):
            with zipfile.ZipFile(candidate, 'w') as archive:
                archive.writestr('manifest.json', metadata)
                info = zipfile.ZipInfo('entity/SKILL.md')
                info.external_attr = mode << 16
                archive.writestr(info, content)
            with self.assertRaises(ValueError):
                arc.inspect_archive(candidate)

    def test_extra_attribute_path_cannot_escape_restore_target(self):
        target = self.make()
        candidate = arc.candidate_backup(self.config, self.root, target, 'unsafe-attributes')
        with zipfile.ZipFile(candidate) as archive:
            content = {name: archive.read(name) for name in archive.namelist()}
        metadata = json.loads(content['manifest.json'])
        metadata['attributes']['../escape'] = {'mode': stat.S_IFREG | 0o600, 'mtime_ns': 0}
        content['manifest.json'] = json.dumps(metadata).encode()
        with zipfile.ZipFile(candidate, 'w') as archive:
            for name, data in content.items():
                archive.writestr(name, data)
        with self.assertRaisesRegex(ValueError, 'invalid_archive_manifest'):
            arc.extract_archive(candidate, self.base / 'restore')
        self.assertFalse((self.base / 'restore').exists())

    def test_work_root_rejects_skill_root_overlap_and_separates_instances(self):
        a = arc.work_root(self.root)
        b = arc.work_root(self.root.parent / 'other-govern')
        self.assertNotEqual(a, b)
        config = {**self.config, 'roots': {'global': str(a.parent)}}
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            arc.work_root(self.root, config)

    def test_legacy_migration_preview_latest_only_and_repeat_is_noop(self):
        target = self.make()
        a = self.legacy(target, 'old-a', 'Oldest.', 1)
        b = self.legacy(target, 'old-b', 'Newest.', 2)
        expected = (b / 'SKILL.md').read_bytes()
        preview = arc.migrate_archives(self.config, self.root)
        self.assertTrue(preview['ok'])
        self.assertTrue(a.exists() and b.exists())
        result = arc.migrate_archives(self.config, self.root, True)
        self.assertTrue(result['ok'], result)
        self.assertFalse(a.exists() or b.exists())
        destination = arc.archive_path(self.root, 'backups', target)
        with zipfile.ZipFile(destination) as archive:
            self.assertEqual(archive.read('entity/SKILL.md'), expected)
        self.assertEqual(arc.inspect_archive(destination)['scope'], 'entry_only')
        self.assertEqual(arc.migrate_archives(self.config, self.root, True)['items'], [])
        self.assertTrue((self.root / 'reports/old-a.json').exists())

    def test_migration_interrupted_cleanup_can_resume_without_overwriting_archive(self):
        target = self.make()
        old = self.legacy(target, 'old', 'Previous.', 1)
        remove = arc.remove_tree
        def fail_cleanup(path, boundary):
            if path == old:
                raise PermissionError('cleanup interrupted')
            return remove(path, boundary)
        with patch('archives.remove_tree', side_effect=fail_cleanup):
            first = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(first['ok'])
        destination = arc.archive_path(self.root, 'backups', target)
        saved = destination.read_bytes()
        self.assertTrue(arc.migrate_archives(self.config, self.root, True)['ok'])
        self.assertEqual(destination.read_bytes(), saved)
        self.assertFalse(old.exists())

    def test_migration_commit_failure_keeps_original_and_can_resume(self):
        target = self.make()
        old = self.legacy(target, 'old', 'Previous.', 1)
        before = (old / 'SKILL.md').read_bytes()
        with patch('archives.commit_archive', side_effect=OSError('commit failed')):
            result = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(result['ok'])
        self.assertEqual((old / 'SKILL.md').read_bytes(), before)
        self.assertTrue(arc.migrate_archives(self.config, self.root, True)['ok'])
        self.assertFalse(old.exists())

    def test_migration_can_finish_after_entry_unlinked_but_directory_cleanup_failed(self):
        target = self.make()
        old = self.legacy(target, 'old', 'Previous.', 1)
        original = Path.rmdir
        def fail_directory(path):
            if path == old:
                raise PermissionError('directory cleanup interrupted')
            return original(path)
        with patch.object(Path, 'rmdir', fail_directory):
            first = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(first['ok'])
        self.assertTrue(old.is_dir())
        self.assertFalse((old / 'SKILL.md').exists())
        second = arc.migrate_archives(self.config, self.root, True)
        self.assertTrue(second['ok'], second)
        self.assertFalse(old.exists())

    def test_migration_preserves_full_legacy_update_backup(self):
        target = self.make()
        folder = self.root / 'backups/old-update'
        shutil.copytree(target, folder / 'entity')
        (folder / 'entity/resource.txt').write_text('historical resource')
        lib.save_json(self.root / 'reports/old-update.json', dict(action='update', path=str(target),
                      backup=str(folder / 'entity'), completed_at='2026-11-15T00:00:01+00:00'))
        result = arc.migrate_archives(self.config, self.root, True)
        self.assertTrue(result['ok'], result)
        data = arc.inspect_archive(arc.archive_path(self.root, 'backups', target))
        self.assertEqual(data['scope'], 'full')
        self.assertEqual(data['files']['resource.txt'], lib.sha(b'historical resource'))

    def test_migration_rejects_unknown_owner_ambiguous_order_and_extra_files(self):
        target = self.make()
        first = self.legacy(target, 'a', 'First.', 1)
        second = self.legacy(target, 'b', 'Second.', 1)
        result = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(result['ok'])
        self.assertTrue(first.exists() and second.exists())
        (self.root / 'reports/b.json').unlink()
        (first / 'unexpected.txt').write_text('do not delete')
        result = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(result['ok'])
        self.assertTrue((first / 'unexpected.txt').exists())
        self.assertTrue(second.exists())

    def test_old_staging_migrates_and_rewrites_only_stage_references(self):
        target = self.make()
        old = self.root / 'staging' / 'old-stage'
        (old / 'editable').mkdir(parents=True)
        shutil.copytree(target, old / 'payload')
        info = dict(target=str(target), editable_path=str(old / 'editable'), parent_stage=str(old))
        lib.save_json(old / 'manifest.json', info)
        result = arc.migrate_archives(self.config, self.root, True)
        self.assertTrue(result['ok'], result)
        destination = arc.work_root(self.root) / 'staging/old-stage'
        updated = lib.load_json(destination / 'manifest.json')
        self.assertEqual(updated['target'], str(target))
        self.assertEqual(updated['editable_path'], str(destination / 'editable'))
        self.assertFalse((self.root / 'staging').exists())

    def test_staging_cleanup_interruption_resumes_without_overwriting_destination(self):
        target = self.make()
        old = self.root / 'staging' / 'old-stage'
        shutil.copytree(target, old / 'payload')
        lib.save_json(old / 'manifest.json', {'target': str(target)})
        remove = arc.remove_tree
        def fail_once(path, boundary):
            if path == self.root / 'staging':
                (old / 'payload/SKILL.md').unlink()
                raise OSError('cleanup interrupted after partial removal')
            return remove(path, boundary)
        with patch('archives.remove_tree', side_effect=fail_once):
            first = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(first['ok'])
        destination = arc.work_root(self.root) / 'staging'
        files = arc.tree(destination, None)['files']
        second = arc.migrate_archives(self.config, self.root, True)
        self.assertTrue(second['ok'], second)
        self.assertEqual(arc.tree(destination, None)['files'], files)
        self.assertFalse((self.root / 'staging').exists())

    def test_staging_external_edits_after_interruption_are_preserved(self):
        target = self.make()
        old = self.root / 'staging' / 'old-stage'
        shutil.copytree(target, old / 'payload')
        lib.save_json(old / 'manifest.json', {'target': str(target)})
        with patch('archives.shutil.copytree', side_effect=OSError('copy interrupted')):
            first = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(first['ok'])
        destination = arc.work_root(self.root) / 'staging'
        shutil.copytree(self.root / 'staging', destination)
        edited = destination / 'old-stage/payload/SKILL.md'
        edited.write_text('external edits')
        second = arc.migrate_archives(self.config, self.root, True)
        self.assertFalse(second['ok'])
        self.assertEqual(edited.read_text(), 'external edits')
        self.assertTrue((old / 'payload/SKILL.md').exists())


class QuarantineArchiveTest(LibraryFixture):
    def test_two_agents_linking_same_source_keep_separate_quarantine_packages(self):
        source, local = self.duplicate()
        other = Path(self.roots['other']) / 'sample'
        shutil.copytree(source, other)
        self.config['skills']['sample']['deploy_to'].append('other')
        revision = self.fingerprint(source)
        first = ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.addCleanup(lambda: ops.remove_link(local))
        second = ops.repair(self.config, self.root, other, source, revision, revision, True)
        self.addCleanup(lambda: ops.remove_link(other))
        self.assertNotEqual(first['quarantine'], second['quarantine'])
        self.assertEqual(len(list((self.root / 'quarantine').glob('*.zip'))), 2)

    def test_repeated_quarantine_retains_one_zip_per_original_location(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        first = ops.repair(self.config, self.root, local, source, revision, revision, True)
        ops.remove_link(local)
        shutil.copytree(source, local)
        second = ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.addCleanup(lambda: ops.remove_link(local))
        self.assertEqual(first['quarantine'], second['quarantine'])
        self.assertTrue(second['quarantine_replaced'])
        self.assertEqual(len(list((self.root / 'quarantine').iterdir())), 1)
        self.assertEqual(list(self.root.rglob('SKILL.md')), [])

    def test_quarantine_commit_failure_restores_entity_and_keeps_previous_zip(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        first = ops.repair(self.config, self.root, local, source, revision, revision, True)
        previous = Path(first['quarantine']).read_bytes()
        ops.remove_link(local)
        shutil.copytree(source, local)
        with patch('operations.commit_archive', side_effect=OSError('commit denied')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertFalse(lib.linked(local))
        self.assertEqual(Path(first['quarantine']).read_bytes(), previous)
