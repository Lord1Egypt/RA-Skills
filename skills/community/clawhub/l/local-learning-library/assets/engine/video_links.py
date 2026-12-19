"""Local video links and directory index; videos are never copied."""
from pathlib import Path
from urllib.parse import urlsplit, unquote
import html, re, shlex
from bs4 import BeautifulSoup
import reading_quality as quality

VIDEO_SUFFIXES={'.mp4','.mov','.mkv','.avi','.webm','.m4v','.flv','.wmv','.mpeg','.mpg','.m2ts'}

def media_kind(file):
    name=file.name.lower()
    if any(x in name for x in ['.qkdownloading','.crdownload','.download','.partial']):
        return 'temporary' if re.search(r'\.(mp4|ts|mov|mkv|avi|webm|m4v|flv|wmv|mpeg|mpg|m2ts)(?:\.|$)',name) else None
    if file.suffix.lower() in VIDEO_SUFFIXES:return 'video'
    if file.suffix.lower()=='.ts':
        with file.open('rb') as stream:sample=stream.read(8192)
        if any(all(sample[i+j*188]==0x47 for j in range(4)) for i in range(min(188,len(sample)-564))):return 'video'
    return None

def scan_inventory(source):
    result=[]
    for file in sorted(source.rglob('*')):
        if file.is_file():
            kind=media_kind(file)
            if kind:result.append({'source':str(file.relative_to(source)),'kind':kind,'size':file.stat().st_size})
    return result

def audit_video_index(root,source,items,soups):
    errors=[];live=video_rows(scan_inventory(source));recorded=video_rows(items)
    if {(r['source'],r['kind']) for r in live}!={(r['source'],r['kind']) for r in recorded}:
        errors.append({'video_inventory_outdated':'视频列表已变化，请重新生成目录'})
    groups=sorted({str(Path(r['source']).parent) for r in live},key=quality.natural_key)
    def expected(rows):return [(Path(r['source']).name,(source/r['source']).parent.as_uri()+'/',r['state'],(source/r['source']).as_uri() if r['kind']=='video' else '') for r in rows]
    def actual(page,selector):
        soup=soups.get(page.resolve())
        if soup is None:return []
        values=[]
        for row in soup.select(selector):
            cells=row.find_all('td');a=row.select_one('a[data-video-folder]')
            play=row.select_one('a[data-video-play]')
            values.append((cells[0].get_text(),a.get('href','') if a else '',cells[1].get_text(),play.get('href','') if play else '') if len(cells)>=2 else ('','','',''))
        return values
    flat=[r for group in groups for r in in_group(live,group)]
    entries=actual(root/'全部视频链接.html','main .video-table tbody tr')
    if entries!=expected(flat):errors.append({'video_index_coverage_or_order':True})
    for group in groups:
        if actual(root/'site'/group/'_章节目录.html','#local-videos .video-table tbody tr')!=expected(in_group(live,group)):
            errors.append({'video_chapter_coverage_or_order':group})
    return {'video_files':sum(r['kind']=='video' for r in live),'downloads':sum(r['kind']=='temporary' for r in live),'video_directories':len(groups),'video_index_entries':len(entries),'errors':errors}

NOTICE = '点击视频标题，在新标签页打开本地视频播放；也可点击“打开所在目录”查看对应文件夹。视频仍保留在原教程目录。'
HELP = ('本地阅读请双击项目HTML打开；视频链接使用本机文件路径，网页服务可能阻止访问本地文件。MP4通常可直接播放，TS等格式或编码可能需要用本机播放器打开。若播放或目录链接被拦截，请复制目录路径，'
        '或在项目文件夹中双击“打开视频所在目录.command”，从列表选择视频后在 Finder 打开目录。'
        '链接仅适用于这台电脑，原视频文件夹需保留原位。文件存在不代表已验证下载完整或可播放。')

def help_html():
    return '<details class="video-folder-help"><summary>视频或目录链接打不开时</summary><p>'+html.escape(HELP)+'</p></details>'

def video_rows(items):
    rows=[]
    for item in items:
        temporary=item['kind']=='temporary'
        name=item['source'].lower()
        if item['kind']!='video' and not (temporary and re.search(r'\.(mp4|ts|mov|mkv|avi|webm|m4v|flv|wmv|mpeg|mpg|m2ts)(?:\.|$)',name)):
            continue
        rows.append({**item,'state':'下载中' if temporary else '文件存在'})
    def order(row):
        name=re.sub(r'\s+','',row['source'])
        for word,number in [('上','0'),('中','1'),('下','2')]:
            name=re.sub(word+r'(?=[）)\.]|$)','段'+number,name)
        return quality.natural_key(name)
    return sorted(rows,key=order)

def in_group(rows,group):
    return [r for r in rows if str(Path(r['source']).parent)==group]

def video_table(rows,b):
    text='<div class="video-table"><table><thead><tr><th>视频文件</th><th>状态</th><th>所在目录</th></tr></thead><tbody>'
    for row in rows:
        file=b.SRC/row['source'];folder=file.parent
        state=row['state'] if file.is_file() else '文件缺失'
        # Keep original punctuation in the URL; do not decode &#47; in file names.
        url=folder.as_uri()+'/'
        title=html.escape(Path(row['source']).name)
        if row['kind']=='video' and file.is_file():
            title=f'<a data-video-play="1" href="{html.escape(file.as_uri(),quote=True)}" target="_blank" rel="noopener" title="点击打开视频（新标签页）">{title}</a>'
        text+='<tr><td>'+title+'</td><td>'+state+'</td><td>'
        text+=f'<a data-video-folder="1" href="{html.escape(url,quote=True)}" target="_blank" rel="noopener">打开所在目录</a> '
        text+=f'<button type="button" data-copy-folder="{html.escape(str(folder),quote=True)}">复制目录路径</button></td></tr>'
    return text+'</tbody></table></div>'

def allowed_folder_link(el,url,b):
    if el.name!='a' or el.get('data-video-folder')!='1':return False
    u=urlsplit(url)
    if u.scheme!='file' or u.netloc or u.query or u.fragment:return False
    path=Path(unquote(u.path)).resolve();source=b.SRC.resolve()
    return path.is_relative_to(source) and path.is_dir()

def allowed_video_link(el,url,b):
    if el.name!='a' or el.get('data-video-play')!='1':return False
    u=urlsplit(url)
    if u.scheme!='file' or u.netloc or u.query or u.fragment:return False
    path=Path(unquote(u.path)).resolve()
    return path.is_relative_to(b.SRC.resolve()) and path.is_file() and media_kind(path)=='video'

def finder_launcher(rows,b):
    # Uses macOS built-ins. No Python/runtime/server or protocol registration.
    def apple(s):return '"'+s.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n').replace('\r','\\r')+'"'
    labels=[Path(r['source']).name+' — '+str(Path(r['source']).parent) for r in rows]
    script='choose from list {'+', '.join(apple(x) for x in labels)+'} with title "打开视频所在目录" with prompt "选择视频：在 Finder 打开其所在目录（不会播放视频）" OK button name "打开目录" cancel button name "取消"'
    text='#!/bin/zsh\n# Generated local Finder entry; source videos are never modified.\n'
    text+='choice=$(/usr/bin/osascript -e '+shlex.quote(script)+') || exit 0\n[[ "$choice" == "false" ]] && exit 0\ncase "$choice" in\n'
    for label,row in zip(labels,rows):
        text+=shlex.quote(label)+')\n  /usr/bin/open '+shlex.quote(str((b.SRC/row['source']).parent))+'\n  ;;\n'
    return text+'esac\n'

def write_index(rows,b):
    origin=b.OUT/'全部视频链接.md'
    ready=sum(r['kind']=='video' for r in rows)
    text='# 全部视频链接\n\n[回到课程首页](README.md)\n\n'+NOTICE+'\n\n'
    text+=f'共 **{len(rows)}** 个文件条目、**{len({str(Path(r["source"]).parent) for r in rows})}** 个目录：视频文件 **{ready}** 个，下载中 **{len(rows)-ready}** 个。\n\n'+help_html()+'\n\n'
    text+='<details><summary>原视频根目录</summary><p>'+html.escape(str(b.SRC))+'</p></details>\n\n'
    previous=()
    for group in sorted({str(Path(r['source']).parent) for r in rows},key=quality.natural_key):
        parts=Path(group).parts
        for level,part in enumerate(parts):
            if previous[:level+1]!=parts[:level+1]:text+='\n'+'#'*(min(level+2,6))+' '+b.escmd(part)+'\n\n'
        previous=parts
        chapter=b.OUT/'docs'/group/'_章节目录.md'
        text+=f'[本目录课程资料]({b.relurl(chapter,origin)})\n\n'+video_table(in_group(rows,group),b)+'\n\n'
        text+='<details><summary>原目录完整路径</summary><p>'+html.escape(str(b.SRC/group))+'</p></details>\n\n'
    origin.write_text(text)
    launcher=b.OUT/'打开视频所在目录.command';launcher.write_text(finder_launcher(rows,b));launcher.chmod(0o755)
    return origin

def decorate(soup,rows,group,b,collapsed=False):
    selected=in_group(rows,group)
    if not selected:return
    box=soup.new_tag('section',attrs={'id':'local-videos','class':'local-videos'})
    content=f'<h2>本目录视频（{len(selected)}）</h2><p>'+html.escape(NOTICE)+'</p>'+help_html()+video_table(selected,b)
    if collapsed:content=f'<details><summary>本目录视频（{len(selected)}）：点击标题播放</summary>{content}</details>'
    fragment=BeautifulSoup(content,'html.parser')
    for child in list(fragment.contents):box.append(child)
    soup.append(box)

CSS='''
.local-videos{margin:28px 0;padding-top:18px;border-top:1px solid var(--line)}
.video-table{overflow-x:auto;max-width:100%;margin:12px 0}
.video-table table{width:100%;table-layout:fixed}.video-table td{overflow-wrap:anywhere}
.video-table th:first-child{width:46%}.video-table th:nth-child(2){width:16%}
.video-table button{margin:6px 0;font-size:13px;white-space:normal}
.video-table [data-copy-folder]{display:none}
.has-reader .video-table [data-copy-folder]{display:inline-block}
'''
