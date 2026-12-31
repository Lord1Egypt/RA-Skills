"""Optional local browser enhancements and an offline, block-level search index."""
import json,re
import branding
from pathlib import Path

CSS='''
.reader-toolbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;font-size:13px;margin:0 0 18px;padding:9px 0;border-bottom:1px solid var(--line)}.reader-toolbar button,.snippet-toolbar button{font:inherit;border:1px solid #d8e2d5;border-radius:5px;padding:3px 9px;background:#fff;color:#365338;cursor:pointer}.reader-toolbar button{display:none}.has-reader .reader-toolbar button{display:inline-block}main{font-size:var(--reader-size,17px)}main p,main li{font-size:inherit}.snippet-toolbar{display:flex;justify-content:flex-end;gap:14px;align-items:center}.search-form{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0}.search-form input{min-width:0;flex:1;padding:11px 14px;border:1px solid #aebda8;border-radius:6px;font:inherit}.search-form button{padding:9px 18px;font:inherit;background:#365b38;color:#fff;border:0;border-radius:6px}.search-hit{padding:18px 0;border-bottom:1px solid var(--line)}.search-hit h2{font-size:20px;margin:0 0 8px}.search-hit p{font-size:14px;line-height:1.8;white-space:pre-wrap;overflow-wrap:anywhere}.search-hit small{color:#697566}mark{background:#fff0ad;color:inherit}.layout.search-layout{display:block;max-width:1050px}main [id^=q-]:target{outline:2px solid #92aa76;outline-offset:6px;scroll-margin-top:25px}@media print{.reader-toolbar{display:none!important}}
'''
READER_JS=(Path(__file__).with_name('reader_client.js')).read_text()
SEARCH_CORE=(Path(__file__).with_name('search_core.js')).read_text()
SEARCH_JS=SEARCH_CORE+r"""
(()=>{'use strict';
const input=document.querySelector('#query'),form=document.querySelector('#search-form'),results=document.querySelector('#search-results'),status=document.querySelector('#search-status');
const documents=unpackIndex(window.COURSE_SEARCH_DATA);delete window.COURSE_SEARCH_DATA;
function search(){
 const query=input.value.trim(),terms=normalizeSearch(query).split(/\s+/).filter(Boolean);results.replaceChildren();
 try{if(query||location.hash||location.search)history.replaceState(null,'',location.pathname+'#q='+encodeURIComponent(query));}catch{}
 if(!terms.length){status.textContent='输入课程内容或代码关键词；多个词用空格分隔。';return;}
 const hits=findMatches(documents,terms);
 status.textContent=hits.length?'找到 '+new Set(hits.map(x=>x.doc.path)).size+' 份资料，显示前 '+Math.min(50,hits.length)+' 个段落。':'没有匹配段落。可换较短关键词；OCR文字可能存在错字。';
 for(const {doc,block} of hits.slice(0,50)){
  const article=document.createElement('article');article.className='search-hit';
  const heading=document.createElement('h2'),link=document.createElement('a');link.href=doc.path+'#'+block.id;link.textContent=doc.title;heading.append(link);
  const context=document.createElement('small');context.textContent=doc.source;
  const paragraph=document.createElement('p');
  const pieces=highlightSpans(block.text,terms),first=pieces.findIndex(x=>x.match);
  let snippet=pieces;
  if(first>=0){const previous=pieces.slice(0,first).map(x=>x.text).join('');snippet=[{text:(previous.length>65?'…':'')+previous.slice(-65),match:false},...pieces.slice(first)];}
  let remaining=280;
  for(const piece of snippet){if(remaining<=0)break;const text=piece.text.slice(0,remaining);if(piece.match){const mark=document.createElement('mark');mark.textContent=text;paragraph.append(mark);}else paragraph.append(document.createTextNode(text));remaining-=text.length;}
  if(snippet.reduce((n,p)=>n+p.text.length,0)>280)paragraph.append(document.createTextNode('…'));
  article.append(heading,context,paragraph);results.append(article);
 }
}
form.addEventListener('submit',event=>{event.preventDefault();search();});
function restoreQuery(){input.value=queryFromLocation(location.search,location.hash);search();}
window.addEventListener('hashchange',restoreQuery);restoreQuery();input.disabled=false;form.querySelector('button').disabled=false;
})();
"""

def pack_index(index):
 return [[doc['title'],doc['source'],doc['path'],[[block['id'],block['text']] for block in doc['blocks']]] for doc in index]

def search_blocks(soup):
 blocks=[]
 for node in soup.find_all(['h1','h2','h3','h4','p','pre','table','li']):
  if node.find_parent(['details','pre','table','li']):continue
  if node.find_parent(class_='reader-aid') or any(c in node.get('class',[]) for c in ['source-links']):continue
  text=node.get_text(' ',strip=True) if node.name!='pre' else node.get_text()
  if not text or len(text)<3:continue
  anchor=node.get('id') or f'q-{len(blocks)+1:x}';node['id']=anchor
  for start in range(0,len(text),700):blocks.append({'id':anchor,'text':text[start:start+760]})
 return blocks

def decorate(soup,row,target,b):
 toolbar=soup.new_tag('nav',attrs={'class':'reader-aid reader-toolbar','aria-label':'阅读工具'})
 a=soup.new_tag('a',href=b.relurl(b.OUT/'搜索.html',target));a.string='全文搜索';toolbar.append(a)
 for label,value in [('A−','-1'),('A+','1'),('默认字号','reset')]:
  button=soup.new_tag('button',type='button',attrs={'data-font':value,'aria-label':{'-1':'减小字号','1':'增大字号','reset':'恢复默认字号'}[value]});button.string=label;toolbar.append(button)
 first=soup.find();
 if first:first.insert_before(toolbar)
 if row:
  source=soup.select_one('.source-links')
  if source:
   source.append(' · ');a=soup.new_tag('a',href=b.relurl(b.OUT/row['markdown'],target),download='');a.string='Markdown';source.append(a)
 return search_blocks(soup) if row else []

def write_assets(root):
 folder=root/'site/_资源';folder.mkdir(exist_ok=True,parents=True)
 (folder/'阅读.js').write_text(READER_JS)
 (folder/'搜索.js').write_text(SEARCH_JS)

def write_search(root,index,stylesheet):
 import html
 import os,hashlib
 def rel(p):
  from urllib.parse import quote
  return quote(os.path.relpath(p,root),safe='/')
 def asset(p):return rel(p)+'?v='+hashlib.sha256(p.read_bytes()).hexdigest()[:12]
 data=json.dumps(pack_index(index),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
 (root/'site/_资源/索引.js').write_text('window.COURSE_SEARCH_DATA='+data+';')
 page=f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="{asset(stylesheet)}">{branding.head(root,root/'搜索.html')}<title>全文搜索 · {html.escape(branding.library_title(root))}</title></head><body><div class="layout search-layout"><main><a href="开始阅读.html">← 返回课程</a><h1>全文搜索</h1><p>搜索资料库的正文与代码，点击结果直达对应段落。索引保存在本地，断网可用。原页图片中的文字须以OCR识别结果为准。</p><form id="search-form" class="search-form"><label for="query">关键词</label><input id="query" disabled type="search" placeholder="例如：课程里的关键词" autocomplete="off"><button type="submit" disabled>搜索</button></form><p id="search-status" role="status" aria-live="polite">输入课程内容或代码关键词；多个词用空格分隔。</p><div id="search-results"></div><noscript>全文搜索需要启用浏览器JavaScript；教程正文仍可通过目录阅读。</noscript></main></div><script src="{asset(root/'site/_资源/索引.js')}"></script><script src="{asset(root/'site/_资源/搜索.js')}"></script></body></html>'''
 (root/'搜索.html').write_text(page)
 return {'documents':len(index),'blocks':sum(len(x['blocks']) for x in index),'index_bytes':len(('window.COURSE_SEARCH_DATA='+data+';').encode())}
