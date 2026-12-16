# coding: utf-8
"""使用已授权lark-cli发布标准单篇稿件；默认仅预览，--publish才写入飞书。"""
import argparse
import hashlib
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


class CliError(RuntimeError):
    def __init__(self,message,error=None):
        super().__init__(message)
        self.error=error or {}


def is_document_quota_error(error):
    # 只匹配实际文件额度错误；认证、限流、超时或未知错误不自动换平台。
    return str(error.get('code'))=='90003082' and 'user file quota exceeded' in str(error.get('message','')).lower()



def cli(args, content=None, cwd=None):
    result = subprocess.run(['lark-cli', *args], input=content, capture_output=True, text=True, encoding='utf-8', cwd=cwd, timeout=120)
    try:
        data = json.loads(result.stdout if result.returncode == 0 else result.stderr)
    except ValueError:
        raise CliError('CLI返回非JSON；停止并核对实际状态，不自动重试写入')
    if result.returncode or data.get('ok') is not True:
        error = data.get('error', {})
        # 不回显完整原始输出，防止带入登录凭据或带签名的URL。
        raise CliError('CLI失败: '+str(error.get('type', 'unknown'))+' / '+str(error.get('code', ''))+'；'+str(error.get('message',''))+'；missing_scopes='+json.dumps(error.get('missing_scopes', []),ensure_ascii=False),error=error)
    return data.get('data', {})


def save(path, data):
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
    Path(stream.name).replace(path)


def verify(content, note, tokens):
    root = ET.fromstring('<root>'+content+'</root>')
    direct = list(root)
    title = next((n for n in direct if n.tag == 'title'), None)
    if title is None or ''.join(title.itertext()) != note['document_title']:
        raise CliError('回读文档名不一致')
    paragraphs = [''.join(n.itertext()) for n in direct if n.tag == 'p']
    expected = ['标题：', note['title'], '正文：'] + [line for line in note['body'].splitlines() if line.strip()] + [' '.join('#'+t for t in note['tags']), '图片：']
    if paragraphs != expected:
        raise CliError('回读稿件段落或标签与标准输入不一致')
    images = list(root.iter('img'))
    actual = [im.get('src') or im.get('token') for im in images]
    if actual != tokens or any(not token for token in actual):
        raise CliError('回读图片数、页序或文件token不一致')
    if any(n.tag not in {'title', 'p', 'img'} for n in direct):
        raise CliError('回读含额外章节或非标准稿件块')


def publish(manifest_path, parent_token=None, runner=cli):
    path = Path(manifest_path).resolve()
    manifest = json.loads(path.read_text(encoding='utf-8'))
    state_path = path.parent/'publish-state.json'
    if state_path.is_symlink(): raise ValueError('禁止读取链接状态文件')
    state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.exists() else {'notes': {}}
    outputs = []
    # 先核查整批输入，避免在后篇缺图时才发现。
    for note in manifest['notes']:
        for image in note['images']:
            f = Path(image['path'])
            if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != image['sha256']:
                raise CliError('图片在整理后变化或丢失，请重新整理稿件')
    for note in manifest['notes']:
        fingerprint = hashlib.sha256(json.dumps(note, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        entry = state['notes'].setdefault(note['id'], {'fingerprint': fingerprint, 'images': []})
        if entry['fingerprint'] != fingerprint:
            raise CliError('已发布任务输入变化，请定向更新已有文档，不自动重建副本')
        if entry.get('pending') or entry.get('needs_reconcile'):
            raise CliError('上次写入结果不确定，先核对已有文档/图片再恢复，禁止自动重复写入')
        try:
            if not entry.get('document_id'):
                entry['pending'] = 'create'; save(state_path, state)
                args = ['docs', '+create', '--as', 'user', '--content', '-']
                if parent_token: args += ['--parent-token', parent_token]
                response = runner(args, content=note['content'])
                doc = response.get('document', {})
                if not doc.get('document_id') or not doc.get('url'):
                    raise CliError('创建响应缺少文档ID或URL，请核对实际结果')
                entry.update(document_id=doc['document_id'], url=doc['url'], pending=None)
                save(state_path, state)
            for image in note['images'][len(entry['images']):]:
                entry['pending'] = 'image-'+str(len(entry['images'])+1); save(state_path, state)
                file = Path(image['path'])
                response = runner(['docs', '+media-insert', '--as', 'user', '--doc', entry['document_id'], '--file', file.name], cwd=file.parent)
                if not response.get('file_token') or not response.get('block_id'):
                    raise CliError('插图响应缺少token/block_id，请核对实际结果')
                entry['images'].append({'file_token': response['file_token'], 'block_id': response['block_id']})
                entry['pending'] = None; save(state_path, state)
            response = runner(['docs', '+fetch', '--as', 'user', '--doc', entry['document_id']])
            doc = response.get('document', {})
            verify(doc.get('content', ''), note, [x['file_token'] for x in entry['images']])
            entry['verified'] = True; save(state_path, state)
            outputs.append({'title': note['document_title'], 'url': entry['url'], 'verified': True})
        except Exception as exc:
            if isinstance(exc,CliError) and is_document_quota_error(exc.error):
                entry.update(pending=None,needs_reconcile=False,status='blocked_document_quota',last_error={'code':exc.error['code'],'reason':'user file quota exceeded'})
            elif entry.get('pending'): entry['needs_reconcile'] = True
            save(state_path, state)
            raise
    return outputs


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('manifest'); ap.add_argument('--publish', action='store_true'); ap.add_argument('--check-cli', action='store_true'); ap.add_argument('--parent-token'); a = ap.parse_args()
    try:
        if a.check_cli or a.publish:
            if not shutil.which('lark-cli'):
                raise CliError('未安装lark-cli，请按references/feishu-delivery.md先安装并授权')
            # status有独立响应结构，交给Agent检查verified及user状态；不回显完整身份信息。
            auth = subprocess.run(['lark-cli', 'auth', 'status', '--json', '--verify'], capture_output=True, text=True, encoding='utf-8', timeout=30)
            status = json.loads(auth.stdout) if auth.returncode == 0 else {}
            # 当前CLI auth status响应顶层verified，兼容data包装。
            auth_data = status.get('data', status)
            user = auth_data.get('identities', {}).get('user', {})
            if auth.returncode or auth_data.get('verified') is not True or user.get('status') not in {'ready', 'logged_in'} or user.get('tokenStatus') not in {'valid', None}:
                raise CliError('飞书用户授权未确认可用，请按交付说明检查/完成授权')
        if a.publish:
            print(json.dumps({'documents': publish(a.manifest, a.parent_token)}, ensure_ascii=False))
        else:
            m = json.loads(Path(a.manifest).read_text(encoding='utf-8'))
            print(json.dumps({'published': False, 'notes': [{'title': n['document_title'], 'images': len(n['images'])} for n in m['notes']]}, ensure_ascii=False))
    except Exception as e:
        raise SystemExit(str(e))
