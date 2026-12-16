#!/usr/bin/env python3
"""Create, inject and validate a local note using only Python's standard library."""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parent.parent
BEGIN = '<!-- DATA SCHEMA BEGIN -->'
END = '<!-- DATA SCHEMA END -->'


def check_data(data, post):
    if not isinstance(data, dict) or set(data) != {'title', 'body', 'tags', 'images'}:
        raise ValueError('JSON 必须仅包含 title、body、tags、images')
    if not isinstance(data['title'], str) or not 1 <= len(data['title'].strip()) <= 20 or len(data['title']) > 20:
        raise ValueError('标题必须为 1–20 个 Unicode 码点')
    if not isinstance(data['body'], str) or len(data['body']) > 2000:
        raise ValueError('正文必须为字符串且不超过 2000 个码点；请缩短并另存完整原文')
    for key, limit in [('tags', 10), ('images', 18)]:
        if not isinstance(data[key], list) or len(data[key]) > limit or any(not isinstance(x, str) or not x.strip() for x in data[key]):
            raise ValueError(f'{key} 必须为非空字符串数组，最多 {limit} 项')
    tags = list(dict.fromkeys('#' + t.strip().lstrip('#') for t in data['tags']))
    if any(t == '#' or any(c.isspace() for c in t) for t in tags):
        raise ValueError('标签不能为空或含空白')
    urls = []
    image_root = (post / 'images').resolve()
    for name in data['images']:
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts or '\\' in name:
            raise ValueError('图片必须为 images/ 内的相对路径')
        path = (image_root / relative).resolve()
        if not path.is_relative_to(image_root) or not path.is_file():
            raise ValueError(f'图片不存在或越界: {name}')
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.gif'}:
            raise ValueError(f'不支持的图片扩展名: {name}')
        if not 0 < path.stat().st_size <= 32 * 1024 * 1024:
            raise ValueError(f'图片为空或超过 32MB: {name}')
        with path.open('rb') as stream:
            head = stream.read(12)
        signatures = {'.png': head.startswith(b'\x89PNG\r\n\x1a\n'), '.jpg': head.startswith(b'\xff\xd8\xff'), '.jpeg': head.startswith(b'\xff\xd8\xff'), '.gif': head.startswith((b'GIF87a', b'GIF89a')), '.webp': head.startswith(b'RIFF') and head[8:12] == b'WEBP'}
        if not signatures[path.suffix.lower()]:
            raise ValueError(f'图片文件签名与扩展名不符: {name}')
        urls.append('../images/' + quote(relative.as_posix(), safe='/'))
    return dict(title=data['title'], body=data['body'], tags=tags, images=urls)


def atomic_write(path, value):
    import tempfile
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_text(value, encoding='utf-8')
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def create(args):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', args.slug):
        raise ValueError('slug 仅接受小写字母、数字、连字符')
    post = Path(args.work_dir).resolve() / args.slug
    if post.exists():
        raise ValueError('输出目录已存在，请换一个名称')
    templates = [ROOT / 'templates/phone-preview.html', ROOT / 'templates/rednote-post.html']
    if not all(p.is_file() for p in templates):
        raise ValueError('安装包模板缺失')
    post.parent.mkdir(parents=True, exist_ok=True)
    post.mkdir()
    try:
        (post / 'post').mkdir()
        (post / 'images').mkdir()
        shutil.copyfile(templates[0], post / 'index.html')
        shutil.copyfile(templates[1], post / 'post/rednote-post.html')
    except Exception:
        shutil.rmtree(post)
        raise
    print(json.dumps({'status': 'created', 'path': str(post)}, ensure_ascii=False))


def inject(args):
    post = Path(args.post_dir).resolve()
    if any((post / item).is_symlink() for item in ('post','images','index.html','post/rednote-post.html','note.md')):
        raise ValueError('稿件目录不能使用符号链接')
    html = post / 'post/rednote-post.html'
    text = html.read_text(encoding='utf-8')
    if text.count(BEGIN) != 1 or text.count(END) != 1 or text.index(BEGIN) >= text.index(END):
        raise ValueError('模板数据标记缺失或重复')
    if args.data_file:
        data = json.loads(Path(args.data_file).read_text(encoding='utf-8'))
    else:
        data = dict(title=args.title, body=args.body, tags=[x.strip() for x in args.tags.split(',') if x.strip()], images=[x.strip() for x in args.images.split(',') if x.strip()])
    checked = check_data(data, post)
    payload = json.dumps(checked, ensure_ascii=False).replace('&', '\\u0026').replace('<', '\\u003c').replace('>', '\\u003e')
    block = BEGIN + '\n<script id="post-data" type="application/json">\n' + payload + '\n</script>\n<script>\nconst DATA = JSON.parse(document.getElementById("post-data").textContent);\n</script>\n' + END
    result = text[:text.index(BEGIN)] + block + text[text.index(END)+len(END):]
    # All input validation precedes writes. Never truncate user content.
    atomic_write(html, result)
    atomic_write(post / 'content.json', json.dumps(data, ensure_ascii=False, indent=2))
    atomic_write(post / 'note.md', data['title'] + '\n\n' + data['body'] + '\n\n' + ' '.join(checked['tags']) + '\n')
    validate(argparse.Namespace(post_dir=str(post)))


def validate(args):
    post = Path(args.post_dir).resolve()
    if any((post / item).is_symlink() for item in ('post','images','index.html','post/rednote-post.html','note.md')):
        raise ValueError('稿件目录不能使用符号链接')
    if not (post / 'index.html').is_file() or not (post / 'note.md').is_file():
        raise ValueError('预览入口或原文缺失，请先完成注入')
    text = (post / 'post/rednote-post.html').read_text(encoding='utf-8')
    match = re.search(r'<script id="post-data" type="application/json">\s*(.*?)\s*</script>', text, re.S)
    if not match:
        raise ValueError('预览 JSON 数据缺失')
    actual = json.loads(match.group(1))
    raw = json.loads((post / 'content.json').read_text(encoding='utf-8'))
    expected = check_data(raw, post)
    if actual != expected:
        raise ValueError('预览数据与原始文案不一致')
    note = raw['title'] + '\n\n' + raw['body'] + '\n\n' + ' '.join(expected['tags']) + '\n'
    if (post / 'note.md').read_text(encoding='utf-8') != note:
        raise ValueError('可复制原文与预览不一致')
    print(json.dumps({'status': 'validated', 'delivery': '完整图文' if actual['images'] else '文案预览，图片待补', 'images': len(actual['images']), 'preview': str(post / 'index.html'), 'note': str(post / 'note.md')}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    p = commands.add_parser('create'); p.add_argument('slug'); p.add_argument('work_dir'); p.set_defaults(run=create)
    p = commands.add_parser('inject'); p.add_argument('post_dir'); p.add_argument('--data-file'); p.add_argument('--title', default=''); p.add_argument('--body', default=''); p.add_argument('--tags', default=''); p.add_argument('--images', default=''); p.set_defaults(run=inject)
    p = commands.add_parser('validate'); p.add_argument('post_dir'); p.set_defaults(run=validate)
    args = parser.parse_args()
    try:
        args.run(args)
    except (ValueError, OSError, TypeError) as error:
        print('[ERROR] ' + str(error), file=sys.stderr)
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
