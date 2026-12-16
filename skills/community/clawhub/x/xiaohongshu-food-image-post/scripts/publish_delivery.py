# coding: utf-8
"""默认飞书；仅本次授权允许且飞书文件额度不足时改交钉钉。默认只预览。"""
import argparse
import json
from pathlib import Path
import publish_feishu
import publish_dingtalk


def publish(manifest,profile=None,feishu_publish=publish_feishu.publish,dingtalk_publish=publish_dingtalk.publish, *, allow_dingtalk_fallback=False):
    path=Path(manifest).resolve()
    try:return {'platform':'feishu','documents':feishu_publish(path)}
    except publish_feishu.CliError as error:
        if not allow_dingtalk_fallback or not publish_feishu.is_document_quota_error(error.error):raise
        source=json.loads(path.read_text(encoding='utf-8'))
        state_path=path.parent/'publish-state.json'
        state=json.loads(state_path.read_text(encoding='utf-8'))if state_path.exists()else {'notes':{}}
        complete=[];remaining=[]
        for note in source['notes']:
            saved=state['notes'].get(note['id'],{})
            if saved.get('verified'):
                complete.append({'title':note['document_title'],'url':saved['url'],'platform':'feishu','verified':True})
            else:remaining.append(note)
        fallback=path.parent/'dingtalk-fallback-manifest.json'
        if fallback.is_symlink(): raise ValueError('禁止写入链接')
        fallback.write_text(json.dumps({**source,'notes':remaining},ensure_ascii=False,indent=2),encoding='utf-8')
        docs=dingtalk_publish(fallback,profile=profile)if remaining else []
        return {'platform':'mixed'if complete else 'dingtalk','fallback_reason':'Feishu user file quota exceeded','documents':complete+[dict(d,platform='dingtalk')for d in docs]}


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('manifest');ap.add_argument('--dingtalk-profile');ap.add_argument('--allow-dingtalk-fallback', action='store_true', help='仅在本次用户明确允许钉钉交付时启用');ap.add_argument('--publish',action='store_true');a=ap.parse_args()
    if a.publish:print(json.dumps(publish(a.manifest,a.dingtalk_profile,allow_dingtalk_fallback=a.allow_dingtalk_fallback),ensure_ascii=False))
    else:print(json.dumps({'published':False,'primary':'feishu','fallback':'dingtalk on confirmed quota error' if a.allow_dingtalk_fallback else None},ensure_ascii=False))
