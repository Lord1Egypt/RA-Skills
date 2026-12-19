"""Conservative layout cleanup. All OCR observations remain in the local audit cache."""
from __future__ import annotations
import hashlib, html, json, re, statistics, unicodedata
from pathlib import Path
from urllib.parse import quote
import cache_io
import numpy as np
from PIL import Image
from scipy import ndimage

VERSION=3
def esc(s):return re.sub(r'([\\`*_{}\[\]<>])',r'\\\1',s)
def top(x):return 1-x['y']-x['h']
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if c.isalnum())
def fence(text,language='text'):
    tick='`'*max(3,max([len(x) for x in re.findall(r'`+',text)] or [0])+1)
    return f'{tick}{language}\n{text.rstrip(chr(10)+chr(13))}\n{tick}'

def chrome_evidence(lines):
    # New sources have no reviewed evidence that a sidebar is disposable.
    return False

def filter_chrome(lines,sidebar):
    body=[];removed=[];header=chrome_evidence(lines)
    for x in lines:
        reason=None
        if sidebar and x['x']+x['w']/2<.295:reason='页面左侧导航栏'
        elif header and top(x)<.07:reason='页面顶部工具栏'
        elif header and top(x)<.13 and re.fullmatch(r'[\d,，]+\s*人学过',x['text']):reason='页面学习人数'
        if reason:removed.append({**x,'reason':reason})
        else:body.append(x)
    return body,removed

def semantic_heading(text,height,median,isolated):
    t=text.strip(' |｜「」')
    if not (2<len(t)<80) or re.search(r'[;{}=]|https?://',t):return False
    if re.match(r'^\d+\.\d{2,}',t):return False
    numbered=bool(re.match(r'^(?:[一二三四五六七八九十百]+[、，]|第[一二三四五六七八九十\d]+(?:[章节步]|个不同)|\d{1,2}[、．.]\s*[^\d]|0\d\s*[^\d]|Section\s+\d)',t,re.I))
    return (numbered and isolated) or (height>median*1.25 and isolated and not re.search(r'[。；]$',t))

def detect_figures(image,content_left=0):
    """Only large filled regions; thin body text is removed by morphology."""
    small=image.copy();small.thumbnail((720,1100));a=np.array(small.convert('RGB'))
    mask=np.min(a,axis=2)<249
    if content_left:mask[:,:int(content_left*small.width)]=False
    # Opening erases individual glyphs; broad screenshot backgrounds survive.
    mask=ndimage.binary_opening(mask,structure=np.ones((3,3)))
    mask=ndimage.binary_closing(mask,structure=np.ones((5,5)))
    labels,count=ndimage.label(mask)
    regions=[]
    for label,sl in enumerate(ndimage.find_objects(labels),1):
        if sl is None:continue
        ys,xs=sl;x0=xs.start/small.width;x1=xs.stop/small.width;y0=ys.start/small.height;y1=ys.stop/small.height
        w=x1-x0;h=y1-y0
        coverage=np.mean(labels[sl]==label)
        if w<.26 or h<.045 or w*h<.013 or coverage<.20:continue
        if w>.94 and h>.88:continue
        regions.append([max(content_left,x0-.008),max(0,y0-.004),min(1,x1+.008),min(1,y1+.004)])
    # Near-overlapping fragments belong to one figure, never to prose between them.
    regions.sort(key=lambda r:r[1]);merged=[]
    for box in regions:
        hit=None
        for prev in merged:
            ix=max(0,min(prev[2],box[2])-max(prev[0],box[0]))
            iy=max(0,min(prev[3],box[3])-max(prev[1],box[1]))
            if ix>0 and iy>0:hit=prev;break
        if hit:
            hit[:]=[min(hit[0],box[0]),min(hit[1],box[1]),max(hit[2],box[2]),max(hit[3],box[3])]
        else:merged.append(box)
    return merged

def line_inside(line,box):
    cx=line['x']+line['w']/2;cy=top(line)+line['h']/2
    return box[0]<=cx<=box[2] and box[1]<=cy<=box[3]

def layout_page(lines,image,assets,page_no,relurl,md,sidebar,seen):
    body,removed=filter_chrome(lines,sidebar)
    figures=detect_figures(image,.300 if sidebar else 0)
    figure_lines=[[] for _ in figures];prose=[]
    for x in body:
        owner=next((i for i,b in enumerate(figures) if line_inside(x,b)),None)
        if owner is None:prose.append(x)
        else:figure_lines[owner].append(x)
    edge=[x for x in prose if top(x)<.012 or top(x)+x['h']>.987]
    prose=[x for x in prose if x not in edge]
    # A completion card is website chrome, confirmed by its literal UI label.
    ui_figures={i for i,ls in enumerate(figure_lines) if any('当前课程已学完' in x['text'] for x in ls)}
    for i in ui_figures:removed.extend({**x,'reason':'课程完成状态卡片'} for x in figure_lines[i])
    heights=[x['h'] for x in prose if len(x['text'])>8]
    med=statistics.median(heights) if heights else .015
    events=[];headings=[];inline=[]
    for i,x in enumerate(sorted(prose,key=lambda a:(round(top(a),3),a['x']))):
        events.append((top(x),'text',x))
    for i,box in enumerate(figures):
        if i in ui_figures:continue
        path=assets/f'figure-{page_no:04d}-{i+1:02d}.jpg'
        crop=image.crop(tuple(round(v*n) for v,n in zip(box,[image.width,image.height,image.width,image.height])))
        crop.save(path,'JPEG',quality=91,optimize=True)
        inline.append(path)
        caption=f'图 {page_no}-{i+1}'
        block=f'![{caption}]({relurl(path,md)})\n\n'
        if figure_lines[i]:
            literal='\n'.join(x['text'] for x in sorted(figure_lines[i],key=lambda x:(top(x),x['x'])))
            block+='<details>\n<summary>图片内识别文字（仅供对照）</summary>\n\n'+fence(literal)+'\n\n</details>\n'
        events.append((box[1],'figure',block))
    events.sort(key=lambda e:e[0]);parts=[];previous=None;heading_count=0
    for i,(y,kind,value) in enumerate(events):
        if kind=='figure':parts.append(value);previous=None;continue
        t=value['text'].strip()
        if not t:continue
        before_gap=y-(events[i-1][0]+(events[i-1][2]['h'] if events[i-1][1]=='text' else 0)) if i else 1
        isolated=before_gap>med*.65 or (bool(re.match(r'^0\d\s*[^\d]',t)) and len(t)<60 and before_gap>med*.2)
        isheading=semantic_heading(t,value['h'],med,isolated) and heading_count<7 and norm(t) not in seen
        if isheading:
            # Clean only border glyphs when spatial evidence already identified a heading.
            t=t.strip(' |｜「');seen.add(norm(t));headings.append(t);heading_count+=1
            major=bool(re.match(r'^[一二三四五六七八九十]+[、，]',t))
            parts.append(('## ' if major else '### ')+esc(t));previous=None
        else:
            rendered=esc(t)
            if t.startswith(('•','●','· ')):rendered='- '+esc(t[1:].strip())
            if previous and before_gap<med*.7 and abs(previous['x']-value['x'])<.035 and previous['w']>.35 and parts and not parts[-1].startswith(('#','- ','!')):
                sep=' ' if re.search(r'[A-Za-z0-9]$',parts[-1]) and re.match(r'[A-Za-z0-9]',rendered) else ''
                parts[-1]+=sep+rendered
            else:parts.append(rendered)
            previous=value
    if edge:
        parts.append('<details>\n<summary>页边识别文字（可能截断）</summary>\n\n'+fence('\n'.join(x['text'] for x in edge))+'\n\n</details>')
    meta={'raw_lines':len(lines),'prose_lines':len(prose),'figure_lines':sum(len(ls) for i,ls in enumerate(figure_lines) if i not in ui_figures),'edge_lines':len(edge),'removed_lines':len(removed),'removed':removed,'headings':headings,'inline_figures':len(inline),'sidebar':sidebar}
    assert meta['raw_lines']==meta['prose_lines']+meta['figure_lines']+meta['removed_lines']+meta['edge_lines']
    return '\n\n'.join(parts),meta,inline

def native_figures(page,image,assets,page_no,relurl,md):
    result=[];seen=set()
    for item in page.get_image_info():
        rect=item['bbox'];b=[rect[0]/page.rect.width,rect[1]/page.rect.height,rect[2]/page.rect.width,rect[3]/page.rect.height]
        b=[max(0,b[0]),max(0,b[1]),min(1,b[2]),min(1,b[3])]
        if b[2]-b[0]<.16 or b[3]-b[1]<.015 or (b[2]-b[0])*(b[3]-b[1])>.85:continue
        key=tuple(round(x,3) for x in b)
        if key in seen:continue
        seen.add(key);result.append(b)
    return result

def refine_pdf(src,md,assets,b,reuse_images=True):
    """Return the same interface as the original PDF converter."""
    import pymupdf
    source_sha=b.sha(src)
    layout=b.OUT/'reports'/'layout'/hashlib.sha256(str(src.relative_to(b.SRC)).encode()).hexdigest()
    layout.mkdir(parents=True,exist_ok=True)
    d=pymupdf.open(src);parts=[];pages=[];seen={norm(src.stem)};sidebar=False
    # The first full webpage screenshot provides the content column for the whole PDF.
    first_snap=assets/'page-0001.jpg'
    for i,page in enumerate(d):
        snap=assets/f'page-{i+1:04d}.jpg'
        if not reuse_images or not snap.exists():page.get_pixmap(dpi=180,alpha=False).pil_save(str(snap),format='JPEG',quality=88,optimize=True)
        raw=page.get_text(sort=True)
        imagearea=sum(max(0,x['bbox'][2]-x['bbox'][0])*max(0,x['bbox'][3]-x['bbox'][1]) for x in page.get_image_info())
        scanned=len(raw.strip())<100 or imagearea/(page.rect.width*page.rect.height)>.18
        image=Image.open(snap).convert('RGB')
        if scanned:
            cache=layout/f'page-{i+1:04d}.json'
            if cache_io.exists(cache):
                previous=cache_io.read(cache)
            else:previous={}
            if previous.get('source_sha256')==source_sha and previous.get('snapshot_sha256')==b.sha(snap):lines=previous['lines']
            else:
                lines=b.ocr(snap)
                cache_io.write(cache,{'source_sha256':source_sha,'snapshot_sha256':b.sha(snap),'lines':lines})
            if i==0:
                evidence=chrome_evidence(lines)
                sidebar=evidence and sum(x['x']+x['w']/2<.295 and top(x)>.07 for x in lines)>=3
            page_sidebar=sidebar and not any(x['x']<.28 and x['w']>.52 for x in lines) and (chrome_evidence(lines) or sum(x['x']>.30 and x['w']>.30 for x in lines)>=3)
            body,meta,inline=layout_page(lines,image,assets,i+1,b.relurl,md,page_sidebar,seen)
            conf=round(sum(x['confidence'] for x in lines)/max(1,len(lines)),3)
        else:
            from pymupdf4llm.helpers.pymupdf_rag import to_markdown
            body=to_markdown(d,pages=[i],ignore_images=True,ignore_graphics=True,show_progress=False)
            body=re.sub(r'^# ', '## ',body,flags=re.M)
            boxes=native_figures(page,image,assets,i+1,b.relurl,md)
            inline=[]
            for j,box in enumerate(boxes):
                f=assets/f'figure-{i+1:04d}-{j+1:02d}.jpg'
                image.crop(tuple(round(v*n) for v,n in zip(box,[image.width,image.height,image.width,image.height]))).save(f,'JPEG',quality=91,optimize=True)
                inline.append(f)
                # Anchor after the nearest preceding native text paragraph if identifiable.
                spans=[x for x in page.get_text('blocks') if len(x)>4 and x[3]/page.rect.height<=box[1] and isinstance(x[4],str)]
                anchor=max(spans,key=lambda x:x[3])[4].strip().splitlines()[-1] if spans else ''
                block=f'\n\n![图 {i+1}-{j+1}]({b.relurl(f,md)})\n\n'
                position=body.find(anchor) if anchor else -1
                if position>=0:
                    end=body.find('\n\n',position+len(anchor));end=end if end>=0 else len(body)
                    if len(re.findall(r'^```',body[:end],re.M))%2:end=len(body)
                    body=body[:end]+block+body[end:]
                else:body+=block
            conf=None;meta={'headings':re.findall(r'^#{2,3}\s+(.+)',body,re.M),'removed_lines':0,'inline_figures':len(inline),'native':True}
        image.close()
        keep={f.name for f in inline}
        for old_figure in assets.glob(f'figure-{i+1:04d}-*.jpg'):
            if old_figure.name not in keep:old_figure.unlink()
        if not body.strip():body='> 本页以图片为主，请展开原页查看。'
        parts.append(f'##### 第 {i+1} 页\n\n{body.strip()}\n\n<details>\n<summary>查看原页图片与排版</summary>\n\n![第 {i+1} 页]({b.relurl(snap,md)})\n\n</details>\n')
        pages.append({'page':i+1,'ocr':scanned,'characters':len(body),'confidence':conf,**meta})
        if (i+1)%25==0:b.log(f'优化 {src.name}: {i+1}/{len(d)} 页')
    d.close()
    return '\n'.join(parts),{'pages':pages,'page_count':len(pages),'ocr_pages':sum(x['ocr'] for x in pages),'quality_version':VERSION,'inline_figures':sum(x['inline_figures'] for x in pages),'removed_navigation_lines':sum(x['removed_lines'] for x in pages),'semantic_headings':sum(len(x['headings']) for x in pages)}

def code_language(block):
    if re.search(r'^\s*(SELECT|CREATE TABLE|INSERT INTO|DELETE FROM|UPDATE |ALTER TABLE|DROP TABLE|-- )',block,re.M|re.I):return 'sql'
    if re.search(r'^\s*(curl\s|#!/bin/(?:ba)?sh|\$ |npm |npx |git |mkdir |cd |claude\b|echo |export |pip |python\b)',block,re.M):return 'bash'
    if re.match(r'^\s*[\[{]',block) and re.search(r'"[^"\n]+"\s*:',block):return 'json'
    if re.search(r'^\s*(?:import .+ from|const |let |function |export |interface |type \w+\s*=)',block,re.M):return 'typescript'
    if re.search(r'[├└│─┌┐┘]|^\s*(?:⏺|⎿|📝|🔧)',block,re.M):return 'text'
    return None

def format_txt(text,name):
    if '开营仪式主理人总结' in name and text.count('\\r\\n')>2:text=text.replace('\\r\\n','\n')
    text=text.replace('\r\n','\n').replace('\r','\n')
    chunks=re.split(r'\n\s*\n|(?m:^\s*[—_=－-]{5,}\s*$)',text)
    out=[];code_count=0;head_count=0;prompt_count=0
    transcript='逐字稿' in name or '转写' in name or '逐字稿' in text[:80]
    for raw in chunks:
        block=raw.strip('\r\n')
        if not block.strip():continue
        language=code_language(block)
        if language:
            out.append(fence(block,language));code_count+=1;continue
        if re.match(r'^#{1,4}\s',block) and '\n' not in block:
            out.append('## '+block.lstrip('#').strip());head_count+=1;continue
        if len(block)<65 and '\n' not in block and re.match(r'^(?:第.{1,8}步|[一二三四五六七八九十]+[、，]|\d+[.、][A-Z]|SQL 基础|常用数据类型|API Key)',block):
            out.append('## '+esc(block));head_count+=1;continue
        if not transcript and '\n' in block and re.search(r'我要做一个|请你|你需要|任务：|你是',block):
            out.append(fence(block));prompt_count+=1;continue
        # Escape prose, retaining its original physical line breaks and bullet text.
        out.append('  \n'.join(re.sub(r'^(\s*\d+)\. ',r'\1\\. ',esc(line)) for line in block.splitlines()))
    return '\n\n'.join(out)+'\n',{'quality_version':VERSION,'text_blocks':len(out),'code_blocks':code_count,'prompt_blocks':prompt_count,'semantic_headings':head_count}

def lesson_key(source):
    p=Path(source)
    return str(p.parent)+'::'+norm(p.stem)

def display_group(group):
    p=Path(group).parts
    if not p:return ('根目录','根目录')
    return (p[0], ' / '.join(p[1:]) if len(p)>1 else p[0])

def material_label(r):
    n=Path(r['source']).name
    if '提示词' in n:return '提示词'
    if '代码' in n and n.endswith('.txt'):return '代码示例'
    if any(x in n for x in ['逐字稿','转写']):return '逐字稿'
    return {'.pdf':'图文讲义','.docx':'文档讲义','.doc':'文档讲义','.md':'课程笔记','.txt':'文字资料'}.get(Path(n).suffix,'资料')

def chinese_number(value):
    digits={'零':0,'〇':0,'一':1,'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
    units={'十':10,'百':100,'千':1000}
    if not any(c in units for c in value):return int(''.join(str(digits[c]) for c in value))
    total=current=0
    for c in value:
        if c in digits:current=digits[c]
        else:total+=(current or 1)*units[c];current=0
    return total+current

def natural_key(value):
    normalized=unicodedata.normalize('NFKC',str(value)).casefold()
    parts=re.split(r'(\d+|[零〇一二两三四五六七八九十百千]+)',normalized)
    return tuple((0,int(p) if p.isdigit() else chinese_number(p)) if re.fullmatch(r'\d+|[零〇一二两三四五六七八九十百千]+',p) else (1,p) for p in parts if p)

def document_order(source):
    stem=unicodedata.normalize('NFKC',Path(source).stem)
    stem=re.sub(r'^【[^】]+】\s*','',stem)
    preface=bool(re.match(r'^(?:航海|内功篇|基础篇|认知篇|进阶篇)?(?:前言|导读|序言)(?:$|[：:\s])',stem))
    number=re.match(r'^(?:(?:基础|内功|认知篇|进阶|第|拆解[-－]?)\s*)?(\d+(?:\.\d+)*|[零〇一二两三四五六七八九十百千]+)(?=[.、：:\s\-【章节课讲周月]|$)',stem)
    sequence=tuple(int(n) for n in number[1].split('.')) if number and number[1][0].isdigit() else (chinese_number(number[1]),) if number else ()
    return (0 if preface else 1 if number else 2,sequence,Path(source).suffix.lower()!='.pdf',natural_key(stem))

def bundles(rs):
    """Pair only within an existing chapter; original documents stay independent."""
    from difflib import SequenceMatcher
    groups=[]
    for r in sorted(rs,key=lambda r:(Path(r['source']).suffix!='.pdf',document_order(r['source']))):
        key=lesson_key(r['source']);stem=key.split('::')[-1]
        hit=next((g for g in groups if g['key']==key),None)
        if hit is None and material_label(r) in ['提示词','代码示例']:
            candidates=[(SequenceMatcher(None,stem,g['key'].split('::')[-1]).ratio(),g) for g in groups if any(x['source'].endswith('.pdf') for x in g['items'])]
            if candidates:
                score,g=max(candidates,key=lambda x:x[0])
                if score>=.58:hit=g
        if hit:hit['items'].append(r)
        else:groups.append({'key':key,'title':Path(r['source']).stem,'items':[r]})
    kind_order={'.pdf':0,'.docx':1,'.doc':1,'.md':2,'.txt':3}
    for group in groups:
        group['items'].sort(key=lambda r:(kind_order.get(Path(r['source']).suffix.lower(),4),document_order(r['source'])))
    return sorted(groups,key=lambda g:document_order(g['items'][0]['source']))

def chapter_markdown(group,rs,origin,b,title_for=None):
    title_for=title_for or (lambda source:Path(source).stem)
    label=display_group(group)[1]
    text=f'# {label}\n\n[全部课程]({b.relurl(b.OUT/"README.md",origin)})\n\n'
    for bundle in bundles(rs):
        text+='## '+esc(title_for(bundle['items'][0]['source']))+'\n\n'
        for r in bundle['items']:
            text+=f'- [{material_label(r)} · {title_for(r["source"])}]({b.relurl(b.OUT/r["markdown"],origin)})\n'
        text+='\n'
    return text

def navigation(groups,mapping,target,index,gallery,b,current_group=None,courses=None,current_root=None):
    tree={}
    for group in sorted(groups,key=natural_key):
        root,label=display_group(group)
        chapter=b.OUT/'docs'/group/'_章节目录.md'
        tree.setdefault(root,[]).append((label,group,mapping[str(chapter)]))
    text=f'<a class="nav-home" href="{b.relurl(index,target)}">全部课程</a>'
    for root in sorted(tree,key=natural_key):
        if root not in tree:continue
        iscurrent=root==current_root or any(g==current_group for _,g,_ in tree[root])
        opened=' open' if iscurrent or target==index else ''
        text+=f'<details class="nav-course"{opened}><summary>{html.escape(root)}</summary>'
        if courses and root in courses:text+=f'<a href="{b.relurl(courses[root]["html"],target)}">课程总览</a>'
        for label,group,path in tree[root]:
            text+=f'<a class="{"active" if group==current_group else ""}" href="{b.relurl(path,target)}">{html.escape(label)}</a>'
        text+='</details>'
    text+=f'<a href="{b.relurl(mapping[str(gallery)],target)}">图片与附件</a>'
    text+=f'<a href="{b.relurl(b.OUT/"全部视频链接.html",target)}">全部视频链接</a>'
    return text
