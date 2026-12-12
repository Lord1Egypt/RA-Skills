#!/usr/bin/env python3
"""安装后自检：生成一本覆盖边界场景的测试 EPUB，跑通全部拆分模式并校验产物。

覆盖：SVG 封面 / CSS 字体与背景图 / 字体混淆 / 未入目录的续页 / 跨文件脚注 /
linear=no 注释页 / head 内联样式 / epub:type 命名空间。

用法：python3 scripts/selftest.py        # 全部 PASS 即环境与工具可用
退出码 0 = 通过；1 = 失败；3 = 缺依赖
"""
import hashlib
import io
import os
import sys
import tempfile
import zipfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
sys.path.insert(0, HERE)

UID = "urn:uuid:12345678-1234-1234-1234-123456789abc"
FONT = bytes(range(256)) * 8   # 2048 字节伪字体

def obfuscate(data, uid):
    key = hashlib.sha1("".join(uid.split()).encode()).digest()
    head = bytearray(data[:1040])
    for i in range(len(head)):
        head[i] ^= key[i % 20]
    return bytes(head) + data[1040:]

def xhtml(title, body, head_extra=""):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
<head><title>{title}</title><link rel="stylesheet" type="text/css" href="../css/main.css"/>{head_extra}</head>
<body>{body}</body></html>'''

para = "<p>" + "正文内容很长。" * 120 + "</p>"
files = {
 "OEBPS/text/cover.xhtml": xhtml("封面", '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 600 800" preserveAspectRatio="xMidYMid meet"><image width="600" height="800" xlink:href="../images/cover.jpg"/></svg>'),
 "OEBPS/text/p1.xhtml": xhtml("第一部", "<h1>第一部 起</h1>"),
 "OEBPS/text/c1.xhtml": xhtml("第一章", '<h2>第一章 开端</h2>' + para + '<p>见注释<a epub:type="noteref" id="r1" href="notes.xhtml#n1">[1]</a></p><p><a href="c2.xhtml#sec">跳到第二章</a></p>'),
 "OEBPS/text/c1_split.xhtml": xhtml("c1续", para + '<p class="bg">续页</p>'),
 "OEBPS/text/c2.xhtml": xhtml("第二章", '<h2 id="sec">第二章 发展</h2>' + para, '<style type="text/css">.inline-red{color:red}</style>'),
 "OEBPS/text/p2.xhtml": xhtml("第二部", "<h1>第二部 承</h1>"),
 "OEBPS/text/c3.xhtml": xhtml("第三章", '<h2>第三章 高潮</h2>' + para + '<img src="../images/pic.png" alt=""/>'),
 "OEBPS/text/notes.xhtml": xhtml("注释", '<aside epub:type="footnote" id="n1"><p>注释一<a href="c1.xhtml#r1">返回</a></p></aside>'),
 "OEBPS/css/main.css": "@font-face{font-family:F;src:url(../fonts/f.ttf);}\nbody{font-family:F}\n.bg{background:url('../images/bg.png')}\n",
 "OEBPS/images/cover.jpg": b"\xff\xd8\xff\xe0fakejpg",
 "OEBPS/images/pic.png": b"\x89PNGfake",
 "OEBPS/images/bg.png": b"\x89PNGbg",
 "OEBPS/fonts/f.ttf": obfuscate(FONT, UID),
 "OEBPS/nav.xhtml": '''<?xml version="1.0" encoding="utf-8"?><!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><head><title>toc</title></head><body>
<nav epub:type="toc"><ol>
<li><a href="text/p1.xhtml">第一部 起</a><ol><li><a href="text/c1.xhtml">第一章 开端</a></li><li><a href="text/c2.xhtml">第二章 发展</a></li></ol></li>
<li><a href="text/p2.xhtml">第二部 承</a><ol><li><a href="text/c3.xhtml">第三章 高潮</a></li></ol></li>
</ol></nav></body></html>''',
}
opf = f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="pid">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="pid">{UID}</dc:identifier><dc:title>测试之书</dc:title><dc:language>zh-CN</dc:language><dc:creator>测试作者</dc:creator>
<meta name="cover" content="img-cover"/><meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata>
<manifest>
<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
<item id="cover" href="text/cover.xhtml" media-type="application/xhtml+xml" properties="svg"/>
<item id="p1" href="text/p1.xhtml" media-type="application/xhtml+xml"/>
<item id="c1" href="text/c1.xhtml" media-type="application/xhtml+xml"/>
<item id="c1s" href="text/c1_split.xhtml" media-type="application/xhtml+xml"/>
<item id="c2" href="text/c2.xhtml" media-type="application/xhtml+xml"/>
<item id="p2" href="text/p2.xhtml" media-type="application/xhtml+xml"/>
<item id="c3" href="text/c3.xhtml" media-type="application/xhtml+xml"/>
<item id="notes" href="text/notes.xhtml" media-type="application/xhtml+xml"/>
<item id="css" href="css/main.css" media-type="text/css"/>
<item id="img-cover" href="images/cover.jpg" media-type="image/jpeg" properties="cover-image"/>
<item id="pic" href="images/pic.png" media-type="image/png"/>
<item id="bg" href="images/bg.png" media-type="image/png"/>
<item id="font" href="fonts/f.ttf" media-type="application/x-font-ttf"/>
</manifest>
<spine><itemref idref="cover"/><itemref idref="p1"/><itemref idref="c1"/><itemref idref="c1s"/><itemref idref="c2"/><itemref idref="p2"/><itemref idref="c3"/><itemref idref="notes" linear="no"/></spine>
</package>'''
enc = '''<?xml version="1.0" encoding="UTF-8"?>
<encryption xmlns="urn:oasis:names:tc:opendocument:xmlns:container" xmlns:enc="http://www.w3.org/2001/04/xmlenc#">
<enc:EncryptedData><enc:EncryptionMethod Algorithm="http://www.idpf.org/2008/embedding"/>
<enc:CipherData><enc:CipherReference URI="OEBPS/fonts/f.ttf"/></enc:CipherData></enc:EncryptedData></encryption>'''


def make_fixture(out):
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip")
        z.writestr("META-INF/container.xml", '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("META-INF/encryption.xml", enc)
        z.writestr("OEBPS/content.opf", opf)
        for k, v in files.items():
            z.writestr(k, v, compress_type=zipfile.ZIP_DEFLATED)
    return out

def main() -> int:
    try:
        from epub_forge.cli import main as cli
        import verify_epub
    except ModuleNotFoundError as e:
        print(f"缺少依赖: {e.name}。请先执行：python3 -m pip install beautifulsoup4 pyyaml lxml")
        return 3
    tmp = tempfile.mkdtemp(prefix="epub_split_selftest_")
    src = os.path.join(tmp, "fixture.epub")
    make_fixture(src)
    cases = {
        "inspect": ["inspect", src, "--brief"],
        "chapter": ["split", src, "-o", os.path.join(tmp, "chapter"), "--mode", "chapter"],
        "level1": ["split", src, "-o", os.path.join(tmp, "level1"), "--mode", "level", "--level", "1"],
        "level2": ["split", src, "-o", os.path.join(tmp, "level2"), "--mode", "level", "--level", "2"],
        "size": ["split", src, "-o", os.path.join(tmp, "size"), "--mode", "size", "--max-chars", "1500"],
        "pattern": ["split", src, "-o", os.path.join(tmp, "pattern"), "--mode", "pattern",
                    "--split-on", "^第.部", "--merge-below", "10"],
        "rearrange": ["rearrange", src, "-o", os.path.join(tmp, "re", "one.epub"),
                      "--redetect", "--split-above", "400", "--merge-below", "10"],
        "toc": ["toc", src, "--format", "json", "-o", os.path.join(tmp, "toc.json")],
    }
    os.makedirs(os.path.join(tmp, "re"), exist_ok=True)
    expect = {"chapter": 5, "level1": 2, "level2": 3, "size": 2, "pattern": 2}
    failed = 0
    for name, argv in cases.items():
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = cli(argv)
        out = buf.getvalue()
        ok = rc == 0 and ("✓ 一致" in out or argv[0] != "split")
        target = argv[3] if argv[0] in ("split", "rearrange") else None
        if ok and target:
            files = verify_epub.collect([target])
            if name in expect and len(files) != expect[name]:
                ok = False
                out += f"\n期望 {expect[name]} 本，实际 {len(files)} 本"
            for f in files:
                issues, _ = verify_epub.verify(f)
                if issues:
                    ok = False
                    out += f"\n{os.path.basename(f)}: {issues}"
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
        if not ok:
            failed += 1
            print("    " + out.strip().replace("\n", "\n    "))
    print(f"自检完成：{len(cases) - failed}/{len(cases)} 通过（临时目录 {tmp}）")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())