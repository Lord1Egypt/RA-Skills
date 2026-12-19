import branding
"""Offline correction capture and one canonical storage/export page. Never edit course MD."""
from pathlib import Path
import hashlib,json,html,re

def locate_blocks(soup):
 counts={}
 for node in soup.find_all(['h1','h2','h3','h4','h5','p','li','pre','table','img']):
  if node.find_parent(class_='reader-aid') or node.find_parent(class_='reading-tools') or node.find_parent(class_='reader-toolbar'):continue
  if node.name!='img' and node.find_parent(['pre','table','li']):continue
  if any(c in node.get('class',[]) for c in ['source-links','doc-meta']):continue
  value=node.get('src','') if node.name=='img' else node.get_text()
  if not value.strip():continue
  digest=hashlib.sha256(value.encode()).hexdigest();counts[digest]=counts.get(digest,0)+1
  if not node.get('id'):node['id']='correction-'+digest[:14]+'-'+str(counts[digest])
  node['data-correction-anchor']=node['id'];node['data-correction-hash']=digest

def decorate(soup,row,target,b):
 if not row:return
 locate_blocks(soup)
 toolbar=soup.select_one('.reader-toolbar')
 if toolbar:
  button=soup.new_tag('button',type='button',attrs={'data-correction-start':'','class':'correction-start'});button.string='标记纠错';toolbar.append(button)
  whole=soup.new_tag('button',type='button',attrs={'data-correction-whole':'','class':'correction-start'});whole.string='整篇有问题';toolbar.append(whole)
  a=soup.new_tag('a',href=b.relurl(b.OUT/'纠错台.html',target)+'#article='+b.quote(row['source'],safe=''));a.string='本篇纠错';toolbar.append(a)
 meta={'source':row['source'],'docPath':b.relurl(target,b.OUT/'纠错台.html'),'markdown':b.relurl(b.OUT/row['markdown'],b.OUT/'纠错台.html'),'sourceSha':row['sha256'],'markdownSha':b.sha(b.OUT/row['markdown']),'title':soup.h1.get_text() if soup.h1 else Path(row['source']).stem,'hub':b.relurl(b.OUT/'纠错台.html',target)}
 node=soup.new_tag('div',attrs={'data-correction-meta':json.dumps(meta,ensure_ascii=False),'hidden':''});soup.append(node)
 noscript=soup.new_tag('noscript');noscript.string='就地纠错需要启用JavaScript；也可按“纠错使用说明”记录文章、页码和问题。';soup.append(noscript)

CSS=r'''
.correction-start{font-weight:600;min-height:36px}.correction-launcher{position:fixed;right:18px;bottom:72px;z-index:3;min-width:44px;min-height:44px;border:1px solid #a7bca4;border-radius:22px;padding:8px 12px;background:#fff;color:#246549;font:14px/1.5 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;cursor:pointer;box-shadow:0 3px 15px #24332c0b}.correction-launcher[hidden]{display:none!important}.correction-float{position:fixed;z-index:15;padding:9px 14px;min-height:44px;border-radius:8px;border:1px solid #246549;background:#246549;color:white;font:inherit;font-size:14px;line-height:1.5;box-shadow:0 3px 15px #23322925;cursor:pointer}
.correction-pick [data-correction-anchor]:hover{outline:2px dashed #7b967c;outline-offset:3px;cursor:crosshair}
.correction-pickbar{position:fixed;bottom:12px;left:50%;transform:translateX(-50%);z-index:14;width:min(600px,calc(100% - 24px));padding:12px 16px;background:#243b2c;color:white;border-radius:10px;font-size:14px;display:flex;align-items:center;gap:12px;box-shadow:0 3px 18px #0002}
.correction-pickbar button{white-space:nowrap;background:#fff;color:#243b2c;padding:8px 12px;border:0;border-radius:5px}
.correction-pickbar span{flex:1}.correction-pickbar{flex-wrap:wrap}
.correction-dialog{width:min(600px,calc(100vw - 24px));max-height:88vh;overflow:auto;border:1px solid #b8c8b7;border-radius:12px;padding:24px;color:#24332c;background:white;font:15px/1.7 -apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif}
.correction-dialog::backdrop{background:#14251d66}.correction-dialog h2{font-size:21px;margin:0 0 8px}.correction-dialog label{display:block;margin:14px 0 5px;font-weight:600}.correction-dialog textarea,.correction-dialog select{width:100%;font:inherit;border:1px solid #a8bba8;border-radius:6px;padding:9px}.correction-dialog textarea{min-height:116px;resize:vertical}.correction-quote{white-space:pre-wrap;overflow-wrap:anywhere;max-height:180px;overflow:auto;background:#f4f7f1;border-left:3px solid #91ad91;margin:14px 0;padding:10px 14px;font-size:14px}.correction-context{font-size:13px;color:#59675e}.correction-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}.correction-actions button,.correction-actions a{font:inherit;padding:9px 14px;border:1px solid #b2c3af;background:#fff;border-radius:6px;color:#246549;cursor:pointer}.correction-actions .primary{background:#246549;color:#fff;border-color:#246549}.correction-error{color:#9c2b23;white-space:pre-wrap}.correction-dialog [hidden],.correction-float[hidden]{display:none!important}
[data-correction-anchor]:target{outline:2px solid #90ad7b;outline-offset:5px;background-color:#f0f6e9}
.correction-hub{width:calc(100% - 24px);max-width:1000px;margin:28px auto;padding:32px;background:#fff;border:1px solid #dce4db;border-radius:12px}.correction-hub h1{margin:12px 0}.correction-hub .correction-actions{margin-bottom:20px}.correction-storage{background:#f3f7ed;border-left:3px solid #83a276;padding:12px 16px;margin:16px 0;font-size:14px;white-space:pre-wrap}.correction-storage.unsaved{background:#fff1e8;border-color:#bd6b3d;color:#7c3e1e}.correction-filters{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:24px 0}.correction-filters button{font:inherit;padding:8px 12px;min-height:44px;border:1px solid #b2c3af;border-radius:6px;background:#fff;color:#246549;cursor:pointer}
.correction-dialog textarea:focus-visible,.correction-dialog select:focus-visible{outline:2px solid #246549;outline-offset:3px}
.correction-filters select,.correction-filters input{font:inherit;padding:8px;min-width:0;max-width:100%;border:1px solid #b2c3af;border-radius:5px}.correction-record{border-top:1px solid #dce4db;padding:20px 0}.correction-record h2{font-size:20px;margin:0 0 8px}.correction-record small{color:#59675e}.correction-record p{white-space:pre-wrap}.correction-record .correction-quote{max-height:240px}.correction-record .correction-actions{margin:10px 0}.correction-badge{font-size:12px;border:1px solid #b2c3af;border-radius:12px;padding:2px 8px;margin-left:8px;white-space:nowrap}.correction-backup{font-size:14px;color:#59675e}.correction-hub button:disabled{opacity:.5;cursor:default}
@media(max-width:600px){.reader-toolbar .correction-start{min-height:44px}.correction-launcher{right:12px;bottom:68px}.correction-hub{margin:12px;padding:20px}.correction-dialog{padding:20px}.correction-filters{align-items:stretch;flex-direction:column}.correction-filters input{width:100%}.correction-pickbar{font-size:13px}.correction-actions button,.correction-actions a{min-height:44px}.correction-float{max-width:calc(100vw - 24px)}}
@media print{.correction-float,.correction-pickbar,.correction-dialog,.correction-start,.correction-launcher{display:none!important}}
'''

def write(root,results,stylesheet,b):
 assets=root/'site/_资源';scripts=Path(__file__).parent
 for name,out in [('correction_core.js','纠错核心.js'),('correction_article.js','纠错标记.js'),('correction_hub.js','纠错台.js')]: (assets/out).write_text((scripts/name).read_text())
 docs=[{'source':r['source'],'markdownSha':b.sha(root/r['markdown'])} for r in results if r.get('status')=='converted']
 (assets/'纠错版本.js').write_text('window.CORRECTION_VERSIONS='+json.dumps(docs,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+';')
 def asset(name):return b.relurl(assets/name,root/'纠错台.html')+'?v='+b.sha(assets/name)[:12]
 page='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">FAVICON<title>纠错台 · TITLE</title><link rel="stylesheet" href="STYLE"></head><body><main class="correction-hub"><a href="开始阅读.html">← 返回课程</a><h1>纠错台</h1><p>阅读时选中文字，或用“标记纠错”点选图片、表格和段落。这里集中保存问题，原教程不会自动改动。</p><p class="correction-backup">记录保存在当前浏览器的这个页面。清理浏览器、换浏览器或移动目录后可能不可见，请定期导出JSON备份；需要AI处理时，将JSON放入项目“纠错记录”文件夹并告知我。</p><div id="correction-storage" class="correction-storage" role="status" aria-live="polite">正在读取本地纠错记录……</div><div class="correction-actions"><button id="export-json" class="primary" type="button">导出纠错包 JSON</button><button id="export-md" type="button">导出给AI的 Markdown</button><button id="import-json" type="button">导入纠错包</button><button id="export-raw" type="button" hidden>导出原始存储以恢复</button><a href="site/_报告/纠错使用说明.html">使用与修正说明</a></div><input id="import-file" type="file" accept=".json,application/json" hidden><p id="correction-message" role="status" aria-live="polite"></p><form id="correction-filters" class="correction-filters"><label>状态 <select id="filter-status"><option value="all">全部状态</option><option value="pending">待处理</option><option value="fixed">已修正</option><option value="ignored">不修改</option></select></label><label>查找 <input id="filter-query" type="search" placeholder="文章、摘录或说明"></label><button type="button" id="all-articles">查看全部文章</button></form><p id="correction-count"></p><div id="correction-records"></div><noscript>纠错台需要JavaScript；教程正文不受影响。可按纠错使用说明手工保存文章、原文页码与问题。</noscript></main><script src="CORE"></script><script src="VERSIONS"></script><script src="HUB"></script></body></html>'''
 for key,value in [('FAVICON',branding.head(root,root/'纠错台.html')),('STYLE',b.relurl(stylesheet,root/'纠错台.html')),('CORE',asset('纠错核心.js')),('VERSIONS',asset('纠错版本.js')),('HUB',asset('纠错台.js')),('TITLE',html.escape(branding.library_title(root)))]:page=page.replace(key,value)
 (root/'纠错台.html').write_text(page)

def audit(root,results,soups):
 """Check annotation coverage without trusting the browser's optional storage."""
 from urllib.parse import urlsplit,unquote
 errors=[];documents=0;anchors=0
 for row in results:
  if row.get('status')!='converted':continue
  page=(root/'site'/Path(row['markdown']).relative_to('docs')).with_suffix('.html').resolve();soup=soups.get(page)
  if soup is None:errors.append({'correction_page_missing':str(page)});continue
  node=soup.select_one('[data-correction-meta]')
  try:
   meta=json.loads(node['data-correction-meta'])
   if meta['source']!=row['source'] or meta['markdownSha']!=hashlib.sha256((root/row['markdown']).read_bytes()).hexdigest() or meta['sourceSha']!=row['sha256']:raise ValueError('version/source mismatch')
   if (page.parent/unquote(meta['hub'])).resolve()!=(root/'纠错台.html').resolve():raise ValueError('hub mismatch')
   if (root/unquote(meta['docPath'])).resolve()!=page:raise ValueError('article path mismatch')
   if not soup.select_one('[data-correction-start]') or not soup.select_one('[data-correction-whole]'):raise ValueError('missing marking button')
   for name in ['纠错核心.js','纠错标记.js']:
    if not any((page.parent/unquote(urlsplit(s.get('src','')).path)).resolve()==(root/'site/_资源'/name).resolve() for s in soup.find_all('script',src=True)):raise ValueError('missing script: '+name)
   locations=soup.select('[data-correction-anchor]')
   if not locations:raise ValueError('no marking locations')
   for el in locations:
    if el.get('id')!=el['data-correction-anchor'] or not re.fullmatch('[a-f0-9]{64}',el.get('data-correction-hash','')):raise ValueError('invalid marking location')
   anchors+=len(locations);documents+=1
  except Exception as e:errors.append({'correction_configuration':row['source'],'error':str(e)})
 if (root/'纠错台.html').resolve() not in soups:errors.append({'correction_hub_missing':True})
 if not (root/'纠错记录/README.md').is_file():errors.append({'correction_handoff_missing':True})
 for script in ['纠错核心.js','纠错标记.js','纠错台.js']:
  if not (root/'site/_资源'/script).is_file():errors.append({'correction_asset_missing':script})
 return {'errors':errors,'documents':documents,'anchors':anchors}
