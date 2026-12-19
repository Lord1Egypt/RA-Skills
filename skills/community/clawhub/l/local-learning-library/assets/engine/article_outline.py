"""Concise chapter navigation; never changes source headings or their anchors."""
import re

NUMBERED=re.compile(r'^(?:第[一二三四五六七八九十百\d]+[章节部篇]|[一二三四五六七八九十百]+[、，,.．]|\d+[、.．]\s*\S)')

def select(soup):
 headings=soup.find_all(['h2','h3','h4']); reasons={}; candidates=[]
 title=re.sub(r'\s+','',soup.h1.get_text()) if soup.h1 else ''
 for h in headings:
  t=' '.join(h.stripped_strings);reason=None
  if h.find_parent(['details','pre','blockquote','table']):reason='折叠原页或引用内容'
  elif not t or re.sub(r'\s+','',t)==title:reason='空标题或重复文章标题'
  elif h.name=='h4':reason='深层细节留在正文'
  elif t.startswith(('💡','⚠','•','👉','✅')):reason='提示或列表项'
  elif t.startswith(('同课资料','本目录视频')):reason='辅助资料区入口'
  elif t in {'目录','⽬录','前言','联系方式','看到了吗？','点击运行','填写数据库名称','获取链接方式'}:reason='前置信息或操作碎片'
  elif len(t)>76:reason='段落式长标题'
  elif re.fullmatch(r'(?:原文)?第\s*\d+\s*页',t):reason='页码'
  if reason:reasons[id(h)]=reason
  else:candidates.append(h)
 # Prefer actual chapter level. Fallback keeps h3-only source documents navigable.
 level='h2' if sum(h.name=='h2' for h in candidates)>=2 else 'h3'
 chosen=[h for h in candidates if h.name==level or (level=='h3' and h.name=='h2')]
 numbered=[h for h in chosen if NUMBERED.match(h.get_text().strip())]
 chinese=[h for h in chosen if re.match(r'^[一二三四五六七八九十百]+[、，,.．]',h.get_text().strip())]
 # A prompt collection may contain one numbered template among many independent
 # templates. Do not let that local list hide the rest of the document.
 if len(chosen)>24 and (len(chinese)>=4 or (len(numbered)>=5 and (len(numbered)>=len(chosen)*.6 or '治理指南' in title))):
  if len(chinese)>=4:numbered=chinese
  for h in chosen:
   if h not in numbered:reasons[id(h)]='长文优先编号主章节'
  chosen=numbered
 seen=set();keep=[];parent=''
 for h in chosen:
  t=' '.join(h.stripped_strings)
  # Assignment headings repeat legitimately under different chapters.
  key=(parent,t) if t in {'作业','练习','小结'} else t
  if key in seen:reasons[id(h)]='重复导航标题';continue
  seen.add(key);keep.append(h)
  if NUMBERED.match(t):parent=t
 kept={id(h) for h in keep}
 audit=[{'text':h.get_text(' ',strip=True),'id':h.get('id'),'kept':id(h) in kept,'reason':'主章节' if id(h) in kept else reasons.get(id(h),'下级细节留在正文')} for h in headings]
 return keep,audit

CSS=r'''
/* Chapter outline uses its own scroll area, outside the article. */
.article-outline{padding:0;min-width:0;overscroll-behavior:contain;scrollbar-gutter:stable}
.article-outline .toc{margin:0;padding:14px;background:#fff;max-width:100%;border-radius:10px}
.article-outline .toc summary{font-size:14px;font-weight:650;padding-bottom:9px}
.article-outline .toc a{display:block;font-size:13px;padding:8px 9px;border-left:2px solid var(--line);overflow-wrap:anywhere;line-height:1.65}
.article-outline .toc a[aria-current=true]{background:#e5eee2;border-color:var(--accent);color:#214d36;font-weight:600}
.outline-close,.outline-toggle,.outline-backdrop{display:none}
@media(min-width:1400px){.layout.with-outline{max-width:1540px;grid-template-columns:210px minmax(0,900px) 230px;gap:22px}.article-outline{position:sticky;top:20px;max-height:calc(100dvh - 40px);overflow:auto}.article-outline summary{pointer-events:none;list-style:none}.article-outline summary::-webkit-details-marker{display:none}}
@media(max-width:1399px){
 .article-outline{grid-column:2;position:static;width:100%;max-height:none;padding:0;order:3}
 .has-outline .article-outline{display:none;position:fixed;inset:0 0 0 auto;width:min(360px,92vw);height:100dvh;max-height:none;overflow:auto;border:0;border-radius:0;background:#fff;z-index:51;padding:16px;box-shadow:-8px 0 35px #20382a22}
 .has-outline.outline-open .article-outline{display:block}
 .has-outline .outline-toggle{display:block;position:fixed;left:14px;bottom:18px;z-index:5;min-height:44px;padding:9px 15px;border:1px solid #b8cdbd;background:#fff;color:var(--accent);border-radius:24px;font:inherit;font-size:14px;box-shadow:0 3px 15px #24332c18;cursor:pointer}
 .has-outline .outline-close{position:sticky;top:0;z-index:2;display:block;margin:0 0 12px auto;min-height:44px;padding:6px 12px;background:#fff;border:1px solid var(--line);border-radius:6px;font:inherit;cursor:pointer}
 .outline-open .outline-backdrop{display:block;position:fixed;inset:0;background:#14281e66;border:0;z-index:50}
 .outline-open{overflow:hidden}
 .article-outline summary{list-style:none}.article-outline summary::-webkit-details-marker{display:none}
}
@media print{.article-outline,.outline-toggle,.outline-backdrop{display:none!important}.layout.with-outline{display:block}}
'''
