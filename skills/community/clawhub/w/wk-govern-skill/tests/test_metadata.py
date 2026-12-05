"""端侧简介同步只在隔离实体上测试。"""
import json
import shutil
from pathlib import Path
from unittest.mock import patch

from test_govern import LibraryFixture, lib, ops, cli
import metadata

TEXT = '通过逐轮追问澄清计划、决策和想法中的关键取舍与未决问题。'


class MetadataTest(LibraryFixture):
    def make_metadata(self, text=TEXT, raw=None):
        target = self.make(description=text)
        file = target / metadata.OPENAI
        file.parent.mkdir()
        file.write_bytes(raw or b'\xef\xbb\xbf# keep\r\ninterface:\r\n  display_name: "Sample" # name\r\n  short_description: "English" # summary\r\npolicy:\r\n  allow_implicit_invocation: false\r\ndependencies:\r\n  tools: []\r\n')
        return target, file

    def test_scan_sync_preserves_unrelated_bytes_and_noop_has_no_backup(self):
        target, file = self.make_metadata()
        old = file.read_bytes()
        entry = (target / 'SKILL.md').read_bytes()
        row = self.scan('sample')['entries'][0]
        self.assertEqual(row['host_metadata']['status'], 'mismatch')
        result = ops.sync_description(self.config, self.root, target, self.fingerprint(target))
        self.assertEqual(result['changed_files'], [metadata.OPENAI])
        self.assertEqual(file.read_bytes(), old)
        result = ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertTrue(result['applied'])
        self.assertEqual(file.read_bytes(), old.replace(b'"English"', json.dumps(TEXT, ensure_ascii=False).encode()))
        self.assertEqual((target / 'SKILL.md').read_bytes(), entry)
        self.assertEqual(self.scan('sample')['entries'][0]['host_metadata']['status'], 'in_sync')
        with patch.object(ops, 'candidate_backup', side_effect=AssertionError('no backup')):
            self.assertTrue(ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)['unchanged'])
        self.assertIn('in_sync', lib.index(self.scan('sample'), self.config))

    def test_missing_metadata_or_field_is_not_created(self):
        target = self.make(description=TEXT)
        result = ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertTrue(result['unchanged'])
        self.assertFalse((target / 'agents').exists())
        file = target / metadata.OPENAI
        file.parent.mkdir()
        file.write_text('interface:\n  display_name: Sample\n', encoding='utf-8')
        old = file.read_bytes()
        ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertEqual(file.read_bytes(), old)

    def test_refinement_then_description_updates_both_with_tree_revision(self):
        target, file = self.make_metadata('很长' * 40)
        self.assertEqual(self.scan('sample')['entries'][0]['host_metadata']['status'], 'needs_refinement')
        with self.assertRaisesRegex(ValueError, 'needs_refinement'):
            ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        entry = target / 'SKILL.md'
        with self.assertRaisesRegex(ValueError, 'tree_revision_required'):
            ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True)
        revision = self.fingerprint(target)
        file.write_bytes(file.read_bytes() + b'# external\n')
        with self.assertRaisesRegex(ValueError, 'revision_conflict'):
            ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True, revision)
        ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True, self.fingerprint(target))
        self.assertEqual(lib.frontmatter(entry.read_bytes())['description'], TEXT)
        self.assertEqual(metadata.inspect(target, TEXT)['status'], 'in_sync')

    def test_second_write_failure_restores_both_and_preserves_external_edits(self):
        target, file = self.make_metadata('Old canonical description that is sufficiently long.')
        entry = target / 'SKILL.md'
        old = {p: p.read_bytes() for p in (entry, file)}
        real = ops.atomic_write

        def fail(path, raw):
            if path == file:
                raise OSError('second write failed')
            real(path, raw)

        with patch.object(ops, 'atomic_write', side_effect=fail):
            with self.assertRaises(ops.OperationError) as caught:
                ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True, self.fingerprint(target))
        self.assertTrue(caught.exception.result['restored'])
        self.assertTrue(all(p.read_bytes() == raw for p, raw in old.items()))

        def concurrent(path, raw):
            if path == file:
                entry.write_bytes(old[entry] + b'External body edit\n')
                raise OSError('concurrent change')
            real(path, raw)

        with patch.object(ops, 'atomic_write', side_effect=concurrent):
            with self.assertRaises(ops.OperationError) as caught:
                ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True, self.fingerprint(target))
        self.assertFalse(caught.exception.result['restored'])
        self.assertIn(b'External body edit', entry.read_bytes())

    def test_invalid_duplicate_anchor_and_unsupported_formats(self):
        target, file = self.make_metadata()
        for raw in (b'interface: [', b'interface:\n  short_description: first\n  short_description: second\n',
                    b'interface: &shared\n  short_description: text\nother: *shared\n',
                    b'interface: []\n', b'interface:\n  short_description: 2\n'):
            with self.subTest(raw=raw):
                file.write_bytes(raw)
                self.assertEqual(metadata.inspect(target, TEXT)['status'], 'invalid')
                with self.assertRaises(ValueError):
                    ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
                self.assertEqual(file.read_bytes(), raw)
        file.unlink()
        other = file.with_name('other.yml')
        other.write_text('description: unchanged\n', encoding='utf-8')
        result = ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertEqual(result['host_metadata']['unsupported'], ['agents/other.yml'])
        self.assertEqual(other.read_text(), 'description: unchanged\n')

    def test_folded_scalar_preserves_next_key_and_comment(self):
        target, file = self.make_metadata(raw=b'interface:\n  short_description: >\n    English description\n  display_name: Sample # keep\npolicy: {}\n')
        ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertIn(b'  display_name: Sample # keep\npolicy: {}\n', file.read_bytes())
        self.assertEqual(metadata.inspect(target, TEXT)['status'], 'in_sync')

    def stage(self, target):
        source = self.base / 'candidate'
        shutil.copytree(target, source)
        (source / metadata.OPENAI).write_text('interface:\n  display_name: Sample\n  short_description: Upstream\n', encoding='utf-8')
        staged = ops.stage_copy(self.config, self.root, target, source, self.fingerprint(target), 'v2', True)
        return source, Path(staged['stage'])

    def test_update_syncs_final_description_and_blocks_name_change(self):
        target, file = self.make_metadata()
        source, stage = self.stage(target)
        original_stage = (stage / 'payload' / metadata.OPENAI).read_bytes()
        preview = ops.apply_update(self.config, self.root, stage, TEXT)
        self.assertEqual(preview['metadata_changed_files'], [metadata.OPENAI])
        ops.apply_update(self.config, self.root, stage, TEXT, True)
        self.assertEqual(metadata.inspect(target, TEXT)['status'], 'in_sync')
        self.assertEqual((stage / 'payload' / metadata.OPENAI).read_bytes(), original_stage)
        for replacement in ('interface:\n  display_name: Renamed\n', 'policy: {}\n'):
            (source / metadata.OPENAI).write_text(replacement, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'display_name_change'):
                ops.stage_copy(self.config, self.root, target, source, self.fingerprint(target), 'v3', True)

    def test_update_failure_restores_metadata(self):
        target, file = self.make_metadata()
        _, stage = self.stage(target)
        old = self.fingerprint(target)
        real = ops.atomic_write
        failed = False

        def fail_once(path, raw):
            nonlocal failed
            if path == file and not failed:
                failed = True
                raise OSError('metadata write failed')
            real(path, raw)

        with patch.object(ops, 'atomic_write', side_effect=fail_once):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, TEXT, True)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(self.fingerprint(target), old)

    def test_cli_exposes_tree_revision_and_sync(self):
        args = cli.parser().parse_args(['sync-description', '--path', 'sample', '--revision', 'tree'])
        self.assertEqual(args.command, 'sync-description')
        args = cli.parser().parse_args(['description', '--path', 'SKILL.md', '--revision', 'entry',
                                     '--tree-revision', 'tree', '--text', TEXT])
        self.assertEqual(args.tree_revision, 'tree')

    def test_shared_junctions_follow_one_write_and_internal_link_is_rejected(self):
        target, file = self.make_metadata()
        for agent in ('codex', 'other'):
            ops.create_junction(self.root, Path(self.roots[agent]) / 'sample', target)
        rows = self.scan('sample')['entries']
        self.assertEqual(len(rows), 3)
        ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        self.assertTrue(all(r['host_metadata']['status'] == 'in_sync' for r in self.scan('sample')['entries']))
        with patch.object(ops, 'candidate_backup', side_effect=AssertionError('no duplicate backup')):
            ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)
        with self.assertRaisesRegex(ValueError, 'linked_write_path'):
            ops.sync_description(self.config, self.root, Path(self.roots['codex']) / 'sample', self.fingerprint(target), True)
        agents = file.parent
        external = self.base / 'external-agents'
        agents.rename(external)
        ops.create_junction(self.root, agents, external)
        self.assertEqual(metadata.inspect(target, TEXT)['status'], 'invalid')
        with self.assertRaisesRegex(ValueError, 'incomplete_tree|linked_metadata_path'):
            ops.sync_description(self.config, self.root, target, self.fingerprint(target), True)

    def test_archive_failure_restores_description_and_yaml(self):
        target, file = self.make_metadata('Old canonical description that is sufficiently long.')
        old = self.fingerprint(target)
        entry = target / 'SKILL.md'
        with patch.object(ops, 'finish_backup', side_effect=OSError('archive failed')):
            with self.assertRaises(ops.OperationError) as caught:
                ops.description(self.config, self.root, entry, lib.sha(entry.read_bytes()), TEXT, True, old)
        self.assertTrue(caught.exception.result['restored'])
        self.assertEqual(self.fingerprint(target), old)

    def test_update_preserves_concurrent_metadata_change(self):
        target, file = self.make_metadata()
        _, stage = self.stage(target)
        real = ops.atomic_write
        count = 0

        def concurrent(path, raw):
            nonlocal count
            if path == file:
                count += 1
                if count == 2:
                    file.write_bytes(b'interface:\n  display_name: User edit\n')
                    raise OSError('concurrent metadata edit')
            real(path, raw)

        with patch.object(ops, 'atomic_write', side_effect=concurrent):
            with self.assertRaises(ops.OperationError) as caught:
                ops.apply_update(self.config, self.root, stage, TEXT, True)
        self.assertFalse(caught.exception.result['restored'])
        self.assertIn(b'User edit', file.read_bytes())

    def test_description_restores_its_entry_while_preserving_external_yaml(self):
        target, file = self.make_metadata('Old canonical description that is sufficiently long.')
        entry = target / 'SKILL.md'
        old = entry.read_bytes()
        real = ops.atomic_write

        def concurrent(path, raw):
            if path == file:
                file.write_bytes(b'# external YAML edit\n')
                raise OSError('concurrent edit')
            real(path, raw)

        with patch.object(ops, 'atomic_write', side_effect=concurrent):
            with self.assertRaises(ops.OperationError) as caught:
                ops.description(self.config, self.root, entry, lib.sha(old), TEXT, True, self.fingerprint(target))
        self.assertFalse(caught.exception.result['restored'])
        self.assertEqual(entry.read_bytes(), old)
        self.assertEqual(file.read_bytes(), b'# external YAML edit\n')
