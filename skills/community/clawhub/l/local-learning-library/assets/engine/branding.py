"""Tiny offline library favicon: a C framed by code brackets."""
from pathlib import Path
from urllib.parse import quote
import hashlib,os
from PIL import Image,ImageDraw
import appearance
SVG='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1d352a"/><g fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="5"><path d="M19 19 9 32 19 45M45 19 55 32 45 45" stroke="#8ee5b4"/><path d="M40 22A12 12 0 1 0 40 42" stroke="#fff"/></g></svg>'''
def write_assets(root):
 folder=root/'site/_资源';folder.mkdir(parents=True,exist_ok=True);appearance.write_assets(root);(folder/'favicon.svg').write_text(SVG)
 scale=4;im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im)
 d.rounded_rectangle((0,0,255,255),radius=56,fill='#1d352a')
 for points in [[(19,19),(9,32),(19,45)],[(45,19),(55,32),(45,45)]]:
  d.line([(x*scale,y*scale) for x,y in points],fill='#8ee5b4',width=20,joint='curve')
  for x,y in [points[0],points[-1]]:d.ellipse(((x-2.5)*scale,(y-2.5)*scale,(x+2.5)*scale,(y+2.5)*scale),fill='#8ee5b4')
 d.arc((22*scale,20*scale,46*scale,44*scale),start=56,end=304,fill='white',width=20)
 im.save(folder/'favicon.ico',sizes=[(16,16),(32,32),(48,48),(64,64)])
 im.resize((64,64),Image.Resampling.LANCZOS).save(folder/'favicon.png')
def library_title(root):
 try:
  import json
  return json.loads((Path(root)/'.library/config.json').read_text(encoding='utf-8')).get('title') or '教程资料库'
 except Exception:
  return '教程资料库'
def head(root,target):
 def asset(name):
  p=root/'site/_资源'/name;return quote(os.path.relpath(p,target.parent).replace(os.sep,'/'),safe='/')+'?v='+hashlib.sha256(p.read_bytes()).hexdigest()[:12]
 policy="default-src 'none'; script-src 'self' file:; style-src 'self' file: 'unsafe-inline'; img-src 'self' file:; connect-src 'none'; base-uri 'none'; form-action 'self' file:; object-src 'none'"
 return f'<meta http-equiv="Content-Security-Policy" content="{policy}"><script src="{asset("外观.js")}"></script><link rel="stylesheet" href="{asset("外观.css")}"><link rel="icon" href="{asset("favicon.ico")}" sizes="16x16 32x32 48x48 64x64"><link rel="icon" type="image/svg+xml" href="{asset("favicon.svg")}" sizes="any">'
