# -*- coding: utf-8 -*-
"""把 HTML 打成 PDF（手机比例），并回读每页 MediaBox 做核验。

页面尺寸由 HTML 内的 @page 规则决定；这里只负责调用与校验，
不传 --window-size（打印布局由 @page 决定，与窗口无关）。
"""
import os
import math
from pathlib import Path
import subprocess
import sys

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'


def to_pdf(src, out):
    import tempfile
    if Path(src).resolve() == Path(out).resolve() or (os.path.exists(out) and os.path.samefile(src, out)):
        return None, 'refusing to overwrite the source file'
    if os.path.exists(out) and '--overwrite' not in sys.argv:
        return None, ('output already exists: %s — pass --overwrite after confirming the '
                      'replacement; the original is kept until a valid PDF is verified' % out)
    fd, staged = tempfile.mkstemp(suffix='.pdf', prefix='.', dir=os.path.dirname(os.path.abspath(out)))
    os.close(fd)
    url = Path(src).resolve().as_uri()
    r = subprocess.run([CHROME, '--headless=new', '--disable-gpu',
                        '--no-pdf-header-footer', '--virtual-time-budget=6000',
                        f'--print-to-pdf={staged}', url],
                       capture_output=True, timeout=60)
    if r.returncode or not os.path.isfile(staged):
        return None, 'sandboxed Chrome failed; destination unchanged'
    try:
        from pypdf import PdfReader
        with open(staged, 'rb') as stream:
            if stream.read(5) != b'%PDF-':
                return None, 'renderer output is not a PDF'
            stream.seek(0)
            pdf = PdfReader(stream, strict=True)
            dims = [(float(page.mediabox.width), float(page.mediabox.height)) for page in pdf.pages]
        if not dims or any(not all(math.isfinite(x) for x in (w, h)) or abs(w - 295.1) > 3 or abs(h - 637.8) > 3 for w, h in dims):
            return None, 'unexpected page geometry; destination unchanged'
    except Exception:
        return None, 'PDF parser failed or unavailable; destination unchanged'
    size = os.path.getsize(staged)
    if '--overwrite' in sys.argv:
        os.replace(staged, out)
    else:
        os.link(staged, out)
        os.unlink(staged)
    return {'bytes': size, 'pages': len(dims), 'media': sorted({(round(w, 1), round(h, 1)) for w, h in dims})}, ''


if __name__ == '__main__':
    src = sys.argv[1]
    out = sys.argv[2]
    info, err = to_pdf(src, out)
    if not info:
        print('FAILED', err[:500])
        sys.exit(1)
    pt2mm = 25.4 / 72.0
    print('source :', src)
    print('output :', out)
    print('bytes  :', info['bytes'], ' pages:', info['pages'])
    for w, h in info['media']:
        print('  MediaBox %s x %s pt  =  %.1f x %.1f mm' % (w, h, w * pt2mm, h * pt2mm))
