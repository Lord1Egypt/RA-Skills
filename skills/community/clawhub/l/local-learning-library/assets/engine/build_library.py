#!/usr/bin/env python3
"""One-way, local-only course conversion. Never writes to the source tree."""
from __future__ import annotations
import corrections
import branding
import learning_product
import argparse, concurrent.futures, csv, hashlib, html, json, os, re, shutil, statistics, subprocess, sys, threading, time, unicodedata
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from datetime import datetime
from zoneinfo import ZoneInfo
import pymupdf
import pypandoc, tempfile, zipfile
import markdown
from bs4 import BeautifulSoup
from PIL import Image
import reading_quality as quality
import reader_layout as reader
import reading_aids
import web_reading
import video_links

SRC = Path(os.environ.get('LEARNING_SOURCE', '.')).resolve()
OUT = Path(os.environ.get('LEARNING_OUTPUT', '.')).resolve()
WORK = Path(__file__).resolve().parent
VIDEO = video_links.VIDEO_SUFFIXES
DOCS = {'.pdf','.docx','.doc','.txt','.md'}
PICS = {'.jpg','.jpeg','.png','.gif','.webp','.svg'}
thread_state = threading.local()
print_lock = threading.Lock()

def now(): return datetime.now().astimezone().isoformat(timespec='seconds')
def log(s):
    with print_lock: print(now(),s,flush=True)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''): h.update(b)
    return h.hexdigest()
def relurl(target, origin): return quote(os.path.relpath(target,origin.parent).replace(os.sep,'/'),safe='/')
def escmd(s): return re.sub(r'([\\`*_{}\[\]<>])',r'\\\1',s)
def fingerprint(f):
    s=f.stat(); return [s.st_size,s.st_mtime_ns]
def kind(f):
    parts=f.relative_to(SRC).parts
    if (SRC/'.mineru-service.lock').exists() and len(parts)==3 and parts[0]=='blobs' and re.fullmatch(r'[0-9a-f]{2}',parts[1]) and re.fullmatch(r'[0-9a-f]{60,64}',parts[2]):return 'system'
    if f.name in {'.DS_Store','.mineru-service.lock'} or f.name.startswith('._'): return 'system'
    if any(x in f.name.lower() for x in ['.qkdownloading','.crdownload','.download','.partial']): return 'temporary'
    media=video_links.media_kind(f)
    if media:return media
    if f.suffix.lower() in DOCS: return 'document'
    if f.suffix.lower() in PICS: return 'image'
    return 'attachment'
def inventory():
    return [{'source':str(f.relative_to(SRC)),'kind':kind(f),'size':f.stat().st_size,'stat':fingerprint(f)} for f in sorted(SRC.rglob('*')) if f.is_file()]
def docpath(source):
    r=Path(source)
    return OUT/'docs'/r.parent/(r.stem+'--'+r.suffix[1:]+'.md')
def copy_once(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists() or dst.stat().st_size!=src.stat().st_size or sha(dst)!=sha(src): shutil.copy2(src,dst)
def textdecode(b):
    for enc in ['utf-8-sig','utf-16','gb18030']:
        try: return b.decode(enc),enc
        except UnicodeError: pass
    raise ValueError('Cannot decode source without replacement characters')
def helper_env():
    return {'PATH':'/usr/bin:/bin','HOME':str(WORK),'TMPDIR':str(WORK),'LANG':'en_US.UTF-8'}

def ocr(path):
    if not hasattr(thread_state,'ocr'):
        thread_state.ocr=subprocess.Popen([str(OCR_BINARY)],cwd=WORK,env=helper_env(),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    p=thread_state.ocr
    p.stdin.write(json.dumps({'path':str(path)})+'\n');p.stdin.flush()
    response=p.stdout.readline()
    if not response: raise RuntimeError('Apple Vision OCR worker exited')
    r=json.loads(response)
    if 'error' in r: raise RuntimeError(r['error'])
    return r['lines']
def convert(item):
    src=SRC/item['source'];md=docpath(item['source']);assets=md.parent/'images'/md.stem
    try:
        before=fingerprint(src);digest=sha(src)
        stamp=OUT/'reports'/'state'/(hashlib.sha256(item['source'].encode()).hexdigest()+'.json')
        if stamp.exists():
            old=json.loads(stamp.read_text())
            if old.get('sha256')==digest and (src.suffix.lower() not in {'.pdf','.txt'} or old.get('quality_version')==quality.VERSION) and md.exists() and all((OUT/x).exists() for x in old.get('assets',[])):
                old['cached']=True;return old
        md.parent.mkdir(parents=True,exist_ok=True);assets.mkdir(parents=True,exist_ok=True)
        original=OUT/'originals'/item['source'];copy_once(src,original)
        ext=src.suffix.lower();meta={}
        if ext=='.pdf':body,meta=quality.refine_pdf(src,md,assets,sys.modules[__name__],reuse_images=stamp.exists() and json.loads(stamp.read_text()).get('sha256')==digest)
        elif ext in {'.docx','.doc'}:
            use=src
            if ext=='.doc':
                if not ALLOW_DOC:raise ValueError('DOC 需用户确认 --allow-doc 和 macOS 隔离工具，或先另存为 DOCX')
                temp=Path(tempfile.mkdtemp(dir=WORK))
                office='/Applications/LibreOffice.app/Contents/MacOS/soffice'
                cmd=['/usr/bin/sandbox-exec','-p','(version 1)(allow default)(deny network*)',office,'-env:UserInstallation='+(temp/'profile').as_uri(),'--headless','--convert-to','docx','--outdir',str(temp),str(src)]
                proc=subprocess.run(cmd,cwd=WORK,env=helper_env(),capture_output=True,text=True,timeout=180)
                use=temp/(src.stem+'.docx')
                if proc.returncode or not use.exists(): raise RuntimeError(proc.stdout+proc.stderr)
                meta['legacy_conversion']='LibreOffice DOC → DOCX → Pandoc GFM'
            # Reject links to external media before extraction. Use the bundled
            # converter directly, ignoring PATH and PYPANDOC_PANDOC overrides.
            import xml.etree.ElementTree as ET
            with zipfile.ZipFile(use) as z:
                for part in z.namelist():
                    if part.startswith('/') or '..' in Path(part).parts or chr(92) in part:raise ValueError('DOCX 路径越界')
                    if part.endswith('.rels'):
                        for rel in ET.fromstring(z.read(part)):
                            target=unquote(rel.get('Target','')).strip()
                            if (rel.get('TargetMode','').lower()=='external' or urlsplit(target).scheme or target.startswith(('//',chr(92)))) and not rel.get('Type','').endswith('/hyperlink'):raise ValueError('拒绝外部 DOCX 资源')
            pandoc=Path(pypandoc.__file__).parent/'files'/('pandoc.exe' if os.name=='nt' else 'pandoc')
            body=subprocess.run([str(pandoc),'--sandbox','--from=docx','--to=gfm','--wrap=none','--extract-media='+str(assets),str(use)],cwd=WORK,env=helper_env(),check=True,capture_output=True,text=True,timeout=180).stdout
            # Pandoc may emit raw absolute paths or percent-encoded paths.
            body=body.replace(quote(str(assets),safe='/'),relurl(assets,md)).replace(str(assets),relurl(assets,md))
            from docx import Document
            source_doc=Document(use)
            # Pandoc consumes Word Title/Subtitle as metadata in fragment mode.
            from bs4 import BeautifulSoup
            import unicodedata
            textnorm=lambda t:''.join(x for x in unicodedata.normalize('NFKC',t).lower() if x.isalnum())
            visible=textnorm(BeautifulSoup(markdown.markdown(body,extensions=['tables','fenced_code']),'html.parser').get_text())
            missing_titles=[p.text for p in source_doc.paragraphs if p.style.name in {'Title','Subtitle'} and p.text.strip() and textnorm(p.text) not in visible]
            if missing_titles:body=''.join('# '+escmd(t)+'\n\n' for t in missing_titles)+body
            meta['source_images']=len(source_doc.inline_shapes)
            meta['source_paragraphs']=len(source_doc.paragraphs)
            meta['source_tables']=len(source_doc.tables)
        else:
            body,enc=textdecode(src.read_bytes());meta['encoding']=enc
            if ext=='.txt':
                body,quality_meta=quality.format_txt(body,src.name)
                meta.update(quality_meta)
        title=src.stem
        note=''
        if ext=='.pdf':note='> 本文含自动提取或 OCR 文字，可能有识别与阅读顺序误差。每页附原页图片，可核对截图、代码、表格和排版。\n\n'
        header=f'# {escmd(title)}\n\n[原始文件]({relurl(original,md)}) · [总目录]({relurl(OUT/"README.md",md)})\n\n{note}---\n\n'
        md.write_text(header+body,encoding='utf-8')
        if fingerprint(src)!=before:raise RuntimeError('Source changed during conversion; rerun required')
        result={**item,'status':'converted','sha256':digest,'markdown':str(md.relative_to(OUT)),'assets':[str(x.relative_to(OUT)) for x in assets.rglob('*') if x.is_file()],'characters':len(body),'cached':False,**meta}
        stamp.parent.mkdir(parents=True,exist_ok=True);stamp.write_text(json.dumps(result,ensure_ascii=False,indent=2))
        log('完成 '+item['source']);return result
    except Exception as e:
        log('失败 '+item['source']+': '+str(e))
        return {**item,'status':'failed','error':str(e)}

CSS='''
:root{color-scheme:light;--ink:#233229;--accent:#22694d;--muted:#68756b;--line:#e1e7df}*{box-sizing:border-box}body{margin:0;background:#f4f6f0;color:var(--ink);font:16px/1.85 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}header{background:#fff;border-bottom:1px solid var(--line);padding:24px 5vw;position:relative}header small{letter-spacing:2px;color:var(--muted)}header h1{margin:4px 0;font-size:clamp(24px,3vw,36px)}header p{margin:4px 0;color:var(--muted)}.layout{display:grid;grid-template-columns:260px minmax(0,960px);gap:28px;max-width:1330px;margin:auto;padding:30px 24px}aside{font-size:14px;position:sticky;top:20px;max-height:90vh;overflow:auto;align-self:start}aside a{display:block;padding:5px 10px;border-left:2px solid var(--line)}aside .active{font-weight:bold;border-color:var(--accent);background:#e5eee2}main{min-width:0;background:white;border:1px solid var(--line);border-radius:12px;padding:35px 44px;overflow-wrap:anywhere}main h1{font-size:27px;line-height:1.5}main h2{font-size:23px;border-bottom:1px solid var(--line);padding-bottom:8px;margin-top:38px}main h3{font-size:19px;margin-top:25px}img{max-width:100%;height:auto}table{border-collapse:collapse;display:block;overflow-x:auto;max-width:100%;font-size:14px}td,th{padding:8px 12px;border:1px solid var(--line)}th{background:#f0f5ed}pre{background:#f5f7f3;padding:18px;border-radius:7px;overflow-x:auto;white-space:pre-wrap;font-size:14px;line-height:1.7}code{font-family:ui-monospace,SFMono-Regular,monospace}blockquote{margin-left:0;border-left:3px solid #b4c8a9;background:#f4f7ef;padding:10px 18px;color:#52604e}details{border:1px solid var(--line);border-radius:6px;padding:10px 16px;margin:18px 0}summary{cursor:pointer;color:var(--accent)}details img{display:block;margin:15px auto}.badge{display:inline-block;background:#e5eee2;padding:2px 10px;border-radius:12px;font-size:13px;color:#3f6143}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:14px;margin:24px 0}.card{border:1px solid var(--line);border-radius:9px;padding:18px;background:#fafbf7}.card strong{display:block;font-size:26px}footer{color:var(--muted);font-size:13px;margin-top:30px}.toc{background:#f8faf5;padding:14px;border-radius:8px}.toc a{display:block;font-size:14px;padding:3px 0}@media(max-width:850px){.layout{grid-template-columns:1fr;padding:12px}aside{position:static;max-height:230px}main{padding:22px}header{padding:20px}}
'''

CSS += '.nav-course{border:0;border-bottom:1px solid var(--line);padding:6px 0;margin:5px 0}.nav-course summary{font-weight:600;padding:5px 8px}.nav-course a{margin-left:10px}main h5{font-size:13px;font-weight:400;color:var(--muted);margin-top:45px;padding-top:15px;border-top:1px solid var(--line)}main img{border-radius:5px}'

def site_build(results,items):
    reports=OUT/'reports';reports.mkdir(exist_ok=True)
    good=[x for x in results if x['status']=='converted']
    mapping={str(OUT/x['markdown']):OUT/'site'/Path(x['markdown']).relative_to('docs').with_suffix('.html') for x in good}
    mdindex=OUT/'README.md';index=OUT/'开始阅读.html';mapping[str(mdindex)]=index
    all_mds=[]
    groups={}
    for r in good:groups.setdefault(str(Path(r['source']).parent),[]).append(r)
    videos=video_links.video_rows(items)
    for video in videos:groups.setdefault(str(Path(video['source']).parent),[])
    courses=reader.prepare_courses(groups,sys.modules[__name__],videos)
    for course in courses.values():
        mapping[str(course['md'])]=course['html'];all_mds.append(course['md'])
    by_source={r['source']:r for r in good}
    by_md={str(OUT/r['markdown']):r for r in good}
    neighbors=reader.reading_neighbors(good)
    related={r['source']:{} for r in good}
    exact={}
    for r in good:exact.setdefault(quality.lesson_key(r['source']),[]).append(r)
    for rs in exact.values():
        for r in rs:
            related[r['source']].update({x['source']:x for x in rs if x!=r})
    for rs in groups.values():
        for bundle in quality.bundles(rs):
            for r in bundle['items']:
                related[r['source']].update({x['source']:x for x in bundle['items'] if x!=r})
    for r in good:
        md=OUT/r['markdown'];body=md.read_text()
        body=re.sub(r'\n<!-- codex-related:start -->.*?<!-- codex-related:end -->\n?', '',body,flags=re.S)
        if related[r['source']]:
            body+='\n<!-- codex-related:start -->\n## 同课资料\n\n'
            for other in related[r['source']].values():
                body+=f"- [{quality.material_label(other)} · {Path(other['source']).stem}]({relurl(OUT/other['markdown'],md)})\n"
            body+='\n<!-- codex-related:end -->\n'
        md.write_text(body)
    for group,rs in sorted(groups.items(),key=lambda x:reader.chapter_order(x[0])):
        chapter=OUT/'docs'/group/'_章节目录.md';chapter.parent.mkdir(parents=True,exist_ok=True)
        mapping[str(chapter)]=OUT/'site'/group/'_章节目录.html'
        contents=quality.chapter_markdown(group,rs,chapter,sys.modules[__name__],reader.display_title)
        selected_videos=video_links.in_group(videos,group)
        if selected_videos:
            contents+='\n<section class="local-videos" id="local-videos"><h2>本目录视频（'+str(len(selected_videos))+'）</h2><p>'+html.escape(video_links.NOTICE)+'</p>'+video_links.help_html()+video_links.video_table(selected_videos,sys.modules[__name__])+'</section>\n'
        chapter.write_text(contents,encoding='utf-8');all_mds.append(chapter)
    assets=[x for x in items if x['kind'] in {'image','attachment'}]
    gallery=OUT/'docs'/'_图片与附件.md';gbody='# 图片与附件\n\n[总目录](../README.md)\n\n'
    for r in assets:
        dst=OUT/'attachments'/r['source']
        gbody+=f'## {escmd(r["source"])}\n\n'
        if r['kind']=='image':gbody+=f'![{Path(r["source"]).stem}]({relurl(dst,gallery)})\n\n'
        else:gbody+=f'[打开附件]({relurl(dst,gallery)})\n\n'
    gallery.write_text(gbody,encoding='utf-8');all_mds.append(gallery)
    mapping[str(gallery)]=OUT/'site'/'_图片与附件.html'
    video_index=video_links.write_index(videos,sys.modules[__name__])
    mapping[str(video_index)]=OUT/'全部视频链接.html';all_mds.append(video_index)
    task_guide,task_routes=learning_product.prepare(OUT,good,sys.modules[__name__])
    mapping[str(task_guide)]=OUT/'按任务找资料.html';all_mds.append(task_guide)
    mdindex.write_text(reader.homepage(courses,gallery,sys.modules[__name__]),encoding='utf-8')
    all_mds += [OUT/r['markdown'] for r in good]+[mdindex]
    for rp in reports.glob('*.md'):
        mapping[str(rp)]=OUT/'site'/'_报告'/rp.with_suffix('.html').name;all_mds.append(rp)
    stylesheet=OUT/'site/_资源/阅读.css';stylesheet.parent.mkdir(parents=True,exist_ok=True)
    stylesheet.write_text(CSS+reader.CSS+reading_aids.CSS+web_reading.CSS+video_links.CSS+corrections.CSS+learning_product.CSS,encoding='utf-8')
    branding.write_assets(OUT)
    web_reading.write_assets(OUT)
    corrections.write(OUT,good,stylesheet,sys.modules[__name__])
    learning_product.write_assets(OUT,sys.modules[__name__],stylesheet)
    search_index=[]
    reading_aid_stats=[]
    for md in all_mds:
        target=mapping[str(md)];target.parent.mkdir(parents=True,exist_ok=True)
        rendered=markdown.markdown(md.read_text().replace('<details>','<details markdown="1">'),extensions=['tables','fenced_code','toc','md_in_html','sane_lists'])
        soup=BeautifulSoup(rendered,'html.parser')
        # Only passive document markup may pass into the reader. Controls,
        # scripts and CSS are supplied separately by the bundled templates.
        allowed=set("a img p div span article section nav h1 h2 h3 h4 h5 h6 ul ol li dl dt dd br hr blockquote pre code kbd samp var em i strong b del s u ins mark sup sub small abbr table thead tbody tfoot tr td th caption details summary figure figcaption button".split())
        if md==mdindex:allowed.update(('form','label','input'))
        attrs=set("id class title alt colspan rowspan start open lang dir aria-label".split())
        for el in list(soup.find_all(True)):
            if el.name not in allowed:
                el.unwrap()
                continue
            keep=attrs.copy()
            if md==mdindex and el.name in ('form','label','input'):
                keep.update('for type name placeholder required role'.split())
                if el.name=='form':
                    keep.update(('action','method'))
                    el['action']='搜索.html'
                    el['method']='get'
            if el.name=='a':keep.add('href')
            if el.name=='img':keep.add('src')
            if str(md) not in by_md:
                keep.update('data-copy-folder data-video-play data-video-folder data-learning-home data-learning-latest data-learning-description data-task-source type'.split())
            el.attrs={k:v for k,v in el.attrs.items() if k in keep}
            for attr in ['href','src']:
                if not el.has_attr(attr):continue
                link=el.attrs.pop(attr)
                try:u=urlsplit(link)
                except ValueError:continue
                path=unquote(u.path)
                if u.netloc or '\\' in path or any(ord(c)<32 for c in path):continue
                if u.scheme:
                    if u.scheme=='file' and attr=='href' and (video_links.allowed_folder_link(el,link,sys.modules[__name__]) or video_links.allowed_video_link(el,link,sys.modules[__name__])):el[attr]=link
                    continue
                if not path:
                    if attr=='href' and u.fragment:el[attr]='#'+u.fragment
                    continue
                if Path(path).is_absolute():continue
                absolute=Path(os.path.abspath(md.parent/path))
                if not absolute.is_relative_to(OUT):continue
                destination=mapping.get(str(absolute),absolute)
                if attr=='src' and (destination.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.gif'} or not any(destination.is_relative_to(OUT/d) for d in ('docs','attachments'))):continue
                if destination.is_relative_to(OUT/'attachments') and destination.suffix.lower() not in {'.jpg','.jpeg','.png','.webp','.gif','.txt','.pdf','.docx','.doc'}:continue
                el[attr]=relurl(destination,target)+('#'+u.fragment if u.fragment else '')
            if el.name=='img' and not el.has_attr('src'):
                el.replace_with('［离线版未载入图片：'+str(el.get('alt',''))+'］')
        for img in soup.find_all('img'):
            # Word's inch-based width/height distorts images in a narrow column.
            reader.normalize_image_layout(img)
            img['loading']='lazy'
            if img.get('src') and img.parent.name!='a':
                zoom=soup.new_tag('a',href=img['src'],target='_blank',rel='noopener',title='点击打开原图，可放大查看')
                img.wrap(zoom)
        for pre in soup.find_all('pre'):
            code=pre.find('code')
            classes=code.get('class',[]) if code else []
            if (classes and 'language-text' not in classes) or re.search(r'[├└┌┐│⎿]',pre.get_text()):
                pre['style']='white-space:pre;overflow-x:auto'
        row=by_md.get(str(md))
        reader.decorate_article(soup,row)
        reader.decorate_source_folder(soup,row,OUT)
        is_course=any(c['md']==md for c in courses.values())
        if md==mdindex:reader.cardify(soup,'h3')
        elif is_course:reader.cardify(soup,'h2')
        has_toc=reader.inject_toc(soup,bool(row) or md==gallery)
        aid=reading_aids.decorate(soup,row,target,sys.modules[__name__])
        if aid:reading_aid_stats.append(aid)
        if row:
            supplement_rows=list(related.get(row['source'],{}).values())
            supplement_rows += [r for r in good if r['source']!=row['source'] and Path(r['source']).parent==Path(row['source']).parent and '补充' in Path(r['source']).name and r not in supplement_rows]
            supplements=[{'href':relurl(mapping[str(OUT/r['markdown'])],target),'title':reader.display_title(r['source']),'relation':'同目录补充，具体适用位置请核对' if '补充' in Path(r['source']).name else '同课资料，可相互对照'} for r in supplement_rows]
            learning_product.decorate_quality(soup,row,supplements)
        blocks=web_reading.decorate(soup,row,target,sys.modules[__name__])
        reader.group_reading_tools(soup)
        corrections.decorate(soup,row,target,sys.modules[__name__])
        if md==mdindex:
            toolbar=soup.select_one('.reader-toolbar')
            if toolbar:toolbar.decompose()
            summary=soup.new_tag('p',attrs={'class':'library-summary'})
            summary.string=f'{len(good)} 份文档 · {sum(r.get("page_count",0) for r in good)} 页 PDF · {len(videos)} 个视频 · {len(assets)} 份图片与附件'
            if soup.h1:soup.h1.insert_after(summary)
        if row:search_index.append({"title":reader.display_title(row["source"]),"source":row["source"],"path":relurl(target,OUT/"搜索.html"),"blocks":blocks})
        current_group=None
        if row or md.name=='_章节目录.md':current_group=str(md.parent.relative_to(OUT/'docs'))
        if row:video_links.decorate(soup,videos,current_group,sys.modules[__name__],collapsed=True)
        reader.apply_link_targets(soup,target,OUT)
        current_root=quality.display_group(current_group)[0] if current_group is not None else next((root for root,c in courses.items() if c['md']==md),None)
        nav=quality.navigation(groups,mapping,target,index,gallery,sys.modules[__name__],current_group,courses,current_root)
        crumbs=reader.breadcrumbs(md,target,row,current_group,courses,mapping,sys.modules[__name__])
        mobile='<nav class="mobile-actions"><a href="#course-directory">切换课次</a>'+('<a href="#article-toc">本文目录</a>' if has_toc else '')+'</nav>'
        page_links=reader.pager(row,neighbors,by_source,mapping,target,courses,sys.modules[__name__])
        title=soup.h1.get_text() if soup.h1 else md.stem
        correction_scripts=''.join(f'<script src="{relurl(OUT/"site/_资源"/name,target)}?v={sha(OUT/"site/_资源"/name)[:12]}" defer></script>' for name in ['纠错核心.js','纠错标记.js']) if row else ''
        learning_scripts=''.join(f'<script src="{relurl(OUT/"site/_资源"/name,target)}?v={sha(OUT/"site/_资源"/name)[:12]}" defer></script>' for name in ['学习核心.js','续读.js']) if row or md==mdindex else ''
        outline=soup.find(id='article-toc')
        outline_html=''
        if outline:
            outline.extract()
            outline_html=f'<aside class="article-outline" aria-label="本文目录"><button class="outline-close" type="button">关闭目录</button>{outline}</aside>'
        toolbar=soup.select_one('.reader-toolbar')
        toolbar_html=str(toolbar.extract()) if toolbar else ''
        sticky=f'<div class="sticky-reading-tools">{crumbs}{toolbar_html}</div>'
        body=str(soup)
        page_header=f'<header class="reading-header"><a class="brand-link" href="{relurl(index,target)}">本地学习资料库</a><span>本地阅读</span></header>'
        target.write_text(f'<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{branding.head(OUT,target)}<title>{html.escape(title)} · 本地教程</title><link rel="stylesheet" href="{relurl(stylesheet,target)}"></head><body id="top">{page_header}<div class="layout{' with-outline' if has_toc else ''}"><aside id="course-directory"><a class="mobile-back" href="#top">↑ 回到正文顶部</a>{nav}</aside><main>{sticky}{mobile}{body}{page_links}<footer>本地整理于 {now()} · 自动转换内容请结合原件核对</footer></main>{outline_html}</div><a class="back-top" href="#top" aria-label="返回顶部">↑</a><script src="{relurl(OUT/"site/_资源/阅读.js",target)}?v={sha(OUT/"site/_资源/阅读.js")[:12]}" defer></script>{correction_scripts}{learning_scripts}</body></html>',encoding='utf-8')

    learning_product.resolve_tasks(OUT,task_routes,search_index)
    metrics=web_reading.write_search(OUT,search_index,stylesheet)
    (OUT/'reports/全文搜索清单.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2))
    shutil.copy2(index,OUT/'index.html')
    (OUT/'reports/阅读辅助清单.json').write_text(json.dumps(reading_aid_stats,ensure_ascii=False,indent=2))

