"""Static reading layout: course -> chapter -> document, with stable file paths."""
from pathlib import Path
import html,re,os
from urllib.parse import urlsplit,unquote
import reading_quality as quality
import article_outline

ROOTS=[]
DESCRIPTIONS={}

def opens_separately(href,origin,root):
    root=Path(os.path.abspath(root))
    u=urlsplit(href)
    if u.scheme.lower() in {'http','https','file'} or u.netloc:return True
    if not u.scheme and u.path:
        destination=Path(os.path.abspath(origin.parent/unquote(u.path)))
        if not destination.is_relative_to(root) or destination.suffix.lower() not in {'.html','.htm'}:return True
        return destination.relative_to(root).parts[0] in {'originals','attachments'}
    return False

def audit_link_targets(soup,origin,root):
    checked=0;errors=[]
    for link in soup.find_all('a',href=True):
        if opens_separately(link['href'],origin,root):
            checked+=1
            rel=link.get('rel',[])
            rel=rel.split() if isinstance(rel,str) else rel
            if link.get('target')!='_blank' or 'noopener' not in rel:
                errors.append({'external_link_target':link['href'],'page':str(origin)})
    return {'checked':checked,'errors':errors}

def apply_link_targets(soup,origin,root):
    """Keep reading navigation in-place; open websites and source assets separately."""
    for link in soup.find_all('a',href=True):
        if opens_separately(link['href'],origin,root):
            link['target']='_blank'
            rel=link.get('rel',[])
            rel=rel.split() if isinstance(rel,str) else list(rel)
            if 'noopener' not in rel:rel.append('noopener')
            link['rel']=rel

def update_archive_link_targets(root):
    # Only the generated catalogue is adjusted; original PDF/Word/etc. stay intact.
    from bs4 import BeautifulSoup
    catalog=root/'originals/归档目录.html'
    if catalog.is_file():
        soup=BeautifulSoup(catalog.read_text(),'html.parser')
        apply_link_targets(soup,catalog,root)
        catalog.write_text(str(soup))

def display_title(source):
    return Path(source).stem

def chapter_order(group):
    root,_=quality.display_group(group)
    return (ROOTS.index(root),quality.natural_key(group))

def reading_neighbors(rows):
    grouped={}
    for r in rows:grouped.setdefault(str(Path(r['source']).parent),[]).append(r)
    ordered={root:[] for root in ROOTS}
    for group in sorted(grouped,key=chapter_order):
        root,_=quality.display_group(group)
        for bundle in quality.bundles(grouped[group]):
            ordered[root].extend(r['source'] for r in bundle['items'])
    result={}
    for values in ordered.values():
        for i,source in enumerate(values):result[source]={'previous':values[i-1] if i else None,'next':values[i+1] if i+1<len(values) else None}
    return result

def prepare_courses(groups,b,videos=None):
    courses={}
    for group,rows in sorted(groups.items(),key=lambda x:chapter_order(x[0])):
        root,label=quality.display_group(group)
        courses.setdefault(root,{'groups':[],'rows':[],'md':b.OUT/'docs/_课程'/f'{root}.md','html':b.OUT/'site/_课程'/f'{root}.html'})
        courses[root]['groups'].append((group,label,rows));courses[root]['rows'].extend(rows)
    for root,course in courses.items():
        md=course['md'];md.parent.mkdir(exist_ok=True)
        course['video_count']=sum(str(Path(v['source']).parent) in {g for g,_,_ in course['groups']} for v in (videos or []))
        text=f'# {root}\n\n{DESCRIPTIONS[root]}\n\n{len(course["rows"])} 份资料 · {course["video_count"]} 个视频条目 · {len(course["groups"])} 个资料分组\n\n'
        for group,label,rows in course['groups']:
            chapter=b.OUT/'docs'/group/'_章节目录.md'
            text+=f'## [{label}]({b.relurl(chapter,md)})\n\n'
            labels={}
            for row in rows:
                kind=quality.material_label(row);labels[kind]=labels.get(kind,0)+1
            count=sum(str(Path(v['source']).parent)==group for v in (videos or []))
            text+=(f'{len(rows)} 份资料' if rows else '视频目录')+(f' · {count} 个视频条目' if count else '')+(' · '+' / '.join(f'{k} {n}' for k,n in labels.items()) if labels else '')+'\n\n'
            titles=[display_title(x['items'][0]['source']) for x in quality.bundles(rows)]
            text+=('；'.join(titles[:3])+(f' 等 {len(titles)} 个主题' if len(titles)>3 else '') if titles else '本目录为视频资料，进入后可打开原文件夹。')+'\n\n'
        md.write_text(text)
    return courses

def homepage(courses,gallery,b):
    origin=b.OUT/'README.md'
    text='# '+b.escmd(b.TITLE)+'\n\n按原资料目录学习，或搜索标题、正文与代码。\n\n'
    text+='<form class="home-search" action="搜索.html" method="get" role="search"><label for="home-query">搜索资料</label><div class="home-search-row"><input id="home-query" name="q" type="search" placeholder="标题、正文或代码" required><button type="submit">搜索</button></div></form>\n\n'
    text+='<nav class="home-shortcuts"><a href="全部视频链接.md">全部视频</a><a href="docs/_图片与附件.md">图片与附件</a><a href="纠错台.html">纠错台</a><a href="学习记录.html">学习记录</a><a href="按任务找资料.html">按任务找资料</a></nav>\n\n'
    text+='<details class="start-guide"><summary>第一次使用</summary><p>按下方原目录顺序阅读；正文支持搜索、字号、深色模式、原页对照、书签和纠错。视频仍在源目录，重要书签与纠错请导出JSON备份。</p></details>\n\n'
    text+='<section class="learning-home" data-learning-home><strong>接着上次的位置</strong><p><a data-learning-latest href="学习记录.html#continue">继续上次书签</a></p><p data-learning-description>重要位置请主动保存书签并导出备份。</p><div class="learning-links"><a href="学习记录.html">学习记录与书签</a></div></section>\n\n## 资料分类\n\n'
    for name,c in courses.items():text+=f'### [{b.escmd(name)}]({b.relurl(c["md"],origin)})\n\n{len(c["rows"])} 份资料 · {c.get("video_count",0)} 个视频\n\n'
    text+='## 整理与检查\n\n'
    for p in sorted((b.OUT/'reports').glob('*.md')):text+=f'- [{b.escmd(p.stem)}]({b.relurl(p,origin)})\n'
    return text

def cardify(soup,heading_tag):
    headings=list(soup.find_all(heading_tag,recursive=False))
    if not headings:return
    grid=soup.new_tag('div',attrs={'class':'course-grid'})
    headings[0].insert_before(grid)
    for heading in headings:
        if not heading.find('a'):continue
        following=[]
        for sibling in list(heading.next_siblings):
            if getattr(sibling,'name',None) in ['h1','h2','h3']:break
            following.append(sibling)
        card=soup.new_tag('section',attrs={'class':'course-card'})
        card.append(heading.extract())
        for sibling in following:card.append(sibling.extract())
        grid.append(card)

def group_reading_tools(soup):
    if soup.select_one('.reading-tools'):return
    nodes=[n for n in soup.select('details.reading-note,details.toc,details.page-index') if n.parent is soup]
    if not nodes:return
    group=soup.new_tag('div',attrs={'class':'reading-tools','role':'group','aria-label':'阅读辅助'})
    nodes[0].insert_before(group)
    for node in nodes:group.append(node.extract())

def breadcrumbs(md,target,row,current_group,courses,mapping,b):
    index=b.OUT/'开始阅读.html'
    crumbs=[f'<a href="{b.relurl(index,target)}">首页</a>']
    root=None
    if current_group is not None:root,label=quality.display_group(current_group)
    else:
        root=next((r for r,c in courses.items() if c['md']==md),None);label=None
    if root:
        if courses[root]['md']==md:crumbs.append(html.escape(root))
        else:
            crumbs.append(f'<a href="{b.relurl(courses[root]["html"],target)}">{html.escape(root)}</a>')
            chapter=b.OUT/'docs'/current_group/'_章节目录.md'
            if label!=root:
                if md==chapter:crumbs.append(html.escape(label))
                else:crumbs.append(f'<a href="{b.relurl(mapping[str(chapter)],target)}">{html.escape(label)}</a>')
            if row:crumbs.append(html.escape(quality.material_label(row)))
    elif md!=b.OUT/'README.md':crumbs.append('图片与附件' if md.name=='_图片与附件.md' else '全部视频链接' if md.name=='全部视频链接.md' else '资料说明')
    return '<nav class="breadcrumbs" aria-label="当前位置">'+'<span class="crumb-separator">/</span>'.join(crumbs)+'</nav>'

def pager(row,neighbors,by_source,mapping,target,courses,b):
    if not row:return ''
    links=[]
    for key,label in [('previous','上一份资料'),('next','下一份资料')]:
        source=neighbors[row['source']][key]
        if not source:links.append('<span></span>');continue
        destination=mapping[str(b.OUT/by_source[source]['markdown'])]
        links.append(f'<a class="pager-card" rel="{"prev" if key=="previous" else "next"}" href="{b.relurl(destination,target)}"><small>{label}</small><strong>{html.escape(display_title(source))}</strong></a>')
    return '<nav class="reading-pager" aria-label="资料翻页">'+''.join(links)+'</nav>'


def decorate_source_folder(soup,row,root):
    """Replace only the article's source action; retain original body references."""
    if not row:return
    bar=soup.select_one('p.source-links')
    if bar is None:return
    link=next((a for a in bar.find_all('a') if a.get_text(strip=True) in {'原始文件','原文件所在目录'}),None)
    if link is None:return
    original=(Path(root)/'originals'/row['source']).resolve()
    folder=original.parent
    link['href']=folder.as_uri()+'/'
    link['data-source-folder']='1'
    link['target']='_blank';link['rel']=['noopener']
    link['title']='在新标签页打开原件所在目录：'+str(folder)
    link.attrs.pop('download',None)
    link.string='原文件所在目录'

def allowed_source_folder_link(el,url,root):
    if el.name!='a' or el.get('data-source-folder')!='1':return False
    u=urlsplit(url)
    if u.scheme!='file' or u.netloc or u.query or u.fragment:return False
    folder=Path(unquote(u.path)).resolve();archive=(Path(root)/'originals').resolve()
    return folder.is_relative_to(archive) and folder.is_dir()

def normalize_image_layout(image):
    if image.has_attr('style'):
        image['style']=';'.join(item.strip() for item in image['style'].split(';') if item.partition(':')[0].strip().lower() not in ['width','height'] and item.strip())
        if not image['style']:del image['style']
    image.attrs.pop('width',None);image.attrs.pop('height',None)

def decorate_article(soup,row):
    title=soup.find('h1')
    if row and title:
        title.clear();title.append(display_title(row['source']))
        meta=soup.new_tag('div',attrs={'class':'doc-meta'})
        badge=soup.new_tag('span',attrs={'class':'badge'});badge.string=quality.material_label(row);meta.append(badge)
        if row.get('page_count'):
            detail=soup.new_tag('span');detail.string=f"{row['page_count']} 页"+(' · 含 OCR 文字' if row.get('ocr_pages') else '')
            meta.append(detail)
        title.insert_after(meta)
        source=meta.find_next_sibling('p')
        if source and source.find('a') and '原始文件' in source.get_text():source['class']='source-links'
    for quote in list(soup.find_all('blockquote')):
        if quote.get_text().strip().startswith('本文含自动提取或 OCR 文字'):
            note=soup.new_tag('details',attrs={'class':'reading-note'})
            summary=soup.new_tag('summary');summary.string='原页对照与识别说明';note.append(summary)
            for child in list(quote.contents):note.append(child.extract())
            quote.replace_with(note)
    for marker in soup.find_all('h5'):
        if re.fullmatch(r'第 \d+ 页',marker.get_text()):marker.string='原文'+marker.get_text()
    for image in list(soup.find_all('img')):
        if image.find_parent('details'):continue
        parent=image.find_parent('p')
        if parent is None or len(parent.find_all('img'))!=1 or parent.get_text().strip():continue
        fig=soup.new_tag('figure',attrs={'class':'lesson-figure'})
        parent.insert_before(fig)
        for child in list(parent.contents):fig.append(child.extract())
        caption=soup.new_tag('figcaption');alt=image.get('alt','')
        caption.string=(alt+' · ' if alt and len(alt)<30 else '')+'点击查看大图'
        fig.append(caption);parent.decompose()

def inject_toc(soup,enabled):
    headings,audit=article_outline.select(soup)
    if not enabled or len(headings)<2:return False
    toc=soup.new_tag('details',attrs={'class':'toc','id':'article-toc','open':''})
    summary=soup.new_tag('summary');summary.string=f'本文目录 · {len(headings)} 个章节';toc.append(summary)
    for n,h in enumerate(headings):
        if not h.get('id'):h['id']=f'section-{n}'
        a=soup.new_tag('a',href='#'+h['id'],attrs={'class':'toc-main'})
        a.string=h.get_text();toc.append(a)
    anchor=soup.find('details',class_='reading-note') or soup.find('p',class_='source-links') or soup.find('h1')
    if anchor:anchor.insert_after(toc)
    return True

CSS='''
.reading-header{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:10px max(20px,calc((100vw - 1240px)/2));background:#fff;border-bottom:1px solid var(--line)}
.reading-header .brand-link{font-size:16px;font-weight:600;line-height:1.6;color:var(--ink)}
.reading-header span{font-size:12px;color:var(--muted);white-space:nowrap}
.library-summary{font-size:13px;color:var(--muted);line-height:1.8}
.home-search{margin:22px 0 12px}.home-search label{display:block;font-size:14px;font-weight:600;margin-bottom:8px}
.home-search-row{display:flex;gap:10px}.home-search-row input{flex:1;min-width:0;padding:11px 13px;border:1px solid #aebda8;border-radius:6px;font:inherit;background:#fff}
.home-search-row button{padding:10px 20px;border:0;border-radius:8px;background:var(--accent);color:#fff;font:inherit;white-space:nowrap;cursor:pointer}
.home-shortcuts{display:flex;flex-wrap:wrap;gap:10px;margin:14px 0 24px;font-size:14px}
.home-shortcuts a{padding:7px 12px;border:1px solid var(--line);border-radius:6px;background:#fafcf7}
.reading-tools{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:14px 0 22px;align-items:start}
.reading-tools>details{margin:0;padding:8px 12px;font-size:14px;min-width:0}
.reading-tools>details[open]{grid-column:1/-1}
@media(max-width:600px){.reading-header{padding:9px 20px}.reading-tools{grid-template-columns:1fr;gap:8px;margin:12px 0 18px}.reading-tools>details{padding:6px 10px}.home-search-row button{padding:10px 15px}}
:root{--paper:#fff;--ink:#24332c;--accent:#246549;--muted:#59675e;--line:#dce4db}html{scroll-padding-top:20px}body{font-size:17px;line-height:1.95;background:#f3f5f2}header{padding:18px max(24px,calc((100vw - 1240px)/2));background:#fff}header small{font-size:11px;letter-spacing:2px}header h1{font-size:21px;margin:0;line-height:1.6}header p{font-size:13px;margin:0}.layout{max-width:1260px;grid-template-columns:235px minmax(0,900px);gap:28px;padding:28px 22px}aside{font-size:14px;line-height:1.65;max-height:calc(100vh - 40px)}aside a{padding:7px 10px}main{padding:30px 44px 36px;border-radius:14px}main h1{font-size:30px;line-height:1.5;letter-spacing:-.4px;margin:14px 0 12px}main h2{font-size:24px;line-height:1.55;margin:38px 0 18px;border-bottom:0;padding:0}main h3{font-size:20px;line-height:1.65;margin:26px 0 12px}main p{margin:14px 0}main li{margin:5px 0}main h5{font-size:12px;margin:28px 0 12px;padding:8px 0 0;border-top:1px dashed #e7ebe3;font-weight:400;color:#647268}main hr{height:1px;border:0;background:var(--line);margin:22px 0}.breadcrumbs{display:flex;flex-wrap:wrap;align-items:center;gap:7px;font-size:13px;line-height:1.6;color:var(--muted);margin:0 0 14px}.crumb-separator{color:#a7afa5}.doc-meta{display:flex;gap:12px;flex-wrap:wrap;align-items:center;color:var(--muted);font-size:13px;margin:8px 0}.source-links{font-size:13px;color:var(--muted)}.reading-note{font-size:13px;margin:14px 0;padding:7px 12px;background:#f8faf5}.reading-note p{margin:8px 0}.toc{padding:9px 13px;margin:16px 0 26px;font-size:14px;background:#fafbf8}.toc a{font-size:13px;line-height:1.6;padding:5px 0}.toc a.toc-sub{padding-left:14px;color:#6b786d}.toc summary{font-weight:500}pre{font-size:14px;line-height:1.7;padding:18px 20px;border:1px solid #e7ece2;background:#f6f8f3;margin:18px 0}p>code,li>code{font-size:.9em;background:#f0f4eb;border-radius:4px;padding:2px 5px}.lesson-figure{margin:22px 0 26px;text-align:center}.lesson-figure img{max-height:none;object-fit:contain;display:block;margin:auto}.lesson-figure figcaption{font-size:12px;color:var(--muted);margin-top:7px;line-height:1.5}.course-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:20px 0 30px}.course-card{position:relative;border:1px solid var(--line);border-radius:10px;background:#fff;padding:20px 22px;transition:border-color .15s,background-color .15s}.course-card:hover{border-color:#7f9d87;background:#f7faf7}.course-card h2,.course-card h3{font-size:21px;line-height:1.5;margin:0 0 10px}.course-card h2 a::after,.course-card h3 a::after{position:absolute;inset:0;content:''}.course-card p{font-size:14px;line-height:1.8;color:#59675e;margin:8px 0}.course-card p:last-child{font-size:12px;color:#627060}.cards{gap:12px;margin:12px 0 26px}.cards .card{padding:14px 18px;font-size:13px}.cards .card strong{font-size:27px;line-height:1.5}.reading-pager{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:42px 0 12px;border-top:1px solid var(--line);padding-top:24px}.pager-card{border:1px solid var(--line);border-radius:9px;padding:14px 16px;line-height:1.65}.pager-card small{display:block;font-size:12px;color:var(--muted);margin-bottom:5px}.pager-card strong{font-size:14px;font-weight:500}.pager-card:hover{background:#f7faf2;text-decoration:none}.back-top{position:fixed;right:18px;bottom:18px;background:#fff;border:1px solid var(--line);border-radius:50%;width:40px;height:40px;display:grid;place-items:center;box-shadow:0 3px 15px #24332c0b;z-index:2}.mobile-actions,.mobile-back{display:none}a:focus-visible,summary:focus-visible{outline:2px solid #597f43;outline-offset:4px}footer{font-size:12px;line-height:1.7;margin-top:30px}
@media(max-width:850px){header{padding:16px 20px}.layout{display:flex;flex-direction:column;padding:12px;gap:16px}main{order:1;width:100%;padding:22px 20px 28px}aside{order:2;position:static;max-height:none;width:100%;padding:20px;background:#fff;border:1px solid var(--line);border-radius:10px}main h1{font-size:25px;margin-top:8px}main h2{font-size:22px}main h3{font-size:19px}.course-grid{grid-template-columns:1fr;gap:12px}.course-card{padding:18px}.cards .card{padding:12px}.cards .card strong{font-size:23px}.breadcrumbs{font-size:12px;gap:6px}.mobile-actions{display:flex;gap:20px;font-size:13px;border-bottom:1px solid var(--line);padding-bottom:12px;margin-bottom:20px}.mobile-back{display:block;margin-bottom:14px}.reading-pager{gap:10px}.pager-card{padding:12px}.lesson-figure{margin:18px 0}.back-top{right:12px;bottom:12px}}
'''

# Visual refinement: CSS only; no remote fonts, images, frameworks, or content rewriting.
CSS += r'''
/* A restrained reading surface with clear navigation and interaction states. */
::selection{background:#dcecdf;color:#1c3527}
main{box-shadow:0 3px 18px #24332c04}
main h1,main h2,main h3{font-weight:650;text-wrap:pretty}
main h2,main h3{scroll-margin-top:24px}
main .page-controls,main .page-method{color:var(--muted)}
main p a,main li a{ text-decoration:underline;text-decoration-color:#9ab6a4;text-underline-offset:3px;text-decoration-thickness:1px }
main p a:hover,main li a:hover{text-decoration-color:currentColor}
main li::marker{color:var(--muted)}
main blockquote{border-left-color:#86a992;background:#f5f8f5;color:#46594b;border-radius:0 8px 8px 0}
main blockquote>:first-child{margin-top:0}main blockquote>:last-child{margin-bottom:0}
aside a{border-radius:0 5px 5px 0;color:#405e4c}
aside a:hover{background:#e9eee8;text-decoration:none}
aside .active{background:#e1ebe0;color:#1e5338}
aside .nav-course summary{color:#344f3e;border-radius:5px}
aside .nav-course summary:hover{background:#e9eee8}
.course-card h2,.course-card h3{padding-right:26px}
.course-card h2::after,.course-card h3::after{content:'→';position:absolute;right:22px;top:20px;font-size:20px;font-weight:400;color:#698473}
.course-card:focus-within{outline:2px solid var(--accent);outline-offset:3px;background:#f7faf7}
.course-card a:focus-visible{outline:none}
.home-shortcuts a:hover{border-color:#7f9d87;background:#edf4ed;text-decoration:none}
.home-search-row input,.search-form input{accent-color:var(--accent)}
.home-search-row button:hover,.search-form button:hover{background:#194c35}
.reading-tools>details{background:#f8faf7;border-radius:8px}
.reading-tools>details:hover{border-color:#a5b7a7}
.reading-tools>details[open]{background:#fff;border-color:#a5b7a7}
.reading-tools summary{font-weight:550}
.reader-toolbar button[data-font]{border-radius:6px;min-height:36px;padding:4px 10px}
.reader-toolbar button[data-font]:hover,.snippet-toolbar button:hover{background:#edf4ed;border-color:#8ca590}
main table{margin:20px 0;line-height:1.7;font-variant-numeric:tabular-nums}
main th{background:#edf3ec;color:#304d39;font-weight:600;text-align:left}
main tbody tr:nth-child(even){background:#f8faf7}
main td,main th{border-color:var(--line)}
.pager-card{background:#fff;transition:border-color .15s,background-color .15s}
.pager-card:hover{border-color:#7f9d87;background:#f7faf7}
.back-top{width:44px;height:44px}
a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
input:focus-visible{border-color:var(--accent)}
main h2:target,main h3:target,main h5:target{background:#edf5e9;outline:2px solid #afc7a7;outline-offset:4px;border-radius:3px}
@media(max-width:850px){
 main{border-radius:12px}
 main td,main th{min-width:112px;max-width:280px;overflow-wrap:break-word;word-break:normal}
 main td:first-child,main th:first-child{min-width:72px}
 .reader-toolbar button[data-font]{min-height:44px;min-width:44px}
 .reading-tools summary{min-height:32px;align-content:center}
 aside a{padding-top:11px;padding-bottom:11px}
 .course-card h2::after,.course-card h3::after{right:18px;top:18px}
 .home-shortcuts a{min-height:44px;display:inline-flex;align-items:center}
}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{scroll-behavior:auto!important;transition:none!important}}
@media print{main{box-shadow:none}.course-card h2::after,.course-card h3::after{display:none}}
'''

CSS += article_outline.CSS
