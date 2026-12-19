#!/usr/bin/env python3
"""Local mixed-material library builder. Runtime is copied into each output."""
from pathlib import Path
from urllib.parse import urlsplit,unquote,quote
import argparse,json,os,sys,hashlib,shutil,subprocess,platform,re,importlib.util,tempfile,uuid
from datetime import datetime
HOME=Path(__file__).resolve().parent
if HOME.name=='scripts':HOME=HOME.parent
DOCS={'.pdf','.doc','.docx','.txt','.md'}
def save(p,value):
 p.parent.mkdir(parents=True,exist_ok=True);temporary=None
 try:
  with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=p.parent,prefix='.'+p.name+'-',delete=False) as f:
   temporary=Path(f.name);json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(temporary,p)
 finally:
  if temporary is not None and temporary.exists():temporary.unlink()
def begin_run(out):
 state={'run_id':uuid.uuid4().hex,'status':'building','started_at':datetime.now().astimezone().isoformat(timespec='seconds')}
 save(out/'reports/构建状态.json',state)
 save(out/'reports/验证结果.json',{**state,'complete':False,'errors':[{'build_incomplete':True}]})

def failed_run(a,error):
 # Only write failure evidence to a positively identified, non-nested project.
 try:
  source,out=paths(a);cfg=out/'.library/config.json'
  if not cfg.is_file() or not cfg.resolve().is_relative_to(out):return
  config=json.loads(cfg.read_text())
  if config.get('source')!=str(source) or config.get('output')!=str(out):return
  state_path=out/'reports/构建状态.json'
  state=json.loads(state_path.read_text()) if state_path.exists() else {'run_id':uuid.uuid4().hex}
  state.update(status='failed',finished_at=datetime.now().astimezone().isoformat(timespec='seconds'),error_type=type(error).__name__,error=str(error))
  save(state_path,state);save(out/'reports/验证结果.json',{**state,'complete':False,'errors':[{'exception_type':type(error).__name__,'exception':str(error)}]})
 except Exception:
  # Preserve the original exception on stderr even if failure recording fails.
  pass

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def paths(a):
 source=Path(a.source).expanduser().resolve();out=Path(a.output).expanduser().resolve()
 if not source.is_dir() or out==source or out.is_relative_to(source) or source.is_relative_to(out):raise ValueError('源与输出必须是相互独立的目录，不能嵌套')
 return source,out
def inventory(source):
 videos={'.mp4','.mov','.mkv','.avi','.webm','.m4v','.flv','.wmv','.mpeg','.mpg','.m2ts'};rows=[]
 for p in sorted(source.rglob('*')):
  if p.is_symlink() and p.is_dir():raise ValueError('源包含目录符号链接，需先明确去重与范围：'+str(p))
  if not p.is_file():continue
  if not p.resolve().is_relative_to(source):raise ValueError('源文件链接指向目录外，需先确认范围：'+str(p))
  suffix=p.suffix.lower();name=p.name.lower()
  kind='temporary' if any(x in name for x in ['.qkdownloading','.crdownload','.partial','.download']) else 'system' if p.name=='.DS_Store' or p.name.startswith('._') else 'document' if suffix in DOCS else 'image' if suffix in {'.jpg','.jpeg','.png','.webp','.gif','.svg'} else 'video' if suffix in videos else 'attachment'
  if suffix=='.ts' and kind=='attachment':
   with p.open('rb') as f:sample=f.read(8192)
   if any(all(sample[i+j*188]==0x47 for j in range(4)) for i in range(min(188,len(sample)-564))):kind='video'
  rows.append({'source':str(p.relative_to(source)),'kind':kind,'size':p.stat().st_size,'stat':[p.stat().st_size,p.stat().st_mtime_ns]})
 return rows
def doctor():
 packages=['pymupdf','pymupdf4llm','pypandoc','docx','PIL','markdown','bs4','scipy','numpy']
 return {'python':sys.version.split()[0],'platform':platform.system(),'modules':{x:importlib.util.find_spec(x) is not None for x in packages},'swiftc':shutil.which('swiftc'),'soffice':shutil.which('soffice'),'note':'DOC需LibreOffice；扫描PDF默认使用macOS Apple Vision，其他系统需明确配置替代OCR。不会自动安装或调用远程API。'}
def setup(a):
 source,out=paths(a);cfg=out/'.library/config.json'
 if out.exists() and any(out.iterdir()) and not cfg.exists():raise ValueError('输出目录非空且不是本工具管理的项目，请选择新目录')
 old=json.loads(cfg.read_text()) if cfg.exists() else {}
 if old and old['source']!=str(source):raise ValueError('既有项目对应不同来源，拒绝覆盖')
 archive=Path(a.archive).expanduser().resolve() if a.archive else Path(old['archive']) if old else out.parent/('Codex-原件归档-'+source.name)
 if archive==source or archive.is_relative_to(source) or source.is_relative_to(archive) or archive==out or archive.is_relative_to(out) or out.is_relative_to(archive):raise ValueError('外置归档必须与源、阅读库独立')
 marker=archive/'.learning-archive.json'
 if archive.exists() and any(archive.iterdir()) and not marker.exists():raise ValueError('归档非空且缺少归属标记，请换新目录')
 if marker.exists() and json.loads(marker.read_text())['source']!=str(source):raise ValueError('归档属于其他来源')
 out.mkdir(parents=True,exist_ok=True);archive.mkdir(parents=True,exist_ok=True);save(marker,{'source':str(source)})
 link=out/'originals'
 if link.is_symlink():
  if link.resolve()!=archive:raise ValueError('originals指向不同归档')
 elif link.exists():raise ValueError('originals已存在但不是预期归档链接')
 else:link.symlink_to(os.path.relpath(archive,out),target_is_directory=True)
 config={'source':str(source),'output':str(out),'archive':str(archive),'title':a.title or old.get('title') or source.name,'id':old.get('id') or hashlib.sha256(str(out).encode()).hexdigest()[:12],'engine_version':2}
 save(cfg,config);begin_run(out);runtime=out/'.library/engine';runtime.mkdir(exist_ok=True)
 template=HOME/'assets/engine' if (HOME/'assets/engine').is_dir() else HOME/'engine'
 for p in template.iterdir():
  if not p.is_file() or p.suffix not in {'.py','.js','.css','.swift'}:continue
  text=p.read_text()
  if p.suffix=='.js':
   text=re.sub(r'library-[0-9a-f]{12}-(codex-)',r'\1',text)
   # Isolate persistent records across libraries served on the same origin.
   for key in ['codex-reader-size','codex-reader-theme','codex-learning-recent-v1','codex-learning-bookmarks-v1','codex-learning-page:','codex-course-corrections-v1']:
    for mark in [chr(34),chr(39)]:text=text.replace(mark+key+mark,mark+'library-'+config['id']+'-'+key+mark)
  (runtime/p.name).write_text(text)
 (out/'.library/library.py').write_text(Path(__file__).read_text())
 requirements=HOME/'scripts/requirements.txt' if (HOME/'scripts/requirements.txt').exists() else HOME/'requirements.txt'
 (out/'.library/requirements.txt').write_text(requirements.read_text())
 os.environ['LEARNING_SOURCE']=str(source);os.environ['LEARNING_OUTPUT']=str(out);sys.path.insert(0,str(runtime))
 import build_library as b
 b.TITLE=config['title'];b.WORK=runtime
 original_ocr=b.ocr
 def ocr(p):
  binary=runtime/'ocr'
  if not binary.exists():
   if platform.system()!='Darwin' or not shutil.which('swiftc'):raise RuntimeError('扫描PDF需要本地OCR：当前默认后端为macOS Apple Vision，需要swiftc；请配置替代OCR后重试，不能把缺失文字当作完成')
   subprocess.run(['swiftc',str(runtime/'ocr.swift'),'-O','-o',str(binary)],check=True,capture_output=True,text=True)
  return original_ocr(p)
 b.ocr=ocr
 return source,out,config,b

def remap_markdown(row,b):
 if Path(row['source']).suffix.lower()!='.md' or row['status']!='converted':return
 p=b.OUT/row['markdown'];text=p.read_text();header,sep,body=text.partition('---\n\n');source=b.SRC/row['source']
 def dest(url):
  u=urlsplit(url.strip('<>'))
  if u.scheme or u.netloc or not u.path:return url
  original=(source.parent/unquote(u.path)).resolve()
  if not original.is_relative_to(b.SRC) or not original.is_file():
   existing=(p.parent/unquote(u.path)).resolve();archive=(b.OUT/'originals').resolve()
   if existing.is_relative_to(archive) and existing.is_file():original=b.SRC/existing.relative_to(archive)
   elif existing.is_relative_to(b.OUT/'docs'):
    rel_generated=existing.relative_to(b.OUT/'docs');match=re.fullmatch(r'(.+)--(pdf|docx|doc|txt|md)\.md',rel_generated.name)
    if not match:return url
    original=b.SRC/rel_generated.parent/(match[1]+'.'+match[2])
    if not original.is_file():return url
   else:return url
  rel=str(original.relative_to(b.SRC))
  if original.suffix.lower() in DOCS:
   if rel in b.SELECTED:target=b.docpath(rel)
   else:
    target=b.OUT/'originals'/rel;b.copy_once(original,target)
  else:target=b.OUT/'attachments'/rel
  return b.relurl(target,p)+('?' +u.query if u.query else '')+('#'+u.fragment if u.fragment else '')
 lines=[];fenced=False
 for line in body.splitlines(keepends=True):
  if re.match(r'^\s*(`{3,}|~{3,})',line):fenced=not fenced
  if not fenced:
   line=re.sub(r'(\]\()([^\n)]+)(\))',lambda m:m[1]+dest(m[2])+m[3],line)
   line=re.sub(r'''((?:src|href)=["'])([^"']+)(["'])''',lambda m:m[1]+dest(m[2])+m[3],line)
  lines.append(line)
 p.write_text(header+sep+''.join(lines))
def compress(results,b):
 from PIL import Image
 records=[];mapping={}
 for row in results:
  for rel in row.get('assets',[]):
   p=b.OUT/rel
   if p.suffix.lower() not in {'.jpg','.jpeg','.png'}:continue
   target=p.with_name(p.name+'.webp')
   with Image.open(p) as im:
    if getattr(im,'n_frames',1)>1:continue
    im.save(target,'WEBP',lossless=True,method=6,exact=True,icc_profile=im.info.get('icc_profile',b''),exif=im.info.get('exif',b''))
    with Image.open(target) as after:
     if im.convert('RGBA').tobytes()!=after.convert('RGBA').tobytes():raise ValueError('无损压缩像素校验失败：'+rel)
   if target.stat().st_size>=p.stat().st_size*.97:target.unlink();continue
   new=str(target.relative_to(b.OUT));mapping[rel]=new;records.append({'old':rel,'new':new,'before':p.stat().st_size,'after':target.stat().st_size,'sha256':sha(p)})
 for p in (b.OUT/'docs').rglob('*.md'):
  text=p.read_text()
  for old,new in mapping.items():
   oldrel=os.path.relpath(b.OUT/old,p.parent);newrel=os.path.relpath(b.OUT/new,p.parent)
   for end in [')','"',"'"]:
    text=text.replace(quote(oldrel,safe='/')+end,quote(newrel,safe='/')+end)
   text=text.replace('('+oldrel+')','('+newrel+')')
  p.write_text(text)
 for row in results:
  row['assets']=[mapping.get(x,x) for x in row.get('assets',[])]
  row['page_images']={str(i['page']):next((x for x in row.get('assets',[]) if Path(x).name.startswith(f'page-{i["page"]:04d}.jpg')),None) for i in row.get('pages',[])}
 return records

def validate(out):
 from bs4 import BeautifulSoup
 verified_images=set()
 manifest=json.loads((out/'reports/manifest.json').read_text());errors=[];links=0
 expected={x['source'] for x in manifest['inventory'] if x['kind']=='document'}
 actual=[x['source'] for x in manifest['results']];pilot=bool(manifest.get('pilot'))
 selected=set(manifest.get('selected_sources',actual if pilot else expected))
 if set(actual)!=selected or not set(actual).issubset(expected) or len(actual)!=len(set(actual)) or (not pilot and set(actual)!=expected):
  errors.append({'document_coverage':{'missing':sorted((selected if pilot else expected)-set(actual)),'unexpected':sorted(set(actual)-expected),'duplicate_records':len(actual)!=len(set(actual))}})
 for row in manifest['results']:
  if row['status']!='converted':errors.append({'conversion':row['source'],'error':row.get('error')});continue
  backup=out/'originals'/row['source']
  if not backup.exists() or sha(backup)!=row['sha256']:errors.append({'backup':row['source']});continue
  import markdown,unicodedata
  normalize=lambda text:''.join(x for x in unicodedata.normalize('NFKC',text).lower() if x.isalnum())
  body=(out/row['markdown']).read_text().partition('---\n\n')[2].split('<!-- codex-related:start -->')[0]
  visible=normalize(BeautifulSoup(markdown.markdown(body,extensions=['fenced_code','tables']),'html.parser').get_text())
  suffix=backup.suffix.lower()
  if suffix=='.txt':
   source_text=backup.read_bytes().decode(row['encoding'])
   if normalize(source_text)!=visible:errors.append({'txt_content_mismatch':row['source']})
  elif suffix=='.docx':
   import zipfile,xml.etree.ElementTree as ET
   with zipfile.ZipFile(backup) as z:tree=ET.fromstring(z.read('word/document.xml'))
   ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};cursor=0;missing=[]
   for para in tree.findall('.//w:p',ns):
    text=normalize(''.join(x.text or '' for x in para.findall('.//w:t',ns)))
    if not text:continue
    found=visible.find(text,cursor)
    if found<0:missing.append(text[:120])
    else:cursor=found+len(text)
   if missing:errors.append({'word_paragraph_order_or_content':row['source'],'unmatched':missing})
  elif suffix=='.pdf':
   import pymupdf
   with pymupdf.open(backup) as pdf:
    if pdf.page_count!=row.get('page_count') or len(row.get('pages',[]))!=pdf.page_count:errors.append({'pdf_page_coverage':row['source']})
  for asset in row.get('assets',[]):
   if not (out/asset).is_file():errors.append({'asset':asset})
 soups={p:BeautifulSoup(p.read_text(),'html.parser') for p in out.rglob('*.html')};ids={p:{x['id'] for x in s.select('[id]')} for p,s in soups.items()}
 for p,s in soups.items():
  for tag in s.select('[href],[src]'):
   attr='src' if tag.has_attr('src') else 'href';url=tag[attr];u=urlsplit(url)
   if u.scheme in {'http','https'}:
    if attr=='src':errors.append({'external_resource':url,'page':str(p.relative_to(out))})
    continue
   if u.scheme and u.scheme!='file':continue
   dest=Path(unquote(u.path)).resolve() if u.scheme=='file' else (p.parent/unquote(u.path)).resolve() if u.path else p
   links+=1
   if not dest.exists():errors.append({'broken':url,'page':str(p.relative_to(out))});continue
   dynamic=(dest.name=='纠错台.html' and u.fragment.startswith('article=')) or (dest.name=='学习记录.html' and (u.fragment=='continue' or u.fragment.startswith('capture='))) or (dest.name=='搜索.html' and u.fragment.startswith('q='))
   if tag.name=='img' and attr=='src' and dest.suffix.lower()!='.svg' and dest not in verified_images:
    from PIL import Image
    try:
     with Image.open(dest) as image:image.verify()
     verified_images.add(dest)
    except Exception as e:errors.append({'image_decode':str(dest),'error':str(e)})
   if u.fragment and dest in ids and not dynamic and unquote(u.fragment) not in ids[dest]:errors.append({'anchor':url,'page':str(p.relative_to(out))})
 return {'pilot':pilot,'complete':not pilot and not errors,'expected_documents':len(expected),'selected_documents':len(selected),'documents':len(manifest['results']),'converted':sum(x['status']=='converted' for x in manifest['results']),'html_pages':len(soups),'links_checked':links,'images_decoded':len(verified_images),'errors':errors}

def build(a):
 source,out,cfg,b=setup(a);items=inventory(source);docs=[x for x in items if x['kind']=='document']
 if a.sample and a.pilot:raise ValueError('--sample与--pilot择一使用')
 if a.sample:
  requested=set(a.sample);found={x['source'] for x in docs}
  if not requested.issubset(found):raise ValueError('样本文档不存在或不是文档：'+str(sorted(requested-found)))
  docs=[x for x in docs if x['source'] in requested]
 elif a.pilot:
  selected={};
  for x in docs:selected.setdefault(Path(x['source']).suffix.lower(),x)
  chosen=list(selected.values())[:a.pilot]
  docs=chosen+[x for x in docs if x not in chosen][:max(0,a.pilot-len(chosen))]
 b.SELECTED={x['source'] for x in docs}
 roots={b.quality.display_group(str(Path(x['source']).parent))[0] for x in items if x['kind'] in {'document','video'}}
 b.reader.ROOTS=sorted(roots,key=b.quality.natural_key);b.reader.DESCRIPTIONS={x:'按原资料目录浏览。' for x in roots}
 progress=out/'进度.md'
 if not progress.exists():progress.write_text('# 整理进度\n')
 with progress.open('a') as f:f.write('\n## 本次构建\n\n已盘点；未证明所有视频完整下载。\n')
 old=json.loads((out/'reports/manifest.json').read_text()) if (out/'reports/manifest.json').exists() else {'results':[]}
 results=[]
 for i,item in enumerate(docs,1):
  stamp=out/'reports/state'/(hashlib.sha256(item['source'].encode()).hexdigest()+'.json')
  previous=json.loads(stamp.read_text()) if stamp.exists() else {}
  md=b.docpath(item['source'])
  invalid=previous and (previous.get('converter_version')!=1 or previous.get('sha256')!=sha(source/item['source']))
  if invalid:
   if md.exists():
    history=out/'reports/history'/(hashlib.sha256(item['source'].encode()).hexdigest()[:16]+'-'+sha(md)[:16]+'.md');history.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(md,history)
   stamp.unlink()
  b.copy_once(source/item['source'],out/'originals'/item['source'])
  row=b.convert(item);row['converter_version']=1;results.append(row);remap_markdown(row,b)
  with progress.open('a') as f:f.write(f'- {i}/{len(docs)}：{item["source"]} → {row["status"]}\n')
 for item in items:
  if item['kind'] in {'image','attachment'}:b.copy_once(source/item['source'],out/'attachments'/item['source'])
 compressed=[] if a.no_webp else compress(results,b)
 for row in results:
  if row['status']=='converted':save(out/'reports/state'/(hashlib.sha256(row['source'].encode()).hexdigest()+'.json'),row)
 save(out/'reports/manifest.json',{'source':str(source),'results':results,'inventory':items,'pilot':bool(a.pilot or a.sample),'selected_sources':sorted(b.SELECTED)})
 prior=json.loads((out/'reports/图片压缩明细.json').read_text()) if (out/'reports/图片压缩明细.json').exists() else []
 combined={x['old']:x for x in prior if (out/x['new']).exists()};combined.update({x['old']:x for x in compressed});compressed=list(combined.values())
 save(out/'reports/图片压缩明细.json',compressed)
 current={x['source'] for x in results};orphans=[x['markdown'] for x in old['results'] if x.get('markdown') and x['source'] not in current]
 (out/'reports/转换报告.md').write_text('# 转换报告\n\n'+f'文档{len(results)}，成功{sum(x["status"]=="converted" for x in results)}；视频{sum(x["kind"]=="video" for x in items)}；临时文件{sum(x["kind"]=="temporary" for x in items)}。'+('\n\n这是试建，不能视为全量完成。' if (a.pilot or a.sample) else '')+'\n\n失败详见manifest.json。OCR未逐字人工校对。源目录不修改；视频不复制；原件在独立归档。\n')
 save(out/'reports/待人工检查.json',{'failures':[x for x in results if x['status']!='converted'],'orphan_outputs_not_deleted':orphans,'review':['OCR数字、命令、表格、多栏顺序与图文对应','DOC嵌入对象、Markdown脚注与复杂引用','视频未逐一实播；浏览器file链接与存储边界']})
 (out/'docs').mkdir(exist_ok=True)
 (out/'reports/纠错使用说明.md').write_text('# 纠错使用说明\n\n选中文字纠错，或点击标记纠错后点选图片、代码、表格；整篇有问题无需选区。保存后在纠错台确认，可编辑状态并导出JSON或Markdown。将导出的文件交给AI才会进入处理流程，浏览器标记不会自动修改源文档。存储和弹窗受限时及时导出JSON备份。\n')
 (out/'reports/学习与导航使用说明.md').write_text('# 学习与导航使用说明\n\n从开始阅读.html进入；原目录顺序、侧栏目录与全文搜索帮助定位。顶部切换主题和字号；右下角书签保存到统一学习记录页，支持JSON导入导出。自动记忆不表示已学完，重要位置请导出备份。file存储与本地视频播放能力因浏览器而异。\n')
 b.site_build(results,items)
 report=validate(out);save(out/'reports/验证结果.json',report)
 # Remove generated duplicates only after references and backups are verified.
 if not report['errors']:
  for row in compressed:
   p=out/row['old']
   if p.exists():
    if sha(p)!=row['sha256']:raise ValueError('旧生成图变化，停止清理')
    p.unlink()
  report=validate(out);save(out/'reports/验证结果.json',report)
 # Recheck source stability, including attachments and inventory additions.
 final_inventory=inventory(source)
 stable=lambda rows:[x for x in rows if x['kind'] in {'document','image','attachment'}]
 if stable(final_inventory)!=stable(items):report['errors'].append({'source_changed_during_build':True})
 if {(x['source'],x['kind']) for x in final_inventory if x['kind'] in {'video','temporary'}}!={(x['source'],x['kind']) for x in items if x['kind'] in {'video','temporary'}}:
  report['warnings']=['视频/下载状态在构建期间变化，视频索引需重建；正文已完成部分可先阅读。']
 report['media_at_finish']=[x for x in final_inventory if x['kind'] in {'video','temporary'}]
 report['pilot']=bool(a.pilot or a.sample)
 report['complete']=not report['pilot'] and not report['errors'] and not report.get('warnings')
 report['status']='failed' if report['errors'] else 'pilot_completed' if report['pilot'] else 'completed_with_warnings' if report.get('warnings') else 'completed'
 state=json.loads((out/'reports/构建状态.json').read_text());state.update(status=report['status'],finished_at=datetime.now().astimezone().isoformat(timespec='seconds'),pilot=report['pilot'],complete=report['complete'])
 report['run_id']=state['run_id'];save(out/'reports/验证结果.json',report);save(out/'reports/构建状态.json',state)
 with progress.open('a') as f:f.write('\n结果：'+json.dumps(report,ensure_ascii=False)+'\n')
 if report['complete']:
  print(json.dumps(report,ensure_ascii=False,indent=2));return 1 if report['errors'] else 0

def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
 sub.add_parser('doctor');inv=sub.add_parser('inventory');inv.add_argument('--source',required=True)
 c=sub.add_parser('build');c.add_argument('--source',required=True);c.add_argument('--output',required=True);c.add_argument('--archive');c.add_argument('--title');c.add_argument('--pilot',type=int);c.add_argument('--no-webp',action='store_true');c.add_argument('--sample',action='append',help='试建相对路径，可重复指定；与--pilot互斥')
 v=sub.add_parser('validate');v.add_argument('--output',required=True)
 a=p.parse_args()
 if a.command=='doctor':print(json.dumps(doctor(),ensure_ascii=False,indent=2));return 0
 if a.command=='inventory':print(json.dumps(inventory(Path(a.source).expanduser().resolve()),ensure_ascii=False,indent=2));return 0
 if a.command=='validate':
  r=validate(Path(a.output).expanduser().resolve());print(json.dumps(r,ensure_ascii=False,indent=2));return bool(r['errors'])
 # Invalid argument combinations must be rejected before setup mutates a project.
 if a.pilot is not None and a.pilot<1:raise ValueError('--pilot必须为正整数')
 if a.sample and a.pilot:raise ValueError('--sample与--pilot择一使用')
 try:return build(a)
 except Exception as error:
  failed_run(a,error);raise
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as e:print(type(e).__name__+': '+str(e),file=sys.stderr);sys.exit(1)
