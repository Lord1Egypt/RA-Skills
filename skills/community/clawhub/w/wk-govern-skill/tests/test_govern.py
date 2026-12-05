"""全部文件操作限定在开发目录中的隔离技能库。"""
import json
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch

SCRIPTS = Path(__file__).parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import library as lib
import operations as ops
import govern as cli
import archives as arc


class LibraryFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        home = patch('pathlib.Path.home', return_value=self.base / 'home')
        home.start()
        self.addCleanup(home.stop)
        self.root = self.base / 'govern'
        self.roots = {name: str(self.base / name) for name in ('global', 'codex', 'other')}
        for path in self.roots.values():
            Path(path).mkdir()
        self.config = lib.setup(self.root, 'en', 'follow', roots=self.roots)

    def make(self, agent='global', name='sample', description='Use this when testing.', directory=None):
        folder = Path(self.roots[agent]) / (directory or name)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'SKILL.md').write_bytes(('---\nname: ' + name + '\ndescription: '
            + json.dumps(description, ensure_ascii=False) + '\n---\nBody stays intact.\n').encode('utf-8'))
        return folder

    def fingerprint(self, path):
        if path.is_file() and path.suffix == '.zip':
            files = {p: h for p, h in arc.inspect_archive(path)['files'].items()
                     if p != '.git' and not p.startswith('.git/')}
            return lib.sha(json.dumps(files, sort_keys=True, ensure_ascii=False).encode())
        return lib.manifest(path, self.root)['fingerprint']

    def scan(self, *names, all_skills=False):
        return lib.scan(self.config, self.root, names=list(names) or None, all_skills=all_skills)

    def duplicate(self):
        source = self.make()
        local = Path(self.roots['codex']) / 'sample'
        shutil.copytree(source, local)
        self.config['skills']['sample'] = {'deploy_to': ['codex']}
        return source, local


class GovernanceTest(LibraryFixture):
    def test_first_setup_requires_both_languages_and_does_not_scan(self):
        self.make()
        with patch('library.scan', side_effect=AssertionError('must not scan')):
            config = lib.setup(self.root, 'ja', 'en')
        self.assertEqual(config['communication_language'], 'ja')
        self.assertEqual(config['description_language'], 'en')
        self.assertEqual(config['roots'], self.roots)
        self.assertFalse((self.root / 'inventory.json').exists())
        with self.assertRaises(ValueError):
            lib.setup(self.root, '', 'follow')

    def test_scope_is_required_and_unrelated_content_is_never_read(self):
        self.make()
        unrelated = self.make(name='unrelated')
        original_read = Path.read_bytes
        def checked_read(path):
            if path.is_relative_to(unrelated):
                self.fail('read unrelated skill')
            return original_read(path)
        with patch.object(Path, 'read_bytes', checked_read):
            data = self.scan('sample')
        self.assertEqual([r['name'] for r in data['entries']], ['sample'])
        with self.assertRaises(ValueError):
            lib.scan(self.config, self.root)

    def test_scoped_merge_preserves_other_entries_without_rechecking(self):
        self.make()
        self.make(name='second')
        both = self.scan('sample', 'second')
        lib.remember(self.root, both)
        old_second = next(r for r in both['entries'] if r['name'] == 'second')
        current = self.scan('sample')
        self.assertEqual(len(current['entries']), 1)
        state = lib.remember(self.root, current)
        self.assertEqual(next(r for r in state['entries'] if r['name'] == 'second'), old_second)
        self.assertEqual(len(state['entries']), 2)

    def test_pollution_in_unselected_agent_is_detected(self):
        source = self.make()
        local = Path(self.roots['other']) / 'sample'
        shutil.copytree(source, local)
        findings = self.scan('sample')['findings']
        self.assertTrue(any(f['kind'] == 'duplicate_copy' and str(local) in f['paths'] for f in findings))

    def test_same_entry_different_resource_is_drift(self):
        source, local = self.duplicate()
        (source / 'resource.txt').write_text('new')
        (local / 'resource.txt').write_text('old')
        kinds = [f['kind'] for f in self.scan('sample')['findings']]
        self.assertIn('possible_drift', kinds)
        self.assertNotIn('duplicate_copy', kinds)

    def test_local_exclusive_and_confirmed_independent_names_are_not_pollution(self):
        self.make(agent='codex', name='exclusive')
        source, local = self.duplicate()
        self.config['skills']['sample']['independent_paths'] = [str(local)]
        self.assertFalse(any(f['kind'] in ('duplicate_copy', 'possible_drift')
                             for f in self.scan('sample', 'exclusive')['findings']))

    def test_prefix_groups_and_explicit_cross_prefix_members_keep_directories(self):
        first = self.make(name='example-one')
        self.make(name='example-two')
        third = self.make(name='standalone-tool')
        initial = self.scan('example-one')['entries'][0]
        self.assertEqual(initial['ecosystem'], 'prefix:example-')
        self.config['ecosystems']['family'] = {'prefixes': ['example-'], 'members': ['standalone-tool']}
        data = lib.scan(self.config, self.root, ecosystem='family')
        self.assertEqual(len(data['entries']), 3)
        self.assertTrue(all(r['ecosystem'] == 'family' for r in data['entries']))
        self.assertTrue(first.is_dir() and third.is_dir())

    def test_ambiguous_ecosystem_is_reported(self):
        self.make()
        self.config['ecosystems'] = {'a': {'members': ['sample']}, 'b': {'members': ['sample']}}
        self.assertIn('ecosystem_ambiguous', self.scan('sample')['entries'][0]['issues'])

    def test_category_is_external_and_english_is_not_an_error(self):
        path = self.make(name='example-one')
        original = (path / 'SKILL.md').read_bytes()
        self.config['skills']['example-one'] = {'category': 'engineering'}
        row = self.scan('example-one')['entries'][0]
        self.assertEqual(row['category'], 'engineering')
        self.assertEqual(row['description_language'], 'und')
        self.assertEqual(row['issues'], [])
        self.assertEqual((path / 'SKILL.md').read_bytes(), original)

    def test_alias_record_allows_targeted_lookup(self):
        path = self.make(name='sample', directory='market-sample')
        self.config['skills']['sample'] = {'aliases': ['market-sample']}
        data = self.scan('sample')
        self.assertEqual(data['entries'][0]['path'], str(path))
        self.assertNotIn('directory_alias_review', data['entries'][0]['issues'])

    def test_unknown_alias_does_not_silently_scan_all_content(self):
        self.make(name='sample', directory='unknown-name')
        data = self.scan('sample')
        self.assertEqual(data['entries'], [])
        self.assertEqual(data['not_found'], ['sample'])

    def test_description_cas_preserves_bytes_and_uses_central_backup(self):
        folder = self.make(name='example-one')
        path = folder / 'SKILL.md'
        old = b'\xef\xbb\xbf---\r\nname: example-one\r\ndescription: English # keep\r\n# category comment\r\nmetadata:\r\n  keep: true\r\n---\r\nBody\r\n'
        path.write_bytes(old)
        text = 'Read and transform documents when their structure matters. ' * 2
        result = ops.description(self.config, self.root, path, lib.sha(old), text)
        self.assertFalse(result['applied'])
        self.assertEqual(path.read_bytes(), old)
        result = ops.description(self.config, self.root, path, lib.sha(old), text, True)
        self.assertTrue(result['length_review'])
        with zipfile.ZipFile(result['backup']) as archive:
            self.assertEqual(archive.read('entity/SKILL.md'), old)
        self.assertTrue(Path(result['backup']).is_relative_to(self.root / 'backups'))
        self.assertEqual(path.read_bytes(), old.replace(b'English', json.dumps(text).encode(), 1))
        self.assertEqual([p.name for p in folder.iterdir()], ['SKILL.md'])
        with self.assertRaises(ValueError):
            ops.description(self.config, self.root, path, lib.sha(old), 'stale', True)

    def test_folded_and_japanese_description(self):
        folder = self.make()
        path = folder / 'SKILL.md'
        path.write_bytes(b'---\nname: sample\ndescription: >\n  First line\n  Second line\nmetadata:\n  keep: yes\n---\nBody\n')
        before = path.read_bytes()
        result = ops.description(self.config, self.root, path, lib.sha(before), '文書の編集に使用します。', True)
        self.assertTrue(result['applied'])
        self.assertEqual(lib.frontmatter(path.read_bytes())['metadata'], {'keep': True})
        self.assertTrue(path.read_bytes().endswith(b'---\nBody\n'))

    def test_source_metadata_and_market_are_recognized_without_installing(self):
        folder = self.make()
        entry = folder / 'SKILL.md'
        entry.write_bytes(entry.read_bytes().replace(b'---\nBody', b'metadata:\n  repository: https://example.invalid/repo\n---\nBody'))
        with patch('library.git', side_effect=AssertionError('unexpected git')):
            result = lib.update_checks(self.config, self.root, self.scan('sample'))
        self.assertEqual(result['items'][0]['source']['kind'], 'repository')
        (folder / '_meta.json').write_text('{"owner":"owner","slug":"sample"}')
        result = lib.update_checks(self.config, self.root, self.scan('sample'))
        self.assertEqual(result['items'][0]['source']['kind'], 'market')
        self.assertFalse(result['items'][0]['remote_checked'])

    def test_internal_metadata_link_is_not_read(self):
        folder = self.make()
        metadata = folder / '_meta.json'
        metadata.write_text('{"owner":"example"}')
        original_linked, original_read = lib.linked, Path.read_bytes
        def is_link(path):
            return path == metadata or original_linked(path)
        def checked_read(path):
            self.assertNotEqual(path, metadata)
            return original_read(path)
        with patch('library.linked', side_effect=is_link), patch.object(Path, 'read_bytes', checked_read):
            row = self.scan('sample')['entries'][0]
        self.assertIn('incomplete_read', row['issues'])
        self.assertEqual(row['source']['kind'], 'unknown')

    def prepared(self, description='Upstream new description.'):
        target = self.make()
        (target / 'old.txt').write_text('old resource')
        candidate = self.base / 'downloaded'
        shutil.copytree(target, candidate)
        (candidate / 'old.txt').unlink()
        (candidate / 'new.txt').write_text('new resource')
        (candidate / 'SKILL.md').write_bytes(lib.replace_description((candidate / 'SKILL.md').read_bytes(), description))
        stage = ops.stage_copy(self.config, self.root, target, candidate, self.fingerprint(target), 'release-2', True)
        return target, Path(stage['stage'])

    def test_update_stage_preview_apply_and_baseline(self):
        target, stage = self.prepared()
        old = self.fingerprint(target)
        with self.assertRaises(ValueError):
            ops.apply_update(self.config, self.root, stage)
        preview = ops.apply_update(self.config, self.root, stage, 'Updated, concise description.')
        self.assertFalse(preview['applied'])
        self.assertEqual(self.fingerprint(target), old)
        result = ops.apply_update(self.config, self.root, stage, 'Updated, concise description.', True)
        self.assertTrue(result['applied'])
        self.assertFalse((target / 'old.txt').exists())
        self.assertTrue((target / 'new.txt').is_file())
        self.assertEqual(self.fingerprint(Path(result['backup'])), old)
        state = lib.load_json(self.root / 'inventory.json')['baselines'][lib.key(target)]
        self.assertEqual(state['upstream_revision'], 'release-2')
        self.assertEqual(state['installed_fingerprint'], self.fingerprint(target))
        self.assertEqual(result['function_verification'], 'not_performed')

    def test_update_rejects_changed_target_or_tampered_stage(self):
        target, stage = self.prepared()
        (stage / 'payload/new.txt').write_text('tampered')
        with self.assertRaises(ValueError):
            ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertTrue((target / 'old.txt').exists())

    def test_unknown_baseline_requires_explicit_resolution(self):
        target, stage = self.prepared()
        info = lib.load_json(stage / 'manifest.json')
        info['allow_local_changes'] = False
        lib.save_json(stage / 'manifest.json', info)
        with self.assertRaisesRegex(ValueError, 'unknown_baseline'):
            ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertTrue((target / 'old.txt').is_file())

    def test_changed_live_target_after_staging_is_not_overwritten(self):
        target, stage = self.prepared()
        (target / 'old.txt').write_text('user edited this')
        with self.assertRaisesRegex(ValueError, 'revision_conflict'):
            ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertEqual((target / 'old.txt').read_text(), 'user edited this')

    def test_unexpected_updated_resource_triggers_rollback(self):
        target, stage = self.prepared()
        original = ops.synchronize
        calls = []
        def corrupt_once(source, destination, root):
            original(source, destination, root)
            calls.append(source)
            if len(calls) == 1:
                (destination / 'new.txt').write_text('unexpected content')
        with patch('operations.synchronize', side_effect=corrupt_once):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertTrue((target / 'old.txt').is_file())
        self.assertFalse((target / 'new.txt').exists())

    def test_failed_update_restores_current_item(self):
        target, stage = self.prepared()
        old = self.fingerprint(target)
        original = ops.synchronize
        calls = []
        def fail_once(source, destination, root):
            calls.append(source)
            if len(calls) == 1:
                (destination / 'old.txt').unlink()
                (destination / 'unexpected.txt').write_text('partial')
                raise OSError('injected write failure')
            return original(source, destination, root)
        with patch('operations.synchronize', side_effect=fail_once):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(self.fingerprint(target), old)
        self.assertEqual(len(calls), 2)

    def test_update_rejects_pollution_before_replacing_source(self):
        target, stage = self.prepared()
        local = Path(self.roots['other']) / 'sample'
        shutil.copytree(target, local)
        with self.assertRaisesRegex(ValueError, 'pollution'):
            ops.apply_update(self.config, self.root, stage, 'New', True)
        self.assertTrue((target / 'old.txt').is_file())

    def test_self_update_preserves_runtime_and_excludes_it_from_fingerprint(self):
        self.root = Path(self.roots['global']) / 'wk-govern-skill'
        self.root.mkdir()
        self.config = lib.setup(self.root, 'ja', 'follow', roots=self.roots)
        (self.root / 'SKILL.md').write_bytes(b'---\nname: wk-govern-skill\ndescription: Old\n---\nBody\n')
        (self.root / 'code.py').write_text('old')
        before = self.fingerprint(self.root)
        (self.root / 'reports').mkdir()
        (self.root / 'reports/keep.json').write_text('{"keep":true}')
        self.assertEqual(self.fingerprint(self.root), before)
        candidate = self.base / 'self-download'
        candidate.mkdir()
        (candidate / 'SKILL.md').write_bytes(b'---\nname: wk-govern-skill\ndescription: New\n---\nBody\n')
        (candidate / 'code.py').write_text('new')
        stage = ops.stage_copy(self.config, self.root, self.root, candidate, before, 'v2', True)
        result = ops.apply_update(self.config, self.root, Path(stage['stage']), '新しい説明。', True)
        self.assertTrue(result['applied'])
        self.assertEqual((self.root / 'code.py').read_text(), 'new')
        self.assertEqual(lib.configured(self.root)['communication_language'], 'ja')
        self.assertTrue((self.root / 'reports/keep.json').is_file())
        self.assertFalse(any(p.startswith('backups/') for p in arc.inspect_archive(Path(result['backup']))['files']))

    def test_package_excludes_all_personal_runtime(self):
        (self.root / 'SKILL.md').write_text('entry')
        (self.root / 'code.py').write_text('code')
        (self.root / 'INDEX.md').write_text('personal index')
        for folder in ('reports', 'backups', 'quarantine', 'staging', '.git'):
            (self.root / folder).mkdir()
            (self.root / folder / 'private.txt').write_text('private')
        archive = ops.package(self.root)
        with zipfile.ZipFile(archive['package']) as content:
            self.assertEqual(set(content.namelist()), {'wk-govern-skill/SKILL.md', 'wk-govern-skill/code.py'})

    def test_lock_and_unregistered_write_paths_are_rejected(self):
        folder = self.make()
        with ops.Session(self.root):
            with self.assertRaises(FileExistsError):
                with ops.Session(self.root):
                    pass
        self.assertFalse((self.root / '.govern.lock').exists())
        outside = self.base / 'not-managed'
        outside.mkdir()
        with self.assertRaises(ValueError):
            ops.location(self.config, outside)

    def test_cli_missing_setup_and_missing_scope_do_not_scan(self):
        command = [sys.executable, str(SCRIPTS / 'govern.py'), '--root', str(self.root)]
        status = subprocess.run(command + ['status'], capture_output=True, text=True, encoding='utf-8')
        self.assertFalse(json.loads(status.stdout)['setup_required'])
        scope = subprocess.run(command + ['scan'], capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(scope.returncode, 0)
        self.assertFalse((self.root / 'inventory.json').exists())
        empty_root = self.base / 'uninitialized'
        missing = subprocess.run([sys.executable, str(SCRIPTS / 'govern.py'), '--root', str(empty_root),
                                  'check', '--skill', 'sample'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(json.loads(missing.stdout)['error'], 'setup_required')
        self.assertFalse(empty_root.exists())


class PreparationTest(LibraryFixture):
    def test_prepare_is_idempotent_and_does_not_scan_or_change_config(self):
        original = (self.root / 'govern.config.json').read_bytes()
        with patch('library.scan', side_effect=AssertionError('must not scan')):
            first = ops.prepare(self.root)
            (Path(first['reports']) / 'keep.txt').write_bytes(b'keep')
            second = ops.prepare(self.root)
        self.assertEqual(first, second)
        self.assertEqual((self.root / 'reports/keep.txt').read_bytes(), b'keep')
        self.assertEqual((self.root / 'govern.config.json').read_bytes(), original)
        self.assertFalse((self.root / 'inventory.json').exists())

    def test_prepare_rejects_occupied_reports_without_overwriting(self):
        (self.root / 'reports').write_bytes(b'existing file')
        with self.assertRaises(FileExistsError):
            ops.prepare(self.root)
        self.assertEqual((self.root / 'reports').read_bytes(), b'existing file')

    def test_prepare_reports_existing_but_not_writable(self):
        reports = self.root / 'reports'
        reports.mkdir()
        (reports / 'keep.txt').write_bytes(b'keep')
        with patch('operations.tempfile.TemporaryFile', side_effect=PermissionError('reports not writable')):
            with self.assertRaisesRegex(PermissionError, 'reports not writable'):
                ops.prepare(self.root)
        self.assertEqual((reports / 'keep.txt').read_bytes(), b'keep')

    def test_prepare_rejects_linked_reports(self):
        other = self.base / 'outside-reports'
        other.mkdir()
        ops.create_junction(self.root, self.root / 'reports', other)
        self.addCleanup(lambda: ops.remove_link(self.root / 'reports'))
        with self.assertRaisesRegex(ValueError, 'linked_write_path'):
            ops.prepare(self.root)
        self.assertFalse(list(other.iterdir()))

    def test_prepare_cli_requires_config_and_returns_reports(self):
        empty = self.base / 'no-setup'
        for root, expected in ((empty, 1), (self.root, 0)):
            output = io.StringIO()
            with patch('sys.argv', ['govern.py', '--root', str(root), 'prepare']), redirect_stdout(output):
                self.assertEqual(cli.main(), expected)
            result = json.loads(output.getvalue())
            if expected:
                self.assertEqual(result['error'], 'setup_required')
                self.assertFalse(empty.exists())
            else:
                self.assertTrue(result['prepared'])
                self.assertTrue(Path(result['reports']).is_dir())


@unittest.skipUnless(os.name == 'nt', 'Windows PowerShell 诊断')
class JunctionDiagnosticsTest(LibraryFixture):
    def test_missing_tool_is_identified_without_launch(self):
        with patch('operations.shutil.which', return_value=None), patch('operations.subprocess.run') as launch:
            with self.assertRaises(ops.JunctionError) as caught:
                ops.create_junction(self.root, self.base / 'link', self.base)
        launch.assert_not_called()
        self.assertEqual(caught.exception.diagnostics['reason'], 'tool_missing')

    def test_structured_errors_keep_utf8_output_and_do_not_guess_from_text(self):
        cases = [({'category': 'PermissionDenied', 'message': '拒绝访问', 'types': []}, 'permission_denied'),
                 ({'category': 'NotImplemented', 'types': ['System.NotSupportedException']}, 'unsupported'),
                 ({'category': 'WriteError', 'message': '拒绝访问', 'types': ['System.IO.IOException']}, 'unknown')]
        for detail, reason in cases:
            with self.subTest(reason=reason):
                stderr = json.dumps(detail, ensure_ascii=False)
                returned = subprocess.CompletedProcess(['powershell'], 1, '实际输出', stderr)
                with patch('operations.shutil.which', return_value='powershell.exe'), patch('operations.subprocess.run', return_value=returned):
                    with self.assertRaises(ops.JunctionError) as caught:
                        ops.create_junction(self.root, self.base / 'link', self.base)
                diagnostic = caught.exception.diagnostics
                self.assertEqual(diagnostic['reason'], reason)
                self.assertEqual(diagnostic['returncode'], 1)
                self.assertEqual(diagnostic['stdout'], '实际输出')
                self.assertEqual(diagnostic['stderr'], stderr)

    def test_timeout_preserves_partial_output(self):
        error = subprocess.TimeoutExpired(['powershell'], 30, output='中途输出'.encode(), stderr=b'failure')
        with patch('operations.shutil.which', return_value='powershell.exe'), patch('operations.subprocess.run', side_effect=error):
            with self.assertRaises(ops.JunctionError) as caught:
                ops.create_junction(self.root, self.base / 'link', self.base)
        self.assertEqual(caught.exception.diagnostics['reason'], 'timeout')
        self.assertEqual(caught.exception.diagnostics['stdout'], '中途输出')


class JunctionTest(LibraryFixture):
    def assert_no_temporary_links(self, local):
        self.assertFalse(list(local.parent.glob('.wk-govern-junction-*')))

    def test_preview_does_not_create_links(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        with patch('operations.create_junction', side_effect=AssertionError('preview must not create')):
            result = ops.repair(self.config, self.root, local, source, revision, revision)
        self.assertFalse(result['applied'])
        self.assertEqual(result['preflight']['capability'], 'unconfirmed')
        self.assert_no_temporary_links(local)
        self.assertFalse(lib.linked(local))

    def test_repair_into_absent_target_uses_prepared_link(self):
        source = self.make()
        self.config['skills']['sample'] = {'deploy_to': ['codex']}
        local = Path(self.roots['codex']) / 'sample'
        result = ops.repair(self.config, self.root, local, source, 'absent', self.fingerprint(source), True)
        self.addCleanup(lambda: ops.remove_link(local))
        self.assertTrue(result['applied'])
        self.assertEqual(lib.key(local), lib.key(source))
        self.assert_no_temporary_links(local)

    def test_post_install_verification_failure_restores_entity(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        with patch('operations.verify_scan', side_effect=ValueError('post-install failure')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertFalse(lib.linked(local))
        self.assertEqual(self.fingerprint(source), revision)
        self.assertEqual(self.fingerprint(local), revision)
        self.assert_no_temporary_links(local)

    def test_known_environment_failure_skips_without_touching_original(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        error = ops.JunctionError('tool unavailable', {'reason': 'tool_missing', 'stderr': 'details'})
        with patch('operations.create_junction', side_effect=error), patch('operations.shutil.move', side_effect=AssertionError('must not move')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        result = caught.exception.result
        self.assertEqual(result['status'], 'skipped')
        self.assertEqual(result['batch_action'], 'continue_independent')
        self.assertFalse(result['active_files_touched'])
        self.assertFalse(result['recovery_attempted'])
        self.assertEqual(self.fingerprint(local), revision)
        self.assertNotIn('quarantine', result)
        self.assert_no_temporary_links(local)
        self.assertTrue(any(f['kind'] == 'duplicate_copy' for f in self.scan('sample')['findings']))

    def test_partial_link_creation_is_cleaned_before_environment_skip(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        create = ops.create_junction
        def partial(root, path, target):
            create(root, path, target)
            raise ops.JunctionError('environment limit', {'reason': 'permission_denied'})
        with patch('operations.create_junction', side_effect=partial):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.assertEqual(caught.exception.result['status'], 'skipped')
        self.assertTrue(caught.exception.result['cleanup_succeeded'])
        self.assertEqual(self.fingerprint(source), revision)
        self.assertEqual(self.fingerprint(local), revision)
        self.assert_no_temporary_links(local)

    def test_unknown_failure_stops_even_when_original_is_intact(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        for reason in ('unknown', 'timeout'):
            with self.subTest(reason=reason), patch('operations.create_junction', side_effect=ops.JunctionError('failed', {'reason': reason})):
                with self.assertRaises(ops.OperationError) as caught:
                    ops.repair(self.config, self.root, local, source, revision, revision, True)
            self.assertEqual(caught.exception.result['status'], 'failed')
            self.assertEqual(caught.exception.result['batch_action'], 'stop')
            self.assertEqual(self.fingerprint(local), revision)

    def test_install_failure_restores_entity_and_cleans_temporary_link(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        with patch('pathlib.Path.rename', side_effect=PermissionError('install denied')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertTrue(caught.exception.result['recovery_attempted'])
        self.assertEqual(caught.exception.result['batch_action'], 'stop')
        self.assertEqual(self.fingerprint(local), revision)
        self.assert_no_temporary_links(local)

    def test_install_failure_restores_old_link(self):
        source = self.make()
        old = self.make(name='old-source')
        local = Path(self.roots['codex']) / 'sample'
        ops.create_junction(self.root, local, old)
        previous_target = os.readlink(local)
        self.addCleanup(lambda: ops.remove_link(local) if lib.exists(local) and lib.linked(local) else None)
        self.config['skills']['sample'] = {'deploy_to': ['codex']}
        with patch('pathlib.Path.rename', side_effect=PermissionError('install denied')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, ops.link_stamp(local), self.fingerprint(source), True)
        self.assertTrue(caught.exception.result['restored'], {**caught.exception.result,
                        'previous_target': previous_target, 'current_target': os.readlink(local)})
        self.assertEqual(lib.key(local), lib.key(old))
        self.assert_no_temporary_links(local)

    def test_restore_failure_is_reported_and_backup_preserved(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        move = shutil.move
        count = 0
        def fail_restore(*args):
            nonlocal count
            count += 1
            if count == 2:
                raise PermissionError('restore denied')
            return move(*args)
        with patch('pathlib.Path.rename', side_effect=PermissionError('install denied')), patch('operations.shutil.move', side_effect=fail_restore):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        result = caught.exception.result
        self.assertFalse(result['restored'])
        self.assertEqual(result['restore_error'], 'restore denied')
        self.assertEqual(result['batch_action'], 'stop')
        self.assertEqual(self.fingerprint(Path(result['quarantine'])), revision)
        self.assert_no_temporary_links(local)

    def test_cleanup_failure_prevents_skip(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        create = ops.create_junction
        def partial(root, path, target):
            create(root, path, target)
            raise ops.JunctionError('not supported', {'reason': 'unsupported'})
        with patch('operations.create_junction', side_effect=partial), patch('operations.remove_link', side_effect=PermissionError('cleanup denied')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        result = caught.exception.result
        self.addCleanup(lambda: ops.remove_link(Path(result['temporary_link'])))
        self.assertFalse(result['cleanup_succeeded'])
        self.assertEqual(result['batch_action'], 'stop')
        self.assertEqual(self.fingerprint(local), revision)
        self.assertEqual(self.fingerprint(source), revision)

    def test_conflicting_temporary_directory_is_never_deleted(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        def leave_directory(root, path, target):
            path.mkdir()
            (path / 'evidence.txt').write_text('keep')
            raise ops.JunctionError('failed', {'reason': 'unsupported'})
        with patch('operations.create_junction', side_effect=leave_directory):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        result = caught.exception.result
        self.assertEqual((Path(result['temporary_link']) / 'evidence.txt').read_text(), 'keep')
        self.assertEqual(result['cleanup_error'], 'temporary_link_identity_conflict')
        self.assertEqual(result['batch_action'], 'stop')

    def test_target_change_during_preparation_is_not_overwritten(self):
        source, local = self.duplicate()
        revision = self.fingerprint(source)
        create = ops.create_junction
        def edit_target(root, path, target):
            create(root, path, target)
            (local / 'new.txt').write_bytes(b'user change')
        with patch('operations.create_junction', side_effect=edit_target):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, revision, revision, True)
        result = caught.exception.result
        self.assertFalse(result['active_files_touched'])
        self.assertEqual(result['error'], 'revision_conflict')
        self.assertEqual((local / 'new.txt').read_bytes(), b'user change')
        self.assert_no_temporary_links(local)

    def test_cli_environment_skip_keeps_nonzero_exit_and_continue_hint(self):
        source, local = self.duplicate()
        lib.save_json(self.root / 'govern.config.json', self.config)
        revision = self.fingerprint(source)
        args = ['govern.py', '--root', str(self.root), 'repair', '--path', str(local), '--source', str(source),
                '--revision', revision, '--source-revision', revision, '--apply']
        output = io.StringIO()
        with patch('sys.argv', args), redirect_stdout(output), patch('operations.create_junction', side_effect=ops.JunctionError('missing', {'reason': 'tool_missing'})):
            self.assertEqual(cli.main(), 1)
        result = json.loads(output.getvalue())
        self.assertFalse(result['ok'])
        self.assertEqual(result['status'], 'skipped')
        self.assertEqual(result['batch_action'], 'continue_independent')

    def test_junction_and_broken_link_and_no_follow(self):
        source = self.make()
        link = Path(self.roots['codex']) / 'sample'
        ops.create_junction(self.root, link, source)
        self.addCleanup(lambda: ops.remove_link(link) if lib.exists(link) and lib.linked(link) else None)
        data = self.scan('sample')
        self.assertFalse(any(f['kind'] in ('duplicate_copy', 'possible_drift') for f in data['findings']))
        lib.remember(self.root, data)
        self.assertEqual(lib.index(lib.load_json(self.root / 'inventory.json'), self.config).count('| sample |'), 1)
        with self.assertRaises(ValueError):
            ops.description(self.config, self.root, link / 'SKILL.md', lib.sha((source / 'SKILL.md').read_bytes()), 'New', True)
        ops.remove_link(link)
        missing = self.base / 'missing'
        missing.mkdir()
        ops.create_junction(self.root, link, missing)
        missing.rmdir()
        self.assertIn('broken_link', self.scan('sample')['entries'][1]['issues'])

    def test_repair_moves_duplicate_and_preserves_source(self):
        source, local = self.duplicate()
        fingerprint = self.fingerprint(source)
        result = ops.repair(self.config, self.root, local, source, fingerprint, fingerprint, True)
        self.addCleanup(lambda: ops.remove_link(local) if lib.exists(local) and lib.linked(local) else None)
        self.assertTrue(result['applied'])
        self.assertTrue(lib.linked(local))
        self.assertEqual(lib.key(local), lib.key(source))
        self.assertEqual(self.fingerprint(Path(result['quarantine'])), fingerprint)
        self.assertTrue((source / 'SKILL.md').is_file())

    def test_failed_junction_creation_restores_duplicate(self):
        source, local = self.duplicate()
        fingerprint = self.fingerprint(source)
        with patch('operations.create_junction', side_effect=OSError('cannot create')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, fingerprint, fingerprint, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertFalse(lib.linked(local))
        self.assertEqual(self.fingerprint(local), fingerprint)

    def test_partial_cross_volume_move_failure_restores_remaining_files(self):
        source, local = self.duplicate()
        (source / 'asset.txt').write_text('asset')
        (local / 'asset.txt').write_text('asset')
        fingerprint = self.fingerprint(source)
        def fail_move(source_path, destination_path):
            shutil.copytree(source_path, destination_path)
            (Path(source_path) / 'asset.txt').unlink()
            raise OSError('injected deletion failure after copy')
        with patch('operations.shutil.move', side_effect=fail_move):
            with self.assertRaises(ops.OperationError) as caught:
                ops.repair(self.config, self.root, local, source, fingerprint, fingerprint, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(self.fingerprint(local), fingerprint)
        self.assertTrue(Path(caught.exception.result['quarantine']).is_dir())


class GitUpdateTest(LibraryFixture):
    @unittest.skipUnless(os.name == 'nt', 'Windows 只读属性回归')
    def test_readonly_git_objects_update_and_restore(self):
        _, target, staged, edit = self.editable_stage()
        (edit / 'tool.py').write_text((edit / 'tool.py').read_text().replace('= 1', '= 7'))
        sealed = ops.seal_stage(self.config, self.root, Path(staged['stage']), staged['candidate_revision'])
        objects = [p for p in (target / '.git/objects').rglob('*') if p.is_file()]
        for path in objects:
            path.chmod(stat.S_IREAD)
        before = ops.snapshot(target, self.root, True)['fingerprint']
        synchronize = ops.synchronize
        count = 0
        def fail_after_replacement(*args, **kwargs):
            nonlocal count
            count += 1
            synchronize(*args, **kwargs)
            if count == 1:
                for path in (target / '.git/objects').rglob('*'):
                    if path.is_file():
                        path.chmod(stat.S_IREAD)
                raise OSError('post-replacement failure')
        with patch('operations.synchronize', side_effect=fail_after_replacement):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, Path(sealed['stage']), 'Process and audit tables.', True)
        self.assertEqual(caught.exception.result['error'], 'post-replacement failure')
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(ops.snapshot(target, self.root, True)['fingerprint'], before)
        self.assertTrue(all(p.stat().st_file_attributes & 1 for p in objects))
        result = ops.apply_update(self.config, self.root, Path(sealed['stage']), 'Process and audit tables.', True)
        self.assertTrue(result['applied'])
        self.assertTrue(all(p.stat().st_file_attributes & 1 for p in objects))
        self.assertIn('VERSION = 2', (target / 'tool.py').read_text())
        self.assertIn('LOCAL_MULTIPLIER = 7', (target / 'tool.py').read_text())

    @unittest.skipUnless(os.name == 'nt', 'Windows 只读属性回归')
    def test_synchronize_changed_and_obsolete_readonly_git_files(self):
        source, target = self.base / 'incoming', self.base / 'installed'
        for folder in (source, target):
            (folder / '.git/objects').mkdir(parents=True)
        (source / '.git/config').write_bytes(b'new config')
        (target / '.git/config').write_bytes(b'old config')
        (target / '.git/objects/obsolete').write_bytes(b'obsolete object')
        for path in (target / '.git/config', target / '.git/objects/obsolete'):
            path.chmod(stat.S_IREAD)
        ops.synchronize(source, target, self.root)
        self.assertEqual((target / '.git/config').read_bytes(), b'new config')
        self.assertTrue((target / '.git/config').stat().st_file_attributes & 1)
        self.assertFalse((target / '.git/objects/obsolete').exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows 只读属性回归')
    def test_failed_git_file_write_restores_readonly_attribute(self):
        source, target = self.base / 'incoming', self.base / 'installed'
        for folder, data in ((source, b'new'), (target, b'old')):
            (folder / '.git').mkdir(parents=True)
            (folder / '.git/config').write_bytes(data)
        dest = target / '.git/config'
        dest.chmod(stat.S_IREAD)
        with patch('operations.atomic_write', side_effect=PermissionError('write denied')):
            with self.assertRaisesRegex(PermissionError, 'write denied'):
                ops.synchronize(source, target, self.root)
        self.assertEqual(dest.read_bytes(), b'old')
        self.assertTrue(dest.stat().st_file_attributes & 1)

    @unittest.skipUnless(os.name == 'nt', 'Windows 只读属性回归')
    def test_readonly_skill_file_is_not_forced_writable(self):
        source, target = self.base / 'incoming', self.base / 'installed'
        source.mkdir(); target.mkdir()
        (source / 'tool.py').write_bytes(b'new')
        dest = target / 'tool.py'
        dest.write_bytes(b'old')
        dest.chmod(stat.S_IREAD)
        with self.assertRaises(PermissionError):
            ops.synchronize(source, target, self.root)
        self.assertEqual(dest.read_bytes(), b'old')
        self.assertTrue(dest.stat().st_file_attributes & 1)

    def editable_stage(self):
        upstream, target = self.repository()
        (target / 'tool.py').write_text('VERSION = 1\nFEATURES = ["basic"]\nLOCAL_MULTIPLIER = 7\n')
        (target / 'SKILL.md').write_bytes((target / 'SKILL.md').read_bytes() + b'User paragraph\n')
        (upstream / 'tool.py').write_text('VERSION = 2\nFEATURES = ["basic", "audit"]\nLOCAL_MULTIPLIER = 1\n')
        self.run_git(upstream, 'add', '.')
        self.run_git(upstream, 'commit', '-m', 'audit')
        staged = ops.stage_git(self.config, self.root, target, self.fingerprint(target), True, True)
        return upstream, target, staged, Path(staged['editable_path'])

    def test_editable_merge_seal_and_apply_preserves_g2_and_repository(self):
        upstream, target, staged, edit = self.editable_stage()
        payload = Path(staged['stage']) / 'payload'
        old_repo = ops.snapshot(payload, self.root, include_git=True)['fingerprint']
        upstream_repo = ops.snapshot(upstream, self.root, include_git=True)['fingerprint']
        old_active = self.fingerprint(target)
        self.assertFalse((edit / '.git').exists())
        (edit / 'tool.py').write_text((edit / 'tool.py').read_text().replace('= 1', '= 7'))
        (edit / 'SKILL.md').write_bytes((target / 'SKILL.md').read_bytes())
        sealed = ops.seal_stage(self.config, self.root, Path(staged['stage']), staged['candidate_revision'])
        self.assertNotEqual(sealed['stage'], staged['stage'])
        self.assertEqual(sealed['parent_stage'], staged['stage'])
        self.assertEqual(sealed['parent_candidate_revision'], staged['candidate_revision'])
        self.assertEqual(ops.snapshot(payload, self.root, include_git=True)['fingerprint'], old_repo)
        self.assertEqual(self.fingerprint(target), old_active)
        new_payload = Path(sealed['stage']) / 'payload'
        self.assertEqual(ops.snapshot(payload / '.git', self.root, True)['fingerprint'],
                         ops.snapshot(new_payload / '.git', self.root, True)['fingerprint'])
        self.assertFalse(ops.apply_update(self.config, self.root, Path(sealed['stage']), 'Process tables and audit records.')['applied'])
        result = ops.apply_update(self.config, self.root, Path(sealed['stage']), 'Process tables and audit records.', True)
        self.assertTrue(result['applied'])
        namespace = {}
        exec((target / 'tool.py').read_text(), namespace)
        self.assertEqual((namespace['VERSION'], namespace['LOCAL_MULTIPLIER']), (2, 7))
        self.assertIn('audit', namespace['FEATURES'])
        self.assertIn(b'User paragraph', (target / 'SKILL.md').read_bytes())
        self.assertEqual(lib.frontmatter((target / 'SKILL.md').read_bytes())['description'], 'Process tables and audit records.')
        self.assertEqual(self.fingerprint(Path(result['backup'])), old_active)
        self.assertEqual(self.run_git(target, 'rev-parse', 'HEAD'), staged['candidate_git_head'])
        self.assertEqual(ops.snapshot(upstream, self.root, True)['fingerprint'], upstream_repo)

    def test_seal_noop_reuses_original_without_copy(self):
        _, _, staged, _ = self.editable_stage()
        with patch('operations.copy_tree', side_effect=AssertionError('unnecessary copy')):
            sealed = ops.seal_stage(self.config, self.root, Path(staged['stage']), staged['candidate_revision'])
        self.assertTrue(sealed['reused'])
        self.assertEqual(sealed['stage'], staged['stage'])

    def test_seal_rejects_active_candidate_and_git_drift(self):
        _, target, staged, edit = self.editable_stage()
        stage = Path(staged['stage'])
        for changed, error in ((target / 'tool.py', 'revision_conflict'),
                               (stage / 'payload/tool.py', 'revision_conflict'),
                               (target / '.git/HEAD', 'git_revision_conflict'),
                               (stage / 'payload/.git/HEAD', 'candidate_git_revision_conflict'),
                               (stage / 'payload/.git/config', 'candidate_repository_conflict')):
            with self.subTest(path=str(changed)):
                old = changed.read_bytes()
                changed.write_bytes(b'drift\n')
                try:
                    with self.assertRaisesRegex(ValueError, error):
                        ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
                finally:
                    changed.write_bytes(old)
        with self.assertRaisesRegex(ValueError, 'revision_conflict'):
            ops.seal_stage(self.config, self.root, stage, 'wrong')

    def test_seal_rejects_bad_edit_content_and_fixed_path(self):
        _, target, staged, edit = self.editable_stage()
        stage = Path(staged['stage'])
        active = self.fingerprint(target)
        entry = edit / 'SKILL.md'
        old = entry.read_bytes()
        entry.unlink()
        with self.assertRaisesRegex(ValueError, 'candidate_entry_required'):
            ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        entry.write_bytes(old.replace(b'name: sample', b'name: renamed'))
        with self.assertRaisesRegex(ValueError, 'upstream_name_change'):
            ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        entry.write_bytes(old)
        (edit / '.git').mkdir()
        with self.assertRaisesRegex(ValueError, 'editable_contains_git_metadata'):
            ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        (edit / '.git').rmdir()
        info = lib.load_json(stage / 'manifest.json')
        info['editable_path'] = str(target)
        lib.save_json(stage / 'manifest.json', info)
        with self.assertRaisesRegex(ValueError, 'fixed_editable_directory_required'):
            ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        self.assertEqual(self.fingerprint(target), active)

    def test_seal_rejects_internal_link(self):
        _, target, staged, edit = self.editable_stage()
        ops.create_junction(self.root, edit / 'internal', target)
        with self.assertRaisesRegex(ValueError, 'incomplete_tree_or_internal_links'):
            ops.seal_stage(self.config, self.root, Path(staged['stage']), staged['candidate_revision'])

    def test_seal_rejects_self_update_runtime(self):
        _, target, staged, edit = self.editable_stage()
        # 将工具根迁入同一受管实体，模拟真实自更新；不修改任何实库。
        old_root = self.root
        shutil.copytree(old_root, target, dirs_exist_ok=True)
        self.root = target
        stage = arc.work_root(self.root, self.config) / 'staging' / Path(staged['stage']).name
        shutil.copytree(Path(staged['stage']), stage)
        info = lib.load_json(stage / 'manifest.json')
        info['editable_path'] = str(stage / 'editable')
        lib.save_json(stage / 'manifest.json', info)
        (stage / 'editable/inventory.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'self_update_payload_contains_runtime_data'):
            ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])

    def test_sealed_tampering_and_failed_seal_cannot_be_applied(self):
        _, target, staged, edit = self.editable_stage()
        (edit / 'tool.py').write_text('merged')
        stage = Path(staged['stage'])
        with patch('operations.synchronize', side_effect=OSError('seal copy failed')):
            with self.assertRaisesRegex(OSError, 'seal copy failed'):
                ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        partials = [p for p in stage.parent.iterdir() if p.name != stage.name and not p.name.startswith('acquire-')]
        self.assertTrue(partials)
        for partial in partials:
            with self.assertRaisesRegex(ValueError, 'stage_manifest_required'):
                ops.apply_update(self.config, self.root, partial, 'New capability.', True)
        sealed = ops.seal_stage(self.config, self.root, stage, staged['candidate_revision'])
        metadata = Path(sealed['stage']) / 'payload/.git/config'
        original = metadata.read_bytes()
        metadata.write_bytes(original + b'\n# tampered\n')
        with self.assertRaisesRegex(ValueError, 'candidate_repository_conflict'):
            ops.apply_update(self.config, self.root, Path(sealed['stage']), 'New capability.', True)
        metadata.write_bytes(original)
        (Path(sealed['stage']) / 'payload/tool.py').write_text('tampered')
        with self.assertRaisesRegex(ValueError, 'revision_conflict'):
            ops.apply_update(self.config, self.root, Path(sealed['stage']), 'New capability.', True)

    def test_sealed_update_failure_restores_current_item(self):
        _, target, staged, edit = self.editable_stage()
        (edit / 'tool.py').write_text('merged')
        before = ops.snapshot(target, self.root, True)['fingerprint']
        sealed = ops.seal_stage(self.config, self.root, Path(staged['stage']), staged['candidate_revision'])
        synchronize = ops.synchronize
        count = 0
        def fail_once(*args, **kwargs):
            nonlocal count
            count += 1
            synchronize(*args, **kwargs)
            if count == 1:
                raise OSError('replacement failed')
        with patch('operations.synchronize', side_effect=fail_once):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, Path(sealed['stage']), 'New capability.', True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(ops.snapshot(target, self.root, True)['fingerprint'], before)

    def run_git(self, folder, *args):
        result = lib.git(folder, '-c', 'user.name=Govern Test', '-c', 'user.email=govern@example.invalid', *args)
        self.assertEqual(result['exit_code'], 0, result)
        return result['stdout']

    def repository(self):
        upstream = self.base / 'upstream'
        upstream.mkdir()
        (upstream / 'SKILL.md').write_bytes(b'---\nname: sample\ndescription: Original description\n---\nOriginal body\n')
        (upstream / 'tool.py').write_text('version = 1')
        self.run_git(upstream, 'init', '-b', 'main')
        self.run_git(upstream, 'add', '.')
        self.run_git(upstream, 'commit', '-m', 'initial')
        target = Path(self.roots['global']) / 'sample'
        self.run_git(self.base, 'clone', '--no-hardlinks', str(upstream), str(target))
        return upstream, target

    def test_local_git_remote_check_staging_update_and_managed_description(self):
        upstream, target = self.repository()
        entry = target / 'SKILL.md'
        ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), 'Managed concise summary.', True)
        original_fingerprint = self.fingerprint(target)
        data = self.scan('sample')
        checks = lib.update_checks(self.config, self.root, data)
        self.assertEqual(checks['items'][0]['decision'], 'ready_for_staging')
        self.assertFalse(checks['items'][0]['remote_checked'])
        (upstream / 'tool.py').write_text('version = 2')
        (upstream / 'SKILL.md').write_bytes(b'---\nname: sample\ndescription: New upstream capability\n---\nNew body\n')
        self.run_git(upstream, 'add', '.')
        self.run_git(upstream, 'commit', '-m', 'new capability')
        latest = self.run_git(upstream, 'rev-parse', 'HEAD')
        checks = lib.update_checks(self.config, self.root, self.scan('sample'), remote=True)
        self.assertTrue(checks['items'][0]['update_available'])
        self.assertEqual(checks['items'][0]['remote_revision'], latest)
        staged = ops.stage_git(self.config, self.root, target, original_fingerprint)
        staged_entry = (Path(staged['stage']) / 'payload/SKILL.md').read_bytes()
        self.assertEqual(self.fingerprint(target), original_fingerprint)
        result = ops.apply_update(self.config, self.root, Path(staged['stage']), 'New capability, concise summary.', True)
        self.assertTrue(result['applied'])
        self.assertEqual((target / 'tool.py').read_text(), 'version = 2')
        self.assertEqual(entry.read_bytes()[lib.FRONT.match(entry.read_bytes()).end():],
                         staged_entry[lib.FRONT.match(staged_entry).end():])
        self.assertEqual(self.run_git(target, 'rev-parse', 'HEAD'), latest)
        checks = lib.update_checks(self.config, self.root, self.scan('sample'))
        self.assertEqual(checks['items'][0]['decision'], 'ready_for_staging')
        (target / 'tool.py').write_text('user customization')
        checks = lib.update_checks(self.config, self.root, self.scan('sample'))
        self.assertEqual(checks['items'][0]['decision'], 'local_changes_review')
        with self.assertRaisesRegex(ValueError, 'local_changes_review'):
            ops.stage_git(self.config, self.root, target, self.fingerprint(target))

    def test_unpushed_commits_require_discussion(self):
        _, target = self.repository()
        (target / 'tool.py').write_text('user committed change')
        self.run_git(target, 'add', '.')
        self.run_git(target, 'commit', '-m', 'local customization')
        checks = lib.update_checks(self.config, self.root, self.scan('sample'))
        self.assertEqual(checks['items'][0]['local_commits'], 1)
        self.assertEqual(checks['items'][0]['decision'], 'local_changes_review')

    def test_no_remote_command_during_scan_or_description_only_task(self):
        _, target = self.repository()
        original = lib.git
        called = []
        def observe(path, *args):
            called.append(args)
            self.assertNotIn('ls-remote', args)
            self.assertNotIn('fetch', args)
            return original(path, *args)
        with patch('library.git', side_effect=observe), patch('operations.git', side_effect=observe):
            self.scan('sample')
            entry = target / 'SKILL.md'
            ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), 'A translated summary.', True)
        self.assertTrue(called)


class CatalogLayoutTest(LibraryFixture):
    def test_grouped_tree_is_discovered_without_missing_entry_noise(self):
        self.make(name='top')                                  # 一层：根下直接是技能
        self.make(name='grouped', directory='group/grouped')    # 两层：分类目录下
        self.make(name='deep', directory='group/sub/deep')      # 三层：嵌套分类
        (Path(self.roots['global']) / 'empty-group' / 'sub').mkdir(parents=True)
        data = lib.scan(self.config, self.root, all_skills=True)
        names = sorted(r['name'] for r in data['entries'] if r['agent'] == 'global')
        self.assertEqual(names, ['deep', 'grouped', 'top'])
        self.assertNotIn('missing_entry', [i['kind'] for i in data['findings']])
        relative = {r['name']: r['relative'] for r in data['entries']}
        self.assertEqual(relative['top'], 'top')
        self.assertEqual(relative['grouped'], str(Path('group') / 'grouped'))
        self.assertEqual(relative['deep'], str(Path('group') / 'sub' / 'deep'))

    def test_skill_directory_is_not_descended(self):
        folder = self.make(name='sample', directory='group/sample')
        (folder / 'references' / 'nested').mkdir(parents=True)
        (folder / 'references' / 'nested' / 'SKILL.md').write_text('---\nname: nested\ndescription: x\n---\n')
        data = lib.scan(self.config, self.root, all_skills=True)
        self.assertEqual([r['name'] for r in data['entries']], ['sample'])

    def test_nested_entity_accepts_description_write(self):
        folder = self.make(name='nested', directory='group/sub/nested')
        entry = folder / 'SKILL.md'
        revision = lib.sha(entry.read_bytes())
        preview = ops.description(self.config, self.root, entry, revision, 'Nested summary.', False)
        self.assertFalse(preview['applied'])
        applied = ops.description(self.config, self.root, entry, revision, 'Nested summary.', True)
        self.assertTrue(applied['applied'])
        self.assertIn('Nested summary.', entry.read_text(encoding='utf-8'))

    def test_agent_filter_limits_scan_and_index(self):
        self.make()
        shutil.copytree(Path(self.roots['global']) / 'sample', Path(self.roots['codex']) / 'sample')
        data = lib.scan(self.config, self.root, all_skills=True, agents=['codex'])
        self.assertEqual([r['agent'] for r in data['entries']], ['codex'])
        self.assertEqual([r['agent'] for r in data['roots']], ['codex'])
        self.assertNotIn('| global |', lib.index(data, self.config, agents=['codex']))
        self.assertEqual(lib.index({**data, 'entries': []}, self.config, agents=['global']).count('| sample |'), 0)


if __name__ == '__main__':
    unittest.main()
