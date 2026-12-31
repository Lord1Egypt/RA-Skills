"""Synthetic, offline security regression fixtures."""
import json
import unittest
from bs4 import BeautifulSoup
import test_reliability as harness


class Boundaries(unittest.TestCase):
    setUp = harness.Reliability.setUp
    run_cli = harness.Reliability.run_cli
    build = harness.Reliability.build
    report = harness.Reliability.report

    def test_offline_renderer_and_validation(self):
        (self.source / 'lesson.md').write_text("""
![pixel](https://example.invalid/tracker.png)
<img src="//example.invalid/track" srcset="https://example.invalid/a" onerror="bad()">
<meta http-equiv="refresh" content="0;url=https://example.invalid/">
<base href="//example.invalid/"><style>@import "//example.invalid/";</style>
<svg><image href="https://example.invalid/b"/></svg>
<a href="javascript:bad()" ping="//example.invalid/">lesson</a>
<img src="../../escape.png"><iframe srcdoc="bad"></iframe>
""")
        (self.source / 'movie.mp4').write_bytes(b'fixture')
        result = self.build('--title','</title><img src="//example.invalid/">')
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertFalse(list(self.out.rglob('*.command')))
        for page in self.out.rglob('*.html'):
            soup = BeautifulSoup(page.read_text(), 'html.parser')
            self.assertIsNotNone(soup.select_one('meta[http-equiv="Content-Security-Policy"]'))
            self.assertFalse(soup.select('base,iframe,[srcset],style,svg,[ping],[onerror]'))
            for tag in soup.select('[src],[href]'):
                self.assertNotIn('example.invalid', tag.get('src', tag.get('href')))
        page = self.out / '开始阅读.html'
        self.assertIsNotNone(BeautifulSoup(page.read_text(),'html.parser').select_one('form[action="搜索.html"] input[name=q]'))
        page.write_text(page.read_text() + '<img src="//example.invalid/test">')
        self.assertNotEqual(self.run_cli('validate','--output',self.out).returncode,0)

    def test_failed_build_returns_error(self):
        (self.source / 'bad.md').write_text('![absent](missing.png)')
        self.assertNotEqual(self.build().returncode, 0)
        self.assertEqual(self.report()['status'], 'failed')

    def test_rejects_writable_links_and_tainted_cache(self):
        self.assertEqual(self.build().returncode, 0)
        outside = self.root / 'outside'
        outside.mkdir()
        (self.out / 'reports' / 'other').symlink_to(outside)
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse(list(outside.iterdir()))
        (self.out / 'reports' / 'other').unlink()
        stamp = next((self.out / 'reports/state').glob('*.json'))
        data = json.loads(stamp.read_text())
        data['markdown'] = '../outside/a.md'
        stamp.write_text(json.dumps(data))
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse(list(outside.iterdir()))

    def test_optional_commands_require_consent(self):
        import pymupdf
        with pymupdf.open() as pdf:
            pdf.new_page()
            pdf.save(self.source / 'empty.pdf')
        (self.source / 'legacy.doc').write_bytes(b'fixture')
        self.assertNotEqual(self.build().returncode, 0)
        errors = str(self.report()['errors'])
        self.assertIn('--allow-doc', errors)
        self.assertIn('--allow-ocr', errors)

    def test_bundled_pandoc_and_local_image(self):
        from docx import Document
        from PIL import Image
        picture = self.source / 'image.png'
        Image.new('RGB',(8,8),'blue').save(picture)
        doc = Document()
        doc.add_paragraph('Offline sample')
        doc.add_picture(str(picture))
        doc.save(self.source / 'local.docx')
        (self.source / 'local.md').write_text('![img](image.png)')
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertGreaterEqual(self.report()['images_decoded'],2)

    def test_sensitive_files_block_copy(self):
        (self.source / '.env.local').write_text('synthetic')
        self.assertNotEqual(self.build().returncode, 0)
        self.assertFalse((self.out / 'attachments/.env.local').exists())

    def test_rejects_remote_word_media(self):
        import zipfile
        with zipfile.ZipFile(self.source / 'linked.docx','w') as doc:
            doc.writestr('word/_rels/document.xml.rels',
                         '<Relationships><Relationship TargetMode="External" Target="https://example.invalid/image.png"/></Relationships>')
        self.assertNotEqual(self.build().returncode, 0)
        self.assertIn('拒绝外部 DOCX 资源', str(self.report()['errors']))

    def test_pillow_pin_and_fail_closed(self):
        import importlib.util
        from unittest.mock import patch
        import PIL
        spec = importlib.util.spec_from_file_location('library', harness.CLI)
        library = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(library)
        self.assertEqual(PIL.__version__, '13.0.0')
        pin = 'Pillow==' + PIL.__version__
        self.assertIn(pin, harness.CLI.with_name('requirements.txt').read_text().splitlines())
        self.assertEqual(library.doctor()['pillow']['installed'], PIL.__version__)
        with patch.object(PIL, '__version__', '0.0.0'):
            self.assertFalse(library.doctor()['pillow']['compatible'])
            with self.assertRaisesRegex(RuntimeError, 'Pillow'):
                library.build(None)
            with self.assertRaisesRegex(RuntimeError, 'Pillow'):
                library.validate(self.out)
        self.assertFalse(self.out.exists())

    def test_image_conversion_does_not_load_imagemath(self):
        import subprocess
        import sys
        from PIL import Image
        from docx import Document
        image = self.source / 'sample.png'
        Image.new('RGB', (120, 120), 'red').save(image)
        doc = Document()
        doc.add_picture(str(image))
        doc.save(self.source / 'sample.docx')
        program = """
import runpy, sys
blocked = {'PIL.ImageMath', 'PIL._imagingmath'}
attempts = []
def observe(event, args):
    if event == 'import' and args[0] in blocked:
        attempts.append(args[0])
sys.addaudithook(observe)
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name='__main__')
finally:
    if attempts or blocked.intersection(sys.modules):
        raise AssertionError('Unexpected Pillow expression engine import')
"""
        result = subprocess.run([sys.executable, '-I', '-c', program, str(harness.CLI),
                                 'build', '--source', str(self.source), '--output', str(self.out)],
                                text=True, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        self.assertGreaterEqual(self.report()['images_decoded'], 2)

    def test_validate_checks_both_src_and_href(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        page = self.out / '开始阅读.html'
        original = page.read_text()
        local = '开始阅读.html'
        external = 'https://example.invalid/out'
        for src, href in [(local, external), (external, local), (external, external + '2')]:
            with self.subTest(src=src, href=href):
                page.write_text(original + f'<a src="{src}" href="{href}">synthetic</a>')
                check = self.run_cli('validate', '--output', self.out)
                self.assertNotEqual(check.returncode, 0)
                report = json.loads(check.stdout)
                self.assertFalse(report['complete'])
                caught = {e['external_resource'] for e in report['errors'] if 'external_resource' in e}
                self.assertEqual(caught, {src, href} - {local})
