"""Static navigation and exact text exports, with no browser scripting."""
import hashlib,re
from pathlib import Path

def decorate(soup,row,target,b):
    if not row:return None
    stats={'source':row['source'],'pdf_pages':0,'snippets':[]}
    if row.get('page_count'):
        markers=[m for m in soup.find_all('h5') if re.fullmatch(r'原文第 \d+ 页',m.get_text())]
        index=soup.new_tag('details',attrs={'class':'reader-aid page-index','id':'page-index'})
        summary=soup.new_tag('summary');summary.string=f'按原文页码定位 · {len(markers)} 页';index.append(summary)
        links=soup.new_tag('nav',attrs={'class':'page-links','aria-label':'原文页码'});index.append(links)
        for marker in markers:
            number=int(re.search(r'\d+',marker.get_text())[0]);page_id=f'pdf-page-{number:04d}'
            if marker.get('id') and marker['id']!=page_id:
                alias=soup.new_tag('span',id=marker['id']);marker.insert_before(alias)
            marker['id']=page_id
            link=soup.new_tag('a',href='#'+page_id);link.string=str(number);link['aria-label']=f'原文第 {number} 页';links.append(link)
            controls=soup.new_tag('nav',attrs={'class':'reader-aid page-controls','aria-label':f'第 {number} 页对照'})
            meta=next((p for p in row['pages'] if p['page']==number),{})
            label=soup.new_tag('span',attrs={'class':'page-method'});label.string='OCR 转写' if meta.get('ocr') else '原生文字提取';controls.append(label)
            original=b.OUT/'originals'/row['source']
            anchor=soup.new_tag('a',href=b.relurl(original,target)+f'#page={number}',target='_blank',rel='noopener');anchor.string='PDF 原件';controls.append(anchor)
            snapshot=b.OUT/row['page_images'][str(number)] if row.get('page_images') else next((b.OUT/a for a in row['assets'] if re.fullmatch(rf'page-{number:04d}\.jpg(?:\.webp)?',Path(a).name)),None)
            if snapshot:
                anchor=soup.new_tag('a',href=b.relurl(snapshot,target),target='_blank',rel='noopener');anchor.string='本页大图';controls.append(anchor)
            anchor=soup.new_tag('a',href='#page-index');anchor.string='选页';controls.append(anchor)
            marker.insert_after(controls)
        source=soup.find('details',class_='toc') or soup.find('details',class_='reading-note') or soup.find('h1')
        if source:source.insert_after(index)
        stats['pdf_pages']=len(markers)
    key=hashlib.sha256(row['source'].encode()).hexdigest()[:20]
    folder=b.OUT/'site/_片段'/key
    for pre in list(soup.find_all('pre')):
        if pre.find_parent('details'):continue  # OCR observations are reference material.
        code=pre.find('code')
        if code is None or not code.get_text().strip():continue
        number=len(stats['snippets'])+1
        file=folder/f'fragment-{number:03d}.txt';folder.mkdir(parents=True,exist_ok=True)
        text=code.get_text();file.write_text(text,encoding='utf-8-sig')
        frame=soup.new_tag('div',attrs={'class':'snippet-frame'});pre.wrap(frame)
        toolbar=soup.new_tag('div',attrs={'class':'reader-aid snippet-toolbar'})
        preview=soup.new_tag('a',href=b.relurl(file,target),target='_blank',rel='noopener')
        preview.string='预览 TXT';toolbar.append(preview)
        link=soup.new_tag('a',href=b.relurl(file,target),download=f'{Path(row["source"]).stem}-片段{number}.txt')
        link.string='保存此片段（TXT）';toolbar.append(link);frame.insert(0,toolbar)
        stats['snippets'].append({'path':str(file.relative_to(b.OUT)),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'characters':len(text),'utf8_text_sha256':hashlib.sha256(text.encode()).hexdigest()})
    if folder.exists():
        keep={Path(x['path']).name for x in stats['snippets']}
        for file in folder.glob('fragment-*.txt'):
            if file.name not in keep:file.unlink()
    return stats

CSS='''
.snippet-toolbar{flex-wrap:wrap}
.snippet-toolbar a,.snippet-toolbar button{white-space:nowrap;flex-shrink:0}
.page-index{background:#fafbf8;font-size:14px;padding:9px 13px;margin:12px 0 24px}.page-links{display:grid;grid-template-columns:repeat(auto-fill,minmax(42px,1fr));gap:7px;margin-top:12px}.page-links a{padding:5px 3px;text-align:center;border:1px solid #e2e8df;border-radius:5px;background:#fff}.page-controls{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;font-size:12px;line-height:1.8;color:#71806e;margin:-6px 0 18px}.page-method{color:#778270}.snippet-frame{border:1px solid #e2e8df;border-radius:7px;margin:18px 0;overflow:hidden}.snippet-toolbar{padding:5px 12px;background:#f0f4eb;text-align:right;font-size:12px;line-height:1.8}.snippet-frame pre{border:0;border-radius:0;margin:0}.page-controls a:focus-visible,.page-links a:focus-visible{outline:2px solid #597f43;outline-offset:3px}@media print{header,aside,.reader-aid,.reading-pager,.back-top,.breadcrumbs,footer,.mobile-actions{display:none!important}.layout{display:block;max-width:none;padding:0}main{padding:0;border:0}body{background:white;font-size:12pt}pre{white-space:pre-wrap!important;overflow:visible!important}.snippet-frame{border:0}img{break-inside:avoid}h1,h2,h3,h4{break-after:avoid}}
'''
