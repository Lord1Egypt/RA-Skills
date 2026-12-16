# coding: utf-8
"""飞书文档额度不足时，用dws逐篇写入同格式钉钉稿件并回读。默认仅预览。"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path


def paragraph(text, bold=False):
    attrs={'data-type':'leaf'}
    if bold:attrs['bold']=True
    return ['p',{},['span',{'data-type':'text'},['span',attrs,text]]]


def paragraphs(note):
    return ['标题：',note['title'],'正文：']+[x for x in note['body'].splitlines()if x.strip()]+[' '.join('#'+t for t in note['tags']),'图片：']


def document(note):
    lines=paragraphs(note)
    # JSONML保留文字中的#，避免Markdown把第一枚话题错误当成一级标题。
    return ['root',{}]+[paragraph(t,t in {'标题：','正文：','图片：'})for t in lines]


def parse_json_output(output):
    try:return json.loads(output)
    except ValueError:
        decoder=json.JSONDecoder()
        for m in re.finditer(r'(?m)^\s*\{',output):
            try:return decoder.raw_decode(output[m.start():].lstrip())[0]
            except ValueError:continue
    raise RuntimeError('dws返回非JSON，请核对远端状态，不自动重复写入')


def run_cli(args,content=None,profile=None):
    argv=['dws',*args,'--format','json']
    if profile:argv+=['--profile',profile]
    r=subprocess.run(argv,input=content,capture_output=True,text=True,encoding='utf-8',timeout=120)
    value=parse_json_output(r.stdout or r.stderr)
    if r.returncode or value.get('ok')is False or value.get('success')is False:
        error=value.get('error',{})
        raise RuntimeError('dws失败：'+json.dumps(error,ensure_ascii=False)+'；先按真实错误处理，不自动重试写入')
    return value


def walk(node):
    if isinstance(node,list):
        if node and isinstance(node[0],str):yield node
        for child in node[2:]:yield from walk(child)


def text_of(node):
    if isinstance(node,str):return node
    if isinstance(node,list):return ''.join(text_of(c)for c in node[2:])
    return ''


def verify(response,note):
    data=response.get('data',response)
    if data.get('title')!=note['document_title']:raise RuntimeError('钉钉回读文档名不符')
    tree=data.get('jsonml')
    if isinstance(tree,str):tree=json.loads(tree)
    if not isinstance(tree,list)or tree[0]!='root':raise RuntimeError('缺少完整JSONML回读')
    actual=[text_of(c)for c in tree[2:]if isinstance(c,list)and c[0]=='p'and text_of(c)]
    if actual!=paragraphs(note):raise RuntimeError('钉钉回读标题、正文、标签或字段顺序不一致')
    images=[c for c in walk(tree)if c[0]=='img']
    if len(images)!=len(note['images'])or any(not c[1].get('src')for c in images):raise RuntimeError('钉钉回读图片缺失')
    if any(c[0].startswith('h')for c in tree[2:]if isinstance(c,list)):raise RuntimeError('标准稿件出现多余标题块')
    return {'images':len(images),'text_verified':True}


def save(path, data):
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
    Path(stream.name).replace(path)


def publish(manifest,state_path=None,profile=None,runner=run_cli):
    path=Path(manifest).resolve();notes=json.loads(path.read_text(encoding='utf-8'))['notes']
    state_path=Path(state_path)if state_path else path.parent/'dingtalk-publish-state.json'
    if state_path.is_symlink() or state_path.suffix.lower() != '.json': raise ValueError('请选择单独的 JSON 状态文件')
    state=json.loads(state_path.read_text(encoding='utf-8'))if state_path.exists()else {'notes':{}}
    outputs=[]
    for note in notes:
        for image in note['images']:
            f=Path(image['path'])
            if not f.is_file()or hashlib.sha256(f.read_bytes()).hexdigest()!=image['sha256']:raise RuntimeError('成品图片变化或丢失，先重新整理')
        fingerprint=hashlib.sha256(json.dumps(note,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
        entry=state['notes'].setdefault(note['id'],{'images':[],'fingerprint':fingerprint})
        if entry.get('fingerprint',fingerprint)!=fingerprint:raise RuntimeError('已存在文档输入变化，请定向更新，不自动新建')
        entry['fingerprint']=fingerprint
        if entry.get('pending'):raise RuntimeError('上次写入结果未确认，先核对已有文档与图片')
        try:
            if not entry.get('node_id'):
                entry['pending']='create';save(state_path,state)
                response=runner(['doc','+create','--name',note['document_title'],'--doc-format','jsonml','--content','-'],content=json.dumps(document(note),ensure_ascii=False),profile=profile)
                data=response.get('data',response);result=data.get('result',data)
                node=data.get('nodeId')or result.get('nodeId');url=result.get('docUrl')or data.get('docUrl')
                if not node or not url:raise RuntimeError('缺少钉钉创建响应的nodeId/docUrl')
                entry.update(node_id=node,url=url,pending=None);save(state_path,state)
            for image in note['images'][len(entry['images']):]:
                entry['pending']='image-'+str(len(entry['images'])+1);save(state_path,state)
                # 用户已授权完整图文交付，媒体写入确认在此兑现；不用于越权发送或修改其他文档。
                response=runner(['doc','+media-insert','--node',entry['node_id'],'--file',image['path'],'--yes'],profile=profile)
                if response.get('success')is not True and response.get('ok')is not True:raise RuntimeError('图片插入未确认成功')
                entry['images'].append({'path':image['path'],'index':response.get('index')});entry['pending']=None;save(state_path,state)
            response=runner(['doc','+fetch','--node',entry['node_id'],'--detail','full'],profile=profile)
            checked=verify(response,note);entry.update(status='verified',checks=checked);save(state_path,state)
            outputs.append({'title':note['document_title'],'url':entry['url'],'images':checked['images'],'verified':True})
        except Exception:
            entry['status']='needs_reconcile'if entry.get('pending')else 'needs_check';save(state_path,state);raise
    return outputs


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('manifest');ap.add_argument('--state');ap.add_argument('--profile');ap.add_argument('--publish',action='store_true');a=ap.parse_args()
    if a.publish:
        if not shutil.which('dws'):raise SystemExit('未安装dws，请先按references/dingtalk-delivery.md配置')
        print(json.dumps({'documents':publish(a.manifest,a.state,a.profile)},ensure_ascii=False))
    else:
        print(json.dumps({'published':False,'notes':[n['document_title']for n in json.loads(Path(a.manifest).read_text(encoding='utf-8'))['notes']]},ensure_ascii=False))
