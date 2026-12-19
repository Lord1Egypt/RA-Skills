"""Local, manifest-driven product film compositor. Python 3.10+, Pillow, FFmpeg."""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps

INK='#112632'; MUTED='#50646a'; PAPER='#f2f1eb'; ACC='#087f70'; DARK='#102e37'; PALE='#c9e7da'
SIZES={'wide':(1280,720),'tall':(720,1280)}
MEDIA={'.mp4','.mov','.webm','.mkv','.wav','.mp3','.m4a','.flac'}
PICS={'.jpg','.jpeg','.png','.webp','.bmp'}

def need(ok,msg):
    if not ok: raise ValueError(msg)

def fresh(path):
    p=Path(path).resolve(); p.mkdir(parents=True,exist_ok=False); return p

def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1<<20),b''): h.update(b)
    return h.hexdigest()

def file_arg(p):
    s=str(p); need(not s.startswith(('//','\\\\')) and '://' not in s,'Local files only'); return Path(s).expanduser().resolve(strict=True)

@lru_cache(1)
def local_config():
    return {}  # No implicit reads from a host-specific configuration directory.

def exe():
    x=os.getenv('VIDEO_FFMPEG') or local_config().get('ffmpeg') or shutil.which('ffmpeg'); need(x,'Set VIDEO_FFMPEG or install FFmpeg on PATH'); return str(file_arg(x))

def ff(args):return [exe(),'-nostdin','-hide_banner','-loglevel','error','-protocol_whitelist','file,pipe',*map(str,args)]

def run(cmd):return subprocess.run(cmd,check=True,capture_output=True)

def probe(p):
    cmd=[exe(),'-nostdin','-hide_banner','-protocol_whitelist','file,pipe','-i',str(p)]
    s=subprocess.run(cmd,capture_output=True).stderr.decode('utf-8','replace'); m=re.search(r'Duration: (\d+):(\d+):([0-9.]+)',s)
    need(m,'Unreadable media: '+p.name); h,mi,se=map(float,m.groups()); return {'seconds':h*3600+mi*60+se,'streams':[x.strip() for x in s.splitlines() if 'Stream #' in x]}

def index(args):
    out=fresh(args.out); items=[]
    for i,name in enumerate(args.files,1):
        item={'id':f'A{i:02d}','name':Path(name).name,'usage':'undetermined'}; items.append(item)
        try:
            p=file_arg(name); ext=p.suffix.lower(); item['sha256']=digest(p)
            if ext in MEDIA:
                item.update(probe(p)); item['samples']=[]
                if any('Video:' in x for x in item['streams']):
                    for f in (.12,.5,.85):
                        t=round(item['seconds']*f,3); dest=out/f'{i:02d}-{f}.jpg'; run(ff(['-ss',t,'-i',p,'-frames:v',1,'-vf','scale=640:-2',dest])); need(dest.exists(),'sample unavailable'); item['samples'].append({'time':t,'frame':dest.name})
                    item['limit']='Sampled frames; inspect event intervals before selecting in/out.'
            elif ext in PICS:
                with Image.open(p) as im:
                    im=ImageOps.exif_transpose(im); item['size']=im.size; im.thumbnail((800,800)); dest=out/f'{i:02d}.png'; im.convert('RGB').save(dest); item['preview']=dest.name
            elif ext in {'.txt','.md','.csv','.srt'}: item['lines']=p.read_text(encoding='utf-8-sig').splitlines()
            elif ext=='.pptx':
                import zipfile,xml.etree.ElementTree as ET
                with zipfile.ZipFile(p) as z:
                    ns={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}; item['slides']=[]
                    for n in sorted((n for n in z.namelist() if re.fullmatch(r'ppt/slides/slide\d+.xml',n)),key=lambda n:int(re.search(r'(\d+)\.xml',n)[1])):
                        root=ET.fromstring(z.read(n)); shapes=[]
                        for sh in root.findall('.//p:sp',ns):
                            words=' '.join(t.text or '' for t in sh.findall('.//a:t',ns)); off=sh.find('.//a:xfrm/a:off',ns)
                            if words:shapes.append({'text':words,'position_emu':off.attrib if off is not None else None})
                        item['slides'].append({'part':n,'shapes':shapes})
                item['limit']='Native shape text only. Confirm slide order and spatial relations with rendered source pages.'
            elif ext=='.docx':
                import zipfile,xml.etree.ElementTree as ET
                w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
                with zipfile.ZipFile(p) as z: root=ET.fromstring(z.read('word/document.xml'))
                item['paragraphs']=[''.join(t.text or '' for t in para.iter(w+'t')) for para in root.iter(w+'p')]
            else: raise ValueError('Use a source-specific reader or request a readable export')
        except Exception as e:item['error']=str(e)
    write(out/'index.json',items); print(out/'index.json'); return int(all('error' in x for x in items))

def path_of(asset,base):
    s=asset['file']; need(not s.startswith(('//','\\\\')) and '://' not in s,'Local assets only'); return file_arg(base/s)

def canvas(m,aspect):
    size=m.get('sizes',{}).get(aspect,SIZES[aspect]); need(len(size)==2 and all(type(n)==int and n%2==0 and 640<=n<=3840 for n in size),'Invalid custom dimensions'); need((size[0]>=size[1])==(aspect=='wide'),'Orientation mismatch');return tuple(size)

def validate(m,base,aspect):
    canvas(m,aspect); need(type(m.get('cover_shot',0))==int and 0<=m.get('cover_shot',0)<len(m.get('shots',[])),'Invalid cover shot'); need(m.get('schema')==1 and m.get('intent') in ('demo','explainer','intro','scenario'),'Invalid schema or intent'); need(m.get('title') and m.get('description') and m.get('audience'),'Missing brief'); fps=m.get('fps',25); need(type(fps)==int and 12<=fps<=60,'fps out of range'); a=m['assets']; shots=m['shots']; need(bool(shots) and len(shots)<=150,'Invalid shot count'); seen=set(); total=0; roles={}; samples=set()
    for k,s in enumerate(shots):
        sid=s['id']; need(sid not in seen,'Duplicate shot id'); seen.add(sid); dur=s['seconds']; need(.4<=dur<=180 and abs(round(dur*fps)-dur*fps)<1e-5,f'{sid}: align duration to frames'); total+=dur; need(s.get('title') and s.get('kind') in ('diagram','image','video'),'Invalid shot'); kind=s['kind'];refs=s.get('evidence',[]);need(refs,f'{sid}: locate source');
        for r in refs:
            need(r.get('asset') in a and str(r.get('where','')).strip(),f'{sid}: missing evidence locator'); path_of(a[r['asset']],base)
        if kind=='diagram':need(2<=len(s.get('steps',[]))<=4 and all(s['steps']),'Diagram needs 2-4 labelled states')
        if kind in ('image','video'):
            src=a[s['asset']]; need(src.get('usage')=='usable',f'{sid}: display usage not confirmed'); p=path_of(src,base); need(p.suffix.lower() in (PICS if kind=='image' else MEDIA),'Unsupported visual file'); crop=s.get('crop',{}).get(aspect)
            if crop:need(len(crop)==4 and 0<=crop[0]<crop[2]<=1 and 0<=crop[1]<crop[3]<=1,'Invalid normalized crop');
            if kind=='video':
                info=probe(p); need(any('Video:' in x for x in info['streams']) and 0<=s.get('in',0) and s.get('in',0)+dur<=info['seconds']+.035,f'{sid}: clip out of bounds')
        if s.get('role') in ('input','operation','result'):
            roles[s['role']]=s
            if m['intent']=='demo':
                need(kind in ('image','video') and a[s['asset']].get('origin') in ('capture','actual-output'),f'{sid}: demonstration requires actual evidence'); sample=a[s['asset']].get('sample'); need(sample,f'{sid}: missing sample identity'); samples.add(sample)
        end=0
        for c in s.get('cues',[]):
            need(len(c)==3 and c[2].strip() and end<=c[0]<c[1]<=dur,f'{sid}: subtitle overlap/out of range'); end=c[1]
    if m['intent']=='demo':need(set(roles)=={'input','operation','result'} and len(samples)==1,'Demonstration needs matching input, operation and result')
    for obj in a.values():
        if 'sha256' in obj:need(digest(path_of(obj,base))==obj['sha256'],'Source changed: '+obj['file'])
    need(total<=900,'Split long projects'); v=m.get('voice'); need(v or m.get('sound_mode')=='caption-led','Provide a voice track or explicitly design for silent viewing')
    if v:
        need(all(s.get('cues') for s in shots),'Narrated shots require timed captions'); src=a[v]; need(src.get('usage')=='usable','Voice usage not confirmed'); p=path_of(src,base); info=probe(p); need(any('Audio:' in x for x in info['streams']) and total-2.5<=info['seconds']<=total+.06,'Voice duration mismatch; edit timeline, do not cut narration')
    return total

@lru_cache(96)
def font(n):
    for p in [os.getenv('VIDEO_FONT') or local_config().get('font'), 'msyh.ttc','NotoSansCJK-Regular.ttc','PingFang.ttc','DejaVuSans.ttf']:
        if p:
            try:return ImageFont.truetype(p,n)
            except OSError:pass
    raise ValueError('Set VIDEO_FONT to a local Unicode font')

def fitted(draw,text,maxw,start):
    for sz in range(start,15,-1):
        f=font(sz)
        if draw.textlength(text,font=f)<=maxw:return f
    raise ValueError('Text too wide; shorten or split: '+text)

def wrap(d,text,f,w):
    lines=[''];
    for ch in text:
        if ch=='\n' or (lines[-1] and d.textlength(lines[-1]+ch,font=f)>w):lines.append('' if ch=='\n' else ch)
        else:lines[-1]+=ch
    return lines

def clock(t):
    n=round(t*1000); h,n=divmod(n,3600000);mi,n=divmod(n,60000);s,ms=divmod(n,1000);return f'{h:02}:{mi:02}:{s:02},{ms:03}'

def compose_frame(m,s,i,t,aspect,visual):
    W,H=SIZES[aspect]; tall=aspect=='tall'; pad=48 if tall else 66
    im=Image.new('RGB',(W,H),PAPER);d=ImageDraw.Draw(im); header=m.get('brand','PRODUCT NOTES'); d.text((pad,43),header,font=fitted(d,header,W-2*pad-140,22),fill=ACC);d.text((W-pad,43),f'{i+1:02d} / {len(m["shots"]):02d}',font=font(22),fill=MUTED,anchor='ra');d.line((pad,83,W-pad,83),fill='#b1c1b9',width=2)
    title=s['title'];d.text((pad,107),title,font=fitted(d,title,W-2*pad,48 if tall else 52),fill=INK);lbl=s.get('label') or ('Illustration' if s['kind']=='diagram' else '');d.text((pad,183),lbl,font=font(23),fill=MUTED)
    box=(pad,248 if tall else 232,W-pad,H-255 if tall else H-130);x,y,r,b=box;w,h=r-x,b-y
    d.rounded_rectangle(box,radius=16,fill=DARK)
    if visual is not None:
        crop=s.get('crop',{}).get(aspect)
        if crop:visual=visual.crop(tuple(round(a*n) for a,n in zip(crop,[visual.width,visual.height]*2)))
        pic=ImageOps.contain(visual,(w-8,h-8),Image.Resampling.LANCZOS);im.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))
    elif s.get('layout')=='interval':
        # A conceptual time track, not measured or synthesized product telemetry.
        left=x+28;right=r-28;span=right-left;y0=int(y+h*.40);rh=max(48,int(h*.22));n=16
        d.text((left,y+19),'01   /   '+s['steps'][0],font=font(22),fill='#e0ede7');u=min(1,t/max(.25,s['seconds']*.59));k1,k2=4,10;limit=k1+int(round((k2-k1)*u));
        for k in range(n):
            xx=left+int(k*span/n);xe=left+int((k+1)*span/n)-3;highlight=k1<=k<=limit and u>.05;d.rounded_rectangle((xx,y0,xe,y0+rh),4,fill=PALE if highlight else '#30515b');
        xx=left+int(k1*span/n);xe=left+int((limit+1)*span/n)-3
        if u>.05:
            d.line((xx,y0-6,xe,y0-6),fill='#f5c66a',width=3);d.ellipse((xe-4,y0-10,xe+4,y0-2),fill='#f5c66a')
        if u>.60:d.text((left,y0+rh+21),'02   /   '+s['steps'][-1],font=font(24),fill=PALE)
    else:
        steps=s['steps'];n=len(steps); prog=min(1,t/max(.3,s['seconds']*.74)); active=min(n-1,int(prog*n));
        for k,txt in enumerate(steps):
            if tall: ax=x+24;ay=y+26+int(k*(h-52)/n);bw=w-48;bh=int((h-52)/n)-12
            else: ax=x+22+int(k*(w-44)/n);ay=y+int(h*.22);bw=int((w-44)/n)-12;bh=int(h*.56)
            fill=PALE if k<=active else '#244851'; fg=INK if k<=active else '#e0ede7'; d.rounded_rectangle((ax,ay,ax+bw,ay+bh),12,fill=fill);d.text((ax+16,ay+13),f'0{k+1}',font=font(20),fill=fg);d.text((ax+bw//2,ay+bh*.62),txt,font=fitted(d,txt,bw-24,34),fill=fg,anchor='mm')
    cue=next((c[2] for c in s.get('cues',[]) if c[0]<=t<c[1]),'');f=font(30 if tall else 29);lines=wrap(d,cue,f,W-pad*2-16);need(len(lines)<= (4 if tall else 2),'Caption too long; split cue');
    for k,line in enumerate(lines):d.text((W//2,b+26+k*40),line,font=f,fill=INK,anchor='ma')
    frac=(i+min(1,t/s['seconds']))/len(m['shots']); d.rectangle((0,H-6,max(1,int(W*frac)),H),fill=ACC);return im

def render(args):
    manifest=file_arg(args.manifest);base=manifest.parent;m=read(manifest); aspect=args.aspect;total=validate(m,base,aspect); out=fresh(args.out); W,H=canvas(m,aspect);cw,ch=SIZES[aspect];fps=m.get('fps',25);st=0; captions=[]; thumb=[]
    with tempfile.TemporaryDirectory(prefix='pvs-') as tmp:
        silent=Path(tmp)/'picture.mp4'; cmd=ff(['-f','rawvideo','-pix_fmt','rgb24','-s',f'{cw}x{ch}','-r',fps,'-i','pipe:0','-vf',f'scale={W}:{H}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1','-an','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',silent]);enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i,s in enumerate(m['shots']):
                n=round(s['seconds']*fps);img=None;dec=None;size=None
                if s['kind']=='image':
                    with Image.open(path_of(m['assets'][s['asset']],base)) as pic:img=ImageOps.exif_transpose(pic).convert('RGB')
                if s['kind']=='video':
                    src=path_of(m['assets'][s['asset']],base); info=probe(src); line=next(x for x in info['streams'] if 'Video:' in x); mt=re.search(r'(?<![\da-z])([1-9]\d{1,4})x([1-9]\d{1,4})(?![\da-z])',line);need(mt,'Unknown video geometry'); iw,ih=map(int,mt.groups()); f=min(1,1600/max(iw,ih));size=(max(2,round(iw*f)),max(2,round(ih*f)));dec=subprocess.Popen(ff(['-ss',s.get('in',0),'-noautorotate','-i',src,'-map','0:v:0','-vf',f'fps={fps},scale={size[0]}:{size[1]}','-frames:v',n,'-f','rawvideo','-pix_fmt','rgb24','pipe:1']),stdout=subprocess.PIPE)
                try:
                    for k in range(n):
                        if dec:
                            count=size[0]*size[1]*3; raw=dec.stdout.read(count);need(len(raw)==count,'Source ended before shot: '+s['id']); img=Image.frombytes('RGB',size,raw)
                        frame=compose_frame(m,s,i,k/fps,aspect,img); enc.stdin.write(frame.tobytes())
                        if k==int(n*.65):
                            if i==m.get('cover_shot',0):ImageOps.pad(frame,(W,H),method=Image.Resampling.LANCZOS,color='black').save(out/'cover.jpg',quality=94)
                            thumb.append(ImageOps.contain(frame,(320,320)))
                finally:
                    if dec: dec.stdout.close();dec.wait()
                for a,b,text in s.get('cues',[]):captions.append(f'{len(captions)+1}\n{clock(st+a)} --> {clock(st+b)}\n{text}\n')
                st+=n/fps
            enc.stdin.close();need(enc.wait()==0,'Encoder failed')
        finally:
            if enc.poll() is None:enc.kill();enc.wait()
        final=out/'film.mp4'; mux=['-i',silent]; v=m.get('voice')
        if v:mux+=['-i',path_of(m['assets'][v],base),'-map','0:v','-map','1:a:0','-af','apad','-c:a','aac','-b:a','160k','-t',f'{total:.6f}']
        mux+=['-c:v','copy','-movflags','+faststart',final];run(ff(mux)); run(ff(['-xerror','-i',final,'-f','null','-']))
    # Review decoded delivery frames, not just the uncompressed composition.
    import io
    thumb=[];at=0
    for ix,shot in enumerate(m['shots']):
        raw=run(ff(['-ss',round(at+shot['seconds']*.65,3),'-i',final,'-frames:v',1,'-f','image2pipe','-c:v','png','pipe:1'])).stdout
        with Image.open(io.BytesIO(raw)) as decoded:
            need(decoded.size==(W,H),'Final dimensions mismatch');thumb.append(ImageOps.contain(decoded,(320,320)))
            if ix==m.get('cover_shot',0):decoded.convert('RGB').save(out/'cover.jpg',quality=94)
        at+=shot['seconds']
    need((out/'cover.jpg').exists(),'cover_shot out of bounds'); sheet=Image.new('RGB',(thumb[0].width*min(4,len(thumb)),thumb[0].height*math.ceil(len(thumb)/4)),PAPER)
    for i,im in enumerate(thumb):sheet.paste(im,((i%4)*im.width,(i//4)*im.height))
    sheet.save(out/'frames.jpg');(out/'captions.srt').write_text('\n'.join(captions),encoding='utf-8'); (out/'post.txt').write_text(m['title']+'\n\n'+m['description'],encoding='utf-8'); info=probe(final);need(abs(info['seconds']-total)<.12,'Output duration mismatch'); qc={'decode':'ok','aspect':aspect,'size':[W,H],'fps':fps,**info,'sha256':digest(final),'script_sha256':digest(manifest),'sound':'narrated' if v else 'intentionally silent','human_checks':['watch final frames in motion','listen to speech if present','verify rights, claims, platform settings and any AI labels']};
    if v:
        res=subprocess.run([exe(),'-nostdin','-hide_banner','-protocol_whitelist','file,pipe','-i',str(final),'-vn','-af','ebur128=peak=true','-f','null','-'],capture_output=True);qc['audio_measurement']=res.stderr.decode('utf-8','replace').rsplit('Summary:',1)[-1][-850:]
    write(out/'qc.json',qc);print(final)

def main():
    p=argparse.ArgumentParser(); sub=p.add_subparsers(required=True); a=sub.add_parser('index');a.add_argument('--out',required=True);a.add_argument('files',nargs='+');a.set_defaults(fn=index)
    for n in ('check','render'):
        a=sub.add_parser(n);a.add_argument('manifest');a.add_argument('--aspect',choices=list(SIZES),default='wide')
        if n=='render':a.add_argument('--out',required=True);a.set_defaults(fn=render)
        else:a.set_defaults(fn=lambda x: print('Timeline valid:',validate(read(x.manifest),file_arg(x.manifest).parent,x.aspect),'seconds'))
    x=p.parse_args();return x.fn(x) or 0

if __name__=='__main__':
    try: sys.exit(main())
    except (ValueError,KeyError,OSError,TypeError,StopIteration,subprocess.CalledProcessError) as e:
        print('Stopped:',e,file=sys.stderr);err=getattr(e,'stderr',None)
        if err:print(err.decode('utf-8','replace')[-1300:],file=sys.stderr)
        sys.exit(2)
