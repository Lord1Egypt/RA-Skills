"""HTML slides -> static high fidelity PDF. Requires agent-browser, PyMuPDF, Pillow."""
import argparse, json, os, subprocess, tempfile, time
from pathlib import Path
import fitz
from PIL import Image, ImageStat

SIZES={'16:9':(2560,1440),'4:3':(1920,1440),'21:9':(3360,1440)}
parser=argparse.ArgumentParser(description='单文件 HTML 幻灯片逐页渲染成高清 PDF')
parser.add_argument('html',type=Path)
parser.add_argument('pdf',type=Path)
parser.add_argument('--wait',type=float,default=1.35,help='逐页最短等待秒数')
args=parser.parse_args()
src,out=args.html.resolve(),args.pdf.resolve()
if not src.is_file() or out.suffix.lower()!='.pdf' or src==out or out.exists():
    parser.error('请指定已有 HTML 和尚不存在的 .pdf 输出路径')

def ab(*cmd):
    return subprocess.check_output(['agent-browser','--session','pdf'+str(os.getpid()),'--allow-file-access',*cmd],text=True,timeout=60).strip()

def act(*cmd):
    result=ab(*cmd)
    ab('snapshot')
    return result

def ev(js):return json.loads(act('eval',js))

INIT='''(()=>{
 const api=window.deck;
 if(!api?.show)throw Error('需要本技能的 deck.show 接口');
 const style=document.createElement('style');
 style.textContent='body>nav,#progress,#number,[data-pdf-hide]{display:none!important}';
 document.head.append(style);
 document.querySelectorAll('.reveal6').forEach(b=>{b.style.display='none';b.nextElementSibling.setAttribute('aria-hidden','false')});
 return {ratio:document.body.dataset.ratio,count:document.querySelectorAll('.slide').length,title:document.title}
})()'''
PAGE='''(async i=>{
 const api=window.deck;
 api.show(i);await document.fonts.ready;
 const pages=[...document.querySelectorAll('.slide')],s=pages[i];
 await Promise.all([...s.querySelectorAll('img'),...document.querySelectorAll('img.brand')].map(im=>im.decode()));
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 return !!s.dataset.scene
})'''
READ='''(()=>{
 const pages=[...document.querySelectorAll('.slide')],active=pages.filter(e=>e.matches('.on')&&e.getClientRects().length);
 if(active.length!==1)throw Error('当前页不唯一');
 const s=active[0],links=[];
 for(const e of s.querySelectorAll('[data-go],a[href]')){
  const b=e.getBoundingClientRect();if(!b.width||!b.height)continue;
  let d=e.dataset.go!==undefined?pages.findIndex(p=>p.id===e.dataset.go):e.href;
  if(typeof d==='string'&&!/^https?:/i.test(d))continue;
  links.push([d,[b.left,b.top,b.right,b.bottom]])
 }
 return {page:pages.indexOf(s),links}
})()'''

def render(folder,doc):
    act('open','about:blank');act('set','offline','true');act('open',src.as_uri()+'#page-1')
    info=ev(INIT);ratio=info.get('ratio')
    if not info['count'] or ratio not in SIZES:raise ValueError('页数或比例异常')
    w,h=SIZES[ratio];act('set','viewport',str(w),str(h));links=[]
    print(ratio,w,h,info['count'],'页',flush=True)
    for i in range(info['count']):
        scene=ev(f'{PAGE}({i})');time.sleep(max(args.wait,1.85 if scene or i==0 else 1.35))
        row=ev(READ)
        if row['page']!=i:raise ValueError(f'第{i+1}页定位失败')
        links.append(row['links']);f=folder/'slide.png';ab('screenshot',str(f))
        with Image.open(f) as im:
            if im.size!=(w,h) or ImageStat.Stat(im.convert('L')).stddev[0]<5:raise ValueError(f'第{i+1}页尺寸异常或疑似空白')
        pg=doc.new_page(width=w*.375,height=h*.375);pg.insert_image(pg.rect,filename=str(f))
    doc.set_metadata({'title':info['title'] or src.stem});return links

out.parent.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
    f=Path(tmp)/'render.pdf'
    with fitz.open() as doc:
        try:links=render(Path(tmp),doc)
        finally:ab('close')
        for i,rows in enumerate(links):
            for d,rect in rows:
                item={'from':fitz.Rect([v*.375 for v in rect])}
                if isinstance(d,str):item.update(kind=fitz.LINK_URI,uri=d)
                elif isinstance(d,int) and 0<=d<len(doc):item.update(kind=fitz.LINK_GOTO,page=d,to=fitz.Point(0,0))
                else:raise ValueError('目录目标无效')
                doc[i].insert_link(item)
        size=doc[0].rect;doc.save(f,deflate=True,garbage=4)
    with fitz.open(f) as check:
        if len(check)!=len(links):raise ValueError('页数异常')
        for i,pg in enumerate(check):
            dests=[e['uri'] if e['kind']==fitz.LINK_URI else e['page'] for e in pg.get_links()]
            if pg.rect!=size or not pg.get_images() or dests!=[d for d,_ in links[i]]:raise ValueError(f'第{i+1}页回读失败')
    f.replace(out);print('回读通过，链接数',sum(map(len,links)),out)
