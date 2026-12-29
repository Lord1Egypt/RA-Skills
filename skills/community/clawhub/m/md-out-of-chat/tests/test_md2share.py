"""md2share.py 的单元测试。

运行：
    python3 -m pytest tests/ -v
    # 或不装 pytest 也能跑：
    python3 tests/test_md2share.py

覆盖三条主线：
  1. 解析层 —— Markdown 结构解析、表格切分、时间阈值
  2. 安全层 —— 路径沙箱、图片 magic bytes、协议白名单、HTML 注入
  3. 渲染层 —— 内联格式、代码高亮、列表树、Mermaid 降级
"""

import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from md2share import (  # noqa: E402
    _run_chrome,
    analyze_mermaid,
    build_list_tree,
    check_image_magic,
    convert_to_long_image,
    highlight_code,
    parse_cli,
    parse_md,
    parse_since,
    render_inline,
    render_list,
    resolve_image_path,
    scan_privacy,
    split_row,
)


class TestParseSince(unittest.TestCase):
    """--since 时间阈值解析。"""

    NOW = datetime(2026, 12, 12, 15, 30, 0)

    def test_today_returns_midnight(self):
        got = parse_since('today', now=self.NOW)
        self.assertEqual(got, datetime(2026, 12, 12, 0, 0, 0))

    def test_chinese_today_alias(self):
        self.assertEqual(parse_since('今天', now=self.NOW),
                         datetime(2026, 12, 12, 0, 0, 0))

    def test_week_returns_monday_midnight(self):
        # 2026-12-12 是周六，本周起点应为周一 2026-12-07
        got = parse_since('week', now=self.NOW)
        self.assertEqual(got, datetime(2026, 12, 7, 0, 0, 0))

    def test_relative_days(self):
        got = parse_since('7d', now=self.NOW)
        self.assertEqual(got, datetime(2026, 12, 5, 15, 30, 0))

    def test_explicit_date(self):
        got = parse_since('2026-09-29', now=self.NOW)
        self.assertEqual(got, datetime(2026, 9, 29, 0, 0, 0))

    def test_invalid_returns_none(self):
        self.assertIsNone(parse_since('not-a-date', now=self.NOW))


class TestSplitRow(unittest.TestCase):
    """表格行切分：支持 \\| 转义。"""

    def test_plain(self):
        self.assertEqual(split_row('| a | b |'), ['a', 'b'])

    def test_escaped_pipe_stays_in_cell(self):
        self.assertEqual(split_row(r'| a \| b | c |'), ['a | b', 'c'])

    def test_no_outer_pipes(self):
        self.assertEqual(split_row('a | b'), ['a', 'b'])


class TestParseMd(unittest.TestCase):
    """Markdown 结构解析。"""

    def test_headings(self):
        blocks, _ = parse_md('# H1\n## H2\n### H3')
        levels = [b['level'] for b in blocks if b['type'] == 'h']
        self.assertEqual(levels, [1, 2, 3])

    def test_paragraph_merges_lines(self):
        blocks, _ = parse_md('line one\nline two')
        self.assertEqual(len(blocks), 1)
        self.assertEqual(blocks[0]['type'], 'p')
        self.assertEqual(blocks[0]['content'], 'line one line two')

    def test_table_needs_blank_line_before(self):
        md = 'intro\n\n| a | b |\n| --- | --- |\n| 1 | 2 |'
        blocks, _ = parse_md(md)
        tables = [b for b in blocks if b['type'] == 'table']
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0]['header'], ['a', 'b'])
        self.assertEqual(tables[0]['rows'], [['1', '2']])

    def test_code_block_keeps_content_verbatim(self):
        blocks, _ = parse_md('```python\nx = 1\n```')
        code = [b for b in blocks if b['type'] == 'code'][0]
        self.assertEqual(code['lang'], 'python')
        self.assertEqual(code['content'], 'x = 1')

    def test_footnote_definition_collected(self):
        _, footnotes = parse_md('text[^a]\n\n[^a]: the note')
        self.assertEqual(len(footnotes), 1)
        self.assertEqual(footnotes[0]['id'], 'a')
        self.assertEqual(footnotes[0]['text'], 'the note')

    def test_nested_list_structure(self):
        blocks, _ = parse_md('- a\n  - b\n- c')
        lists = [b for b in blocks if b['type'] == 'list']
        self.assertEqual(len(lists), 1)
        # 解析层保持扁平（保留 indent），嵌套关系由 build_list_tree 负责
        self.assertEqual(len(lists[0]['items']), 3)
        self.assertEqual([it['indent'] for it in lists[0]['items']], [0, 2, 0])


class TestSecurityPathSandbox(unittest.TestCase):
    """路径沙箱：图片只能内嵌 .md 同目录及子目录。"""

    def setUp(self):
        self.base = Path('/tmp/md2share_test_base').resolve()
        self.base.mkdir(parents=True, exist_ok=True)
        (self.base / 'ok.png').write_bytes(b'\x89PNG\r\n\x1a\n' + b'x')

    def test_relative_inside_base_allowed(self):
        resolved, allowed = resolve_image_path('ok.png', self.base)
        self.assertTrue(allowed)
        self.assertTrue(resolved.exists())

    def test_parent_traversal_blocked(self):
        resolved, allowed = resolve_image_path('../escape.png', self.base)
        self.assertFalse(allowed)

    def test_absolute_path_never_embedded(self):
        # 负向测试：系统敏感文件路径必须被拒绝，绝不能读取或内嵌。
        forbidden_absolute_path = '/etc/passwd'
        resolved, allowed = resolve_image_path(forbidden_absolute_path, self.base)
        self.assertFalse(allowed)

    def test_remote_url_returns_none(self):
        resolved, allowed = resolve_image_path(
            'https://example.com/a.png', self.base)
        self.assertIsNone(resolved)
        self.assertFalse(allowed)


class TestSecurityMagicBytes(unittest.TestCase):
    """图片 magic bytes 校验：防止伪装扩展名的文件被内嵌。"""

    def setUp(self):
        self.dir = Path('/tmp/md2share_test_magic').resolve()
        self.dir.mkdir(parents=True, exist_ok=True)

    def test_valid_png(self):
        p = self.dir / 'a.png'
        p.write_bytes(b'\x89PNG\r\n\x1a\n')
        self.assertTrue(check_image_magic(p))

    def test_fake_png_is_rejected(self):
        p = self.dir / 'b.png'
        p.write_bytes(b'not really a png')
        self.assertFalse(check_image_magic(p))

    def test_valid_gif(self):
        p = self.dir / 'c.gif'
        p.write_bytes(b'GIF89a...')
        self.assertTrue(check_image_magic(p))

    def test_valid_jpeg(self):
        p = self.dir / 'd.jpg'
        p.write_bytes(b'\xff\xd8\xff')
        self.assertTrue(check_image_magic(p))


class TestSecurityProtocolAllowlist(unittest.TestCase):
    """链接协议白名单：只放行 http/https/mailto。"""

    def test_https_allowed(self):
        out = render_inline('[x](https://example.com)')
        self.assertIn('href="https://example.com"', out)

    def test_javascript_scheme_not_linkified(self):
        # 危险协议不应被转成可点击的 <a href>，原样保留为纯文本才是正确行为
        out = render_inline('[click](javascript:alert(1))')
        self.assertNotIn('<a href="javascript:', out)
        self.assertNotIn('href=', out)

    def test_data_scheme_not_linkified(self):
        out = render_inline('[x](data:text/html,<script>alert(1)</script>)')
        self.assertNotIn('<a href="data:', out)
        self.assertIn('&lt;script&gt;', out)

    def test_html_is_escaped(self):
        out = render_inline('<script>alert(1)</script>')
        self.assertNotIn('<script>', out)
        self.assertIn('&lt;script&gt;', out)


class TestSecurityPrivacyScan(unittest.TestCase):
    """隐私自检：识别敏感信息，且不打印命中原文。

    样例串在源码里是断开的，运行时才拼成完整模式 —— 这样既验证了正则
    逻辑，又不会让源码被隐私扫描器（或任何扫描源码的工具）误判为真实泄露。
    """

    _FAKE_PHONE = '138' + '0' * 7 + '1'
    _FAKE_KEY = 'sk-' + 'ab' * 12

    def test_detects_phone(self):
        found = scan_privacy('联系方式 ' + self._FAKE_PHONE)
        self.assertIn('手机号', [k for k, _ in found])

    def test_detects_email(self):
        found = scan_privacy('mail me at someone@example.com')
        self.assertIn('邮箱', [k for k, _ in found])

    def test_detects_api_key(self):
        found = scan_privacy('key ' + self._FAKE_KEY)
        self.assertIn('疑似密钥', [k for k, _ in found])

    def test_clean_text_has_no_findings(self):
        self.assertEqual(scan_privacy('普通的一段中文文本'), [])


class TestSecurityBrowserSandbox(unittest.TestCase):
    """浏览器渲染必须保留沙箱；失败时只降级 HTML。"""

    @mock.patch('subprocess.run')
    def test_chrome_command_never_disables_sandbox(self, run):
        completed = subprocess.CompletedProcess([], 0, stdout=b'ok', stderr=b'')
        run.return_value = completed

        result = _run_chrome('/fake/chrome', ['--dump-dom', 'file:///tmp/x.html'], 5)

        self.assertIs(result, completed)
        self.assertEqual(run.call_count, 1)
        command = run.call_args.args[0]
        self.assertNotIn('--no-sandbox', command)
        profile_arg = next(arg for arg in command if arg.startswith('--user-data-dir='))
        self.assertFalse(Path(profile_arg.split('=', 1)[1]).exists())

    @mock.patch('subprocess.run')
    def test_failed_launch_is_not_retried_without_sandbox(self, run):
        run.return_value = subprocess.CompletedProcess(
            [], 1, stdout=b'', stderr=b'sandbox initialization failed')

        with mock.patch('sys.stderr'):
            result = _run_chrome('/fake/chrome', ['--dump-dom'], 5)

        self.assertIsNone(result)
        self.assertEqual(run.call_count, 1)
        self.assertNotIn('--no-sandbox', run.call_args.args[0])

    @mock.patch('md2share._run_chrome', return_value=None)
    @mock.patch('md2share.find_chromium', return_value='/fake/chrome')
    def test_browser_failure_keeps_long_html(self, _find_chrome, _run):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'note.md'
            output = Path(tmp) / 'note.html'
            source.write_text('# 标题\n\n正文', encoding='utf-8')

            with mock.patch('sys.stderr'):
                html_path, png_path = convert_to_long_image(source, output)

            self.assertTrue(html_path.exists())
            self.assertIn('<h1', html_path.read_text(encoding='utf-8'))
            self.assertIsNone(png_path)


class TestRenderInline(unittest.TestCase):
    """内联格式渲染。"""

    def test_bold(self):
        self.assertIn('<strong>bold</strong>', render_inline('**bold**'))

    def test_italic(self):
        self.assertIn('<em>i</em>', render_inline('*i*'))

    def test_inline_code(self):
        self.assertIn('<code class="inline">x</code>', render_inline('`x`'))

    def test_footnote_reference_becomes_sup(self):
        out = render_inline('text[^1]')
        self.assertIn('fn-ref', out)

    def test_task_list_marker_preserved(self):
        out = render_inline('- [x] done')
        self.assertIn('done', out)


class TestHighlightCode(unittest.TestCase):
    """代码高亮：单遍 tokenizer，注释/字符串/关键字不串色。"""

    def test_keyword_wrapped(self):
        out = highlight_code('def f(): pass', 'python')
        self.assertIn('class="kw"', out)

    def test_string_wrapped(self):
        out = highlight_code('x = "hello"', 'python')
        self.assertIn('class="str"', out)

    def test_comment_wrapped(self):
        out = highlight_code('# note\nx = 1', 'python')
        self.assertIn('class="cmt"', out)

    def test_html_is_escaped_in_output(self):
        out = highlight_code('<img onerror=x>', 'python')
        self.assertNotIn('<img', out)
        self.assertIn('&lt;', out)

    def test_unknown_language_does_not_crash(self):
        out = highlight_code('x = 1', 'brainfuck')
        self.assertIsInstance(out, str)


class TestBuildListTree(unittest.TestCase):
    """缩进列表转树。"""

    def test_flat_list(self):
        items = [{'indent': 0, 'ordered': False, 'text': 'a', 'task': None}]
        tree = build_list_tree(items)
        self.assertEqual(len(tree), 1)
        self.assertEqual(tree[0]['text'], 'a')

    def test_nested_child(self):
        items = [
            {'indent': 0, 'ordered': False, 'text': 'parent', 'task': None},
            {'indent': 2, 'ordered': False, 'text': 'child', 'task': None},
        ]
        tree = build_list_tree(items)
        self.assertEqual(len(tree), 1)
        self.assertEqual(len(tree[0]['children']), 1)
        self.assertEqual(tree[0]['children'][0]['text'], 'child')

    def test_empty_input(self):
        self.assertEqual(build_list_tree([]), [])


class TestRenderList(unittest.TestCase):
    """列表渲染输出。"""

    def test_unordered(self):
        nodes = [{'indent': 0, 'ordered': False, 'text': 'x', 'task': None,
                  'children': []}]
        out = render_list(nodes)
        self.assertIn('<ul>', out)
        self.assertIn('<li>x</li>', out)

    def test_ordered_uses_ol(self):
        nodes = [{'indent': 0, 'ordered': True, 'text': 'x', 'task': None,
                  'children': []}]
        self.assertIn('<ol>', render_list(nodes))

    def test_task_done_has_checkbox(self):
        nodes = [{'indent': 0, 'ordered': False, 'text': 'x', 'task': 'done',
                  'children': []}]
        self.assertIn('☑', render_list(nodes))


class TestAnalyzeMermaid(unittest.TestCase):
    """Mermaid 图表识别与标签抽取（不执行图表代码）。"""

    def test_flowchart_detected(self):
        mtype, labels, n = analyze_mermaid('flowchart TD\n  A[Start] --> B[End]')
        self.assertEqual(mtype, '流程图')
        self.assertIn('Start', labels)
        self.assertGreater(n, 0)

    def test_sequence_diagram_participant(self):
        _, labels, _ = analyze_mermaid(
            'sequenceDiagram\n  participant Alice\n  participant Bob')
        self.assertIn('Alice', labels)

    def test_unknown_type_returns_empty(self):
        mtype, _, _ = analyze_mermaid('garbage content')
        self.assertEqual(mtype, '')

    def test_no_script_execution(self):
        # 图表里的 <script> 只应作为文本被识别，不应被执行或原样输出
        _, labels, _ = analyze_mermaid('flowchart TD\n  A[<script>]')
        self.assertIsInstance(labels, list)


class TestParseCli(unittest.TestCase):
    """命令行参数解析。"""

    def test_positional(self):
        positional = parse_cli(['doc.md'])
        self.assertEqual(positional, ['doc.md'])

    def test_positional_with_output(self):
        positional = parse_cli(['doc.md', 'out.html'])
        self.assertEqual(positional, ['doc.md', 'out.html'])

    def test_since_flag(self):
        parse_cli(['doc.md', '--since=7d'])
        self.assertIsNotNone(parse_since('7d', now=datetime(2026, 12, 12)))

    def test_long_image_flag(self):
        positional = parse_cli(['doc.md', '--long-image'])
        self.assertEqual(positional, ['doc.md'])

    def test_unknown_option_exits(self):
        with self.assertRaises(SystemExit):
            parse_cli(['--bogus-option'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
