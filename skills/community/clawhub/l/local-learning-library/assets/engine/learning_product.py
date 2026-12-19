import branding
"""Four small product improvements, retaining the offline static reader."""
from pathlib import Path
import json,html,re,hashlib

def quality_label(row):
 ext=Path(row['source']).suffix.lower()
 if ext=='.pdf':return ('含OCR文字' if row.get('ocr_pages') else '原生文字提取')+' · 未逐字人工校对'
 if ext in ['.docx','.doc']:return 'Word自动转换 · 未逐段人工校对'
 if ext=='.txt':return 'TXT文字整理 · 非人工校对'
 return '源Markdown整理 · 非人工校对'

def decorate_quality(soup,row,supplements):
 if not row:return
 meta=soup.select_one('.doc-meta')
 if meta:
  badge=soup.new_tag('a',href='#content-quality',attrs={'class':'quality-badge'});badge.string=quality_label(row);meta.append(badge)
  if supplements:
   extra=soup.new_tag('a',href='#content-quality',attrs={'class':'quality-badge'});extra.string='有补充或同课资料';meta.append(extra)
 note=soup.select_one('details.reading-note')
 if note is None:
  note=soup.new_tag('details',attrs={'class':'reading-note reader-aid'});summary=soup.new_tag('summary');summary.string='内容来源与核对说明';note.append(summary)
  source=soup.select_one('.source-links') or meta or soup.h1
  if source:source.insert_after(note)
 else:note['class']=list(set(note.get('class',[])+['reader-aid']))
 note['id']='content-quality'
 info=soup.new_tag('p',attrs={'class':'quality-description'});info.string=quality_label(row)+'。机器检查不等于已人工确认内容准确。'
 if row.get('page_count'):info.string+=f"共{row['page_count']}页，其中{row.get('ocr_pages',0)}页含OCR文字；可用页码导航展开原页核对。"
 note.append(info)
 for item in supplements:
  p=soup.new_tag('p');a=soup.new_tag('a',href=item['href']);a.string=item['title'];p.append(a);p.append(' · '+item['relation']);note.append(p)

CSS='''
.learning-launcher{position:fixed;right:18px;bottom:126px;z-index:3;min-width:44px;min-height:44px;border:1px solid #a7bca4;border-radius:22px;padding:8px 12px;background:#fff;color:#246549;font:14px/1.5 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;cursor:pointer;box-shadow:0 3px 15px #24332c0b}
.learning-current{outline:2px solid #90ad7b;outline-offset:5px;background:#f0f6e9}
.start-guide{background:#f7faf5;font-size:14px;margin:18px 0}.start-guide p{margin:8px 0}.start-guide summary{font-weight:600}.learning-home{border:1px solid var(--line);border-radius:9px;padding:14px 16px;margin:18px 0;background:#fafcf9}.learning-home strong{font-size:15px}.learning-home p{font-size:13px;line-height:1.7;color:var(--muted);margin:8px 0}.learning-home a[data-learning-latest]{font-weight:600}.learning-home .learning-links{display:flex;gap:16px;flex-wrap:wrap;font-size:14px}.quality-badge{font-size:12px;border:1px solid #c4d1c0;border-radius:6px;padding:3px 8px;color:#435e47;background:#f6faf3;line-height:1.6}.learning-feedback{font-size:13px;padding:8px 12px;background:#f3f7ed;color:#435d42;border-radius:6px}.learning-record{padding:18px 0;border-top:1px solid var(--line)}.learning-record h2{font-size:20px;margin:0 0 8px}.learning-record p{white-space:pre-wrap;font-size:14px}.learning-actions{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin:16px 0}.learning-actions button,.learning-actions a{font:inherit;font-size:14px;border:1px solid #b2c3af;border-radius:6px;background:#fff;color:#246549;padding:9px 12px;cursor:pointer;min-height:44px}.learning-save,.learning-backup{min-height:36px}.task-recommendation{padding:14px 0;border-bottom:1px solid var(--line)}.task-recommendation h3{font-size:19px;margin:8px 0}.task-recommendation blockquote{font-size:14px}.task-evidence-link{font-size:14px}.task-navigation{display:flex;gap:12px;flex-wrap:wrap;font-size:14px}.task-navigation a{border:1px solid var(--line);padding:6px 10px;border-radius:6px}
@media(max-width:600px){.learning-launcher{right:12px;bottom:122px}.reader-toolbar .learning-save,.reader-toolbar .learning-backup{min-height:44px}.learning-home{padding:12px}.start-guide{padding:10px 12px}}
@media print{.learning-home,.learning-feedback,.learning-actions,.learning-launcher{display:none}}
'''

def prepare(root,good,b):
 rows={r['source']:r for r in good};routes=json.loads((root/'library.tasks.json').read_text() if (root/'library.tasks.json').exists() else '[]');md=root/'docs/_按任务找资料.md';text='# 按任务找资料\n\n从当前问题进入已有资料，保留原课程顺序。下面是资料导航，不是对原教程的改写，也不表示其中工具或步骤已核实为当前最新版。推荐依据是正文摘录。\n\n'
 if not routes:text+='当前尚未编排人工审核的任务导航，可先使用[全文搜索](../搜索.html)或[总目录](../README.md)。\n\n'
 text+='<nav class="task-navigation" aria-label="任务分类">'+' '.join(f'<a href="#{x["id"]}">{html.escape(x["title"])}</a>' for x in routes)+'</nav>\n\n'
 for route in routes:
  text+=f'<h2 id="{route["id"]}">{html.escape(route["title"])}</h2>\n\n{route["need"]}\n\n'
  for item in route['items']:
   row=rows[item['source']];text+=f'<section markdown="1" class="task-recommendation" data-task-source="{html.escape(row["source"],quote=True)}">\n\n### [{b.escmd(Path(row["source"]).stem)}]({b.relurl(root/row["markdown"],md)})\n\n{item["why"]}\n\n正文定位线索：{b.escmd(item["evidence"])}…\n\n</section>\n\n'
 md.write_text(text)
 return md,routes

def resolve_tasks(root,routes,index):
 from bs4 import BeautifulSoup
 data={x['source']:x for x in index};page=root/'按任务找资料.html';soup=BeautifulSoup(page.read_text(),'html.parser');checks=[]
 norm=lambda s:re.sub(r'\s+','',s)
 for route in routes:
  for item in route['items']:
   doc=data[item['source']];block=next((x for x in doc['blocks'] if norm(item['evidence']) in norm(x['text'])),None)
   if block is None:raise ValueError('任务导航正文依据已变化，需重新审核：'+item['source']+' / '+item['evidence'])
   section=next(n for n in soup.select('[data-task-source]') if n['data-task-source']==item['source'] and not n.has_attr('data-evidence-ready'))
   section['data-evidence-ready']='true';link=section.select_one('h3 a');link['href']=doc['path']+'#'+block['id'];link.string=doc['title'];quote=soup.new_tag('blockquote');quote.string=block['text'][:760]
   placeholder=next(p for p in section.find_all('p') if '正文定位线索' in p.get_text());placeholder.replace_with(quote)
   check={'task':route['id'],'source':item['source'],'anchor':block['id'],'evidence':item['evidence'],'resolved_excerpt':block['text']};checks.append(check)
 page.write_text(str(soup));(root/'reports/任务导航依据.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n');return checks

def write_assets(root,b,stylesheet):
 folder=root/'site/_资源';here=Path(__file__).parent
 for src,dst in [('learning_core.js','学习核心.js'),('learning_client.js','续读.js'),('learning_hub.js','学习记录.js')]: (folder/dst).write_text((here/src).read_text())
 def asset(name):return b.relurl(folder/name,root/'学习记录.html')+'?v='+b.sha(folder/name)[:12]
 page='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">FAVICON<title>学习记录 · TITLE</title><link rel="stylesheet" href="STYLE"></head><body><main class="correction-hub"><a href="开始阅读.html">← 返回课程</a><h1>学习记录与书签</h1><p>单篇文章会尽量记忆浏览位置；重要位置请点击正文的“保存书签”，在这里确认保存。浏览记录不等于已学完。</p><p class="correction-backup">双击本地文件时，跨页面自动记录可能受浏览器限制；统一书签以这个页面为准。换浏览器、移动目录或清理数据前，请导出JSON备份。</p><p id="learning-status" class="correction-storage" role="status"></p><p id="learning-message" role="status"></p><div class="learning-actions"><a id="learning-continue" hidden>继续最近阅读</a><button id="learning-export" type="button">导出书签 JSON</button><button id="learning-import" type="button">导入书签</button><button id="learning-raw" type="button" hidden>导出原始存储</button><a href="site/_报告/学习与导航使用说明.html">使用说明</a></div><input id="learning-file" type="file" accept=".json,application/json" hidden><p id="learning-count"></p><div id="learning-list"></div><noscript>学习记录需要JavaScript；正文和课程目录仍可直接阅读。</noscript></main><script src="CORE"></script><script src="HUB"></script></body></html>'''
 for key,value in [('FAVICON',branding.head(root,root/'学习记录.html')),('STYLE',b.relurl(stylesheet,root/'学习记录.html')),('CORE',asset('学习核心.js')),('HUB',asset('学习记录.js')),('TITLE',html.escape(branding.library_title(root)))]:page=page.replace(key,value)
 (root/'学习记录.html').write_text(page)

def audit(root,results,soups):
 errors=[];count=0;tasks=0
 for row in results:
  if row.get('status')!='converted':continue
  p=(root/'site'/Path(row['markdown']).relative_to('docs')).with_suffix('.html').resolve();s=soups.get(p)
  if not s or not s.select_one('.doc-meta .quality-badge') or not s.find(id='content-quality'):errors.append({'quality_label_missing':row['source']});continue
  if quality_label(row) not in s.select_one('.doc-meta').get_text():errors.append({'quality_label_incorrect':row['source']})
  from urllib.parse import unquote,urlsplit
  for name in ['学习核心.js','续读.js']:
   if not any((p.parent/unquote(urlsplit(t.get('src','')).path)).resolve()==(root/'site/_资源'/name).resolve() for t in s.select('script[src]')):errors.append({'learning_script_missing':row['source'],'script':name})
  count+=1
 routes=json.loads((root/'scripts/task_routes.json').read_text());evidence=json.loads((root/'reports/任务导航依据.json').read_text());page=soups.get((root/'按任务找资料.html').resolve())
 if not page:errors.append({'task_guide_missing':True})
 else:
  for item in evidence:
   record=next((x for x in results if x['source']==item['source']),None)
   p=(root/'site'/Path(record['markdown']).relative_to('docs')).with_suffix('.html').resolve() if record else None
   block=soups[p].find(id=item['anchor']) if p in soups else None
   if not block or re.sub(r'\s+','',item['evidence']) not in re.sub(r'\s+','',block.get_text(' ',strip=True)):errors.append({'task_evidence_missing':item['source'],'anchor':item['anchor']})
   else:tasks+=1
  if len(page.select('[data-evidence-ready]'))!=sum(len(x['items']) for x in routes):errors.append({'task_coverage_missing':True})
 for name in ['学习记录.html','开始阅读.html']:
  if (root/name).resolve() not in soups:errors.append({'learning_entry_missing':name})
 home=soups.get((root/'开始阅读.html').resolve())
 if home and (not home.select_one('.start-guide') or not home.select_one('[data-learning-home]')):errors.append({'learning_home_missing':True})
 return {'errors':errors,'quality_documents':count,'task_categories':len(routes),'evidence_links':tasks}
