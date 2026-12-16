# coding: utf-8
"""把已完成的图文整理成一篇一份飞书待写入稿件；不联网，不生成HTML。"""
import argparse
import datetime
import hashlib
import html
import json
import re
import struct
from pathlib import Path


def image_dimensions(raw):
    if raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw)>=24:
        return struct.unpack('>II',raw[16:24])
    if raw[:6] in (b'GIF87a',b'GIF89a') and len(raw)>=10:
        return struct.unpack('<HH',raw[6:10])
    if raw[:2]==b'\xff\xd8':
        i=2
        while i<len(raw):
            if raw[i]!=255:i+=1;continue
            while i<len(raw) and raw[i]==255:i+=1
            if i>=len(raw):break
            marker=raw[i];i+=1
            if marker in [0xd8,0xd9,0x01] or 0xd0<=marker<=0xd7:continue
            if i+2>len(raw):break
            length=int.from_bytes(raw[i:i+2],'big')
            if length<2:break
            if marker in [0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf] and i+7<=len(raw):
                h,w=struct.unpack('>HH',raw[i+3:i+7]);return w,h
            i+=length
    if raw[:4]==b'RIFF' and raw[8:12]==b'WEBP':
        kind=raw[12:16]
        if kind==b'VP8X' and len(raw)>=30:return 1+int.from_bytes(raw[24:27],'little'),1+int.from_bytes(raw[27:30],'little')
        if kind==b'VP8 ' and raw[23:26]==b'\x9d\x01\x2a' and len(raw)>=30:
            w,h=struct.unpack('<HH',raw[26:30]);return w&0x3fff,h&0x3fff
        if kind==b'VP8L' and len(raw)>=25 and raw[20]==0x2f:
            bits=int.from_bytes(raw[21:25],'little');return (bits&0x3fff)+1,((bits>>14)&0x3fff)+1
    raise ValueError('图片头无效或无法解析尺寸，需先验证/转换真实成品文件')


def prepare(data, base):
    day = datetime.date.fromisoformat(data['date'])
    notes = []
    ids = set()
    for i, n in enumerate(data['notes'], 1):
        note_id = n.get('id', f'note-{i:02}')
        if not re.fullmatch(r'[a-zA-Z0-9_-]+', note_id) or note_id in ids:
            raise ValueError('每篇id必须唯一且只含英文字母、数字、下划线或短横线')
        ids.add(note_id)
        for key in ('title', 'body', 'city', 'category'):
            if not isinstance(n.get(key), str) or not n[key].strip():
                raise ValueError(f'{note_id} 缺少{key}')
        tags = [str(t).strip().lstrip('#') for t in n.get('tags', [])]
        if len(tags) != 10 or len(set(tags)) != 10 or any(not t or re.search(r'\s|#', t) for t in tags):
            raise ValueError(f'{note_id} 需要10个不同的有效标签')
        for region, tag in [('上海', '吃遍沪上外卖'), ('北京', '京区外卖翻牌中'), ('广东', '广东今日食咩外卖')]:
            if region in (n['city'], n.get('province', '')) and tag not in tags:
                raise ValueError(f'{note_id} 缺少地区标签 {tag}')
        images = []
        for im in n.get('images', []):
            path = Path(im['path']); path = path if path.is_absolute() else base / path
            if not path.is_file() or path.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.gif'}:
                raise ValueError(f'{note_id} 图片不存在或格式不支持: {path}')
            raw=path.read_bytes(); width,height=image_dimensions(raw)
            if width*4 != height*3 or width<=0 or height<=0:
                raise ValueError(f'{note_id} 图片必须3:4，实际{width}x{height}')
            images.append({'path': str(path.resolve()), 'sha256': hashlib.sha256(raw).hexdigest(), 'width':width,'height':height})
        if len({(im['width'],im['height']) for im in images})>1:
            raise ValueError(f'{note_id} 同篇图片尺寸不一致')
        if len(images) < 4:
            raise ValueError(f'{note_id} 至少需要4张实际成品图')
        doc_title = n.get('document_title') or f"{day:%m%d}-{n.get('content_kind', '日常')}-{n['category']}-{n['city']}"
        if doc_title in [x['document_title'] for x in notes]:
            doc_title += '-' + note_id
        e = html.escape
        paragraphs = ''.join('<p>' + e(line) + '</p>' for line in n['body'].splitlines() if line.strip())
        content = '<title>'+e(doc_title)+'</title><p><b>标题：</b></p><p>'+e(n['title'])+'</p><p><b>正文：</b></p>'+paragraphs+'<p>'+e(' '.join('#'+t for t in tags))+'</p><p><b>图片：</b></p>'
        notes.append({'id': note_id, 'document_title': doc_title, 'title': n['title'], 'body': n['body'], 'tags': tags, 'content': content, 'images': images})
    if not notes:
        raise ValueError('没有笔记')
    return {'version': '2.1.2', 'notes': notes}


def build(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    result = prepare(json.loads(source.read_text(encoding='utf-8')), source.parent)
    output.mkdir(parents=True, exist_ok=True)
    if any((output / item).is_symlink() or (output / item).exists() for item in ['manifest.json'] + [n['id']+'.xml' for n in result['notes']]):
        raise ValueError('请选择新的草稿输出目录')
    for note in result['notes']:
        (output/(note['id']+'.xml')).write_text(note['content'], encoding='utf-8')
    (output/'manifest.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source'); ap.add_argument('--output', required=True); a = ap.parse_args()
    result = build(a.source, a.output)
    print(json.dumps({'prepared': len(result['notes']), 'manifest': str((Path(a.output)/'manifest.json').resolve()), 'published': False}, ensure_ascii=False))
